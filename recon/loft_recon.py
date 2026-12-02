"""Vehicle body as a lofted, symmetric surface with modelled details (CPU, no AI service).

Why this replaces the voxel hull as the default body (hull_recon.py is kept and still runs):
the voxel hull is the exact intersection of the view silhouettes, but marching cubes + decimation + smoothing left it
lumpy, slightly asymmetric and with terraces on the hood and fender tops (evidence/f350_hull/clay_threeq.jpg), and it
can only carry detail as photo texture. Here the body is built the way a modeller builds one:

  1 stations every 2.5 cm along the length; at each station a closed cross-section from the side view (top and bottom
    line), the plan view (half-width) and the front or rear view (width at each height: tumblehome, shoulders)
  2 the sections are mirrored about x = 0, so the body is symmetric by construction, and skinned into a quad grid
    (watertight, smooth, no voxel noise). Panel seams fall on station lines, so the split is exact
  3 real geometry is cut with a proven boolean library (manifold3d, Apache-2.0): wheel wells, grille recess, headlamp
    housings, hood louvre slots
  4 details are modelled as their own components: grille surround, bars, mesh and badge; headlamps with lenses,
    projectors and light strips; hood scoop and louvres; bull bar; fender flares; tow mirrors; roof clearance lights;
    running boards; tail lamps; door handles; dually wheels (front hubs, rear outer dish, inner duals)
  5 materials per component (paint, glass, chrome, lenses, rubber); no photo texture is used for any of these details

Landmarks that are not yet detected automatically (grille, lamps, arch openings, beltline, windows) are read from the
config, are marked "estimated" there, and are listed in the report.
Frame: metres, Y up, ground y = 0, front toward -Z, driver side -X.
Run: python recon/loft_recon.py config.json out_dir
"""
import json, os, sys
import numpy as np, trimesh, cv2
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
from hull_recon import sil, side_view, plan_view, end_view, body_bottom, tyre_and_rim
from vehicle_recon import seam_fractions, part_hash, edit_fender, shut_lines, compare

DZ = 0.025
BOOL = 'manifold'
T = trimesh.transformations

MATS = {   # glTF metallic-roughness; 'emissive' only on light strips
    'paint':   ([0.015, 0.015, 0.017, 1], 0.45, 0.22),
    'trim':    ([0.025, 0.025, 0.027, 1], 0.0, 0.6),
    'steel':   ([0.04, 0.04, 0.045, 1], 0.6, 0.5),
    'glass':   ([0.02, 0.025, 0.03, 0.85], 0.0, 0.04),
    'chrome':  ([0.75, 0.75, 0.78, 1], 1.0, 0.12),
    'grille':  ([0.06, 0.06, 0.065, 1], 0.7, 0.35),
    'mesh':    ([0.01, 0.01, 0.01, 1], 0.2, 0.7),
    'lens':    ([0.55, 0.6, 0.65, 0.25], 0.0, 0.02),
    'red':     ([0.55, 0.02, 0.02, 0.9], 0.0, 0.1),
    'amber':   ([0.95, 0.5, 0.05, 0.9], 0.0, 0.1),
    'badge':   ([0.05, 0.12, 0.45, 1], 0.3, 0.25),
    'drl':     ([0.9, 0.92, 0.95, 1], 0.0, 0.3),
    'rubber':  ([0.02, 0.02, 0.02, 1], 0.0, 0.92),
    'rim':     ([0.09, 0.09, 0.095, 1], 0.8, 0.3),
    'hub':     ([0.6, 0.6, 0.62, 1], 1.0, 0.2),
}


# ------------------------------------------------------------------ small geometry helpers
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    b = trimesh.creation.box(hi - lo); b.apply_translation((lo + hi) / 2); return b


def cyl_x(r, x0, x1, y, z, sections=48):
    c = trimesh.creation.cylinder(radius=r, height=abs(x1 - x0), sections=sections)
    c.apply_transform(T.rotation_matrix(np.pi / 2, [0, 1, 0])); c.apply_translation([(x0 + x1) / 2, y, z]); return c


def cyl_z(r, z0, z1, x, y, sections=32, sx=1.0):
    c = trimesh.creation.cylinder(radius=r, height=abs(z1 - z0), sections=sections)
    c.apply_scale([sx, 1, 1]); c.apply_translation([x, y, (z0 + z1) / 2]); return c


def tube(path, r, sections=12):
    """Round tube swept along a 3-D polyline (bull bar, mirror arms)."""
    path = np.asarray(path, float); rings = []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        a = np.array([0, 1, 0]) if abs(t[1]) < 0.9 else np.array([1, 0, 0])
        u = np.cross(t, a); u /= np.linalg.norm(u); v = np.cross(t, u)
        ang = np.linspace(0, 2 * np.pi, sections, endpoint=False)
        rings.append(p + r * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v))
    return skin(np.array(rings), cap=True)


def skin(R, cap=True):
    """Quad-skin a stack of closed rings (K, M, 3) into a mesh; optional fan caps make it watertight."""
    K, M, _ = R.shape; V = R.reshape(-1, 3); F = []
    for k in range(K - 1):
        for j in range(M):
            a = k * M + j; b = k * M + (j + 1) % M; c = (k + 1) * M + (j + 1) % M; d = (k + 1) * M + j
            F += [(a, b, c), (a, c, d)]
    if cap:
        V = np.vstack([V, R[0].mean(0), R[-1].mean(0)]); c0, c1 = len(V) - 2, len(V) - 1
        for j in range(M):
            F.append((c0, (j + 1) % M, j)); F.append((c1, (K - 1) * M + j, (K - 1) * M + (j + 1) % M))
    m = trimesh.Trimesh(V, np.array(F), process=True)
    m.fix_normals(); return m


