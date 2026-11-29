# Amphibious Racer v2 (detail pass, Sky Hopper v2 method): denser hull, panel gaps cast onto the hull (bonnet, doors, engine
# lid, fuel filler), door handles, mirrors, wipers, cockpit tub with a padded coaming, rear quarter intakes, tail light bar,
# twin exhaust tips, bow cleat and stern cleats, DRL strips. v1 below.
#
# Amphibious Racer for Cross Country Chaos (car-game slot 17_amphibious_racer), built the hot rod / monster truck / ATV way:
# analytic surfaces, real separate parts, baked AO, no textures, no photo pixels, no badges. Original design.
# A sports car with a boat hull: sharp V bow with rocker, hard chines, a black rubbing strake on the crisp hull crease, tall
# squared wheel arches (wheel tunnels lined in black), open cockpit behind a wrap-round chrome-framed windscreen, two seats,
# roll bar, louvred rear deck, stern propeller (prop_screw) with a rudder, red/green nav lamps, stern light pole,
# lamp-kit headlamps and tail lamps. Two-tone: teal paint_body over a yellow lower hull (paint_livery_yellow), game colours.
# Same footprint and wheel centres as the game car: 4.4 m long, 1.95 m wide, axles 2.45 m apart, 0.34 m tyres.
#
# Blender axes: +Y nose, +Z up, X right; exported Y-up (nose -Z, the game frame).
# usage: python3 amphib_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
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
PAINT = (20, 179, 166)           # game teal 0x14b3a6
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))
n_ = lambda k, lo=4: max(lo, int(round(k * Q)))

# --game: the car-game file. The in-game paint check (car-game Perceptifx PFX-M11..M15) reads small dark parts inside the paint as
# unpainted spots and thin gaps, and wants a dense paint mesh, so the game file paints the small inserts in body colour, leaves out the
# panel-gap lines and thin light bars (a pixel or two at race distance) and builds the painted panels at a finer pitch.
GAME = '--game' in ARGS
PD = 1.0 if GAME else 1.0   # game: stations about 4 cm apart, matching the flank rows (1.8 made tall slivers that streaked)
GAME_PART = {'cockpit_coaming': 'paint_body', 'stern_pole': None, 'lamp_stern': None, 'lamp_head_bezel': 'paint_body', 'lamp_tail_bezel': 'paint_livery_yellow', 'panel_gaps': None, 'door_handles': None, 'wipers': None, 'mirror_glass': None, 'lamp_drl': None, 'lamp_tail_bar': None, 'exhaust_cleats': None, 'intake_wells': None, 'intake_slats': None, 'deck_louvres': None}

G.reset(); SC = G.SC
mat('paint_body', PAINT, *((0.0, 0.95) if GAME else (0.3, 0.22)))   # game: satin (no clear-coat glint line on every crisp edge)
mat('paint_livery_yellow', (242, 196, 24), 0.1, 0.28)           # lower hull (game second colour 0xf2c418)
mat('mech_strake_black', (30, 30, 32), 0.0, 0.6)
mat('mech_liner_black', (34, 34, 36), 0.0, 0.85)
mat('mech_interior', (44, 44, 47), 0.0, 0.7)
mat('mech_seat_vinyl', (232, 228, 218), 0.0, 0.5)          # white boat vinyl
mat('mech_seat_piping', (20, 140, 130), 0.0, 0.5)
mat('mech_vent_black', (32, 32, 34), 0.0, 0.7)
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)
mat('mech_bronze', (176, 128, 70), 1.0, 0.3)                # propeller
mat('mech_gauge_screen', (20, 26, 30), 0.0, 0.3, emit=(40, 140, 170), estr=0.6)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('glass', (90, 110, 120), 0.0, 0.03)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.35
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('rim_silver', (190, 192, 196), 0.9, 0.25)
mat('polished_alu', (215, 218, 222), 1.0, 0.18)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_nav_red', (220, 20, 20), 0.0, 0.2, emit=(220, 20, 20), estr=1.5)
mat('lamp_nav_green', (20, 200, 60), 0.0, 0.2, emit=(20, 200, 60), estr=1.5)
mat('light_drl', (235, 242, 255), 0.0, 0.2, emit=(220, 235, 255), estr=2.0)
mat('mech_seam', (10, 10, 12), 0.0, 0.85)
mat('mech_mirror_glass', (120, 130, 140), 1.0, 0.05)
mat('lamp_nav_white', (250, 250, 245), 0.0, 0.2, emit=(250, 250, 240), estr=1.5)
LK.materials(master=False)

