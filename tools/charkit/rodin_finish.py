#!/usr/bin/env python3
"""Finish an image-to-3D (Rodin Gen-2) base body for Lifeucate and join it with separate outfit meshes.

body : the generated mesh (fitted tank top, spandex shorts, bare feet) -> scaled to the measured height, decimated, re-UV'd (xatlas),
       colour baked from the full-resolution texture, skinned to lifeucate-rig-v1, layer tag 'body'.
outfit: top, bottoms, socks and shoes are built by gen.py from the measured spec as SEPARATE meshes over the body (layer tags top / bottoms / shoes);
       the body under them is pulled in so it never pokes through (clothes cover the body, they do not replace it).
Both go into ONE 2048 atlas: outfit charts on top rows, body charts below.

usage: rodin_finish.py RAW.glb OUTDIR ID [--spec specs/milo.charkit.json] [--layers top,bottoms,shoes] [--body-tris 7000] [--dz -3]
"""
import sys, os, json, argparse, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigweights, trellis_finish as tf
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def load_raw(path, height, dz):
    import trimesh
    s = trimesh.load(path); g = list(s.geometry.values())[0] if hasattr(s, 'geometry') else s
    P = np.asarray(g.vertices, dtype=np.float64); F = np.asarray(g.faces, dtype=np.int64); UV = np.asarray(g.visual.uv, dtype=np.float64)
    tex = np.asarray(g.visual.material.baseColorTexture.convert('RGB'))
    P = P - [0, P[:, 1].min(), 0]; P *= height / P[:, 1].max()
    P[:, 0] -= (P[:, 0].max() + P[:, 0].min()) / 2; P[:, 2] -= (P[:, 2].max() + P[:, 2].min()) / 2; P[:, 2] += dz
    return P, F, UV, tex


def sample_colours(P, F, UV, tex, n=3_000_000, seed=1):
    """dense coloured point cloud of the original surface (area weighted)"""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    fi = rng.choice(len(F), n, p=area / area.sum()); r1 = np.sqrt(rng.random(n)); r2 = rng.random(n)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    pts = a[fi] * w[:, :1] + b[fi] * w[:, 1:2] + c[fi] * w[:, 2:]
    uv = UV[F[fi, 0]] * w[:, :1] + UV[F[fi, 1]] * w[:, 1:2] + UV[F[fi, 2]] * w[:, 2:]
    H, W = tex.shape[:2]; x = np.clip(uv[:, 0] * (W - 1), 0, W - 1); y = np.clip((1 - uv[:, 1]) * (H - 1), 0, H - 1)
    x0 = x.astype(int); y0 = y.astype(int); x1 = np.minimum(x0 + 1, W - 1); y1 = np.minimum(y0 + 1, H - 1); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    col = (tex[y0, x0] * (1 - fx) * (1 - fy) + tex[y0, x1] * fx * (1 - fy) + tex[y1, x0] * (1 - fx) * fy + tex[y1, x1] * fx * fy)
    return cKDTree(pts), col.astype(np.float32)


def _hand_centres(P):
    cs = []
    for sg in (1, -1):
        m = (sg * P[:, 0] > 19) & (P[:, 1] < 52) & (P[:, 1] > 30); cs.append(P[m].mean(0) if m.any() else np.array([sg * 21.0, 42.0, 0.0]))
    return cs


def _radial(P, c, f, r0, r1, inverse=False):
    """magnify the space around c by f inside r0, blending back to identity at r1 (monotone, so it can be undone); the quadric decimator then keeps more triangles there"""
    d = P - c; r = np.linalg.norm(d, axis=1); xs = np.array([0, r0, r1, 1e4]); ys = np.array([0, f * r0, r1, 1e4])
    r2 = np.interp(r, ys, xs) if inverse else np.interp(r, xs, ys)
    return c + d * (r2 / np.maximum(r, 1e-9))[:, None]


def _ear_neck_centres(P):
    """ears (skin bumps on the sides of the head) and the neck base: small features the decimator would otherwise flatten"""
    return [np.array([14.5, 99.0, -4.5]), np.array([-14.5, 99.0, -4.5]), np.array([0.0, 87.0, -1.5])]


def decimate(P, F, target, detail=2.6, r0=6.0, r1=17.0):
    import fast_simplification as fs, trimesh
    m = trimesh.Trimesh(P, F, process=False); m.merge_vertices(); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    W = m.vertices.copy(); cs = _hand_centres(W)
    for c in cs: W = _radial(W, c, detail, r0, r1)     # hands get more of the triangle budget (fingers)
    ens = _ear_neck_centres(W)
    for c in ens: W = _radial(W, c, 2.0, 4.5, 8.0)
    v, f = fs.simplify(W.astype(np.float32), m.faces.astype(np.int32), target_reduction=1 - target / len(m.faces), agg=5)
    v = v.astype(np.float64)
    for c in ens[::-1]: v = _radial(v, c, 2.0, 4.5, 8.0, inverse=True)
    for c in cs: v = _radial(v, c, detail, r0, r1, inverse=True)
    m2 = trimesh.Trimesh(v, f.astype(np.int64), process=False); m2.update_faces(m2.nondegenerate_faces()); m2.remove_unreferenced_vertices()
    return np.asarray(m2.vertices), np.asarray(m2.faces)


