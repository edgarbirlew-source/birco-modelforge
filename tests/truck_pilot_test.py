"""Truck customization pilot tests (engine/customize). Run: python tests/truck_pilot_test.py [--sweep]

1. Recipe round trip: load -> save -> reload gives the same recipe; assembling the saved copy twice
   gives byte-identical GLBs and identical resolved positions.
2. Exported GLB re-imported: base meshes hash-identical to the base manifest; accessories, decals and
   mounts present by name at the reported positions (0.5 mm).
3. Removal: the stock recipe (no accessories/lift/decals) re-imports with exactly the base mesh set and hashes.
4. Rejections: out-of-range lift, wrong accessory version, wrong mount, tampered base hash.
5. (--sweep) lift x tyre grid with clearance results -> evidence/truck_pilot_01/lift_sweep.json
"""
import json, os, subprocess, sys, tempfile, copy, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'evidence/truck_pilot_01')
fails = 0
results = []
def check(name, ok, info=None):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('  ' + json.dumps(info) if info is not None else ''))
    results.append({'test': name, 'pass': bool(ok), 'info': info})
    fails += 0 if ok else 1

def assemble(recipe, out, extra=()):
    rp = out + '.recipe.json'
    json.dump(recipe, open(rp, 'w'), indent=1)
    p = subprocess.run([sys.executable, os.path.join(ROOT, 'engine/customize/assemble.py'), rp, out, out + '.report.json', *extra],
                       capture_output=True, text=True)
    rep = json.load(open(out + '.report.json')) if p.returncode == 0 else None
    return p, rep

INSPECT = r'''
import bpy, sys, json
sys.path.insert(0, %r)
from engine.customize import kit
kit.reset(); kit.import_glb(sys.argv[-1])
out = {'hashes': {o.name: kit.mesh_hash(o) for o in bpy.context.scene.objects if o.type == 'MESH'},
       'nodes': {o.name: [round(o.matrix_world.translation.x, 5), round(o.matrix_world.translation.z, 5), round(-o.matrix_world.translation.y, 5)]
                 for o in bpy.context.scene.objects}}
print('INSPECT' + json.dumps(out))
''' % ROOT
def inspect(glb):
    f = os.path.join(tempfile.gettempdir(), 'mf_inspect.py'); open(f, 'w').write(INSPECT)
    p = subprocess.run([sys.executable, f, glb], capture_output=True, text=True)
    line = [l for l in p.stdout.splitlines() if l.startswith('INSPECT')][0]
    return json.loads(line[7:])

base = json.load(open(os.path.join(EV, 'base/base_truck_01.base.json')))
pilot = json.load(open(os.path.join(ROOT, 'engine/customize/recipes/pilot_dually_01.json')))
stock = json.load(open(os.path.join(ROOT, 'engine/customize/recipes/stock_base_01.json')))
tmp = tempfile.mkdtemp(prefix='truckpilot_')

# 1) round trip
saved = os.path.join(tmp, 'saved.json'); json.dump(pilot, open(saved, 'w'), indent=1)
reloaded = json.load(open(saved))
check('recipe saves and reloads unchanged', reloaded == pilot)
pa, ra = assemble(reloaded, os.path.join(tmp, 'a.glb'))
pb, rb = assemble(json.load(open(saved)), os.path.join(tmp, 'b.glb'))
check('saved recipe assembles', pa.returncode == 0 and ra and ra['pass'], (ra or {}).get('checks') and [k for k, v in ra['checks'].items() if not v['pass']] or pa.stderr[-300:])
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
check('two builds of the same recipe are byte-identical', sha(os.path.join(tmp, 'a.glb')) == sha(os.path.join(tmp, 'b.glb')))
check('resolved mounts/accessories/wheels identical across builds', ra['resolved'] == rb['resolved'])

# 2) exported GLB re-imported
ins = inspect(os.path.join(tmp, 'a.glb'))
bad = [k for k, h in base['mesh_hashes'].items() if ins['hashes'].get(k) != h]
check('re-imported build: every base mesh hash-identical to the base manifest', not bad, {'changed': bad, 'base_meshes': len(base['mesh_hashes'])})
want = ['acc_camper_shell_01', 'acc_roof_light_bar_01', 'decal_bedside_L', 'decal_bedside_R', 'decal_tailgate', 'mount_roof', 'mount_bed', 'wheel_FL', 'wheel_RR']
check('re-imported build: accessories, decals, mounts and wheels present by name', all(w in ins['nodes'] for w in want), [w for w in want if w not in ins['nodes']])
dev = {}
for k, p in ra['resolved']['accessory_origins_gltf'].items():
    q = ins['nodes']['acc_' + k]; dev[k] = round(max(abs(a - b) for a, b in zip(p, q)) * 1000, 3)
