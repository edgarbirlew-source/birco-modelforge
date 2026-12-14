#!/usr/bin/env python3
"""ModelForge measured model sheet: extract a character dimension spec from approved-art views.
usage: extract_character.py VIEWS_DIR LANDMARKS.json OUT_SPEC.json --id milo
Every number carries src: measured (silhouette / colour mask at pixel level), picked (landmark read by hand from the gridded sheet),
estimated (not visible in the views; designer assumption) or derived (computed from other entries).
"""
import sys, json, argparse, numpy as np, cv2
from msheet import load_views

ap = argparse.ArgumentParser(); ap.add_argument("views"); ap.add_argument("landmarks"); ap.add_argument("out"); ap.add_argument("--id", default="char")
ap.add_argument("--sheet", default="")
a = ap.parse_args()
V = load_views(a.views); LM = json.load(open(a.landmarks)); Y = LM["y"]; F = LM["face"]
HCM = LM["total_height_cm"]; cm = lambda f: f * HCM
fr, sd, bk, tq = V["front"], V["side"], V["back"], V["threequarter"]

# --- centre lines: front/back from the shorts (symmetric), side from torso mid
def mid_run(v, f):
    r = v.runs(f); return (r[0][0] + r[-1][1]) / 2 * v.H + v.cx
fr.cx = mid_run(fr, 0.30); bk.cx = mid_run(bk, 0.30)
sd.cx = mid_run(sd, 0.43)       # z = 0 on the body centre line; z grows to image-left
def zspan(f):                   # side view: (z_back, z_front) in H units at height f
    e = sd.extent(f); return (-e[1], -e[0])

# --- face detection overrides the picked eye / brow / mouth numbers where it succeeds
from facedetect import detect
DET = detect(fr, Y, F)
F["_detected"] = []
eyes = DET.get("eyes", {})
if len(eyes) == 2:
    F["eye_x"] = (abs(eyes[-1]["cx"]) + abs(eyes[1]["cx"])) / 2; F["eye_y"] = (eyes[-1]["cy"] + eyes[1]["cy"]) / 2; Y["eye_line"] = F["eye_y"]
    F["iris_d"] = (eyes[-1]["iris_d"] + eyes[1]["iris_d"]) / 2; F["pupil_d"] = max(0.006, (eyes[-1]["pupil_d"] + eyes[1]["pupil_d"]) / 2)
    wy = [eyes[k]["white_y"] for k in (-1, 1) if eyes[k]["white_y"]]; wx = [eyes[k]["white_x"] for k in (-1, 1) if eyes[k]["white_x"]]
    if wy: F["lower_lid_y"] = float(np.mean([w[0] for w in wy])); F["upper_lid_y"] = float(np.mean([w[1] for w in wy]))
    if wx: F["eye_w"] = float(np.mean([w[1] - w[0] for w in wx]))
    F["_detected"] += ["eye_x", "eye_y", "iris_d", "pupil_d", "upper_lid_y", "lower_lid_y", "eye_w"]
br = DET.get("brows", {})
if br:
    b0 = br.get(-1) or br.get(1)
    F["brow_x_inner"] = min(abs(b0["x"][0]), abs(b0["x"][1])); F["brow_x_outer"] = max(abs(b0["x"][0]), abs(b0["x"][1])); F["brow_thick"] = b0["thick"]; F["brow_arch"] = b0["arch"]; Y["brow"] = b0["y"]
    F["_detected"] += ["brow"] + (["brow(mirrored from one side)"] if len(br) == 1 else [])
if "mouth" in DET:
    m = DET["mouth"]; F["mouth_x"] = (abs(m["x"][0]) + abs(m["x"][1])) / 2; Y["mouth"] = m["y_mid"]; F["mouth_mid_y"] = m["y_mid"]; F["mouth_corner_y"] = m["y_corner"]
    F["_detected"] += ["mouth"]
FACE_SRC = lambda k: "measured" if k in F["_detected"] else "picked"

# --- skin mask for face profile (side view) and hands
def skin_mask(v):
    hsv = cv2.cvtColor(v.rgb, cv2.COLOR_BGR2HSV)
    h, s, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    return v.mask & (h >= 3) & (h <= 24) & (s >= 55) & (val >= 120)
