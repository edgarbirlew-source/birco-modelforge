# Sky Hopper v2 (detail pass, Edgar 2026-11-27 "needs more detail"): denser curves, panel gaps cast onto the body (doors,
# hood, engine lid, fuel flap), hood / fender / engine-lid louvres, quarter intakes, slatted front intakes, bigger headlamps
# with DRL strips, tail clusters, markers, a full cockpit (bolstered seats, dash with screens, yoke, console, hoop), canopy
# frame, detailed fans (9 blades, stator vanes, bottom guards, bright collars), brake discs and calipers.
#
# Sky Hopper for Cross Country Chaos (car-game slot 43_sky_hopper), built the hot rod / monster truck / ATV way: analytic
# surfaces, real separate parts, baked AO, no textures, no photo pixels, no badges. Original design: a low sports coupe that
# lifts off on four ducted fans carried on swept outriggers over the wheels. Crisp shoulder crease and rocker line, squared
# arches, flat hood with a sharp edge, fastback glass canopy with a painted roof spine, black intake mesh, slim lamp-kit
# headlamps, full-width tail light bar, diffuser. Fan rotors are their own nodes (rotor_fan_fl/fr/rl/rr: the game spins
# rotor_* about the up axis). Same footprint and wheel centres as the game car: 4.6 m long, 2.5 m wide over the fans.
#
# Blender axes: +Y nose, +Z up, X right; exported Y-up (nose -Z, the game frame).
# usage: python3 skyhopper_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan')); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
import mfgeom as G
from mfgeom import P, loft, lathe, merge, obj, mat, patch
import lampkit as LK
import vkit as K

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]; Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]
PAINT = (58, 134, 255)           # the game's Sky Hopper accent blue (vehicles.js paint.second 0x3a86ff)
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))
n_ = lambda k, lo=4: max(lo, int(round(k * Q)))

G.reset(); SC = G.SC
mat('paint_body', PAINT, 0.45, 0.2)
mat('mech_carbon', (30, 30, 33), 0.3, 0.3)                  # splitter, diffuser, sills, outrigger fairings
mat('mech_duct_liner', (58, 60, 64), 0.6, 0.4)
mat('mech_fan_blade', (40, 40, 43), 0.2, 0.45)
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)
mat('mech_guard_wire', (200, 203, 208), 1.0, 0.25)
mat('mech_vent_black', (32, 32, 34), 0.0, 0.7)
mat('glass', (30, 38, 46), 0.4, 0.10)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.88
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('rim_black', (40, 40, 44), 0.6, 0.3)
mat('polished_alu', (215, 218, 222), 1.0, 0.18)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('caliper_yellow', (240, 190, 20), 0.2, 0.3)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('light_drl', (235, 242, 255), 0.0, 0.2, emit=(220, 235, 255), estr=2.0)
mat('lamp_amber_marker', (250, 140, 20), 0.0, 0.2, emit=(240, 120, 10), estr=1.0)
mat('lamp_screen', (40, 120, 200), 0.0, 0.2, emit=(40, 140, 230), estr=1.2)
mat('mech_seam', (10, 10, 12), 0.0, 0.85)                   # panel gaps
mat('mech_interior', (38, 38, 42), 0.1, 0.7)
mat('mech_seat_insert', (62, 62, 68), 0.0, 0.9)
mat('mech_mirror_glass', (120, 130, 140), 1.0, 0.05)
mat('lamp_fan_glow', (90, 200, 255), 0.0, 0.3, emit=(60, 170, 255), estr=1.6)
LK.materials(master=False)

PARTS = {}
def put(name, VF, m, parent='body', sharp=None):
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)

# ------------------------------------------------------------------ spec
YN, YS = 2.30, -2.30
WX, WY, WZ, TR, TW, RIM = 0.85, 1.45, 0.36, 0.36, 0.30, 0.245
RA = 0.44
HW = P([(-2.30, 0.78), (-2.1, 0.90), (-1.6, 0.955), (0.0, 0.93), (1.4, 0.955), (1.95, 0.88), (2.2, 0.72), (2.30, 0.58)])
SHO = P([(-2.3, 0.70), (-1.4, 0.72), (0.0, 0.66), (1.4, 0.70), (2.3, 0.60)])          # shoulder crease
DECK = P([(-2.3, 0.80), (-1.6, 0.86), (-0.9, 0.83), (0.8, 0.80), (1.6, 0.78), (2.15, 0.70), (2.3, 0.62)])
ZB = 0.17
CROWN = 0.025


