"""G9: solve the hold-out photos' cameras against the FROZEN model (the shape is never changed here), then run every
gate on the GLB and write evidence/gt40_g9/.

Each hold-out photo's tyre-seeded candidates (recon.g9.wseed) and its outline-only spec-proxy seeds are all refined on
the model's outline + tyres (recon.g9.cameras.refine); the candidate with the lowest outline chamfer is kept.

usage: python -m recon.g9.holdout PHOTO_DIR MASK_DIR WSEED_JSON SEEDS_JSON HOLDOUT_JSON FIT_DIR BUILD_DIR EVIDENCE_DIR G6_ROUGH_JSON G3_ATLAS
"""
import os, sys, json
import numpy as np, torch
from multiprocessing import Pool
from . import geom as G, solve as SV, cameras as CM, export as X, gates as GT

SPEC = SV.SPEC


def model_mesh(parts):
    Vs, Fs, off = [], [], 0
    for k, (V, F) in parts.items():
        Vs.append(V); Fs.append(F + off); off += len(V)
    return np.concatenate(Vs), np.concatenate(Fs)


def solve_one(a):
    photo_dir, mask_dir, n, cands, V, F = a
    torch.set_num_threads(1)
    img, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0]); mp = G.contour_points(m, 4)
    if os.environ.get('G9_HOLDOUT_OUTLINE', '0') == '1':
        # outline of body + spec wheels only (the tyre outlines are biased: the arches hide the tyre tops), every heading
        # searched against the frozen model as for the fitted photos (recon.g10.reseed), near-upright poses only
        from ..g10 import reseed as RS
        from . import seed as SD
        # the seed search sees a random 8000-vertex sample of the model. With one sample the solved camera (and so the
        # gate) moved by up to 0.012 overlap when only the tessellation changed (same shape, different vertex list).
        # G9_HOLDOUT_SEEDS > 1 searches from several samples and keeps the best camera, so the gate measures the shape,
        # not the luck of the sample.
        tgt = np.array([0, 0, 0.45 * SPEC['height']]); starts = [np.asarray(c['cam']) for c in cands]
        for sd in range(int(os.environ.get('G9_HOLDOUT_SEEDS', 1))):
            idx = np.random.default_rng(sd).choice(len(V), min(len(V), 8000), replace=False)
            (_, _), keep = SD.seed_one(m, SPEC, V[idx])
            starts += [G.cam_vec(*G.lookat(b['yaw'], b['pitch'], b['dist'], tgt), b['f'], 0.0, b['shift'][0], b['shift'][1]) for _, b in keep]
        best = None
        for c in starts:
            cam, _ = CM.refine(c, size, mp, [], SPEC, (V, F), w_sil=1.0, iters=150)
            cam, _ = CM.refine(cam, size, mp, [], SPEC, (V, F), w_sil=1.0, iters=150, lr=0.01)
            if abs(RS.roll_deg(cam)) > RS.MAX_ROLL: continue
            rep = CM.report(cam, size, m, [], SPEC, (V, F))
            if best is None or rep['overlap'] > best[1]['overlap']: best = (cam, rep, [])
        print('holdout', n, best[1], flush=True)
        return n, best[0].tolist(), best[1], best[2]
    best = None
    for c in cands:
        cam, _ = CM.refine(np.asarray(c['cam']), size, mp, c['tyres'], SPEC, (V, F), w_sil=1.0, w_tyre=1.0, iters=200)
        rep = CM.report(cam, size, m, c['tyres'], SPEC, (V, F))
        if best is None or rep['outline_chamfer_px'] < best[1]['outline_chamfer_px']: best = (cam, rep, c['tyres'])
    print('holdout', n, best[1], flush=True)
    return n, best[0].tolist(), best[1], best[2]


