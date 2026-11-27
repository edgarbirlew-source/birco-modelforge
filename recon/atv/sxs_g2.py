# Sport side-by-side (SXS / UTV) for Cross Country Chaos, the vehicle in the game logo: built the hot rod / monster truck way,
# clean analytic panels, real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Original design.
#
# Edgar 2026-11-27: "It's not supposed to be a 4wheeler. It's supposed to be a SXS atv like the logo". The logo's buggy (look only,
# no measurements taken from it): red body and roll cage, black hood centre and nose, round headlamps either side of a wide LED
# bar, five round lamps on the roof, red A-arm long-travel suspension with gold coil-overs, gold skid plate, half doors, two
# bucket seats, huge knobby tyres on black wheels. From the first brief: front and rear racks with weapon mounts, exhaust on the
# right, paint_body as the paint layer, rider position, <= 30k triangles plus a phone file.
#
# v2 (Edgar 2026-11-27 with four race-UTV photos, look only: "SXS needs to be sportier and bigger"): pro-race long-travel stance,
# 37-inch tyres far outside a low wedge body, raked cage with a flat roof, angry nose, exposed rear end with a spare.
# About 3.9 m long, 2.1 m wide, 2.0 m tall.
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up, so the nose points -Z in the file (game frame).
# usage: python3 sxs_g2.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
import sys, os, math, json
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, rbox, merge, mirror_x, obj, mat, patch
import lampkit as LK

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]
Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]



# ------------------------------------------------------------------ SPEC (metres): generic sport side-by-side proportions
S = dict(
    name='sxs',
    wheel_front=(0.90, 1.30, 0.50), wheel_rear=(0.90, -1.30, 0.50),
    tyre_r=0.50, tyre_w_front=0.35, tyre_w_rear=0.37, rim_r=0.25,
    paint=(196, 26, 24),          # logo red; the paint shop and the Workbench colour picker recolour paint_body
)
if _ca: S['paint'] = tuple(int(c) for c in _ca[0][8:].split(','))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.0, 0.24)                    # glossy body colour; no clear coat (car-game does not load KHR_materials_clearcoat)
mat('mech_hood_black', (34, 34, 37), 0.0, 0.35)             # black hood centre, nose and rear deck (the logo's two-tone)
mat('mech_plastic_black', (40, 40, 42), 0.0, 0.55)          # flares, door lowers, dash, floor
mat('mech_seat_vinyl', (34, 34, 37), 0.0, 0.62)
mat('mech_seat_grip_grey', (78, 80, 84), 0.0, 0.8)
mat('chassis_mech', (44, 44, 47), 0.35, 0.5)
mat('mech_rack_black', (46, 46, 48), 0.3, 0.45)
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)
mat('mech_skid_gold', (196, 150, 62), 1.0, 0.32)            # gold skid plate and bash guard (logo)
mat('mech_spring_gold', (222, 172, 52), 0.9, 0.3)           # coil springs (logo: gold coil-overs)
mat('mech_shock_body', (200, 204, 210), 1.0, 0.22)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('mech_exhaust_steel', (176, 168, 158), 1.0, 0.3)
mat('mech_silencer', (196, 199, 204), 1.0, 0.26)
mat('mech_exhaust_tip', (62, 62, 64), 1.0, 0.4)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('rubber_grip', (36, 36, 38), 0.0, 0.85)
mat('rim_black', (36, 36, 39), 0.6, 0.35)
mat('polished_alu', (205, 208, 212), 1.0, 0.22)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('mech_gauge_screen', (20, 26, 30), 0.0, 0.3, emit=(40, 120, 150), estr=0.6)
mat('glass', (60, 72, 80), 0.0, 0.04)                       # dash gauge cover (an open buggy has no windows)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.35
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
LK.materials(master=False)
G.mat('lamp_drive_housing', (40, 40, 42), 0.0, 0.5)

PARTS = {}          # name -> (list of VF, material, parent key, sharp)


DZ = 0.16                     # body and frame ride this much higher than the base layout (race ground clearance); wheels stay put
SUS = ('a_arms', 'knuckles_hubs', 'drive_shafts', 'shocks', 'shock_shafts', 'shock_springs')   # placed explicitly, inner ends +DZ


def put(name, VF, m, parent='body', sharp=None):
    if name not in SUS: VF = (np.asarray(VF[0], float) + [0, 0, DZ], VF[1])
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)


def n_(k, lo=4):
    return max(lo, int(round(k * Q)))


def tube(path, r, seg=None, cap=True):
    """mfgeom.tube with straight runs split under 0.3 m (long thin triangles fail Perceptifx PFX-M01 'stretched')"""
    return G.tube(polyline(path, 0.3), r, seg or n_(6, 5), cap)


def polyline(pts, step):
    """resample a polyline to points no further than step apart (straight runs stay straight)"""
    P_ = np.asarray(pts, float); out = [P_[0]]
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / step)))
        for j in range(1, k + 1): out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
    return np.array(out)


def bent(pts, r_bend=0.04, n=3):
    """tube centre line with rounded bends (bent tubing, not mitred): each corner replaced by a short arc"""
    P_ = np.asarray(pts, float); out = [P_[0]]
    for i in range(1, len(P_) - 1):
        a, b, c = P_[i - 1], P_[i], P_[i + 1]
        u = (a - b); v = (c - b); la, lc = np.linalg.norm(u), np.linalg.norm(v); u /= la; v /= lc
        d = min(r_bend, la * 0.45, lc * 0.45)
        p0, p1 = b + u * d, b + v * d
        for t in np.linspace(0, 1, n + 2):
            out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p1)
    out.append(P_[-1]); return np.array(out)


def cyl(a, b, r, seg=None, cap=True):
    return tube([a, b], r, seg, cap)


