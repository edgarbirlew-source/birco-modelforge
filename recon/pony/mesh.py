"""Field -> clean game mesh: marching cubes, per-face materials, staircase-free material borders, decimation.

Each material region is decimated on its own with its border locked, after the border loops are smoothed, so
material edges (glass, stripes, grille) come out as clean lines instead of voxel steps, and neighbours still share
every border vertex (no cracks).
"""
import os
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


def smooth_borders(v, f, mats, it=12, fixed=None):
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
    pts = np.array([p for p in nb if len(nb[p]) == 2 and (fixed is None or not fixed[p])]); nbr = np.array([nb[p] for p in pts])
    if not len(pts): return v
    for _ in range(it):
        v[pts] = v[pts] * 0.5 + 0.25 * (v[nbr[:, 0]] + v[nbr[:, 1]])
    return v


def decimate_regions(v, f, mats, target_total, weights=None):
    import pyfqmr
    names = sorted(set(mats)); fm = np.asarray(mats); out = []
    W = {'glass_tinted': 0.25, 'underbody': 0.08, 'trim_black_satin': 0.4, 'grille_mesh': 0.5, 'carbon_gloss': 0.6, 'carbon_charcoal': 0.6}   # hidden / dark regions get fewer triangles
    W.update(weights or {})
    tot = sum(W.get(n.split('#')[0], 1.0) * np.count_nonzero(fm == n) for n in names)
    for nme in names:
        sel = f[fm == nme]
        if not len(sel): continue
        share = max(200, int(target_total * W.get(nme.split('#')[0], 1.0) * len(sel) / tot))
        used, inv = np.unique(sel, return_inverse=True); vv = v[used]; ff = inv.reshape(-1, 3)
        if len(ff) > share * 1.2:
            s = pyfqmr.Simplify(); s.setMesh(vv, ff)
            s.simplify_mesh(target_count=share, aggressiveness=int(os.environ.get('MF_AGGR', 2)), max_iterations=int(os.environ.get('MF_ITERS', 100)), preserve_border=True, verbose=False)
            vv, ff, _ = s.getMesh()
        out.append((nme, np.asarray(vv, float), np.asarray(ff, int)))
    return out


def split_levelset(v, f, g):
    """cut every triangle that the zero line of the per-vertex level g crosses, so a material border can follow g = 0
    exactly (straight window edges instead of face staircases). Returns new v, f and the per-vertex level (0 on the cut)."""
    g = np.asarray(g, float).copy(); g[np.abs(g) < 1e-9] = 1e-9
    s = np.sign(g)[f]; cross = ~(np.all(s > 0, 1) | np.all(s < 0, 1))
    keep = f[~cross]; todo = f[cross]
    newv = []; key = {}; nv = len(v)
    def mid(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in key:
            t = g[a] / (g[a] - g[b]); key[k] = nv + len(newv); newv.append(v[a] + t * (v[b] - v[a]))
        return key[k]
    out = []
    for tri in todo:
        a, b, c = (int(x) for x in tri)
        sa, sb, sc = g[a] > 0, g[b] > 0, g[c] > 0
        # rotate so a is the lone vertex
        if sa == sb: a, b, c = c, a, b
        elif sa == sc: a, b, c = b, c, a
        ab, ac = mid(a, b), mid(a, c)
        out += [(a, ab, ac), (ab, b, c), (ab, c, ac)]
    V = np.vstack([v, np.array(newv)]) if newv else v
    F = np.vstack([keep, np.array(out, int)]) if out else keep
    G = np.r_[g, np.zeros(len(newv))]
    return V, F, G


def border_loops(v, f):
    """open boundary edges of a mesh chained into loops (lists of vertex indices)"""
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True); b = u[c == 1]
    nb = {}
    for p, q in b: nb.setdefault(int(p), []).append(int(q)); nb.setdefault(int(q), []).append(int(p))
    seen = set(); loops = []
    for s0 in nb:
        if s0 in seen or len(nb[s0]) != 2: continue
        loop = [s0]; seen.add(s0); prev, cur = s0, nb[s0][0]
        while cur != s0 and cur not in seen and len(nb.get(cur, [])) == 2:
            loop.append(cur); seen.add(cur); nxt = nb[cur][0] if nb[cur][0] != prev else nb[cur][1]; prev, cur = cur, nxt
        if cur == s0 and len(loop) > 8: loops.append(loop)
    return loops