def sweep_rect(path, n_out, w, t):
    """Rectangular section (w along n_out, t along the side normal) swept along a path: fender flares."""
    path = np.asarray(path, float); rings = []
    for i, p in enumerate(path):
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        n = n_out[i] / np.linalg.norm(n_out[i]); s = np.cross(tg, n); s /= np.linalg.norm(s)
        rings.append([p, p + n * w, p + n * w + s * t, p + s * t])
    return skin(np.array(rings), cap=True)


def mirror_x(m):
    m = m.copy(); m.apply_transform(T.reflection_matrix([0, 0, 0], [1, 0, 0])); m.invert(); return m


# ------------------------------------------------------------------ measurements from the reference views
def side_px(side, col, row):
    x0, y0, x1, y1 = side['bbox']; return (col - x0) * side['s'] - side['L'] / 2, (y1 - row) * side['s']


def front_px(front, col, row):
    cx, y1 = front['to_px'](0.0, 0.0); return (cx - col) * front['sx'], (y1 - row) * front['sy']


def columns(side, zs):
    m = side['mask']; top = np.full(len(zs), np.nan)
    for i, z in enumerate(zs):
        c = int(round(side['to_px'](z, 0)[0]))
        if 0 <= c < m.shape[1] and m[:, c].any(): top[i] = (side['bbox'][3] - np.nonzero(m[:, c])[0].min()) * side['s']
    return top


def plan_halfwidth(plan, zs):
    m = plan['mask']; hw = np.full(len(zs), np.nan)
    for i, z in enumerate(zs):
        c = int(round(plan['to_px'](z, 0)[0]))
        if 0 <= c < m.shape[1] and m[:, c].any():
            ys = np.nonzero(m[:, c])[0]; hw[i] = (ys.max() - ys.min()) / 2 * plan['s']
    return hw


def end_halfwidth(view, ys):
    """Half-width at each height from a front/rear view: the run of the silhouette row that contains the centre line,
    so the tow mirrors (separated by background) do not count as body."""
    m = view['mask']; cx, _ = view['to_px'](0.0, 0.0); c0 = int(round(cx)); out = np.full(len(ys), np.nan)
    for i, y in enumerate(ys):
        r = int(round(view['to_px'](0.0, y)[1]))
        if not (0 <= r < m.shape[0]) or not m[r].any(): continue
        row = m[r]
        if row[c0]:
            l = c0
            while l > 0 and row[l - 1]: l -= 1
            rr = c0
            while rr < len(row) - 1 and row[rr + 1]: rr += 1
        else:
            xs = np.nonzero(row)[0]; l, rr = xs.min(), xs.max()
        out[i] = (rr - l) / 2 * view['sx']
    ok = np.isfinite(out)
    out = np.interp(ys, ys[ok], out[ok])
    return ndimage.gaussian_filter1d(out, 1.5)


# ------------------------------------------------------------------ the lofted body
def smooth_steps(v, sigma, jump=0.05):
    """Gaussian smoothing inside runs, never across a step taller than `jump` (windshield base, cab/cap gap)."""
    out = v.copy(); cut = np.nonzero(np.abs(np.diff(v)) > jump)[0] + 1
    for seg in np.split(np.arange(len(v)), cut):
        if len(seg) > 3: out[seg] = ndimage.gaussian_filter1d(v[seg], sigma, mode='nearest')
    return out