def run(photo_dir, mask_dir, wseed_json, seeds_json, holdout_json, fit_dir, build_dir, ev, g6_rough, g3_atlas):
    os.makedirs(ev, exist_ok=True)
    allparts = X.load(os.path.join(build_dir, 'gt40_g9_lod0.glb'))
    # add-on parts (recon.g13) are scored by their own gate; the body gates and the hold-out camera solve use body + wheels
    # the glass part (G14) lies on the body surface and adds nothing to the outline; it is left out so the camera solve
    # sees the same body + wheels whatever glass the paint step picked
    parts = {k: v for k, v in allparts.items() if not k.startswith('addon_') and k != 'glass'}
    addons = {k: v for k, v in allparts.items() if k.startswith('addon_')}
    V, F = model_mesh(parts)
    ws = json.load(open(wseed_json)); seeds = json.load(open(seeds_json)); hj = json.load(open(holdout_json))
    hold = sorted(f[:-4] for f in hj['holdout'].values())
    jobs = []
    for n in hold:
        # tyre seeds AND the outline-only seeds: a single mis-found tyre must not decide the pose
        cs = [dict(cam=r['cam'], tyres=r['tyres']) for r in ws.get(n, [])] + [dict(cam=c['cam'], tyres=[]) for c in seeds[n]['candidates']]
        jobs.append((photo_dir, mask_dir, n, cs, V, F))
    held = os.environ.get('G9_HOLDOUT_CAMS')
    if held:
        # step 12 (issue #76): hold the hold-out cameras from a reference run (its cameras.json) instead of re-solving
        # them against each candidate; a re-solve moved photo 03's camera ~29 px between two builds of the SAME body,
        # which swamped the model's own change. The hold-out photos still never touch the fit.
        hc = json.load(open(held))['cameras']; hres = []
        for n in hold:
            r = hc[n]; cam = np.asarray(r['cam'] if 'cam' in r else np.r_[r['rotation_vector'], r['camera_centre_in'], np.log(r['focal_px']),
                                                                           r['k1'], r['principal_offset_px']], float)
            img, m = SV.load(photo_dir, mask_dir, n)
            hres.append((n, cam.tolist(), CM.report(cam, (m.shape[1], m.shape[0]), m, [], SPEC, (V, F)), []))
        print('hold-out cameras held from', held, flush=True)
    else:
        with Pool(4) as p:
            hres = p.map(solve_one, jobs, chunksize=1)
    fj = json.load(open(os.path.join(fit_dir, 'fit.json'))); cf = json.load(open(os.environ.get('G9_CAMFIT', os.path.join(fit_dir, 'cameras_fit.json'))))
    views = []; camrows = {}
    for n in sorted(fj['cameras']):
        img, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0]); cam = np.asarray(fj['cameras'][n]['cam'], float)
        ty = fj['cameras'][n]['tyres']
        rep = CM.report(cam, size, m, ty, SPEC, (V, F))
        views.append(dict(name=n, role='fitted', img=img, mask=m, size=size, cam=cam)); camrows[n] = row(n, 'fitted', cam, rep, ty)
    for n, cam, rep, ty in hres:
        img, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0])
        views.append(dict(name=n, role='holdout', img=img, mask=m, size=size, cam=np.asarray(cam))); camrows[n] = row(n, 'holdout', np.asarray(cam), rep, ty)
    json.dump(dict(model='GT40 G9', frame='inches; x nose, y car left, z up, origin on the ground at mid-wheelbase',
                   camera_model='pinhole + radial k1 (observed = ideal (1 + k1 r^2), r in focal units); rotation vector world->camera; '
                                'principal point = image centre + offset',
                   reprojection='tyre_rms_px: RMS distance between each found tyre outline and the projected spec tyre; '
                                'outline_chamfer_px: mean symmetric distance between the photo outline and the model outline',
                   cameras=camrows, dropped=cf.get('dropped', {})), open(os.path.join(ev, 'cameras.json'), 'w'), indent=1)
    rows, reg = GT.contour_gate(parts, views, SPEC, ev)
    dims = GT.dimensions(parts, SPEC); fx = os.path.join(build_dir, 'feature_cutters.npz')
    sm = GT.smoothness(parts, g6_rough, exclude=(lambda z: (z['V'], z['F']))(np.load(fx)) if os.path.exists(fx) else None); lod = GT.lod(allparts)
    from ..g8 import paint8 as P8
    pg = P8.gate(os.path.join(build_dir, 'atlas_base.png'), g3_atlas)
    import trimesh
    g = trimesh.load(os.path.join(build_dir, 'gt40_g9_lod0.glb'), force='scene').geometry['body_paint']
    has_ao = getattr(g.visual.material, 'occlusionTexture', None) is not None
    pg['gates'].append(dict(gate='no baked shade blotches (no occlusion map; base colour = palette only)', value='no occlusion texture' if not has_ao else 'occlusion texture present', pass_=not has_ao, **{'pass': not has_ao}))
    pg['pass'] = bool(all(x['pass'] for x in pg['gates']))
    addon = None
    if addons:
        from ..g13 import addon_gate as AG
        both = {}
        for k, (Va, Fa) in addons.items():
            b = k[len('addon_'):].rsplit('_', 1)[0]; P0 = both.get(b)
            both[b] = (Va, Fa) if P0 is None else (np.concatenate([P0[0], Va]), np.concatenate([P0[1], Fa + len(P0[0])]))
        import cv2
        for v in views: v['full'] = cv2.imread(os.path.join(mask_dir, 'full_' + v['name'] + '.png'), 0) > 127
        arows, asum = AG.gate(both, (V, F), views, os.environ.get('G13_SEGS', '').split(','), ev)
        addon = dict(rule=f'per add-on, every photo where it shows: overlap >= {AG.MIN_OVERLAP}, position p90 <= {AG.MAX_P90} in',
                     rows=arows, summary=asum, pass_=bool(asum and all(s['all_pass'] for s in asum.values())))
    allpass = (addon is None or addon['pass_']) and all(r['pass_overlap'] for r in rows) and all(r['pass_'] for r in reg.values()) and all(d['pass_'] for d in dims) \
        and sm['pass_'] and lod['pass_'] and pg['pass']
    gates = dict(model='GT40 G9', published=False, all_pass=bool(allpass), contour=rows, regions=reg, dimensions=dims,
                 smoothness=sm, lod=lod, paint=pg, **({'addons': addon} if addon else {}))
    gates['gates'] = GT.summary(gates)
    # PROJECT HEAD 2026-11-10: label which photos each score is on (fits to development photos are not independent tests)
    from engine.trust.independence import annotate
    gates = annotate(gates, os.environ.get('MF_ASSET', 'gt40'))
    json.dump(gates, open(os.path.join(ev, 'gates.json'), 'w'), indent=1, default=float)
    # record exactly which model, cameras and cut-outs were scored, so a later run can attribute a change (engine.trust)
    try:
        from engine.trust.manifest import build as _mf
        json.dump(_mf(ev, photo_dir, mask_dir), open(os.path.join(ev, 'manifest.json'), 'w'), indent=1)
    except Exception as e: print('manifest not written:', e)
    print('ALL PASS' if allpass else 'NOT ALL PASS', flush=True)
    for r in rows: print(r)
    print(reg); print(dims); print(sm); print(lod); print([(x['gate'], x['value'], x['pass']) for x in pg['gates']])


def row(n, role, cam, rep, tyres):
    return dict(role=role, focal_px=round(float(np.exp(cam[6])), 1), k1=round(float(cam[7]), 4),
                principal_offset_px=[round(float(cam[8]), 1), round(float(cam[9]), 1)], rotation_vector=[round(float(x), 5) for x in cam[:3]],
                camera_centre_in=[round(float(x), 1) for x in cam[3:6]], cam=[float(x) for x in cam], n_tyres_used=int(sum(t.get('ok', True) for t in tyres)), **rep)


if __name__ == '__main__':
    run(*sys.argv[1:11])
