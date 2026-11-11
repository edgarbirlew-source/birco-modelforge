"""G9 camera solve driver (fitted photos; the hold-out photos are solved later against the frozen shape, recon.g9.holdout).

  stage 1  per photo: each seed heading (recon.g9.seed) refined on the spec proxy outline, tyres found with SAM at
           that camera, refined again on tyres + outline; the best candidate is kept
  stage 2  rounds of: symmetric visual hull from all fitted cameras (recon.g9.hull) -> every camera refined on the
           hull outline + tyres -> tyres re-found. The carving tolerance tightens each round.
A photo whose outline cannot be matched (overlap of the hull from the OTHER photos < 0.6) or that shows no tyre and
under a third of the car is dropped and the reason is recorded.

usage: python -m recon.g9.solve PHOTO_DIR MASK_DIR SEED_JSON HOLDOUT_JSON OUT_DIR
"""
import os, sys, json, glob, time
import numpy as np, cv2, torch
from multiprocessing import Pool
from . import geom as G, spec as S, cameras as CM, wheels as WH, hull as HL

SPEC = S.lookup('superformance', 'gt40 mk i') if not os.environ.get('G9_SPEC') else S.lookup(*os.environ['G9_SPEC'].split('|'))
WEIGHTS = os.environ.get('G9_WEIGHTS', '/root/weights')
_sam = None


def sam():
    global _sam
    if _sam is None:
        from ultralytics import SAM
        _sam = SAM(os.path.join(WEIGHTS, 'sam2.1_l.pt'))
    return _sam


def proxy_mesh(spec):
    xs, ys, zs = HL.grid(spec, 1.5)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    occ = G.proxy_occ(spec, X, Y, Z)
    return HL.mesh(HL.sdf(occ, 1.5), (xs, ys, zs), smooth=1.5)


def load(photo_dir, mask_dir, name):
    img = cv2.imread(os.path.join(photo_dir, name + '.jpg'))
    m = cv2.imread(os.path.join(mask_dir, 'body_' + name + '.png'), 0) > 127
    return img, m


def stage1(args):
    photo_dir, mask_dir, name, seed = args
    torch.set_num_threads(1)
    img, m = load(photo_dir, mask_dir, name); size = (m.shape[1], m.shape[0])
    mesh = proxy_mesh(SPEC); mp = G.contour_points(m, 4)
    cands = [np.asarray(c['cam']) for c in seed['candidates']]
    cams = [CM.refine(c, size, mp, [], SPEC, mesh, w_sil=1.0, iters=60)[0] for c in cands]
    ty = WH.detect_many(img, m, cams, SPEC, sam())
    res = []
    for k, c in enumerate(cams):
        c2, _ = CM.refine(c, size, mp, ty[k], SPEC, mesh, w_sil=0.5, w_tyre=1.0, iters=100)
        t2 = WH.detect_many(img, m, [c2], SPEC, sam())[0]
        c3, loss = CM.refine(c2, size, mp, t2, SPEC, mesh, w_sil=0.5, w_tyre=1.0, iters=100)
        nok = sum(t['ok'] for t in t2)
        res.append(dict(cand=k, cam=c3.tolist(), loss=float(loss), tyres=t2, n_tyres=int(nok), yaw0=seed['candidates'][k]['seed']['yaw']))
        print(name, 'cand', k, 'yaw0', res[-1]['yaw0'], 'loss', round(loss, 2), 'tyres', nok, flush=True)
    return name, res


def run(photo_dir, mask_dir, tyres_json, holdout_json, out):
    """Every fitted photo: proxy pose search inside its capture-guide heading slot (+-40 deg,
    evidence/gt40_g9/photo_slots.json), refined on the proxy, then on the tyres found by recon.g9.tyres; then the
    hull rounds (stage2)."""
    os.makedirs(out, exist_ok=True)
    hold = set(f[:-4] for f in json.load(open(holdout_json))['holdout'].values())
    slots = json.load(open(os.path.join(os.path.dirname(holdout_json), 'photo_slots.json')))['slots']
    tyres = json.load(open(tyres_json))
    names = [n[:-4] for n in sorted(slots) if n[:-4] not in hold]
    with Pool(4) as p:
        res = p.map(slot_seed_job, [(photo_dir, mask_dir, n, slots[n + '.jpg']['yaw_prior_deg'], tyres.get(n, [])) for n in names], chunksize=1)
    chosen = {n: dict(cam=np.array(c), tyres=ty) for n, c, ty in res}
    json.dump({n: dict(cam=chosen[n]['cam'].tolist(), tyres=chosen[n]['tyres']) for n in chosen}, open(os.path.join(out, 'stage1.json'), 'w'))
    stage2(photo_dir, mask_dir, names, chosen, out, tyres=tyres)


