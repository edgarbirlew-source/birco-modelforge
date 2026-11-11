"""GT40 candidate G5 ("real"): structure, thickness and real parts (see build5), photoreal materials and switchable
lamps (export5), and the gates (gates5 + the G4 measurement / outline / livery gates).

usage: python -m recon.gt40_body.run5 PHOTO_DIR REPORT_JSON OUT_DIR [--owner OWNER_SPEC.json] [--atlas 8192]
"""
import argparse, json, os, time, hashlib, struct
import numpy as np, trimesh
from PIL import Image
from . import (views as VW, shell, body2, build, wheels as WH, livery as L1, livery3 as L3, livery4 as L4,
               gates as G1, gates2, run3, run4, owner as OW, uv4, regions as RG, build5 as B5, gates5 as G5, export5 as X5)

IN = VW.IN


def details_gate(glb_path):
    """Every G5 material feature present in the exported file (checked in the GLB JSON)."""
    d = open(glb_path, 'rb').read(); jl = struct.unpack('<I', d[12:16])[0]; js = json.loads(d[20:20 + jl])
    mats = {m['name']: m for m in js['materials']}; nodes = {n.get('name', '') for n in js['nodes']}
    ext = lambda m, k: k in mats.get(m, {}).get('extensions', {})
    cc = mats.get('paint', {}).get('extensions', {}).get('KHR_materials_clearcoat', {})
    lamp = lambda c: [k for k, m in mats.items() if m.get('extras', {}).get('lamp') == c]
    has = lambda p: any(n.startswith(p) for n in nodes)
    rows = {
        'paint: clear coat with an orange-peel clear-coat normal map (tiled)': 'clearcoatNormalTexture' in cc and 'KHR_texture_transform' in cc['clearcoatNormalTexture'].get('extensions', {}),
        'paint: base colour atlas + normal + occlusion/roughness/metal': all(k in mats.get('paint', {}).get('pbrMetallicRoughness', {}) for k in ('baseColorTexture', 'metallicRoughnessTexture')) and 'normalTexture' in mats.get('paint', {}),
        'glass: transmission + ior, separate windscreen, side and rear glass with rubber seals': ext('glass', 'KHR_materials_transmission') and all(has(p) for p in ('glass_windshield_C', 'glass_side_glass_L', 'glass_side_glass_R', 'glass_windshield_seal_C')),
        'headlamps: clear cover, lens, chrome reflector, bulb': all(has(p) for p in ('headlamp_cover_L', 'headlamp_lens_L', 'headlamp_reflector_L', 'headlamp_bulb_L')),
        'tail lamps: red tail/brake and amber turn lenses, reflector, bulb': all(has(p) for p in ('taillight_red_L', 'taillight_turn_L', 'taillight_reflector_L', 'taillight_bulb_L')),
        'lamp circuits switchable (head, tail + brake, turn, gauges)': all(lamp(c) for c in ('head', 'tail', 'turn', 'gauges')) and all(ext(k, 'KHR_materials_emissive_strength') for c in ('head', 'tail', 'turn') for k in lamp(c)),
        'wheel wells: liners, wishbones, coil-overs, uprights, discs, calipers': all(has(p) for p in ('body_wheelhouse', 'wishbones_FL', 'coilover_FL', 'upright_FL', 'caliper_FL')) and 'brake_disc' in mats,
        'underbody: floor pan, transaxle, exhaust pipes and mufflers to the tips': all(has(p) for p in ('body_floor_pan', 'transaxle', 'exhaust_under', 'exhaust_tips')),
        'intakes: wire mesh (alpha-masked texture) set back in the pockets': mats.get('mesh', {}).get('alphaMode') == 'MASK' and has('mesh_side_intake_L'),
        'interior: seats, dash, gauges, steering wheel, shifter, roll bar': all(has('cabin_' + p) for p in ('seats', 'dash', 'gauges', 'steering', 'shifter', 'rollbar')),
        'every mesh carries normals': all('NORMAL' in pr['attributes'] for me in js['meshes'] for pr in me['primitives']),
    }
    return {'gate': 'every G5 part and material present (checked in the GLB)', 'pass': all(rows.values()), 'rows': rows,
            'extensions': js.get('extensionsUsed', [])}


