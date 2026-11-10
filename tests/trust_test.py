"""engine.trust: change attribution, stable reference points, geometry lock, independence labels. Synthetic data only
(runs in CI without photos). Run: python tests/trust_test.py"""
import os, sys, json, tempfile
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.trust import camera as C, attribution as A, anchors as AN, lock as L, independence as I
from engine.trust.dist import Surface
ok = []


def t(name, cond, info=''):
    ok.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, info)


def cam(yaw=30, pitch=10, dist=300, f=1500.0):
    a, p = np.radians(yaw), np.radians(pitch)
    Cc = dist * np.array([np.cos(p) * np.cos(a), np.cos(p) * np.sin(a), np.sin(p)]) + [0, 0, 20]
    fwd = -(Cc - [0, 0, 20]); fwd /= np.linalg.norm(fwd); right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    from scipy.spatial.transform import Rotation
    return np.r_[Rotation.from_matrix(np.stack([right, -up, fwd])).as_rotvec(), Cc, np.log(f), 0, 0, 0]


box = trimesh.creation.box((160, 70, 40)); box.apply_translation([0, 0, 20])
V0, F0 = np.asarray(box.vertices), np.asarray(box.faces)
c0 = cam(); c1 = cam(yaw=33)

# 1. attribution: model-only change, camera-only change, nothing changed
V1 = V0 * [1.05, 1, 1]
(aa, ba, ab, bb), _ = C.silhouettes([V0, V1, V0, V1], [F0] * 4, [c0, c0, c0, c0])
t('model swap moves outline, camera swap with same camera does not', (1 - C.iou(aa, ba)) > 0.01 and (1 - C.iou(aa, ab)) == 0)
(aa, ba, ab, bb), _ = C.silhouettes([V0, V0, V0, V0], [F0] * 4, [c0, c0, c1, c1])
t('camera swap moves outline, identical model does not', (1 - C.iou(aa, ab)) > 0.01 and (1 - C.iou(aa, ba)) == 0)
t('verdict: camera', A.verdict(0.0, 0.03, None, 0.02).startswith('camera'))
t('verdict: model', A.verdict(0.04, 0.0, False, 0.02).startswith('model'))
t('verdict: mask when model and camera did not move the outline', A.verdict(0.0, 0.0, True, 0.02).startswith('photo mask'))
t('verdict: unrecorded mask still blamed when nothing else moved', A.verdict(0.0, 0.0, None, 0.02).startswith('photo mask'))
t('verdict: no change', A.verdict(0.0, 0.0, False, 0.0) == 'no change')
t('camera drift px on fixed points is 0 for the same camera and >0 otherwise',
  C.reproject_px(A.ref_points(V0), c0, c0).max() == 0 and C.reproject_px(A.ref_points(V0), c0, c1).max() > 1)

# exact Shapley split: score = 0.5 m + 0.3 c + 0.2 k + 0.1 m*c
sh = A.shapley3(lambda m, c, k: 0.5 * m + 0.3 * c + 0.2 * k + 0.1 * m * c)
t('Shapley split sums to the total change', abs(sum(sh.values()) - 1.1) < 1e-12, sh)
t('Shapley split shares the interaction equally', abs(sh['model'] - 0.55) < 1e-12 and abs(sh['camera'] - 0.35) < 1e-12 and abs(sh['mask'] - 0.2) < 1e-12)

# 2. exact surface distance
S = Surface(box); P = np.array([[0, 0, 45.0], [0, 0, 20.0], [100, 0, 20]])
t('exact point-to-surface distance', np.allclose(S.dist(P), [5, 20, 20], atol=1e-6), S.dist(P))

# 3. anchors + lock on a two-part GLB
d = tempfile.mkdtemp()
def glb(path, hood_dz=0.0, body_dz=0.0):
    sc = trimesh.Scene()
    b = trimesh.creation.box((4, 2, 1)); b.apply_translation([0, 0.5 + body_dz, 0]); sc.add_geometry(b, node_name='body', geom_name='body')
    h = trimesh.creation.box((1, 0.1, 1.8)); h.apply_translation([1.5, 1.05 + hood_dz, 0]); sc.add_geometry(h, node_name='hood', geom_name='hood')
    sc.export(path); return path
g0, g1, g2 = glb(f'{d}/a.glb'), glb(f'{d}/b.glb', hood_dz=0.05), glb(f'{d}/c.glb', hood_dz=0.05, body_dz=0.01)
anc = AN.record(g0, per_part=10, tol_mm=1)
r = AN.check(anc, g1, scope=['hood*'])
t('anchors: edit inside scope passes, scoped points reported', r['pass_'] and r['moved_parts'].get('hood', {}).get('moved', 0) > 0, r['failing'])
r = AN.check(anc, g2, scope=['hood*'])
t('anchors: accepted body moved 10 mm outside scope fails', not r['pass_'] and 'body' in r['moved_parts'], r['failing'])
t('lock: hood-only edit leaves the body hash-identical', L.check_parts(g0, g1, ['hood*'])['pass_'])
r = L.check_parts(g0, g2, ['hood*'])
t('lock: body change outside scope is caught', not r['pass_'] and r['changed_outside_scope'][0]['part'] == 'body', r['changed_outside_scope'])

# vertex-level lock: a local refit cannot drift the rest of the accepted surface
sph = trimesh.creation.icosphere(4); Va = np.asarray(sph.vertices)
noise = np.random.default_rng(0).normal(0, 0.02, Va.shape); Ve = Va + noise
ed = L.region_mask(Va, boxes=[((0.5, -1, -1), (1, 1, 1))])
Vf = L.enforce(Va, Ve, ed, band=0.2)
chk = L.check_vertices(Va, Vf, ed, band=0.2)
t('enforce: vertices outside the edit region + band are restored exactly', chk['pass_'] and chk['max_move_locked'] == 0, chk)
t('enforce: the edit region keeps its edit', np.allclose(Vf[ed], Ve[ed]))
t('check_vertices catches an unprotected edit', not L.check_vertices(Va, Ve, ed, band=0.2)['pass_'])

# 4. independence labels
g = dict(contour=[dict(photo='a', role='fitted'), dict(photo='b', role='holdout')])
lab = I.annotate(g, asset='__none__')
t('fitted photo = development, hold-out = development_holdout, nothing independent without a sealed set',
  [x['independence'] for x in lab['contour']] == ['development', 'development_holdout'] and lab['independence']['independent_photos'] == 0)
t('summary line says not independent', 'Not an independent test' in I.summary_line(g, '__none__'))

print(f'{sum(ok)}/{len(ok)} pass'); sys.exit(0 if all(ok) else 1)