def arch_z(y):
    z = -1.0
    for yc in (WY, -WY):
        d = abs(y - yc) / RA
        if d < 1: z = max(z, WZ + RA * (1 - d ** 3.0) ** (1 / 3.0))
    return z


def deck_z(x, y):
    hw = float(HW(y)); xe = hw - 0.07; ze = float(DECK(y)); ax = abs(x)
    return float(np.interp(ax, [0, xe * 0.6, xe - 0.02, xe], [ze + CROWN, ze + CROWN * 0.7, ze + 0.003, ze - 0.008]))


def body_ring(y):
    hw = float(HW(y)); zs = float(SHO(y)); ze = float(DECK(y)); xe = hw - 0.07; za = arch_z(y)
    zb = ZB + 0.10 * max(0.0, (y - 1.9) / 0.4) + 0.12 * max(0.0, (-2.0 - y) / 0.3)
    lo = lambda z: max(z, za)
    right = [(0.0, zb), (hw - 0.12, zb), (hw - 0.05, lo(zb + 0.03)), (hw - 0.05, lo(zb + 0.10)), (hw - 0.04, lo(zb + 0.115)),    # sill step (crisp rocker line)
             (hw - 0.006, lo(zs - 0.12)), (hw, lo(zs - 0.01)), (hw, max(zs, za + 0.005)), (hw - 0.01, max(zs + 0.012, za + 0.01)),    # flared side to the shoulder crease
             (xe + 0.004, ze - 0.012), (xe, ze), (xe * 0.6, ze + CROWN * 0.7), (xe * 0.28, ze + CROWN * 0.95)]
    zz = np.maximum.accumulate([p[1] for p in right[:9]])
    right = [(p[0], float(z)) for p, z in zip(right[:9], zz)] + right[9:]
    loop = right + [(0.0, ze + CROWN)] + [(-x, z) for x, z in right[::-1][:-1]]
    return np.array([(x, y, z) for x, z in loop])


def body():
    ys = list(np.linspace(YS, YN, n_(120, 32)))
    for yc in (WY, -WY): ys += list(yc + np.linspace(-RA - 0.01, RA + 0.01, n_(46, 16))) + [yc - RA - 0.004, yc + RA + 0.004]
    ys += [YS + 0.01, YS + 0.03, YN - 0.01, YN - 0.03]
    rings = [body_ring(y) for y in np.unique(np.round(ys, 4))]
    return K.section_loft(rings)


def liners():
    out = []
    for yc in (WY, -WY):
        a = np.linspace(0, math.pi, n_(20, 12)); rings = []
        for x in np.linspace(-0.92, 0.92, 9):
            rings.append([(x, yc + RA * 0.995 * math.copysign(abs(math.cos(t)) ** (2 / 3.0), math.cos(t)), WZ + RA * 0.995 * abs(math.sin(t)) ** (2 / 3.0) - 0.004) for t in a])
        V, F = loft(rings, closed_c=False); out += [(V, F), (V, [tuple(reversed(f)) for f in F])]
    return merge(*out)


# ------------------------------------------------------------------ canopy (fastback glass) with a painted roof spine
CY0, CY1 = -1.55, 0.62
CHt = P([(CY0, 0.03), (-1.2, 0.20), (-0.6, 0.40), (-0.15, 0.48), (0.15, 0.47), (0.40, 0.34), (CY1, 0.03)])
CWt = P([(CY0, 0.50), (-1.0, 0.70), (-0.2, 0.74), (0.3, 0.72), (CY1, 0.62)])


def canopy_section(y, grow=0.0):
    wb = float(CWt(y)) + grow; h = float(CHt(y)) + grow; wt = wb * 0.70; r = min(0.05, h * 0.3, wt * 0.3)
    zb0 = deck_z(wb, y) + 0.003; zc = zb0 + h - r; pts = []
    NA = n_(7, 4)
    for t in np.linspace(0, 1, NA, endpoint=False): pts.append((wb + (wt - wb) * t, zb0 + (h - r) * t))
    for a in np.linspace(0, math.pi / 2, NA, endpoint=False): pts.append((wt - r + r * math.cos(a), zc + r * math.sin(a)))
    for x in np.linspace(wt - r, -(wt - r), n_(12, 6), endpoint=False): pts.append((x, zc + r))
    for a in np.linspace(math.pi / 2, math.pi, NA, endpoint=False): pts.append((-(wt - r) + r * math.cos(a), zc + r * math.sin(a)))
    for t in np.linspace(1, 0, NA, endpoint=False): pts.append((-(wb + (wt - wb) * t), zb0 + (h - r) * t))
    for x in np.linspace(-wb, wb, n_(9, 5), endpoint=False): pts.append((x, deck_z(x, y) + 0.003))
    return np.array([(x, y, z) for x, z in pts])


