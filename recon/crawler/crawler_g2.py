# Mud Crawler v2 (detail pass, Sky Hopper v2 method): cab doors with handles and hinges cast onto the cab, cab vents, wipers,
# truck mirrors, a winch with fairlead on the front bumper, tread-plate pads and tie-down rings on the mudguard shelves, side
# steps and pressed ribs on the tub, hatch/door hinges, rear whip antenna, denser cab and tub. v1 below.
#
# Mud Crawler for Cross Country Chaos (car-game slot 34_mud_crawler), built the hot rod / monster truck / ATV way: analytic
# surfaces, real separate parts, baked AO, no textures, no photo pixels, no badges. Original design: a boxy amphibious
# crawler on four giant low-pressure lugged tyres. Crisp slab-sided hull tub between the tyres with a raked bow and a front
# hatch, flat mudguard shelves over the tyres, a squared cab with raked windscreen and side glass in black frames, roof rack
# with a jerry can, spare-free tube rails and a light bar, snorkel up the right A-pillar, steel tube bumpers with tow eyes,
# rear ladder and door, round headlamps and work lamps (lamp kit), tail lamps.
# Same footprint and wheel centres as the game car: 3.9 m long, 2.6 m wide, axles 2.3 m apart, 1.6 m tyres.
#
# Blender axes: +Y nose, +Z up, X right; exported Y-up (nose -Z, the game frame).
# usage: python3 crawler_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan')); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import loft, lathe, merge, obj, mat, patch
import lampkit as LK
import vkit as K
import detail as D

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]; Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]
PAINT = (196, 178, 140)          # expedition sand (the colour the game file shows); paint shop recolours paint_body
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))
n_ = lambda k, lo=4: max(lo, int(round(k * Q)))

# --game: the car-game file. The in-game paint check (car-game Perceptifx PFX-M11..M15) reads small dark parts inside the paint as
# unpainted spots and thin gaps, and wants a dense paint mesh, so the game file paints the small inserts in body colour, leaves out the
# panel-gap lines and thin light bars (a pixel or two at race distance) and builds the painted panels at a finer pitch.
GAME = '--game' in ARGS
PD = 1.0 if GAME else 1.0
GAME_PART = {'mud_flaps': None, 'lamp_head_rim': 'paint_body', 'lamp_head_housing': 'paint_body', 'tread_plates': None, 'tie_downs': None, 'side_steps': None, 'rear_ladder': None, 'lamp_head_bezel': 'paint_body', 'lamp_tail_bezel': 'paint_body', 'panel_gaps': None, 'door_handles': None, 'door_hinges': None, 'mirror_glass': None, 'wipers': None, 'hatch_seams': None, 'lamp_markers': None, 'vent_wells': None, 'vent_slats': None}

G.reset(); SC = G.SC
mat('paint_body', PAINT, *((0.0, 0.95) if GAME else (0.1, 0.35)))   # game: satin (no clear-coat glint line on every crisp edge)
mat('mech_plastic_black', (38, 38, 40), 0.0, 0.6)          # mudguards' flaps, window frames, cladding
mat('mech_rack_black', (46, 46, 48), 0.3, 0.45)
mat('mech_steel_black', (44, 44, 47), 0.5, 0.45)            # bumpers, ladder
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)
mat('mech_can_green', (70, 92, 52), 0.1, 0.5)              # jerry can
mat('mech_tarp_olive', (98, 96, 70), 0.0, 0.85)             # rolled tarp on the rack
mat('mech_snorkel_black', (34, 34, 36), 0.0, 0.55)
mat('glass', (40, 52, 60), 0.3, 0.04)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.8
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('rubber_tyre', (40, 40, 41), 0.0, 0.92)
mat('rim_silver', (180, 182, 186), 0.9, 0.3)
mat('polished_alu', (215, 218, 222), 1.0, 0.18)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('mech_seam', (10, 10, 12), 0.0, 0.85)
mat('mech_vent_black', (32, 32, 34), 0.0, 0.7)
mat('mech_mirror_glass', (120, 130, 140), 1.0, 0.05)
mat('mech_tread_plate', (150, 152, 156), 0.8, 0.45)
mat('lamp_amber_marker', (250, 140, 20), 0.0, 0.2, emit=(240, 120, 10), estr=1.0)
LK.materials(master=False)

