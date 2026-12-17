#!/usr/bin/env python3
"""Cut the Mustache Man (chef master profile, 175 cm) turnaround into the charkit sheet masks.
usage: make_sheet.py chef_master_profile.png OUT_DIR
Views: front, threequarter (front-right 45, faces image right), side (left profile, faces image left), back. Each crop is upscaled 3x
and padded 24 px like the Milo masks; views.json carries figure_y = (top row, sole row). Also writes face.png (the big front figure, for the face decal)."""
import sys, os, json, numpy as np, cv2
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); im = cv2.imread(src, -1)
BOX = [('front', (64, 617, 161, 291)), ('threequarter', (318, 617, 147, 292)), ('side', (594, 957, 83, 289)), ('back', (72, 956, 153, 292))]
S, PAD = 3, 24; meta = []
def cut(x, y, w, h):
    c = im[y - 6:y + h + 6, x - 12:x + w + 12].copy(); a = c[..., 3]
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 128).astype(np.uint8)); keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); c[lab != keep, 3] = 0  # labels/other views out
    c = cv2.resize(c, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); m = c[..., 3] > 128; ys, xs = np.where(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; return cv2.copyMakeBorder(c, PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
for i, (nm, (x, y, w, h)) in enumerate(BOX):
    c = cut(x, y, w, h); cv2.imwrite(os.path.join(out, f'view_{i}.png'), c); H, W = c.shape[:2]
    meta.append(dict(i=i, name=nm, x0=x, y0=y, figure_x=[PAD, W - PAD - 1], figure_y=[PAD, H - PAD - 1], w=W, h=H, height_px=H - 2 * PAD - 1))
json.dump(meta, open(os.path.join(out, 'views.json'), 'w'), indent=1)
face = cut(379, 66, 271, 501); cv2.imwrite(os.path.join(out, '..', 'face_front.png'), face)
print(json.dumps(meta))
