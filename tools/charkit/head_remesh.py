#!/usr/bin/env python3
"""Clean head from a raw image-to-3D scan: hair that is a stack of thin torn sheets (the source of needle triangles behind the ears and down the nape)
is turned into a closed solid by closing the surface in a voxel grid, extracted with marching cubes (no needle triangles by construction), smoothed,
and joined to the untouched body below the neck plane by zipping the two neck rings.  Colour is not baked here: the caller samples it from the
original surface by position, so nothing is lost.

    split_at(P, F, y)            -> (below P,F) (above P,F) and the ring loops, both cut exactly on the plane y
    head_solid(P, F, y0, ...)    -> V, Fm   closed-above, open-below head surface from voxels
    zip_rings(...)               -> triangles joining two coplanar loops
"""
import numpy as np
from scipy import ndimage as ndi


def split_plane(P, F, y):
    """returns (Pb, Fb), (Pa, Fa) below and above the plane y, each with its own vertex array, cut exactly"""
    res = []
    for above in (False, True):
        sgn = 1 if above else -1; d = sgn * (P[:, 1] - y); inside = d >= 0
        new = []; cache = {}; n = len(P)
        def cut(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                t = d[i] / (d[i] - d[j]); p = P[i] + t * (P[j] - P[i]); p[1] = y; cache[k] = n + len(new); new.append(p)
            return cache[k]
        ins = inside[F]; cnt = ins.sum(1); out = [F[cnt == 3]]
        for f, c in zip(F[cnt == 1], ins[cnt == 1]):
            fa = int(np.argmax(c)); a = f[fa]; o1, o2 = f[(fa + 1) % 3], f[(fa + 2) % 3]; out.append(np.array([[a, cut(a, o1), cut(a, o2)]]))
        for f, c in zip(F[cnt == 2], ins[cnt == 2]):
            fo = int(np.argmin(c)); o = f[fo]; a, b = f[(fo + 1) % 3], f[(fo + 2) % 3]; p, q = cut(a, o), cut(b, o); out.append(np.array([[a, b, q], [a, q, p]]))
        V = np.vstack([P, np.array(new).reshape(-1, 3)]) if new else P; Fo = np.vstack(out).astype(np.int64)
        u = np.unique(Fo); remap = -np.ones(len(V), np.int64); remap[u] = np.arange(len(u)); res.append((V[u], remap[Fo]))
    return res[0], res[1]


def boundary_loops(P, F, y, tol=1e-6):
    """ordered loops of the boundary edges that lie on the plane y (list of vertex index arrays)"""
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    b = u[cnt == 1]; b = b[(np.abs(P[b[:, 0], 1] - y) < tol) & (np.abs(P[b[:, 1], 1] - y) < tol)]
    adj = {}
    for i, j in b: adj.setdefault(int(i), []).append(int(j)); adj.setdefault(int(j), []).append(int(i))
    seen = set(); loops = []
    for s in adj:
        if s in seen: continue
        loop = [s]; seen.add(s); prev = None; cur = s
        while True:
            nx = [k for k in adj[cur] if k != prev and k not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; loop.append(cur); seen.add(cur)
        loops.append(np.array(loop))
    return loops


def zip_rings(P, A, B):
    """triangles between two closed loops (index arrays into P) that lie on one plane: advance whichever side gives the shorter new diagonal"""
    def orient(L):
        pts = P[L][:, [0, 2]]; c = pts.mean(0); q = pts - c; r = np.roll(q, -1, 0); s = np.sum(q[:, 0] * r[:, 1] - q[:, 1] * r[:, 0])
        return L if s > 0 else L[::-1]
    A = orient(A); B = orient(B); j0 = int(np.argmin(np.linalg.norm(P[B] - P[A[0]], axis=1))); B = np.roll(B, -j0)
    tris = []; i = j = 0; na, nb = len(A), len(B)
    while i < na or j < nb:
        ia, ib = A[i % na], B[j % nb]
        if i >= na: adv = 'b'
        elif j >= nb: adv = 'a'
        else:
            da = np.linalg.norm(P[A[(i + 1) % na]] - P[ib]); db = np.linalg.norm(P[B[(j + 1) % nb]] - P[ia]); adv = 'a' if da <= db else 'b'
        if adv == 'a': tris.append([ia, A[(i + 1) % na], ib]); i += 1
        else: tris.append([ia, B[(j + 1) % nb], ib][::-1] if False else [ia, ib, B[(j + 1) % nb]]); j += 1
    return np.array(tris, np.int64)


def head_solid(P, F, y0, vox=0.12, closing=3, per_mm2=6, xmax=18.0, seed=3, smooth=8, sigma=1.0):
    """voxel-closed head surface above y0 (units of P = cm)"""
    from skimage import measure
    cen = P[F].mean(1); Fh = F[(cen[:, 1] > y0 - 2.2) & (np.abs(cen[:, 0]) < xmax)]
    a, b, c = P[Fh[:, 0]], P[Fh[:, 1]], P[Fh[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    rng = np.random.default_rng(seed); n = int(area.sum() * 100 * per_mm2)
    fi = rng.choice(len(Fh), n, p=area / area.sum()); r1 = np.sqrt(rng.random(n)); r2 = rng.random(n); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    pts = a[fi] * w[:, :1] + b[fi] * w[:, 1:2] + c[fi] * w[:, 2:]; pts = pts[pts[:, 1] >= y0 - 1.6]
    lo = pts.min(0) - 6 * vox; hi = pts.max(0) + 6 * vox; shape = np.ceil((hi - lo) / vox).astype(int)
    M = np.zeros(shape, bool); ix = ((pts - lo) / vox).astype(int); M[ix[:, 0], ix[:, 1], ix[:, 2]] = True
    M = ndi.binary_dilation(M, iterations=1); j0 = int((y0 - 1.6 - lo[1]) / vox)
    for k in range(j0 + 2, j0 + 6): M[:, k, :] = ndi.binary_fill_holes(M[:, k, :])   # cap the neck end
    D = ndi.binary_dilation(M, iterations=closing); Df = ndi.binary_fill_holes(D); leak = int(Df.sum() - D.sum())
    Mf = ndi.binary_erosion(Df, iterations=closing) | M; del D, Df
    S = ndi.gaussian_filter(Mf.astype(np.float32), sigma); del Mf, M
    v, f, _, _ = measure.marching_cubes(S, 0.5, spacing=(vox,) * 3); v = v + lo
    return v, f[:, ::-1].astype(np.int64), leak


def relax(P, F, free, surf, iters=20, step=0.6):
    """tangential relaxation: every free vertex moves toward the centre of its ring (sliding along the surface, not into it), then is put back on the closed head surface `surf`
    (a KD-tree of the voxel surface).  Evens out the triangle sizes and shapes the decimator leaves without moving the silhouette."""
    import scipy.sparse as sp
    n = len(P); P = P.copy()
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(); A = ((A + A.T) > 0).astype(float)
    deg = np.asarray(A.sum(1)).ravel(); L = sp.diags(1 / np.maximum(deg, 1)) @ A
    for _ in range(iters):
        fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P)
        for k in range(3): np.add.at(N, F[:, k], fn)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        d = L @ P - P; d -= (d * N).sum(1, keepdims=True) * N
        Q = np.where(free[:, None], P + step * d, P)
        _, ii = surf.query(Q[free]); Q[free] = surf.data[ii]; P = Q
    return P


def round_tips(P, F, c, radius, iters=3, lam=0.5):
    """a few Laplacian passes inside a ball, weight fading to the edge: thin teeth and tips shorten, broad shapes hardly move"""
    import scipy.sparse as sp
    n = len(P); E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(); A = ((A + A.T) > 0).astype(float)
    deg = np.asarray(A.sum(1)).ravel(); L = sp.diags(1 / np.maximum(deg, 1)) @ A
    d = np.linalg.norm(P - c, axis=1); w = np.clip((radius - d) / (0.4 * radius), 0, 1)[:, None]; P = P.copy()
    for _ in range(iters): P = P + lam * w * (L @ P - P)
    return P
