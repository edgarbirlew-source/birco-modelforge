"""MF-KATHY2c/2c2: fit one vehicle's body to all six of Kathy's renderings (step 6 of the GT40 method, outline fit).

Kathy's renderings are near-orthographic, so the body is fitted as an orthographic silhouette hull: a voxel grid in
the vehicle frame is carved by the outline of every view at its fixed camera (fixtures/<id>/cameras.json, written
by recon.kathy.ortho_cameras). G7 rule: the renderings are the authority for proportions.

Cropped edges are open: a voxel that projects past an image edge the vehicle touches (cameras.json cropped_edges),
or into the inset band along that edge, is never carved by that view. Every view is therefore a lower bound there.

Wheels are not part of the body. The wheel openings are cut from the hull (outboard of the wheel inner face only)
and the four wheels are built as separate closed tyre solids from the side-view wheel circles. Track and tyre width
are not visible in any view without crop, so they are ASSUMED (see WHEEL_ASSUMED) and reported as assumed.

Frame (docs/INTEGRATION_CONTRACT.md): metres, Y up, nose -Z, vehicle right +X, origin ground / mid-wheelbase /
centreline.

usage: python -m recon.kathy.hull_fit <vehicle_id> <dir with 01_front.png ... 06_underside.png> <out dir>
Inputs are read only; every file is re-hashed against fixtures/<id>/inputs_manifest.json when it exists.
Outputs: body_hi.ply, body_game.ply, wheels.ply, preview.glb, fit_report.json, evidence_sheet.png.

Registration: the front, rear, top and underside views have no wheel anchor, so each gets a bounded correction
(scale <= 5 %, offset <= 10 px) that maximises the mean reprojection IoU of a coarse hull; side views stay fixed.
"""
import hashlib, json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLOTS = ['01_front', '02_rear', '03_left', '04_right', '05_top', '06_underside']
VOXEL_M = 0.01
SMOOTH_VOX = float(os.environ.get("MF_SMOOTH_VOX", "2.0"))   # edge rounding of the hull, in voxels (sigma)
PADV = 8
GAME_MAX_TRIS = 60000
INSET = 2
REG_SCALE_MAX, REG_PX_MAX = 0.05, 10.0     # registration may move a view at most 5 % in scale and 10 px
# Not visible in any uncropped view: assumed, typical mid-engine supercar values. Change only with a CCC message.
WHEEL_ASSUMED = {'tyre_width_front_m': 0.27, 'tyre_width_rear_m': 0.33, 'tyre_outer_inset_m': 0.03,
                 'arch_clearance': 1.08}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 16), b''):
            h.update(b)
    return h.hexdigest()


def vehicle_mask(im, inset=INSET, thr=30, shadow_from_row=None):
    """Same rule as recon.kathy.ortho_cameras.vehicle_mask, plus interior holes filled (the outline is what counts).

    shadow_from_row: in side views the soft ground shadow under the sills is darker than the background by more
    than `thr`. Below that row (the wheel centres), grey pixels (saturation < 25) brighter than V 120 are background;
    the car's own low parts there (tyres, carbon sills, splitter) are all darker than V 80.
    """
    import cv2
    h, w = im.shape[:2]
    core = im[inset:h - inset, inset:w - inset]
    ring = np.concatenate([core[:3].reshape(-1, 3), core[-3:].reshape(-1, 3), core[:, :3].reshape(-1, 3), core[:, -3:].reshape(-1, 3)])
    bg = np.median(ring, 0)
    m = (np.abs(core.astype(np.int16) - bg).max(2) > thr).astype(np.uint8)
    if shadow_from_row is not None:
        hsv = cv2.cvtColor(np.ascontiguousarray(core), cv2.COLOR_BGR2HSV)
        sh = (hsv[..., 1] < 25) & (hsv[..., 2] > 120)
        sh[:max(0, int(shadow_from_row) - inset)] = False
        m[sh] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    full = np.zeros((h, w), np.uint8)
    full[inset:h - inset, inset:w - inset] = (lab == k)
    ff = np.pad(full, 1)
    cv2.floodFill(ff, None, (0, 0), 1)
    full[ff[1:-1, 1:-1] == 0] = 1
    return full