def canopy():
    return loft([canopy_section(y) for y in np.linspace(CY0, CY1, n_(44, 12))], cap0=True, cap1=True)


def roof_spine():
    """painted roof panel laid on the canopy top, from the windscreen header to the tail"""
    ys = np.linspace(-1.05, 0.30, n_(14, 8)); us = np.linspace(-1, 1, 5)
    Gd = []
    for y in ys:
        w = float(CWt(y)) * 0.70 - 0.08; z = deck_z(0, y) + float(CHt(y)) + 0.006
        Gd.append([(u * w, y, z - 0.012 * u * u) for u in us])
    Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[..., 2] = 1
    return patch(Gd, 0.006, nr)


def cabin():
    """dark cabin floor under the glass (seats, dash and console are in interior())"""
    ys = np.linspace(CY0 + 0.05, CY1 - 0.05, n_(12, 8)); us = np.linspace(-1, 1, 7); Gd = []
    for y in ys:
        w = float(CWt(y)) - 0.03
        Gd.append([(u * w, y, deck_z(u * w, y) + 0.008) for u in us])
    Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[..., 2] = 1
    parts = [patch(Gd, 0.004, nr)]
    return merge(*parts)


# ------------------------------------------------------------------ fans on outriggers
FANS = {'fl': (1.04, 1.62), 'fr': (1.04, 1.62), 'rl': (1.04, -1.62), 'rr': (1.04, -1.62)}
FZ, RI, RO, DL = 1.06, 0.255, 0.30, 0.09


def outriggers():
    """twin swept carbon pylons from the fender top up to each duct floor + a foot plate on the fender"""
    arms = []
    for k, (x, y) in FANS.items():
        sx = -1 if k.endswith('l') else 1
        for dy in (-0.13, 0.13):
            yy = y + dy; xe = float(HW(yy)) - 0.16; zf = deck_z(xe, yy) - 0.01
            a = (sx * xe, yy, zf); b = (sx * (x - 0.10), yy, FZ - DL + 0.012)
            arms.append(K.plank(a, b, 0.07, 0.05, up=(0, 1, 0)))
        xe = float(HW(y)) - 0.16
        arms.append(K.lbox((sx * xe, y, deck_z(xe, y) + 0.004), (0.12, 0.40, 0.016), 0.004))
    return merge(*arms)


# ------------------------------------------------------------------ front, rear, lamps
def intakes():
    m = []
    zf = 0.30
    for x0 in (-0.60, 0.0, 0.60):
        w = 0.42 if x0 == 0 else 0.30
        m.append(K.lbox((x0, YN - 0.03, zf + 0.06), (w, 0.04, 0.12), 0.01))
    splitter = K.lbox((0, YN + 0.02, ZB + 0.06), (1.20, 0.18, 0.025), 0.006)
    diffuser = [K.lbox((0, YS - 0.02, ZB + 0.08), (1.30, 0.16, 0.03), 0.006)]
    for x in np.linspace(-0.5, 0.5, 5): diffuser.append(K.lbox((x, YS + 0.02, ZB + 0.04), (0.012, 0.26, 0.12), 0.003))
    sills = [K.lbox((sx * 0.90, 0, ZB + 0.05), (0.07, 1.90, 0.07), 0.01) for sx in (-1, 1)]
    return merge(*m), merge(splitter, *diffuser, *sills)


KIT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
       'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens'}


def headlamps():
    out = {}
    for sx in (-1, 1):
        y = YN + 0.004; x = sx * 0.34; z = 0.53
        n = np.array([sx * 0.12, 0.99, 0.05]); n /= np.linalg.norm(n)
        Pl = LK.rect_headlamp(0.28, 0.065, r=0.012, cells=2 if Q >= 0.8 else 1, bezel=0.008, stand=0.012, q=min(Q, 0.7))
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y, z), n))
    return out


