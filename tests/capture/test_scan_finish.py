"""Photo-checked scan finishing (engine/gen3d/scan_finish.py) on a made-up scene like the 2026-12-10 centrepiece: a
white ball (the vase) with thin green blades (needles) sticking out, and between two blades a pale membrane that is
not really there (the webbing Poisson made between needles), in a room with a varied wall. The photos are rendered from
the true scene (no membrane). The finished model must lose the membrane, keep the blades, and colour them green, not
pale. Needs numpy, scipy, opencv-python-headless, open3d. Run: python3 tests/capture/test_scan_finish.py
"""
import os, sys, json, tempfile
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine', 'gen3d'))
import scan_finish as sf, mesh_smooth_fill as msf
import open3d as o3d

D = tempfile.mkdtemp(prefix='mf-finish-'); os.makedirs(D + '/photos')


def box(c, s, col):
    m = o3d.geometry.TriangleMesh.create_box(*s); m.translate(np.asarray(c) - np.asarray(s) / 2)
    m = m.subdivide_midpoint(3)
    return np.asarray(m.vertices), np.asarray(m.triangles), np.tile(col, (len(m.vertices), 1))


def join(parts):
    V, F, C, n = [], [], [], 0
    for v, f, c in parts:
        V.append(v); F.append(f + n); C.append(c); n += len(v)
    return np.vstack(V), np.vstack(F), np.vstack(C).astype(float)


ball = o3d.geometry.TriangleMesh.create_sphere(0.15, 150)   # >32767 points seen in one photo (cv2.remap row limit); ball.translate([0, 0.15, 0])
vase = (np.asarray(ball.vertices), np.asarray(ball.triangles), np.tile([0.92, 0.9, 0.86], (len(ball.vertices), 1)))
green = [0.12, 0.35, 0.14]
blades = [box([x, 0.42, 0.0], [0.012, 0.22, 0.012], green) for x in (-0.06, 0.06)]
membrane = box([0, 0.42, 0.0], [0.108, 0.2, 0.004], [0.85, 0.85, 0.8])          # webbing between the blades (not real)
V, F, C = join([vase] + blades + [membrane])
real = join([vase] + blades)
# the room: a cylinder wall with stripes of different colours (what shows through the gap differs from photo to photo)
wall = o3d.geometry.TriangleMesh.create_cylinder(3.0, 3.0, 120, 4); wall.rotate(o3d.geometry.get_rotation_matrix_from_xyz([np.pi / 2, 0, 0]), [0, 0, 0])
wall.translate([0, 1.2, 0]); Wv = np.asarray(wall.vertices); ang = np.arctan2(Wv[:, 2], Wv[:, 0])
pal = np.array([[0.9, 0.88, 0.82], [0.1, 0.1, 0.1], [0.55, 0.35, 0.2], [0.85, 0.85, 0.9], [0.2, 0.25, 0.4]])
Wc = pal[((ang + np.pi) / (2 * np.pi) * 10).astype(int) % 5]
floor = box([0, -0.01, 0], [6, 0.02, 6], [0.5, 0.4, 0.3])
fl = o3d.geometry.TriangleMesh.create_box(6, 0.02, 6).translate([-3, -0.02, -3]).subdivide_midpoint(9)   # a wood table: grain
Fv = np.asarray(fl.vertices); grain = 0.5 + 0.5 * np.sin(Fv[:, 0] * 60 + 3 * np.sin(Fv[:, 2] * 9))
floor = (Fv, np.asarray(fl.triangles), np.c_[0.35 + 0.3 * grain, 0.25 + 0.2 * grain, 0.15 + 0.1 * grain])
scene_V, scene_F, scene_C = join([real[:3] if False else real, (Wv, np.asarray(wall.triangles), Wc), floor])

Wd, Hh, f = 960, 720, 800.
cams = []
for ring, hgt in enumerate((0.55, 0.9)):
    for a in range(0, 360, 15):
        th = np.radians(a + 7 * ring); c = np.array([0.9 * np.cos(th), hgt, 0.9 * np.sin(th)])
        fwd = np.array([0, 0.3, 0]) - c; fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); down = np.cross(fwd, right)
        R = np.array([right, down, fwd]); t = -R @ c
        name = 'photo_%d_%03d.jpg' % (ring, a)
        cams.append({'name': name, 'model': 'PINHOLE', 'w': Wd, 'h': Hh, 'params': [f, f, Wd / 2, Hh / 2], 'R': R.ravel().tolist(), 't': t.tolist()})
