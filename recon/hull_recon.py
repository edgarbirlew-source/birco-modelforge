"""Photo-first vehicle reconstruction (CPU, no AI service): shape from the reference silhouettes, metric scale from the
published wheelbase, parametric wheels, photo-projected texture, automatic part split.

Why: the AI guide meshes (TRELLIS / Hunyuan) came back dented ("melted plastic") with wrong wheels and front end. A
visual hull carved from the orthographic reference views has, by construction, the exact outline of every view, flat
panels where the truck is flat and crisp edges, and no dents. What it cannot recover are concavities no view shows
(those are listed in the report as uncertain), so wheels, wells and the underbody are rebuilt parametrically.

Frame: metres, Y up, ground y=0, front of the vehicle toward -Z, driver side -X.
Run: python recon/hull_recon.py config.json out_dir
"""
import json, os, sys
import numpy as np, trimesh, cv2
from scipy import ndimage
from skimage import measure
sys.path.insert(0, os.path.dirname(__file__))
from ref_masks import silhouette
from vehicle_recon import wheel_fraction, seam_fractions, segment, part_hash, shut_lines, PART_CLASS, MATS, edit_fender, compare

VOX = 0.025


def sil(path):
    """Reference silhouette with thin structures (antenna, mirror arms' halo, exhaust tip) opened away so the
    bounding box used for scaling is the body's."""
    m, _, img = silhouette(path)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mo = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, k) > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(mo.astype(np.uint8))
    mo = ndimage.binary_fill_holes(lab == (1 + np.argmax(st[1:, cv2.CC_STAT_AREA])))
    ys, xs = np.nonzero(mo)
    return mo, (xs.min(), ys.min(), xs.max(), ys.max()), img


# ------------------------------------------------------------------ metric reference views
def side_view(path, wb_m):
    """Driver-side view: wheels (Hough) fix the length scale from the published wheelbase."""
    m, (x0, y0, x1, y1), img = sil(path)
    wf = wheel_fraction(path)
    c = np.array(wf['px'])
    s = wb_m / abs(c[1, 0] - c[0, 0])                         # metres per pixel from the wheel centres
    L = (x1 - x0) * s; H = (y1 - y0) * s
    # tyre radius = axle height of the front wheel (a tyre stands on the ground); the rear Hough circle is biased by
    # the dual wheel and its shadow, so only its horizontal position is used
    R = float((y1 - c[0, 1]) * s)
    wheels = {'front_z': float(-L / 2 + (c[0, 0] - x0) * s), 'rear_z': float(-L / 2 + (c[1, 0] - x0) * s), 'radius': R, 'axle_y': R}
    to_px = lambda z, y: (x0 + (z + L / 2) / s, y1 - y / s)
    return {'mask': m, 'img': img, 'bbox': (x0, y0, x1, y1), 's': s, 'L': L, 'H': H, 'wheels': wheels, 'wf': wf, 'to_px': to_px}


def lookup(mask, cols, rows):
    """Sample a boolean mask at float pixel coords (outside = False)."""
    h, w = mask.shape; c = np.round(cols).astype(int); r = np.round(rows).astype(int)
    ok = (c >= 0) & (c < w) & (r >= 0) & (r < h)
    out = np.zeros(np.broadcast(cols, rows).shape, bool)
    out[ok] = mask[r[ok], c[ok]]
    return out


def plan_view(path, L, driver_bottom=True):
    """Top view: length scale from the side view (orthographic sheet: plan widths come out metric)."""
    m, (x0, y0, x1, y1), img = sil(path)
    s = L / (x1 - x0); cy = (y0 + y1) / 2
    sign = 1 if driver_bottom else -1                        # nose to the image left -> the driver side is image bottom
    to_px = lambda z, x: (x0 + (z + L / 2) / s, cy - sign * x / s)
    return {'mask': m, 'img': img, 'bbox': (x0, y0, x1, y1), 's': s, 'to_px': to_px}


def width_at(plan, z0, z1):
    zs = np.linspace(z0, z1, 40); out = []
    for z in zs:
        col = int(round(plan['to_px'](z, 0)[0])); ys = np.nonzero(plan['mask'][:, col])[0]
        if len(ys): out.append((ys.max() - ys.min()) * plan['s'])
    return float(np.max(out)) if out else None