def tail_bar():
    ys = YS + 0.015; z = float(DECK(YS)) - 0.07; hw = float(HW(YS)) - 0.06
    return K.tube([(-hw, ys, z), (hw, ys, z)], 0.022, n_(8, 6), step=0.12)


def mirrors():
    out = []
    for sx in (-1, 1):
        y = 0.45; x = sx * (float(CWt(y)) + 0.02); z = deck_z(x, y) + 0.12
        out.append(K.cbox((x + sx * 0.12, y, z), (0.16, 0.08, 0.08), 0.02))
        out.append(K.tube([(x, y, z - 0.10), (x + sx * 0.06, y, z - 0.01)], 0.012, 6))
    return merge(*out)


# ------------------------------------------------------------------ v2 detail: everything below is cast onto the body surface
BODY = body()
_BVH = BVHTree.FromPolygons([tuple(map(float, v)) for v in BODY[0]], [tuple(int(i) for i in f) for f in BODY[1]])


def onbody(p, d, lift=0.002):
    """surface point hit by a ray along d through p (from outside), pulled back toward the ray origin by lift"""
    d = np.asarray(d, float); o = np.asarray(p, float) - d * 3.0
    loc, nrm, _, _ = _BVH.ray_cast(Vector(o), Vector(d))
    if loc is None or (np.array(loc) - np.asarray(p, float)) @ d > 0: return None      # missed the near skin
    return np.array(loc) - d * lift


def side_pt(sx, y, z, lift=0.002): return onbody((0.0, y, z), (-sx, 0, 0), lift)
def top_pt(x, y, lift=0.002): return onbody((x, y, 0.0), (0, 0, -1), lift)
def front_pt(x, z, lift=0.002): return onbody((x, 0.0, z), (0, -1, 0), lift)
def rear_pt(x, z, lift=0.002): return onbody((x, 0.0, z), (0, 1, 0), lift)


def rrect2(a0, a1, b0, b1, r, n=4):
    """rounded rectangle outline in a 2-D (a, b) plane, CCW"""
    r = min(r, (a1 - a0) / 2 - 1e-3, (b1 - b0) / 2 - 1e-3); pts = []
    for (ca, cb, t0) in ((a1 - r, b0 + r, -90), (a1 - r, b1 - r, 0), (a0 + r, b1 - r, 90), (a0 + r, b0 + r, 180)):
        for t in np.linspace(math.radians(t0), math.radians(t0 + 90), n):
            pts.append((ca + r * math.cos(t), cb + r * math.sin(t)))
    return pts


def seam(pts3, r=0.0045, closed=True):
    P_ = [p for p in pts3 if p is not None]
    P_ = np.asarray(P_, float)
    if closed: P_ = np.r_[P_, P_[:1]]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    step = 0.03 / min(1.0, max(Q, 0.4)); n = max(8, int(L[-1] / step))
    t = np.linspace(0, L[-1], n, endpoint=not closed)
    P_ = np.c_[[np.interp(t, L, P_[:, k]) for k in range(3)]].T
    if closed: P_ = np.r_[P_, P_[:1]]
    return G.tube(P_, r, 4, cap=not closed)


