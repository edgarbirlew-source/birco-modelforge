"""Wheel / tyre detection with a trained object detector (YOLOv8x trained on Open Images V7, classes 'Wheel' and
'Tire'). No colour thresholds are used anywhere in detection or gating.

A candidate is accepted only if all geometric gates pass:
  G1 class is Wheel or Tire and confidence >= ACCEPT (between AMBIG and ACCEPT: kept but flagged ambiguous)
  G2 its centre lies on the subject vehicle (dilated mask), so wheels of other vehicles are rejected
  G3 its bottom edge lies in the lower part of the vehicle (wheels touch the ground; nose and deck panels do not)
  G4 aspect ratio is that of a foreshortened circle (0.25 .. 1.6)
  G5 front/rear photos: the centre lies in the outer 32% of the vehicle's width on either side (tyres sit at the
     corners; the nose/tail panels and grille sit in the middle)
  G6 side and corner photos: the box does not reach the image-side end where the nose or tail overhang is outermost
     (the overhangs extend beyond the wheels)
Wheel and Tire boxes of the same wheel are merged: the tyre box is the tyre boundary, the wheel box the rim.
The wheel centre comes from an ellipse fitted to grey-level edges inside the tyre box (falls back to the box centre).
"""
import os
import numpy as np, cv2

WEIGHTS = os.environ.get('MF_WHEEL_WEIGHTS', '/home/claude/gt40w/yolov8x-oiv7.pt')
ACCEPT, AMBIG = 0.35, 0.15
# image side(s) where the nose or tail overhang is the vehicle's outermost point, per photo position. The far-side wheel
# of a corner view can legitimately reach the other end, so only the overhang end is gated.
OVERHANG_END = {'02': 'L', '03': 'LR', '04': 'R', '06': 'L', '07': 'LR', '08': 'R'}
_model = None


def model():
    global _model
    if _model is None:
        from ultralytics import YOLO
        _model = YOLO(WEIGHTS)
    return _model


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0, x2 - x1) * max(0, y2 - y1); u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def fit_center(gray, box):
    x1, y1, x2, y2 = [int(round(v)) for v in box]; crop = gray[max(0, y1):y2, max(0, x1):x2]
    c = [(x1 + x2) / 2, (y1 + y2) / 2]
    if crop.size < 400: return c, None
    e = cv2.Canny(cv2.GaussianBlur(crop, (5, 5), 0), 40, 120)
    cnts, _ = cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    pts = np.vstack([c_ for c_ in cnts if len(c_) > 20]) if any(len(c_) > 20 for c_ in cnts) else None
    if pts is None or len(pts) < 30: return c, None
    # keep outer-ring edge points (tyre boundary): those far from the box centre
    p = pts.reshape(-1, 2).astype(np.float32); cc = np.array([crop.shape[1] / 2, crop.shape[0] / 2])
    r = np.linalg.norm((p - cc) / (np.array(crop.shape[::-1]) / 2), axis=1); ring = p[r > 0.75]
    if len(ring) < 20: return c, None
    (ex, ey), (MA, ma), ang = cv2.fitEllipse(ring)
    if not (0.5 * crop.shape[1] < max(MA, ma) < 1.4 * max(crop.shape)): return c, None
    return [float(ex + max(0, x1)), float(ey + max(0, y1))], {'axes': [float(MA), float(ma)], 'angle': float(ang)}


def gate(cls, cf, b, seg, pos, size):
    """Geometric acceptance gates G1-G6 for one candidate box. Returns the list of failed gates (empty = passes)."""
    w, h = size; vm = seg.get('_dil')
    if vm is None: vm = seg['_dil'] = cv2.dilate(seg['mask'].astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    vx1, vy1, vx2, vy2 = seg['subject']['bbox']; vh, vw = vy2 - vy1, vx2 - vx1
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; bw, bh = b[2] - b[0], b[3] - b[1]; why = []
    if cls not in ('Wheel', 'Tire'): why.append(f'G1 class {cls}')
    if cf < AMBIG: why.append(f'G1 confidence {cf:.2f} < {AMBIG}')
    if not vm[min(h - 1, max(0, int(cy))), min(w - 1, max(0, int(cx)))]: why.append('G2 centre not on the subject vehicle')
    if b[3] < vy1 + 0.55 * vh: why.append('G3 bottom edge above the lower 45% of the vehicle')
    if not (0.25 <= bw / max(bh, 1) <= 1.6): why.append(f'G4 aspect {bw / max(bh, 1):.2f} not a foreshortened circle')
    if pos in ('01', '05') and vx1 + 0.32 * vw < cx < vx2 - 0.32 * vw: why.append('G5 centre in the middle of a front/rear view (nose, grille or tail panel)')
    side = OVERHANG_END.get(pos, '')
    if ('L' in side and b[0] <= vx1 + 0.01 * vw) or ('R' in side and b[2] >= vx2 - 0.01 * vw): why.append('G6 box reaches the nose/tail end of the vehicle (overhang)')
    return why


def detect(path, seg, conf=0.05, pos=None):
    img = cv2.imread(path); gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); h, w = gray.shape
    res = model().predict(img, conf=conf, verbose=False, max_det=300)[0]; names = res.names
    cands, rejected = [], []
    for i in range(len(res.boxes)):
        cls = names[int(res.boxes.cls[i])]
        if cls not in ('Wheel', 'Tire'): continue
        b = [float(v) for v in res.boxes.xyxy[i]]; cf = float(res.boxes.conf[i])
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; bw, bh = b[2] - b[0], b[3] - b[1]
        rec = {'cls': cls, 'conf': round(cf, 3), 'box': [round(v, 1) for v in b]}
        why = gate(cls, cf, b, seg, pos, (w, h))
        (rejected if why else cands).append({**rec, 'reasons': why} if why else rec)
    # merge Wheel/Tire boxes of the same physical wheel
    cands.sort(key=lambda d: -d['conf']); groups = []
    for d in cands:
        for g in groups:
            if any(iou(d['box'], e['box']) > 0.3 or (abs((d['box'][0] + d['box'][2]) - (e['box'][0] + e['box'][2])) / 2 < 0.25 * (e['box'][2] - e['box'][0]) and iou(d['box'], e['box']) > 0.1) for e in g):
                g.append(d); break
        else: groups.append([d])
    wheels = []
    for g in groups:
        tire = max([e for e in g if e['cls'] == 'Tire'] or g, key=lambda e: (e['box'][2] - e['box'][0]) * (e['box'][3] - e['box'][1]))
        rim = max([e for e in g if e['cls'] == 'Wheel'] or [None], key=lambda e: e['conf'] if e else 0)
        cf = max(e['conf'] for e in g)
        center, ell = fit_center(gray, tire['box'])
        flags = []
        if cf < ACCEPT: flags.append('low confidence')
        if tire['box'][0] < 3 or tire['box'][2] > w - 3 or tire['box'][3] > h - 3: flags.append('truncated by image border')
        if len(groups) > 4: flags.append('more than four wheel groups in view')
        wheels.append({'tire_box': tire['box'], 'rim_box': rim['box'] if rim else None, 'center': [round(v, 1) for v in center],
                       'ellipse': ell, 'center_method': 'edge ellipse fit' if ell else 'box centre', 'confidence': cf,
                       'members': g, 'accepted': cf >= ACCEPT, 'ambiguous': bool(flags), 'flags': flags})
    wheels.sort(key=lambda d: d['center'][0])
    return {'wheels': wheels, 'rejected': rejected, 'n_raw': int(len(res.boxes)), 'thresholds': {'accept': ACCEPT, 'ambiguous': AMBIG}}
