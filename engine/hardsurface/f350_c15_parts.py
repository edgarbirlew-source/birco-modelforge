"""C15 parts built from curves (revolved profiles, swept sections, extruded outlines). Frame: x+ passenger, y up,
z+ rear, metres; y 0 at the front hub centre. Sizes come from the goal photo through the solved camera (see
f350_c15.py); the values here are parameters, not measurements.

  tyre(R, W, rim_r)        closed revolved carcass with an all-terrain tread cut into the crown and shoulders
  wheel(...)               rim barrel (revolved) + multi-spoke face (extruded outline) + cap and lug nuts
"""
import numpy as np, trimesh
import shapely
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
import curves as K


# ---- helpers -------------------------------------------------------------------------------------------------------
def resample(P, n, closed=True):
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n + (0 if not closed else 1))[: n]
    return np.c_[[np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])]].T


def torus_faces(nu, nv):
    """quad grid closed in both directions (u = around the axis, v = along the profile)"""
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij')
    a = i * nv + j; b = ((i + 1) % nu) * nv + j; c = ((i + 1) % nu) * nv + (j + 1) % nv; d = i * nv + (j + 1) % nv
    return np.r_[np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()]]


def revolve(profile, n, axis_out=1.0):
    """profile: closed loop of (r, w) points; w along the axle (outward = +w). Returns a closed solid, axis = x."""
    P = np.asarray(profile, float); th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.array([[w * axis_out, r * np.cos(t), r * np.sin(t)] for t in th for r, w in P])
    return solid(V, torus_faces(n, len(P)))


def solid(V, F):
    """closed raw solid (shared vertices, outward winding); shading is applied once at the end with shade()"""
    m = trimesh.Trimesh(np.asarray(V, float), np.asarray(F, int), process=True)
    m.fix_normals()
    return m


def shade(m, crease_deg=40.0):
    return K.finish(m.vertices, m.faces, crease_deg=crease_deg)


def place(m, centre, outward):
    """local frame (axis x, outward +x) -> world: centre (x, y, z); outward -1 for left-side wheels"""
    m = m.copy()
    if outward < 0:
        m.apply_transform(np.diag([-1, 1, 1, 1.])); m.invert()
    m.apply_translation(centre)
    return m


# ---- tyre ----------------------------------------------------------------------------------------------------------
def tyre_profile(R, W, rim_r, n=72):
    h = W / 2; sh = 0.035
    crown = [(R - 0.007 * (w / h) ** 2, w) for w in np.linspace(-h + sh, h - sh, 15)]
    def side(sg):
        pts = []
        for a in np.linspace(0, np.pi / 2, 7)[1:]:                      # shoulder round
            pts.append((R - sh + sh * np.cos(a), sg * (h - sh + sh * np.sin(a))))
        for t in np.linspace(0, 1, 10)[1:]:                              # sidewall, bulging to +-h at mid height
            r = R - sh - t * (R - sh - rim_r - 0.012)
            pts.append((r, sg * (h - 0.004 * np.sin(np.pi * t) * 0 + 0.006 * np.sin(np.pi * t) - 0.006 * t)))
        pts.append((rim_r, sg * (h - 0.022)))                            # bead
        return pts
    right = side(1.0); left = side(-1.0)[::-1]
    loop = crown + right + [(rim_r - 0.004, h - 0.03), (rim_r - 0.004, -h + 0.03)] + left
    return resample(loop, n)


def tread_mask(theta, u, pitches=36):
    """1 where rubber is cut away (groove), all-terrain pattern: staggered shoulder and centre blocks, zig-zag
    circumferential grooves, lateral sipes between blocks. theta: angle, u: -1..1 across the tread."""
    ph = (theta * pitches / (2 * np.pi)) % 1.0
    au = np.abs(u)
    tri = np.abs(2 * ph - 1)                                             # 0..1 triangle per pitch
    z_main = 0.50 + 0.07 * (tri - 0.5)                                   # zig-zag groove between centre and shoulder rows
    g = np.abs(au - z_main) < 0.045
    g |= np.abs(u - 0.06 * (tri - 0.5) * 2) < 0.03                       # centre zig-zag groove
    row = np.where(au > z_main, 0.0, 0.5) + np.where(u < 0, 0.25, 0.0)   # staggered rows
    q = (ph + row) % 1.0
    g |= q < 0.16                                                        # lateral grooves between blocks
    return g


