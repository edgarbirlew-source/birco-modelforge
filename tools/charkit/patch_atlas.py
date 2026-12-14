"""patch the torn back and sides of a projected-atlas character (Milo v3) in the same painted style.
usage: patch_atlas.py IN.glb OUT.glb [--report DIR]
1. background leak: neutral near-white texels (cut-out halos between arm and body) are refilled from their surroundings
2. colour-class clean-up: inside the torso chart the boundary between hood, hoodie body and shorts is a smooth curve; projection from two views leaves
   spikes. Every texel is labelled with its palette class, a large mode filter removes spikes narrower than the window, and the texels it changes
   are repainted from the nearest untouched texel of the new class (so shading and fabric detail of the neighbourhood carry over).
The mesh, UVs, skin weights and the front are not touched; only the atlas PNG changes."""
import sys, os, json, argparse, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio

CLASSES = {'green': [(104, 122, 92), (78, 96, 70), (128, 146, 112)], 'cream': [(250, 226, 200), (232, 205, 178), (246, 236, 224)], 'khaki': [(146, 114, 72), (110, 84, 52), (170, 140, 96)], 'skin': [(238, 156, 108), (214, 126, 88)]}
NAMES = list(CLASSES)


def lab(rgb): return cv2.cvtColor(np.asarray(rgb, np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)


def labels(img_rgb):
    """palette class per texel (nearest Lab centre)"""
    L = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32); best = None; out = np.zeros(len(L), np.float32) + 1e9; arg = np.zeros(len(L), np.int32)
    for k, n in enumerate(NAMES):
        d = np.min(np.linalg.norm(L[:, None, :] - lab(CLASSES[n])[None], axis=2), axis=1); m = d < out; out[m] = d[m]; arg[m] = k
    return arg.reshape(img_rgb.shape[:2])


def islands(UV, I, S):
    m = np.zeros((S, S), np.uint8)
    for a, b, c in I:
        pts = (np.stack([UV[a], UV[b], UV[c]]) * S).astype(np.int32); cv2.fillConvexPoly(m, pts, 255)
    n, lab_ = cv2.connectedComponents(cv2.dilate(m, np.ones((3, 3), np.uint8)))
    return n, lab_, m > 0


def texel_normals(P, UV, I, S):
    """per-texel (nx, ny, nz, y): smooth vertex normal and bind-pose height"""
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, I[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); N = np.concatenate([N, P[:, 1:2]], axis=1); out = np.zeros((S, S, 4), np.float32)
    for a, b, c in I:
        pa, pb, pc = UV[a] * S, UV[b] * S, UV[c] * S; x0 = max(int(np.floor(min(pa[0], pb[0], pc[0]))), 0); x1 = min(int(np.ceil(max(pa[0], pb[0], pc[0]))), S - 1); y0 = max(int(np.floor(min(pa[1], pb[1], pc[1]))), 0); y1 = min(int(np.ceil(max(pa[1], pb[1], pc[1]))), S - 1)
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); d = (pb[1] - pc[1]) * (pa[0] - pc[0]) + (pc[0] - pb[0]) * (pa[1] - pc[1])
        if abs(d) < 1e-12: continue
        l0 = ((pb[1] - pc[1]) * (xs - pc[0]) + (pc[0] - pb[0]) * (ys - pc[1])) / d; l1 = ((pc[1] - pa[1]) * (xs - pc[0]) + (pa[0] - pc[0]) * (ys - pc[1])) / d; l2 = 1 - l0 - l1
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if m.any(): v = l0[..., None] * N[a] + l1[..., None] * N[b] + l2[..., None] * N[c]; sub = out[y0:y1 + 1, x0:x1 + 1]; sub[m] = v[m]
    return out


