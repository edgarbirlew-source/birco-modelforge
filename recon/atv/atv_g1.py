# Sport ATV (four-wheeler quad) for Cross Country Chaos, built the hot rod / monster truck way: clean analytic surfaces,
# real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Original design.
#
# Edgar 2026-11-27: chunky knobby off-road tyres, long-travel A-arm suspension with visible coil-over shocks, sculpted plastic
# body panels, front and rear cargo racks, handlebars with hand guards, padded seat, twin LED headlights, exhaust on the right
# side, separate paint layer (paint_body), rider seat position, a gun mount on the front rack and a missile mount on the rear rack.
# Real-world size about 2.0 m long, 1.2 m wide, 1.2 m tall; 30k triangles or fewer, plus a lighter phone file.
#
# Character (Edgar's vehicle style rule: crisp lines, not soft rounded corners): squared superellipse fender arches, a sharp
# raised ridge line running nose to tail between the hood and each fender, turned-down fender lips, a flat chamfered nose face
# carrying the two LED lamps, angular black side panels with vents, two-tone paint + black plastics.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up, so the nose points -Z in the file (game frame).
# usage: python3 atv_g1.py out.glb [--q=1.0] [--noao]     (--q=1: full file <= 30k tris; --q=0.5: phone file)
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

# ------------------------------------------------------------------ SPEC (metres). Generic sport-quad proportions (no reference
# vehicle, no measurements copied): 25x8-12 front and 25x10-12 rear tyres, 1.28 m wheelbase, 1.2 m over the tyres.
S = dict(
    name='atv',
    wheel_front=(0.50, 0.64, 0.32), wheel_rear=(0.475, -0.64, 0.32),
    tyre_r=0.32, tyre_w_front=0.20, tyre_w_rear=0.25, rim_r=0.152,
    seat_top=0.875, deck=0.735,
    paint=(245, 182, 16),          # racing yellow; the paint shop and the Workbench colour picker recolour paint_body
)
if _ca: S['paint'] = tuple(int(c) for c in _ca[0][8:].split(','))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.0, 0.26)        # glossy moulded-in-colour plastic; no clear coat (car-game does not load KHR_materials_clearcoat)
mat('mech_plastic_black', (40, 40, 42), 0.0, 0.55)          # side panels, footwells, fender liners (never paint)
mat('mech_vent_black', (30, 30, 32), 0.0, 0.7)
mat('mech_seat_vinyl', (36, 36, 39), 0.0, 0.62)          # seat cover: not a body panel, never paint
mat('mech_seat_grip_grey', (82, 84, 88), 0.0, 0.8)
mat('mech_gauge_screen', (20, 26, 30), 0.0, 0.3, emit=(40, 120, 150), estr=0.6)   # digital gauge face
mat('glass', (60, 72, 80), 0.0, 0.04)                      # gauge cover (the only glass on a quad), see-through
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.35
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('chassis_mech', (44, 44, 47), 0.35, 0.5)                # tube frame, nerf bars, bumpers
mat('mech_rack_black', (46, 46, 48), 0.3, 0.45)             # cargo racks
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)               # A-arms, knuckles, engine cases
mat('mech_engine_alu', (150, 153, 158), 0.9, 0.35)          # cylinder fins, CVT cover
mat('mech_spring_red', (190, 26, 24), 0.3, 0.38)            # coil springs
mat('mech_shock_body', (200, 204, 210), 1.0, 0.22)          # shock bodies and reservoirs
mat('chrome', (235, 237, 240), 1.0, 0.08)                   # shock shafts
mat('mech_exhaust_steel', (176, 168, 158), 1.0, 0.3)        # header pipe (heat-tinted steel)
mat('mech_silencer', (196, 199, 204), 1.0, 0.26)            # silencer can
mat('mech_exhaust_tip', (62, 62, 64), 1.0, 0.4)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('rubber_grip', (36, 36, 38), 0.0, 0.85)
mat('rim_black', (38, 38, 41), 0.6, 0.35)
mat('polished_alu', (205, 208, 212), 1.0, 0.22)
mat('mech_bar_alu', (60, 62, 66), 0.9, 0.3)                 # handlebar (anodised dark)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
LK.materials(master=False)      # see-through lenses by blended alpha (library models may not use transmission)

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
    poly = np.asarray(poly_yz, float); c = poly.mean(0); nn = len(poly)
    inner = c + (poly - c) * (1 - chamfer / max(1e-6, np.linalg.norm(poly - c, axis=1).mean()))
    xs = (x0, x0 + (x1 - x0) * 0.25, x1 - (x1 - x0) * 0.25, x1) if chamfer else (x0, x1)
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


def fender_z(y, yc, R, cz=0.32, ex=3.0, dmax=0.985):
    d = min(abs(y - yc) / R, dmax)
    return cz + R * (1 - d ** ex) ** (1 / ex)            # squared superellipse arch (flat top, firm shoulders), not a soft circle


