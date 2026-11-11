# v5 finishing: relax the outline-filled (unmeasured) surface into a smooth membrane while the measured surface stays put,
# then nothing below the table (z=0 in the v3 frame is the table plane the slide stood on).
import numpy as np, trimesh, sys, json, scipy.sparse as sp
W, IT = sys.argv[1], int(sys.argv[2])
z = np.load(W + '/mesh_v5.npz'); V = z['V'].copy(); F = z['F']; D = z['D']; FM = z['FM']
w = np.clip((D - 0.5) / 1.5, 0, 1)[:, None]          # 0 = measured (fixed), 1 = free
tm = trimesh.Trimesh(V, F, process=False)
e = tm.edges_unique; n = len(V)
A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
deg = np.asarray(A.sum(1)).ravel()[:, None]
V0 = V.copy()
for i in range(IT):
    L = A @ V / deg - V
    V = V + 0.5 * w * L
    if i % 2: V = V - 0.53 * w * (A @ V / deg - V)   # Taubin back-step limits shrinkage
below = V[:, 2] < 0; V[below, 2] = 0
mv = np.linalg.norm(V - V0, axis=1)
t2 = trimesh.Trimesh(V, F, process=False); fa = t2.area_faces
st = dict(iters=IT, moved_filled_mm_p50=float(np.median(mv[w[:, 0] > .5])), moved_filled_mm_p95=float(np.percentile(mv[w[:, 0] > .5], 95)),
          moved_measured_mm_max=float(mv[w[:, 0] == 0].max()), clamped_to_table=int(below.sum()),
          measured_area_pct=round(float(100 * fa[FM].sum() / fa.sum()), 1), bbox_mm=(V.max(0) - V.min(0)).round(1).tolist(), area_mm2=float(fa.sum()))
print(st); json.dump(st, open(W + '/v5_post.json', 'w'), indent=1)
np.savez(W + '/mesh_v5p.npz', V=V, F=F, D=D, C=z['C'], FM=FM)
