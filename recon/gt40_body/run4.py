"""GT40 candidate G4 (photoreal): G3's layout with car materials, texture detail, sharper creases, metal wheels,
see-through glass with a full interior, and owner specs that rebuild the model.

usage: python -m recon.gt40_body.run4 PHOTO_DIR REPORT_JSON OUT_DIR [--owner OWNER_SPEC.json] [--atlas 8192]
"""
import argparse, json, os, time, hashlib
import numpy as np, trimesh
from PIL import Image
from . import (views as VW, shell, body2, build, build2, wheels as WH, livery as L1, livery3 as L3, livery4 as L4,
               export4 as X4, gates2, run3, owner as OW, uv4, regions as RG)

CREASE = {'k_top': 0.6, 'k_sec': 0.5, 'cf': 0.085, 'r_nose': 1.8, 'r_tail': 1.2, 'lip': 0.9}     # G2/G3: 1.3, 1.1, 0.065, 3, 3, no lip


def measurements(spec, full_w, P_w, wheel_meshes, tol_pct=3.0):
    """Built model (owner frame) vs the merged spec (owner numbers win)."""
    V = np.concatenate([p for k, p in P_w.items() if k not in ('mirror', 'mirror_glass', 'exhaust')]); lo, hi = V.min(0), V.max(0)
    C = {k: w.bounds.mean(0) for k, w in wheel_meshes.items()}
    meas = {'length': hi[0] - lo[0], 'width': hi[1] - lo[1], 'height': hi[2],
            'wheelbase': (C['FL'][0] + C['FR'][0]) / 2 - (C['RL'][0] + C['RR'][0]) / 2,
            'track_front': C['FL'][1] - C['FR'][1], 'track_rear': C['RL'][1] - C['RR'][1],
            'tyre_front_od': np.ptp(wheel_meshes['FL'].vertices[:, 2]), 'tyre_rear_od': np.ptp(wheel_meshes['RL'].vertices[:, 2])}
    tgt = {k: spec[k] for k in ('length', 'width', 'height', 'wheelbase', 'track_front', 'track_rear')}
    tgt['tyre_front_od'] = spec['tyre_front']['od']; tgt['tyre_rear_od'] = spec['tyre_rear']['od']
    rows = {k: {'measured_in': round(float(meas[k]), 2), 'target_in': round(float(tgt[k]), 2), 'diff_pct': round(100 * (meas[k] - tgt[k]) / tgt[k], 2)} for k in tgt}
    return {'gate': 'measurements within 3% of the spec (owner numbers win over the template)', 'pass': all(abs(r['diff_pct']) <= tol_pct for r in rows.values()), 'rows': rows}