XH, XR, XF = 0.155, 0.205, 0.252        # hood edge, ridge line, fender start


def cross_z(x, y, zh, zf, W):
    """cross profile at one station: crowned hood, raised crisp ridge, fender shelf, turned-down lip"""
    ax = abs(x); zr = max(zh - 0.012, zf) + 0.022
    bp = [0.0, XH, XR, XF, W - 0.028, W]
    zz = [zh, zh - 0.012, zr, zf + 0.004, zf - 0.050, zf - 0.085]
    return float(np.interp(ax, bp, zz))


# front body (front fenders + hood + nose face), y 0.20 .. 1.00
ZH_F = P([(0.20, 0.800), (0.30, 0.790), (0.45, 0.752), (0.62, 0.738), (0.80, 0.736), (0.955, 0.732)])      # hood: a valley between the wings
ZF_F = P([(0.20, 0.50), (0.28, 0.64), (0.38, 0.738), (0.50, 0.785), (0.64, 0.800), (0.80, 0.802), (0.92, 0.795), (0.955, 0.790)])   # wing, kicked up at the nose
W_F = P([(0.20, 0.38), (0.30, 0.47), (0.45, 0.53), (0.62, 0.545), (0.78, 0.53), (0.90, 0.47), (0.955, 0.40), (1.0, 0.33)])   # flared over the wheel, pointed nose
Y_NOSE, Y_FACE = 1.000, 0.955           # the hood breaks over a crisp edge at Y_FACE into a flat raked nose face


def front_body():
    ys = sample_axis([0.20, 0.30, 0.62, Y_FACE, Y_NOSE], n_(12, 8), 0.005, crisp_pair=True)
    return shell(US, ys, lambda u, y: xu(u, float(W_F(y))), front_z)


def xu(u, W):
    """u in [-1, 1] -> x, with the profile breakpoints (hood edge, ridge, wing start, lip) at fixed x whatever the width"""
    a = abs(u); xs = [0, XH, XR, XF, W - 0.028, W]
    return math.copysign(float(np.interp(a, UB, xs)), u)


UB = [0.0, 0.25, 0.40, 0.55, 0.92, 1.0]               # u of each breakpoint
US = sample_axis(sorted(set([-b for b in UB] + UB)), n_(10, 8), 0.010, crisp_pair=Q < 0.8)


def front_z(x, y):
    yy = min(y, Y_FACE); z = cross_z(x, yy, float(ZH_F(yy)), float(ZF_F(yy)), float(W_F(yy)))
    if y > Y_FACE: z -= 0.17 * (y - Y_FACE) / (Y_NOSE - Y_FACE)        # flat raked nose face, the feature lines run down it
    return z


# rear body (rear fenders + seat deck + tail), y -0.98 .. -0.12
W_R = P([(-0.985, 0.36), (-0.94, 0.42), (-0.85, 0.50), (-0.66, 0.545), (-0.45, 0.535), (-0.30, 0.515), (-0.12, 0.44)])
ZF_R = P([(-0.94, 0.815), (-0.85, 0.808), (-0.64, 0.800), (-0.40, 0.765), (-0.25, 0.665), (-0.12, 0.50)])
ZH_R = P([(-0.94, 0.795), (-0.66, 0.775), (-0.60, 0.737), (-0.12, 0.735)])     # seat deck, rising into the tail behind the seat
Y_TAIL, Y_TFACE = -0.985, -0.940


def rear_body():
    ys = sample_axis([Y_TAIL, Y_TFACE, -0.64, -0.12], n_(11, 7), 0.005, crisp_pair=True)
    return shell(US, ys, lambda u, y: xu(u, float(W_R(y))), rear_z)


def rear_z(x, y):
    yy = max(y, Y_TFACE); z = cross_z(x, yy, float(ZH_R(yy)), float(ZF_R(yy)), float(W_R(yy)))
    if y < Y_TFACE: z -= 0.14 * (Y_TFACE - y) / (Y_TFACE - Y_TAIL)       # flat raked tail face
    return z


def tank_cover():
    """fuel-tank cover between the hood and the seat: crowned top, crisp chamfered sides"""
    ys = sample_axis([-0.10, 0.25], n_(6, 4)); us = sample_axis([-1, -0.62, 0, 0.62, 1], n_(8, 6), 0.02)
    X = lambda u, y: u * 0.19
    def Z(x, y):
        top = 0.806 - 0.012 * (x / 0.12) ** 2 if abs(x) < 0.118 else 0.794
        return float(np.interp(abs(x), [0, 0.118, 0.19], [0.806, 0.794, 0.66])) if abs(x) >= 0.118 else top
    return shell(us, ys, X, Z, 0.008)