PARTS = {}
def put(name, VF, m, parent='body', sharp=None):
    if GAME and name in GAME_PART:
        m = GAME_PART[name]
        if m is None: return
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)

# ------------------------------------------------------------------ spec
YN, YS = 2.20, -2.20
WF, WR = (0.83, 1.15, 0.34), (0.83, -1.30, 0.34)     # x, y, z of the wheel centres (game axles)
TR, TW_F, TW_R, RIM = 0.34, 0.27, 0.29, 0.215
RA = 0.43                                             # arch radius (squared superellipse)
HW = P([(-2.2, 0.80), (-2.0, 0.90), (-1.5, 0.965), (0.8, 0.975), (1.5, 0.93), (1.9, 0.78), (2.08, 0.55), (2.2, 0.26)])
STRAKE = P([(-2.2, 0.60), (0.5, 0.60), (1.6, 0.64), (2.2, 0.74)])                 # crisp hull crease + rubbing strake
DECK = P([(-2.2, 0.905), (-1.0, 0.915), (0.3, 0.925), (1.2, 0.905), (1.9, 0.86), (2.2, 0.80)])   # deck edge
KEEL = P([(-2.2, 0.30), (0.6, 0.27), (1.4, 0.31), (1.9, 0.38), (2.2, 0.46)])       # bottom at the centre line (bow rocker)
CROWN = 0.04


def arch_z(y):
    z = -1.0
    for (_, yc, cz) in (WF, WR):
        d = abs(y - yc) / RA
        if d < 1: z = max(z, cz + RA * (1 - d ** 3.2) ** (1 / 3.2))
    return z


def deck_z(x, y):
    hw = float(HW(y)); xe = hw - 0.035; ze = float(DECK(y)); ax = abs(x)
    return float(np.interp(ax, [0, xe * 0.6, xe - 0.03, xe], [ze + CROWN, ze + CROWN * 0.6, ze + 0.004, ze - 0.01]))


def hull_ring(y):
    hw = float(HW(y)); zs = float(STRAKE(y)); ze = float(DECK(y)); zk = float(KEEL(y)); xe = hw - 0.035
    za = arch_z(y)
    def lo(z): return max(z, za)          # the wheel tunnel lifts the bottom of the section
    chx = hw * 0.78
    right = [(0.0, lo(zk)), (chx * 0.5, lo(zk + 0.055)), (chx, lo(zk + 0.11)), (chx + 0.02, lo(zk + 0.13)),          # V bottom, crisp chine
             (hw - 0.02, lo(zs - 0.14)), (hw - 0.004, lo(zs - 0.02)), (hw, lo(zs)), (hw - 0.006, max(zs + 0.015, za + 0.004)),   # flare to the strake crease
             (xe + 0.006, ze - 0.03), (xe, ze - 0.01), (xe - 0.03, ze + 0.004), (xe * 0.6, ze + CROWN * 0.6), (xe * 0.28, ze + CROWN * 0.92)]
    if GAME:   # same crown, sampled finer so the deck shades smoothly (z = CROWN * (1 - u^2)^1.145 runs through the two points above)
        right = right[:-2] + [(xe * u, ze + CROWN * (1 - u * u) ** 1.145) for u in (0.86, 0.73, 0.60, 0.48, 0.37, 0.27, 0.18, 0.09)]
    zz = np.maximum.accumulate([p[1] for p in right[:8]])          # never fold: z rises from keel to strake
    right = [(p[0], float(z)) for p, z in zip(right[:8], zz)] + right[8:]
    if GAME:   # game file: extra rows up the flank and the lower side (about 4 cm apart), so the tall thin side strips do not shade as vertical streaks (release review 2026-11-29)
        def fill(a, b, k):   # same point count at every station (the loft needs it)
            return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, k + 1)[1:-1]]
        right = right[:4] + fill(right[3], right[4], 5) + right[4:8] + fill(right[7], right[8], 7) + right[8:]
    loop = right + [(0.0, ze + CROWN)] + [(-x, z) for x, z in right[::-1][:-1]]
    return np.array([(x, y, z) for x, z in loop])