def end_view(path, H, target_w, at_frac=0.30, mirror=False):
    """Front or rear view. Vertical scale from the side-view height; horizontal scale so that the width at at_frac of
    the height equals the plan-view width over that axle (the photos have perspective; the plan view does not)."""
    m, (x0, y0, x1, y1), img = sil(path)
    sy = H / (y1 - y0)
    row = int(round(y1 - at_frac * (y1 - y0))); xs = np.nonzero(m[row])[0]
    sx = target_w / (xs.max() - xs.min())
    band = m[int(y1 - 0.6 * (y1 - y0)):int(y1 - 0.3 * (y1 - y0))]
    cx = np.nonzero(band.any(0))[0]; cx = (cx.min() + cx.max()) / 2       # body centre (ignores exhaust, antenna)
    sign = -1 if not mirror else 1                           # front: driver side (-X) on image right
    to_px = lambda x, y: (cx + sign * x / sx, y1 - y / sy)
    return {'mask': m, 'img': img, 'bbox': (x0, y0, x1, y1), 'sx': sx, 'sy': sy, 'to_px': to_px, 'scale_note': f'width at {at_frac:.2f} H set to plan width {target_w:.3f} m'}


# ------------------------------------------------------------------ carving
def body_bottom(side, zs):
    """Lowest body point per z from the side view, with the tyres removed (interpolated across each wheel)."""
    m = side['mask']; w = side['wheels']; R = w['radius']
    bot = np.full(len(zs), np.nan)
    for i, z in enumerate(zs):
        col = int(round(side['to_px'](z, 0)[0]))
        if 0 <= col < m.shape[1] and m[:, col].any(): bot[i] = (side['bbox'][3] - np.nonzero(m[:, col])[0].max()) * side['s']
    inwheel = np.zeros(len(zs), bool)
    for zc in (w['front_z'], w['rear_z']): inwheel |= np.abs(zs - zc) < R * 1.12
    bot[inwheel] = np.nan
    ok = np.isfinite(bot)
    bot = np.interp(zs, zs[ok], bot[ok])
    return np.maximum(bot, 0.12)                             # never closer than 12 cm to the ground (shadows)


def sdf2d(mask, blur=1.5):
    """Signed distance in pixels (positive inside) of a silhouette whose pixel staircase has been smoothed away."""
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), blur) > 0.5
    return ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m)


def sample(field, cols, rows):
    return ndimage.map_coordinates(field, [rows.ravel(), cols.ravel()], order=1, mode='nearest').reshape(np.shape(cols))


def carve(side, plan, front, rear, halfw_plan, z_split):
    """Visual hull as an implicit surface: the intersection of the views' extruded silhouettes, each a 2-D signed
    distance field in metres (sub-voxel accurate, no staircase), plus the body bottom and wheel-well cavities."""
    L, H = side['L'], side['H']
    xs = np.arange(-1.6, 1.6, VOX) + VOX / 2; ys = np.arange(-0.05, H + 0.1, VOX) + VOX / 2; zs = np.arange(-L / 2 - 0.1, L / 2 + 0.1, VOX) + VOX / 2
    Z, Y = np.meshgrid(zs, ys, indexing='ij'); c, r = side['to_px'](Z, Y); S = sample(sdf2d(side['mask']), c, r) * side['s']          # (z, y)
    Zt, Xt = np.meshgrid(zs, xs, indexing='ij'); c, r = plan['to_px'](Zt, Xt); T = sample(sdf2d(plan['mask']), c, r) * plan['s']     # (z, x)
    Xf, Yf = np.meshgrid(xs, ys, indexing='ij')
    c, r = front['to_px'](Xf, Yf); Ff = sample(sdf2d(front['mask']), c, r) * front['sx']
    c, r = rear['to_px'](Xf, Yf); Fr = sample(sdf2d(rear['mask']), c, r) * rear['sx']
    # the front photo governs the cab and everything ahead of it, the rear photo the bed/cap (blend over 0.3 m)
    wz = np.clip((zs - z_split) / 0.3 + 0.5, 0, 1)
    F = Ff[:, :, None] * (1 - wz) + Fr[:, :, None] * wz                                                       # (x, y, z)
    f = np.minimum(np.minimum(F, S.T[None, :, :]), T.T[:, None, :])
    bb = body_bottom(side, zs)
    f = np.minimum(f, ys[None, :, None] - bb[None, None, :])
    w = side['wheels']; R = w['radius']
    for zc in (w['front_z'], w['rear_z']):
        d = np.hypot(zs[None, None, :] - zc, ys[None, :, None] - w['axle_y'])
        cav = np.minimum(R * 1.09 - d, np.abs(xs)[:, None, None] - (halfw_plan(zc) - 0.42))
        f = np.minimum(f, -cav)
    return f, (xs, ys, zs), bb


