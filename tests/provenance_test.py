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

    def seeded(name, mutate, expect):
        a, o = copy.deepcopy(A), copy.deepcopy(O); mutate(a, o); vv, _ = check(a, o)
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
        def hid(a, o, h=h): a['parameters'][k]['evidence'] = 'inferred'; a['parameters'][k]['source'] = h
        seeded(f'MF-T26 hidden provenance {i+1}: {h!r}', hid, 'allow-list')
    def asm_measured(a, o): a['parameters'][k]['evidence'] = 'measured'; a['parameters'][k]['source'] = 'assumed 1.9 m'
    seeded('MF-T26 assumption cannot back a measured value', asm_measured, 'allow-list')
    def owner_ok(a, o): a['parameters'][k]['evidence'] = 'measured'; a['parameters'][k]['source'] = 'owner tape measure, 2026-11-04'
    a2, o2 = copy.deepcopy(A), copy.deepcopy(O); owner_ok(a2, o2); t(f'{tag}: owner measurement passes the allow-list', not check(a2, o2)[0])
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