def centre_line(mask, axis, lo, hi):
    """Median mid-point of the mask across `axis` over the lines lo..hi that do not touch the image edge."""
    mids = []
    for i in range(int(lo), int(hi)):
        line = mask[i] if axis == 1 else mask[:, i]
        nz = np.nonzero(line)[0]
        if len(nz) and nz.min() > INSET + 1 and nz.max() < len(line) - INSET - 2:
            mids.append(0.5 * (nz.min() + nz.max()))
    return float(np.median(mids)) if mids else None


def projector(slot, v, derived):
    """Return f(P[...,3]) -> (u, v) pixel coordinates for this view's fixed orthographic camera.

    Side views use the wheel-centre origin from cameras.json. The other views have no wheels to anchor on, so they
    are registered to the side view: front/rear by the car's top (height incl. wing) and the bbox centre line;
    top/underside by the bbox ends along the length (the underside is cropped at the nose, so its tail anchors it).
    """
    adj = derived.get('register', {}).get(slot, [1.0, 0.0, 0.0])
    s = v['px_per_m'] * adj[0]
    k = adj[3] if len(adj) > 3 else 1.0           # MF-KATHY2e: lateral-only scale (mirror-locked views)
    b = dict(v['bbox_px'])
    r = np.array(v['camera']['image_right'], float)
    up = np.array(v['camera']['image_up'], float)
    if 'origin_px' in v:
        ox, oy = v['origin_px']
        return lambda P: (ox + s * (P @ r), oy - s * (P @ up))
    if slot in ('01_front', '02_rear'):
        cx = derived.get('centre_px', {}).get(slot, 0.5 * (b['x0'] + b['x1']))
        H = derived['height_incl_wing']
        return lambda P: (cx + adj[1] + k * s * (P @ r), b['y0'] + adj[2] + s * (H - P @ up))
    z_nose, z_tail = derived['z_nose'], derived['z_tail']
    cy = derived.get('centre_px', {}).get(slot, 0.5 * (b['y0'] + b['y1']))
    if slot == '05_top':
        u0 = 0.5 * (b['x0'] + b['x1']) - s * 0.5 * (z_nose + z_tail)
    else:
        u0 = b['x1'] - s * z_tail
    return lambda P: (u0 + adj[1] + s * (P @ r), cy + adj[2] - k * s * (P @ up))


LATERAL_INDEX = {'01_front': 1, '02_rear': 1, '05_top': 2, '06_underside': 2}   # register entry that moves a view sideways


def symmetry_axis(im, along, span=20):
    """Pixel line (column for front/rear: along=1; row for top/underside: along=0) about which the rendering's edge
    map is most mirror-symmetric, searched within `span` px of the image middle. The car is left-right symmetric, so
    this is its centre line; it holds even where the outline is cropped (top/underside touch both long edges)."""
    import cv2
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) if im.ndim == 3 else im
    e = cv2.Canny(g, 40, 120).astype(np.float64)
    if along == 1:
        e = e.T
    n = e.shape[0]
    best = (-1.0, n / 2.0)
    for c2 in range(n - 2 * span, n + 2 * span + 1):      # candidate axis c = c2 / 2 (half-pixel steps)
        c = c2 / 2.0
        k = int(min(c, n - 1 - c)) - 2
        r = np.arange(int(np.ceil(c - k)), int(np.floor(c + k)) + 1)
        m = np.round(2 * c - r).astype(int)
        ok = (m >= 0) & (m < n) & (np.abs(2 * c - r - m) < 1e-6)
        if ok.sum() < 10:
            continue
        a, b = e[r[ok]], e[m[ok]]
        den = np.sqrt((a * a).sum() * (b * b).sum())
        sc = float((a * b).sum() / den) if den else 0.0
        if sc > best[0]:
            best = (sc, c)
    return best[1]