def tyre(R=0.405, W=0.262, rim_r=0.216, n_around=288, depth=0.013):
    P = tyre_profile(R, W, rim_r); h = W / 2
    th = np.linspace(0, 2 * np.pi, n_around, endpoint=False)
    r0, w0 = P[:, 0], P[:, 1]
    tread = r0 > R - 0.075                                               # crown, shoulder and the top of the sidewall
    V = np.empty((n_around, len(P), 3))
    for i, t in enumerate(th):
        u = np.clip(w0 / h, -1.2, 1.2)
        cut = tread_mask(t, np.clip(u, -1, 1)) & tread
        on_side = np.abs(w0) > h - 0.02
        d = np.where(cut, np.where(on_side, depth * np.clip((r0 - (R - 0.075)) / 0.05, 0, 1), depth), 0.0)
        r = r0 - np.where(on_side, 0, d); w = w0 - np.sign(w0) * np.where(on_side, d * 0.6, 0)
        V[i] = np.c_[w, r * np.cos(t), r * np.sin(t)]
    return solid(V.reshape(-1, 3), torus_faces(n_around, len(P)))


# ---- wheel ---------------------------------------------------------------------------------------------------------
def rim_barrel(rim_r, Wr, face_w, lip=0.014, t=0.006):
    """closed revolved barrel: outer lip at w = face_w, inner flange at w = face_w - Wr"""
    w_out, w_in = face_w, face_w - Wr
    loop = [(rim_r + lip, w_out), (rim_r + lip, w_out - 0.012), (rim_r - 0.002, w_out - 0.018),
            (rim_r - 0.012, w_out - 0.05), (rim_r - 0.012, w_in + 0.05), (rim_r - 0.002, w_in + 0.018),
            (rim_r + lip * 0.7, w_in + 0.010), (rim_r + lip * 0.7, w_in),
            (rim_r + lip * 0.7 - t, w_in), (rim_r - 0.002 - t, w_in + 0.016), (rim_r - 0.012 - t, w_in + 0.05),
            (rim_r - 0.012 - t, w_out - 0.05), (rim_r - 0.002 - t, w_out - 0.020), (rim_r + lip - t, w_out - 0.004)]
    return revolve(resample(loop, 64), 144)


def spoke_face(r_out, spokes=8, t=0.022, window=(0.100, 0.176), open_frac=0.58, slot=(0.118, 0.160, 0.010)):
    """multi-spoke face as one extruded outline: a disc minus a window between each pair of spokes and a narrow slot
    down the middle of each spoke (split-spoke look), minus the centre bore"""
    cut = []
    step = 2 * np.pi / spokes
    for k in range(spokes):
        a0 = step * (k + 0.5); a = np.linspace(a0 - open_frac * step / 2, a0 + open_frac * step / 2, 13)
        r1, r2 = window
        poly = Polygon([(r2 * np.cos(x), r2 * np.sin(x)) for x in a] + [(r1 * np.cos(x), r1 * np.sin(x)) for x in a[::-1]])
        cut.append(poly.buffer(-0.008, 8).buffer(0.008, 8))
        s1, s2, sw = slot; c, s_ = np.cos(step * k), np.sin(step * k); n = np.array([-s_, c]) * sw / 2
        p1, p2 = np.array([c, s_]) * s1, np.array([c, s_]) * s2
        cut.append(Polygon([p1 - n, p2 - n, p2 + n, p1 + n]).buffer(0.002, 6))
    face = Point(0, 0).buffer(r_out, 128).difference(unary_union(cut)).difference(Point(0, 0).buffer(0.040, 48))
    m = trimesh.creation.extrude_polygon(face, t)                       # along +z, from 0 to t
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))   # extrude axis -> +x
    m.apply_translation([-t, 0, 0]); return m                            # face front at x = 0


