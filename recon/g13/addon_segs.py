"""G13 add-on step, stage 1 (generic, any car): propose add-on parts in each FITTED photo.

An add-on is a part that stands off the body shell: a fin or dive plane, a spoiler, a door mirror, a roof rack. The
smooth body cannot show one, so the joint fit stretches the body to cover it. In at least some views an add-on makes
the car's outline, so proposals are SAM segments prompted at points just inside the cut-out's outline (about 120 per
photo). A segment is kept when it touches the outline, lies on the car, and covers 0.03 to 1.5 % of the car. Segments
that are mostly tyre or wheel (by the projected spec wheels) are dropped, and near-duplicates are merged. Each kept
segment is labelled by shape:
- plate: thin and elongated (min-area rectangle aspect >= 3), e.g. fins, spoilers, racks
- blob: everything else, e.g. mirrors

Stage 2 (addon_fit) decides which proposals are real stand-off parts and which are just paint or panels on the outline.

usage: python -m recon.g13.addon_segs PHOTO_DIR MASK_DIR FIT_DIR OUT_DIR [CAMERAS_JSON]
  CAMERAS_JSON (an evidence cameras.json) adds its hold-out photos. Their proposals come from the photo alone: the
  camera only places the spec wheels, so tyre segments can be dropped. They are used to strip add-ons from the
  hold-out cut-outs and to score the add-on gate, never to fit an add-on.
"""
import os, sys, json
import numpy as np, cv2
from ..g9 import geom as G, solve as SV, export as X

N_PTS = 120


def wheel_mask(cam, size):
    m = np.zeros((size[1], size[0]), bool)
    for _, Vw, Fw, *_ in X.wheels(SV.SPEC, np.array([0, 0, 0])):
        uv, z = G.project(cam, Vw, size); m |= G.raster_mask_fast(uv, z, Fw, size).astype(bool)
    return m


def is_plate(s):
    cnts, _ = cv2.findContours(s.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea); (_, _), (rw, rh), _ = cv2.minAreaRect(c)
    return max(rw, rh) / max(1.0, min(rw, rh)) >= 3


def proposals(sam, img, car, wm):
    h, w = car.shape; ys, xs = np.nonzero(car); L = xs.max() - xs.min(); A = car.sum()
    r = max(3, int(0.008 * L))
    inner = cv2.erode(car.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    c = max(cv2.findContours(inner, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0]
    pts = c[::max(1, len(c) // N_PTS)].tolist()
    edge = car & ~cv2.erode(car.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); segs = []
    for i in range(0, len(pts), 32):
        b = pts[i:i + 32]
        res = sam(img, points=[[p] for p in b], labels=[[1]] * len(b), verbose=False)[0]
        for m in res.masks.data.cpu().numpy():
            m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
            a = m.sum() / A
            if 0.0003 < a < 0.015 and (m & edge).sum() > 20 and (m & car).sum() > 0.8 * m.sum() and (m & wm).sum() < 0.3 * m.sum():
                segs.append(m & car)
    keep = []
    for s in sorted(segs, key=lambda m: -m.sum()):
        if all((s & k).sum() / (s | k).sum() < 0.6 for k in keep): keep.append(s)
    P = [s for s in keep if is_plate(s)]; B = [s for s in keep if not is_plate(s)]
    return P, B


def cam_from_row(r):
    """an evidence cameras.json row -> the 10-number camera vector"""
    return np.r_[r['rotation_vector'], r['camera_centre_in'], np.log(r['focal_px']), r['k1'], r['principal_offset_px']]


def box_segments(img, ren, car, min_px=150, pad=0.15, grow=3.0):
    """the photo's own segment of each projected add-on piece: SAM prompted with the piece's box and its most interior
    point (the model only says where to look; the pixels come from the photo). Kept when inside the car's cut-out and
    at most `grow` times the projected area."""
    from ..g9 import solve as SV
    n, lab = cv2.connectedComponents(ren.astype(np.uint8)); out = []
    h, w = ren.shape
    for k in range(1, n):
        c = lab == k
        if c.sum() < min_px: continue
        ys, xs = np.nonzero(c); bw, bh = np.ptp(xs) + 1, np.ptp(ys) + 1
        box = [max(0, xs.min() - pad * bw), max(0, ys.min() - pad * bh), min(w - 1, xs.max() + pad * bw), min(h - 1, ys.max() + pad * bh)]
        dt = cv2.distanceTransform(c.astype(np.uint8), cv2.DIST_L2, 5); py, px = np.unravel_index(dt.argmax(), dt.shape)
        r = SV.sam()(img, bboxes=[box], points=[[[float(px), float(py)]]], labels=[[1]], verbose=False)[0]
        m = cv2.resize(r.masks.data[0].cpu().numpy().astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
        m &= car
        if 0 < m.sum() <= grow * c.sum(): out.append(m)
    return out


def run(photo_dir, mask_dir, fit_dir, out, cams_json=None):
    from ultralytics import SAM
    os.makedirs(out, exist_ok=True); sam = SAM(os.path.join(SV.WEIGHTS, 'sam2.1_l.pt'))
    cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; rep = {}
    if cams_json:
        cams = {n: dict(cam=cam_from_row(r).tolist()) for n, r in json.load(open(cams_json))['cameras'].items() if r['role'] == 'holdout'}
    for n in sorted(cams):
        img = cv2.imread(os.path.join(photo_dir, n + '.jpg')); h, w = img.shape[:2]
        car = cv2.imread(os.path.join(mask_dir, 'full_' + n + '.png'), 0) > 127
        P, B = proposals(sam, img, car, wheel_mask(np.asarray(cams[n]['cam']), (w, h)))
        pk = lambda L: np.packbits(np.array(L, bool), axis=-1) if L else np.zeros((0, h, (w + 7) // 8), np.uint8)
        np.savez_compressed(os.path.join(out, n + '.npz'), plates=pk(P), blobs=pk(B), w=w, h=h)
        rep[n] = dict(plates=len(P), blobs=len(B)); print(n, rep[n], flush=True)
    fn = os.path.join(out, 'segs_report.json'); old = json.load(open(fn)) if os.path.exists(fn) else {}
    old.update(rep); json.dump(old, open(fn, 'w'), indent=1)


def load(out, n):
    z = np.load(os.path.join(out, n + '.npz')); w = int(z['w'])
    un = lambda a: np.unpackbits(a, axis=-1)[..., :w].astype(bool)
    return un(z['plates']), un(z['blobs'])


if __name__ == '__main__':
    run(*sys.argv[1:6])
