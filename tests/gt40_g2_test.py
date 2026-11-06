"""GT40 candidate G2 tests (cross-section body, interior, geometric wheels, LODs, quality gates).

    python tests/gt40_g2_test.py [RUN_DIR]

Part A (always, no photos needed): rebuilds G2 from recon/gt40_body/body2.py, checks its reference curves against the
committed fixtures/gt40/g2_body_curves.json, and runs the geometry gates (holes, floating pieces, overlaps including the
interior, symmetry, measurements, triangle budget for the 3 LODs, glass edges shared with the paint, see-through glass).
Part B (with a run of recon/gt40_body/run2.py): the silhouette gates and the livery report from that run.
"""
import json, os, sys
import numpy as np, trimesh
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from recon.gt40_body import body2, build2, gates2, export

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

fx = json.load(open(os.path.join(ROOT, 'fixtures/gt40/g2_body_curves.json')))
b = body2.Body2()
ok('A0 reference curves match the fixture', all(np.allclose(b.ref[k], fx['ref'][k]) for k in fx['ref']) and all(np.allclose(b.cab[k], fx['cab'][k]) for k in fx['cab']))
L = {lod: build2.assemble(b, lod, log=lambda s: None) for lod in (0, 1, 2)}
full, fid, st, P, inner, W = L[0]; Wm = [w[0] for w in W.values()]
need = {'paint', 'glass_windshield', 'glass_side', 'glass_rear', 'rear_louvres', 'headlamp_covers', 'driving_lamps', 'grille',
        'taillights', 'rear_grilles', 'wheelhouse', 'exhaust', 'mirror', 'vents'}
ok('A1 all requested parts present', need <= set(P), sorted(need - set(P)))
g = gates2.holes(full, Wm, inner); ok('A2 no holes (body, wheels, interior)', g['pass'], {k: g[k] for k in ('open_edges', 'non_manifold_edges', 'interior_open_edges')})
g = gates2.floating(full, P, Wm, inner); ok('A3 no floating pieces', g['pass'], {k: g[k] for k in ('body_components', 'parts_not_attached', 'wheel_components', 'interior_components')})
g = gates2.overlaps(b, full, fid, P, Wm, inner); ok('A4 no overlapping surfaces (incl. interior inside the skin)', g['pass'], {k: g[k] for k in ('faces_in_two_parts', 'wheel_body_min_gap_in', 'interior_min_gap_to_skin_in')})
g = gates2.symmetry(full, Wm, inner); ok('A5 left/right symmetric', g['pass'], g['mirror_vertex_dist_in'])
g = gates2.G1.measurements(full, P, Wm); ok('A6 measurements within 3% of spec', g['pass'], {k: v['diff_pct'] for k, v in g['rows'].items() if v['diff_pct'] is not None})
ok('A7 wheel positions exactly WB 95.0 / track 57.5 and 58.5', abs(g['rows']['wheelbase']['measured_in'] - 95) < 0.01 and
   abs(g['rows']['track_front']['measured_in'] - 57.5) < 0.01 and abs(g['rows']['track_rear']['measured_in'] - 58.5) < 0.01)
c = {k: build2.tri_count(v[0], v[4], v[5]) for k, v in L.items()}
g = gates2.budget(c); ok('A8 triangle budget: LOD0 50k-80k, LOD1 < LOD0, LOD2 < LOD1', g['pass'], {k: v['total'] for k, v in c.items()})
for k in ('glass_windshield', 'glass_side', 'glass_rear'):
    pv = set().union(*[set(map(tuple, np.round(P[o]['vertices'], 5))) for o in P if o != k])
    m = trimesh.Trimesh(P[k]['vertices'], P[k]['faces'], process=False)
    e = m.edges_sorted; u, cc = np.unique(e, axis=0, return_counts=True); bnd = np.unique(u[cc == 1])
    sh = np.mean([tuple(np.round(m.vertices[i], 5)) in pv for i in bnd])
    ok(f'A9 {k} edge fully shared with the neighbouring body parts (no gap)', sh == 1.0, f'{sh:.3f} of {len(bnd)}')
ok('A10 glass is see-through tinted (alpha blend < 1)', export.MATS2['glass'][3] < 1.0, export.MATS2['glass'])
ok('A11 hourglass plan: rear fenders 70.0 in, cockpit waist narrower than both axles',
   b.g['hw'](0.0) < b.g['hw'](47.5) < b.g['hw'](-47.5) and abs(b.ysc * b.g['hw'](-47.5) * 2 - 70.0) < 1.5,
   {'waist': float(b.g['hw'](0.0)), 'front': float(b.g['hw'](47.5)), 'rear': float(b.g['hw'](-47.5))})
ok('A12 fender crest biggest at the rear', b.g['zfen'](-47.5) > b.g['zfen'](47.5), {'rear': float(b.g['zfen'](-47.5)), 'front': float(b.g['zfen'](47.5))})

if len(sys.argv) > 1:
    rep = json.load(open(os.path.join(sys.argv[1], 'gates_G2.json')))
    s = [g for g in rep['gates'] if g['gate'].startswith('silhouette')][0]
    ok('B1 silhouette shape within 3% of all 12 photos', s['pass'], [(r['file'][13:-4], r['outline_dev_vs_photo_scale_aligned_pct']) for r in s['rows']])
    ok('B2 all 8 positions covered', sorted({r['pos'] for r in s['rows']}) == ['01', '02', '03', '04', '05', '06', '07', '08'])
    v = [g for g in rep['gates'] if g['gate'].startswith('front, top')][0]
    ok('B3 front, top and side outlines within 3% of the guide shell', v['pass'], {k: r['outline_dev_pct'] for k, r in v['rows'].items()})
    ok('B4 all gates pass in the run report', rep['all_gates_pass'])
    m = rep['livery']['measured']
    ok('B5 livery measured from the projection', len(m['roundels']) >= 3 and m['stripe_half_width_in'] > 0, m['stripe_half_width_in'])

print(f"{sum(r['pass'] for r in results)}/{len(results)} pass")
if len(sys.argv) > 1: json.dump(results, open(os.path.join(sys.argv[1], 'tests_gt40_g2.json'), 'w'), indent=1)
sys.exit(0 if all(r['pass'] for r in results) else 1)