def cap_and_nuts(r_cap=0.075, lugs=8, pcd=0.0857, depth=0.035):
    parts = [trimesh.creation.cylinder(radius=r_cap, segment=[[-depth, 0, 0], [0.004, 0, 0]], sections=48)]
    for k in range(lugs):
        a = 2 * np.pi * (k + 0.5) / lugs
        c = np.array([0.0, pcd * np.cos(a), pcd * np.sin(a)])
        parts.append(trimesh.creation.cylinder(radius=0.011, segment=[c - [0.004, 0, 0], c + [0.016, 0, 0]], sections=6))
    return K.union(parts)


def wheel(rim_r=0.216, Wr=0.19, face_inset=0.030, spokes=8, inner_dual=False):
    """local frame: outer face plane at x = 0 (lip), barrel toward -x. inner_dual: plain barrel and a flat closed disc"""
    barrel = rim_barrel(rim_r, Wr, 0.0)
    if inner_dual:
        d = trimesh.creation.cylinder(radius=rim_r - 0.012, segment=[[-Wr / 2 - 0.006, 0, 0], [-Wr / 2 + 0.006, 0, 0]], sections=96)
        return K.union([barrel, d])
    face = spoke_face(rim_r - 0.010, spokes=spokes); face.apply_translation([-face_inset, 0, 0])
    cap = cap_and_nuts(); cap.apply_translation([-face_inset - 0.004, 0, 0])
    return K.union([barrel, face, cap])


# ---- outlines and text ---------------------------------------------------------------------------------------------
def rrect(x0, x1, y0, y1, r):
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).buffer(-r, 4).buffer(r, 16)


def text_outline(s, height, family='DejaVu Sans', weight='bold', style='normal', spacing=0.0):
    """letter outlines from the font's curves (matplotlib TextPath), as one shapely shape, centred at 0, cap height
    = height"""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    fp = FontProperties(family=family, weight=weight, style=style)
    shapes, x = [], 0.0
    for ch in s:
        if ch == ' ':
            x += 0.45 * 100; continue
        tp = TextPath((x, 0), ch, size=100, prop=fp)
        g = None
        for ring in tp.to_polygons():
            if len(ring) < 3: continue
            p = Polygon(ring).buffer(0)
            g = p if g is None else g.symmetric_difference(p)
        if g is not None: shapes.append(g)
        x += TextPath((0, 0), ch, size=100, prop=fp).get_extents().width + 100 * (0.10 + spacing)
    u = unary_union(shapes); b = u.bounds; k = height / (b[3] - b[1])
    return shapely.affinity.scale(shapely.affinity.translate(u, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2), k, k, origin=(0, 0))


def extrude_xy(shape, z0, z1):
    """2-D outline in (x, y) extruded along z from z0 to z1 (z+ is rearward in the truck frame)"""
    geoms = getattr(shape, 'geoms', [shape])
    m = trimesh.util.concatenate([trimesh.creation.extrude_polygon(g, abs(z1 - z0)) for g in geoms if g.area > 1e-9])
    m.apply_translation([0, 0, min(z0, z1)]); return m


def extrude_zy(shape, x0, x1):
    """2-D outline in (z, y) (side view) extruded along x from x0 to x1"""
    m = trimesh.creation.extrude_polygon(shape, abs(x1 - x0))       # outline (a, b) -> (x=a, y=b), depth along z
    m.apply_transform(np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.]]))   # (a, b, d) -> (d, b, a)
    m.apply_translation([min(x0, x1), 0, 0])
    if m.volume < 0: m.invert()
    return m