def build_body(side, plan, front, rear, z_split, lm):
    """Returns the watertight lofted body, its per-face labels and per-station measurements."""
    L = side['L']
    zs = np.arange(-L / 2, L / 2 + 1e-9, DZ)
    top = columns(side, zs)
    face = (np.isfinite(top)) & (top > lm['bumper_top_y'] + 0.12)
    z0 = zs[np.argmax(face)]; z1 = lm['rear_bumper_z']                 # body runs from the grille face to the rear bumper
    zs = np.unique(np.r_[np.arange(z0, z1, DZ), z1, [v for v in lm['station_z'] if z0 < v < z1]]); zs = zs[np.r_[True, np.diff(zs) > 0.004]]
    top = ndimage.median_filter(columns(side, zs), 5, mode='nearest')
    zc0, yc0 = lm['cowl']; zr0, yr0 = lm['roof_front']
    s = (zs >= zc0) & (zs <= zr0); top[s] = np.interp(zs[s], [zc0, zr0], [yc0, yr0])   # windshield: straight in the side view
    top = smooth_steps(top, 6.0)
    d = lm.get('hood_nose_drop', 0)
    if d:                                                               # hood line lowered toward the nose (real-photo correction)
        h = zs < zc0; top[h] -= d * np.clip((zc0 - zs[h]) / max(zc0 - z0, 1e-3), 0, 1) ** 1.5
    bot = ndimage.gaussian_filter1d(body_bottom(side, zs), 4.0, mode='nearest')
    hw = plan_halfwidth(plan, zs)
    hw = ndimage.median_filter(np.nan_to_num(hw, nan=np.nanmedian(hw)), 25, mode='nearest')     # tow mirrors (<0.5 m long) out of the plan width
    hw = ndimage.gaussian_filter1d(hw, 6.0, mode='nearest')
    ygrid = np.linspace(0, side['H'] + 0.05, 300)
    ps = lm.get('profile_sigma', 5)
    wf, wr = ndimage.gaussian_filter1d(end_halfwidth(front, ygrid), ps), ndimage.gaussian_filter1d(end_halfwidth(rear, ygrid), ps)
    belt = lm['belt_y']
    nb, ns1, ns2, nsh, nt1, nt2 = 5, 10, 10, 5, 4, 6
    rings, segs, meta = [], None, []
    for k, z in enumerate(zs):
        wz = np.clip((z - z_split) / 0.3 + 0.5, 0, 1)
        yt, yb = top[k], bot[k]
        prof = wf * (1 - wz) + wr * wz
        band = (ygrid > yb) & (ygrid < max(belt, yb + 0.2))
        # below the beltline the end view's section is scaled to the plan width here (fender bulges, dually fenders);
        # the greenhouse and the cap keep the end view's own metric width, so a fender bulge does not inflate the roof
        scale = hw[k] / prof[band].max()
        we = lambda y: np.interp(y, ygrid, prof) * (scale + (1 - scale) * np.clip((y - belt + 0.05) / 0.12, 0, 1))
        rb = 0.03; rt = float(np.clip((yt - yb) * 0.06, 0.02, 0.05))
        yB = float(np.clip(belt, yb + 0.08, yt - rt - 0.04))
        half = []
        xb = we(yb + rb)
        half += [(x, yb, 'B') for x in np.linspace(0, xb - rb, nb)]
        half += [(we(y), y, 'S1') for y in np.linspace(yb + rb, yB, ns1)]
        half += [(we(y), y, 'S2') for y in np.linspace(yB, yt - rt, ns2 + 1)[1:]]
        xt = we(yt - rt)
        for a in np.linspace(0, np.pi / 2, nsh + 1)[1:]: half.append((xt - rt + rt * np.cos(a), yt - rt + rt * np.sin(a), 'SH'))
        xh = 0.84 * (xt - rt)
        crown = lambda x: 0.015 * (1 - (x / max(xt, 1e-3)) ** 2) - 0.015
        for x in np.linspace(xt - rt, xh, nt1 + 1)[1:]: half.append((x, yt + crown(x), 'T1'))
        for x in np.linspace(xh, 0, nt2 + 1)[1:]: half.append((x, yt + crown(x), 'T2'))
        H = np.array([(x, y) for x, y, _ in half]); sg = [t for _, _, t in half]
        ring = np.vstack([H, (H[1:-1] * [-1, 1])[::-1]])
        if segs is None: segs = sg + sg[1:-1][::-1]
        rings.append(np.c_[ring, np.full(len(ring), z)])
        meta.append({'z': float(z), 'top': float(yt), 'bot': float(yb), 'hw': float(hw[k]), 'belt': yB, 'xh': float(xh), 'xt': float(xt)})
    R = np.array(rings); K, M, _ = R.shape
    fs = lm.get('fair_sigma', 0)
    if fs:                                                              # fairing along the length: each ring vertex's track is
        for j in range(M):                                              # smoothed, never across a deliberate step (windshield
            for c in (0, 1):                                            # base, cab/cap gap, bumper face)
                R[:, j, c] = smooth_steps(R[:, j, c], fs, jump=0.03)
    V = R.reshape(-1, 3); F = []; Q = []                              # Q: quad (k, j) of each triangle
    for k in range(K - 1):
        for j in range(M):
            a = k * M + j; b = k * M + (j + 1) % M; c = (k + 1) * M + (j + 1) % M; d = (k + 1) * M + j
            F += [(a, b, c), (a, c, d)]; Q += [(k, j), (k, j)]
    V = np.vstack([V, R[0].mean(0), R[-1].mean(0)]); c0, c1 = len(V) - 2, len(V) - 1
    for j in range(M): F.append((c0, (j + 1) % M, j)); Q.append((-1, j))
    for j in range(M): F.append((c1, (K - 1) * M + j, (K - 1) * M + (j + 1) % M)); Q.append((-2, j))
    F = np.array(F); Q = np.array(Q)
    body = trimesh.Trimesh(V, F, process=False)
    if body.volume < 0: body.invert()
    # one label per quad (both triangles), from the quad centre: seams then follow station and ring lines exactly
    labels = quad_labels(R, segs, Q, meta, lm)
    return body, labels, np.array(zs), meta


def quad_labels(R, segs, Q, meta, lm):
    K, M, _ = R.shape; zs = np.array([m['z'] for m in meta])
    belt = lambda z: np.interp(z, zs, [m['belt'] for m in meta]); top = lambda z: np.interp(z, zs, [m['top'] for m in meta])
    xt = lambda z: np.interp(z, zs, [m['xt'] for m in meta])
    zA, zB, zC = lm['seams']; zcowl, ycowl = lm['cowl']; zroof, yroof = lm['roof_front']
    out = []
    for k, j in Q:
        if k == -1: out.append('front_fascia'); continue
        if k == -2: out.append('tailgate'); continue
        P = np.array([R[k, j], R[k, (j + 1) % M], R[k + 1, (j + 1) % M], R[k + 1, j]]); x, y, z = P.mean(0)
        n = np.cross(P[2] - P[0], P[3] - P[1]); n = n / (np.linalg.norm(n) + 1e-12)
        if (P.mean(0)[:2] @ n[:2]) < 0: n = -n                          # outward (sections are star-shaped about the axis)
        # ring = right half (bottom centre -> top centre) then its mirror; a quad takes the segment of its endpoint
        # nearer the bottom centre on both sides, so the left and right labels are exact mirrors
        sg = segs[j] if j < M // 2 else segs[(j + 1) % M]; S = 'L' if x < 0 else 'R'
        if sg == 'B': out.append('underbody'); continue
        if z < zcowl - 1e-6:
            out.append('hood' if sg == 'T2' else 'fender_F' + S); continue
        if z < zC:
            if sg in ('S2', 'SH', 'T1', 'T2'):
                lab = 'cab_upper'
                zws = np.interp(y, [ycowl, yroof], [zcowl, zroof]) + 0.06
                if sg == 'S2' and belt(z) + 0.03 < y < yroof - 0.09 and zws < z < zC - 0.10 and abs(z - zB) > 0.05: lab = 'cab_glass'
                elif sg in ('T1', 'T2') and zcowl + 0.02 < z < zroof - 0.02 and abs(x) < xt(z) - 0.09: lab = 'windshield'
                elif sg in ('T1', 'T2') and n[2] > 0.6 and belt(z) + 0.08 < y < yroof - 0.10 and abs(x) < 0.55: lab = 'cab_glass'
                out.append(lab)
            elif z < zA: out.append('fender_F' + S)
            elif z < zB: out.append('door_F' + S)
            else: out.append('door_R' + S)
            continue
        if sg in ('S2', 'SH', 'T1', 'T2'):
            (cz0, cz1), (cy0, cy1) = lm['cap_window_z'], lm['cap_window_y']
            out.append('cap_glass' if sg == 'S2' and cz0 < z < cz1 and cy0 < y < cy1 else 'bed_cap')
        else: out.append('bed_' + S)
    return np.array(out, object)