def bootstrap(photo_dir, mask_dir, holdout_json, out, tyres_json):
    """anchors (two tyres matched, tyre RMS < 35 px) -> hull -> every other photo re-seeded against that hull inside
    its slot window -> hull rounds that let one photo disagree per voxel."""
    hold = set(f[:-4] for f in json.load(open(holdout_json))['holdout'].values())
    slots = json.load(open(os.path.join(os.path.dirname(holdout_json), 'photo_slots.json')))['slots']
    tyres = json.load(open(tyres_json)); s1 = json.load(open(os.path.join(out, 'stage1.json')))
    names = sorted(s1); mesh = proxy_mesh(SPEC); anchors = []
    chosen = {n: dict(cam=np.array(s1[n]['cam']), tyres=s1[n]['tyres']) for n in names}
    for n in names:
        _, m = load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0])
        rep = CM.report(chosen[n]['cam'], size, m, chosen[n]['tyres'], SPEC, mesh)
        if len(rep['tyre_rms_px']) >= 2 and rep['tyre_rms_mean_px'] < 35: anchors.append(n)
    print('anchors', anchors, flush=True)
    def V_(n):
        _, m = load(photo_dir, mask_dir, n); return dict(name=n, mask=m, size=(m.shape[1], m.shape[0]), cam=chosen[n]['cam'])
    for rnd in range(2):
        occ, ax = HL.carve([V_(n) for n in anchors], SPEC, 1.0, 8.0); V, F = HL.mesh(HL.sdf(occ, 1.0), ax, smooth=1.5)
        with Pool(4) as p:
            for n, c, ty, rep in p.map(refine_job, [(photo_dir, mask_dir, n, chosen[n]['cam'], chosen[n]['tyres'], V, F, tyres.get(n, [])) for n in anchors], chunksize=1):
                chosen[n]['cam'] = np.array(c); chosen[n]['tyres'] = ty; print('  anchor', rnd, n, rep, flush=True)
    occ, ax = HL.carve([V_(n) for n in anchors], SPEC, 1.0, 6.0); V, F = HL.mesh(HL.sdf(occ, 1.0), ax, smooth=1.5)
    np.savez_compressed(os.path.join(out, 'hull_anchors.npz'), occ=occ, xs=ax[0], ys=ax[1], zs=ax[2])
    rest = [n for n in names if n not in anchors]; dropped = {}
    with Pool(4) as p:
        res = p.map(reseed_job, [(photo_dir, mask_dir, n, V, F, tyres.get(n, []), slots[n + '.jpg']['yaw_prior_deg']) for n in rest], chunksize=1)
    for n, c, ty, ov in res:
        if c is None or ov < 0.6:
            dropped[n] = f'camera not solvable: best overlap with the hull of the tyre-anchored photos is {ov:.2f} (< 0.60)'
            print('  drop', n, dropped[n], flush=True); continue
        chosen[n] = dict(cam=np.array(c), tyres=ty)
    json.dump(dict(anchors=anchors, dropped=dropped, cams={n: dict(cam=chosen[n]['cam'].tolist(), tyres=chosen[n]['tyres']) for n in chosen if n not in dropped}),
              open(os.path.join(out, 'bootstrap.json'), 'w'))
    stage2(photo_dir, mask_dir, names, chosen, out, tols=(8.0, 6.0, 4.5), dropped=dropped, tyres=tyres)


def assign_tyres(cam, size, found):
    """found tyre ellipses -> the spec wheel whose projection is nearest (outer face visible, within 0.7 tyre size)."""
    vis = dict(WH.visible_tyres(cam, SPEC, size, margin=0.3, any_face=True)); out = []
    Cc = G.cam_centre(cam); dist = {j: np.linalg.norm(G.wheel_centres(SPEC)[j] - Cc) for j in vis}
    for t in found:
        best = None
        for j, uv in vis.items():
            c = uv.mean(0); rad = 0.5 * (uv.max(0) - uv.min(0)).max()
            d = np.hypot(*(c - np.array(t['ellipse'][:2])))
            # nearer wheels first: a far-side wheel is mostly hidden behind the body
            key = d + 0.3 * (dist[j] - min(dist.values()))
            if d < 0.7 * rad and (best is None or key < best[0]): best = (key, j)
        if best and all(o['wheel'] != best[1] for o in out):
            out.append(dict(wheel=best[1], ok=True, ellipse=t['ellipse'], points=t['points']))
    return out