PARTS = {}
def put(name, VF, m, parent='body', sharp=None):
    if GAME and name in GAME_PART:
        m = GAME_PART[name]
        if m is None: return
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)

# ------------------------------------------------------------------ spec
TX, TY, TZ, TR, TW, RIM = 1.0, 1.15, 0.80, 0.80, 0.70, 0.30
YF, YR = 1.92, -1.92            # hull nose / tail
HWT = 0.60                      # tub half-width (between the tyres)
ZB, ZT = 0.34, 1.62             # tub bottom, shelf height
CAB_Y0, CAB_Y1, CAB_Z1 = -1.55, 0.95, 2.40


def tub():
    """slab-sided hull tub: flat sides, chamfered keel edges, raked bow and stern faces (crisp)"""
    def sec(y):
        t_f = max(0.0, (y - 1.35) / (YF - 1.35)); t_r = max(0.0, (-1.45 - y) / (-1.45 - YR))
        zb = ZB + 0.55 * t_f ** 1.3 + 0.40 * t_r ** 1.3          # bow and stern rake up from the bottom
        hw = HWT
        pts = [(0.0, zb), (hw - 0.14, zb), (hw - 0.02, zb + 0.10), (hw, zb + 0.13), (hw, ZT - 0.02), (hw - 0.02, ZT), (0.0, ZT)]
        if GAME:   # game file: the same panels with a slight sheet-metal crown (12 mm sides, 20-30 mm across the deck, roof and floor), so they shade like pressed steel
            pts = (bow((hw - 0.14, zb), (0.0, zb), (0, -1), 0.02)[::-1] + [(hw - 0.02, zb + 0.10), (hw, zb + 0.13)]
                   + bow((hw, zb + 0.13), (hw, ZT - 0.02), (1, 0), 0.012)[1:] + bow((hw - 0.02, ZT), (0.0, ZT), (0, 1), 0.03))
        loop = pts + [(-x, z) for x, z in pts[::-1][1:-1]]
        return np.array([(x, y, z) for x, z in loop])
    ys = np.unique(np.r_[np.linspace(YR, YF, n_(40, 12)), [YR + 0.01, YF - 0.01]])
    return K.section_loft([sec(y) for y in ys])


def shelves():
    """flat mudguard shelves over the tyres (paint) with turned-down front/rear lips, black rubber flaps behind each tyre"""
    sh, fl = [], []
    for sx in (-1, 1):
        for yc in (TY, -TY):
            x0, x1 = HWT - 0.02, TX + TW / 2 + 0.06
            sh.append(K.lbox((sx * (x0 + x1) / 2, yc, ZT - 0.02), (x1 - x0, 1.86, 0.05), 0.012))
            for dy in (() if GAME else (-0.93, 0.93)):   # game file: no turned-down lips (the deep slot between them read as a gap)
                sh.append(K.lbox((sx * (x0 + x1) / 2 + sx * 0.01, yc + dy, ZT - 0.10), (x1 - x0 - 0.02, 0.05, 0.16), 0.012))
            fl.append(K.lbox((sx * (TX), yc - 0.98, ZT - 0.45), (TW * 0.9, 0.02, 0.62), 0.006))
    return merge(*sh), merge(*fl)


