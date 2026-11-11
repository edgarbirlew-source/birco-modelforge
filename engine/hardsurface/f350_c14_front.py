"""C14 (owner spec 2026-11-05 16:19Z): hood, front fender tops and headlamp corners rebuilt from ONE constant cross-section.

The C13 hood was lofted from curves that bend in plan view (swoop, twist). C14 replaces the method:

  SECTION (half, mirrored), drawn once:  raised centre panel (straight sides) | flat top | constant-radius shoulder (R)
                                         | straight down (the side of the truck)
  HOOD    the section from the centre to the end of the shoulder roll, extruded STRAIGHT back from the front edge to
          the cowl. Only change along the length: the whole section rises linearly (slight forward slope in side view).
          The shoulder line (start of the roll), the shut line (end of the roll) and the side are straight lines in top
          and side view. Front: one 10 mm round and a vertical front face whose bottom is one level line across the
          grille top and both headlamp tops; at the outer corner the roll ends exactly on that line.
  FENDER  the straight-down part of the same section, below the hood's shut line (4.5 mm gap, parallel full length),
          from behind the headlamp to the door; behind the hood (beside the cowl) the fender carries the full section
          (flat strip from the cowl edge, the same shoulder roll, the side).
  LAMPS   one near-vertical housing per side under the hood front edge: level top 4.5 mm under the hood's front-face
          line (its side top edge parallel to the hood shut line), inner edge against the grille (notched under the
          shroud end), outer side flush with the fender side; lens, two projectors, C-shaped DRL, amber side marker.
  INSERTS scoop (constant width) on the centre panel, 4 louvres per side on the flat top, edges parallel to the
          centreline, mirrored; never on the shoulder roll.

Sizes are taken from the owner's reference sheet (INTACT FRONT / LEFT / TOP) and the existing truck; see docs/F350_C14.md.
Frame: x+ passenger side, y up, z+ rear, metres; a = |x|. Left half built, right half its exact mirror.
"""
import numpy as np, trimesh
import curves as K
import f350_c12_hood as H
from engine.apprentice import geom

# ---- the section -------------------------------------------------------------------------------------------------
Z_F, Z_REAR = -0.700, 0.416       # hood front edge, hood rear edge (cowl panel starts 12 mm behind)
GAP, T = 0.0045, 0.003            # panel gap (hood/fender, hood/lamp, hood/grille), panel thickness
Y_NOSE = 0.8385                   # the level front-edge line: grille shroud top 0.834 + 4.5 mm
Y0_F = 0.909                      # flat top at the front edge: 7.5 cm above the lamp top (INTACT - LEFT)
SLOPE = 0.069                     # rise per metre rearward: hood rear edge level with the cowl (0.986 / 0.988), fender
                                  # rear end on the door top (1.002)
R = Y0_F - Y_NOSE                 # shoulder radius 70.5 mm: the roll ends exactly on the front-edge line at the corner
A_S = 0.975                       # the side of the truck (body side below the shoulder, y 0.74)
A_F = A_S - R                     # shoulder line (start of the roll)
W_C, H_C, RAMP = 0.50, 0.040, 0.015   # raised centre panel: width (INTACT - TOP), height, half width of its side ramp
NOSE_R = 0.010
Z_BODY_FRONT = -0.3732           # front edge of the body side (vertical from y 0.60 up; measured on C13)
Z_LR = Z_BODY_FRONT - 0.0045      # headlamp rear face, GAP ahead of it; the fender starts at the body's front edge
Z_FF = Z_LR + GAP
Z_FEND, Z_BODY_CUT = 0.647, 0.651  # fender rear end, 4 mm ahead of the body cut at the door gap
# headlamp section (a, y)
X_LI, X_LN, Y_LN = 0.6045, 0.6645, 0.7665   # inner edge 4.5 mm off the grille; notch under the shroud end (|x| 0.66, y 0.771)
Y_LB = 0.437                      # bottom: 6 mm over the bumper upstand (0.431)
X_LO2, Y_LB2 = 0.965, 0.542       # outboard of 0.965 the bottom steps up over the bumper end and the flare (0.530 at the lamp rear)
Y_FB = 0.740                      # fender bottom line: on the body side (|x| 0.975 there, same as the side above)
# lamp outer side below the fender line: the body front edge's section (|x| at y, measured on C13), so the lamp side,
# the fender side and the body side are one surface
LAMP_SIDE = ((0.975, Y_FB), (0.977, 0.700), (0.982, 0.675), (1.0014, 0.650), (1.0046, 0.625), (1.0075, 0.600))
X_LB, Y_LS = 1.0075, 0.600
INSIDE = np.array([0.0, 0.5, 0.0])