def slot_seed_job(a):
    from . import seed as SD
    photo_dir, mask_dir, n, yaw0, found = a
    torch.set_num_threads(1)
    img, m = load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0]); mp = G.contour_points(m, 4)
    pts = G.proxy_points(SPEC, 3.0); mesh = proxy_mesh(SPEC)
    (_, _), keep = SD.seed_one(m, SPEC, pts, yaws=[(yaw0 + d) % 360 for d in range(-40, 41, 5)])
    tgt = np.array([0, 0, 0.45 * SPEC['height']]); best = None
    for q, b in keep[:3]:
        R, C = G.lookat(b['yaw'], b['pitch'], b['dist'], tgt); cam = G.cam_vec(R, C, b['f'], 0.0, b['shift'][0], b['shift'][1])
        cam, _ = CM.refine(cam, size, mp, [], SPEC, mesh, w_sil=1.0, iters=60)
        ty = assign_tyres(cam, size, found)
        for _ in range(2):
            cam, loss = CM.refine(cam, size, mp, ty, SPEC, mesh, w_sil=0.3, w_tyre=1.0, iters=120)
            ty = assign_tyres(cam, size, found)
        rep = CM.report(cam, size, m, ty, SPEC, mesh)
        key = (-len(ty), (rep['tyre_rms_mean_px'] or 0) + rep['outline_chamfer_px'])
        if best is None or key < best[0]: best = (key, cam, ty, rep, b['yaw'])
    print('slot seed', n, 'yaw', best[4], best[3], flush=True)
    return n, best[1].tolist(), best[2]


def pick_consistent(photo_dir, mask_dir, names, cands, ws):
    """1. photos with two tyres found: greedy, each added with the candidate that keeps the joint hull most consistent
          with every photo chosen so far (mean in-frame overlap of the hull's projection with the cut-outs)
       2. a hull from those cameras, then every other photo re-seeded against that hull (the spec proxy is too crude
          to tell nose from tail in a straight front / rear view): FFT pose search on the hull's surface points
          (recon.g9.seed), best 5 refined on the hull outline, the best overlap kept."""
    masks = {n: load(photo_dir, mask_dir, n)[1] for n in names}
    def ntyres(n): return len(ws[n][0].get('tyres', [])) if ws.get(n) else 0
    reliable = [n for n in names if ntyres(n) >= 2]
    order = sorted(reliable, key=lambda n: -max(r['rep']['overlap'] for r in ws[n]))
    sel = {}; dropped = {}
    def V_(n, cam): return dict(name=n, mask=masks[n], size=(masks[n].shape[1], masks[n].shape[0]), cam=cam)
    def consistency(vs):
        occ, ax = HL.carve(vs, SPEC, 2.5, 6.0)
        if occ.sum() < 50: return 0.0, [0.0] * len(vs)
        V, F = HL.mesh(HL.sdf(occ, 2.5), ax, smooth=1.5); out = []
        for v in vs:
            uv, z = G.project(v['cam'], V, v['size']); out.append(G.iou_in_frame(G.raster_mask_fast(uv, z, F, v['size']), v['mask']))
        return float(np.mean(out)), out
    for n in order:
        best = (-1, None, None)
        for k, c in enumerate(cands[n]):
            vs = [V_(m, sel[m]['cam']) for m in sel] + [V_(n, c['cam'])]
            sc, per = consistency(vs)
            if sc > best[0]: best = (sc, k, per)
        sel[n] = dict(cam=cands[n][best[1]]['cam'], tyres=cands[n][best[1]]['tyres'], cand=best[1])
        print('pick', n, 'cand', best[1], 'joint overlap', round(best[0], 3), 'this photo', round(best[2][-1], 3), flush=True)
    # hull of the reliable photos, cameras refined on it once
    vs = [V_(m, sel[m]['cam']) for m in sel]
    occ, ax = HL.carve(vs, SPEC, 1.0, 8.0); V, F = HL.mesh(HL.sdf(occ, 1.0), ax, smooth=1.5)
    jobs = [(photo_dir, mask_dir, n, sel[n]['cam'], sel[n]['tyres'], V, F, False) for n in sel]
    with Pool(4) as p:
        for n, c, ty, rep in p.map(refine_job, jobs, chunksize=1):
            sel[n]['cam'] = np.array(c); print('  reliable', n, rep, flush=True)
    vs = [V_(m, sel[m]['cam']) for m in sel]
    occ, ax = HL.carve(vs, SPEC, 1.0, 8.0); V, F = HL.mesh(HL.sdf(occ, 1.0), ax, smooth=1.5)
    np.savez_compressed(os.path.join(os.environ.get('G9_OUT', '.'), 'hull_reliable.npz'), occ=occ, xs=ax[0], ys=ax[1], zs=ax[2])
    rest = [n for n in names if n not in sel]
    if rest:
        with Pool(4) as p:
            res = p.map(reseed_job, [(photo_dir, mask_dir, n, V, F, ws.get(n, [])) for n in rest], chunksize=1)
        for n, c, ty, ov in res:
            if c is None or ov < 0.6:
                dropped[n] = f'camera not solvable: best overlap with the hull of the tyre-solved photos is {ov:.2f} (< 0.60)'
                print('  drop', n, dropped[n], flush=True); continue
            sel[n] = dict(cam=np.array(c), tyres=ty, cand=-1)
    return sel, dropped


