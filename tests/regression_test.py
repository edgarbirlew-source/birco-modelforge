"""Regression gate, defect statuses, coincident surfaces and fold-safe moves: planted cases on small synthetic scenes
(boxes and sheets in metres, y up). No vehicle file is needed.
usage: python tests/regression_test.py [out.json]"""
import sys, os, json, tempfile
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine', 'hardsurface'))
from engine.apprentice import rules as R, geom, regression as G
from engine.apprentice.geom import Part
from deform import displace, FOLD_DEG
from interface import give_way, give_behind
from features import tunnel, foot, raise_panel

results = []
def ok(name, cond, detail=''):
    results.append(dict(name=name, status='PASS' if cond else 'FAIL', detail=str(detail)[:300])); print('PASS' if cond else 'FAIL', name, detail)


def sheet(w=0.6, h=0.1, n=40, tilt=8.0):
    """a shallow sloped panel (like a roof edge or cowl, running mostly along z) as a welded grid"""
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(0, h, n))
    V = np.c_[x.ravel(), y.ravel(), tilt * y.ravel()]
    F = []
    for i in range(n - 1):
        for j in range(n - 1):
            a = i * n + j; F += [[a, a + 1, a + n], [a + 1, a + n + 1, a + n]]
    return trimesh.Trimesh(V, np.array(F), process=False)


def folds(m0, V1):
    adj = m0.face_adjacency
    def ang(V):
        n = trimesh.Trimesh(V, m0.faces, process=False).face_normals
        return np.degrees(np.arccos(np.clip((n[adj[:, 0]] * n[adj[:, 1]]).sum(1), -1, 1)))
    a0, a1 = ang(m0.vertices), ang(V1)
    return int(((a1 > FOLD_DEG) & (a1 > a0 + 1)).sum())


# 1. a steep ramp in the move folds a sloped panel (the C6 windshield mechanism); the fold-safe move does not
m = sheet(); V = np.asarray(m.vertices)
s = np.clip((V[:, 1] - 0.05) / 0.004, 0, 1); D = np.zeros_like(V); D[:, 2] = -0.12 * s   # the move ramps in across one row
naive = folds(m, V + D)
safe, lg = displace(m, D)
ok('a steep ramp folds the panel when applied naively', naive > 0, f'{naive} folded edges')
ok('fold-safe move leaves no new fold', folds(m, np.asarray(safe.vertices)) == 0, lg)
far = V[:, 1] > 0.08
ok('fold-safe move keeps the large-scale move where the field is smooth',
   np.abs(np.asarray(safe.vertices)[far] - (V + D)[far]).max() < 0.005, round(float(np.abs(np.asarray(safe.vertices)[far] - (V + D)[far]).max()), 4))
pin = (np.abs(V[:, 1] - 0.06) < 0.004) & (np.abs(V[:, 0]) < 0.03)
safe_p, _ = displace(m, D, pinned=pin)
ok('pinned vertices keep their full move', np.allclose(np.asarray(safe_p.vertices)[pin], (V + D)[pin]))

# 2. coincident surfaces (z-fighting) are detected and give_way separates them without adding anything
skin = trimesh.creation.box([0.4, 0.4, 0.4]).subdivide().subdivide().subdivide().subdivide()
glass = trimesh.creation.box([0.2, 0.2, 0.004]).subdivide().subdivide(); glass.apply_translation([0, 0, 0.2 - 0.001])   # paint 1 mm under the glass front
parts = {'skin': Part('skin', skin), 'glass': Part('glass', glass)}
iss = [i for i in R.r017_coincident(parts) if i['severity'] == 'defect']
area0 = sum(i['measure']['area_cm2'] for i in iss)
ok('MF-R017 finds the paint lying on the glass', len(iss) >= 1 and area0 > 100, f'{len(iss)} patches, {area0:.0f} cm2')
w = parts['skin'].welded.copy(); new, lg = give_way(w, glass)
parts['skin'].set_mesh(new)
area1 = sum(i['measure']['area_cm2'] for i in R.r017_coincident(parts) if i['severity'] == 'defect')
ok('give_way moves the skin behind the glass: at least 85% of the patch gone (the faces crossing the glass edge keep a sliver)', area1 <= 0.15 * area0, f'{area0:.0f} -> {area1:.0f} cm2; {lg}')
ok('give_way adds nothing (same vertex and face count)', len(new.vertices) == len(w.vertices) and len(new.faces) == len(w.faces))
ok('MF-R017 is deterministic (same scene, same area)', R.r017_coincident(parts) == R.r017_coincident(parts))

