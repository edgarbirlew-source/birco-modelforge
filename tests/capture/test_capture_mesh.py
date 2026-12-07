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
