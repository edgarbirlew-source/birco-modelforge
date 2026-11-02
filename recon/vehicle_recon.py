"""ModelForge vehicle reconstruction proof of concept (photo references + AI mesh -> scaled, corrected, segmented model).

Pipeline (each step writes metrics so it can be judged, nothing is claimed without a number):
  1 ingest     AI-generated mesh (any image-to-3D backend) + reference views (front/left/right/rear/top)
  2 orient     Y up, front -Z, ground y=0, driver (left) side -X
  3 scale      wheels found in the side photo (Hough) -> wheelbase fraction; metric scale from a published spec,
               missing dimensions inferred from photo aspect ratios, each with a stated confidence
  4 correct    render silhouettes from the reference angles, compare (IoU), deform smooth low-frequency
               profiles toward the references, re-measure (render-and-compare loop)
  5 denoise    feature-preserving smoothing against the dented AI surface, silhouette re-checked
  6 segment    parts from photo-detected landmarks (wheels, seams) cut with planes: clean straight seams
  7 export     one node per part, stable part ids, PBR materials per part class
Run: python recon/vehicle_recon.py config.json out_dir
"""
import json, sys, hashlib, os
import numpy as np, trimesh, cv2
sys.path.insert(0, os.path.dirname(__file__))
from ref_masks import silhouette

RES = 256  # comparison raster (bbox-normalised)


# ------------------------------------------------------------------ rasterising (orthographic, bbox-normalised)
def view_axes(view):
    # returns (horizontal axis fn, vertical axis fn) in output frame: X right(passenger), Y up, front -Z
    return {
        'left':  (lambda V: -V[:, 2] * -1, lambda V: V[:, 1]),   # seen from -X: front (-Z) on the image left
        'right': (lambda V: V[:, 2] * -1 * -1, lambda V: V[:, 1]),
        'front': (lambda V: V[:, 0] * -1 * -1, lambda V: V[:, 1]),
        'rear':  (lambda V: -V[:, 0], lambda V: V[:, 1]),
        'top':   (lambda V: V[:, 2] * -1 * -1, lambda V: V[:, 0]),
    }[view]


def proj(V, view):
    # image u grows right, v grows up. left view: front of truck at image left -> u = z (front is -Z => small u)
    if view == 'left':  return np.c_[V[:, 2], V[:, 1]]
    if view == 'right': return np.c_[-V[:, 2], V[:, 1]]
    if view == 'front': return np.c_[V[:, 0], V[:, 1]]          # looking at the front: passenger (+X) on image right? camera faces +Z, so +X is image left
    if view == 'rear':  return np.c_[-V[:, 0], V[:, 1]]
    if view == 'top':   return np.c_[V[:, 2], -V[:, 0]]         # front at image left, driver side (-X) at image top
    raise ValueError(view)


def render_mask(mesh, view, res=RES, bbox=None):
    P = proj(mesh.vertices, view)
    lo, hi = (P.min(0), P.max(0)) if bbox is None else bbox
    span = hi - lo
    W = res; H = max(8, int(round(res * span[1] / span[0])))
    Q = (P - lo) / span * [W - 1, H - 1]
    Q[:, 1] = (H - 1) - Q[:, 1]
    img = np.zeros((H, W), np.uint8)
    tris = np.round(Q[mesh.faces] * 4).astype(np.int32)  # sub-pixel shift 2
    cv2.fillPoly(img, list(tris), 1, lineType=cv2.LINE_8, shift=2)
    return img.astype(bool), (lo, hi)


def norm_ref(mask, res=RES):
    ys, xs = np.nonzero(mask)
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8)
    H = max(8, int(round(res * crop.shape[0] / crop.shape[1])))
    return cv2.resize(crop, (res, H), interpolation=cv2.INTER_AREA) > 0, crop.shape[0] / crop.shape[1]


