# Tri-Raider v2 (detail pass, Sky Hopper v2 method): denser hull, panel gaps cast onto the hull (side hatches, bow and stern
# hatches, fuel filler), louvred side intakes, DRL strips on the bow, tail light bar, amber side markers, bow skid plate, tow
# hooks, cockpit grab handles, orange seat harnesses, fire extinguisher, cage mirror and whip antenna. v1 below.
#
# Tri-Raider for Cross Country Chaos (car-game slot 44_tri_raider), built the hot rod / monster truck / ATV way: analytic
# surfaces, real separate parts, baked AO, no textures, no photo pixels, no badges. Original design: a sealed amphibious buggy
# that drives, floats and flies. Boat hull with a raked bow, crisp chines and a flat transom; open cockpit with two bucket seats
# under a tube roll cage and a raked windscreen; two lift fans set in the front and rear decks; a ducted pusher prop on pylons
# over the stern with twin rudder vanes; flat-section mudguards on struts over four lugged tyres; light bar, round headlamps on
# a push bar, tail lamps in the transom. Rotor nodes: rotor_lift_front / rotor_lift_rear (the game spins rotor_* about the up
# axis) and prop_rear (spun about the length axis). Same wheel centres and tyres as the game car (axles 1.6 m either side of
# the middle, track 2.0 m, 1.0 m tyres 0.45 m wide).
#
# Blender axes: +Y nose, +Z up, X right; exported Y-up (nose -Z, the game frame).
# usage: python3 triraider_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan')); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import P, loft, lathe, merge, obj, mat, patch
import lampkit as LK
import vkit as K
import detail as D

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]; Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]
PAINT = (26, 26, 30)             # the game's Tri-Raider satin black (vehicles.js paint.main 0x111114, lifted a touch to read)
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))
if '--game' in sys.argv and not _ca: PAINT = (64, 64, 70)   # game file: charcoal, so the paint reads in the game's light (near-black hid every panel)
n_ = lambda k, lo=4: max(lo, int(round(k * Q)))

# --game: the car-game file. The in-game paint check (car-game Perceptifx PFX-M11..M15) reads small dark parts inside the paint as
# unpainted spots and thin gaps, and wants a dense paint mesh, so the game file paints the small inserts in body colour, leaves out the
# panel-gap lines and thin light bars (a pixel or two at race distance) and builds the painted panels at a finer pitch.
GAME = '--game' in ARGS
PD = 4.0 if GAME else 1.0
GAME_PART = {'tow_hooks': None, 'skid_plate': None, 'grab_handles': None, 'mirror_antenna': None, 'hull_stripe': None, 'mudguards': 'mech_carbon', 'lamp_head_bezel': 'paint_body', 'lamp_tail_bezel': 'paint_body', 'panel_gaps': None, 'lamp_drl': None, 'lamp_tail_bar': None, 'lamp_side_amber': None, 'mirror_glass': None, 'intake_wells': None, 'intake_slats': None, 'lift_guard_front': None, 'lift_guard_rear': None, 'prop_guard': None}

G.reset(); SC = G.SC
mat('paint_body', PAINT, *((0.0, 0.95) if GAME else (0.35, 0.32)))   # game: satin (no clear-coat glint line on every crisp edge)
mat('paint_livery_orange', (255, 112, 18), 0.1, 0.35)         # hazard accents: hull stripe and fan ducts (never repainted)
mat('mech_vent_black', (30, 30, 32), 0.0, 0.7)               # cockpit floor, fan wells, coaming
mat('mech_seat', (44, 44, 48), 0.0, 0.8)
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)                # roll cage, push bar, struts
mat('mech_duct_liner', (58, 60, 64), 0.6, 0.4)
mat('mech_fan_blade', (40, 40, 43), 0.2, 0.45)
mat('mech_guard_wire', (200, 203, 208), 1.0, 0.25)
mat('mech_carbon', (34, 34, 37), *((0.0, 0.85) if GAME else (0.3, 0.3)))                   # rudders, pylons, mudguard struts
mat('glass', (40, 52, 60), 0.3, 0.04)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.55
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('rubber_tyre', (40, 40, 41), 0.0, 0.92)
mat('rim_gunmetal', (92, 94, 98), 0.85, 0.32)
mat('polished_alu', (215, 218, 222), 1.0, 0.18)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('light_drl', (235, 242, 255), 0.0, 0.2, emit=(220, 235, 255), estr=2.0)
mat('lamp_amber_marker', (250, 140, 20), 0.0, 0.2, emit=(240, 120, 10), estr=1.0)
mat('mech_seam', (8, 8, 9), 0.0, 0.9)
mat('mech_mirror_glass', (120, 130, 140), 1.0, 0.05)
mat('mech_extinguisher_red', (190, 20, 20), 0.2, 0.35)
LK.materials(master=False)

