"""GT40 candidate G5 tests ("real": structure, thickness, real parts, working lamps).

    python tests/gt40_g5_test.py [RUN_DIR]

Part A (always, no photos needed): rebuilds G5 from body2 + the committed G4 livery layout: every geometry gate
(closed solids, overlaps, floating pieces, orphans, glass apart, A-pillar width, roof on pillars, pocket depth, LOD
budget), symmetry, measurements, the parts library on other sizes (wheels / brakes / suspension for different tyres,
a lamp in a different bucket), and the exported GLB (clear coat with orange peel, glass, lamp circuits, mesh).
Part B (with a run of recon/gt40_body/run5.py + photoreal.py): the run's gate report and the photoreal match gate.
"""
import json, os, sys, tempfile
import numpy as np, trimesh
import manifold3d as mf
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from recon.gt40_body import body2, livery4 as L4, owner as OW, run4, run5, uv4, build5 as B5, gates5 as G5, export5 as X5
from recon.parts import running as RN, lamps as LP

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:400]}); print('PASS' if cond else 'FAIL', name, detail)

fx = json.load(open(os.path.join(ROOT, 'fixtures/gt40/g4_livery_layout.json')))
pal = {k: tuple(v) for k, v in fx['palette'].items()}; meas = fx['layout']
spec, _ = OW.merge(None); tw = OW.template_wheel_specs_for(spec); ws = OW.wheel_specs(spec)
b = body2.Body2(cab=body2.CAB5, crease=run4.CREASE, wheel_specs=tw); b.g3 = True; b.g4 = True; b.wheel_specs = ws; b.stripe_half_width = meas['stripe_half_width_in']
A = B5.Assembly(b, log=lambda s: None)
L = {lod: A.build(lod) for lod in (2, 1, 0)}; P = L[0]
counts = {k: sum(len(v['mesh'].faces) for v in Q.values()) for k, Q in L.items()}; names = {k: list(Q) for k, Q in L.items()}
for i, g in enumerate(G5.all_geometry(A, P, counts, names)):
    det = g['rows'] if g['gate'].startswith('A-pillar') else {k: v for k, v in g.items() if k not in ('gate', 'pass', 'defined_seams_touching', 'rows')}
    ok(f'A{i + 1} {g["gate"]}', g['pass'], det)
wm = {k[6:]: v['mesh'] for k, v in P.items() if v['kind'] == 'wheel'}
g = G5.symmetry(P['body']['mesh'], wm); ok('A12 left/right symmetric', g['pass'], g['mirror_to_surface_in'])
bt = P['body']['mesh']; lab = np.asarray(P['body']['labels'])
mir = np.unique(bt.faces[np.isin(lab, [B5.LID5['mirror'], B5.LID5['mirror_glass']])]); keep = np.setdiff1d(np.arange(len(bt.vertices)), mir)
g = run4.measurements(dict(spec, height=body2.ROOF5), bt, {'body': bt.vertices[keep]}, wm); ok('A13 measurements within 3% of the spec', g['pass'], {k: v['diff_pct'] for k, v in g['rows'].items()})
ok('A14 parts present: glass + seals, 3 lamp assemblies, mesh, slats, tips, brakes, suspension, cabin, underbody',
   all(any(k.startswith(p) for k in P) for p in ('glass_windshield', 'glass_side_glass', 'glass_windshield_seal', 'headlamp_cover', 'headlamp_reflector', 'headlamp_bulb',
                                                 'driving_lamp_lens', 'taillight_red', 'taillight_turn', 'mesh_', 'slats_', 'exhaust_tips', 'caliper_', 'upright_',
                                                 'wishbones_', 'coilover_', 'halfshaft_', 'cabin_seats', 'cabin_dash', 'cabin_gauges', 'cabin_steering',
                                                 'cabin_shifter', 'cabin_rollbar', 'transaxle', 'exhaust_under')), len(P))

# A15-A16 parts library on other sizes: a different wheel (17 in rim, 27 in tyre, 11 in wide) and a lamp in a smaller bucket
def man(t):
    t = t.copy(); t.merge_vertices(); return mf.Manifold(mf.Mesh(vert_properties=t.vertices.astype(np.float32), tri_verts=t.faces.astype(np.uint32)))
