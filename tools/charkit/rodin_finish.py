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


def remesh_head(P, F, y0, closing, vox):
    """body below the neck plane untouched; everything above it replaced by a voxel-closed, smoothed head joined by a zipped neck ring"""
    import head_remesh as H, scipy.sparse as sp
    (Pb, Fb), _ = H.split_plane(P, F, y0)[0], None
    (Pb, Fb) = H.split_plane(P, F, y0)[0]
    v, f, leak = H.head_solid(P, F, y0, vox=vox, closing=closing); print('head solid', len(f), 'tris, interior leak voxels', leak)
    (Pm, Fm) = H.split_plane(v, f, y0)[1]
    ring = np.abs(Pm[:, 1] - y0) < 1e-6
    n = len(Pm); E = np.vstack([Fm[:, [0, 1]], Fm[:, [1, 2]], Fm[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(); A = ((A + A.T) > 0).astype(float)
    deg = np.asarray(A.sum(1)).ravel(); Ln = sp.diags(1 / np.maximum(deg, 1)) @ A; free = ~ring
    for _ in range(10):   # Taubin: smooth the voxel stair-steps, no shrink; the neck ring stays put
        for lam in (0.5, -0.53):
            Pm = np.where(free[:, None], Pm + lam * (Ln @ Pm - Pm), Pm)
    la = [l for l in H.boundary_loops(Pb, Fb, y0) if len(l) > 10]; lb = [l for l in H.boundary_loops(Pm, Fm, y0) if len(l) > 10]; print('neck rings', len(la), len(lb), [len(x) for x in la], [len(x) for x in lb])
    V = np.vstack([Pb, Pm]); Fall = np.vstack([Fb, Fm + len(Pb)])
    zips = []
    for A_, B_ in zip(la, lb): zips.append(H.zip_rings(V, A_, B_ + len(Pb)))
    Z = np.vstack(zips)
    def bad(Fx):
        e = np.vstack([Fx[:, [0, 1]], Fx[:, [1, 2]], Fx[:, [2, 0]]]); k = e[:, 0] * len(V) + e[:, 1]; return int(len(np.intersect1d(k, k)) and (np.bincount(np.unique(k, return_counts=True)[1]) [2:].sum() if True else 0))
    def dup(Fx):   # directed edges used twice = inconsistent winding
        e = np.vstack([Fx[:, [0, 1]], Fx[:, [1, 2]], Fx[:, [2, 0]]]); k = e[:, 0].astype(np.int64) * len(V) + e[:, 1]; return int(len(k) - len(np.unique(k)))
    d1 = dup(np.vstack([Fall, Z])); d2 = dup(np.vstack([Fall, Z[:, ::-1]])); Z = Z if d1 <= d2 else Z[:, ::-1]; print('zip winding conflicts', min(d1, d2))
    return V, np.vstack([Fall, Z])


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


def _tri_min_angle(a, b, c):
    def ang(p, q, r):
        u = q - p; v = r - p; return np.arccos(np.clip(u @ v / max(np.linalg.norm(u) * np.linalg.norm(v), 1e-12), -1, 1))
    return min(ang(a, b, c), ang(b, c, a), ang(c, a, b))


def clean_region(P, F, centres, radius, flips=12, smooth=6, lam=0.5, mu=-0.53):
    """mesh hygiene inside the given balls: (1) flip edges that make thin sliver triangles (the flip must raise the smallest angle and keep the surface
    within about 25 degrees of both old faces), then (2) Taubin smoothing (shrink-free) of the vertices, weighted to fade out at the ball edge.
    The decimator keeps long thin triangles along fingers; this turns them into fat ones without changing the silhouette."""
    P = P.copy(); F = F.copy(); inb = np.zeros(len(P), bool); wt = np.zeros(len(P))
    for c in centres:
        d = np.linalg.norm(P - c, axis=1); inb |= d < radius; wt = np.maximum(wt, np.clip((radius - d) / (0.35 * radius), 0, 1))
    nflip = 0
    for _ in range(flips):
        ed = {}
        for fi, f in enumerate(F):
            for k in range(3):
                a, b = f[k], f[(k + 1) % 3]; ed.setdefault((min(a, b), max(a, b)), []).append((fi, f[(k + 2) % 3]))
        done = set(); moved = 0
        for (a, b), L in ed.items():
            if len(L) != 2 or not (inb[a] and inb[b]): continue
            (f1, c), (f2, d) = L
            if f1 in done or f2 in done or c == d or (min(c, d), max(c, d)) in ed: continue
            t1 = F[f1]; t2 = F[f2]
            # orient: the new triangles must keep the winding of the old ones
            def oriented(t, x, y, z):   # (x,y,z) cyclic with t?
                i = list(t).index(x); return t[(i + 1) % 3] == y
            n1 = np.cross(P[F[f1, 1]] - P[F[f1, 0]], P[F[f1, 2]] - P[F[f1, 0]]); n2 = np.cross(P[F[f2, 1]] - P[F[f2, 0]], P[F[f2, 2]] - P[F[f2, 0]])
            if np.linalg.norm(n1) < 1e-14 or np.linalg.norm(n2) < 1e-14: continue
            # t1 contains a->b or b->a; build new faces (c,d,x) with the same winding as the old pair
            if oriented(t1, a, b, c): na = (c, a, d); nb = (d, b, c)   # t1 = a b c ; t2 = b a d
            else: na = (c, b, d); nb = (d, a, c)
            qa = np.cross(P[na[1]] - P[na[0]], P[na[2]] - P[na[0]]); qb = np.cross(P[nb[1]] - P[nb[0]], P[nb[2]] - P[nb[0]])
            if np.linalg.norm(qa) < 1e-14 or np.linalg.norm(qb) < 1e-14: continue
            cs = lambda u, v: float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)))
            if min(cs(qa, n1), cs(qa, n2), cs(qb, n1), cs(qb, n2)) < 0.9: continue
            old = min(_tri_min_angle(*P[t1]), _tri_min_angle(*P[t2])); new = min(_tri_min_angle(*P[list(na)]), _tri_min_angle(*P[list(nb)]))
            if new > old * 1.05: F[f1] = na; F[f2] = nb; done.add(f1); done.add(f2); moved += 1
        nflip += moved
        if not moved: break
    # Taubin smoothing on the interior (non-boundary) vertices
    nb_ = [set() for _ in range(len(P))]
    for f in F:
        for k in range(3): nb_[f[k]].add(f[(k + 1) % 3]); nb_[f[k]].add(f[(k + 2) % 3])
    idx = np.where(inb)[0]
    for it in range(smooth):
        for s_ in (lam, mu):
            Pn = P.copy()
            for v in idx:
                if nb_[v]: Pn[v] = P[v] + s_ * wt[v] * (P[list(nb_[v])].mean(0) - P[v])
            P = Pn
    return P, F, nflip


