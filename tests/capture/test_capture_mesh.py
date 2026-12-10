"""Fine capture build, surface step (engine/gen3d/gpu/capture_mesh.py) on a synthetic scene: 48 phone cameras round a
0.4 x 1.2 m cylinder, the printed size sheet A on the floor (drawn into each photo through its camera), the world at an
unknown scale and turn. Checks the true size, the floor, the front and the GLB. Needs numpy, opencv-python-headless,
pycolmap, open3d, scipy. Run: python3 tests/capture/test_capture_mesh.py
"""
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine', 'gen3d', 'gpu'))
import capture_mesh as cm, pycolmap
from scipy.spatial.transform import Rotation as Rot
import tempfile; D = tempfile.mkdtemp(prefix='mf-capture-'); os.makedirs(D + '/sparse', exist_ok=True); os.makedirs(D + '/images', exist_ok=True)
k = 2.5; Rw = Rot.from_euler('xyz', [30, -50, 70], degrees=True).as_matrix(); tw = np.array([3., -1., 2.])
toW = lambda X: (Rw @ (np.atleast_2d(X) * k).T).T + tw
Wd, Hh, f = 1920, 1080, 1200.
pxmm = 10.   # the printed sheet A drawn at 10 px/mm from the same layout as host/public/capture/marker.html
sheet = np.full((2500, 1800), 255, np.uint8)
for mid in range(4):
    _, sp = cm.sheet_points(mid); x0, y0 = int(round((sp[0, 0] * 1000 + 90) * pxmm)), int(round((sp[0, 1] * 1000 + 125) * pxmm))
    sheet[y0:y0 + 700, x0:x0 + 700] = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), mid, 700)
def sheet_metric(u, v):   # sheet image px -> metric world point on the floor
    x, y = u / pxmm - 90, v / pxmm - 125
    return np.array([0.5 + x / 1000, 0, 0.3 + y / 1000])
imgs, cams = [], []
for ring, hgt in enumerate((1.0, 1.6)):
    for a in range(0, 360, 15):
        th = np.radians(a); c = np.array([1.8 * np.cos(th), hgt, 1.8 * np.sin(th)])
        fwd = np.array([0, 0.5, 0]) - c; fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); down = np.cross(fwd, right)
        Rm = np.array([right, down, fwd])        # metric world -> cam
        # world: X_w = Rw k X_m + tw  => X_m = Rw^T (X_w - tw)/k ; cam = Rm (X_m - c) * k (keep units consistent in world units)
        R = Rm @ Rw.T; t = -R @ toW(c)[0]
        name = 'photo_%d_%03d.jpg' % (ring, a); imgs.append((name, R, t)); cams.append(c)
        K = np.array([[f, 0, Wd / 2], [0, f, Hh / 2], [0, 0, 1]])
        src = np.float32([[0, 0], [sheet.shape[1], 0], [sheet.shape[1], sheet.shape[0]], [0, sheet.shape[0]]])
        dst = []
        for u, v in src:
            x = K @ (R @ toW(sheet_metric(u, v))[0] + t); dst.append(x[:2] / x[2])
        Hm = cv2.getPerspectiveTransform(src, np.float32(dst))
        im = cv2.warpPerspective(sheet, Hm, (Wd, Hh), borderValue=110)
        cv2.imwrite(D + '/images/' + name, im)
open(D + '/sparse/cameras.txt', 'w').write('1 PINHOLE %d %d %f %f %f %f\n' % (Wd, Hh, f, f, Wd / 2, Hh / 2))
L = []
for i, (n, R, t) in enumerate(imgs):
    q = Rot.from_matrix(R).as_quat()   # x y z w
    L.append('%d %f %f %f %f %f %f %f 1 %s\n' % (i + 1, q[3], q[0], q[1], q[2], *t, n))