def iou_shape(a, b):
    # compare shapes independent of aspect: resample b to a's raster size
    b2 = cv2.resize(b.astype(np.uint8), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    return float((a & b2).sum() / max(1, (a | b2).sum()))


def profiles(mask):
    # per-column top and bottom (in rows, 0 = top) and per-row left/right extents; NaN where empty
    H, W = mask.shape
    has_c = mask.any(0); has_r = mask.any(1)
    top = np.where(has_c, mask.argmax(0), np.nan)
    rows_l = np.where(has_r, mask.argmax(1), np.nan)
    rows_r = np.where(has_r, W - 1 - mask[:, ::-1].argmax(1), np.nan)
    return top, rows_l, rows_r


def smooth(x, sigma):
    x = np.asarray(x, float); m = ~np.isnan(x)
    if m.sum() < 3: return np.zeros_like(x)
    xi = np.interp(np.arange(len(x)), np.nonzero(m)[0], x[m])
    k = int(3 * sigma) * 2 + 1
    return cv2.GaussianBlur(xi.reshape(1, -1), (k, 1), sigma).ravel()


# ------------------------------------------------------------------ steps
def load_mesh(path):
    s = trimesh.load(path, force='scene')
    m = trimesh.util.concatenate([g.copy().apply_transform(s.graph.get(n)[0]) for n in s.graph.nodes_geometry for g in [s.geometry[s.graph.get(n)[1]]]])
    # weld by position only: AI meshes are split along UV-chart seams; smoothing a split mesh tears it open
    m = trimesh.Trimesh(m.vertices, m.faces, process=False)
    m.merge_vertices(merge_tex=True, merge_norm=True)
    m.remove_unreferenced_vertices()
    trimesh.repair.fix_winding(m)        # AI output has mixed winding -> black/flipped shading patches
    trimesh.repair.fix_normals(m, multibody=True)
    return m


def orient(m):
    """Longest horizontal axis = length; front = end with the lower top (hood below cab roof); Y up; ground at 0."""
    V = m.vertices.copy()
    ext = np.ptp(V, 0)
    up = 1  # glTF Y up (TRELLIS/Hunyuan output convention)
    horiz = [i for i in range(3) if i != up]
    L = horiz[int(np.argmax(ext[horiz]))]; Wd = [i for i in horiz if i != L][0]
    X, Y, Z = V[:, Wd], V[:, up], V[:, L]
    z0, z1 = Z.min(), Z.max(); n = (Z - z0) / (z1 - z0)
    top_lo = Y[n < 0.15].max(); top_hi = Y[n > 0.85].max()
    # front end has the lower top only if the bed/topper is lower than the cab... with a camper shell both ends can be
    # similar; use the end whose top is LOWER over its first 15% (hood) - hood is far lower than any topper.
    front_is_low = top_lo < top_hi
    Zf = (Z - z0) if front_is_low else (z1 - Z)          # 0 at the front
    Vn = np.c_[X - (X.max() + X.min()) / 2, Y - Y.min(), Zf - Zf.max() / 2]
    # front must be -Z: Zf=0 at front -> after centring front is at -L/2. good.
    m.vertices = Vn
    # handedness: swapping axes may mirror; keep faces outward by checking volume sign
    if m.is_volume and m.volume < 0: m.invert()
    return {'length_axis': 'xyz'[L], 'front_end': 'low_top_end', 'mirror_note': 'axes permuted; normals re-checked'}


def wheel_fraction(ref_left):
    img = cv2.imread(ref_left); g = cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 5)
    mask, bb, _ = silhouette(ref_left)
    x0, y0, x1, y1 = bb; L0 = x1 - x0; H0 = y1 - y0
    c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, dp=1, minDist=int(0.15 * L0), param1=80, param2=22,
                         minRadius=int(0.12 * H0), maxRadius=int(0.32 * H0))
    if c is None: raise RuntimeError('wheels not found in side reference')
    c = c[0]
    # a tyre stands on the ground: circle bottom within 8% of the silhouette bottom; one per half of the vehicle
    ok = np.abs((c[:, 1] + c[:, 2]) - y1) < 0.08 * H0
    c = c[ok]
    fr = c[c[:, 0] < x0 + L0 / 2]; rr = c[c[:, 0] >= x0 + L0 / 2]
    if not len(fr) or not len(rr): raise RuntimeError('need one grounded wheel in each half of the side view')
    c = np.array([fr[0], rr[0]])                                    # Hough returns strongest first
    L, H = L0, H0
    return {'front_u': float((c[0, 0] - x0) / L), 'rear_u': float((c[1, 0] - x0) / L),
            'axle_v': float((y1 - (c[0, 1] + c[1, 1]) / 2) / H), 'radius_v': float(((c[0, 2] + c[1, 2]) / 2) / H),
            'wheelbase_frac': float((c[1, 0] - c[0, 0]) / L), 'height_over_length': float(H / L), 'px': c.tolist()}


