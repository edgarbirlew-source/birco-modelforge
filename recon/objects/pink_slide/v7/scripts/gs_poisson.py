# Closed surface from the agreed 2DGS points: screened Poisson, drop low-support blobs, largest piece, nothing below the table.
import numpy as np, open3d as o3d, trimesh, sys, fast_simplification, json
W, DEPTH, QCUT, TARGET = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
pc = o3d.io.read_point_cloud(W + '/gs_pts.ply')
m, dens = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc, depth=DEPTH, scale=1.1)
dens = np.asarray(dens); m.remove_vertices_by_mask(dens < np.quantile(dens, QCUT))
V = np.asarray(m.vertices); F = np.asarray(m.triangles)
tm = trimesh.Trimesh(V, F, process=True); parts = sorted(tm.split(only_watertight=False), key=lambda p: -len(p.faces)); tm = parts[0]
v, f = fast_simplification.simplify(np.asarray(tm.vertices, np.float32), np.asarray(tm.faces), target_count=TARGET)
tm = trimesh.Trimesh(v, f, process=True); V = np.asarray(tm.vertices, float); V[:, 2] = np.maximum(V[:, 2], 0)
kd = o3d.geometry.KDTreeFlann(pc); D = np.array([np.sqrt(kd.search_knn_vector_3d(x, 1)[2][0]) for x in V])
F = np.asarray(tm.faces); FM = D[F].max(1) <= 1.0                      # surface the photos' fitted depth agrees on, within 1 mm
fa = trimesh.Trimesh(V, F).area_faces
st = dict(depth=DEPTH, density_cut=QCUT, faces=int(len(F)), watertight=bool(trimesh.Trimesh(V, F).is_watertight), bbox_mm=(V.max(0) - V.min(0)).round(1).tolist(),
          supported_area_pct=round(float(100 * fa[FM].sum() / fa.sum()), 1), pieces_dropped=len(parts) - 1)
print(st); json.dump(st, open(W + '/gs_mesh_stats.json', 'w'), indent=1)
np.savez(W + '/mesh_v5p.npz', V=V, F=F, FM=FM, D=D)   # same layout v6_texture.py reads
