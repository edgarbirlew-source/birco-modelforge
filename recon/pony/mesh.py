"""Field -> clean game mesh: marching cubes, per-face materials, staircase-free material borders, decimation.

Each material region is decimated on its own with its border locked, after the border loops are smoothed, so
material edges (glass, stripes, grille) come out as clean lines instead of voxel steps, and neighbours still share
every border vertex (no cracks).
"""
import numpy as np


def face_normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def taubin(v, f, it=10, lam=0.5, mu=-0.53, fixed=None):
    """volume-preserving smoothing (removes marching-cubes ripple)"""
    import scipy.sparse as sp
    nv = len(v); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr(); A.data[:] = 1
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    keep = np.zeros(nv, bool) if fixed is None else fixed
    for _ in range(it):
        for k in (lam, mu):
            d = (A @ v) / deg[:, None] - v; d[keep] = 0; v = v + k * d
    return v


def smooth_borders(v, f, mats, it=12):
    """move vertices on material borders along the border only (1-D smoothing of each border loop)"""
    fm = np.asarray(mats)
    # edges with two different materials on their sides
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); fi = np.tile(np.arange(len(f)), 3)
    key = np.sort(e, axis=1); order = np.lexsort((key[:, 1], key[:, 0])); key = key[order]; fi = fi[order]
    same = np.all(key[1:] == key[:-1], axis=1); idx = np.nonzero(same)[0]
    a, b = fi[idx], fi[idx + 1]; border = key[idx][fm[a] != fm[b]]
    if not len(border): return v
    nv = len(v); nb = {}
    for p, q in border: nb.setdefault(p, []).append(q); nb.setdefault(q, []).append(p)
    pts = np.array([p for p in nb if len(nb[p]) == 2]); nbr = np.array([nb[p] for p in pts])
    for _ in range(it):
        v[pts] = v[pts] * 0.5 + 0.25 * (v[nbr[:, 0]] + v[nbr[:, 1]])
    return v


def decimate_regions(v, f, mats, target_total):
    import pyfqmr
    names = sorted(set(mats)); fm = np.asarray(mats); out = []
    W = {'glass_tinted': 0.35, 'underbody': 0.15, 'trim_black_satin': 0.45, 'grille_mesh': 0.5, 'carbon_gloss': 0.6}   # hidden / dark regions get fewer triangles
    tot = sum(W.get(n, 1.0) * np.count_nonzero(fm == n) for n in names)
    for nme in names:
        sel = f[fm == nme]
        if not len(sel): continue
        share = max(200, int(target_total * W.get(nme, 1.0) * len(sel) / tot))
        used, inv = np.unique(sel, return_inverse=True); vv = v[used]; ff = inv.reshape(-1, 3)
        if len(ff) > share * 1.2:
            s = pyfqmr.Simplify(); s.setMesh(vv, ff)
            s.simplify_mesh(target_count=share, aggressiveness=5, preserve_border=True, verbose=False)
            vv, ff, _ = s.getMesh()
        out.append((nme, np.asarray(vv, float), np.asarray(ff, int)))
    return out