def seat():
    """padded seat: rounded-box sections lofted along y, front tip climbing onto the tank, a grip panel on top"""
    ys = np.linspace(-0.615, 0.05, n_(16, 9)); rings = []; nc = n_(5, 3)
    for y in ys:
        t = (y + 0.615) / 0.665
        w = 0.30 - 0.11 * max(0.0, (t - 0.55) / 0.45) ** 1.3          # narrow front between the knees
        end = min(1.0, (y + 0.615) / 0.03, (0.05 - y) / 0.05)          # rounded ends
        zb = S['deck'] - 0.002 if y < -0.12 else float(np.interp(y, [-0.12, -0.05], [S['deck'] - 0.002, 0.796]))
        zt = S['seat_top'] - 0.006 * t + 0.0
        if end < 1.0:
            k = 0.45 + 0.55 * math.sqrt(max(end, 0.0)); w *= k; zt = zb + (zt - zb) * (0.55 + 0.45 * k)
        h = zt - zb; p = LK.rrect(w, h, min(0.04, h * 0.45, w * 0.3), nc)
        rings.append(np.c_[p[:, 0], np.full(len(p), y), p[:, 1] + (zb + zt) / 2])
    sV, sF = loft(rings, cap0=True, cap1=True)
    # grip panel: a slightly proud textured-look panel along the seat top
    gys = np.linspace(-0.56, -0.02, n_(10, 6)); gus = np.linspace(-1, 1, n_(6, 4)); Gd = np.zeros((len(gys), len(gus), 3))
    for i, y in enumerate(gys):
        t = (y + 0.615) / 0.665; w = (0.30 - 0.11 * max(0.0, (t - 0.55) / 0.45) ** 1.3) * 0.62
        for j, u in enumerate(gus):
            Gd[i, j] = (u * w / 2, y, S['seat_top'] - 0.006 * t + 0.0025)
    nr = np.zeros_like(Gd); nr[..., 2] = 1
    return (sV, sF), patch(Gd, 0.004, nr)


def side_panels():
    """angular black side covers under the seat and tank, with a vent insert; the frame and engine show below them"""
    out, vents = [], []
    poly = [(0.20, 0.54), (0.24, 0.72), (0.14, 0.79), (-0.18, 0.79), (-0.44, 0.75), (-0.50, 0.68), (-0.36, 0.56), (-0.05, 0.53)]
    vent = [(0.12, 0.60), (0.15, 0.71), (0.07, 0.75), (-0.10, 0.75), (-0.06, 0.62)]
    for s in (-1, 1):
        V, F = prism(poly, 0.17, 0.214, 0.006); out.append((V * [s, 1, 1], F) if s > 0 else mirror_x(V, F))
        V, F = prism(vent, 0.212, 0.222, 0.003); vents.append((V * [s, 1, 1], F) if s > 0 else mirror_x(V, F))
        for k in range(4):                                   # vent slats
            y0 = 0.10 - k * 0.05
            V, F = prism([(y0, 0.63), (y0 + 0.022, 0.73), (y0 + 0.008, 0.73), (y0 - 0.014, 0.63)], 0.220, 0.228, 0.0)
            vents.append((V * [s, 1, 1], F) if s > 0 else mirror_x(V, F))
    out = [(V, F) if np.mean(V[:, 0]) > 0 else (V, F) for V, F in out]
    return merge(*out), merge(*vents)


def footwells():
    """floorboards between the fenders: a black plate with raised cleats each side, a nerf bar outside, footpegs"""
    plates, bars, pegs = [], [], []
    for s in (-1, 1):
        poly = [(0.24, 0.40), (0.22, 0.30), (-0.16, 0.30), (-0.20, 0.42), (-0.18, 0.44), (-0.14, 0.33), (0.18, 0.33), (0.21, 0.42)]
        V, F = prism([(y, z) for y, z in poly], 0.18, 0.40, 0.004); plates.append((V * [s, 1, 1], F) if s > 0 else mirror_x(V, F))
        for k in range(5):
            V, F = LK.box((0.29, 0.16 - k * 0.075, 0.338), (0.20, 0.012, 0.012)); plates.append((V * [s, 1, 1], F) if s > 0 else mirror_x(V, F))
        path = bent([(s * 0.17, 0.26, 0.24), (s * 0.44, 0.24, 0.30), (s * 0.46, 0.15, 0.33), (s * 0.46, -0.10, 0.33),
                     (s * 0.44, -0.20, 0.30), (s * 0.17, -0.22, 0.24)], 0.05, 2)
        bars.append(tube(path, 0.0135))
        pegs.append(cbox((s * 0.40, 0.0, 0.335), (0.10, 0.035, 0.022), 0.004))
    return merge(*plates), merge(*bars), merge(*pegs)


