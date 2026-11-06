"""GT40 candidate G4 tests (photoreal: car paint under a clear coat, texture-space detail, sharper creases, metal wheels,
see-through glass with an interior, owner specs that rebuild the model).

    python tests/gt40_g4_test.py [RUN_DIR]

Part A (always, no photos needed): rebuilds G4 from body2 + the committed G4 livery layout
(fixtures/gt40/g4_livery_layout.json): geometry gates, crease sharpness against G3, surface maps on a small atlas,
the exported GLB (clear coat, transmission, normals on every mesh), the wheels, and an owner-spec rebuild.
Part B (with a run of recon/gt40_body/run4.py + photoreal.py): the run's gate report and the photoreal match gate.
"""
import json, os, sys, tempfile, struct
import numpy as np, trimesh
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from recon.gt40_body import body2, build2, gates2, build, livery3 as L3, livery4 as L4, export4 as X4, wheels as WH, owner as OW, run4, uv4, regions as RG

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

fx = json.load(open(os.path.join(ROOT, 'fixtures/gt40/g4_livery_layout.json')))
pal = {k: tuple(v) for k, v in fx['palette'].items()}; meas = fx['layout']

def make(spec):
    tw = OW.template_wheel_specs_for(spec); ws = OW.wheel_specs(spec)
    b = body2.Body2(crease=run4.CREASE, wheel_specs=tw); b.g3 = True; b.g4 = True; b.wheel_specs = ws
    b.stripe_half_width = meas['stripe_half_width_in']; return b, ws

spec, _ = OW.merge(None); b, ws = make(spec)
L = {lod: build2.assemble(b, lod, log=lambda s: None) for lod in (0, 1, 2)}
full, fid, st, P, inner, W = L[0]; Wm = [w[0] for w in W.values()]
g = gates2.holes(full, Wm, inner); ok('A1 no holes (body, wheels, interior)', g['pass'], {k: g[k] for k in ('open_edges', 'non_manifold_edges', 'interior_open_edges')})
g = gates2.floating(full, P, Wm, inner); ok('A2 no floating pieces', g['pass'], {k: g[k] for k in ('body_components', 'parts_not_attached', 'interior_components')})
g = gates2.overlaps(b, full, fid, P, Wm, inner); ok('A3 no gaps or overlapping surfaces', g['pass'], {k: g[k] for k in ('faces_in_two_parts', 'wheel_body_min_gap_in', 'interior_min_gap_to_skin_in')})
g = gates2.symmetry(full, Wm, inner); ok('A4 left/right symmetric', g['pass'], g['mirror_vertex_dist_in'])
g = run4.measurements(spec, full, {k: p['vertices'] for k, p in P.items()}, {k: w[0] for k, w in W.items()})
ok('A5 measurements within 3% of the spec with the sharper creases', g['pass'], {k: v['diff_pct'] for k, v in g['rows'].items()})
c = {k: build2.tri_count(v[0], v[4], v[5]) for k, v in L.items()}
ok('A6 LOD0 under 80k triangles (detail is in textures), 2 lower LODs', gates2.budget(c)['pass'] and c[0]['total'] < 80000, {k: v['total'] for k, v in c.items()})

# A7 creases: the surface turns faster across the fender peaks / nose / tail edges than G3's (max turning per inch)
def turning(bb, s):
    u = np.linspace(0.02, 0.98, 1500); S = np.full_like(u, s)
    Pp = bb.eval(S, u); N = build.surface_normals(bb, S, u)
    ang = np.arccos(np.clip((N[1:] * N[:-1]).sum(1), -1, 1)); ds = np.linalg.norm(np.diff(Pp, axis=0), axis=1)
    return float(np.degrees(ang / np.maximum(ds, 1e-3)).max())
g3b = body2.Body2(); rows = {}
for s in (0.2, 0.35, 0.75, 0.9):
    rows[s] = (round(turning(b, s), 1), round(turning(g3b, s), 1))
ok('A7 sharper body lines than G3 (fender peaks, nose, tail; max turn deg/in, G4 vs G3)',
   all(a >= 1.15 * c_ for a, c_ in rows.values()), rows)

# A8-A10 surface maps on a small atlas
lay = uv4.Layout(b, 1024)
base, H, M, mask, metric, lay = L4.render(b, meas, pal, out_size=1024, log=lambda s: None, layout=lay)
ck = uv4.checker_gate(b, lay, R=RG.build(b))
ok('A7b checker test: even paint mapping on every panel (square texels, flat tail and nose charts)', ck['pass'], ck['rows'])
ids = sorted(int(i) for i in np.unique(M))
ok('A8 texture detail present: seals, chrome, black mesh, lamp reflectors, recesses and dark panel gaps, tail lenses',
   all(i in ids for i in (1, 2, 3, 4, 5, 6)), ids)
nrm = L4.normal_map(H, metric); orm = L4.orm_map(H, M)
ok('A9 normal map carries panel gaps and detail (not flat)', float((np.abs(nrm[..., :2].astype(int) - 128) > 6).mean()) > 0.01,
   round(float((np.abs(nrm[..., :2].astype(int) - 128) > 6).mean()), 4))
ev = L3.evenness(base, pal, mask)
ok('A10 paint + decals are one solid colour layer (no baked lighting)', all(r['max_dev_rgb'] is not None and r['max_dev_rgb'] <= 2 for r in ev.values()), ev)
sc = L3.stripe_continuity(b, base, pal, mask, meas, layout=lay)
ok('A11 stripe continuous nose -> roof -> tail', sc['non_stripe_painted_samples'] == 0, sc['breaks'])

