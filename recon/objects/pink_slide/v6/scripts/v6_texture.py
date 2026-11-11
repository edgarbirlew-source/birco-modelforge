# v6 looks pass: (1) gentle whole-surface Taubin smoothing to remove the speckle/crumbs of raw depth,
# (2) colour every vertex from the photos that actually see it (ray-cast visibility, frontal views weighted,
#     median of the best views to drop glare/shadow). Outline-filled areas are seen in photos too, so they get real colour;
#     which areas are measured vs filled stays recorded in FM and in the separate evidence GLB.
import numpy as np, open3d as o3d, pycolmap, cv2, json, sys, trimesh
SP, W, NT, EXCL = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
excl = set() if EXCL == 'none' else set(x + '.jpg' for x in EXCL.split(','))
z = np.load(W + '/mesh_v5p.npz'); V = z['V']; F = z['F']; FM = z['FM']
om = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V), o3d.utility.Vector3iVector(F.astype(np.int32)))
if NT: om = om.filter_smooth_taubin(number_of_iterations=NT)
om.compute_vertex_normals(); V2 = np.asarray(om.vertices); N = np.asarray(om.vertex_normals)
mv = np.linalg.norm(V2 - V, axis=1); print('smooth move mm p50 %.2f p95 %.2f max %.2f' % (np.median(mv), np.percentile(mv, 95), mv.max()))
V2[:, 2] = np.maximum(V2[:, 2], 0)
S = SP + '/stills'; fr = json.load(open(S + '/frame.json')); c0 = np.array(fr['origin']); Ax = np.array(fr['axes']); mm = fr['mm_per_unit']
Xw = c0 + (V2 / mm) @ Ax; Nw = N @ Ax          # Ax rows are frame axes: world = c0 + mm-coords/mm @ Ax
sc = o3d.t.geometry.RaycastingScene()
sc.add_triangles(o3d.core.Tensor(Xw.astype(np.float32)), o3d.core.Tensor(F.astype(np.uint32)))
rec = pycolmap.Reconstruction(SP + '/fullres_sparse')
samples = []
K = 6; best_w = np.zeros((len(V2), K)); best_c = np.zeros((len(V2), K, 3))
for im in sorted(rec.images.values(), key=lambda i: i.name):
    if im.name in excl: continue
    cam = rec.cameras[im.camera_id]; T = im.cam_from_world().matrix(); C = im.projection_center()
    I = cv2.imread(SP + '/gpujob/img/' + im.name); M = cv2.imread(SP + '/gpujob/mask/' + im.name.replace('.jpg', '.png'), 0)
    M = cv2.erode((M > 0).astype(np.uint8), np.ones((9, 9), np.uint8))
    Xc = Xw @ T[:, :3].T + T[:, 3]; uv = np.asarray(cam.img_from_cam(Xc))
    d = Xw - C; dist = np.linalg.norm(d, axis=1); dn = d / dist[:, None]
    cosv = -(Nw * dn).sum(1)
    ok = (Xc[:, 2] > 0) & (uv[:, 0] >= 1) & (uv[:, 1] >= 1) & (uv[:, 0] < cam.width - 2) & (uv[:, 1] < cam.height - 2) & (cosv > 0.25)
    idx = np.where(ok)[0]
    rays = np.c_[np.repeat(C[None], len(idx), 0), dn[idx]].astype(np.float32)
    hit = sc.cast_rays(o3d.core.Tensor(rays))['t_hit'].numpy()
    vis = np.abs(hit - dist[idx]) < 1.0 / mm
    idx = idx[vis]; u = uv[idx]
    inm = M[u[:, 1].astype(int), u[:, 0].astype(int)] > 0; idx = idx[inm]; u = u[inm]
    col = cv2.remap(I, u[:, 0].astype(np.float32).reshape(-1, 1), u[:, 1].astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR).reshape(-1, 3)[:, ::-1] / 255.
    w = cosv[idx] ** 2 / (dist[idx] * mm / 300.) ** 2
    samples.append((im.name, idx, col, w))
    j = best_w[idx].argmin(1); rep = w > best_w[idx, j]
    best_w[idx[rep], j[rep]] = w[rep]; best_c[idx[rep], j[rep]] = col[rep]
    print(im.name, 'coloured', len(idx), flush=True)
def consensus(best_w, best_c):
    Cm = np.zeros((len(V2), 3)); have = (best_w > 0).sum(1)
    for i in np.where(have > 0)[0]:
        k = best_w[i] > 0; Cm[i] = np.median(best_c[i, k], 0)
    return Cm, have
Cm, have = consensus(best_w, best_c)
# lighting differs between photos (one side was in shade): give each photo a colour gain that matches it to the consensus
gains = {}
for it in range(2):
    best_w[:] = 0; best_c[:] = 0
    for name, idx, col, w in samples:
        g = np.median(np.clip(Cm[idx], 1e-3, 1) / np.clip(col, 1e-3, 1), 0) if it == 0 else gains[name]
        gains[name] = np.clip(g, 0.5, 2.0); c2 = np.clip(col * gains[name], 0, 1)
        j = best_w[idx].argmin(1); rep = w > best_w[idx, j]
        best_w[idx[rep], j[rep]] = w[rep]; best_c[idx[rep], j[rep]] = c2[rep]
    Cm, have = consensus(best_w, best_c)
print('gains', {k: v.round(2).tolist() for k, v in gains.items()})
# vertices no photo sees (rare): copy from nearest coloured neighbour
miss = have == 0
if miss.any():
    kd = o3d.geometry.KDTreeFlann(o3d.geometry.PointCloud(o3d.utility.Vector3dVector(V2[~miss])))
    src = np.where(~miss)[0]
    for i in np.where(miss)[0]: Cm[i] = Cm[src[kd.search_knn_vector_3d(V2[i], 1)[1][0]]]
st = dict(smooth_iters=NT, smooth_move_mm_p95=float(np.percentile(mv, 95)), verts=int(len(V2)), seen_by_photos_pct=round(100 * float((~miss).mean()), 1),
          views_per_vertex_median=float(np.median(have)))
print(st); json.dump(st, open(W + '/v6_texture.json', 'w'), indent=1)
np.savez(W + '/mesh_v6.npz', V=V2, F=F, C=Cm, FM=FM, D=z['D'])
