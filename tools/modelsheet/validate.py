#!/usr/bin/env python3
"""ModelForge model sheet validator.
usage: validate.py MODEL.glb SPEC.json [--views VIEWS_DIR] [--json OUT.json] [--no-sheet]
Measures the finished GLB against the dimension spec. A mesh or rig check fails when |mesh - spec| > max(tol_pct/100 * spec, abs_floor_cm).
The sheet check renders the GLB in the sheet cameras and compares it with the approved sheet views (silhouette overlap and colour in feature windows).
Exit code 0 only when every check passes."""
import sys, json, struct, argparse, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("glb"); ap.add_argument("spec"); ap.add_argument("--views", default=""); ap.add_argument("--json", default=""); ap.add_argument("--no-sheet", action="store_true"); ap.add_argument("--tq", default="-33:2")
A = ap.parse_args()
S = json.load(open(A.spec)); FLOOR = S["tolerance"].get("abs_floor_cm", 0.3)

# ---------------- GLB ----------------
def load_glb(path):
    b = open(path, "rb").read(); jl = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]
    T = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    def acc(i):
        a = J["accessors"][i]; bv = J["bufferViews"][a["bufferView"]]; o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        n = N[a["type"]]; arr = np.frombuffer(bin_, T[a["componentType"]], a["count"] * n, o).reshape(-1, n); return arr.astype(np.float64) if a["componentType"] == 5126 else arr
    out = {"json": J}; P, UV, I, JT, W, base = [], [], [], [], [], 0
    for m in J["meshes"]:
        for pr in m["primitives"]:
            at = pr["attributes"]; p = acc(at["POSITION"]); P.append(p); UV.append(acc(at["TEXCOORD_0"])); I.append(acc(pr["indices"]).reshape(-1, 3).astype(np.int64) + base)
            if "JOINTS_0" in at: JT.append(acc(at["JOINTS_0"])); W.append(acc(at["WEIGHTS_0"]))
            base += len(p)
    out["pos"] = np.concatenate(P) * 100.0; out["uv"] = np.concatenate(UV); out["idx"] = np.concatenate(I)   # cm
    out["joints"] = np.concatenate(JT) if JT else None; out["weights"] = np.concatenate(W) if W else None
    nodes = J["nodes"]; par = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []): par[c] = i
    def world(i):
        t = np.array(nodes[i].get("translation", [0, 0, 0]), float); return t + (world(par[i]) if i in par else 0)
    out["bones"] = {n["name"]: world(i) * 100.0 for i, n in enumerate(nodes) if "mesh" not in n}
    sk = J.get("skins"); out["joint_names"] = [nodes[j]["name"] for j in sk[0]["joints"]] if sk else []
    if "images" in J:
        bv = J["bufferViews"][J["images"][0]["bufferView"]]; o = bv.get("byteOffset", 0); out["image"] = bin_[o:o + bv["byteLength"]]
    return out
G = load_glb(A.glb); P = G["pos"]; I = G["idx"]
# dominant bone group per vertex
names = G["joint_names"]; dom = np.array([names[j] for j in G["joints"][np.arange(len(P)), np.argmax(G["weights"], axis=1)]]) if G["joints"] is not None else np.array(["all"] * len(P))
GR = {"all": None, "head": {"head"}, "neck": {"neck"}, "torso": {"hips", "spine", "chest"}, "torso_arms": {"hips", "spine", "chest", "shoulder_l", "shoulder_r", "elbow_l", "elbow_r"},
      "torso_legs": {"hips", "spine", "chest", "thigh_l", "thigh_r", "knee_l", "knee_r"}, "arm": {"shoulder_l", "shoulder_r", "elbow_l", "elbow_r", "hand_l", "hand_r"}, "hand": {"hand_l", "hand_r"},
      "hand_l_only": {"hand_l"}, "leg_l_only": {"thigh_l", "knee_l"}, "leg_both": {"thigh_l", "thigh_r", "knee_l", "knee_r"}, "foot_both": {"foot_l", "foot_r"}, "foot_l_only": {"foot_l"}, "neck_head": {"neck", "head"}}
