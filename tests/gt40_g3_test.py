"""GT40 candidate G3 tests (clean vector paint, continuous stripe, closed roof, see-through glass, door mirrors).

    python tests/gt40_g3_test.py [RUN_DIR]

Part A (always, no photos needed): rebuilds G3 from body2 + the committed livery layout
(fixtures/gt40/g3_livery_layout.json), runs the geometry gates, and paints a 2048 atlas from the layout to check that
the paint is solid colours only (no baked lighting) and that the stripe runs unbroken from the nose to the tail.
Part B (with a run of recon/gt40_body/run3.py): the run's gate report (silhouettes, 8k decal sharpness, re-lighting).
"""
import json, os, sys
import numpy as np, trimesh
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from recon.gt40_body import body2, build2, gates2, livery3 as L3, regions as RG, build, run3

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

fx = json.load(open(os.path.join(ROOT, 'fixtures/gt40/g3_livery_layout.json')))
pal = {k: tuple(v) for k, v in fx['palette'].items()}; meas = fx['layout']
b = body2.Body2(); b.g3 = True; b.stripe_half_width = meas['stripe_half_width_in']
L = {lod: build2.assemble(b, lod, log=lambda s: None) for lod in (0, 1, 2)}
full, fid, st, P, inner, W = L[0]; Wm = [w[0] for w in W.values()]
g = gates2.holes(full, Wm, inner); ok('A1 no holes (body, wheels, interior)', g['pass'], {k: g[k] for k in ('open_edges', 'non_manifold_edges', 'interior_open_edges')})
g = gates2.floating(full, P, Wm, inner); ok('A2 no floating pieces (mirrors attached)', g['pass'], {k: g[k] for k in ('body_components', 'parts_not_attached', 'interior_components')})
g = gates2.overlaps(b, full, fid, P, Wm, inner); ok('A3 no gaps or overlapping surfaces', g['pass'], {k: g[k] for k in ('faces_in_two_parts', 'wheel_body_min_gap_in', 'interior_min_gap_to_skin_in')})
g = gates2.symmetry(full, Wm, inner); ok('A4 left/right symmetric', g['pass'], g['mirror_vertex_dist_in'])
g = gates2.G1.measurements(full, P, Wm); ok('A5 measurements within 3% of spec (G2 shape kept)', g['pass'], {k: v['diff_pct'] for k, v in g['rows'].items() if v['diff_pct'] is not None})
c = {k: build2.tri_count(v[0], v[4], v[5]) for k, v in L.items()}
ok('A6 under 80k triangles, 2 lower LODs', gates2.budget(c)['pass'], {k: v['total'] for k, v in c.items()})
m = run3.mirrors_gate(P); ok('A7 small door mirrors beside the windshield base, no tall post', m['pass'], m.get('bbox_in'))
# closed roof: the cabin top centre line is paint between the windshield and the rear glass; side glass stops below it
R = RG.build(b); xs = np.linspace(-12, 8, 200); n = len(xs)
Pr = np.c_[xs, np.zeros(n), b.f['zc'](xs)]; Nr = np.tile([0, 0, 1.0], (n, 1))
glass_on_top = sum(int((R[k](Pr, Nr) < 0).sum()) for k in ('windshield', 'side_glass', 'rear_glass'))
sg = P['glass_side']['vertices']; top_gap = float(np.min(b.f['zc'](sg[:, 0]) - sg[:, 2]))
ok('A8 full closed roof (door-cut roof panel between the side windows)', glass_on_top == 0 and top_gap >= 2.0, {'glass_samples_on_roof_centre': glass_on_top, 'side_glass_min_drop_below_roof_in': round(top_gap, 2)})
ok('A9 tinted see-through glass, interior faintly visible (not black)', run3.G3_MATS['glass'][3] <= 0.5 and min(run3.G3_MATS['interior'][0]) >= 50, run3.G3_MATS)
ok('A10 rear glass split either side of the stripe; louvres off the stripe',
   np.abs(P['glass_rear']['vertices'][:, 1]).min() >= b.stripe_half_width and np.abs(P['rear_louvres']['vertices'][:, 1]).min() >= b.stripe_half_width,
   {'rear_glass_min_abs_y': round(float(np.abs(P['glass_rear']['vertices'][:, 1]).min()), 2), 'stripe_half_width': b.stripe_half_width})
tex, mask = L3.render(b, meas, pal, out_size=(2048, 1024), log=lambda s: None)
ev = L3.evenness(tex, pal, mask); ok('A11 paint is solid colours only (no baked lighting)', all(r['max_dev_rgb'] == 0 for r in ev.values()), ev)
sc = L3.stripe_continuity(b, tex, pal, mask, meas); ok('A12 stripe continuous nose -> roof -> tail', sc['non_stripe_painted_samples'] == 0, {k: sc[k] for k in ('breaks', 'stripe_orange_samples', 'glass_span_x_in')})
ok('A13 paint colours are the sampled Gulf blue and orange', pal['blue'][2] > pal['blue'][0] and pal['orange'][0] > pal['orange'][1] > pal['orange'][2], pal)

if len(sys.argv) > 1:
    rep = json.load(open(os.path.join(sys.argv[1], 'gates_G3.json'))); G = {g['gate'].split(':')[0].split(' (')[0]: g for g in rep['gates']}
    s = [g for g in rep['gates'] if g['gate'].startswith('silhouette')][0]
    ok('B1 silhouette shape within 3% of all 12 photos', s['pass'], [(r['file'][13:-4], r['outline_dev_vs_photo_scale_aligned_pct']) for r in s['rows']])
    d = [g for g in rep['gates'] if g['gate'].startswith('decals')][0]
    ok('B2 decals sharp at close zoom (8k atlas, edge <= 0.1 in)', d['pass'], [r['edge_width_in'] for r in d['rows']])
    e = [g for g in rep['gates'] if g['gate'].startswith('no baked')][0]
    ok('B3 same paint in shade, overcast, dusk and night (re-lit photo colours)', e['pass'] and e['relight_test']['worst_channel_diff'] <= 6, e['relight_test']['worst_channel_diff'])
    ok('B4 no photo pixels in the texture', e['photo_pixels_in_texture'] == 0)
    ok('B5 all gates pass in the run report', rep['all_gates_pass'], [g['gate'] for g in rep['gates'] if not g['pass']])

print(f"{sum(r['pass'] for r in results)}/{len(results)} pass")
if len(sys.argv) > 1: json.dump(results, open(os.path.join(sys.argv[1], 'tests_gt40_g3.json'), 'w'), indent=1)
sys.exit(0 if all(r['pass'] for r in results) else 1)
