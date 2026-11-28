"""Vehicle first-run gates (engine/vehicle): every mistake Edgar caught on the hot rod, police car and monster truck must be caught by
its gate, and the fixed versions must pass that gate. Uses the real library files. Run: python tests/vehicle_gates_test.py"""
import os, sys, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.vehicle import gates as G, library_gates as LG, batch as B
D = os.path.join(os.path.dirname(__file__), '..', 'host', 'public', 'models', 'data')
RH = os.path.join(os.path.dirname(__file__), '..', 'recipes', 'vehicles', 'ccc_hotrod.json')
RP = os.path.join(os.path.dirname(__file__), '..', 'recipes', 'vehicles', 'ccc_police.json')
RM = os.path.join(os.path.dirname(__file__), '..', 'recipes', 'vehicles', 'ccc_monster.json')
ok = []


def t(name, cond, info=''):
    ok.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, info)


def st(glb, recipe, gid):
    r = G.run(os.path.join(D, glb), recipe)
    return {g['id']: g['status'] for g in r['gates']}[gid]


cases = [  # (file, recipe, gate, expected) : rejected version fails, next version passes
    ('ccc_hotrod.glb', RH, 'VG02', 'FAIL'), ('ccc_hotrod_v2.glb', RH, 'VG02', 'PASS'),      # camper-shell cab
    ('ccc_hotrod_v2.glb', RH, 'VG03', 'FAIL'), ('ccc_hotrod_v3.glb', RH, 'VG03', 'PASS'),   # windshield not square
    ('ccc_hotrod_v2.glb', RH, 'VG11', 'FAIL'), ('ccc_hotrod_v3.glb', RH, 'VG11', 'PASS'),   # mirror not a mounted part
    ('ccc_hotrod_v3.glb', RH, 'VG05', 'FAIL'), ('ccc_hotrod_v4.glb', RH, 'VG05', 'PASS'),   # blacked-out windshield
    ('ccc_hotrod_v3.glb', RH, 'VG15', 'FAIL'), ('ccc_hotrod_v4.glb', RH, 'VG15', 'PASS'),
    ('ccc_hotrod_v4.glb', RH, 'VG06', 'PASS'), ('ccc_police_v4.glb', RP, 'VG06', 'FAIL'),   # interior behind the glass
    ('ccc_police.glb', RP, 'VG07', 'FAIL'), ('ccc_police_v2.glb', RP, 'VG07', 'PASS'),      # wrinkled scan
    ('ccc_police_v2.glb', RP, 'VG08', 'FAIL'), ('ccc_police_v3.glb', RP, 'VG08', 'PASS'),   # navy, not black and white
    ('ccc_police_v3.glb', RP, 'VG09', 'FAIL'), ('ccc_police_v4.glb', RP, 'VG09', 'PASS'),   # lettering too small
    ('ccc_police_v4.glb', RP, 'VG10', 'PASS'), ('ccc_police_v4.glb', RP, 'VG01', 'PASS'),
    ('ccc_monster_v2.glb', RM, 'VG18', 'FAIL'), ('ccc_monster_v3.glb', RM, 'VG18', 'PASS'),  # soft rounded sides, no crisp lines
    ('ccc_police_v5.glb', RP, 'VG18', 'SKIP'),                                                  # sedan type: crease check not on yet
]
for f, r, g, want in cases:
    got = st(f, r, g); t(f'{f} {g} {want}', got == want, got)

# hot rod v2 floating mirror is a floating group 68 mm off the body
a = [x for x in G.run(os.path.join(D, 'ccc_hotrod_v2.glb'), RH, only=['attached'])['gates']][0]
t('v2 floating mirror found', any(f['gap_to_body_mm'] > 50 and f['area_cm2'] > 250 for f in a['floating']), a['floating'][:4])

# realism (L-MT2..L-MT5, Edgar on monster v3: "lighting detail is a 4 ... plastic mold toys"): the monster v3 fails all four;
# fixed builds are simulated by changing only what the build rule changes, on the real files
def gate_on(glb, recipe, fn, patch=None):
    x = G.Ctx(os.path.join(D, glb), G.load_recipe(recipe))
    if patch: patch(x)
    return fn(x)


for fn, gid in [(G.g_lamps, 'VG19'), (G.g_front_depth, 'VG20'), (G.g_finish, 'VG21'), (G.g_line_ends, 'VG22')]:
    t(f'monster v3 {gid} FAIL (Edgar: plastic toy front)', gate_on('ccc_monster_v3.glb', RM, fn)['status'] == 'FAIL')


def clear_lens(x):
    for m_ in x.m.materials:
        if 'lens' in m_['name'] or m_['name'] in ('lamp_amber', 'light_tail', 'lamp_reverse'): m_['transmission'] = 1.0


def real_finish(x):
    for m_ in x.m.materials:
        if m_['name'].startswith('paint'): m_['clearcoat'] = 1.0; m_['color'][:3] = [max(c, 0.015) for c in m_['color'][:3]]
        if (m_.get('metallic') or 0) < 0.7 and max(m_['color'][:3]) < 0.02 and not m_['name'].startswith('paint'): m_['color'][:3] = [0.03, 0.03, 0.03]