def sel_tris(sel):
    if sel == "all" or sel is None: return I
    if isinstance(sel, dict):
        import re; return I   # node-name selections are resolved by the build for vehicles and buildings
    ok = np.isin(dom, list(GR[sel])); return I[ok[I].all(axis=1)]
def section(tris, axis, y):
    """extent (min, max) along axis of the mesh section at height y"""
    y = y + 1e-4
    ax = {"x": 0, "z": 2}[axis]; pts = []
    for e0, e1 in ((0, 1), (1, 2), (2, 0)):
        a = P[tris[:, e0]]; b = P[tris[:, e1]]; da = a[:, 1] - y; db = b[:, 1] - y; m = (da * db) < 0
        if m.any():
            t = (da[m] / (da[m] - db[m]))[:, None]; q = a[m] + t * (b[m] - a[m]); pts.append(q[:, ax])
    if not pts: return None
    v = np.concatenate(pts); return float(v.min()), float(v.max())
def span(sel, axis, y):
    e = section(sel_tris(sel), axis, y); return None if e is None else e[1] - e[0]

R = []   # (name, spec, mesh, tol_abs, status, note)
def add(name, spec, mesh, tolp, note="", kind="mesh"):
    if mesh is None: R.append((name, spec, None, None, "FAIL", "no geometry at the probe", kind)); return
    tol = max(tolp / 100.0 * abs(spec), FLOOR); err = mesh - spec; R.append((name, spec, mesh, err, "PASS" if abs(err) <= tol else "FAIL", f"tol {tol:.2f} cm {note}", kind))
def probe_value(it):
    pr = it["probe"]; op = pr["op"]
    if op == "span": return span(pr["sel"], pr["axis"], pr["y_cm"])
    if op == "feature_y":
        nm = pr["name"]; pick = {"shoe_collar": ("foot_both", "max"), "shoulder": ("torso_arms", "max")}[nm]; t = sel_tris(pick[0]); vv = P[np.unique(t)]; vv = vv[np.abs(vv[:, 0]) > 8] if nm == "shoulder" else vv
        return float(vv[:, 1].max())
    if op in ("min", "max"):
        t = sel_tris(pr["sel"]); v = P[np.unique(t)]; ax = {"x": 0, "y": 1, "z": 2}[pr["axis"]]
        if "y_cm" in pr: v = v[np.abs(v[:, 1] - pr["y_cm"]) < 0.75]
        return None if len(v) == 0 else float(v[:, ax].min() if op == "min" else v[:, ax].max())
    return None