sk_side = skin_mask(sd); sk_front = skin_mask(fr)
def skin_runs(sk, v, f):
    y = v.row(f); r = sk[y]; out = []; s = None
    for x in range(len(r)):
        if r[x] and s is None: s = x
        if not r[x] and s is not None: out.append((s, x)); s = None
    if s is not None: out.append((s, len(r)))
    return [((p - v.cx) / v.H, (q - v.cx) / v.H) for p, q in out if (q - p) / v.H > 0.004]

# --- head unit: chin to the top of the hair mass (tufts above the mass are ignored)
def hair_mass_top():
    for f in np.arange(1.0, 0.8, -0.0025):
        e = fr.extent(f)
        if e and (e[1] - e[0]) > 0.12: return float(f)
    return 0.97
crown = hair_mass_top(); chin = Y["chin"]
HU = (crown - chin) * HCM            # cm per head unit
S = {"schema": "modelforge.modelsheet/1", "kind": "character", "id": a.id,
     "source": {"sheet": a.sheet, "views": ["front", "threequarter", "side", "back"], "method": "silhouette and colour masks of the approved turnaround, normalised to equal figure height and baseline"},
     "scale": {"total_height_cm": HCM, "head_unit_cm": round(HU, 2), "heads_tall": round(HCM / HU, 3),
               "head_unit_definition": "chin to the top of the hair mass (stray tufts ignored)",
               "total_height_definition": "sole to the highest hair tuft",
               "total_height_src": "design"},
     "tolerance": {"default_pct": 5, "abs_floor_cm": 0.3, "rule": "pass when |mesh - spec| <= max(tol_pct/100 * spec, abs_floor_cm)"}}

def item(cmv, src, view, tol=5, check="mesh", probe=None, note=None, **kw):
    d = {"cm": round(float(cmv), 2), "hu": round(float(cmv) / HU, 3), "tol_pct": tol, "src": src, "view": view, "check": check}
    if probe: d["probe"] = probe
    if note: d["note"] = note
    d.update(kw); return d
def pt(x, y, z, src, view, tol=5, check="sheet", note=None):
    d = {"p_cm": [round(float(x), 2), round(float(y), 2), None if z is None else round(float(z), 2)], "p_hu": [round(float(x) / HU, 3), round(float(y) / HU, 3), None if z is None else round(float(z) / HU, 3)],
         "tol_pct": tol, "src": src, "view": view, "check": check}
    if note: d["note"] = note
    return d
def span(axis, y, sel="all", op="span", **kw): return dict({"op": op, "axis": axis, "y_cm": round(cm(y), 2), "sel": sel}, **kw)

# ---------- landmark heights ----------
S["landmark_heights"] = {k: item(cm(v), "picked", "front/side", tol=2, check="mesh", probe={"op": "feature_y", "name": k})
                         for k, v in Y.items()}
S["landmark_heights"]["sole"] = item(0, "measured", "all", check="mesh", probe={"op": "min", "axis": "y", "sel": "all"})
S["landmark_heights"]["hair_top"] = item(cm(1.0), "measured", "front", tol=2, probe={"op": "max", "axis": "y", "sel": "all"})
S["landmark_heights"]["hair_crown"] = item(cm(crown), "measured", "front", tol=2, check="none")
# validator: feature_y entries are checked against the rig/feature map the build writes (see validate.py), so mark non-geometric ones
for k in ("chin", "mouth", "nose_base", "nose_tip", "eye_line", "brow", "hairline", "ear_top", "ear_bottom", "pocket_top", "pocket_bottom", "hoodie_hem_top", "cargo_top", "cargo_bottom", "sock_top", "sock_stripe", "sole_top", "toe_box_top", "shorts_hem", "hoodie_hem", "armpit", "crotch"):
    S["landmark_heights"][k]["check"] = "sheet"; S["landmark_heights"][k].pop("probe", None)
for k in ("shoulder_joint", "neck_base", "elbow", "wrist", "knee", "ankle", "hip_joint"):
    S["landmark_heights"][k]["check"] = "rig"      # joint heights checked against the skeleton in the GLB