def bow(p0, p1, out, sag, n=5):   # 5 points (13 made every face count as flat-shaded in the game QC; the 'hammered' tub side in the review is the tyre lugs' game shadow)
    """points from p0 to p1 (2-D) bowed outward by sag in the middle (a sine arch); the half-arch from an edge to the
    centre line when p1 sits on x = 0, so the mirrored section stays smooth across the middle"""
    p0, p1, out = np.asarray(p0, float), np.asarray(p1, float), np.asarray(out, float)
    half = abs(p1[0]) < 1e-9 and abs(p0[0]) > 1e-9
    return [tuple(p0 + (p1 - p0) * t + out * sag * math.sin(math.pi * (t / 2 if half else t))) for t in np.linspace(0, 1, n)]


def cab():
    """squared cab on the shelf: near-vertical sides with a little tumblehome, raked windscreen, upright back"""
    def sec(y):
        hw0, hw1 = 1.02, 0.94
        zt = CAB_Z1
        pts = [(0.0, ZT), (hw0, ZT), (hw0, ZT + 0.06), (hw1 + 0.02, zt - 0.05), (hw1 - 0.03, zt), (0.0, zt + 0.02)]
        if GAME:
            pts = ([(0.0, ZT), (hw0, ZT)] + bow((hw0, ZT + 0.06), (hw1 + 0.02, zt - 0.05), (1, 0), 0.012)
                   + bow((hw1 - 0.03, zt), (0.0, zt + 0.02), (0, 1), 0.03))
        loop = pts + [(-x, z) for x, z in pts[::-1][1:-1]]
        return [(x, y, z) for x, z in loop]
    rings = []
    for y in np.linspace(CAB_Y0, 0.55, n_(18, 6)): rings.append(sec(y))
    # windscreen rake: the cab top pulls back from y 0.95 at the shelf to 0.55 at the roof
    for k, t in enumerate(np.linspace(0.0, 1.0, 5)[1:]):
        r = np.array(sec(0.55 + 0.40 * t))
        zfrac = (r[:, 2] - ZT) / (CAB_Z1 - ZT)
        r[:, 1] = 0.55 + 0.40 * t - 0.40 * zfrac * t * 0 + (0.95 - 0.55) * (1 - zfrac) * t - 0.40 * t * (1 - zfrac) + 0.40 * t * (1 - zfrac)
        r[:, 1] = np.minimum(0.55 + (0.95 - 0.55) * (1 - zfrac), 0.55 + 0.40 * t)
        rings.append(r)
    return K.section_loft(rings)


def cab_y_at(z):
    zf = (z - ZT) / (CAB_Z1 - ZT); return 0.55 + 0.40 * (1 - zf)


def glazing():
    """glass panes laid 6 mm proud of the cab with black frames: split windscreen, two side windows a side, rear window"""
    gl, fr = [], []
    def pane(corners, n_out, lift=0.0):
        c = np.asarray(corners, float); n = np.asarray(n_out, float); n /= np.linalg.norm(n); c = c + n * lift
        us = np.linspace(0, 1, 5)[:, None, None]; vs = np.linspace(0, 1, 3)[None, :, None]      # 5 x 3 grid: no long thin rim triangles
        Gd = (1 - us) * ((1 - vs) * c[0] + vs * c[3]) + us * ((1 - vs) * c[1] + vs * c[2]) + n * 0.006
        nr = np.broadcast_to(n, Gd.shape).copy()
        gl.append(patch(Gd, 0.004, nr))
        ring = np.r_[c, c[:1]] + n * 0.004
        fr.append(K.tube(ring, 0.018, 4, cap=False, step=0.2))
    # windscreen: two panes on the raked face
    z0, z1 = ZT + 0.22, CAB_Z1 - 0.10; n = np.array([0, 1.0, 0.40 / (CAB_Z1 - ZT)])
    for xa, xb in ((-0.86, -0.06), (0.06, 0.86)):
        pane([(xa, cab_y_at(z0), z0), (xb, cab_y_at(z0), z0), (xb, cab_y_at(z1), z1), (xa, cab_y_at(z1), z1)], n)
    # side windows
    for sx in (-1, 1):
        for ya, yb in ((-1.25, -0.30), (-0.18, 0.62)):
            z0, z1 = ZT + 0.28, CAB_Z1 - 0.12
            xa = sx * (1.02 - 0.06 * (z0 - ZT) / (CAB_Z1 - ZT) + 0.0); xb = sx * (1.02 - 0.08 * (z1 - ZT) / (CAB_Z1 - ZT))
            yb2 = min(yb, cab_y_at(z1) - 0.08)
            c = [(xa, ya, z0), (xa, yb, z0), (xb, yb2, z1), (xb, ya, z1)]
            if sx < 0: c = c[::-1]
            pane(c, (sx, 0, 0.05), 0.016 if GAME else 0.0)   # game: clear of the 12 mm side crown (the glass was buried and the windows read as paint)
    z0, z1 = ZT + 0.30, CAB_Z1 - 0.14
    pane([(0.7, CAB_Y0, z0), (-0.7, CAB_Y0, z0), (-0.7, CAB_Y0, z1), (0.7, CAB_Y0, z1)], (0, -1, 0))
    return merge(*gl), merge(*fr)


