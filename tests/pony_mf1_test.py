"""MF-PONY1 release checks on the four pony GLBs (evidence/pony_mf1): contract names, budgets, size, no maker marks."""
import os, re, sys, json, struct
D = os.path.join(os.path.dirname(__file__), '..', 'evidence', 'pony_mf1'); fails = 0
def check(name, ok, info=''):
    global fails; print(('PASS ' if ok else 'FAIL ') + name + (f'  {info}' if info != '' else '')); fails += 0 if ok else 1
def gltf(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b
for car in ('fastback70', 'restomod69', 'widebody', 'trackgt'):
    J, raw = gltf(os.path.join(D, car + '.glb'))
    names = [n.get('name', '') for n in J['nodes']]; mats = [m['name'] for m in J.get('materials', [])]
    tris = {}
    for n in J['nodes']:
        if 'mesh' in n:
            t = sum(J['accessors'][p['indices']]['count'] // 3 for p in J['meshes'][n['mesh']]['primitives'])
            tris[n['name']] = t
    body = sum(t for k, t in tris.items() if not k.startswith('wheel_'))
    check(f'{car}: four wheel nodes', sorted(k for k in names if k.startswith('wheel_')) == ['wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'])
    check(f'{car}: paint_gloss material for the paint shop', 'paint_gloss' in mats)
    check(f'{car}: body within the 60k game budget', body <= 60000, body)
    check(f'{car}: every wheel within 7k', all(t <= 7000 for k, t in tris.items() if k.startswith('wheel_')))
    check(f'{car}: no maker names or marks (JSON chunk: every name and label)', not re.search(r'ford|mustang|mach ?1|boss|cobra|dark ?horse|gtd|shelby|emblem|badge|logo', json.dumps(J), re.I))
    check(f'{car}: file under 15 MB, no Draco/KTX2', len(raw) < 15e6 and not set(J.get('extensionsUsed', [])) & {'KHR_draco_mesh_compression', 'KHR_texture_basisu'})
print('== pony_mf1', 'ALL PASSED' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)
