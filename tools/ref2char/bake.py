"""project the approved views onto the fitted parts and write atlas + mesh.json"""
import sys, json, time; sys.path.insert(0, '/home/user/workspace/rc')
import numpy as np, cv2
from r2c import *
import milo_geom
from sil import assemble

def fit_tq(V, V3, T3):
    v = V['threequarter']; best = (0, -35, 0)
    for az in np.arange(-40, -29.9, 1.0):
        cam = Cam('tq', v, az); m = zbuffer(cam, V3, T3, v.mask.shape) > -1e8
        for dx in range(-12, 13):
            mm = np.roll(m, dx, axis=1); i = (mm & v.mask).sum() / (mm | v.mask).sum()
            if i > best[0]: best = (i, az, dx)
    return best

def pack(rects, W=2048, gut=4):
    x = y = rowh = 0; pos = []
    for w, h in rects:
        if x + w + 2 * gut > W: x = 0; y += rowh; rowh = 0
        pos.append((x + gut, y + gut)); x += w + 2 * gut; rowh = max(rowh, h + 2 * gut)
    return pos, y + rowh

def main(views, out, ppcm_head=12.0, ppcm=8.5, W=2048, band=0.2):
    V = load(views); E = Env(V); parts = milo_geom.build_parts(E)
    V3, T3 = assemble(parts); print('tris', len(T3))
    iou, az, dx = fit_tq(V, V3, T3); print('tq fit', round(iou, 4), az, dx)
    vtq = V['threequarter']; vtq.cx = vtq.cx + dx
    cams = [(Cam('front', V['front'], 0), 1.0), (Cam('side', V['side'], 90), 1.0), (Cam('back', V['back'], 180), 1.0),
            (Cam('tq', vtq, az), 0.93), (Cam('side_m', V['side'], -90, mirror=True), 0.8), (Cam('tq_m', vtq, -az, mirror=True), 0.74)]
    Z = [zbuffer(c, V3, T3, c.mask.shape) for c, _ in cams]
    Zm = [cv2.dilate(z, np.ones((5, 5), np.uint8)) for z in Z]
    masks = [cv2.erode(c.mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0 for c, _ in cams]
    # normals + rect sizes
    sizes = []
    for p in parts:
        p.normals(); P = p.P; R, N1, _ = P.shape
        seg = np.linalg.norm(np.diff(P[:, :-1], axis=0), axis=2).mean(axis=1) if R > 1 else np.zeros(1)
        # meridian arc length per row: use mean of segment lengths along each column
        d = np.linalg.norm(P[1:] - P[:-1], axis=2).mean(axis=1); p.vcum = np.concatenate([[0], np.cumsum(d)])
        circ = np.linalg.norm(np.roll(P[:, :-1], -1, axis=1) - P[:, :-1], axis=2).sum(axis=1); p.circ = circ
        pp = ppcm_head if p.name == 'head' else ppcm
        w = int(np.ceil(np.percentile(circ, 70) * pp)); h = int(np.ceil(p.vcum[-1] * pp))
        w = max(w, 16); h = max(h, 8); sizes.append((w, h))
    pos, Hh = pack(sizes, W); Hh = int(2 ** np.ceil(np.log2(Hh))) if Hh > 1024 else 1024; print('atlas', W, Hh, 'rects', sizes)
    atlas = np.zeros((Hh, W, 3), np.float32); wsum_all = np.zeros((Hh, W), np.float32)
    meshes = []; off = 0
    for p, (w, h), (x0, y0) in zip(parts, sizes, pos):
        P = p.P; R, N1, _ = P.shape; N = N1 - 1
        tx, ty = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        kf = tx / w * N; vv = ty / h * p.vcum[-1]; iff = np.interp(vv, p.vcum, np.arange(R))
        i0 = np.clip(np.floor(iff).astype(int), 0, R - 2); k0 = np.clip(np.floor(kf).astype(int), 0, N - 1); fi = iff - i0; fk = kf - k0
        def G(A, di, dk): return A[i0 + di, k0 + dk]
        a_, b_, c_, d_ = (0, 0), (0, 1), (1, 1), (1, 0)
        up = (fk >= fi)[..., None]
        def interp(A):
            t1 = G(A, 0, 0) * (1 - fk)[..., None] + G(A, 0, 1) * (fk - fi)[..., None] + G(A, 1, 1) * fi[..., None]
            t2 = G(A, 0, 0) * (1 - fi)[..., None] + G(A, 1, 0) * (fi - fk)[..., None] + G(A, 1, 1) * fk[..., None]
            return np.where(up, t1, t2)
        Pt = interp(P); Nt = interp(p.Nrm); Nt /= np.maximum(np.linalg.norm(Nt, axis=2, keepdims=True), 1e-9)
        acc = np.zeros((h, w, 3), np.float32); ws = np.zeros((h, w), np.float32)
        cand = []
        for (cam, prior), z, zm, mk in zip(cams, Z, Zm, masks):
            u, v = cam.project(Pt); ui = np.round(u).astype(int); vi = np.round(v).astype(int)
            ins = (ui >= 0) & (ui < cam.mask.shape[1]) & (vi >= 0) & (vi < cam.mask.shape[0])
            uc = np.clip(ui, 0, cam.mask.shape[1] - 1); vc = np.clip(vi, 0, cam.mask.shape[0] - 1)
            dep = cam.depth(Pt); vis = ins & (dep >= zm[vc, uc] - 0.45) & mk[vc, uc]
            cosv = (Nt @ cam.d); q = np.where(vis & (cosv > 0.1), cosv * prior, 0.0)
            col = cv2.remap(cam.rgb, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            cand.append((q, col))
        qmax = np.max([c[0] for c in cand], axis=0)
        fq = cand[0][0]; lock = np.clip((fq - 0.5) / 0.12, 0, 1) if p.name.startswith('head') else 0
        for ci, (q, col) in enumerate(cand):
            wgt = np.clip((q - (qmax - band)) / band, 0, 1) * (q > 0)
            wgt = wgt * (1 - lock) if ci else np.maximum(wgt, lock * (q > 0))
            acc += col * wgt[..., None]; ws += wgt
        if p.name == 'neck':
            fqq, fcol = cand[0]; good = fqq > 0.4
            skin = np.array([95, 138, 214], np.float32); fcol = 0.5 * fcol + 0.5 * skin
            t = np.clip((fqq - 0.25) / 0.3, 0, 1)[..., None]
            acc = (fcol * t + skin * (1 - t)); ws = np.ones_like(ws)
        ok = ws > 1e-3
        img = np.where(ok[..., None], acc / np.maximum(ws, 1e-6)[..., None], 0)
        if p.name == 'neck': img = acc
        # fill holes: iterative blur-in from valid
        miss = ~ok
        if miss.any():
            im8 = np.clip(img, 0, 255).astype(np.uint8)
            if ok.any(): im8 = cv2.inpaint(im8, miss.astype(np.uint8) * 255, 4, cv2.INPAINT_TELEA)
            img = im8.astype(np.float32)
        print(p.name, 'texels', w * h, 'uncovered', round(float(miss.mean()), 3))
        atlas[y0:y0 + h, x0:x0 + w] = img; wsum_all[y0:y0 + h, x0:x0 + w] = 1
        # gutter: replicate edges
        g = 4
        pad = np.pad(img, ((g, g), (g, g), (0, 0)), mode='edge')
        ys0, xs0 = y0 - g, x0 - g
        reg = atlas[ys0:ys0 + h + 2 * g, xs0:xs0 + w + 2 * g]; m = wsum_all[ys0:ys0 + h + 2 * g, xs0:xs0 + w + 2 * g] == 0
        reg[m] = pad[m]
        # export
        uv = np.zeros((R, N1, 2)); uv[..., 0] = (x0 + np.arange(N1)[None] / N * w) / W; uv[..., 1] = (y0 + p.vcum[:, None] / p.vcum[-1] * h) / Hh
        meshes.append(dict(name=p.name, R=R, N1=N1, P=np.round(P, 4).tolist(), Nrm=np.round(p.Nrm, 4).tolist(), uv=np.round(uv, 5).tolist()))
    cv2.imwrite(out + '_atlas.png', np.clip(atlas, 0, 255).astype(np.uint8))
    json.dump(dict(parts=meshes, atlas=[W, Hh], tq=dict(az=float(az), dx=float(dx))), open(out + '_mesh.json', 'w'))
    print('done')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
