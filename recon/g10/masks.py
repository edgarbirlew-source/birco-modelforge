"""G10 cut-out repair (generic, any car): SAM misses paint that is washed out by glare (bright nose and fender tops,
windscreen edges), which leaves notches in the outline that no model can or should fit, and the thin-part stripping
then also removes the ragged bits around them. The YOLO vehicle mask has no such notches but overshoots the outline by a
few pixels. The repaired cut-out is SAM's mask united with the bright pixels (glare) of the YOLO mask shrunk by its
overshoot (measured per photo where both agree; the dark shadow band under the car is not added), then holes filled, largest piece kept and thin protrusions (door mirrors, aerials) stripped as before.

SAM prompted with points also drops dark parts in shadow (a tyre under a dark arch, the black intake under the nose,
the chin in shade). With G10_SAM_BOX=1, SAM is run once more prompted with the YOLO vehicle box, which keeps those
parts, and its mask is united too. The box mask is used only if it adds under 10 % of the area (otherwise it has run
onto the ground or the background and is ignored, logged as box_rejected).

usage: python -m recon.g10.masks PHOTO_DIR G9_MASK_DIR OUT_DIR WEIGHTS_DIR
"""
import os, sys, glob, json
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt
from ..g7.cutout import largest, fill_holes, strip_thin

VEH = {2, 5, 7}
SAM_BOX = os.environ.get('G10_SAM_BOX', '0') == '1'
BOX_MAX_ADD = 0.10


def overshoot(y, sam):
    """median distance (px) from the YOLO outline to SAM's outline, over the outline points where the two are close."""
    e = sam.astype(np.uint8) - cv2.erode(sam.astype(np.uint8), np.ones((3, 3), np.uint8))
    dt = distance_transform_edt(e == 0)
    ey = (y.astype(np.uint8) - cv2.erode(y.astype(np.uint8), np.ones((3, 3), np.uint8))).astype(bool)
    d = dt[ey & ~sam]                                     # YOLO outline outside SAM
    d = d[d < 30]
    return float(np.median(d)) if len(d) > 50 else 4.0


def run(photo_dir, g9_masks, out, wdir):
    from ultralytics import YOLO
    os.makedirs(out, exist_ok=True)
    yolo = YOLO(os.path.join(wdir, 'yolov8x-seg.pt')); rep = {}
    if SAM_BOX:
        from ultralytics import SAM
        sam_model = SAM(os.path.join(wdir, 'sam2.1_l.pt'))
    for p in sorted(glob.glob(os.path.join(photo_dir, '*.jpg'))):
        f = os.path.basename(p)[:-4]; img = cv2.imread(p); h, w = img.shape[:2]
        sam = cv2.imread(os.path.join(g9_masks, 'full_' + f + '.png'), 0) > 127
        r = yolo(img, verbose=False, retina_masks=True, conf=0.05)[0]; best = None
        for i, c in enumerate(r.boxes.cls.cpu().numpy().astype(int)):
            if c not in VEH: continue
            m = cv2.resize((r.masks.data[i].cpu().numpy() > 0.5).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
            if (m & sam).sum() > (0 if best is None else (best & sam).sum()): best = m
        if best is None:
            full = sam; os_px = None
        else:
            os_px = overshoot(best, sam); k = int(round(os_px)) + 1
            yi = cv2.erode(best.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))).astype(bool)
            # only bright pixels are added (glare-washed paint); the dark band under the car (shadow, underbody) that YOLO
            # also covers is left out
            V = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 2].astype(float)
            add = yi & ~sam & (V > 0.6 * np.median(V[sam]))
            add = cv2.morphologyEx(add.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
            full = sam | add
            box_add = None
            if SAM_BOX:
                ys, xs = np.nonzero(best)
                bm = sam_model(img, bboxes=[[xs.min(), ys.min(), xs.max(), ys.max()]], verbose=False)[0].masks.data[0].cpu().numpy() > 0.5
                bm = cv2.resize(bm.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
                box_add = int((bm & ~full).sum())
                if box_add < BOX_MAX_ADD * full.sum(): full = full | bm
                else: box_add = 'box_rejected'
            full = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.5) > 0.5
            full = fill_holes(largest(full))
        body, dropped = strip_thin(full)
        cv2.imwrite(os.path.join(out, 'full_' + f + '.png'), full.astype(np.uint8) * 255)
        cv2.imwrite(os.path.join(out, 'body_' + f + '.png'), body.astype(np.uint8) * 255)
        rep[f] = dict(yolo_overshoot_px=os_px, sam_box_added_px=box_add if best is not None else None, added_px=int((full & ~sam).sum()), area_full=int(full.sum()), area_body=int(body.sum()),
                      removed_protrusions=dropped)
        print(f, rep[f], flush=True)
    json.dump(rep, open(os.path.join(out, 'masks_report.json'), 'w'), indent=1)


if __name__ == '__main__':
    run(*sys.argv[1:5])
