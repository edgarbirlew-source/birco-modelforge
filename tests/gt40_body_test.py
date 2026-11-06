"""GT40 candidate G1 tests (curve body, wheels, glass and detail parts, quality gates).

    python tests/gt40_body_test.py [RUN_DIR]

Part A (always, no photos needed): rebuilds the candidate from the committed body curves
(fixtures/gt40/g1_body_curves.json) and runs the geometry gates: no holes, no floating pieces, no overlapping
surfaces, left/right symmetry, measurements within 3 % of the owner spec, and that every requested part exists.
Part B (with a run of recon/gt40_body/run.py): the silhouette gate and the livery report from that run.
"""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from recon.gt40_body import body as B, build, wheels as WH, gates

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

d = json.load(open(os.path.join(ROOT, 'fixtures/gt40/g1_body_curves.json')))
b = B.Body({k: np.array(v) for k, v in d['prof'].items()}, d['x_tail'], d['x_nose'])
full, fid, st = build.assemble(b, log=lambda s: None)
P = build.parts(full, fid, st)
W = [WH.wheel_mesh(sp, 96)[0] for sp in WH.specs().values()]

need = {'paint', 'glass_windshield', 'glass_side', 'glass_rear', 'rear_louvres', 'headlamp_covers', 'driving_lamps', 'grille',
        'taillights', 'rear_grilles', 'wheelhouse', 'exhaust', 'mirror', 'vents'}
ok('A1 all requested parts present', need <= set(P), sorted(need - set(P)))
g = gates.holes(full, W); ok('A2 no holes', g['pass'], {k: g[k] for k in ('open_edges', 'non_manifold_edges', 'wheels_watertight')})
g = gates.floating(full, P, W); ok('A3 no floating pieces', g['pass'], {k: g[k] for k in ('body_components', 'parts_not_attached', 'wheel_components')})
g = gates.overlaps(b, full, fid, P, W); ok('A4 no overlapping surfaces', g['pass'], {k: g[k] for k in ('faces_in_two_parts', 'self_crossing_sections', 'wheel_body_min_gap_in')})
g = gates.symmetry(full, W); ok('A5 left/right symmetric', g['pass'], g['mirror_vertex_dist_in'])
g = gates.measurements(full, P, W); ok('A6 measurements within 3% of spec', g['pass'], {k: v['diff_pct'] for k, v in g['rows'].items()})
ok('A7 wheel positions exactly WB 95.0 / track 57.5 and 58.5', abs(g['rows']['wheelbase']['measured_in'] - 95) < 0.01 and
   abs(g['rows']['track_front']['measured_in'] - 57.5) < 0.01 and abs(g['rows']['track_rear']['measured_in'] - 58.5) < 0.01, g['rows']['wheelbase'])
# glass meets the body: every glass boundary vertex is also a paint vertex
pv = set(map(tuple, np.round(P['paint']['vertices'], 5)))
for k in ('glass_windshield', 'glass_side', 'glass_rear'):
    import trimesh
    m = trimesh.Trimesh(P[k]['vertices'], P[k]['faces'], process=False)
    e = m.edges_sorted; u, c = np.unique(e, axis=0, return_counts=True); bnd = np.unique(u[c == 1])
    shared = np.mean([tuple(np.round(m.vertices[i], 5)) in pv for i in bnd])
    ok(f'A8 {k} edge fully shared with the paint (no gap)', shared == 1.0, f'{shared:.3f} of {len(bnd)} boundary vertices')

if len(sys.argv) > 1:
    rep = json.load(open(os.path.join(sys.argv[1], 'gates_G1.json')))
    s = [g for g in rep['gates'] if g['gate'].startswith('silhouette')][0]
    ok('B1 silhouette within 3% of the shell in all 12 photos', s['pass'], [(r['file'][13:-4], r['outline_dev_vs_shell_pct']) for r in s['rows']])
    ok('B2 all 8 positions covered', sorted({r['pos'] for r in s['rows']}) == ['01', '02', '03', '04', '05', '06', '07', '08'])
    ok('B3 all gates pass in the run report', rep['all_gates_pass'])
    m = rep['livery']['measured']
    ok('B4 livery measured from the projection (roundels, stripe, nose boundary)', len(m['roundels']) >= 3 and m['stripe_half_width_in'] > 0, m['stripe_half_width_in'])

print(f"{sum(r['pass'] for r in results)}/{len(results)} pass")
out = os.path.join(sys.argv[1], 'tests_gt40_body.json') if len(sys.argv) > 1 else None
if out: json.dump(results, open(out, 'w'), indent=1)
sys.exit(0 if all(r['pass'] for r in results) else 1)