# 2b. a two-layer skin inside a thick glass slab goes behind the whole slab (give_behind)
slab = trimesh.creation.box([0.2, 0.2, 0.008]).subdivide().subdivide(); slab.apply_translation([0, 0, 0.2 - 0.003])   # the skin's front lies inside the 8 mm slab
sk = trimesh.creation.box([0.4, 0.4, 0.4]).subdivide().subdivide().subdivide().subdivide()
parts = {'skin': Part('skin', sk), 'glass': Part('glass', slab)}
a0 = sum(i['measure']['area_cm2'] for i in R.r017_coincident(parts) if i['severity'] == 'defect')
new, lg = give_behind(parts['skin'].welded.copy(), slab, pin=True)
parts['skin'].set_mesh(new)
a1 = sum(i['measure']['area_cm2'] for i in R.r017_coincident(parts) if i['severity'] == 'defect')
zmax = float(new.vertices[(np.abs(new.vertices[:, 0]) < 0.05) & (np.abs(new.vertices[:, 1]) < 0.05)][:, 2].max())
ok('give_behind puts the skin behind the slab (cabin side)', a1 == 0 and zmax < 0.2 - 0.004, f'{a0:.0f} -> {a1:.0f} cm2, skin front z {zmax:.4f}')

# 2c. features built from the host surface (C7 rejection items D, E): a vent on a sloped flank, a pad on a curved door
flank = trimesh.creation.box([0.6, 0.04, 0.6]).subdivide().subdivide(); flank.apply_transform(trimesh.transformations.rotation_matrix(0.4, [0, 0, 1]))
sh, pl = tunnel(flank, (0.0, 0.0), (0.0, -1.0), 0.07, 0.09, lambda s: 0.003 + 0.025 * (1 - s), wall=0.004, n_len=8, n_sec=16, plate_at=0.35, plate_t=0.002)
ok('vent shell on a sloped flank is closed', sh.is_watertight and pl.is_watertight)
sd = trimesh.proximity.signed_distance(flank, sh.vertices)      # > 0: inside the flank
ok('vent wall feet sit on the flank: sunk, never deeper than 4 mm', (sd > 0).sum() >= 2 * 8 and sd.max() < 0.004, f'{int((sd > 0).sum())} sunk, deepest {sd.max() * 1000:.1f} mm')
adj = pl.face_adjacency_angles
ok('vent mesh plate has no folded faces on the slope', (np.degrees(adj) <= 160).all(), round(float(np.degrees(adj).max()), 1))
door = trimesh.creation.cylinder(radius=1.0, height=0.6, sections=96)
pad, lg = foot(door, [1.0, 0.0, 0.0], [1, 0, 0], [0, 0, 1], half_w=0.06, half_h=0.1, thick=0.04, n=10)
inner = pad.vertices[np.linalg.norm(pad.vertices[:, :2], axis=1) < 1.004]
ok('mounting pad is closed and its contact face lies on the curved host (within 2 mm)', pad.is_watertight and len(inner) > 0 and
   np.abs(np.linalg.norm(inner[:, :2], axis=1) - 1.0).max() < 0.002, lg)
hood_p = trimesh.creation.box([1.0, 0.02, 1.0]).subdivide().subdivide().subdivide()
raised, lg = raise_panel(hood_p, lambda V: 0.04 * (np.abs(V[:, 0]) < 0.2))
ok('raise_panel lifts only the top skin and keeps the panel closed', raised.is_watertight and abs(raised.bounds[1][1] - 0.05) < 1e-6 and abs(raised.bounds[0][1] + 0.01) < 1e-6, lg)

# 3. the gate: statuses, regression, exceptions, whole-vehicle measures, unchanged parts
tmp = tempfile.mkdtemp(prefix='regtest_')
def save(parts, path):
    sc = trimesh.Scene()
    for n, p in parts.items(): sc.add_geometry(p.mesh, node_name=n, geom_name=n)
    sc.export(path); return path

base = {'body': Part('body', trimesh.creation.box([1.0, 0.5, 2.0]).subdivide()),
        'trim': Part('trim', trimesh.creation.box([0.1, 0.1, 0.1]).apply_translation([0.7, 0, 0]))}
