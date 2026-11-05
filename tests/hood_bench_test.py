"""Hood benchmark checks: the fitted hood is a clean, symmetric, fair, closed surface; it sits on both real photos within
the reported errors; and editing it changes the hood only. Passing this does NOT approve the hood (owner review).
usage: python tests/hood_bench_test.py fixtures/f350/hood_bench_marks.json fit_dir v2_parts.glb out_dir
(fit_dir is the output of recon/hood_fit.py)
"""
import json, os, sys, hashlib
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'recon'))
from hood_fit import Hood, v2_hood_in_body_frame
from qc import parts_of, waviness, contacts

marks, fit_dir, v2glb, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True)
P = json.load(open(os.path.join(fit_dir, 'hood_params.json'))); R = json.load(open(os.path.join(fit_dir, 'hood_fit_report.json')))
results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:400]}); print('PASS' if cond else 'FAIL', name, detail)

h = Hood(P['FC'], P['FB'], [P['v'][k] for k in Hood.KEYS]); m = h.mesh()
ok('hood is one closed (watertight) solid with consistent winding', m.is_watertight and m.is_winding_consistent and len(m.split(only_watertight=False)) == 1)
V = m.vertices; mir = V * [-1, 1, 1]
from scipy.spatial import cKDTree
sym = float(cKDTree(V).query(mir)[0].max() * 1000); ok('hood is left/right symmetric within 1 mm', sym < 1.0, f'{sym:.2f} mm')
wv = waviness(h.top_sheet()); ok('hood outer surface is fair: median 12 cm patch residual <= 0.5 mm (clean dome 0.14 mm; V2 hood 0.59 mm)', wv['patch_rms_median_mm'] <= 0.5, wv)
ie = R['image_errors']
ok('fitted hood lands on its marked edges in both photos: median error <= 1.5 cm on every curve', all(v['median_cm'] <= 1.5 for v in ie.values()), {k: v['median_cm'] for k, v in ie.items()})
ok('no fit parameter is stuck at its search bound', not R['parameters_at_search_bounds'], R['parameters_at_search_bounds'])

# edit isolation, inside the full V2 assembly: swap in the fitted hood, then edit two hood parameters
V2b, V2p = v2_hood_in_body_frame(v2glb, P['points']['roof_light_centre'])
rl = V2p['roof_lights'].bounds.mean(0); back = np.array([0, rl[1] - P['points']['roof_light_centre'][1], rl[2] - P['points']['roof_light_centre'][2]])

def assembly(hood_mesh, path):
    sc = trimesh.Scene()
    for n, part in V2p.items():
        g = hood_mesh.copy() if n == 'hood' else part
        if n == 'hood': g.apply_translation(back)
        sc.add_geometry(g, node_name=n, geom_name=n)
    sc.export(path); return path

def hashes(path):
    return {n: hashlib.sha1(np.round(g.vertices, 6).tobytes() + g.faces.tobytes()).hexdigest() for n, g in parts_of(path).items()}

a = hashes(assembly(m, os.path.join(out, 'assembly_before.glb')))
h2 = Hood(P['FC'], P['FB'], [P['v'][k] for k in Hood.KEYS]); h2.v['crown_p'] += 1.0; h2.v['front_centre_dy'] += 0.02
m2 = h2.mesh(); b = hashes(assembly(m2, os.path.join(out, 'assembly_after_edit.glb')))
changed = sorted(k for k in a if a[k] != b[k])
ok('editing the hood (crown +1, front centre +2 cm) changes the hood and nothing else in the 60+ part assembly', changed == ['hood'], changed)
d = np.abs(m2.vertices - m.vertices).max(1) if len(m2.vertices) == len(m.vertices) else None
corner_moved = float(np.abs(h2.outer(np.array([0.0]))[0] - h.outer(np.array([0.0]))[0]).max())
ok('the edit leaves the hood corners measured from the photos where they were', corner_moved < 1e-9, corner_moved)
ok('the edit actually moved the hood surface', d is not None and d.max() > 0.005, None if d is None else f'max {d.max() * 1000:.1f} mm')

# reported, not a pass condition: the V2 fenders and grille were built for V2's narrower hood
asm = parts_of(os.path.join(out, 'assembly_before.glb'))
sub = {k: asm[k] for k in ('hood', 'fender_FL', 'fender_FR', 'grille_surround', 'headlamp_L', 'headlamp_R', 'hood_scoop', 'hood_louvres', 'windshield', 'cab_upper') if k in asm}
pen = [x for x in contacts(sub) if 'hood' in (x['part'], x['inside'])]
failed = sum(not r['pass'] for r in results)
json.dump({'test': 'hood benchmark (not an approval)', 'passed': len(results) - failed, 'total': len(results), 'results': results,
           'reported_not_tested': {'hood_vs_v2_neighbours_penetrations': pen,
                                   'note': 'V2 fenders, grille, scoop and louvres were shaped around V2 hood; they must be rebuilt with the same method before the assembly can be clean.'}},
          open(os.path.join(out, 'hood_bench_test_results.json'), 'w'), indent=1)
print('penetrations with V2 neighbours (reported only):', [(x['part'], x['inside'], x['max_depth_mm']) for x in pen])
print(f'\n{len(results) - failed}/{len(results)} passed'); sys.exit(1 if failed else 0)
