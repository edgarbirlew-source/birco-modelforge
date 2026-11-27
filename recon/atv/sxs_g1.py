# Sport side-by-side (SXS / UTV) for Cross Country Chaos, the vehicle in the game logo: built the hot rod / monster truck way,
# clean analytic panels, real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Original design.
#
# Edgar 2026-11-27: "It's not supposed to be a 4wheeler. It's supposed to be a SXS atv like the logo". The logo's buggy (look only,
# no measurements taken from it): red body and roll cage, black hood centre and nose, round headlamps either side of a wide LED
# bar, five round lamps on the roof, red A-arm long-travel suspension with gold coil-overs, gold skid plate, half doors, two
# bucket seats, huge knobby tyres on black wheels. From the first brief: front and rear racks with weapon mounts, exhaust on the
# right, paint_body as the paint layer, rider position, <= 30k triangles plus a phone file.
#
# Real-world side-by-side size (about 3.1 m long, 1.65 m wide, 1.8 m tall with the light bar).
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up, so the nose points -Z in the file (game frame).
# usage: python3 sxs_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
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
    wheel_front=(0.695, 1.17, 0.40), wheel_rear=(0.690, -1.17, 0.40),
    tyre_r=0.40, tyre_w_front=0.25, tyre_w_rear=0.27, rim_r=0.19,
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


def put(name, VF, m, parent='body', sharp=None):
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





# ------------------------------------------------------------------ body panels (height fields with a crisp cross profile)
XH, XR, XF = 0.36, 0.41, 0.46          # black centre edge, raised ridge line, fender start
TB = [0.0, 0.18, 0.36, 0.90, 1.0]      # fender u breakpoints -> [XH, XR, XF, W - 0.04, W]


def cross_z(ax, zh, zf, W):
    zr = max(zh, zf) + 0.025
    return float(np.interp(ax, [0.0, XH, XR, XF, W - 0.04, W], [zh, zh - 0.012, zr, zf + 0.005, zf - 0.05, zf - 0.13]))


def panel_set(ys, ZH, ZF, W, y_face, y_end, drop):
    """centre (black) shell and two fender (paint) shells sharing the crisp cross profile; the end runs down a flat raked face"""
    sgn = 1 if y_end > y_face else -1
    def zfun(x, y):
        yy = min(y, y_face) if sgn > 0 else max(y, y_face)
        z = cross_z(abs(x), float(ZH(yy)), float(ZF(yy)), float(W(yy)))
        if (y - y_face) * sgn > 0: z -= drop * abs(y - y_face) / abs(y_end - y_face)
        return z
    uc = np.linspace(-1, 1, n_(9, 6))
    centre = shell(uc, ys, lambda u, y: u * XH, zfun)
    uf = sample_axis(TB, n_(7, 5), 0.02, crisp_pair=Q < 0.8)
    fx = lambda t, y: float(np.interp(t, TB, [XH, XR, XF, float(W(y)) - 0.04, float(W(y))]))
    fr = shell(uf, ys, fx, zfun); fl = shell(uf, ys, lambda t, y: -fx(t, y), zfun)
    return centre, merge(fr, fl), zfun


ZH_F = P([(0.62, 1.040), (0.80, 1.005), (1.10, 0.925), (1.30, 0.890), (1.47, 0.860)])
ZF_F = P([(0.62, 0.920), (0.75, 0.970), (0.95, 1.000), (1.20, 1.010), (1.38, 0.990), (1.47, 0.970)])
W_F = P([(0.62, 0.76), (0.75, 0.80), (1.38, 0.80), (1.47, 0.75), (1.56, 0.66)])
ZH_R = P([(-0.70, 0.960), (-1.00, 0.970), (-1.47, 0.960)])
ZF_R = P([(-0.70, 0.900), (-0.85, 0.970), (-1.17, 1.000), (-1.40, 0.990), (-1.47, 0.970)])
W_R = P([(-0.70, 0.76), (-0.85, 0.80), (-1.40, 0.80), (-1.47, 0.76), (-1.56, 0.68)])
YF_FACE, YF_NOSE, YR_FACE, YR_TAIL = 1.47, 1.56, -1.47, -1.56

