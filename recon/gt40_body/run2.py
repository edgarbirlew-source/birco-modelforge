"""GT40 candidate G2: body built from GT40 cross-sections and reference shapes (body2.py), the photo shell used only
as a check; see-through glass with a cabin interior; geometric 5-spoke wheels; projected livery; 3 LODs; gates.

usage: python -m recon.gt40_body.run2 PHOTO_DIR REPORT_JSON OUT_DIR
"""
import argparse, json, os, time, hashlib
import numpy as np, trimesh
from PIL import Image
from . import views as VW, shell, body2, build, build2, wheels as WH, livery, export, gates2


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('out')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = VW.load(a.photos, a.report)
    for v in views:
        assert man[v['file']]['sha256'] == hashlib.sha256(open(v['path'], 'rb').read()).hexdigest(), v['file']
    log(f'{len(views)} photos, hashes match the manifest')
    hull_cam, _ = shell.build(views); hull_spec, sc = shell.to_spec(hull_cam)          # CHECK ONLY: never shapes the body
    hull_spec.export(os.path.join(a.out, 'guide_shell_spec.glb'))
    b = body2.Body2()
    json.dump({'ref': {k: v.tolist() for k, v in b.ref.items()}, 'ref_knots_x_in': body2.XK.tolist(),
               'cab': {k: v.tolist() for k, v in b.cab.items()}, 'cab_knots_x_in': body2.XC.tolist(),
               'x_tail': b.x_tail, 'x_nose': b.x_nose}, open(os.path.join(a.out, 'body2_curves.json'), 'w'), indent=1)
    lods = {}
    for lod in (0, 1, 2):
        lods[lod] = build2.assemble(b, lod, log=lambda s: None)
        log(f'LOD{lod}: {build2.tri_count(lods[lod][0], lods[lod][4], lods[lod][5])}')
    full, fid, st, P, inner, W = lods[0]
    wheel_meshes = [w[0] for w in W.values()]
    # livery
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + wheel_meshes)
    occ.vertices = occ.vertices * VW.IN
    proj = livery.project(b, views, occ, log=log)
    tex, lstats = livery.render_clean(b, proj)
    Image.fromarray(tex).save(os.path.join(a.out, 'livery_atlas.jpg'), quality=92)
    Image.fromarray(np.clip(proj['col'], 0, 255).astype(np.uint8)).save(os.path.join(a.out, 'livery_projected_raw.jpg'), quality=90)
    ttex = WH.tyre_texture(); lt = Image.fromarray(tex)
    for lod, (f_, fi_, st_, P_, in_, W_) in lods.items():
        g = os.path.join(a.out, f'gt40_candidate_G2_lod{lod}.glb'); export.scene2(b, P_, in_, W_, lt, ttex).export(g)
        log(f'GLB LOD{lod} {os.path.getsize(g) / 1e6:.1f} MB')
    # gates
    hs_m = hull_spec
    G = [gates2.holes(full, wheel_meshes, inner), gates2.floating(full, P, wheel_meshes, inner),
         gates2.overlaps(b, full, fid, P, wheel_meshes, inner), gates2.symmetry(full, wheel_meshes, inner),
         gates2.G1.measurements(full, P, wheel_meshes), gates2.silhouettes(full, wheel_meshes, inner, views, hs_m),
         gates2.views_vs_shell(full, wheel_meshes, hs_m),
         gates2.budget({k: build2.tri_count(v[0], v[4], v[5]) for k, v in lods.items()})]
    rep = {'candidate': 'GT40 G2', 'built': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'all_gates_pass': all(g['pass'] for g in G),
           'gates': G, 'livery': {**lstats, 'alignment': proj['align']},
           'parts': {k: {'faces': int(len(p['faces']))} for k, p in P.items()},
           'wheels': {k: {kk: (vv.tolist() if hasattr(vv, 'tolist') else vv) for kk, vv in sp.items()} for k, sp in WH.specs().items()}}
    json.dump(rep, open(os.path.join(a.out, 'gates_G2.json'), 'w'), indent=1, default=float)
    for g in G: log(f"{'PASS' if g['pass'] else 'FAIL'}  {g['gate']}")
    jobs = [{'name': 'cam_' + v['file'][13:-4], 'size': list(v['size']), 'K': v['K'].tolist(), 'R': v['R'].tolist(), 't': np.asarray(v['t']).ravel().tolist(), 'scale': 0.5} for v in VW.primary(views)]
    jobs += [{'name': f'orbit_{az}', 'size': [1280, 720], 'orbit': [az, el, 8.0], 'lens': 45} for az, el in ((90, 3), (35, 16), (145, 16), (0, 5), (180, 7), (-35, 16), (-90, 3), (-145, 30))]
    jobs += [{'name': 'orbit_top', 'size': [1280, 720], 'orbit': [90, 89.5, 9.0], 'lens': 45}]
    json.dump(jobs, open(os.path.join(a.out, 'render_jobs.json'), 'w'))
    log('done')


if __name__ == '__main__':
    main()