def panel_gaps():
    out = []
    for sx in (-1, 1):
        outline = [(0.96, 0.34), (0.96, 0.70), (0.86, 0.735), (-0.22, 0.735), (-0.46, 0.62), (-0.50, 0.34)]
        dense = K.polyline(np.array([(y, z, 0) for y, z in outline]), 0.04, closed=True)[:-1, :2]
        door = [side_pt(sx, y, z) for y, z in K.chaikin(dense, 2, closed=True)]
        out.append(seam(door))
        fuel = [side_pt(sx, -0.78 + 0.055 * math.cos(t), 0.60 + 0.055 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        if sx < 0: out.append(seam(fuel, 0.0035))
    out.append(seam([top_pt(x, y) for x, y in rrect2(-0.64, 0.64, 0.80, 2.10, 0.08, n_(5, 3))]))       # hood
    out.append(seam([top_pt(x, y) for x, y in rrect2(-0.60, 0.60, -2.16, -1.60, 0.07, n_(5, 3))]))     # engine lid
    return merge(*out)


def handles():
    out = []
    for sx in (-1, 1):
        a = side_pt(sx, -0.12, 0.61, 0.004); b = side_pt(sx, -0.30, 0.61, 0.004)
        if a is not None and b is not None: out.append(G.tube(K.polyline([a, b], 0.03), 0.011, 6, True))
    return merge(*out)


def louvres(x0, x1, y0, y1, n, top=True, sx=1, z0=None, z1=None):
    """black inset plate conforming to the body + n slats across it"""
    base, slats = [], []
    if top:
        us, vs = np.linspace(x0, x1, 5), np.linspace(y0, y1, 5)
        Gd = np.array([[top_pt(x, y, 0.003) for x in us] for y in vs]); nr = np.zeros_like(Gd); nr[..., 2] = 1
        base.append(patch(Gd, 0.003, nr))
        for y in np.linspace(y0 + 0.025, y1 - 0.025, n):
            a = top_pt(x0 + 0.015, y, 0.003); b = top_pt(x1 - 0.015, y, 0.003)
            slats.append(K.plank(a + [0, 0, 0.007], b + [0, 0, 0.007], 0.014, 0.008, up=(0, -0.45, 1)))
    else:
        us, vs = np.linspace(y0, y1, 5), np.linspace(z0, z1, 5)
        Gd = np.array([[side_pt(sx, y, z, 0.003) for y in us] for z in vs]); nr = np.zeros_like(Gd); nr[..., 0] = sx
        base.append(patch(Gd, 0.003, nr))
        for z in np.linspace(z0 + 0.02, z1 - 0.02, n):
            a = side_pt(sx, y0 + 0.012, z, 0.003); b = side_pt(sx, y1 - 0.012, z, 0.003)
            slats.append(K.plank(a + [sx * 0.006, 0, 0], b + [sx * 0.006, 0, 0], 0.012, 0.008, up=(sx * 0.5, 0, 1)))
    return merge(*base), merge(*slats)


def all_vents():
    B, S = [], []
    for sx in (-1, 1):
        for b, s_ in (louvres(sx * 0.20 if sx > 0 else -0.46, 0.46 if sx > 0 else -0.20, 1.28, 1.62, 6),          # hood
                      louvres(min(sx * 0.66, sx * 0.84), max(sx * 0.66, sx * 0.84), 1.22, 1.52, 5),               # front fender top
                      louvres(0, 0, -0.62, -0.94, 4, top=False, sx=sx, z0=0.38, z1=0.56)):                        # quarter intake
            B.append(b); S.append(s_)
    b, s_ = louvres(-0.42, 0.42, -2.04, -1.72, 7); B.append(b); S.append(s_)                                        # engine lid
    return merge(*B), merge(*S)


def intake_slats():
    out = []
    for x0 in (-0.60, 0.0, 0.60):
        w = 0.42 if x0 == 0 else 0.30
        for z in (0.34, 0.37, 0.40):
            out.append(K.lbox((x0, YN - 0.008, z), (w - 0.02, 0.012, 0.008), 0.002))
    for z in np.linspace(0.47, 0.57, 4):                                                                              # centre slot slats
        a = front_pt(-0.09, z, 0.008); b = front_pt(0.09, z, 0.008)
        if a is not None and b is not None: out.append(K.plank(a, b, 0.012, 0.008, up=(0, 0.4, 1)))
    for sx in (-1, 1):                                                                                                # canards
        out.append(K.plank((sx * 0.52, YN - 0.02, 0.30), (sx * 0.70, YN - 0.12, 0.33), 0.10, 0.012, up=(0, 1, 0.2)))
    return merge(*out)


def lamps_v2():
    out = {}
    for sx in (-1, 1):
        n = np.array([sx * 0.10, 0.99, 0.04]); n /= np.linalg.norm(n)
        Pl = LK.rect_headlamp(0.36, 0.085, r=0.016, cells=3 if Q >= 0.8 else 1, bezel=0.008, stand=0.014, q=min(Q, 0.7))
        p = front_pt(sx * 0.34, 0.52, 0.0)
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, p, n))
    return out


def lamp_surrounds():
    """black lamp pods front and rear, cast onto the nose and tail faces"""
    out = []
    for sx in (-1, 1):
        for fn, z0, z1, xa in ((front_pt, 0.45, 0.615, 0.12), (rear_pt, 0.53, 0.69, 0.14)):
            xs = np.linspace(sx * xa, sx * 0.58, 5); zs = np.linspace(z0, z1, 3)
            Gd = np.array([[fn(x, z, 0.002) for x in xs] for z in zs]); nr = np.zeros_like(Gd)
            nr[..., 1] = 1 if fn is front_pt else -1
            out.append(patch(Gd, 0.003, nr))
    xs = np.linspace(-0.10, 0.10, 3); zs = np.linspace(0.455, 0.585, 3)
    Gd = np.array([[front_pt(x, z, 0.002) for x in xs] for z in zs]); nr = np.zeros_like(Gd); nr[..., 1] = 1
    out.append(patch(Gd, 0.003, nr))
    return merge(*out)