for k in ("eye_line", "brow", "mouth"):
    if k == "eye_line" and "eye_x" in F["_detected"] or k == "brow" and "brow" in F["_detected"] or k == "mouth" and "mouth" in F["_detected"]: S["landmark_heights"][k]["src"] = "measured"

# ---------- head ----------
H = {}
hw = lambda f: (fr.extent(f)[1] - fr.extent(f)[0])
fs = np.arange(chin, 1.0, 0.002)
H["hair_width"] = item(cm(max(hw(f) for f in np.arange(0.78, 0.95, 0.004))), "measured", "front", probe={"op": "span", "axis": "x", "y_cm": round(cm(0.86), 2), "sel": "head"}, note="max silhouette width of the hair mass; probe at the widest hair row")
wmax_f = max(np.arange(0.78, 0.95, 0.004), key=hw); H["hair_width"]["probe"]["y_cm"] = round(cm(wmax_f), 2)
H["hair_depth"] = item(cm(max(zspan(f)[1] - zspan(f)[0] for f in np.arange(0.80, 0.95, 0.004))), "measured", "side", probe={"op": "span", "axis": "z", "y_cm": round(cm(0.88), 2), "sel": "head"})
dmax_f = max(np.arange(0.80, 0.95, 0.004), key=lambda f: zspan(f)[1] - zspan(f)[0]); H["hair_depth"]["probe"]["y_cm"] = round(cm(dmax_f), 2)
H["head_height_with_hair"] = item(cm(crown - chin), "derived", "front/side", check="none", note="equals 1 head unit")
# face (skin) width at the cheeks, between the ears
sr = skin_runs(sk_front, fr, 0.765)
fw = max((q - p) for p, q in sr) if sr else 0.17
H["face_width_with_ears"] = item(cm(fw), "measured", "front", check="sheet", note="skin run at cheek height, includes the ears")
ear_in, ear_out = F["ear_x_inner"], F["ear_x_outer"]
H["face_width"] = item(cm(2 * ear_in), "picked", "front", check="sheet", note="between the ear roots, skin only")
H["skull_width"] = item(cm(2 * ear_in), "estimated", "front", check="none", note="skull under the hair, taken as the ear root spacing")
H["skull_depth"] = item(cm(2 * ear_in * 1.1), "estimated", "side", check="none", note="1.1 x skull width")
H["skull_height"] = item(cm(1.9 * (Y["eye_line"] - chin)), "estimated", "side", check="none", note="chin to skull crown: 1.9 x (eye line - chin), eyes sit a little below the middle of a child skull")
# cranium and jaw curves from the side view (hair silhouette and face skin profile)
cran = []
for f in np.arange(0.80, crown + 0.001, 0.025):
    zb, zf = zspan(f); cran.append({"y_cm": round(cm(f), 2), "z_front_cm": round(cm(zf), 2), "z_back_cm": round(cm(zb), 2)})
H["cranium_curve_side"] = {"points": cran, "src": "measured", "view": "side", "tol_pct": 5, "check": "mesh", "probe": {"op": "profile", "axis": "z", "sel": "head"}, "note": "hair silhouette depth at head heights"}
jaw = []
for f in np.arange(chin + 0.004, Y["ear_bottom"] + 0.001, 0.008):
    r = skin_runs(sk_front, fr, f)
    if r:
        c0 = [x for x in r if x[0] < 0 < x[1]]
        if c0: jaw.append({"y_cm": round(cm(f), 2), "half_width_cm": round(cm((c0[0][1] - c0[0][0]) / 2), 2)})
H["jaw_curve_front"] = {"points": jaw, "src": "measured", "view": "front", "tol_pct": 5, "check": "sheet", "note": "face skin half width from chin to ear bottom"}
# face profile from the side skin mask: nose, lips, chin
def face_front_z(f):
    r = skin_runs(sk_side, sd, f)
    return -r[0][0] if r else None
