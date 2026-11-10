"""Exact point-to-surface distance without rtree: a KD-tree over surface samples (each tagged with its face) proposes
candidate faces; the exact closest point on each candidate triangle gives the distance."""
import numpy as np, trimesh
from scipy.spatial import cKDTree


def point_triangle(P, A, B, C):
    """exact distance from points P (n,3) to triangles (A,B,C) (n,3 each), Ericson's closest-point method, vectorised"""
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = P - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    v = vb / den; w = vc / den; Q = A + ab * v[:, None] + ac * w[:, None]          # inside the face
    def seg(X, Y):
        t = np.clip(((P - X) * (Y - X)).sum(1) / np.maximum(((Y - X) ** 2).sum(1), 1e-30), 0, 1); return X + (Y - X) * t[:, None]
    cand = np.stack([Q, seg(A, B), seg(A, C), seg(B, C)], 1)
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    d = np.linalg.norm(cand - P[:, None], axis=2)
    d[:, 0] = np.where(inside, d[:, 0], np.inf)
    return d.min(1)


class Surface:
    def __init__(self, mesh, spacing=0.005, k=48):
        n = int(np.clip(mesh.area / spacing ** 2, 20000, 600000)) if mesh.area > 0 else 0
        V = np.asarray(mesh.vertices); F = np.asarray(mesh.faces); self.T = V[F]; self.k = k
        cen = self.T.mean(1); pts, fid = [cen], [np.arange(len(F))]
        if n:
            s, f = trimesh.sample.sample_surface(mesh, n, seed=7); pts.append(s); fid.append(f)
        self.fid = np.concatenate(fid); self.tree = cKDTree(np.concatenate(pts))

    def dist(self, X):
        X = np.atleast_2d(np.asarray(X, float)); k = min(self.k, len(self.fid))
        _, idx = self.tree.query(X, k=k); idx = idx.reshape(len(X), -1); faces = self.fid[idx]   # (n,k)
        P = np.repeat(X, faces.shape[1], 0); T = self.T[faces.ravel()]
        return point_triangle(P, T[:, 0], T[:, 1], T[:, 2]).reshape(len(X), -1).min(1)