def scale_model(m, spec, wf, refs):
    L0 = np.ptp(m.vertices[:, 2])
    wb_mesh = wf['wheelbase_frac'] * L0           # wheel positions from the photo, mapped by length fraction
    s = spec['wheelbase_m']['value'] / wb_mesh
    m.vertices *= s
    report = {'uniform_scale': s, 'basis': f"wheelbase {spec['wheelbase_m']['value']} m ({spec['wheelbase_m']['confidence']}: {spec['wheelbase_m']['source']})"}
    # per-axis: height from side-photo aspect, width from front-photo aspect (weak-perspective photos -> medium/low confidence)
    L = np.ptp(m.vertices[:, 2])
    _, ar_side = norm_ref(silhouette(refs['left'])[0]); _, ar_front = norm_ref(silhouette(refs['front'])[0])
    H_photo = ar_side * L
    W_photo = H_photo / ar_front                      # kept for the report only: perspective in the front photo inflates it
    cur = np.ptp(m.vertices, 0)
    m.vertices[:, 1] *= H_photo / cur[1]
    # body width (no mirrors): 98th percentile of |x| below the beltline, set to the published overall body width
    V = m.vertices; low = V[:, 1] < 0.6 * V[:, 1].max()
    body_w = 2 * np.percentile(np.abs(V[low, 0]), 99.5)
    m.vertices[:, 0] *= spec['check_width_m']['value'] / body_w
    dims = np.ptp(m.vertices, 0)
    report.update({'length_m': {'value': round(float(dims[2]), 3), 'confidence': 'medium', 'basis': 'wheelbase spec x photo wheelbase fraction'},
                   'height_m': {'value': round(float(dims[1]), 3), 'confidence': 'medium', 'basis': 'side photo aspect ratio (weak perspective)'},
                   'width_m': {'value': round(float(dims[0]), 3), 'confidence': 'medium', 'basis': f"body width (below beltline) set to published {spec['check_width_m']['value']} m; total includes mirrors"},
                   'width_from_front_photo_m': {'value': round(float(W_photo), 3), 'confidence': 'low', 'basis': 'front photo aspect; rejected (perspective inflates width)'},
                   'raw_ai_aspect': {'width_over_length': round(float(cur[0] / cur[2]), 3), 'height_over_length': round(float(cur[1] / cur[2]), 3)}})
    return report


def compare(m, refs):
    out = {}
    for v, p in refs.items():
        a, _ = norm_ref(silhouette(p)[0]); b, _ = render_mask(m, v)
        out[v] = round(iou_shape(a, b), 4)
    return out