nose_z = max(face_front_z(f) or -9 for f in np.arange(Y["nose_base"] - 0.01, Y["nose_tip"] + 0.012, 0.002))
plane_z = np.median([face_front_z(f) for f in np.arange(Y["eye_line"] - 0.02, Y["eye_line"] + 0.02, 0.004) if face_front_z(f) is not None])
chin_z = face_front_z(chin + 0.008)
mouth_z = face_front_z(Y["mouth"])
jaw_run = skin_runs(sk_side, sd, chin + 0.022); jaw_len = (jaw_run[0][1] - jaw_run[0][0]) if jaw_run else 0.12
ear_cols = skin_runs(sk_side, sd, (Y["ear_top"] + Y["ear_bottom"]) / 2)
H["eye_socket_centre"] = pt(cm(F["eye_x"]), cm(F["eye_y"]), cm(plane_z), FACE_SRC("eye_x"), "front", note="x is the offset of each eye from the centre line (both eyes, mirrored); z is the face plane at eye height")
H["eye_socket_depth"] = item(0.5, "estimated", "side", check="none", note="how far the eyeball sits behind the brow and cheek plane; painted look, the mesh keeps the face plane")
H["eyeball_radius"] = item(cm(F["eye_w"] / 2), FACE_SRC("eye_w"), "front", check="sheet", note="half of the visible eye opening (white to white)")
H["iris_diameter"] = item(cm(F["iris_d"]), FACE_SRC("iris_d"), "front", check="sheet")
H["pupil_diameter"] = item(cm(F["pupil_d"]), FACE_SRC("pupil_d"), "front", check="sheet")
H["upper_lid_y"] = item(cm(F["upper_lid_y"]), FACE_SRC("upper_lid_y"), "front", check="sheet")
H["lower_lid_y"] = item(cm(F["lower_lid_y"]), FACE_SRC("lower_lid_y"), "front", check="sheet")
H["lash_line_y"] = item(cm(F["upper_lid_y"] + 0.003), "picked", "front", check="sheet", note="dark upper lash line sits just above the upper lid")
H["brow_ridge"] = {"y_cm": round(cm(Y["brow"]), 2), "x_inner_cm": round(cm(F["brow_x_inner"]), 2), "x_outer_cm": round(cm(F["brow_x_outer"]), 2),
                   "length_cm": round(cm(F["brow_x_outer"] - F["brow_x_inner"]), 2), "thickness_cm": round(cm(F["brow_thick"]), 2), "arch_cm": round(cm(F["brow_arch"]), 2),
                   "src": FACE_SRC("brow"), "view": "front", "tol_pct": 15, "check": "sheet"}
H["nose"] = {"bridge_top_y_cm": round(cm(Y["eye_line"] - 0.004), 2), "tip_y_cm": round(cm(Y["nose_tip"]), 2), "base_y_cm": round(cm(Y["nose_base"]), 2),
             "tip_projection_cm": round(cm(nose_z - plane_z), 2), "width_cm": round(cm(F["nose_w"]), 2), "nostril_width_cm": round(cm(F["nostril_w"]), 2),
             "src": "measured", "view": "side", "tol_pct": 10, "check": "mesh", "probe": {"op": "max", "axis": "z", "y_cm": round(cm(Y["nose_tip"]), 2), "sel": "head", "relative_to": {"op": "median_z", "y_cm": round(cm(Y["eye_line"]), 2)}},
             "note": "projection is the nose tip z minus the face plane z at the eye line; widths picked from the front view"}
H["mouth"] = {"width_cm": round(cm(2 * F["mouth_x"]), 2), "y_cm": round(cm(Y["mouth"]), 2), "corner_left_cm": [round(cm(-F["mouth_x"]), 2), round(cm(F["mouth_corner_y"]), 2)],
              "corner_right_cm": [round(cm(F["mouth_x"]), 2), round(cm(F["mouth_corner_y"]), 2)], "lip_fullness_cm": 0.9, "lip_fullness_src": "estimated",
              "mouth_z_projection_cm": round(cm(mouth_z - plane_z), 2), "src": FACE_SRC("mouth"), "view": "front", "tol_pct": 10, "check": "sheet"}
