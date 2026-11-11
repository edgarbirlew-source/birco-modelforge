"""G7 step 1: cut the car out of every photo (sharp outline for the contour fit and the Contour match gate).

SAM 2.1-L (Meta, Apache-2.0 weights, run through ultralytics 8.4.203, AGPL-3.0) prompted with the box of the
YOLOv8x-seg vehicle mask the earlier runs cached (recon.photoset.segment) and a grid of positive points inside that
mask. YOLO's mask is low resolution (rounded corners, soft nose tip); SAM's follows the paint edge to the pixel.
Holes (see-through glass) are filled and only the largest piece is kept.

Two masks per photo:
  full  the whole car (body, wheels, mirrors): what the gate compares against the full model render
  body  full minus thin protrusions (door mirrors, aerials): an opening with a disc ~1.2 % of the car length, put
        back everywhere except where it removed a thin piece above the beltline; this is the body fit's target

usage: python -m recon.g7.cutout PHOTO_DIR YOLO_MASK_DIR OUT_DIR SAM_WEIGHTS
"""
import os, sys, glob, json
import numpy as np, cv2


def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    if n <= 1: return m.astype(bool)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); return lab == k


def fill_holes(m):
    c, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros(m.shape, np.uint8); cv2.drawContours(out, c, -1, 1, -1); return out.astype(bool)


def strip_thin(full):
    ys, xs = np.nonzero(full); L = xs.max() - xs.min()
    r = max(3, int(0.012 * L)); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    op = cv2.morphologyEx(full.astype(np.uint8), cv2.MORPH_OPEN, k).astype(bool)
    rem = full & ~op
    # only drop removed pieces that are thin protrusions (components touching the opened body on a short edge)
    n, lab, st, _ = cv2.connectedComponentsWithStats(rem.astype(np.uint8), 8)
    body = op.copy(); dropped = []
    for i in range(1, n):
        comp = lab == i; a = st[i, cv2.CC_STAT_AREA]; h = st[i, cv2.CC_STAT_HEIGHT]; w = st[i, cv2.CC_STAT_WIDTH]
        # a mirror / aerial sticks out sideways or upward: compact blob of size >~ r. Thin slivers along the
        # outline (the opening rounding corners) are long and narrow: put those back.
        sliver = max(h, w) > 6 * min(h, w) or a < (r * r) * 0.8
        if sliver: body |= comp
        else: dropped.append((int(st[i, 0]), int(st[i, 1]), int(w), int(h), int(a)))
    return largest(body), dropped


def run(photo_dir, yolo_dir, out, weights):
    from ultralytics import SAM
    os.makedirs(out, exist_ok=True); sam = SAM(weights); rep = {}
    for p in sorted(glob.glob(os.path.join(photo_dir, '*.png'))):
        f = os.path.basename(p); img = cv2.imread(p); h, w = img.shape[:2]
        y = cv2.imread(os.path.join(yolo_dir, f), 0) > 127
        ys, xs = np.nonzero(y); pad = 0.02 * (xs.max() - xs.min())
        box = [max(0, xs.min() - pad), max(0, ys.min() - pad), min(w - 1, xs.max() + pad), min(h - 1, ys.max() + pad)]
        er = cv2.erode(y.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
        gy, gx = np.mgrid[0:h:max(8, h // 9), 0:w:max(8, w // 14)]
        pts = [(int(a), int(b)) for a, b in zip(gx.ravel(), gy.ravel()) if er[b, a]]
        r = sam(img, bboxes=[box], points=[pts], labels=[[1] * len(pts)], verbose=False)[0]
        ms = r.masks.data.cpu().numpy() > 0.5
        full = ms.any(0) if ms.ndim == 3 else ms
        full = fill_holes(largest(full)); full = cv2.morphologyEx(full.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
        # SAM sometimes runs into the tyres' contact shadows on the concrete: keep it within the YOLO mask grown by
        # 0.8 % of the car length (YOLO's outline is soft but does not follow shadows), then smooth pixel noise
        rr = max(3, int(0.008 * (xs.max() - xs.min())))
        grow = cv2.dilate(y.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rr + 1, 2 * rr + 1))).astype(bool)
        full = full & grow
        full = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 2.0) > 0.5
        full = fill_holes(largest(full))
        body, dropped = strip_thin(full)
        cv2.imwrite(os.path.join(out, 'full_' + f), full.astype(np.uint8) * 255)
        cv2.imwrite(os.path.join(out, 'body_' + f), body.astype(np.uint8) * 255)
        iou = float((full & y).sum() / (full | y).sum())
        rep[f] = {'iou_vs_yolo': round(iou, 4), 'area_full': int(full.sum()), 'area_body': int(body.sum()), 'removed_protrusions': dropped,
                  'n_points': len(pts), 'box': [round(v, 1) for v in box]}
        print(f, rep[f], flush=True)
    json.dump(rep, open(os.path.join(out, 'cutout_report.json'), 'w'), indent=1)
    return rep


if __name__ == '__main__':
    run(*sys.argv[1:5])
