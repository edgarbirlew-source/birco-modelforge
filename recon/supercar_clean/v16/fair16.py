# v16: fair the body shell: remove the scan's lumps/ripples (wavelengths below ~LAMBDA) while holding curvature features.
# Solves (W + K D^-1 K) x = W x0 per coordinate (thin-plate / bi-Laplacian fairing with a per-vertex pull to the original),
# W high where the shell is sharply curved (designed creases), low on open panels.
import sys, time, numpy as np, trimesh, scipy.sparse as sp, scipy.sparse.linalg as sla
IN, OUT = sys.argv[1], sys.argv[2]; LAM = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
t0 = time.time(); m = trimesh.load(IN, process=False); V0 = np.asarray(m.vertices, float); F = np.asarray(m.faces)
E = m.edges_unique; n = len(V0); h = float(m.edges_unique_length.mean())
A = sp.coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()
deg = np.asarray(A.sum(1)).ravel(); K = sp.diags(deg) - A
# curvature proxy on a lightly smoothed copy (umbrella length / h^2)
Vs = V0.copy()
for _ in range(int(sys.argv[7]) if len(sys.argv) > 7 else 20): Vs = 0.5 * Vs + 0.5 * (A @ Vs) / deg[:, None]
kap = 4 * np.linalg.norm(Vs - (A @ Vs) / deg[:, None], axis=1) / h ** 2
for _ in range(3): kap = np.maximum(kap, (A @ kap) / deg)      # widen features a little
k0, k1 = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0, float(sys.argv[5]) if len(sys.argv) > 5 else 18.0
feat = np.clip((kap - k0) / (k1 - k0), 0, 1); feat = feat * feat * (3 - 2 * feat)
w0 = (2 * np.pi * h / LAM) ** 4                                   # cut-off wavelength LAM on open panels
W = w0 + feat * 2.0
M = (K @ sp.diags(1.0 / deg) @ K + sp.diags(W)).tocsr()
pre = sp.diags(1.0 / M.diagonal())
X = np.empty_like(V0)
for c in range(3):
    X[:, c], info = sla.cg(M, W * V0[:, c], x0=V0[:, c], rtol=1e-9, maxiter=int(sys.argv[6]) if len(sys.argv) > 6 else 3000, M=pre)
d = np.linalg.norm(X - V0, axis=1)
print('verts', n, 'h mm', round(h * 1000, 2), 'w0', w0, 'feature share', round(float((feat > 0.5).mean()), 3),
      'move mm p50/p95/max', np.round(np.percentile(d, [50, 95, 100]) * 1000, 2), 'secs', round(time.time() - t0, 1))
np.save(OUT + '.feat.npy', feat)
trimesh.Trimesh(X, F, process=False).export(OUT)