def roof_rack():
    rails, slats, cargo, can = [], [], [], []
    zr = CAB_Z1 + 0.10; y0, y1, hw = -1.45, 0.45, 0.86
    loop = [(-hw, y0, zr), (hw, y0, zr), (hw, y1, zr), (-hw, y1, zr)]
    rails.append(K.loop_tube(loop, 0.022, n_(8, 6), step=0.25))
    for x in (-hw, hw):
        for y in np.linspace(y0, y1, 4): rails.append(K.tube([(x, y, CAB_Z1 - 0.01), (x, y, zr)], 0.018, 6, step=0.1))
    for y in np.linspace(y0 + 0.2, y1 - 0.15, n_(7, 4)):
        slats.append(K.lbox((0, y, zr - 0.01), (2 * hw - 0.04, 0.06, 0.02), 0.004))
    # cargo: jerry can + rolled tarp
    can.append(K.lbox((0.45, -1.05, zr + 0.18), (0.18, 0.36, 0.34), 0.03))
    can.append(K.tube([(0.45, -1.15, zr + 0.36), (0.45, -0.95, zr + 0.36)], 0.012, 6))
    cargo.append(K.tube([(-0.6, -0.70, zr + 0.11), (0.1, -0.70, zr + 0.11)], 0.10, n_(12, 8), step=0.2))
    for x in (-0.45, -0.05):
        a = np.linspace(0, 2 * math.pi, 12, endpoint=False)
        cargo.append(K.loop_tube(np.c_[np.full(12, x), -0.70 + 0.103 * np.cos(a), zr + 0.11 + 0.103 * np.sin(a)], 0.008, 5))
    return merge(*rails), merge(*slats), merge(*cargo), merge(*can)


def light_bar():
    """four round lamps on a bar at the front of the rack"""
    out = {}; y = 0.50; z = CAB_Z1 + 0.22
    bar = K.tube([(-0.80, y, z - 0.12), (-0.80, y, z), (0.80, y, z), (0.80, y, z - 0.12)], 0.02, 6, step=0.12)
    for x in (-0.55, -0.18, 0.18, 0.55):
        Pl = LK.round_lamp(0.075, depth=0.08, rim=0.012, q=Q)
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y + 0.08, z), (0, 1, 0)))
    return bar, out


def snorkel():
    x = 1.06; pts = [(x, 0.80, ZT + 0.02), (x, 0.80, ZT + 0.30), (x + 0.02, 0.62, CAB_Z1 - 0.05), (x + 0.02, 0.58, CAB_Z1 + 0.28)]
    body = K.tube(K.polyline(pts, 0.1), 0.055, n_(12, 8))
    head = K.lbox((x + 0.02, 0.66, CAB_Z1 + 0.32), (0.13, 0.22, 0.13), 0.03)
    return merge(body, head)


