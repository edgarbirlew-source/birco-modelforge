#!/usr/bin/env python3
"""Head and face close-up of the measured model sheet: front and side with the face feature dimensions drawn.
usage: overlay_head.py VIEWS_DIR SPEC.json OUT.png"""
import sys, json, numpy as np, cv2
from msheet import load_views
views_dir, spec_p, out_p = sys.argv[1:4]
V = load_views(views_dir); S = json.load(open(spec_p)); HCM = S["scale"]["total_height_cm"]; HU = S["scale"]["head_unit_cm"]
Hd = S["head"]; LH = S["landmark_heights"]
K = 2400          # px per H for the close-up
y_top, y_bot = 1.0, 0.70
Hpx = int((y_top - y_bot) * K) + 160
def render(view, cx_shift=0.0, half_w=0.20):
    v = V[view]; sc = K / v.H
    Wd = int(2 * half_w * K) + 360
    img = np.full((Hpx, Wd, 3), 255, np.uint8)
    ox = Wd // 2
    ground_y = lambda f: int(80 + (y_top - f) * K)
    M = np.float32([[sc, 0, ox - (v.cx + cx_shift * v.H) * sc], [0, sc, 80 - (v.sole - y_top * v.H) * sc]])
    out = cv2.warpAffine(v.rgb, M, (Wd, Hpx), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    m = cv2.warpAffine(v.mask.astype(np.uint8) * 255, M, (Wd, Hpx), flags=cv2.INTER_AREA)
    img[m > 100] = out[m > 100]
    return img, ox, ground_y
def lab(img, txt, x, y, c, s=0.55):
    (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, s, 1)
    cv2.rectangle(img, (x - 2, y - th - 3), (x + tw + 2, y + 3), (255, 255, 255), -1); cv2.putText(img, txt, (x, y), cv2.FONT_HERSHEY_SIMPLEX, s, c, 1, cv2.LINE_AA)
def grid(img, ox, gy, W):
    base = img.copy()
    for k in range(70, 101):
        f = k / 100; y = gy(f); cv2.line(img, (0, y), (img.shape[1], y), (215, 215, 255) if k % 5 else (150, 150, 255), 1)
        if k % 5 == 0: cv2.putText(img, f"{f*HCM:.0f} cm", (4, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 0, 0), 1, cv2.LINE_AA)
    for cmx in range(-20, 21, 5):
        x = ox + int(cmx / HCM * K); cv2.line(img, (x, 0), (x, img.shape[0]), (215, 255, 215) if cmx else (0, 160, 0), 1)
        cv2.putText(img, f"{cmx}", (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 120, 0), 1, cv2.LINE_AA)
    img[:] = cv2.addWeighted(base, 0.55, img, 0.45, 0)
# front
fi, ox, gy = render("front"); grid(fi, ox, gy, 0)
px = lambda xcm: ox + int(xcm / HCM * K); py = lambda ycm: gy(ycm / HCM)
c1, c2, c3 = (0, 120, 255), (200, 0, 120), (0, 0, 220)
ex = Hd["eye_socket_centre"]["p_cm"][0]; ey = Hd["eye_socket_centre"]["p_cm"][1]
for sgn in (-1, 1):
    cv2.circle(fi, (px(sgn * ex), py(ey)), int(Hd["iris_diameter"]["cm"] / 2 / HCM * K), c2, 2)
    cv2.circle(fi, (px(sgn * ex), py(ey)), int(Hd["pupil_diameter"]["cm"] / 2 / HCM * K), c3, 2)
    cv2.line(fi, (px(sgn * ex - Hd["eyeball_radius"]["cm"]), py(Hd["upper_lid_y"]["cm"])), (px(sgn * ex + Hd["eyeball_radius"]["cm"]), py(Hd["upper_lid_y"]["cm"])), c1, 2)
    cv2.line(fi, (px(sgn * ex - Hd["eyeball_radius"]["cm"]), py(Hd["lower_lid_y"]["cm"])), (px(sgn * ex + Hd["eyeball_radius"]["cm"]), py(Hd["lower_lid_y"]["cm"])), c1, 2)
    b = Hd["brow_ridge"]; cv2.line(fi, (px(sgn * b["x_inner_cm"]), py(b["y_cm"])), (px(sgn * b["x_outer_cm"]), py(b["y_cm"])), (0, 0, 0), 2)
m = Hd["mouth"]; cv2.line(fi, (px(m["corner_left_cm"][0]), py(m["corner_left_cm"][1])), (px(m["corner_right_cm"][0]), py(m["corner_right_cm"][1])), c3, 2)
n = Hd["nose"]; cv2.line(fi, (px(-n["width_cm"] / 2), py(n["tip_y_cm"])), (px(n["width_cm"] / 2), py(n["tip_y_cm"])), c2, 2)
e = Hd["ear"]
for sgn in (-1, 1):
    x0, x1 = px(sgn * (S["head"]["face_width"]["cm"] / 2)), px(sgn * (S["head"]["face_width"]["cm"] / 2 + e["width_cm"]))
    cv2.rectangle(fi, (min(x0, x1), py(e["y_top_cm"])), (max(x0, x1), py(e["y_bottom_cm"])), c1, 2)
for name, y in (("chin", LH["chin"]["cm"]), ("hairline", LH["hairline"]["cm"])):
    cv2.line(fi, (px(-12), py(y)), (px(12), py(y)), (0, 140, 0), 1)
def hdim(img, x0, x1, y, txt, c):
    cv2.arrowedLine(img, ((x0 + x1) // 2, y), (x0, y), c, 2, tipLength=0.05); cv2.arrowedLine(img, ((x0 + x1) // 2, y), (x1, y), c, 2, tipLength=0.05); lab(img, txt, (x0 + x1) // 2 - 50, y - 6, c)
hdim(fi, px(-ex), px(ex), py(ey) + 70, f"eye spacing {2*ex:.1f}", c2)
hdim(fi, px(-m["width_cm"] / 2), px(m["width_cm"] / 2), py(LH["chin"]["cm"]) + 14, f"mouth {m['width_cm']:.1f}", c3)
hdim(fi, px(-n["width_cm"] / 2), px(n["width_cm"] / 2), py(n["tip_y_cm"]) + 40, f"nose {n['width_cm']:.1f}", c2)
hdim(fi, px(-Hd["hair_width"]["cm"] / 2), px(Hd["hair_width"]["cm"] / 2), py(LH["hairline"]["cm"] + 6), f"hair {Hd['hair_width']['cm']:.1f}", (200, 0, 0))
hdim(fi, px(-Hd["face_width"]["cm"] / 2), px(Hd["face_width"]["cm"] / 2), py(LH["ear_bottom"]["cm"]) + 20, f"face {Hd['face_width']['cm']:.1f}", (0, 140, 0))
lab(fi, f"iris {Hd['iris_diameter']['cm']:.1f}  pupil {Hd['pupil_diameter']['cm']:.1f}  brow {Hd['brow_ridge']['length_cm']:.1f} x {Hd['brow_ridge']['thickness_cm']:.1f}", 10, Hpx - 20, c2)
lab(fi, f"ear h {e['height_cm']:.1f} w {e['width_cm']:.1f}", 10, Hpx - 44, c1)
lab(fi, "FRONT", 10, 40, (0, 0, 0), 0.9)
# side
si, ox2, gy2 = render("side", half_w=0.22); grid(si, ox2, gy2, 0)
px2 = lambda zcm: ox2 - int(zcm / HCM * K)      # +z forward = image left
py2 = lambda ycm: gy2(ycm / HCM)
plane = Hd["eye_socket_centre"]["p_cm"][2]
cv2.line(si, (px2(plane), py2(LH["hairline"]["cm"] + 4)), (px2(plane), py2(LH["chin"]["cm"] - 3)), (0, 140, 0), 2); lab(si, "face plane", px2(plane) - 30, py2(LH["hairline"]["cm"] + 4) - 6, (0, 140, 0))
cv2.line(si, (px2(plane + n["tip_projection_cm"]), py2(n["tip_y_cm"]) - 18), (px2(plane + n["tip_projection_cm"]), py2(n["tip_y_cm"]) + 18), c2, 2)
lab(si, f"nose projection {n['tip_projection_cm']:.1f}", px2(plane + n["tip_projection_cm"]) - 260, py2(n["tip_y_cm"]) + 44, c2)
cv2.line(si, (px2(plane + m["mouth_z_projection_cm"]), py2(LH["mouth"]["cm"]) - 12), (px2(plane + m["mouth_z_projection_cm"]), py2(LH["mouth"]["cm"]) + 12), c3, 2)
lab(si, f"mouth {m['mouth_z_projection_cm']:+.1f}", px2(plane) - 250, py2(LH["mouth"]["cm"]) + 32, c3)
cv2.line(si, (px2(plane + H_ if False else plane + Hd["chin"]["z_relative_to_face_plane_cm"]), py2(LH["chin"]["cm"]) - 10), (px2(plane + Hd["chin"]["z_relative_to_face_plane_cm"]), py2(LH["chin"]["cm"]) + 10), (0, 140, 0), 2)
lab(si, f"chin {Hd['chin']['z_relative_to_face_plane_cm']:+.1f}", px2(plane) - 210, py2(LH["chin"]["cm"]) + 54, (0, 140, 0))
ezc = e.get("centre_z_cm", -4.4)
cv2.circle(si, (px2(ezc), py2((e["y_top_cm"] + e["y_bottom_cm"]) / 2)), 8, c1, -1)
lab(si, f"ear centre {e['distance_behind_jaw_cm']:.1f} behind chin", px2(ezc) + 10, py2(e["y_bottom_cm"]) + 40, c1)
hdim(si, px2(Hd["cranium_curve_side"]["points"][0]["z_front_cm"]), px2(Hd["cranium_curve_side"]["points"][0]["z_back_cm"]), py2(Hd["hair_depth"]["probe"]["y_cm"]) , f"hair depth {Hd['hair_depth']['cm']:.1f}", (200, 0, 0))
nk = Hd["neck"]; lab(si, f"neck depth {nk['depth_cm']:.1f}  width {nk['width_cm']:.1f}  length {nk['length_cm']:.1f}", 10, Hpx - 20, (0, 0, 0))
lab(si, "SIDE", 10, 40, (0, 0, 0), 0.9)
# back (hair)
bi, ox3, gy3 = render("back"); grid(bi, ox3, gy3, 0); lab(bi, "BACK", 10, 40, (0, 0, 0), 0.9)
for k, x in (("nape", None),):
    ny = S["hair"]["nape"]["y_cm"]; cv2.line(bi, (ox3 - 300, gy3(ny / HCM)), (ox3 + 300, gy3(ny / HCM)), (0, 140, 255), 2); lab(bi, f"nape {ny:.1f} (est)", ox3 + 310, gy3(ny / HCM), (0, 0, 220))
H = max(i.shape[0] for i in (fi, si, bi)); W = fi.shape[1] + si.shape[1] + bi.shape[1]
c = np.full((H + 60, W, 3), 255, np.uint8); x = 0
for i in (fi, si, bi): c[60:60 + i.shape[0], x:x + i.shape[1]] = i; x += i.shape[1]
cv2.putText(c, f"{S['id']} head and face measured sheet   cm on grid, 1 head unit = {HU:.1f} cm   (detail view of head and neck; the full figure is on the model sheet overlay)", (10, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
cv2.imwrite(out_p, c); print("wrote", out_p, c.shape)