def side_extent(v):
    b, ox, s = v['bbox_px'], v['origin_px'][0], v['px_per_m']
    zr = sorted([(b['x0'] - ox) / s * v['camera']['image_right'][2], (b['x1'] - ox) / s * v['camera']['image_right'][2]])
    return zr


def carve(views, masks, derived, vox=VOXEL_M):
    hw = 0.5 * derived['width_incl_mirrors_lower_bound'] + 0.08
    xs = np.arange(-hw, hw + 1e-9, vox)
    ys = np.arange(0.0, derived['height_incl_wing'] + 0.08, vox)
    zs = np.arange(derived['z_nose'] - 0.12, derived['z_tail'] + 0.12, vox)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    P = np.stack([X, Y, Z], -1)
    occ = np.ones(X.shape, bool)
    per_view = {}
    for slot in SLOTS:
        v, m = views[slot], masks[slot]
        h, w = m.shape
        u, vv = projector(slot, v, derived)(P)
        ui, vi = np.round(u).astype(int), np.round(vv).astype(int)
        crop = set(v.get('cropped_edges', []))
        keep = np.zeros(X.shape, bool)
        inside = (ui >= INSET) & (ui < w - INSET) & (vi >= INSET) & (vi < h - INSET)
        keep[inside] = m[vi[inside], ui[inside]] > 0
        for edge, cond in (('left', ui < INSET + 1), ('right', ui >= w - INSET - 1),
                           ('top', vi < INSET + 1), ('bottom', vi >= h - INSET - 1)):
            if edge in crop:
                keep |= cond
        before = occ.sum()
        occ &= keep
        per_view[slot] = int(before - occ.sum())
    return occ, (xs, ys, zs), per_view


def occ_points(occ, grid):
    xs, ys, zs = grid
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    return np.stack([X[occ], Y[occ], Z[occ]], -1)


def reproject_iou(occ, grid, views, masks, derived, vox=VOXEL_M, slots=None, P=None):
    """Per-view IoU between the hull's projected voxels and the rendering's outline (valid band)."""
    if P is None:
        P = occ_points(occ, grid)
    out = {}
    for slot in (slots or SLOTS):
        m = masks[slot] > 0
        h, w = m.shape
        u, vv = projector(slot, views[slot], derived)(P)
        sil = np.zeros((h, w), bool)
        k = (u >= 0) & (u < w) & (vv >= 0) & (vv < h)
        sil[np.round(vv[k]).astype(int).clip(0, h - 1), np.round(u[k]).astype(int).clip(0, w - 1)] = True
        import cv2
        kk = int(np.ceil(vox * views[slot]['px_per_m'])) + 1
        sil = cv2.morphologyEx(sil.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((kk, kk), np.uint8)) > 0
        ok = np.zeros((h, w), bool)
        ok[INSET:h - INSET, INSET:w - INSET] = True
        out[slot] = float((m & sil & ok).sum() / max(((m | sil) & ok).sum(), 1))
    return out


def register(views, masks, derived, vox=0.025, rounds=3):
    """Views with no wheel anchor (front, rear, top, underside) get a small scale and pixel-offset correction that
    maximises the mean reprojection IoU of the carved hull. Side views stay fixed: they carry the wheelbase scale."""
    derived['register'] = {s: [1.0, 0.0, 0.0] for s in ('01_front', '02_rear', '05_top', '06_underside')}

    def score():
        occ, grid, _ = carve(views, masks, derived, vox)
        return float(np.mean(list(reproject_iou(occ, grid, views, masks, derived, vox).values())))
    best = score()
    start = best
    for rnd in range(rounds):
        steps = [(0, 0.02 / (rnd + 1)), (1, 4.0 / (rnd + 1)), (2, 4.0 / (rnd + 1))]
        for slot in derived['register']:
            for i, st in steps:
                if derived.get('lateral_locked') and i == LATERAL_INDEX[slot]:
                    continue
                for sgn in (1, -1):
                    while True:
                        derived['register'][slot][i] += sgn * st
                        a = derived['register'][slot]
                        if abs(a[0] - 1) > REG_SCALE_MAX or max(abs(a[1]), abs(a[2])) > REG_PX_MAX:
                            derived['register'][slot][i] -= sgn * st
                            break
                        sc = score()
                        if sc > best + 1e-4:
                            best = sc
                        else:
                            derived['register'][slot][i] -= sgn * st
                            break
    derived['register'] = {k: [round(a, 4) for a in v] for k, v in derived['register'].items()}
    return start, best