def split_slivers(P, F, centres, radius, tree, ratio=6.0, min_edge=1.0, max_len=5.0, rounds=1, snap=0.35, aux=None):
    """long thin triangles (longest edge over height above ratio) inside the balls get their longest edge bisected, the neighbour across that edge too.
    New vertices are pulled onto the source surface (nearest sample within snap cm), so a long finger strip regains its roundness instead of staying flat."""
    P = [p for p in P]; F = [tuple(f) for f in F]; added = 0; A = None if aux is None else [p for p in aux]   # aux: a second position set (the un-tucked body) that follows the same splits
    cs = np.array(centres)
    for _ in range(rounds):
        Pa = np.array(P); tri = np.array(F); a, b, c = Pa[tri[:, 0]], Pa[tri[:, 1]], Pa[tri[:, 2]]
        ed = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        h = 2 * area / np.maximum(ed.max(1), 1e-9); cen = (a + b + c) / 3
        near = (np.linalg.norm(cen[:, None] - cs[None], axis=2) < radius).any(1)
        bad = near & (((ed.max(1) / np.maximum(h, 1e-9) > ratio) & (ed.max(1) > min_edge)) | (ed.max(1) > max_len))
        if not bad.any(): break
        # edges to split: longest edge of each bad triangle
        split = {}
        for t in np.where(bad)[0]:
            k = int(ed[t].argmax()); u, v = tri[t][k], tri[t][(k + 1) % 3]; split[(min(u, v), max(u, v))] = None
        from scipy.spatial import cKDTree as _KD
        vt = _KD(Pa); fresh = []   # a snapped point must not land on an existing vertex or on another new one: duplicates make non-manifold edges
        for (u, v) in list(split):
            m = (Pa[u] + Pa[v]) / 2; d, i = tree.query(m)
            if d < snap:
                q = tree.data[i]
                if vt.query(q)[0] > 0.12 and all(np.linalg.norm(q - f_) > 0.12 for f_ in fresh): m = q
            fresh.append(m)
            P.append(m); split[(u, v)] = len(P) - 1
            if A is not None: A.append((A[u] + A[v]) / 2)
        newF = []
        for f in F:
            f = tuple(f); cut = [(k, split.get((min(f[k], f[(k + 1) % 3]), max(f[k], f[(k + 1) % 3])))) for k in range(3)]; cut = [(k, m) for k, m in cut if m is not None]
            if not cut: newF.append(f); continue
            # split along the first cut edge only; the other cut edges are handled next round (keeps the mesh conforming across rounds)
            # a triangle with several cut edges is re-expressed: apply all cuts by recursion on sub-triangles
            stack = [f]
            while stack:
                t = stack.pop(); done = True
                for k in range(3):
                    u, v = t[k], t[(k + 1) % 3]; m = split.get((min(u, v), max(u, v)))
                    if m is not None:
                        w = t[(k + 2) % 3]; stack += [(u, m, w), (m, v, w)]; done = False; break
                if done: newF.append(t)
        F = newF; added += len(split)
    return (np.array(P), np.array(F, dtype=np.int64), added) if A is None else (np.array(P), np.array(F, dtype=np.int64), added, np.array(A))