def reseed_job(a):
    from . import seed as SD
    photo_dir, mask_dir, n, V, F, found, yaw0 = a
    torch.set_num_threads(1)
    img, m = load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0]); mp = G.contour_points(m, 4)
    idx = np.random.default_rng(0).choice(len(V), min(len(V), 6000), replace=False)
    (_, _), keep = SD.seed_one(m, SPEC, V[idx], yaws=[(yaw0 + d) % 360 for d in range(-45, 46, 5)])
    tgt = np.array([0, 0, 0.45 * SPEC['height']])
    best = (None, None, -1.0)
    for q, b in keep:
        R, C = G.lookat(b['yaw'], b['pitch'], b['dist'], tgt); cam = G.cam_vec(R, C, b['f'], 0.0, b['shift'][0], b['shift'][1])
        cam, _ = CM.refine(cam, size, mp, [], SPEC, (V, F), w_sil=1.0, iters=120)
        ty = assign_tyres(cam, size, found)
        if ty: cam, _ = CM.refine(cam, size, mp, ty, SPEC, (V, F), w_sil=1.0, w_tyre=0.5, iters=80)
        uv, z = G.project(cam, V, size); ov = G.iou_in_frame(G.raster_mask_fast(uv, z, F, size), m)
        if ov > best[2]: best = (cam, ty, ov)
    print('  reseed', n, round(best[2], 3), flush=True)
    return n, (best[0].tolist() if best[0] is not None else None), best[1], best[2]


def views_for(photo_dir, mask_dir, names, chosen):
    vs = []
    for n in names:
        _, m = load(photo_dir, mask_dir, n)
        vs.append(dict(name=n, mask=m, size=(m.shape[1], m.shape[0]), cam=chosen[n]['cam']))
    return vs


def refine_job(a):
    photo_dir, mask_dir, n, cam, tyres, V, F, found = a
    torch.set_num_threads(1)
    img, m = load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0]); mp = G.contour_points(m, 4)
    c, _ = CM.refine(np.asarray(cam), size, mp, tyres, SPEC, (V, F), w_sil=1.0, w_tyre=1.0, iters=120)
    if found:
        tyres = assign_tyres(c, size, found)
        c, _ = CM.refine(c, size, mp, tyres, SPEC, (V, F), w_sil=1.0, w_tyre=1.0, iters=80)
    rep = CM.report(c, size, m, tyres, SPEC, (V, F))
    return n, c.tolist(), tyres, rep


def stage2(photo_dir, mask_dir, names, chosen, out, tols=(8.0, 5.0, 3.5, 3.0), dropped=None, tyres=None):
    dropped = dropped or {}
    for rnd, tol in enumerate(tols):
        active = [n for n in names if n not in dropped]
        vs = views_for(photo_dir, mask_dir, active, chosen)
        occ, axes = HL.carve(vs, SPEC, 1.0, tol, allow=1)
        V, F = HL.mesh(HL.sdf(occ, 1.0), axes, smooth=1.2)
        print(f'round {rnd} tol {tol}: hull {occ.sum()} voxels, mesh {len(F)} tris', flush=True)
        jobs = [(photo_dir, mask_dir, n, chosen[n]['cam'], chosen[n]['tyres'], V, F, (tyres or {}).get(n, [])) for n in active]
        with Pool(4) as p:
            res = p.map(refine_job, jobs, chunksize=1)
        reps = {}
        for n, c, ty, rep in res:
            chosen[n]['cam'] = np.array(c); chosen[n]['tyres'] = ty; reps[n] = rep
            print('  ', n, rep, flush=True)
        np.savez_compressed(os.path.join(out, f'hull_r{rnd}.npz'), occ=occ, xs=axes[0], ys=axes[1], zs=axes[2])
        save(out, names, chosen, reps, dropped, rnd, tol)


def save(out, names, chosen, reps, dropped, rnd, tol):
    cams = {}
    for n in names:
        if n in dropped: continue
        c = chosen[n]['cam']
        cams[n] = dict(cam=[float(x) for x in c], focal_px=round(float(np.exp(c[6])), 1), k1=round(float(c[7]), 4),
                       principal_offset_px=[round(float(c[8]), 1), round(float(c[9]), 1)],
                       camera_centre_in=[round(float(x), 1) for x in c[3:6]], tyres=chosen[n]['tyres'], reprojection=reps.get(n))
    json.dump(dict(round=rnd, carve_tol_px=tol, cameras=cams, dropped=dropped), open(os.path.join(out, 'cameras_fit.json'), 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'bootstrap': bootstrap(*sys.argv[2:7])
    else: run(*sys.argv[1:6])
