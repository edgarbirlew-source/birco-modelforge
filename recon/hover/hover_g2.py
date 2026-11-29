# Hover Racer v2 (detail pass, same method as Sky Hopper v2 which Edgar approved 2026-11-27): denser hull and skirt, panel
# gaps cast onto the hull (bow hatch, side access panels, engine deck, fuel cap), louvred side intakes, DRL strips and a tail
# light bar, non-slip deck pads, cleats, mirrors, antenna, tow eyes, nine-blade fans with chrome trailing-edge collars and
# eight stator vanes. Built on v1 (hover_g1.py) below.
#
# Hover Racer (racing hovercraft) for Cross Country Chaos, built the hot rod / monster truck / ATV way: clean analytic
# surfaces, real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Original design.
#
# Edgar 2026-11-27: "Need hovercraft and other vehicles in the model." Replaces the game's 05_hover_racer parametric body
# (car-game assets/vehicles/hover) with a ModelForge master: crisp faceted hull with a hard rub-rail crease, segmented rubber
# skirt (finger segments), twin ducted thrust fans with see-through guards, stator struts, motor pods and twin rudders,
# a glass canopy with two seats, dash and yoke inside, engine hump with louvres, lamp-kit head and tail lamps.
# Same footprint as the game car: 4.4 m long, 2.3 m wide.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up, so the nose points -Z in the file (game frame).
# Game contract: fan blade nodes prop_fan_l / prop_fan_r (car-game src/glb.js spins prop_* about the file's Z axis,
# i.e. the fan axis); no node has "wheel" in its name; paint_body is the only paint; glass only on the canopy.
# usage: python3 hover_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]   (--q=1 master/game file, --q=0.5 phone file)
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import P, loft, lathe, merge, obj, mat, patch, grid_faces
import lampkit as LK
import vkit as K
import detail as D

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]
Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]
PAINT = (123, 44, 191)          # the game's Hover Racer purple (vehicles.js paint.main 0x7b2cbf)
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))


def n_(k, lo=4):
    return max(lo, int(round(k * Q)))


# --game: the car-game file. The in-game paint check (car-game Perceptifx PFX-M11..M15) reads small dark parts inside the paint as
# unpainted spots and thin gaps, and wants a dense paint mesh, so the game file paints the small inserts in body colour, leaves out the
# panel-gap lines and thin light bars (a pixel or two at race distance) and builds the painted hull at a finer pitch.
GAME = '--game' in ARGS
PD = 3.0 if GAME else 1.0
GAME_PART = {'duct_l': 'mech_gunmetal', 'duct_r': 'mech_gunmetal', 'lamp_head_bucket': 'paint_body', 'panel_gaps': None, 'fuel_cap': None, 'lamp_drl': None, 'lamp_tail_bar': None, 'deck_fittings': None, 'mirror_glass': None, 'deck_pads': None, 'deck_pad_ribs': None, 'livery_stripes': None, 'mount_pads': None, 'rudders': 'mech_rubrail_black', 'fan_collar_l': None, 'fan_collar_r': None,
             'hump_louvres': None, 'intake_wells': None, 'intake_slats': None,
             'lamp_head_bezel': 'paint_body', 'lamp_tail_bezel': 'paint_body', 'fan_guard_l': None, 'fan_guard_r': None}


G.reset(); SC = G.SC
mat('paint_body', PAINT, *((0.0, 0.95) if GAME else (0.35, 0.24)))   # game: satin, so the game's clear coat does not
# draw a white glint line along every crisp edge (the in-game seam check counts them)                       # metallic gloss; no clear coat (car-game does not load KHR_materials_clearcoat)
mat('livery_white', (236, 237, 240), 0.0, 0.3)             # accent stripes: own material so the paint shop recolours around them
mat('mech_skirt_rubber', (34, 34, 36), 0.0, 0.88)          # skirt: heavy rubberised fabric
mat('mech_rubrail_black', (30, 30, 32), 0.0, 0.6)
mat('mech_duct_liner', (58, 60, 64), 0.6, 0.4)             # inside of the ducts
mat('mech_fan_blade', (40, 40, 43), 0.2, 0.45)             # composite blades
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)              # struts, motor pods, rudder hinges
mat('mech_guard_wire', (200, 203, 208), 1.0, 0.25)         # stainless fan guards
mat('mech_vent_black', (32, 32, 34), 0.0, 0.7)
mat('mech_interior', (44, 44, 47), 0.0, 0.7)               # cockpit tub, dash
mat('mech_seat_vinyl', (36, 36, 39), 0.0, 0.62)
mat('mech_seat_accent', (150, 32, 32), 0.0, 0.55)
mat('mech_gauge_screen', (20, 26, 30), 0.0, 0.3, emit=(40, 140, 170), estr=0.6)
mat('mech_canopy_frame', (26, 26, 28), 0.3, 0.35)
mat('glass', (70, 82, 92), 0.0, 0.04)                      # canopy, see-through
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.42
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('light_drl', (235, 242, 255), 0.0, 0.2, emit=(220, 235, 255), estr=2.0)
mat('mech_seam', (10, 10, 12), 0.0, 0.85)                   # panel gaps
mat('mech_deck_grip', (40, 40, 43), 0.0, 0.95)             # non-slip deck pads
mat('mech_mirror_glass', (120, 130, 140), 1.0, 0.05)
LK.materials(master=False)      # see-through lenses by blended alpha (library models may not use transmission)