def boolean_labelled(body, labels, cutters):
    """body minus every cutter, with manifold3d. Each triangle keeps the label of the face it came from; faces created
    by a cutter get that cutter's label (wheel-well liner, grille-recess walls, louvre slots)."""
    import manifold3d as mf
    names = sorted(set(labels) | {lab for _, lab in cutters}); idx = {n: i for i, n in enumerate(names)}
    def M(m, fid): return mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(m.vertices, np.float32), tri_verts=np.ascontiguousarray(m.faces, np.uint32), face_id=np.ascontiguousarray(fid, np.uint32)))
    A = M(body, [idx[l] for l in labels])
    for c, lab in cutters: A = A - M(c, np.full(len(c.faces), idx[lab]))
    o = A.to_mesh(); m = trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=False)
    return m, np.array([names[i] for i in np.asarray(o.face_id)], object)


# ------------------------------------------------------------------ details
def details(body, labels, meta, side, lm):
    zs = np.array([m['z'] for m in meta]); hwz = lambda z: float(np.interp(z, zs, [m['hw'] for m in meta]))
    topz = lambda z: float(np.interp(z, zs, [m['top'] for m in meta]))
    xtz = lambda z: float(np.interp(z, zs, [m['xt'] for m in meta]))
    w = side['wheels']; parts = {}; cuts = []
    zf = zs[0]                                                      # grille face (front cap of the loft)
    for zc, Ra in ((w['front_z'], lm['arch_r_front']), (w['rear_z'], lm['arch_r_rear'])):
        xin = hwz(zc) - 0.44
        for sg in (-1, 1): cuts.append((cyl_x(Ra, sg * xin, sg * 2.2, w['axle_y'], zc, 72), 'wheel_wells'))
    gx0, gy0, gx1, gy1 = lm['grille_open']
    cuts.append((box([-gx1, gy0, zf - 0.5], [gx1, gy1, zf + 0.09]), 'front_fascia'))
    lx0, ly0, lx1, ly1 = lm['headlamp']
    for sg in (-1, 1): cuts.append((box([min(sg * lx0, sg * lx1), ly0, zf - 0.5], [max(sg * lx0, sg * lx1), ly1, zf + 0.06]), 'front_fascia'))
    zc0 = lm['cowl'][0]; hood_len = zc0 - zf; louvres = []
    for sg in (-1, 1):
        for i in range(5):
            zz = zf + hood_len * (0.62 + 0.065 * i); yy = topz(zz)
            cuts.append((box([sg * 0.30 - 0.14, yy - 0.035, zz - 0.014], [sg * 0.30 + 0.14, yy + 0.2, zz + 0.014]), 'hood'))
            sl = box([-0.135, -0.004, -0.022], [0.135, 0.004, 0.022]); sl.apply_transform(T.rotation_matrix(-0.6, [1, 0, 0]))
            sl.apply_translation([sg * 0.30, yy - 0.014, zz]); louvres.append(sl)
    body, labels = boolean_labelled(body, labels, cuts)
    parts['hood_louvres'] = trimesh.util.concatenate(louvres)
    zs0 = zf + hood_len * 0.22; zs1 = zf + hood_len * 0.52; ys = topz((zs0 + zs1) / 2) - 0.012
    outer = box([-0.30, ys - 0.02, zs0], [0.30, ys + 0.075, zs1]); inner = box([-0.27, ys, zs0 - 0.05], [0.27, ys + 0.055, zs1 - 0.06])
    parts['hood_scoop'] = outer.difference(inner, engine=BOOL)
    ox0, oy0, ox1, oy1 = lm['grille_outer']
    parts['grille_surround'] = box([-ox1, oy0, zf - 0.025], [ox1, oy1, zf + 0.03]).difference(box([-gx1, gy0, zf - 0.1], [gx1, gy1, zf + 0.1]), engine=BOOL)
    mesh = [box([-gx1, gy0, zf + 0.075], [gx1, gy1, zf + 0.085])]
    for x in np.arange(-gx1 + 0.03, gx1, 0.045): mesh.append(box([x - 0.005, gy0, zf + 0.04], [x + 0.005, gy1, zf + 0.075]))
    for y in np.arange(gy0 + 0.03, gy1, 0.045): mesh.append(box([-gx1, y - 0.005, zf + 0.04], [gx1, y + 0.005, zf + 0.075]))
    parts['grille_mesh'] = trimesh.util.concatenate(mesh)
    parts['grille_bars'] = trimesh.util.concatenate([box([-gx1, y - 0.03, zf - 0.012], [gx1, y + 0.03, zf + 0.04]) for y in lm['grille_bars_y']])
    (bx, by), (bw, bh) = lm['badge_c'], lm['badge_wh']
    parts['badge__emblem__badge'] = cyl_z(bh / 2, zf - 0.03, zf - 0.008, 0.0, by, 48, sx=bw / bh)
    for sg, nm in ((-1, 'L'), (1, 'R')):
        xa, xb = sorted((sg * lx0, sg * lx1))
        housing = box([xa, ly0, zf + 0.045], [xb, ly1, zf + 0.06]); proj, rings = [], []
        for fy in (0.30, 0.62):
            yy = ly0 + fy * (ly1 - ly0); xx = (xa + xb) / 2 + sg * 0.01
            proj.append(cyl_z(0.036, zf + 0.0, zf + 0.045, xx, yy, 32))
            rings.append(cyl_z(0.05, zf + 0.025, zf + 0.045, xx, yy, 32).difference(cyl_z(0.038, zf, zf + 0.06, xx, yy, 32), engine=BOOL))
        xi = xa if sg > 0 else xb; d = 0.01 if sg > 0 else -0.01
        strip = [box([min(xi + d, xi + 2 * d), ly0 + 0.01, zf], [max(xi + d, xi + 2 * d), ly1 - 0.01, zf + 0.012]),
                 box([xa + 0.01, ly1 - 0.024, zf], [xb - 0.01, ly1 - 0.014, zf + 0.012]), box([xa + 0.01, ly0 + 0.014, zf], [xb - 0.01, ly0 + 0.024, zf + 0.012])]
        parts[f'headlamp_{nm}'] = trimesh.util.concatenate([housing] + proj)
        parts[f'headlamp_reflector_{nm}'] = trimesh.util.concatenate(rings)
        parts[f'headlamp_lens_{nm}'] = box([xa + 0.003, ly0 + 0.003, zf - 0.006], [xb - 0.003, ly1 - 0.003, zf + 0.0])
        parts[f'drl_{nm}'] = trimesh.util.concatenate(strip)
        xo = xb if sg > 0 else xa
        parts[f'marker_{nm}'] = box([min(xo, xo - sg * 0.035), ly0 + 0.02, zf + 0.005], [max(xo, xo - sg * 0.035), ly0 + 0.075, zf + 0.012])
    # front bumper (aftermarket steel, ends angled back) and bull bar; rear bumper with step
    (bz0, bz1), (by0, by1), bhw = lm['front_bumper_z'], lm['front_bumper_y'], lm['front_bumper_hw']
    pts = []
    for y in (by0, by1):
        pts += [(-bhw + 0.22, y, bz0), (bhw - 0.22, y, bz0), (-bhw, y, bz0 + 0.18), (bhw, y, bz0 + 0.18), (-bhw, y, bz1), (bhw, y, bz1)]
    parts['bumper_front'] = trimesh.convex.convex_hull(np.array(pts))
    parts['bullbar'] = tube([[x, y, bz0 - 0.03] for x, y in lm['bullbar']], 0.032)
    (rz0, rz1), (ry0, ry1) = lm['rear_bumper_zz'], lm['rear_bumper_y']; rhw = hwz(rz0 - 0.2) - 0.02
    parts['bumper_rear'] = trimesh.util.concatenate([box([-rhw, ry0, rz0 - 0.005], [rhw, ry1, rz1]), box([-0.35, ry0 + 0.02, rz1 - 0.01], [0.35, ry0 + 0.06, rz1 + 0.05])])
    for zc, Ra, ax in ((w['front_z'], lm['arch_r_front'], 'F'), (w['rear_z'], lm['arch_r_rear'], 'R')):
        hx = hwz(zc) - 0.03; ang = np.linspace(np.deg2rad(4), np.deg2rad(176), 40)
        for sg, nm in ((-1, 'L'), (1, 'R')):
            path = np.c_[np.full(len(ang), sg * hx), w['axle_y'] + Ra * np.sin(ang), zc + Ra * np.cos(ang)]
            nout = np.c_[np.zeros(len(ang)), np.sin(ang), np.cos(ang)]
            parts[f'flare_{ax}{nm}'] = sweep_rect(path, nout, 0.12, sg * 0.035)
    (mz0, mz1), (my0, my1), (mx0, mx1) = lm['mirror_z'], lm['mirror_y'], lm['mirror_x']
    hwm = max(float(np.max(np.abs(body.vertices[(np.abs(body.vertices[:, 2] - z) < 0.02) & (body.vertices[:, 1] > my0 - 0.05) & (body.vertices[:, 1] < my1 + 0.05), 0])))
              for z in np.linspace(mz0, mz1, 5) if ((np.abs(body.vertices[:, 2] - z) < 0.02) & (body.vertices[:, 1] > my0 - 0.05)).any())
    if mx0 < hwm + 0.05: mx1 += hwm + 0.05 - mx0; mx0 = hwm + 0.05   # tow-mirror head stands clear of the door glass
    for sg, nm in ((-1, 'L'), (1, 'R')):
        xa, xb = sorted((sg * mx0, sg * mx1))
        head = box([xa, my0, mz0], [xb, my1, mz1])
        glass = box([xa + 0.012, my0 + 0.02, mz1 - 0.002], [xb - 0.012, my1 - 0.02, mz1 + 0.004])
        xd = sg * (xtz((mz0 + mz1) / 2) - 0.02); xm = sg * (mx0 + 0.02)
        arms = [tube([[xd, my0 + dy, (mz0 + mz1) / 2], [xm, my0 + dy, (mz0 + mz1) / 2]], 0.014, 10) for dy in (0.04, (my1 - my0) - 0.05)]
        parts[f'mirror_{nm}'] = trimesh.util.concatenate([head] + arms)
        parts[f'mirror_glass_{nm}'] = glass
    zr = lm['roof_front'][0] + 0.06; yr = topz(zr)
    parts['roof_lights'] = trimesh.util.concatenate([box([x - 0.03, yr - 0.01, zr - 0.02], [x + 0.03, yr + 0.035, zr + 0.025]) for x in lm['roof_lights_x']])
    (sz0, sz1), sy = lm['step_z'], lm['step_y']
    for sg, nm in ((-1, 'L'), (1, 'R')):
        hx = hwz((sz0 + sz1) / 2)
        parts[f'step_{nm}'] = box([min(sg * (hx - 0.12), sg * (hx + 0.06)), sy - 0.03, sz0], [max(sg * (hx - 0.12), sg * (hx + 0.06)), sy + 0.015, sz1])
        hs = []
        for zh in lm['handles_z']:
            ys_, xs_ = _side_x(body, zh); x_on = sg * (np.interp(lm['handle_y'], ys_, xs_) + 0.004)
            hs.append(box([min(x_on, x_on + sg * 0.02), lm['handle_y'] - 0.018, zh - 0.09], [max(x_on, x_on + sg * 0.02), lm['handle_y'] + 0.018, zh + 0.09]))
        parts[f'handles_{nm}'] = trimesh.util.concatenate(hs)
    zt = zs[-1]; (ty0, ty1) = lm['taillamp_y']
    for sg, nm in ((-1, 'L'), (1, 'R')):
        hx = hwz(zt - 0.1)
        parts[f'taillamp_{nm}'] = box([min(sg * (hx - 0.14), sg * (hx + 0.005)), ty0, zt - 0.05], [max(sg * (hx - 0.14), sg * (hx + 0.005)), ty1, zt + 0.015])
    return body, labels, parts, zf


