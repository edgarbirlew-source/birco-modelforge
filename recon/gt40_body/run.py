"""GT40 candidate G1: curve body + wheels + glass + detail + projected livery, with quality gates and evidence.

usage: python -m recon.gt40_body.run PHOTO_DIR REPORT_JSON OUT_DIR [--fit FIT_JSON]
  PHOTO_DIR    the 12 GT40 stand-in photos (hashes in fixtures/gt40/inputs_manifest.json)
  REPORT_JSON  report.json of the 8-angle run (solved cameras), project files modelforge/gt40-full-8-angle-2026-11-05/
"""
import argparse, json, os, time, hashlib
import numpy as np, trimesh, cv2
from PIL import Image
from . import views as VW, shell, fit, body as B, build, wheels as WH, livery, export, gates


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('out')
    ap.add_argument('--fit', default=None); ap.add_argument('--fit-iters', type=int, default=12)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = VW.load(a.photos, a.report)
    for v in views:
        h = hashlib.sha256(open(v['path'], 'rb').read()).hexdigest()
        assert man[v['file']]['sha256'] == h, f"hash mismatch {v['file']}"
    log(f'{len(views)} photos, hashes match the manifest')
    hull_cam, _ = shell.build(views); hull_spec, sc = shell.to_spec(hull_cam)
    hull_spec.export(os.path.join(a.out, 'guide_shell_spec.glb'))
    hs_m = hull_spec.copy(); hs_m.vertices = hs_m.vertices * 1.0     # already metres
    # 1. fit the profile curves to the 12 silhouettes (or reuse a saved fit)
    if a.fit:
        d = json.load(open(a.fit)); prof = {k: np.array(v) for k, v in d['prof'].items()}; split = d['split']
    else:
        _, prof, split, hist = fit.run(views, hs_m, iters=a.fit_iters, log=log)
    for k in ('tw', 'zf'): prof[k] = np.array(B.PROFILES[k], float)     # design prior / photo-grid beltline (see fit.py)
    # nose (knots x = 62, 74, 84): the carved shell is blunt there (it cannot see the sloping hood under the nose
    # overhang), which made a 16 in tall flat nose face. Use the 03b photo-grid nose line instead:
    # fender line z 28 / 21.5 / 13 in, hood centre 25.5 / 19.5 / 12.5 in, lip 5 in.
    for k, vals in (('zf', (28.0, 21.5, 13.0)), ('zc', (25.5, 19.5, 12.5)), ('zs', (16.5, 13.5, 9.0)), ('zb', (4.7, 4.6, 5.0))):
        prof[k] = np.array(prof[k], float); prof[k][9:12] = vals
    b0, prof = fit.make_body(prof, split)
    json.dump({'prof': {k: np.round(v, 3).tolist() for k, v in prof.items()}, 'split': split, 'x_tail': b0.x_tail, 'x_nose': b0.x_nose,
               'knots_x_in': B.XK.tolist()}, open(os.path.join(a.out, 'body_curves.json'), 'w'), indent=1)
    b = B.Body(prof, b0.x_tail, b0.x_nose)
    # 2. assemble
    full, fid, st = build.assemble(b, log=log)
    P = build.parts(full, fid, st)
    wheel_meshes = [WH.wheel_mesh(sp, 96)[0] for sp in WH.specs().values()]
    log('parts: ' + ', '.join(f'{k} {len(p["faces"])}' for k, p in P.items()))
    # 3. livery
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + [WH.wheel_mesh(sp, 48)[0] for sp in WH.specs().values()])
    occ.vertices = occ.vertices * VW.IN
    proj = livery.project(b, views, occ, log=log)
    tex, lstats = livery.render_clean(b, proj)
    Image.fromarray(tex).save(os.path.join(a.out, 'livery_atlas.jpg'), quality=92)
    Image.fromarray(np.clip(proj['col'], 0, 255).astype(np.uint8)).save(os.path.join(a.out, 'livery_projected_raw.jpg'), quality=90)
    wtex = WH.wheel_texture()
    sc_ = export.scene(b, P, Image.fromarray(tex), wtex)
    glb = os.path.join(a.out, 'gt40_candidate_G1.glb'); sc_.export(glb)
    log(f'GLB {os.path.getsize(glb) / 1e6:.1f} MB')
    # 4. gates
    G = [gates.holes(full, wheel_meshes), gates.floating(full, P, wheel_meshes), gates.overlaps(b, full, fid, P, wheel_meshes),
         gates.symmetry(full, wheel_meshes), gates.measurements(full, P, wheel_meshes),
         gates.silhouettes(full, wheel_meshes, views, hs_m)]
    rep = {'candidate': 'GT40 G1', 'built': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'all_gates_pass': all(g['pass'] for g in G),
           'gates': G, 'livery': {**lstats, 'alignment': proj['align']},
           'parts': {k: {'faces': int(len(p['faces']))} for k, p in P.items()}, 'wheels': {k: {kk: (vv.tolist() if hasattr(vv, 'tolist') else vv) for kk, vv in sp.items()} for k, sp in WH.specs().items()},
           'shell_axis_scale_to_spec': sc.tolist()}
    json.dump(rep, open(os.path.join(a.out, 'gates_G1.json'), 'w'), indent=1, default=float)
    for g in G: log(f"{'PASS' if g['pass'] else 'FAIL'}  {g['gate']}")
    # 5. render jobs for the photo cameras
    jobs = [{'name': 'cam_' + v['file'][13:-4], 'size': list(v['size']), 'K': v['K'].tolist(), 'R': v['R'].tolist(), 't': np.asarray(v['t']).ravel().tolist(), 'scale': 0.5} for v in VW.primary(views)]
    jobs += [{'name': f'orbit_{az}', 'size': [1280, 720], 'orbit': [az, el, 8.0], 'lens': 45} for az, el in ((90, 3), (35, 16), (145, 16), (0, 5), (180, 7), (-35, 16), (-90, 3), (-145, 30))]
    json.dump(jobs, open(os.path.join(a.out, 'render_jobs.json'), 'w'))
    log('done')


if __name__ == '__main__':
    main()