B = save(base, os.path.join(tmp, 'base.glb'))
reg = dict(asset='synthetic', defects=[
    dict(id='T-D001', title='trim floats', status='FIXED_AWAITING_REVIEW', verified_by=None,
         checks=[dict(what='detached trim', rule='MF-R016', metric='count', max=0, critical=True)]),
    dict(id='T-D002', title='trim floats (verified)', status='VERIFIED', verified_by='cmsg_owner_example',
         checks=[dict(what='detached trim', rule='MF-R016', metric='count', max=0, critical=True)]),
], exceptions=[])
# the base itself has a floating trim; a candidate that seats it passes
seated = dict(base); seated['trim'] = Part('trim', trimesh.creation.box([0.1, 0.1, 0.1]).apply_translation([0.55, 0, 0]))
C1 = save(seated, os.path.join(tmp, 'c1.glb'))
r1 = G.evaluate(C1, register=reg, baseline=B, change=['trim'], addresses=['T-D001'])
st1 = {d['id']: d['status'] for d in r1['defects']}
ok('a passing fix stays FIXED_AWAITING_REVIEW, never VERIFIED by code', st1['T-D001'] == 'FIXED_AWAITING_REVIEW', st1)
ok('only an owner message keeps VERIFIED', st1['T-D002'] == 'VERIFIED', st1)
ok('nothing outside the change set changed', r1['vehicle']['changed_outside_change_set'] == 0, r1['vehicle'])
# a candidate that puts the floating trim back: the claimed fix REGRESSES and the gate blocks
reg2 = json.loads(json.dumps(reg)); reg2['defects'][0]['status'] = st1['T-D001']
r2 = G.evaluate(B, register=reg2, baseline=C1, change=['trim'])
st2 = {d['id']: d['status'] for d in r2['defects']}
ok('a previously fixed defect that returns is REGRESSED', st2['T-D001'] == 'REGRESSED' and st2['T-D002'] == 'REGRESSED', st2)
ok('the gate blocks a regression', r2['gate'] == 'BLOCKED' and any('T-D001' in b for b in r2['blocks']), r2['blocks'][:3])
# an owner exception (with the owner's message id) lets that one defect through, nothing else
reg3 = json.loads(json.dumps(reg2)); reg3['exceptions'] = [dict(id='T-D001', owner_message='cmsg_owner_example')]
r3 = G.evaluate(B, register=reg3, baseline=C1, change=['trim'])
ok('an owner exception lifts only that defect', not any('T-D001' in b for b in r3['blocks']) and any('T-D002' in b for b in r3['blocks']), r3['blocks'][:3])
reg4 = json.loads(json.dumps(reg2)); reg4['exceptions'] = [dict(id='T-D001')]
r4 = G.evaluate(B, register=reg4, baseline=C1, change=['trim'])
ok('an exception without an owner message is ignored', any('T-D001' in b for b in r4['blocks']), r4['blocks'][:2])
# a change outside the declared change set blocks
moved = dict(seated); moved['body'] = Part('body', base['body'].mesh.copy().apply_translation([0, 0.02, 0]))
C5 = save(moved, os.path.join(tmp, 'c5.glb'))
r5 = G.evaluate(C5, register=None, baseline=C1, change=['trim'])
ok('a part changed outside the change set blocks', r5['gate'] == 'BLOCKED' and r5['vehicle']['changed_outside_change_set'] > 0, r5['blocks'][:2])
# a fold made by a naive move raises the knife-edge length and blocks; the fold-safe move of the same field passes it
pan = sheet(); Vp = np.asarray(pan.vertices); s = np.clip((Vp[:, 1] - 0.05) / 0.004, 0, 1); Dp = np.zeros_like(Vp); Dp[:, 2] = -0.12 * s
P0 = {'panel': Part('panel', pan)}; B6 = save(P0, os.path.join(tmp, 'p0.glb'))
Pn = {'panel': Part('panel', trimesh.Trimesh(Vp + Dp, pan.faces, process=False))}; C6n = save(Pn, os.path.join(tmp, 'pn.glb'))
Ps = {'panel': Part('panel', displace(pan, Dp)[0])}; C6s = save(Ps, os.path.join(tmp, 'ps.glb'))
rn = G.evaluate(C6n, baseline=B6, change=['panel']); rs = G.evaluate(C6s, baseline=B6, change=['panel'])
ok('the gate blocks the naive move on knife edges', any('knife_edge' in b for b in rn['blocks']), rn['blocks'][:2])
ok('the fold-safe move does not raise knife edges', not any('knife_edge' in b for b in rs['blocks']), (rs['vehicle']['knife_edge_length_m'], rs['blocks'][:2]))

# 4. code never writes VERIFIED into a register
ok('next_status reaches VERIFIED only through an owner verification', G.next_status('FIXED_AWAITING_REVIEW', True, True, False) != 'VERIFIED'
   and G.next_status('OPEN', True, True, False) == 'FIXED_AWAITING_REVIEW' and G.next_status('OPEN', True, False, False) == 'OPEN')

n_pass = sum(r['status'] == 'PASS' for r in results)
print(f'{n_pass}/{len(results)} passed')
if len(sys.argv) > 1: json.dump(dict(passed=n_pass, total=len(results), results=results), open(sys.argv[1], 'w'), indent=1)
sys.exit(0 if n_pass == len(results) else 1)