def fender_liners():
    """black inner fender walls under each wing (the inside of the arch reads as a moulded panel, not a hollow shell)"""
    out = []
    for (y0, y1, zf) in ((0.30, 0.95, lambda y: front_z(XF, y)), (-0.94, -0.22, lambda y: rear_z(XF, y))):
        for s in (-1, 1):
            rows = []
            for y in np.linspace(y0, y1, n_(10, 6)):
                z = zf(y); rows.append([(s * (XF - 0.004), y, z - 0.006), (s * (XF - 0.004), y, z - 0.11)])
            Gd = np.array(rows); nr = np.zeros_like(Gd); nr[..., 0] = s
            out.append(patch(Gd, 0.004, nr))
    return merge(*out)


def edge_trim():
    """black edge bead along the bottom of each wing lip (moulded fender edge, a crisp dark outline under the paint)"""
    out = []
    for (y0, y1, W, zf) in ((0.28, 0.955, W_F, front_z), (-0.94, -0.20, W_R, rear_z)):
        for s in (-1, 1):
            pts = [(s * (float(W(y)) - 0.003), y, zf(float(W(y)) - 0.003, y) - 0.004) for y in np.linspace(y0, y1, n_(10, 6))]
            out.append(tube(pts, 0.007, 5))
    return merge(*out)


# ------------------------------------------------------------------ frame, suspension, drivetrain
def frame():
    T = []; r = 0.016; tube = lambda p, r_: G.tube(polyline(p, 0.3), r_, n_(6, 5))
    for s in (-1, 1):
        T.append(tube(bent([(s * 0.13, 0.40, 0.63), (s * 0.14, 0.05, 0.665), (s * 0.14, -0.55, 0.68), (s * 0.12, -0.92, 0.63)], 0.06), r))
        T.append(tube(bent([(s * 0.13, 0.90, 0.27), (s * 0.15, 0.52, 0.20), (s * 0.16, -0.48, 0.20), (s * 0.13, -0.90, 0.31)], 0.08), r))
        T.append(tube(bent([(s * 0.13, 0.40, 0.63), (s * 0.13, 0.90, 0.50), (s * 0.13, 0.90, 0.27)], 0.05), r))
        T.append(tube(bent([(s * 0.12, -0.92, 0.63), (s * 0.13, -0.90, 0.31)], 0.05), r))
        T.append(tube([(s * 0.14, 0.12, 0.66), (s * 0.155, -0.05, 0.21)], r * 0.9))                       # mid down tube
        T.append(tube([(s * 0.14, -0.46, 0.68), (s * 0.16, -0.36, 0.21)], r * 0.9))
        T.append(tube([(s * 0.13, 0.64, 0.56), (s * 0.16, 0.64, 0.66)], r * 0.8))                         # front shock tower legs
        T.append(tube([(s * 0.14, -0.45, 0.68), (s * 0.165, -0.50, 0.645)], r * 0.8))                      # rear shock brackets
    for (a, b) in (((-0.13, 0.90, 0.27), (0.13, 0.90, 0.27)), ((-0.13, 0.90, 0.50), (0.13, 0.90, 0.50)),
                   ((-0.16, 0.64, 0.66), (0.16, 0.64, 0.66)), ((-0.12, -0.92, 0.63), (0.12, -0.92, 0.63)),
                   ((-0.13, -0.90, 0.31), (0.13, -0.90, 0.31)), ((-0.16, -0.10, 0.20), (0.16, -0.10, 0.20)),
                   ((-0.14, -0.55, 0.68), (0.14, -0.55, 0.68))):
        T.append(tube([a, b], r * 0.9))
    T.append(cyl((0, 0.38, 0.60), (0, 0.31, 0.80), 0.026))                                                 # steering head
    T.append(tube([(-0.13, 0.40, 0.63), (0, 0.37, 0.64), (0.13, 0.40, 0.63)], r))
    return merge(*T)


def bumpers():
    """tubular front bumper / brush guard and rear grab bar"""
    fb = tube(bent([(-0.13, 0.90, 0.28), (-0.20, 0.97, 0.32), (-0.22, 1.00, 0.40), (-0.16, 1.00, 0.52), (0.16, 1.00, 0.52),
                    (0.22, 1.00, 0.40), (0.20, 0.97, 0.32), (0.13, 0.90, 0.28)], 0.05, 2), 0.015)
    fb2 = tube([(-0.20, 0.995, 0.36), (0.20, 0.995, 0.36)], 0.013)
    skid = cbox((0, 0.70, 0.19), (0.30, 0.40, 0.012), 0.004)                                           # front skid plate
    rb = tube(bent([(-0.12, -0.92, 0.60), (-0.22, -0.97, 0.60), (-0.24, -1.005, 0.52), (-0.16, -1.005, 0.44), (0.16, -1.005, 0.44),
                    (0.24, -1.005, 0.52), (0.22, -0.97, 0.60), (0.12, -0.92, 0.60)], 0.05, 2), 0.015)
    return merge(fb, fb2, rb), skid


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
    turns = 6 if Q >= 0.8 else 4; pts = []
    z0, z1 = 0.085, L - 0.135; npt = turns * n_(6, 6)
    for i in range(npt + 1):
        t = i / npt; a = 2 * math.pi * turns * t
        pts.append(lo + e * (z0 + (z1 - z0) * t) + R * (math.cos(a) * u + math.sin(a) * v))
    spring = G.tube(np.array(pts), 0.0055, 5 if Q >= 0.8 else 4)
    eyes = merge(cyl(lo - u * 0.015, lo + u * 0.015, 0.012, 8), cyl(hi - u * 0.015, hi + u * 0.015, 0.012, 8))
    return merge(body, cap, seat_lo, seat_hi, eyes), shaft, spring