open(D + '/sparse/images.txt', 'w').write(''.join(L)); open(D + '/sparse/points3D.txt', 'w').write('')
rec = pycolmap.Reconstruction(D + '/sparse')
rng = np.random.default_rng(1)
n = 300000; th = rng.uniform(0, 2 * np.pi, n); y = rng.uniform(0, 1.2, n)
P = np.c_[0.2 * np.cos(th), y, 0.2 * np.sin(th)]; N = np.c_[np.cos(th), 0 * th, np.sin(th)]
r = 0.2 * np.sqrt(rng.uniform(0, 1, 40000)); t2 = rng.uniform(0, 2 * np.pi, 40000)
P = np.r_[P, np.c_[r * np.cos(t2), np.full(40000, 1.2), r * np.sin(t2)]]; N = np.r_[N, np.tile([0, 1, 0], (40000, 1))]
fl = rng.uniform(-1, 1, (60000, 2)); P = np.r_[P, np.c_[fl[:, 0], np.zeros(60000), fl[:, 1]]]; N = np.r_[N, np.tile([0, 1, 0], (60000, 1))]
wall = rng.uniform(0, 2 * np.pi, 30000); P = np.r_[P, np.c_[3 * np.cos(wall), rng.uniform(0, 2, 30000), 3 * np.sin(wall)]]; N = np.r_[N, np.c_[-np.cos(wall), 0 * wall, -np.sin(wall)]]
C = np.where((P[:, 1] > 0.6)[:, None], [200, 40, 40], [40, 40, 200]).astype(np.uint8)
Pw = toW(P).astype(np.float32); Nw = np.clip(np.round((Rw @ N.T).T * 127), -127, 127).astype(np.int8)
meta = {}
cm.finish(rec, (Pw, Nw, C), {'mode': 'person', 'front': 'photo_0_000.jpg', 'faces': 50000}, meta, D + '/mesh.glb', img_dir=D + '/images')
print(json.dumps(meta, indent=1, default=str))
assert meta['scale_by'] == 'marker' and all(abs(a - b) < 0.02 for a, b in zip(meta['capture_mesh']['dims'], [0.4, 1.2, 0.4])), meta['capture_mesh']
sh = cm.find_sheets(rec, D + '/images', sorted(i.name for i in rec.images.values()), log=lambda *a: None)
centre, Rm, mpu, _ = cm.frame(rec, {'front': 'photo_0_000.jpg'}, sh)
sc = ((sh['floor_point'] - centre) @ Rm.T) * mpu
print('units_per_m', sh['units_per_m'], 'sheet centre in model', sc.round(3))
assert abs(sh['units_per_m'] / 2.5 - 1) < 0.01 and abs(sc[0] + 0.3) < 0.01 and abs(sc[2] - 0.5) < 0.01, 'size or front wrong'
print('ok')

# 2026-12-10: the cameras are kept in the model's frame for the CPU finishing step (engine/gen3d/scan_finish.py): the
# top centre of the cylinder, found in the finished GLB, lands on the same pixel as the true point through the solve
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine', 'gen3d'))
import scan_finish, mesh_smooth_fill as msf
Vg, Fg, Cg = msf.read_glb(D + '/mesh.glb')
cams = meta['cameras_model_frame']; assert len(cams) == len(rec.images) > 10, (len(cams), len(rec.images))
topc = np.array([0.0, Vg[:, 1].max(), 0.0])
for cam in cams[::7]:
    im = next(i for i in rec.images.values() if i.name == cam['name']); R, t = cm.cam_pose(im)
    x = np.array([[f, 0, Wd / 2], [0, f, Hh / 2], [0, 0, 1]]) @ (R @ toW([0, 1.2, 0])[0] + t); want = x[:2] / x[2]
    u, v, z = scan_finish.project(cam, topc[None]); got = np.array([u[0], v[0]])
    assert np.linalg.norm(got - want) < 8, (cam['name'], got, want)
print('ok (cameras in the model frame)')

