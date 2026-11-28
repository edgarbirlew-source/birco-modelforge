# Reusable mid-engine sports coupe base + Endurance Racer (GT40-style) spec, built the hot rod / police / monster way:
# clean analytic surfaces sampled densely (no scan noise, no photo pixels), one continuous body skin with the fenders,
# hood valley and cabin rising out of it, real separate parts (glass with a see-through interior, lamps from the shared
# lamp kit, recessed chin intake, Kamm-tail grille, exhausts, mirrors, centre-lock wheels) and a vector Gulf-style livery
# (blue paint, orange stripe and chin, number roundels) laid on the skin. Ambient occlusion baked to vertex colour.
#
# Size (rule R1, spec wins): Edgar-accepted GT40 numbers L 164.5 in, W 70 in, H 40.5 in, WB 95 in, track 57.5 / 58.5 in
# (fixtures/gt40/accepted_dimensions.json, locked rules). Shape is drawn to the GT40 test photos (look only, never sizes).
# No makers' marks: no Gulf or Ford logos, no tyre lettering.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), the frame the game uses.
# usage: python3 sports_g1.py out.glb [--q=1.0] [--noao] [--spec spec.json]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan')); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
import lampkit as LK
from mfgeom import P, loft, lathe, xf, rotm, tube, rbox, merge, mirror_x, both, obj, mat, patch

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
Q = 1.0
for a in ARGS:
    if a.startswith('--q='): Q = float(a[4:])
QB = Q
for a in ARGS:
    if a.startswith('--qbody='): QB = float(a[8:])