# ---- grille --------------------------------------------------------------------------------------------------------
G = dict(half_w=0.600, top=0.834, bottom=0.385, z_face=-0.787, z_back=-0.620, open_half_w=0.505, open_top=0.775,
         open_bottom=0.415, bar_h=0.084, bars_y=(0.584, 0.468), bar_half_w=0.470, bar_z=-0.840, insert_z=-0.745,
         letters_h=0.030, letters_y=0.8045, oval=(0.205, 0.088))


def grille():
    """surround with the top band (lettering), two thick bars (upper one carries the oval), a slotted insert behind,
    all extruded from outlines; returns dict name -> mesh (raw solids)"""
    g = G; out = {}
    frame = rrect(-g['half_w'], g['half_w'], g['bottom'], g['top'], 0.045).difference(
        rrect(-g['open_half_w'], g['open_half_w'], g['open_bottom'], g['open_top'], 0.030))
    out['frame'] = extrude_xy(frame, g['z_face'], g['z_back'])
    ins = rrect(-g['open_half_w'] - 0.01, g['open_half_w'] + 0.01, g['open_bottom'] - 0.01, g['open_top'] + 0.01, 0.03)
    slots = []
    for row, (y0, y1) in enumerate(((0.680, 0.735), (0.548, 0.578), (0.428, 0.458))):
        n = 7 if row == 0 else 9; w = 2 * g['open_half_w'] - 0.04
        for i in range(n):
            xa = -w / 2 + w * i / n + 0.012; xb = -w / 2 + w * (i + 1) / n - 0.012
            slots.append(rrect(xa, xb, y0, y1, 0.006))
    out['insert'] = extrude_xy(ins.difference(unary_union(slots)), g['insert_z'], g['insert_z'] + 0.012)
    for i, yc in enumerate(g['bars_y']):
        bar = rrect(-g['bar_half_w'], g['bar_half_w'], yc - g['bar_h'] / 2, yc + g['bar_h'] / 2, 0.022)
        out[f'bar{i}'] = extrude_xy(bar, g['bar_z'], g['insert_z'] - 0.0015)
    t = shapely.affinity.scale(text_outline('SUPER DUTY', g['letters_h'], spacing=0.06), -1, 1, origin=(0, 0))   # x+ is the viewer's left
    t = shapely.affinity.translate(t, 0, g['letters_y'])
    out['letters'] = extrude_xy(t, g['z_face'] - 0.004, g['z_face'] + 0.001)
    a, b = g['oval']; yc = g['bars_y'][0]; z0 = g['bar_z']
    ell = shapely.affinity.scale(Point(0, 0).buffer(1, 96), a / 2, b / 2); ell = shapely.affinity.translate(ell, 0, yc)
    out['oval_rim'] = extrude_xy(ell.difference(ell.buffer(-0.007)), z0 - 0.016, z0 + 0.001)
    out['oval_face'] = extrude_xy(ell.buffer(-0.0075), z0 - 0.010, z0 + 0.001)
    ford = shapely.affinity.scale(text_outline('Ford', b * 0.48, family='DejaVu Serif', weight='bold', style='italic'), -1, 1, origin=(0, 0))
    ford = shapely.affinity.translate(ford, 0, yc)
    out['oval_script'] = extrude_xy(ford, z0 - 0.0135, z0 - 0.009)
    return out


# ---- front bumper and hoop -----------------------------------------------------------------------------------------
B = dict(wing_end=1.1654, wing_top=0.4785, wing_bottom=0.1478, wing_front_end=-0.683, wing_rear_end=-0.371,
         centre_half=0.42, centre_top=0.36, centre_bottom=-0.035, centre_front=-0.985, depth=0.25,
         hoop_r=0.024, hoop_top=(0.3085, 0.4661, -1.0488), hoop_base=(0.40, 0.25, -0.995))