def suspension():
    arms, shocks, shafts, springs, knuckles, cv = [], [], [], [], [], []
    for yc, front in ((0.64, True), (-0.64, False)):
        for s in (-1, 1):
            arms.append(arm((s * 0.15, yc + 0.13, 0.235), (s * 0.15, yc - 0.13, 0.235), (s * 0.385, yc, 0.215)))      # lower A-arm
            arms.append(arm((s * 0.14, yc + 0.11, 0.455), (s * 0.14, yc - 0.11, 0.455), (s * 0.37, yc, 0.425), 0.012))   # upper A-arm
            lo = (s * 0.315, yc, 0.232)
            hi = (s * 0.165, yc, 0.655) if front else (s * 0.165, -0.50, 0.640)
            b, sh, sp = coilover(lo, hi); shocks.append(b); shafts.append(sh); springs.append(sp)
            knuckles.append(cbox((s * 0.39, yc, 0.32), (0.04, 0.07, 0.24), 0.01))
            knuckles.append(cyl((s * 0.385, yc, 0.32), (s * 0.415, yc, 0.32), 0.045, n_(14, 8)))                    # hub
            cv.append(tube([(s * 0.06, yc, 0.33), (s * 0.385, yc, 0.32)], 0.014))                                 # drive shafts
            cv.append(cyl((s * 0.08, yc, 0.33), (s * 0.13, yc, 0.33), 0.024, n_(10, 6)))                          # CV boots
            cv.append(cyl((s * 0.32, yc, 0.322), (s * 0.37, yc, 0.321), 0.024, n_(10, 6)))
        cv.append(cbox((0, yc, 0.33), (0.13, 0.15, 0.13), 0.02))                                            # differential
    return merge(*arms), merge(*shocks), merge(*shafts), merge(*springs), merge(*knuckles), merge(*cv)


def engine():
    """single-cylinder engine: cases, finned cylinder leaning forward, CVT cover on the left, prop shafts to the diffs"""
    cases = cbox((0.0, -0.08, 0.37), (0.24, 0.34, 0.26), 0.03)
    cvt = cbox((-0.155, -0.10, 0.36), (0.07, 0.36, 0.22), 0.03)
    fins = []; base = np.array([0.0, 0.10, 0.50]); ax = np.array([0, 0.30, 1.0]); ax /= np.linalg.norm(ax)
    nf = 7 if Q >= 0.8 else 5
    for k in range(nf):
        c = base + ax * (k * 0.024)
        fins.append(cbox(c, (0.15 - 0.004 * k, 0.15 - 0.004 * k, 0.008), 0.012))
    fins_V, fins_F = merge(*fins)
    R = rotm('X', -math.atan2(0.30, 1.0))
    fins_V = (fins_V - base) @ R.T * 1.0 + base if False else fins_V
    barrel = cyl(base - ax * 0.02, base + ax * 0.17, 0.055, n_(14, 8))
    head = cbox(base + ax * 0.19, (0.16, 0.15, 0.05), 0.012)
    props = merge(cyl((0, 0.10, 0.33), (0, 0.56, 0.33), 0.018, n_(8, 6)), cyl((0, -0.25, 0.33), (0, -0.56, 0.33), 0.018, n_(8, 6)))
    return merge(cases, head, props), merge(cvt, barrel, (fins_V, fins_F))


def exhaust():
    """right side: header out of the cylinder front, along the right side under the side panel, up past the rear shock,
    into a silencer can under the right rear fender, tip out the back"""
    port = (0.04, 0.17, 0.56)
    path = bent([port, (0.10, 0.24, 0.52), (0.19, 0.20, 0.47), (0.20, -0.32, 0.48), (0.11, -0.55, 0.56), (0.16, -0.69, 0.60),
                 (0.235, -0.73, 0.615)], 0.07, 4)
    header = G.tube(polyline(path, 0.09), 0.021, n_(8, 6), True)
    a, b = np.array([0.235, -0.71, 0.615]), np.array([0.26, -0.94, 0.64])
    e = (b - a) / np.linalg.norm(b - a)
    prof = [(0.0, 0.0), (0.040, 0.0), (0.052, 0.015), (0.054, 0.04), (0.054, 0.20), (0.052, 0.225), (0.044, 0.232), (0.0, 0.232)]
    V, F = lathe(prof, n_(18, 10), 'y')
    # orient along e: build an orthonormal frame with local y -> e
    ey = e; ex = np.cross(ey, [0, 0, 1.0]); ex /= np.linalg.norm(ex); ez = np.cross(ex, ey)
    V = a + V[:, :1] * ex + V[:, 1:2] * ey + V[:, 2:3] * ez
    can = (V, F)
    straps = merge(*[cyl(a + e * t, a + e * (t + 0.012), 0.057, n_(18, 10)) for t in (0.05, 0.17)])
    tip = cyl(b - e * 0.01, b + e * 0.045, 0.024, n_(12, 8))
    tip_in = cyl(b + e * 0.0, b + e * 0.046, 0.019, n_(12, 8), cap=False)
    hanger = tube([(0.20, -0.86, 0.70), (0.24, -0.84, 0.665)], 0.008)
    return header, merge(can), merge(straps, hanger), merge(tip, tip_in)


