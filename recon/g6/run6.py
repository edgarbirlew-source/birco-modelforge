"""GT40 candidate G6: Blender high-detail model baked onto the game model.

  1. photos -> colours and decal positions (G5 method), Gulf blue set to the G6 value (not the pale photo average)
  2. geometry: G5 structure + G6 parts library, game version (< 100k) and hi version (~1-2M), same placements
  3. body atlas (paint + decals), then the Blender bake (recon.g6.blend6, headless): tangent normal, ambient
     occlusion and the frame / rivet colour mask from hi onto the game body's atlas UVs; composited into the atlas
  4. game GLB (export6), gates (G5 geometry gates on the game parts, triangle budget, symmetry, measurements,
     silhouettes, livery), render jobs

usage: python -m recon.g6.run6 PHOTO_DIR REPORT_JSON OUT_DIR [--atlas 8192] [--bake 8192]
"""
import argparse, json, os, time, hashlib, pickle, subprocess, sys
import numpy as np, trimesh
from PIL import Image
from ..gt40_body import (views as VW, shell, body2, build, livery as L1, livery3 as L3, livery4 as L4, gates2, run3, run4,
                         owner as OW, uv4, regions as RG, build5 as B5, gates5 as G5, export5 as X5)
from . import build6 as B6, export6 as X6

IN = VW.IN
G6_BLUE = (78, 163, 222)        # Gulf blue base colour (sRGB) under the clear coat: the photos' lit-paint hue, not the
                                # pale average the G5 projection gives (106, 181, 221); checked by the photo colour gate


def body_nodes(P, b, lay, ds):
    m = P['body']['mesh']
    return [(f'body_{nm}', mat, V, F, n, uv) for nm, mat, V, F, n, uv in
            X5.body_meshes(m, np.asarray(P['body']['labels']), P['body'].get('props'), b, lay, ds.V, ds.ST)]


def part_nodes(P):
    """Non-body parts as (node, material, V, F, source) with G5 material names for G5 parts and library material
    names for G6 units (for the Blender stills)."""
    out = []
    for k, v in P.items():
        if k == 'body': continue
        m = v['mesh']; kind = v['kind']
        if kind in ('g6unit', 'frame', 'rivets'):
            lab = np.asarray(v['labels'])
            for l in np.unique(lab):
                used, Fs = X5._sub(m, np.nonzero(lab == l)[0]); out.append((f'{k}__{v["mats"][int(l)]}', v['mats'][int(l)], m.vertices[used], Fs, 'lib'))
            continue
        if kind == 'coilover':
            lab = np.asarray(v['labels'])
            for l, mn in ((0, 'shock'), (1, 'spring')):
                f = np.nonzero(lab == l)[0]
                if len(f): used, Fs = X5._sub(m, f); out.append((f'{k}_{mn}', mn, m.vertices[used], Fs, 'g5'))
            continue
        if kind == 'glass': mn = 'glass_cover' if k.startswith('headlamp_cover') else 'glass'
        elif kind == 'mesh': mn = 'mesh'
        elif kind == 'cabin_gauges': mn = 'gauge_dial'
        else: mn = X5.KIND_MAT.get(kind, kind if kind in X5.FLAT else 'chrome')
        out.append((k, mn, m.vertices, m.faces, 'g5'))
    return out


def lettering_fn():
    from . import preview_lib as PL
    return lambda sp: PL.lettering(sp['od'], sp['rim_d'], sp['width'], sp['width'] - 1.0)