def smoother(t):
    t = np.clip(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10)


def y0(z): return Y0_F + SLOPE * (np.asarray(z, float) - Z_F)
def y_shut(z): return y0(z) - R                    # hood shut line (end of the roll) on the side
def lamp_top(z): return y_shut(z) - GAP


def section(a):
    """height of the section above y0, for a = |x| up to A_S (the shoulder roll ends at A_S, y0 - R)"""
    a = np.abs(np.asarray(a, float))
    c1, c2 = W_C / 2 - RAMP, W_C / 2 + RAMP
    h = H_C * (1 - smoother((a - c1) / (c2 - c1)))
    arc = -R + np.sqrt(np.clip(R * R - (a - A_F) ** 2, 0, None))
    return np.where(a <= A_F, h, arc)


def hood_columns():
    """|x| of the half-section columns from the centre (0) to the shut line (A_S): the ramp ends, the shoulder line and
    the shut line lie exactly on columns; the roll is sampled evenly in angle"""
    c1, c2 = W_C / 2 - RAMP, W_C / 2 + RAMP
    phi = np.linspace(0, np.pi / 2, 19)
    return np.concatenate([np.linspace(0, c1, 21)[:-1], np.linspace(c1, c2, 13)[:-1], np.linspace(c2, A_F, 41)[:-1],
                           A_F + R * np.sin(phi)])


def hood_sheet():
    """left half (x <= 0) open sheet: nose rows (front face + 10 mm round) then straight extruded rows to the cowl"""
    A = hood_columns(); ht = Y0_F + section(A)                          # section top at the front edge
    r = np.minimum(NOSE_R, 0.5 * np.maximum(ht - Y_NOSE, 0))           # the round shrinks to 0 at the outer corner
    rows = []
    for t in np.linspace(0, 1, 13)[:-1]:                                # front face then round, per column
        out = []
        for a, yt, rr in zip(A, ht, r):
            face = max(yt - rr - Y_NOSE, 0.0); L = face + 0.5 * np.pi * rr; d = t * L
            if d <= face or rr == 0: out.append([-a, Y_NOSE + min(d, face), Z_F])
            else:
                th = (d - face) / rr; out.append([-a, yt - rr + rr * np.sin(th), Z_F + rr - rr * np.cos(th)])
        rows.append(out)
    for s in np.linspace(0, 1, 113):                                    # straight extrusion: same section every row
        z = (Z_F + r) + s * (Z_REAR - Z_F - r)
        rows.append(np.c_[-A, y0(z) + section(A), z])
    G = np.array(rows)                                                  # (nv, nu, 3)
    nv, nu, _ = G.shape
    return G.reshape(-1, 3), np.array(K.grid_faces(nu, nv)), nu, nv


def rr_field(c, ax, L, W, r):
    bx = np.array([-ax[1], ax[0]])
    def f(V):
        P = V[:, [0, 2]] - c; q = np.abs(np.c_[P @ ax, P @ bx]) - np.array([L / 2 - r, W / 2 - r])
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


