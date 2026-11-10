"""Comparison sheets: photo | render at the solved camera | outline overlay (green = photo mask, red = model)."""
import json, os, cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
rep = json.load(open(f'{HERE}/work/fit/fit.json'))
OUT = f'{HERE}/out'


def label(img, txt, y=28, s=0.7):
    (w, h), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, s, 1)
    cv2.rectangle(img, (6, y - h - 8), (18 + w, y + 6), (0, 0, 0), -1)
    cv2.putText(img, txt, (12, y), cv2.FONT_HERSHEY_SIMPLEX, s, (255, 255, 255), 1, cv2.LINE_AA)


rows = []
for n, s in rep['per_photo'].items():
    ph = cv2.convertScaleAbs(cv2.resize(cv2.imread(f'{HERE}/photos/{n}.jpg'), (1000, 750), interpolation=cv2.INTER_AREA), alpha=1.6, beta=8)  # brightened for viewing only
    rd = cv2.imread(f'{OUT}/renders/{n}_render.png', cv2.IMREAD_UNCHANGED)
    if rd.shape[2] == 4:
        a = rd[..., 3:4] / 255.0; rd = (rd[..., :3] * a + 200 * (1 - a)).astype(np.uint8)
    ov = (ph * 0.55).astype(np.uint8)
    mk = cv2.imread(f'{HERE}/work/masks/{n}.png', 0); sil = cv2.imread(f'{HERE}/work/fit/{n}_sil.png', 0)
    for m, col in ((mk, (0, 255, 0)), (sil, (0, 0, 255))):
        cs, _ = cv2.findContours((m > 0).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(ov, cs, -1, col, 2)
    # crop around the mug
    ys, xs = np.nonzero(mk); pad = 70
    y0, y1 = max(0, ys.min() - pad), min(750, ys.max() + pad); x0, x1 = max(0, xs.min() - pad), min(1000, xs.max() + pad)
    tiles = [im[y0:y1, x0:x1].copy() for im in (ph, rd, ov)]
    hh = 420; tiles = [cv2.resize(t, (int(t.shape[1] * hh / t.shape[0]), hh)) for t in tiles]
    role = 'HOLDOUT' if 'holdout' in s['role'] else 'fit'
    label(tiles[0], f'{n} (photo, {role})', s=0.5)
    label(tiles[1], 'model, solved camera + spin', s=0.5)
    label(tiles[2], f'body IoU {s["iou_below_rim"]:.3f}  outline {s["outline_err_px_1000w"]:.1f} px', s=0.5)
    row = np.hstack([np.pad(t, ((0, 0), (0, 6), (0, 0)), constant_values=255) for t in tiles])
    rows.append(row)
wmax = max(r.shape[1] for r in rows)
sheet = np.vstack([np.pad(r, ((0, 6), (0, wmax - r.shape[1]), (0, 0)), constant_values=255) for r in rows])
cv2.imwrite(f'{OUT}/compare_photos.jpg', sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
v = [cv2.imread(f'{OUT}/renders/view_{k}.png', cv2.IMREAD_UNCHANGED) for k in ('front', 'right', 'back', 'left', 'top', 'persp')]
v = [((x[..., :3] * (x[..., 3:4] / 255.0) + 235 * (1 - x[..., 3:4] / 255.0)).astype(np.uint8) if x.shape[2] == 4 else x) for x in v]
for x, k in zip(v, ('front', 'right (handle)', 'back', 'left', 'top', 'perspective')): label(x, k)
cv2.imwrite(f'{OUT}/six_views.jpg', np.vstack([np.hstack(v[:3]), np.hstack(v[3:])]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print('sheets written')