PARTS = {}


def put(name, VF, m, parent='body', sharp=None):
    if GAME and name in GAME_PART:
        m = GAME_PART[name]
        if m is None: return
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)


def polyline(pts, step, closed=False):
    P_ = np.asarray(pts, float)
    if closed: P_ = np.r_[P_, P_[:1]]
    out = [P_[0]]
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / step)))
        for j in range(1, k + 1): out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
    return np.array(out)


def tube(path, r, seg=None, cap=True, step=0.25):
    return G.tube(polyline(path, step), r, seg or n_(6, 5), cap)


def cbox(c, size, ch=0.004, R=None):
    """chamfered box (crisp machined part); R rotates it about its centre"""
    from scipy.spatial import ConvexHull
    h = np.asarray(size, float) / 2; ch = min(ch, *(h * 0.45)); pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for k in range(3):
                    d = np.array([sx * h[0], sy * h[1], sz * h[2]]); d[k] -= np.sign(d[k]) * ch; pts.append(d)
    pts = np.array(pts); hull = ConvexHull(pts)
    if R is not None: pts = pts @ np.asarray(R).T
    return pts + np.asarray(c, float), [tuple(int(i) for i in t) for t in hull.simplices]


def plank(a, b, w, t, up=(0, 0, 1)):
    """flat strut from a to b: width w across 'up' x axis, thickness t"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); ex = d / L
    up = np.asarray(up, float); ez = up - ex * (up @ ex); ez /= np.linalg.norm(ez); ey = np.cross(ez, ex)
    R = np.c_[ex, ey, ez]
    return cbox((a + b) / 2, (L, t, w), min(0.003, t * 0.4), R)


def ring_faces(nr, nc):
    """grid closed in both directions (a torus-like loft)"""
    return grid_faces(nr, nc, closed_c=True, closed_r=True)


def chaikin(pts, it=3, closed=True):
    P_ = np.asarray(pts, float)
    for _ in range(it):
        Q_ = []
        n = len(P_)
        for i in range(n if closed else n - 1):
            a, b = P_[i], P_[(i + 1) % n]
            Q_ += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        P_ = np.array(Q_)
    return P_


# ------------------------------------------------------------------ hull: lofted crisp sections (paint)
YN, YS = 2.20, -2.20                      # nose face, stern (transom)
HW = P([(-2.20, 0.97), (-2.05, 1.03), (-1.6, 1.065), (0.6, 1.07), (1.2, 1.04), (1.6, 0.96), (1.9, 0.83), (2.08, 0.68), (2.20, 0.52)])
RAIL = P([(-2.2, 0.445), (0.8, 0.445), (1.6, 0.46), (2.2, 0.50)])            # rub-rail crease height (kicks up at the bow)
DE = P([(-2.2, 0.640), (-0.6, 0.650), (0.6, 0.660), (1.3, 0.650), (1.8, 0.610), (2.2, 0.555)])   # deck edge height (bow slopes down)
CROWN = 0.045                              # deck crown above the deck edge at the centre line
ZB = 0.285                                 # hull bottom (the skirt bag hangs under it)
TH = 0.085                                 # tumblehome: deck edge sits this far inside the rail


def deck_xe(y): return float(HW(y)) - TH


def deck_z(x, y):
    """top of the hull at (x, y): crowned deck, chamfered deck edge"""
    xe = deck_xe(y); ze = float(DE(y)); ax = abs(x)
    return float(np.interp(ax, [0, xe * 0.55, xe - 0.035, xe], [ze + CROWN, ze + CROWN * 0.62, ze + 0.004, ze - 0.012]))


def hull_ring(y):
    hw = float(HW(y)); rz = float(RAIL(y)); xe = deck_xe(y); ze = float(DE(y)); hb = hw - 0.17
    right = [(0.0, ZB), (hb * 0.5, ZB), (hb, ZB), (hb + 0.04, ZB + 0.02),              # flat bottom, chamfer
             (hw - 0.015, rz - 0.055), (hw, rz - 0.012), (hw, rz), (hw - 0.012, rz + 0.012),   # flared lower side up to the crisp rail
             (xe + 0.012, ze - 0.03), (xe, ze - 0.012), (xe - 0.035, ze + 0.004),       # tumblehome side, crisp deck edge
             (xe * 0.55, ze + CROWN * 0.62), (xe * 0.25, ze + CROWN * 0.92)]
    if GAME:   # same crown, sampled finer so the deck shades smoothly (z = CROWN * (1 - u^2)^1.3 runs through the two points above)
        right = right[:11] + [(xe * u, ze + CROWN * (1 - u * u) ** 1.3) for u in (0.88, 0.76, 0.64, 0.52, 0.40, 0.29, 0.19, 0.10)]
    pts = right + [(-x, z) for x, z in right[1:][::-1]] + [(0.0, ze + CROWN)]
    # ring order: closed loop (x, z); drop the duplicated centre-top
    loop = right + [(0.0, ze + CROWN)] + [(-x, z) for x, z in right[::-1][:-1]]
    loop = loop[:-0] if False else loop
    return np.array([(x, y, z) for x, z in loop])


def end_cap(ring, inward, steps=3):
    """flat end face from concentric shrunk rings (no fan streaks); inward = +1 if the face looks +y"""
    c = ring.mean(0); rings = [ring]
    for k in range(1, steps + 1):
        t = 1 - k / (steps + 0.6)
        rings.append(c + (ring - c) * t)
    V, F = loft(rings, cap1=True)
    if inward < 0: F = [tuple(reversed(f)) for f in F]
    return V, F


def hull():
    ys = list(np.linspace(YS, YN, n_(120 * PD, 40)))
    ys += [YS + 0.01, YS + 0.03, YN - 0.01, YN - 0.03]
    ys = np.unique(np.round(ys, 4))
    rings = [hull_ring(y) for y in ys]
    V, F = loft(rings)
    nose = end_cap(rings[-1], +1); stern = end_cap(rings[0], -1)
    # nose face and transom are flat crisp faces (the lamps sit on them)
    return merge((V, F), nose, stern)


def rub_rail():
    """black rubber rub rail on the crisp rail line, all the way round. v2: cast outward from a rounded inner outline onto the
    hull, so it follows the nose corners exactly instead of cutting inside them"""
    inner = D.soft_poly(D.rrect2(-0.45, 0.45, YS + 0.45, YN - 0.45, 0.30, 10), 0.05, 1)
    inner = np.array(inner); nrm = np.roll(inner, -1, 0) - np.roll(inner, 1, 0)
    nrm = np.c_[nrm[:, 1], -nrm[:, 0]]; nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    if nrm[np.argmax(inner[:, 0])] @ [1, 0] < 0: nrm = -nrm
    pts = []
    for (x, y), (nx, ny) in zip(inner, nrm):
        yy = min(max(y, YS), YN); z = float(RAIL(yy)) - 0.006
        h = S.cast((x, y, z), (-nx, -ny, 0.0), lift=0.010)
        if h is not None: pts.append(h)
    pts = D.resample(pts, 0.05 / min(1.0, max(Q, 0.4)), True)
    return G.tube(pts, 0.032, n_(8, 6), cap=False)


def stripes():
    """two white racing stripes from the bow over the deck to the canopy (decal-thin panels laid on the paint)"""
    out = []
    for x0 in (-0.30, 0.18):
        ys = np.linspace(1.02, YN - 0.04, n_(16, 8)); us = np.linspace(x0, x0 + 0.12, 3)
        Gd = np.array([[(u, y, deck_z(u, y) + 0.006) for u in us] for y in ys])
        nr = np.zeros_like(Gd); nr[..., 2] = 1
        out.append(patch(Gd, 0.0015, nr))
    return merge(*out)


# ------------------------------------------------------------------ skirt: segmented rubber bag round the hull
def skirt():
    ys = np.linspace(YS + 0.06, YN - 0.08, 26)
    right = [(float(HW(y)) - 0.02, y) for y in ys]
    plan = right + [(-x, y) for x, y in right[::-1]]
    plan = chaikin(plan, 4)
    # resample evenly
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[plan, plan[:1]], axis=0), axis=1))]
    Ltot = seg[-1]; ns = n_(240, 90)
    s = np.linspace(0, Ltot, ns, endpoint=False)
    px = np.interp(s, seg, np.r_[plan[:, 0], plan[:1, 0]]); py = np.interp(s, seg, np.r_[plan[:, 1], plan[:1, 1]])
    pts = np.c_[px, py]
    tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    nrm = np.c_[tg[:, 1], -tg[:, 0]]                          # outward (the loop runs right side nose-ward, so right-hand normal is out)
    if (nrm[np.argmax(px)] @ [1, 0]) < 0: nrm = -nrm
    # section (d outward from the plan line, z); the outer bulge swells per finger segment
    sec = np.array([(-0.14, 0.29), (-0.02, 0.385), (0.05, 0.36), (0.10, 0.29), (0.125, 0.20), (0.11, 0.11), (0.06, 0.045),
                    (0.0, 0.022), (-0.08, 0.018), (-0.15, 0.03), (-0.19, 0.08), (-0.19, 0.20)])
    bulge = np.array([0, 0.4, 0.8, 1.0, 1.0, 1.0, 0.8, 0.5, 0.2, 0, 0, 0])
    fing = 0.27                                               # finger segment pitch (m)
    rings = []
    for i in range(ns):
        ph = (s[i] / fing) % 1.0; k = 1.0 - 0.22 * (abs(math.cos(math.pi * ph)) ** 6)   # crease between fingers
        d = sec[:, 0] * np.where(sec[:, 0] > 0, (1 - bulge * (1 - k)), 1.0)
        z = sec[:, 1]
        rings.append(np.c_[pts[i, 0] + nrm[i, 0] * d, pts[i, 1] + nrm[i, 1] * d, z])
    R = np.array(rings); nr, nc = R.shape[:2]
    return R.reshape(-1, 3), ring_faces(nr, nc)


# ------------------------------------------------------------------ canopy, cockpit
CY0, CY1 = -0.62, 0.98                    # canopy base, rear and front
CH = P([(CY0, 0.03), (-0.52, 0.20), (-0.38, 0.42), (-0.15, 0.55), (0.10, 0.585), (0.35, 0.55), (0.60, 0.40), (0.82, 0.20), (CY1, 0.03)])
CW = P([(CY0, 0.42), (-0.45, 0.57), (-0.1, 0.62), (0.4, 0.61), (0.75, 0.52), (CY1, 0.34)])


def canopy_section(y, grow=0.0, nside=4, ntop=5, ncorner=4, nbot=5):
    wb = float(CW(y)) + grow; h = float(CH(y)) + grow; wt = wb * 0.66; r = min(0.07, h * 0.3, wt * 0.4)
    zb = lambda x: deck_z(x, y) + 0.004 - grow * 0.2
    pts = []
    # right side bottom -> top (straight, slight tumblehome)
    for t in np.linspace(0, 1, nside, endpoint=False):
        x = wb + (wt - wb) * t; pts.append((x, zb(wb) + (h - r) * t))
    # top right corner arc
    cx, cz = wt - r, zb(0) * 0 + zb(wb) + h - r
    a0 = math.atan2(h - r, (wt - wb)) if False else 0.0
    for a in np.linspace(0, math.pi / 2, ncorner, endpoint=False):
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    for x in np.linspace(wt - r, -(wt - r), ntop, endpoint=False):
        pts.append((x, cz + r))
    for a in np.linspace(math.pi / 2, math.pi, ncorner, endpoint=False):
        pts.append((-cx + r * math.cos(a), cz + r * math.sin(a)))
    for t in np.linspace(1, 0, nside, endpoint=False):
        x = -(wb + (wt - wb) * t); pts.append((x, zb(wb) + (h - r) * t))
    for x in np.linspace(-wb, wb, nbot, endpoint=False):
        pts.append((x, zb(x)))
    return np.array([(x, y, z) for x, z in pts])


CY_COWL = 0.88      # game file: the glass stops here and a painted cowl closes the low nose of the canopy (seen through at a grazing angle the glass tip read as a dark spot)


def canopy():
    ys = np.linspace(CY0, CY_COWL if GAME else CY1, n_(26, 14))
    rings = [canopy_section(y) for y in ys]
    return loft(rings, cap0=True, cap1=True)


def canopy_cowl():
    ys = np.linspace(CY_COWL, CY1, 6)
    return loft([canopy_section(y) for y in ys], cap0=True, cap1=True)


def canopy_frame():
    """black sill round the canopy base, a windscreen hoop and a roll hoop"""
    out = []
    ys = np.linspace(CY0 + 0.01, CY1 - 0.01, 18)
    right = [(float(CW(y)) + 0.01, y, deck_z(float(CW(y)), y) + 0.012) for y in ys]
    loop = right + [(-x, y, z) for x, y, z in right[::-1]]
    out.append(G.tube(polyline(chaikin(loop, 2), 0.15, closed=True), 0.020, n_(6, 5), cap=False))
    for yh, r in ((0.62, 0.026), (-0.30, 0.030)):
        sec = canopy_section(yh, grow=0.012, nbot=0)
        out.append(tube(sec[1:-1], r, n_(6, 5), step=0.12))
    # centre spine over the top, windscreen hoop to roll hoop
    ys = np.linspace(-0.30, 0.62, 10)
    out.append(tube([(0, y, deck_z(0, y) + float(CH(y)) + 0.012) for y in ys], 0.014, n_(6, 5), step=0.12))
    return merge(*out)


def cockpit():
    """interior: floor tub, two bucket seats, dash with gauge screen, steering yoke"""
    tub = []; seats = []; acc = []
    # floor pan laid on the deck under the canopy
    ys = np.linspace(CY0 + 0.06, CY1 - 0.12, n_(10, 6)); us = np.linspace(-1, 1, n_(8, 6))
    Gd = np.array([[(u * float(CW(y)) * 0.92, y, deck_z(u * float(CW(y)) * 0.92, y) + 0.008) for u in us] for y in ys])
    nr = np.zeros_like(Gd); nr[..., 2] = 1
    tub.append(patch(Gd, 0.006, nr))
    for x in (-0.27, 0.27):
        z0 = deck_z(x, -0.15) + 0.014
        seats.append(cbox((x, 0.10, z0 + 0.07), (0.40, 0.42, 0.12), 0.035))                   # cushion
        seats.append(cbox((x, -0.14, z0 + 0.27), (0.42, 0.10, 0.40), 0.035, G.rotm('X', math.radians(-14))))   # back
        for sx in (-1, 1):                                                                     # side bolsters
            seats.append(cbox((x + sx * 0.19, 0.08, z0 + 0.14), (0.06, 0.38, 0.12), 0.02))
        acc.append(cbox((x, -0.19, z0 + 0.48), (0.24, 0.09, 0.12), 0.03, G.rotm('X', math.radians(-14))))   # head rest (accent)
    # dash cowl across the front of the cockpit
    dz = deck_z(0, 0.55)
    tub.append(cbox((0, 0.56, dz + 0.15), (0.92, 0.16, 0.14), 0.03, G.rotm('X', math.radians(25))))
    screen = cbox((0, 0.505, dz + 0.19), (0.34, 0.012, 0.09), 0.003, G.rotm('X', math.radians(25)))
    # yoke: column + bar with two grips
    col = tube([(0, 0.52, dz + 0.17), (0, 0.38, dz + 0.27)], 0.018, n_(8, 6))
    bar = tube([(-0.17, 0.37, dz + 0.31), (-0.15, 0.37, dz + 0.27), (0.15, 0.37, dz + 0.27), (0.17, 0.37, dz + 0.31)], 0.016, n_(8, 6), step=0.08)
    return merge(*tub), merge(*seats), merge(*acc), screen, merge(col, bar)


# ------------------------------------------------------------------ engine hump with louvres
HY0, HY1 = -1.52, -0.66


def hump():
    """crisp trapezoid-section engine hump between the canopy and the fans (paint) + black louvre slats on top"""
    ys = np.linspace(HY0, HY1, n_(10, 6)); rings = []
    for y in ys:
        t = (y - HY0) / (HY1 - HY0)
        wb = 0.52 - 0.10 * t; wt = wb - 0.10; h = 0.20 * min(1.0, (HY1 - y) / 0.10 + 0.15) * min(1.0, (y - HY0) / 0.04 + 0.4)
        h = max(h, 0.02)
        zb = lambda x: deck_z(x, y) - 0.01
        pts = [(wb, zb(wb)), (wt + 0.012, zb(0) + h - 0.006), (wt, zb(0) + h), (0, zb(0) + h + 0.012), (-wt, zb(0) + h),
               (-(wt + 0.012), zb(0) + h - 0.006), (-wb, zb(-wb)), (0, zb(0))]
        rings.append([(x, y, z) for x, z in pts])
    V, F = loft(rings, cap0=True, cap1=True)
    louv = []
    for k in range(n_(7, 4)):
        y = HY0 + 0.14 + k * (HY1 - HY0 - 0.30) / max(1, n_(7, 4) - 1)
        zt = deck_z(0, y) - 0.01 + 0.20 + 0.012
        louv.append(cbox((0, y, zt + 0.008), (0.66, 0.035, 0.016), 0.004, G.rotm('X', math.radians(-20))))
    return (V, F), merge(*louv)


# ------------------------------------------------------------------ ducted fans
FX, FY, FZ = 0.545, -1.83, 1.16          # duct centres (x = +-FX)
RI, RO, DL = 0.415, 0.495, 0.25          # inner radius, outer radius, half length


def duct():
    """duct ring: painted outside with a crisp trailing edge, rounded bellmouth intake lip, dark liner inside"""
    seg = n_(72, 30)
    outer = [(RI + 0.025, DL + 0.010), (RI + 0.045, DL + 0.020), (RO - 0.02, DL + 0.012), (RO, DL - 0.02), (RO, -DL + 0.03),
             (RO - 0.008, -DL + 0.004), (RO - 0.03, -DL)]
    inner = [(RO - 0.03, -DL), (RI + 0.02, -DL), (RI + 0.004, -DL + 0.01), (RI, -DL + 0.06), (RI, DL - 0.05), (RI + 0.006, DL - 0.015),
             (RI + 0.025, DL + 0.010)]
    Vo, Fo = lathe(outer, seg, 'y'); Vi, Fi = lathe(inner, seg, 'y')
    return (Vo, Fo), (Vi, Fi)


def fan():
    """nine twisted composite blades on a spinner hub (local frame, axis = y, centre at origin)"""
    nb = 9; out = []; nrad = n_(8, 4); nch = n_(5, 3)
    for k in range(nb):
        a0 = 2 * math.pi * k / nb
        Gd = np.zeros((nrad, nch, 3)); Nn = np.zeros_like(Gd)
        for i, r in enumerate(np.linspace(0.10, RI - 0.012, nrad)):
            t = (r - 0.10) / (RI - 0.112)
            pitch = math.radians(48 - 26 * t); chord = 0.105 - 0.025 * t
            for j, c in enumerate(np.linspace(-0.5, 0.5, nch)):
                a = a0 + c * chord * math.cos(pitch) / r; yy = -c * chord * math.sin(pitch)
                Gd[i, j] = (r * math.cos(a), yy, r * math.sin(a))
                tang = np.array([-math.sin(a) * math.cos(pitch), -math.sin(pitch), math.cos(a) * math.cos(pitch)])
                rad = np.array([math.cos(a), 0, math.sin(a)]); nn = np.cross(rad, tang); Nn[i, j] = nn / np.linalg.norm(nn)
        out.append(patch(Gd, 0.008, Nn))
    hub = lathe([(0.0, 0.16), (0.04, 0.15), (0.08, 0.11), (0.105, 0.05), (0.11, -0.03), (0.105, -0.06)], n_(16, 10), 'y')
    return merge(*out), hub


def fan_guard():
    """stainless intake guard: three rings and eight spokes just ahead of the intake lip (local frame)"""
    out = []; y = DL + 0.04
    for r in (0.15, 0.29, RI + 0.02):
        a = np.linspace(0, 2 * math.pi, n_(32, 20) if r > 0.2 else n_(18, 12), endpoint=False)
        pts = np.c_[r * np.cos(a), np.full(len(a), y), r * np.sin(a)]
        out.append(G.tube(np.r_[pts, pts[:1]], 0.006, 5, cap=False))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        out.append(tube([(0.04 * math.cos(a), y, 0.04 * math.sin(a)), ((RI + 0.03) * math.cos(a), y - 0.01, (RI + 0.03) * math.sin(a))], 0.006, 5, step=0.12))
    out.append(lathe([(0.0, y + 0.012), (0.05, y + 0.006), (0.05, y - 0.006), (0.0, y - 0.012)], 12, 'y'))
    return merge(*out)


def stator():
    """motor pod behind the fan on four flat struts (local frame)"""
    pod = lathe([(0.0, -0.02), (0.10, -0.03), (0.12, -0.08), (0.12, -0.20), (0.09, -0.29), (0.035, -0.33), (0.0, -0.335)], n_(16, 10), 'y')
    st = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        st.append(plank((0.10 * math.cos(a), -0.14, 0.10 * math.sin(a)), ((RI + 0.01) * math.cos(a), -0.14, (RI + 0.01) * math.sin(a)),
                        0.07, 0.014, up=(0, 1, 0)))
    for k in range(8):                                     # v2: eight thin stator vanes straightening the wash behind the fan
        a = k * math.pi / 4 + math.pi / 8
        st.append(plank((0.115 * math.cos(a), -0.22, 0.115 * math.sin(a)), ((RI - 0.005) * math.cos(a), -0.22, (RI - 0.005) * math.sin(a)),
                        0.09, 0.006, up=(math.cos(a + 1.2) * 0.4, 1, math.sin(a + 1.2) * 0.4)))
    return pod, merge(*st)


def collar():
    """v2: polished trim ring on the duct trailing edge and a thin one on the intake lip (local frame)"""
    out = []
    for r, y, rr in ((RO - 0.012, -DL + 0.004, 0.009), (RI + 0.032, DL + 0.016, 0.006)):
        a = np.linspace(0, 2 * math.pi, n_(64, 28), endpoint=False)
        pts = np.c_[r * np.cos(a), np.full(len(a), y), r * np.sin(a)]
        out.append(G.tube(np.r_[pts, pts[:1]], rr, 6, cap=False))
    return merge(*out)


def rudders():
    """twin vertical rudders behind each duct on a hinge rod (world frame, both sides)"""
    vanes, rods = [], []
    for sx in (-1, 1):
        cx = sx * FX
        for dx in (-0.16, 0.16):
            x = cx + dx; hz = math.sqrt(max(RI ** 2 - dx ** 2, 0.01)) - 0.03
            vanes.append(cbox((x, FY - DL - 0.10, FZ), (0.026, 0.16, 2 * hz), 0.009))
        rods.append(tube([(cx - 0.30, FY - DL - 0.035, FZ), (cx + 0.30, FY - DL - 0.035, FZ)], 0.012, n_(8, 6), step=0.15))
        for dz in (-RI + 0.02, RI - 0.02):   # hinge rod hangers from the duct trailing edge
            rods.append(tube([(cx, FY - DL + 0.01, FZ + dz), (cx, FY - DL - 0.04, FZ + dz * 0.98)], 0.010, 6))
        rods.append(tube([(cx, FY - DL - 0.035, FZ - RI + 0.02), (cx, FY - DL - 0.035, FZ + RI - 0.02)], 0.010, 6, step=0.15))
    return merge(*vanes), merge(*rods)


def pylons():
    """painted pylon fairings from the deck up into each duct, and a spine joining the two ducts"""
    out = []
    for sx in (-1, 1):
        x = sx * FX; y0, y1 = FY - 0.16, FY + 0.16
        rings = []
        for y in np.linspace(y0, y1, 5):
            zb = deck_z(x, y) - 0.01; zt = FZ - RO + 0.05; w = 0.07 + 0.02 * (zt - zb)
            rings.append([(x + w, y, zb), (x + 0.045, y, zt), (x - 0.045, y, zt), (x - w, y, zb)])
        out.append(loft(rings, cap0=True, cap1=True))
    # spine between the ducts (a crisp box faired into both duct sides)
    out.append(cbox((0, FY, FZ), (2 * (FX - RO) + 0.06, 0.30, 0.14), 0.02))
    # strut from the spine down to the deck (not in the game file: in the spine's shadow it reads as a dark plate on the deck)
    if not GAME: out.append(cbox((0, FY, (FZ + deck_z(0, FY)) / 2 - 0.02), (0.10, 0.26, FZ - deck_z(0, FY) - 0.04), 0.015))
    return merge(*out)


# ------------------------------------------------------------------ lamps
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
           'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail'}


def lamps():
    out = {}
    zl = (ZB + float(DE(YN))) / 2 + 0.03
    for x in (-0.27, 0.27):
        P_ = LK.rect_headlamp(0.24, 0.075, r=0.012, cells=2 if Q >= 0.8 else 1, bezel=0.010, stand=0.014 if GAME else 0.040, q=min(Q, 0.7))
        for k, vfs in P_.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, YN, zl), (0, 1, 0)))
    zt = (ZB + float(DE(YS))) / 2 + 0.03
    for x in (-0.66, 0.66):
        P_ = LK.tail_lamp(0.26, 0.07, r=0.010, cells=1, bezel=0.008, stand=0.022, q=Q)
        for k, vfs in P_.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, YS, zt), (0, -1, 0)))
    return out


def vents():
    """crisp black intake vents in the hull sides ahead of the fans (cooling for the lift engine)"""
    out = []
    for sx in (-1, 1):
        for k in range(3):
            y = -0.95 - k * 0.13; x = sx * (float(HW(y)) - TH * 0.45)
            z = (float(RAIL(y)) + float(DE(y))) / 2 + 0.005
            out.append(cbox((x, y, z), (0.03, 0.085, 0.10), 0.006, G.rotm('Y', sx * math.radians(-40))))
    return merge(*out)


def mount_pads():
    pf = cbox((0, 1.55, deck_z(0, 1.55) + 0.006), (0.22, 0.22, 0.012), 0.003)
    pr = cbox((0, -1.20, deck_z(0, -1.20) - 0.01 + 0.20 + 0.03), (0.20, 0.20, 0.012), 0.003)
    return pf, pr



# ------------------------------------------------------------------ v2 detail: cast onto the finished hull
HULL = hull()
S = D.Surface(*HULL, q=Q)


def panel_gaps():
    out = []
    out.append(S.seam_top(D.rrect2(-0.15, 0.15, 1.30, 1.86, 0.05, n_(5, 3))))              # bow hatch (gun pad sits on it)
    out.append(S.seam_top(D.rrect2(-0.66, 0.66, -1.62, -0.72, 0.07, n_(5, 3))))            # engine deck lid round the hump
    for sx in (-1, 1):
        for y0, y1 in ((0.15, 0.95), (-0.70, -0.05)):                                    # side access panels on the tumblehome
            out.append(S.seam_side(sx, D.soft_poly([(y0, 0.485), (y1, 0.485), (y1, 0.605), (y0, 0.605)], 0.03, 1)))
    fuel = [(0.80 + 0.05 * math.cos(t), -0.40 + 0.05 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    out.append(S.seam_top(fuel, 0.0035))
    return D.keep(out)


def fuel_cap():
    V, F = lathe([(0.0, 0.008), (0.035, 0.008), (0.042, 0.004), (0.042, 0.0)], 14, 'z')
    return V + S.top(0.80, -0.40, 0.0), F


def side_intakes():
    W, Sl = [], []
    for sx in (-1, 1):
        w, sl = S.louvre_side(sx, -1.30, -0.88, 0.49, 0.60, 4); W.append(w); Sl.append(sl)
    return D.keep(W), D.keep(Sl)


def light_strips():
    drl, tail = [], []
    for sx in (-1, 1):
        drl.append(S.strip([S.front(sx * x, 0.392, 0.004) for x in np.linspace(0.12, 0.42, 8)], 0.009))
    tail.append(S.strip([S.rear(x, 0.492, 0.004) for x in np.linspace(-0.48, 0.48, 16)], 0.010))
    return D.keep(drl), D.keep(tail)


def deck_pads():
    """non-slip boarding pads on the side decks beside the canopy, with raised ribs"""
    pads, ribs = [], []
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.70, sx * 0.90))
        pads.append(S.inset_top(x0, x1, -0.45, 0.55, 4, 8, lift=0.004, th=0.004))
        for y in np.linspace(-0.40, 0.50, 10):
            a = S.top(x0 + 0.02, y, 0.0); b = S.top(x1 - 0.02, y, 0.0)
            if a is not None and b is not None: ribs.append(K.plank(a + [0, 0, 0.010], b + [0, 0, 0.010], 0.012, 0.006))
    return D.keep(pads), D.keep(ribs)


def fittings():
    """deck cleats, tow eyes, mirrors on the windscreen hoop, whip antenna on the fan spine"""
    cl, mir, mg = [], [], []
    for sx in (-1, 1):
        for y in (1.62, -1.98):
            x = sx * (deck_xe(y) - 0.12); p = S.top(x, y, 0.0)
            cl.append(cbox(p + [0, 0, 0.022], (0.04, 0.16, 0.014), 0.004))
            for dy in (-0.045, 0.045): cl.append(cbox(p + [0, dy, 0.010], (0.025, 0.022, 0.022), 0.003))
        a = (sx * 0.50, 0.66, deck_z(0.5, 0.66) + 0.20); b = (sx * 0.66, 0.70, deck_z(0.5, 0.66) + 0.28)
        mir.append(tube([a, b], 0.010, 6, step=0.05))
        mir.append(cbox(np.array(b) + [sx * 0.05, 0, 0.02], (0.13, 0.05, 0.085), 0.018))
        mg.append(cbox(np.array(b) + [sx * 0.05, -0.027, 0.02], (0.11, 0.004, 0.068), 0.001))
    for y, d in ((YN, 1), (YS, -1)):                                   # tow eyes under the lamps
        p = np.array([0, y + d * 0.03, ZB + 0.06])
        a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        ring = np.c_[0.035 * np.cos(a), np.zeros(len(a)), 0.035 * np.sin(a)] + p
        cl.append(G.tube(np.r_[ring, ring[:1]], 0.009, 6, cap=False))
    cl.append(tube([(0.05, FY + 0.10, FZ + 0.07), (0.05, FY + 0.06, FZ + 0.62)], 0.005, 5, step=0.1))
    V, F = lathe([(0.0, 0.03), (0.016, 0.02), (0.016, 0.0), (0.0, -0.002)], 10, 'z'); cl.append((V + [0.05, FY + 0.10, FZ + 0.07], F))
    return merge(*cl), merge(*mir), merge(*mg)


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('hover', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e

if GAME:   # game file: the flared lower hull under the rub rail in black, so the black rail is an edge of the paint, not a gap inside it
    _V = np.asarray(HULL[0]); _lo = [f for f in HULL[1] if _V[list(f), 2].mean() < float(RAIL(_V[list(f), 1].mean())) - 0.004]
    _up = [f for f in HULL[1] if _V[list(f), 2].mean() >= float(RAIL(_V[list(f), 1].mean())) - 0.004]
    put('hull', (_V, _up), 'paint_body', sharp=25); put('hull_lower', (_V, _lo), 'mech_rubrail_black', sharp=25)
else:
    put('hull', HULL, 'paint_body', sharp=25)
put('livery_stripes', stripes(), 'livery_white', sharp=40)
put('rub_rail', rub_rail(), 'mech_rubrail_black')
put('skirt', skirt(), 'mech_skirt_rubber', 'chassis', sharp=50)
put('canopy_glass', canopy(), 'glass', sharp=30)
if GAME: put('canopy_cowl', canopy_cowl(), 'paint_body', sharp=30)
put('canopy_frame', canopy_frame(), 'mech_canopy_frame')
tub_, seats_, acc_, scr_, yoke_ = cockpit()
put('cockpit_tub', tub_, 'mech_interior', sharp=40); put('seats', seats_, 'mech_seat_vinyl', sharp=40)
put('seat_headrests', acc_, 'mech_seat_accent', sharp=40); put('dash_screen', scr_, 'mech_gauge_screen', sharp=40)
put('yoke', yoke_, 'mech_gunmetal')
hp_, lv_ = hump(); put('engine_hump', hp_, 'paint_body', sharp=25); put('hump_louvres', lv_, 'mech_vent_black', sharp=40)
iw_, is_ = side_intakes(); put('intake_wells', iw_, 'mech_vent_black', sharp=40); put('intake_slats', is_, 'mech_rubrail_black', sharp=40)
put('panel_gaps', panel_gaps(), 'mech_seam'); put('fuel_cap', fuel_cap(), 'chrome', sharp=40)
dr_, tl_ = light_strips(); put('lamp_drl', dr_, 'light_drl'); put('lamp_tail_bar', tl_, 'light_tail')
pd_, rb_ = deck_pads(); put('deck_pads', pd_, 'mech_deck_grip', sharp=40); put('deck_pad_ribs', rb_, 'mech_deck_grip', sharp=40)
fc_, mb_, mg_ = fittings(); put('deck_fittings', fc_, 'chrome', 'chassis', sharp=40)
put('mirrors', mb_, 'paint_body', sharp=40); put('mirror_glass', mg_, 'mech_mirror_glass', sharp=40)
put('pylons', pylons(), 'paint_body', sharp=30)
pf_, pr_ = mount_pads(); put('mount_pads', merge(pf_, pr_), 'mech_gunmetal', 'chassis', sharp=40)
for k, vfs in lamps().items():
    for VF in vfs: put(k, VF, KIT_MAT[k])

(dVo, dFo), (dVi, dFi) = duct(); pod_, struts_ = stator(); guard_ = fan_guard(); col_ = collar()
for sx, side in ((-1, 'l'), (1, 'r')):
    c = np.array([sx * FX, FY, FZ])
    put('duct_' + side, (dVo + c, dFo), 'paint_body', sharp=35)
    put('duct_liner_' + side, (dVi + c, dFi), 'mech_duct_liner', sharp=35)
    put('motor_pod_' + side, (pod_[0] + c, pod_[1]), 'mech_gunmetal', 'chassis', sharp=40)
    put('stator_struts_' + side, (struts_[0] + c, struts_[1]), 'mech_gunmetal', 'chassis', sharp=40)
    put('fan_guard_' + side, (guard_[0] + c, guard_[1]), 'mech_guard_wire', 'chassis')
    put('fan_collar_' + side, (col_[0] + c, col_[1]), 'chrome', 'chassis', sharp=40)
rv_, rr_ = rudders(); put('rudders', rv_, 'paint_body', sharp=35); put('rudder_hinges', rr_, 'mech_gunmetal', 'chassis')

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

blades, hub = fan()
for sx, side in ((-1, 'l'), (1, 'r')):
    V, F = merge(blades, hub); mi = [0] * len(blades[1]) + [1] * len(hub[1])
    if sx < 0:      # left fan turns the other way: mirror the blades
        V = V * [-1, 1, 1]; F = [tuple(reversed(f)) for f in F]
    o = obj('prop_fan_' + side, V, F, ['mech_fan_blade', 'mech_gunmetal'], mi=mi, parent=root, sharp=40)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    o.location = (sx * FX, FY + 0.06, FZ)

for nm, loc, about in (('mount_gun_front', (0.0, 1.55, deck_z(0, 1.55) + 0.012), 'bow deck pad ahead of the canopy: gun accessory'),
                       ('mount_missiles_rear', (0.0, -1.20, deck_z(0, -1.20) + 0.226), 'engine hump pad: missile accessory'),
                       ('rider_seat', (-0.27, 0.08, deck_z(-0.27, -0.15) + 0.16), 'driver hip point, left seat'),
                       ('rider_hand_l', (-0.16, 0.37, deck_z(0, 0.55) + 0.30), 'left yoke grip'),
                       ('rider_hand_r', (0.16, 0.37, deck_z(0, 0.55) + 0.30), 'right yoke grip'),
                       ('thrust_l', (-FX, FY - DL, FZ), 'left fan exhaust (thrust / wash effects)'),
                       ('thrust_r', (FX, FY - DL, FZ), 'right fan exhaust (thrust / wash effects)')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
_ob = {o.name: o for o in SC.objects if o.type == 'MESH'}   # seats and headrests stay under the canopy (release review 2026-11-29: they poked through)
print('tucked under the canopy:', D.tuck_under([_ob[k] for k in ('seats', 'seat_headrests') if k in _ob], _ob['canopy_glass'], 0.02))
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'canopy_glass': 0.98, 'livery_stripes': 0.97, 'dash_screen': 1.0, 'fan_guard': 0.95,
                     'prop_fan': 0.8}, samples=32)

SC['birco'] = json.dumps({'vehicle': 'hover', 'blueprint': 'hover_g2', 'base': 'hovercraft',
                          'method': 'analytic hull sections + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