BAR_UP = 0.065
GAUGE = []


def handlebar():
    """steering stem, clamp, tapered bar with rise and sweep, grips, levers, crossbar pad; plastic hand guards"""
    bar_pts = [(-0.415, 0.195, 1.035), (-0.30, 0.215, 1.03), (-0.17, 0.245, 1.005), (-0.07, 0.26, 0.985), (0.07, 0.26, 0.985),
               (0.17, 0.245, 1.005), (0.30, 0.215, 1.03), (0.415, 0.195, 1.035)]
    bar = G.tube(bent(bar_pts, 0.05, 2), 0.0125, n_(8, 6), True)
    clamp = cbox((0, 0.262, 0.975), (0.085, 0.04, 0.034), 0.007)
    pad = cbox((0, 0.258, 1.004), (0.11, 0.032, 0.024), 0.008)
    grips, levers, guards = [], [], []
    for s in (-1, 1):
        a, b = np.array([s * 0.295, 0.217, 1.031]), np.array([s * 0.425, 0.193, 1.036])
        grips.append(cyl(a, b, 0.0175, n_(12, 8)))
        grips.append(cyl(b, b + (b - a) / np.linalg.norm(b - a) * 0.01, 0.021, n_(12, 8)))          # bar end
        levers.append(cbox((s * 0.27, 0.235, 1.035), (0.04, 0.035, 0.035), 0.006))           # lever perch / switch block
        lv = bent([(s * 0.27, 0.25, 1.04), (s * 0.31, 0.29, 1.04), (s * 0.40, 0.275, 1.035)], 0.02, 2)
        levers.append(tube(lv, 0.0055, 6))
        # hand guard: a swept shell in front of the grip, open below, closed at the bar end, crisp leading edge
        rings = []; ns = n_(6, 4)
        for k, t in enumerate(np.linspace(0, 1, n_(7, 5))):
            x = s * (0.285 + 0.15 * t); y0 = 0.225 - 0.03 * t; z0 = 1.033
            rr = 0.026 + 0.034 * math.sin(math.pi * min(t, 0.8) / 0.8) ** 0.6
            ring_ = []
            for a_ in np.linspace(math.radians(-25), math.radians(80), ns):
                ring_.append((x, y0 + 0.01 + math.cos(a_) * rr * 1.35, z0 + math.sin(a_) * rr * 0.95))
            rings.append(ring_)
        Gd = np.array(rings); c = np.array([s * 0.36, 0.20, 1.033])
        nr = Gd - c; nr[..., 0] = 0; nr /= np.linalg.norm(nr, axis=2, keepdims=True)
        guards.append(patch(Gd, 0.005, nr))
        guards.append(tube([(s * 0.42, 0.196, 1.036), (s * 0.43, 0.255, 1.06)], 0.008, 6))     # guard mount to the bar end
    bar = merge(bar)
    # digital gauge pod behind the bar pad, facing the rider: black housing, screen, glass cover
    tilt = np.array([0, -0.55, 0.835]); tilt /= np.linalg.norm(tilt)
    gp_ = LK.place(cbox((0, 0.0, 0.0), (0.105, 0.030, 0.060), 0.008), (0, 0.232, 1.012), tilt, up=(0, 1, 0))
    gs_ = LK.place(LK.box((0, 0.0152, 0.0), (0.082, 0.001, 0.040)), (0, 0.232, 1.012), tilt, up=(0, 1, 0))
    gg_ = LK.place(LK.box((0, 0.0168, 0.0), (0.088, 0.0016, 0.046)), (0, 0.232, 1.012), tilt, up=(0, 1, 0))
    GAUGE[:] = [gp_, gs_, gg_]
    up = lambda VF: (np.asarray(VF[0], float) + [0, 0, BAR_UP], VF[1])       # the bar group sits on a taller stem (overall height ~1.15 m)
    stem = cyl((0, 0.32, 0.79), (0, 0.265, 0.958 + BAR_UP), 0.020, n_(8, 6))
    return merge(up(bar), stem), up(merge(clamp, *levers)), up(merge(*grips)), up(merge(*guards)), up(pad)