def lateral_lock(occ, grid, views, masks, derived, kmin=0.92, kmax=1.08, step=0.0025, vox=VOXEL_M):
    """MF-KATHY2e. Lock each un-anchored view's lateral position to the car's own mirror axis in that rendering
    (the hull is symmetric about X = 0, so X = 0 must land on the axis), then fit a lateral-only scale per view so
    the hull's projected width still matches the outline. Scale along the length and the vertical offset stay as
    registered. Each view's IoU depends only on its own projector, so every view is searched on its own.
    Returns (locked derived copy, {slot: (iou_registered, iou_locked, k)})."""
    dd = json.loads(json.dumps(derived))
    dd['centre_px'].update(dd['mirror_axis_px'])
    P = occ_points(occ, grid)
    base = reproject_iou(occ, grid, views, masks, derived, vox=vox, P=P)
    out = {}
    for slot, i in LATERAL_INDEX.items():
        a = dd['register'][slot]
        a[i] = 0.0
        a[:] = a[:3] + [1.0]
        best = (-1.0, 1.0)
        for kk in np.arange(kmin, kmax + 1e-9, step):
            a[3] = float(kk)
            sc = reproject_iou(occ, grid, {slot: views[slot]}, {slot: masks[slot]}, dd, vox=vox, slots=[slot], P=P)[slot]
            if sc > best[0] + 1e-6:
                best = (sc, float(kk))
        a[3] = round(best[1], 4)
        out[slot] = (round(base[slot], 4), round(best[0], 4), a[3])
    dd['lateral_locked'] = True
    return dd, out


def symmetrize(occ, grid):
    """Left-right symmetric by construction (G7 rule): keep a voxel only if its mirror across X = 0 is kept too."""
    xs = grid[0]
    j = np.clip(np.round((-xs - xs[0]) / (xs[1] - xs[0])).astype(int), 0, len(xs) - 1)
    return occ & occ[j]


def wheel_layout(views, derived):
    L = views['03_left']
    s, (ox, oy) = L['px_per_m'], L['origin_px']
    out = []
    for key, wkey in (('front', 'tyre_width_front_m'), ('rear', 'tyre_width_rear_m')):
        c = L['wheel_%s_px' % key]
        z = (c['x'] - ox) / s
        y = (oy - c['y']) / s
        r = min(c['r'] / s, y)          # a tyre never sinks below the ground
        tw = WHEEL_ASSUMED[wkey]
        xo = 0.5 * derived['width_body_m'] - WHEEL_ASSUMED['tyre_outer_inset_m']
        out.append({'axle': key, 'z': round(z, 4), 'y': round(y, 4), 'r': round(r, 4), 'width': tw,
                    'x_centre': round(xo - 0.5 * tw, 4), 'x_inner': round(xo - tw, 4)})
    return out


def cut_wheels(occ, grid, wheels, derived):
    xs, ys, zs = grid
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    ax = np.abs(X)
    cl = derived['clearance_m']
    for wl in wheels:
        ra = wl['r'] * WHEEL_ASSUMED['arch_clearance']
        d = np.hypot(Y - wl['y'], Z - wl['z'])
        occ &= ~((ax > wl['x_inner'] - 0.02) & (d < ra))                      # wheel opening, outboard only
        occ &= ~((ax <= wl['x_inner'] - 0.02) & (Y < cl) & (np.abs(Z - wl['z']) < ra))   # no slab under the car
    return occ


