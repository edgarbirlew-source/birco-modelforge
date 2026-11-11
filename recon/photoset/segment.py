"""Vehicle-only segmentation with a trained instance-segmentation network (YOLOv8x-seg, COCO).

The subject vehicle is the car/truck instance that is largest and nearest the image centre. Every other detected
instance (e.g. the parked pickup) and everything outside the subject mask (house, garage, trees, driveway, shadows)
is background. Camera features are only taken from `feature_mask`: the subject mask eroded so that no keypoint
descriptor window straddles the background edge.
"""
import os
import numpy as np, cv2

WEIGHTS = os.environ.get('MF_SEG_WEIGHTS', '/home/claude/gt40w/yolov8x-seg.pt')
VEHICLE_CLASSES = {'car', 'truck', 'bus'}
_model = None


def model():
    global _model
    if _model is None:
        from ultralytics import YOLO
        _model = YOLO(WEIGHTS)
    return _model


def segment(path, erode_px=12, conf=0.25):
    img = cv2.imread(path); h, w = img.shape[:2]
    res = model().predict(img, conf=conf, retina_masks=True, verbose=False)[0]
    names = res.names; inst = []
    if res.masks is not None:
        for i in range(len(res.boxes)):
            cls = names[int(res.boxes.cls[i])]; m = res.masks.data[i].cpu().numpy() > 0.5
            if m.shape != (h, w): m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
            ys, xs = np.nonzero(m)
            if not len(xs): continue
            c = np.array([xs.mean() / w - .5, ys.mean() / h - .5]); area = m.mean()
            inst.append({'cls': cls, 'conf': float(res.boxes.conf[i]), 'mask': m, 'area_frac': float(area),
                         'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                         'score': float(area * (1.0 - min(1.0, np.linalg.norm(c))))})
    veh = [d for d in inst if d['cls'] in VEHICLE_CLASSES]
    if not veh:
        return {'ok': False, 'reason': 'no vehicle instance found', 'instances': [{k: v for k, v in d.items() if k != 'mask'} for d in inst]}
    subj = max(veh, key=lambda d: d['score'])
    mask = subj['mask'].copy()
    # merge other same-vehicle fragments that overlap the subject strongly (split masks of one car)
    for d in veh:
        if d is subj: continue
        if (d['mask'] & mask).sum() > 0.6 * d['mask'].sum(): mask |= d['mask']
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if n > 2: mask = lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    feat = cv2.erode(mask.astype(np.uint8), np.ones((2 * erode_px + 1,) * 2, np.uint8)) > 0
    others = [{'cls': d['cls'], 'conf': round(d['conf'], 3), 'bbox': d['bbox']} for d in inst if d is not subj and not ((d['mask'] & subj['mask']).sum() > 0.6 * d['mask'].sum())]
    return {'ok': True, 'mask': mask, 'feature_mask': feat, 'subject': {'cls': subj['cls'], 'conf': round(subj['conf'], 3), 'bbox': subj['bbox']},
            'excluded_instances': others, 'mask_frac': float(mask.mean()), 'feature_frac': float(feat.mean()),
            'background_frac': float(1 - mask.mean()), 'erode_px': erode_px, 'size': [w, h]}