def stations():
    ys = list(np.linspace(YS, YN, n_(110 * PD, 40)))
    for (_, yc, _) in (WF, WR):
        ys += list(yc + np.linspace(-RA - 0.01, RA + 0.01, n_(44 * PD, 16)))
        ys += [yc - RA - 0.004, yc + RA + 0.004]
    ys += [YS + 0.01, YS + 0.03, YN - 0.01, YN - 0.03]
    return np.unique(np.round(ys, 4))


def hull():
    """one lofted shell; split into the teal upper and the yellow lower hull by face height"""
    rings = [hull_ring(y) for y in stations()]
    V, F = K.section_loft(rings)
    mi = [0 if np.mean([V[i][2] for i in f]) > float(np.mean([STRAKE(V[i][1]) for i in f])) - 0.005 else 1 for f in F]
    for k, f in enumerate(F):                    # flat end faces in one colour each (no ragged split): yellow bow face, teal transom
        ys_ = [V[i][1] for i in f]
        if min(ys_) >= YN - 0.0005: mi[k] = 1
        elif max(ys_) <= YS + 0.0005: mi[k] = 0
    return V, F, mi


def strake():
    ys = np.linspace(YS + 0.03, YN - 0.06, 40); pts = []
    for y in ys:
        if arch_z(y) > float(STRAKE(y)) - 0.03: pts.append(None); continue
        pts.append((float(HW(y)) + 0.012, y, float(STRAKE(y)) - 0.004))
    runs = []; cur = []
    for p in pts:
        if p is None:
            if len(cur) > 1: runs.append(cur)
            cur = []
        else: cur.append(p)
    if len(cur) > 1: runs.append(cur)
    out = []
    for r in runs:
        out.append(K.tube(r, 0.028, n_(8, 6), step=0.18)); out.append(K.tube([(-x, y, z) for x, y, z in r], 0.028, n_(8, 6), step=0.18))
    # bow: strake runs round the stem
    zb = float(STRAKE(YN)) - 0.004; hwn = float(HW(YN))
    out.append(K.tube([(-hwn + 0.01, YN + 0.014, zb), (hwn - 0.01, YN + 0.014, zb)], 0.028, n_(8, 6), step=0.1))
    return merge(*out)


def tunnels():
    """black liners over the wheel tunnels (half tubes spanning the hull width)"""
    out = []
    for (_, yc, cz) in (WF, WR):
        a = np.linspace(0, math.pi, n_(20, 12)); rings = []
        for x in np.linspace(-0.97, 0.97, 9):           # rings every 0.24 m across (no long thin triangles)
            rr = []
            for t in a:
                d = math.cos(t); s = math.sin(t)
                rr.append((x, yc + RA * 0.995 * math.copysign(abs(d) ** (2 / 3.2), d), cz + RA * 0.995 * abs(s) ** (2 / 3.2) - 0.004))
            rings.append(rr)
        V, F = loft(rings, closed_c=False)
        out.append((V, F)); out.append((V, [tuple(reversed(f)) for f in F]))
    return merge(*out)


# ------------------------------------------------------------------ cockpit
def windscreen():
    """wrap-round speedboat windscreen: raked glass band on a chrome frame"""
    ys_c, rake = 0.62, 0.55
    a = np.linspace(-1, 1, 49 if GAME else n_(18, 10)); base = []   # game: fine columns through the wrap-round corners (18 read as faceted foil)
    for u in a:
        x = u * 0.82; y = ys_c - 0.30 * (abs(u) ** 2.2)
        base.append((x, y, deck_z(x, y) + 0.01))
    base = np.array(base); h = 0.42
    top = base + [0, -h * rake, h]; top[:, 0] *= 0.94
    Gd = np.stack([base + (top - base) * t for t in np.linspace(0, 1, 5 if GAME else 3)]); nr = np.zeros_like(Gd); nr[..., 1] = 1
    glass = patch(Gd, 0.008, nr)
    frame = merge(K.tube(top + [0, 0, 0.012], 0.014, 6, step=0.1), K.tube(base + [0, 0.0, 0.004], 0.016, 6, step=0.1),
                  K.tube([base[0], top[0]], 0.014, 6), K.tube([base[-1], top[-1]], 0.014, 6))
    return glass, frame


