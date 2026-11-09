"""G13 add-on step, stage 3 (generic, any car): strip the add-ons from the body cut-outs, as door mirrors already are.

For each photo, the add-on's pixels are taken out of the body cut-out. They are found in the photo itself: every
stage-1 proposal (recon.g13.addon_segs) that the projected add-on parts cover by at least HIT of its pixels, plus a SAM
segment prompted with the box of each projected piece (addon_segs.box_segments). Holes are then filled and the largest piece
kept, so only add-on pixels that make the outline are removed; pixels inside the body outline stay.

The add-ons themselves come from the fitted photos only (recon.g13.addon_fit). A hold-out photo's camera (solved
against the body without looking at add-ons) is used only to say which of its own proposals are the add-on.

usage: python -m recon.g13.strip PHOTO_DIR ADDONS_JSON FIT_DIR MASK_DIR SEGS_DIR OUT_MASK_DIR [CAMERAS_JSON]
"""
import os, sys, json, shutil, glob
import numpy as np, cv2
from ..g7.cutout import largest, fill_holes
from ..g9 import geom as G
from . import addon_fit as AF, addon_segs as AS

HIT = 0.3
NEAR = float(os.environ.get('G13_STRIP_NEAR', 0))   # 0: whole proposals (G13); >0: only pixels this close to the add-on


def addon_render(parts, cam, size, body):
    """add-on pixels in front of the body, full resolution"""
    uv, z = G.project(cam, body.V, size); zb = G.raster_mesh(uv, z, body.F, size, ids=True)
    zf = z[body.F].mean(1); zbuf = np.where(zb >= 0, zf[np.maximum(zb, 0)], np.inf)
    out = np.zeros((size[1], size[0]), bool)
    for _, V, F in parts:
        uv, z = G.project(cam, V, size)
        for tri in F:
            if (z[tri] <= 1).any(): continue
            q = uv[tri]; x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int) + 1
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size[0]), min(y1, size[1])
            if x1 <= x0 or y1 <= y0: continue
            m = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillConvexPoly(m, np.round((q - [x0, y0]) * 4).astype(np.int32), 1, shift=2)
            out[y0:y1, x0:x1] |= m.astype(bool) & (z[tri].mean() < zbuf[y0:y1, x0:x1] + 0.5)
    return out


def cameras(fit_dir, cams_json=None):
    cams = {n: np.asarray(c['cam'], float) for n, c in json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras'].items()}
    if cams_json:
        for n, r in json.load(open(cams_json))['cameras'].items():
            if r['role'] == 'holdout': cams[n] = AS.cam_from_row(r)
    return cams


def run(photo_dir, addons_json, fit_dir, mask_dir, segs_dir, out, cams_json=None):
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(mask_dir, '*')):
        if os.path.isfile(f): shutil.copy(f, out)
    body = AF.Body(fit_dir); parts = AF.meshes(addons_json, fit_dir); rep = {}
    for n, cam in sorted(cameras(fit_dir, cams_json).items()):
        if not os.path.exists(os.path.join(segs_dir, n + '.npz')): continue
        bm = cv2.imread(os.path.join(mask_dir, 'body_' + n + '.png'), 0) > 127; h, w = bm.shape
        ren = addon_render(parts, cam, (w, h), body) if parts else np.zeros_like(bm)
        P, B = AS.load(segs_dir, n); cut = np.zeros_like(bm); used = 0
        img = cv2.imread(os.path.join(photo_dir, n + '.jpg')); full = cv2.imread(os.path.join(mask_dir, 'full_' + n + '.png'), 0) > 127
        # G14: a proposal can be much bigger than the add-on (SAM takes the whole orange chin under a dive plane);
        # only its pixels close to where the add-on projects are cut, so the body around the add-on stays
        near = None
        if NEAR > 0:
            k = int(NEAR * np.sqrt(full.sum())) | 1
            near = cv2.dilate(ren.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
        for s in list(P) + list(B):
            if s.sum() and (s & ren).sum() >= HIT * s.sum(): cut |= s; used += 1
        for s in AS.box_segments(img, ren, full): cut |= s; used += 1
        if near is not None: cut &= near
        nb = fill_holes(largest(bm & ~cut))
        cv2.imwrite(os.path.join(out, 'body_' + n + '.png'), nb.astype(np.uint8) * 255)
        rep[n] = dict(proposals_stripped=used, px_removed=int((bm & ~nb).sum()), addon_px_projected=int(ren.sum()))
        print(n, rep[n], flush=True)
    json.dump(dict(rule=f'proposal stripped when the projected add-ons cover >= {HIT} of it', photos=rep),
              open(os.path.join(out, 'strip_report.json'), 'w'), indent=1)


if __name__ == '__main__':
    run(*sys.argv[1:8])
