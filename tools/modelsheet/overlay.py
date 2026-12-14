#!/usr/bin/env python3
"""Draw the measured model sheet: views at equal scale on a head-unit grid with rulers, landmark ticks and dimension lines.
usage: overlay.py VIEWS_DIR SPEC.json OUT.png [--px 1000]"""
import sys, json, argparse, numpy as np, cv2
from msheet import load_views
ap = argparse.ArgumentParser(); ap.add_argument("views"); ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--px", type=int, default=1000)
a = ap.parse_args()
V = load_views(a.views); S = json.load(open(a.spec)); HCM = S["scale"]["total_height_cm"]; HU = S["scale"]["head_unit_cm"]
K = a.px                              # pixels per H
order = ["front", "threequarter", "side", "back"]
top_m, bot_m, left_m, right_m, gap = 90, 70, 330, 560, 60
widths = []
for n in order:
    v = V[n]; widths.append(int((v.x1 - v.x0) / v.H * K) + 80)
W = left_m + sum(widths) + gap * (len(order) - 1) + right_m; Hh = top_m + K + bot_m
img = np.full((Hh, W, 3), 255, np.uint8)
ground = top_m + K
def ypx(cm_): return int(round(ground - cm_ / HCM * K))
# head-unit bands on the left ruler and horizontal grid
nhu = HCM / HU
for i in range(int(np.ceil(nhu * 2)) + 1):
    h = i / 2.0; y = ypx(h * HU)
    if y < top_m - 5: break
    major = (i % 2 == 0)
    cv2.line(img, (left_m - 10, y), (W - right_m + 10, y), (200, 200, 200) if major else (232, 232, 232), 1)
    if major: cv2.putText(img, f"{int(h)} hu", (left_m - 80, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
for i in range(int(np.ceil(nhu))):
    y0, y1 = ypx(i * HU), ypx(min((i + 1) * HU, HCM))
    cv2.rectangle(img, (left_m - 14, y1), (left_m - 6, y0), (70, 70, 70) if i % 2 == 0 else (190, 190, 190), -1)
for c in range(0, int(HCM) + 1, 10):
    y = ypx(c); cv2.line(img, (W - right_m + 6, y), (W - right_m + (16 if c % 50 else 26), y), (0, 0, 0), 1)
    if c % 50 == 0: cv2.putText(img, f"{c} cm", (W - right_m + 30, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
# views
x_off = left_m; centres = {}
for n, w in zip(order, widths):
    v = V[n]
    rgba_full = v.rgb; sc = K / v.H
    # place so the sole row maps to ground and cx maps to the view centre
    cxo = x_off + w // 2
    M = np.float32([[sc, 0, cxo - v.cx * sc], [0, sc, ground - v.sole * sc]])
    out = cv2.warpAffine(rgba_full, M, (W, Hh), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))
    m = cv2.warpAffine(v.mask.astype(np.uint8) * 255, M, (W, Hh), flags=cv2.INTER_AREA)
    sel = m > 100
    img[sel] = out[sel]
    cnts, _ = cv2.findContours((m > 128).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(img, cnts, -1, (120, 120, 120), 1)
    cv2.line(img, (cxo, top_m - 20), (cxo, ground + 6), (230, 120, 0) if n in ("front", "back") else (230, 230, 230), 1)
    cv2.putText(img, n.upper(), (cxo - 50, top_m - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
    centres[n] = (cxo, sc, v)
    x_off += w + gap
# landmark ticks: labels in the left gutter, de-collided with leader lines
cxf = centres["front"][0]
col = {"picked": (0, 140, 255), "measured": (0, 150, 0), "estimated": (0, 0, 220)}
LH = S["landmark_heights"]
items = sorted([(ypx(d["cm"]), k, d) for k, d in LH.items() if k != "sole"])
lab = []; last = -999
for y, k, d in items:
    ly = max(y, last + 17); lab.append((y, ly, k, d)); last = ly
shift = max(0, lab[-1][1] - (ground - 4))
for y, ly, k, d in lab:
    ly -= shift if shift else 0
    c = col.get(d["src"], (0, 0, 0))
    cv2.line(img, (left_m - 20, y), (left_m + 8, y), c, 2)
    cv2.line(img, (left_m - 20 - 2, y), (left_m - 60, ly - 4), c, 1)
    cv2.putText(img, f"{k} {d['cm']:.0f}", (left_m - 290, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.5, c, 1, cv2.LINE_AA)
def label(txt, x, y, c, scale=0.5):
    (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
    cv2.rectangle(img, (x - 2, y - th - 3), (x + tw + 2, y + 3), (255, 255, 255), -1)
    cv2.putText(img, txt, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, c, 1, cv2.LINE_AA)
def dim(view, y_cm, txt, c=(200, 0, 120), axis="x", dx=0):
    cxo, sc, v = centres[view]
    f = y_cm / HCM
    if axis == "x":
        e = v.extent(f)
        if not e: return
        p0, p1 = cxo + int(e[0] * K) + dx, cxo + int(e[1] * K) - dx
    else:
        e = v.extent(f)
        if not e: return
        p0, p1 = cxo + int(e[0] * K), cxo + int(e[1] * K)
    y = ypx(y_cm)
    cv2.arrowedLine(img, ((p0 + p1) // 2, y), (p0, y), c, 2, tipLength=0.04); cv2.arrowedLine(img, ((p0 + p1) // 2, y), (p1, y), c, 2, tipLength=0.04)
    label(txt, (p0 + p1) // 2 - 45, y - 6, c)
B, Hd = S["body"], S["head"]
dim("front", Hd["hair_width"]["probe"]["y_cm"], f"hair {Hd['hair_width']['cm']:.1f}")
dim("front", HCM * 0.765, f"face+ears {Hd['face_width_with_ears']['cm']:.1f}")
dim("front", B["shoulder_width_over_sleeves"]["probe"]["y_cm"], f"shoulders {B['shoulder_width_over_sleeves']['cm']:.1f}")
dim("front", B["elbow_span_width"]["probe"]["y_cm"], f"elbows {B['elbow_span_width']['cm']:.1f}")
dim("front", B["waist_width_hoodie_hem"]["probe"]["y_cm"], f"hem {B['waist_width_hoodie_hem']['cm']:.1f}")
dim("front", HCM * 0.31, f"hips {B['hip_width_shorts']['cm']:.1f}")
dim("front", HCM * 0.03, f"feet {B['foot_width']['cm']*2:.0f} (pair)")
dim("side", Hd["hair_depth"]["probe"]["y_cm"], f"hair depth {Hd['hair_depth']['cm']:.1f}", c=(200, 0, 0))
dim("side", B["chest_depth"]["probe"]["y_cm"], f"chest {B['chest_depth']['cm']:.1f}", c=(200, 0, 0))
dim("side", B["waist_depth_hoodie_hem"]["probe"]["y_cm"], f"waist {B['waist_depth_hoodie_hem']['cm']:.1f}", c=(200, 0, 0))
dim("side", HCM * 0.31, f"hip {B['hip_depth_shorts']['cm']:.1f}", c=(200, 0, 0))
dim("side", HCM * 0.012, f"foot {B['foot_length']['cm']:.1f}", c=(200, 0, 0))
dim("back", Hd["hair_width"]["probe"]["y_cm"], f"hair {Hd['hair_width']['cm']:.1f}")
# vertical dims in the right gutter (after the back view)
def vdim(x, y0_cm, y1_cm, txt, c=(150, 0, 150)):
    y0, y1 = ypx(y0_cm), ypx(y1_cm)
    cv2.line(img, (x - 8, y0), (x + 8, y0), c, 1); cv2.line(img, (x - 8, y1), (x + 8, y1), c, 1)
    cv2.arrowedLine(img, (x, (y0 + y1) // 2), (x, y1), c, 2, tipLength=0.05); cv2.arrowedLine(img, (x, (y0 + y1) // 2), (x, y0), c, 2, tipLength=0.05)
    label(txt, x + 8, (y0 + y1) // 2 + 4, c)
xr = W - right_m + 100
vdim(xr + 20, LH["chin"]["cm"], LH["chin"]["cm"] + S["scale"]["head_unit_cm"], f"1 hu = {HU:.1f}")
vdim(xr + 110, 0, HCM, f"total {HCM:.0f} cm")
vdim(xr + 200, LH["hand_tip"]["cm"], LH["shoulder"]["cm"], f"arm {LH['shoulder']['cm'] - LH['hand_tip']['cm']:.1f}")
vdim(xr + 300, 0, LH["crotch"]["cm"], f"inseam {LH['crotch']['cm']:.1f}")
# legend
cv2.putText(img, f"{S['id']} measured model sheet   1 hu = {HU:.1f} cm   total {HCM:.0f} cm ({S['scale']['heads_tall']:.2f} heads)", (30, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
lx = 1300
for i, (k, c) in enumerate((("picked from grid", col["picked"]), ("measured on mask", col["measured"]), ("estimated", col["estimated"]))):
    cv2.rectangle(img, (lx + i * 230, 14), (lx + i * 230 + 16, 30), c, -1); cv2.putText(img, k, (lx + i * 230 + 24, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
cv2.imwrite(a.out, img); print("wrote", a.out, img.shape)
