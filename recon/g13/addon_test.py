"""G13 add-on step, stage 2b (generic, any car): does each add-on candidate pay for itself?

Why: the body was fitted to cut-outs that still held the add-ons, so it stretched to cover them. On that stretched body
an add-on's pixels lie on the surface, and the cross-photo "flush" test of stage 2 cannot tell it from paint.

The test, per candidate group of stage 2 (recon.g13.addon_fit), on the FITTED photos only:
1. Strip the group's own proposals from the body cut-outs (holes filled, largest piece kept). If less than OUTLINE_MIN
   of the proposal pixels leave the cut-out, the candidate lies inside the outline (paint, lamp, panel): rejected.
2. Refit the body for ITERS iterations from the current fit, with those cut-outs (same fit settings as the main fit).
3. Pull-in: the median distance by which the group's surface points now stand off the refitted body, minus the same
   for a control refit (same iterations, cut-outs unchanged). A real add-on was holding the body out, so the body comes
   back in: needs >= MIN_PULL in.
4. Pays for itself: the refitted body plus the part (refitted on the new body) must match the ORIGINAL cut-outs of the
   group's photos at least as well as the control body does (mean outline IoU, tolerance TOL).
Accepted candidates replace stage 2's verdict; the refits are kept so the next stage can start from them.

usage: python -m recon.g13.addon_test PHOTO_DIR MASK_DIR FIT_DIR SEGS_DIR ADDONS_JSON TYRES_JSON WORK_DIR OUT_JSON
       python -m recon.g13.addon_test final PHOTO_DIR MASK_DIR FIT_DIR SEGS_DIR TEST_JSON TYRES_JSON OUT_MASKS OUT_FIT OUT_JSON [ITERS]
"""
import os, sys, json, shutil, glob, subprocess
import numpy as np, cv2
from ..g7.cutout import largest, fill_holes
from ..g9 import solve as SV
from . import addon_fit as AF

OUTLINE_MIN = 0.25
ITERS = int(os.environ.get('G13_TEST_ITERS', 200))
MIN_PULL = 0.4      # in
TOL = 0.002
FIT_ENV = dict(G9_WHEELS='1', G9_WTY='0', G9_LR_SHAPE='0.3', G9_LR_CAM='0.1', G9_REG='0.08', G9_PP_CROP='0.08', G9_REMESH='1.0')


def strip_masks(mask_dir, out, views, tg):
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(mask_dir, '*.png')): shutil.copy(f, out)
    gone = tot = 0
    for vi, m in tg.items():
        n = views[vi].name; bm = cv2.imread(os.path.join(mask_dir, 'body_' + n + '.png'), 0) > 127; h, w = bm.shape
        mf = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
        nb = fill_holes(largest(bm & ~mf)); gone += int((mf & bm & ~nb).sum()); tot += int((mf & bm).sum())
        cv2.imwrite(os.path.join(out, 'body_' + n + '.png'), nb.astype(np.uint8) * 255)
    return gone / max(1, tot)


def outline_iou(views, tg, masks, extra=None):
    s = []
    for vi in tg:
        v = views[vi]; sil = v.ids >= 0
        if extra is not None: sil = sil | v.visible(*extra)
        m = masks[vi]; s.append((sil & m).sum() / max(1, (sil | m).sum()))
    return float(np.mean(s))


def refit(photo_dir, masks, fit_dir, out, tyres_json):
    if not os.path.exists(os.path.join(out, 'fit_mesh.npz')):
        subprocess.run([sys.executable, '-m', 'recon.g9.fit', photo_dir, masks, os.path.join(fit_dir, 'fit.json'),
                        os.path.join(fit_dir, 'fit_mesh.npz'), out, '3', str(ITERS), tyres_json],
                       env={**os.environ, **FIT_ENV}, check=True, stdout=open(out + '.log', 'w'), stderr=subprocess.STDOUT)
    return AF.Body(out), json.load(open(os.path.join(out, 'fit.json')))['cameras']


def standoff(body, X):
    S, N = body.snap(X); return float(np.median(((X - S) * N).sum(1)))