# render the photos from the true scene (ray casting, with a mild exposure change per photo)
sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(o3d.core.Tensor(scene_V.astype(np.float32)), o3d.core.Tensor(scene_F.astype(np.uint32)))
ys, xs = np.mgrid[0:Hh, 0:Wd]
rng = np.random.default_rng(3)
for cam in cams:
    R = np.array(cam['R']).reshape(3, 3); t = np.array(cam['t']); c = -R.T @ t
    d = np.stack([(xs + 0.5 - Wd / 2) / f, (ys + 0.5 - Hh / 2) / f, np.ones_like(xs, float)], -1) @ R
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    r = sc.cast_rays(o3d.core.Tensor(np.concatenate([np.broadcast_to(c, d.shape), d], 2).reshape(-1, 6).astype(np.float32)))
    pid = r['primitive_ids'].numpy(); uv = r['primitive_uvs'].numpy(); hit = pid != sc.INVALID_ID
    img = np.zeros((len(pid), 3)); p = pid[hit]
    img[hit] = scene_C[scene_F[p, 0]] * (1 - uv[hit].sum(1))[:, None] + scene_C[scene_F[p, 1]] * uv[hit, :1] + scene_C[scene_F[p, 2]] * uv[hit, 1:]
    img *= rng.uniform(0.85, 1.15)
    cv2.imwrite(D + '/photos/' + cam['name'], (np.clip(img.reshape(Hh, Wd, 3), 0, 1)[:, :, ::-1] * 255).astype(np.uint8))

meta = {'cameras_model_frame': cams, 'scale_by': 'marker'}
Vo, Fo, No, Co, rep = sf.finish(V, F, C, D + '/photos', meta, {}, D + '/work')
print(json.dumps({k: rep[k] for k in ('quality', 'complete', 'fog_faces_removed', 'cameras')}, indent=1))
cent = Vo[Fo].mean(1)
in_gap = (np.abs(cent[:, 0]) < 0.04) & (np.abs(cent[:, 1] - 0.42) < 0.08)
on_blade = (np.abs(np.abs(cent[:, 0]) - 0.06) < 0.007) & (np.abs(cent[:, 1] - 0.42) < 0.09)
print('membrane faces left', int(in_gap.sum()), 'blade faces', int(on_blade.sum()))
m0 = ((np.abs(V[F].mean(1)[:, 0]) < 0.04) & (np.abs(V[F].mean(1)[:, 1] - 0.42) < 0.08)).sum()
assert in_gap.sum() < 0.35 * m0, ('the membrane (fog) must be (mostly) removed', int(in_gap.sum()), int(m0))
bl0 = ((np.abs(np.abs(V[F].mean(1)[:, 0]) - 0.06) < 0.007) & (np.abs(V[F].mean(1)[:, 1] - 0.42) < 0.09)).sum()
assert on_blade.sum() > 0.8 * bl0, ('the blades must stay', int(on_blade.sum()), int(bl0))
bv = np.unique(Fo[on_blade]); g = np.median(Co[bv], 0)
print('blade colour', g.round(2))
assert g[1] > g[0] + 0.1 and g[1] > g[2] + 0.1 and g.mean() < 0.4, 'blades must be green, not pale'
assert rep['quality']['photo_check'] and rep['quality']['thin_kept_pct'] >= 85
sf.preview_sheet(D + '/previews.jpg', (V, F, C), (Vo, Fo, Co))
assert os.path.getsize(D + '/previews.jpg') > 10000
print('ok', D)

# 2026-12-10 Dr Pepper bottle: the table under an object comes along as a flat round patch; it goes, the bottle stays
cyl = o3d.geometry.TriangleMesh.create_cylinder(0.035, 0.24, 40, 20).rotate(o3d.geometry.get_rotation_matrix_from_xyz([np.pi / 2, 0, 0]), [0, 0, 0]).translate([0, 0.12, 0])
disk = o3d.geometry.TriangleMesh.create_box(0.4, 0.003, 0.4).translate([-0.2, 0, -0.2]).subdivide_midpoint(4)
mb = cyl + disk; Vb, Fb = np.asarray(mb.vertices), np.asarray(mb.triangles)
V3, F3, C3, fr = sf.remove_floor(Vb, Fb, np.ones_like(Vb))
print('floor', fr, np.ptp(V3, 0).round(3))
assert fr['faces'] > 0 and np.ptp(V3, 0)[0] < 0.12 and abs(np.ptp(V3, 0)[1] - 0.24) < 0.01, 'table patch removed, bottle kept'
print('ok (table patch removed)')