def to_mesh(occ, grid, target_faces=140000, sigma=0.6):
    xs, ys, zs = grid
    f = ndimage.gaussian_filter(occ.astype(np.float32), sigma)          # occ is the signed field (metres)
    f = np.pad(f, 1, constant_values=-1)
    v, faces, _, _ = measure.marching_cubes(f, 0.0)
    v = (v - 1) * VOX + np.array([xs[0], ys[0], zs[0]])
    m = trimesh.Trimesh(v, faces[:, ::-1], process=True)
    if len(m.faces) > target_faces:
        import fast_simplification
        vv, ff = fast_simplification.simplify(m.vertices, m.faces, 1 - target_faces / len(m.faces))
        m = trimesh.Trimesh(vv, ff, process=True)
    trimesh.smoothing.filter_taubin(m, iterations=4)
    m.fix_normals()
    keep = m.split(only_watertight=False); m = max(keep, key=lambda p: len(p.faces))   # drop floating specks
    return m


# ------------------------------------------------------------------ parametric wheels
def tyre_and_rim(R, width, rim_r, lugs=28, segs=96):
    """Tyre with an all-terrain lug band and a rim with 14 spokes. Axis along X, centred at the origin."""
    # tyre: revolve a rounded-square section, then push tread blocks out on the crown
    sw = width / 2; sh = R - rim_r; rr_ = min(0.05, sh * 0.3)
    prof = [(rim_r, -sw * 0.82), (rim_r + sh * 0.5, -sw * 0.97), (R - rr_, -sw), (R - rr_ * 0.25, -sw * 0.9), (R, -sw * 0.72),
            (R, sw * 0.72), (R - rr_ * 0.25, sw * 0.9), (R - rr_, sw), (rim_r + sh * 0.5, sw * 0.97), (rim_r, sw * 0.82)]
    ang = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    P = np.array(prof); nr = len(P)
    V = []; F = []
    for k, a in enumerate(ang):
        for j, (r, x) in enumerate(P):
            crown = abs(x) < sw * 0.8 and r > R - 1e-6
            lug = 0.0
            if crown:
                blk = (np.floor(a / (2 * np.pi / lugs)) + (x > 0)) % 2
                lug = 0.014 * blk
            rr = r + lug
            V.append((x, rr * np.cos(a), rr * np.sin(a)))
    V = np.array(V)
    for k in range(segs):
        for j in range(nr - 1):
            a = k * nr + j; b = ((k + 1) % segs) * nr + j
            F += [(a, b, b + 1), (a, b + 1, a + 1)]
    tyre = trimesh.Trimesh(V, np.array(F), process=True)
    # rim: dished cylinder + face disc + spokes + centre cap
    barrel = trimesh.creation.cylinder(radius=rim_r, height=width * 0.9, sections=64); barrel.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    barrel = trimesh.Trimesh(barrel.vertices, barrel.faces[np.abs(barrel.face_normals[:, 0]) < 0.5])   # open tube
    hub = trimesh.creation.cylinder(radius=rim_r * 0.22, height=0.05, sections=32); hub.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    hub.apply_translation([-width * 0.38, 0, 0])
    lip = trimesh.creation.annulus(r_min=rim_r * 0.9, r_max=rim_r * 1.02, height=0.02, sections=64); lip.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    lip.apply_translation([-width * 0.42, 0, 0])
    spokes = []
    for i in range(14):
        sp = trimesh.creation.box([0.035, rim_r * 0.72, 0.03]); sp.apply_translation([0, rim_r * 0.55, 0])
        sp.apply_transform(trimesh.transformations.rotation_matrix(2 * np.pi * i / 14, [1, 0, 0])); sp.apply_translation([-width * 0.36, 0, 0])
        spokes.append(sp)
    rim = trimesh.util.concatenate([barrel, hub, lip] + spokes)
    return tyre, rim