def racks():
    """front and rear cargo racks: square-tube perimeter, slats, standing on posts into the frame. Each carries a flat mount pad
    at its centre for the game's weapon accessory"""
    def rack(y0, y1, half, z, posts, slats):
        slats = slats if Q >= 0.8 else 2
        T = [tube(bent([(-half, y0, z - 0.03), (-half, y0, z), (-half, y1, z), (half, y1, z), (half, y0, z), (half, y0, z - 0.03)], 0.03, 2), 0.012)]
        T.append(tube([(-half, y0, z), (half, y0, z)], 0.012))
        for k in range(1, slats + 1):
            y = y0 + (y1 - y0) * k / (slats + 1); T.append(tube([(-half, y, z), (half, y, z)], 0.008, 6))
        for x in (-half * 0.45, half * 0.45): T.append(tube([(x, y0, z), (x, y1, z)], 0.008, 6))
        for p in posts: T.append(tube([p, (p[0], p[1], z)], 0.011))
        return T
    f = rack(0.60, 0.93, 0.235, 0.845, [(-0.13, 0.62, 0.60), (0.13, 0.62, 0.60), (-0.13, 0.90, 0.51), (0.13, 0.90, 0.51)], 4)
    r = rack(-0.62, -0.96, 0.285, 0.865, [(-0.13, -0.66, 0.68), (0.13, -0.66, 0.68), (-0.12, -0.92, 0.64), (0.12, -0.92, 0.64)], 4)
    pf = cbox((0, 0.77, 0.853), (0.16, 0.16, 0.008), 0.003)
    pr = cbox((0, -0.79, 0.873), (0.20, 0.20, 0.008), 0.003)
    return merge(*f), merge(*r), merge(pf, pr)


# ------------------------------------------------------------------ wheels
def wheel(side, width):
    """knobby off-road tyre on a black 12-inch alloy with a polished beadlock ring. Local frame: axle along x (side = outer face)"""
    seg = n_(24, 14); R = S['tyre_r']; Rc = R - 0.024; hw = width / 2; rr = S['rim_r']
    parts = []                                                     # (V, F, material index)
    # carcass
    prof = [(rr + 0.004, -hw * 0.80), (rr + 0.035, -hw * 0.98), (Rc - 0.05, -hw * 1.0), (Rc - 0.012, -hw * 0.96), (Rc, -hw * 0.82),
            (Rc, hw * 0.82), (Rc - 0.012, hw * 0.96), (Rc - 0.05, hw * 1.0), (rr + 0.035, hw * 0.98), (rr + 0.004, hw * 0.80)]
    V, F = lathe(prof, seg, 'x'); parts.append((V, F, 0))
    # knobs: staggered rows across the tread + shoulder blocks that wrap the sidewall
    nk = n_(17, 12)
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
        for x in (-hw * 0.46, hw * 0.46): KV.append(knob(a, x, 0.050, hw * 0.62, 0.024, Rc))
        KV.append(knob(a2, 0.0, 0.046, hw * 0.50, 0.024, Rc))
        if Q >= 0.8:
            for sx in (-1, 1): KV.append(knob(a2, sx * hw * 0.93, 0.044, 0.026, 0.020, Rc - 0.018))   # shoulder blocks (full file only)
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


# ------------------------------------------------------------------ lamps
def headlamps():
    """twin LED headlamps set in the flat raked nose face (local frame: y out of the face)"""
    face_n = np.array([0, 0.17, Y_NOSE - Y_FACE]); face_n /= np.linalg.norm(face_n)
    ylamp = Y_FACE + (Y_NOSE - Y_FACE) * 0.45; zlamp = front_z(0.115, Y_FACE) - 0.17 * 0.45
    out = {}
    for x in (-0.115, 0.115):
        P_ = LK.rect_headlamp(0.125, 0.048, r=0.010, cells=2 if Q >= 0.8 else 1, bezel=0.007, stand=0.016, q=min(Q, 0.55))
        for k, vfs in P_.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, ylamp, zlamp), face_n))
    return out


def taillamp():
    face_n = np.array([0, -0.14, (Y_TFACE - Y_TAIL)]); face_n /= np.linalg.norm(face_n)
    y = Y_TFACE - (Y_TFACE - Y_TAIL) * 0.5; z = rear_z(0.0, Y_TFACE) - 0.14 * 0.5
    P_ = LK.tail_lamp(0.16, 0.040, r=0.010, cells=1, bezel=0.006, stand=0.012, q=Q)
    out = {}
    for k, vfs in P_.items():
        for VF in vfs:
            LK.add_to(out, k, LK.place(VF, (0, y, z), face_n))
    return out


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e