ysf = sample_axis([0.62, 0.75, 1.17, YF_FACE, YF_NOSE], n_(9, 7), 0.005, crisp_pair=True)
HOOD, FENDERS_F, front_z = panel_set(ysf, ZH_F, ZF_F, W_F, YF_FACE, YF_NOSE, 0.24)
ysr = sample_axis([YR_TAIL, YR_FACE, -1.17, -0.85, -0.70], n_(8, 6), 0.005, crisp_pair=True)
DECK, FENDERS_R, rear_z = panel_set(ysr, ZH_R, ZF_R, W_R, YR_FACE, YR_TAIL, 0.22)


def flares():
    """black flare bead along every fender lip (moulded edge, dark outline under the colour)"""
    out = []
    for (y0, y1, W, zf) in ((0.64, YF_FACE, W_F, front_z), (YR_FACE, -0.72, W_R, rear_z)):
        for s in (-1, 1):
            pts = [(s * (float(W(y)) - 0.004), y, zf(s * (float(W(y)) - 0.004), y) - 0.006) for y in np.linspace(y0, y1, n_(12, 7))]
            out.append(tube(pts, 0.022, 6))
    return merge(*out)


def cockpit():
    """dash, floor, door lowers, half doors (paint), door vents"""
    dash = prism([(0.66, 0.985), (0.64, 1.08), (0.50, 1.13), (0.40, 1.10), (0.38, 0.95), (0.48, 0.70), (0.62, 0.62)], -0.74, 0.74, 0.006)
    floor = prism([(0.67, 0.37), (0.67, 0.43), (-0.83, 0.43), (-0.83, 0.37)], -0.56, 0.56, 0.0)
    door_poly = [(0.58, 0.64), (0.60, 0.97), (0.48, 1.02), (0.0, 0.99), (-0.45, 0.96), (-0.60, 0.93), (-0.62, 0.64)]
    low_poly = [(0.58, 0.45), (0.58, 0.645), (-0.62, 0.645), (-0.62, 0.45)]
    vent_poly = [(0.32, 0.70), (0.44, 0.90), (0.32, 0.90), (0.20, 0.70)]
    doors, lows, vents = [], [], []
    for s in (-1, 1):
        f = (lambda VF: VF) if s > 0 else (lambda VF: mirror_x(*VF))
        doors.append(f(prism(door_poly, 0.770, 0.800, 0.006)))
        lows.append(f(prism(low_poly, 0.735, 0.775, 0.006)))
        vents.append(f(prism(vent_poly, 0.798, 0.806, 0.002)))
        vents.append(f(prism([(y - 0.17, z) for y, z in vent_poly], 0.798, 0.806, 0.002)))
    return merge(dash, floor), merge(*doors), merge(*lows), merge(*vents)


def bucket(xc):
    """bucket seat: cushion lofted along y, reclined back with side bolsters lofted up"""
    nc = n_(4, 3); rings = []
    for y in np.linspace(-0.40, 0.12, n_(6, 4)):
        end = min(1.0, (y + 0.40) / 0.04, (0.12 - y) / 0.06); k = 0.7 + 0.3 * math.sqrt(max(end, 0))
        p = LK.rrect(0.46 * k, 0.11 * k, 0.035, nc); rings.append(np.c_[p[:, 0] + xc, np.full(len(p), y), p[:, 1] + 0.585])
    cushion = loft(rings, cap0=True, cap1=True); rings = []
    for t in np.linspace(0, 1, n_(7, 5)):
        z = 0.60 + 0.66 * t; yb = -0.40 - 0.14 * t
        w = 0.50 - 0.08 * t if t < 0.75 else 0.40 - 0.20 * (t - 0.75)
        end = min(1.0, (1 - t) / 0.08 + 0.3); p = LK.rrect(w * min(1, end), 0.12, 0.04, nc)
        rings.append(np.c_[p[:, 0] + xc, p[:, 1] + yb, np.full(len(p), z)])
    back = loft(rings, cap0=True, cap1=True)
    base = cbox((xc, -0.15, 0.48), (0.36, 0.42, 0.10), 0.01)
    return merge(cushion, back), base


