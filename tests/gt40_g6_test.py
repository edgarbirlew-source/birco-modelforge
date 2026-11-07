"""GT40 candidate G6 tests (Blender method: high-detail model baked onto the game model, parts library).

    python tests/gt40_g6_test.py [RUN_DIR]

Part A (always, no photos or Blender needed): the parts library is built at its own size and resized for another
vehicle (half again and two thirds), game and high-detail versions: every unit is one closed solid with positive volume,
the high-detail version carries more triangles than the game one, and each unit keeps its materials. The third-party
licence file lists CC0 / CC-BY assets only and every listed file exists.
Part B (with a run of recon/g6/run6.py and the Enthusiast check): the gate report (all gates pass, triangle budget),
the photoreal match gate and the close-up sheet.
"""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from recon.g6 import blib as BL, build6 as B6, gates6 as G6

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:400]}); print('PASS' if cond else 'FAIL', name, detail)


def assembled(m, tol=0.1):
    """Every solid of a unit is within tol in of another, through a chain (a lens seated in its bezel, a bulb on its
    socket): no loose piece."""
    C = m.decompose(); seen = {0}; todo = [0]
    while todo:
        i = todo.pop()
        for j in range(len(C)):
            if j not in seen and C[i].min_gap(C[j], tol) <= tol: seen.add(j); todo.append(j)
    return len(seen) == len(C)


LIB = {'headlamp': lambda s, hi: BL.headlamp_unit(7.2 * s, 5.6 * s, 5.0 * s, hi=hi),
       'taillight': lambda s, hi: BL.taillight_unit(2.9 * s, 1.6 * s, hi=hi),
       'mirror': lambda s, hi: BL.bullet_mirror(3.9 * s, hi=hi),
       'hood_pin': lambda s, hi: BL.hood_pin(s, hi=hi),
       'exhaust_tip': lambda s, hi: BL.exhaust_tip(3.4 * s, 7.0 * s, hi=hi),
       'mesh_vent': lambda s, hi: BL.mesh_panel(11.0 * s, 8.0 * s, hi=hi),
       'wheel': lambda s, hi: BL.wheel(15.0 * s, 8.0 * s, 26.0 * s, 9.0 * s, hi=hi, dish=2.6 * s)}
for name, make in LIB.items():
    for s in (1.0, 1.5, 0.67):
        n = {}
        for hi in (False, True):
            u = B6.unit(make(s, hi)); V, T, fid = B6.to_mesh(u); m = u['man']
            n[hi] = len(T)
            ok(f'A {name} x{s} {"hi" if hi else "game"}: closed solids, seated on each other (no loose piece), materials kept',
               m.volume() > 0 and all(c.volume() > 0 for c in m.decompose()) and assembled(m) and len(np.unique(fid)) == len(u['mats']),
               {'tris': len(T), 'pieces': len(m.decompose()), 'volume_in3': round(m.volume(), 3), 'mats': u['mats']})
        ok(f'A {name} x{s}: high-detail version is denser', n[True] >= n[False], n)
g = G6.licences_gate(); ok('A third-party assets: CC0 / CC-BY only, every file present', g['pass'], list(g['files']))

run = sys.argv[1] if len(sys.argv) > 1 else None
if run:
    rep = json.load(open(os.path.join(run, 'gates_G6.json')))
    for gg in rep['gates']: ok('B ' + gg['gate'], gg['pass'], {k: v for k, v in gg.items() if k in ('triangles', 'rows')} if not gg['pass'] else '')
    p = os.path.join(run, 'photoreal_gate.json')
    if os.path.exists(p):
        pr = json.load(open(p)); ok('B photo colour match (dE2000 <= 6 on every photo)', all(r['colour_pass'] for r in pr['rows']), [r['paint_dE2000'] for r in pr['rows']])
    ok('B Enthusiast close-up sheet written', os.path.exists(os.path.join(run, 'enthusiast_closeups.jpg')))

print(f"{sum(r['pass'] for r in results)}/{len(results)} passed")
sys.exit(0 if all(r['pass'] for r in results) else 1)