def _side_x(body, z):
    """Outer half-width of the body section at station z, as (heights, half-widths) for interpolation."""
    s = body.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    P = s.vertices[s.vertices[:, 0] > 0]; o = np.argsort(P[:, 1])
    ys = np.round(P[o, 1], 2); xs = P[o, 0]
    u = np.unique(ys); return u, np.array([xs[ys == y].max() for y in u])


# ------------------------------------------------------------------ dually wheels
def dually_rim(rim_r, width, kind):
    """Black dually wheel. kind 'front': face near the outboard lip with a hub pilot and 8 lug nuts;
    'rear_out': deep dish (face 0.12 m inboard), 'rear_in': mounted reversed. 8 hand holes, axis along X."""
    face_x = {'front': -width * 0.36, 'rear_out': -width * 0.36 + 0.12, 'rear_in': -width * 0.36}[kind]
    barrel = cyl_x(rim_r, -width * 0.45, width * 0.45, 0, 0, 64)
    barrel = trimesh.Trimesh(barrel.vertices, barrel.faces[np.abs(barrel.face_normals[:, 0]) < 0.5])
    face = cyl_x(rim_r * 0.98, face_x - 0.012, face_x + 0.012, 0, 0, 64)
    holes = [cyl_x(rim_r * 0.13, face_x - 0.05, face_x + 0.05, rim_r * 0.62 * np.cos(a), rim_r * 0.62 * np.sin(a), 24) for a in np.arange(8) * np.pi / 4 + np.pi / 8]
    face = face.difference(trimesh.util.concatenate(holes), engine=BOOL)
    lip = cyl_x(rim_r * 1.04, -width * 0.47, -width * 0.43, 0, 0, 64)
    g = [barrel, face, lip]
    if kind == 'rear_out':
        cone = trimesh.creation.cone(radius=rim_r, height=0.12, sections=64); cone = trimesh.Trimesh(cone.vertices, cone.faces[cone.vertices[cone.faces][:, :, 2].max(1) > 1e-6])
        cone.apply_transform(T.rotation_matrix(np.pi / 2, [0, 1, 0])); cone.apply_translation([-width * 0.43, 0, 0]); g.append(cone)
    hub_len = 0.11 if kind == 'front' else 0.05
    hub = [cyl_x(rim_r * 0.30, face_x - hub_len, face_x, 0, 0, 32)]
    lugs = [cyl_x(0.016, face_x - 0.03, face_x, rim_r * 0.40 * np.cos(a), rim_r * 0.40 * np.sin(a), 6) for a in np.arange(8) * np.pi / 4]
    return trimesh.util.concatenate(g), trimesh.util.concatenate(hub + lugs)


