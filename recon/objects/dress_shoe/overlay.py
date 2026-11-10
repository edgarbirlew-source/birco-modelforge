"""Check sheet: every photo with its mask outline (green) and the model outline at the solved camera (red)."""
import json, os, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get('FITDIR', 'work/last'); J = 'last.json' if 'last' in D else 'fit.json'
rep = json.load(open(f'{HERE}/{D}/{J}')); tiles = []
for n, d in rep['per_photo'].items():
    ph = cv2.convertScaleAbs(cv2.resize(cv2.imread(f'{HERE}/photos/{n}.jpg'), (750, 1000), interpolation=cv2.INTER_AREA), alpha=1.6)
    for f, c in ((f'{HERE}/work/masks/{n}.png', (0, 255, 0)), (f'{HERE}/{D}/{n}_sil.png', (0, 0, 255))):
        m = (cv2.imread(f, 0) > 0).astype(np.uint8); cs = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]; cv2.drawContours(ph, cs, -1, c, 2)
    ys, xs = np.nonzero(cv2.imread(f'{HERE}/work/masks/{n}.png', 0)); y0, y1 = max(0, ys.min() - 60), min(1000, ys.max() + 60); x0, x1 = max(0, xs.min() - 40), min(750, xs.max() + 40)
    t = cv2.resize(ph[y0:y1, x0:x1], (420, 300)); role = 'HOLDOUT' if 'holdout' in d['role'] else 'fit'
    cv2.rectangle(t, (0, 0), (420, 22), (0, 0, 0), -1); cv2.putText(t, f"{n[:14]} {role} IoU {d.get('iou', 0):.3f}", (4, 16), 0, 0.5, (255, 255, 255), 1)
    tiles.append(t)
cv2.imwrite(f'{HERE}/{D}/_overlay.jpg', np.vstack([np.hstack(tiles[:5]), np.hstack(tiles[5:])]))