def mesh_from_occ(occ, grid, vox=VOXEL_M):
    import trimesh
    from skimage import measure
    from scipy import ndimage
    xs, ys, zs = grid
    occ = ndimage.binary_opening(occ, iterations=1)
    lab, n = ndimage.label(occ)
    if n > 1:
        sizes = ndimage.sum(occ, lab, range(1, n + 1))
        occ = lab == (1 + int(np.argmax(sizes)))
    f = ndimage.gaussian_filter(np.pad(occ, PADV).astype(np.float32), SMOOTH_VOX)
    vtx, faces, _, _ = measure.marching_cubes(f, 0.5)
    vtx = (vtx - PADV) * vox + np.array([xs[0], ys[0], zs[0]])
    m = trimesh.Trimesh(vtx, faces[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=10)
    m.vertices[:, 1] = np.maximum(m.vertices[:, 1], 0.0)
    if m.volume < 0:
        m.invert()
    return m


def decimate(m, max_tris=GAME_MAX_TRIS):
    """Quadric decimation to the game budget. A collapse can leave a pinched edge; then the next lower target is
    tried, so the game body is always one closed solid (the gate the bake and CCC loader rely on)."""
    import trimesh, fast_simplification
    if len(m.faces) <= max_tris:
        return m.copy()
    g = None
    for k in (0.97, 0.96, 0.95, 0.93, 0.91, 0.89, 0.87, 0.85):
        ratio = 1.0 - (max_tris * k) / len(m.faces)
        v, f = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_reduction=ratio)
        g = trimesh.Trimesh(v, f, process=True)
        parts = g.split(only_watertight=False)
        if len(parts) > 1:
            g = max(parts, key=lambda q: len(q.faces))
        trimesh.repair.fix_normals(g)
        if g.is_watertight:
            break
    if g.volume < 0:
        g.invert()
    return g


def ray_hits(mesh, o, d):
    """Distances along the ray o + t d (t > 0) to every triangle it crosses (Moller-Trumbore, numpy only)."""
    tri = mesh.vertices[mesh.faces]
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = o - tri[:, 0]
    u = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    v = (q * d).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    k = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    return t[k]


def pocket_depths(mesh, pockets, grid):
    """Depth each pocket keeps after meshing and smoothing: for the centre column of every pocket (side: +X face,
    top: +Y face), the hull surface before the pocket minus the first mesh hit along the same ray."""
    from scipy import ndimage
    xs, ys, zs = grid
    out = []
    for axis, name in ((0, 'side'), (1, 'top')):
        pk, pre = pockets[name]
        occ_pre = pre
        flat = pk.any(axis) if axis == 1 else pk[xs > 0].any(0)
        lab, n = ndimage.label(flat)
        for i in range(1, n + 1):
            a, b = [int(round(t)) for t in ndimage.center_of_mass(lab == i)]
            if axis == 0:        # flat is (y, z)
                col = occ_pre[:, a, b]
                if not col.any():
                    continue
                surf = xs[np.nonzero(col)[0].max()]
                o, d = [2.5, ys[a], zs[b]], [-1.0, 0.0, 0.0]
            else:                # flat is (x, z)
                col = occ_pre[a, :, b]
                if not col.any():
                    continue
                surf = ys[np.nonzero(col)[0].max()]
                o, d = [xs[a], 3.0, zs[b]], [0.0, -1.0, 0.0]
            t = ray_hits(mesh, np.array(o, float), np.array(d, float))
            if not len(t):
                continue
            hit = o[axis] + d[axis] * t.min()
            out.append({'face': name, 'at_m': [round(float(t), 3) for t in o], 'depth_m': round(float(surf - hit), 3)})
    return out


def tyre(wl, sides=48):
    import trimesh
    out = []
    for sx in (-1, 1):
        c = trimesh.creation.cylinder(radius=wl['r'], height=wl['width'], sections=sides)
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        c.apply_translation([sx * wl['x_centre'], wl['y'], wl['z']])
        out.append(c)
    return out