def cbox(c, size, ch=0.004):
    """chamfered box (crisp machined part, 44 triangles): the hull of each corner split three ways"""
    from scipy.spatial import ConvexHull
    h = np.asarray(size, float) / 2; ch = min(ch, *(h * 0.45)); pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for k in range(3):
                    d = np.array([sx * h[0], sy * h[1], sz * h[2]]); d[k] -= np.sign(d[k]) * ch; pts.append(d)
    pts = np.array(pts); hull = ConvexHull(pts)
    return pts + np.asarray(c, float), [tuple(int(i) for i in t) for t in hull.simplices]


def prism(poly_yz, x0, x1, chamfer=0.004):
    """flat panel: a (y, z) outline extruded across x from x0 to x1, chamfered rim (crisp, machined edge)"""
    poly = np.asarray(poly_yz, float); dense = []          # split long outline edges and long spans: no long thin triangles
    for i in range(len(poly)):
        p0, p1 = poly[i], poly[(i + 1) % len(poly)]; k = max(1, int(math.ceil(np.linalg.norm(p1 - p0) / 0.4)))
        dense += [p0 + (p1 - p0) * j / k for j in range(k)]
    poly = np.array(dense); c = poly.mean(0); nn = len(poly)
    inner = c + (poly - c) * (1 - chamfer / max(1e-6, np.linalg.norm(poly - c, axis=1).mean()))
    xs = (x0, x0 + (x1 - x0) * 0.25, x1 - (x1 - x0) * 0.25, x1) if chamfer else (x0, x1)
    if abs(x1 - x0) > 0.6: xs = (xs[0], xs[1]) + tuple(np.linspace(xs[1], xs[-2], int(math.ceil(abs(xs[-2] - xs[1]) / 0.45)) + 1)[1:-1]) + (xs[-2], xs[-1])
    rings = []
    for k, x in enumerate(xs):
        pp = inner if (chamfer and k in (0, len(xs) - 1)) else poly
        rings.append(np.c_[np.full(nn, x), pp[:, 0], pp[:, 1]])
    return loft(rings, cap0=True, cap1=True)


# ------------------------------------------------------------------ body panels: height fields with a crisp cross profile
def sample_axis(bps, n, extra=0.006, crisp_pair=False):
    """samples over [bps[0], bps[-1]]: n spread evenly plus a pair hugging every inner breakpoint, so the breaks stay crisp"""
    xs = list(np.linspace(bps[0], bps[-1], n))
    for b in bps[1:-1]: xs += [b - extra, b + extra] if crisp_pair else [b - extra, b, b + extra]
    return np.unique(np.round(np.clip(xs, bps[0], bps[-1]), 5))


def shell(us, ys, X, Z, thick=0.008):
    """grid (y rows, u columns) -> closed thin slab, offset along the surface normal (inside = underside)"""
    Gd = np.zeros((len(ys), len(us), 3))
    for i, y in enumerate(ys):
        for j, u in enumerate(us):
            x = X(u, y); Gd[i, j] = (x, y, Z(x, y))
    gu = np.gradient(Gd, axis=1); gy = np.gradient(Gd, axis=0)
    nr = np.cross(gu, gy); nr /= np.linalg.norm(nr, axis=2, keepdims=True) + 1e-12
    nr *= np.sign(nr[..., 2:3] + 1e-9)          # outward = up
    return patch(Gd, thick, nr)



def arm(inner_a, inner_b, outer, r=0.014):
    return merge(tube(bent([inner_a, outer, inner_b], 0.03, 2), r), cyl(inner_a, inner_b, r * 0.7, n_(8, 5)))