def cockpit():
    seats, pipe, tub = [], [], []
    for x in (-0.36, 0.36):
        z0 = deck_z(x, -0.1) + 0.004
        seats.append(K.cbox((x, 0.0, z0 + 0.07), (0.50, 0.50, 0.14), 0.05))
        seats.append(K.cbox((x, -0.27, z0 + 0.32), (0.50, 0.13, 0.48), 0.05, G.rotm('X', math.radians(-12))))
        pipe.append(K.cbox((x, -0.25, z0 + 0.56), (0.30, 0.10, 0.06), 0.02, G.rotm('X', math.radians(-12))))
    dz = deck_z(0, 0.45)
    tub.append(K.cbox((0, 0.36, dz + 0.06), (1.04, 0.16, 0.10), 0.03, G.rotm('X', math.radians(18))))
    scr = K.cbox((0, 0.285, dz + 0.085), (0.40, 0.012, 0.08), 0.003, G.rotm('X', math.radians(18)))
    a = np.linspace(0, 2 * math.pi, n_(20, 12), endpoint=False)
    whl = K.loop_tube(np.c_[-0.36 + 0.17 * np.cos(a), 0.22 + 0.05 * np.sin(a), dz + 0.28 + 0.16 * np.sin(a)], 0.014, 6)
    col = K.tube([(-0.36, 0.32, dz + 0.10), (-0.36, 0.23, dz + 0.27)], 0.018, 6)
    # roll bar behind the seats
    ry = -0.48; pts = [(-0.70, ry, deck_z(-0.70, ry)), (-0.66, ry - 0.02, deck_z(0, ry) + 0.52), (0.66, ry - 0.02, deck_z(0, ry) + 0.52), (0.70, ry, deck_z(0.70, ry))]
    roll = K.tube(pts, 0.032, n_(10, 6), step=0.1)
    return merge(*seats), merge(*pipe), merge(*tub), scr, merge(whl, col), roll


def rear_deck():
    """louvred engine lid on the rear deck (vents) and a stern light pole"""
    lv = []
    for k in range(n_(6, 4)):
        y = -0.95 - k * 0.09
        lv.append(K.cbox((0, y, deck_z(0, y) + 0.006), (0.62, 0.035, 0.012), 0.004, G.rotm('X', math.radians(-15))))
    y = -1.95; z = deck_z(0, y)
    pole = merge(K.tube([(0, y, z), (0, y, z + 0.42)], 0.012, 6, step=0.1), K.cbox((0, y, z + 0.02), (0.06, 0.06, 0.04), 0.008))
    light = lathe([(0.0, z + 0.48), (0.028, z + 0.47), (0.032, z + 0.44), (0.028, z + 0.42), (0.0, z + 0.415)], 12, 'z')
    light = (light[0] + [0, y, 0], light[1])
    return merge(*lv), pole, light


def prop_and_rudder():
    """three-blade bronze screw under the transom (own node, spins about the fan axis) + a rudder blade behind it"""
    nb = 3; out = []
    for k in range(nb):
        a0 = 2 * math.pi * k / nb; Gd = np.zeros((5, 3, 3)); Nn = np.zeros_like(Gd)
        for i, r in enumerate(np.linspace(0.04, 0.15, 5)):
            pitch = math.radians(35); chord = 0.10 * (1 - 0.3 * (i / 4) ** 2)
            for j, c in enumerate((-0.5, 0, 0.5)):
                a = a0 + c * chord * math.cos(pitch) / r; yy = -c * chord * math.sin(pitch)
                Gd[i, j] = (r * math.cos(a), yy, r * math.sin(a))
                tang = np.array([-math.sin(a) * math.cos(pitch), -math.sin(pitch), math.cos(a) * math.cos(pitch)])
                rad = np.array([math.cos(a), 0, math.sin(a)]); nn = np.cross(rad, tang); Nn[i, j] = nn / np.linalg.norm(nn)
        out.append(patch(Gd, 0.006, Nn))
    hub = lathe([(0.0, 0.07), (0.035, 0.06), (0.045, 0.0), (0.04, -0.06), (0.0, -0.08)], 12, 'y')
    shaft = K.tube([(0, YS + 0.35, 0.36 + 0.10), (0, YS - 0.02, 0.36)], 0.018, 8)
    rud = K.cbox((0, YS - 0.16, 0.34), (0.018, 0.12, 0.26), 0.006)
    return merge(*out, hub), merge(shaft), rud


KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
           'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail'}


def lamps():
    out = {}
    for sx in (-1, 1):
        y = 1.86; hw = float(HW(y)); x = sx * (hw - 0.05); z = (float(STRAKE(y)) + float(DECK(y))) / 2 + 0.03
        n = np.array([sx * 0.62, 0.78, 0.08]); n /= np.linalg.norm(n)
        P_ = LK.rect_headlamp(0.20, 0.07, r=0.014, cells=2 if Q >= 0.8 else 1, bezel=0.010, stand=0.030, q=min(Q, 0.7))
        for k, vfs in P_.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y, z), n))
        P_ = LK.tail_lamp(0.22, 0.07, r=0.012, cells=1, bezel=0.008, stand=0.02, q=Q)
        zt = (float(STRAKE(YS)) + float(DECK(YS))) / 2 + 0.03
        for k, vfs in P_.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (sx * 0.52, YS, zt), (0, -1, 0)))
    return out


def nav_lamps():
    red, green = [], []
    for sx, lst in ((-1, red), (1, green)):
        y = 1.55; x = sx * (float(HW(y)) - 0.05); z = deck_z(x, y)
        V, F = lathe([(0.0, 0.045), (0.022, 0.04), (0.028, 0.02), (0.03, 0.0)], 10, 'z'); lst.append((V + [x, y, z], F))
    return merge(*red), merge(*green)



# ------------------------------------------------------------------ v2 detail: cast onto the finished hull
HV, HF, HMI = hull()
S = D.Surface(HV, HF, q=Q)
CK = (-0.78, 0.78, -0.40, 0.46)                       # cockpit tub opening (x0, x1, y0, y1)


