"""reference-to-character step 1: split a turnaround sheet into views, cut out the figure, normalise scale.
usage: prep.py sheet.png outdir  -> outdir/view_<i>.png (RGBA, figure only, colour bled into the background), outdir/views.json"""
import sys, json, numpy as np, cv2
sheet, out = sys.argv[1], sys.argv[2]
import os; os.makedirs(out, exist_ok=True)
im = cv2.imread(sheet, cv2.IMREAD_COLOR); H, W = im.shape[:2]
f = im.astype(np.float32)
# figure mask: distance from white; soft shadows excluded by threshold, then keep large components
d = 255 - f.min(axis=2)
mask = (d > 14).astype(np.uint8)
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, cen = cv2.connectedComponentsWithStats(mask, 8)
keep = np.zeros_like(mask)
for i in range(1, n):
    if st[i, 4] > 4000: keep[lab == i] = 1
# fill holes
cnts, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
filled = np.zeros_like(keep); cv2.drawContours(filled, cnts, -1, 1, -1)
# split into views by column gaps
cols = filled.sum(axis=0) > 0
runs = []; s = None
for x in range(W):
    if cols[x] and s is None: s = x
    if not cols[x] and s is not None:
        if x - s > 60: runs.append([s, x])
        s = None
if s is not None: runs.append([s, W])
# merge runs closer than 25px
m = []
for r in runs:
    if m and r[0] - m[-1][1] < 25: m[-1][1] = r[1]
    else: m.append(r)
print('views', m)
meta = []
for i, (a, b) in enumerate(m):
    sub = filled[:, a:b]; ys = np.where(sub.sum(axis=1) > 0)[0]; y0, y1 = int(ys[0]), int(ys[-1]) + 1
    pad = 24; xa, xb = max(0, a - pad), min(W, b + pad); ya, yb = max(0, y0 - pad), min(H, y1 + pad)
    crop = im[ya:yb, xa:xb].copy(); al = filled[ya:yb, xa:xb].copy()
    # soft alpha edge: 1px erode then feather
    al8 = cv2.GaussianBlur(al.astype(np.float32), (0, 0), 0.8)
    # bleed colour outward (so projection near the outline never picks up white)
    fg = al.astype(bool); er = cv2.erode(al, np.ones((5, 5), np.uint8)).astype(bool)
    bl = crop.copy(); bl[~er] = 0
    wgt = er.astype(np.float32)
    for k in range(40):
        bl_b = cv2.blur(bl.astype(np.float32), (5, 5)); w_b = cv2.blur(wgt, (5, 5))
        new = (w_b > 0.02) & (wgt < 0.5)
        bl2 = bl.astype(np.float32); bl2[new] = bl_b[new] / np.maximum(w_b[new], 1e-4)[:, None]; bl = bl2.astype(np.uint8); wgt = np.maximum(wgt, new.astype(np.float32))
    rgba = np.dstack([bl, (al * 255).astype(np.uint8)])
    cv2.imwrite(f'{out}/view_{i}.png', rgba)
    meta.append({'i': i, 'x0': xa, 'y0': ya, 'figure_x': [a - xa, b - xa], 'figure_y': [y0 - ya, y1 - ya], 'w': xb - xa, 'h': yb - ya, 'height_px': y1 - y0})
json.dump(meta, open(f'{out}/views.json', 'w'), indent=1); print(json.dumps(meta))