def unwrap_bake(P, F, tree, col, res, pad=6, cost=2.0):
    """xatlas charts for the decimated body, baked into a res x res image (colour of the nearest original surface point)"""
    import xatlas
    atlas = xatlas.Atlas(); atlas.add_mesh(P.astype(np.float32), F.astype(np.uint32))
    co = xatlas.ChartOptions(); co.max_cost = cost; co.max_iterations = 4; po = xatlas.PackOptions(); po.resolution = res; po.padding = pad; po.bilinear = True; po.create_image = False
    atlas.generate(co, po)
    vm, idx, uv = atlas.get_mesh(0); vm = np.asarray(vm).astype(np.int64); idx = np.asarray(idx).astype(np.int64).reshape(-1, 3)
    P2 = P[vm]; uv = np.asarray(uv, dtype=np.float64)
    img = np.zeros((res, res, 3), np.float32); cov = np.zeros((res, res), bool)
    px = uv * res  # texel space, v down
    for t in idx:
        q = px[t]; x0, y0 = np.floor(q.min(0)).astype(int) - 1; x1, y1 = np.ceil(q.max(0)).astype(int) + 1
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, res - 1); y1 = min(y1, res - 1)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); g = np.stack([gx.ravel(), gy.ravel()], 1)
        a, b, c = q; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9: continue
        l1 = ((b[1] - c[1]) * (g[:, 0] - c[0]) + (c[0] - b[0]) * (g[:, 1] - c[1])) / d; l2 = ((c[1] - a[1]) * (g[:, 0] - c[0]) + (a[0] - c[0]) * (g[:, 1] - c[1])) / d; l3 = 1 - l1 - l2
        ok = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not ok.any(): continue
        w = np.stack([l1, l2, l3], 1)[ok]; pos = w[:, 0:1] * P2[t[0]] + w[:, 1:2] * P2[t[1]] + w[:, 2:3] * P2[t[2]]
        _, ii = tree.query(pos, workers=-1); gi = g[ok].astype(int) - 0
        gi = np.floor(g[ok]).astype(int); img[gi[:, 1], gi[:, 0]] = col[ii]; cov[gi[:, 1], gi[:, 0]] = True
    from scipy.ndimage import distance_transform_edt
    _, (iy, ix) = distance_transform_edt(~cov, return_indices=True); img = img[iy, ix]   # bleed colour into the gutters
    return P2, idx, vm, uv, np.clip(img, 0, 255).astype(np.uint8), cov


def vertex_normals(P, I):
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, I[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def dense_surface(P, I, N, n=250000, seed=2):
    """area-weighted points and interpolated normals on a mesh (sparse rings of a sleeve or sock need more than their vertices)"""
    rng = np.random.default_rng(seed); a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    fi = rng.choice(len(I), n, p=area / area.sum()); r1 = np.sqrt(rng.random(n)); r2 = rng.random(n); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    pts = a[fi] * w[:, :1] + b[fi] * w[:, 1:2] + c[fi] * w[:, 2:]; nr = N[I[fi, 0]] * w[:, :1] + N[I[fi, 1]] * w[:, 1:2] + N[I[fi, 2]] * w[:, 2:]
    return pts, nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)