def correct_profiles(m, refs, sigma_frac=0.03, rounds=3, damp=0.6):
    """Render-and-compare correction: move geometry toward the reference silhouettes with smooth, low-frequency fields.
    side view: roof/hood/bed top line (vertical move, weighted to the upper body); top view: plan half-width along
    the length (lateral scale); front view: width per height (lateral scale). Never per-vertex fitting."""
    hist = [compare(m, refs)]
    for r in range(rounds):
        keep = m.vertices.copy()
        V = m.vertices.copy()
        # --- side (left): top line
        a, _ = norm_ref(silhouette(refs['left'])[0]); b, (lo, hi) = render_mask(m, 'left')
        a = cv2.resize(a.astype(np.uint8), (b.shape[1], b.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        ta, _, _ = profiles(a); tb, _, _ = profiles(b)
        H = b.shape[0]; W = b.shape[1]
        d = smooth(tb - ta, sigma_frac * W) / (H - 1) * (hi[1] - lo[1])     # metres to raise (+) per column
        u = (proj(V, 'left')[:, 0] - lo[0]) / (hi[0] - lo[0]) * (W - 1)
        y = V[:, 1]; Ht = y.max()
        w = np.clip((y / Ht - 0.45) / 0.35, 0, 1)                           # 0 below the beltline, 1 at the top
        V[:, 1] = y + damp * np.interp(u, np.arange(W), d) * w
        # --- top: plan half-width along the length
        a, _ = norm_ref(silhouette(refs['top'])[0]); b, (lo, hi) = render_mask(m, 'top')
        a = cv2.resize(a.astype(np.uint8), (b.shape[1], b.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        Hc, Wc = b.shape
        wa = (a.shape[0] - a[::-1].argmax(0) - a.argmax(0)).astype(float); wa[~a.any(0)] = np.nan
        wb = (b.shape[0] - b[::-1].argmax(0) - b.argmax(0)).astype(float); wb[~b.any(0)] = np.nan
        ratio = smooth(wa / wb, sigma_frac * Wc); ratio = np.clip(ratio, 0.85, 1.15)
        u = (proj(V, 'top')[:, 0] - lo[0]) / (hi[0] - lo[0]) * (Wc - 1)
        V[:, 0] = V[:, 0] * (1 + damp * (np.interp(u, np.arange(Wc), ratio) - 1))
        # --- front: width per height row
        a, _ = norm_ref(silhouette(refs['front'])[0]); b, (lo, hi) = render_mask(m, 'front')
        a = cv2.resize(a.astype(np.uint8), (b.shape[1], b.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        _, la, ra = profiles(a); _, lb, rb = profiles(b)
        rr = smooth((ra - la) / (rb - lb), sigma_frac * b.shape[0]); rr = np.clip(rr, 0.85, 1.15)
        rr = rr / np.nanmedian(rr)                                          # shape only; overall width stays from step 3
        row = (hi[1] - V[:, 1]) / (hi[1] - lo[1]) * (b.shape[0] - 1)
        V[:, 0] = V[:, 0] * (1 + damp * (np.interp(row, np.arange(b.shape[0]), rr) - 1))
        m.vertices = V
        c = compare(m, refs)
        if np.mean(list(c.values())) <= np.mean(list(hist[-1].values())):
            m.vertices = keep; hist.append({'round': r + 1, 'rejected': True, **c}); break
        hist.append(c)
    return hist


def roughness(m):
    """Mean dihedral angle (deg) over edges that are not creases (<30 deg): the 'dented / melted' surface noise."""
    ang = np.degrees(m.face_adjacency_angles)
    return float(ang[ang < 30].mean())


def denoise(m, iters=3):
    r0 = roughness(m)
    trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=iters)
    return {'roughness_before_deg': round(r0, 3), 'roughness_after_deg': round(roughness(m), 3), 'method': f'Taubin lambda/mu, {iters} iters (volume-preserving)'}


# ------------------------------------------------------------------ segmentation by photo landmarks + cutting planes
def seam_fractions(ref_left, wf):
    """Door seams from the side photo: column profile of dark vertical edges in the door band between the wheels."""
    img = cv2.imread(ref_left); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    mask, (x0, y0, x1, y1), _ = silhouette(ref_left)
    L = x1 - x0; H = y1 - y0
    band = slice(int(y1 - 0.62 * H), int(y1 - 0.30 * H))             # door skin band, below windows, above rocker
    gx = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3))[band]
    gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))[band]
    vert = (gx > 2 * gy) & (gx > 25)
    col = vert.mean(0)
    xs = np.arange(len(col)); u = (xs - x0) / L
    lo, hi = wf['front_u'] + wf['radius_v'] * H / L * 1.05, wf['rear_u'] - wf['radius_v'] * H / L * 1.05
    sel = (u > lo) & (u < hi)
    prof = cv2.GaussianBlur(col.reshape(1, -1), (5, 1), 1.2).ravel(); prof[~sel] = 0
    peaks = []
    for _ in range(6):
        i = int(prof.argmax())
        if prof[i] <= 0.08: break
        peaks.append((float((i - x0) / L), float(prof[i]))); prof[max(0, i - 12):i + 13] = 0
    return sorted(peaks), {'band_rows': [band.start, band.stop], 'search_u': [round(lo, 3), round(hi, 3)]}


def segment(m, wf, seams, spec_parts, wheels=True, shell_test=True):
    """Cut the body with planes at photo-detected landmarks. Returns {part_id: Trimesh}. Confidence per seam reported."""
    V = m.vertices; zmin, zmax = V[:, 2].min(), V[:, 2].max(); L = zmax - zmin; Ht = V[:, 1].max()
    zf = lambda u: zmin + u * L                                       # u = 0 front .. 1 rear  (front is -Z)
    # landmarks (u along length, v height fraction)
    fu, ru = wf['front_u'], wf['rear_u']; R = wf['radius_v'] * Ht * 1.08; axle_y = wf['axle_v'] * Ht
    s = [p for p, _ in seams]
    # pick: A seam = first peak behind the front arch; B = middle; C = cab/bed gap = largest-u peak in front of rear arch
    A = s[0] if s else fu + 0.12
    C = s[-1] if len(s) >= 2 else 0.52
    B = min(s[1:-1], key=lambda x: abs(x - (A + C) / 2)) if len(s) >= 3 else (A + C) / 2
    lm = {'front_wheel_u': fu, 'rear_wheel_u': ru, 'fender_door_seam_u': A, 'front_rear_door_seam_u': B, 'cab_bed_gap_u': C,
          'beltline_v': spec_parts['beltline_v'], 'hood_rear_u': spec_parts['hood_rear_u'], 'bumper_depth_u': spec_parts['bumper_depth_u'],
          'rear_bumper_u': spec_parts['rear_bumper_u'], 'bumper_top_v': spec_parts['bumper_top_v']}
    conf = {'fender_door_seam_u': 'photo-detected' if s else 'default', 'front_rear_door_seam_u': 'photo-detected' if len(s) >= 3 else 'midpoint',
            'cab_bed_gap_u': 'photo-detected' if len(s) >= 2 else 'default', 'wheels': 'photo-detected (Hough)',
            'beltline_v': 'typical-proportion default', 'hood_rear_u': 'typical-proportion default', 'bumpers': 'typical-proportion default'}

    # --- wheels: cylinders around photo-detected axles, outside the inner track
    cF = np.array([zf(fu), axle_y]); cR = np.array([zf(ru), axle_y])
    halfW = np.percentile(np.abs(V[:, 0]), 99)
    face_c = m.triangles_center
    parts = {}
    def take(sel, name):
        if sel.sum() == 0: return
        sub = m.submesh([np.nonzero(sel)[0]], append=True); parts[name] = sub
    rem = np.ones(len(m.faces), bool)
    for nm, c, side in ([('wheel_FL', cF, -1), ('wheel_FR', cF, 1), ('wheel_RL', cR, -1), ('wheel_RR', cR, 1)] if wheels else []):
        d = np.hypot(face_c[:, 2] - c[0], face_c[:, 1] - c[1])
        sel = rem & (d < R) & (np.sign(face_c[:, 0]) == side) & (np.abs(face_c[:, 0]) > 0.45 * halfW)
        take(sel, nm); rem &= ~sel
    # --- body: slice into regions by face centre (seams are straight because the regions are plane-bounded;
    #     faces straddling a plane are split exactly by slice_plane below)
    body = m.submesh([np.nonzero(rem)[0]], append=True)
    cuts = [('z', zf(lm['bumper_depth_u'])), ('z', zf(A)), ('z', zf(B)), ('z', zf(C)), ('z', zf(lm['rear_bumper_u'])),
            ('z', zf(lm['hood_rear_u'])), ('y', lm['beltline_v'] * Ht), ('y', lm['bumper_top_v'] * Ht), ('x', 0.0)]
    for ax, val in cuts:
        n = {'x': [1, 0, 0], 'y': [0, 1, 0], 'z': [0, 0, 1]}[ax]
        body = split_on_plane(body, np.array(n, float), val)
    body.merge_vertices()
    fc = body.triangles_center; fn = body.face_normals
    u = (fc[:, 2] - zmin) / L; v = fc[:, 1] / Ht; side = np.where(fc[:, 0] < 0, 'L', 'R')
    # outer shell test: AI meshes are filled with inner geometry (engine bay, cab interior). A side face counts as
    # a body panel only if it lies within 0.18 m of the outermost surface at its (u, v) position.
    bu = np.floor(u / 0.02).astype(int); bv = np.floor(v / 0.03).astype(int); key = bu * 1000 + bv
    ax = np.abs(fc[:, 0]); mx = {}
    for k, a in zip(key, ax): mx[k] = max(mx.get(k, 0.0), a)
    outer = np.array([a > mx[k] - 0.18 for k, a in zip(key, ax)]) if shell_test else np.ones(len(fc), bool)
    label = np.empty(len(fc), object)
    for i in range(len(fc)):
        ui, vi, si = u[i], v[i], side[i]
        if ui < lm['bumper_depth_u'] and vi < lm['bumper_top_v'] + 0.06: lab = 'bumper_front'
        elif ui > lm['rear_bumper_u'] and vi < lm['bumper_top_v'] + 0.04: lab = 'bumper_rear'
        elif fn[i, 1] < -0.6 and vi < 0.38: lab = 'underbody'
        elif ui < lm['bumper_depth_u'] + 0.02 and fn[i, 2] < -0.5: lab = 'grille_lamps'
        elif ui < lm['hood_rear_u'] and fn[i, 1] > 0.45 and vi > 0.5: lab = 'hood'
        elif not outer[i] and abs(fn[i, 1]) < 0.6: lab = 'inner_structure'
        elif ui < A: lab = 'fender_F' + si
        elif ui < B: lab = ('door_F' + si) if vi < lm['beltline_v'] else 'cab_upper'
        elif ui < C: lab = ('door_R' + si) if vi < lm['beltline_v'] else 'cab_upper'
        else: lab = ('bed_side_' + si) if vi < lm['beltline_v'] + 0.03 else 'bed_cap'
        label[i] = lab
    # mirrors: thin parts sticking out beyond the body near the A seam, above the beltline
    out_w = np.percentile(np.abs(fc[(u > A) & (u < C), 0]), 97)
    mir = (np.abs(fc[:, 0]) > out_w * 1.03) & (u > A - 0.06) & (u < A + 0.08) & (v > lm['beltline_v'] - 0.05)
    label[mir & (fc[:, 0] < 0)] = 'mirror_L'; label[mir & (fc[:, 0] > 0)] = 'mirror_R'
    for nm in sorted(set(label)):
        idx = np.nonzero(label == nm)[0]
        pm = body.submesh([idx], append=True); pm.merge_vertices(); parts[nm] = pm
    return parts, lm, conf


def split_on_plane(mesh, n, d):
    """Split every triangle crossing plane n.x = d so later region labelling yields a straight seam."""
    a = trimesh.intersections.slice_mesh_plane(mesh, n, n * d, cap=False)
    b = trimesh.intersections.slice_mesh_plane(mesh, -n, n * d, cap=False)
    out = trimesh.util.concatenate([a, b])
    if hasattr(mesh.visual, 'uv') and mesh.visual.uv is not None:
        pass  # UVs are dropped by slicing; materials are re-assigned per part class (step 7)
    return out


# ------------------------------------------------------------------ fender edit (demonstration)
def edit_fender(parts, name, wf_center, R, flare_m, lip_band=0.18):
    """Pull the wheel-arch lip of one fender outward (driver side = -X) by up to flare_m, smooth falloff with distance
    from the arch circle. Vertices on the fender's seam edges (door, hood, bumper cuts) do not move, so neighbours
    stay closed. Returns change report."""
    f = parts[name]; V = f.vertices.copy()
    d = np.hypot(V[:, 2] - wf_center[0], V[:, 1] - wf_center[1])
    near = np.clip(1 - np.abs(d - R) / (lip_band * R * 2), 0, 1) ** 2
    # outer-skin weight: only the outward-facing side of the fender moves
    sideways = np.clip(np.abs(f.vertex_normals[:, 0]), 0, 1)
    # freeze open-boundary vertices that lie on cut planes (shared with neighbours)
    edges = f.edges_sorted; uniq, cnt = np.unique(edges, axis=0, return_counts=True)
    bnd = np.unique(uniq[cnt == 1])
    w = near * sideways; w[bnd] = 0
    sgn = np.sign(V[:, 0].mean())
    V[:, 0] += sgn * flare_m * w
    moved = np.linalg.norm(V - f.vertices, axis=1)
    f2 = f.copy(); f2.vertices = V
    parts2 = dict(parts); parts2[name] = f2
    return parts2, {'part': name, 'flare_m': flare_m, 'vertices_moved': int((moved > 1e-6).sum()), 'of': int(len(V)),
                    'max_move_mm': round(float(moved.max() * 1000), 2), 'seam_vertices_frozen': int(len(bnd))}


def part_hash(mesh):
    return hashlib.sha256(np.round(mesh.vertices, 6).tobytes() + mesh.faces.astype(np.int64).tobytes()).hexdigest()[:16]


MATS = {  # PBR per part class (glTF metallic-roughness + clearcoat where supported)
    'paint':  {'baseColor': [0.012, 0.012, 0.014, 1], 'metallic': 0.35, 'roughness': 0.18, 'note': 'black metallic paint with clearcoat'},
    'trim':   {'baseColor': [0.03, 0.03, 0.03, 1], 'metallic': 0.0, 'roughness': 0.55, 'note': 'satin black plastic'},
    'rubber': {'baseColor': [0.02, 0.02, 0.02, 1], 'metallic': 0.0, 'roughness': 0.9, 'note': 'tyre rubber'},
    'glass':  {'baseColor': [0.05, 0.06, 0.07, 1], 'metallic': 0.0, 'roughness': 0.05, 'note': 'tinted glass + pillars (not separated)'},
    'steel':  {'baseColor': [0.08, 0.08, 0.08, 1], 'metallic': 0.8, 'roughness': 0.45, 'note': 'underbody steel'},
}
PART_CLASS = lambda n: ('rubber' if n.startswith('wheel') else 'trim' if n.startswith(('bumper', 'mirror', 'grille')) else
                        'glass' if n == 'cab_upper' else 'steel' if n == 'underbody' else 'paint')


def shut_lines(p, depth=0.008):
    """Panel gaps as real geometry: a part's open-boundary vertices (its seams with neighbours) are pulled in along
    the inward normal, so adjacent panels show a shut line instead of one continuous skin."""
    p = p.copy(); e = p.edges_sorted; u, c = np.unique(e, axis=0, return_counts=True); b = np.unique(u[c == 1])
    if len(b): p.vertices[b] -= p.vertex_normals[b] * depth
    return p


def export(parts, path, edits=None, gaps=True):
    sc = trimesh.Scene()
    for n, p in sorted(parts.items()):
        if n == 'inner_structure': continue          # hidden AI fill (engine bay / cab interior guesses): not exported
        c = MATS[PART_CLASS(n)]
        p = p.copy(); trimesh.repair.fix_winding(p)
        # outward orientation per part: normals should point away from the vehicle's centre line / centroid
        out = p.triangles_center - np.array([0, p.triangles_center[:, 1].mean() * 0 + 1.0, 0])
        if (np.einsum('ij,ij->i', p.face_normals, out) < 0).mean() > 0.5: p.invert()
        p = shut_lines(p) if gaps and PART_CLASS(n) in ('paint', 'trim') else p
        p.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=PART_CLASS(n), baseColorFactor=c['baseColor'], metallicFactor=c['metallic'], roughnessFactor=c['roughness']))
        sc.add_geometry(p, node_name=n, geom_name=n)
    sc.export(path)


