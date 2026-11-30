"""First-run self-review: run before any vehicle is shown to Edgar.

Renders the phone-size sheet, runs every gate in the recipe (engine/vehicle/gates.py) plus the library gates when the
model is about to be served, and answers the review checklist in plain words. The verdict is READY (every review gate
passes) or NEEDS FIXES (the list of what is wrong, in Edgar's terms). A NEEDS FIXES model is not shown to Edgar.

  python -m engine.vehicle.self_review MODEL.glb --recipe recipes/vehicles/<id>.json --out evidence/<run>/<id> [--lod LOD.glb] [--served]
"""
import argparse, json, os, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
from engine.vehicle import gates as G, library_gates as LG, render as R  # noqa: E402

# checklist question -> gates that answer it, and the plain words used when one fails
CHECKLIST = [
    ('Looks like the real vehicle type (shape, stance, cab)', ['VG12', 'VG02', 'VG01']),
    ('Details a real one has are there (lamps, mirrors, grille, kit, interior)', ['VG11', 'VG06']),
    ('Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers', ['VG19']),
    ('Front end has depth (recessed grille), not a flat moulded face', ['VG20']),
    ('Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks)', ['VG21']),
    ('Crisp body lines; shut lines end on something (no stubs in open paint)', ['VG18', 'VG22']),
    ('Glass reads as glass (not blacked out, not speckled, something behind it)', ['VG05', 'VG15', 'VG06', 'VG03']),
    ('Every part is attached and seated (no floating mirrors, no sunk accessories)', ['VG04', 'VG10']),
    ('Clean modelled surface (no scan wrinkles, no photo pixels)', ['VG07']),
    ('Colours and livery are the recipe default', ['VG08']),
    ('Text and badges readable on a phone', ['VG09']),
    ('Badges, emblems, logos and plate text are their own layer', ['VG23']),
    ('Left and right match', ['VG14']),
    ('Game file under 100k triangles', ['VG13']),
    ('Workbench serves this exact file; approved masters untouched', ['VG16', 'VG17']),
]

PLAIN = {
    'VG01': 'size is off the spec', 'VG02': 'cab looks like a separate shell set on the body', 'VG03': 'windshield is not square / level',
    'VG04': 'a part is floating (not attached)', 'VG05': 'glass is dark or blacked out', 'VG06': 'no interior behind the glass',
    'VG07': 'surface is wrinkled or uses photo pixels', 'VG08': 'colours are not the default livery', 'VG09': 'text or badge too small to read',
    'VG10': 'an accessory or mounted part is not seated on the body', 'VG11': 'details are missing', 'VG12': "proportions don't match the vehicle type",
    'VG13': 'no game file under 100k triangles', 'VG14': 'left and right sides do not match', 'VG15': 'glass or livery is speckled / darkened by the shade bake',
    'VG16': 'the Workbench is not serving this file',
    'VG18': 'no crisp body crease (soft rounded slab sides)', 'VG19': 'lamps look like plastic slabs (opaque lens, nothing behind it, or flat)',
    'VG20': 'grille is a flat slab (not recessed)', 'VG21': 'toy-plastic finish (no clear coat on the paint, or crushed pure-black plastics)',
    'VG22': 'a shut line stops in open paint (black stub)', 'VG17': 'an approved master would be overwritten',
    'VG23': 'a badge, emblem, logo, brand script or plate text is still part of the body instead of the badge layer',
}


def detail(g):
    """One short evidence line per failing gate."""
    i = g['id']
    try:
        if i == 'VG01': return ', '.join(f"{k} {v['model']} m vs {v['spec']}" for k, v in g['rows'].items() if isinstance(v, dict) and not v['ok']) or f"wheel centres off {g['rows'].get('wheel_centre_max_diff_m')} m"
        if i == 'VG02': return f"{[s['part'] for s in g['separate_upper_shells']]} above the belt; overhang {g['overhang_m']} m"
        if i == 'VG03': r = g.get('rows', {}); return g.get('why') or f"fills {r.get('fill_of_box')} of its box, top/bottom width {r.get('width_top_over_bottom')}, symmetry {r.get('symmetry_iou')}"
        if i == 'VG04': return '; '.join(f"{'/'.join(f['parts'])} {f['gap_to_body_mm']} mm off" for f in g['floating'][:4])
        if i == 'VG05': return f"darkest glass shade {g.get('worst_shade')}, spread {g.get('spread')}"
        if i == 'VG06': return f"{int(g.get('interior_fraction', 0) * 100)}% of looks through the glass see an interior"
        if i == 'VG07': return f"{g['textures']} textures, {g['wrinkle_fraction'] * 100:.0f}% wrinkled paint edges"
        if i == 'VG08': return ', '.join(f"{k}: {v.get('have')} want {v.get('want')}" for k, v in g['rows'].items() if not v['ok'])
        if i == 'VG09': return ', '.join(f"{r['part']} {r.get('phone_px', 'missing')} px (need {r.get('need_px')})" for r in g['rows'] if not r['ok'])
        if i == 'VG10': return ', '.join(f"{r['part']} gap {r['gap_mm']} mm sunk {r['sunk_fraction']}" for r in g['rows'] if not r['ok'])
        if i == 'VG11': return 'missing: ' + ', '.join(g['missing'])
        if i == 'VG12': return ', '.join(f"{k} {v['model']} not in {v['range']}" for k, v in g['rows'].items() if not v['ok'])
        if i == 'VG13': return g.get('why') or f"game file {g.get('game_tris')} triangles"
        if i == 'VG14': return ', '.join(f"{'/'.join(r['pair'])} off {r['mirror_diff_m']} m" for r in g['pairs'] if not r['ok'])
        if i == 'VG15': return ', '.join(f"{r['part']} {int(r['dark_vertex_fraction'] * 100)}% dark" for r in g['rows'] if not r['ok'])
        if i == 'VG18': return f"crease left {g.get('crease_left_m')} m, right {g.get('crease_right_m')} m"
        if i == 'VG19': return '; '.join(f"{r['end']} lamp at x {r['at_m'][0]}: {', '.join(r['why'])}" for r in g['rows'] if not r['ok'])[:400] or g.get('why', '')
        if i == 'VG20': return f"grille {g.get('grille_depth_cm')} cm deep" if 'grille_depth_cm' in g else g.get('why', '')
        if i == 'VG21': return '; '.join(filter(None, [('no clear coat: ' + ', '.join(g['paint_without_clearcoat'])) if g['paint_without_clearcoat'] else '', (f"{len(g['crushed_black'])} crushed-black materials (" + ', '.join(c['material'] for c in g['crushed_black'][:4]) + ')') if g['crushed_black'] else '']))
        if i == 'VG22': return f"{g['dead_count']} line ends in open paint, e.g. {g['dead_ends'][0]['part']} at {g['dead_ends'][0]['end_m']}"
        if i == 'VG16': return f"library points at {g['rows']['library_glb']}" if 'rows' in g else g.get('why', '')
        if i == 'VG17': return ', '.join(r['vehicle'] for r in g['rows'] if not r['ok'] if 'ok' in r) or 'approved master changed or targeted'
    except Exception:
        pass
    return g.get('why', '')


