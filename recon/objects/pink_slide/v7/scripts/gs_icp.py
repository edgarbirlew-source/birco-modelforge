# Do the photos agree? Each photo's fitted depth becomes a point cloud (mm frame); each one is aligned (point-to-plane ICP)
# to all the others, a few rounds. Reports the disagreement before/after and writes the corrected, agreed points.
import numpy as np, pycolmap, glob, sys, cv2, os, json, open3d as o3d
SP, SPARSE, MAPS, OUT, IMG, ROUNDS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6])
EXCL = set(sys.argv[7].split(',')) if len(sys.argv) > 7 and sys.argv[7] != 'none' else set()
fr = json.load(open(SP + '/stills/frame.json')); c0 = np.array(fr['origin']); Ax = np.array(fr['axes']); mm = fr['mm_per_unit']
rec = pycolmap.Reconstruction(SPARSE); by = {i.name: i for i in rec.images.values()}
clouds, names = [], []
for f in sorted(glob.glob(MAPS + '_*.npz')):
    z = np.load(f)
    for k in [k for k in z.files if '|' not in k]:
        if k in EXCL: continue
        x0, y0, x1, y1, W, H = z[k + '|box']; im = by[k + '.png']; cam = rec.cameras[im.camera_id]
        s = W / cam.width; fx, fy, cx, cy = np.array(cam.params) * s
        D = np.zeros((H, W), np.float32); D[y0:y1, x0:x1] = z[k].astype(np.float32)
        M = cv2.resize(cv2.imread(os.path.join(IMG, im.name), -1)[..., 3], (int(W), int(H)))
        M = cv2.erode((M > 128).astype(np.uint8), np.ones((7, 7), np.uint8)); D[M == 0] = 0; D[D > 20] = 0
        ys, xs = np.nonzero(D > 0); d = D[ys, xs]; Xc = np.c_[(xs - cx) / fx * d, (ys - cy) / fy * d, d]
        Tm = im.cam_from_world().matrix(); Xw = (Xc - Tm[:, 3]) @ Tm[:, :3]; Pm = (Xw - c0) @ Ax.T * mm
        pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Pm)).voxel_down_sample(0.5)
        pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=2.0, max_nn=30)); pc.orient_normals_towards_camera_location(((Tm[:, :3].T @ -Tm[:, 3]) - c0) @ Ax.T * mm)
        clouds.append(pc); names.append(k)
def disagreement():
    out = []
    for i, pc in enumerate(clouds):
        rest = o3d.geometry.PointCloud()
        for j, q in enumerate(clouds):
            if j != i: rest += q
        dd = np.asarray(pc.compute_point_cloud_distance(rest.voxel_down_sample(0.5)))
        out.append(np.median(dd))
    return np.array(out)
d0 = disagreement(); print('median distance to the other photos, mm: median %.2f worst %.2f' % (np.median(d0), d0.max()), flush=True)
moves = {n: [] for n in names}
for r in range(ROUNDS):
    for i, pc in enumerate(clouds):
        rest = o3d.geometry.PointCloud()
        for j, q in enumerate(clouds):
            if j != i: rest += q
        rest = rest.voxel_down_sample(0.5); rest.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=2.0, max_nn=30))
        reg = o3d.pipelines.registration.registration_icp(pc, rest, 2.0, np.eye(4), o3d.pipelines.registration.TransformationEstimationPointToPlane(),
                                                          o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=30))
        pc.transform(reg.transformation); moves[names[i]].append(reg.transformation.tolist())
    d1 = disagreement(); print('round', r + 1, 'median %.2f worst %.2f' % (np.median(d1), d1.max()), flush=True)
allp = o3d.geometry.PointCloud()
for pc in clouds: allp += pc
o3d.io.write_point_cloud(OUT, allp)
json.dump(dict(names=names, before_mm=d0.round(3).tolist(), after_mm=d1.round(3).tolist(), transforms=moves), open(OUT + '.json', 'w'))
print({n: round(float(a), 2) for n, a in zip(names, d0)})
print({n: round(float(a), 2) for n, a in zip(names, d1)})