def build_wheels(w, hwz, lm):
    R = w['radius']; rim_r = min(0.254, R * 0.52); out = {}
    for axle, zc, n, tw in (('F', w['front_z'], 1, 0.32), ('R', w['rear_z'], 2, 0.27)):
        hx = hwz(zc) - 0.05
        for side, sg in (('L', -1), ('R', 1)):
            ts, rs, hs = [], [], []
            for k in range(n):
                t, _ = tyre_and_rim(R, tw, rim_r)
                kind = 'front' if axle == 'F' else ('rear_out' if k == 0 else 'rear_in')
                r, h = dually_rim(rim_r, tw, kind)
                if k > 0:
                    for g in (t, r, h): g.apply_transform(T.reflection_matrix([0, 0, 0], [1, 0, 0])); g.invert()
                xc = hx - tw / 2 - k * (tw + 0.035)
                for g in (t, r, h):
                    if sg > 0: g.apply_transform(T.reflection_matrix([0, 0, 0], [1, 0, 0])); g.invert()
                    g.apply_translation([sg * xc, R, zc])
                ts.append(t); rs.append(r); hs.append(h)
            out[f'tyre_{axle}{side}'] = trimesh.util.concatenate(ts)
            out[f'rim_{axle}{side}'] = trimesh.util.concatenate(rs)
            out[f'hub_{axle}{side}'] = trimesh.util.concatenate(hs)
    return out


# ------------------------------------------------------------------ panels
def split_panels(body, labels):
    parts = {}
    for n in sorted(set(labels)):
        f = np.nonzero(labels == n)[0]; parts[n] = body.submesh([f], append=True)
    for n in ('cab_glass', 'cap_glass', 'windshield'):            # glass sits 12 mm inside its opening
        if n in parts: p = parts[n].copy(); p.vertices -= p.vertex_normals * 0.012; parts[n] = p
    return parts


CLASS = {'hood_louvres': 'trim', 'hood_scoop': 'paint', 'grille_surround': 'grille', 'grille_mesh': 'mesh', 'grille_bars': 'grille',
         'badge__emblem__badge': 'badge', 'headlamp_L': 'trim', 'headlamp_R': 'trim', 'bullbar': 'steel', 'roof_lights': 'amber', 'wheel_wells': 'trim', 'underbody': 'steel', 'front_fascia': 'trim',
         'bumper_front': 'steel', 'bumper_rear': 'steel', 'cab_glass': 'glass', 'cap_glass': 'glass', 'windshield': 'glass'}


def part_class(n):
    if n in CLASS: return CLASS[n]
    for pre, c in (('tyre', 'rubber'), ('rim', 'rim'), ('hub', 'hub'), ('flare', 'trim'), ('mirror_glass', 'chrome'), ('mirror', 'trim'),
                   ('headlamp_lens', 'lens'), ('headlamp_reflector', 'chrome'), ('headlamp', 'trim'), ('drl', 'drl'), ('marker', 'amber'), ('step', 'trim'),
                   ('handles', 'trim'), ('taillamp', 'red')):
        if n.startswith(pre): return c
    return 'paint'