# A12-A14 exported GLB
tb, tn, to = L4.tyre_maps(512)
mp = {'base': Image.fromarray(base), 'normal': Image.fromarray(nrm), 'orm': Image.fromarray(orm)}
scn, ext = X4.scene(b, P, inner, W, mp, tuple(Image.fromarray(x) for x in (tb, tn, to)), ws, layout=lay)
tmp = os.path.join(tempfile.mkdtemp(), 'g4.glb'); scn.export(tmp); used = X4.patch_extensions(tmp, ext)
d = open(tmp, 'rb').read(); jl = struct.unpack('<I', d[12:16])[0]; js = json.loads(d[20:20 + jl]); mats = {m['name']: m for m in js['materials']}
ok('A12 clear coat on paint (decals under it), glass with transmission + ior',
   'KHR_materials_clearcoat' in mats['paint'].get('extensions', {}) and 'KHR_materials_transmission' in mats['glass_side'].get('extensions', {})
   and 'KHR_materials_ior' in mats['glass_side'].get('extensions', {}), used)
ok('A13 every mesh has normals (web viewers shade one without them black)',
   all('NORMAL' in pr['attributes'] for me in js['meshes'] for pr in me['primitives']),
   [me['name'] for me in js['meshes'] if any('NORMAL' not in pr['attributes'] for pr in me['primitives'])])
gd = run4.details_gate(tmp, P, inner, W, {'gap_texels': int(((mask & 2) > 0).sum()), 'rivet_texels': int(((M == 2) & (H > 0.04) & (H < 0.07)).sum()),
                                           'chrome_texels': int((M == 2).sum()), 'seal_texels': int((M == 1).sum()), 'mesh_texels': int((M == 3).sum()),
                                           'rollbar': True, 'spinners': True, 'spoiler_lip_in': b.lip,
                                           'dark_gap_texels': int(((M == 5) & ((mask & 2) > 0)).sum())})
ok('A14 every listed photoreal detail present in the GLB', gd['pass'], [k for k, v in gd['rows'].items() if not v])

# A15 wheels: knock-off cap + polished lip, watertight; tyre lettering raised in the normal map
wm, lab = WH.wheel_solid(WH.specs()['FL'], spinner=True)
ok('A15 wheel: chrome lip + knock-off cap, one watertight solid', wm.is_watertight and len(wm.split(only_watertight=False)) == 1 and (lab == 1).sum() > 0,
   {'tris': len(wm.faces), 'chrome_faces': int((lab == 1).sum())})
ok('A16 tyre: raised GOODYEAR lettering in the normal map', float((np.abs(tn[..., :2].astype(int) - 128) > 10).mean()) > 0.002)

# A17 owner spec: their numbers win, model rebuilt to them
own = {'length': 168.0, 'wheelbase': 96.5, 'height': 40.0, 'track_rear': 60.0, 'ride_height_change': -0.5,
       'tyre_front': {'od': 25.5, 'width': 9.0}, 'tyre_rear': {'od': 27.0, 'width': 11.5}, 'paint': {'code': 'ford_liquid_blue_metallic'}}
spec2, prov2 = OW.merge(own); b2, ws2 = make(spec2); warp = OW.warp(spec2)
full2, fid2, st2, P2, inner2, W2 = build2.assemble(b2, 0, log=lambda s: None)
g = run4.measurements(spec2, full2, {k: warp(p['vertices']) for k, p in P2.items()}, {k: w[0] for k, w in W2.items()})
Pn, Nn = warp(P2['paint']['vertices'], np.vstack([np.zeros((1, 3)), np.ones((len(P2['paint']['vertices']) - 1, 3))]))
ok('A18 owner rebuild: warped normals are finite (a NaN breaks the GLB)', np.isfinite(Nn).all())
ok('A17 owner numbers win: rebuilt model within 3% of the owner spec', g['pass'] and prov2['length'] == 'owner' and spec2['paint']['metallic'],
   {k: (v['measured_in'], v['target_in']) for k, v in g['rows'].items()})

if len(sys.argv) > 1:
    rep = json.load(open(os.path.join(sys.argv[1], 'gates_G4.json')))
    ok('B1 all G4 gates pass in the run report', rep['all_gates_pass'], [g['gate'] for g in rep['gates'] if not g['pass']])
    s = [g for g in rep['gates'] if g['gate'].startswith('silhouette')][0]
    ok('B2 silhouette shape within 3% of all 12 photos', s['pass'], [(r['file'][13:-4], r['outline_dev_vs_photo_scale_aligned_pct']) for r in s['rows']])
    pr = json.load(open(os.path.join(sys.argv[1], 'photoreal_gate.json')))
    ok('B3 photoreal match: paint colour within dE2000 6 of every photo', all(r['colour_pass'] for r in pr['rows']) and len(pr['rows']) == 8,
       [(r['photo'][13:-4], r['paint_dE2000']) for r in pr['rows']])
    ck = [g for g in rep['gates'] if g['gate'].startswith('checker')][0]
    ok('B5 checker test at 8k: no stretched decals', ck['pass'], ck['rows'])
    ok('B4 photoreal match: paint shine >= 60 % of the photo, with highlights', all(r['shine_pass'] for r in pr['rows']),
       [(r['photo'][13:-4], r['render_paint']['gloss_index'], r['photo_paint']['gloss_index']) for r in pr['rows']])

print(f"{sum(r['pass'] for r in results)}/{len(results)} pass")
if len(sys.argv) > 1: json.dump(results, open(os.path.join(sys.argv[1], 'tests_gt40_g4.json'), 'w'), indent=1)
sys.exit(0 if all(r['pass'] for r in results) else 1)