PARTS = {}
def put(name, VF, m, parent='body', sharp=None):
    if GAME and name in GAME_PART:
        m = GAME_PART[name]
        if m is None: return
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)

# ------------------------------------------------------------------ spec
TX, TY, TZ, TR, TW, RIM = 1.0, 1.6, 0.5, 0.5, 0.45, 0.27
YN, YS = 2.50, -2.50
HW = P([(-2.5, 0.66), (-2.3, 0.72), (-1.6, 0.76), (0.0, 0.76), (1.4, 0.74), (2.0, 0.62), (2.35, 0.46), (2.5, 0.34)])
KZ = P([(-2.5, 0.36), (-2.2, 0.26), (-1.5, 0.22), (1.2, 0.22), (1.8, 0.28), (2.2, 0.44), (2.5, 0.66)])
DZ = P([(-2.5, 0.94), (-1.5, 0.96), (0.0, 0.94), (1.5, 0.92), (2.2, 0.86), (2.5, 0.80)])


def deck_z(x, y):
    hw = float(HW(y)); dz = float(DZ(y))
    return float(np.interp(abs(x), [0, hw * 0.5, hw - 0.03], [dz + 0.015, dz + 0.012, dz]))


def hull_ring(y):
    hw = float(HW(y)); kz = float(KZ(y)); dz = float(DZ(y)); cz = kz + 0.10
    right = [(0.0, kz), (hw * 0.40, kz + 0.035), (hw * 0.82, cz), (hw * 0.86, cz + 0.012), (hw, cz + 0.06), (hw, dz - 0.07),
             (hw - 0.012, dz - 0.01), (hw - 0.03, dz), (hw * 0.5, dz + 0.012)]
    if GAME:   # same deck crown sampled finer (z = dz + 0.015 (1 - u^2) runs through the point above)
        right = right[:-1] + [(hw * u, dz + 0.015 * (1 - u * u)) for u in (0.85, 0.72, 0.60, 0.48, 0.37, 0.27, 0.18, 0.09)]
    zz = np.maximum.accumulate([p[1] for p in right[:7]])
    right = [(p[0], float(z)) for p, z in zip(right[:7], zz)] + right[7:]
    loop = right + [(0.0, dz + 0.015)] + [(-x, z) for x, z in right[::-1][:-1]]
    return np.array([(x, y, z) for x, z in loop])


def hull():
    ys = list(np.linspace(YS, YN, n_(100 * PD, 36))) + [YS + 0.01, YS + 0.03, YN - 0.01, YN - 0.03]
    return K.section_loft([hull_ring(y) for y in np.unique(np.round(ys, 4))])


def stripe():
    """orange hull stripe just under the deck edge, both sides"""
    out = []
    ys = np.linspace(-2.35, 2.15, n_(40, 20))
    for sx in (-1, 1):
        Gd = []
        for y in ys:
            hw = float(HW(y)); dz = float(DZ(y))
            Gd.append([(sx * (hw + 0.005), y, dz - 0.15), (sx * (hw + 0.005), y, dz - 0.115), (sx * (hw + 0.005), y, dz - 0.08)])
        Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[..., 0] = sx
        out.append(patch(Gd, 0.003, nr))
    return merge(*out)


# ------------------------------------------------------------------ cockpit
CK0, CK1 = -0.85, 0.98