IN = 0.0254
# ------------------------------------------------------------------ SPEC (metres)
WB = 95.0 * IN; TF, TR = 57.5 * IN, 58.5 * IN
SPEC = dict(
    name='endurance_racer',
    nose=2.125, tail=-2.008,                       # overall 4.18 m = 164.5 in with the round nose cap (+5 cm) and exhaust tips
    wheel_front=(TF / 2, WB / 2, 0.320), wheel_rear=(TR / 2, -WB / 2, 0.340),
    tyre_front=(0.320, 0.215), tyre_rear=(0.340, 0.265), rim_d=15 * IN,
    arch_front=0.362, arch_rear=0.382,
    # centre top of the lower body: nose, hood valley, cowl, cabin base, engine deck, Kamm tail
    ZT=[(2.19, 0.33), (2.15, 0.40), (2.08, 0.455), (1.95, 0.50), (1.70, 0.545), (1.40, 0.585), (1.10, 0.615), (0.90, 0.640),
        (0.70, 0.660), (0.30, 0.672), (-0.30, 0.676), (-0.70, 0.684), (-1.10, 0.700), (-1.50, 0.715), (-1.80, 0.728),
        (-1.98, 0.738), (-2.03, 0.73)],
    ZB=[(2.19, 0.27), (2.15, 0.21), (2.05, 0.165), (1.85, 0.140), (1.40, 0.128), (0.0, 0.120), (-1.40, 0.135), (-1.70, 0.20),
        (-1.90, 0.30), (-1.98, 0.36), (-2.03, 0.40)],
    HW=[(2.19, 0.50), (2.15, 0.62), (2.08, 0.72), (1.95, 0.795), (1.75, 0.845), (1.45, 0.866), (1.10, 0.868), (0.80, 0.858),
        (0.40, 0.848), (0.0, 0.850), (-0.40, 0.862), (-0.80, 0.880), (-1.20, 0.889), (-1.60, 0.887), (-1.90, 0.878),
        (-2.03, 0.868)],
    # fender crowns above the section top (front fenders over the hood valley, rear haunches over the deck)
    FB=[(2.19, 0.05), (2.12, 0.120), (2.00, 0.175), (1.70, 0.215), (1.40, 0.222), (1.10, 0.200), (0.90, 0.130), (0.70, 0.050),
        (0.50, 0.0), (-0.30, 0.0), (-0.55, 0.040), (-0.85, 0.105), (-1.20, 0.135), (-1.60, 0.130), (-1.90, 0.110), (-2.03, 0.095)],
    UC=[(2.2, 0.70), (0.5, 0.74), (-0.5, 0.80), (-2.1, 0.80)],      # crown position across the half width
    # greenhouse height above its base: raked wrap windshield, short roof, fastback down to the engine deck
    HC=[(1.10, 0.0), (0.92, 0.0), (0.88, 0.004), (0.82, 0.026), (0.72, 0.075), (0.58, 0.150), (0.44, 0.222), (0.30, 0.282),
        (0.16, 0.322), (0.02, 0.343), (-0.30, 0.350), (-0.48, 0.338), (-0.66, 0.300), (-0.86, 0.240), (-1.10, 0.175),
        (-1.35, 0.115), (-1.60, 0.062), (-1.80, 0.025), (-1.92, 0.006), (-1.96, 0.0), (-2.2, 0.0)],
    gh_inset=0.13, tumble=0.34, roof_full=0.352,
    NT=3.6, NB=4.5, ZC=0.42,
    door=(0.80, -0.47),
    exhaust_in=0.205,                # tips stand 2 cm proud of the Kamm tail
    side_glass_end=-0.50,            # door glass only, black pillar at the door's rear edge, body-colour sail panel behind (game look)
    paint=(118, 186, 226),           # powder blue (paint shop recolours it)
    orange=(244, 123, 32),           # stripe and chin: livery (the colour pickers leave *livery* alone)
    number='6',
)
KIT = 'supercar' if '--kit=supercar' in ARGS else 'gt40'
# Cross Country Chaos Supercar (02_supercar): Kathy's design renderings (a sharp Lambo-style mid-engine car, no marks).
# Footprint, roof line and wheel centres measured from the game's current file (ccc_supercar_v8.glb, AI scan of the same
# renderings, 2026-11-23): L 4.60, W 2.10 body, roof 1.217, wheels front (0.874, 1.27, r 0.40) rear (0.876, -1.437, r 0.39).
SUPERCAR = dict(
    name='supercar', nose=2.300, tail=-2.300,
    wheel_front=(0.875, 1.269, 0.400), wheel_rear=(0.876, -1.436, 0.392),
    tyre_front=(0.400, 0.320), tyre_rear=(0.392, 0.345), rim_d=21 * IN,
    arch_front=0.50, arch_rear=0.50, arch_sides=6, arch_sy=0.82,
    ZT=[(2.33, 0.27), (2.30, 0.36), (2.24, 0.45), (2.12, 0.54), (1.95, 0.625), (1.70, 0.715), (1.45, 0.790), (1.25, 0.835),
        (1.10, 0.858), (0.80, 0.868), (0.30, 0.876), (-0.30, 0.884), (-0.70, 0.900), (-1.10, 0.925), (-1.60, 0.935),
        (-2.00, 0.935), (-2.20, 0.925), (-2.29, 0.89), (-2.33, 0.84)],
    ZB=[(2.33, 0.20), (2.28, 0.13), (2.20, 0.108), (1.80, 0.105), (0.0, 0.100), (-1.80, 0.108), (-2.00, 0.150), (-2.15, 0.230),
        (-2.33, 0.300)],
    HW=[(2.33, 0.40), (2.30, 0.52), (2.22, 0.76), (2.10, 0.92), (1.95, 1.00), (1.75, 1.040), (1.30, 1.048), (0.90, 1.030),
        (0.40, 0.985), (-0.20, 0.982), (-0.60, 1.010), (-1.00, 1.045), (-1.80, 1.050), (-2.10, 1.035), (-2.26, 1.000), (-2.33, 0.96)],
    FB=[(2.33, 0.0), (2.10, 0.020), (1.80, 0.035), (1.40, 0.040), (1.10, 0.030), (0.90, 0.0), (-0.40, 0.0), (-0.70, 0.030),
        (-1.10, 0.060), (-1.60, 0.065), (-2.10, 0.050), (-2.33, 0.030)],
    UC=[(2.4, 0.80), (-2.4, 0.84)],
    HC=[(1.40, 0.0), (1.17, 0.0), (1.12, 0.006), (1.04, 0.040), (0.90, 0.105), (0.70, 0.190), (0.50, 0.258), (0.30, 0.302),
        (0.10, 0.330), (-0.10, 0.335), (-0.30, 0.328), (-0.50, 0.308), (-0.68, 0.272), (-0.86, 0.200), (-1.10, 0.135),
        (-1.40, 0.078), (-1.70, 0.035), (-1.92, 0.008), (-1.98, 0.0), (-2.4, 0.0)],
    gh_inset=0.20, tumble=0.42, roof_full=0.335,
    NT=4.2, NB=3.2, ZC=0.40,
    door=(0.98, -0.42),
    rear_glass=(-0.62, -0.84, 0.26),
    paint=(36, 84, 214),
    interior=dict(y_seat=-0.20, y_dash=0.80, z_dash=0.80, hw=0.80, y_front=1.00, y_rear=-0.62, x_seat=0.37),
)
if KIT == 'supercar': SPEC.update(SUPERCAR)
if '--spec' in ARGS: SPEC.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))
S = SPEC

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.55 if KIT == 'supercar' else 0.25, 0.32, coat=1.0)                  # clear coat over the paint (VG21)
mat('paint_livery_orange', S['orange'], 0.2, 0.32, coat=1.0)
mat('paint_livery_navy', (26, 40, 80), 0.1, 0.35, coat=1.0)          # thin pinstripe at the stripe and chin edges
mat('paint_livery_white', (236, 236, 232), 0.0, 0.35, coat=1.0)      # number roundels
mat('paint_livery_black', (22, 22, 24), 0.0, 0.35, coat=1.0)
mat('glass', (60, 70, 80), 0.0, 0.04)
G.MATS['glass'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.42
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('trim_surround_black', (44, 44, 46), 0.0, 0.45)
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('mech_intake_black', (42, 42, 44), 0.0, 0.7)
mat('mech_grille_back', (42, 42, 44), 0.0, 0.7)
mat('mech_mesh', (60, 62, 66), 0.6, 0.45)
mat('chrome', (235, 237, 240), 1.0, 0.1)
mat('polished_alu', (220, 222, 226), 1.0, 0.18)
mat('rubber_tyre', (42, 42, 43), 0.0, 0.88)
mat('wheel_centre_mag', (92, 94, 100), 0.6, 0.38)          # cast magnesium grey, as the game's Endurance Racer
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('chassis_mech', (44, 44, 46), 0.2, 0.55)
mat('interior_black', (44, 44, 46), 0.0, 0.8)
mat('interior_seat', (40, 40, 44), 0.0, 0.7)
mat('interior_alu', (150, 152, 156), 0.8, 0.4)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('mech_carbon', (44, 44, 48), 0.3, 0.32)
mat('wheel_black_satin', (44, 44, 48), 0.5, 0.38)
mat('brake_disc', (120, 122, 126), 0.9, 0.45)
mat('caliper_blue', (30, 80, 220), 0.1, 0.3)
mat('light_tail', (200, 16, 20), 0.0, 0.1, emit=(150, 8, 10))
LK.materials(master=False)       # see-through lenses by blended alpha (the game does not load transmission)
mat('lamp_head_cover', (235, 240, 245), 0.0, 0.03)
if KIT == 'supercar': G.MATS['lamp_head_lens'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.22
b_ = G.MATS['lamp_head_cover'].node_tree.nodes['Principled BSDF']; b_.inputs['Alpha'].default_value = 0.25
try: G.MATS['lamp_head_cover'].surface_render_method = 'BLENDED'
except Exception: pass

ZT, ZB, HW, HCp, FB, UC = P(S['ZT']), P(S['ZB']), P(S['HW']), P(S['HC']), P(S['FB']), P(S['UC'])
NT, NB = S['NT'], S['NB']
Y_WS0 = min(y for y, h in S['HC'] if h == 0 and y > 0)
Y_BL0 = max(y for y, h in S['HC'] if h == 0 and y < 0)


def hc(y):
    h = float(np.clip(HCp(y), 0.0, S['roof_full'] + 0.02)) if Y_BL0 < y < Y_WS0 else 0.0
    return h if h > 0.002 else 0.0


def low(y, t):
    """lower body section: superellipse plus the fender crowns on the top half; returns x, z"""
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    zc = zb + (zt - zb) * S['ZC']
    s, c = np.sin(t), np.cos(t)
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
    wtop, wbot = w - 0.05, w - 0.07
    ww = np.where(s >= 0, w + (wtop - w) * np.abs(s) ** 3, w + (wbot - w) * np.abs(s) ** 4)
    n = np.where(s >= 0, NT, NB)
    x = ww * np.sign(c) * np.abs(c) ** (2 / n)
    u = np.abs(x) / w
    fb = max(0.0, float(FB(y)))
    zs = zs + np.where(s >= 0, fb * np.exp(-((u - float(UC(y))) / 0.24) ** 2) * np.abs(s) ** 0.55, 0.0)
    return x, zs


def cut_t(y):
    xg = float(HW(y)) - S['gh_inset']
    t = np.linspace(0, math.pi / 2, 2000); x, _ = low(y, t)
    return float(np.interp(-xg, -x, t))


def upper(y, n_wall, n_cap):
    tc = cut_t(y); H = hc(y)
    td = np.linspace(tc, math.pi - tc, n_cap); xd, zd = low(y, td)
    x0, z0 = xd[0], zd[0]
    run = x0 * S['tumble'] * H / S['roof_full'] + 2.0 * H * max(0.0, 1 - H / 0.12) ** 2
    k = (x0 - run) / x0
    p0 = np.array([x0, z0]); p3 = np.array([x0 * k, z0 + H])
    d0 = np.array([xd[1] - xd[0], zd[1] - zd[0]]); d0 /= max(np.linalg.norm(d0), 1e-9)
    d3 = np.array([(xd[1] - xd[0]) * k, zd[1] - zd[0]]); d3 /= max(np.linalg.norm(d3), 1e-9)
    a = min(0.04, 0.45 * math.hypot(H, run))
    p1 = p0 + d0 * a; p2 = p3 - d3 * a
    s = np.linspace(0, 1, n_wall)[:, None]
    wr = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
    # the cap keeps the section's crowns only at the low greenhouse ends; on the roof it is a plain crowned arc
    cap = np.c_[xd * k, zd + H]
    return dict(wall=wr, cap=cap, H=H, k=k, tc=tc)


def body_section(y, nc):
    tc = cut_t(y); M = nc // 2; nl = nc - M
    tl = np.linspace(math.pi - tc, 2 * math.pi + tc, nl, endpoint=False)
    xl, zl = low(y, tl)
    u = upper(y, 60, 400); wr = u['wall']; wl = wr[::-1] * [-1, 1]
    poly = np.r_[wr, u['cap'][1:-1], wl]
    keep = np.r_[True, np.linalg.norm(np.diff(poly, axis=0), axis=1) > 1e-5]; poly = poly[keep]
    seg = np.diff(poly, axis=0); sl = np.linalg.norm(seg, axis=1)
    cr = seg[:-1, 0] * seg[1:, 1] - seg[:-1, 1] * seg[1:, 0]
    ang = np.r_[0, np.abs(np.arctan2(cr, np.sum(seg[:-1] * seg[1:], axis=1)))]
    L = np.r_[0, np.cumsum(sl + 0.20 * min(1.0, u["H"] / 0.12) * ang)]
    q = np.linspace(0, L[-1], M + 2)[1:-1]
    xu = np.interp(q, L, poly[:, 0]); zu = np.interp(q, L, poly[:, 1])
    xs = np.r_[xu, xl]; zs = np.r_[zu, zl]
    return np.c_[xs, np.full(len(xs), y), zs]


def stations():
    n0, n1 = S['nose'], S['tail']
    parts = [np.linspace(n1, n1 + 0.20, int(14 * QB)), np.linspace(n1 + 0.20, Y_BL0 - 0.05, int(26 * QB)),
             np.linspace(Y_BL0 - 0.05, -0.40, int(52 * QB)), np.linspace(-0.40, 0.10, int(20 * QB)),
             np.linspace(0.10, Y_WS0 + 0.06, int(46 * QB)), np.linspace(Y_WS0 + 0.06, n0 - 0.18, int(56 * QB)),
             np.linspace(n0 - 0.18, n0, int(22 * QB)),
             np.linspace(Y_BL0 + 0.02, Y_BL0 + 0.30, 30), np.linspace(Y_WS0 - 0.30, Y_WS0 - 0.02, 30)]
    return np.unique(np.round(np.concatenate(parts), 5))


RING_N = None
def build_body():
    global RING_N
    nc = int(200 * QB) // 4 * 4; RING_N = nc
    ys = stations(); rings = [body_section(y, nc) for y in ys]
    def close(r, dy, ks):
        c = r.mean(0); return [c + (r - c) * kk + [0, dy * (1 - kk) ** 0.6, 0] for kk in ks]
    tail = close(rings[0], -0.016, (0.985, 0.955, 0.90, 0.75, 0.50, 0.25, 0.06))      # Kamm tail: crisp 1-2 cm turn-over
    nose = close(rings[-1], 0.05, (0.96, 0.88, 0.76, 0.60, 0.40, 0.20, 0.06))        # round nose
    rings = tail[::-1] + rings + nose
    V, F = loft(rings, cap0=True, cap1=True)
    return np.asarray(V), F, rings


# ------------------------------------------------------------------ surface helpers (as the sedan base)
def surf_normals(Gr):
    du = np.gradient(Gr, axis=1); dv = np.gradient(Gr, axis=0)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    return n


def orient(n, Gr, out):
    o = out(Gr); s = np.sign(np.sum(n * o, axis=2, keepdims=True)); s[s == 0] = 1
    return n * s


def side_glass_grid(y0, y1, s0, s1, nr, nc, side=1):
    rows = []
    for y in np.linspace(y0, y1, nr):
        w = upper(y, 400, 40)['wall']; L = np.linspace(0, 1, len(w))
        ss = np.linspace(s0, s1, nc)
        rows.append(np.c_[np.interp(ss, L, w[:, 0]) * side, np.full(nc, y), np.interp(ss, L, w[:, 1])])
    return np.array(rows)


def cap_grid(y0, y1, xin, nr, nc):
    rows = []
    for y in np.linspace(y0, y1, nr):
        c = upper(y, 40, 600)['cap']
        e = c[0, 0] - xin; xs = np.linspace(e, -e, nc)
        rows.append(np.c_[xs, np.full(nc, y), np.interp(-xs, -c[:, 0], c[:, 1])])
    return np.array(rows)


def laid(Gr, off, out, thick=0.0):
    n = orient(surf_normals(Gr), Gr, out)
    return patch(Gr + n * off, thick, n)


OUT_SIDE = lambda Gr: np.dstack([np.sign(Gr[..., 0]), np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2])])
OUT_UP = lambda Gr: np.dstack([np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2]), np.ones(Gr.shape[:2])])
OUT_SIDE_UP = lambda Gr: np.dstack([np.sign(Gr[..., 0]) * 0.7, np.zeros(Gr.shape[:2]), np.ones(Gr.shape[:2]) * 0.7])


def y_where_h(h, front=True):
    ys = np.linspace(0.0, Y_WS0, 3000) if front else np.linspace(Y_BL0, 0.0, 3000)
    hs = np.array([hc(y) for y in ys])
    return float(np.interp(h, hs[::-1], ys[::-1])) if front else float(np.interp(h, hs, ys))