# inserts: all on flat areas, edges parallel to the centreline
SCOOP = dict(W=0.40, z0=-0.600, z1=-0.300, h=0.035)                    # on the centre panel (flat top |x| <= 0.235)
LOUVRE_L, LOUVRE_W, LOUVRE_R = 0.220, 0.045, 0.012
LOUVRE_X = (0.43, 0.51, 0.59, 0.67)                                     # |x| centres: outer edge 0.6925, shoulder 0.9045
LOUVRE_Z = 0.08
AX_Z = np.array([0.0, 1.0])


def cut_fields():
    out = [('scoop', rr_field(np.array([0.0, 0.5 * (SCOOP['z0'] + SCOOP['z1'])]), AX_Z, SCOOP['z1'] - SCOOP['z0'], SCOOP['W'], 0.004))]
    for i, a in enumerate(LOUVRE_X, 1):
        out.append((f'louvre L{i}', rr_field(np.array([-a, LOUVRE_Z]), AX_Z, LOUVRE_L, LOUVRE_W, LOUVRE_R)))
    return out


def _weld_clean(V, F, digits=6):
    m = trimesh.Trimesh(V, F, process=False); m.merge_vertices(digits_vertex=digits)
    Fw = np.asarray(m.faces)
    ok = (m.area_faces > 1e-10) & (Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])
    m = trimesh.Trimesh(np.asarray(m.vertices), Fw[ok], process=False); m.remove_unreferenced_vertices()
    return np.asarray(m.vertices), np.asarray(m.faces)


def build_hood(log):
    V, F, nu, nv = hood_sheet()
    cut = {}
    for name, fld in cut_fields():
        V, F, g, _ = K.split_by_field(V, F, fld(V))
        inside = g[F].mean(1) < 0; cut[name] = int(inside.sum()); F = F[~inside]
    log['cut_outs_faces_removed'] = cut
    V, F = _weld_clean(V, F)                                            # the corner column of the nose collapses: welded
    # mirror the left half (x <= 0), merge on the centre column
    m = trimesh.Trimesh(np.vstack([V, V * [-1, 1, 1]]), np.vstack([F, F[:, ::-1] + len(V)]), process=False)
    m.merge_vertices(digits_vertex=9); m.remove_unreferenced_vertices()
    V, F = np.asarray(m.vertices), np.asarray(m.faces)
    if trimesh.Trimesh(V, F, process=False).face_normals[:, 1].mean() < 0: F = F[:, ::-1]
    Vs, Fs = K.thicken(V, F, T)
    raw = trimesh.Trimesh(Vs, Fs, process=True); pieces = raw.split(only_watertight=False)
    log['hood_pieces_cm2'] = [round(float(p.area) * 1e4, 2) for p in pieces]
    big = max(pieces, key=lambda p: p.area)
    Vb, Fb = _weld_clean(np.asarray(big.vertices), np.asarray(big.faces))
    w = trimesh.Trimesh(Vb, Fb, process=True); big = max(w.split(only_watertight=False), key=lambda p: p.area)
    log['hood_watertight'] = bool(big.is_watertight)
    return K.finish(big.vertices, big.faces, crease_deg=30.0)


def f_xz(x, z): return np.array([x, float(y0(z) + section(x)), z])


def normal_xz(x, z, h=1e-3):
    a = f_xz(x + h, z) - f_xz(x - h, z); b = f_xz(x, z + h) - f_xz(x, z - h)
    n = np.cross(b, a); n /= np.linalg.norm(n); return n if n[1] > 0 else -n