def tuck_under(Pb, Ib, garments, gap=0.45, reach=3.0, iters=6, nsamp=150000):
    """pull the body in until neither its vertices nor the middle of its triangles touch a garment shell (clothes cover the body, never the reverse).
    The test runs on dense points of the body surface, so a long triangle that cuts through a cuff is caught too."""
    from scipy.spatial import cKDTree
    pts = []; nrm = []
    for gp, gi, gn in garments:
        p, n = dense_surface(gp, gi, gn); k = ((p - gp.mean(0)) * n).sum(1) > 0; pts.append(p[k]); nrm.append(n[k])   # outer faces only (the inside of an open sleeve points inward)
    pts = np.concatenate(pts); nrm = np.concatenate(nrm); tr = cKDTree(pts); Pn = Pb.copy(); first = 0
    rng = np.random.default_rng(3)
    for it in range(iters):
        a, b, c = Pn[Ib[:, 0]], Pn[Ib[:, 1]], Pn[Ib[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        fi = rng.choice(len(Ib), nsamp, p=area / area.sum()); r1 = np.sqrt(rng.random(nsamp)); r2 = rng.random(nsamp); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
        q = a[fi] * w[:, :1] + b[fi] * w[:, 1:2] + c[fi] * w[:, 2:]
        d, i = tr.query(q, workers=-1); sd = ((q - pts[i]) * nrm[i]).sum(1); mv = (d < reach) & (sd > -gap)
        if it == 0: first = int(mv.sum())
        if not mv.any(): break
        push = (-gap - sd[mv])[:, None] * nrm[i[mv]]; fm = fi[mv]; wm = w[mv]; best = np.zeros(len(Pn)); disp = np.zeros_like(Pn)
        for k in range(3):
            vi = Ib[fm, k]; mag = np.linalg.norm(push, axis=1) * (wm[:, k] > 0.12)
            order = np.argsort(mag)   # later writes win, so the largest push per vertex survives
            disp[vi[order]] = np.where((mag[order] > 0)[:, None], push[order], disp[vi[order]]); best[vi[order]] = np.maximum(best[vi[order]], mag[order])
        y = Pn[:, 1]; rr = np.hypot(Pn[:, 0], Pn[:, 2] + 1.0); ok = (y < 80) & ~((np.abs(Pn[:, 0]) > 19) & (y < 52))   # not hair, head or hands
        Pn += disp * ok[:, None]
    return Pn, first


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('out'); ap.add_argument('id')
    ap.add_argument('--spec', default=os.path.join(ROOT, 'tools', 'charkit', 'specs', 'milo.charkit.json')); ap.add_argument('--layers', default='top,bottoms,shoes')
    ap.add_argument('--height', type=float, default=125.0); ap.add_argument('--body-tris', type=int, default=7000); ap.add_argument('--dz', type=float, default=-3.0)
    ap.add_argument("--chart-cost", type=float, default=0.45); ap.add_argument('--no-tuck', action='store_true'); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    # 1 outfit pieces, separate meshes, own atlas rows
    od = os.path.join(a.out, '_outfit')
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'charkit', 'gen.py'), a.spec, od, '--skip-gate', '--layers', a.layers], check=True, capture_output=True)
    ox = json.load(open(os.path.join(od, 'export.json'))); oat = cv2.imread(os.path.join(od, 'atlas.png'))[:, :, ::-1]
    used = np.where((np.abs(oat.astype(int) - oat[-1, -1].astype(int)).sum(2) > 6).any(1))[0].max() + 1   # empty atlas colour is the bottom-right fill
    y0 = int(used + 10); res = min(2048 - y0, 2048) // 16 * 16; print('outfit rows', used, 'body block', res)
    # 2 body
    P, F, UV, tex = load_raw(a.raw, a.height, a.dz); print('raw', len(F), 'tris')
    tree, col = sample_colours(P, F, UV, tex)
    Pd, Fd = decimate(P, F, a.body_tris); print('decimated', len(Fd), 'tris')
    Pb, Ib, vm, uvb, img, cov = unwrap_bake(Pd, Fd, tree, col, res, cost=a.chart_cost)   # colours looked up on the un-tucked surface
    # 3 tuck the body under the garments (on the welded mesh, so UV seam copies of a vertex move together and nothing cracks)
    if not a.no_tuck:
        gar = []
        for p in ox['parts']:
            if p.get('layer') in a.layers.split(','):
                gp = np.array(p['pos']).reshape(-1, 3) * 100; gn = np.array(p['nrm']).reshape(-1, 3); gi = np.array(p['idx']).reshape(-1, 3); gar.append((gp, gi, gn))
        Pt, nmv = tuck_under(Pd, Fd, gar); print('tucked', nmv, 'body samples')
    else: Pt = Pd
    Pb = Pt[vm]; Nb = vertex_normals(Pt, vm[Ib])[vm]   # normals on the welded surface: no shading seam at a UV cut
    inv, nw = tf.weld(Pb)
    wj = tf.smooth_weights(tf.weights(Pb, tf.arm_membership(Pb, Ib, inv, nw)), Ib, inv, nw)
    # 4 one atlas
    atlas = oat.copy(); atlas[y0:y0 + res, 0:res] = img
    uvf = np.stack([uvb[:, 0] * res / 2048, (y0 + uvb[:, 1] * res) / 2048], 1)
    body = dict(name='body', layer='body', pos=(Pb / 100.0).ravel().round(6).tolist(), nrm=Nb.ravel().round(4).tolist(), uv=uvf.ravel().round(6).tolist(), idx=Ib.ravel().tolist(), wj=wj)
    ex = dict(parts=[body] + ox['parts'], bones=ox['bones'], id=a.id)
    json.dump(ex, open(os.path.join(a.out, 'export.json'), 'w')); cv2.imwrite(os.path.join(a.out, 'atlas.png'), atlas[:, :, ::-1])
    r = subprocess.run(['node', os.path.join(ROOT, 'lifeucate', 'bake_parts.mjs'), os.path.join(a.out, 'export.json'), os.path.join(a.out, 'atlas.png'), a.out, a.id], capture_output=True, text=True, cwd=os.path.join(ROOT, 'lifeucate'))
    print(r.stdout.strip(), r.stderr.strip()[-400:])
    tris = sum(len(p['idx']) // 3 for p in ex['parts']); print('total tris', tris)


if __name__ == '__main__':
    main()