def panel_gaps():
    out = [S.seam_top(D.soft_poly(D.rrect2(-0.60, 0.60, 1.00, 1.95, 0.12, 5), 0.03, 1))]                 # bonnet
    out.append(S.seam_top(D.rrect2(-0.50, 0.50, -1.72, -0.80, 0.06, n_(5, 3))))                          # engine lid
    for sx in (-1, 1):                                                                                   # doors between the arches
        out.append(S.seam_side(sx, D.soft_poly([(-0.62, 0.655), (0.58, 0.655), (0.58, 0.875), (-0.58, 0.875)], 0.03, 1)))
    fuel = [(0.70 + 0.045 * math.cos(t), -1.55 + 0.045 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    out.append(S.seam_top(fuel, 0.0035))
    return D.keep(out)


def handles():
    out = []
    for sx in (-1, 1):
        a = S.side(sx, -0.30, 0.83, 0.006); b = S.side(sx, -0.46, 0.83, 0.006)
        if a is not None and b is not None: out.append(K.tube([a, b], 0.011, 6, step=0.03))
    return D.keep(out)


def cockpit_tub():
    """dark cockpit floor inset in the deck with a padded black coaming round it"""
    x0, x1, y0, y1 = CK
    floor = S.inset_top(x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, 8, 6, lift=0.003, th=0.004)
    rim = S.strip([S.top(x, y, 0.004) for x, y in D.soft_poly(D.rrect2(x0, x1, y0, y1, 0.14, 5), 0.04, 1)], 0.020, closed=True, seg=n_(8, 6))
    return floor, rim


def mirrors_wipers():
    body, glass, wip = [], [], []
    for sx in (-1, 1):
        x = sx * 0.84; y = 0.36; z = deck_z(x, y)
        body.append(K.tube([(x, y, z + 0.005), (x + sx * 0.06, y - 0.02, z + 0.14)], 0.010, 6, step=0.05))
        c = np.array([x + sx * 0.10, y - 0.02, z + 0.17])
        body.append(K.cbox(c, (0.13, 0.05, 0.085), 0.018)); glass.append(K.cbox(c + [0, -0.027, 0], (0.11, 0.004, 0.068), 0.001))
    for x in (-0.42, 0.10):                           # two wipers parked on the base of the screen
        y = 0.62 - 0.30 * abs(x / 0.82) ** 2.2 - 0.03
        a = (x, y, deck_z(x, y) + 0.03); b = (x + 0.36, y + 0.0, deck_z(x + 0.36, y) + 0.05)
        wip.append(K.plank(a, b, 0.012, 0.008, up=(0, 0.5, 1)))
    return merge(*body), merge(*glass), merge(*wip)


def quarter_intakes():
    W, Sl = [], []
    for sx in (-1, 1):
        w, sl = S.louvre_side(sx, -2.02, -1.80, 0.67, 0.84, 3); W.append(w); Sl.append(sl)
    return D.keep(W), D.keep(Sl)


def light_strips():
    zt = (float(STRAKE(YS)) + float(DECK(YS))) / 2 + 0.03
    tail = S.strip([S.rear(x, zt, 0.004) for x in np.linspace(-0.36, 0.36, 12)], 0.010)
    drl = []
    for sx in (-1, 1):
        pts = []
        for y in np.linspace(1.62, 1.98, 8):
            pts.append(S.side(sx, y, (float(STRAKE(y)) + float(DECK(y))) / 2 - 0.035, 0.004))
        drl.append(S.strip(pts, 0.008))
    return D.keep(drl), tail


def exhaust_and_cleats():
    out = []
    zt = float(STRAKE(YS)) + 0.05
    for sx in (-1, 1):
        V, F = lathe([(0.034, 0.02), (0.038, 0.0), (0.038, -0.07), (0.030, -0.07), (0.030, 0.0)], 14, 'y')
        out.append((V + [sx * 0.24, YS, zt], F))
    for x, y in ((0.0, 1.98), (-0.62, -2.02), (0.62, -2.02)):
        p = S.top(x, y, 0.0)
        if p is None: continue
        out.append(K.cbox(p + [0, 0, 0.022], (0.04, 0.15, 0.014), 0.004))
        for dy in (-0.042, 0.042): out.append(K.cbox(p + [0, dy, 0.010], (0.025, 0.022, 0.022), 0.003))
    return merge(*out)


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('amphib', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
put('rub_strake', strake(), 'mech_strake_black'); put('arch_tunnel_liners', tunnels(), 'mech_liner_black', 'chassis')
g_, f_ = windscreen(); put('windscreen_glass', g_, 'glass'); put('windscreen_frame', f_, 'chrome')
se_, pp_, tb_, sc_, sw_, rb_ = cockpit()
put('seats', se_, 'mech_seat_vinyl', sharp=40); put('seat_piping', pp_, 'mech_seat_piping', sharp=40)
put('dash', tb_, 'mech_interior', sharp=40); put('dash_screen', sc_, 'mech_gauge_screen', sharp=40)
put('steering', sw_, 'chrome'); put('roll_bar', rb_, 'chrome')
lv_, pole_, sl_ = rear_deck(); put('deck_louvres', lv_, 'mech_vent_black', sharp=40); put('stern_pole', pole_, 'chrome')
put('lamp_stern', sl_, 'lamp_nav_white')
put('panel_gaps', panel_gaps(), 'mech_seam'); put('door_handles', handles(), 'chrome')
fl_, cr_ = cockpit_tub(); put('cockpit_floor', fl_, 'mech_interior', sharp=40); put('cockpit_coaming', cr_, 'mech_strake_black')
mb_, mg_, wp_ = mirrors_wipers(); put('mirrors', mb_, 'paint_body', sharp=40); put('mirror_glass', mg_, 'mech_mirror_glass', sharp=40)
put('wipers', wp_, 'mech_vent_black', sharp=40)
qw_, qs_ = quarter_intakes(); put('intake_wells', qw_, 'mech_vent_black', sharp=40); put('intake_slats', qs_, 'chrome', sharp=40)
dr_, tb2_ = light_strips(); put('lamp_drl', dr_, 'light_drl'); put('lamp_tail_bar', tb2_, 'light_tail')
put('exhaust_cleats', exhaust_and_cleats(), 'chrome', sharp=40)
nr_, ng_ = nav_lamps(); put('lamp_nav_port', nr_, 'lamp_nav_red'); put('lamp_nav_starboard', ng_, 'lamp_nav_green')
pr_, sh_, rd_ = prop_and_rudder(); put('prop_shaft', sh_, 'mech_gunmetal', 'chassis'); put('rudder', rd_, 'mech_gunmetal', 'chassis', sharp=40)
for k, vfs in lamps().items():
    for VF in vfs: put(k, VF, KIT_MAT[k])

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

if GAME:   # game file: the wheel-arch roofs (paint faces facing down) in the black liner colour, so the shadowed arch is not a hole in the paint
    _V = np.asarray(HV, float)
    for k, f in enumerate(HF):
        if HMI[k] == 0:
            p0, p1, p2 = _V[f[0]], _V[f[1]], _V[f[2]]; n = np.cross(p1 - p0, p2 - p0); ln = np.linalg.norm(n)
            if ln > 0 and abs(n[2] / ln) > 0.25 and any(abs(_V[list(f), 1].mean() - yc) < RA + 0.02 for (_, yc, _) in (WF, WR)) and _V[list(f), 2].mean() < float(np.mean([DECK(_V[i][1]) for i in f])) - 0.05: HMI[k] = 2
            elif ln > 0 and abs(n[1] / ln) > 0.6 and _V[list(f), 1].mean() < YS + 0.35: HMI[k] = 1   # transom in the yellow livery: the game's rear weapon bracket and the tail lamps sit on it
        if HMI[k] != 2:   # any hull face inside a wheel tunnel (the yellow lower hull showed through the black liners, release review 2026-11-29)
            c = _V[list(f)].mean(0)
            if any(math.hypot(c[1] - yc, c[2] - cz) < RA + 0.012 and c[2] > cz - 0.02 for (_, yc, cz) in (WF, WR)): HMI[k] = 2
o = obj('hull', HV, HF, ['paint_body', 'paint_livery_yellow', 'mech_liner_black'], mi=HMI, parent=NODES['body'], sharp=28)
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
o = obj('prop_screw', *pr_, ['mech_bronze'], parent=root, sharp=40); o.location = (0, YS - 0.04, 0.36)
for nm, (x, y, z), side, w in (('wheel_front_l', WF, -1, TW_F), ('wheel_front_r', WF, 1, TW_F),
                                ('wheel_rear_l', WR, -1, TW_R), ('wheel_rear_r', WR, 1, TW_R)):
    V, F, mi = K.wheel(TR, w, RIM, side, Q, tread='road', spokes=5)
    o = obj(nm, V, F, ['rubber_tyre', 'rim_silver', 'polished_alu', 'chrome'], mi=mi, parent=root, sharp=40)
    o.location = (side * x, y, z)

for nm, loc, about in (('mount_gun_front', (0.0, 1.45, deck_z(0, 1.45) + 0.005), 'bow deck: gun accessory'),
                       ('mount_missiles_rear', (0.0, -1.55, deck_z(0, -1.55) + 0.005), 'rear deck behind the louvres: missile accessory'),
                       ('rider_seat', (-0.36, 0.0, deck_z(-0.36, 0) + 0.15), 'driver hip point, left seat'),
                       ('rider_hand_l', (-0.50, 0.22, deck_z(0, 0.45) + 0.30), 'left wheel grip'),
                       ('rider_hand_r', (-0.22, 0.22, deck_z(0, 0.45) + 0.30), 'right wheel grip')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'windscreen_glass': 0.98, 'dash_screen': 1.0, **({'hull': 1.0, 'cockpit_coaming': 1.0, 'mirrors': 1.0} if GAME else {})}, samples=32)
SC['birco'] = json.dumps({'vehicle': 'amphib', 'blueprint': 'amphib_g2', 'base': 'amphibious car',
                          'method': 'analytic hull sections + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
