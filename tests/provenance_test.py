"""MF-T22 provenance test: every reported dimension must trace to a measured landmark or be flagged inferred/unknown,
and no basis may be AI-derived (MF-R003). Needs only the JSON records; no mesh libraries.
usage: python tests/provenance_test.py [assembly.json object.json]   (default: the G3 2024 and 2026 evidence records)
Acceptance: passes on the current G3 records; FAILS on each seeded AI-basis / untraced case below."""
import json, os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'recon'))
from provenance_check import check
E_ = os.path.join(ROOT, 'evidence/whole_truck_g3')
pairs = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else [(f'{E_}/f350_g3_assembly_{y}.json', f'{E_}/f350_object_g3.json') for y in ('2024', '2026')]
res = []


def t(name, cond, detail=''):
    res.append(cond); print('PASS' if cond else 'FAIL', name, detail if not cond else '')


for ap, op in pairs:
    A = json.load(open(ap)); O = json.load(open(op)); tag = os.path.basename(ap)
    v, s = check(A, O); t(f'{tag}: current record has no provenance violations', not v, v[:5]); print('  ', s)

    def seeded(name, mutate, expect, strict=True):
        a, o = copy.deepcopy(A), copy.deepcopy(O); mutate(a, o); vv, _ = check(a, o, strict)
        t(f'{tag}: seeded case fails - {name}', any(expect in x['item'] or expect in x['problem'] for x in vv), vv[:3])
    k = next(iter(A['parameters'])); pt = next(n for n, p in O['points'].items() if p['evidence'] == 'two_views')
    def ai_src(a, o): a['parameters'][k]['source'] = 'height read from the AI-generated reference sheet'
    def trellis(a, o): a['parameters'][k]['evidence'] = 'inferred'; a['parameters'][k]['source'] = 'scaled from TRELLIS mesh'
    def nosrc(a, o): a['parameters'][k]['evidence'] = 'measured'; a['parameters'][k]['source'] = ''
    def badcls(a, o): a['parameters'][k]['evidence'] = 'verified'
    def noobs(a, o): o['points'][pt]['observations'] = {}
    def twoview1(a, o): o['points'][pt]['observations'] = dict(list(o['points'][pt]['observations'].items())[:1])
    def aiwhy(a, o): o['points'][pt]['what'] = 'corner taken from Hunyuan3D output'
    def flux(a, o): a['parameters'][k]['evidence'] = 'inferred'; a['parameters'][k]['source'] = 'scaled from a Flux render of the truck'
    def chat(a, o): a['parameters'][k]['evidence'] = 'inferred'; a['parameters'][k]['source'] = 'ChatGPT estimated 3.2 m'
    def depth(a, o): o['points'][pt]['what'] = 'corner from a neural monocular depth map'
    hidden = ['read off the 3D model', 'scale taken from the reference image', 'estimated at 3.2 m', 'from the sheet', 'looks about right',
              'the viewer shows 3.1 m', 'copied from the downloaded file', 'per the picture of the truck', 'typical for this class', 'from the preview']
    for i, h in enumerate(hidden):
        def hid(a, o, h=h): a['parameters'][k]['evidence'] = 'inferred'; a['parameters'][k]['source'] = h; a['parameters'][k].pop('basis', None)
        seeded(f'MF-T26 hidden provenance {i+1}: {h!r} (legacy heuristic path)', hid, 'allow-list', strict=False)
        seeded(f'MF-T27 hidden provenance {i+1}: {h!r} (no basis, strict)', hid, 'basis')
    def asm_measured(a, o): a['parameters'][k]['evidence'] = 'measured'; a['parameters'][k]['source'] = 'assumed 1.9 m'; a['parameters'][k].pop('basis', None)
    seeded('MF-T26 assumption cannot back a measured value (legacy)', asm_measured, 'allow-list', strict=False)
    def owner_ok(a, o): a['parameters'][k]['evidence'] = 'measured'; a['parameters'][k]['source'] = 'owner tape measure, 2026-11-04'
    a2, o2 = copy.deepcopy(A), copy.deepcopy(O); owner_ok(a2, o2); t(f'{tag}: owner measurement passes the allow-list', not check(a2, o2)[0])
    def setb(b, ev='measured'):
        def f(a, o): a['parameters'][k]['evidence'] = ev; a['parameters'][k]['basis'] = b
        return f
    seeded('MF-T27 measured value with assumption-only basis', setb([{'kind': 'assumption', 'ref': 'assumed 1.9 m'}]), 'basis')
    seeded('MF-T27 photo_mark naming an unlisted photo', setb([{'kind': 'photo_mark', 'photos': ['Z']}]), 'unknown photo')
    seeded('MF-T27 photo_mark naming a landmark that does not exist', setb([{'kind': 'photo_mark', 'landmarks': ['no_such_point']}]), 'unknown photo')
    seeded('MF-T27 photo_mark naming nothing', setb([{'kind': 'photo_mark'}]), 'names no photo')
    seeded('MF-T27 published basis with empty ref', setb([{'kind': 'published', 'ref': ''}]), 'needs a ref')
    seeded('MF-T27 AI generator in basis ref', setb([{'kind': 'published', 'ref': 'scaled from a TRELLIS mesh'}]), 'AI-derived')
    seeded('MF-T27 invalid basis kind', setb([{'kind': 'vibes', 'ref': 'looks right'}]), 'kind')
    seeded('MF-T27 empty basis list', setb([]), 'no structured basis')
    def ok_lm(a, o): a['parameters'][k]['evidence'] = 'measured'; a['parameters'][k]['basis'] = [{'kind': 'photo_mark', 'landmarks': [pt], 'photos': ['A']}]
    a3, o3 = copy.deepcopy(A), copy.deepcopy(O); ok_lm(a3, o3); t(f'{tag}: basis naming an existing landmark and photo passes', not check(a3, o3)[0], check(a3, o3)[0][:2])
    seeded('MF-T25 Flux render as a dimension source', flux, k)
    seeded('MF-T25 chat assistant estimate as a dimension source', chat, k)
    seeded('MF-T25 neural depth map in landmark text', depth, pt)
    seeded('AI reference sheet as a dimension source', ai_src, k)
    seeded('AI mesh scale in an inferred dimension', trellis, k)
    seeded('measured dimension with no source', nosrc, k)
    seeded('unknown evidence class', badcls, k)
    seeded('landmark without photo observation', noobs, pt)
    seeded('two_views landmark seen in one photo', twoview1, pt)
    seeded('AI generator named in landmark text', aiwhy, pt)
n = sum(res); print(f'{n}/{len(res)} passed'); sys.exit(0 if all(res) else 1)
