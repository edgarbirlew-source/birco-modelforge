"""G13 add-on gate (generic): each add-on part against the photos where it is visible.

For every add-on (both sides together) and every photo, fitted and hold-out, the part is rendered with the photo's
camera, depth-tested against the whole model. It counts as visible when at least MIN_VIS pixels show. The photo's
add-on pixels are found in the photo itself: its stage-1 proposals (recon.g13.addon_segs) that the rendered part covers
by at least HIT of their pixels, plus SAM segments prompted with the box of each rendered piece.
  overlap      IoU of the rendered part and the photo's add-on pixels             gate >= 0.90
  position p90 90th percentile of the distance between the two outlines, both     gate <= 1.0 in
               directions, in inches at the part's depth
A visible add-on with no matching proposal in a photo scores overlap 0 there.
"""
import os
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt
from ..g9 import geom as G
from . import addon_segs as AS

MIN_VIS = 150
HIT = 0.3
MIN_OVERLAP = 0.90
MIN_OVERLAP_THIN = 0.70   # thin parts (fins, antennas, thin spoilers): phone photos cannot resolve their edges (Edgar, G14 rule 6)
THIN_IN = 1.0             # a part is thin when its smallest extent (one side) is under this
MAX_P90 = 1.0


def render(cam, size, V, F, zbuf):
    uv, z = G.project(cam, V, size); w, h = size; out = np.zeros((h, w), bool); dep = np.full((h, w), np.inf)
    for tri in F:
        if (z[tri] <= 1).any(): continue
        q = uv[tri]; x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w), min(y1, h)
        if x1 <= x0 or y1 <= y0: continue
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillConvexPoly(m, np.round((q - [x0, y0]) * 4).astype(np.int32), 1, shift=2)
        zt = z[tri].mean(); m = m.astype(bool) & (zt < zbuf[y0:y1, x0:x1] + 0.5)
        out[y0:y1, x0:x1] |= m; dep[y0:y1, x0:x1][m] = np.minimum(dep[y0:y1, x0:x1][m], zt)
    return out, dep


def outline(m):
    return m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)


def is_thin(V):
    """smallest principal extent of one side of the part (the part is mirrored, so split at y = 0)"""
    P = V[V[:, 1] > 0] if (V[:, 1] > 0).sum() > 3 else V
    P = P - P.mean(0); ax = np.linalg.svd(P, full_matrices=False)[2]
    return float(np.ptp(P @ ax[-1])) < THIN_IN


def gate(addons, body, views, segs_dirs, out_dir):
    """addons: {id: (V, F)} both sides, inches; body: (V, F) body + wheels; views: dicts name, role, cam, size, img"""
    os.makedirs(os.path.join(out_dir, 'addon_overlays'), exist_ok=True); rows = []
    for v in views:
        cam = np.asarray(v['cam']); size = v['size']; w, h = size
        uv, z = G.project(cam, body[0], size); ids = G.raster_mesh(uv, z, body[1], size, ids=True)
        zf = z[body[1]].mean(1); zbuf = np.where(ids >= 0, zf[np.maximum(ids, 0)], np.inf)
        sd = next((d for d in segs_dirs if os.path.exists(os.path.join(d, v['name'] + '.npz'))), None)
        props = [] if sd is None else [s for L in AS.load(sd, v['name']) for s in L]
        f = float(np.exp(cam[6]))
        for aid, (V, F) in addons.items():
            thin = is_thin(V); need = MIN_OVERLAP_THIN if thin else MIN_OVERLAP
            ren, dep = render(cam, size, V, F, zbuf)
            if ren.sum() < MIN_VIS: continue
            ph = np.zeros_like(ren)
            for s in props:
                if s.sum() and (s & ren).sum() >= HIT * s.sum(): ph |= s
            for s in AS.box_segments(v['img'], ren, v['full']): ph |= s
            iou = float((ren & ph).sum() / max(1, (ren | ph).sum()))
            if ph.any():
                d1 = distance_transform_edt(~outline(ph))[outline(ren)]; d2 = distance_transform_edt(~outline(ren))[outline(ph)]
                zmed = float(np.median(dep[ren])); p90 = float(np.percentile(np.r_[d1, d2], 90)) * zmed / f
            else:
                p90 = None
            ok = bool(iou >= need and p90 is not None and p90 <= MAX_P90)
            rows.append(dict(addon=aid, thin=thin, min_overlap=need, photo=v['name'], role=v['role'], visible_px=int(ren.sum()), overlap=round(iou, 4),
                             position_p90_in=None if p90 is None else round(p90, 2), pass_=ok))
            ys, xs = np.nonzero(ren | ph); cy, cx = int(ys.mean()), int(xs.mean()); r = max(80, int(1.5 * max(np.ptp(ys), np.ptp(xs))))
            img = v['img'].astype(np.float32) * 0.6
            img[ph & ~ren] = img[ph & ~ren] * 0.3 + np.array([0, 255, 0]) * 0.7
            img[ren & ~ph] = img[ren & ~ph] * 0.3 + np.array([0, 0, 255]) * 0.7
            img[ren & ph] = img[ren & ph] * 0.3 + np.array([255, 255, 255]) * 0.7
            crop = img[max(0, cy - r):cy + r, max(0, cx - r):cx + r].astype(np.uint8); crop = cv2.resize(crop, (512, int(512 * crop.shape[0] / crop.shape[1])))
            cv2.putText(crop, f"{aid} {v['name'][9:]} IoU {iou:.2f} p90 {p90 if p90 is None else round(p90, 2)}", (6, 22), 0, 0.55, (255, 255, 255), 2)
            cv2.imwrite(os.path.join(out_dir, 'addon_overlays', f"{aid}_{v['name']}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 85])
    summ = {}
    for r in rows:
        s = summ.setdefault(r['addon'], dict(photos=0, pass_=0, overlap_min=1.0, p90_max=0.0, thin=r['thin'], need=r['min_overlap']))
        s['photos'] += 1; s['pass_'] += r['pass_']; s['overlap_min'] = min(s['overlap_min'], r['overlap'])
        s['p90_max'] = max(s['p90_max'], r['position_p90_in'] if r['position_p90_in'] is not None else np.inf)
    for s in summ.values(): s['all_pass'] = bool(s['photos'] and s['pass_'] == s['photos'])
    return rows, summ