def drl():
    out = []
    for sx in (-1, 1):
        pts = [front_pt(sx * x, 0.598 - 0.03 * ((x - 0.16) / 0.40) ** 2, 0.008) for x in np.linspace(0.16, 0.56, 9)]
        pts += [front_pt(sx * 0.565, z, 0.008) for z in np.linspace(0.56, 0.47, 4)]
        out.append(G.tube(np.array(pts), 0.009, 6, True))
    return merge(*out)


def tail_c():
    """C-shaped red light tubes at the tail corners + a white reverse bar"""
    red, white = [], []
    for sx in (-1, 1):
        path = [(sx * 0.24, 0.665), (sx * 0.54, 0.665), (sx * 0.54, 0.555), (sx * 0.30, 0.555)]
        pts = [rear_pt(x, z, 0.008) for x, z in K.polyline(np.array([(x, 0, z) for x, z in path]), 0.03)[:, [0, 2]]]
        red.append(G.tube(np.array(pts), 0.009, 6, True))
        white.append(G.tube(np.array([rear_pt(sx * x, 0.61, 0.007) for x in np.linspace(0.30, 0.46, 4)]), 0.007, 6, True))
    return merge(*red), merge(*white)


def markers():
    am, rd = [], []
    for sx in (-1, 1):
        p = side_pt(sx, 2.02, 0.52, 0.004)
        if p is not None: am.append(K.lbox(p, (0.012, 0.09, 0.03), 0.004))
        p = side_pt(sx, -2.10, 0.60, 0.004)
        if p is not None: rd.append(K.lbox(p, (0.012, 0.09, 0.03), 0.004))
    return merge(*am), merge(*rd)