def export(parts, path):
    sc = trimesh.Scene()
    for n, p in sorted(parts.items()):
        col, met, rough = MATS[part_class(n)]
        p = p.copy(); p.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=part_class(n), baseColorFactor=col, metallicFactor=met, roughnessFactor=rough,
            alphaMode='BLEND' if col[3] < 1 else 'OPAQUE', emissiveFactor=[0.9, 0.92, 0.95] if part_class(n) == 'drl' else None))
        sc.add_geometry(p, node_name=n, geom_name=n)
    sc.export(path)


def landmarks(cfg, side, front, seams_z):
    """Convert the config's pixel landmarks (marked on the reference views; estimated) to metres. Heights of front-view
    features come from two anchors shared with the side view (hood front edge, bumper top): the sheet's front view has
    perspective and does not share the side view's vertical scale."""
    P = cfg['landmarks_px']; sp = lambda c, r: side_px(side, c, r)
    (fa, sa), (fb, sb) = P['front_row_anchors']
    ya, yb = sp(0, sa)[1], sp(0, sb)[1]
    fy = lambda r: yb + (fb - r) * (ya - yb) / (fb - fa)
    fx = lambda c: abs(front_px(front, c, 0)[0])
    sym = lambda a, b: (fx(a) + fx(b)) / 2
    cx = front['to_px'](0, 0)[0]; mirror_c = lambda c: 2 * cx - c
    lm = {}
    gx0, gy0, gx1, gy1 = P['grille_open_front']; lm['grille_open'] = [0, fy(gy1), sym(gx0, gx1), fy(gy0)]
    gx0, gy0, gx1, gy1 = P['grille_outer_front']; lm['grille_outer'] = [0, fy(gy1), sym(gx0, gx1), fy(gy0)]
    lm['grille_bars_y'] = [fy(r) for r in P['grille_bars_row_front']]
    c, r = P['badge_centre_front']; lm['badge_c'] = [0.0, fy(r)]; bw, bh = P['badge_size_px_front']; lm['badge_wh'] = [bw * front['sx'], bh * (ya - yb) / (fb - fa)]
    a0, r0, a1, r1 = P['headlamp_front']; lm['headlamp'] = [sym(a1, mirror_c(a1)), fy(r1), sym(a0, mirror_c(a0)), fy(r0)]
    lm['bullbar'] = [((cx - c) * front['sx'], fy(r)) for c, r in P['bullbar_front']]
    lm['roof_lights_x'] = [(cx - c) * front['sx'] for c in P['roof_lights_cols_front']]
    (a, b), (r0, r1) = P['mirror_cols_front'], P['mirror_rows_front']
    lm['mirror_x'] = [(fx(a[1]) + fx(b[0])) / 2, (fx(a[0]) + fx(b[1])) / 2]; lm['mirror_y'] = [fy(r1), fy(r0)]
    lm['mirror_z'] = [sp(c, 0)[0] for c in P['mirror_cols_side']]
    lm['cowl'] = list(sp(*P['cowl_side'])); lm['roof_front'] = list(sp(*P['roof_front_side']))
    lm['belt_y'] = sp(0, P['beltline_row_side'])[1]
    ay = side['wheels']['axle_y']
    lm['arch_r_front'] = sp(0, P['arch_top_row_side'][0])[1] - ay; lm['arch_r_rear'] = sp(0, P['arch_top_row_side'][1])[1] - ay
    lm['cap_window_z'] = [sp(c, 0)[0] for c in P['cap_window_cols_side']]; lm['cap_window_y'] = sorted(sp(0, r)[1] for r in P['cap_window_rows_side'])
    lm['taillamp_y'] = sorted(sp(0, r)[1] for r in P['taillamp_rows_side'])
    lm['rear_bumper_z'] = sp(P['rear_bumper_cols_side'][0], 0)[0]
    lm['rear_bumper_zz'] = [sp(c, 0)[0] for c in P['rear_bumper_cols_side']]; lm['rear_bumper_y'] = sorted(sp(0, r)[1] for r in P['rear_bumper_rows_side'])
    lm['front_bumper_z'] = [sp(c, 0)[0] for c in P['front_bumper_cols_side']]; lm['front_bumper_y'] = sorted(sp(0, r)[1] for r in P['front_bumper_rows_side'])
    lm['bumper_top_y'] = lm['front_bumper_y'][1]
    lm['front_bumper_hw'] = sym(*P['front_bumper_cols_front'])
    lm['step_z'] = [sp(c, 0)[0] for c in P['step_cols_side']]; lm['step_y'] = sp(0, P['step_row_side'])[1]
    lm['handles_z'] = [sp(c, 0)[0] for c in P['handle_cols_side']]; lm['handle_y'] = sp(0, P['handle_row_side'])[1]
    lm['seams'] = list(seams_z)
    lm['station_z'] = list(seams_z) + [lm['cowl'][0], lm['roof_front'][0]]
    # corrections fitted against real photographs (recon/fit_landmarks.py); provenance and values live in the config
    c = cfg.get('corrections', {}).get('values', {})
    for k in ('grille_open', 'grille_outer'):
        lm[k][3] += c.get('grille_top_dy_m', 0); lm[k][1] += c.get('grille_bottom_dy_m', 0); lm[k][2] *= c.get('grille_hw_scale', 1)
    lm['headlamp'][2] += c.get('headlamp_outer_dx_m', 0); lm['headlamp'][3] += c.get('headlamp_top_dy_m', 0); lm['headlamp'][1] += c.get('headlamp_bottom_dy_m', 0)
    lm['headlamp'][0] = max(lm['headlamp'][0], lm['grille_outer'][2] + 0.02)          # lamp never overlaps the grille surround
    lm['hood_nose_drop'] = c.get('hood_nose_drop_m', 0)
    lm['fair_sigma'] = cfg.get('surface', {}).get('fair_sigma', 0); lm['profile_sigma'] = cfg.get('surface', {}).get('profile_sigma', 5)
    return lm


