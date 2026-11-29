# Bubble Hover Car v2 (detail pass, Sky Hopper v2 method): denser saucer, panel gaps cast onto the hull (hood, rear lids,
# canopy sill, underside service panels), louvred rear lids either side of the fin, chrome side spears, DRL arc, amber side
# markers, fin beacon and chrome leading edge, nacelle panel rings, seat headrests and a centre console. v1 below.
#
# Bubble Hover Car for Cross Country Chaos (car-game slot 63_bubble_car), built the hot rod / monster truck / ATV way:
# analytic surfaces, real separate parts, baked AO, no textures, no photo pixels, no badges. ORIGINAL space-age design
# (the game's catalog build is flagged as another studio's style and not cleared; this one does not copy it): a lens-shaped
# saucer hull with one crisp equator crease and a chrome band on it, a big glass bubble over two seats, a single swept dorsal
# fin, twin thruster nacelles with glowing nozzles, four glowing hover pads under the hull, round headlamps, tail light bar.
# Same footprint as the game car: 4.13 m long, 2.28 m wide.
#
# Blender axes: +Y nose, +Z up, X right; exported Y-up (nose -Z, the game frame). No wheels (drive: 'hover').
# usage: python3 bubble_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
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
from mfgeom import P

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]; Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]
PAINT = (107, 199, 204)          # the game's Bubble Hover Car teal (vehicles.js paint.main 0x6bc7cc)
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))
n_ = lambda k, lo=4: max(lo, int(round(k * Q)))

# --game: the car-game file. The in-game paint check (car-game Perceptifx PFX-M11..M15) reads small dark parts inside the paint as
# unpainted spots and thin gaps, and wants a dense paint mesh, so the game file paints the small inserts in body colour, leaves out the
# panel-gap lines and thin light bars (a pixel or two at race distance) and builds the painted panels at a finer pitch.
GAME = '--game' in ARGS
PD = 2.0 if GAME else 1.0
GAME_PART = {'lamp_head_rim': 'paint_body', 'lamp_head_housing': 'paint_body', 'equator_band': 'paint_body', 'nacelle_stripes': None, 'canopy_rim': 'paint_body', 'nozzle_lips': 'paint_body', 'panel_gaps': None, 'nacelle_rings': None, 'side_spears': None, 'lamp_drl': None, 'lamp_side_amber': None, 'louvre_wells': None, 'louvre_slats': None}

G.reset(); SC = G.SC
mat('paint_body', PAINT, *((0.0, 0.95) if GAME else (0.3, 0.22)))   # game: satin (no clear-coat glint line on every crisp edge)
mat('accent_red', (184, 10, 8), 0.2, 0.3)                    # fin and nacelle stripes (game trim colour 0xb80a08)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('mech_underside', (58, 60, 64), 0.5, 0.45)               # lower hull skin
mat('mech_interior', (230, 226, 216), 0.0, 0.55)             # cream space-age cabin
mat('mech_seat_vinyl', (196, 36, 34), 0.0, 0.5)
mat('mech_gauge_screen', (20, 26, 30), 0.0, 0.3, emit=(60, 200, 210), estr=0.7)
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)
mat('glass', (150, 190, 205), 0.0, 0.03)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.32
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('lamp_hover_glow', (120, 240, 250), 0.0, 0.3, emit=(90, 230, 255), estr=2.0)     # hover pads
mat('lamp_thruster', (255, 170, 60), 0.0, 0.3, emit=(255, 140, 40), estr=2.0)       # nozzle glow
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('light_drl', (235, 242, 255), 0.0, 0.2, emit=(220, 235, 255), estr=2.0)
mat('lamp_amber_marker', (250, 140, 20), 0.0, 0.2, emit=(240, 120, 10), estr=1.0)
mat('mech_seam', (10, 10, 12), 0.0, 0.85)
mat('mech_vent_black', (32, 32, 34), 0.0, 0.7)
LK.materials(master=False)

PARTS = {}
def put(name, VF, m, parent='body', sharp=None):
    if GAME and name in GAME_PART:
        m = GAME_PART[name]
        if m is None: return
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)