H["cheek_volume"] = item(cm(fw - 2 * F["mouth_x"] * 1.4), "estimated", "front", check="none", note="cheek width beyond the mouth corners; painted shading carries most of it")
H["chin"] = {"y_cm": round(cm(chin), 2), "z_relative_to_face_plane_cm": round(cm(chin_z - plane_z), 2), "src": "measured", "view": "side", "tol_pct": 15, "check": "sheet", "note": "negative means the chin recedes behind the forehead plane"}
H["jaw_depth"] = item(cm(jaw_len), "measured", "side", tol=10, check="sheet", note="skin depth front to back at the lower jaw, 2 percent of height above the chin")
H["ear"] = {"y_top_cm": round(cm(Y["ear_top"]), 2), "y_bottom_cm": round(cm(Y["ear_bottom"]), 2), "height_cm": round(cm(Y["ear_top"] - Y["ear_bottom"]), 2),
            "width_cm": round(cm(ear_out - ear_in), 2), "thickness_cm": 0.5, "thickness_src": "estimated", "distance_behind_jaw_cm": round(cm(chin_z - (-earz[0]) if False else 0.0), 2),
            "angle_off_head_deg": 18, "angle_src": "estimated", "src": "picked", "view": "front/side", "tol_pct": 10, "check": "sheet"}
# ear distance behind the jaw: horizontal distance from chin tip z to the ear centre z (side view)
ear_cz = None
er = skin_runs(sk_side, sd, Y["ear_top"] - 0.010)
if len(er) >= 2:
    ear_cz = -((er[-1][0] + er[-1][1]) / 2)
    H["ear"]["distance_behind_jaw_cm"] = round(cm(chin_z - ear_cz), 2); H["ear"]["width_side_cm"] = round(cm(er[-1][1] - er[-1][0]), 2); H["ear"]["centre_z_cm"] = round(cm(ear_cz), 2)
H["ear"]["distance_definition"] = "horizdontal distance from the chin tip to the ear centre in the side view".replace("horizdontal", "horizontal")
nk = fr.extent(Y["neck_base"] + 0.012)
nkr = skin_runs(sk_front, fr, chin - 0.012); nkw = max(((q - p) for p, q in nkr if p < 0 < q), default=0.06)
nkz = skin_runs(sk_side, sd, chin - 0.012)
H["neck"] = {"width_cm": round(cm(nkw), 2), "depth_cm": round(cm(max((q - p) for p, q in nkz) if nkz else 0.05), 2), "length_cm": round(cm(chin - Y["neck_base"]), 2),
             "src": "measured", "view": "front/side", "tol_pct": 10, "check": "mesh",
             "probe": {"op": "span", "axis": "x", "y_cm": round(cm(chin - 0.014), 2), "sel": "neck"}}
S["head"] = H

# ---------- hair ----------
HR = {}
hl = []
for x in (-0.08, -0.05, -0.025, 0.0, 0.025, 0.05, 0.08):
    # hairline: first skin pixel scanning down the front view column
    col = int(round(fr.cx + x * fr.H)); y = None
    for yy in range(fr.row(0.95), fr.row(0.74)):
        if sk_front[yy:yy + 14, col].all(): y = yy; break
    if y is not None: hl.append({"x_cm": round(cm(x), 2), "y_cm": round(cm(fr.frac_of_row(y)), 2)})
HR["hairline_front"] = {"points": hl, "src": "measured", "view": "front", "tol_pct": 5, "check": "sheet", "note": "first skin row from the top, per column; curve of the forehead edge under the fringe"}
HR["parting"] = {"type": "none (swept curls, fringe falls to the viewer's right)", "src": "estimated", "check": "none"}
face_front_hair = max(zspan(f)[1] for f in np.arange(0.88, 0.95, 0.01)) 
skull_top_f = chin + 1.9 * (Y["eye_line"] - chin); skull_half_w = ear_in; skull_back_z = plane_z - 1.1 * 2 * ear_in
HR["volume_offsets_cm"] = {"front": round(cm(max(zspan(f)[1] for f in np.arange(0.86, 0.95, 0.01)) - plane_z), 2),
                           "top": round(cm(crown - skull_top_f), 2), "sides": round(cm((fr.extent(0.86)[1] - fr.extent(0.86)[0]) / 2 - skull_half_w), 2),
                           "back": round(cm(skull_back_z - zspan(0.86)[0]), 2),
                           "src": "estimated", "tol_pct": 20, "check": "none",
                           "note": "offsets of the hair shell from the skull; skull modelled as width = ear root spacing, depth = 1.1 x width, top = chin + 1.9 x (eye line - chin); so these are estimates"}
