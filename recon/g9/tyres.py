"""G9 step 2a': find the tyres in a photo with no camera (generic: every car stands on round tyres).

SAM 2.1 is prompted with a grid of single points over the lower 65 % of the car cut-out (one image encoding, one
mask per point). A mask is a tyre candidate if
  - its filled outline is an ellipse (overlap of its convex hull with its fitted ellipse >= 0.8), axis ratio >= 0.25
  - its area is 0.2 %..20 % of the car's
  - it is dark on average (tyre rubber; the rim inside is filled, so the ring is measured: the outer 25 % band)
  - the ellipse's lowest point sits on the car outline's lower edge (tyres touch the ground)
Candidates are clustered by centre; the largest ellipse of each cluster (the tyre's outer edge, not the rim) is kept.

usage: python -m recon.g9.tyres PHOTO_DIR MASK_DIR OUT_JSON [NAME ...]
"""
import os, sys, json, glob
import numpy as np, cv2


def ellipse_mask(e, shape):
    m = np.zeros(shape, np.uint8)
    cv2.ellipse(m, (int(round(e[0])), int(round(e[1]))), (int(round(e[2] / 2)), int(round(e[3] / 2))), e[4], 0, 360, 1, -1)
    return m.astype(bool)


def lower_edge(carmask):
    """for each column, the lowest car pixel (or -1)."""
    h = carmask.shape[0]; any_ = carmask.any(0)
    low = h - 1 - np.argmax(carmask[::-1], 0); low[~any_] = -1
    return low


def find(img, carmask, sam, grid=(26, 12)):
    h, w = carmask.shape; ys, xs = np.nonzero(carmask)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    gy = np.linspace(y0 + 0.35 * (y1 - y0), y1 - 0.03 * (y1 - y0), grid[1]); gx = np.linspace(x0, x1, grid[0])
    pts = [(float(a), float(b)) for b in gy for a in gx if carmask[int(b), int(a)]]
    if not pts: return []
    ms = []
    sam.set_image(img)                         # one image encoding, then batches of point prompts
    for k in range(0, len(pts), 48):
        q = pts[k:k + 48]
        r = sam(points=[[p] for p in q], labels=[[1] for _ in q])[0]
        ms.extend(list(r.masks.data.cpu().numpy() > 0.5))
    sam.reset_image()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    low = lower_edge(carmask); car_area = carmask.sum(); cands = []
    for m in ms:
        m = m & carmask
        a = m.sum()
        if a < 0.002 * car_area or a > 0.2 * car_area: continue
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=cv2.contourArea)
        if len(c) < 20: continue
        c = cv2.convexHull(c)            # a tyre half hidden by the arch: use the hull of what is visible
        filled = np.zeros_like(m, np.uint8); cv2.drawContours(filled, [c], -1, 1, -1); filled = filled.astype(bool)
        if len(c) < 5: continue
        e = cv2.fitEllipse(c[:, 0].astype(np.float32)); E = (e[0][0], e[0][1], e[1][0], e[1][1], e[2])
        if min(E[2], E[3]) / max(E[2], E[3]) < 0.25: continue
        em = ellipse_mask(E, m.shape); iou = (em & filled).sum() / max(1, (em | filled).sum())
        if iou < 0.8: continue
        # ring = outer band of the ellipse (rubber)
        inner = ellipse_mask((E[0], E[1], E[2] * 0.75, E[3] * 0.75, E[4]), m.shape)
        ring = em & ~inner & carmask
        if ring.sum() < 20 or gray[ring].mean() > 105: continue
        # bottom of the ellipse on the car's lower outline
        bx = np.nonzero(em.any(0))[0]; by = max(np.nonzero(em[:, int(E[0])])[0]) if em[:, int(min(w - 1, max(0, E[0])))].any() else None
        lo = low[int(min(w - 1, max(0, E[0])))]
        if by is None or lo < 0 or abs(by - lo) > 0.07 * (y1 - y0) + 6: continue
        cands.append(dict(ellipse=[float(v) for v in E], iou=round(float(iou), 3), dark=round(float(gray[ring].mean()), 1), area=int(em.sum())))
    # cluster by centre, keep the largest
    cands.sort(key=lambda c: -c['area']); keep = []
    for c in cands:
        e = c['ellipse']
        if any(np.hypot(e[0] - k['ellipse'][0], e[1] - k['ellipse'][1]) < 0.35 * max(k['ellipse'][2], k['ellipse'][3]) for k in keep): continue
        keep.append(c)
    for c in keep:
        E = c['ellipse']; t = np.linspace(0, 2 * np.pi, 72, endpoint=False); ca, sa = np.cos(np.radians(E[4])), np.sin(np.radians(E[4]))
        c['points'] = np.stack([E[0] + E[2] / 2 * np.cos(t) * ca - E[3] / 2 * np.sin(t) * sa,
                                E[1] + E[2] / 2 * np.cos(t) * sa + E[3] / 2 * np.sin(t) * ca], 1).round(1).tolist()
    return keep


def predictor():
    from ultralytics.models.sam import SAM2Predictor
    return SAM2Predictor(overrides=dict(model=os.environ.get('G9_SAM', '/root/weights/sam2.1_l.pt'), task='segment', mode='predict',
                                        imgsz=1024, save=False, verbose=False, conf=0.25))


def run(photo_dir, mask_dir, out, names=None):
    sam = predictor()
    res = json.load(open(out)) if os.path.exists(out) else {}
    for p in sorted(glob.glob(os.path.join(photo_dir, '*.jpg'))):
        n = os.path.basename(p)[:-4]
        if names and n not in names: continue
        img = cv2.imread(p); m = cv2.imread(os.path.join(mask_dir, 'full_' + n + '.png'), 0) > 127
        res[n] = find(img, m, sam)
        print(n, len(res[n]), [(round(c['ellipse'][0]), round(c['ellipse'][1]), round(c['ellipse'][2]), round(c['ellipse'][3])) for c in res[n]], flush=True)
        json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:] or None)