def scoop():
    """constant-width scoop on the centre panel: rounded sections 35 mm high at the mouth falling to flush at the rear"""
    W, z0, z1, h = SCOOP['W'], SCOOP['z0'], SCOOP['z1'], SCOOP['h']
    rings = []
    for t in np.linspace(0, 1, 24):
        z = z0 + t * (z1 - z0); hh = h * (1 - t) ** 1.5 + 0.0015
        sec = []
        for a in np.linspace(0, np.pi, 28):
            x = -0.5 * W * np.cos(a); s = np.sin(a) ** 0.6
            sec.append(f_xz(x, z) + np.array([0, -0.004 + (hh + 0.004) * s, 0]))
        rings.append(np.array(sec))
    body = K.loft_rings(rings)
    mouth = []
    for a in np.linspace(0, np.pi, 28):
        x = -0.5 * (W - 0.03) * np.cos(a); mouth.append(f_xz(x, z0) + [0, 0.003 + (h - 0.009) * np.sin(a) ** 0.6, 0])
    mouth = np.array(mouth)
    mesh = K.loft_rings([mouth + [0, 0, -0.003], mouth + [0, 0, 0.0002]])
    return body, mesh


def louvres():
    out = []
    for i, a in enumerate(LOUVRE_X, 1):
        b, m = H.louvre(f_xz, normal_xz, np.array([-a, LOUVRE_Z]), AX_Z, L=LOUVRE_L, W=LOUVRE_W)
        out.append((i, b, m))
    return out


# ---- fender (left) -------------------------------------------------------------------------------------------------
def body_side_x(parts, zs, ys):
    """|x| of the body side at height ys[i] for station zs[i] (rays from outside), C13 truck without its lamps"""
    M = trimesh.util.concatenate([p.welded for n, p in parts.items() if n.startswith('body_3cd43a')])
    Rr = trimesh.ray.ray_triangle.RayMeshIntersector(M)
    o = np.c_[np.full(len(zs), -1.6), ys, zs]
    loc, ri, _ = Rr.intersects_location(o, np.tile([1.0, 0, 0], (len(o), 1)), multiple_hits=False)
    x = np.full(len(zs), np.nan); x[ri] = -np.asarray(loc).reshape(-1, 3)[:, 0]
    return x


def y_bottom(z):
    """fender bottom line: level at 0.74, on the body side, full length"""
    return np.full(np.shape(z), Y_FB) if np.ndim(z) else Y_FB


class Fender:
    def __init__(self, parts):
        zs = np.linspace(Z_FF, Z_FEND, 201); yb = y_bottom(zs)
        xb = body_side_x(parts, zs, yb); ok = ~np.isnan(xb)
        xb = np.where(ok, xb, np.nan)
        first = np.argmax(ok); xb[:first] = xb[first]                    # at the body's front edge itself the ray can miss
        xb = np.interp(zs, zs[~np.isnan(xb)], xb[~np.isnan(xb)])
        from scipy.ndimage import uniform_filter1d
        self.zs, self.xb = zs, np.maximum(uniform_filter1d(xb, 9, mode='nearest'), A_S)
        self.raw_xb = xb
        from f350_c13_front import cowl_edge
        self.cz, self.cx, self.cy = cowl_edge(parts)

    def x_b(self, z): return float(np.interp(z, self.zs, self.xb))

    def side(self, z, n=13):
        """the straight-down part: from GAP under the shut line to the bottom point on the body line"""
        top = np.array([A_S, float(y_shut(z)) - GAP]); bot = np.array([self.x_b(z), float(y_bottom(z))])
        t = np.linspace(0, 1, n)[:, None]; P = top + t * (bot - top)
        return np.c_[-P[:, 0], P[:, 1], np.full(n, z)]

    def upper(self, z, n_flat=13):
        """behind the hood: the full section from the cowl edge (GAP outboard of it) to GAP under the shut line"""
        a_in = float(np.interp(z, self.cz, self.cx)) + GAP
        A = np.concatenate([np.linspace(a_in, A_F, n_flat)[:-1], A_F + R * np.sin(np.linspace(0, np.pi / 2, 19))])
        P = np.c_[-A, y0(z) + section(A), np.full(len(A), z)]
        return np.vstack([P, [[-A_S, float(y_shut(z)) - GAP, z]]])