# 2026-12-08 pink slide: an object on the floor whose underside no photo saw (only its top was measured), with a thin
# strap arching over it. Default build (free-space check OFF after the a2 rebuild ate the real strap): the strap and the
# top survive, and no invented surface hangs off it (Poisson's sheets are trimmed: the model is no bigger than it).
m = 200000; u = rng.uniform(0, 2 * np.pi, m); v = np.arccos(rng.uniform(0, 1, m))   # upper half of an ellipsoid
dome = np.c_[0.30 * np.sin(v) * np.cos(u), 0.02 + 0.15 * np.cos(v), 0.12 * np.sin(v) * np.sin(u)]
dn = np.c_[dome[:, 0] / 0.30 ** 2, (dome[:, 1] - 0.02) / 0.15 ** 2, dome[:, 2] / 0.12 ** 2]; dn /= np.linalg.norm(dn, axis=1, keepdims=True)
sa = rng.uniform(0, np.pi, 60000); sw = rng.uniform(-0.03, 0.03, 60000)   # a 6 cm wide strap rising to 0.24 m
strap = np.c_[0.10 * np.cos(sa), 0.02 + 0.22 * np.sin(sa), sw]; strap_n = np.c_[np.cos(sa), np.sin(sa), 0 * sa]
flo = np.c_[fl[:, 0], np.zeros(60000), fl[:, 1]]
enc = lambda N: np.clip(np.round((Rw @ N.T).T * 127), -127, 127).astype(np.int8)
P2 = np.r_[dome, strap, flo]; N2 = np.r_[dn, strap_n, np.tile([0, 1, 0], (60000, 1))]; C2 = np.full((len(P2), 3), 220, np.uint8)
meta2 = {}
cm.finish(rec, (toW(P2).astype(np.float32), enc(N2), C2), {'mode': 'object', 'front': 'photo_0_000.jpg', 'faces': 50000}, meta2, D + '/dome.glb', img_dir=D + '/images', depth_dir=D + '/depth_none')
cmesh = meta2['capture_mesh']; print('dome', json.dumps(cmesh))
assert 'free_space' not in meta2, 'free-space check is off unless asked for'
d = sorted(cmesh['dims'])   # true 0.24 (dome width) x 0.24 (strap top) x 0.60
assert 0.22 < d[0] and d[1] < 0.26 and 0.58 < d[2] < 0.63, cmesh['dims']
print('ok (strap kept, nothing invented)')

# free-space check, asked for: depth maps rendered from the true scene with 1% noise; a smeared fin of points hanging
# off the rim must go, and the dome and floor must stay
os.makedirs(D + '/depth', exist_ok=True)
truth = np.r_[dome, strap, rng.uniform(-1, 1, (400000, 3)) * [1, 0, 1]]
for im in rec.images.values():
    R, t = cm.cam_pose(im); X = toW(truth) @ R.T + t; z = X[:, 2]
    w4, h4 = Wd // 4, Hh // 4
    uu = np.round((f * X[:, 0] / z + Wd / 2) / 4).astype(int); vv = np.round((f * X[:, 1] / z + Hh / 2) / 4).astype(int)
    ok = (z > 0) & (uu >= 0) & (uu < w4) & (vv >= 0) & (vv < h4)
    Dm = np.full((h4, w4), np.inf, np.float32); np.minimum.at(Dm, (vv[ok], uu[ok]), z[ok].astype(np.float32)); Dm[~np.isfinite(Dm)] = 0
    Dm = Dm * rng.normal(1, 0.01, Dm.shape).astype(np.float32)
    with open(D + '/depth/%s.geometric.bin' % im.name, 'wb') as fh:
        fh.write(b'%d&%d&1&' % (w4, h4)); fh.write(np.asfortranarray(Dm.T).astype(np.float32).tobytes(order='F'))
a = rng.uniform(0, 1, 30000); b = rng.uniform(-0.06, 0.06, 30000)
curtain = np.c_[0.32 + 0.10 * a, 0.10 - 0.08 * a, b]
P3 = np.r_[dome, strap, curtain, flo]
keep, info = cm.free_space(toW(P3).astype(np.float64), rec, D + '/depth', log=print)
nd, ns = len(dome), len(strap); gone = ~keep
print('free space (asked for):', info, 'dome', gone[:nd].sum(), 'strap', gone[nd:nd + ns].sum(), 'curtain', gone[nd + ns:nd + ns + 30000].sum())
assert gone[:nd].sum() < 0.005 * nd and gone[nd + ns + 30000:].sum() < 0.005 * len(flo), 'dome or floor removed'
assert gone[nd:nd + ns].sum() < 0.02 * ns, 'strap removed'
print('ok (free-space check, when asked for, keeps the real surface)')