def cockpit():
    ys = np.linspace(CK0, CK1, n_(10, 6)); us = np.linspace(-1, 1, 7); Gd = []
    for y in ys:
        w = float(HW(y)) - 0.12
        Gd.append([(u * w, y, deck_z(u * w, y) + 0.006) for u in us])
    Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[..., 2] = 1
    floor = patch(Gd, 0.004, nr)
    pts = [(-0.62, CK0, 0), (0.62, CK0, 0), (0.62, CK1, 0), (-0.62, CK1, 0)]
    pts = [(x, y, deck_z(x, y) + 0.03) for x, y, _ in pts]
    coaming = K.loop_tube(pts, 0.03, 6, step=0.15)
    dash = K.lbox((0, 0.86, deck_z(0, 0.86) + 0.12), (1.10, 0.16, 0.18), 0.02)
    return merge(floor, dash), coaming


def seats():
    out = []
    for sx in (-1, 1):
        x = sx * 0.32; zs = deck_z(x, -0.25) + 0.01
        out.append(K.lbox((x, -0.20, zs + 0.07), (0.44, 0.46, 0.12), 0.03))
        out.append(K.lbox((x, -0.48, zs + 0.34), (0.44, 0.10, 0.52), 0.03))
        out.append(K.lbox((x, -0.50, zs + 0.66), (0.26, 0.10, 0.14), 0.03))          # headrest
    # steering wheel ahead of the left seat
    a = np.linspace(0, 2 * math.pi, n_(16, 10), endpoint=False); c = np.array([-0.32, 0.62, deck_z(0, 0.62) + 0.42])
    tilt = math.radians(30); u = np.array([1.0, 0, 0]); v = np.array([0, -math.sin(tilt), math.cos(tilt)])
    ring = [c + 0.17 * (math.cos(t) * u + math.sin(t) * v) for t in a]
    out.append(K.loop_tube(ring, 0.016, 6))
    out.append(K.tube([tuple(c), (c[0], 0.80, c[2] - 0.12)], 0.02, 6))
    return merge(*out)


def windscreen():
    zb = deck_z(0, 1.0) + 0.03
    C = np.array([[-0.60, 1.00, zb], [0.60, 1.00, zb], [0.56, 0.84, zb + 0.40], [-0.56, 0.84, zb + 0.40]])
    Gd = np.array([[C[0] + (C[3] - C[0]) * t + ((C[1] + (C[2] - C[1]) * t) - (C[0] + (C[3] - C[0]) * t)) * s
                    for s in np.linspace(0, 1, 5)] for t in np.linspace(0, 1, 3)])
    n = np.cross(C[1] - C[0], C[3] - C[0]); n /= np.linalg.norm(n); nr = np.zeros_like(Gd); nr[...] = n
    glass = patch(Gd, 0.008, nr)
    frame = K.loop_tube([tuple(p) for p in C], 0.018, 6, step=0.15)
    return glass, frame


def roll_cage():
    T = []; zt = 1.62
    for y0, y1 in ((0.80, 0.74), (-0.72, -0.66)):
        T.append(K.tube(K.polyline([(-0.66, y0, deck_z(0.66, y0) - 0.005), (-0.60, y1, zt - 0.10), (-0.50, y1, zt), (0.50, y1, zt),
                                    (0.60, y1, zt - 0.10), (0.66, y0, deck_z(0.66, y0) - 0.005)], 0.15), 0.032, n_(10, 6), step=0.15))
    for sx in (-1, 1):
        T.append(K.tube([(sx * 0.53, 0.74, zt), (sx * 0.53, -0.66, zt)], 0.03, n_(10, 6), step=0.15))
        T.append(K.tube([(sx * 0.55, -0.66, zt - 0.02), (sx * 0.66, -1.02, deck_z(0.66, -1.02) - 0.005)], 0.026, n_(8, 6), step=0.15))
    T.append(K.tube([(-0.50, -0.68, zt - 0.02), (0.50, -0.68, zt - 0.40)], 0.024, n_(8, 6), step=0.15))        # diagonal
    return merge(*T)


KIT = {'lamp_drive_housing': 'lamp_bucket_black', 'lamp_drive_rim': 'chrome_bright', 'lamp_drive_reflector': 'lamp_reflector',
       'lamp_drive_bulb': 'lamp_bulb', 'lamp_drive': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
       'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail'}