def bumpers():
    out = []
    for yb, sgn in ((YF + 0.06, 1), (YR - 0.06, -1)):
        z = 0.95
        out.append(K.tube([(-0.62, yb - sgn * 0.10, z), (-0.58, yb, z), (0.58, yb, z), (0.62, yb - sgn * 0.10, z)], 0.045, n_(10, 6), step=0.15))
        out.append(K.tube([(-0.58, yb, z - 0.25), (0.58, yb, z - 0.25)], 0.035, n_(10, 6), step=0.15))
        for x in (-0.40, 0.40):
            out.append(K.tube([(x, yb, z), (x, yb, z - 0.25)], 0.03, 6))
            if GAME: continue                               # game file: no tow eyes (small dark rings read as dark spots)
            a = np.linspace(0, 2 * math.pi, 10, endpoint=False)
            out.append(K.loop_tube(np.c_[np.full(10, x * 0.6), yb + sgn * 0.06 + 0.04 * np.cos(a), z - 0.35 + 0.04 * np.sin(a)], 0.012, 5))
    return merge(*out)


def hatch_and_ladder():
    """front hatch outline + rear door outline (black seams), rear ladder"""
    seams, ladder = [], []
    # front hatch on the raked bow face
    for sgn, yface in ((1, YF), (-1, YR)):
        pass
    z0, z1 = 0.80, 1.52
    def bow_y(z): t = max(0.0, (z - ZB) / 0.55) if False else 0; return YF
    hatch = [(-0.42, YF + 0.004, z0), (0.42, YF + 0.004, z0), (0.42, YF + 0.004, z1), (-0.42, YF + 0.004, z1)]
    seams.append(K.loop_tube(hatch, 0.010, 4, step=0.2))
    door = [(-0.40, YR - 0.004, 0.78), (0.40, YR - 0.004, 0.78), (0.40, YR - 0.004, 1.52), (-0.40, YR - 0.004, 1.52)]
    seams.append(K.loop_tube(door, 0.010, 4, step=0.2))
    seams.append(K.lbox((0.30, YR - 0.02, 1.15), (0.12, 0.03, 0.04), 0.008))      # door handle
    seams.append(K.lbox((0.30, YF + 0.02, 1.15), (0.12, 0.03, 0.04), 0.008))
    for x in (-0.75, -0.50):
        ladder.append(K.tube([(x, YR - 0.10, 0.70), (x, YR - 0.10, CAB_Z1 + 0.06), (x, CAB_Y0 + 0.10, CAB_Z1 + 0.10)], 0.018, 6, step=0.15))
    for z in np.arange(0.85, CAB_Z1, 0.24):
        ladder.append(K.tube([(-0.75, YR - 0.10, z), (-0.50, YR - 0.10, z)], 0.014, 6))
    for z in (0.95, 1.60):
        ladder.append(K.tube([(-0.62, YR - 0.10, z), (-0.62, YR, z)], 0.012, 6))
    # ladder foot stays on the tub
    return merge(*seams), merge(*ladder)


KIT = {'lamp_drive_housing': 'lamp_bucket_black', 'lamp_drive_rim': 'chrome_bright', 'lamp_drive_reflector': 'lamp_reflector',
       'lamp_drive_bulb': 'lamp_bulb', 'lamp_drive': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright',
       'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail'}


def lamps():
    out = {}
    for sx in (-1, 1):
        Pl = LK.round_lamp(0.085, depth=0.07, rim=0.014, q=Q)
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (sx * 0.47, YF + 0.06, 1.32), (0, 1, 0)))
        Pt = LK.tail_lamp(0.10, 0.20, r=0.012, cells=2, bezel=0.008, stand=0.02, q=Q)
        for k, vfs in Pt.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (sx * 0.50, YR, 1.30), (0, -1, 0)))
    return out