# 2026-12-10 centrepiece: webbing. A fin of points sticking out past the rim (like Poisson's span between needles)
# that the depth maps see straight through: the finished model loses it and keeps the strap and the dome (depth
# support, on by default); the cameras are kept for the CPU finishing step.
mw = rng.uniform(0, 1, (40000, 2)); web = np.c_[0.24 + 0.21 * mw[:, 0], 0.03 + 0.10 * mw[:, 1], np.zeros(40000)]   # grows out of the dome
P4 = np.r_[dome, strap, web, flo]; N4 = np.r_[dn, strap_n, np.tile([0, 0, 1], (40000, 1)), np.tile([0, 1, 0], (60000, 1))]
# real PatchMatch maps are dense: ray-cast the true scene (dome, strap, floor) in world units for each photo
import open3d as o3d
sph = o3d.geometry.TriangleMesh.create_sphere(1.0, 80); SV = np.asarray(sph.vertices) * [0.30, 0.15, 0.12] + [0, 0.02, 0]
ang = np.linspace(0, np.pi, 120); zz_ = np.array([-0.03, 0.03])
RV = np.array([[0.10 * np.cos(q), 0.02 + 0.22 * np.sin(q), z_] for q in ang for z_ in zz_])
RF = np.array([[2 * i, 2 * i + 1, 2 * i + 2] for i in range(119)] + [[2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(119)])
FV = np.array([[-2, 0, -2], [2, 0, -2], [2, 0, 2], [-2, 0, 2]], float); FF = np.array([[0, 1, 2], [0, 2, 3]])
TV = np.r_[SV, RV, FV]; TF = np.r_[np.asarray(sph.triangles), RF + len(SV), FF + len(SV) + len(RV)]
rsc = o3d.t.geometry.RaycastingScene(); rsc.add_triangles(o3d.core.Tensor(toW(TV).astype(np.float32)), o3d.core.Tensor(TF.astype(np.uint32)))
os.makedirs(D + '/depth_dense', exist_ok=True)
w4, h4 = Wd // 4, Hh // 4; yy_, xx_ = np.mgrid[0:h4, 0:w4]
for im in rec.images.values():
    R, t = cm.cam_pose(im); c = -R.T @ t
    dcam = np.stack([((xx_ + 0.5) * 4 - Wd / 2) / f, ((yy_ + 0.5) * 4 - Hh / 2) / f, np.ones(xx_.shape)], -1)
    dw = dcam @ R; nrm = np.linalg.norm(dw, axis=2, keepdims=True)
    hit = rsc.cast_rays(o3d.core.Tensor(np.concatenate([np.broadcast_to(c, dw.shape), dw / nrm], 2).reshape(-1, 6).astype(np.float32)))['t_hit'].numpy().reshape(h4, w4)
    Dd = np.where(np.isfinite(hit), hit / nrm[..., 0], 0).astype(np.float32) * rng.normal(1, 0.003, (h4, w4)).astype(np.float32)
    with open(D + '/depth_dense/%s.geometric.bin' % im.name, 'wb') as fh:
        fh.write(b'%d&%d&1&' % (w4, h4)); fh.write(np.asfortranarray(Dd.T).astype(np.float32).tobytes(order='F'))
meta4 = {}
cm.finish(rec, (toW(P4).astype(np.float32), enc(N4), np.full((len(P4), 3), 220, np.uint8)), {'mode': 'object', 'front': 'photo_0_000.jpg', 'faces': 80000}, meta4, D + '/web.glb', img_dir=D + '/images', depth_dir=D + '/depth_dense')
print('depth support', meta4.get('depth_support'))
Vw, Fw, _ = msf.read_glb(D + '/web.glb'); cw = Vw[Fw].mean(1)
Vd, Fd, _ = msf.read_glb(D + '/dome.glb'); cd = Vd[Fd].mean(1)
inweb = lambda c: (np.abs(c[:, 2]) < 0.01) & (c[:, 0] > 0.35) & (c[:, 1] > 0.04)   # the fin, clear of the dome
onstrap = lambda c: (c[:, 1] > 0.2)
print('web faces left', int(inweb(cw).sum()), 'strap top faces', int(onstrap(cw).sum()), 'vs', int(onstrap(cd).sum()))
assert meta4['depth_support']['faces_removed'] > 0 and inweb(cw).sum() < 0.2 * max(1, (inweb(cw).sum() + meta4['depth_support']['faces_removed'])), 'the web must go'
assert onstrap(cw).sum() > 0.8 * onstrap(cd).sum(), 'the strap must stay'
print('ok (webbing removed by depth support, strap kept)')
