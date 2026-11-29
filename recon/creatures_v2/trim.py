"""Shared by finish.py and mouth.py: keep a model within the Perceptifx triangle budget."""
import numpy as np


def trim_to(V, F, UV, target):
    """Collapse the shortest inner edges (never on a UV seam or open edge) until F has at most target faces.
    Each collapse moves one end to the midpoint (UV too: both ends sit in the same UV patch) and drops 2 faces."""
    V, UV, F = V.copy(), UV.copy(), F.copy()
    for _ in range(20):
        need = (len(F) - target + 1) // 2
        if need <= 0: break
        e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        eu, cnt = np.unique(e, axis=0, return_counts=True)
        lock = np.zeros(len(V), bool); lock[eu[cnt != 2].ravel()] = True
        inner = eu[(cnt == 2) & ~lock[eu[:, 0]] & ~lock[eu[:, 1]]]
        inner = inner[np.argsort(np.linalg.norm(V[inner[:, 0]] - V[inner[:, 1]], axis=1))]
        vf = [[] for _ in range(len(V))]
        for fi, f in enumerate(F):
            for v in f: vf[v].append(fi)
        touched = np.zeros(len(V), bool); dead = np.zeros(len(F), bool); remap = np.arange(len(V)); done = 0
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        for a, b in inner:
            if done >= need: break
            if touched[a] or touched[b]: continue
            fa, fb = set(vf[a]), set(vf[b]); shared = fa & fb
            if len(shared) != 2: continue
            na = set(F[list(fa)].ravel()) - {a}; nb = set(F[list(fb)].ravel()) - {b}
            if len(na & nb) != 2: continue  # link condition: keeps the surface manifold
            m = (V[a] + V[b]) / 2; ok = True
            for fi in (fa | fb) - shared:
                f = np.where((F[fi] == a) | (F[fi] == b), -1, F[fi]); P = np.array([m if v < 0 else V[v] for v in f])
                n2 = np.cross(P[1] - P[0], P[2] - P[0]); n1 = fn[fi]
                if np.dot(n1, n2) <= .5 * np.linalg.norm(n1) * np.linalg.norm(n2): ok = False; break
            if not ok: continue
            V[a] = m; UV[a] = (UV[a] + UV[b]) / 2; remap[b] = a
            for fi in shared: dead[fi] = True
            for v in na | nb | {a, b}: touched[v] = True
            done += 1
        if not done: break
        F = remap[F][~dead]
    used = np.unique(F); idx = -np.ones(len(V), int); idx[used] = np.arange(len(used))
    return V[used], idx[F], UV[used]