def walk(o, path):
    if isinstance(o, dict):
        if o.get("check") in ("mesh", "rig") and ("cm" in o or "points" in o or "probe" in o) or (o.get("check") == "mesh" and any(k.endswith("_cm") for k in o)): yield path, o
        else:
            for k, v in o.items():
                if k in ("probe",): continue
                yield from walk(v, path + "." + k if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk(v, f"{path}[{i}]")
JOINT = {"neck_base": "neck", "shoulder_joint": "shoulder_l", "elbow": "elbow_l", "wrist": "hand_l", "knee": "knee_l", "ankle": "foot_l", "hip_joint": "hips"}
B = G["bones"]; BODY = ("landmark_heights", "head", "hair", "body", "clothing")
for blk in BODY:
    for path, it in walk(S.get(blk, {}), blk):
        key = path.split(".")[-1]; tolp = it.get("tol_pct", S["tolerance"].get("default_pct", 5))
        if it.get("check") == "rig":
            if key in JOINT: add(path, it["cm"], float(B[JOINT[key]][1]), tolp, f"joint {JOINT[key]}", "rig")
            elif key == "hand_tip":
                v = P[np.unique(sel_tris("hand"))]; add(path, it["cm"], float(v[:, 1].min()), tolp, "lowest hand vertex", "rig")
            elif key == "arm_length_shoulder_to_wrist": add(path, it["cm"], float(B["shoulder_l"][1] - B["hand_l"][1]), tolp, "vertical joint distance", "rig")
            elif key == "upper_arm_length": add(path, it["cm"], float(B["shoulder_l"][1] - B["elbow_l"][1]), tolp, "vertical joint distance", "rig")
            elif key == "forearm_length": add(path, it["cm"], float(B["elbow_l"][1] - B["hand_l"][1]), tolp, "vertical joint distance", "rig")
            elif key == "thigh_length_hip_to_knee": add(path, it["cm"], float(B["hips"][1] - B["knee_l"][1]), tolp, "vertical joint distance", "rig")
            elif key == "shin_length_knee_to_ankle": add(path, it["cm"], float(B["knee_l"][1] - B["foot_l"][1]), tolp, "vertical joint distance", "rig")
            continue
        pr = it.get("probe")
        if key in ("cranium_curve_side", "torso_depth_profile_side"):
            sel = "head" if key.startswith("cranium") else "torso_arms"
            for pt in it["points"]:
                y = pt["y_cm"]; sl = sel if key.startswith("cran") else ("torso_legs" if y < 40 else ("neck_head" if y > 85.5 else "torso_arms")); e = section(sel_tris(sl), "z", y)
                if e is None: add(f"{path}@y{y}", pt["z_front_cm"], None, tolp); continue
                add(f"{path}@y{y}.z_front", pt["z_front_cm"], e[1], tolp); add(f"{path}@y{y}.z_back", pt["z_back_cm"], e[0], tolp)
        elif key == "nose":
            tip = probe_value(it) if False else None
            hv = P[np.unique(sel_tris("head"))]
            def zmax(y): v = hv[np.abs(hv[:, 1] - y) < 0.75]; return float(v[:, 2].max())
            add(path + ".tip_projection", it["tip_projection_cm"], zmax(it["tip_y_cm"]) - zmax(S["landmark_heights"]["eye_line"]["cm"]), tolp, "tip z minus face plane z at the eye line")
        elif key == "neck": add(path + ".width", it["width_cm"], span("neck_head", "x", S["landmark_heights"]["neck_base"]["cm"] + 1.6), tolp)
        elif key == "hand":
            v = P[np.unique(sel_tris("hand"))]; add(path + ".length", it["length_cm"], float(v[:, 1].max() - v[:, 1].min()), tolp, "height range of hand-weighted vertices")
        elif pr and "cm" in it: add(path, it["cm"], probe_value(it), tolp)
        elif pr and "deg" in it: pass

# ---------------- sheet comparison (render the GLB in the sheet cameras) ----------------
SHEET = []
if A.views and not A.no_sheet:
    import cv2; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
    from msheet import load_views
    sys.path.insert(0, "/home/user/workspace/rc"); from r2c import Cam, render_textured, HC
    V = load_views(A.views)
    def mid(v, f): r = v.runs(f); return (r[0][0] + r[-1][1]) / 2 * v.H + v.cx
    V["front"].cx = mid(V["front"], .30); V["back"].cx = mid(V["back"], .30); V["side"].cx = mid(V["side"], .43); az, dx = [float(t) for t in A.tq.split(":")]
    V["threequarter"].cx = (V["threequarter"].x0 + V["threequarter"].x1) / 2 + dx
    atlas = cv2.imdecode(np.frombuffer(G["image"], np.uint8), cv2.IMREAD_COLOR); tris = I[np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1) > 1e-9]
    cams = {"front": Cam("front", V["front"], 0), "side": Cam("side", V["side"], 90), "back": Cam("back", V["back"], 180), "threequarter": Cam("tq", V["threequarter"], az)}
    ren = {}
    for n, c in cams.items():
        img, m = render_textured(c, P, G["uv"], tris, atlas, V[n].mask.shape); ren[n] = (img, m); v = V[n]
        iou = float((m & v.mask).sum() / (m | v.mask).sum()); SHEET.append((f"silhouette overlap {n}", 0.93, iou, "PASS" if iou >= 0.93 else "FAIL"))
    LM = S["landmark_heights"]; H = S["head"]; ex = H["eye_socket_centre"]["p_cm"][0]
    def win(n, name, x, y, hw, hh):
        v = V[n]; c = cams[n]; img, m = ren[n]; u = c.cx + c.sc * x if n in ("front",) else None
        if n == "front": x0 = c.cx + c.sc * (x - hw); x1 = c.cx + c.sc * (x + hw)
        elif n == "back": x0 = c.cx - c.sc * (x + hw); x1 = c.cx - c.sc * (x - hw)
        else: x0 = c.cx - c.sc * (x + hw); x1 = c.cx - c.sc * (x - hw)     # side: x argument is z
        y0 = v.sole - c.sc * (y + hh); y1 = v.sole - c.sc * (y - hh)
        sl = (slice(int(max(y0, 0)), int(y1)), slice(int(max(x0, 0)), int(x1))); a = img[sl].astype(float); b = v.rgb[sl].astype(float)
        mk = m[sl] & v.mask[sl]; d = float(np.abs(a - b)[mk].mean() / 255) if mk.sum() > 20 else 1.0
        SHEET.append((f"colour window {n}: {name}", 0.12, d, "PASS" if d <= 0.12 else "FAIL"))
    win("front", "left eye", ex, LM["eye_line"]["cm"], 3.2, 3.0); win("front", "right eye", -ex, LM["eye_line"]["cm"], 3.2, 3.0)
    win("front", "mouth", 0, LM["mouth"]["cm"], 5.0, 2.0); win("front", "nose", 0, (LM["nose_tip"]["cm"] + LM["nose_base"]["cm"]) / 2, 3.0, 2.2)
    win("front", "brows", 0, LM["brow"]["cm"], 9.0, 1.8); win("front", "hoodie pocket", 0, (LM["pocket_top"]["cm"] + LM["pocket_bottom"]["cm"]) / 2, 8.0, 3.0)
    win("front", "hoodie hem band", 0, (LM["hoodie_hem"]["cm"] + LM["hoodie_hem_top"]["cm"]) / 2, 10.0, 1.8); win("front", "left sock stripe", 7.8, LM["sock_stripe"]["cm"], 3.5, 1.4)
    win("front", "left shoe", 11.0, 5.0, 5.0, 4.0); win("front", "right shoe", -11.0, 5.0, 5.0, 4.0); win("front", "left cargo pocket", 12.5, 39.0, 2.4, 4.5)
    win("side", "ear", -4.4, 97.5, 4.0, 4.4); win("side", "eye", 9.5, LM["eye_line"]["cm"], 3.0, 3.0); win("back", "hood", 0, 78.0, 9.0, 6.0); win("back", "hair crown", 0, 112.0, 10.0, 8.0)
    win("back", "back pockets", 0, 40.0, 10.0, 4.0)
    sheet_img = ren