def steering():
    """driver's wheel on the left: column out of the dash, three spokes, round rim; dash gauge facing the driver"""
    x = -0.33; c = np.array([x, 0.27, 1.10]); n = np.array([0, -0.75, 0.66]); n /= np.linalg.norm(n)
    u = np.array([1.0, 0, 0]); v = np.cross(n, u)
    ring_pts = [c + 0.17 * (math.cos(a) * u + math.sin(a) * v) for a in np.linspace(0, 2 * math.pi, n_(16, 12) + 1)]
    rim = G.tube(np.array(ring_pts), 0.016, n_(8, 6), False)
    spokes = merge(*[tube([c, c + 0.16 * (math.cos(a) * u + math.sin(a) * v)], 0.010, 6) for a in (math.radians(0), math.radians(180), math.radians(270))])
    hub = cyl(c - n * 0.01, c + n * 0.04, 0.045, n_(10, 8))
    column = cyl(c + n * 0.03, (x, 0.47, 1.00), 0.022, n_(8, 6))
    tilt = np.array([0, -0.6, 0.8]); tilt /= np.linalg.norm(tilt)
    gp = LK.place(cbox((0, 0, 0), (0.16, 0.035, 0.08), 0.008), (x, 0.47, 1.13), tilt, up=(0, 1, 0))
    gs = LK.place(LK.box((0, 0.0182, 0), (0.13, 0.001, 0.055)), (x, 0.47, 1.13), tilt, up=(0, 1, 0))
    gg = LK.place(LK.box((0, 0.0198, 0), (0.14, 0.0016, 0.062)), (x, 0.47, 1.13), tilt, up=(0, 1, 0))
    return rim, merge(spokes, hub, column), gp, gs, gg


def cage():
    """roll cage in body colour: A-pillar to roof rail to B-pillar per side, roof crossbars, harness bar, rear braces to the rack"""
    T = []; r = 0.024
    for s in (-1, 1):
        T.append(tube(bent([(s * 0.74, 0.64, 0.98), (s * 0.64, 0.12, 1.62), (s * 0.64, -0.60, 1.64), (s * 0.74, -0.70, 0.98)], 0.10, 3), r))
        T.append(tube([(s * 0.64, -0.60, 1.64), (s * 0.56, -0.86, 1.06)], r * 0.85))
    for a, b in (((-0.64, 0.12, 1.62), (0.64, 0.12, 1.62)), ((-0.64, -0.60, 1.64), (0.64, -0.60, 1.64)),
                 ((-0.64, -0.24, 1.63), (0.64, -0.24, 1.63)), ((-0.71, -0.665, 1.20), (0.71, -0.665, 1.20)),
                 ((-0.66, -0.63, 1.55), (0.70, -0.67, 1.10))):
        T.append(tube([a, b], r * 0.85))
    return merge(*T)


def light_bar():
    out = {}
    bar = merge(tube([(-0.52, 0.12, 1.665), (0.52, 0.12, 1.665)], 0.016),
                *[tube([(x, 0.12, 1.645), (x, 0.13, 1.69)], 0.012, 6) for x in (-0.45, 0.45)])
    for x in np.linspace(-0.40, 0.40, 5):
        for k, vfs in LK.round_lamp(0.068, depth=0.07, q=min(Q, 0.42)).items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, 0.205, 1.715), (0, 1, 0)))
    return bar, out


def headlamps():
    """black nose face: a round projector lamp each side of a wide three-cell LED bar"""
    n = np.array([0, 0.24, YF_NOSE - YF_FACE]); n /= np.linalg.norm(n); out = {}
    t = 0.45; y = YF_FACE + (YF_NOSE - YF_FACE) * t; z = float(ZH_F(YF_FACE)) - 0.24 * t
    for x in (-0.29, 0.29):
        for k, vfs in LK.round_lamp(0.060, depth=0.06, q=min(Q, 0.5), housing='lamp_head_housing').items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y, z), n))
    for k, vfs in LK.rect_headlamp(0.34, 0.066, r=0.010, cells=3 if Q >= 0.8 else 2, bezel=0.008, stand=0.016, q=min(Q, 0.55)).items():
        for VF in vfs: LK.add_to(out, k, LK.place(VF, (0, y, z), n))
    return out