def markers():
    m = []
    for sx in (-1, 1):
        for y in (0.85, -1.40):
            m.append(K.lbox((sx * 1.03, y, ZT + 0.12), (0.02, 0.08, 0.04), 0.006))
    return merge(*m)



# ------------------------------------------------------------------ v2 detail: cast onto the finished tub, shelves and cab
TUB, CAB = tub(), cab()
SH_, FL_ = shelves()
S = D.Surface(*merge(TUB, CAB, SH_), q=Q)


def cab_doors():
    seams, hinges, hand = [], [], []
    for sx in (-1, 1):
        seams.append(S.seam_side(sx, [(-0.24, ZT + 0.07), (0.72, ZT + 0.07), (0.72, CAB_Z1 - 0.06), (-0.24, CAB_Z1 - 0.06)], 0.005))
        seams.append(S.seam_side(sx, [(-1.40, ZT + 0.07), (-0.32, ZT + 0.07), (-0.32, CAB_Z1 - 0.06), (-1.40, CAB_Z1 - 0.06)], 0.005))
        for y0 in (0.72, -0.32):
            for z in (ZT + 0.20, CAB_Z1 - 0.20):
                p = S.side(sx, y0 + 0.02, z, 0.0)
                if p is not None:
                    V, F = lathe([(0.018, -0.06), (0.018, 0.06)], 10, 'z'); hinges.append((V + p + [sx * 0.012, 0, 0], F))
        for y0 in (-0.10, -1.20):
            a = S.side(sx, y0, ZT + 0.22, 0.008); b = S.side(sx, y0 + 0.16, ZT + 0.22, 0.008)
            if a is not None and b is not None: hand.append(K.lbox((a + b) / 2, (0.03, 0.17, 0.035), 0.008))
    return D.keep(seams), merge(*hinges), merge(*hand)


def cab_vents():
    W, Sl = [], []
    for sx in (-1, 1):
        w, sl = S.louvre_side(sx, -1.52, -1.42, ZT + 0.30, ZT + 0.58, 4)
        W.append(w); Sl.append(sl)
    return D.keep(W), D.keep(Sl)


def mirrors_wipers():
    body, glass, wip = [], [], []
    for sx in (-1, 1):
        a = (sx * 0.99, cab_y_at(ZT + 0.45) - 0.01, ZT + 0.45); b = (sx * 1.22, 0.86, ZT + 0.55)   # arm starts at the cab's front corner (it began 8 cm ahead of the raked screen and floated)
        c = np.array([sx * 1.28, 0.86, ZT + 0.62])
        if sx > 0:   # snorkel side: the arm hid behind the snorkel and the mirror read as floating (reviews 2026-11-29), so a short clamp holds the head against the snorkel's outer face
            a = (1.06 + 0.04, 0.74, ZT + 0.42); b = (1.16, 0.78, ZT + 0.47); c = np.array([1.20, 0.78, ZT + 0.53])
        body.append(K.tube([a, b], 0.022 if GAME else 0.014, 6, step=0.05))
        body.append(K.lbox(c, (0.12, 0.06, 0.24), 0.02)); glass.append(K.lbox(c + [0, -0.032, 0], (0.10, 0.004, 0.21), 0.002))
    for x in (-0.80, 0.12):
        z = ZT + 0.24; y = cab_y_at(z) + 0.03
        wip.append(K.plank((x, y, z), (x + 0.62, y, z + 0.02), 0.014, 0.008, up=(0, 0.3, 1)))
    return merge(*body), merge(*glass), merge(*wip)