# ------------------------------------------------------------------ saucer hull: plan outline scaled by s, profile (s, z)
L, W = 4.13, 2.28
NT = n_(176 * (1.35 if GAME else 1.0), 56)
TOP = [(0.0, 0.875), (0.3, 0.865), (0.55, 0.830), (0.75, 0.765), (0.88, 0.700), (0.955, 0.640), (0.99, 0.600), (1.0, 0.580)]
BOT = [(1.0, 0.580), (0.99, 0.555), (0.955, 0.505), (0.88, 0.440), (0.72, 0.375), (0.5, 0.330), (0.25, 0.305), (0.0, 0.30)]
# v2: resample both profiles densely along a smooth curve (finer near the equator crease) so the shells read smooth up close
_ss = np.unique(np.r_[np.linspace(0, 0.85, n_(12 * PD, 5)), 1 - (1 - np.linspace(0, 1, n_(12 * PD, 5))) ** 2 * 0.15])
TOP = [(float(a), float(P(TOP)(a))) for a in _ss]
BOT = [(float(a), float(P(BOT)(a))) for a in _ss[::-1]]


def plan(t):
    """teardrop plan: full round nose, narrower tail, superellipse-full sides"""
    c, s = math.cos(t), math.sin(t); n = 2.4
    x = (W / 2 - 0.035) * math.copysign(abs(s) ** (2 / n), s) * (1 - 0.30 * max(0.0, -c) ** 1.6)
    y = (L / 2 - 0.01) * math.copysign(abs(c) ** (2 / n), c) + 0.04 * (1 - abs(c))
    return x, y


T = np.linspace(0, 2 * math.pi, NT, endpoint=False)
PL = np.array([plan(t) for t in T])


def ring(s, z):
    return np.c_[PL[:, 0] * s, PL[:, 1] * s, np.full(NT, z)]


def surf(t, s, top=True):
    x, y = plan(t); prof = TOP if top else BOT
    ss = [p[0] for p in prof]; zz = [p[1] for p in prof]
    if not top: ss, zz = ss[::-1], zz[::-1]
    return np.array([x * s, y * s, float(np.interp(s, ss, zz))])


def surf_n(t, s, top=True):
    e = 1e-3; p = surf(t, s, top)
    a = surf(t + e, s, top) - p; b = surf(t, min(s + e, 1.0), top) - surf(t, s - e if s >= 1.0 else s, top)
    n = np.cross(b, a); n /= np.linalg.norm(n)
    if n[2] < 0 and top: n = -n
    return p, n


def hull():
    """upper (paint) and lower (dark) shells meet at the crisp equator; each closed over its own centre"""
    ts = [p[0] for p in TOP]
    up = [ring(s, z) for s, z in TOP if s > 0]
    lo = [ring(s, z) for s, z in BOT if s > 0]
    Vu, Fu = loft(up[::-1], cap0=False, cap1=True)       # from the rim inward to the top centre
    Vl, Fl = loft(lo, cap0=False, cap1=True)             # from the rim inward to the bottom centre
    Fl = [tuple(reversed(f)) for f in Fl]
    return (Vu, Fu), (Vl, Fl)


def equator_band():
    return K.loop_tube(ring(1.0 + 0.004, 0.580), 0.022, n_(8, 6), step=0.15)


# ------------------------------------------------------------------ bubble canopy and cabin
CY, CAX, CAY, CH = 0.18, 0.66, 0.86, 0.60          # canopy centre y, half axes in plan, height above the deck
ZD = 0.84                                          # deck height at the canopy base (approx; base ring follows the hull)


def deck_z(x, y):
    # invert the plan scaling: find s for (x, y) (plan is star-shaped about the origin)
    r = math.hypot(x, y)
    if r < 1e-6: return TOP[0][1]
    t = math.atan2(x, y)    # plan(t): x ~ sin, y ~ cos
    px, py = plan(t); R = math.hypot(px, py); s = min(r / R, 1.0)
    return float(np.interp(s, [p[0] for p in TOP], [p[1] for p in TOP]))


def canopy_base(k=1.0, nb=None):
    nb = nb or n_(48, 28); a = np.linspace(0, 2 * math.pi, nb, endpoint=False)
    xs = CAX * k * np.sin(a); ys = CY + CAY * k * np.cos(a)
    return np.c_[xs, ys, [deck_z(x, y) for x, y in zip(xs, ys)]]