if __name__ == '__main__':
    cfg = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    refs = cfg['refs']; spec = cfg['spec']; R = {'config': cfg}
    m = load_mesh(cfg['mesh'])
    R['ingest'] = {'mesh': os.path.basename(cfg['mesh']), 'faces': int(len(m.faces)), 'vertices': int(len(m.vertices)), 'backend': cfg['backend']}
    R['orient'] = orient(m)
    wf = wheel_fraction(refs['left']); R['wheels_from_photo'] = wf
    R['scale'] = scale_model(m, spec, wf, refs)
    R['iou_after_scale'] = compare(m, refs)
    m.export(f'{out}/stage1_scaled.glb')
    R['denoise'] = denoise(m)
    R['iou_after_denoise'] = compare(m, refs)
    R['correction_rounds'] = correct_profiles(m, refs)
    R['iou_final'] = compare(m, refs)
    seams, sinfo = seam_fractions(refs['left'], wf); R['seams_from_photo'] = {'peaks_u_strength': seams, **sinfo}
    parts, lm, conf = segment(m, wf, seams, cfg['part_defaults'])
    R['landmarks'] = lm; R['landmark_confidence'] = conf
    R['parts'] = {n: {'faces': int(len(p.faces)), 'hash': part_hash(p), 'class': PART_CLASS(n)} for n, p in sorted(parts.items())}
    export(parts, f'{out}/f350_parts.glb')
    Ht = m.vertices[:, 1].max(); zmin = m.vertices[:, 2].min(); L = np.ptp(m.vertices[:, 2])
    cF = (zmin + wf['front_u'] * L, wf['axle_v'] * Ht); Rr = wf['radius_v'] * Ht * 1.08
    parts2, er = edit_fender(parts, 'fender_FL', cF, Rr, cfg['edit']['flare_m'])
    er['other_parts_unchanged'] = all(part_hash(parts2[n]) == part_hash(parts[n]) for n in parts if n != 'fender_FL')
    er['fender_hash_before'] = part_hash(parts['fender_FL']); er['fender_hash_after'] = part_hash(parts2['fender_FL'])
    R['edit'] = er
    export(parts2, f'{out}/f350_parts_fenderFL_flare.glb')
    for v in refs:
        b, _ = render_mask(m, v, 400); cv2.imwrite(f'{out}/sil_{v}.png', b.astype(np.uint8) * 255)
    # panel refit of the driver-side front fender: clean surface + exact arch, flare as a parameter
    from panel_refit import refit_side_panel
    f = parts['fender_FL']
    # arch radius: the opening seen from the side = smallest distance from the wheel centre to fender geometry that
    # sits outboard of the tyre (lateral outer 40% of the fender), above the axle
    Pc = f.vertices; xo = Pc[:, 0] < np.percentile(Pc[:, 0], 40)
    dd = np.hypot(Pc[:, 2] - cF[0], Pc[:, 1] - cF[1]); sel = xo & (Pc[:, 1] > cF[1])
    arch_r = float(max(np.percentile(dd[sel], 2), Rr * 1.02))
    rf0, st0 = refit_side_panel(f, cF, arch_r, side=-1, flare_m=0.0)
    rf1, st1 = refit_side_panel(f, cF, arch_r, side=-1, flare_m=cfg['edit']['flare_m'])
    # keep the AI fender's non-side surfaces (top wrap toward the hood, front wrap at the lamp) and replace only the
    # side skin with the refit panel, so no hole opens in the body
    rf0.export(f'{out}/fender_FL_refit.glb'); rf1.export(f'{out}/fender_FL_refit_flare.glb'); f.export(f'{out}/fender_FL_ai.glb')
    keepf = np.nonzero(np.abs(f.face_normals[:, 0]) <= 0.25)[0]
    wrap = f.submesh([keepf], append=True) if len(keepf) else None
    if wrap is not None: rf0 = trimesh.util.concatenate([rf0, wrap]); rf1 = trimesh.util.concatenate([rf1, wrap])
    # NOTE: the composite (refit side skin + AI wrap faces) still shows shards where the two meet: experimental
    p0 = dict(parts); p0['fender_FL'] = rf0; p1 = dict(parts); p1['fender_FL'] = rf1
    st1['other_parts_unchanged'] = all(part_hash(p1[n]) == part_hash(parts[n]) for n in parts if n != 'fender_FL')
    R['refit_fender_FL'] = {'flare_0': st0, 'flare_edit': st1, 'arch_radius_basis': 'outboard fender geometry above the photo-detected axle, 2nd percentile distance (min: tyre radius x1.02)'}
    export(p0, f'{out}/f350_parts_refitFL.glb'); export(p1, f'{out}/f350_parts_refitFL_flare.glb')
    json.dump(R, open(f'{out}/report.json', 'w'), indent=1, default=float)
    print(json.dumps({k: R[k] for k in ['iou_after_scale', 'iou_final', 'edit', 'refit_fender_FL']}, indent=1, default=float))