for k, p in ra['resolved']['wheel_centres_gltf'].items():
    q = ins['nodes']['wheel_' + k]; dev['wheel_' + k] = round(max(abs(a - b) for a, b in zip(p, q)) * 1000, 3)
check('re-imported positions match the build report within 0.5 mm', all(v <= 0.5 for v in dev.values()), dev)

# 3) removal
ps, rs = assemble(stock, os.path.join(tmp, 'stock.glb'))
ins_s = inspect(os.path.join(tmp, 'stock.glb'))
check('all accessories removed: mesh set equals the base exactly', set(ins_s['hashes']) == set(base['mesh_hashes']),
      {'extra': sorted(set(ins_s['hashes']) - set(base['mesh_hashes'])), 'missing': sorted(set(base['mesh_hashes']) - set(ins_s['hashes']))})
check('all accessories removed: base hashes match (hash match)', all(ins_s['hashes'].get(k) == h for k, h in base['mesh_hashes'].items()),
      {'base_geometry_hash': base['base_geometry_hash']})
check('stock wheels sit at the base positions', all(max(abs(a - b) for a, b in zip(ins_s['nodes']['wheel_' + k], base['wheels'][k]['centre_gltf'])) < 5e-4 for k in base['wheels']))

# 4) rejections
for name, mut in [('lift above the kit maximum is rejected', lambda r: r['lift'].__setitem__('lift_in', 9.0)),
                  ('accessory version mismatch is rejected', lambda r: r['accessories'][1].__setitem__('version', '9.9.9')),
                  ('accessory on the wrong mount is rejected', lambda r: r['accessories'][1].__setitem__('mount', 'bed'))]:
    r = copy.deepcopy(pilot); mut(r); p, _ = assemble(r, os.path.join(tmp, 'bad.glb'))
    check(name, p.returncode != 0, p.stderr.strip().splitlines()[-1][:160] if p.stderr.strip() else None)
r = copy.deepcopy(pilot); r['base']['base_geometry_hash'] = '0' * 64; p, rep = assemble(r, os.path.join(tmp, 'bad.glb'))
check('recipe pinned to a different base geometry fails the build', rep is not None and not rep['pass'] and not rep['checks']['base_file_matches_recipe']['pass'])

# 5) sweep
if '--sweep' in sys.argv:
    grid = []
    for lift in (0, 2, 4, 6):
        for tyre in (31.9, 33, 35, 37):
            r = copy.deepcopy(pilot); r['lift'] = {'id': 'lift_kit_01', 'lift_in': lift, 'tire_diameter_in': tyre, 'tire_width_scale': 1.0, 'track_spacer_mm': 0}
            p, rep = assemble(r, os.path.join(tmp, 'sw.glb'))
            c = rep['checks']; cl = rep['clearance_after_lift']
            grid.append({'lift_in': lift, 'tyre_in': tyre, 'pass_game_lock': c['tyre_clearance_game_lock']['pass'], 'worst_gap_mm_game': c['tyre_clearance_game_lock']['worst_gap_mm'],
                         'pass_35deg': c['tyre_clearance_35deg_info']['pass'], 'ride_change_in': c['ride_height_change']['measured_in'],
                         'overall_height_m': rep['resolved']['overall_height_m'],
                         'hits': sorted({p for w in cl.values() for s in w.values() for p in s.get('intersecting_parts', {})})})
            print('SWEEP', json.dumps(grid[-1]))
    json.dump({'schema': 'birco-lift-sweep/1', 'recipe': 'pilot_dually_01 with lift/tyre replaced', 'limit': 'no intersection and >= 10 mm tyre gap at straight and game lock (25.8 deg)', 'grid': grid},
              open(os.path.join(EV, 'lift_sweep.json'), 'w'), indent=1)

json.dump({'fails': fails, 'results': results}, open(os.path.join(EV, 'tests_truck_pilot.json'), 'w'), indent=1)
print('== truck pilot', 'ALL PASSED' if not fails else f'{fails} FAILED')
sys.exit(1 if fails else 0)