HR["curl_size_cm"] = item(3.0, "estimated", "front/side", tol=30, check="none", note="typical curl lock diameter read from the painted hair")
HR["curl_count_visible"] = {"front": 14, "side": 18, "back": 26, "src": "estimated", "check": "none"}
HR["lock_directions"] = {"front": "swept up and over to the viewer's right", "sides": "curling outward and down over the ears", "back": "clockwise curls radiating from the crown", "src": "estimated", "check": "none"}
HR["sideburn"] = {"length_cm": round(cm(0.03), 2), "width_cm": 1.2, "src": "estimated", "check": "none"}
HR["nape"] = {"y_cm": round(cm(Y["ear_bottom"] + 0.012), 2), "src": "estimated", "check": "none", "note": "lowest hair at the back"}
S["hair"] = HR

# ---------- body ----------
B = {}
def torso_row(f): return fr.runs(f)
def center_run(v, f):
    for p, q in v.runs(f):
        if p < 0 < q: return p, q
    return None
sh_ext = fr.extent(Y["shoulder"] - 0.01)
B["shoulder_width_over_sleeves"] = item(cm(sh_ext[1] - sh_ext[0]), "measured", "front", probe=span("x", Y["shoulder"] - 0.01, "all"))
fe = fr.extent(Y["elbow"]); B["elbow_span_width"] = item(cm(fe[1] - fe[0]), "measured", "front", probe=span("x", Y["elbow"], "all"), note="outside of the rolled sleeves")
e_hi = fr.extent(Y["neck_base"] + 0.005); e_lo = fr.extent(Y["shoulder"] - 0.01)
B["shoulder_slope_deg"] = item(float(np.degrees(np.arctan2(cm(0.045), cm((e_lo[1] - e_lo[0]) / 2 - (e_hi[1] - e_hi[0]) / 2)))), "measured", "front", tol=20, check="none", note="angle of the shoulder line (collar to shoulder cap) below the horizontal, from silhouette rows at the neck base and below the shoulder"); B["shoulder_slope_deg"]["unit"] = "deg"; B["shoulder_slope_deg"].pop("cm"); B["shoulder_slope_deg"].pop("hu"); B["shoulder_slope_deg"]["deg"] = round(float(np.degrees(np.arctan2(cm(0.045), cm((e_lo[1] - e_lo[0]) / 2 - (e_hi[1] - e_hi[0]) / 2)))), 1)
# torso depth profile from the side view (hoodie silhouette, arm excluded where the arm overhangs)
prof = []
for f in np.arange(Y["crotch"], Y["neck_base"] + 0.001, 0.02):
    zb, zf = zspan(f); prof.append({"y_cm": round(cm(f), 2), "z_front_cm": round(cm(zf), 2), "z_back_cm": round(cm(zb), 2), "depth_cm": round(cm(zf - zb), 2)})