def review(glb, recipe, out, lod=None, served=False, stage='review', render=True):
    t0 = time.time()
    os.makedirs(out, exist_ok=True)
    r = G.load_recipe(recipe)
    res = G.run(glb, r, lod, stage=stage)
    gl = list(res['gates'])
    if served and r.get('library', {}).get('id'):
        gl.append(LG.served(r['library']['id'], glb))
    gl.append(LG.masters(glb))
    by = {g['id']: g for g in gl}
    blocking = [g for g in gl if g['status'] in ('FAIL', 'ERROR') and (stage == 'game' or g.get('stage', 'review') == 'review')]
    sheet = None
    if render:
        sheet = R.sheet(glb, os.path.join(out, 'phone_views.jpg'), title=f"{r.get('title', r.get('id'))} - {os.path.basename(glb)}")
    checklist = []
    for q, ids in CHECKLIST:
        st = [by[i]['status'] for i in ids if i in by]
        bad = [i for i in ids if i in by and by[i]['status'] in ('FAIL', 'ERROR')]
        ans = 'no' if bad else ('yes' if any(s == 'PASS' for s in st) else 'not checked')
        if bad and stage != 'game' and all(by[i].get('stage') == 'game' for i in bad): ans = 'not yet (needed for the game only)'
        checklist.append(dict(question=q, answer=ans, because=[f"{PLAIN[i]} ({detail(by[i])})" for i in bad]))
    verdict = 'READY' if not blocking else 'NEEDS FIXES'
    rep = dict(vehicle=r.get('id'), title=r.get('title'), model=os.path.relpath(os.path.abspath(glb), ROOT), recipe=r['_path'], stage=stage,
               verdict=verdict, gates=gl, failed=[f"{g['id']} {g['name']}" for g in blocking],
               fixes=[f"{PLAIN.get(g['id'], g['name'])}: {detail(g)}" for g in blocking],
               warnings=res['warnings'], checklist=checklist, phone_views=os.path.relpath(sheet, ROOT) if sheet else None,
               size_m=res['size_m'], seconds=round(time.time() - t0, 1))
    json.dump(rep, open(os.path.join(out, 'review.json'), 'w'), indent=1, default=float)
    md = [f"# Self-review: {r.get('title')} ({os.path.basename(glb)})", '',
          f"**Verdict: {verdict}**" + ('' if verdict == 'READY' else ' (not shown to Edgar until fixed)'), '',
          f"Recipe `{r['_path']}`, type {r['type']}, size L {res['size_m'][0]} x W {res['size_m'][1]} x H {res['size_m'][2]} m (body + wheels).", '',
          '| Checklist | Answer | Why |', '|---|---|---|']
    md += [f"| {c['question']} | {c['answer']} | {'; '.join(c['because'])} |" for c in checklist]
    md += ['', '| Gate | Result |', '|---|---|'] + [f"| {g['id']} {g['name']} | {g['status']}{' (game release)' if g.get('stage') == 'game' else ''} |" for g in gl]
    if res['warnings']: md += ['', 'Warnings (do not block):'] + [f'- {w}' for w in res['warnings']]
    if sheet: md += ['', '![phone views](phone_views.jpg)']
    md += ['', 'Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.']
    open(os.path.join(out, 'REVIEW.md'), 'w').write('\n'.join(md) + '\n')
    return rep


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('glb'); ap.add_argument('--recipe', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--lod'); ap.add_argument('--served', action='store_true'); ap.add_argument('--stage', default='review', choices=['review', 'game'])
    ap.add_argument('--no-render', action='store_true')
    a = ap.parse_args()
    rep = review(a.glb, a.recipe, a.out, a.lod, a.served, a.stage, not a.no_render)
    print(rep['verdict'], rep['failed'])
    for f in rep['fixes']: print(' -', f)