def silhouette(mesh, slot, v, derived, shape):
    import cv2
    u, vv = projector(slot, v, derived)(mesh.vertices)
    pts = np.stack([u, vv], -1)[mesh.faces]
    img = np.zeros(shape, np.uint8)
    cv2.fillPoly(img, [np.round(t * 8).astype(np.int32) for t in pts], 1, lineType=cv2.LINE_8, shift=3)
    return img


def valid_band(v, shape):
    h, w = shape
    ok = np.zeros(shape, bool)
    ok[INSET:h - INSET, INSET:w - INSET] = True
    return ok


def main(vid, src, out):
    import cv2, trimesh
    os.makedirs(out, exist_ok=True)
    cams = json.load(open(os.path.join(ROOT, 'fixtures', vid, 'cameras.json')))
    views = cams['views']
    man_p = os.path.join(ROOT, 'fixtures', vid, 'inputs_manifest.json')
    hashes = {f['slot']: f['sha256'] for f in json.load(open(man_p))['files']} if os.path.exists(man_p) else {}
    ims, masks = {}, {}
    for slot in SLOTS:
        p = os.path.join(src, views[slot]['file'])
        if slot in hashes and sha256(p) != hashes[slot]:
            raise SystemExit('hash mismatch: %s' % p)
        ims[slot] = cv2.imread(p)
        v = views[slot]
        srow = max(v['wheel_front_px']['y'], v['wheel_rear_px']['y']) if 'wheel_front_px' in v else None
        masks[slot] = vehicle_mask(ims[slot], shadow_from_row=srow)
    derived = dict(cams['derived_m'])
    L = views['03_left']
    zr = side_extent(L)
    derived['z_nose'], derived['z_tail'] = zr
    # centre lines for the views with no wheel anchor: lower body rows (front/rear), mid-length columns (top/under)
    derived['centre_px'] = {}
    for slot in ('01_front', '02_rear'):
        b = views[slot]['bbox_px']
        derived['centre_px'][slot] = centre_line(masks[slot], 1, b['y0'] + 0.45 * b['h'], b['y0'] + 0.8 * b['h'])
    for slot in ('05_top', '06_underside'):
        b = views[slot]['bbox_px']
        derived['centre_px'][slot] = centre_line(masks[slot], 0, b['x0'] + 0.3 * b['w'], b['x0'] + 0.7 * b['w'])
    derived['centre_px'] = {k: v for k, v in derived['centre_px'].items() if v is not None}
    # each view's mirror axis (MF-KATHY2c3). Used for the hull only with MF_SYMMETRY_AXIS=1: locking the lateral
    # registration to it lowers front/rear/top IoU (0.886/0.864/0.882 -> 0.843/0.821/0.848), see MF-KATHY2e.
    derived['mirror_axis_px'] = {slot: symmetry_axis(ims[slot], 1 if slot in ('01_front', '02_rear') else 0)
                                 for slot in ('01_front', '02_rear', '05_top', '06_underside')}
    if os.environ.get('MF_SYMMETRY_AXIS', '0') == '1':
        derived['centre_px'].update(derived['mirror_axis_px'])
        derived['lateral_locked'] = True
    # body width without mirrors: widest top-view column below the mirror line is not separable, so use the
    # front-view width at the wheel-centre height (lower body), which the mirrors do not reach
    F = views['01_front']
    pf = projector('01_front', F, derived)
    row = int(round(pf(np.array([0.0, derived['wheel_centre_height'] + 0.15, 0.0]))[1]))
    cols = np.nonzero(masks['01_front'][row])[0]
    derived['width_body_m'] = round((cols.max() - cols.min() + 1) / F['px_per_m'], 4)
    # ground clearance between the wheels from the left view
    mL = masks['03_left']
    ox, oy = L['origin_px']
    wf, wr = L['wheel_front_px'], L['wheel_rear_px']
    lo = int(min(wf['x'], wr['x']) + max(wf['r'], wr['r']) + 5)
    hi = int(max(wf['x'], wr['x']) - max(wf['r'], wr['r']) - 5)
    bottoms = [np.nonzero(mL[:, c])[0].max() for c in range(lo, hi) if mL[:, c].any()]
    derived['clearance_m'] = round((oy - np.median(bottoms)) / L['px_per_m'], 4)

    reg_start, reg_best = register(views, masks, derived)
    derived['register_mean_iou_coarse'] = [round(reg_start, 4), round(reg_best, 4)]
    occ, grid, carved = carve(views, masks, derived)
    occ = symmetrize(occ, grid)
    sect = None
    if os.environ.get('MF_SECTION_FIT', '1') != '0':      # MF-KATHY2c2: round the boxy sections (section_fit.py)
        from recon.kathy.section_fit import section_fit
        occ, sect = section_fit(occ, grid)
        occ = symmetrize(occ, grid)
    detail = None
    if os.environ.get('MF_DETAIL_FIT', '1') != '0':       # MF-KATHY2c3: recess pockets (detail_fit.py)
        from recon.kathy.detail_fit import detail_fit, wing_section
        # pockets are placed relative to the car's own mirror axis in each view (the hull is symmetric about X = 0),
        # not the registered lateral offset, so left and right pockets land on mirrored spots
        dd = json.loads(json.dumps(derived))
        dd['centre_px'].update(dd['mirror_axis_px'])
        for slot, i in LATERAL_INDEX.items():
            dd['register'][slot][i] = 0.0
        occ, detail = detail_fit(occ, grid, views, ims, dd, projector)
        detail['wing_section'] = wing_section(masks['03_left'], views['03_left'], derived)
    wheels = wheel_layout(views, derived)
    occ = cut_wheels(occ, grid, wheels, derived)
    hi_m = mesh_from_occ(occ, grid)
    game = decimate(hi_m)
    tyres = trimesh.util.concatenate([t for wl in wheels for t in tyre(wl)])
    full = trimesh.util.concatenate([game, tyres])

    if detail is not None:
        detail['pocket_depth_in_game_mesh_m'] = pocket_depths(game, detail.pop('_pockets'), grid)
    report = {'vehicle': vid, 'task': 'MF-KATHY2c3' if detail else ('MF-KATHY2c2' if sect else 'MF-KATHY2c'),
              'detail_fit': detail,
              'method': 'orthographic silhouette hull, cropped edges open' + (', section curves fitted' if sect else ''),
              'section_fit': sect,
              'voxel_m': VOXEL_M, 'derived_m': derived, 'wheels': wheels, 'wheel_assumed': WHEEL_ASSUMED,
              'voxels_carved_by_view': carved, 'views': {}}
    sheet = []
    for slot in SLOTS:
        m = masks[slot].astype(bool)
        sil = silhouette(full, slot, views[slot], derived, m.shape).astype(bool)
        ok = valid_band(views[slot], m.shape)
        inter, uni = (m & sil & ok).sum(), ((m | sil) & ok).sum()
        report['views'][slot] = {'iou': round(float(inter / max(uni, 1)), 4),
                                 'model_outside_rendering_px': int((sil & ~m & ok).sum()),
                                 'rendering_not_covered_px': int((m & ~sil & ok).sum())}
        a = ims[slot].copy()
        b = ims[slot].copy()
        b[sil] = (0.45 * b[sil] + 0.55 * np.array([60, 200, 60])).astype(np.uint8)
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(b, cs, -1, (0, 0, 255), 1)
        pad = np.full((a.shape[0], 6, 3), 255, np.uint8)
        rowimg = np.hstack([a, pad, b])
        cv2.putText(rowimg, '%s  IoU %.3f' % (slot, report['views'][slot]['iou']), (6, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        sheet.append(cv2.resize(rowimg, (1018, 202)))
        sheet.append(np.full((6, 1018, 3), 255, np.uint8))
    cv2.imwrite(os.path.join(out, 'evidence_sheet.png'), np.vstack(sheet))
    report['body_hi_tris'] = int(len(hi_m.faces))
    report['body_game_tris'] = int(len(game.faces))
    report['body_game_watertight'] = bool(game.is_watertight)
    report['wheels_tris'] = int(len(tyres.faces))
    report['bounds_game_m'] = np.round(full.bounds, 4).tolist()
    report['gates'] = {'game_body_le_60k': report['body_game_tris'] <= GAME_MAX_TRIS,
                       'game_body_one_closed_solid': report['body_game_watertight'],
                       'min_view_iou_ge_0_85': min(r['iou'] for r in report['views'].values()) >= 0.85}
    report['not_yet'] = ('Recess pockets cut (side intakes, bonnet vents; depth assumed); wing aerofoil is the side '
                         'outline. Colour bake and the Perceptifx/Kathy 7.5 bar are next (MF-KATHY2d).') if detail else (('Section curves fitted (rounded sections, tumblehome). Concave detail inside the outline '
                          '(side intakes, bonnet scoops, wing aerofoil camber) is not visible in any outline and is left '
                          'to the texture bake; Perceptifx/Kathy 7.5 bar not claimed. Next: MF-KATHY2d.') if sect else
                         ('Outline hull only: section shape between the outlines (tumblehome, intakes, wing aerofoil, '
                          'concave scoops) is not fitted yet; Perceptifx/Kathy 7.5 bar not claimed. Next: MF-KATHY2c2.'))
    hi_m.export(os.path.join(out, 'body_hi.ply'))
    game.export(os.path.join(out, 'body_game.ply'))
    tyres.export(os.path.join(out, 'wheels.ply'))
    pv = game.copy()
    pv.visual.face_colors = [30, 60, 200, 255]
    ty = tyres.copy()
    ty.visual.face_colors = [20, 20, 20, 255]
    trimesh.Scene({'body': pv, 'wheels': ty}).export(os.path.join(out, 'preview.glb'))
    if os.environ.get('MF_BAKE', '1') != '0':             # MF-KATHY2d: colour baked from the six renderings
        from recon.kathy.bake import bake
        bake_d = derived
        if os.environ.get('MF_LATERAL_LOCK', '0') == '1':   # MF-KATHY2e: sample colour on the mirror-locked cameras
            bake_d, lock = lateral_lock(occ, grid, views, masks, derived)
            report['lateral_lock'] = {'method': 'X = 0 on each view\'s mirror axis; lateral-only scale fitted per view',
                                      'register_locked': bake_d['register'], 'views': {}}
            for slot in SLOTS:
                m = masks[slot].astype(bool)
                sil = silhouette(full, slot, views[slot], bake_d, m.shape).astype(bool)
                ok = valid_band(views[slot], m.shape)
                report['lateral_lock']['views'][slot] = {
                    'iou_registered': report['views'][slot]['iou'],
                    'iou_locked': round(float((m & sil & ok).sum() / max(((m | sil) & ok).sum(), 1)), 4),
                    'lateral_scale': bake_d['register'].get(slot, [1, 0, 0, 1.0])[3] if slot in LATERAL_INDEX else None}
        parts, atlas, brep = bake({'body': game, 'wheels': tyres}, views, ims,
                                  {s: masks[s].astype(bool) for s in SLOTS}, bake_d, projector)
        trimesh.Scene(parts).export(os.path.join(out, 'body_baked.glb'))
        cv2.imwrite(os.path.join(out, 'atlas.png'), atlas)
        report['bake'] = brep
        report['task'] = 'MF-KATHY2e' if 'lateral_lock' in report else 'MF-KATHY2d'
        report['not_yet'] = ('Colour baked from the renderings (texture atlas, holdout-checked). The Perceptifx/Kathy '
                             '7.5 bar is not claimed by this check; lateral lock (MF-KATHY2e) still open.')
    json.dump(report, open(os.path.join(out, 'fit_report.json'), 'w'), indent=1)
    return report


if __name__ == '__main__':
    r = main(sys.argv[1], sys.argv[2], sys.argv[3])
    print(json.dumps({k: r[k] for k in ('views', 'gates', 'body_game_tris', 'bounds_game_m')}, indent=1))