def canopy():
    base = canopy_base(); rings = []
    for v in np.linspace(0, 1, n_(14, 8)):
        th = v * math.pi / 2 * 0.985; k = math.cos(th); h = math.sin(th) * CH
        rr = base.copy(); rr[:, 0] *= k; rr[:, 1] = CY + (base[:, 1] - CY) * k
        rr[:, 2] = base[:, 2] * (1 - v) + (base[:, 2].max() + h) * v * 0 + base[:, 2] + h - base[:, 2] * 1.0 + base[:, 2] * 1.0 - base[:, 2] + base[:, 2]
        rr[:, 2] = base[:, 2] + h + (base[:, 2].mean() - base[:, 2]) * v      # top flattens out level
        rings.append(rr)
    return loft(rings, cap1=True)


def canopy_rim():
    b = canopy_base(1.015); b[:, 2] += 0.012
    return K.loop_tube(b, 0.024, n_(8, 6), step=0.12)


def cabin():
    flo = []; seats = []
    ys = np.linspace(-1, 1, n_(8, 6)); xs = np.linspace(-1, 1, n_(8, 6))
    Gd = np.array([[(x * CAX * 0.9 * math.sqrt(max(0.02, 1 - (y * 0.95) ** 2)), CY + y * CAY * 0.9, 0) for x in xs] for y in ys])
    for i in range(Gd.shape[0]):
        for j in range(Gd.shape[1]): Gd[i, j, 2] = deck_z(Gd[i, j, 0], Gd[i, j, 1]) + 0.008
    nr = np.zeros_like(Gd); nr[..., 2] = 1; flo.append(patch(Gd, 0.006, nr))
    for x in (-0.25, 0.25):
        z0 = deck_z(x, 0.0) + 0.012
        seats.append(K.cbox((x, 0.05, z0 + 0.07), (0.38, 0.40, 0.12), 0.04))
        seats.append(K.cbox((x, -0.20, z0 + 0.25), (0.40, 0.10, 0.36), 0.045, G.rotm('X', math.radians(-15))))
    dz = deck_z(0, 0.75)
    flo.append(K.cbox((0, 0.74, dz + 0.10), (0.80, 0.14, 0.12), 0.04, G.rotm('X', math.radians(30))))
    scr = K.cbox((0, 0.695, dz + 0.135), (0.36, 0.012, 0.07), 0.003, G.rotm('X', math.radians(30)))
    col = K.tube([(0, 0.70, dz + 0.12), (0, 0.55, dz + 0.24)], 0.016, n_(8, 6))
    a = np.linspace(0, 2 * math.pi, n_(20, 12), endpoint=False)
    wheel_ring = np.c_[0.13 * np.cos(a), np.full(len(a), 0.55), dz + 0.26 + 0.13 * np.sin(a) * 0.5]
    rim = K.loop_tube(wheel_ring - [0.25, 0, 0], 0.012, 6)
    col2 = K.tube([(-0.25, 0.70, dz + 0.12), (-0.25, 0.56, dz + 0.24)], 0.016, n_(8, 6))
    return merge(*flo), merge(*seats), scr, merge(col2, rim)


# ------------------------------------------------------------------ fin, nacelles, pads, lamps
def dorsal_fin():
    """single swept fin on the centre line (accent red), crisp chamfered edges"""
    poly = [(-0.95, 0.0), (-1.55, 0.58), (-1.82, 0.60), (-1.80, 0.50), (-1.62, 0.0)]
    rings = []
    for x, k in ((-0.028, 0.92), (-0.022, 1.0), (0.022, 1.0), (0.028, 0.92)):
        pts = []
        for y, h in poly:
            pts.append((x, y, deck_z(0, y) - 0.01 + h * k + (1 - k) * 0.02))
        rings.append(pts)
    return K.section_loft(rings)


NX, NY0, NY1, NZ, NR = 0.56, -1.30, -2.02, 0.56, 0.17


