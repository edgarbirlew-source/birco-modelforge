# Bring the GPU run's fused points into the v3 millimetre frame (same quarter scale), so every later step is shared.
# The GPU solve and the v3 solve share photos; their camera centres give the similarity transform (Umeyama).
import numpy as np, pycolmap, json, sys, os, open3d as o3d
S, G, OUTW, TAG = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]   # v3 dir, unpacked GPU out dir, new work dir, build|all
os.makedirs(OUTW, exist_ok=True)
old = pycolmap.Reconstruction(S + '/sparse/0'); new = pycolmap.Reconstruction(G + '/dense_sparse')
co = {i.name: i.projection_center() for i in old.images.values()}
cn = {i.name: i.projection_center() for i in new.images.values()}
common = sorted(set(co) & set(cn))
A = np.array([cn[n] for n in common]); B = np.array([co[n] for n in common])
def umeyama(A, B):
    ma, mb = A.mean(0), B.mean(0); a, b = A - ma, B - mb
    U, s, Vt = np.linalg.svd(b.T @ a / len(A)); d = np.sign(np.linalg.det(U @ Vt)); Dm = np.diag([1, 1, d])
    R = U @ Dm @ Vt; sc = (s * np.diag(Dm)).sum() / (a ** 2).sum() * len(A); t = mb - sc * R @ ma
    return sc, R, t
sc, R, t = umeyama(A, B)
fr = json.load(open(S + '/frame.json')); c0 = np.array(fr['origin']); Ax = np.array(fr['axes']); mm = fr['mm_per_unit']
res = np.linalg.norm((sc * A @ R.T + t) - B, axis=1) * mm
print('common photos', len(common), 'camera centre misfit mm: median %.2f max %.2f' % (np.median(res), res.max()),
      dict(zip([n[:3] for n in common], res.round(1))))
z = np.load(G + '/fused_%s.npz' % TAG)
P = z['P'].astype(np.float64); N = z['N'].astype(np.float64) / 127.; C = z['C'] / 255.
Pw = sc * P @ R.T + t; Pmm = (Pw - c0) @ Ax.T * mm; Nmm = (N @ R.T) @ Ax.T
pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Pmm)); pc.normals = o3d.utility.Vector3dVector(Nmm)
pc.colors = o3d.utility.Vector3dVector(C)
o3d.io.write_point_cloud(OUTW + '/fused_mm.ply', pc)
json.dump(dict(common=common, misfit_mm_median=float(np.median(res)), misfit_mm_max=float(res.max()), scale=float(sc),
               points=int(len(P)), points_total=int(z['n_total']),
               bbox_mm=(np.percentile(Pmm, 99.5, 0) - np.percentile(Pmm, 0.5, 0)).round(1).tolist()),
          open(OUTW + '/align.json', 'w'), indent=1)
print('points', len(P), 'of', int(z['n_total']), 'bbox p0.5-99.5 mm', (np.percentile(Pmm, 99.5, 0) - np.percentile(Pmm, 0.5, 0)).round(1))
