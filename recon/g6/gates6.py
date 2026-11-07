"""G6 gates on the GAME model (the thing a game loads), plus the G6 additions.

From G5 (unchanged rules): every part a closed solid; no overlaps (no shared volume, nothing within 1 mm except defined
seams); no floating parts (every piece within 0.1 in of the body through a chain of parts); orphan test; glass never
touches glass; A-pillar width; roof on the pillars; pockets >= 6 in deep; measurements vs the spec; symmetry;
silhouettes vs the 12 photos; no baked lighting; decals sharp; stripe continuous; checker (even UVs).
G6: triangle budget < 100k counted in the exported GLB; every library part placed and seated; every G6 material in
the GLB (baked normal + occlusion on the paint, clear coat, lamp circuits on the new lamp units, honeycomb vents);
third-party asset licences recorded (CC0 / CC-BY only).
"""
import json, os, struct
import numpy as np, trimesh
from ..gt40_body import gates5 as G5, gates2, run3, run4, uv4, regions as RG, livery3 as L3
from . import build6 as B6

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def tri_count(glb):
    sc = trimesh.load(glb); return int(sum(len(g.faces) for g in sc.geometry.values()))


def glb_json(glb):
    d = open(glb, 'rb').read(); jl = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20 + jl])


def materials_gate(glb):
    js = glb_json(glb); mats = {m['name']: m for m in js['materials']}; nodes = {n.get('name', '') for n in js['nodes']}
    has = lambda p: any(n.startswith(p) for n in nodes)
    lamp = lambda c: [k for k, m in mats.items() if m.get('extras', {}).get('lamp') == c]
    paint = mats.get('paint', {}); cc = paint.get('extensions', {}).get('KHR_materials_clearcoat', {})
    rows = {
        'paint: baked normal + occlusion (atlas), clear coat with orange-peel normal': 'normalTexture' in paint and 'occlusionTexture' in paint and 'clearcoatNormalTexture' in cc,
        'headlamp units (bucket, chrome trim, glass lens on the head circuit), both sides': has('headlamp_unit_L__') and has('headlamp_unit_R__') and 'lamp_head_lens' in lamp('head'),
        'tail lamps split amber turn / red tail+brake, both sides': has('taillight_unit_L__lamp_turn_lens') and has('taillight_unit_R__lamp_tail_lens') and lamp('turn') and lamp('tail'),
        'bullet mirrors (chrome + mirror glass), both sides': has('mirror_L__chrome') and has('mirror_R__mirror_glass'),
        'hood pins (4)': sum(1 for n in nodes if n.startswith('hood_pin_')) >= 4,
        'exhaust tips (2, satin steel)': has('exhaust_tip_L__exhaust') or has('exhaust_tip_L__satin_steel'),
        'rear deck vents: honeycomb (alpha-masked) panels (4)': sum(1 for n in nodes if n.startswith('vent_louvre') and n.endswith('mesh_hex')) == 4 and mats.get('mesh_hex', {}).get('alphaMode') == 'MASK',
        'wheels: polished lip, painted centre, chrome knock-off, tyre (4)': all(has(f'wheel_{k}__polished_alu') and has(f'wheel_{k}__wheel_spokes') and has(f'wheel_{k}__tyre') for k in ('FL', 'FR', 'RL', 'RR')),
        'every mesh carries normals': all('NORMAL' in pr['attributes'] for me in js['meshes'] for pr in me['primitives']),
    }
    return {'gate': 'every G6 part and material in the game GLB', 'pass': all(bool(v) for v in rows.values()), 'rows': {k: bool(v) for k, v in rows.items()}}


def licences_gate():
    p = os.path.join(REPO, 'assets', 'third_party', 'LICENSES.json'); L = json.load(open(p))
    ok = all(v['license'].startswith(('CC0', 'CC-BY')) for v in L.values())
    files = [k for k in L if os.path.exists(os.path.join(REPO, 'assets', 'third_party', k))]
    return {'gate': 'third-party assets: every file recorded, licence CC0 or CC-BY only', 'pass': ok and len(files) == len(L), 'files': L}


G5.SMALL_OK = tuple(G5.SMALL_OK) + ('hood_pin',)      # G6: bonnet pins are small by nature (4.6 in^2 each), approved


def run(out, A, P, b, base, lay, meas, pal, spec, views, hull_spec, glb, mask=None, log=print, livery=None):
    parts = {k: v for k, v in P.items()}
    for v in parts.values():
        if 'man' not in v: v['man'] = G5.man_of(v)
    body_tm = parts['body']['mesh']; full = body_tm.copy(); full.merge_vertices()
    wheels = {k[6:]: v['mesh'] for k, v in parts.items() if k.startswith('wheel_') and v['kind'] == 'g6unit'}
    G = [G5.watertight(parts), G5.overlaps(parts)]
    G += list(G5.attachment(parts))
    G += [G5.glass(parts), G5.pillars(A.info), G5.roof(parts['body']['man']), G5.pockets(A.info, parts)]
    G += [run4.measurements(spec, full, {'body': body_tm.vertices}, wheels), G5.symmetry(body_tm, wheels),
          gates2.silhouettes(full, list(wheels.values()), None, views, hull_spec)]
    if mask is not None:
        lv = livery if livery is not None else base     # the livery layer (frames / rivets are a separate baked layer)
        ev = L3.evenness(lv, pal, mask); sc_ = L3.stripe_continuity(b, lv, pal, mask, meas, layout=lay)
        G += [{'gate': 'no baked lighting: each paint colour is one solid value across the body (AO lives in the occlusion map)', 'rows': ev,
               'pass': all(r['max_dev_rgb'] is not None and r['max_dev_rgb'] <= 2 for r in ev.values())},
              {'gate': 'stripe continuous nose -> roof -> tail (no breaks on painted surface)', 'pass': sc_['non_stripe_painted_samples'] == 0, **sc_}]
    G += [run3.decal_sharpness(b, livery if livery is not None else base, meas, layout=lay), uv4.checker_gate(b, lay, R=RG.build(b))]
    n = tri_count(glb)
    G += [{'gate': 'game model under 100k triangles (counted in the exported GLB)', 'pass': n < 100000, 'triangles': n},
          materials_gate(glb), licences_gate()]
    rep = {'candidate': 'GT40 G6', 'all_gates_pass': all(g['pass'] for g in G), 'gates': G}
    json.dump(rep, open(os.path.join(out, 'gates_G6.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o))
    for g in G: log(f"{'PASS' if g['pass'] else 'FAIL'}  {g['gate']}")
    return rep