def interior():
    """bolstered bucket seats, console, dash with two screens, yoke, roll hoop -- all under the canopy"""
    shell, insert, screen = [], [], []
    for sx in (-1, 1):
        x = sx * 0.33; zf = deck_z(x, -0.3) + 0.01
        shell.append(K.lbox((x, -0.26, zf + 0.06), (0.42, 0.46, 0.10), 0.03))
        for bx in (-1, 1):
            shell.append(K.lbox((x + bx * 0.18, -0.26, zf + 0.13), (0.07, 0.44, 0.08), 0.025))                   # cushion bolsters
            shell.append(K.lbox((x + bx * 0.18, -0.50, zf + 0.27), (0.07, 0.10, 0.30), 0.025))                   # back bolsters
        shell.append(K.lbox((x, -0.53, zf + 0.22), (0.40, 0.06, 0.30), 0.025))
        insert.append(K.lbox((x, -0.25, zf + 0.115), (0.26, 0.40, 0.012), 0.004))
        insert.append(K.lbox((x, -0.49, zf + 0.25), (0.26, 0.012, 0.24), 0.004))
    zc = deck_z(0, 0) + 0.01
    shell.append(K.lbox((0, -0.05, zc + 0.08), (0.16, 0.90, 0.14), 0.02))                                          # console
    zd = deck_z(0, 0.42)
    shell.append(K.lbox((0, 0.42, zd + 0.13), (1.12, 0.16, 0.10), 0.03))                                           # dash
    shell.append(K.lbox((0, 0.36, zd + 0.06), (0.30, 0.20, 0.10), 0.02))
    for x, w in ((-0.33, 0.26), (0.12, 0.34)):
        screen.append(K.lbox((x, 0.34, zd + 0.17), (w, 0.012, 0.09), 0.003))
    yk = [(-0.33 + 0.12 * c, 0.24, zd + 0.15 + 0.06 * s) for c, s in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    shell.append(K.loop_tube(yk, 0.014, 6, step=0.05)); shell.append(K.tube([(-0.33, 0.24, zd + 0.15), (-0.33, 0.36, zd + 0.13)], 0.018, 6))
    hoop = []
    for sx in (-1, 1): hoop.append((sx * 0.58, -0.66, deck_z(0.58, -0.66) + 0.01))
    hz = deck_z(0, -0.66) + float(CHt(-0.66)) - 0.08
    shell.append(K.tube([hoop[0], (-0.50, -0.66, hz), (0.50, -0.66, hz), hoop[1]], 0.02, 6, step=0.08))
    return merge(*shell), merge(*insert), merge(*screen)


def canopy_frame():
    out = []
    ys = np.linspace(CY0 + 0.02, CY1 - 0.02, n_(30, 12))
    for sx in (-1, 1):
        out.append(G.tube(np.array([(sx * (float(CWt(y)) + 0.004), y, deck_z(float(CWt(y)), y) + 0.012) for y in ys]), 0.014, 6, True))
    return merge(*out)


def mirrors_v2():
    body_, glass_ = [], []
    for sx in (-1, 1):
        y = 0.45; x = sx * (float(CWt(y)) + 0.02); z = deck_z(x, y) + 0.12
        c = np.array([x + sx * 0.12, y, z])
        body_.append(K.cbox(c, (0.17, 0.09, 0.085), 0.025))
        glass_.append(K.lbox(c + [0, -0.047, 0], (0.14, 0.006, 0.065), 0.01))
        body_.append(K.tube([(x, y, z - 0.10), (x + sx * 0.06, y, z - 0.01)], 0.012, 6))
    return merge(*body_), merge(*glass_)


def calipers():
    out = []
    for yc in (WY, -WY):
        for sx in (-1, 1):
            out.append(K.lbox((sx * (WX - 0.035), yc - math.copysign(0.0, yc) - 0.11, WZ + 0.11), (0.05, 0.10, 0.10), 0.012))
    return merge(*out)


def disc(side):
    V, F = lathe([(0.095, -0.012), (0.19, -0.012), (0.19, 0.012), (0.095, 0.012)], n_(32, 16), 'x')
    V = np.asarray(V, float).copy(); V[:, 0] += -0.02 * side
    return V, F


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('skyhopper', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
put('body_shell', BODY, 'paint_body', sharp=28)
put('arch_liners', liners(), 'mech_vent_black', 'chassis')
put('canopy_glass', canopy(), 'glass', sharp=30); put('roof_spine', roof_spine(), 'paint_body', sharp=40)
put('cabin_floor', cabin(), 'mech_vent_black', sharp=40)
sh_, in_, sc_ = interior(); put('cockpit', sh_, 'mech_interior', sharp=40); put('seat_inserts', in_, 'mech_seat_insert', sharp=40)
put('lamp_screens', sc_, 'lamp_screen', sharp=40)
put('canopy_frame', canopy_frame(), 'mech_vent_black')
put('panel_gaps', panel_gaps(), 'mech_seam'); put('door_handles', handles(), 'chrome_bright')
vb_, vs_ = all_vents(); put('vent_wells', vb_, 'mech_vent_black', sharp=40); put('vent_slats', vs_, 'mech_carbon', sharp=40)
put('intake_slats', intake_slats(), 'mech_carbon', sharp=40)
put('lamp_drl', drl(), 'light_drl'); put('lamp_pods', lamp_surrounds(), 'mech_vent_black', sharp=40)
tr_, tw_ = tail_c(); put('lamp_tail_c', tr_, 'light_tail'); put('lamp_reverse', tw_, 'light_drl')
ma_, mr_ = markers(); put('lamp_side_amber', ma_, 'lamp_amber_marker', sharp=40); put('lamp_side_red', mr_, 'light_tail', sharp=40)
put('brake_calipers', calipers(), 'caliper_yellow', 'chassis', sharp=40)
put('outriggers', outriggers(), 'mech_carbon', 'chassis', sharp=40)
im_, cb_ = intakes(); put('intake_mesh', im_, 'mech_vent_black', sharp=40); put('aero_carbon', cb_, 'mech_carbon', sharp=40)
KIT.update({'lamp_rear_bezel': 'chrome_bright', 'lamp_rear_reflector': 'lamp_reflector', 'lamp_rear_bulb': 'lamp_bulb', 'lamp_rear': 'light_tail'})
for k, vfs in lamps_v2().items():
    for VF in vfs: put(k, VF, KIT[k])
put('lamp_tail', tail_bar(), 'light_tail'); mb_, mg_ = mirrors_v2(); put('mirrors', mb_, 'paint_body', sharp=40); put('mirror_glass', mg_, 'mech_mirror_glass', sharp=40)

fan = K.ducted_fan(RI, RO, DL, Q * 1.5, blades=9, guard=True)
STATOR = merge(*[K.plank((RI * 0.24 * math.cos(a), RI * 0.24 * math.sin(a), -DL * 0.82), ((RI + 0.005) * math.cos(a), (RI + 0.005) * math.sin(a), -DL * 0.82), 0.035, 0.008, up=(-math.sin(a) * 0.4, math.cos(a) * 0.4, 1)) for a in np.linspace(0, 2 * math.pi, 7, endpoint=False)])
GB = (fan['guard'][0] * [1, 1, -1], [tuple(reversed(f)) for f in fan['guard'][1]])
COLLAR = lathe([(RO - 0.001, -0.022), (RO + 0.009, -0.016), (RO + 0.009, 0.016), (RO - 0.001, 0.022)], n_(48, 24), 'z')
for k, (x, y) in FANS.items():
    sx = -1 if k.endswith('l') else 1; c = np.array([sx * x, y, FZ])
    put('duct_' + k, (fan['duct'][0] + c, fan['duct'][1]), 'paint_body', sharp=35)
    put('duct_liner_' + k, (fan['liner'][0] + c, fan['liner'][1]), 'mech_duct_liner', sharp=35)
    put('fan_motor_' + k, (fan['struts'][0] + c, fan['struts'][1]), 'mech_gunmetal', 'chassis', sharp=40)
    put('fan_guard_' + k, (fan['guard'][0] + c, fan['guard'][1]), 'mech_guard_wire', 'chassis')
    put('fan_guard_' + k, (GB[0] + c - [0, 0, 0.0], GB[1]), 'mech_guard_wire', 'chassis')
    put('fan_stator_' + k, (STATOR[0] + c, STATOR[1]), 'mech_gunmetal', 'chassis', sharp=40)
    put('fan_collar_' + k, (COLLAR[0] + c, COLLAR[1]), 'polished_alu', 'chassis', sharp=40)
    a = np.linspace(0, 2 * math.pi, n_(40, 24), endpoint=False)
    glow = K.loop_tube(np.c_[c[0] + (RO - 0.004) * np.cos(a), c[1] + (RO - 0.004) * np.sin(a), np.full(len(a), FZ - DL + 0.02)], 0.008, 5)
    put('lamp_fan_rings', glow, 'lamp_fan_glow')

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

for k, (x, y) in FANS.items():
    sx = -1 if k.endswith('l') else 1
    V, F = fan['blades']; V = V * ([sx, 1, 1]); F = F if sx > 0 else [tuple(reversed(f)) for f in F]
    o = obj('rotor_fan_' + k, V, F, ['mech_fan_blade'], parent=root, sharp=40); o.location = (sx * x, y, FZ)
for nm, yy, side in (('wheel_front_l', WY, -1), ('wheel_front_r', WY, 1), ('wheel_rear_l', -WY, -1), ('wheel_rear_r', -WY, 1)):
    V, F, mi = K.wheel(TR, TW, RIM, side, Q * 1.4, tread='road', spokes=10, dish=0.25)
    Vd, Fd = disc(side); Fd = Fd if side > 0 else [tuple(reversed(f)) for f in Fd]
    F = list(F) + [tuple(i + len(V) for i in f) for f in Fd]; mi = list(mi) + [4] * len(Fd); V = np.r_[V, Vd]
    o = obj(nm, V, F, ['rubber_tyre', 'rim_black', 'polished_alu', 'chrome', 'mech_gunmetal'], mi=mi, parent=root, sharp=40)
    o.location = (side * WX, yy, WZ)

for nm, loc, about in (('mount_gun_front', (0.0, 1.35, deck_z(0, 1.35) + 0.005), 'hood centre: gun accessory'),
                       ('mount_missiles_rear', (0.0, -1.85, deck_z(0, -1.85) + 0.005), 'rear deck behind the canopy: missile accessory'),
                       ('rider_seat', (-0.36, -0.30, 0.45), 'driver hip point under the canopy')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'canopy_glass': 0.98, 'roof_spine': 0.96, 'fan_guard': 0.95, 'rotor_fan': 0.8}, samples=32)
SC['birco'] = json.dumps({'vehicle': 'skyhopper', 'blueprint': 'skyhopper_g2', 'base': 'flying sports car',
                          'method': 'analytic body sections + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