def build_glass():
    """black surround and glass laid on the skin: wrap windshield, door glass, rear quarter glass, small rear window"""
    trim, glass = [], []
    yA = y_where_h(0.12, True); yC = max(y_where_h(0.12, False), S.get('side_glass_end', -0.98))
    d0, d1 = S['door']
    nr = max(8, int(36 * Q)); nc = max(6, int(12 * Q))
    for side in (1, -1):
        trim.append(laid(side_glass_grid(yA + 0.02, yC - 0.02, 0.04, 0.95, max(nr, 30), max(nc, 18), side), 0.0025, OUT_SIDE))   # fine grid: the frame left after the cut keeps its corners
        glass.append(laid(side_glass_grid(yA - 0.01, d1 + 0.03, 0.09, 0.90, nr, nc, side), 0.0045, OUT_SIDE))
        if yC < d1 - 0.12:                                   # rear quarter glass only when the opening runs past the door
            glass.append(laid(side_glass_grid(d1 - 0.05, yC + 0.03, 0.12, 0.86, max(6, nr // 3), nc, side), 0.0045, OUT_SIDE))
    yt = y_where_h(S['roof_full'] - 0.03, True); yb = y_where_h(0.010, True)
    trim.append(laid(cap_grid(yt + 0.03, yb - 0.005, 0.040, int(40 * Q), int(36 * Q)), 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt, yb + 0.02, 0.070, int(40 * Q), int(36 * Q)), 0.0045, OUT_UP))
    # small rear window, inset between the buttresses
    r0, r1, rx = S.get('rear_glass', (-0.50, -0.86, 0.20))
    trim.append(laid(cap_grid(r0, r1, rx, int(16 * Q) + 4, int(20 * Q) + 4), 0.0025, OUT_UP))
    glass.append(laid(cap_grid(r0 - 0.025, r1 + 0.025, rx + 0.03, int(16 * Q) + 4, int(20 * Q) + 4), 0.0045, OUT_UP))
    return merge(*trim), merge(*glass), (yA, yC)


# ------------------------------------------------------------------ ray helpers
BVH = None
def hit(p, d):
    loc, nrm, _, _ = BVH.ray_cast(Vector(tuple(map(float, p))), Vector(tuple(map(float, d))))
    if loc is None: return None, None
    n = np.array(nrm); n = n if np.dot(n, d) < 0 else -n
    return np.array(loc), n


def masked_patch(f, us, vs, d, off, face_dir=None, min_dot=0.2):
    """grid of rays f(u, v) along d, laid off the surface; cells with a missed ray, or whose surface turns away from face_dir,
    are dropped (no stretched or floating triangles)"""
    nr, nc = len(vs), len(us); Gr = np.zeros((nr, nc, 3)); ok = np.zeros((nr, nc), bool)
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            p, n = hit(f(u, v), d)
            if p is None: continue
            if face_dir is not None and float(np.dot(n, face_dir)) < min_dot: continue
            o_ = off(i, j, nr, nc) if callable(off) else off
            Gr[i, j] = p + n * o_; ok[i, j] = True
    V = Gr.reshape(-1, 3); F = []
    for i in range(nr - 1):
        for j in range(nc - 1):
            a, b, c, e = i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j
            if ok[i, j] and ok[i, j + 1] and ok[i + 1, j + 1] and ok[i + 1, j]:
                F.append((a, b, c, e))
    used = sorted({k for f_ in F for k in f_}); remap = {k: i for i, k in enumerate(used)}
    V2 = V[used]; F2 = [tuple(remap[k] for k in f_) for f_ in F]
    # wind so the face normal points out along the ray's reverse
    if F2:
        a, b, c = V2[list(F2[0][:3])]
        nn = np.cross(b - a, c - a)
        if np.dot(nn, -np.asarray(d, float)) < 0: F2 = [tuple(reversed(f_)) for f_ in F2]
    return V2, F2


def surf_line(pts, d, off, r):
    path = []
    for p in pts:
        q, n = hit(p, d)
        if q is not None: path.append(q + n * off)
    path = np.array(path)
    k = np.ones(5) / 5
    if len(path) > 6:
        for c in range(3): path[2:-2, c] = np.convolve(path[:, c], k, 'valid')
    return tube(path, r, 4, cap=False)


def section_pt(y, s_frac, side):
    """point on the greenhouse wall at station y and wall fraction s_frac"""
    w = upper(y, 400, 40)['wall']; L = np.linspace(0, 1, len(w))
    return np.array([np.interp(s_frac, L, w[:, 0]) * side, y, np.interp(s_frac, L, w[:, 1])])


# ------------------------------------------------------------------ shut lines (all end on the window surround or another line)
def build_shut_lines(yA, yC):
    lines = []; r, off = 0.0026, 0.0012
    d0, d1 = S['door']
    zsill = 0.20
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        for y in (d0, d1):                     # door front (also the front clam's rear edge) and door rear, belt down to the sill
            zt = upper(y, 60, 60)['wall'][0, 1] + 0.012
            lines.append(surf_line([(X, y, z) for z in np.linspace(zt, zsill, 50)], d, off, r))
        lines.append(surf_line([(X, y, zsill) for y in np.linspace(d0, d1, 90)], d, off, r))     # door bottom
        if yA + 0.03 < d0 - 0.02:              # door front ahead of the side glass: run the line back along the belt to the surround
            ys_ = np.linspace(d0, yA + 0.03, 40)
            lines.append(surf_line([(X, y, upper(y, 60, 60)['wall'][0, 1] + 0.012) for y in ys_], d, off, r))
        # the door is cut into the roof: a line along the roof from the windshield surround to the rear, joined to the
        # side surround at both ends (the GT40's signature roof doors)
        xr = lambda y: upper(y, 40, 600)['cap'][0, 0] * 0.70
        ys = np.linspace(yA + 0.04, d1, 70)
        lines.append(surf_line([(s * xr(y), y, 3.0) for y in ys], (0, 0, -1), off, r))
        for y in (d1,):
            lines.append(surf_line([(s * x, y, 3.0) for x in np.linspace(xr(y), xr(y) / 0.70 * 1.0, 14)], (0, 0, -1), off, r))
    # front clam: across the cowl in front of the windshield, the two door-front lines close it at the sides
    yc = Y_WS0 + 0.035
    hw = float(HW(yc)) - 0.02
    lines.append(surf_line([(x, yc, 3.0) for x in np.linspace(-hw, hw, 120)], (0, 0, -1), off, r))
    # rear clam: across the roof behind the doors (joins the two roof door lines)
    xr0 = upper(d1, 40, 600)['cap'][0, 0] * 0.70
    lines.append(surf_line([(x, d1, 3.0) for x in np.linspace(-xr0, xr0, 60)], (0, 0, -1), off, r))
    return merge(*lines)


def build_mirrors():
    """small bullet mirrors on the door tops, foot pads sunk into the skin"""
    parts = []
    y_m = S['door'][0] - 0.12
    for s in (1, -1):
        z = upper(y_m, 60, 60)['wall'][0, 1] - 0.02
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        foot = rbox((0, 0, 0), (0.025, 0.07, 0.04), 0.01, 4); foot = (foot[0] + p + n * 0.006, foot[1])
        hc_ = p + n * 0.06 + [0, -0.01, 0.045]
        arm = tube([p + n * 0.010, p + n * 0.030 + [0, 0, 0.02], hc_ - n * 0.025], 0.012, 10)
        V, F = lathe([(0.0, 0.085), (0.020, 0.075), (0.038, 0.04), (0.046, 0.0), (0.046, -0.03), (0.0, -0.031)], 18, 'y')
        head = (V + hc_, F)
        gl = lathe([(0.0, -0.033), (0.040, -0.033), (0.040, -0.034), (0.0, -0.034)], 18, 'y'); gl = (gl[0] + hc_, gl[1])
        parts.append((s, [foot, arm, head], gl))
    return parts


# ------------------------------------------------------------------ front: headlamps under clear covers, chin intake, turn lamps
def kit_at(Pt, p, n, out, sink=0.0, rename=None):
    for k, vfs in Pt.items():
        kk = rename.get(k, k) if rename else k
        for vf in vfs: out.setdefault(kk, []).append(LK.place(vf, p - n * sink, n))


def dish(depth, wall=0.28, shape='rect'):
    """offset function for masked_patch: 0 at the rim, -depth over the floor, a steep wall in the outer `wall` fraction"""
    def f(i, j, nr, nc):
        u = 2 * j / (nc - 1) - 1; v = 2 * i / (nr - 1) - 1
        k = math.hypot(u, v) if shape == 'oval' else max(abs(u), abs(v))
        t = min(1.0, max(0.0, (1 - k) / wall))
        return -depth * (3 * t * t - 2 * t ** 3)
    return f


def rr_map(xc, zc, w, h, r, plane):
    """rounded-rect outline mapping (u, v) -> ray origin on a plane: plane(u, v) gives the 3-D origin"""
    def f(u, v):
        cx = min(max(u, xc - w / 2 + r), xc + w / 2 - r); cz = min(max(v, zc - h / 2 + r), zc + h / 2 - r); dx, dz = u - cx, v - cz
        L = math.hypot(dx, dz)
        if L > r: u, v = cx + dx * r / L, cz + dz * r / L
        return plane(u, v)
    return f


def recess(name_dish, name_lip, f, us, vs, d, depth, face_dir, out, min_dot=0.05, shape='rect', lip=0.006):
    """a real opening: a dished pocket pressed into the skin (the skin over it is cut away later) and a thin lip round its rim"""
    D = masked_patch(f, us, vs, d, dish(depth, shape=shape), face_dir, min_dot)
    out.setdefault(name_dish, []).append(D)
    rim = [f(us[0], v) for v in vs] + [f(u, vs[-1]) for u in us] + [f(us[-1], v) for v in vs[::-1]] + [f(u, vs[0]) for u in us[::-1]]
    path = []
    for q_ in rim:
        hp, hn = hit(q_, d)
        if hp is not None and (face_dir is None or float(np.dot(hn, face_dir)) >= min_dot): path.append(hp + hn * 0.0015)
    path = np.array(path)
    keep = np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-4]; path = path[keep]
    while len(path) > 3 and np.linalg.norm(path[-1] - path[0]) < 1e-4: path = path[:-1]      # a repeated first point makes a zero-length tube ring (NaN)
    RIMS.append((path, np.asarray(d, float)))
    if name_lip:
        out.setdefault(name_lip, []).append(tube(np.r_[path, path[:1]], lip, 6, cap=False))
    return D


CUTTERS = []      # pockets the skin is cut away over
RIMS = []         # their rim outlines on the skin (boolean cutters for a clean hole edge)


def lamp_pocket(cx, cz, R, rear, kind, out, nrm=None, lens_name=None):
    """a round lamp sitting in its own pocket in the skin (lens 2 cm below the surface, chrome lip round the pocket), so you look
    through the lens into the bucket and reflector, not onto paint"""
    d = (0, 1, 0) if rear else (0, -1, 0); fd = -np.asarray(d, float)
    y0 = -4.0 if rear else 4.0
    Rp = R * 1.18
    def f(u, v):
        k = math.hypot(u - cx, v - cz) / Rp
        if k > 1: u, v = cx + (u - cx) / k, cz + (v - cz) / k
        return (u, y0, v)
    us = np.linspace(cx - Rp, cx + Rp, int(10 * Q) + 7); vs = np.linspace(cz - Rp, cz + Rp, int(10 * Q) + 7)
    if rear: us = us[::-1]
    CUTTERS.append(recess('lamp_%s_pocket' % kind, 'lamp_%s_bezel' % kind, f, us, vs, d, 0.045, fd, out, min_dot=0.05, shape='oval', lip=0.0045))
    p, n = hit((cx, y0, cz), d)
    nn = fd if nrm is None else np.asarray(nrm, float) / np.linalg.norm(nrm)
    ren = {'lamp_drive_housing': 'lamp_%s_bucket' % kind, 'lamp_drive_rim': 'lamp_%s_bezel' % kind,
           'lamp_drive_reflector': 'lamp_%s_reflector' % kind, 'lamp_drive_bulb': 'lamp_%s_bulb' % kind,
           'lamp_drive': lens_name or 'lamp_%s' % kind}
    kit_at(LK.round_lamp(R, depth=0.05, q=Q), p, nn, out, sink=0.022, rename=ren)



def build_front():
    out = {}
    FRONT = lambda u, v: (u, 4.0, v)
    for s in (1, -1):
        # headlamp: round lamp in a pocket in the fender front, a clear cover over the pocket
        xh, zh = s * 0.60, 0.555
        us = np.linspace(xh - 0.13, xh + 0.13, int(18 * Q) + 8); vs = np.linspace(zh - 0.095, zh + 0.085, int(12 * Q) + 7)
        def fc(u, v, xh=xh, zh=zh):
            du, dv = (u - xh) / 0.13, (v - zh) / 0.09
            k = math.hypot(du, dv)
            if k > 1: u, v = xh + (u - xh) / k, zh + (v - zh) / k
            return (u, 4.0, v)
        CUTTERS.append(recess('lamp_head_scoop', 'lamp_head_rim', fc, us, vs, (0, -1, 0), 0.075, np.array([0, 1.0, 0]), out, shape='oval', lip=0.004))
        out.setdefault('lamp_head_cover', []).append(masked_patch(fc, us, vs, (0, -1, 0), 0.010, np.array([0, 1.0, 0]), 0.05))
        p, n = hit((xh, 4.0, zh - 0.005), (0, -1, 0))
        nf = np.array([0.12 * s, 1.0, 0.05]); nf /= np.linalg.norm(nf)
        kit_at(LK.round_lamp(0.080, depth=0.06, q=Q), p, nf, out, sink=0.028,
               rename={'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
                       'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'})
        # amber turn lamp low on the fender front
        lamp_pocket(s * 0.70, 0.37, 0.036, False, 'turn', out, nrm=(0.35 * s, 1.0, 0.0))
        # brake-cooling intakes either side of the mouth
        f2 = rr_map(s * 0.50, 0.285, 0.11, 0.085, 0.03, FRONT)
        CUTTERS.append(recess('grille_side', 'grille_surround_side', f2, np.linspace(s * 0.50 - 0.055, s * 0.50 + 0.055, 10),
                              np.linspace(0.285 - 0.0425, 0.285 + 0.0425, 8), (0, -1, 0), 0.06, np.array([0, 1.0, 0]), out))
    # the mouth: a wide rounded opening in the chin, dark pocket 7.5 cm deep, three splitter bars standing in it
    W_, H_, Z_ = 0.70, 0.15, 0.295
    f = rr_map(0.0, Z_, W_, H_, 0.06, FRONT)
    us = np.linspace(-W_ / 2, W_ / 2, int(30 * Q) + 10); vs = np.linspace(Z_ - H_ / 2, Z_ + H_ / 2, int(8 * Q) + 7)
    CUTTERS.append(recess('grille', 'grille_surround', f, us, vs, (0, -1, 0), 0.075, np.array([0, 1.0, 0]), out, lip=0.007))
    bars = []
    for x in (-0.175, 0.0, 0.175):
        p, n = hit((x, 4.0, Z_), (0, -1, 0))
        bars.append(rbox((x, p[1] - 0.04, Z_), (0.014, 0.07, H_ - 0.01), 0.004, 2))
    mesh_ = []
    p, n = hit((0.0, 4.0, Z_), (0, -1, 0))
    for z in np.linspace(Z_ - H_ / 2 + 0.02, Z_ + H_ / 2 - 0.02, 6):
        mesh_.append(rbox((0, p[1] - 0.062, z), (W_ - 0.06, 0.006, 0.004), 0.001, 1))
    out.setdefault('grille_bars', []).append(merge(*bars, *mesh_))
    p, n = hit((0.0, 4.0, 0.215), (0, -1, 0))
    out.setdefault('front_splitter', []).append(rbox((0, p[1] - 0.04, 0.165), (1.20, 0.10, 0.016), 0.006, 3))
    return out


# ------------------------------------------------------------------ rear: Kamm tail panel, round lamps, exhausts
def build_rear():
    out = {}
    yT = S['tail']
    REAR = lambda u, v: (u, -4.0, v)
    for s in (1, -1):
        lamp_pocket(s * 0.655, 0.595, 0.070, True, 'tail', out)
        lamp_pocket(s * 0.465, 0.595, 0.050, True, 'turn_rear', out, lens_name='lamp_turn_rear')
    # Kamm tail mesh panel between and under the lamps, set back 6.5 cm
    W_, H_, Z_ = 0.66, 0.15, 0.445
    f = rr_map(0.0, Z_, W_, H_, 0.03, REAR)
    us = np.linspace(-W_ / 2, W_ / 2, int(30 * Q) + 10)[::-1]; vs = np.linspace(Z_ - H_ / 2, Z_ + H_ / 2, int(8 * Q) + 7)
    CUTTERS.append(recess('tail_grille', 'tail_grille_surround', f, us, vs, (0, 1, 0), 0.065, np.array([0, -1.0, 0]), out))
    p, n = hit((0.0, -4.0, Z_), (0, 1, 0))
    bars = [rbox((0, p[1] + 0.058, z), (W_ - 0.04, 0.026, 0.005), 0.001, 1) for z in np.linspace(Z_ - H_ / 2 + 0.026, Z_ + H_ / 2 - 0.020, 8)]
    out.setdefault('tail_grille_bars', []).append(merge(*bars))
    ex = []
    for x in (-0.13, -0.045, 0.045, 0.13):
        V, F = lathe([(0.0, 0.0), (0.030, 0.0), (0.030, 0.22), (0.027, 0.225), (0.024, 0.22), (0.024, 0.01), (0.0, 0.01)], 18)
        ex.append((xf(V, rotm('Z', math.pi), (x, yT + S.get('exhaust_in', 0.18), 0.30)), F))
    out['exhaust'] = [merge(*ex)]
    return out


# ------------------------------------------------------------------ body-side details: rear-quarter scoops, hood vents
def build_scoops():
    out = {}
    for s in (1, -1):
        y0, y1, z0, z1 = -0.58, -0.82, 0.43, 0.56
        us = np.linspace(y0, y1, int(14 * Q) + 6); vs = np.linspace(z0, z1, int(8 * Q) + 6)
        def f(u, v, s=s):
            k = (u - y0) / (y1 - y0); zz = z0 + (v - z0) * (1 - 0.40 * k) + 0.03 * k
            return (3.0 * s, u, zz)
        CUTTERS.append(recess('intakes', 'intake_lips', f, us, vs, (-s, 0, 0), 0.05, np.array([s, 0, 0.0]), out, min_dot=0.2, lip=0.004))
    for s in (1, -1):
        us = np.linspace(s * 0.10, s * 0.27, int(8 * Q) + 6); vs = np.linspace(1.55, 1.70, int(6 * Q) + 6)
        CUTTERS.append(recess('intakes', 'intake_lips', lambda u, v: (u, v, 3.0), us, vs, (0, 0, -1), 0.03, np.array([0, 0, 1.0]), out,
                              min_dot=0.2, lip=0.003))
    return out


# ------------------------------------------------------------------ livery (vector, laid on the skin)
LIV = 0.0022


def stripe_half(y):
    return 0.150 if y > Y_WS0 else 0.135


def build_stripe():
    """orange centre stripe nose to tail (not over the glass), navy pinstripes along both edges"""
    orange, navy = [], []
    segs = [(S['nose'] - 0.06, Y_WS0 + 0.03), (y_where_h(S['roof_full'] - 0.03, True) + 0.04, -0.50), (-0.87, S['tail'] + 0.005)]
    for y0, y1 in segs:
        ny = max(8, int(abs(y0 - y1) * 60 * Q))
        ys = np.linspace(y0, y1, ny)
        hw = stripe_half((y0 + y1) / 2)
        orange.append(masked_patch(lambda u, v: (u, v, 3.0), np.linspace(-hw, hw, int(10 * Q) + 4), ys, (0, 0, -1), LIV, np.array([0, 0, 1.0]), 0.15))
        for s in (1, -1):
            navy.append(masked_patch(lambda u, v: (u, v, 3.0), np.linspace(s * hw, s * (hw + 0.012), 2), ys, (0, 0, -1), LIV + 0.0004,
                                     np.array([0, 0, 1.0]), 0.15))
    return merge(*orange), merge(*navy)


def chin_z(x):
    """top edge of the orange chin, seen from the front: dips under the headlamps, rises into the stripe at the centre"""
    a = abs(x)
    return 0.43 + 0.05 * math.exp(-(a / 0.16) ** 2) - 0.03 * min(1.0, a / 0.6) ** 2


def build_chin():
    """orange lower nose (wraps round the nose to the front arches), navy pinstripe on its top edge"""
    orange, navy = [], []
    nx = int(130 * Q) + 12; nz = int(40 * Q) + 6
    us = np.linspace(-0.88, 0.88, nx); vs = np.linspace(0.0, 1.0, nz)
    def f(u, v):
        return (u, 4.0, 0.12 + (chin_z(u) - 0.12) * v)
    orange.append(masked_patch(f, us, vs, (0, -1, 0), LIV, np.array([0, 1.0, 0]), 0.12))
    def g(u, v):
        return (u, 4.0, chin_z(u) + 0.010 * v)
    navy.append(masked_patch(g, us, np.linspace(0, 1, 2), (0, -1, 0), LIV + 0.0004, np.array([0, 1.0, 0]), 0.12))
    # side wrap of the chin ahead of the front wheels
    for s in (1, -1):
        ys = np.linspace(S['wheel_front'][1] + S['arch_front'] + 0.02, S['nose'] - 0.05, int(20 * Q) + 4)
        zt = lambda y: chin_z(0.86) + (0.0 if y < 1.9 else 0.0)
        orange.append(masked_patch(lambda u, v, s=s: (3.0 * s, u, 0.14 + (zt(u) - 0.14) * v), ys, np.linspace(0, 1, 8), (-s, 0, 0), LIV,
                                   np.array([s, 0, 0.0]), 0.3))
        navy.append(masked_patch(lambda u, v, s=s: (3.0 * s, u, zt(u) + 0.010 * v), ys, np.linspace(0, 1, 2), (-s, 0, 0), LIV + 0.0004,
                                 np.array([s, 0, 0.0]), 0.3))
    return merge(*orange), merge(*navy)


FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def text_outline(txt, size):
    cu = bpy.data.curves.new('t_' + txt, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.resolution_u = 3; cu.fill_mode = 'BOTH'
    o = bpy.data.objects.new('t_' + txt, cu); G.COLL.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); F = [tuple(t.vertices) for t in me.loop_triangles]
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return V, F


def disc(r, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.r_[[[0.0, 0.0, 0.0]], np.c_[r * np.cos(a), r * np.sin(a), np.zeros(n)]]
    return V, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]


def fit_h(VF, height):
    V, F = VF; V = np.asarray(V, float).copy()
    c = (V.min(0) + V.max(0)) / 2; k = height / (V[:, 1].max() - V[:, 1].min())
    V[:, :2] = (V[:, :2] - c[:2]) * k; return V, F


def on_side(VF, s, yc, zc, off):
    V, F = VF; out = []
    for u, v, _ in V:
        p, n = hit((3.0 * s, yc + s * u, zc + v), (-s, 0, 0)); out.append(p + n * off)
    F = F if s > 0 else [tuple(reversed(f)) for f in F]
    return np.array(out), F


def on_top(VF, xc, yc, off, rot=0.0):
    V, F = VF; out = []
    for u, v, _ in V:
        uu = u * math.cos(rot) - v * math.sin(rot); vv = u * math.sin(rot) + v * math.cos(rot)
        p, n = hit((xc + uu, yc + vv, 3.0), (0, 0, -1)); out.append(p + n * off)
    return np.array(out), F


def build_roundels():
    """white number roundels on both doors and the front lid, black number (no sponsor marks)"""
    white, black = [], []
    d0, d1 = S['door']; yc = (d0 + d1) / 2 + 0.02; zc = 0.43
    num = fit_h(text_outline(S['number'], 0.3), 0.27)
    for s in (1, -1):
        white.append(on_side(disc(0.19, int(48 * Q) + 16), s, yc, zc, LIV + 0.0008))
        black.append(on_side(num, s, yc, zc, LIV + 0.0016))
    # front lid roundel, read from the front of the car (nose up the page)
    white.append(on_top(disc(0.13, int(40 * Q) + 16), 0.0, 1.30, LIV + 0.0008))
    nv = fit_h(text_outline(S['number'], 0.2), 0.17); nv = (nv[0] @ np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]]), nv[1])
    black.append(on_top(fit_h(text_outline(S['number'], 0.2), 0.17), 0.0, 1.30, LIV + 0.0016, rot=math.pi))
    return merge(*white), merge(*black)