B["torso_depth_profile_side"] = {"points": prof, "src": "measured", "view": "side", "tol_pct": 5, "check": "mesh", "probe": {"op": "profile", "axis": "z", "sel": "torso_arms"}, "note": "chest, waist and hip depth profile; includes the hoodie volume"}
hem = center_run(fr, Y["hoodie_hem"] + 0.01); B["waist_width_hoodie_hem"] = item(cm(hem[1] - hem[0]), "measured", "front", probe=span("x", Y["hoodie_hem"] + 0.01, "torso"))
hz = zspan(Y["hoodie_hem"] + 0.01); B["waist_depth_hoodie_hem"] = item(cm(hz[1] - hz[0]), "measured", "side", probe=span("z", Y["hoodie_hem"] + 0.01, "torso"))
ch = zspan(Y["armpit"]); B["chest_depth"] = item(cm(ch[1] - ch[0]), "measured", "side", probe=span("z", Y["armpit"], "torso_arms"), note="includes the sleeves and the hood fabric at the back")
cr_runs = [r for r in fr.runs(0.31) if abs((r[0] + r[1]) / 2) < 0.125]; cr = (cr_runs[0][0], cr_runs[-1][1])
B["hip_width_shorts"] = item(cm(cr[1] - cr[0]), "measured", "front", probe=span("x", 0.31, "torso_legs"), note="shorts at the hip")
hz2 = zspan(0.31); B["hip_depth_shorts"] = item(cm(hz2[1] - hz2[0]), "measured", "side", probe=span("z", 0.31, "torso_legs"))
B["chest_width_estimated"] = item(cm(0.205), "estimated", "front", check="none", tol=10, note="torso between the armpit creases; sleeves hide the true torso edge")
# arms
def hand_extent():
    ys = [y for y in range(fr.row(Y["wrist"]), fr.row(0.25)) if (sk_front[y, :int(fr.cx - 0.12 * fr.H)]).any()]
    return fr.frac_of_row(max(ys)) if ys else 0.30
hand_tip = hand_extent()
S["landmark_heights"]["hand_tip"] = item(cm(hand_tip), "measured", "front", tol=3, check="rig")
arm_len = np.hypot(cm(Y["shoulder_joint"] - Y["wrist"]), cm(0.025))
B["arm_length_shoulder_to_wrist"] = item(arm_len, "derived", "front", tol=5, check="rig", note="shoulder joint to wrist joint, straight line along the arm")
B["upper_arm_length"] = item(cm(Y["shoulder_joint"] - Y["elbow"]), "derived", "front", check="rig")
B["forearm_length"] = item(cm(Y["elbow"] - Y["wrist"]), "derived", "front", check="rig")
hand_len = hand_tip and (Y["wrist"] - hand_tip)
B["hand"] = {"length_cm": round(cm(hand_len), 2), "width_cm": 5.5, "thickness_cm": 2.6, "src": "measured", "view": "front", "tol_pct": 10, "check": "mesh", "width_thickness_src": "estimated",
             "finger_lengths_cm": {"thumb": 3.0, "index": 3.5, "middle": 3.9, "ring": 3.5, "pinky": 2.8}, "finger_thickness_cm": 1.1, "finger_src": "estimated",
             "probe": {"op": "height_range", "axis": "y", "sel": "hand"}}
lw = fr.runs(Y["wrist"] - 0.01)
wr = [(q - p) for p, q in lw if q < -0.05 or p > 0.05]
B["wrist_width"] = item(cm(min(wr)) if wr else 3.0, "measured", "front", tol=10, probe={"op": "span", "axis": "x", "y_cm": round(cm(Y["wrist"] - 0.01), 2), "sel": "hand_l_only"}, check="sheet")
# legs
lg = fr.runs(0.20)
leg_w = [(q - p) for p, q in lg if (p > 0 or q < 0)]
B["thigh_length_hip_to_knee"] = item(cm(Y["hip_joint"] - Y["knee"]), "derived", "front", check="rig", note="hip joint to knee joint")
B["shin_length_knee_to_ankle"] = item(cm(Y["knee"] - Y["ankle"]), "derived", "front", check="rig")
sh_leg = fr.runs(0.265); B["thigh_width_in_shorts"] = item(cm(np.mean([(q - p) for p, q in sh_leg])), "measured", "front", probe=span("x", 0.265, "leg_l_only"), note="one leg inside the shorts")
B["knee_width"] = item(cm(np.mean([(q - p) for p, q in fr.runs(Y["knee"])])), "measured", "front", probe=span("x", Y["knee"], "leg_l_only"))
B["calf_width"] = item(cm(np.mean([(q - p) for p, q in fr.runs(0.15)])), "measured", "front", probe=span("x", 0.15, "leg_l_only"))
B["ankle_width"] = item(cm(np.mean([(q - p) for p, q in fr.runs(0.108)])), "measured", "front", probe=span("x", 0.108, "leg_l_only"))
zk = zspan(Y["knee"]); B["knee_depth"] = item(cm(zk[1] - zk[0]), "measured", "side", probe=span("z", Y["knee"], "leg_both"))
zc = zspan(0.15); B["calf_depth"] = item(cm(zc[1] - zc[0]), "measured", "side", probe=span("z", 0.15, "leg_both"))
fl = zspan(0.012); foot_len = fl[1] - fl[0]
B["foot_length"] = item(cm(foot_len), "measured", "side", probe=span("z", 0.012, "foot_both"), note="shoe length, the foot inside is not visible")
fw_f = [(q - p) for p, q in fr.runs(0.03)]
B["foot_width"] = item(cm(np.mean(fw_f)), "measured", "front", probe=span("x", 0.03, "foot_l_only"), note="shoe width at the ball of the foot, includes toe-out splay seen in the front view")
B["toe_box"] = {"height_cm": round(cm(Y["toe_box_top"]), 2), "width_cm": round(cm(np.mean(fw_f) * 0.95), 2), "src": "measured", "view": "side", "tol_pct": 10, "check": "sheet"}
S["body"] = B