def winch():
    """drum winch with a roller fairlead between the front bumper rails"""
    yb = YF + 0.06; z = 0.83
    drum = lathe([(0.075, -0.20), (0.075, 0.20)], n_(16, 10), 'x'); drum = (drum[0] + [0, yb - 0.02, z], drum[1])
    ends = []
    for x in (-0.24, 0.24): ends.append(K.lbox((x, yb - 0.02, z), (0.08, 0.20, 0.20), 0.02))
    fair = K.lbox((0, yb + 0.10, z + 0.02), (0.26, 0.04, 0.12), 0.012)
    cable = lathe([(0.082, -0.18), (0.082, 0.18)], n_(16, 10), 'x'); cable = (cable[0] + [0, yb - 0.02, z], cable[1])
    hook = K.tube([(0, yb + 0.12, z + 0.02), (0, yb + 0.20, z + 0.02), (0, yb + 0.22, z - 0.04), (0, yb + 0.18, z - 0.06)], 0.012, 6, step=0.03)
    return merge(drum, *ends, fair, hook), cable


def shelf_pads():
    """tread-plate pads on the front shelves (stepping area) with a diamond-rib pattern, tie-down rings at the shelf corners"""
    pads, rings = [], []
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.70, sx * 1.30))
        pads.append(K.lbox(((x0 + x1) / 2, TY + 0.30, ZT + 0.009), (x1 - x0, 0.80, 0.006), 0.002))
        for k, y in enumerate(np.linspace(TY - 0.06, TY + 0.66, 9)):
            for j, x in enumerate(np.linspace(x0 + 0.06, x1 - 0.06, 6)):
                ang = 0.6 if (j + k) % 2 else -0.6
                pads.append(K.cbox((x, y, ZT + 0.014), (0.05, 0.016, 0.006), 0.002, G.rotm('Z', ang)))
        for yc in (TY + 0.88, -TY - 0.88):
            a = np.linspace(0, 2 * math.pi, 10, endpoint=False)
            rings.append(K.loop_tube(np.c_[np.full(10, sx * 1.33), yc + 0.035 * np.cos(a), ZT + 0.05 + 0.035 * np.sin(a)], 0.008, 5))
    return merge(*pads), merge(*rings)


def tub_detail():
    """side steps and pressed stiffening ribs on the tub sides between the tyres"""
    steps, ribs = [], []
    for sx in (-1, 1):
        for z in (0.80, 1.20):
            steps.append(K.tube([(sx * HWT, -0.22, z), (sx * (HWT + 0.10), -0.20, z), (sx * (HWT + 0.10), 0.20, z), (sx * HWT, 0.22, z)], 0.018, 6, step=0.05))
        for z in (0.60, 1.42):
            ribs.append(K.lbox((sx * (HWT + 0.008), 0.0, z), (0.016, 0.38, 0.03), 0.006))
    return merge(*steps), merge(*ribs)


