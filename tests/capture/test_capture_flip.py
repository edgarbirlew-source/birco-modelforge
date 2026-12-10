"""Turned-over second capture (engine/gen3d/gpu/capture_flip.py, 2026-12-10) on a synthetic object: an L-shaped block
with a knob, open underneath in the standing capture (no photo sees the side it stands on) and open on top in the
turned-over one, which is upside down, turned 70 degrees and moved. The merge must find the turn, keep the standing
surface and fill the underside; a capture of something else must NOT be merged. Needs numpy, open3d, scipy.
Run: python3 tests/capture/test_capture_flip.py
"""
import os, sys, tempfile, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine', 'gen3d', 'gpu'))
import open3d as o3d, capture_mesh as cm, capture_flip as cf

def part(w, h, d, at):
    m = o3d.geometry.TriangleMesh.create_box(w, h, d); m.translate(at); return m
obj = part(0.20, 0.06, 0.12, (-0.10, 0, -0.06)) + part(0.06, 0.10, 0.12, (0.04, 0.06, -0.06))
knob = o3d.geometry.TriangleMesh.create_cylinder(0.02, 0.05, 24, 2); knob.rotate(cf._rot((1, 0, 0), 90)); knob.translate((-0.05, 0.085, 0.0))
raw = (obj + knob).subdivide_midpoint(3); raw.compute_vertex_normals()
pts = raw.sample_points_uniformly(120000)          # like a capture: an even skin of measured points, then Poisson
obj = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pts, depth=8)[0]
obj = obj.crop(o3d.geometry.AxisAlignedBoundingBox(np.array([-0.11, -0.005, -0.07]), np.array([0.11, 0.14, 0.07])))
obj.compute_vertex_normals()
V = np.asarray(obj.vertices); col = np.c_[(V[:, 0] + 0.1) * 5, (V[:, 1]) * 6, (V[:, 2] + 0.06) * 7].clip(0, 1) * 255
obj.vertex_colors = o3d.utility.Vector3dVector(col / 255.)

def without(mesh, drop):   # remove the triangles a capture never saw
    m = o3d.geometry.TriangleMesh(mesh); V = np.asarray(m.vertices); F = np.asarray(m.triangles)
    m.remove_triangles_by_mask(drop(V[F].mean(1))); m.remove_unreferenced_vertices(); m.compute_vertex_normals(); return m
D = tempfile.mkdtemp(prefix='mf-flip-')
def save(m, p):
    cm.write_glb(p, np.asarray(m.vertices), np.asarray(m.triangles), np.asarray(m.vertex_normals), np.asarray(m.vertex_colors) * 255)
standing = without(obj, lambda c: c[:, 1] < 0.004)                         # the base is never seen
R = cf._rot((0, 1, 0), 70) @ cf._rot((1, 0, 0), 180)
flipped = o3d.geometry.TriangleMesh(obj); flipped.rotate(R, center=(0, 0, 0)); flipped.translate((0.3, 0.2, -0.1))
flipped = without(flipped, lambda c: c[:, 1] < np.asarray(flipped.vertices)[:, 1].min() + 0.004)   # upside down it rests on the knob's end, which no photo sees
save(standing, D + '/up.glb'); save(flipped, D + '/flip.glb')
job = {'faces': 60000, 'poisson_depth': 9}
rep = cf.merge(D + '/up.glb', D + '/flip.glb', D + '/out.glb', job)
print(rep)
assert rep['merged'], rep
assert rep['overlap'] > 0.5 and rep['fit_mm'] < 2, rep
assert abs(rep['turn_deg'] - cf._angle_deg(np.eye(3), R.T)) < 5, ('turn found', rep['turn_deg'])
Vo, Fo, No, Co = cf.read_glb(D + '/out.glb')
dims = np.ptp(Vo, 0); assert np.allclose(dims, [0.20, 0.135, 0.12], atol=0.01), dims
bottom = Vo[Vo[:, 1] < 0.004]
assert len(bottom) > 200, 'the underside now has surface'
xs, zs = bottom[:, 0], bottom[:, 2]
assert np.ptp(xs) > 0.17 and np.ptp(zs) > 0.1, 'across the whole base'
# the standing surface is kept: every original seen point is close to the result
sc = o3d.t.geometry.RaycastingScene(); out = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(Vo), o3d.utility.Vector3iVector(Fo.astype(np.int32)))
sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(out))
d = sc.compute_distance(o3d.core.Tensor(np.asarray(standing.vertices), dtype=o3d.core.Dtype.Float32)).numpy()
assert np.percentile(d, 95) < 0.0015, np.percentile(d, 95)
# something else (a ball) must not be merged into it
ball = o3d.geometry.TriangleMesh.create_sphere(0.09, 40); ball.compute_vertex_normals(); ball.vertex_colors = o3d.utility.Vector3dVector(np.full((len(ball.vertices), 3), 0.5))
save(ball, D + '/ball.glb')
rep2 = cf.merge(D + '/up.glb', D + '/ball.glb', D + '/out2.glb', job)
print(rep2)
assert not rep2['merged'] and 'why_not' in rep2 and not os.path.exists(D + '/out2.glb')
print('ok turned-over capture: turn found, underside filled, standing surface kept, a different object refused')

# run_both, as pod_colmap calls it: the standing capture as always, then the turned-over one; no sheet = not merged
import shutil
def pod(sheet_up=True, sheet_flip=True, flip_fails=False):
    R0 = tempfile.mkdtemp(prefix='mf-flip-pod-'); JD, OUT = R0 + '/job', R0 + '/out'; os.makedirs(JD + '/img_flip'); os.makedirs(OUT)
    for i in range(14): open(JD + '/img_flip/p%d.jpg' % i, 'w').close()
    def run(job, meta, img_dir=None, tag=''):
        if tag and flip_fails: raise RuntimeError('FEATURELESS: only 3 of 14 photos lined up')
        shutil.copyfile(D + ('/flip.glb' if tag else '/up.glb'), OUT + '/mesh%s.glb' % tag)
        meta.update(scale_by='marker' if (sheet_flip if tag else sheet_up) else 'none', registered=['x'] * 14, capture_mesh={'dims': [0.2, 0.13, 0.12]})
        if not tag: meta['cameras_model_frame'] = [{'name': 'a.jpg', 'R': list(np.eye(3).ravel()), 't': [0.0, 0.0, 1.0]}]
        assert ('front' not in job) if tag else job.get('front') == 'f.jpg'
    meta = {}; cf.run_both(run, {'front': 'f.jpg', 'faces': 60000, 'poisson_depth': 9}, meta, JD, OUT, lambda *a: None)
    return meta, OUT
m, OUT = pod()
assert m['flip']['merged'] and m['flip']['photos'] == 14 and os.path.exists(OUT + '/mesh_standing.glb')
assert np.ptp(cf.read_glb(OUT + '/mesh.glb')[0][:, 1]) > 0.13 and m['capture_mesh']['standing_dims']
assert abs(m['cameras_model_frame'][0]['t'][1] - m['flip']['floor_shift_m']) < 1e-6, 'cameras follow the model when it is set back on the floor'
m, OUT = pod(sheet_flip=False)
assert not m['flip']['merged'] and 'turned-over capture' in m['flip']['why_not'], m['flip']
assert open(OUT + '/mesh.glb', 'rb').read() == open(D + '/up.glb', 'rb').read(), 'standing model kept as it was'
m, OUT = pod(flip_fails=True)
assert not m['flip']['merged'] and 'FEATURELESS' in m['flip']['why_not']
print('ok run_both: merged with sheets; no sheet or a failed second solve keeps the standing model and says why')