def run(photo_dir, mask_dir, fit_dir, segs_dir, addons_json, tyres_json, work, out):
    os.makedirs(work, exist_ok=True)
    body = AF.Body(fit_dir); cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; views = []; masks = []
    for n in sorted(cams):
        _, m = SV.load(photo_dir, mask_dir, n); views.append(AF.View(n, cams[n]['cam'], (m.shape[1], m.shape[0]), body))
        masks.append(cv2.resize(m.astype(np.uint8), views[-1].size, interpolation=cv2.INTER_AREA) > 0)
    cb, cc = refit(photo_dir, mask_dir, fit_dir, os.path.join(work, 'control'), tyres_json)
    S = AF.lifted(views, segs_dir); groups = AF.group(S); rows = json.load(open(addons_json))['addons']
    assert len(rows) == len(groups), 'addons json does not match the groups (same LINK / MIN_PHOTOS?)'
    res = []
    for gi, (g, row) in enumerate(zip(groups, rows)):
        tg = AF.targets([(s['vi'], s['mask']) for s in g]); gd = os.path.join(work, f'g{gi}')
        share = strip_masks(mask_dir, os.path.join(gd, 'masks'), views, tg)
        r = dict(id=row['id'], photos=row['photos'], outline_share=round(share, 3))
        if share < OUTLINE_MIN:
            r.update(accepted=False, verdict='inside the outline (paint, lamp or panel)'); res.append(r); print(r, flush=True); continue
        nb, nc = refit(photo_dir, os.path.join(gd, 'masks'), fit_dir, os.path.join(gd, 'fit'), tyres_json)
        X = np.concatenate([s['X'] for s in g]); pull = standoff(nb, X) - standoff(cb, X)
        nviews = {vi: AF.View(views[vi].name, nc[views[vi].name]['cam'], (views[vi].size[0] * AF.DOWN, views[vi].size[1] * AF.DOWN), nb) for vi in tg}
        vlist = [nviews.get(i, views[i]) for i in range(len(views))]
        if row['kind'] == 'plate':
            p, piou = AF.fit_plate(nb, vlist, g, tg); V, F = AF.plate_mesh(nb, p)
            params = dict(A=p[:3].round(2).tolist(), B=p[3:6].round(2).tolist(), span=round(float(p[6]), 2), lean_deg=round(float(p[7]), 1), span_b=round(float(p[8]), 2), thickness=AF.THICK)
        else:
            p, piou = AF.fit_blob(nb, vlist, g, tg); V, F = AF.ellipsoid_mesh(p[:3], p[3:6])
            params = dict(centre=p[:3].round(2).tolist(), radii=p[3:6].round(2).tolist())
        V[:, 1] = np.abs(V[:, 1]); part = AF.both(V, F)
        cviews = [AF.View(v.name, cc[v.name]['cam'], (v.size[0] * AF.DOWN, v.size[1] * AF.DOWN), cb) if i in tg else v for i, v in enumerate(views)]
        old = outline_iou(cviews, tg, masks); new = outline_iou(vlist, tg, masks, part)
        ok = bool(pull >= MIN_PULL and new >= old - TOL)
        r.update(kind=row['kind'], pull_in=round(pull, 2), outline_iou_control_body=round(old, 4), outline_iou_new_body_plus_part=round(new, 4),
                 part_iou=round(piou, 3), params=params, refit=os.path.join(gd, 'fit'), accepted=ok,
                 verdict='stand-off part' if ok else ('body does not come back in' if pull < MIN_PULL else 'part does not pay for itself'))
        res.append(r); print(r, flush=True)
    json.dump(dict(addons=res, rules=dict(outline_min=OUTLINE_MIN, refit_iterations=ITERS, min_pull_in=MIN_PULL, tolerance=TOL),
                   source='fitted photos only'), open(out, 'w'), indent=1)




def final(photo_dir, mask_dir, fit_dir, segs_dir, test_json, tyres_json, out_masks, out_fit, out_json, iters='900'):
    """strip every accepted add-on from the fitted cut-outs, refit the body (ITERS > 0; 0 keeps FIT_DIR's body), then fit
    the parts on the final body"""
    body = AF.Body(fit_dir); cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; views = []
    for n in sorted(cams):
        _, m = SV.load(photo_dir, mask_dir, n); views.append(AF.View(n, cams[n]['cam'], (m.shape[1], m.shape[0]), body))
    S = AF.lifted(views, segs_dir); groups = AF.group(S); rows = json.load(open(test_json))['addons']
    acc = [(g, r) for g, r in zip(groups, rows) if r['accepted']]
    tg_all = {}
    for g, _ in acc:
        for vi, m in AF.targets([(s['vi'], s['mask']) for s in g]).items(): tg_all[vi] = tg_all[vi] | m if vi in tg_all else m
    share = strip_masks(mask_dir, out_masks, views, tg_all)
    print('stripped, outline share', round(share, 3), flush=True)
    if int(iters) > 0:
        subprocess.run([sys.executable, '-m', 'recon.g9.fit', photo_dir, out_masks, os.path.join(fit_dir, 'fit.json'),
                        os.path.join(fit_dir, 'fit_mesh.npz'), out_fit, '3', str(iters), tyres_json],
                       env={**os.environ, **FIT_ENV}, check=True, stdout=open(out_fit + '.log', 'w'), stderr=subprocess.STDOUT)
    else:       # ITERS 0: keep the body, fit the parts on it
        out_fit = fit_dir
    nb = AF.Body(out_fit); nc = json.load(open(os.path.join(out_fit, 'fit.json')))['cameras']
    vlist = [AF.View(v.name, nc[v.name]['cam'], (v.size[0] * AF.DOWN, v.size[1] * AF.DOWN), nb) for v in views]
    res = []
    for g, r in acc:
        tg = AF.targets([(s['vi'], s['mask']) for s in g])
        if r['kind'] == 'plate':
            p, piou = AF.fit_plate(nb, vlist, g, tg)
            params = dict(A=p[:3].round(2).tolist(), B=p[3:6].round(2).tolist(), span=round(float(p[6]), 2), lean_deg=round(float(p[7]), 1), span_b=round(float(p[8]), 2), thickness=AF.THICK)
        else:
            p, piou = AF.fit_blob(nb, vlist, g, tg); params = dict(centre=p[:3].round(2).tolist(), radii=p[3:6].round(2).tolist())
        res.append(dict(id=r['id'], kind=r['kind'], photos=r['photos'], params=params, part_iou=round(piou, 3), accepted=True,
                        test={k: v for k, v in r.items() if k in ('outline_share', 'pull_in', 'outline_iou_control_body', 'outline_iou_new_body_plus_part')}))
        print(res[-1], flush=True)
    json.dump(dict(addons=res, body_fit=out_fit, source='fitted photos only'), open(out_json, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'final': final(*sys.argv[2:])
    else: run(*sys.argv[1:9])