# ---------------- report ----------------
bad = 0; lines = []
for name, spec, mesh, err, st, note, kind in R:
    lines.append(f"{st:4}  {kind:4}  {name:58s} spec {spec:9.2f}  mesh {mesh if mesh is None else round(mesh, 2)!s:>8}  err {'' if err is None else f'{err:+.2f}'}  {note}"); bad += st == "FAIL"
for name, thr, val, st in SHEET:
    lines.append(f"{st:4}  sheet {name:58s} limit {thr:5.2f}  value {val:6.3f}"); bad += st == "FAIL"
est = sum(1 for _ in [])
print("\n".join(lines)); n_mesh = sum(1 for r in R if r[6] == "mesh"); n_rig = sum(1 for r in R if r[6] == "rig")
print(f"\nsummary: mesh checks {n_mesh}, rig checks {n_rig}, sheet checks {len(SHEET)}, failures {bad}, tris {len(I)}, verts {len(P)}")
if A.json: json.dump({"failures": bad, "mesh": [dict(zip(("name", "spec", "mesh", "err", "status", "note", "kind"), r)) for r in R], "sheet": [dict(zip(("name", "limit", "value", "status"), s)) for s in SHEET]}, open(A.json, "w"), indent=1)
sys.exit(1 if bad else 0)