def run(cfg, out):
    os.makedirs(out, exist_ok=True); refs = cfg['refs']; spec = cfg['spec']
    R = {'method': 'lofted symmetric body from the reference views + boolean-cut detail (manifold3d) + modelled components', 'config': cfg}
    side = side_view(refs['left'], spec['wheelbase_m']['value']); plan = plan_view(refs['top'], side['L'])
    w = side['wheels']
    from hull_recon import width_at
    halfw = lambda zc: width_at(plan, zc - 0.5, zc + 0.5) / 2
    front = end_view(refs['front'], side['H'], 2 * halfw(w['front_z'])); rear = end_view(refs['rear'], side['H'], 2 * halfw(w['rear_z']), mirror=True)
    seams, sinfo = seam_fractions(refs['left'], side['wf'])
    zseam = sorted(-side['L'] / 2 + u * side['L'] for u, _ in seams)[:3]
    if len(zseam) < 3: raise RuntimeError(f'expected three door/cab seams in the side view, found {len(zseam)}')
    lm = landmarks(cfg, side, front, zseam)
    z_split = zseam[-1]
    body, labels, zs, meta = build_body(side, plan, front, rear, z_split, lm)
    R['body'] = {'stations': len(zs), 'station_m': DZ, 'watertight_before_cuts': bool(body.is_watertight), 'symmetric': 'by construction (sections mirrored about x = 0)'}
    body, labels, det, zf = details(body, labels, meta, side, lm)
    R['body']['watertight_after_cuts'] = bool(body.is_watertight)
    parts = split_panels(body, labels)
    parts.update(det)
    hwz = lambda z: float(np.interp(z, zs, [m['hw'] for m in meta]))
    parts.update(build_wheels(w, hwz, lm))
    for n in list(parts):                                            # panel gaps as geometry on painted panels
        if part_class(n) == 'paint' and n != 'hood_scoop': parts[n] = shut_lines(parts[n], 0.006)
    R['scale'] = {'length_m': {'value': round(float(max(p.bounds[1][2] for p in parts.values()) - min(p.bounds[0][2] for p in parts.values())), 3), 'confidence': 'medium', 'basis': f"published wheelbase {spec['wheelbase_m']['value']} m between the photo wheel centres"},
                  'height_m': {'value': round(side['H'], 3), 'confidence': 'medium', 'basis': 'side view at the same scale'},
                  'width_front_axle_m': {'value': round(2 * halfw(w['front_z']), 3), 'confidence': 'medium', 'basis': 'plan view at the length scale'},
                  'width_rear_axle_m': {'value': round(2 * halfw(w['rear_z']), 3), 'confidence': 'medium', 'basis': f"plan view at the length scale; published body width {spec['check_width_m']['value']} m"},
                  'tyre_diameter_m': {'value': round(2 * w['radius'], 3), 'confidence': 'medium', 'basis': 'front axle height in the side view'},
                  'arch_radius_m': {'value': [round(lm['arch_r_front'], 3), round(lm['arch_r_rear'], 3)], 'confidence': 'low', 'basis': 'arch-opening top marked on the side view (estimated)'}}
    R['landmarks_m'] = {k: (np.round(np.asarray(v, float), 3).tolist() if not isinstance(v, (float, int)) else round(float(v), 3)) for k, v in lm.items()}
    R['seams_z'] = [round(float(s), 3) for s in zseam]
    export(parts, f'{out}/f350_loft_parts.glb')
    R['parts'] = {n: {'id': f"{cfg['asset']}:{n}", 'faces': int(len(p.faces)), 'hash': part_hash(p), 'class': part_class(n)} for n, p in sorted(parts.items())}
    R['symmetry_mm'] = round(float(symmetry_error(trimesh.util.concatenate([p for n, p in parts.items() if not n.startswith(('tyre', 'rim', 'hub'))])) * 1000), 2)
    parts2, er = edit_fender(parts, 'fender_FL', (w['front_z'], w['axle_y']), lm['arch_r_front'], cfg['edit']['flare_m'])
    er['other_parts_unchanged'] = all(part_hash(parts2[n]) == part_hash(parts[n]) for n in parts if n != 'fender_FL')
    er['hash_before'] = part_hash(parts['fender_FL']); er['hash_after'] = part_hash(parts2['fender_FL'])
    R['edit'] = er
    export(parts2, f'{out}/f350_loft_parts_flare.glb')
    R['uncertain'] = ['grille, headlamp, bumper, mirror, window, arch-opening and running-board positions are landmarks marked by eye on the reference sheet (estimated), not detected',
                      'front-view feature heights are tied to the side view by two anchors (hood front edge, bumper top) because the sheet front view has perspective',
                      'the reference views are an AI-generated sheet; the owner photo (20241127) is used only for the real-photo check',
                      'wheel wells, underbody and the inner dual wheels are not visible in any view: generic',
                      'rim design is a generic 8-hole dually wheel; tyre widths front 0.32 m / rear 0.27 m are assumed',
                      'hood scoop and louvre sizes and positions are estimated from the owner photo and the sheet']
    json.dump(R, open(f'{out}/loft_report.json', 'w'), indent=1, default=float)
    return R, parts, side


def symmetry_error(m, n=4000):
    """Mean distance from each sampled surface point's mirror image to the surface."""
    P = m.sample(n, seed=1) if 'seed' in trimesh.sample.sample_surface.__code__.co_varnames else m.sample(n)
    Q = P * [-1, 1, 1]; _, d, _ = trimesh.proximity.closest_point(m, Q); return float(np.mean(d))


if __name__ == '__main__':
    cfg = json.load(open(sys.argv[1])); R, parts, _ = run(cfg, sys.argv[2])
    print(json.dumps({k: R[k] for k in ('body', 'seams_z', 'symmetry_mm', 'edit')}, indent=1, default=float)); print(len(parts), 'components:', sorted(parts))
