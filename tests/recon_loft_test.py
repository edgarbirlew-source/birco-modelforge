"""Acceptance test for the lofted F-350 (recon/loft_recon.py): modelled parts present, left/right symmetry, edit isolation,
GLB round trip. Passing this test does NOT approve the model: geometry and visual accuracy still need owner review.
usage: python tests/recon_loft_test.py recon/configs/f350_2013_crewcab_drw.json out_dir
"""
import json, os, sys, hashlib
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'recon'))
from loft_recon import run

cfg_path, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

R, parts, _ = run(json.load(open(cfg_path)), out)
names = set(parts)
need = {'hood', 'hood_louvres', 'hood_scoop', 'grille_surround', 'grille_mesh', 'grille_bars', 'badge__emblem__badge', 'headlamp_L', 'headlamp_R',
        'headlamp_lens_L', 'headlamp_lens_R', 'drl_L', 'drl_R', 'fender_FL', 'fender_FR', 'flare_FL', 'flare_FR', 'flare_RL', 'flare_RR',
        'windshield', 'cab_upper', 'bumper_front', 'bumper_rear', 'mirror_L', 'mirror_R'}
ok('modelled front-end and body parts exist as separate components', need <= names, sorted(need - names))
for w in ('FL', 'FR', 'RL', 'RR'): ok(f'wheel {w}: tyre, rim and hub are separate', {f'tyre_{w}', f'rim_{w}', f'hub_{w}'} <= names)
# rear duals: each rear tyre component holds two tyres (inner and outer), front holds one
def bodies(m): return len(m.split(only_watertight=False))
ok('rear wheels are duals (2 tyres per side), fronts single', all(bodies(parts[f'tyre_R{s}']) >= 2 for s in 'LR') and all(bodies(parts[f'tyre_F{s}']) == 1 for s in 'LR'),
   {k: bodies(parts[k]) for k in ('tyre_FL', 'tyre_RL', 'tyre_RR')})
ok('rear dual track is wider than the front track', parts['tyre_RL'].bounds[0, 0] < parts['tyre_FL'].bounds[0, 0] - 0.1,
   (round(parts['tyre_RL'].bounds[0, 0], 3), round(parts['tyre_FL'].bounds[0, 0], 3)))
ok('body is symmetric left/right within 2 mm', R['symmetry_mm'] < 2.0, R['symmetry_mm'])
asym = {}
for a in ('fender_F', 'door_F', 'door_R', 'bed_', 'headlamp_', 'flare_F', 'flare_R', 'mirror_'):
    L = parts[a + 'L'] if a + 'L' in parts else None; Rr = parts[a + 'R'] if a + 'R' in parts else None
    if L is None or Rr is None: continue
    asym[a] = round(float(np.abs(L.bounds[:, 0][::-1] * -1 - Rr.bounds[:, 0]).max() * 1000), 1)
ok('paired left/right parts mirror each other within 10 mm', max(asym.values()) < 10, asym)
for c in ('hood', 'windshield', 'cab_upper', 'underbody'):
    b = parts[c].bounds[:, 0]; ok(f'{c} is centred (|xmin + xmax| < 10 mm)', abs(b[0] + b[1]) < 0.01, b.round(3))
ok('edit (fender_FL flare) leaves every other component unchanged', R['edit']['other_parts_unchanged'], R['edit'])
sc = trimesh.load(os.path.join(out, 'f350_loft_parts.glb'), force='scene')
ok('GLB reopens with every component by name', set(sc.graph.nodes_geometry) == names, len(sc.graph.nodes_geometry))
from qc import parts_of, contacts, allowed, waviness
P = parts_of(os.path.join(out, 'f350_loft_parts.glb'))
pen = [x for x in contacts(P) if not allowed(x['part'], x['inside'], x['max_depth_mm'] / 1000)]
ok('no component penetrates another beyond its declared attachment', not pen, pen[:4])
wv = {k: waviness(P[k])['patch_rms_median_mm'] for k in ('door_FL', 'door_FR', 'door_RL', 'door_RR', 'fender_FL', 'fender_FR', 'bed_L', 'bed_R', 'hood')}
ok('panels are fair: median 12 cm patch residual <= 1.0 mm on doors, fenders, bed sides, hood (clean dome: 0.14 mm)', max(wv.values()) <= 1.0, wv)
failed = sum(not r['pass'] for r in results)
json.dump({'test': 'lofted F-350 acceptance (not an approval)', 'passed': len(results) - failed, 'total': len(results), 'results': results},
          open(os.path.join(out, 'loft_test_results.json'), 'w'), indent=1)
print(f'\n{len(results) - failed}/{len(results)} passed'); sys.exit(1 if failed else 0)