# ------------------------------------------------------------------ interior (seen through the glass)
def build_interior():
    I = dict(y_seat=-0.30, y_dash=0.56, z_dash=0.56, hw=0.66, y_front=0.72, y_rear=-0.72, x_seat=0.33, drive=1)
    I.update(S.get('interior', {}))
    ys, yd, zd, hw, yf, yr, xs = I['y_seat'], I['y_dash'], I['z_dash'], I['hw'], I['y_front'], I['y_rear'], I['x_seat']
    dr = 1 if KIT == 'gt40' else -1            # GT40 race cars right-hand drive, the supercar left-hand drive
    yc = (yf + yr) / 2; L = yf - yr
    tub, seats, dash, alu = [], [], [], []
    tub.append(rbox((0, yc, 0.155), (2 * hw - 0.02, L, 0.02), 0.005, 2))
    for s in (1, -1):
        tub.append(rbox((s * hw, yc, 0.30), (0.10, L - 0.1, 0.30), 0.03, 3))
    tub.append(rbox((0, yr, 0.45), (2 * hw - 0.02, 0.03, 0.60), 0.01, 2))
    tub.append(rbox((0, yf, 0.40), (2 * hw - 0.02, 0.03, 0.50), 0.01, 2))
    tub.append(rbox((0, yc, 0.30), (0.22, L - 0.1, 0.26), 0.04, 3))
    for s in (1, -1):
        x = s * xs
        seats.append(rbox((x, ys, 0.22), (0.42, 0.46, 0.10), 0.04, 4))
        b = rbox((0, 0, 0), (0.44, 0.08, 0.56), 0.04, 4)
        seats.append((xf(b[0], rotm('X', -0.42), (x, ys - 0.26, 0.46)), b[1]))
        seats.append(rbox((x + 0.20, ys - 0.03, 0.27), (0.04, 0.42, 0.12), 0.015, 3))
        seats.append(rbox((x - 0.20, ys - 0.03, 0.27), (0.04, 0.42, 0.12), 0.015, 3))
    dash.append(rbox((0, yd, zd), (2 * hw - 0.04, 0.30, 0.10), 0.03, 4))
    dash.append(rbox((0, yd - 0.10, zd - 0.09), (2 * hw - 0.12, 0.06, 0.16), 0.02, 3))
    cx, cy, cz = dr * xs, yd - 0.26, zd - 0.08
    a = np.linspace(0, 2 * np.pi, 28)
    ring = np.c_[cx + 0.17 * np.cos(a), np.full(len(a), cy), cz + 0.17 * np.sin(a)]
    ring = (ring - [cx, cy, cz]) @ rotm('X', -0.35).T + [cx, cy, cz]
    alu.append(tube(ring, 0.012, 8, cap=False))
    alu.append(tube([(cx, cy, cz), (cx, cy + 0.22, cz + 0.07)], 0.018, 8))
    for k in range(3):
        an = math.pi / 2 + k * 2 * math.pi / 3
        pts = np.array([[cx, cy, cz], [cx + 0.16 * math.cos(an), cy, cz + 0.16 * math.sin(an)]])
        pts = (pts - [cx, cy, cz]) @ rotm('X', -0.35).T + [cx, cy, cz]
        alu.append(tube(pts, 0.008, 6))
    return merge(*tub), merge(*seats), merge(*dash), merge(*alu)