def build_wheels(w, halfw_plan):
    """Front: one tyre per side. Rear (DRW): two tyres per side. Outer tyre faces sit just inside the plan width."""
    R = w['radius']; rim_r = min(0.254, R * 0.52)            # 20 in rim if it fits (aftermarket, from the photo look)
    out = {}
    for axle, zc, n, tw in (('F', w['front_z'], 1, 0.32), ('R', w['rear_z'], 2, 0.27)):
        hw = halfw_plan(zc) - 0.03
        for side, sg in (('L', -1), ('R', 1)):
            ts, rs = [], []
            for k in range(n):
                t, r = tyre_and_rim(R, tw, rim_r)
                xc = hw - tw / 2 - k * (tw + 0.03)
                if sg > 0: t.apply_transform(trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0])); r.apply_transform(trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0])); t.invert(); r.invert()
                if k > 0:                                   # inner dual: rim faces inward, mirror it
                    t.apply_transform(trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0])); r.apply_transform(trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0])); t.invert(); r.invert()
                for g in (t, r): g.apply_translation([sg * xc, R, zc])
                ts.append(t); rs.append(r)
            out[f'tyre_{axle}{side}'] = trimesh.util.concatenate(ts)
            out[f'rim_{axle}{side}'] = trimesh.util.concatenate(rs)
    return out


# ------------------------------------------------------------------ photo texture (projective, per face best view)
VIEW_DIRS = {'left': np.array([-1, 0, 0]), 'right': np.array([1, 0, 0]), 'front': np.array([0, 0, -1]), 'rear': np.array([0, 0, 1]), 'top': np.array([0, 1, 0])}


def make_atlas(views):
    imgs = [cv2.cvtColor(views[k]['img'], cv2.COLOR_BGR2RGB) for k in VIEW_DIRS]
    Hm = max(i.shape[0] for i in imgs); Wt = sum(i.shape[1] for i in imgs)
    atlas = np.full((Hm, Wt, 3), 20, np.uint8); offs = {}; x = 0
    for k, im in zip(VIEW_DIRS, imgs):
        atlas[:im.shape[0], x:x + im.shape[1]] = im; offs[k] = x; x += im.shape[1]
    return atlas, offs


def view_px(views, k, P):
    if k == 'left': c, r = views['left']['to_px'](P[:, 2], P[:, 1])
    elif k == 'right': c, r = views['right']['to_px'](P[:, 2], P[:, 1])
    elif k == 'front': c, r = views['front']['to_px'](P[:, 0], P[:, 1])
    elif k == 'rear': c, r = views['rear']['to_px'](P[:, 0], P[:, 1])
    else: c, r = views['top']['to_px'](P[:, 2], P[:, 0])
    return np.c_[c, r]