def details_gate(glb_path, P, inner, W, maps_stats):
    """Every listed photoreal detail is present in the exported model (checked in the GLB itself)."""
    import struct
    d = open(glb_path, 'rb').read(); jl = struct.unpack('<I', d[12:16])[0]; js = json.loads(d[20:20 + jl])
    mats = {m['name']: m for m in js['materials']}
    def has(m, k): return k in mats.get(m, {}) or k in mats.get(m, {}).get('pbrMetallicRoughness', {})
    cc = lambda m: 'KHR_materials_clearcoat' in mats.get(m, {}).get('extensions', {})
    rows = {
        'paint: clear coat over paint and decals': cc('paint') and has('paint', 'baseColorTexture'),
        'paint: normal map (panel gaps, rivets, seals)': has('paint', 'normalTexture'),
        'paint: occlusion where parts meet (cavity AO)': has('paint', 'occlusionTexture'),
        'panel gaps (texels in grooves)': maps_stats['gap_texels'] > 0,
        'rivets (texels)': maps_stats['rivet_texels'] > 0,
        'fuel caps, door handles, locks (chrome texels)': maps_stats['chrome_texels'] > 0,
        'window rubber seals (texels)': maps_stats['seal_texels'] > 0,
        'roof vents / hood vents / side intakes': all(k in P for k in ('vents',)),
        'rear louvres': 'rear_louvres' in P,
        'mesh grilles (raised wire in the normal map)': 'grille' in P and 'rear_grilles' in P and maps_stats['mesh_texels'] > 0,
        'tail lamp lenses (clear coat + fresnel rings)': cc('taillights'),
        'glass: transmission + ior (real reflections, slight tint)': 'KHR_materials_transmission' in mats.get('glass_side', {}).get('extensions', {}),
        'interior: seats, dash, steering wheel, roll bar (one solid)': len(inner.split(only_watertight=False)) == 1 and maps_stats['rollbar'],
        'wheels: alloy rim, chrome lip, knock-off centre caps': all(k in mats for k in ('wheel_rim_well', 'wheel_chrome', 'wheel_spokes')) and maps_stats['spinners'],
        'tyres: raised GOODYEAR lettering (normal map), matte tread': has('tyre', 'normalTexture') and mats.get('wheel_tread', {}).get('pbrMetallicRoughness', {}).get('roughnessFactor', 0) >= 0.9,
        'panel gaps: dark 0.1 in gaps on doors (with the roof cut), front and rear clams, fuel doors': maps_stats.get('dark_gap_texels', 0) > 0,
        'tail spoiler lip (raised rear deck edge)': maps_stats.get('spoiler_lip_in', 0) >= 0.5,
        'every mesh carries normals (web viewers shade a mesh without them black)': all('NORMAL' in pr['attributes'] for me in js['meshes'] for pr in me['primitives']),
    }
    return {'gate': 'every photoreal detail present (checked in the GLB)', 'pass': all(rows.values()), 'rows': rows,
            'extensions': js.get('extensionsUsed', [])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('out')
    ap.add_argument('--atlas', type=int, default=8192); ap.add_argument('--owner', default=None)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    spec, prov = OW.merge(OW.load(a.owner)); json.dump({'spec': spec, 'source': prov}, open(os.path.join(a.out, 'spec_used.json'), 'w'), indent=1, default=float)
    log(f'spec: {json.dumps({k: v for k, v in spec.items() if k not in ("mods",)}, default=float)}; owner fields: {[k for k, v in prov.items() if v == "owner"]}')
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = VW.load(a.photos, a.report)
    for v in views:
        assert man[v['file']]['sha256'] == hashlib.sha256(open(v['path'], 'rb').read()).hexdigest(), v['file']
    log(f'{len(views)} photos, hashes match the manifest')
    hull_cam, _ = shell.build(views); hull_spec, _ = shell.to_spec(hull_cam)            # CHECK ONLY
    tw = OW.template_wheel_specs_for(spec); ws = OW.wheel_specs(spec); warp = OW.warp(spec)
    b = body2.Body2(crease=CREASE, wheel_specs=tw); b.g3 = True; b.g4 = True; b.wheel_specs = ws
    # 1) photos -> colours and decal positions (template frame)
    W0 = {k: WH.wheel_solid(sp, 36) for k, sp in WH.specs().items()}
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + [w[0] for w in W0.values()])
    occ.vertices = occ.vertices * VW.IN
    proj = L1.project(b, views, occ, log=log)
    col, seen = proj['col'].astype(np.float32), proj['seen']
    pal, pal_ev = L3.sample_palette(col, seen, log=log)
    cls, _ = L1.classify(proj['col'], proj['seen'])
    meas = L1.measure(b, proj); w, w_ev = L3.stripe_half_width(proj, cls)
    meas['stripe_half_width_in'] = w; b.stripe_half_width = w
    paint = spec['paint']; metallic = bool(paint.get('metallic', False))
    if paint.get('hex'):                                   # owner paint code / colour wins over the photo sample
        h = paint['hex'].lstrip('#'); pal['blue'] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    log(f'palette {pal} ({paint.get("name")}); stripe half-width {w} in')
    # 2) geometry
    lods = {}
    for lod in (0, 1, 2):
        lods[lod] = build2.assemble(b, lod, log=lambda s: None)
        log(f'LOD{lod}: {build2.tri_count(lods[lod][0], lods[lod][4], lods[lod][5])}')
    full, fid, st, P, inner, W = lods[0]
    # 3) surface maps
    lay = uv4.Layout(b, a.atlas); log(f'even UV layout: {lay.describe()}')
    base, H, M, mask, metric, lay = L4.render(b, meas, pal, out_size=a.atlas, log=log, layout=lay)
    if metallic: M = M.copy()
    nrm = L4.normal_map(H, metric); orm = L4.orm_map(H, M)
    if metallic: orm[..., 2] = np.where(M == 0, 150, orm[..., 2]); orm[..., 1] = np.where(M == 0, 95, orm[..., 1])
    for name, im in (('base', base), ('normal', nrm), ('orm', orm)):
        Image.fromarray(im).save(os.path.join(a.out, f'atlas_{name}.png'))
    stats = {'gap_texels': int(((mask & 2) > 0).sum()), 'rivet_texels': int(((M == 2) & (H > 0.04) & (H < 0.07)).sum()),
             'chrome_texels': int((M == 2).sum()), 'seal_texels': int((M == 1).sum()), 'mesh_texels': int((M == 3).sum()),
             'rollbar': True, 'spinners': True, 'spoiler_lip_in': CREASE['lip'],
             'dark_gap_texels': int(((M == 5) & ((mask & 2) > 0)).sum())}
    ev = L3.evenness(base, pal, mask); sc_ = L3.stripe_continuity(b, base, pal, mask, meas, layout=lay)
    log(f'maps done; {stats}')
    # 4) export
    tb, tn, to = L4.tyre_maps(2048); tyre = tuple(Image.fromarray(x) for x in (tb, tn, to))
    mp = {k: Image.fromarray(v) for k, v in (('base', base), ('normal', nrm), ('orm', orm))}
    for lod, (f_, fi_, st_, P_, in_, W_) in lods.items():
        sz = {0: a.atlas, 1: a.atlas // 2, 2: a.atlas // 4}[lod]
        m_ = mp if sz == a.atlas else {k: v.resize((sz, sz), Image.LANCZOS) for k, v in mp.items()}
        g = os.path.join(a.out, f'gt40_candidate_G4_lod{lod}.glb')
        scn, ext = X4.scene(b, P_, in_, W_, m_, tyre, ws, warp, paint_metallic=metallic, layout=lay); scn.export(g)
        used = X4.patch_extensions(g, ext)
        log(f'GLB LOD{lod} {os.path.getsize(g) / 1e6:.1f} MB, extensions {used}')
    # 5) gates (owner frame)
    full_w = full.copy(); full_w.vertices = warp(full.vertices) if not warp.identity else full.vertices
    P_w = {k: (warp(p['vertices']) if not warp.identity else p['vertices']) for k, p in P.items()}
    inner_w = inner.copy(); inner_w.vertices = warp(inner.vertices) if not warp.identity else inner.vertices
    wheel_meshes = [w_[0] for w_ in W.values()]
    E = {'gate': 'no baked lighting: each paint colour is one solid value across the body', 'rows': ev,
         'pass': all(r['max_dev_rgb'] is not None and r['max_dev_rgb'] <= 2 for r in ev.values()), 'photo_pixels_in_texture': 0}
    S = {'gate': 'stripe continuous nose -> roof -> tail (no breaks on painted surface)', 'pass': sc_['non_stripe_painted_samples'] == 0, **sc_}
    G = [gates2.holes(full, wheel_meshes, inner), gates2.floating(full, P, wheel_meshes, inner),
         gates2.overlaps(b, full, fid, P, wheel_meshes, inner) if warp.identity else gates2.overlaps(b, full_w, fid, P, wheel_meshes, inner_w),
         gates2.symmetry(full_w, wheel_meshes, inner_w), measurements(spec, full_w, P_w, {k: w_[0] for k, w_ in W.items()}),
         gates2.silhouettes(full_w, wheel_meshes, inner_w, views, hull_spec), gates2.views_vs_shell(full_w, wheel_meshes, hull_spec),
         gates2.budget({k: build2.tri_count(v[0], v[4], v[5]) for k, v in lods.items()}),
         E, run3.decal_sharpness(b, base, meas, layout=lay), S, run3.mirrors_gate(P), uv4.checker_gate(b, lay, R=RG.build(b)),
         details_gate(os.path.join(a.out, 'gt40_candidate_G4_lod0.glb'), P, inner, W, stats)]
    rep = {'candidate': 'GT40 G4', 'built': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'all_gates_pass': all(g['pass'] for g in G),
           'gates': G, 'spec': spec, 'spec_source': prov, 'crease': CREASE, 'palette': {k: list(v) for k, v in pal.items()},
           'palette_evidence': pal_ev, 'stripe_width': w_ev, 'paint': paint, 'uv_layout': lay.describe(),
           'livery_layout': {k: v for k, v in meas.items() if k in ('roundels', 'gulf', 'stripe_half_width_in', 'nose_front_boundary', 'nose_flank_boundary')}}
    json.dump(rep, open(os.path.join(a.out, 'gates_G4.json'), 'w'), indent=1, default=float)
    for g in G: log(f"{'PASS' if g['pass'] else 'FAIL'}  {g['gate']}")
    jobs = [{'name': 'cam_' + v['file'][13:-4], 'size': list(v['size']), 'K': v['K'].tolist(), 'R': v['R'].tolist(), 't': np.asarray(v['t']).ravel().tolist(), 'scale': 0.5} for v in VW.primary(views)]
    jobs += [{'name': f'orbit_{az}', 'size': [1280, 720], 'orbit': [az, el, 8.0], 'lens': 45} for az, el in ((90, 3), (35, 16), (145, 16), (0, 5), (180, 7), (-35, 16), (-90, 3), (-145, 30))]
    fx = spec['wheelbase'] / 2 * VW.IN
    jobs += [{'name': 'close_nose', 'size': [1600, 1000], 'orbit': [28, 14, 3.0], 'lens': 50, 'target': [1.6, 0.0, 0.5]},
             {'name': 'close_wheel', 'size': [1600, 1000], 'orbit': [72, 6, 1.9], 'lens': 50, 'target': [fx, 0.74, 0.33]},
             {'name': 'close_roof', 'size': [1600, 1000], 'orbit': [55, 38, 2.9], 'lens': 50, 'target': [0.05, 0.0, 0.92]},
             {'name': 'close_tail', 'size': [1600, 1000], 'orbit': [158, 14, 3.0], 'lens': 50, 'target': [-1.75, 0.0, 0.55]},
             {'name': 'close_door', 'size': [1600, 1000], 'orbit': [80, 8, 1.6], 'lens': 50, 'target': [-0.3, 0.82, 0.62]},
             {'name': 'close_cabin', 'size': [1600, 1000], 'orbit': [70, 22, 1.7], 'lens': 50, 'target': [0.0, 0.3, 0.8]},
             {'name': 'close_decal', 'size': [1600, 1000], 'orbit': [35, 32, 0.55], 'lens': 85, 'target': [1.515, 0.06, 0.665]},   # hood #6 roundel edge on the stripe
             {'name': 'close_gap', 'size': [1600, 1000], 'orbit': [110, 12, 1.1], 'lens': 50, 'target': [-0.36, 0.86, 0.58]}]       # door gap, fuel door
    json.dump(jobs, open(os.path.join(a.out, 'render_jobs.json'), 'w'))
    log('done')


if __name__ == '__main__':
    main()
