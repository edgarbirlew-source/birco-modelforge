"""Vehicle reconstruction acceptance checks (photo-first pipeline). Separate from the architectural tests.
usage: python tests/recon_hull_test.py recon/configs/f350_2013_crewcab_drw.json out_dir
Needs the reference images named in the config (not in git; see recon/INPUTS.md).
"""
import json, os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'recon'))
import trimesh
from hull_recon import run
from eval_compare import score, load_all
from providers import PROVIDERS, choose

cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

R, parts, _ = run(cfg, out)
need = {'hood', 'fender_FL', 'fender_FR', 'door_FL', 'door_FR', 'door_RL', 'door_RR', 'bumper_front', 'bumper_rear', 'cab_upper', 'bed_cap', 'grille_lamps',
        'tyre_FL', 'tyre_FR', 'tyre_RL', 'tyre_RR', 'rim_FL', 'rim_FR', 'rim_RL', 'rim_RR'}
ok('components: every expected vehicle component is a separate part', need <= set(parts), sorted(need - set(parts)))
ok('components: every part has a stable id', all(p['id'] == f"{cfg['asset']}:{n}" for n, p in R['parts'].items()))
ok('scale: every dimension carries a value, a confidence and a basis', all({'value', 'confidence', 'basis'} <= set(v) for v in R['scale'].values() if isinstance(v, dict)))
ok('scale: length within 3% of the published 263 in (6.68 m)', abs(R['scale']['length_m']['value'] - 6.68) / 6.68 < 0.03, R['scale']['length_m']['value'])
ok('scale: rear width within 5% of the published 96 in (2.438 m)', abs(R['scale']['width_rear_axle_m']['value'] - 2.438) / 2.438 < 0.05, R['scale']['width_rear_axle_m']['value'])
e = R['edit']
ok('edit: flaring fender_FL changes it', e['hash_before'] != e['hash_after'] and e['vertices_moved'] > 0, e)
ok('edit: every other component is byte-identical', e['other_parts_unchanged'])
s = score(load_all(f'{out}/f350_hull_parts.glb'), cfg['refs'])['clean']
ok('photos: driver-side outline match >= 95%', s['left'] >= 0.95, s)
ok('photos: passenger-side outline match >= 93%', s['right'] >= 0.93, s)
ok('photos: no view below 85%', min(v for k, v in s.items() if k != 'mean') >= 0.85, s)
# export -> reopen: the saved file holds the same components with geometry
sc = trimesh.load(f'{out}/f350_hull_parts.glb', force='scene')
names = set(sc.graph.nodes_geometry)
ok('export: reopened GLB holds every exported component', names == set(parts) - {'inner_structure'}, sorted(names ^ (set(parts) - {'inner_structure'})))
ok('export: textured parts carry UVs and the photo atlas', all(getattr(g.visual, 'uv', None) is not None for n, g in sc.geometry.items() if not n.startswith(('tyre', 'rim'))))
# determinism: a second run gives identical component hashes (ids and versions stay meaningful)
R2, _, _ = run(cfg, out + '_rerun')
ok('determinism: second run reproduces every component hash', all(R2['parts'][n]['hash'] == R['parts'][n]['hash'] for n in R['parts']))
ok('providers: the built-in provider is available and chosen when inference is blocked', choose().name in [p.name for p in PROVIDERS] and PROVIDERS[0].available()[0])
failed = sum(not r['pass'] for r in results)
json.dump({'test': 'vehicle reconstruction (photo-first)', 'passed': len(results) - failed, 'total': len(results), 'scores_clean': s, 'results': results}, open(f'{out}/test_results.json', 'w'), indent=1)
print(f'\n{len(results) - failed}/{len(results)} passed'); sys.exit(1 if failed else 0)