def texture_part(m, views, atlas, offs):
    """Duplicate vertices only where the chosen view changes, then UV = projected pixel in that view's atlas slot."""
    keys = list(VIEW_DIRS)
    # normals averaged over ~12 cm so the chosen view does not flicker on small ripples; sides win ties (they are
    # the sharpest, least foreshortened photos)
    from scipy.spatial import cKDTree
    C = m.triangles_center; N0 = m.face_normals * m.area_faces[:, None]
    nb = cKDTree(C).query_ball_point(C, 0.12)
    N = np.array([N0[i].sum(0) for i in nb]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    fv = np.where(np.abs(N[:, 0]) > 0.35, np.where(N[:, 0] < 0, keys.index('left'), keys.index('right')),
         np.where(N[:, 1] > 0.55, keys.index('top'), np.where(N[:, 2] < 0, keys.index('front'), keys.index('rear'))))
    # a face whose projection falls outside the chosen photo's silhouette would pick up background: fall back to the
    # best-aligned view in which it is inside the vehicle
    ker = np.ones((5, 5), np.uint8)
    inside = np.stack([lookup(cv2.erode(views[k]['mask'].astype(np.uint8), ker) > 0, *view_px(views, k, C).T) for k in keys], 1)
    score = np.stack([N @ VIEW_DIRS[k] for k in keys], 1)
    bad = ~inside[np.arange(len(fv)), fv]
    alt = np.where(inside, score, -9).argmax(1)
    fv = np.where(bad & (np.where(inside, score, -9).max(1) > -0.2), alt, fv)
    key = m.faces * len(keys) + fv[:, None]
    uk, inv = np.unique(key.ravel(), return_inverse=True)
    vid = uk // len(keys); vview = uk % len(keys)
    V = m.vertices[vid]; F = inv.reshape(-1, 3)
    uv = np.zeros((len(V), 2)); Ha, Wa = atlas.shape[:2]
    for i, k in enumerate(keys):
        s = vview == i
        if not s.any(): continue
        px = view_px(views, k, V[s]); h = views[k]['img'].shape[0]
        px[:, 0] = np.clip(px[:, 0], 0, views[k]['img'].shape[1] - 1); px[:, 1] = np.clip(px[:, 1], 0, h - 1)
        uv[s, 0] = (offs[k] + px[:, 0] + 0.5) / Wa; uv[s, 1] = 1 - (px[:, 1] + 0.5) / Ha
    out = trimesh.Trimesh(V, F, process=False)
    return out, uv, {k: int((fv == i).sum()) for i, k in enumerate(keys)}, vid


# ------------------------------------------------------------------ export
def export(parts, path, views, atlas, seam_z=(), embed=True, only=None):
    from PIL import Image
    tex = Image.fromarray(atlas)
    sc = trimesh.Scene(); stats = {}
    for n, p in sorted(parts.items()):
        if n == 'inner_structure' or (only and n not in only): continue
        cls = 'rubber' if n.startswith('tyre') else 'rim' if n.startswith('rim') else PART_CLASS(n)
        p = p.copy(); trimesh.repair.fix_winding(p)
        out = p.triangles_center - [0, 1.0, 0]
        if (np.einsum('ij,ij->i', p.face_normals, out) < 0).mean() > 0.5 and not n.startswith(('tyre', 'rim')): p.invert()
        inset = p.vertices
        if len(seam_z) and cls in ('paint', 'trim'):                 # panel gaps only along the straight cut seams
            sl = shut_lines(p).vertices; on = np.min(np.abs(p.vertices[:, 2:3] - np.array(seam_z)[None]), 1) < 0.004
            inset = np.where(on[:, None], sl, p.vertices)
        if cls in ('rubber', 'rim'):
            col = [0.02, 0.02, 0.02, 1] if cls == 'rubber' else [0.05, 0.05, 0.055, 1]
            p.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=cls, baseColorFactor=col, metallicFactor=0.0 if cls == 'rubber' else 0.6, roughnessFactor=0.92 if cls == 'rubber' else 0.3))
        else:
            p, uv, vs, vid = texture_part(p, views, atlas, OFFS); p.vertices = inset[vid]
            c = MATS[cls]
            p.visual = trimesh.visual.TextureVisuals(uv=uv, material=trimesh.visual.material.PBRMaterial(name=cls, baseColorTexture=tex if embed else None, baseColorFactor=None if embed else [1, 1, 1, 1], metallicFactor=0.0, roughnessFactor=0.5 if cls in ('paint', 'glass') else 0.75))
            stats[n] = vs
        sc.add_geometry(p, node_name=n, geom_name=n)
    sc.export(path)
    return stats


OFFS = None


