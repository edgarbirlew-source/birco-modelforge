"""MF-PONY2 detail-pass checks on the four pony GLBs (evidence/pony_mf2): contract names, the raised 100k game budget
(vehicles.js maxTris), the detail parts (interior, grille insert, seams, wipers), see-through glass, authored normals."""
import os, re, sys, json, struct
D = os.path.join(os.path.dirname(__file__), '..', 'evidence', 'pony_mf2'); fails = 0
def check(name, ok, info=''):
    global fails; print(('PASS ' if ok else 'FAIL ') + name + (f'  {info}' if info != '' else '')); fails += 0 if ok else 1
def gltf(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b
for car in ('fastback70', 'restomod69', 'widebody', 'trackgt'):
    J, raw = gltf(os.path.join(D, car + '.glb'))
    names = [n.get('name', '') for n in J['nodes']]; mats = {m['name']: m for m in J.get('materials', [])}
    tris = {}
    for n in J['nodes']:
        if 'mesh' in n: tris[n['name']] = sum(J['accessors'][p['indices']]['count'] // 3 for p in J['meshes'][n['mesh']]['primitives'])
    body = sum(t for k, t in tris.items() if not k.startswith('wheel_'))
    check(f'{car}: four wheel nodes', sorted(k for k in names if k.startswith('wheel_')) == ['wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'])
    check(f'{car}: paint_gloss material for the paint shop', 'paint_gloss' in mats)
    check(f'{car}: body within the 100k game budget (maxTris)', body <= 100000, body)
    check(f'{car}: every wheel within 7k', all(t <= 7000 for k, t in tris.items() if k.startswith('wheel_')))
    for part in ('interior', 'grille_insert', 'panel_seams', 'wipers', 'side_markers', 'mirrors'):
        check(f'{car}: has {part}', part in names)
    check(f'{car}: has door handles', 'door_handles' in names or 'trim_chrome' in names)   # the fastback's chrome handles are in its trim part
    check(f'{car}: interior has seat material', 'interior_seat_satin' in mats)
    g = mats.get('glass_tinted', {})
    check(f'{car}: glass is see-through (alpha blend)', g.get('alphaMode') == 'BLEND', g.get('alphaMode'))
    sc = J['scenes'][J.get('scene', 0)]
    check(f'{car}: scene flagged birco so the game keeps the authored normals', bool(sc.get('extras', {}).get('birco')))
    body_mesh = J['meshes'][J['nodes'][names.index('body')]['mesh']]
    check(f'{car}: body carries normals', all('NORMAL' in p['attributes'] for p in body_mesh['primitives']))
    check(f'{car}: no maker names or marks (JSON chunk)', not re.search(r'ford|mustang|mach ?1|boss|cobra|dark ?horse|gtd|shelby|emblem|badge|logo', json.dumps(J), re.I))
    check(f'{car}: file under 15 MB, no Draco/KTX2', len(raw) < 15e6 and not set(J.get('extensionsUsed', [])) & {'KHR_draco_mesh_compression', 'KHR_texture_basisu'})
print('== pony_mf2', 'ALL PASSED' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)
