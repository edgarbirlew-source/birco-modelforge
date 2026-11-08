"""G9 step 1: cut the car out of each photo (generic, any car).

YOLOv8x-seg finds the largest vehicle (COCO car / truck / bus). SAM 2.1-L is then prompted with its box and with a grid
of positive points inside it, which gives a pixel-accurate outline (the recon.g7.cutout method). Holes such as glass
are filled and only the largest piece is kept. Two masks are written:
  full  the whole car
  body  full minus thin protrusions (door mirrors, aerials), the target for the outline fit and the gate
Each mask also records whether the car touches the frame edge, since cropped photos are only scored inside the frame.

usage: python -m recon.g9.masks PHOTO_DIR OUT_DIR WEIGHTS_DIR
"""
import os, sys, glob, json
import numpy as np, cv2
from ..g7.cutout import largest, fill_holes, strip_thin

VEH = {2, 5, 7}


def run(photo_dir, out, wdir):
    from ultralytics import YOLO, SAM
    os.makedirs(out, exist_ok=True)
    yolo = YOLO(os.path.join(wdir, 'yolov8x-seg.pt')); sam = SAM(os.path.join(wdir, 'sam2.1_l.pt')); rep = {}
    for p in sorted(glob.glob(os.path.join(photo_dir, os.environ.get('G9_ONLY', '*') + '.jpg'))):
        f = os.path.basename(p); img = cv2.imread(p); h, w = img.shape[:2]
        r = yolo(img, verbose=False, retina_masks=True, conf=0.05)[0]
        best = None
        for i, c in enumerate(r.boxes.cls.cpu().numpy().astype(int)):
            if c not in VEH: continue
            m = r.masks.data[i].cpu().numpy() > 0.5
            if best is None or m.sum() > best.sum(): best = m
        if best is None:      # car fills the frame (close-up): no vehicle box, prompt SAM with the whole frame
            best = np.zeros((h, w), bool); best[int(.05*h):int(.95*h), int(.05*w):int(.95*w)] = True
        y = cv2.resize(best.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
        ys, xs = np.nonzero(y); L = xs.max() - xs.min(); pad = 0.02 * L
        box = [max(0, xs.min() - pad), max(0, ys.min() - pad), min(w - 1, xs.max() + pad), min(h - 1, ys.max() + pad)]
        er = cv2.erode(y.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
        gy, gx = np.mgrid[0:h:max(8, h // 9), 0:w:max(8, w // 14)]
        pts = [(int(a), int(b)) for a, b in zip(gx.ravel(), gy.ravel()) if er[b, a]]
        rs = sam(img, bboxes=[box], points=[pts], labels=[[1] * len(pts)], verbose=False)[0]
        ms = rs.masks.data.cpu().numpy() > 0.5
        full = ms.any(0) if ms.ndim == 3 else ms
        full = fill_holes(largest(full))
        rr = max(3, int(0.008 * L))
        grow = cv2.dilate(y.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rr + 1, 2 * rr + 1))).astype(bool)
        full = full & grow
        full = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.5) > 0.5
        full = fill_holes(largest(full))
        body, dropped = strip_thin(full)
        cv2.imwrite(os.path.join(out, 'full_' + f[:-4] + '.png'), full.astype(np.uint8) * 255)
        cv2.imwrite(os.path.join(out, 'body_' + f[:-4] + '.png'), body.astype(np.uint8) * 255)
        edge = {'left': bool(full[:, :3].any()), 'right': bool(full[:, -3:].any()), 'top': bool(full[:3].any()), 'bottom': bool(full[-3:].any())}
        rep[f] = {'size': [w, h], 'iou_vs_yolo': round(float((full & y).sum() / (full | y).sum()), 4), 'area_full': int(full.sum()),
                  'area_body': int(body.sum()), 'removed_protrusions': dropped, 'touches_frame': edge}
        print(f, rep[f], flush=True)
    fn = os.path.join(out, 'masks_report.json')
    old = json.load(open(fn)) if os.path.exists(fn) else {}
    old.update(rep); json.dump(old, open(fn, 'w'), indent=1)


if __name__ == '__main__':
    run(*sys.argv[1:4])