def run(cfg, out):
    global OFFS
    os.makedirs(out, exist_ok=True); refs = cfg['refs']; spec = cfg['spec']; R = {'method': 'silhouette hull (CPU) + parametric wheels + projected photo texture', 'config': cfg}
    side = side_view(refs['left'], spec['wheelbase_m']['value'])
    plan = plan_view(refs['top'], side['L'])
    w = side['wheels']
    halfw = lambda zc: width_at(plan, zc - 0.5, zc + 0.5) / 2
    front = end_view(refs['front'], side['H'], 2 * halfw(w['front_z']))
    rear = end_view(refs['rear'], side['H'], 2 * halfw(w['rear_z']), mirror=True)
    # passenger side: aligned to the driver-side frame by its body bounding box (same truck, same length and height)
    mr, (rx0, ry0, rx1, ry1), rimg = sil(refs['right']); Lr, Hr = side['L'], side['H']
    right = {'mask': mr, 'img': rimg, 'bbox': (rx0, ry0, rx1, ry1),
             'to_px': lambda z, y: (rx1 - (z + Lr / 2) / Lr * (rx1 - rx0), ry1 - y / Hr * (ry1 - ry0))}
    views = {'left': side, 'right': right, 'front': front, 'rear': rear, 'top': plan}
    R['scale'] = {'length_m': {'value': round(side['L'], 3), 'confidence': 'medium', 'basis': f"published wheelbase {spec['wheelbase_m']['value']} m between the photo wheel centres"},
                  'height_m': {'value': round(side['H'], 3), 'confidence': 'medium', 'basis': 'side view at the same scale (orthographic sheet)'},
                  'width_front_axle_m': {'value': round(2 * halfw(w['front_z']), 3), 'confidence': 'medium', 'basis': 'plan view at the length scale'},
                  'width_rear_axle_m': {'value': round(2 * halfw(w['rear_z']), 3), 'confidence': 'medium', 'basis': f"plan view at the length scale; published body width {spec['check_width_m']['value']} m"},
                  'tyre_diameter_m': {'value': round(2 * w['radius'], 3), 'confidence': 'medium', 'basis': 'front axle height in the side view (aftermarket tyres; not the factory size)'},
                  'front_view': front['scale_note'], 'rear_view': rear['scale_note']}
    seams, sinfo = seam_fractions(refs['left'], side['wf'])
    z_split = -side['L'] / 2 + (seams[-1][0] if len(seams) >= 2 else 0.52) * side['L']
    occ, grid, bb = carve(side, plan, front, rear, halfw, z_split)
    R['carve'] = {'voxel_m': VOX, 'occupied': int((occ > 0).sum()), 'method': 'intersection of per-view signed distance fields', 'body_bottom_m_median': round(float(np.median(bb)), 3)}
    body = to_mesh(occ, grid)
    R['body_mesh'] = {'faces': int(len(body.faces)), 'watertight': bool(body.is_watertight)}
    # parts: reuse the plane segmentation with photo-detected seams (wheels are parametric, not cut from the shell)
    zmin = body.vertices[:, 2].min(); Lb = np.ptp(body.vertices[:, 2])
    wf = dict(side['wf']); wf['front_u'] = (w['front_z'] - zmin) / Lb; wf['rear_u'] = (w['rear_z'] - zmin) / Lb
    parts, lm, conf = segment(body, wf, seams, cfg['part_defaults'], wheels=False, shell_test=False)  # a hull has no hidden inner geometry
    parts.update(build_wheels(w, halfw))
    R['landmarks'] = lm; R['landmark_confidence'] = conf
    atlas, OFFS = make_atlas(views)
    cv2.imwrite(f'{out}/atlas.jpg', cv2.cvtColor(atlas, cv2.COLOR_RGB2BGR))
    zmin_b = body.vertices[:, 2].min()
    seam_z = [zmin_b + lm[k] * Lb for k in ('fender_door_seam_u', 'front_rear_door_seam_u', 'cab_bed_gap_u')]
    R['texture_views_per_part'] = export(parts, f'{out}/f350_hull_parts.glb', views, atlas, seam_z)
    R['parts'] = {n: {'faces': int(len(p.faces)), 'hash': part_hash(p), 'class': ('rubber' if n.startswith('tyre') else 'rim' if n.startswith('rim') else PART_CLASS(n))} for n, p in sorted(parts.items())}
    for n in R['parts']: R['parts'][n]['id'] = f"{cfg['asset']}:{n}"          # stable component id (name-based, run-independent)
    allm = trimesh.util.concatenate([p for n, p in parts.items() if n != 'inner_structure'])
    R['iou_vs_photos'] = compare(allm, refs)
    # component edit: flare the driver-front fender arch; every other component must stay byte-identical
    parts2, er = edit_fender(parts, 'fender_FL', (w['front_z'], w['axle_y']), w['radius'] * 1.09, cfg['edit']['flare_m'])
    er['other_parts_unchanged'] = all(part_hash(parts2[n]) == part_hash(parts[n]) for n in parts if n != 'fender_FL')
    er['hash_before'] = part_hash(parts['fender_FL']); er['hash_after'] = part_hash(parts2['fender_FL'])
    R['edit'] = er
    export(parts2, f'{out}/f350_hull_parts_flare.glb', views, atlas, seam_z)
    # lean copies for the web viewer: UVs kept, the photo atlas shipped once as a separate image
    export(parts, f'{out}/web_hull.glb', views, atlas, seam_z, embed=False)
    export(parts2, f'{out}/web_fender_FL_flare.glb', views, atlas, seam_z, embed=False, only={'fender_FL'})
    R['uncertain'] = ['concave detail no reference view shows (windshield rake vs. hood seam, recessed grille, mirror arms) is flat or filled',
                      'headlamps, grille and badges are photo texture on the correct outline, not modelled relief',
                      'wheel wells and the underbody are generic cavities sized from the tyres, not seen in any view',
                      'rim design is generic (14 spokes); tyre width front 0.32 m / rear duals 0.27 m are assumed',
                      'beltline, hood and bumper heights are proportion defaults, not detected']
    json.dump(R, open(f'{out}/hull_report.json', 'w'), indent=1, default=float)
    return R, parts, views


if __name__ == '__main__':
    cfg = json.load(open(sys.argv[1])); R, parts, views = run(cfg, sys.argv[2])
    print(json.dumps({k: R[k] for k in ('carve', 'body_mesh', 'iou_vs_photos', 'edit')}, indent=1, default=float))
    print(sorted(R['parts']))