def tri_count(glb_path):
    sc = trimesh.load(glb_path); return int(sum(len(g.faces) for g in sc.geometry.values()))


def orbit_to(vec):
    v = np.asarray(vec, float); v = v / np.linalg.norm(v)
    return float(np.degrees(np.arctan2(v[1], v[0]))), float(np.degrees(np.arcsin(np.clip(v[2], -1, 1))))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('out')
    ap.add_argument('--atlas', type=int, default=8192); ap.add_argument('--owner', default=None)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    spec, prov = OW.merge(OW.load(a.owner)); json.dump({'spec': spec, 'source': prov}, open(os.path.join(a.out, 'spec_used.json'), 'w'), indent=1, default=float)
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = VW.load(a.photos, a.report)
    for v in views:
        assert man[v['file']]['sha256'] == hashlib.sha256(open(v['path'], 'rb').read()).hexdigest(), v['file']
    log(f'{len(views)} photos, hashes match the manifest')
    hull_cam, _ = shell.build(views); hull_spec, _ = shell.to_spec(hull_cam)            # CHECK ONLY
    tw = OW.template_wheel_specs_for(spec); ws = OW.wheel_specs(spec); warp = OW.warp(spec)
    b = body2.Body2(cab=body2.CAB5, crease=run4.CREASE, wheel_specs=tw); b.g3 = True; b.g4 = True; b.wheel_specs = ws
    # 1) photos -> colours and decal positions
    W0 = {k: WH.wheel_solid(sp, 36) for k, sp in WH.specs().items()}
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + [w[0] for w in W0.values()])
    occ.vertices = occ.vertices * IN
    proj = L1.project(b, views, occ, log=log)
    pal, pal_ev = L3.sample_palette(proj['col'].astype(np.float32), proj['seen'], log=log)
    cls, _ = L1.classify(proj['col'], proj['seen'])
    meas = L1.measure(b, proj); w, w_ev = L3.stripe_half_width(proj, cls)
    meas['stripe_half_width_in'] = w; b.stripe_half_width = w
    paint = spec['paint']; metallic = bool(paint.get('metallic', False))
    if paint.get('hex'):
        h = paint['hex'].lstrip('#'); pal['blue'] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    log(f'palette {pal}; stripe half-width {w} in')
    # 2) geometry: one dense surface, three LODs
    A = B5.Assembly(b, log=log); L = {}
    for lod in (0, 1, 2): L[lod] = A.build(lod)
    counts = {k: sum(len(v['mesh'].faces) for v in P.values()) for k, P in L.items()}; names = {k: list(P) for k, P in L.items()}
    parts = L[0]; info0 = dict(A.info)
    # 3) surface maps (G5: openings, seals, lamps, vents and gaps are geometry, not paint)
    lay = uv4.Layout(b, a.atlas); log(f'even UV layout: {lay.describe()}')
    base, H, M, mask, metric, lay = L4.render(b, meas, pal, out_size=a.atlas, log=log, layout=lay, g5=True)
    nrm = L4.normal_map(H, metric); orm = L4.orm_map(H, M)
    if metallic: orm[..., 2] = np.where(M == 0, 150, orm[..., 2]); orm[..., 1] = np.where(M == 0, 95, orm[..., 1])
    for name, im in (('base', base), ('normal', nrm), ('orm', orm)):
        Image.fromarray(im).save(os.path.join(a.out, f'atlas_{name}.png'))
    ev = L3.evenness(base, pal, mask); sc_ = L3.stripe_continuity(b, base, pal, mask, meas, layout=lay)
    # 4) export
    tb, tn, to = L4.tyre_maps(2048); tyre = tuple(Image.fromarray(x) for x in (tb, tn, to))
    mp = {k: Image.fromarray(v) for k, v in (('base', base), ('normal', nrm), ('orm', orm))}
    glbs = {}
    for lod, P_ in L.items():
        sz = {0: a.atlas, 1: a.atlas // 2, 2: a.atlas // 4}[lod]
        m_ = mp if sz == a.atlas else {k: v.resize((sz, sz), Image.LANCZOS) for k, v in mp.items()}
        g = os.path.join(a.out, f'gt40_candidate_G5_lod{lod}.glb')
        used = X5.export(g, b, P_, m_, tyre, lay, A.ds.V, A.ds.ST, warp); glbs[lod] = g
        log(f'GLB LOD{lod} {os.path.getsize(g) / 1e6:.1f} MB, {tri_count(g)} triangles, extensions {used}')
    # 5) gates (model frame = owner frame: the GT40 owner spec needs no warp)
    assert getattr(warp, 'identity', False), 'G5 gates assume the identity warp'
    body_tm = parts['body']['mesh']; wheel_meshes = {k[6:]: v['mesh'] for k, v in parts.items() if v['kind'] == 'wheel'}
    full = body_tm.copy(); full.merge_vertices()
    E = {'gate': 'no baked lighting: each paint colour is one solid value across the body', 'rows': ev,
         'pass': all(r['max_dev_rgb'] is not None and r['max_dev_rgb'] <= 2 for r in ev.values()), 'photo_pixels_in_texture': 0}
    S = {'gate': 'stripe continuous nose -> roof -> tail (no breaks on painted surface)', 'pass': sc_['non_stripe_painted_samples'] == 0, **sc_}
    lab = np.asarray(parts['body']['labels']); mir = np.unique(body_tm.faces[np.isin(lab, [B5.LID5['mirror'], B5.LID5['mirror_glass']])])
    Pm = {'mirror': {'vertices': body_tm.vertices[mir]}}
    G = G5.all_geometry(A, parts, counts, names)
    keep = np.setdiff1d(np.arange(len(body_tm.vertices)), mir)        # outer dimensions without the mirrors (as G4)
    G += [run4.measurements(dict(spec, height=body2.ROOF5), full, {'body': body_tm.vertices[keep]}, wheel_meshes),
          G5.symmetry(body_tm, wheel_meshes),
          gates2.silhouettes(full, list(wheel_meshes.values()), None, views, hull_spec),
          E, run3.decal_sharpness(b, base, meas, layout=lay), S, run3.mirrors_gate(Pm), uv4.checker_gate(b, lay, R=RG.build(b)),
          details_gate(glbs[0]),
          {'gate': 'exported triangle counts (GLB): LOD0 under 100k', 'pass': tri_count(glbs[0]) < 100000,
           'triangles': {k: tri_count(g) for k, g in glbs.items()}}]
    rep = {'candidate': 'GT40 G5', 'built': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'all_gates_pass': all(g['pass'] for g in G),
           'gates': G, 'spec': spec, 'spec_source': prov, 'crease': run4.CREASE, 'palette': {k: list(v) for k, v in pal.items()},
           'palette_evidence': pal_ev, 'stripe_width': w_ev, 'paint': paint, 'uv_layout': lay.describe(),
           'lods': {k: {'triangles': counts[k], 'parts': len(names[k])} for k in counts}}
    json.dump(rep, open(os.path.join(a.out, 'gates_G5.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o))
    for g in G: log(f"{'PASS' if g['pass'] else 'FAIL'}  {g['gate']}")
    # 6) render jobs: photo cameras, orbit, and the close-ups the gate asks for (metres; x forward, y left, z up)
    jobs = [{'name': 'cam_' + v['file'][13:-4], 'size': list(v['size']), 'K': v['K'].tolist(), 'R': v['R'].tolist(), 't': np.asarray(v['t']).ravel().tolist(), 'scale': 0.5} for v in VW.primary(views)]
    jobs += [{'name': f'orbit_{az}', 'size': [1280, 720], 'orbit': [az, el, 8.0], 'lens': 45} for az, el in ((90, 3), (35, 16), (145, 16), (0, 5), (180, 7), (-35, 16), (-90, 3), (-145, 30))]
    jobs += [{'name': 'orbit_top', 'size': [1280, 720], 'orbit': [0.01, 89.0, 8.0], 'lens': 45}]
    c = lambda k: (np.asarray(info0[k]['loop']['P']).mean(0) * IN).round(4).tolist()
    ax = lambda k: np.asarray(info0[k]['axis'])
    ws_ = np.asarray(info0[('windshield', 'C')]['loop']['P']); corner = ws_[np.argmax(ws_[:, 2] + 0.3 * ws_[:, 1])] * IN
    sg = np.asarray(info0[('side_glass', 'L')]['loop']['P']); wsL = ws_[ws_[:, 1] > 10]
    pil = lambda sgn: ((wsL[np.argmin(np.abs(wsL[:, 2] - 33.5))] + sg[np.argmin(np.linalg.norm(sg - wsL[np.argmin(np.abs(wsL[:, 2] - 33.5))], axis=1))]) / 2 * [1, sgn, 1] * IN).round(4).tolist()
    fl = (np.asarray(ws['FL']['center']) * IN).round(4).tolist()
    ia, ie = orbit_to(ax(('side_intake', 'L'))); ha, he = orbit_to(ax(('headlamp', 'L'))); ta, te = orbit_to(ax(('taillight', 'L')))
    on = dict(head=True, tail=True); off = {}
    jobs += [
        {'name': 'close_pillar_L_front34', 'size': [1600, 1000], 'orbit': [32, 10, 2.4], 'lens': 50, 'target': pil(1)},
        {'name': 'close_pillar_L_low', 'size': [1600, 1000], 'orbit': [78, 1, 2.6], 'lens': 50, 'target': pil(1)},
        {'name': 'close_pillar_R_front34', 'size': [1600, 1000], 'orbit': [-32, 10, 2.4], 'lens': 50, 'target': pil(-1)},
        {'name': 'close_pillar_R_low', 'size': [1600, 1000], 'orbit': [-78, 1, 2.6], 'lens': 50, 'target': pil(-1)},
        {'name': 'close_windshield_seal', 'size': [1600, 1000], 'orbit': [25, 28, 0.55], 'lens': 50, 'target': corner.round(4).tolist()},
        {'name': 'close_headlamp_off', 'size': [1600, 1000], 'orbit': [ha + 18, he + 8, 0.9], 'lens': 50, 'target': c(('headlamp', 'L')), 'lamps': off},
        {'name': 'close_headlamp_on', 'size': [1600, 1000], 'orbit': [ha + 18, he + 8, 0.9], 'lens': 50, 'target': c(('headlamp', 'L')), 'lamps': on, 'dusk': True},
        {'name': 'close_taillight_off', 'size': [1600, 1000], 'orbit': [ta - 15, te + 8, 0.8], 'lens': 50, 'target': c(('taillight', 'L')), 'lamps': off},
        {'name': 'close_taillight_on', 'size': [1600, 1000], 'orbit': [ta - 15, te + 8, 0.8], 'lens': 50, 'target': c(('taillight', 'L')), 'lamps': dict(tail=True, brake=True, turn=True), 'dusk': True},
        {'name': 'close_wheel_brakes', 'size': [1600, 1000], 'orbit': [78, 4, 1.25], 'lens': 50, 'target': fl},
        {'name': 'close_gap_edge', 'size': [1600, 1000], 'orbit': [100, 14, 0.5], 'lens': 50, 'target': [-0.336, 0.84, 0.60]},
        {'name': 'close_intake_depth', 'size': [1600, 1000], 'orbit': [ia, ie, 0.9], 'lens': 40, 'target': c(('side_intake', 'L'))},
        {'name': 'close_interior', 'size': [1600, 1000], 'orbit': [80, 24, 1.3], 'lens': 35, 'target': [0.0, 0.25, 0.62]},       # through the left side glass
        {'name': 'night', 'size': [1600, 1000], 'orbit': [24, 9, 6.5], 'lens': 40, 'target': [0.6, 0.0, 0.45], 'lamps': dict(head=True, tail=True, gauges=True), 'night': True},
        {'name': 'night_rear', 'size': [1600, 1000], 'orbit': [158, 10, 5.5], 'lens': 40, 'target': [-1.0, 0.0, 0.45], 'lamps': dict(tail=True, brake=True, turn=True), 'night': True},
    ]
    json.dump(jobs, open(os.path.join(a.out, 'render_jobs.json'), 'w'))
    log('done')


if __name__ == '__main__':
    main()