def taillamps():
    n = np.array([0, -0.22, YR_FACE - YR_TAIL]); n /= np.linalg.norm(n); out = {}
    t = 0.5; y = YR_FACE - (YR_FACE - YR_TAIL) * t
    for x in (-0.58, 0.58):
        z = rear_z(x, YR_FACE) - 0.22 * t
        for k, vfs in LK.tail_lamp(0.14, 0.045, r=0.010, cells=1, bezel=0.006, stand=0.012, q=Q).items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y, z), n))
    return out


# ------------------------------------------------------------------ chassis
def frame():
    T = []; r = 0.022; tb = lambda p, r_: G.tube(polyline(p, 0.3), r_, n_(6, 5))
    for s in (-1, 1):
        T.append(tb(bent([(s * 0.24, 1.48, 0.42), (s * 0.24, 1.40, 0.30), (s * 0.24, -1.40, 0.30), (s * 0.24, -1.48, 0.44)], 0.08), r))
        T.append(tb(bent([(s * 0.28, 0.62, 0.92), (s * 0.28, 1.46, 0.80), (s * 0.24, 1.48, 0.42)], 0.06), r))
        T.append(tb(bent([(s * 0.28, -0.70, 0.92), (s * 0.28, -1.46, 0.88), (s * 0.24, -1.48, 0.44)], 0.06), r))
        T.append(tb([(s * 0.28, 0.62, 0.92), (s * 0.24, 0.55, 0.30)], r))
        T.append(tb([(s * 0.28, -0.70, 0.92), (s * 0.24, -0.66, 0.30)], r))
        T.append(tb(bent([(s * 0.24, 0.55, 0.32), (s * 0.76, 0.56, 0.46), (s * 0.76, -0.60, 0.46), (s * 0.24, -0.62, 0.32)], 0.06), 0.026))   # rock slider
    for y, z in ((1.17, 0.875), (-1.17, 0.885), (1.46, 0.80), (-1.46, 0.88), (0.0, 0.30), (0.62, 0.92), (-0.70, 0.92)):
        T.append(tb([(-0.28, y, z), (0.28, y, z)], r * 0.9))
    return merge(*T)


def bumpers():
    fb = tube(bent([(-0.42, 1.46, 0.55), (-0.40, 1.63, 0.62), (0.40, 1.63, 0.62), (0.42, 1.46, 0.55)], 0.06, 2), 0.022)
    rb = tube(bent([(-0.42, -1.46, 0.55), (-0.40, -1.62, 0.60), (0.40, -1.62, 0.60), (0.42, -1.46, 0.55)], 0.06, 2), 0.022)
    skid = prism([(1.565, 0.62), (1.60, 0.585), (1.52, 0.40), (1.30, 0.29), (1.26, 0.32), (1.48, 0.43)], -0.42, 0.42, 0.008)
    return merge(fb, rb), skid


def suspension():
    arms, shocks, shafts, springs, knk, cv = [], [], [], [], [], []
    for yc in (1.17, -1.17):
        for s in (-1, 1):
            arms.append(arm((s * 0.24, yc + 0.20, 0.32), (s * 0.24, yc - 0.20, 0.32), (s * 0.55, yc, 0.29), 0.020))
            arms.append(arm((s * 0.27, yc + 0.16, 0.58), (s * 0.27, yc - 0.16, 0.58), (s * 0.53, yc, 0.53), 0.017))
            b, sh, sp = coilover((s * 0.46, yc, 0.31), (s * 0.27, yc, 0.86), R=0.045)
            shocks.append(b); shafts.append(sh); springs.append(sp)
            knk.append(cbox((s * 0.555, yc, 0.41), (0.05, 0.08, 0.28), 0.012))
            knk.append(cyl((s * 0.545, yc, 0.40), (s * 0.585, yc, 0.40), 0.06, n_(14, 8)))
            cv.append(tube([(s * 0.08, yc, 0.42), (s * 0.55, yc, 0.40)], 0.018))
            cv.append(cyl((s * 0.10, yc, 0.42), (s * 0.17, yc, 0.42), 0.032, n_(8, 6)))
            cv.append(cyl((s * 0.44, yc, 0.405), (s * 0.51, yc, 0.402), 0.032, n_(8, 6)))
        cv.append(cbox((0, yc, 0.42), (0.17, 0.20, 0.17), 0.02))
    return merge(*arms), merge(*shocks), merge(*shafts), merge(*springs), merge(*knk), merge(*cv)


