#!/usr/bin/env python3
"""Cut a Lifeucate master profile sheet (1024x1536, transparent background) into separate full-body views.
usage: split_sheet.py SHEET.png OUT_DIR
Layout shared by all 16 master profiles: hero figure on top, then two rows of four turn views
(Front 0, Front-right 45, Right 90, Back-right 135 / Back 180, Back-left 225, Left 270, Front-left 315), then overhead/underneath.
Figures are found as large opaque blobs (alpha > 200) so label pills, ruler and glow are left out.
Writes view_<angle>.png (RGBA, cropped, 24 px pad), hero.png and views.json (boxes, pixel heights, sha256 of each file)."""
import sys, os, json, hashlib, numpy as np, cv2
NAMES = ['front_000', 'front_right_045', 'right_090', 'back_right_135', 'back_180', 'back_left_225', 'left_270', 'front_left_315']
PAD = 24

def blobs(a):
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 200).astype(np.uint8), 8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if h >= 120 and area >= 4000: out.append((x, y, w, h, area, i))
    return out, lab

def strip_pills(c):
    # Angle label pills ("Front 0", "Right 90") sit just above or below a figure and can touch the hair or feet.
    # A pill shows as a run of 12-40 rows near the top or bottom where most opaque pixels are near-white;
    # cut that run plus its border rows. White tank tops sit far from the ends, so they are never touched.
    a = c[..., 3] > 200; light = (c[..., :3].min(axis=2) > 190) & a
    frac = light.sum(1) / np.maximum(a.sum(1), 1); H = c.shape[0]
    def runs(idx):
        # rows of a pill's text line dip below the threshold, so join runs split by gaps of up to 4 rows
        out = []
        for k, r in enumerate(idx):
            if frac[r] > 0.3:
                if out and k - out[-1][1] <= 4: out[-1][1] = k + 1
                else: out.append([k, k + 1])
        return out
    for idx in (list(range(H)), list(range(H - 1, -1, -1))):
        first = next((k for k, r in enumerate(idx) if a[r].any()), None)
        if first is None: continue
        for s0, s1 in runs(idx):
            if s0 - first <= 8 and 12 <= s1 - s0 <= 45:
                for r in idx[:s1 + 8]: c[r, :, 3] = 0
                break
    # leftover label pieces: small opaque islands that are wider than tall (a cane or prosthesis is tall and stays)
    a = (c[..., 3] > 200).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(a, 8)
    if n > 2:
        big = st[1:, cv2.CC_STAT_AREA].max()
        for i in range(1, n):
            x, y, w, h, area = st[i]
            m = lab == i
            if (h < 45 and w > 1.8 * h) or (area < 0.02 * big and w >= h): c[m, 3] = 0
    solid = cv2.dilate((c[..., 3] > 200).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    c[~solid, 3] = 0  # soft edge pixels that belonged to a removed label
    ys, xs = np.where(c[..., 3] > 0)
    return c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def crop(im, lab, ids, box):
    x, y, w, h = box
    c = im[y:y + h, x:x + w].copy(); keep = np.isin(lab[y:y + h, x:x + w], ids); c[~keep, 3] = 0
    c = strip_pills(c)
    return cv2.copyMakeBorder(c, PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))

def main(src, out):
    os.makedirs(out, exist_ok=True); im = cv2.imread(src, cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim != 3 or im.shape[2] != 4: sys.exit('need an RGBA sheet')
    bl, lab = blobs(im[..., 3]); H = im.shape[0]
    hero = max((b for b in bl if b[1] < H * 0.25), key=lambda b: b[4])
    grid = [b for b in bl if H * 0.36 < b[1] + b[3] / 2 < H * 0.86 and b is not hero]
    # merge pieces of one figure (e.g. a cane or wheelchair separated from the body) by column overlap within a row
    rows = [sorted([b for b in grid if b[1] + b[3] / 2 < H * 0.61], key=lambda b: b[0]), sorted([b for b in grid if b[1] + b[3] / 2 >= H * 0.61], key=lambda b: b[0])]
    figs = []
    for r in rows:
        groups = []
        for b in r:
            if groups and b[0] < groups[-1]['x1'] - 4: g = groups[-1]; g['b'].append(b); g['x1'] = max(g['x1'], b[0] + b[2])
            else: groups.append({'b': [b], 'x1': b[0] + b[2]})
        groups = sorted(groups, key=lambda g: -sum(b[4] for b in g['b']))[:4]
        figs += sorted(groups, key=lambda g: g['b'][0][0])
    if len(figs) != 8: sys.exit(f'expected 8 turn views, found {len(figs)}')
    meta = {'sheet': os.path.basename(src), 'sheet_sha256': hashlib.sha256(open(src, 'rb').read()).hexdigest(), 'views': []}
    def save(name, g):
        x0 = min(b[0] for b in g); y0 = min(b[1] for b in g); x1 = max(b[0] + b[2] for b in g); y1 = max(b[1] + b[3] for b in g)
        c = crop(im, lab, [b[5] for b in g], (x0, y0, x1 - x0, y1 - y0)); p = os.path.join(out, name + '.png'); cv2.imwrite(p, c)
        meta['views'].append({'name': name, 'box': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)], 'height_px': int(c.shape[0] - 2 * PAD), 'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest()})
    save('hero', [hero])
    for nm, g in zip(NAMES, figs): save('view_' + nm, g['b'])
    json.dump(meta, open(os.path.join(out, 'views.json'), 'w'), indent=1)
    print(json.dumps({v['name']: v['height_px'] for v in meta['views']}))

if __name__ == '__main__': main(*sys.argv[1:3])
