# Mesh the 2DGS fit ourselves: TSDF fusion of its rendered surface depth inside each photo's cut-out, on a voxel grid in
# the slide's mm frame (open3d's ScalableTSDFVolume returns empty meshes in these builds, which is why 2DGS's own mesh failed).
import numpy as np, pycolmap, glob, sys, cv2, os, json, trimesh
from skimage import measure
SP, SPARSE, MAPS, OUT, VOX, TRUNC, IMG = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]), float(sys.argv[6]), sys.argv[7]
fr = json.load(open(SP + '/stills/frame.json')); c0 = np.array(fr['origin']); Ax = np.array(fr['axes']); mm = fr['mm_per_unit']
lo = np.array([-95., -42., -6.]); hi = np.array([115., 60., 82.])
g = [np.arange(lo[i], hi[i], VOX) for i in range(3)]; shape = tuple(len(x) for x in g)
G = np.stack(np.meshgrid(*g, indexing='ij'), -1).reshape(-1, 3); Xw = c0 + (G / mm) @ Ax
tsdf = np.zeros(len(G), np.float32); wsum = np.zeros(len(G), np.float32); T = TRUNC / mm
rec = pycolmap.Reconstruction(SPARSE); by = {i.name: i for i in rec.images.values()}
n = 0
for f in sorted(glob.glob(MAPS + '_*.npz')):
    z = np.load(f)
    for k in [k for k in z.files if '|' not in k]:
        x0, y0, x1, y1, W, H = z[k + '|box']; im = by[k + '.png']; cam = rec.cameras[im.camera_id]
        s = W / cam.width; fx, fy, cx, cy = np.array(cam.params) * s
        D = np.zeros((H, W), np.float32); D[y0:y1, x0:x1] = z[k].astype(np.float32)
        M = cv2.resize(cv2.imread(os.path.join(IMG, im.name), -1)[..., 3], (int(W), int(H)))
        M = cv2.erode((M > 128).astype(np.uint8), np.ones((5, 5), np.uint8)); D[M == 0] = 0; D[D > 20] = 0
        Tm = im.cam_from_world().matrix()
        for a in range(0, len(G), 4_000_000):
            X = Xw[a:a + 4_000_000] @ Tm[:, :3].T + Tm[:, 3]; zc = X[:, 2]
            u = np.round(X[:, 0] / zc * fx + cx).astype(int); v = np.round(X[:, 1] / zc * fy + cy).astype(int)
            ok = (zc > 0) & (u >= 0) & (v >= 0) & (u < W) & (v < H); idx = np.where(ok)[0]
            d = D[v[idx], u[idx]]; sd = d - zc[idx]; good = (d > 0) & (sd > -T)
            idx = idx[good]; sd = np.minimum(sd[good], T) / T
            tsdf[a + idx] += sd; wsum[a + idx] += 1
        n += 1; print(k, flush=True)
val = np.where(wsum > 0, tsdf / np.maximum(wsum, 1), 1.0).reshape(shape)
V, F, _, _ = measure.marching_cubes(val, 0.0, spacing=(VOX,) * 3, mask=(wsum.reshape(shape) >= 3))
V = V + lo; tm = trimesh.Trimesh(V, F[:, ::-1]); parts = sorted(tm.split(only_watertight=False), key=lambda p: -len(p.faces))
print('views', n, 'pieces', len(parts), [len(p.faces) for p in parts[:4]])
parts[0].export(OUT)