def build_under():
    parts = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        parts.append(tube([(-x + 0.08, y, z), (x - 0.08, y, z)], 0.032, 12))
        if KIT == 'supercar': parts += [tube([(s_ * (x - 0.12), y, z), (s_ * (x - 0.07), y, z)], 0.032, 12) for s_ in (1, -1)]
    return merge(*parts)


# ------------------------------------------------------------------ wheels: tyre, polished rim barrel, orange spoked centre, knock-off
def wheel(side, R, W):
    rr = S['rim_d'] / 2
    seg = max(24, int(56 * Q) // 2 * 2)
    prof = []
    for t in np.linspace(0, 1, 7):
        prof.append((rr + 0.012 + (R - 0.030 - rr - 0.012) * t, W / 2 * (0.86 + 0.12 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.030 + 0.030 * math.sin(a), W / 2 - 0.030 + 0.030 * math.cos(a)))
    gro = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(W / 2 - 0.030, -(W / 2 - 0.030), 14):
        prof.append((R - (0.006 if min(abs(x / W - g) for g in gro) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.030 + 0.030 * math.cos(a), -(W / 2 - 0.030) - 0.030 * math.sin(a)))
    for t in np.linspace(0, 1, 7)[1:]:
        prof.append((R - 0.030 - (R - 0.030 - rr - 0.012) * t, -W / 2 * (0.86 + 0.12 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.55
    barrel = lathe([(rr - 0.03, -W / 2 * 0.9), (rr + 0.010, -W / 2 * 0.88), (rr + 0.014, -W / 2 * 0.80), (rr - 0.006, -W / 2 * 0.72),
                    (rr - 0.006, W / 2 * 0.72), (rr + 0.016, W / 2 * 0.82), (rr + 0.014, W / 2 * 0.90), (rr - 0.004, W / 2 * 0.88),
                    (rr - 0.020, f + 0.012)], seg, 'x')
    # spoked centre: dish at the face, 8 spokes, hub
    dish = lathe([(rr - 0.020, f + 0.010), (rr - 0.04, f + 0.004), (0.085, f - 0.010), (0.070, f - 0.004), (0.0, f - 0.004)], seg, 'x')
    spokes = []
    for k in range(8):
        a = k * 2 * math.pi / 8
        V, F = rbox((0, 0, 0), (0.026, 0.028, rr - 0.10), 0.008, 3)
        V = V + [f + 0.006, 0, 0.055 + (rr - 0.10) / 2]
        spokes.append((xf(V, rotm('X', a)), F))
    hub = lathe([(0.0, f + 0.040), (0.040, f + 0.038), (0.062, f + 0.020), (0.070, f + 0.002), (0.0, f + 0.002)], 28, 'x')
    ears = []                                         # three-eared knock-off spinner
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        V, F = rbox((0, 0, 0), (0.024, 0.016, 0.09), 0.006, 3)
        V = V + [f + 0.050, 0, 0.045]
        ears.append((xf(V, rotm('X', a)), F))
    knock = merge(lathe([(0.0, f + 0.075), (0.026, f + 0.072), (0.032, f + 0.040), (0.0, f + 0.040)], 20, 'x'), *ears)
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x')
    parts = [tyre, barrel, merge(dish, *spokes), hub, knock, back]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


# ------------------------------------------------------------------ Supercar kit (Kathy's design): angular LED lamps, big intakes,
# side scoops, diffuser, wing, louvred engine cover, black multi-spoke wheels with calipers
def quad_map(c, plane):
    """bilinear map of (u, v) in [0, 1]^2 onto a quad c = [p00, p10, p11, p01] (2-D points), then plane(a, b) -> ray origin"""
    c = np.asarray(c, float)
    def f(u, v):
        q = (1 - u) * (1 - v) * c[0] + u * (1 - v) * c[1] + u * v * c[2] + (1 - u) * v * c[3]
        return plane(q[0], q[1])
    return f


def quad_recess(name, lip, c, plane, d, depth, fd, out, nu=14, nv=8, lipw=0.005, min_dot=0.05):
    f = quad_map(c, plane)
    return recess(name, lip, f, np.linspace(0, 1, max(4, int(nu * Q) + 4)), np.linspace(0, 1, max(4, int(nv * Q) + 4)), d, depth, fd, out,
                  min_dot=min_dot, lip=lipw)


def strip_on(f, pts_uv, d, off, r, out, key):
    """LED strip: a thin tube through (u, v) points of a quad map, laid `off` along the ray's reverse below the surface hit"""
    path = []
    for u, v in pts_uv:
        p, n = hit(f(u, v), d)
        if p is not None: path.append(p + n * off)
    if len(path) >= 2: out.setdefault(key, []).append(tube(np.array(path), r, 6))


def sc_front():
    out = {}
    FRONT = lambda a, b: (a, 4.0, b)
    d = (0, -1, 0); fd = np.array([0, 1.0, 0])
    for s in (1, -1):
        # headlamp: slim angled pocket along the fender's front edge, polished reflector floor, a Y of LED strips, see-through lens
        c = [(s * 0.50, 0.555), (s * 0.95, 0.615), (s * 0.97, 0.665), (s * 0.55, 0.625)]
        if s < 0: c = [c[1], c[0], c[3], c[2]]
        CUTTERS.append(quad_recess('lamp_head_reflector', 'lamp_head_bezel', c, FRONT, d, 0.045, fd, out, nu=18, nv=6, lipw=0.004))
        f = quad_map(c, FRONT)
        out.setdefault('lamp_head', []).append(masked_patch(f, np.linspace(0, 1, int(18 * Q) + 4), np.linspace(0, 1, int(6 * Q) + 4), d, -0.004, fd, 0.05))
        if s > 0: strip_on(f, [(0.06, 0.5), (0.55, 0.5), (0.94, 0.62)], d, -0.022, 0.006, out, 'lamp_head_bulb')
        else: strip_on(f, [(0.94, 0.5), (0.45, 0.5), (0.06, 0.62)], d, -0.022, 0.006, out, 'lamp_head_bulb')
        # the Y: a second LED leg dropping from the lamp into the intake's top corner
        c2 = [(s * 0.62, 0.48), (s * 0.70, 0.505), (s * 0.61, 0.585), (s * 0.55, 0.575)]
        if s < 0: c2 = [c2[1], c2[0], c2[3], c2[2]]
        CUTTERS.append(quad_recess('lamp_head_reflector', 'lamp_head_bezel', c2, FRONT, d, 0.042, fd, out, nu=6, nv=8, lipw=0.003))
        f2 = quad_map(c2, FRONT)
        out.setdefault('lamp_head', []).append(masked_patch(f2, np.linspace(0, 1, 8), np.linspace(0, 1, 9), d, -0.004, fd, 0.05))
        strip_on(f2, [(0.5, 0.08), (0.5, 0.92)], d, -0.020, 0.005, out, 'lamp_head_bulb')
        # big corner intake: a deep trapezoid with an argent fin and a mesh back
        ci = [(s * 0.42, 0.22), (s * 0.97, 0.24), (s * 0.95, 0.47), (s * 0.50, 0.40)]
        if s < 0: ci = [ci[1], ci[0], ci[3], ci[2]]
        CUTTERS.append(quad_recess('grille_side', 'grille_surround_side', ci, FRONT, d, 0.095, fd, out, nu=20, nv=10, lipw=0.006))
        fi = quad_map(ci, FRONT); bars = []
        for k in np.linspace(0.12, 0.88, 7):                   # mesh: diagonal slats in the pocket
            a_, _ = hit(fi(k, 0.05), d); b_, _ = hit(fi(k, 0.95), d)
            if a_ is not None and b_ is not None:
                bars.append(tube(np.array([a_ + [0, -0.07, 0], b_ + [0, -0.07, 0]]), 0.005, 4))
        a_, _ = hit(fi(0.55, 0.02), d); b_, _ = hit(fi(0.48, 0.98), d)        # vertical fin
        if a_ is not None and b_ is not None:
            m_ = (a_ + b_) / 2
            bars.append(rbox((m_[0], m_[1] - 0.035, m_[2]), (0.012, 0.07, abs(b_[2] - a_[2]) - 0.01), 0.003, 2))
        out.setdefault('grille_bars_side', []).append(merge(*bars))
    # centre intake under the nose: wide slot, horizontal argent bars set back
    cc = [(-0.36, 0.17), (0.36, 0.17), (0.32, 0.31), (-0.32, 0.31)]
    CUTTERS.append(quad_recess('grille', 'grille_surround', cc, FRONT, d, 0.085, fd, out, nu=24, nv=8, lipw=0.006))
    fc = quad_map(cc, FRONT); bars = []
    for v in (0.33, 0.66):
        a_, _ = hit(fc(0.04, v), d); b_, _ = hit(fc(0.96, v), d)
        if a_ is not None and b_ is not None: bars.append(tube(np.array([a_ + [0, -0.045, 0], b_ + [0, -0.045, 0]]), 0.006, 6))
    out.setdefault('grille_bars', []).append(merge(*bars))
    # front lid: two angled heat vents
    for s in (1, -1):
        cv = [(s * 0.22, 1.86), (s * 0.48, 1.80), (s * 0.52, 1.62), (s * 0.28, 1.66)]
        if s < 0: cv = [cv[1], cv[0], cv[3], cv[2]]
        CUTTERS.append(quad_recess('intakes', 'intake_lips', cv, lambda a, b: (a, b, 3.0), (0, 0, -1), 0.035, np.array([0, 0, 1.0]), out,
                                   nu=10, nv=6, lipw=0.003, min_dot=0.2))
    # splitter: carbon blade under the nose, wrapping to the corners
    p, n = hit((0.0, 4.0, 0.14), d)
    sp = [rbox((0, p[1] - 0.02, 0.098), (1.86, 0.16, 0.018), 0.006, 3)]
    for s in (1, -1): sp.append(rbox((s * 0.96, p[1] - 0.22, 0.112), (0.05, 0.30, 0.03), 0.01, 3))
    out.setdefault('splitter', []).append(merge(*sp))
    return out


def sc_side():
    out = {}
    d0, d1 = S['door']
    for s in (1, -1):
        SIDE = lambda a, b, s=s: (3.0 * s, a, b)
        # the big side scoop behind the door, feeding the engine: deep pocket, three fins
        cs = [(d1 + 0.02, 0.50), (-1.00, 0.56), (-0.96, 0.84), (d1 - 0.06, 0.70)]
        CUTTERS.append(quad_recess('intakes', 'intake_lips', cs, SIDE, (-s, 0, 0), 0.11, np.array([s, 0, 0.0]), out, nu=16, nv=10,
                                   lipw=0.005, min_dot=0.15))
        f = quad_map(cs, SIDE); fins = []
        for u in (0.3, 0.55, 0.8):
            a_, _ = hit(f(u, 0.05), (-s, 0, 0)); b_, _ = hit(f(u - 0.08, 0.95), (-s, 0, 0))
            if a_ is not None and b_ is not None:
                fins.append(tube(np.array([a_ - [s * 0.04, 0, 0], b_ - [s * 0.04, 0, 0]]), 0.010, 4))
        out.setdefault('intake_fins', []).append(merge(*fins))
        # carbon side skirt from arch to arch, standing 1.5 cm proud
        y0 = S['wheel_front'][1] - S['arch_front'] - 0.02; y1 = S['wheel_rear'][1] + S['arch_rear'] + 0.02
        Gr = []
        for y in np.linspace(y0, y1, int(30 * Q) + 6):
            row = []
            for z in (0.105, 0.14, 0.19):
                p, n = hit((3.0 * s, y, z), (-s, 0, 0)); row.append(p + n * 0.015 if p is not None else np.array([s * 1.0, y, z]))
            Gr.append(row)
        Gr = np.array(Gr); n_ = np.zeros_like(Gr); n_[..., 0] = s
        V, F = patch(Gr, 0.02, n_)
        if s < 0: F = [tuple(reversed(f_)) for f_ in F]
        out.setdefault('side_skirt', []).append((V, F))
    return out


def sc_rear():
    out = {}
    REAR = lambda a, b: (a, -4.0, b)
    d = (0, 1, 0); fd = np.array([0, -1.0, 0])
    for s in (1, -1):
        # tail lamp: a long thin bar along the tail's top edge with an LED strip, deep enough to see into
        c = [(s * 0.32, 0.835), (s * 0.97, 0.80), (s * 0.96, 0.86), (s * 0.30, 0.875)]
        if s > 0: c = [c[1], c[0], c[3], c[2]]
        CUTTERS.append(quad_recess('lamp_tail_reflector', 'lamp_tail_bezel', c, REAR, d, 0.032, fd, out, nu=20, nv=5, lipw=0.004))
        f = quad_map(c, REAR)
        out.setdefault('lamp_tail', []).append(masked_patch(f, np.linspace(0, 1, int(20 * Q) + 4), np.linspace(0, 1, 6), d, -0.003, fd, 0.05))
        strip_on(f, [(0.04, 0.5), (0.96, 0.5)], d, -0.016, 0.006, out, 'lamp_tail_bulb')
    # rear fascia: one big black mesh opening between the lamps, the exhausts inside it
    cg = [(0.84, 0.34), (-0.84, 0.34), (-0.74, 0.62), (0.74, 0.62)]
    CUTTERS.append(quad_recess('tail_grille', 'tail_grille_surround', cg, REAR, d, 0.10, fd, out, nu=30, nv=10, lipw=0.006))
    fg = quad_map(cg, REAR); bars = []
    for v in np.linspace(0.1, 0.9, 7):
        a_, _ = hit(fg(0.02, v), d); b_, _ = hit(fg(0.98, v), d)
        if a_ is not None and b_ is not None: bars.append(tube(np.array([a_ + [0, 0.07, 0], b_ + [0, 0.07, 0]]), 0.004, 4))
    out.setdefault('tail_grille_bars', []).append(merge(*bars))
    ex = []
    yT = S['tail']
    for x in (-0.16, 0.16):
        V, F = lathe([(0.0, 0.0), (0.060, 0.0), (0.060, 0.16), (0.055, 0.165), (0.050, 0.16), (0.050, 0.01), (0.0, 0.01)], 24)
        ex.append((xf(V, rotm('Z', math.pi), (x, yT + 0.13, 0.30)), F))
    out['exhaust'] = [merge(*ex)]
    # diffuser: carbon floor ramp with six fins under the tail
    fins = [rbox((0, yT + 0.20, 0.13), (1.70, 0.42, 0.016), 0.005, 2)]
    for x in np.linspace(-0.70, 0.70, 6):
        if abs(x) < 0.25: continue
        fins.append(rbox((x, yT + 0.16, 0.20), (0.012, 0.34, 0.16), 0.004, 2))
    out['diffuser'] = [merge(*fins)]
    # louvred engine cover: black slats over a dark panel on the fastback
    lv = []
    yl0, yl1 = -1.02, -1.72
    for y in np.linspace(yl0, yl1, 7):
        lv.append(laid(cap_grid(y, y - 0.035, 0.34, 3, int(10 * Q) + 4), 0.006, OUT_UP, 0.008))
    out['engine_louvres'] = [merge(*lv)]
    CUTTERS.append(recess('engine_vent', None, lambda a, b: (a, b, 3.0), np.linspace(-0.40, 0.40, int(16 * Q) + 6), np.linspace(yl0 + 0.04, yl1 - 0.04, int(14 * Q) + 6),
                          (0, 0, -1), 0.05, np.array([0, 0, 1.0]), out, min_dot=0.3))
    return out


def sc_wing():
    """rear wing: aerofoil blade on two swan-neck posts standing on the engine deck, end plates"""
    parts = []; yw = -2.02; zt = 1.235
    chord, span, th = 0.30, 1.86, 0.035
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    prof = np.c_[chord / 2 * np.cos(a), th / 2 * np.sin(a) * (1 + 0.6 * np.cos(a))]       # cambered teardrop section (y, z)
    prof = prof @ np.array([[math.cos(0.12), -math.sin(0.12)], [math.sin(0.12), math.cos(0.12)]]).T   # angle of attack
    rings = [np.c_[np.full(len(prof), x), yw + prof[:, 0], zt + prof[:, 1]] for x in np.linspace(-span / 2, span / 2, 8)]
    parts.append(loft(rings, cap0=True, cap1=True))
    for s in (1, -1):
        parts.append(rbox((s * span / 2, yw, zt - 0.03), (0.012, chord + 0.06, 0.16), 0.004, 2))     # end plates
        p, n = hit((s * 0.42, yw + 0.10, 3.0), (0, 0, -1))
        parts.append(tube([p - [0, 0, 0.01], p + [0, -0.06, 0.12], p + [0, -0.10, 0.24], (s * 0.42, yw, zt - th / 2)], 0.018, 8))
    return merge(*parts)


def sc_mirrors():
    parts = []
    y_m = S['door'][0] - 0.10
    for s in (1, -1):
        z = upper(y_m, 60, 60)['wall'][0, 1] - 0.03
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        hc_ = p + n * 0.10 + [0, -0.06, 0.035]
        arm = tube([p - n * 0.004, p + n * 0.05 + [0, -0.03, 0.03], hc_ - n * 0.05], 0.013, 8)
        head = rbox(hc_, (0.15, 0.07, 0.085), 0.018, 5)
        gl = rbox(hc_ + [0, -0.036, 0], (0.13, 0.004, 0.068), 0.014, 3)
        parts.append((s, [arm, head], gl))
    return parts


def sc_shut_lines():
    lines = []; r, off = 0.0026, 0.0012
    d0, d1 = S['door']; zsill = 0.24
    yA = y_where_h(0.12, True)
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        zt = upper(d1, 60, 60)['wall'][0, 1] + 0.012
        lines.append(surf_line([(X, d1, z) for z in np.linspace(zt, zsill, 50)], d, off, r))
        # door front: from the window surround's front corner, forward and down the A-pillar foot, then straight to the sill
        za = upper(yA + 0.07, 60, 60)['wall'][0, 1] + 0.028; zb = upper(d0, 60, 60)['wall'][0, 1] - 0.06
        q0 = section_pt(yA + 0.02, 0.04, s)                     # the window surround's front-bottom corner
        ps, _ = hit((X, d0, zb), d)
        dg = np.array([0.7 * s, 0.0, 0.7]); path = []
        for t in np.linspace(0, 1, 18):                          # over the shoulder ledge, rays square to it
            m_ = q0 + (ps - q0) * t; hp, hn = hit(m_ + dg * 0.3, -dg)
            if hp is not None: path.append(hp + hn * off)
        for z in np.linspace(zb, zsill, 40)[1:]:
            hp, hn = hit((X, d0, z), d)
            if hp is not None: path.append(hp + hn * off)
        lines.append(tube(np.array(path), r, 4, cap=False))
        lines.append(surf_line([(X, y, zsill) for y in np.linspace(d0, d1, 90)], d, off, r))
    # front lid: across the cowl, along both fender tops, across the nose above the lamps (a closed loop)
    yc = Y_WS0 + 0.04; yn = 2.16; hx = 0.60
    lines.append(surf_line([(x, yc, 3.0) for x in np.linspace(-hx, hx, 90)], (0, 0, -1), off, r))
    for s in (1, -1): lines.append(surf_line([(s * hx, y, 3.0) for y in np.linspace(yc, yn, 80)], (0, 0, -1), off, r))
    lines.append(surf_line([(x, yn, 3.0) for x in np.linspace(-hx, hx, 90)], (0, 0, -1), off, r))
    # engine cover: a closed loop round the louvres
    for y in (-0.92, -1.86): lines.append(surf_line([(x, y, 3.0) for x in np.linspace(-0.50, 0.50, 60)], (0, 0, -1), off, r))
    for s in (1, -1): lines.append(surf_line([(s * 0.50, y, 3.0) for y in np.linspace(-0.92, -1.86, 70)], (0, 0, -1), off, r))
    return merge(*lines)


def sc_wheel(side, R, W):
    """black forged multi-spoke wheel: tyre, black barrel and rim lip, ten twisted spokes, centre-lock nut"""
    rr = S['rim_d'] / 2
    seg = max(24, int(60 * Q) // 2 * 2)
    prof = []
    for t in np.linspace(0, 1, 5):
        prof.append((rr + 0.008 + (R - 0.025 - rr - 0.008) * t, W / 2 * (0.90 + 0.08 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.025 + 0.025 * math.sin(a), W / 2 - 0.025 + 0.025 * math.cos(a)))
    gro = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(W / 2 - 0.025, -(W / 2 - 0.025), 14):
        prof.append((R - (0.005 if min(abs(x / W - g) for g in gro) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.025 + 0.025 * math.cos(a), -(W / 2 - 0.025) - 0.025 * math.sin(a)))
    for t in np.linspace(0, 1, 5)[1:]:
        prof.append((R - 0.025 - (R - 0.025 - rr - 0.008) * t, -W / 2 * (0.90 + 0.08 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.70
    barrel = lathe([(rr - 0.02, -W / 2 * 0.88), (rr + 0.008, -W / 2 * 0.88), (rr + 0.008, -W / 2 * 0.80), (rr - 0.004, -W / 2 * 0.72),
                    (rr - 0.004, W / 2 * 0.74), (rr + 0.010, W / 2 * 0.86), (rr + 0.006, W / 2 * 0.92), (rr - 0.012, W / 2 * 0.90),
                    (rr - 0.030, f - 0.01), (rr - 0.030, -W / 2 * 0.3), (0.0, -W / 2 * 0.3)], seg, 'x')
    spokes = []
    for k in range(10):
        a = k * 2 * math.pi / 10
        path = [(f + 0.012, 0.0, 0.07), (f + 0.010, 0.018, (rr - 0.03) * 0.55), (f - 0.004, 0.036, rr - 0.03)]
        V, F = tube(path, np.array([0.016, 0.013, 0.011]), 6)
        spokes.append((xf(V, rotm('X', a)), F))
    hub = lathe([(0.0, f + 0.030), (0.045, f + 0.028), (0.080, f + 0.012), (0.085, f - 0.004), (0.0, f - 0.004)], 24, 'x')
    nut = lathe([(0.0, f + 0.060), (0.028, f + 0.058), (0.034, f + 0.030), (0.0, f + 0.030)], 6, 'x')
    disc_ = lathe([(rr - 0.06, -0.02), (0.10, -0.02), (0.10, 0.0), (rr - 0.06, 0.0)], seg, 'x')
    parts = [tyre, barrel, merge(*spokes), hub, nut, disc_]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


def sc_calipers():
    """blue brake calipers behind the spokes (their own nodes, not in the wheel: the game spins every node named *wheel*)"""
    out = []
    rr = S['rim_d'] / 2
    for (x, y, z), (R, W) in ((S['wheel_front'], S['tyre_front']), (S['wheel_rear'], S['tyre_rear'])):
        for s in (1, -1):
            a = np.linspace(math.radians(100), math.radians(170), 8)
            ring = np.c_[np.full(len(a), s * (x + W / 2 * 0.70 - 0.055)), y + (rr - 0.085) * np.cos(a), z + (rr - 0.085) * np.sin(a)]
            out.append(tube(ring, 0.034, 8))
            out.append(tube([(s * (x - 0.10), y, z), (s * (x + W / 2 * 0.70 - 0.06), y, z), ring[len(ring) // 2]], 0.02, 6))   # knuckle bracket
    return merge(*out)


# ------------------------------------------------------------------ assemble
def add(name, VF, m, parent, sharp=None):
    if not len(VF[1]): return None
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp)


root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

V, F, RINGS = build_body()
BVH = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])
shell = obj('body_shell', V, F, ['paint_body'], parent=body)


def arch_cut(o):
    for (x, y, z), r in ((S['wheel_front'], S['arch_front']), (S['wheel_rear'], S['arch_rear'])):
        for s_ in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=S.get('arch_sides', 96), radius=r, depth=0.62, location=(s_ * (x + 0.09), y, z + 0.015), rotation=(0, math.pi / 2, 0))
            if S.get('arch_sides', 96) == 6:          # flat-topped hexagon arch: spin the cutter 30 deg about its own axis first
                c_ = bpy.context.active_object; c_.rotation_mode = 'ZYX'; c_.rotation_euler = (0, math.pi / 2, math.pi / 6)
                bpy.ops.object.transform_apply(location=False, rotation=True, scale=False); c_.scale = (1, S.get('arch_sy', 1.0), 1)
            c = bpy.context.active_object; c.data.materials.append(G.MATS['wheel_well_satin'])
            m = o.modifiers.new('arch', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c; m.material_mode = 'TRANSFER'
            with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
            bpy.data.objects.remove(c)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))


arch_cut(shell)

trim, glass, (yA, yC) = build_glass()
tr_o = add('window_trim', trim, 'trim_surround_black', body, sharp=60); gl_o = add('glass', glass, 'glass', body)


def cut_under(o, glass_vf, off_max=0.012, any_vertex=False):
    """delete faces of o lying under the glass (ray along the face normal meets the glass within off_max), so the
    interior shows through the window openings; the surround still covers the cut edge"""
    import bmesh
    gb = BVHTree.FromPolygons([tuple(map(float, v)) for v in glass_vf[0]], [tuple(int(i) for i in f) for f in glass_vf[1]])
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    kill = []
    for f in bm.faces:
        n = f.normal; pts = [f.calc_center_median()] + ([v.co for v in f.verts] if any_vertex else [])
        done = False
        for c in pts:
            for d in (n, -n):
                loc, _, _, dist = gb.ray_cast(c - d * 0.0005, d, off_max)
                if loc is not None: kill.append(f); done = True; break
            if done: break
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(kill)


# glass inset 3 cm from the surround edge, so shrink the cut to the glass itself
n_shell = cut_under(shell, glass); n_trim = cut_under(tr_o, glass, 0.004)
print('CUT', n_shell, n_trim)

KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_head_scoop': 'lamp_bucket_black', 'lamp_head_cover': 'lamp_head_cover',
           'lamp_turn_bucket': 'lamp_bucket_black', 'lamp_turn_bezel': 'chrome_bright', 'lamp_turn_reflector': 'lamp_reflector',
           'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber', 'lamp_turn_rear': 'lamp_amber',
           'lamp_tail_bucket': 'lamp_bucket_black', 'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector',
           'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail',
           'grille': 'mech_grille_back', 'grille_bars': 'mech_mesh', 'grille_centre_bar': 'mech_mesh',
           'grille_side': 'mech_grille_back', 'grille_bars_side': 'mech_mesh',
           'lamp_turn_pocket': 'lamp_bucket_black', 'lamp_tail_pocket': 'lamp_bucket_black',
           'lamp_turn_rear_pocket': 'lamp_bucket_black', 'lamp_turn_rear_bezel': 'chrome_bright', 'lamp_turn_rear_bucket': 'lamp_bucket_black',
           'lamp_turn_rear_reflector': 'lamp_reflector', 'lamp_turn_rear_bulb': 'lamp_bulb', 'tail_grille': 'mech_grille_back', 'tail_grille_bars': 'mech_mesh',
           'front_splitter': 'chassis_mech', 'exhaust': 'chrome',
           'lamp_head_rim': 'chrome_bright', 'grille_surround': 'satin_black', 'grille_surround_side': 'satin_black',
           'tail_grille_surround': 'satin_black', 'intakes': 'mech_intake_black', 'intake_lips': 'satin_black',
           'intake_fins': 'mech_carbon', 'side_skirt': 'mech_carbon', 'splitter': 'mech_carbon', 'diffuser': 'mech_carbon',
           'engine_louvres': 'mech_carbon', 'engine_vent': 'mech_intake_black'}
if KIT == 'gt40':
    add('shut_lines', build_shut_lines(yA, yC), 'satin_black', body)
    for s, mparts, mg in build_mirrors():
        nm = 'mirror_r' if s > 0 else 'mirror_l'
        add(nm, merge(*mparts), 'paint_body', body); add(nm + '_glass', mg, 'mirror_glass', body)
    for k, vfs in list(build_front().items()) + list(build_rear().items()) + list(build_scoops().items()):
        add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if 'grille' in k else None)
    n_cut = sum(cut_under(shell, D, 0.09) for D in CUTTERS)
    print('POCKETS', n_cut, 'islands', G.drop_loose(shell, min_faces=40))      # slivers the pocket cut leaves (Kamm tail strip)
    o_, n_ = build_stripe(); add('livery_stripe', o_, 'paint_livery_orange', body); add('livery_pinstripe', n_, 'paint_livery_navy', body)
    o_, n_ = build_chin(); ch_o = add('livery_chin', o_, 'paint_livery_orange', body); add('livery_chin_pinstripe', n_, 'paint_livery_navy', body)
    for D in CUTTERS: cut_under(ch_o, D, 0.09)          # the chin paint stops at the openings
    w_, b_ = build_roundels(); add('livery_roundel', w_, 'paint_livery_white', body); add('livery_number', b_, 'paint_livery_black', body)
else:
    add('shut_lines', sc_shut_lines(), 'satin_black', body)
    for s, mparts, mg in sc_mirrors():
        nm = 'mirror_r' if s > 0 else 'mirror_l'
        add(nm, merge(*mparts), 'paint_body', body); add(nm + '_glass', mg, 'mirror_glass', body)
    for k, vfs in list(sc_front().items()) + list(sc_side().items()) + list(sc_rear().items()):
        add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if ('grille' in k or k in ('splitter', 'diffuser', 'side_skirt')) else None)
    # clean openings: one exact boolean with a prism over every pocket rim (skin cut on the rim line, the lip covers the edge)
    CV, CF = [], []
    for path, d in RIMS:
        c = path.mean(0); P_ = c + (path - c) * (1 - 0.004 / max(1e-3, float(np.median(np.linalg.norm(path - c, axis=1)))))
        n = len(P_); o = len(CV); A = P_ - d * 0.10; B = P_ + d * 0.03
        CV += list(A) + list(B) + [c - d * 0.10, c + d * 0.03]
        for i in range(n):
            j = (i + 1) % n
            CF.append((o + i, o + j, o + n + j, o + n + i))
            CF.append((o + 2 * n, o + j, o + i)); CF.append((o + 2 * n + 1, o + n + i, o + n + j))
    me = bpy.data.meshes.new('cutters'); me.from_pydata([tuple(map(float, v)) for v in CV], [], CF); me.validate(); me.update()
    me.materials.append(bpy.data.materials.new('cutter_tmp'))
    co = bpy.data.objects.new('cutters', me); G.COLL.objects.link(co)
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.update()
    m = shell.modifiers.new('pockets', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = co; m.material_mode = 'TRANSFER'; m.use_self = True; m.use_hole_tolerant = True
    with bpy.context.temp_override(object=shell, active_object=shell): bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(co)
    # the skin is an open surface, so the solver also keeps the cutter walls and caps inside it: drop every face carrying the cutter material
    ci = [i for i, mm in enumerate(shell.data.materials) if mm and mm.name == 'cutter_tmp']
    if ci:
        import bmesh; bm = bmesh.new(); bm.from_mesh(shell.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in ci], context='FACES'); bm.to_mesh(shell.data); bm.free()
        shell.data.materials.pop(index=ci[0]); shell.data.update()
    print('POCKETS', len(RIMS), 'islands', G.drop_loose(shell, min_faces=400))
    add('wing', sc_wing(), 'mech_carbon', body, sharp=50)
    add('brake_calipers', sc_calipers(), 'caliper_blue', body)
add('underbody', build_under(), 'chassis_mech', body)

cab = bpy.data.objects.new('interior', None); G.COLL.objects.link(cab); cab.parent = root
tb, st, ds, al = build_interior()
add('interior_tub', tb, 'interior_black', cab); add('seat_buckets', st, 'interior_seat', cab)
add('dash', ds, 'interior_black', cab); add('interior_steering', al, 'interior_alu', cab)

WMATS = ['rubber_tyre', 'polished_alu', 'wheel_centre_mag', 'polished_alu', 'chrome', 'wheel_well_satin'] if KIT == 'gt40' else \
        ['rubber_tyre', 'wheel_black_satin', 'wheel_black_satin', 'wheel_black_satin', 'chrome', 'brake_disc']
for nm, (x, y, z), side, (R, W) in (('wheel_front_l', S['wheel_front'], -1, S['tyre_front']), ('wheel_front_r', S['wheel_front'], 1, S['tyre_front']),
                                    ('wheel_rear_l', S['wheel_rear'], -1, S['tyre_rear']), ('wheel_rear_r', S['wheel_rear'], 1, S['tyre_rear'])):
    V, F, mi = (wheel if KIT == 'gt40' else sc_wheel)(side, R, W)
    w = obj(nm, V, F, WMATS, mi=mi, parent=root)
    w.location = (side * x, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)

if AO:
    G.bake_ao(fixed={'glass': 0.98, 'window_trim': 0.9, 'mirror_r_glass': 1.0, 'mirror_l_glass': 1.0, 'lamp_': 1.0,
                     'grille': 0.85, 'tail_grille': 0.85, 'shut_lines': 0.8, 'livery_': 0.97, 'intakes': 0.8, 'exhaust': 0.95},
              samples=48 if Q < 0.8 else 64)

# deliberate crisp lines (Kamm tail edge, nose outline, chin): the smooth gate allows folds there
FEATURES = [RINGS[6], RINGS[7], RINGS[-8]]
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (sports_g1.py): Kamm tail turn-over, nose outline', tol=0.03, max_deg=40.0,
               lines=[np.round(np.asarray(l), 4).tolist() for l in FEATURES]), open(OUT.replace('.glb', '.features.json'), 'w'))
SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'sports_g1', 'base': 'sports',
                          'method': 'analytic one-skin mid-engine coupe base + parts laid on the skin + vector livery + baked AO; no textures'})
print('REPORT', json.dumps({'tris_total': int(sum(G.TRIS.values())), 'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