# ---------- clothing ----------
C = {}
C["hoodie"] = {"body_thickness_offset_cm": 0.9, "sleeve_thickness_offset_cm": 0.7, "offset_src": "estimated (fabric over skin)", "hem_band_height_cm": round(cm(Y["hoodie_hem_top"] - Y["hoodie_hem"]), 2),
               "hem_y_cm": round(cm(Y["hoodie_hem"]), 2), "sleeve_cuff_roll_height_cm": round(cm(0.04), 2), "sleeve_cuff_roll_y_cm": round(cm(Y["elbow"]), 2),
               "pocket": {"width_cm": round(cm(0.14), 2), "height_cm": round(cm(Y["pocket_top"] - Y["pocket_bottom"]), 2), "top_y_cm": round(cm(Y["pocket_top"]), 2), "src": "picked"},
               "hood": {"width_cm": round(cm(0.19), 2), "overhang_behind_torso_cm": round(cm(zspan(0.45)[0] - zspan(0.66)[0]), 2), "top_y_cm": round(cm(0.70), 2), "hang_bottom_y_cm": round(cm(0.575), 2), "src": "measured/picked", "note": "hood rests down on the back and shoulders"},
               "drawstring": {"length_cm": round(cm(0.075), 2), "spacing_cm": round(cm(0.095), 2), "top_y_cm": round(cm(0.64), 2), "src": "picked"},
               "src": "picked", "tol_pct": 10, "check": "sheet"}
C["shorts"] = {"length_cm": round(cm(Y["hoodie_hem"] - Y["shorts_hem"]), 2), "hem_y_cm": round(cm(Y["shorts_hem"]), 2), "cuff_roll_height_cm": round(cm(0.025), 2),
               "leg_opening_width_cm": round(cm(np.mean([(q - p) for p, q in fr.runs(0.26)])), 2), "cargo_pocket": {"width_cm": round(cm(0.05), 2), "height_cm": round(cm(Y["cargo_top"] - Y["cargo_bottom"]), 2), "top_y_cm": round(cm(Y["cargo_top"]), 2)},
               "src": "measured/picked", "tol_pct": 10, "check": "sheet"}
C["socks"] = {"top_y_cm": round(cm(Y["sock_top"]), 2), "height_cm": round(cm(Y["sock_top"] - 0.03), 2), "stripe_y_cm": round(cm(Y["sock_stripe"]), 2), "src": "picked", "tol_pct": 10, "check": "sheet"}
C["shoes"] = {"length_cm": B["foot_length"]["cm"], "width_cm": B["foot_width"]["cm"], "sole_thickness_cm": round(cm(Y["sole_top"]), 2), "sole_src": "picked",
              "collar_height_cm": round(cm(Y["shoe_collar"]), 2), "toe_cap_height_cm": round(cm(Y["toe_box_top"]), 2), "no_logo": True, "src": "measured/picked", "tol_pct": 10, "check": "sheet"}
S["clothing"] = C
json.dump(S, open(a.out, "w"), indent=1)
print("wrote", a.out, "head unit cm", round(HU, 2), "heads", round(HCM / HU, 2), "crown", round(crown, 3))