# wing corners, wing rear end and hoop top corner: G3 two-view landmarks (bumper_top_front_corner, bumper_bottom_front_corner,
# bumper_top_rear_end, bullbar_top_corner); centre section from photo A (it sits below the wings, the hoop rises above it)


def bumper_station(a):
    """section of the plate bumper at |x| = a: (front z, top y, bottom y, rear z)"""
    b = B; c = b['centre_half']
    s = np.clip((a - c) / 0.10, 0, 1); s = s * s * (3 - 2 * s)                     # 10 cm smooth step centre -> wing
    w = np.clip((a - c - 0.10) / (b['wing_end'] - c - 0.10), 0, 1)                 # along the wing
    zf_w = -0.93 + w * (b['wing_front_end'] + 0.93)
    zf = (1 - s) * b['centre_front'] + s * zf_w
    top = (1 - s) * b['centre_top'] + s * (0.47 + w * (b['wing_top'] - 0.47))
    u = np.clip((a - 0.35) / (b['wing_end'] - 0.10 - 0.35), 0, 1)                  # lower plate rises from the centre to the wing
    bot = b['centre_bottom'] + u * (b['wing_bottom'] - b['centre_bottom'])
    zr = zf + b['depth'] + max(0.0, (a - 0.95) / (b['wing_end'] - 0.95)) * (b['wing_rear_end'] - (zf + b['depth']))
    if top > G['bottom'] - 0.03 and a < G['half_w'] + 0.06:                  # margins cover the loft between stations
        zr = min(zr, G['z_face'] - 0.006)                                      # stays ahead of the grille face
    if a < 1.02:
        top = min(top, 0.4325)                                                 # under the headlamp bottoms (0.437)
    elif a < 1.08:
        top = min(top, 0.4325 + (a - 1.02) / 0.06 * (b['wing_top'] - 0.4325))
    return zf, top, bot, zr


def bumper():
    """lofted through sections across x: upper face vertical, lower face chamfered back, wings angled back and
    wrapping round the corner to the rear end landmark. The right half's triangles are the left half's mirrored (a
    plain loft splits every quad on the same diagonal, which is not mirror-symmetric on the curved wings)."""
    xs = np.r_[-np.linspace(B['wing_end'], 0.0, 40, endpoint=False), np.linspace(0, B['wing_end'], 41)]
    rings = []
    for x in xs:
        zf, top, bot, zr = bumper_station(abs(x)); h = top - bot
        ring = [(zf + 0.045, top), (zf, top - 0.030), (zf, bot + 0.50 * h), (zf + 0.085, bot), (zr, bot), (zr, top)]
        rings.append([(x, y, z) for z, y in ring])
    R = np.array(rings); n, k, _ = R.shape; h = n // 2                              # ring h is x = 0
    V = list(R.reshape(-1, 3))
    left = np.array(K.grid_faces(k, h + 1, closed_u=True))                          # rings 0..h
    ring_of, pos = left // k, left % k
    right = ((n - 1 - ring_of) * k + pos)[:, ::-1]                                  # mirror ring index, flip winding
    F = list(left) + list(right)
    c = len(V); V.append(R[0].mean(0)); F += [(c, (i + 1) % k, i) for i in range(k)]
    c2 = len(V); V.append(R[-1].mean(0)); F += [(c2, (n - 1) * k + i, (n - 1) * k + (i + 1) % k) for i in range(k)]
    return K.finish(np.array(V), F)


def tube(points, r, fillet=0.08, k=20):
    """round tube swept along a polyline whose corners are filleted"""
    P = np.asarray(points, float); pts = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u = (a - b) / np.linalg.norm(a - b); v = (c - b) / np.linalg.norm(c - b)
        d = min(fillet, 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c - b))
        p0, p1 = b + u * d, b + v * d
        for t in np.linspace(0, 1, 9):
            pts.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t ** 2 * p1)
    pts.append(P[-1])
    pts = resample(np.array(pts), max(40, int(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)) / 0.015)), closed=False)
    return K.sweep(pts, K.circle_profile(r, k))