def build_fender_left(Fd, log):
    z_low = np.linspace(Z_FF, Z_REAR, 81)
    z_up = np.linspace(Z_REAR + GAP, Z_FEND, 31)
    zs = np.concatenate([z_low, z_up])
    side = np.array([Fd.side(z) for z in zs])                           # (nz, 13, 3)
    up = np.array([Fd.upper(z) for z in z_up])                          # (nzu, 32, 3); last column == side first column
    ns, nu = side.shape[1], up.shape[1]
    V1 = side.reshape(-1, 3); F1 = np.array(K.grid_faces(ns, len(zs)))
    V2 = up.reshape(-1, 3); F2 = np.array(K.grid_faces(nu, len(z_up))) + len(V1)
    m = trimesh.Trimesh(np.vstack([V1, V2]), np.vstack([F1, F2]), process=False)
    m.merge_vertices(digits_vertex=9); m.remove_unreferenced_vertices()
    V, F = np.asarray(m.vertices), np.asarray(m.faces)
    mm = trimesh.Trimesh(V, F, process=False)
    # outward: the side faces point to -x (left side), the top faces up
    if (mm.face_normals[:, 0] * mm.area_faces).sum() > 0: F = F[:, ::-1]
    Vs, Fs = K.thicken(V, F, T)
    out = trimesh.Trimesh(Vs, Fs, process=True)
    log['fender_watertight'] = bool(out.is_watertight)
    return K.finish(out.vertices, out.faces)


# ---- headlamps (left) ----------------------------------------------------------------------------------------------
# the full-width sloped cross plate behind the bumper (body_a74ea7) rises under the lamp's rear: top surface measured
# y 0.4489 at z -0.3747, rising 0.70 per metre rearward; the lamp bottom stays GAP above it (a short bottom chamfer)
PLATE_Y0, PLATE_Z0, PLATE_SLOPE = 0.4489, -0.3747, 0.70


def lamp_bottom(z): return max(Y_LB, PLATE_Y0 + GAP + PLATE_SLOPE * (float(z) - PLATE_Z0))


def lamp_section(z, k_side=8):
    """closed (a, y) outline of the housing at station z, counter-clockwise seen from the front of a left lamp"""
    yt = float(lamp_top(z)); Y_LB = lamp_bottom(z)
    side = [(A_S, yt)] + list(LAMP_SIDE)                               # top corner, straight down to the fender line, body section
    pts = [(X_LI, Y_LB), (X_LO2, Y_LB), (X_LO2, Y_LB2), (X_LB, Y_LB2)] + side[::-1] + \
          [(X_LN, yt), (X_LN, Y_LN), (X_LI, Y_LN)]
    return np.array(pts)


def lamp_housing():
    zc = PLATE_Z0 + (Y_LB - GAP - PLATE_Y0) / PLATE_SLOPE                # where the bottom chamfer starts
    zs = np.unique(np.concatenate([np.linspace(Z_F, Z_LR, 31), [zc]]))
    rings = []
    for z in zs:
        P = lamp_section(z); rings.append(np.c_[-P[:, 0], P[:, 1], np.full(len(P), z)])
    m = K.loft_rings(rings)
    return K.finish(m.vertices, m.faces, crease_deg=30.0)


def _box(lo, hi, r=0.003):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return K.rounded_box(hi - lo, r, (lo + hi) / 2, subdiv=2)