def composite(base, nrm, orm, mask, bn, ao):
    """Baked layers into the atlas: frame band black, rivet heads steel grey (where the bake mask says), normal =
    baked normal (frames, rivets, lips, gaps, hi skin) combined with the G5 decal-edge normal (whiteout blend),
    occlusion *= baked AO."""
    base = base.copy(); N = base.shape[0]
    def up(a): return np.asarray(Image.fromarray(a).resize((N, N), Image.BILINEAR)) if a.shape[0] != N else a
    mask = up(mask).astype(np.float32) / 255.0; bn = up(bn).astype(np.float32) / 255.0 * 2 - 1; ao = up(ao).astype(np.float32) / 255.0
    fr = mask[..., 0:1]; rv = mask[..., 1:2]
    col = base.astype(np.float32)
    col = col * (1 - fr) + np.array([10, 10, 11], np.float32) * fr
    col = col * (1 - rv) + np.array([150, 150, 152], np.float32) * rv
    base = np.clip(col + 0.5, 0, 255).astype(np.uint8)
    n0 = nrm.astype(np.float32) / 255.0 * 2 - 1
    has = np.linalg.norm(bn, axis=2, keepdims=True) > 0.5
    bnn = np.where(has, bn, np.array([0, 0, 1.0], np.float32))
    n = np.dstack([n0[..., 0] + bnn[..., 0], n0[..., 1] + bnn[..., 1], n0[..., 2] * bnn[..., 2]])
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    nrm = np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    orm = orm.copy(); a = ao[..., 0] if ao.ndim == 3 else ao
    a = np.where(a > 0.02, a, 1.0)                     # unbaked texels (padding) keep full light
    orm[..., 0] = np.clip(orm[..., 0].astype(np.float32) * (0.35 + 0.65 * a), 0, 255).astype(np.uint8)
    return base, nrm, orm


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('out')
    ap.add_argument('--atlas', type=int, default=8192); ap.add_argument('--bake', type=int, default=8192)
    ap.add_argument('--skip-bake', action='store_true'); ap.add_argument('--stage-only', action='store_true')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    spec, prov = OW.merge(OW.load(None)); json.dump({'spec': spec, 'source': prov}, open(os.path.join(a.out, 'spec_used.json'), 'w'), indent=1, default=float)
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = VW.load(a.photos, a.report)
    for v in views: assert man[v['file']]['sha256'] == hashlib.sha256(open(v['path'], 'rb').read()).hexdigest(), v['file']
    log(f'{len(views)} photos, hashes match the manifest')
    hull_cam, _ = shell.build(views); hull_spec, _ = shell.to_spec(hull_cam)
    tw = OW.template_wheel_specs_for(spec); ws = OW.wheel_specs(spec)
    b = body2.Body2(crease=run4.CREASE, wheel_specs=tw); b.g3 = True; b.g4 = True; b.g6 = True; b.wheel_specs = ws
    from ..gt40_body import wheels as WH
    W0 = {k: WH.wheel_solid(sp, 36) for k, sp in WH.specs().items()}
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + [w[0] for w in W0.values()]); occ.vertices = occ.vertices * IN
    proj = L1.project(b, views, occ, log=log)
    pal, pal_ev = L3.sample_palette(proj['col'].astype(np.float32), proj['seen'], log=log)
    meas = L1.measure(b, proj); cls, _ = L1.classify(proj['col'], proj['seen']); w, w_ev = L3.stripe_half_width(proj, cls)
    meas['stripe_half_width_in'] = w; b.stripe_half_width = w
    pal_photo = dict(pal); pal['blue'] = G6_BLUE
    log(f'palette {pal} (photo blue {pal_photo["blue"]}); stripe half-width {w} in')
    # 2) geometry
    A = B5.Assembly(b, log=log); A.no_mirrors = True
    P0, rep = B6.build(A, 0, log=log)
    Ph, _ = B6.build(A, 'hi', log=log, lettering=lettering_fn(), fixed=rep)
    json.dump(rep, open(os.path.join(a.out, 'placements.json'), 'w'), indent=1, default=float)
    # 3) atlas + bake
    lay = uv4.Layout(b, a.atlas); log(f'even UV layout: {lay.describe()}')
    base, H, M, mask, metric, lay = L4.render(b, meas, pal, out_size=a.atlas, log=log, layout=lay, g5=True)
    nrm = L4.normal_map(H, metric); orm = L4.orm_map(H, M)
    for nm_, im in (('base_g5', base), ('normal_g5', nrm), ('orm_g5', orm)): Image.fromarray(im).save(os.path.join(a.out, f'atlas_{nm_}.png'))
    stage = os.path.join(a.out, 'stage'); os.makedirs(stage, exist_ok=True)
    pickle.dump({'game_body': body_nodes(P0, b, lay, A.ds), 'hi_body': body_nodes(Ph, b, lay, A.ds), 'hi_parts': part_nodes(Ph),
                 'game_parts': part_nodes(P0), 'specs': {k: {kk: (vv.tolist() if hasattr(vv, 'tolist') else vv) for kk, vv in sp.items()} for k, sp in ws.items()}},
                open(os.path.join(stage, 'scene.pkl'), 'wb'))
    log('stage written for Blender')
    if a.stage_only: return
    if not a.skip_bake:
        subprocess.run([sys.executable, '-m', 'recon.g6.blend6', 'bake', a.out, str(a.bake)], check=True, cwd=VW.REPO)
    bk = lambda n: np.asarray(Image.open(os.path.join(a.out, f'bake_{n}.png')).convert('RGB'))
    base6, nrm6, orm6 = composite(base, nrm, orm, bk('mask'), bk('normal'), bk('ao'))
    for nm_, im in (('base', base6), ('normal', nrm6), ('orm', orm6)): Image.fromarray(im).save(os.path.join(a.out, f'atlas_{nm_}.png'))
    log('baked maps composited into the atlas')
    # 4) export
    tb, tn, to = L4.tyre_maps(2048); tyre = tuple(Image.fromarray(x) for x in (tb, tn, to))
    mp = {k: Image.fromarray(v) for k, v in (('base', base6), ('normal', nrm6), ('orm', orm6))}
    g = os.path.join(a.out, 'gt40_candidate_G6_lod0.glb')
    used = X6.export(g, b, P0, mp, tyre, lay, A.ds.V, A.ds.ST)
    log(f'GLB {os.path.getsize(g) / 1e6:.1f} MB, extensions {used}')
    pickle.dump({k: {kk: vv for kk, vv in v.items() if kk != 'man'} for k, v in P0.items()}, open(os.path.join(stage, 'game_parts.pkl'), 'wb'))
    pickle.dump({'info': A.info, 'meas': meas, 'pal': pal, 'pal_photo': pal_photo, 'stripe': (w, w_ev), 'pal_ev': pal_ev}, open(os.path.join(stage, 'meta.pkl'), 'wb'))
    # gates
    from . import gates6
    gates6.run(a.out, A, P0, b, base6, lay, meas, pal, spec, views, hull_spec, g, mask=mask, log=log, livery=base)
    log('done')


if __name__ == '__main__':
    main()