def hoop():
    """narrow hoop bull bar: two uprights from the centre section's top, leaning forward to the top corners, joined by a
    straight top bar"""
    xt, yt, zt = B['hoop_top']; xb, yb, zb = B['hoop_base']; r = B['hoop_r']
    pts = [(-xb, yb, zb + 0.03), (-xb, yb, zb), (-xt, yt - r, zt + r), (xt, yt - r, zt + r), (xb, yb, zb), (xb, yb, zb + 0.03)]
    return tube(pts, r, fillet=0.06)


# ---- running boards ------------------------------------------------------------------------------------------------
STEP = dict(x_out=1.090, x_in=0.955, y=-0.020, z0=0.78, z1=2.80, brackets=(1.05, 1.75, 2.45), body_y=0.165)
# ends: G3 step_bar_front_end z 0.778, step_bar_rear_end z 2.866, y -0.016 to -0.029 (two views); x_in kept 5 mm outside the chassis


def step_bar(body_y_at=None):
    """left side: oval-ish extruded section along z with end caps and three brackets up to the rocker"""
    s = STEP; w = s['x_out'] - s['x_in']; xc = -(s['x_out'] + s['x_in']) / 2
    sec = rrect(-w / 2, w / 2, -0.032, 0.032, 0.026)
    bar = trimesh.creation.extrude_polygon(sec, s['z1'] - s['z0']); bar.apply_translation([xc, s['y'], s['z0']])
    tread = rrect(-w / 2 + 0.012, w / 2 - 0.012, 0.0, 0.006, 0.002)
    tr = trimesh.creation.extrude_polygon(tread, s['z1'] - s['z0'] - 0.06); tr.apply_translation([xc, s['y'] + 0.031, s['z0'] + 0.03])
    brk = []
    for zb in s['brackets']:
        top = body_y_at(zb) - 0.0015 if body_y_at else s['body_y']
        prof = Polygon([(-0.035, s['y']), (0.035, s['y']), (0.025, top), (-0.025, top)])
        brk.append(extrude_zy(shapely.affinity.translate(prof, zb, 0), -s['x_in'] - 0.040, -s['x_in'] - 0.003))
    return K.union([bar] + brk), tr


def raw(m):
    """merge the shading splits of a finished mesh back into one closed solid"""
    r = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), process=True); r.merge_vertices(merge_tex=True, merge_norm=True)
    r.fix_normals(); return r


# ---- pocket flares -------------------------------------------------------------------------------------------------
FLARE = dict(front=dict(zc=-0.030, yc=0.130, r_in=0.505, r_out=0.645, a_front=-52.0, a_rear=60.0, out=0.080))
# front: inner and outer edges traced on photo A and put on the body side plane through the solved camera:
# inner edge top y 0.633, front end (z -0.447, y 0.438), rear end (0.421, 0.380); outer edge top 0.778,
# front end (-0.519, 0.537), rear end (0.520, 0.442); circles fitted through them (centre and radii above)