t('police v5 VG19 opaque lens FAILS', gate_on('ccc_police_v5.glb', RP, G.g_lamps)['status'] == 'FAIL')
pl = gate_on('ccc_police_v5.glb', RP, G.g_lamps, clear_lens)['rows']
t('police v5 VG19 headlamps PASS with see-through lenses (28 cm deep, reflector behind)', all(u['ok'] for u in pl if 'lamp_reflector' in u['materials']) and any('lamp_reflector' in u['materials'] for u in pl))
t('police v5 VG19 fog and tail lamps still FAIL with clear lenses (nothing behind the lens)', any(not u['ok'] and u['why'] == ['nothing behind the lens (no reflector, bulb or chrome bowl)'] for u in pl))
t('monster v3 VG19 still FAILS with clear lenses (headlamp 1.2 cm deep)', gate_on('ccc_monster_v3.glb', RM, G.g_lamps, clear_lens)['status'] == 'FAIL')
t('police v5 VG20 grille 6.5 cm PASSES', gate_on('ccc_police_v5.glb', RP, G.g_front_depth)['status'] == 'PASS')
t('police v5 VG21 PASSES with clear coat and 0.03 blacks', gate_on('ccc_police_v5.glb', RP, G.g_finish, real_finish)['status'] == 'PASS')
t('hot rod v4 VG22 closed panel outlines PASS', gate_on('ccc_hotrod_v4.glb', RH, G.g_line_ends)['status'] == 'PASS')
le = gate_on('ccc_monster_v3.glb', RM, G.g_line_ends)
t('monster v3 VG22 finds the door line ends Edgar circled (y 0.9 and -0.1, by the window)', any(abs(d['end_m'][1] - 0.9) < 0.05 for d in le['dead_ends']) and any(abs(d['end_m'][1] + 0.1) < 0.05 for d in le['dead_ends']))

# library / master gates
t('VG16 fails when the library still points at an older file', LG.served('ccc_police', os.path.join(D, 'ccc_police_v2.glb'))['status'] == 'FAIL')
_served = next(m for m in json.load(open(LG.LIB))['models'] if m['id'] == 'ccc_police')['glb']   # follows whatever version is live
t('VG16 passes for the served file', LG.served('ccc_police', os.path.join(os.path.dirname(LG.LIB), _served))['status'] == 'PASS', _served)
t('VG17 passes when the approved master is only being reviewed', LG.masters(os.path.join(D, 'ccc_hotrod_v4.glb'))['status'] == 'PASS')
reg = json.load(open(LG.MASTERS)); reg['masters']['ccc_hotrod']['sha256'] = '0' * 64
with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f: json.dump(reg, f)
LG.MASTERS, keep = f.name, LG.MASTERS
t('VG17 fails when an approved master file changed', LG.masters()['status'] == 'FAIL')
LG.MASTERS = keep; os.unlink(f.name)

# not_applicable: a recipe can switch off a gate that cannot apply, with a reason, and it shows as SKIP (never PASS)
RS = os.path.join(os.path.dirname(__file__), '..', 'recipes', 'vehicles', 'ccc_stone_roller.json')
rs = G.run(os.path.join(D, 'ccc_stone_roller_v3.glb'), RS); gs = {g['id']: g for g in rs['gates']}
t('stone roller v3: windshield gate SKIPPED with the recipe reason', gs['VG03']['status'] == 'SKIP' and 'open cart' in gs['VG03']['why'])
r0 = G.load_recipe(RS); r0.pop('not_applicable')
t('stone roller v3: without not_applicable the windshield gate FAILS', {g['id']: g['status'] for g in G.run(os.path.join(D, 'ccc_stone_roller_v3.glb'), r0)['gates']}['VG03'] == 'FAIL')
t('stone roller v2 hide canopy FAILS clean skin, v3 PASSES', st('ccc_stone_roller_v2.glb', RS, 'VG07') == 'FAIL' and st('ccc_stone_roller_v3.glb', RS, 'VG07') == 'PASS')
RG = os.path.join(os.path.dirname(__file__), '..', 'recipes', 'vehicles', 'ccc_groovy_van.json')
t('groovy van v2 door line ends FAIL, v3 closed outlines PASS', st('ccc_groovy_van_v2.glb', RG, 'VG22') == 'FAIL' and st('ccc_groovy_van_v3.glb', RG, 'VG22') == 'PASS')

# batch refuses paid GPU builders without approval and never touches the library
with tempfile.TemporaryDirectory() as td:
    rp = os.path.join(td, 'r.json'); json.dump({'id': 'x', 'type': 'sedan', 'builder': {'cmd': 'python engine/gen3d/gpu/runpod_run.py {out}'}}, open(rp, 'w'))
    _, err = B.build({}, G.load_recipe(rp), td)
    t('batch refuses a paid GPU build without approval', err and err.startswith('refused'), err)

print(f'{sum(ok)}/{len(ok)} passed'); sys.exit(0 if all(ok) else 1)