def engine():
    cases = cbox((0.0, -1.00, 0.60), (0.50, 0.42, 0.36), 0.03)
    head = cbox((0.0, -0.96, 0.84), (0.34, 0.26, 0.10), 0.02)
    cvt = cbox((-0.29, -1.00, 0.58), (0.08, 0.42, 0.30), 0.03)
    prop = merge(cyl((0, -0.80, 0.42), (0, 1.0, 0.42), 0.024, n_(8, 6)))
    return merge(cases, prop), merge(head, cvt)


def exhaust():
    path = bent([(0.18, -0.92, 0.72), (0.30, -0.95, 0.70), (0.38, -1.10, 0.72), (0.40, -1.26, 0.76)], 0.06, 3)
    header = G.tube(polyline(path, 0.09), 0.026, n_(8, 6), True)
    a, b = np.array([0.40, -1.26, 0.76]), np.array([0.42, -1.52, 0.79]); e = (b - a) / np.linalg.norm(b - a)
    prof = [(0.0, 0.0), (0.05, 0.0), (0.062, 0.02), (0.064, 0.05), (0.064, 0.22), (0.060, 0.25), (0.05, 0.262), (0.0, 0.262)]
    V, F = lathe(prof, n_(18, 10), 'y'); ex = np.cross(e, [0, 0, 1.0]); ex /= np.linalg.norm(ex); ez = np.cross(ex, e)
    can = (a + V[:, :1] * ex + V[:, 1:2] * e + V[:, 2:3] * ez, F)
    straps = merge(*[cyl(a + e * t, a + e * (t + 0.014), 0.067, n_(18, 10)) for t in (0.06, 0.19)])
    tip = merge(cyl(b - e * 0.01, b + e * 0.06, 0.028, n_(12, 8)), cyl(b, b + e * 0.061, 0.022, n_(12, 8), cap=False))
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
    f = rack(0.84, 1.30, 0.30, 1.012, [(-0.25, 0.86, 0.95), (0.25, 0.86, 0.95), (-0.25, 1.28, 0.88), (0.25, 1.28, 0.88)], 3)
    r = rack(-0.86, -1.46, 0.56, 1.065, [(-0.28, -1.44, 0.88), (0.28, -1.44, 0.88), (-0.28, -0.90, 0.92), (0.28, -0.90, 0.92)], 3)
    pads = merge(cbox((0, 1.06, 1.022), (0.18, 0.18, 0.008), 0.003), cbox((0, -1.16, 1.077), (0.26, 0.26, 0.008), 0.003))
    return merge(*f), merge(*r), pads


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e_ = bpy.data.objects.new(k, None); G.COLL.objects.link(e_); e_.parent = root; NODES[k] = e_

put('fenders_front', FENDERS_F, 'paint_body', sharp=26); put('fenders_rear', FENDERS_R, 'paint_body', sharp=26)
put('hood_black', HOOD, 'mech_hood_black', sharp=26); put('rear_deck', DECK, 'mech_hood_black', sharp=26)
put('fender_flares', flares(), 'mech_plastic_black')
dash_floor, doors, lows, vents = cockpit()
put('dash_floor', dash_floor, 'mech_plastic_black', sharp=40); put('doors', doors, 'paint_body', sharp=40)
put('door_lowers', lows, 'mech_plastic_black', sharp=40); put('door_vents', vents, 'mech_hood_black', sharp=40)
for nm, xc in (('seat_driver', -0.33), ('seat_passenger', 0.33)):
    sb, base = bucket(xc); put(nm, sb, 'mech_seat_vinyl'); put('seat_bases', base, 'chassis_mech', sharp=40)