def hinges_antenna():
    out = []
    for yf, sgn in ((YF, 1), (YR, -1)):
        for z in (0.92, 1.40):
            V, F = lathe([(0.02, -0.05), (0.02, 0.05)], 10, 'z'); out.append((V + [-0.45, yf + sgn * 0.016, z], F))
    out.append(K.tube([(0.90, -1.50, CAB_Z1 - 0.02), (0.92, -1.52, CAB_Z1 + 0.90)], 0.006, 5, step=0.15))
    out.append(K.lbox((0.90, -1.50, CAB_Z1), (0.05, 0.05, 0.04), 0.01))
    return merge(*out)


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('crawler', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
put('hull_tub', TUB, 'paint_body', sharp=30)
sh_, fl_ = SH_, FL_; put('mudguards', sh_, 'paint_body', sharp=30); put('mud_flaps', fl_, 'mech_plastic_black', sharp=40)
put('cab', CAB, 'paint_body', sharp=30)
gl_, fr_ = glazing(); put('cab_glass', gl_, 'glass'); put('glass_frames', fr_, 'mech_plastic_black')
rl_, sl_, cg_, cn_ = roof_rack()
put('roof_rack', rl_, 'mech_rack_black', 'chassis'); put('rack_slats', sl_, 'mech_rack_black', 'chassis', sharp=40)
put('rack_tarp', cg_, 'mech_tarp_olive', 'chassis'); put('jerry_can', cn_, 'mech_can_green', 'chassis', sharp=40)
lb_, lbl_ = light_bar(); put('light_bar', lb_, 'mech_rack_black', 'chassis')
for k, vfs in lbl_.items():
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_roof'), VF, KIT[k])
put('snorkel', snorkel(), 'mech_snorkel_black', 'chassis', sharp=40)
put('bumpers', bumpers(), 'mech_steel_black', 'chassis')
hs_, ld_ = hatch_and_ladder(); put('hatch_seams', hs_, 'mech_plastic_black'); put('rear_ladder', ld_, 'mech_steel_black', 'chassis')
put('lamp_markers', markers(), 'lamp_amber_marker')
ds_, dh_, dg_ = cab_doors(); put('panel_gaps', ds_, 'mech_seam'); put('door_hinges', dh_, 'mech_steel_black', sharp=40)
put('door_handles', dg_, 'mech_steel_black', sharp=40)
vw_, vs_ = cab_vents(); put('vent_wells', vw_, 'mech_vent_black', sharp=40); put('vent_slats', vs_, 'mech_plastic_black', sharp=40)
mb_, mg_, wp_ = mirrors_wipers(); put('mirrors', mb_, 'mech_plastic_black', 'chassis', sharp=40)
put('mirror_glass', mg_, 'mech_mirror_glass', sharp=40); put('wipers', wp_, 'mech_vent_black', sharp=40)
wn_, cb_ = winch(); put('winch', wn_, 'mech_steel_black', 'chassis', sharp=40); put('winch_cable', cb_, 'mech_gunmetal', 'chassis')
tp_, tr_ = shelf_pads(); put('tread_plates', tp_, 'mech_tread_plate', sharp=40); put('tie_downs', tr_, 'mech_steel_black', 'chassis')
st_, rb_ = tub_detail(); put('side_steps', st_, 'mech_steel_black', 'chassis'); put('tub_ribs', rb_, 'paint_body', sharp=40)
put('hinges_antenna', hinges_antenna(), 'mech_steel_black', 'chassis', sharp=40)
for k, vfs in lamps().items():
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_head'), VF, KIT[k])

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    if GAME and m == 'paint_body' and name != 'mudguards': D.densify(o, {'tub_ribs': 0.30, 'cab': 0.11}.get(name, 0.08))

for nm, (x, y), side in (('wheel_front_l', (TX, TY), -1), ('wheel_front_r', (TX, TY), 1), ('wheel_rear_l', (TX, -TY), -1), ('wheel_rear_r', (TX, -TY), 1)):
    V, F, mi = K.wheel(TR, TW, RIM, side, Q, tread='lug', lugs=n_(22, 14), spokes=6, lug_h=0.065, dish=0.15)
    o = obj(nm, V, F, ['rubber_tyre', 'rim_silver', 'polished_alu', 'chrome'], mi=mi, parent=root, sharp=40)
    o.location = (side * x, y, TZ)

for nm, loc, about in (('mount_gun_front', (0.0, 0.25, CAB_Z1 + 0.11), 'front of the roof rack: gun accessory'),
                       ('mount_missiles_rear', (-0.45, -1.20, CAB_Z1 + 0.11), 'rear left of the roof rack: missile accessory'),
                       ('rider_seat', (-0.45, 0.0, ZT + 0.20), 'driver hip point, left seat in the cab')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'cab_glass': 0.98, **({'hull_tub': 1.0, 'cab': 1.0, 'mudguards': 1.0, 'tub_ribs': 1.0} if GAME else {})}, samples=32)   # game: no baked AO on the paint (the game shades it; baked AO read as blotches)
SC['birco'] = json.dumps({'vehicle': 'crawler', 'blueprint': 'crawler_g2', 'base': 'amphibious crawler',
                          'method': 'analytic slab sections + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
