# Checks for a bike / trike build against the game's current file (same vehicle): size, wheel centres and tyre radii, triangle
# budget, node and material names the game relies on, paint layer, no clear coat, long thin triangles (Perceptifx PFX-M01).
# usage: python3 check.py new.glb game.glb [out.json]
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from engine.vehicle.glb import Model

GAME_BODY_TRIS = 60000          # car-game src/glb.js GLB_MAX_TRIS (body budget without a maxTris override)
GAME_WHEEL_TRIS = 7000          # car-game WHEEL_TRIS (each wheel node)


def info(path):
    m = Model(path); g = m.gltf
    wheels = {p.name: p for p in m.parts if 'wheel' in p.name.lower()}
    rider = [p for p in m.parts if p.name.startswith('rider')]
    bike = [p for p in m.parts if not p.name.startswith('rider')]
    Vb = np.vstack([p.V for p in bike]); Va = m.all_vertices()
    W = {}
    for n, p in wheels.items():
        lo, hi = p.V.min(0), p.V.max(0); nd = next(x for x in g['nodes'] if x.get('name') == n); t = nd.get('translation', [0, 0, 0])
        W[n] = dict(centre=[round(t[0], 3), round(-t[2], 3), round(t[1], 3)],          # wheel node origin = axle
                    radius=round(float((hi[2] - lo[2]) / 2), 3), width=round(float(hi[0] - lo[0]), 3), tris=len(p.F))
    L = float(Vb[:, 1].max() - Vb[:, 1].min())
    thin = 0
    for p in m.parts:
        T = p.V[p.F]; e = np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2); a = p.tri_area()
        emax = e.max(1); ratio = 2 * a / np.maximum(emax ** 2, 1e-12)
        thin += int(((emax > 0.25 * L) & (ratio < 0.02)).sum())
    mats = [x['name'] for x in m.materials]
    return dict(file=os.path.basename(path), tris=m.tri_count(), body_tris=int(sum(len(p.F) for p in m.parts if p.name not in wheels)),
                size_bike=(Vb.max(0) - Vb.min(0)).round(3).tolist(), size_with_rider=(Va.max(0) - Va.min(0)).round(3).tolist(),
                length=round(L, 3), wheels=W, nodes=[n.get('name') for n in g['nodes']], materials=mats,
                paint=[x for x in mats if 'paint' in x.lower() and 'livery' not in x.lower()],
                clearcoat=[x['name'] for x in m.materials if x['clearcoat']], textures=m.images, thin=thin,
                rider_parts=len(rider))


def main():
    new, game = info(sys.argv[1]), info(sys.argv[2])
    gw = {k.lower(): v for k, v in game['wheels'].items()}
    res = []
    def chk(name, ok, detail): res.append(dict(check=name, ok=bool(ok), detail=detail))
    chk('wheel nodes match the game (names)', sorted(new['wheels']) == sorted(game['wheels']), f"{sorted(new['wheels'])} vs game {sorted(game['wheels'])}")
    dmax = 0.0
    for n, w in new['wheels'].items():
        gwh = gw.get(n.lower())
        if gwh: dmax = max(dmax, float(np.abs(np.array(w['centre']) - gwh['centre']).max()), abs(w['radius'] - gwh['radius']))
    chk('axle centres (wheel node origins) and tyre radii within 1.5 cm of the game', dmax <= 0.015, f'largest difference {dmax * 100:.1f} cm')
    dl = abs(new['length'] - game['length'])
    chk('length within 5 cm of the game file', dl <= 0.05, f"{new['length']} m vs game {game['length']} m")
    chk('body triangles within the game budget (60,000)', new['body_tris'] <= GAME_BODY_TRIS, f"{new['body_tris']:,} (game file {game['body_tris']:,})")
    wt = max(w['tris'] for w in new['wheels'].values())
    chk('each wheel within the game wheel budget (7,000)', wt <= GAME_WHEEL_TRIS, f'largest wheel {wt:,}')
    bad = [n for n in new['nodes'] if n and 'wheel' in n.lower() and n not in new['wheels']]
    chk("no non-wheel node named 'wheel' (the game spins those)", not bad, ', '.join(bad) or 'none')
    win = [x for x in new['materials'] if 'window' in x.lower() or 'windshield' in x.lower()]
    chk("no 'window' materials (game glass shader by name)", not win, ', '.join(win) or 'none')
    chk('one paint layer: paint_body', new['paint'] == ['paint_body'], ', '.join(new['paint']))
    chk('no clear coat (the game rejects KHR_materials_clearcoat)', not new['clearcoat'], ', '.join(new['clearcoat']) or 'none')
    chk('no textures (analytic build, AO in vertex colour)', new['textures'] == 0, f"{new['textures']} images")
    chk('glass material present (visor / screen / lenses)', any('glass' in x or 'lens' in x for x in new['materials']), 'yes')
    chk('long thin triangles (PFX-M01: edge > 0.25 L, thin < 0.02)', new['thin'] == 0, f"{new['thin']} (game file {game['thin']})")
    for e in ('rider_seat', 'rider_hand_l', 'rider_hand_r', 'rider_foot_l', 'rider_foot_r', 'mount_gun_front', 'mount_missiles_rear'):
        if e not in new['nodes']: chk(f'hook-up node {e}', False, 'missing')
    chk('rider hook-ups and weapon mounts present', all(e in new['nodes'] for e in ('rider_seat', 'mount_gun_front', 'mount_missiles_rear')), 'rider_seat, rider_hand_l/r, rider_foot_l/r, mount_gun_front, mount_missiles_rear')
    out = dict(new=new, game=game, checks=res, passed=all(r['ok'] for r in res))
    for r in res: print(('PASS ' if r['ok'] else 'FAIL ') + r['check'] + ': ' + r['detail'])
    if len(sys.argv) > 3: json.dump(out, open(sys.argv[3], 'w'), indent=1)
    return 0 if out['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