put('body_front', front_body(), 'paint_body', sharp=26)
put('body_rear', rear_body(), 'paint_body', sharp=26)
put('tank_cover', tank_cover(), 'paint_body', sharp=26)
sp_, sv_ = side_panels(); put('side_panels', sp_, 'mech_plastic_black', sharp=40); put('side_vents', sv_, 'mech_vent_black', sharp=40)
fw, nb_, pegs = footwells(); put('floorboards', fw, 'mech_plastic_black', sharp=40)
put('fender_liners', fender_liners(), 'mech_plastic_black'); put('fender_edge_trim', edge_trim(), 'mech_plastic_black')
st, gp = seat(); put('seat', st, 'mech_seat_vinyl'); put('seat_grip_panel', gp, 'mech_seat_grip_grey', sharp=40)
bar, perch, grips, guards, pad = handlebar()
put('handlebar', bar, 'mech_bar_alu'); put('handlebar_controls', perch, 'chassis_mech'); put('grips', grips, 'rubber_grip')
put('hand_guards', guards, 'paint_body', sharp=28); put('bar_pad', pad, 'mech_plastic_black')
gp_, gs_, gg_ = [(np.asarray(V) + [0, 0, BAR_UP], F) for V, F in GAUGE]
put('gauge_pod', gp_, 'mech_plastic_black', sharp=40); put('gauge_screen', gs_, 'mech_gauge_screen'); put('gauge_glass', gg_, 'glass')
fr_, rr_, pads = racks(); put('rack_front', fr_, 'mech_rack_black', 'chassis'); put('rack_rear', rr_, 'mech_rack_black', 'chassis')
put('rack_mount_pads', pads, 'mech_rack_black', 'chassis', sharp=40)
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
           'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail'}
for k, vfs in list(headlamps().items()) + list(taillamp().items()):
    for VF in vfs: put(k, VF, KIT_MAT[k])

put('frame', frame(), 'chassis_mech', 'chassis')
bmp, skid = bumpers(); put('bumpers', bmp, 'chassis_mech', 'chassis'); put('skid_plate', skid, 'mech_gunmetal', 'chassis', sharp=40)
put('nerf_bars', nb_, 'chassis_mech', 'chassis'); put('footpegs', pegs, 'mech_gunmetal', 'chassis', sharp=40)
arms, shk, shafts, springs, knk, cv = suspension()
put('a_arms', arms, 'mech_gunmetal', 'chassis'); put('shocks', shk, 'mech_shock_body', 'chassis')
put('shock_shafts', shafts, 'chrome', 'chassis'); put('shock_springs', springs, 'mech_spring_red', 'chassis')
put('knuckles_hubs', knk, 'mech_gunmetal', 'chassis'); put('drive_shafts', cv, 'chassis_mech', 'chassis')
ec, ea = engine(); put('engine', ec, 'mech_gunmetal', 'chassis', sharp=40); put('engine_cylinder', ea, 'mech_engine_alu', 'chassis', sharp=40)
hd, can, straps, tip = exhaust()
put('exhaust_header', hd, 'mech_exhaust_steel', 'chassis'); put('exhaust_silencer', can, 'mech_silencer', 'chassis', sharp=40)
put('exhaust_straps', straps, 'chassis_mech', 'chassis'); put('exhaust_tip', tip, 'mech_exhaust_tip', 'chassis')

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

for nm, (x, y, z), side, w in (('wheel_front_l', S['wheel_front'], -1, S['tyre_w_front']), ('wheel_front_r', S['wheel_front'], 1, S['tyre_w_front']),
                                ('wheel_rear_l', S['wheel_rear'], -1, S['tyre_w_rear']), ('wheel_rear_r', S['wheel_rear'], 1, S['tyre_w_rear'])):
    V, F, mi = wheel(side, w)
    o = obj(nm, V, F, ['rubber_tyre', 'rubber_tyre', 'rim_black', 'polished_alu', 'chrome'], mi=mi, parent=root, sharp=40)
    o.location = (side * x, y, z)

# game hook-up points (empties; exported as plain glTF nodes, Y up, nose -Z)
for nm, loc, about in (('mount_gun_front', (0.0, 0.77, 0.857), 'front rack centre, top of the mount pad: gun accessory'),
                       ('mount_missiles_rear', (0.0, -0.79, 0.877), 'rear rack centre, top of the mount pad: missile accessory'),
                       ('rider_seat', (0.0, -0.24, S['seat_top']), 'rider hip point on the seat top'),
                       ('rider_hand_l', (-0.36, 0.205, 1.033 + BAR_UP), 'left grip'), ('rider_hand_r', (0.36, 0.205, 1.033 + BAR_UP), 'right grip'),
                       ('rider_foot_l', (-0.40, 0.0, 0.346), 'left footpeg'), ('rider_foot_r', (0.40, 0.0, 0.346), 'right footpeg')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.08; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'gauge_': 1.0, 'seat_grip_panel': 0.9, 'hand_guards': 0.95, 'side_vents': 0.8}, samples=32)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'atv_g1', 'base': 'atv',
                          'method': 'analytic body panels + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