rim, hubcol, gp, gs, gg = steering()
put('steering', merge(rim, hubcol), 'rubber_grip')        # never 'wheel' in a node name: car-game spins every node named *wheel*
put('gauge_pod', gp, 'mech_plastic_black', sharp=40); put('gauge_screen', gs, 'mech_gauge_screen'); put('gauge_glass', gg, 'glass')
put('roll_cage', cage(), 'paint_body')
bar, lb = light_bar(); put('light_bar_mount', bar, 'chassis_mech')
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
           'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail',
           'lamp_drive_housing': 'lamp_drive_housing', 'lamp_drive_rim': 'chrome_bright', 'lamp_drive_reflector': 'lamp_reflector',
           'lamp_drive_bulb': 'lamp_bulb', 'lamp_drive': 'lamp_head_lens', 'lamp_head_housing': 'lamp_drive_housing'}
for k, vfs in list(lb.items()):
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_roof'), VF, KIT_MAT[k])
hl = headlamps()
for k, vfs in hl.items():
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_head_round'), VF, KIT_MAT[k])
for k, vfs in taillamps().items():
    for VF in vfs: put(k, VF, KIT_MAT[k])

put('frame', frame(), 'chassis_mech', 'chassis')
bmp, skid = bumpers(); put('bumpers', bmp, 'chassis_mech', 'chassis'); put('skid_plate', skid, 'mech_skid_gold', 'chassis', sharp=40)
arms_, shk, shafts, springs, knk, cv = suspension()
put('a_arms', arms_, 'paint_body', 'chassis')      # logo: red A-arms (follow the paint); put('shocks', shk, 'mech_shock_body', 'chassis')
put('shock_shafts', shafts, 'chrome', 'chassis'); put('shock_springs', springs, 'mech_spring_gold', 'chassis')
put('knuckles_hubs', knk, 'mech_gunmetal', 'chassis', sharp=40); put('drive_shafts', cv, 'chassis_mech', 'chassis')
ec, eh = engine(); put('engine', ec, 'mech_gunmetal', 'chassis', sharp=40); put('engine_covers', eh, 'mech_gunmetal', 'chassis', sharp=40)
hd, can, straps, tip = exhaust()
put('exhaust_header', hd, 'mech_exhaust_steel', 'chassis'); put('exhaust_silencer', can, 'mech_silencer', 'chassis', sharp=40)
put('exhaust_straps', straps, 'chassis_mech', 'chassis'); put('exhaust_tip', tip, 'mech_exhaust_tip', 'chassis')
fr_, rr_, pads = racks(); put('rack_front', fr_, 'mech_rack_black', 'chassis'); put('rack_rear', rr_, 'mech_rack_black', 'chassis')
put('rack_mount_pads', pads, 'mech_rack_black', 'chassis', sharp=40)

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

for nm, loc, about in (('mount_gun_front', (0.0, 1.06, 1.026), 'front (hood) rack centre, top of the mount pad: gun accessory'),
                       ('mount_missiles_rear', (0.0, -1.16, 1.081), 'rear cargo rack centre, top of the mount pad: missile accessory'),
                       ('rider_seat', (-0.33, -0.17, 0.645), 'driver hip point on the left seat'),
                       ('passenger_seat', (0.33, -0.17, 0.645), 'passenger hip point on the right seat'),
                       ('rider_hand_l', (-0.50, 0.29, 1.08), 'driver left hand on the steering rim'),
                       ('rider_hand_r', (-0.16, 0.29, 1.08), 'driver right hand on the steering rim'),
                       ('rider_foot_l', (-0.42, 0.56, 0.47), 'driver left foot'), ('rider_foot_r', (-0.24, 0.56, 0.47), 'driver right foot (pedals)')):
    e_ = bpy.data.objects.new(nm, None); G.COLL.objects.link(e_); e_.parent = root; e_.location = loc
    e_.empty_display_type = 'ARROWS'; e_.empty_display_size = 0.08; e_['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'gauge_': 1.0, 'door_vents': 0.8, 'roll_cage': 0.97}, samples=32)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'sxs_g1', 'base': 'sxs',
                          'method': 'analytic body panels + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