def nacelles():
    """twin thruster nacelles half-sunk in the rear hull: paint pods, chrome nozzle lip, glowing nozzle disc, red stripe"""
    pods, lips, glow, stripe = [], [], [], []
    for sx in (-1, 1):
        prof = [(0.0, NY0 + 0.02), (NR * 0.55, NY0), (NR * 0.92, NY0 - 0.12), (NR, NY0 - 0.30), (NR, NY1 + 0.08), (NR * 0.97, NY1 + 0.02),
                (NR * 0.90, NY1)]
        V, F = lathe(prof, n_(24, 14), 'y'); pods.append((V + [sx * NX, 0, NZ], F))
        V, F = lathe([(NR * 0.90, NY1), (NR * 0.96, NY1 - 0.02), (NR * 0.92, NY1 - 0.045), (NR * 0.74, NY1 - 0.04), (NR * 0.70, NY1 - 0.01)],
                     n_(24, 14), 'y'); lips.append((V + [sx * NX, 0, NZ], F))
        V, F = lathe([(NR * 0.72, NY1 - 0.012), (NR * 0.4, NY1 + 0.03), (0.0, NY1 + 0.05)], n_(20, 12), 'y'); glow.append((V + [sx * NX, 0, NZ], F))
        V, F = lathe([(NR + 0.002, NY0 - 0.42), (NR + 0.004, NY0 - 0.41), (NR + 0.004, NY0 - 0.33), (NR + 0.002, NY0 - 0.32)], n_(24, 14), 'y')
        stripe.append((V + [sx * NX, 0, NZ], F))
    return merge(*pods), merge(*lips), merge(*glow), merge(*stripe)


def hover_pads():
    """four glowing hover pads under the hull: chrome housing ring, glowing disc"""
    hous, glow = [], []
    for sx in (-1, 1):
        for y in (1.05, -0.95):
            x = sx * 0.62; zb = float(np.interp(1, [0], [0])) if False else None
            r = math.hypot(x, y); t = math.atan2(x, y); px, py = plan(t); s = r / math.hypot(px, py)
            zh = float(np.interp(s, [p[0] for p in BOT][::-1], [p[1] for p in BOT][::-1]))
            V, F = lathe([(0.0, zh + 0.01), (0.20, zh + 0.01), (0.24, zh - 0.02), (0.24, zh - 0.11), (0.21, zh - 0.13), (0.17, zh - 0.12)],
                         n_(24, 14), 'z'); hous.append((V + [x, y, 0], F))
            V, F = lathe([(0.17, zh - 0.12), (0.10, zh - 0.135), (0.0, zh - 0.14)], n_(24, 14), 'z'); glow.append((V + [x, y, 0], F))
    return merge(*hous), merge(*glow)


DRV = {'lamp_drive_housing': 'lamp_bucket_black', 'lamp_drive_rim': 'chrome_bright', 'lamp_drive_reflector': 'lamp_reflector',
       'lamp_drive_bulb': 'lamp_bulb', 'lamp_drive': 'lamp_head_lens'}


def lamps():
    out = {}
    for sx in (-1, 1):
        t = sx * 0.42; p, n = surf_n(t, 0.985, True)
        Pl = LK.round_lamp(0.08 if GAME else 0.105, depth=0.07, rim=0.014, q=Q)
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, p + n * 0.018, n))
    return out


def tail_bar():
    """wrap-round red tail light bar just above the equator at the tail"""
    ts = np.linspace(math.pi - 0.55, math.pi + 0.55, n_(16, 10))
    pts = []
    for t in ts:
        p = surf(t, 0.992, True); p[2] = 0.60; pts.append(p)
    return K.tube(pts, 0.022, n_(8, 6), step=0.08)


def nose_bumper():
    """chrome bumper bar following the nose just under the equator, on three short stays"""
    ts = np.linspace(-0.75, 0.75, n_(22, 12)); pts = []
    for t in ts:
        p = surf(t, 1.0, False); p[:2] *= 1.02; p[2] = 0.47; pts.append(p)
    bar = K.tube(pts, 0.026, n_(10, 6), step=0.08)
    st = []
    for t in (-0.45, 0.0, 0.45):
        p = surf(t, 1.0, False); a = p * [1.02, 1.02, 0] + [0, 0, 0.47]; b = surf(t, 0.93, False)
        st.append(K.tube([a, b], 0.014, 6, step=0.1))
    return merge(bar, *st)