def light_bar():
    out = {}; y = 0.76; z = 1.70
    bar = K.tube([(-0.52, y, 1.64), (-0.52, y, z), (0.52, y, z), (0.52, y, 1.64)], 0.018, 6, step=0.12)
    for x in (-0.36, -0.12, 0.12, 0.36):
        Pl = LK.round_lamp(0.06, depth=0.07, rim=0.01, q=Q)
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y + 0.06, z), (0, 1, 0)))
    return bar, out


def push_bar():
    """front push bar on the bow carrying the two headlamps"""
    yb = YN + 0.10; z = 0.96; out = []
    out.append(K.tube([(-0.55, yb - 0.25, z - 0.06), (-0.50, yb, z), (0.50, yb, z), (0.55, yb - 0.25, z - 0.06)], 0.032, n_(10, 6), step=0.15))
    out.append(K.tube([(-0.38, yb, z - 0.28), (0.38, yb, z - 0.28)], 0.026, n_(10, 6), step=0.15))
    for x in (-0.38, 0.38):
        out.append(K.tube([(x, yb, z), (x, yb, z - 0.28), (x * 0.8, YN - 0.12, deck_z(x * 0.8, YN - 0.12) - 0.02)], 0.024, 6, step=0.15))
    lamps = {}
    for x in (-0.24, 0.24):
        Pl = LK.round_lamp(0.075, depth=0.07, rim=0.012, q=Q)
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(lamps, k, LK.place(VF, (x, yb + 0.04, z - 0.14), (0, 1, 0)))
    return merge(*out), lamps


def tail_lamps():
    out = {}
    for sx in (-1, 1):
        Pt = LK.tail_lamp(0.10, 0.16, r=0.012, cells=2, bezel=0.008, stand=0.012, q=Q)
        for k, vfs in Pt.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (sx * 0.44, YS - 0.004, 0.78), (0, -1, 0)))
    return out


# ------------------------------------------------------------------ mudguards
def mudguards():
    guards, struts = [], []
    Rf = TR + 0.10
    for yc in (TY, -TY):
        for sx in (-1, 1):
            xi, xo = TX - TW / 2 - 0.04, TX + TW / 2 + 0.04
            rings = []
            for a in np.linspace(math.radians(15), math.radians(165), n_(16, 10)):
                ca, sa = math.cos(a), math.sin(a); r0, r1 = Rf, Rf + 0.03
                pts = [(xi, r0), (xo, r0), (xo, r1), (xi, r1)]
                rings.append([(sx * x, yc + r * ca, TZ + r * sa) for x, r in pts])
            guards.append(K.section_loft(rings))
            for a in (math.radians(60), math.radians(120)):
                p = (sx * (TX - 0.05), yc + Rf * math.cos(a), TZ + Rf * math.sin(a))
                yy = yc + (Rf - 0.12) * math.cos(a)
                struts.append(K.plank((sx * (float(HW(yy)) - 0.02), yy, float(DZ(yy)) - 0.12), p, 0.06, 0.03, up=(0, 1, 0)))
    return merge(*guards), merge(*struts)


# ------------------------------------------------------------------ fans
LIFT = {'front': 1.62, 'rear': -1.45}
LRI, LRO, LDL = 0.42, 0.48, 0.09
PRI, PRO, PDL = 0.42, 0.48, 0.14
PC = np.array([0.0, -2.32, 1.56])
RX = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)          # local (x, y, z) -> (x, z, -y): duct axis along +Y (guard forward)


def pylons():
    out = []
    for sx in (-1, 1):
        out.append(K.plank((sx * 0.42, -2.02, deck_z(0.42, -2.02) - 0.01), (sx * 0.36, PC[1], PC[2] - 0.27), 0.10, 0.05, up=(0, 1, 0)))   # ends at r 0.45, inside the duct wall (r 0.50 stopped short of it: review 2026-11-29)
        out.append(K.plank((sx * 0.20, -2.30, deck_z(0.2, -2.30) - 0.01), (sx * 0.16, PC[1], PC[2] - PRO + 0.01), 0.08, 0.04, up=(0, 1, 0)))
    rud = []
    for x in (-0.16, 0.16):
        rud.append(K.lbox((x, PC[1] - PDL - 0.11, PC[2]), (0.022, 0.13, 0.66), 0.006))
    rud.append(K.lbox((0, PC[1] - PDL - 0.11, PC[2] - 0.34), (0.36, 0.06, 0.02), 0.005))
    return merge(*out), merge(*rud)