rows = {}
for nm, sp in (('gt40_front', ws['FL']), ('17in_rim_27in_tyre', dict(ws['FL'], rim_d=17.0, od=27.0, width=11.0)), ('13in_rim_22in_tyre', dict(ws['RL'], rim_d=13.0, od=22.0, width=7.0))):
    w_, _ = RN.wheel(sp, 24); W_ = man(w_); cr = RN.corner(sp, lambda x: 12.0, driven=True)
    gaps = {k: round(float(W_.min_gap(man(m), 1.0)), 3) for k, (m, _) in cr.items() if k != 'halfshaft'}
    over = sum((W_ ^ man(m)).volume() for k, (m, _) in cr.items())
    d = RN.dims(sp); rows[nm] = dict(disc_r=round(d['r_disc'], 2), gaps=gaps, overlap_in3=round(over, 5))
ok('A15 parts library: wheels, discs, calipers, uprights and suspension resize to any tyre and stay clear (no overlap)',
   all(r['overlap_in3'] < 1e-6 and min(r['gaps'].values()) >= 0.04 for r in rows.values()) and len({r['disc_r'] for r in rows.values()}) == 3, rows)
core = mf.Manifold.cylinder(height=5.0, radius_low=1.6, circular_segments=32)
refl, bulb = LP.reflector_bulb(np.zeros(3), np.array([0, 0, 1.0]), 1.5, 0.06, 4.0, core)
ok('A16 parts library: a lamp built in a smaller bucket (1.6 in) fits it, bulb clear of the reflector',
   not refl.is_empty() and not bulb.is_empty() and refl.min_gap(bulb, 1.0) >= 0.04 and (refl - core).volume() < 1e-6, round(float(refl.min_gap(bulb, 1.0)), 3))

# A17-A18 exported GLB on a small atlas
lay = uv4.Layout(b, 512)
base, H, M, mask, metric, lay = L4.render(b, meas, pal, out_size=512, log=lambda s: None, layout=lay, g5=True)
mp = {'base': Image.fromarray(base), 'normal': Image.fromarray(L4.normal_map(H, metric)), 'orm': Image.fromarray(L4.orm_map(H, M))}
tb, tn, to = L4.tyre_maps(256)
tmp = os.path.join(tempfile.mkdtemp(), 'g5.glb')
X5.export(tmp, b, P, mp, tuple(Image.fromarray(x) for x in (tb, tn, to)), lay, A.ds.V, A.ds.ST)
g = run5.details_gate(tmp); ok('A17 every G5 part and material in the GLB', g['pass'], [k for k, v in g['rows'].items() if not v])
ok('A18 exported LOD0 under 100k triangles', run5.tri_count(tmp) < 100000, run5.tri_count(tmp))
ok('A19 no painted-on stand-ins in the G5 maps (seals, vents, grilles, lamps are geometry)', not np.isin(M, [1, 3, 4, 6]).any(), sorted(int(i) for i in np.unique(M)))

if len(sys.argv) > 1:
    rep = json.load(open(os.path.join(sys.argv[1], 'gates_G5.json')))
    ok('B1 all G5 gates pass in the run report', rep['all_gates_pass'], [g['gate'] for g in rep['gates'] if not g['pass']])
    pr = json.load(open(os.path.join(sys.argv[1], 'photoreal_gate.json')))
    ok('B2 photoreal match: paint colour within dE2000 6 of all 8 photos', all(r['colour_pass'] for r in pr['rows']) and len(pr['rows']) == 8,
       [(r['photo'][13:-4], r['paint_dE2000']) for r in pr['rows']])
    ok('B3 photoreal match: paint shine >= 60 % of the photo, with highlights', all(r['shine_pass'] for r in pr['rows']),
       [(r['photo'][13:-4], r['render_paint']['gloss_index'], r['photo_paint']['gloss_index']) for r in pr['rows']])

print(f"{sum(r['pass'] for r in results)}/{len(results)} pass")
if len(sys.argv) > 1: json.dump(results, open(os.path.join(sys.argv[1], 'tests_gt40_g5.json'), 'w'), indent=1)
sys.exit(0 if all(r['pass'] for r in results) else 1)