def antenna():
    y = -0.55; z = deck_z(0, y)
    return merge(K.tube([(0, y, z), (0, y - 0.05, z + 0.55)], 0.006, 6, step=0.1),
                 (lambda V, F: (V + [0, y - 0.05, z + 0.56], F))(*lathe([(0.0, 0.03), (0.025, 0.02), (0.03, 0.0), (0.025, -0.02), (0.0, -0.03)], 12, 'z')))



# ------------------------------------------------------------------ v2 detail: cast onto the finished hull
UP_, LO_ = hull()
S = D.Surface(*merge(UP_, LO_), q=Q)


def panel_gaps():
    out = [S.seam_top(D.soft_poly(D.rrect2(-0.42, 0.42, 1.12, 1.72, 0.20, 6), 0.03, 1))]                 # hood
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.09, sx * 0.40))
        out.append(S.seam_top(D.rrect2(x0, x1, -1.30, -0.78, 0.05, n_(5, 3))))                            # rear lids
    sill = canopy_base(1.16)                                                                             # canopy sill ring
    out.append(S.seam([S.top(x, y) for x, y, _ in sill]))
    for y0, y1 in ((0.35, 1.25), (-1.15, -0.25)):                                                        # underside service panels
        pts = [S.cast((x, y, 0.5), (0, 0, 1)) for x, y in D.rrect2(-0.45, 0.45, y0, y1, 0.08, n_(5, 3))]
        out.append(S.seam(pts))
    return D.keep(out)


def rear_louvres():
    W, Sl = [], []
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.12, sx * 0.37))
        w, sl = S.louvre_top(x0, x1, -1.25, -0.83, 5); W.append(w); Sl.append(sl)
    return D.keep(W), D.keep(Sl)


def spears():
    """chrome side spears: a 50s trim line along each flank, from behind the headlamps to the nacelles"""
    out = []
    for sx in (-1, 1):
        pts = []
        for t in np.linspace(0.62, 2.35, 24):
            p, n = surf_n(sx * t, 0.955, True); pts.append(p + n * 0.004)
        out.append(S.strip(pts, 0.010, seg=6))
    return D.keep(out)


def drl_arc():
    pts = []
    for t in np.linspace(-0.28, 0.28, 14):
        p, n = surf_n(t, 0.993, True); pts.append(p + n * 0.006)
    return S.strip(pts, 0.011)


def markers():
    out = []
    for sx in (-1, 1):
        for t in (1.05, 2.05):
            p, n = surf_n(sx * t, 0.99, True)
            V, F = lathe([(0.0, 0.018), (0.03, 0.012), (0.04, 0.0)], 14, 'z')
            z = np.array([0, 0, 1.0]); ax = np.cross(z, n); s_ = np.linalg.norm(ax)
            Rm = np.eye(3) if s_ < 1e-6 else G.rotm_axis(ax / s_, math.atan2(s_, z @ n)) if hasattr(G, 'rotm_axis') else None
            if Rm is None:
                k = ax / s_; c = z @ n; Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); Rm = np.eye(3) + Kx * s_ + Kx @ Kx * (1 - c)
            out.append((V @ Rm.T + p, F))
    return merge(*out)


def fin_trim():
    """chrome leading-edge strip and a red beacon on the fin tip"""
    lead = [(0.0, y, deck_z(0, y) - 0.01 + h) for y, h in ((-0.95, 0.0), (-1.25, 0.29), (-1.55, 0.58))]
    tip = (0.0, -1.70, deck_z(0, -1.70) - 0.01 + 0.60 + 0.018)
    V, F = lathe([(0.0, 0.03), (0.02, 0.022), (0.026, 0.0), (0.0, -0.004)], 12, 'z')
    return S.strip(lead, 0.010), (V + tip, F)


def nacelle_rings():
    out = []
    for sx in (-1, 1):
        for y in (NY0 - 0.22, NY1 + 0.16):
            a = np.linspace(0, 2 * math.pi, n_(36, 18), endpoint=False)
            pts = np.c_[sx * NX + (NR + 0.001) * np.cos(a), np.full(len(a), y), NZ + (NR + 0.001) * np.sin(a)]
            out.append(G.tube(np.r_[pts, pts[:1]], 0.0035, 4, cap=False))
    return merge(*out)