# ------------------------------------------------------------------ v2 detail: cast onto the finished hull
HULL = hull()
S = D.Surface(*HULL, q=Q)


def panel_gaps():
    out = [S.seam_top(D.rrect2(-0.30, 0.30, 2.14, 2.40, 0.04, n_(5, 3)), 0.005),                         # bow hatch
           S.seam_top(D.rrect2(-0.34, 0.34, -2.40, -2.02, 0.04, n_(5, 3)), 0.005)]                       # stern hatch
    for sx in (-1, 1):
        for y0, y1 in ((-0.85, -0.05), (0.05, 0.85)):                                                  # side hatches under the stripe
            out.append(S.seam_side(sx, D.soft_poly([(y0, 0.46), (y1, 0.46), (y1, 0.74), (y0, 0.74)], 0.03, 1), 0.005))
    fuel = [(0.52 + 0.04 * math.cos(t), -0.98 + 0.04 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    out.append(S.seam_top(fuel, 0.0035))
    return D.keep(out)


def side_intakes():
    W, Sl = [], []
    for sx in (-1, 1):
        w, sl = S.louvre_side(sx, -1.00, -0.90, 0.47, 0.73, 4)
        W.append(w); Sl.append(sl)
    return D.keep(W), D.keep(Sl)


def light_strips():
    drl = [S.strip([S.front(sx * x, 0.78, 0.004) for x in np.linspace(0.06, 0.26, 6)], 0.009) for sx in (-1, 1)]
    tail = S.strip([S.rear(x, 0.90, 0.004) for x in np.linspace(-0.30, 0.30, 10)], 0.010)
    mk = []
    for sx in (-1, 1):
        for y in (2.05, -2.20):
            p = S.side(sx, y, 0.80, 0.0)
            if p is not None: mk.append(K.lbox(p + [sx * 0.008, 0, 0], (0.016, 0.09, 0.035), 0.005))
    return D.keep(drl), tail, merge(*mk)


def skid_and_hooks():
    skid = S._plate(lambda u, v, l: S.cast((u, v, 2.0), (0, 0, 1), l), np.linspace(-0.26, 0.26, 4), np.linspace(1.70, 2.38, 6), (0, 0, -1), 0.004, 0.004)
    hooks = []
    for y, d in ((YN, 1), (YS, -1)):
        p = np.array([0.0, y + d * 0.02, 0.74 if d > 0 else 0.50])
        hooks.append(K.tube([p, p + [0, d * 0.08, 0], p + [0, d * 0.10, -0.05], p + [0, d * 0.07, -0.08]], 0.016, 6, step=0.03))
    return skid, merge(*hooks)


def cockpit_extras():
    grab, harn, ext = [], [], []
    for sx in (-1, 1):
        a = (sx * 0.62, 0.55, deck_z(0.62, 0.55) + 0.02); b = (sx * 0.62, 0.20, deck_z(0.62, 0.20) + 0.02)
        grab.append(K.tube([a, (a[0], a[1] - 0.04, a[2] + 0.07), (b[0], b[1] + 0.04, b[2] + 0.07), b], 0.013, 6, step=0.04))
        x = sx * 0.32; zs = deck_z(x, -0.25) + 0.01
        for dx in (-0.09, 0.09):                                            # shoulder straps down the seat back
            harn.append(K.plank((x + dx, -0.44, zs + 0.58), (x + dx * 0.6, -0.30, zs + 0.15), 0.045, 0.008, up=(0, 1, 0.3)))
        harn.append(K.lbox((x, -0.18, zs + 0.14), (0.32, 0.04, 0.008), 0.002))                      # lap belt
    zc = deck_z(0, -0.40) + 0.01
    V, F = lathe([(0.0, 0.0), (0.055, 0.0), (0.055, 0.30), (0.04, 0.34), (0.0, 0.345)], n_(14, 10), 'z'); ext.append((V + [0, -0.40, zc], F))
    return merge(*grab), merge(*harn), merge(*ext)


def mirror_antenna():
    body, glass = [], []
    a = (-0.53, 0.74, 1.50); b = (-0.72, 0.78, 1.52)
    body.append(K.tube([a, b], 0.012, 6, step=0.05))
    c = np.array([-0.78, 0.78, 1.55])
    body.append(K.lbox(c, (0.14, 0.05, 0.09), 0.018)); glass.append(K.lbox(c + [0, -0.027, 0], (0.12, 0.004, 0.072), 0.001))
    body.append(K.tube([(0.53, -0.66, 1.62), (0.55, -0.70, 2.40)], 0.006, 5, step=0.15))
    return merge(*body), merge(*glass)


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('triraider', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
if GAME:   # game file: the hull underside (faces looking down) in black carbon; deep shadow on dark paint read as dark spots
    _V, _F = np.asarray(HULL[0], float), [list(f) for f in HULL[1]]
    _nz = [np.cross(_V[f[1]] - _V[f[0]], _V[f[2]] - _V[f[0]]) for f in _F]
    _dn = [n[2] / (np.linalg.norm(n) + 1e-12) < -0.05 or (n[2] / (np.linalg.norm(n) + 1e-12) < 0.35 and _V[f, 1].mean() > 1.95) for n, f in zip(_nz, _F)]   # and the lower nose (a clean bash-plate area, not a ragged edge)
    # and the rear engine deck (upward faces behind the rear lift fan) in carbon: it is seen through the spinning rear prop
    _dn = [d or (n[2] / (np.linalg.norm(n) + 1e-12) > 0.5 and _V[f, 1].mean() < -1.75) for d, n, f in zip(_dn, _nz, _F)]
    put('hull', (_V, [f for f, d in zip(_F, _dn) if not d]), 'paint_body', sharp=28)
    put('hull_lower', (_V, [f for f, d in zip(_F, _dn) if d]), 'mech_carbon', sharp=28)
else:
    put('hull', HULL, 'paint_body', sharp=28)
put('hull_stripe', stripe(), 'paint_livery_orange', sharp=40)
fl_, cm_ = cockpit(); put('cockpit_floor', fl_, 'mech_vent_black', sharp=40); put('cockpit_coaming', cm_, 'mech_vent_black')
put('seats', seats(), 'mech_seat', sharp=40)
gl_, fr_ = windscreen(); put('windscreen', gl_, 'glass', sharp=40); put('screen_frame', fr_, 'mech_gunmetal')
put('roll_cage', roll_cage(), 'mech_gunmetal', 'chassis')
lb_, lbl_ = light_bar(); put('light_bar', lb_, 'mech_gunmetal', 'chassis')
for k, vfs in lbl_.items():
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_roof'), VF, KIT[k])
pb_, pbl_ = push_bar(); put('push_bar', pb_, 'mech_gunmetal', 'chassis')
for k, vfs in pbl_.items():
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_head'), VF, KIT[k])
for k, vfs in tail_lamps().items():
    for VF in vfs: put(k, VF, KIT[k])
mg_, ms_ = mudguards(); put('mudguards', mg_, 'paint_body', sharp=30); put('mudguard_struts', ms_, 'mech_carbon', 'chassis', sharp=40)
put('panel_gaps', panel_gaps(), 'mech_seam')
iw_, is_ = side_intakes(); put('intake_wells', iw_, 'mech_vent_black', sharp=40); put('intake_slats', is_, 'mech_gunmetal', sharp=40)
dr_, tb_, mk_ = light_strips(); put('lamp_drl', dr_, 'light_drl'); put('lamp_tail_bar', tb_, 'light_tail'); put('lamp_side_amber', mk_, 'lamp_amber_marker', sharp=40)
sk_, hk_ = skid_and_hooks(); put('skid_plate', sk_, 'mech_gunmetal', 'chassis', sharp=40); put('tow_hooks', hk_, 'mech_gunmetal', 'chassis')
gr_, hn_, ex_ = cockpit_extras(); put('grab_handles', gr_, 'mech_gunmetal', 'chassis'); put('seat_harness', hn_, 'paint_livery_orange', sharp=40)
put('fire_extinguisher', ex_, 'mech_extinguisher_red', 'chassis', sharp=40)
mb_, mg_ = mirror_antenna(); put('mirror_antenna', mb_, 'mech_gunmetal', 'chassis', sharp=40); put('mirror_glass', mg_, 'mech_mirror_glass', sharp=40)
py_, rd_ = pylons(); put('prop_pylons', py_, 'mech_carbon', 'chassis', sharp=40); put('rudders', rd_, 'mech_carbon', sharp=40)

lf = K.ducted_fan(LRI, LRO, LDL, Q, blades=7, guard=True)
for k, y in LIFT.items():
    c = np.array([0.0, y, deck_z(0, y) + LDL - 0.005])
    put('lift_duct_' + k, (lf['duct'][0] + c, lf['duct'][1]), 'paint_livery_orange', sharp=35)
    put('lift_liner_' + k, (lf['liner'][0] + c, lf['liner'][1]), 'mech_duct_liner', sharp=35)
    put('lift_motor_' + k, (lf['struts'][0] + c, lf['struts'][1]), 'mech_gunmetal', 'chassis', sharp=40)
    put('lift_guard_' + k, (lf['guard'][0] + c, lf['guard'][1]), 'mech_guard_wire', 'chassis')
    well = lathe([(0.0, 0.0), (LRI - 0.005, 0.0)], n_(40, 24), 'z'); put('fan_wells', (well[0] + [0, y, deck_z(0, y) + 0.004], well[1]), 'mech_vent_black')
pf = K.ducted_fan(PRI, PRO, PDL, Q, blades=5, guard=True)
put('prop_duct', (pf['duct'][0] @ RX.T + PC, pf['duct'][1]), 'paint_livery_orange', 'body', sharp=35)
put('prop_liner', (pf['liner'][0] @ RX.T + PC, pf['liner'][1]), 'mech_duct_liner', 'body', sharp=35)
put('prop_stator', (pf['struts'][0] @ RX.T + PC, pf['struts'][1]), 'mech_gunmetal', 'chassis', sharp=40)
put('prop_guard', (pf['guard'][0] @ RX.T + PC, pf['guard'][1]), 'mech_guard_wire', 'chassis')

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    if GAME and name == 'hull': D.densify(o, 0.13)   # game: fine even paint mesh (the carbon mudguards took half the paint triangles)

for k, y in LIFT.items():
    V, F = lf['blades']
    o = obj('rotor_lift_' + k, V, F, ['mech_fan_blade'], parent=root, sharp=40); o.location = (0.0, y, deck_z(0, y) + LDL - 0.005)
V, F = pf['blades']
o = obj('prop_rear', V @ RX.T, F, ['mech_fan_blade'], parent=root, sharp=40); o.location = tuple(PC)
for nm, yy, side in (('wheel_front_l', TY, -1), ('wheel_front_r', TY, 1), ('wheel_rear_l', -TY, -1), ('wheel_rear_r', -TY, 1)):
    V, F, mi = K.wheel(TR, TW, RIM, side, Q, tread='lug', lugs=n_(18, 12), spokes=6, lug_h=0.05, dish=0.2)
    o = obj(nm, V, F, ['rubber_tyre', 'rim_gunmetal', 'polished_alu', 'chrome'], mi=mi, parent=root, sharp=40)
    o.location = (side * TX, yy, TZ)

for nm, loc, about in (('mount_gun_front', (0.0, 0.74, 1.66), 'front roll-cage hoop: gun accessory'),
                       ('mount_missiles_rear', (0.0, -0.68, 1.66), 'rear roll-cage hoop: missile accessory'),
                       ('rider_seat', (-0.32, -0.20, deck_z(0.32, -0.2) + 0.14), 'driver hip point, left seat')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'windscreen': 0.98, 'lift_guard': 0.95, 'prop_guard': 0.95, 'rotor_lift': 0.8, 'prop_rear': 0.8, **({'hull': 1.0} if GAME else {})}, samples=32)
SC['birco'] = json.dumps({'vehicle': 'triraider', 'blueprint': 'triraider_g2', 'base': 'amphibious flying buggy',
                          'method': 'analytic hull sections + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
if GAME: G.MATS['mech_carbon'].name = 'mech_carbon_satin'   # car-game shades 'satin' names like tyre rubber (class 5): the near-black carbon read as glossy navy sky reflection (release review 2026-11-29)
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