def coilover(lo, hi, R=0.034):
    """coil-over shock: polished body + reservoir up top, chrome shaft, red coil spring, eyes at both ends"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); ax = hi - lo; L = np.linalg.norm(ax); e = ax / L
    body = cyl(lo + e * L * 0.46, hi - e * 0.02, 0.022, n_(10, 7))
    res = cyl(hi - e * 0.03 + np.cross(e, [0, 1.0, 0]) * 0.0 + [0, 0, 0], hi - e * 0.03 + np.array([0, 0, 0]), 0.0) if False else None
    cap = cyl(hi - e * 0.12, hi - e * 0.02, 0.026, n_(10, 7))
    shaft = cyl(lo + e * 0.02, lo + e * L * 0.50, 0.008, n_(8, 6))
    seat_lo = cyl(lo + e * 0.07, lo + e * 0.085, R + 0.006, n_(10, 7))
    seat_hi = cyl(hi - e * 0.135, hi - e * 0.12, R + 0.006, n_(10, 7))
    # spring helix
    up = np.array([0, 0, 1.0]) if abs(e[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(e, up); u /= np.linalg.norm(u); v = np.cross(e, u)
    turns = 5 if Q >= 0.8 else 4; pts = []
    z0, z1 = 0.085, L - 0.135; npt = turns * n_(6, 6)
    for i in range(npt + 1):
        t = i / npt; a = 2 * math.pi * turns * t
        pts.append(lo + e * (z0 + (z1 - z0) * t) + R * (math.cos(a) * u + math.sin(a) * v))
    spring = G.tube(np.array(pts), 0.0065, 4)
    eyes = merge(cyl(lo - u * 0.015, lo + u * 0.015, 0.012, 8), cyl(hi - u * 0.015, hi + u * 0.015, 0.012, 8))
    return merge(body, cap, seat_lo, seat_hi, eyes), shaft, spring



def wheel(side, width):
    """knobby off-road tyre on a black 12-inch alloy with a polished beadlock ring. Local frame: axle along x (side = outer face)"""
    seg = n_(20, 14); R = S['tyre_r']; Rc = R - 0.024; hw = width / 2; rr = S['rim_r']
    parts = []                                                     # (V, F, material index)
    # carcass
    prof = [(rr + 0.004, -hw * 0.80), (rr + 0.035, -hw * 0.98), (Rc - 0.05, -hw * 1.0), (Rc - 0.012, -hw * 0.96), (Rc, -hw * 0.82),
            (Rc, hw * 0.82), (Rc - 0.012, hw * 0.96), (Rc - 0.05, hw * 1.0), (rr + 0.035, hw * 0.98), (rr + 0.004, hw * 0.80)]
    V, F = lathe(prof, seg, 'x'); parts.append((V, F, 0))
    # knobs: staggered rows across the tread + shoulder blocks that wrap the sidewall
    nk = n_(16, 12)
    def knob(a, x, wa, wx, h, r0):
        ca, sa = math.cos(a), math.sin(a); t = np.array([0, -sa, ca]); n = np.array([0, ca, sa]); ax = np.array([1.0, 0, 0])
        pts = []
        for lev, sc in ((0.0, 1.0), (1.0, 0.78)):
            for dx, dt in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                pts.append(n * (r0 + h * lev - 0.004 * (1 - lev)) + ax * (x + dx * wx / 2 * sc) + t * (dt * wa / 2 * sc))
        Fk = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]     # no base face: it sits in the carcass
        return np.array(pts), Fk
    KV = []
    for k in range(nk):
        a = 2 * math.pi * k / nk; a2 = a + math.pi / nk
        for x in (-hw * 0.46, hw * 0.46): KV.append(knob(a, x, 0.064, hw * 0.62, 0.024, Rc))
        KV.append(knob(a2, 0.0, 0.060, hw * 0.50, 0.024, Rc))
        if Q >= 0.8 and k % 2 == 0:
            for sx in (-1, 1): KV.append(knob(a2, sx * hw * 0.93, 0.056, 0.030, 0.026, Rc - 0.018))   # shoulder blocks (full file only)
    V, F = merge(*KV); parts.append((V, F, 0))
    # rim barrel (black) and dish
    prof = [(rr + 0.008, -hw * 0.86), (rr - 0.004, -hw * 0.80), (rr - 0.012, -hw * 0.6), (rr - 0.012, hw * 0.55), (rr - 0.004, hw * 0.80),
            (rr + 0.008, hw * 0.86)]
    V, F = lathe(prof, seg, 'x'); parts.append((V, F, 2))
    xo = hw * 0.30                                                 # wheel face (dished outward)
    V, F = lathe([(0.05, xo - 0.035), (0.075, xo - 0.03), (rr - 0.02, xo - 0.035), (rr - 0.012, xo - 0.05)], seg, 'x'); parts.append((V, F, 2))
    # beadlock ring with bolts (outer face)
    V, F = lathe([(rr - 0.012, hw * 0.86), (rr + 0.016, hw * 0.86), (rr + 0.018, hw * 0.93), (rr - 0.010, hw * 0.93)], seg, 'x')
    parts.append((V, F, 3))
    nb = 6 if Q >= 0.8 else 0; BV = []          # beadlock bolts: full file only
    for k in range(nb):
        a = 2 * math.pi * (k + 0.5) / nb; c = np.array([hw * 0.94, math.cos(a) * (rr + 0.003), math.sin(a) * (rr + 0.003)])
        BV.append(cyl(c - [0.006, 0, 0], c + [0.006, 0, 0], 0.0055, 6))
    if BV: V, F = merge(*BV); parts.append((V, F, 3))
    # six angular spokes
    SV = []
    for k in range(6):
        a = 2 * math.pi * k / 6; ca, sa = math.cos(a), math.sin(a)
        rad = np.array([0, ca, sa]); tg = np.array([0, -sa, ca])
        pts = []
        for x in (xo - 0.04, xo - 0.012):
            for rd, hwid in ((0.05, 0.026), (rr - 0.016, 0.014)):
                for sg in (-1, 1): pts.append(np.array([x, 0, 0]) + rad * rd + tg * sg * hwid)
        # order: x0: (in-, in+, out-, out+) ; x1 same
        Vb = np.array(pts); Fb = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        SV.append((Vb, Fb))
    V, F = merge(*SV); parts.append((V, F, 2))
    # hub and centre cap, four lug nuts
    V, F = lathe([(0.0, xo - 0.005), (0.035, xo - 0.006), (0.05, xo - 0.02), (0.055, xo - 0.04)], n_(16, 10), 'x'); parts.append((V, F, 3))
    LV = []
    for k in range(4 if Q >= 0.8 else 0):
        a = 2 * math.pi * (k + 0.5) / 4; c = np.array([xo - 0.012, math.cos(a) * 0.042, math.sin(a) * 0.042])
        LV.append(cyl(c - [0.01, 0, 0], c + [0.008, 0, 0], 0.0075, 6))
    if LV: V, F = merge(*LV); parts.append((V, F, 4))
    Vs, Fs, mi = [], [], []; o = 0
    for V, F, m in parts:
        V = np.asarray(V, float).copy(); V[:, 0] *= side
        F = [tuple(reversed(f)) for f in F] if side < 0 else F
        Vs.append(V); Fs += [tuple(i + o for i in f) for f in F]; mi += [m] * len(F); o += len(V)
    return np.concatenate(Vs), Fs, mi





# ------------------------------------------------------------------ v2 race body: crisp polygon sections lofted along y
def ring(pts_half):
    """closed section from a right-half outline that runs bottom centre -> top centre (x >= 0); mirrored for the left"""
    R = list(pts_half); L = [(-x, z) for x, z in reversed(R[1:-1])]
    return R + L


def hull(stations, cap0=True, cap1=True, mirror=False):
    """stations: [(y, [(x, z) ...])] same point count each -> closed loft along y"""
    rings = [np.array([(x, y, z) for x, z in pts]) for y, pts in stations]
    VF = loft(rings, cap0=cap0, cap1=cap1)
    return merge(VF, mirror_x(*VF)) if mirror else VF


NOSE = [  # y, hw_bottom, z_bottom, hw_crease, z_crease, hw_top, z_top, z_ridge
    (0.70, 0.46, 0.40, 0.66, 0.80, 0.54, 1.08, 1.14), (1.00, 0.44, 0.41, 0.62, 0.76, 0.50, 1.00, 1.05),
    (1.30, 0.40, 0.43, 0.56, 0.72, 0.44, 0.94, 0.98), (1.52, 0.35, 0.45, 0.50, 0.67, 0.39, 0.88, 0.91),
    (1.70, 0.28, 0.50, 0.40, 0.62, 0.30, 0.80, 0.82), (1.78, 0.22, 0.54, 0.30, 0.62, 0.22, 0.74, 0.75)]
NOSE_Y = [s[0] for s in NOSE]
nose_at = lambda y, k: float(np.interp(y, NOSE_Y, [s[k] for s in NOSE]))


def nose():
    """wedge nose in paint (crease line along each side, peaked top) with a black centre panel standing proud of it"""
    st = [(y, ring([(0, zb), (hb, zb), (hc, zc), (ht, zt), (0, zr)])) for y, hb, zb, hc, zc, ht, zt, zr in NOSE]
    shell_ = hull(st)
    hp = []
    for y, hb, zb, hc, zc, ht, zt, zr in NOSE[:-1]:
        w = ht * 0.78; ze = zr + (zt - zr) * 0.78
        hp.append((y, [(0, zr - 0.006), (w, ze - 0.006), (w, ze + 0.010), (0, zr + 0.012), (-w, ze + 0.010), (-w, ze - 0.006)]))
    hood = hull([(y + (0.01 if i == 0 else 0), p) for i, (y, p) in enumerate(hp)])
    return shell_, hood


def fender(c, R, a0, a1, x0, x1, n):
    """fender band arcing over a wheel: a crisp four-sided section swept along the arc (angles from +y, about the axle)"""
    rings = []
    for a in np.linspace(math.radians(a0), math.radians(a1), n):
        ry, rz = math.cos(a), math.sin(a)
        sec = [(x0, R - 0.08), (x0, R), (x1 - 0.03, R + 0.02), (x1, R - 0.05)]
        rings.append(np.array([(x, c[1] + r * ry, c[2] + r * rz) for x, r in sec]))
    VF = loft(rings, cap0=True, cap1=True)
    return merge(VF, mirror_x(*VF))


def belt(y): return 1.06 + (0.72 - y) / 1.72 * 0.26
def crease(y): return 0.58 + (0.72 - y) / 1.72 * 0.40


def side_pods():
    """door pods: paint upper with a wedge belt line rising to the rear and an outward crease, black lower rising the same way"""
    up, lo = [], []
    for y in (0.72, 0.30, -0.10, -0.50, -0.72, -0.86, -1.00):
        zb = belt(y); zc = crease(y)
        if y < -0.72: zc = max(zc, 1.00 + (-0.72 - y) * 0.5)
        up.append((y, [(0.48, zc), (0.48, zb + 0.02), (0.64, zb), (0.77, zb - 0.20), (0.73, zc)]))
        if y >= -0.72: lo.append((y, [(0.48, 0.38), (0.48, zc), (0.73, zc), (0.69, 0.47), (0.60, 0.38)]))
    U = hull([(y, p) for y, p in up], mirror=True)
    L = hull([(y, p) for y, p in lo], mirror=True)
    vents = []
    for s in (-1, 1):
        poly = [(-0.62, 1.00), (-0.92, 1.12), (-0.98, 1.05), (-0.70, 0.93)]
        VF = prism([(y, z + 0.10) for y, z in poly], 0.762, 0.776, 0.002)
        vents.append(VF if s > 0 else mirror_x(*VF))
        poly2 = [(0.40, 0.60), (-0.30, 0.70), (-0.34, 0.66), (0.36, 0.56)]
        VF = prism(poly2, 0.730, 0.742, 0.002)
        vents.append(VF if s > 0 else mirror_x(*VF))
    return U, L, merge(*vents)


def tail():
    st = []
    for y, hw, zb, zt in ((-0.95, 0.46, 0.70, 1.08), (-1.40, 0.43, 0.72, 1.04), (-1.58, 0.36, 0.78, 0.98), (-1.66, 0.30, 0.82, 0.92)):
        st.append((y, ring([(0, zb), (hw * 0.85, zb), (hw, zb + 0.06), (hw, zt - 0.04), (hw * 0.8, zt), (0, zt + 0.01)])))
    return hull(st)


def cockpit():
    dash = prism([(0.66, 0.985), (0.64, 1.10), (0.50, 1.15), (0.40, 1.12), (0.38, 0.95), (0.48, 0.70), (0.62, 0.62)], -0.52, 0.52, 0.006)
    floor = prism([(0.70, 0.36), (0.70, 0.42), (-0.95, 0.42), (-0.95, 0.36)], -0.52, 0.52, 0.0)
    fire = prism([(-0.86, 0.42), (-0.86, 1.20), (-0.92, 1.20), (-0.92, 0.42)], -0.50, 0.50, 0.004)    # firewall behind the seats
    return merge(dash, floor, fire)


def bucket(xc):
    nc = n_(4, 3); rings = []
    for y in np.linspace(-0.40, 0.12, n_(6, 4)):
        end = min(1.0, (y + 0.40) / 0.04, (0.12 - y) / 0.06); k = 0.7 + 0.3 * math.sqrt(max(end, 0))
        p = LK.rrect(0.46 * k, 0.11 * k, 0.035, nc); rings.append(np.c_[p[:, 0] + xc, np.full(len(p), y), p[:, 1] + 0.565])
    cushion = loft(rings, cap0=True, cap1=True); rings = []
    for t in np.linspace(0, 1, n_(7, 5)):
        z = 0.58 + 0.62 * t; yb = -0.40 - 0.15 * t
        w = 0.50 - 0.08 * t if t < 0.75 else 0.40 - 0.20 * (t - 0.75)
        end = min(1.0, (1 - t) / 0.08 + 0.3); p = LK.rrect(w * min(1, end), 0.12, 0.04, nc)
        rings.append(np.c_[p[:, 0] + xc, p[:, 1] + yb, np.full(len(p), z)])
    back = loft(rings, cap0=True, cap1=True)
    base = cbox((xc, -0.15, 0.46), (0.36, 0.42, 0.08), 0.01)
    return merge(cushion, back), base


def steering():
    x = -0.34; c = np.array([x, 0.27, 1.10]); n = np.array([0, -0.75, 0.66]); n /= np.linalg.norm(n)
    u = np.array([1.0, 0, 0]); v = np.cross(n, u)
    ring_pts = [c + 0.17 * (math.cos(a) * u + math.sin(a) * v) for a in np.linspace(0, 2 * math.pi, n_(16, 12) + 1)]
    rim = G.tube(np.array(ring_pts), 0.016, n_(8, 6), False)
    spokes = merge(*[tube([c, c + 0.16 * (math.cos(a) * u + math.sin(a) * v)], 0.010, 6) for a in (0.0, math.pi, 1.5 * math.pi)])
    hub = cyl(c - n * 0.01, c + n * 0.04, 0.045, n_(10, 8))
    column = cyl(c + n * 0.03, (x, 0.47, 1.02), 0.022, n_(8, 6))
    tilt = np.array([0, -0.6, 0.8]); tilt /= np.linalg.norm(tilt)
    gp = LK.place(cbox((0, 0, 0), (0.16, 0.035, 0.08), 0.008), (x, 0.47, 1.15), tilt, up=(0, 1, 0))
    gs = LK.place(LK.box((0, 0.0182, 0), (0.13, 0.001, 0.055)), (x, 0.47, 1.15), tilt, up=(0, 1, 0))
    gg = LK.place(LK.box((0, 0.0198, 0), (0.14, 0.0016, 0.062)), (x, 0.47, 1.15), tilt, up=(0, 1, 0))
    return rim, merge(spokes, hub, column), gp, gs, gg


ROOF_Z = 1.84
def cage():
    """race cage in body colour: raked A-pillars from the cowl, flat roof, B-pillars, braces to the rear shock towers, roof panel"""
    T = []; r = 0.026
    for s in (-1, 1):
        T.append(tube(bent([(s * 0.56, 0.80, 1.04), (s * 0.62, 0.12, ROOF_Z), (s * 0.64, -0.80, ROOF_Z), (s * 0.62, -0.95, 1.12)], 0.10, 3), r))
        T.append(tube([(s * 0.64, -0.70, ROOF_Z), (s * 0.46, -1.55, 1.10)], r * 0.85))
        T.append(tube([(s * 0.60, -0.45, ROOF_Z), (s * 0.62, -0.93, 1.30)], r * 0.7))            # gusset
        T.append(tube([(s * 0.62, -0.95, 1.20), (s * 0.46, -1.50, 1.12)], r * 0.8))
    for a, b in (((-0.62, 0.12, ROOF_Z), (0.62, 0.12, ROOF_Z)), ((-0.64, -0.80, ROOF_Z), (0.64, -0.80, ROOF_Z)),
                 ((-0.63, -0.93, 1.32), (0.63, -0.93, 1.32)), ((-0.63, -0.86, 1.76), (0.63, -0.93, 1.34)),
                 ((-0.46, -1.52, 1.11), (0.46, -1.52, 1.11))):
        T.append(tube([a, b], r * 0.85))
    roof = prism([(0.20, ROOF_Z + 0.024), (0.14, ROOF_Z + 0.044), (-0.84, ROOF_Z + 0.044), (-0.86, ROOF_Z + 0.024)], -0.66, 0.66, 0.006)
    return merge(*T), roof


def light_bar():
    out = {}
    bar = merge(tube([(-0.56, 0.18, ROOF_Z + 0.05), (0.56, 0.18, ROOF_Z + 0.05)], 0.016),
                *[tube([(x, 0.14, ROOF_Z + 0.04), (x, 0.18, ROOF_Z + 0.05)], 0.012, 6) for x in (-0.50, 0.50)])
    for x in np.linspace(-0.44, 0.44, 5):
        for k, vfs in LK.round_lamp(0.068, depth=0.07, q=min(Q, 0.42)).items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, 0.26, ROOF_Z + 0.10), (0, 1, 0)))
    return bar, out


def headlamps():
    """angry slit lamps in the nose flanks and a four-cell LED pod in the bumper hoop"""
    out = {}
    for s in (-1, 1):
        n = np.array([s * 0.55, 1.0, 0.12]); n /= np.linalg.norm(n)
        for k, vfs in LK.rect_headlamp(0.22, 0.050, r=0.010, cells=2, bezel=0.008, stand=0.014, q=min(Q, 0.55)).items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (s * 0.37, 1.57, 0.72), n))
    for k, vfs in LK.rect_headlamp(0.36, 0.085, r=0.012, cells=4 if Q >= 0.8 else 2, bezel=0.010, stand=0.020, q=min(Q, 0.55)).items():
        for VF in vfs: LK.add_to(out, k, LK.place(VF, (0, 1.795, 0.63), (0, 1, 0.05)))
    return out


def taillamps():
    out = {}; n = np.array([0, -1.0, 0.25]); n /= np.linalg.norm(n)
    for x in (-0.19, 0.19):
        for k, vfs in LK.tail_lamp(0.16, 0.045, r=0.010, cells=1, bezel=0.006, stand=0.012, q=Q).items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, -1.65, 0.865), n))
    return out


# ------------------------------------------------------------------ chassis
YF, YR, ZW = S['wheel_front'][1], S['wheel_rear'][1], S['tyre_r']
def frame():
    T = []; r = 0.022; tb = lambda p, r_: G.tube(polyline(p, 0.3), r_, n_(6, 5))
    for s in (-1, 1):
        T.append(tb(bent([(s * 0.26, 1.76, 0.50), (s * 0.28, 1.58, 0.36), (s * 0.40, 0.70, 0.34), (s * 0.40, -0.90, 0.34),
                          (s * 0.28, -1.40, 0.42), (s * 0.26, -1.62, 0.62)], 0.10), r))
        T.append(tb(bent([(s * 0.30, 0.62, 0.36), (s * 0.84, 0.60, 0.44), (s * 0.84, -0.66, 0.44), (s * 0.30, -0.68, 0.36)], 0.08), 0.026))
        T.append(tb([(s * 0.30, 1.50, 0.40), (s * 0.30, 1.40, 0.90)], r))                          # front shock towers
        T.append(tb([(s * 0.30, 1.40, 0.90), (s * 0.56, 0.80, 1.04)], r))
    for y, z in ((1.40, 0.90), (1.60, 0.40), (YF, 0.36), (0.0, 0.34), (-0.90, 0.34), (YR, 0.40), (-1.58, 0.58)):
        x = 0.28 if y > 1.0 or y < -1.0 else 0.40
        T.append(tb([(-x, y, z), (x, y, z)], r * 0.9))
    return merge(*T)


def bumpers():
    fb = tube(bent([(-0.42, 1.66, 0.42), (-0.36, 1.85, 0.50), (0.36, 1.85, 0.50), (0.42, 1.66, 0.42)], 0.06, 2), 0.024)
    hoop = tube(bent([(-0.30, 1.78, 0.50), (-0.27, 1.86, 0.75), (0.27, 1.86, 0.75), (0.30, 1.78, 0.50)], 0.05, 2), 0.020)
    rb = tube(bent([(-0.38, -1.54, 0.62), (-0.32, -1.74, 0.70), (0.32, -1.74, 0.70), (0.38, -1.54, 0.62)], 0.06, 2), 0.022)
    skid = prism([(1.83, 0.47), (1.76, 0.36), (1.36, 0.29), (1.36, 0.33), (1.72, 0.44)], -0.34, 0.34, 0.008)
    return merge(fb, hoop, rb), skid


def suspension():
    arms, shocks, shafts, springs, knk, cv = [], [], [], [], [], []
    for s in (-1, 1):
        # front: long double A-arms out to the knuckle
        D = DZ
        arms.append(arm((s * 0.28, YF + 0.22, 0.40 + D), (s * 0.28, YF - 0.22, 0.40 + D), (s * 0.76, YF, 0.33), 0.022))
        arms.append(arm((s * 0.30, YF + 0.18, 0.64 + D), (s * 0.30, YF - 0.18, 0.64 + D), (s * 0.74, YF, 0.60), 0.018))
        b, sh, sp = coilover((s * 0.62, YF - 0.04, 0.40 + D * 0.3), (s * 0.32, YF + 0.06, 0.88 + D), R=0.050)
        shocks.append(b); shafts.append(sh); springs.append(sp)
        # rear: trailing arm from the cab to the hub, two radius rods, coil-over up to the cage
        ym = (YR - 0.42) / 2
        arms.append(merge(tube([(s * 0.56, -0.42, 0.50 + D), (s * 0.70, ym + 0.2, 0.48 + D * 0.55)], 0.032),
                          cbox((s * 0.72, ym - 0.05, 0.47 + D * 0.4), (0.06, 0.40, 0.10), 0.012),
                          tube([(s * 0.72, ym - 0.24, 0.47 + D * 0.25), (s * 0.74, YR + 0.06, 0.46)], 0.030)))
        arms.append(merge(tube([(s * 0.26, YR + 0.08, 0.36 + D), (s * 0.72, YR, 0.33)], 0.016), tube([(s * 0.26, YR + 0.06, 0.62 + D), (s * 0.70, YR, 0.60)], 0.016)))
        b, sh, sp = coilover((s * 0.70, YR + 0.28, 0.50 + D * 0.15), (s * 0.50, -0.96, 1.22 + D), R=0.050)
        shocks.append(b); shafts.append(sh); springs.append(sp)
        for yc in (YF, YR):
            knk.append(cbox((s * 0.75, yc, 0.47), (0.06, 0.10, 0.32), 0.012))
            knk.append(cyl((s * 0.74, yc, ZW), (s * 0.80, yc, ZW), 0.075, n_(14, 8)))
            cv.append(tube([(s * 0.10, yc, ZW - 0.02 + D), (s * 0.74, yc, ZW)], 0.020))
            cv.append(cyl((s * 0.12, yc, ZW - 0.02 + D), (s * 0.20, yc, ZW - 0.02 + D * 0.88), 0.034, n_(8, 6)))
            cv.append(cyl((s * 0.62, yc, ZW + D * 0.18), (s * 0.70, yc, ZW + D * 0.06), 0.034, n_(8, 6)))
    for yc in (YF, YR): cv.append(cbox((0, yc, ZW - 0.02 + D), (0.20, 0.22, 0.20), 0.02))
    return merge(*arms), merge(*shocks), merge(*shafts), merge(*springs), merge(*knk), merge(*cv)


def engine():
    cases = cbox((0.0, -1.20, 0.62), (0.56, 0.50, 0.36), 0.03)
    head = cbox((0.0, -1.16, 0.86), (0.36, 0.30, 0.12), 0.02)
    cvt = cbox((-0.34, -1.18, 0.60), (0.09, 0.50, 0.32), 0.03)
    prop = cyl((0, -0.95, 0.45), (0, YF, 0.45), 0.026, n_(8, 6))
    return merge(cases, prop), merge(head, cvt)


def exhaust():
    """high-mount silencer poking out the right rear"""
    path = bent([(0.16, -1.08, 0.90), (0.26, -1.16, 0.94), (0.30, -1.30, 0.98)], 0.06, 3)
    header = G.tube(polyline(path, 0.09), 0.028, n_(8, 6), True)
    a, b = np.array([0.30, -1.30, 0.98]), np.array([0.33, -1.64, 1.05]); e = (b - a) / np.linalg.norm(b - a)
    L = float(np.linalg.norm(b - a))
    prof = [(0.0, 0.0), (0.05, 0.0), (0.066, 0.02), (0.068, 0.05), (0.068, L - 0.04), (0.064, L - 0.01), (0.05, L), (0.0, L)]
    V, F = lathe(prof, n_(18, 10), 'y'); ex = np.cross(e, [0, 0, 1.0]); ex /= np.linalg.norm(ex); ez = np.cross(ex, e)
    can = (a + V[:, :1] * ex + V[:, 1:2] * e + V[:, 2:3] * ez, F)
    straps = merge(*[cyl(a + e * t, a + e * (t + 0.014), 0.071, n_(18, 10)) for t in (0.07, L - 0.10)])
    tip = merge(cyl(b - e * 0.01, b + e * 0.07, 0.030, n_(12, 8)), cyl(b, b + e * 0.071, 0.024, n_(12, 8), cap=False))
    return header, can, straps, tip


def racks():
    def rack(y0, y1, half, z, posts, slats):
        slats = slats if Q >= 0.8 else 2
        T = [tube(bent([(-half, y0, z - 0.03), (-half, y0, z), (-half, y1, z), (half, y1, z), (half, y0, z), (half, y0, z - 0.03)], 0.03, 2), 0.014)]
        T.append(tube([(-half, y0, z), (half, y0, z)], 0.014))
        for k in range(1, slats + 1):
            y = y0 + (y1 - y0) * k / (slats + 1); T.append(tube([(-half, y, z), (half, y, z)], 0.009, 6))
        for x in (-half * 0.45, half * 0.45): T.append(tube([(x, y0, z), (x, y1, z)], 0.009, 6))
        for p in posts: T.append(tube([p, (p[0], p[1], z)], 0.013))
        return T
    FZ, RZ = 1.08, 1.20
    f = rack(1.02, 1.46, 0.24, FZ, [(-0.20, 1.05, nose_at(1.05, 7) - 0.02), (0.20, 1.05, nose_at(1.05, 7) - 0.02),
                                    (-0.20, 1.43, nose_at(1.43, 7) - 0.02), (0.20, 1.43, nose_at(1.43, 7) - 0.02)], 2)
    r = rack(-1.28, -1.66, 0.44, RZ, [(-0.28, -1.62, 0.94), (0.28, -1.62, 0.94), (-0.28, -1.30, 1.02), (0.28, -1.30, 1.02)], 2)
    pads = merge(cbox((0, 1.24, FZ + 0.010), (0.18, 0.18, 0.008), 0.003), cbox((0, -1.47, RZ + 0.010), (0.26, 0.26, 0.008), 0.003))
    return merge(*f), merge(*r), pads, FZ + 0.014, RZ + 0.014


def spare():
    """spare tyre standing behind the cab on the rear braces (race-truck look); knob-free carcass to keep the triangle budget"""
    R = S['tyre_r'] * 0.92; hw = 0.15; seg = n_(18, 12); rr = S['rim_r']
    V, F = lathe([(rr, -hw * 0.8), (R - 0.05, -hw), (R, -hw * 0.7), (R, hw * 0.7), (R - 0.05, hw), (rr, hw * 0.8)], seg, 'x')
    Vr, Fr = lathe([(rr, -hw * 0.8), (rr - 0.01, -0.02), (0.05, 0.0), (rr - 0.01, 0.02), (rr, hw * 0.8)], seg, 'x')
    def put_(VF):
        V_, F_ = VF; V_ = np.asarray(V_, float)
        rot = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.0]])       # axle along y
        tilt = math.radians(18); rx = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]])
        return (V_ @ rot.T) @ rx.T + np.array([0, -1.10, 1.36]), F_
    return put_((V, F)), put_((Vr, Fr))


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e_ = bpy.data.objects.new(k, None); G.COLL.objects.link(e_); e_.parent = root; NODES[k] = e_

NOSE_SHELL, HOOD = nose()
put('nose', NOSE_SHELL, 'paint_body', sharp=14); put('hood_black', HOOD, 'mech_hood_black', sharp=14)
cF, cR = S['wheel_front'], S['wheel_rear']
put('fenders_front', fender((0, cF[1], cF[2] - DZ), ZW + 0.10, 30, 150, 0.74, 1.04, n_(10, 7)), 'paint_body', sharp=14)
put('fenders_rear', fender((0, cR[1], cR[2] - DZ), ZW + 0.10, 35, 145, 0.74, 1.06, n_(9, 7)), 'mech_plastic_black', sharp=14)
PU, PL, VENTS = side_pods()
put('side_pods', PU, 'paint_body', sharp=14); put('side_pod_lowers', PL, 'mech_plastic_black', sharp=14)
put('side_intakes', VENTS, 'mech_hood_black', sharp=40)
put('tail_deck', tail(), 'mech_hood_black', sharp=14)
put('dash_floor', cockpit(), 'mech_plastic_black', sharp=40)
for nm, xc in (('seat_driver', -0.34), ('seat_passenger', 0.34)):
    sb, base = bucket(xc); put(nm, sb, 'mech_seat_vinyl'); put('seat_bases', base, 'chassis_mech', sharp=40)
rim, hubcol, gp, gs, gg = steering()
put('steering', merge(rim, hubcol), 'rubber_grip')        # never 'wheel' in a node name: car-game spins every node named *wheel*
put('gauge_pod', gp, 'mech_plastic_black', sharp=40); put('gauge_screen', gs, 'mech_gauge_screen'); put('gauge_glass', gg, 'glass')
CAGE, ROOF = cage(); put('roll_cage', CAGE, 'paint_body'); put('roof_panel', ROOF, 'paint_body', sharp=40)
bar, lb = light_bar(); put('light_bar_mount', bar, 'chassis_mech')
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
           'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail',
           'lamp_drive_housing': 'lamp_drive_housing', 'lamp_drive_rim': 'chrome_bright', 'lamp_drive_reflector': 'lamp_reflector',
           'lamp_drive_bulb': 'lamp_bulb', 'lamp_drive': 'lamp_head_lens', 'lamp_head_housing': 'lamp_drive_housing'}
for k, vfs in list(lb.items()):
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_roof'), VF, KIT_MAT[k])
for k, vfs in headlamps().items():
    for VF in vfs: put(k, VF, KIT_MAT[k])
for k, vfs in taillamps().items():
    for VF in vfs: put(k, VF, KIT_MAT[k])

put('frame', frame(), 'chassis_mech', 'chassis')
bmp, skid = bumpers(); put('bumpers', bmp, 'chassis_mech', 'chassis'); put('skid_plate', skid, 'mech_skid_gold', 'chassis', sharp=40)
arms_, shk, shafts, springs, knk, cv = suspension()
put('a_arms', arms_, 'paint_body', 'chassis')      # logo: red arms (follow the paint)
put('shocks', shk, 'mech_shock_body', 'chassis')
put('shock_shafts', shafts, 'chrome', 'chassis'); put('shock_springs', springs, 'mech_spring_gold', 'chassis')
put('knuckles_hubs', knk, 'mech_gunmetal', 'chassis', sharp=40); put('drive_shafts', cv, 'chassis_mech', 'chassis')
ec, eh = engine(); put('engine', ec, 'mech_gunmetal', 'chassis', sharp=40); put('engine_covers', eh, 'mech_gunmetal', 'chassis', sharp=40)
hd, can, straps, tip = exhaust()
put('exhaust_header', hd, 'mech_exhaust_steel', 'chassis'); put('exhaust_silencer', can, 'mech_silencer', 'chassis', sharp=40)
put('exhaust_straps', straps, 'chassis_mech', 'chassis'); put('exhaust_tip', tip, 'mech_exhaust_tip', 'chassis')
fr_, rr_, pads, GUN_Z, MIS_Z = racks(); put('rack_front', fr_, 'mech_rack_black', 'chassis'); put('rack_rear', rr_, 'mech_rack_black', 'chassis')
put('rack_mount_pads', pads, 'mech_rack_black', 'chassis', sharp=40)
sp_t, sp_r = spare(); put('spare_tyre', sp_t, 'rubber_tyre', 'chassis'); put('spare_rim', sp_r, 'rim_black', 'chassis')

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

mat('rim_gold', (196, 150, 62), 1.0, 0.3)
for nm, (x, y, z), side, w in (('wheel_front_l', S['wheel_front'], -1, S['tyre_w_front']), ('wheel_front_r', S['wheel_front'], 1, S['tyre_w_front']),
                                ('wheel_rear_l', S['wheel_rear'], -1, S['tyre_w_rear']), ('wheel_rear_r', S['wheel_rear'], 1, S['tyre_w_rear'])):
    V, F, mi = wheel(side, w)
    o = obj(nm, V, F, ['rubber_tyre', 'rubber_tyre', 'rim_black', 'rim_gold', 'chrome'], mi=mi, parent=root, sharp=40)
    o.location = (side * x, y, z)

for nm, loc, about in (('mount_gun_front', (0.0, 1.24, GUN_Z + DZ), 'front (hood) rack centre, top of the mount pad: gun accessory'),
                       ('mount_missiles_rear', (0.0, -1.47, MIS_Z + DZ), 'rear cargo rack centre, top of the mount pad: missile accessory'),
                       ('rider_seat', (-0.34, -0.17, 0.785), 'driver hip point on the left seat'),
                       ('passenger_seat', (0.34, -0.17, 0.785), 'passenger hip point on the right seat'),
                       ('rider_hand_l', (-0.51, 0.29, 1.240), 'driver left hand on the steering rim'),
                       ('rider_hand_r', (-0.17, 0.29, 1.240), 'driver right hand on the steering rim'),
                       ('rider_foot_l', (-0.43, 0.56, 0.610), 'driver left foot'), ('rider_foot_r', (-0.25, 0.56, 0.610), 'driver right foot (pedals)')):
    e_ = bpy.data.objects.new(nm, None); G.COLL.objects.link(e_); e_.parent = root; e_.location = loc
    e_.empty_display_type = 'ARROWS'; e_.empty_display_size = 0.08; e_['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'gauge_': 1.0, 'side_intakes': 0.8, 'roll_cage': 0.97}, samples=32)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'sxs_g2', 'base': 'sxs',
                          'method': 'analytic body panels + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