def cabin_extra():
    hr, con = [], []
    for x in (-0.25, 0.25):
        z0 = deck_z(x, 0.0) + 0.012
        hr.append(K.cbox((x, -0.215, z0 + 0.365), (0.22, 0.07, 0.10), 0.035, G.rotm('X', math.radians(-15))))
    zc = deck_z(0, 0.1) + 0.012
    con.append(K.cbox((0, 0.12, zc + 0.08), (0.10, 0.46, 0.16), 0.03))
    return merge(*hr), merge(*con)


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('bubble_car', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
up_, lo_ = UP_, LO_
put('hull_top', up_, 'paint_body', sharp=30); put('hull_under', lo_, 'mech_underside', 'chassis', sharp=30)
put('equator_band', equator_band(), 'chrome')
put('canopy_glass', canopy(), 'glass', sharp=40); put('canopy_rim', canopy_rim(), 'chrome')
fl_, se_, sc_, st_ = cabin()
put('cabin_floor', fl_, 'mech_interior', sharp=40); put('seats', se_, 'mech_seat_vinyl', sharp=40)
put('dash_screen', sc_, 'mech_gauge_screen', sharp=40); put('steering', st_, 'chrome')
put('dorsal_fin', dorsal_fin(), 'accent_red', sharp=30)
pd_, lp_, gl_, sp_ = nacelles()
put('nacelles', pd_, 'paint_body', sharp=35); put('nozzle_lips', lp_, 'chrome'); put('lamp_thrusters', gl_, 'lamp_thruster')
put('nacelle_stripes', sp_, 'accent_red')
hh_, hg_ = hover_pads(); put('hover_pad_housings', hh_, 'chrome', 'chassis'); put('lamp_hover_pads', hg_, 'lamp_hover_glow', 'chassis')
for k, vfs in lamps().items():
    for VF in vfs: put(k.replace('lamp_drive', 'lamp_head'), VF, DRV[k])
put('lamp_tail', tail_bar(), 'light_tail')
put('antenna', antenna(), 'chrome')
put('nose_bumper', nose_bumper(), 'chrome')
put('panel_gaps', panel_gaps(), 'mech_seam')
lw_, ls_ = rear_louvres(); put('louvre_wells', lw_, 'mech_vent_black', sharp=40); put('louvre_slats', ls_, 'chrome', sharp=40)
put('side_spears', spears(), 'chrome'); put('lamp_drl', drl_arc(), 'light_drl'); put('lamp_side_amber', markers(), 'lamp_amber_marker')
ft_, bc_ = fin_trim(); put('fin_trim', ft_, 'chrome'); put('lamp_fin_beacon', bc_, 'light_tail')
put('nacelle_rings', nacelle_rings(), 'mech_seam')
hr_, co_ = cabin_extra(); put('seat_headrests', hr_, 'mech_seat_vinyl', sharp=40); put('console', co_, 'mech_interior', sharp=40)

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

for nm, loc, about in (('mount_gun_front', (0.0, 1.45, deck_z(0, 1.45) + 0.01), 'nose deck ahead of the bubble: gun accessory'),
                       ('mount_missiles_rear', (0.0, -0.80, deck_z(0, -0.80) + 0.01), 'rear deck ahead of the fin: missile accessory'),
                       ('rider_seat', (-0.25, 0.05, deck_z(-0.25, 0) + 0.15), 'driver hip point, left seat'),
                       ('thrust_l', (-NX, NY1 - 0.04, NZ), 'left nozzle'), ('thrust_r', (NX, NY1 - 0.04, NZ), 'right nozzle')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
_ob = {o.name: o for o in SC.objects if o.type == 'MESH'}   # seats and headrests stay under the canopy (release review 2026-11-29: they poked through)
print('tucked under the canopy:', D.tuck_under([_ob[k] for k in ('seats', 'seat_headrests') if k in _ob], _ob['canopy_glass'], 0.02))
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'canopy_glass': 0.98, 'dash_screen': 1.0, 'equator_band': 0.95}, samples=32)
SC['birco'] = json.dumps({'vehicle': 'bubble_car', 'blueprint': 'bubble_g2', 'base': 'hover saucer',
                          'method': 'analytic saucer hull + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
