# Clothes cut from the under-body surface: offset outward, cut along smooth lines (hem, collar, sleeve ends), given a
# rolled edge. Smooth cut lines come from clipping triangles against a smooth scalar field (no ragged face edges).
import numpy as np

def subdivide(V, F):
    """1-to-4 midpoint subdivision (shared edge midpoints)."""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    uE, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel()
    M = (V[uE[:, 0]] + V[uE[:, 1]]) / 2; n = len(V)
    m01, m12, m20 = inv[:len(F)] + n, inv[len(F):2 * len(F)] + n, inv[2 * len(F):] + n
    a, b, c = F[:, 0], F[:, 1], F[:, 2]
    F2 = np.concatenate([np.stack([a, m01, m20], 1), np.stack([m01, b, m12], 1), np.stack([m20, m12, c], 1), np.stack([m01, m12, m20], 1)])
    return np.vstack([V, M]), F2

def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

def clip(V, F, f):
    """Keep the part of the triangle mesh where f <= 0; new vertices on the f = 0 line (shared per edge)."""
    keep = f <= 0; cache = {}; NV = [V]; nv = [len(V)]
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in cache:
            t = f[i] / (f[i] - f[j]); NV.append((V[i] + t * (V[j] - V[i]))[None]); cache[k] = nv[0]; nv[0] += 1
        return cache[k]
    out = []
    for tri in F:
        ins = [v for v in tri if keep[v]]
        if len(ins) == 3: out.append(list(tri)); continue
        if not ins: continue
        poly = []
        for e in range(3):
            i, j = tri[e], tri[(e + 1) % 3]
            if keep[i]: poly.append(i)
            if keep[i] != keep[j] and f[i] != 0 and f[j] != 0: poly.append(cut(i, j))
        for k in range(1, len(poly) - 1): out.append([poly[0], poly[k], poly[k + 1]])
    V2 = np.vstack(NV); F2 = np.array(out)
    used = np.unique(F2); remap = -np.ones(len(V2), int); remap[used] = np.arange(len(used))
    return V2[used], remap[F2]

def snap(P, F, f, f_fn, frac=0.4):
    """Move vertices lying close to the cut line exactly onto it (f = 0), so the cut never makes slivers next to
    an existing vertex. Returns the per-vertex displacement and the new f."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
    h = np.zeros(len(P)); np.maximum.at(h, E[:, 0], L); np.maximum.at(h, E[:, 1], L)
    # how far each vertex is from the line, in metres (f is roughly a distance)
    idx = np.where(np.abs(f) < frac * h)[0]; D = np.zeros_like(P); f = f.copy()
    if len(idx):
        Q = P[idx].copy()
        for _ in range(3):
            fq = f_fn(Q); g = np.zeros_like(Q); e = 1e-5
            for a in range(3):
                d = np.zeros(3); d[a] = e; g[:, a] = (f_fn(Q + d) - f_fn(Q - d)) / (2 * e)
            gg = np.maximum((g * g).sum(1), 1e-9); Q -= (fq / gg)[:, None] * g
        ok = np.linalg.norm(Q - P[idx], axis=1) < frac * h[idx]
        D[idx[ok]] = Q[ok] - P[idx[ok]]; f[idx[ok]] = 0.0
    return D, f

def biggest(V, F, minfrac=0.2):
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    n = len(V); r = np.concatenate([F[:, 0], F[:, 1], F[:, 2]]); c = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
    A = sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(n, n)); k, lab = connected_components(A, directed=False)
    sizes = np.bincount(lab); good = np.where(sizes >= minfrac * sizes.max())[0]
    fk = np.isin(lab[F[:, 0]], good); F = F[fk]
    used = np.unique(F); remap = -np.ones(n, int); remap[used] = np.arange(len(used)); return V[used], remap[F]

def boundary_verts(F, n):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, c = np.unique(E, axis=0, return_counts=True); b = np.zeros(n, bool); b[u[c == 1].ravel()] = True; return b

def smooth(V, F, iters=10, lam=0.5, pin=None):
    n = len(V); nb = [set() for _ in range(n)]
    for a, b, c in F: nb[a].update((b, c)); nb[b].update((a, c)); nb[c].update((a, b))
    nb = [np.array(list(s)) for s in nb]
    for _ in range(iters):
        M = np.array([V[s].mean(0) if len(s) else V[i] for i, s in enumerate(nb)])
        D = M - V
        if pin is not None: D[pin] = 0
        V = V + lam * D
        M = np.array([V[s].mean(0) if len(s) else V[i] for i, s in enumerate(nb)])   # Taubin back-step keeps the size
        D = M - V
        if pin is not None: D[pin] = 0
        V = V - 0.53 * lam * D
    return V

def smooth_boundary(V, F, iters=6, lam=0.5):
    """Smooth only the open edges, each boundary vertex toward its two boundary neighbours."""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, c = np.unique(E, axis=0, return_counts=True); be = u[c == 1]
    nb = {}
    for a, b in be: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    idx = np.array([k for k, v in nb.items() if len(v) == 2]); nbs = np.array([nb[k] for k in idx])
    for _ in range(iters):
        M = V[nbs].mean(1); V = V.copy(); V[idx] += lam * (M - V[idx])
        M = V[nbs].mean(1); V[idx] -= 0.53 * lam * (M - V[idx])
    return V