def rowfill(img, bad, mm):
    """refill runs of bad texels from the nearest good texel on each side of the same row (the chart's rows follow the garment's horizontal bands)"""
    out = img.copy().astype(np.float32); H, W = bad.shape
    for y in np.nonzero(bad.any(axis=1))[0]:
        row = bad[y]; x = 0
        while x < W:
            if not row[x]: x += 1; continue
            x1 = x
            while x1 < W and row[x1]: x1 += 1
            L = img[y, max(x - 3, 0):x].astype(np.float32).mean(0) if x > 0 and mm[y, x - 1] and not row[x - 1] else None
            R = img[y, x1:x1 + 3].astype(np.float32).mean(0) if x1 < W and mm[y, x1] and not row[x1] else None
            if L is None and R is None: x = x1; continue
            for i, xx in enumerate(range(x, x1)):
                t = (i + 1) / (x1 - x + 1)
                out[y, xx] = R if L is None else (L if R is None else L * (1 - t) + R * t)
            x = x1
    return np.clip(out, 0, 255).astype(np.uint8)


def repaint_from_class(img, new_lab, changed, valid, cls_ok):
    """for changed texels take the colour of the nearest unchanged texel that already has the new class"""
    out = img.copy(); H, W = new_lab.shape
    for k in np.unique(new_lab[changed]):
        src = valid & (~changed) & (new_lab == k)
        if src.sum() < 50: continue
        tgt = changed & (new_lab == k); inv = np.where(src, 0, 255).astype(np.uint8)
        d, lb = cv2.distanceTransformWithLabels(inv, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(src); ids = np.arange(1, len(ys) + 1); table = np.zeros((len(ys) + 2, 3), np.uint8); table[ids] = img[ys, xs]
        out[tgt] = table[lb[tgt]]
    return out


def patch(img_rgb, UV, I, JT, Wt, names, win=41, report=None, P=None, hem_y=0.505):
    S = img_rgb.shape[0]; n, isl, cover = islands(UV, I, S); img = img_rgb.copy()
    # dominant bone per island
    tri_isl = {}
    for t, (a, b, c) in enumerate(I):
        p = (UV[[a, b, c]].mean(0) * S).astype(int); tri_isl[t] = isl[min(p[1], S - 1), min(p[0], S - 1)]
    isl_w = {}
    for t, (a, b, c) in enumerate(I):
        k = tri_isl[t]
        if k == 0: continue
        for v in (a, b, c):
            for j, w in zip(JT[v], Wt[v]): isl_w.setdefault(k, np.zeros(len(names)))[j] += w
    info = {}
    for k, w in isl_w.items():
        if (isl == k).sum() < 400: continue
        info[k] = names[int(w.argmax())]
    log = {'islands': {int(k): v for k, v in info.items()}}
    # 1. background leak
    mx = img.max(axis=2).astype(int); mn = img.min(axis=2).astype(int); leak = (mn >= 228) & (mx - mn <= 12) & cover
    for k, nm in info.items():
        if nm.startswith('foot'): leak &= ~(isl == k)       # soles and laces are legitimately near white
    leak = cv2.dilate(leak.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    leak &= cover; log['leak_texels'] = int(leak.sum())
    tor = [k for k, nm in info.items() if nm in ('chest', 'spine', 'hips')]; torm = np.isin(isl, tor)
    img = cv2.inpaint(img, (leak & ~torm).astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA)      # torso leaks are repainted by class below
    # 2. class filter on the torso island(s)
    lt = leak & torm
    for k in tor: mk = isl == k; img = rowfill(img, lt & mk, mk)
    log['filtered'] = []; tn = texel_normals(P, UV, I, S) if P is not None else None; nz = tn[:, :, 2] if tn is not None else None; ty = tn[:, :, 3] if tn is not None else None
    arm = [k for k, nm in info.items() if nm.startswith(('shoulder', 'elbow'))]; ank = [k for k, nm in info.items() if nm.startswith(('thigh', 'knee', 'foot'))]
    # (island, window, y range of the bind pose in metres, largest allowed normal z): the front is the approved art and is never touched
    jobs = [(k, win, hem_y, 9.0, 0.45) for k in tor + arm] + [(k, 24, 0.095, 0.13, -0.1) for k in ank]
    for k, w_, ylo, yhi, nzmax in jobs:
        m = isl == k; ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = img[y0:y1, x0:x1]; mm = m[y0:y1, x0:x1]; lb = labels(sub)
        oh = np.stack([(lb == c) & mm for c in range(len(NAMES))]).astype(np.float32)
        sm = np.stack([cv2.GaussianBlur(o, (0, 0), w_ / 4.0, borderType=cv2.BORDER_REPLICATE) for o in oh]); nl = sm.argmax(axis=0)
        ch = (nl != lb) & mm
        ch = cv2.morphologyEx(ch.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        ch = cv2.dilate(ch.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; ch &= mm
        ch &= (nz[y0:y1, x0:x1] < nzmax) & (ty[y0:y1, x0:x1] > ylo) & (ty[y0:y1, x0:x1] < yhi)
        rep = repaint_from_class(sub, nl, ch, mm, None); rep = np.where(ch[..., None], cv2.GaussianBlur(rep, (0, 0), 3.0), rep)
        a_ = cv2.GaussianBlur(ch.astype(np.float32), (0, 0), 1.6)[..., None]; img[y0:y1, x0:x1] = np.clip(sub * (1 - a_) + rep * a_, 0, 255).astype(np.uint8)
        log['filtered'].append({'island': int(k), 'bone': info[k], 'changed_texels': int(ch.sum()), 'of': int(mm.sum())})
    return img, log


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--win', type=int, default=41); ap.add_argument('--report', default=None); a = ap.parse_args()
    J, bn = glbio.read(a.src); pr = J['meshes'][0]['primitives'][0]; A = pr['attributes']
    UV = glbio.acc(J, bn, A['TEXCOORD_0']).astype(np.float64); I = glbio.acc(J, bn, pr['indices']).reshape(-1, 3).astype(np.int64)
    JT = glbio.acc(J, bn, A['JOINTS_0']).astype(int); Wt = glbio.acc(J, bn, A['WEIGHTS_0']).astype(np.float64); names = [J['nodes'][j]['name'] for j in J['skins'][0]['joints']]
    iv = J['images'][0]['bufferView']; bv = J['bufferViews'][iv]; o = bv.get('byteOffset', 0); png = bytes(bn[o:o + bv['byteLength']])
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)[:, :, ::-1].copy()
    P = glbio.acc(J, bn, A['POSITION']).astype(np.float64); out, log = patch(img, UV, I, JT, Wt, names, a.win, P=P); print(json.dumps(log))
    ok, enc = cv2.imencode('.png', out[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9]); enc = enc.tobytes()
    off = len(bn); bn += enc; J['bufferViews'][iv] = {'buffer': bv['buffer'], 'byteOffset': off, 'byteLength': len(enc)}
    # drop the old image bytes: rebuild the binary chunk without them
    glbio.write(J, bn, a.dst); compact(a.dst, iv)
    if a.report: os.makedirs(a.report, exist_ok=True); cv2.imwrite(os.path.join(a.report, 'atlas_before.png'), img[:, :, ::-1]); cv2.imwrite(os.path.join(a.report, 'atlas_after.png'), out[:, :, ::-1]); json.dump(log, open(os.path.join(a.report, 'patch.json'), 'w'), indent=1)


def compact(path, keep_iv):
    """remove binary bytes no bufferView points at (the replaced PNG)"""
    J, bn = glbio.read(path); spans = sorted((bv.get('byteOffset', 0), bv['byteLength'], i) for i, bv in enumerate(J['bufferViews'])); new = bytearray(); mp = {}
    for off, ln, i in spans:
        pad = -len(new) % 4; new += b'\0' * pad; mp[i] = len(new); new += bn[off:off + ln]
    for i, bv in enumerate(J['bufferViews']): bv['byteOffset'] = mp[i]
    glbio.write(J, new, path)


if __name__ == '__main__': main()