def flare_left(cfg, body_abs_x, n=90, bolts=9):
    """left-side pocket flare: a thick band swept round the arch, seated 1.5 mm off the body side.
    body_abs_x(y, z) -> |x| of the body side at that point. Section (r across the band, o outward):
    seat at o 0 -> front lip -> flat face -> rolled outer edge back to the body."""
    zc, yc, ri, ro, af, ar, ot = (cfg[k] for k in ('zc', 'yc', 'r_in', 'r_out', 'a_front', 'a_rear', 'out'))
    w = ro - ri
    sec = [(0.0, 0.0), (0.0, ot * 0.80), (0.010, ot), (0.030, ot * 1.02), (w * 0.55, ot * 0.97), (w * 0.85, ot * 0.80),
           (w * 0.97, ot * 0.45), (w, 0.10 * ot), (w, 0.0), (w * 0.5, -0.004)]
    phis = np.radians(np.linspace(af, ar, n))                                         # from straight up, - = front
    rings = []
    for ph in phis:
        d = np.array([np.sin(ph), np.cos(ph)])                                      # (z, y) radial direction
        ring = []
        for r_, o in sec:
            r = ri + r_; z, y = zc + d[0] * r, yc + d[1] * r
            xb = body_abs_x(y, z) + 0.0015
            ring.append((-(xb + o), y, z))
        rings.append(ring)
    m = raw(K.loft_rings(np.array(rings)[:, ::-1]))
    bolt = []
    for ph in np.radians(np.linspace(af + 6, ar - 6, bolts)):
        d = np.array([np.sin(ph), np.cos(ph)]); r = ri + 0.5 * w
        z, y = zc + d[0] * r, yc + d[1] * r; x = -(body_abs_x(y, z) + 0.0015 + ot * 0.97 * 0.99)
        bolt.append(trimesh.creation.cylinder(radius=0.0085, segment=[[x + 0.004, y, z], [x - 0.006, y, z]], sections=10))
    return m, K.union(bolt)


# ---- badges --------------------------------------------------------------------------------------------------------
def side_text(s, height, centre_yz, abs_x_at, side=-1, depth=0.004, family='DejaVu Sans', weight='bold', style='italic'):
    """letters on a side panel, reading front to rear from that side, set 0.3 mm proud of the panel.
    abs_x_at(y, z): |x| of the panel there. Each letter is placed on the panel at its own centre."""
    t = text_outline(s, height, family=family, weight=weight, style=style)
    if side > 0: t = shapely.affinity.scale(t, -1, 1, origin=(0, 0))      # seen from +x, rearward is to the left
    out = []
    for g in getattr(t, 'geoms', [t]):
        if g.area < 1e-8: continue
        c = g.centroid; y, z = centre_yz[0] + c.y, centre_yz[1] + c.x
        xa = abs_x_at(y, z) - 0.0012
        m = extrude_zy(shapely.affinity.translate(g, centre_yz[1], centre_yz[0]), xa, xa + depth)
        if side < 0: m.apply_transform(np.diag([-1, 1, 1, 1.])); m.invert()
        out.append(m)
    return trimesh.util.concatenate(out)


def round_badge(centre, abs_x, side=-1, r=0.045, depth=0.004):
    """round badge: a disc with a raised rim, its back 1.2 mm inside the panel"""
    y, z = centre; d = Point(0, 0).buffer(r, 64); ring = d.difference(d.buffer(-0.006))
    a = extrude_zy(shapely.affinity.translate(d, z, y), abs_x - 0.0012, abs_x + depth * 0.6)
    b = extrude_zy(shapely.affinity.translate(ring, z, y), abs_x - 0.0012, abs_x + depth)
    m = trimesh.util.concatenate([a, b])
    if side < 0: m.apply_transform(np.diag([-1, 1, 1, 1.])); m.invert()
    return m


def arch_liner_left(cfg, abs_x_out, x_in=0.74, t=0.003, a_lim=(-44.0, 58.0), n=72):
    """front wheelhouse liner: a band of a cylinder round the arch axis, just outside the flare's inner edge, from the
    body side inward to x_in, closed (inner and outer surface)"""
    zc, yc, r = cfg['zc'], cfg['yc'], cfg['r_in'] + 0.006
    rings = []
    for ph in np.radians(np.linspace(a_lim[0], a_lim[1], n)):
        d = np.array([np.sin(ph), np.cos(ph)])
        xo = abs_x_out - 0.004
        ring = [(-x_in, yc + d[1] * r, zc + d[0] * r), (-xo, yc + d[1] * r, zc + d[0] * r),
                (-xo, yc + d[1] * (r + t), zc + d[0] * (r + t)), (-x_in, yc + d[1] * (r + t), zc + d[0] * (r + t))]
        rings.append(ring)
    return raw(K.loft_rings(np.array(rings)))