def lamp_details():
    """left lamp front parts: lens plate, two projectors with chrome rings, C-shaped DRL (inner side, top, bottom),
    amber marker on the outer side. Each part sits 0.5 mm into the housing front (one assembly)."""
    zf = Z_F
    parts = {}
    parts['lens'] = _box([-0.958, Y_LB + 0.012, zf - 0.004], [-X_LN - 0.004, 0.822, zf + 0.0005], 0.002)
    for i, yc in enumerate((0.735, 0.560)):
        ring = trimesh.creation.annulus(r_min=0.030, r_max=0.040, height=0.006, sections=40)
        ring.apply_translation([-0.835, yc, zf - 0.0045 - 0.003])
        lens = trimesh.creation.cylinder(radius=0.031, height=0.006, sections=40); lens.apply_translation([-0.835, yc, zf - 0.0055 - 0.003])
        parts[f'proj_ring{i}'] = ring; parts[f'proj_lens{i}'] = lens
    parts['drl_inner'] = _box([-0.712, 0.470, zf - 0.009], [-0.694, 0.808, zf - 0.0035], 0.004)
    parts['drl_top'] = _box([-0.905, 0.790, zf - 0.009], [-0.712, 0.808, zf - 0.0035], 0.004)
    parts['drl_bottom'] = _box([-0.905, 0.470, zf - 0.009], [-0.712, 0.488, zf - 0.0035], 0.004)
    parts['amber'] = _box([-0.952, 0.620, zf - 0.009], [-0.928, 0.780, zf - 0.0035], 0.004)
    return parts


# ---- grille shroud: its rolled outer ends lifted to the level top line ------------------------------------------------
def lift_shroud(shroud, y_top=0.834, a0=0.555, band=0.020):
    """the shroud top rolls down over its outer 10 cm (0.834 -> 0.795): the top `band` under the local top is stretched
    up so the top reaches the level line; everything lower is unchanged and the vertices keep their order"""
    V = np.asarray(shroud.vertices).copy(); a = np.abs(V[:, 0])
    bins = np.round(a / 0.002).astype(int); top = {}
    for b, y in zip(bins, V[:, 1]): top[b] = max(top.get(b, -9), y)
    yt = np.array([top[b] for b in bins]); y0b = yt - band
    k = (a > a0) & (yt < y_top - 1e-4) & (V[:, 1] > y0b)
    before = V[k, 1].copy()
    V[k, 1] = y0b[k] + (V[k, 1] - y0b[k]) * (y_top - y0b[k]) / band
    out = shroud.copy(); out.vertices = V
    return out, dict(vertices_moved=int(k.sum()), max_lift_mm=round(1000 * float((V[k, 1] - before).max()) if k.any() else 0, 1))


# ---- hood hinges: an arm under each rear corner from the hood's underside to the fender's inner face -----------------
HINGE_Z, HINGE_R, HINGE_CLEAR = 0.36, 0.006, 0.0015


def hinge_left(hood, fender):
    ya = float(y_shut(HINGE_Z)) - 0.025
    x_in = -(A_F - 0.040)
    def clear(c, m):
        pts = np.vstack([c.vertices, trimesh.sample.sample_surface_even(c, 400, seed=1)[0]])
        return trimesh.proximity.closest_point(m, pts)[1].min()
    def grow(make, own, others):
        lo, hi = 0.0, 0.12
        for _ in range(30):
            h = 0.5 * (lo + hi); c = make(h)
            if clear(c, own) > HINGE_CLEAR and all(clear(c, o) > 0.0012 for o in others): lo = h
            else: hi = h
        return lo
    P0 = np.array([x_in, ya, HINGE_Z])
    arm = lambda h: trimesh.creation.cylinder(radius=HINGE_R, segment=np.array([P0, P0 + [-h, 0, 0]]), sections=16)
    post = lambda h: trimesh.creation.cylinder(radius=HINGE_R * 0.999, segment=np.array([P0 - [0, 0.002, 0], P0 + [0, h, 0]]), sections=15)
    ha = grow(arm, fender, [hood]); hp = grow(post, hood, [fender])
    u = K.union([arm(ha), post(hp)])
    return K.finish(u.vertices, u.faces, crease_deg=40.0), dict(arm_m=round(ha, 4), post_m=round(hp, 4))


