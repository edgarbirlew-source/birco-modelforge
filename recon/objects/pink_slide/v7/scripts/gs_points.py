# Points from the 2DGS fit: every cut-out pixel's fitted depth, back-projected, kept only when at least NAG other photos'
# fitted depth agrees within TOL mm (drops the occasional wrong sheet). Normals from the depth map's own gradient.
import numpy as np, pycolmap, glob, sys, cv2, os, json, open3d as o3d
SP, SPARSE, MAPS, OUT, IMG, STRIDE, TOL, NAG = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6]), float(sys.argv[7]), int(sys.argv[8])
EXCL = set(sys.argv[9].split(',')) if len(sys.argv) > 9 else set()
fr = json.load(open(SP + '/stills/frame.json')); c0 = np.array(fr['origin']); Ax = np.array(fr['axes']); mm = fr['mm_per_unit']
rec = pycolmap.Reconstruction(SPARSE); by = {i.name: i for i in rec.images.values()}
views = []
for f in sorted(glob.glob(MAPS + '_*.npz')):
    z = np.load(f)
    for k in [k for k in z.files if '|' not in k]:
        if k in EXCL: continue
        x0, y0, x1, y1, W, H = z[k + '|box']; im = by[k + '.png']; cam = rec.cameras[im.camera_id]
        s = W / cam.width; fx, fy, cx, cy = np.array(cam.params) * s
        D = np.zeros((H, W), np.float32); D[y0:y1, x0:x1] = z[k].astype(np.float32)
        M = cv2.resize(cv2.imread(os.path.join(IMG, im.name), -1)[..., 3], (int(W), int(H)))
        M = cv2.erode((M > 128).astype(np.uint8), np.ones((5, 5), np.uint8)); D[M == 0] = 0; D[D > 20] = 0
        views.append((k, D, fx, fy, cx, cy, im.cam_from_world().matrix(), int(W), int(H)))
P_all, N_all, src = [], [], []
for vi, (k, D, fx, fy, cx, cy, Tm, W, H) in enumerate(views):
    ys, xs = np.mgrid[0:H:STRIDE, 0:W:STRIDE]; d = D[ys, xs]
    # camera-space points for the whole (strided) grid, normals by cross product of neighbours
    X = np.stack([(xs - cx) / fx * d, (ys - cy) / fy * d, d], -1)
    dx = np.zeros_like(X); dy = np.zeros_like(X); dx[:, 1:-1] = X[:, 2:] - X[:, :-2]; dy[1:-1] = X[2:] - X[:-2]
    n = np.cross(dx, dy); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    valid = d > 0
    vv = valid.copy(); vv[:, 1:-1] &= valid[:, 2:] & valid[:, :-2]; vv[1:-1] &= valid[2:] & valid[:-2]; vv[[0, -1]] = False; vv[:, [0, -1]] = False
    Xc = X[vv]; nc = n[vv]; nc[(nc * Xc).sum(1) > 0] *= -1            # normals face the camera
    R = Tm[:, :3]; t = Tm[:, 3]; Xw = (Xc - t) @ R; Nw = nc @ R
    P_all.append(Xw); N_all.append(Nw); src.append(np.full(len(Xw), vi))
P = np.concatenate(P_all); N = np.concatenate(N_all); src = np.concatenate(src)
agree = np.zeros(len(P), np.int16); tol = TOL / mm
for vi, (k, D, fx, fy, cx, cy, Tm, W, H) in enumerate(views):
    for a in range(0, len(P), 3_000_000):
        X = P[a:a + 3_000_000] @ Tm[:, :3].T + Tm[:, 3]; zc = X[:, 2]
        u = np.round(X[:, 0] / zc * fx + cx).astype(int); v = np.round(X[:, 1] / zc * fy + cy).astype(int)
        ok = (zc > 0) & (u >= 0) & (v >= 0) & (u < W) & (v < H) & (src[a:a + 3_000_000] != vi); idx = np.where(ok)[0]
        d = D[v[idx], u[idx]]; agree[a + idx[(d > 0) & (np.abs(d - zc[idx]) < tol)]] += 1
keep = agree >= NAG
Pm = (P[keep] - c0) @ Ax.T * mm; Nm = N[keep] @ Ax.T
print('views', len(views), 'points', len(P), 'kept', int(keep.sum()))
pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Pm)); pc.normals = o3d.utility.Vector3dVector(Nm)
pc = pc.voxel_down_sample(0.4); print('after 0.4 mm voxel', len(pc.points))
o3d.io.write_point_cloud(OUT, pc)
