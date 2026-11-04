"""Photo QC sheet: the clay render seen through a photo's solved camera, laid over the real photo.
usage: python photo_overlay.py PHOTO CLAY_CAM.png RECORD.json CAM_ID OUT.jpg [TITLE]
Panels: (1) photo with the marked landmarks (cyan), (2) clay model alone, (3) clay over photo with the model outline
(red) and the photo outline (green, cut-out photos only). Prints silhouette IoU when the photo has an alpha cut-out.
The landmarks are the human-marked pixels stored in the record's fit residuals: what the real truck shows.
"""
import sys, json
import numpy as np, cv2

photo, clay, recp, cid, outp = sys.argv[1:6]; title = sys.argv[6] if len(sys.argv) > 6 else ''
P = cv2.imread(photo, cv2.IMREAD_UNCHANGED); M = cv2.imread(clay, cv2.IMREAD_UNCHANGED)
pmask = None
if P.shape[2] == 4:
    pmask = (P[:, :, 3] > 127).astype(np.uint8); a = P[:, :, 3:4] / 255.0
    P = (P[:, :, :3] * a + 235 * (1 - a)).astype(np.uint8)
if M.shape[:2] != P.shape[:2]: M = cv2.resize(M, (P.shape[1], P.shape[0]))
mm = (M[:, :, 3] > 127).astype(np.uint8); clay3 = M[:, :, :3]
alone = np.where(mm[:, :, None] > 0, clay3, 245).astype(np.uint8)
over = np.where(mm[:, :, None] > 0, (0.55 * clay3 + 0.45 * P), P).astype(np.uint8)
lw = max(2, P.shape[1] // 700)
cs, _ = cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(over, cs, -1, (40, 40, 230), lw)
iou = None
if pmask is not None:
    cp, _ = cv2.findContours(pmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(over, cp, -1, (60, 200, 60), lw)
    iou = float((mm & pmask).sum() / max(1, (mm | pmask).sum()))
rec = json.load(open(recp)); marks = [r for r in rec.get('fit', {}).get('residuals', []) if r['photo'] == cid]
lm = P.copy()
for r in marks:
    u, v = map(int, r['marked_px'])
    for im in (lm, over):
        cv2.circle(im, (u, v), 4 * lw, (230, 210, 0), lw)
sheet = np.concatenate([lm, alone, over], 1)
s = 2400 / sheet.shape[1]; sheet = cv2.resize(sheet, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
bar = np.full((70, sheet.shape[1], 3), 255, np.uint8)
txt = f"{title}  |  photo {cid}  |  cyan = landmarks marked on the real photo ({len(marks)})  red = model outline" + \
      (f"  green = photo outline  silhouette IoU {iou:.3f}" if iou is not None else '')
cv2.putText(bar, txt, (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (20, 20, 20), 1, cv2.LINE_AA)
cv2.imwrite(outp, np.concatenate([bar, sheet], 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(json.dumps({'photo': cid, 'iou': iou, 'marks': len(marks)}))