def unwrap_bake(P, F, tree, col, res, pad=6, cost=2.0, Psrc=None):
    """xatlas charts for the decimated body, baked into a res x res image (colour of the nearest original surface point)"""
    import xatlas
    atlas = xatlas.Atlas(); atlas.add_mesh(P.astype(np.float32), F.astype(np.uint32))
    co = xatlas.ChartOptions(); co.max_cost = cost; co.max_iterations = 4; po = xatlas.PackOptions(); po.resolution = res; po.padding = pad; po.bilinear = True; po.create_image = False
    atlas.generate(co, po)
    vm, idx, uv = atlas.get_mesh(0); vm = np.asarray(vm).astype(np.int64); idx = np.asarray(idx).astype(np.int64).reshape(-1, 3)
    P2 = P[vm]; uv = np.asarray(uv, dtype=np.float64); Q2 = (P if Psrc is None else Psrc)[vm]   # charts follow P; colours are read at Psrc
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
        w = np.stack([l1, l2, l3], 1)[ok]; pos = w[:, 0:1] * Q2[t[0]] + w[:, 1:2] * Q2[t[1]] + w[:, 2:3] * Q2[t[2]]
        _, ii = tree.query(pos, k=5, workers=-1); gi = np.floor(g[ok]).astype(int); img[gi[:, 1], gi[:, 0]] = col[ii].mean(1); cov[gi[:, 1], gi[:, 0]] = True   # mean of the 5 nearest source samples: no stair-stepped colour edges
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
    ap.add_argument("--chart-cost", type=float, default=0.45); ap.add_argument('--no-tuck', action='store_true'); ap.add_argument('--remesh-head', type=float, default=0.0, help='neck plane y (cm): rebuild everything above it as a clean closed solid'); ap.add_argument('--closing', type=int, default=3); ap.add_argument('--hand-detail', type=float, default=2.6); ap.add_argument('--vox', type=float, default=0.12); ap.add_argument('--clean', type=float, default=0.0, help='mesh hygiene radius (cm) around the hands'); ap.add_argument('--smooth', type=int, default=6); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    # 1 outfit pieces, separate meshes, own atlas rows
    od = os.path.join(a.out, '_outfit')
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'charkit', 'gen.py'), a.spec, od, '--skip-gate', '--layers', a.layers], check=True, capture_output=True)
    ox = json.load(open(os.path.join(od, 'export.json'))); oat = cv2.imread(os.path.join(od, 'atlas.png'))[:, :, ::-1]
    used = np.where((np.abs(oat.astype(int) - oat[-1, -1].astype(int)).sum(2) > 6).any(1))[0].max() + 1   # empty atlas colour is the bottom-right fill
    y0 = int(used + 10); res = min(2048 - y0, 2048) // 16 * 16; print('outfit rows', used, 'body block', res)
    shells = []
    if 'shoes' in a.layers.split(','):   # the sneaker is modelled (shoes.py), not the plain loft block of the outfit generator
        import shoes as shoes_mod
        spec = json.load(open(a.spec)); sw = (1296, y0 + 8); pl, pr, shells = shoes_mod.build_pair(spec, sw)
        ox['parts'] = [p for p in ox['parts'] if not p['name'].startswith('shoe_')] + [pl, pr]
        oat = oat.copy(); sim = shoes_mod.paint_swatch(spec['palette']); oat[sw[1]:sw[1] + sim.shape[0], sw[0]:sw[0] + sim.shape[1]] = sim
        print('sneakers', len(pl['idx']) // 3, 'tris each')
    if 'top' in a.layers.split(','):   # ribbed knit cuffs at the sleeve ends (own meshes, mirrored), same colour swatch block as the sneakers
        import shoes as shoes_mod
        spec = json.load(open(a.spec)); cl, cr, cshells = shoes_mod.build_cuffs(spec, (1296, y0 + 8)); ox['parts'] += [cl, cr]   # the wrist is thinner than the cuff, so the cuffs take no part in the body tuck (tucking them pulled the wrist skin and stretched the hand mesh)
        if 'shoes' not in a.layers.split(','):
            oat = oat.copy(); sim = shoes_mod.paint_swatch(spec['palette']); oat[y0 + 8:y0 + 8 + sim.shape[0], 1296:1296 + sim.shape[1]] = sim
        print('cuffs', len(cl['idx']) // 3, 'tris each')
    # 2 body
    P, F, UV, tex = load_raw(a.raw, a.height, a.dz); print('raw', len(F), 'tris')
    tree, col = sample_colours(P, F, UV, tex)
    if a.remesh_head:
        P, F = remesh_head(P, F, a.remesh_head, a.closing, a.vox)
    Pd, Fd = decimate(P, F, a.body_tris, detail=a.hand_detail); print('decimated', len(Fd), 'tris')
    if a.remesh_head:   # even out the head: flip sliver triangles, then relax the vertices along the closed surface (3 rounds)
        import head_remesh as H
        from scipy.spatial import cKDTree
        surf = cKDTree(P[P[:, 1] > a.remesh_head + 0.5]); hc = [np.array([0, 100.0, -2.0]), np.array([0, 112.0, -2.0])]
        for _ in range(3):
            Pd, Fd, nf = clean_region(Pd, Fd, hc, 16.0, flips=12, smooth=0); Pd = H.relax(Pd, Fd, Pd[:, 1] > a.remesh_head + 5.5, surf, iters=12); print('head relax: flipped', nf)
        lc2 = [np.array([14.0, 94.0, -3.5]), np.array([-14.0, 94.0, -3.5])]   # jaw hinge and lobe: broad skin triangles several centimetres long are split to a sensible size
        for _ in range(8):
            Pd, Fd, nf = clean_region(Pd, Fd, lc2, 8.5, smooth=0); Pd, Fd, ns = split_slivers(Pd, Fd, lc2, 8.5, surf, ratio=4.0, min_edge=2.0, max_len=99.0, snap=0.5); print('jaw clean: flipped', nf, 'split', ns)
            if ns == 0: break
        for sg in (1, -1):   # round off the lobe tips the decimator leaves as thin skin teeth
            Pd = H.round_tips(Pd, Fd, np.array([sg * 14.0, 94.2, -4.5]), 3.2, iters=3)
    # the quadric decimator sometimes leaves a vertex floating off the source (a skin dagger under the lobe): bring any vertex near the ears that is further than 5 mm from the source surface back onto it
    zc = [np.array([14.5, 99.0, -4.5]), np.array([-14.5, 99.0, -4.5]), np.array([10.5, 90.0, -3.0]), np.array([-10.5, 90.0, -3.0])]; zr = [11.0, 11.0, 7.0, 7.0]
    dd, ii = tree.query(Pd); near = np.zeros(len(Pd), bool)
    for c, rr_ in zip(zc, zr): near |= np.linalg.norm(Pd - c, axis=1) < rr_
    nape = (Pd[:, 1] > 80) & (Pd[:, 1] < 106) & (Pd[:, 2] < -1.0) & (np.abs(Pd[:, 0]) < 17)   # back and nape of the head: hair tips and neck back
    far = ((near & (dd > 0.5)) | (nape & (dd > 0.35))) & (not a.remesh_head); Pd = Pd.copy(); Pd[far] = tree.data[ii[far]]; print('reprojected', int(far.sum()), 'floating ear vertices onto the source')
    # Rodin's ears stand 0.61 of their height off the skull (child ears sit near 0.45-0.55, the gate allows 0.55): lay them back by 18 % of the stand-off, hair around them follows smoothly
    for sg in (1, -1):
        c = np.array([sg * 14.5, 99.0, -4.5]); rr_ = np.linalg.norm(Pd - c, axis=1); w = 1 - np.clip((rr_ - 4.0) / 3.0, 0, 1); w = w * w * (3 - 2 * w)
        ax = sg * Pd[:, 0]; x0 = 11.3; Pd[:, 0] = np.where(ax > x0, sg * (x0 + (ax - x0) * (1 - float(os.environ.get('EAR_PULL', '0.18')) * w)), Pd[:, 0])
    sq = float(os.environ.get('WRIST_SQ', '0'))
    if sq > 0:   # round the wrist: draw the broad heel of the hand (the slab between the cuff and the fingers) in towards the arm axis
        ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
        for sg in (1, -1):
            x = sg * Pd[:, 0]; w = ss((Pd[:, 1] - 43) / 3) * (1 - ss((Pd[:, 1] - 52) / 3)) * ss((x - 13.5) / 2.5) * (x < 20.4)
            Pd[:, 0] = np.where(w > 0, sg * (20.4 - (20.4 - x) * (1 - sq * w)), Pd[:, 0])
    if a.clean:
        hc = _hand_centres(Pd)
        for _ in range(7):
            Pd, Fd, nf = clean_region(Pd, Fd, hc, a.clean, smooth=0); Pd, Fd, ns = split_slivers(Pd, Fd, hc, a.clean, tree); print('hand clean: flipped', nf, 'split', ns)
        Pd, Fd, nf = clean_region(Pd, Fd, hc, a.clean, smooth=a.smooth); print('hand clean: flipped', nf, 'tris', len(Fd))
        for _pass in range(0 if a.remesh_head else 3):
            ec = _ear_neck_centres(Pd)[:2]   # ears: the decimator leaves flat shards of hair and lobe several centimetres long beside them
            for _ in range(10):
                Pd, Fd, nf = clean_region(Pd, Fd, ec, 10.0, smooth=0); Pd, Fd, ns = split_slivers(Pd, Fd, ec, 10.0, tree, ratio=7.0, min_edge=2.0, max_len=99.0, snap=0.5); print('ear clean: flipped', nf, 'split', ns)
                if ns == 0: break
            lc = [np.array([14.0, 94.5, -4.5]), np.array([-14.0, 94.5, -4.5])]   # under the lobe: skin only, so split at a lower ratio than around the hair
            for _ in range(10):
                Pd, Fd, nf = clean_region(Pd, Fd, lc, 6.0, smooth=0); Pd, Fd, ns = split_slivers(Pd, Fd, lc, 6.0, tree, ratio=4.0, min_edge=2.0, max_len=99.0, snap=0.5); print('lobe clean: flipped', nf, 'split', ns)
                if ns == 0: break
            nc = [np.array([0.0, 92.0, -8.0]), np.array([8.0, 91.0, -6.0]), np.array([-8.0, 91.0, -6.0])]   # nape and back of the neck: long thin hair triangles split, then flipped
            for _ in range(8):
                Pd, Fd, nf = clean_region(Pd, Fd, nc, 8.0, smooth=0); Pd, Fd, ns = split_slivers(Pd, Fd, nc, 8.0, tree, ratio=5.0, min_edge=1.5, max_len=99.0, snap=0.5); print('nape clean: flipped', nf, 'split', ns)
                if ns == 0: break
            if _pass and ns == 0: break
    # 3 tuck the body under the garments first (on the welded mesh, so nothing cracks), then unwrap the tucked shape so the charts match
    #   the geometry that is shown; colours are still read from the un-tucked surface
    if not a.no_tuck:
        gar = []
        for p in ox['parts']:
            if p.get('layer') in a.layers.split(',') and not p['name'].startswith(('shoe_', 'cuff_')):
                gp = np.array(p['pos']).reshape(-1, 3) * 100; gn = np.array(p['nrm']).reshape(-1, 3); gi = np.array(p['idx']).reshape(-1, 3); gar.append((gp, gi, gn))
        gar += list(shells)
        Pt, nmv = tuck_under(Pd, Fd, gar); print('tucked', nmv, 'body samples')
    else: Pt = Pd
    Psrc = Pd
    if a.clean and not a.no_tuck:   # tucking moves the hip but not the hand, which stretches the triangles that join them: flip and split them again
        hc = _hand_centres(Pd)
        for _ in range(14):
            Pt, Fd, nf = clean_region(Pt, Fd, hc, a.clean, smooth=0); Pt, Fd, ns, Psrc = split_slivers(Pt, Fd, hc, a.clean, tree, snap=0.0, aux=Psrc); print('post-tuck clean: flipped', nf, 'split', ns)
            if ns == 0: break
    # a flip or split can leave two triangles on the same three vertices with opposite winding (a fold-over): they close nothing, and the pair makes a non-manifold edge, so both go
    _, winv = np.unique(np.round(Pt, 3), axis=0, return_inverse=True); winv = winv.ravel(); key = np.sort(winv[Fd], axis=1); _, ki, kc = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    drop = (kc[ki.ravel()] > 1) | (key[:, 0] == key[:, 1]) | (key[:, 1] == key[:, 2])
    if drop.any(): print('dropped', int(drop.sum()), 'fold-over / degenerate triangles'); Fd = Fd[~drop]
    Pb, Ib, vm, uvb, img, cov = unwrap_bake(Pt, Fd, tree, col, res, cost=a.chart_cost, Psrc=Psrc)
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
