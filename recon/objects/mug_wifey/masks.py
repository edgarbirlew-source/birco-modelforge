"""Mug silhouette masks + quarter ellipses from the owner's photos (no manual painting).

GrabCut seeded by a loose box around the mug (box is the only human input, coarse by design)
plus a "bright, low-saturation" glaze prior. Quarter: ellipse fit to the silver blob near a
rough seed point. Outputs work/masks/<photo>.png (750x1000) and work/coins.json.
"""
import json, os, cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
S = 0.5  # work at 750x1000
BOX = {  # loose box around mug incl. handle, in 1500x2000 photo coords
    'p1_front_WIFEY': (300, 385, 1095, 1110),
    'p2_left_rim': (285, 530, 900, 1160),
    'p3_handle_rear34': (585, 515, 1265, 1445),
    'p4_handle_side': (260, 390, 985, 1185),
    'p5_blank_side': (340, 770, 915, 1540),
}
COIN = {  # rough seed (x, y) and whether the coin is fully visible
    'p1_front_WIFEY': ((645, 1257), True),
    'p2_left_rim': ((1048, 1237), True),
    'p3_handle_rear34': ((452, 1318), True),
    'p4_handle_side': ((428, 880), False),
    'p5_blank_side': ((930, 1252), False),
}


_SESS = None
def isnet_mask(img, box, pad=0.25):
    """ISNet (dis, general-use, Apache-2.0 via rembg release) on a padded crop around the loose box."""
    global _SESS
    import onnxruntime as ort
    if _SESS is None:
        _SESS = ort.InferenceSession(os.environ.get('ISNET', f'{HERE}/../../../.cache/isnet-general-use.onnx'), providers=['CPUExecutionProvider'])
    h, w = img.shape[:2]
    x0, y0, x1, y1 = [v * S for v in box]
    px, py = (x1 - x0) * pad, (y1 - y0) * pad
    X0, Y0, X1, Y1 = int(max(0, x0 - px)), int(max(0, y0 - py)), int(min(w, x1 + px)), int(min(h, y1 + py))
    crop = img[Y0:Y1, X0:X1]
    inp = cv2.resize(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB), (1024, 1024), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    inp = (inp - 0.5).transpose(2, 0, 1)[None]
    pred = _SESS.run(None, {_SESS.get_inputs()[0].name: inp})[0][0, 0]
    pred = (pred - pred.min()) / (pred.max() - pred.min() + 1e-9)
    pred = cv2.resize(pred, (X1 - X0, Y1 - Y0))
    out = np.zeros((h, w), np.uint8); out[Y0:Y1, X0:X1] = (pred > 0.5)
    n, lab, st, _ = cv2.connectedComponentsWithStats(out)
    if n > 1:
        k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); out = (lab == k).astype(np.uint8)
    return out * 255


def mug_mask_grabcut(img, box):
    h, w = img.shape[:2]
    x0, y0, x1, y1 = [int(v * S) for v in box]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    glaze = (hsv[..., 2] > 150) & (hsv[..., 1] < 70)
    m = np.full((h, w), cv2.GC_BGD, np.uint8)
    m[y0:y1, x0:x1] = cv2.GC_PR_BGD
    inside = np.zeros_like(glaze); inside[y0:y1, x0:x1] = True
    m[glaze & inside] = cv2.GC_PR_FGD
    # sure-foreground: eroded core of the glaze prior
    core = cv2.erode((glaze & inside).astype(np.uint8), np.ones((15, 15), np.uint8))
    m[core > 0] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(img, m, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    out = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(out)
    if n > 1:
        k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); out = (lab == k).astype(np.uint8)
    out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    out = cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return out * 255


def coin_ellipse(img, seed, mug):
    sx, sy = int(seed[0] * S), int(seed[1] * S); r = 60
    roi = img[sy - r:sy + r, sx - r:sx + r]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    silver = ((hsv[..., 2] > 110) & (hsv[..., 1] < 60)).astype(np.uint8)
    silver[mug[sy - r:sy + r, sx - r:sx + r] > 0] = 0
    silver = cv2.morphologyEx(silver, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(silver)
    k = 1 + np.argmin([np.hypot(*(c - r)) if st[i + 1, 4] > 80 else 1e9 for i, c in enumerate(cen[1:])])
    blob = (lab == k).astype(np.uint8)
    cnts, _ = cv2.findContours(blob, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=len)
    (cx, cy), (a, b), ang = cv2.fitEllipse(c)
    return dict(cx=cx + sx - r, cy=cy + sy - r, a=a, b=b, ang=ang, area=float(blob.sum()), contour=(c[:, 0] + [sx - r, sy - r]).tolist())


if __name__ == '__main__':
    os.makedirs(f'{HERE}/work/masks', exist_ok=True)
    coins = {}
    for name, box in BOX.items():
        img = cv2.imread(f'{HERE}/photos/{name}.jpg'); img = cv2.resize(img, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
        m = isnet_mask(img, box); cv2.imwrite(f'{HERE}/work/masks/{name}.png', m)
        seed, full = COIN[name]
        e = coin_ellipse(img, seed, m); e['fully_visible'] = full; coins[name] = e
        vis = img.copy(); cnts, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(vis, cnts, -1, (0, 0, 255), 2)
        cv2.ellipse(vis, ((e['cx'], e['cy']), (e['a'], e['b']), e['ang']), (0, 255, 0), 1)
        cv2.imwrite(f'{HERE}/work/masks/{name}_check.jpg', vis)
        print(name, 'mask px', int((m > 0).sum()), 'coin axes %.1f x %.1f' % (e['a'], e['b']))
    json.dump(coins, open(f'{HERE}/work/coins.json', 'w'))