def add(parts, name, m, material, src='curve'):
    out = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), vertex_normals=np.asarray(m.vertex_normals), process=False)
    out.visual = trimesh.visual.TextureVisuals(material=material); out.metadata['source'] = src
    parts[name] = geom.Part(name, out)


# ---- lamp mount pins ---------------------------------------------------------------------------------------------
# The spec gaps (3-6 mm) leave the headlamp housing touching nothing, and the grille (which hung on the old lamp
# surrounds) with it. Each housing gets two hidden mount pins: one in the gap to the body cross plate (bottom rear),
# one in the gap to the grille (behind the grille face). A pin sits mid-gap with 1.1-1.9 mm clearance to both parts,
# so it carries the contact chain (2 mm rule) without any surface crossing or coming within 1 mm (overlap rule).
PIN_CL = 0.0015
PIN_JOBS = (('body_a74ea7', ((0.90, 0.43, -0.40), (0.99, 0.47, -0.37)), (0.95, 0.45, -0.38)),
            ('grille_0', ((0.59, 0.45, -0.72), (0.62, 0.75, -0.68)), (0.60, 0.60, -0.70)))


def _samp(m, n):
    return np.vstack([trimesh.sample.sample_surface_even(m, n, seed=3)[0], m.vertices])


def _clear(c, m):
    return trimesh.proximity.closest_point(m, _samp(c, 400))[1].min()


def _pin(A, B, others, box, prefer):
    P = _samp(A, 20000); P = P[np.all((P >= box[0]) & (P <= box[1]), 1)]
    c, d, _ = trimesh.proximity.closest_point(B, P)
    ok = (d > 0.0036) & (d < 0.0065); P, c, d = P[ok], c[ok], d[ok]
    for i in np.argsort(np.linalg.norm(P - prefer, axis=1))[:60]:
        p, q, g = P[i], c[i], d[i]; n = (q - p) / g; m = (p + q) / 2; r = g / 2 - PIN_CL - 0.0002
        for ax in np.eye(3):
            t = ax - n * np.dot(ax, n)
            if np.linalg.norm(t) < 0.5: continue
            t = t / np.linalg.norm(t)
            for L in (0.015, 0.010, 0.006):
                rod = trimesh.creation.cylinder(radius=r, segment=np.array([m - t * L / 2, m + t * L / 2]), sections=12)
                ca, cb = _clear(rod, A), _clear(rod, B)
                if 0.0011 < ca < 0.0019 and 0.0011 < cb < 0.0019 and all(_clear(rod, o) > 0.0012 for o in others):
                    return rod, dict(gap_mm=round(1000 * g, 2), radius_mm=round(1000 * r, 2), length_mm=round(1000 * L, 1),
                                     clear_lamp_mm=round(1000 * ca, 2), clear_other_mm=round(1000 * cb, 2), centre=np.round(m, 4).tolist())
    raise RuntimeError('no mount pin position found')


def lamp_mounts(parts, side):
    """mount pins for one side, built against that side's own body (the body is not exactly symmetric)"""
    s = -1.0 if side == 'L' else 1.0; nm = f'light_head_{side}_0'; lamp = parts[nm].welded; bb = lamp.bounds
    rods, log = [], {}
    for b, box, pref in PIN_JOBS:
        box = np.array(box) * [s, 1, 1]; box = np.array([box.min(0), box.max(0)])
        others = [parts[n].welded for n in parts if n not in (nm, b) and len(parts[n].welded.faces)
                  and not np.any(parts[n].welded.bounds[0] > bb[1] + 0.05) and not np.any(parts[n].welded.bounds[1] < bb[0] - 0.05)]
        rod, info = _pin(lamp, parts[b].welded, others, box, np.array(pref) * [s, 1, 1])
        rods.append(rod); log[f'{nm}<->{b}'] = info
    u = trimesh.util.concatenate(rods)
    return K.finish(u.vertices, u.faces, crease_deg=40.0), log
