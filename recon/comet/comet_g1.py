# 1963 Mercury Comet four-door sedan (Edgar's parking-lot photos, 2026-11-28; customised car: dark navy paint, lowered on polished
# 10-spoke alloys, LED halo quad headlamps, fuzzy dice). Built the cruiser_g1 way: one continuous analytic body skin (no scan noise)
# with the greenhouse rising out of the shoulder, real separate parts laid on by ray casts, baked ambient occlusion, no textures
# and no photo pixels.
#
# Identity from the photos + research (recon/comet/SPECS.md): four doors with a thin B pillar and chrome-framed glass, quad
# headlamps side by side in a full-width concave mesh grille, "Comet" script on the hood lip and deck, three chrome hash marks
# on each front fender, canted rear fins with three round tail lamps a side in a horizontal band and a ribbed chrome centre
# panel, a chrome spear with a dark insert on each rear quarter, wraparound chrome bumpers, door mirrors, fender antenna.
# Size from published specs (114 in wheelbase, 194.8 in length); width/height/track are estimates (no published figure found).
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z).
# usage: python3 comet_g1.py out.glb [--q=1.0] [--qbody=Q] [--noao]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, rbox, merge, mirror_x, obj, mat, patch
import lampkit as LK


def tube(path, r, seg=12, cap=True):
    """mfgeom.tube with long straight runs split under 1 m (stretched triangles, PFX-M01)"""
    P_ = np.asarray(path, float); out = [P_[0]]; rr = [r[0]] if np.ndim(r) else None
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / 1.0)))
        for j in range(1, k + 1):
            out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
            if rr is not None: rr.append(r[i - 1] + (r[i] - r[i - 1]) * j / k)
    return G.tube(np.array(out), rr if rr is not None else r, seg, cap)


ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
Q = 1.0
_qa = [a for a in ARGS if a.startswith('--q=')]
if _qa: Q = float(_qa[0][4:])
_qb = [a for a in ARGS if a.startswith('--qbody=')]
QB = float(_qb[0][8:]) if _qb else Q
_qr = [a for a in ARGS if a.startswith('--qring=')]
QR = float(_qr[0][8:]) if _qr else QB     # points round each body section (the game file keeps them; fewer rings along the car)

# ------------------------------------------------------------------ SPEC (metres)
IN = 0.0254
S = dict(
    name='comet63',
    nose=2.33, tail=-2.46,                                    # body ends; bumpers take the car to 194.8 in (4.95 m)
    wheel_front=(0.705, 1.50, 0.335), wheel_rear=(0.705, -1.396, 0.335),   # 114 in wheelbase; track ~55.5 in (estimate)
    tyre_r=0.335, tyre_w=0.235, rim_r=0.2286,                 # 18 in polished alloys, 235/45R18-size tyre (photo estimate)
    arch_r=0.40,
    # centre top of the lower body: hood/fender tops, cowl, belt under the greenhouse, deck and fins
    ZT=[(2.36, 0.71), (2.34, 0.79), (2.31, 0.83), (2.26, 0.852), (2.15, 0.862), (1.80, 0.87), (1.30, 0.875), (0.90, 0.885),
        (0.40, 0.89), (-0.40, 0.893), (-1.20, 0.898), (-1.70, 0.905), (-2.05, 0.905), (-2.25, 0.90), (-2.36, 0.888),
        (-2.42, 0.866), (-2.44, 0.852), (-2.47, 0.80), (-2.50, 0.72)],   # v3 (Edgar): rolls down at the tail like the hood at the nose
    ZB=[(2.36, 0.40), (2.34, 0.36), (2.30, 0.325), (2.24, 0.297), (2.16, 0.276), (2.06, 0.26), (1.90, 0.243), (1.60, 0.222),
        (1.00, 0.20), (-0.90, 0.20), (-1.70, 0.22), (-1.95, 0.234), (-2.15, 0.252), (-2.30, 0.276), (-2.40, 0.306), (-2.455, 0.345),
        (-2.48, 0.39), (-2.49, 0.44)],
    HW=[(2.36, 0.83), (2.33, 0.865), (2.28, 0.882), (2.15, 0.89), (1.80, 0.893), (0.00, 0.895), (-1.80, 0.895), (-2.20, 0.893),
        (-2.38, 0.885), (-2.46, 0.87), (-2.49, 0.84)],
    # greenhouse height above the belt (v2: 9% lower after Edgar's 'cab too tall'; overall 52.1 in, lowered car vs 54.5 in stock): windshield from the cowl (0.80) up to the roof, roof level 0.30..-0.85,
    # upright sedan backlight down to the deck at -1.43
    HC=[(0.95, 0.0), (0.8, 0.0), (0.775, 0.007), (0.74, 0.041), (0.66, 0.118), (0.56, 0.214), (0.46, 0.3), (0.38, 0.355), (0.28, 0.387), (0.12, 0.4), (0.0, 0.403), (-0.6, 0.403), (-0.95, 0.400), (-1.06, 0.392), (-1.13, 0.372), (-1.19, 0.335), (-1.25, 0.268), (-1.31, 0.182), (-1.355, 0.110), (-1.39, 0.054), (-1.415, 0.020), (-1.432, 0.004), (-1.44, 0.0), (-1.6, 0.0)],   # v3.6 (Edgar 2026-12-04, side photo 19350): longer flat roof, more upright rear post, squarer cabin
    gh_inset=0.185, tumble=0.18, roof_full=0.403,
    NT=12.0, NB=10.0, ZC=0.55,
    crease_z=0.815, crease_h=0.005, crease_w=0.035, crease_tuck=9.0, crease_d=0.016,
    end_r=0.024, end_r_back=0.024, roof_edge=0.045, shoulder_a=0.03,
    door_y=(0.80, -0.47), door_b=-0.47,      # v3 (Edgar): two-door: one long door a side, B pillar at its rear edge
    hood_x=0.74, hood_y=(0.95, 2.31), hood_front_z=0.775,
    deck=(-1.50, -2.44, 0.70), deck_z=0.86,
    ridge_x=(0.70, 0.875), dip_front=0.0, dip_rear=0.0, fin_end=0.33, deck_roll=0.5,   # v3: no fins (Edgar: not a spoiler)
       # hood below the fender tops; deck well below the fins
    lamp_z=0.62, lamp_x=(0.545, 0.715), tail_lamp_z=0.775, deck_low=0.79, rear_bumper_z=0.585, rear_bumper_h=0.22,
    paint=(22, 30, 70),          # dark navy (photos); the paint picker recolours paint_body
)
if '--spec' in ARGS: S.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.35, 0.2, coat=1.0)            # metallic navy, clear-coated
mat('paint_livery_dark', (46, 48, 50), 0.3, 0.3, coat=1.0)          # rear quarter flash: livery paint, recolours leave it dark
mat('glass', (60, 70, 76), 0.0, 0.05)
mat('trim_surround_black', (42, 42, 44), 0.0, 0.45)
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('tyre_whitewall', (236, 234, 226), 0.0, 0.6)
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('mech_plate_pocket', (42, 42, 44), 0.0, 0.7)
mat('interior_seat', (30, 30, 32), 0.0, 0.5)              # black leather (photos)
mat('interior_trim', (34, 34, 38), 0.0, 0.55)
mat('interior_carpet', (44, 48, 50), 0.0, 0.9)
mat('interior_headliner', (40, 40, 42), 0.0, 0.85)
mat('interior_wheel', (28, 28, 30), 0.2, 0.4)
mat('dice_white', (240, 240, 236), 0.0, 0.9)
mat('brake_caliper', (30, 70, 190), 0.0, 0.35)
mat('wheel_alloy', (222, 226, 232), 0.85, 0.18)
mat('brake_disc', (120, 120, 122), 0.9, 0.45)
G.MATS['glass'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.55   # see the interior through it
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass

ZT, ZB, HW, HCp = P(S['ZT']), P(S['ZB']), P(S['HW']), P(S['HC'])
NT, NB = S['NT'], S['NB']
Y_WS0 = min(y for y, h in S['HC'] if h == 0 and y > 0)
Y_BL0 = max(y for y, h in S['HC'] if h == 0 and y < 0)


def hc(y):
    h = float(np.clip(HCp(y), 0.0, S['roof_full'] + 0.02)) if Y_BL0 < y < Y_WS0 else 0.0
    return h if h > 0.002 else 0.0


def crease(z):
    """sharp horizontal belt crease at crease_z: the side leans back crease_h above it, tucks under it below (fold ~15 deg)"""
    z = np.asarray(z, float); zr, h, w = S['crease_z'], S['crease_h'], S['crease_w']
    up = h * np.clip(1 - (z - zr) / w, 0, 1)
    tk = math.tan(math.radians(S['crease_tuck'])); d = S['crease_d']
    dn = h - d * (1 - np.exp(-np.clip(zr - z, 0, None) * tk / d))
    return np.where(z >= zr, up, dn)


def crease_fade(y):
    sm = lambda u: u * u * (3 - 2 * u)              # smoothstep: a linear ramp kinks the tucked lower side where it starts
    return float(sm(np.clip((S['nose'] - 0.06 - y) / 0.16, 0, 1)) * sm(np.clip((y - S['tail'] - 0.06) / 0.16, 0, 1)))


def low(y, t):
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    zc = zb + (zt - zb) * S['ZC']
    s, c = np.sin(t), np.cos(t)
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
    wtop, wbot = w - 0.02, w - 0.03
    ww = np.where(s >= 0, w + (wtop - w) * np.abs(s) ** 3, w + (wbot - w) * np.abs(s) ** 4)
    ww = ww + crease(zs) * crease_fade(y)
    n = np.where(s >= 0, NT, NB)
    x = ww * np.sign(c) * np.abs(c) ** (2 / n)
    D = dip(y)
    if D > 0:      # hood and deck lid sit lower than the fender tops: crisp fender ridges run the length of the car ('50s look)
        ax = np.abs(x); h0, h1 = S['ridge_x']
        wx = np.clip((h1 - ax) / (h1 - h0), 0, 1); wx = wx * wx * (3 - 2 * wx)
        bz = max(0.12, 1.6 * D); wz = np.clip((zs - (zt - bz)) / bz, 0, 1)      # band wider than the dip: the fin inner wall never folds over
        zs = zs - D * wx * wz * (s >= 0)
    return x, zs


def dip(y):
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(float(np.clip(t, 0, 1)))
    f = S['dip_front'] * sm((y - Y_WS0 - 0.02) / 0.30) * sm((S['nose'] - 0.03 - y) / 0.28)   # eases out before the nose turn-over
    roll = 1 + S['deck_roll'] * sm((Y_BL0 - 0.20 - y) / (Y_BL0 - 0.20 - S['tail']))     # v2 (Edgar): the deck rolls down toward the tail between the fins
    r = S['dip_rear'] * roll * sm((Y_BL0 - 0.02 - y) / 0.30) * (S['fin_end'] + (1 - S['fin_end']) * sm((y - S['tail'] - 0.004) / 0.22))   # notch eases to fin_end at the plate; closes just before the tail plate (no fold); fin_tips carry the fins on
    return f + r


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
    a = min(S['shoulder_a'], 0.45 * math.hypot(H, run))
    f = float(np.clip((H - 0.12) / 0.15, 0, 1)); a3 = a * (1 - f) + min(S['roof_edge'], a) * f
    p1 = p0 + d0 * a; p2 = p3 - d3 * a3
    s = np.linspace(0, 1, n_wall)[:, None]
    wr = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
    xc = xd * k; cam = 0.03 * (H / S['roof_full']) * (1 - (xc / max(abs(xc[0]), 1e-6)) ** 2)     # 3 cm roof crown
    cap = np.c_[xc, zd + H + cam]
    return dict(wall=wr, cap=cap, H=H, k=k, tc=tc)


def resample(poly, n, w=0.12, ends=True):
    keep = np.r_[True, np.linalg.norm(np.diff(poly, axis=0), axis=1) > 1e-7]; poly = poly[keep]
    seg = np.diff(poly, axis=0); sl = np.linalg.norm(seg, axis=1)
    cr = seg[:-1, 0] * seg[1:, 1] - seg[:-1, 1] * seg[1:, 0]
    ang = np.r_[0, np.abs(np.arctan2(cr, np.sum(seg[:-1] * seg[1:], axis=1)))]
    L = np.r_[0, np.cumsum(sl + w * ang)]
    q = np.linspace(0, L[-1], n) if ends else np.linspace(0, L[-1], n + 2)[1:-1]
    return np.c_[np.interp(q, L, poly[:, 0]), np.interp(q, L, poly[:, 1])]


def body_section(y, nc):
    tc = cut_t(y); M = nc // 2; nl = nc - M
    tl = np.linspace(math.pi - tc, 2 * math.pi + tc, 2400)
    zt, zb = float(ZT(y)), float(ZB(y)); zc = zb + (zt - zb) * S['ZC']
    zz = np.unique(np.r_[np.linspace(zb + 0.002, zt - 0.002, 400), np.linspace(S['crease_z'] - 0.05, S['crease_z'] + 0.05, 101)])
    zz = zz[(zz > zb) & (zz < zt)]
    sv = np.where(zz >= zc, ((zz - zc) / (zt - zc)) ** (NT / 2), -((zc - zz) / (zc - zb)) ** (NB / 2))
    asn = np.arcsin(np.clip(sv, -1, 1))
    tx = np.r_[2 * math.pi + asn, math.pi - asn]
    tl = np.unique(np.r_[tl, tx[(tx >= math.pi - tc) & (tx <= 2 * math.pi + tc)]])
    lx, lz = low(y, tl); lowp = np.c_[lx, lz]
    u = upper(y, 60, 400); wr = u['wall']; wl = wr[::-1] * [-1, 1]
    poly = np.r_[wr, u['cap'][1:-1], wl]
    up = resample(poly, M, 0.35 * min(1.0, u["H"] / 0.12), ends=False)
    lo = resample(lowp, nl, 0.30, ends=True)
    if crease_fade(y) > 0:
        zr = S['crease_z']
        for sd in (1, -1):
            sel = np.where(np.sign(lowp[:, 0]) == sd)[0]
            zz_, xx_ = lowp[sel, 1], lowp[sel, 0]
            cross = np.where((zz_[:-1] - zr) * (zz_[1:] - zr) <= 0)[0]
            if not len(cross): continue
            i = cross[np.argmax(np.abs(xx_[cross]))]
            f_ = (zr - zz_[i]) / (zz_[i + 1] - zz_[i] + 1e-12)
            pk = np.array([xx_[i] + f_ * (xx_[i + 1] - xx_[i]), zr])
            cand = np.where(np.sign(lo[:, 0]) == sd)[0]
            lo[cand[np.argmin(np.abs(lo[cand, 1] - zr))]] = pk
    R = np.r_[up, lo]
    return np.c_[R[:, 0], np.full(nc, y), R[:, 1]]


def stations():
    n0, n1 = S['nose'], S['tail']
    parts = [np.linspace(n1, n1 + 0.14, 10),        # end turn-overs and pillar feet keep their rings at every LOD
             np.linspace(n1 + 0.14, Y_BL0 - 0.04, int(24 * QB)),   # the deck between the fins (the cruiser copy had this line lost in a comment)
             np.linspace(Y_BL0 - 0.04, -0.90, int(36 * QB)), np.linspace(-0.90, 0.35, int(20 * QB)),
             np.linspace(0.35, Y_WS0 + 0.05, int(40 * QB)), np.linspace(Y_WS0 + 0.05, n0 - 0.14, int(22 * QB)),
             np.linspace(n0 - 0.14, n0, 10),
             np.linspace(n0 - 0.34, n0 - 0.14, 8), np.linspace(n1 + 0.14, n1 + 0.34, 16),   # lower corners curl up fast near the ends
             np.linspace(Y_BL0 + 0.005, Y_BL0 + 0.30, 26), np.linspace(Y_WS0 - 0.25, Y_WS0 - 0.005, 24)]
    return np.unique(np.round(np.concatenate(parts), 5))


FEATURES = []


def feature_lines():
    ys = np.linspace(Y_BL0 + 0.005, Y_WS0 - 0.005, 200)
    for sd in (1, -1):
        FEATURES.append(np.array([[sd * upper(y, 60, 60)['wall'][-1, 0], y, upper(y, 60, 60)['wall'][-1, 1]] for y in ys]))
        yy = np.linspace(S['tail'], S['nose'], 240)
        for t in (math.pi / 4, -math.pi / 4):
            P_ = [low(y, np.array([t])) for y in yy]
            FEATURES.append(np.array([[sd * float(px[0]), y, float(pz[0])] for (px, pz), y in zip(P_, yy)]))
        cz = []                                                    # the belt crease itself
        for y in yy:
            if crease_fade(y) <= 0: continue
            t = np.linspace(-math.pi / 2, math.pi / 2, 3000); x, z = low(y, t)
            cz.append([sd * float(np.interp(S['crease_z'], z, x)), y, S['crease_z']])
        if cz: FEATURES.append(np.array(cz))
        if sd > 0:                                                  # windshield and backlight feet across the cowl / deck
            for yy_ in (Y_WS0, Y_WS0 - 0.01, Y_WS0 + 0.01, Y_BL0, Y_BL0 + 0.01, Y_BL0 - 0.01):
                tc_ = cut_t(yy_); t = np.linspace(tc_, math.pi - tc_, 120); x, z = low(yy_, t)
                FEATURES.append(np.c_[x, np.full(len(x), yy_), z])
        fc, fr, fo = [], [], []                                            # the fin crest (top edge of each rear fin)
        for y in np.linspace(S['tail'], Y_BL0 - 0.05, 120):
            t = np.linspace(0.0, math.pi / 2, 1500); x, z = low(y, t)
            k = (x > S['ridge_x'][0]) & (x < S['ridge_x'][1] + 0.03)
            if k.any(): i = np.argmax(np.where(k, z, -9)); fc.append([sd * float(x[i]), y, float(z[i])])
            j = np.argmin(np.abs(x - S['ridge_x'][0]) + 9 * (z < float(ZT(y)) - 0.15)); fr.append([sd * float(x[j]), y, float(z[j])])   # fin root
            j = np.argmin(np.abs(x - S['ridge_x'][1]) + 9 * (z < float(ZT(y)) - 0.15)); fo.append([sd * float(x[j]), y, float(z[j])])   # fin outer edge
        if fc: FEATURES.append(np.array(fc)); FEATURES.append(np.array(fr)); FEATURES.append(np.array(fo))


def build_body():
    nc = int(176 * QR) // 4 * 4
    ys = stations(); rings = [body_section(y, nc) for y in ys]
    FEATURES.append(rings[0]); FEATURES.append(rings[-1])

    def close_round(r, rp, rr=0.03, n=8):
        """round the end over on circles tangent to the surface (radius rr), square to the ring's own edge, then a flat
        end plate (the '50s flat tail panel and grille face)"""
        c = r.mean(0); t = r - rp; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        T = np.roll(r, -1, 0) - np.roll(r, 1, 0); m = np.c_[T[:, 2], np.zeros(len(r)), -T[:, 0]]
        d0 = c - r; d0[:, 1] = 0
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); m *= np.sign(np.sum(m * d0, axis=1))[:, None]
        d = m
        nn = d - t * np.sum(d * t, axis=1, keepdims=True); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        Th = np.arccos(np.clip(np.sum(d * t, axis=1), -1, 1))[:, None]
        out = [r + rr * (np.sin(Th * k / n) * t + (1 - np.cos(Th * k / n)) * nn) for k in range(1, n + 1)]
        sg = np.sign(np.mean(t[:, 1]))
        e = out[-1][:, 1]; tgt = e.max() if sg > 0 else e.min(); dy = tgt - e
        out = [o + np.c_[np.zeros(len(o)), dy * (k + 1) / n, np.zeros(len(o))] for k, o in enumerate(out)]
        e = out[-1]; zm = e[:, 2].mean()
        ce = np.c_[e[:, 0] * 0.9, e[:, 1], np.full(len(e), zm)]       # shrink onto a horizontal spine, not a point: the fin notch
        out += [ce + (e - ce) * kk for kk in (0.9, 0.78, 0.64, 0.5, 0.36, 0.22, 0.08)]   # stays clear of itself (no flipped strips)
        return out
    rings = close_round(rings[0], rings[1], S['end_r_back'], 11)[::-1] + rings + close_round(rings[-1], rings[-2], S['end_r'], 11)
    V, F = loft(rings, cap0=True, cap1=True)
    return np.asarray(V), F


# ------------------------------------------------------------------ grids on the skin (glass, trim, interior)
def surf_normals(Gr):
    du = np.gradient(Gr, axis=1); dv = np.gradient(Gr, axis=0)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    return n


def orient(n, Gr, out):
    o = out(Gr); s = np.sign(np.sum(n * o, axis=2, keepdims=True)); s[s == 0] = 1
    return n * s


def _arc(poly):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))]


def side_glass_grid(y0, y1, d_bot, d_top, nr, nc, side=1):
    rows = []
    for y in np.linspace(y0, y1, nr):
        w = upper(y, 400, 40)['wall']; L = _arc(w); a_, b_ = d_bot, max(d_bot + 1e-4, L[-1] - d_top)
        ss = np.linspace(a_, b_, nc)
        rows.append(np.c_[np.interp(ss, L, w[:, 0]) * side, np.full(nc, y), np.interp(ss, L, w[:, 1])])
    return np.array(rows)


def wall_len(y): return float(_arc(upper(y, 400, 40)['wall'])[-1])


def cap_grid(y0, y1, d_in, nr, nc):
    rows = []
    for y in np.linspace(y0, y1, nr):
        c = upper(y, 40, 600)['cap']; L = _arc(c); ss = np.linspace(d_in, L[-1] - d_in, nc)
        rows.append(np.c_[np.interp(ss, L, c[:, 0]), np.full(nc, y), np.interp(ss, L, c[:, 1])])
    return np.array(rows)


def laid(Gr, off, out, thick=0.0):
    n = orient(surf_normals(Gr), Gr, out)
    return patch(Gr + n * off, thick, n)


OUT_SIDE = lambda Gr: np.dstack([np.sign(Gr[..., 0]), np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2])])
OUT_UP = lambda Gr: np.dstack([np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2]), np.ones(Gr.shape[:2])])


def y_where_h(h, front=True):
    ys = np.linspace(0.0, Y_WS0, 3000) if front else np.linspace(Y_BL0, 0.0, 3000)
    hs = np.array([hc(y) for y in ys])
    return float(np.interp(h, hs[::-1], ys[::-1])) if front else float(np.interp(h, hs, ys))


SNAP_MAX = 0.012
def grid_loop(Gr, out, snap=False):
    n = orient(surf_normals(Gr), Gr, out)
    pick = lambda A: np.r_[A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]]
    P_, N_ = pick(Gr), pick(n)
    if snap and BVH is not None:          # v3.4: outer edge of a surround hugs the paint (the analytic glass surface runs off
        for i, (p, q) in enumerate(zip(P_, N_)):   # the skin past the pillar-foot fold: a floating dark wedge at each corner)
            loc, nrm, _, d_ = BVH.find_nearest(Vector(tuple(map(float, p))))
            if loc is None or d_ > SNAP_MAX: continue      # v3.6: a far snap dragged the bead onto the fender wall (S-kink at the A-pillar foot)
            nn = np.array(nrm); nn = nn if nn @ q > 0 else -nn
            P_[i] = np.array(loc); N_[i] = nn
    return P_, N_


def bead_loop(P_, N_, r, seg, lift):
    P_ = np.asarray(P_, float); N_ = np.asarray(N_, float)
    if Q < 0.8: P_, N_ = P_[::2], N_[::2]
    T = np.roll(P_, -1, 0) - np.roll(P_, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); rings = []
    for p, n, t in zip(P_, N_, T):
        n = n - t * (n @ t); n /= max(np.linalg.norm(n), 1e-9); b_ = np.cross(t, n)
        c = p + n * lift; rings.append(c + r * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * b_))
    rings.append(rings[0])
    return loft(rings)


def band(outer, inner, out, lift=0.0025, lift_in=0.0062):
    """black window surround as a frame only (outer edge of the surround to 8 mm under the glass edge), so the open window
    shows the interior through the glass"""
    po, no = grid_loop(outer, out, snap=True); pi_, ni = grid_loop(inner, out)
    return loft([po + no * lift, pi_ + ni * lift_in])        # v3.4: inner lip rides over the glass edge (glass at 4.5 mm), seated


GLASS_GRIDS = []      # (grid, outward) of every pane: the paint skin under each pane is opened so the interior shows
OPEN_GRIDS = []       # v3.4: (grid, outward) of each window OPENING, half way between the glass edge and the surround's outer edge


def snap_grid(Gr, tol=0.03):
    """v3.4 (Edgar 2026-11-29: wedge at each lower glass corner): the glass and surround grids are laid out on the analytic
    greenhouse surface, which near each pillar foot runs past the paint skin as it folds into the belt, so the lowest corner
    of each pane stood off the body like a little fin. Pull every grid point onto the skin it sits on"""
    if BVH is None: return Gr
    G2 = Gr.copy()
    for idx in np.ndindex(Gr.shape[:2]):
        loc, _, _, d = BVH.find_nearest(Vector(tuple(map(float, Gr[idx]))))
        if loc is not None and d < tol: G2[idx] = np.array(loc)
    return G2


def build_glass():
    """pillarless hardtop: wraparound windshield on the cap, door glass and quarter glass on the wall with only a thin chrome
    divider between them (no B pillar), backlight on the cap. Black surround with an even reveal, bright moulding round it."""
    trim, glass, bright = [], [], []
    CG = lambda *a: snap_grid(cap_grid(*a)); SG = lambda *a: snap_grid(side_glass_grid(*a))
    PIL, REV = 0.042, 0.02
    RB, SB = 0.0075, max(6, int(8 * Q))
    EO, EI = 0.014, 0.014                            # v3.4: surround margin outside / under the glass edge
    thr = PIL + 0.03 + 0.06
    ysf = np.linspace(0.0, Y_WS0, 100); Lf = np.array([wall_len(y) for y in ysf])
    yA = float(np.interp(-thr, -Lf, ysf))
    ysb = np.linspace(Y_BL0, 0.0, 100); Lb = np.array([wall_len(y) for y in ysb])
    yC = float(np.interp(thr + 0.06, Lb, ysb))      # v3.6 (side photo 19350): a broad rear post; the quarter glass stops short of the pinch
    yd = S['door_b']; BP = 0.028                     # B pillar half width: thin chrome-framed sedan pillar
    nr = max(10, int(40 * Q)); nc = max(6, int(12 * Q))
    for side in (1, -1):
        # v3.4 (Edgar 2026-11-29: a wedge at each lower glass corner): the surround runs from EO outside the glass edge on
        # every side to EI under it. It used to loft between a loop wider across but shorter along the car and one the other
        # way round, which twisted the band into a flat wedge at each corner.
        tg = SG(yA + EO, yC - EO, 0.03 - EO, PIL - EO, nr, nc, side)
        OPEN_GRIDS.append((SG(yA + EO / 2, yC - EO / 2, 0.03 - EO / 2, PIL - EO / 2, nr, nc, side), OUT_SIDE))
        trim.append(band(tg, SG(yA - EI, yC + EI, 0.03 + EI, PIL + EI, nr, nc, side), OUT_SIDE))
        for a_, b_ in ((yA, yd + BP), (yd - BP, yC)):
            g = SG(a_, b_, 0.03, PIL, max(8, int(nr * abs(b_ - a_) / abs(yA - yC)) + 2), nc, side)
            glass.append(laid(g, 0.0045, OUT_SIDE)); GLASS_GRIDS.append((g, OUT_SIDE))
        bright.append(bead_loop(*grid_loop(tg, OUT_SIDE, snap=True), RB, SB, 0.0025))
        bp = SG(yd + BP + 0.006, yd - BP - 0.006, 0.0, 0.0, 3, nc, side)   # B pillar: black panel between the panes
        trim.append(laid(bp, 0.006, OUT_SIDE))
        for dy in (BP, -BP):                                                               # chrome frames either side of it
            dv = SG(yd + dy + 0.002, yd + dy - 0.002, 0.03, PIL, 2, nc, side)
            bright.append(tube(dv[0] + orient(surf_normals(np.r_[dv, dv]), np.r_[dv, dv], OUT_SIDE)[0] * 0.008, 0.005, 8))
    yt = y_where_h(S['roof_full'] - 0.03, True); yb = y_where_h(0.012, True)
    wg = CG(yt - EO, yb + 0.02 + EO, PIL - EO, int(40 * Q), int(40 * Q))
    OPEN_GRIDS.append((CG(yt - EO / 2, yb + 0.02 + EO / 2, PIL - EO / 2, int(40 * Q), int(48 * Q)), OUT_UP))
    trim.append(band(wg, CG(yt + EI, yb + 0.02 - EI, PIL + EI, int(40 * Q), int(40 * Q)), OUT_UP))
    g = CG(yt, yb + 0.02, PIL, int(40 * Q), int(40 * Q)); glass.append(laid(g, 0.0045, OUT_UP)); GLASS_GRIDS.append((g, OUT_UP))
    bright.append(bead_loop(*grid_loop(wg, OUT_UP, snap=True), RB, SB, 0.0025))
    yt2 = y_where_h(S['roof_full'] - 0.035, False); yb2 = y_where_h(0.012, False)
    bg = CG(yt2 + EO, yb2 - 0.02 - EO, PIL - EO, int(36 * Q), 64)
    trim.append(band(bg, CG(yt2 - EI, yb2 - 0.02 + EI, PIL + EI, int(36 * Q), 64), OUT_UP))
    OPEN_GRIDS.append((CG(yt2 + EO / 2, yb2 - 0.02 - EO / 2, PIL - EO / 2, int(36 * Q), int(48 * Q)), OUT_UP))
    g = CG(yt2, yb2 - 0.02, PIL, int(36 * Q), int(40 * Q)); glass.append(laid(g, 0.0045, OUT_UP)); GLASS_GRIDS.append((g, OUT_UP))
    bright.append(bead_loop(*grid_loop(bg, OUT_UP, snap=True), RB, SB, 0.0025))
    return merge(*trim), merge(*glass), merge(*bright)


def build_pillar_feet():
    """chrome pillar-foot mouldings: the reveal carried down each windshield and backlight pillar corner onto the belt, where
    the greenhouse corner meets the deck and the cowl"""
    out = []
    for front in (True, False):
        y0 = y_where_h(0.0015, front); y1 = y_where_h(0.09, front)
        for side in (1, -1):
            path = []
            for y in np.linspace(y0, y1, 14):
                w = upper(y, 120, 40)['wall']; p = w[-1]
                path.append((side * (p[0] + 0.004), y, p[1] + 0.004))
            out.append(tube(np.array(path), 0.0065, 8, cap=True))
    return merge(*out)


BVH = None
def hit(p, d):
    loc, nrm, _, _ = BVH.ray_cast(Vector(tuple(map(float, p))), Vector(tuple(map(float, d))))
    if loc is None: return None, None
    n = np.array(nrm); n = n if np.dot(n, d) < 0 else -n
    return np.array(loc), n


def ray_grid(us, vs, f, d, off):
    Gr = np.zeros((len(vs), len(us), 3)); Nn = np.zeros_like(Gr)
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            p, n = hit(f(u, v), d)
            if p is None: p, n = np.array(f(u, v)), -np.asarray(d, float)
            Gr[i, j] = p + n * off; Nn[i, j] = n
    return Gr, Nn


def surf_line(pts, d, off, r, every=2, smooth=5):
    path = []
    pts = list(pts)
    if every > 1: pts = pts[::every] + ([pts[-1]] if (len(pts) - 1) % every else [])
    for p in pts:
        q, n = hit(p, d)
        if q is not None: path.append(q + n * off)
    path = np.array(path)
    if smooth > 1 and len(path) > smooth:
        k = np.ones(smooth) / smooth; h = smooth // 2
        for c in range(3): path[h:-h, c] = np.convolve(path[:, c], k, 'valid')
    return tube(path, r, 4, cap=False)


def section_line(y, side, z_from, off, r, step=None):
    """door shut line at station y following the analytic section exactly, over the crease and the shoulder to the window
    surround (2.6 cm up the greenhouse wall); points over an arch opening are dropped"""
    step = step or (0.006 if Q >= 0.8 else 0.012)
    tc = cut_t(y); t = np.linspace(-math.pi / 2 + 1e-3, tc, 8000)
    x, z = low(y, t); keep = z >= z_from; x, z = x[keep], z[keep]
    w = upper(y, 200, 40)['wall']; Lw = _arc(w); k_ = Lw <= 0.026
    if k_.sum() > 1: x, z = np.r_[x, w[k_][1:, 0]], np.r_[z, w[k_][1:, 1]]
    poly = np.c_[x, z]; seg = np.linalg.norm(np.diff(poly, axis=0), axis=1); L = np.r_[0, np.cumsum(seg)]
    q = np.unique(np.r_[np.arange(0, L[-1], step), L[-1], np.interp(S['crease_z'], z, L) if z[0] < S['crease_z'] < z[-1] else L[-1]])
    P2 = np.c_[np.interp(q, L, x), np.interp(q, L, z)]
    T = np.gradient(P2, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    N = np.c_[T[:, 1], -T[:, 0]]
    zc = float(ZB(y)) + (float(ZT(y)) - float(ZB(y))) * S['ZC']
    N *= np.sign(np.sum(N * (P2 - [0, zc]), axis=1))[:, None]
    runs, cur = [], []
    for (px, pz), (nx, nz) in zip(P2, N):
        p3 = np.array([side * px, y, pz]); n3 = np.array([side * nx, 0, nz])
        qh, nh = hit(p3 + n3 * 0.03, -n3)
        if qh is None or np.linalg.norm(qh - p3) > 0.012:
            if len(cur) > 3: runs.append(cur)
            cur = []; continue
        cur.append(qh + nh * off)
    if len(cur) > 3: runs.append(cur)
    out = []
    for rn in runs:
        rn = np.array(rn); rn[1:-1] = (rn[:-2] + rn[1:-1] + rn[2:]) / 3; out.append(tube(rn, r, 4, cap=False))
    return out


def zbelt(y): return upper(y, 60, 60)['wall'][0, 1]


def swing_line(x, y0, yE, zE, zf, off, r, front=True):
    """a line along the top at x from y0 to the end, round the end turn-over and down to zf on the end face"""
    sg = 1 if front else -1; pts, dirs = [], []
    for y in np.linspace(y0, yE, 60 if Q >= 0.8 else 30): pts.append((x, y, 3.0)); dirs.append((0, 0, -1))
    for ph in np.radians(np.linspace(5, 85, 12 if Q >= 0.8 else 8)):
        u = np.array([0, sg * math.sin(ph), math.cos(ph)]); pts.append(tuple(np.array([x, yE, zE]) + u)); dirs.append(tuple(-u))
    path = []
    for p_, d_ in zip(pts, dirs):
        q, n = hit(p_, d_)
        if q is not None and (not path or np.linalg.norm(q + n * off - path[-1]) > 1e-4): path.append(q + n * off)
    q, n = hit((x, sg * 4.0, zf), (0, -sg, 0))
    if q is not None: path.append(q + n * off)
    return tube(np.array(path), r, 4, cap=False)


def build_shut_lines():
    lines = []; r, off = 0.0028, 0.0016
    ev = 2 if Q >= 0.8 else 4
    yf, yr = S['door_y']; zsill = 0.255
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        for y in ((yf, yr) if abs(S['door_b'] - yr) < 0.03 else (yf, S['door_b'] + 0.012, S['door_b'] - 0.012, yr)):
            lines += section_line(y, s, zsill, off, r, None if Q >= 0.8 else 0.016)
        lines.append(surf_line([(X, y, zsill) for y in np.linspace(yf, yr, 90)], d, off, r, every=ev))
    # hood: across the cowl, along both fender tops, round the nose and across the grille face over the grille
    hx = S['hood_x']; y0, y1 = S['hood_y']; zf = S['hood_front_z']
    lines.append(surf_line([(x, y0, 3.0) for x in np.linspace(-hx, hx, 80)], (0, 0, -1), off, r, every=ev))
    for s in (1, -1): lines.append(swing_line(s * hx, y0, S['nose'] - 0.03, float(ZT(S['nose'])) - 0.03, zf, off, r, True))
    lines.append(surf_line([(x, 4.0, zf) for x in np.linspace(-hx, hx, 80)], (0, -1, 0), off, r, every=ev))
    # deck lid: across behind the backlight, both sides, round the tail and across the tail panel over the plate
    yd0, _, dx = S['deck']; zd = S['deck_z']
    lines.append(surf_line([(x, yd0, 3.0) for x in np.linspace(-dx, dx, 80)], (0, 0, -1), off, r, every=ev))
    for s in (1, -1): lines.append(surf_line([(s * dx, y, 3.0) for y in np.linspace(yd0, S['tail'] + 0.035, 80)], (0, 0, -1), off, r, every=ev))
    lines.append(surf_line([(x, S['tail'] + 0.035, 3.0) for x in np.linspace(-dx, dx, 80)], (0, 0, -1), off, r, every=ev))
    return merge(*lines)


def build_handles():
    out = []
    for yr in ((S['door_y'][1],) if abs(S['door_b'] - S['door_y'][1]) < 0.03 else (S['door_b'] + 0.012, S['door_y'][1])):     # one handle a side on the two-door
        for s in (1, -1):
            p, n = hit((3.0 * s, yr + 0.13, S['crease_z'] + 0.03), (-s, 0, 0))
            V, F = rbox((0, 0, 0), (0.022, 0.15, 0.026), 0.010, 4); out.append((V + p + n * 0.008, F))
            V, F = rbox((0, 0, 0), (0.018, 0.022, 0.022), 0.008, 3); out.append((V + p + n * 0.012 + [0, 0.05, 0], F))   # push button
    return merge(*out)


def build_mirrors():
    """chrome round door mirrors on a short stalk, on each front door just behind the windshield pillar foot (photos)"""
    parts = []
    for s in (1, -1):
        y0 = Y_WS0 - 0.10
        p, n = hit((3.0 * s, y0, S['crease_z'] + 0.055), (-s, 0, 0))
        foot = rbox((0, 0, 0), (0.025, 0.07, 0.04), 0.01, 3); foot = (np.asarray(foot[0]) + p + n * 0.006, foot[1])
        hc_ = p + n * 0.04 + [0, 0, 0.05]
        stalk = tube([p + n * 0.012, p + n * 0.025 + [0, 0, 0.025], hc_ + [-s * 0.01, 0.01, -0.022]], 0.006, 10)
        V, F = lathe([(0.0, 0.02), (0.026, 0.018), (0.037, 0.011), (0.04, 0.0), (0.04, -0.004), (0.0, -0.004)], 24, 'y')
        head = (np.asarray(V) + hc_ + [0, 0.012, 0], F)
        V, F = lathe([(0.0, 0.0), (0.036, 0.0), (0.036, -0.003), (0.0, -0.003)], 24, 'y')
        gl = (np.asarray(V) + hc_ + [0, 0.0065, 0], F)
        parts.append((s, [foot, stalk, head], gl))
    return parts


def kit_on_face(Pp, x, z, out, y_from=4.0, sink=0.0, rear=False):
    d = (0, 1, 0) if rear else (0, -1, 0); yf = -abs(y_from) if rear else abs(y_from)
    q, n = hit((x, yf, z), d); n = np.array([0.0, -d[1], 0.0]) if n is None else n
    for k, vfs in Pp.items():
        for vf in vfs: out.setdefault(k, []).append(LK.place(vf, q - n * sink, n))


def text_outline(txt, size, shear=0.0, bold=False):
    """flat glyph mesh of txt (x along the text, y up, centred), from a Blender text curve (built-in font)"""
    cu = bpy.data.curves.new('t_' + txt, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.shear = shear; cu.resolution_u = 3; cu.fill_mode = 'BOTH'
    if bold: cu.offset = 0.004
    o = bpy.data.objects.new('t_' + txt, cu); G.COLL.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); F = [tuple(t.vertices) for t in me.loop_triangles]
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return V, F


def fit_w(VF, width):
    V, F = VF; V = np.asarray(V, float).copy()
    c = (V.min(0) + V.max(0)) / 2; k = width / (V[:, 0].max() - V[:, 0].min())
    V[:, :2] = (V[:, :2] - c[:2]) * k; V[:, 2] = 0; return V, F


def solid(VF, t):
    """extrude a flat glyph mesh (x, y) by t along +z (a raised chrome emblem): top, bottom and side walls"""
    V, F = VF; V = np.asarray(V, float); n = len(V)
    edges = {}
    for f in F:
        for i in range(3):
            e = (f[i], f[(i + 1) % 3]); k = tuple(sorted(e)); edges[k] = None if k in edges else e
    W = [(e[1], e[0], e[0] + n, e[1] + n) for e in edges.values() if e is not None]
    Vt = np.r_[V, V + [0, 0, t]]
    return Vt, [tuple(reversed(f)) for f in F] + [(a + n, b + n, c + n) for a, b, c in F] + W


def on_face(VF, x, z, rear=False, off=0.002, up_slope=False):
    """lay a raised emblem (x across, y up, z out) on the front (or rear) face at (x, z) by ray casts per vertex"""
    V, F = VF; out = []; sg = -1 if rear else 1
    for u, v, w in V:
        xx = x + (u if rear else -u)          # read from in front of / behind the car
        p, n = hit((xx, sg * 4.0, z + v), (0, -sg, 0))
        if p is None: p, n = np.array([xx, sg * S['nose'], z + v]), np.array([0, sg, 0.0])
        out.append(p + n * (off + w))
    return np.array(out), F


def on_top(VF, x, y, off=0.002, rot=0.0):
    """lay a raised emblem on a top surface (hood / deck), text reading from the side the car faces (x across, y along)"""
    V, F = VF; out = []
    c, s_ = math.cos(rot), math.sin(rot)
    for u, v, w in V:
        uu, vv = c * u - s_ * v, s_ * u + c * v
        p, n = hit((x + uu, y + vv, 3.0), (0, 0, -1)); out.append(p + n * (off + w))
    return np.array(out), F


def on_side(VF, s, yc, zc, off=0.002):
    V, F = VF; out = []
    for u, v, w in V:
        p, n = hit((3.0 * s, yc + s * u, zc + v), (-s, 0, 0)); out.append(p + n * (off + w))
    return np.array(out), F


def build_front():
    """1963 Comet face: quad round headlamps side by side (inner + outer each side) in chrome bezels, set in a full-width
    concave mesh grille with a chrome surround; the photographed car has LED halo inserts (a lit ring in each lamp)"""
    out = {}
    LKH = {'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
           'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'}
    R, zc = 0.071, S['lamp_z']                   # 5-3/4 in sealed beams (published lamp size for '62-'63 Comet quads)
    # grille first: full width, sunk 3 cm into the face so it reads as a recess
    # v3 (Edgar's photos): Lincoln-style grille: six sections split by heavier bars and a centre bar, fine vertical bars between
    # v3.6 (Edgar 2026-12-04, straight front photo 19354): the heavy section bars only run between the headlamp pods: a centre
    # bar, posts at +-0.20 and +-0.41 m (four sections) and one horizontal mid bar (two rows); fine mesh fills the full width
    G_ = LK.egg_crate_grille(0.84, 0.205, 0.02, 0.020, rows=2, cols=4, depth=0.06, bar=0.009, recess=0.012, q=Q)
    kit_on_face(G_, 0.0, zc, out, sink=0.03)
    fine = LK.egg_crate_grille(1.52, 0.19, 0.02, 0.01, rows=(9 if Q >= 0.8 else 6), cols=(64 if Q >= 0.8 else 36), depth=0.06, bar=0.0035, recess=0.022, q=Q)
    kit_on_face({'grille_mesh': fine['grille_bars']}, 0.0, zc, out, sink=0.03)                  # fine bright mesh behind the section bars
    for s in (1, -1):
        for x in S['lamp_x']:
            q_, n_ = hit((s * x, 4.0, zc), (0, -1, 0))
            yf = q_[1] - 0.03 + 0.06                                # lamps stand 3 cm proud of the grille bars
            Pl = {LKH[k]: v for k, v in LK.round_lamp(R, depth=0.08, rim=0.012, q=Q).items()}
            for k, vfs in Pl.items():
                for V_, F_ in vfs: out.setdefault(k, []).append(LK.place((V_, F_), np.array([s * x, yf, zc]), np.array([0.0, 1.0, 0.0])))
            seg = 40 if Q >= 0.8 else 24
            V_, F_ = lathe([(R + 0.008, -0.07), (R + 0.022, -0.06), (R + 0.024, -0.004), (R + 0.018, 0.010), (R + 0.006, 0.012),
                            (R + 0.002, 0.004)], seg, 'y')     # deep chrome bezel cup round each lamp
            out.setdefault('lamp_head_bezel', []).append((np.asarray(V_) + [s * x, yf, zc], F_))
            V_, F_ = lathe([(R * 0.80, 0.0), (R * 0.86, 0.0), (R * 0.86, 0.003), (R * 0.80, 0.003)], seg, 'y')   # LED halo ring
            out.setdefault('lamp_head_halo', []).append((np.asarray(V_) + [s * x, yf + 0.004, zc], F_))
        # v3.6 (photo 19354): each pair of lamps sits in its own chrome pod, a rounded loop round both bezels
        xm_ = s * (S['lamp_x'][0] + S['lamp_x'][1]) / 2; wp = (S['lamp_x'][1] - S['lamp_x'][0]) + 2 * (R + 0.024) + 0.002; hp = 2 * (R + 0.024) + 0.012
        q_, n_ = hit((xm_, 4.0, zc), (0, -1, 0))
        pod = LK.frame_ring(wp, hp, hp / 2 - 0.004, [(0.0, -0.05), (0.002, -0.02), (0.006, 0.0), (0.005, 0.008), (0.001, 0.010), (0.0, 0.004)], 10 if Q >= 0.8 else 5)
        out.setdefault('lamp_head_bezel', []).append(LK.place(pod, np.array([xm_, q_[1] - 0.03 + 0.045, zc]), np.array([0.0, 1.0, 0.0])))
    # v3.4 (Edgar, straight front photo 19354): a narrow, vertically ribbed bright trim on each front corner just outside the
    # outer headlamp, wrapping round the fender end: a stack of thin horizontal chrome ribs, each following the corner surface
    tips = []
    xo = S['lamp_x'][1] + R + 0.040                 # v3.6: clear of the new headlamp pod
    for s in (1, -1):
        piv = np.array([s * (xo - 0.06), S['nose'] - 0.09])
        for k in range(9 if Q >= 0.8 else 7):
            z = zc - 0.068 + k * 0.136 / ((9 if Q >= 0.8 else 7) - 1)
            pts = []
            for th in np.radians(np.linspace(8, 70, 12 if Q >= 0.8 else 7)):
                d = np.array([s * math.sin(th), math.cos(th), 0.0])
                o_ = np.array([piv[0], piv[1], z]) + d * 0.5
                q_, n_ = hit(tuple(o_), tuple(-d))
                if q_ is not None and abs(q_[0]) >= xo - 0.012: pts.append(q_ + n_ * 0.0035)
            if len(pts) >= 2: tips.append(tube(np.array(pts), 0.0045, 6, cap=True))
    out['trim_fender_tips'] = tips
    # "Comet" script on the hood lip, right side (photos)
    sc_ = solid(fit_w(text_outline('Comet', 0.1, shear=0.28), 0.17), 0.004)
    out['badge_script_front'] = [on_face(sc_, -0.46, S['hood_front_z'] + 0.055, off=0.001)]
    return out


def bumper(half_w, face_h, wrap, wrap_r, depth, rear=False):
    V, F = LK.channel_bumper(half_w, face_h, wrap=wrap, wrap_r=wrap_r, depth=depth, q=Q)['bumper_front'][0]
    if rear: V = np.asarray(V) * [-1, -1, 1]; F = [tuple(reversed(f)) for f in F]
    return np.asarray(V), F


BUMPER_RIBS = []
RB_V = []
def build_bumpers():
    """wraparound chrome bumpers (front: plain blade with park lamps set in it, plate in the centre; rear: deeper blade)"""
    yF = S['nose'] + 0.075; zF = 0.43
    fb = bumper(0.90, 0.16, 0.24, 0.20, 0.075)
    # v3.6 (photo 19354): the front blade bows forward in plan and its ends curve back round the fender corners
    fbV = np.asarray(fb[0]).copy(); fbV[:, 1] -= 0.05 * np.clip(np.abs(fbV[:, 0]) / 0.9, 0, 1) ** 2
    fb = (fbV + [0, yF + 0.02, zF], fb[1])
    guards = []
    yR = S['tail'] - 0.07; zR = S['rear_bumper_z']
    # v3.4 (Edgar's straight rear photo 19356): a deep chrome bumper whose top sits just under the lamp band (only a thin
    # body-colour strip between them), wrapping round the corners; the plate hangs under its centre
    rb = bumper(0.90, S['rear_bumper_h'], 0.28, 0.10, 0.085, rear=True); rb = (rb[0] + [0, yR, zR], rb[1])
    RB_V.append(np.asarray(rb[0]))
    br = []
    for x in (-0.46, 0.46):
        br.append(rbox((x, (S['nose'] - 0.05 + yF - 0.06) / 2, zF - 0.02), (0.07, yF - 0.06 - S['nose'] + 0.05, 0.07), 0.01, 3))
        br.append(rbox((x, (S['tail'] + 0.05 + yR + 0.06) / 2, zR - 0.02), (0.07, S['tail'] + 0.05 - yR - 0.06, 0.07), 0.01, 3))
    plate = rbox((0, yF + 0.016, zF - 0.03), (0.30, 0.006, 0.15), 0.006, 3)
    pocket = rbox((0, yF + 0.009, zF - 0.03), (0.33, 0.01, 0.17), 0.008, 3)
    for x in (-0.58, 0.58):                                   # rectangular park lamps in the front bumper (photo 06)
        guards.append(rbox((x, yF + 0.006, zF - 0.045), (0.12, 0.02, 0.05), 0.008, 3))
    # v3.4 (photos 19354 / 19356): a ribbed bright insert along the top of each bumper's centre
    for (yy, zz, fwd) in ((yF + 0.007, zF + 0.050, 1.0), (yR - 0.007, zR + S['rear_bumper_h'] / 2 - 0.035, -1.0)):
        rib = LK.lens_grid(0.42 if fwd > 0 else 0.46, 0.026, 0.006, 0.004, 3, 3, dome=0.003, ribs=0, flutes=(40 if Q >= 0.8 else 22), flute_h=0.0022)
        BUMPER_RIBS.append(LK.place(rib, np.array([0.0, yy, zz]), np.array([0.0, fwd, 0.0])))
    return fb, rb, merge(*guards), merge(*br), plate, pocket


def build_deck_lip():
    """v3.2 (Edgar 2026-11-29, photo 19800): the deck lid's trailing edge overhangs the tail panel, so the lamp band sits tucked
    under it in shadow. A body-colour lip continues the rolled-down deck surface about 5 cm past the tail and turns down over
    the band in a tight round (no edge sharper than the body's own lines); depth and thickness ease to nothing at the quarter
    corners so it blends into them."""
    xm = float(HW(S['tail'])) - 0.03; nx = max(48, int(140 * Q)); ov = 0.050; th = 0.028; r = 0.011
    # profile in (back, down) metres for full size: top runs back, rounds over the edge, face down, rounds under, runs forward
    pr = [(-0.035, 0.002), (0.0, 0.0)]
    for k in range(1, 6): pr.append((ov * k / 6, 0.0025 * (k / 6) ** 2))
    for a in np.linspace(0, math.pi / 2, 7)[1:]: pr.append((ov - r + r * math.sin(a), 0.0025 + r - r * math.cos(a)))
    for a in np.linspace(math.pi / 2, math.pi, 7)[1:]: pr.append((ov - r + r * math.sin(a), th - r - r * math.cos(a)))
    for k in range(1, 5): pr.append((ov - r - (ov - r + 0.035) * k / 4, th))
    rows = []
    for x in np.linspace(-xm, xm, nx):
        u = abs(x) / xm; f = 1 - 0.8 * (lambda t: t * t * (3 - 2 * t))(float(np.clip((u - 0.74) / 0.26, 0, 1)))
        y0 = S['tail'] + 0.035
        q, n = hit((x, y0, 3.0), (0, 0, -1))
        zt_ = (q[2] if q is not None else float(ZT(y0))) - 0.001
        rows.append([(x, y0 - (b_ * f if b_ > 0 else b_), zt_ - d_ * max(f, 0.08)) for b_, d_ in pr])
    R = np.array(rows); nr, npf = R.shape[0], R.shape[1]
    V = R.reshape(-1, 3); F = []
    for i in range(nr - 1):
        for j in range(npf - 1):
            a, b, c, e = i * npf + j, i * npf + j + 1, (i + 1) * npf + j + 1, (i + 1) * npf + j
            F += [(a, c, b), (a, e, c)]
    for i in (0, nr - 1):                                        # small end caps where the lip dies into the quarter corners
        base = i * npf
        for j in range(1, npf - 1): F.append((base, base + j + 1, base + j) if i else (base, base + j, base + j + 1))
    return V, F

def build_rear():
    """horizontal lamp band across the tail: three round red lamps a side in a chrome housing at the fin ends, a ribbed chrome
    centre panel between them (back-up lamps behind it), plate on the bumper, "Comet" script and deck emblem"""
    out = {}
    zc = S['tail_lamp_z']; Rl = 0.042
    LKT = {'lamp_drive_housing': 'lamp_tail_bucket', 'lamp_drive_rim': 'lamp_tail_bezel', 'lamp_drive_reflector': 'lamp_tail_reflector',
           'lamp_drive_bulb': 'lamp_tail_bulb', 'lamp_drive': 'lamp_tail'}
    # v3.6 (Edgar 2026-12-04, straight rear photo 19356 and rear three-quarter 19351): the whole tail band is ONE assembly. A single
    # continuous chrome surround runs corner to corner round a dark housing; inside it, from each corner in: a red lens field
    # carrying three round lamps (chrome tubes standing out of the red), two fine-mesh grille panels, and the ribbed centre
    # panel, split by chrome posts. Proportions from the photo (body 1.79 m wide): band 0.11 m tall, red field 0.49..0.84 m out,
    # lamps at 0.555 / 0.675 / 0.795 m, posts at 0.105 / 0.30 / 0.49 m, centre panel 0.20 m wide.
    hh_ = 0.11; XO = 0.84; XR = 0.49; POSTS = (0.105, 0.30, XR); Rl = 0.036
    zt_, zb_ = zc + hh_ / 2, zc - hh_ / 2

    def surf_pt(x, z, off):
        q_, n_ = hit((x, -4.0, z), (0, 1, 0))
        return None if q_ is None else q_ + n_ * off

    def surf_strip(x0, x1, z0, z1, off, nx, nz):
        pts_ = [surf_pt(x, z, off) for z in np.linspace(z0, z1, nz) for x in np.linspace(x0, x1, nx)]
        if any(p_ is None for p_ in pts_): return None
        V_ = np.array(pts_, float); F_ = []
        for i in range(nz - 1):
            for j in range(nx - 1):
                a_, b_, c_, d_ = i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j
                F_ += [(a_, b_, c_), (a_, c_, d_)]
        return V_, F_

    nx_ = max(36, int(160 * Q))
    hs = surf_strip(-XO - 0.004, XO + 0.004, zb_ - 0.006, zt_ + 0.006, 0.003, nx_, 5)
    if hs: out.setdefault('tail_panel_housing', []).append(hs)
    # one chrome surround, a closed loop round the band, standing proud of the housing
    loop = []
    rc = 0.016
    for x in np.linspace(-XO + rc, XO - rc, nx_): loop.append(surf_pt(x, zt_, 0.010))
    for a in np.linspace(math.pi / 2, -math.pi / 2, 9)[1:-1]: loop.append(surf_pt(XO - rc + rc * math.cos(a), zc + (hh_ / 2) * math.sin(a), 0.010))
    for x in np.linspace(XO - rc, -XO + rc, nx_): loop.append(surf_pt(x, zb_, 0.010))
    for a in np.linspace(-math.pi / 2, math.pi / 2, 9)[1:-1]: loop.append(surf_pt(-XO + rc - rc * math.cos(a), zc + (hh_ / 2) * math.sin(a), 0.010))
    loop = [p_ for p_ in loop if p_ is not None]; loop.append(loop[0])
    out.setdefault('tail_panel_chrome', []).append(tube(np.array(loop), 0.0065, 10 if Q >= 0.8 else 7, cap=False))
    for s in (1, -1):
        for xp in POSTS:                                         # chrome posts dividing the band
            pp = [surf_pt(s * xp, z, 0.009) for z in np.linspace(zb_ + 0.002, zt_ - 0.002, 12)]
            pp = [p_ for p_ in pp if p_ is not None]
            if len(pp) > 2: out['tail_panel_chrome'].append(tube(np.array(pp), 0.0045, 8))
        # the red lens field, following the tail surface, inside the surround
        rf = surf_strip(s * (XR + 0.006), s * (XO - 0.004), zb_ + 0.003, zt_ - 0.003, 0.008, max(24, int(60 * Q)), 4)
        if rf:
            V_, F_ = rf
            if s < 0: F_ = [tuple(reversed(f)) for f in F_]
            out.setdefault('lamp_tail_band', []).append((V_, F_))
        for x in (0.555, 0.675, 0.795):
            q_, n_ = hit((s * x, -4.0, zc), (0, 1, 0))
            if q_ is None: continue
            Pl = {LKT[k]: v for k, v in LK.round_lamp(Rl, depth=0.05, rim=0.008, q=Q).items()}
            for k, vfs in Pl.items():
                for V_, F_ in vfs: out.setdefault(k, []).append(LK.place((V_, F_), q_ + n_ * 0.026, n_))
            # each lamp is a chrome tube standing out of the red field, lens deep inside (photo 19351)
            sl = lathe([(Rl + 0.004, -0.004), (Rl + 0.009, 0.004), (Rl + 0.010, 0.040), (Rl + 0.007, 0.046), (Rl + 0.002, 0.044),
                        (Rl + 0.001, 0.010)], 24 if Q >= 0.8 else 14, 'y')
            out.setdefault('lamp_tail_bezel', []).append(LK.place(sl, q_ + n_ * 0.012, n_))
        # two fine-mesh grille panels per side between the centre panel and the red field
        for x0, x1 in ((POSTS[0], POSTS[1]), (POSTS[1], POSTS[2])):
            sw = x1 - x0
            gc = LK.egg_crate_grille(sw - 0.016, hh_ - 0.018, 0.006, 0.008, rows=(7 if Q >= 0.8 else 5), cols=(18 if Q >= 0.8 else 12),
                                     depth=0.018, bar=0.0028, recess=0.003, q=Q)
            kit_on_face({'tail_' + k: v for k, v in gc.items()}, s * (x0 + x1) / 2, zc, out, rear=True, sink=-0.002)
    # ribbed chrome centre panel (back-up lamps behind it)
    kit_on_face({'tail_panel_ribs': [LK.lens_grid(2 * POSTS[0] - 0.014, hh_ - 0.016, 0.006, 0.006, 3, 3, dome=0.006, flutes=(30 if Q >= 0.8 else 16), flute_h=0.0022)]},
                0.0, zc, out, rear=True, sink=-0.004)
    plate = {}
    kit_on_face({'plate_pocket': [LK.frame_ring(0.31, 0.15, 0.012, [(0.012, -0.004), (0.012, 0.012), (0.007, 0.015), (0.0, 0.013), (0.0, 0.002)], 4)],
                 'plate': [rbox((0, 0.006, 0), (0.30, 0.006, 0.14), 0.006, 3)]}, 0.0, S['rear_bumper_z'] - S['rear_bumper_h'] / 2 + 0.045, plate, rear=True, y_from=4.0)
    # v3.6 (photo 19356): the plate is bolted to the lower face of the bumper at its centre, its bottom edge just below the bumper
    zp = S['rear_bumper_z'] - S['rear_bumper_h'] / 2 + 0.045
    BV = RB_V[0]; m_ = (np.abs(BV[:, 0]) < 0.2) & (np.abs(BV[:, 2] - zp) < 0.075)
    y_pl = float(BV[m_, 1].min()) - 0.012 if m_.any() else S['tail'] - 0.07 - 0.035
    dy = y_pl - float(np.mean(np.asarray(plate['plate'][0][0])[:, 1]))
    for k in list(plate):
        plate[k] = [(np.asarray(V_) + [0, dy, 0], F_) for V_, F_ in plate[k]]
    hd = {}
    sc_ = solid(fit_w(text_outline('Comet', 0.1, shear=0.28), 0.19), 0.004)
    hd['badge_script_rear'] = [on_top(sc_, 0.48, S['tail'] + 0.10, off=0.001, rot=0.0)]
    # v3.4 (photo 19356): upright crest badge on the deck centre and the trunk lock in the lip face below it
    em = rbox((0, 0, 0), (0.045, 0.085, 0.010), 0.008, 3); em2 = rbox((0, 0, 0.006), (0.030, 0.062, 0.006), 0.005, 3)
    p, n = hit((0.0, S['tail'] + 0.20, 3.0), (0, 0, -1))
    hd['deck_emblem'] = [(np.asarray(em[0]) + p + n * 0.004, em[1]), (np.asarray(em2[0]) + p + n * 0.004, em2[1])]
    lk = lathe([(0.0, 0.009), (0.009, 0.009), (0.011, 0.005), (0.011, 0.0), (0.0, 0.0)], 20 if Q >= 0.8 else 12, 'y')
    hd['deck_emblem'].append(LK.place(lk, np.array([0.0, S['tail'] + 0.035 - 0.050 - 0.0015, 0.846]), np.array([0.0, -1.0, 0.0])))   # on the lip's rear face
    ex = []
    for s in (1, -1):
        V, F = lathe([(0.0, 0.0), (0.032, 0.0), (0.032, 0.18), (0.029, 0.185), (0.026, 0.18), (0.026, 0.01), (0.0, 0.01)], 20, 'y')
        ex.append((xf(V, rotm('Z', math.pi), (s * 0.50, S['tail'] + 0.27, 0.27)), F))
    return out, plate, hd, merge(*ex)


def build_fin_tips():
    """the pointed fin ends: each fin's top outer edge runs on 8 cm past the tail panel to a point (photos 3, 4, 9)"""
    out = []
    for s in (1, -1):
        y0 = S['tail'] + 0.12
        xs = np.linspace(0.70, 0.90, 200)
        zt = []
        for x in xs:
            q, n = hit((s * x, y0, 3.0), (0, 0, -1)); zt.append(q[2] if q is not None else 0)
        zt = np.array(zt); i = int(np.argmax(zt)); xc, zc = xs[i], zt[i]
        rings = []
        for t, (w_, h_) in zip(np.linspace(0, 1, 9), [(0.04, 0.034), (0.04, 0.034), (0.038, 0.032), (0.035, 0.029), (0.03, 0.025), (0.024, 0.02), (0.017, 0.014), (0.01, 0.008), (0.003, 0.003)]):
            y = y0 - (0.12 + 0.04) * t
            a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
            rings.append(np.c_[s * (xc - 0.012 + w_ / 2 * np.cos(a)), np.full(20, y), zc - h_ / 2 - 0.004 + h_ / 2 * np.sin(a) - 0.01 * t])
        out.append(loft(rings, cap0=True, cap1=True))
    return merge(*out)


def build_spears():
    """side brightwork (photos): three chrome hash marks on each front fender, a chrome spear on each rear quarter that starts
    thin on the rear door and widens to the fin end with a dark insert carrying COMET letters, a rocker moulding, a small
    snake emblem on each front fender (owner's add-on, kept generic: an oval chrome badge)"""
    sp, wedge, letters = [], [], []; off = 0.004
    yh = S['wheel_front'][1]
    for s in (1, -1):
        for k in range(3):                                         # hash marks behind the front arch, each a slim tapered chrome bar
            y0 = yh - 0.27 - 0.165 * k
            path = []
            for y in np.linspace(y0 + 0.07, y0 - 0.07, 12):
                q, n = hit((3.0 * s, y, S['crease_z'] - 0.06), (-s, 0, 0))
                if q is not None: path.append(q + n * off)
            sp.append(tube(np.array(path), np.r_[np.linspace(0.004, 0.0075, 6), np.linspace(0.0075, 0.005, 6)], 8 if Q >= 0.8 else 6))
        y0 = S['door_y'][1] - 0.03; y1 = S['tail'] + 0.05
        yw = np.linspace(y0, y1, max(24, int(80 * Q)))
        zt = lambda y: S['crease_z'] - 0.012
        zb = lambda y: S['crease_z'] - 0.020 - 0.075 * ((y0 - y) / (y0 - y1)) ** 1.2
        up, lo = [], []
        for y in yw:
            q, n = hit((3.0 * s, y, zt(y)), (-s, 0, 0)); up.append(q + n * off)
            q, n = hit((3.0 * s, y, zb(y)), (-s, 0, 0)); lo.append(q + n * off)
        lo = np.array(lo); up = np.array(up)
        sp.append(tube(np.r_[lo[::-1], up], 0.005, 8 if Q >= 0.8 else 6))
        rows = []
        for y in yw[1:]:
            col = []
            for z in np.linspace(zb(y) + 0.004, zt(y) - 0.004, 6):
                q, n = hit((3.0 * s, y, z), (-s, 0, 0)); col.append(q + n * 0.002)
            rows.append(col)
        V, F = patch(np.array(rows))
        if s < 0: F = [tuple(reversed(f)) for f in F]
        wedge.append((V, F))
        # COMET letters in the insert near the tail
        yl = S['tail'] + 0.36; zl = (zt(yl) + zb(yl)) / 2
        word = solid(fit_w(text_outline('C O M E T', 0.05, bold=True), 0.22), 0.0035)
        letters.append(on_side(word, s, yl, zl, off=0.0035))
        # oval chrome badge on the front fender behind the arch (the photographed car's snake badge, kept generic)
        V, F = lathe([(0.0, 0.004), (0.02, 0.0035), (0.03, 0.0)], 16, 'z'); V = np.asarray(V) * [1, 1.6, 1]
        sp.append(on_side((np.c_[V[:, 1], V[:, 0], V[:, 2]], F), s, yh - 0.62, 0.55, off=0.002))
    # rocker moulding between the arches
    yf, yr = S['wheel_front'][1] - S['arch_r'] - 0.03, S['wheel_rear'][1] + S['arch_r'] + 0.03
    for s in (1, -1):
        path = []
        for y in np.linspace(yf, yr, max(20, int(60 * Q))):
            q, n = hit((3.0 * s, y, 0.27), (-s, 0, 0))
            if q is not None: path.append(q + n * 0.003)
        sp.append(tube(np.array(path), 0.0055, 8))
    return merge(*sp), merge(*wedge), merge(*letters)


def build_hood_trim():
    """chrome hood ornament spear at the front centre of the hood, black cowl vent grille ahead of the windshield, a fender
    antenna on the left fender, fuzzy dice on the mirror (photos)"""
    out, vent, dice = [], [], []
    path = []
    ys = np.linspace(S['nose'] - 0.10, S['nose'] - 0.42, 20)
    for y in ys:
        q, n = hit((0.0, y, 3.0), (0, 0, -1)); path.append(q + n * 0.004)
    rr = 0.004 + 0.007 * np.sin(np.linspace(0.05, 1, len(ys)) * math.pi) ** 0.7
    out.append(tube(np.array(path), rr, 10 if Q >= 0.8 else 6))
    # antenna: chrome base on the left front fender top + thin mast
    p, n = hit((-0.80, Y_WS0 + 0.18, 3.0), (0, 0, -1))
    out.append(lathe([(0.0, 0.0), (0.016, 0.0), (0.012, 0.02), (0.005, 0.03), (0.0, 0.03)], 16, 'z')); out[-1] = (np.asarray(out[-1][0]) + p, out[-1][1])
    out.append(tube([p + [0, 0, 0.02], p + [0, -0.03, 0.42]], np.array([0.003, 0.0018]), 6))
    # cowl vent: a black louvre panel across the cowl
    rows = []
    for y in np.linspace(Y_WS0 + 0.13, Y_WS0 + 0.05, 4):
        col = []
        for x in np.linspace(-0.38, 0.38, 20):
            q, n = hit((x, y, 3.0), (0, 0, -1)); col.append(q + n * 0.0025)
        rows.append(col)
    vent.append(patch(np.array(rows)))
    for x in np.linspace(-0.36, 0.36, 26):
        V, F = rbox((0, 0, 0), (0.008, 0.07, 0.006), 0.002, 1)
        q, n = hit((x, Y_WS0 + 0.09, 3.0), (0, 0, -1)); out.append((np.asarray(V) + q + n * 0.005, F))
    # fuzzy dice hanging from the windshield header (photos), two soft white cubes on a cord
    yt = y_where_h(S['roof_full'] - 0.03, True); zr = float(ZT(yt)) + hc(yt) - 0.05
    top = np.array([0.0, yt - 0.06, zr])
    for k, (dx, dz, a) in enumerate(((-0.035, -0.17, 0.4), (0.04, -0.21, -0.5))):
        c = top + [dx, -0.02, dz]
        V, F = rbox((0, 0, 0), (0.07, 0.07, 0.07), 0.018, 3)
        dice.append((xf(V, rotm('Z', a) @ rotm('X', 0.3), tuple(c)), F))
        dice.append(tube([top, c + [0, 0, 0.035]], 0.0015, 4))
    return merge(*out), merge(*vent), merge(*dice)


# ------------------------------------------------------------------ interior: door cards, floor, dash, bench seats, steering wheel, headliner
def build_interior():
    trim, seat, carpet, head, wheel_ = [], [], [], [], []
    ys = np.linspace(Y_WS0 - 0.06, max(Y_BL0 + 0.05, S['wheel_rear'][1] + S['arch_r'] + 0.03), max(16, int(46 * Q)))   # stop ahead of the rear arch
    for s in (1, -1):
        rows = []
        for y in ys:
            zb_ = zbelt(y); t = np.linspace(-0.2, cut_t(y), 600); x, z = low(y, t)
            m = (z > 0.38) & (z < zb_ - 0.006)
            xs, zs = x[m], z[m]; k = np.linspace(0, len(xs) - 1, 10).astype(int)
            col = [(s * (xs[i] - 0.05), y, zs[i]) for i in k]
            col.append((s * (xs[-1] - 0.05), y, zb_ - 0.012)); col.append((s * (xs[-1] - 0.008), y, zb_ - 0.012))
            rows.append(col)
        V, F = patch(np.array(rows))
        if s < 0: F = [tuple(reversed(f)) for f in F]
        trim.append((V, F))
    hwc = 0.80
    yw = S['wheel_rear'][1] + S['arch_r'] + 0.02
    carpet.append(rbox((0, (Y_WS0 - 0.04 + yw) / 2, 0.40), (2 * hwc, Y_WS0 - 0.04 - yw, 0.03), 0.01, 3))
    carpet.append(rbox((0, (yw + Y_BL0 + 0.04) / 2, 0.40), (0.9, yw - Y_BL0 - 0.04, 0.03), 0.01, 3))      # between the rear wells
    carpet.append(rbox((0, Y_BL0 + 0.20, zbelt(Y_BL0 + 0.2) - 0.03), (2 * hwc - 0.04, 0.36, 0.02), 0.008, 3))     # parcel shelf
    # dash: padded top under the windshield, face, chrome strip
    yd = Y_WS0 - 0.12
    trim.append(rbox((0, yd, 0.86), (1.22, 0.22, 0.10), 0.035, 5))     # v3.4: 1.22 wide (was 1.56: its ends poked out through the skin at the windshield corners)
    trim.append(rbox((0, yd - 0.07, 0.68), (2 * hwc - 0.06, 0.10, 0.26), 0.03, 4))
    wheel_.append(tube([(-hwc + 0.04, yd - 0.115, 0.79), (hwc - 0.04, yd - 0.115, 0.79)], 0.008, 8))
    trim.append(rbox((0, Y_WS0 - 0.02, 0.58), (2 * hwc, 0.04, 0.45), 0.01, 3))                              # kick panel / firewall
    # bench seats: cushion + back, ivory vinyl with pleats
    for yc, w in ((0.00, 1.30), (-0.86, 1.08)):
        NS = 5 if Q >= 0.8 else 3
        seat.append(rbox((0, yc + 0.06, 0.50), (w, 0.50, 0.15), 0.05, NS))
        back = rbox((0, 0, 0), (w, 0.13, 0.46), 0.05, NS)
        seat.append((xf(back[0], rotm('X', math.radians(-12)), (0, yc - 0.23, 0.79)), back[1]))
        for k in (range(-3, 4) if Q >= 0.8 else range(-3, 4, 2)):
            V, F = rbox((0, 0, 0), (0.012, 0.012, 0.38), 0.005, 2)
            seat.append((xf(V, rotm('X', math.radians(-12)), (k * w / 8, yc - 0.16, 0.80)), F))
    # steering wheel (big thin ivory rim, three spokes, chrome horn ring) and column, driver on the left
    sx, sy, sz = -0.36, yd - 0.33, 0.84; tilt = rotm('X', math.radians(-58))
    a = np.linspace(0, 2 * np.pi, 41)
    rim = tube(np.c_[0.19 * np.cos(a), np.zeros(41), 0.19 * np.sin(a)], 0.013, 8, cap=False)
    wheel_.append((xf(rim[0], tilt, (sx, sy, sz)), rim[1]))
    for aa in (math.pi / 2 + 2.1, math.pi / 2 - 2.1, -math.pi / 2):
        sp = tube([(0, 0, 0), (0.19 * math.cos(aa), 0, 0.19 * math.sin(aa))], 0.008, 6)
        wheel_.append((xf(sp[0], tilt, (sx, sy, sz)), sp[1]))
    col = tube([(sx, sy, sz), (sx, yd - 0.05, 0.76)], 0.024, 10)
    wheel_.append(col)
    # headliner under the roof (between windshield header and backlight header)
    yt = y_where_h(S['roof_full'] - 0.03, True); yt2 = y_where_h(S['roof_full'] - 0.035, False)
    hg = cap_grid(yt - 0.02, yt2 + 0.02, 0.012, max(10, int(30 * Q)), max(8, int(20 * Q)))
    n = orient(surf_normals(hg), hg, OUT_UP); head.append(patch(hg - n * 0.022))
    return merge(*trim), merge(*seat), merge(*carpet), merge(*head), merge(*wheel_)


def build_under():
    parts = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        parts.append(tube([(-x + 0.08, y, z), (x - 0.08, y, z)], 0.035, 12))
    for x in (-0.50, 0.50):
        parts.append(rbox((x, -0.05, 0.27), (0.08, 4.0, 0.08), 0.01, 3))
    parts.append(rbox((0, -1.95, 0.28), (0.9, 0.40, 0.14), 0.03, 3))          # fuel tank
    return merge(*parts)


def build_wells():
    """wheel-well liners: a satin black tub over each wheel so the arches never show the interior or the far side"""
    out = []; R = S['arch_r'] - 0.004
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        a = np.linspace(math.radians(-25), math.radians(205), 40)
        for s in (1, -1):
            rows = []
            for xx in np.linspace(0.40, 0.86, 6):
                rows.append([(s * xx, y + R * math.cos(t), z + 0.02 + R * math.sin(t)) for t in a])
            V, F = patch(np.array(rows))
            if s > 0: F = [tuple(reversed(f)) for f in F]
            out.append((V, F))
            inner = [(s * 0.40, y + R * math.cos(t), z + 0.02 + R * math.sin(t)) for t in a]   # inner wall
            Vi = np.r_[np.array(inner), [[s * 0.40, y, z + 0.02 - 0.05]]]
            Fi = [(len(inner), i, i + 1) for i in range(len(inner) - 1)]
            out.append((Vi, Fi if s < 0 else [tuple(reversed(f)) for f in Fi]))
    return merge(*out)


# ------------------------------------------------------------------ wheels: low-profile tyre on a polished 10-spoke alloy, big disc + blue caliper
def wheel(side):
    R, W, rr = S['tyre_r'], S['tyre_w'], S['rim_r']
    seg = int(64 * Q) // 2 * 2
    sh = 0.018                                            # sidewall shoulder radius
    prof = [(rr + 0.004, W / 2 * 0.86), (rr + 0.03, W / 2 * 0.93), ((rr + R) / 2, W / 2 * 0.985)]
    for a in np.linspace(0, math.pi / 2, 6)[1:]: prof.append((R - sh + sh * math.sin(a), W / 2 - sh + sh * math.cos(a)))
    for x in np.linspace(W / 2 - sh, -(W / 2 - sh), 14):
        prof.append((R - (0.006 if min(abs(x / W - g) for g in (-0.22, -0.07, 0.07, 0.22)) < 0.025 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 6)[1:]: prof.append((R - sh + sh * math.cos(a), -(W / 2 - sh) - sh * math.sin(a)))
    prof += [((rr + R) / 2, -W / 2 * 0.985), (rr + 0.03, -W / 2 * 0.93), (rr + 0.004, -W / 2 * 0.86)]
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.80                                      # face of the wheel (spokes) just inside the tyre's outer bead
    lip = lathe([(rr - 0.012, -W / 2 * 0.80), (rr + 0.006, -W / 2 * 0.86), (rr + 0.006, W / 2 * 0.86), (rr + 0.014, f + 0.010),
                 (rr + 0.004, f + 0.018), (rr - 0.012, f + 0.016), (rr - 0.016, f + 0.004), (rr - 0.02, -W / 2 * 0.6)], seg, 'x')   # polished lip + barrel
    hub = lathe([(0.0, f + 0.032), (0.035, f + 0.031), (0.05, f + 0.024), (0.072, f + 0.016), (0.075, f - 0.02), (0.0, f - 0.02)], 32, 'x')
    spokes = []
    nsp = 5
    for k in range(nsp):                                 # five split pairs = ten slim spokes, slightly dished
        for d in (-0.075, 0.075):
            a = 2 * math.pi * k / nsp + d
            pts = []
            for t in np.linspace(0, 1, 7):
                r_ = 0.06 + (rr - 0.075) * t
                aa = a + d * 0.4 * t
                pts.append((f + 0.02 - 0.014 * t, r_ * math.cos(aa), r_ * math.sin(aa)))
            spokes.append(tube(np.array(pts), np.linspace(0.013, 0.009, 7), 6 if Q < 0.8 else 8))
    nuts = []
    for k in range(5):
        a = 2 * math.pi * (k + 0.5) / 5
        V, F = lathe([(0.0, 0.012), (0.008, 0.012), (0.009, 0.0), (0.0, 0.0)], 8, 'x')
        nuts.append((np.asarray(V) + [f + 0.02, 0.05 * math.cos(a), 0.05 * math.sin(a)], F))
    disc = lathe([(0.075, -0.01), (rr - 0.045, -0.01), (rr - 0.045, 0.012), (0.075, 0.012)], seg, 'x')
    cal = rbox((0, 0, 0), (0.06, 0.12, 0.08), 0.015, 3)
    cal = (np.asarray(cal[0]) + [0.025, -0.10, rr - 0.085], cal[1])     # caliper at the trailing top of the disc
    parts = [tyre, lip, merge(hub, *spokes, *nuts), disc, cal]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


# ------------------------------------------------------------------ assemble
def add(name, VF, m, parent, sharp=None):
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp)


def boolean(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = cutter; m.material_mode = 'TRANSFER'
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)


def arch_cut(o):
    """round arch openings; the rear ones only below the skirt's bottom edge (the skirt is the body panel above it)"""
    for (x, y, z), skirt in ((S['wheel_front'], None), (S['wheel_rear'], None)):
        R = S['arch_r']; zc = z + 0.02; n_ = int(120 * max(Q, 0.6))
        a = np.linspace(0, 2 * np.pi, n_, endpoint=False)
        Pc = np.c_[y + R * np.cos(a), zc + R * np.sin(a)]
        if skirt is not None:
            Pc[:, 1] = np.minimum(Pc[:, 1], skirt)
            Pc = Pc[np.r_[True, np.linalg.norm(np.diff(Pc, axis=0), axis=1) > 1e-4]]
        cuts = [(Pc, 0.55, 1.30)]                     # from inboard of the tyre's inner wall to past the body side
        if skirt is not None:        # the wheel well behind the skirt: full round opening inside the skin only (skirt stays 3 cm thick)
            Pw = np.c_[y + (R - 0.01) * np.cos(a), zc + (R - 0.01) * np.sin(a)]
            cuts.append((Pw, 0.50, 0.965))
        for (Pc, xa, xb), s_ in [(c_, s__) for c_ in cuts for s__ in (-1, 1)]:
            n_ = len(Pc)
            x0, x1 = sorted((s_ * xa, s_ * xb))
            Vc = [(x0, py, pz) for py, pz in Pc] + [(x1, py, pz) for py, pz in Pc]
            Fc = [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]
            c = obj('arch_cutter', Vc, Fc, ['wheel_well_satin'], smooth=False)
            _m = bmesh.new(); _m.from_mesh(c.data); bmesh.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
            boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('arch_cutter', None)
    _m = bmesh.new(); _m.from_mesh(o.data)
    bmesh.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    for _ in range(3): bmesh.ops.dissolve_degenerate(_m, dist=1e-4, edges=[e for e in _m.edges if min(v.co.z for v in e.verts) < 0.9])
    bmesh.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    _m.to_mesh(o.data); _m.free(); o.data.update()
    G.drop_loose(o)


def open_windows(o, glass_obj):
    """delete the paint skin under every pane (a ray from each skin face out along its normal meets the pane within 1.5 cm):
    the black surround laps the cut edge and the interior shows through the glass"""
    me = glass_obj.data; me.calc_loop_triangles()
    Vg = [tuple(v.co) for v in me.vertices]; Fg = [tuple(t.vertices) for t in me.loop_triangles]
    bv = BVHTree.FromPolygons(Vg, Fg)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    kill = []
    for f in bm.faces:
        c = f.calc_center_median(); n = f.normal
        if c.z < zbelt(c.y) + 0.004: continue     # only the greenhouse (was a fixed 1.10 m, which left a toothed band of paint under every pane)
        loc, _, _, d = bv.ray_cast(c, n, 0.009)
        if loc is not None:
            # keep a face if any of its corners would show past the glass edge (or only reaches another pane at a corner)
            if all(bv.ray_cast(v.co, n, 0.009)[0] is not None for v in f.verts): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    G.drop_loose(o)                      # single faces left between opened ones
    return len(kill)


def open_windows_cut(o):
    """v3.4 (Edgar 2026-11-29: jagged glass edge at the corners): cut each window opening out of the paint skin with an exact
    boolean along a smooth outline (a thin slab following the glass surface), instead of deleting whole skin faces, which left
    a toothed edge that showed past the surround at the lower glass corners"""
    n0 = len(o.data.polygons)
    for Gr, out in OPEN_GRIDS:
        n = orient(surf_normals(Gr), Gr, out)
        V, F = patch(Gr + n * 0.006, 0.012, n)          # thin: a thick slab also clipped the fender top at the windshield corners
        c = obj('win_cutter', V, F, ['glass'], smooth=False)
        _m = bmesh.new(); _m.from_mesh(c.data); bmesh.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
        boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('win_cutter', None)
    G.drop_loose(o)
    return n0 - len(o.data.polygons)


RLX = [float(v) for v in ([a[6:] for a in ARGS if a.startswith('--rlx=')] or ['10,0.035'])[0].split(',')]
def relax_pillar_feet(o, it=int(RLX[0]), rad=RLX[1]):
    """v3.5 (Edgar 2026-11-29: pillars still wrong where they come into the body panels): where each windshield and
    back-glass pillar meets the belt the cap and the side wall meet in a fold. v3.4 relaxed round a point at each foot,
    which left a round dimple; this eases the fold along the fold line itself (the wall-top line for 12 cm round each
    foot), so it becomes a narrow even fillet. Before the openings are cut."""
    lines = []
    for front in (True, False):
        yf = y_where_h(0.006, front)
        ys = np.linspace(yf - 0.10, yf + 0.02, 40) if front else np.linspace(yf - 0.02, yf + 0.10, 40)
        for sd in (1, -1):
            lines.append(np.array([[sd * upper(y, 120, 40)['wall'][-1, 0], y, upper(y, 120, 40)['wall'][-1, 1]] for y in ys]))
    L = np.vstack(lines)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    wt = {}
    for v in bm.verts:
        d = float(np.min(np.linalg.norm(L - np.array(v.co), axis=1)))
        if not v.is_boundary and d < rad: wt[v] = 0.5 * (1 - d / rad) ** 2
    for _ in range(it):
        new = {}
        for v in wt:
            nb = [e.other_vert(v).co for e in v.link_edges]
            c = sum((Vector(x) for x in nb), Vector()) / len(nb)
            new[v] = v.co.lerp(c, wt[v])
        for v, c in new.items(): v.co = c
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(wt)


def transfer_normals(dst, src):
    """v3.5 (Edgar 2026-11-29 phone shots: crumpled reflections at every pillar foot): the boolean that cuts the window
    openings leaves long thin triangles along each opening, and their averaged normals wrinkle the reflections. Give the cut
    skin the shading normals of the clean, uncut skin (same surface, structured triangles) so reflections run smooth"""
    with bpy.context.temp_override(object=src, active_object=src, selected_objects=[src]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    for ob in (src, dst):
        for md in list(ob.modifiers):
            with bpy.context.temp_override(object=ob, active_object=ob): bpy.ops.object.modifier_apply(modifier=md.name)
    # not on the flat tail and nose plates or the skin within 5 cm of them (their sharp edges stay as built)
    vg = dst.vertex_groups.new(name='nrm')
    vg.add([v.index for v in dst.data.vertices if S['tail'] + 0.05 < v.co.y < S['nose'] - 0.05], 1.0, 'REPLACE')
    md = dst.modifiers.new('nrm', 'DATA_TRANSFER'); md.object = src; md.use_loop_data = True
    md.data_types_loops = {'CUSTOM_NORMAL'}; md.loop_mapping = 'POLYINTERP_NEAREST'; md.vertex_group = 'nrm'
    with bpy.context.temp_override(object=dst, active_object=dst): bpy.ops.object.modifier_apply(modifier='nrm')
    if 'nrm' in dst.vertex_groups: dst.vertex_groups.remove(dst.vertex_groups['nrm'])


root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

V, F = build_body()
BVH = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])
shell = obj('body_shell', V, F, ['paint_body'], parent=body)
_bm = bmesh.new(); _bm.from_mesh(shell.data)
bmesh.ops.triangulate(_bm, faces=_bm.faces[:], quad_method='BEAUTY')
_bm.to_mesh(shell.data); _bm.free(); shell.data.update()
arch_cut(shell)

LK.materials(master=False)
trim, glass, bright = build_glass()
add('trim_surround_black', trim, 'trim_surround_black', body, sharp=60); go = add('glass', glass, 'glass', body)
add('trim_bright_reveal', bright, 'chrome', body)
# v3.4: the pillar-foot tubes are gone (Edgar 2026-11-29: they hooked outward and ended in a loose tip at each glass corner);
# the reveal moulding round each pane is one continuous loop and carries the line round the corner on its own
nrelax = relax_pillar_feet(shell)        # before the openings are cut: moving vertices next to a boolean edge folds its slivers
def hires_source():
    """the same analytic skin at high density (uncut), relaxed the same way: the shading-normal source"""
    global QB, QR
    qb0, qr0 = QB, QR; QB = QR = float(([a[6:] for a in ARGS if a.startswith('--nrq=')] or ['3'])[0])
    try: Vh, Fh = build_body()
    finally: QB, QR = qb0, qr0
    o = obj('nrm_src', Vh, Fh, ['paint_body']); G.TRIS.pop('nrm_src', None)
    _b = bmesh.new(); _b.from_mesh(o.data); bmesh.ops.triangulate(_b, faces=_b.faces[:]); bmesh.ops.recalc_face_normals(_b, faces=_b.faces[:]); _b.to_mesh(o.data); _b.free()
    sr = [float(v) for v in ([a[7:] for a in ARGS if a.startswith('--srlx=')] or ['40,0.08'])[0].split(',')]
    relax_pillar_feet(o, int(sr[0]), sr[1])     # shading source only: eased harder, so the reflections run smooth over the foot
    return o
shell_src = hires_source()
nopen = open_windows_cut(shell) if '--old-windows' not in ARGS else open_windows(shell, go)
with bpy.context.temp_override(object=shell, active_object=shell, selected_objects=[shell]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
G.TRIS['body_shell'] = len(shell.data.polygons)
for _o in (shell, shell_src):
    for _p in _o.data.polygons:          # flat tail and nose plates: flat-shaded (smooth normals streak where the fin notch closes)
        if (_p.center.y < S['tail'] + 0.01 and _p.normal.y < -0.97) or (_p.center.y > S['nose'] - 0.01 and _p.normal.y > 0.97): _p.use_smooth = False
if '--no-nrm' not in ARGS: transfer_normals(shell, shell_src)
bpy.data.objects.remove(shell_src)
add('shut_lines', build_shut_lines(), 'satin_black', body)
add('door_handles', build_handles(), 'chrome', body)
for s, mparts, mg in build_mirrors():
    nm = 'mirror_r' if s > 0 else 'mirror_l'
    add(nm, merge(*mparts), 'chrome', body)
    add(nm + '_glass', mg, 'mirror_glass', body)
mat('bumper_chrome', (228, 231, 236), 1.0, 0.2)
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright',
           'lamp_turn_reflector': 'lamp_reflector', 'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber',
           'grille_surround': 'chrome_bright', 'grille': 'mech_grille_back', 'grille_bars': 'chrome_bright', 'grille_mesh': 'mech_grille_argent',
           'grille_centre_bar': 'chrome_bright', 'grille_boss': 'chrome_bright', 'body_headlamp_pods': 'paint_body',
           'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail',
           'lamp_reverse_reflector': 'lamp_reflector', 'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse',
           'lamp_head_halo': 'lamp_halo', 'trim_fender_tips': 'chrome_bright', 'badge_script_front': 'chrome_bright',
           'lamp_tail_bucket': 'lamp_bucket_black', 'lamp_tail_band': 'light_tail', 'lamp_tail_band_bezel': 'chrome_bright', 'tail_panel_housing': 'satin_black',
           'tail_panel_chrome': 'chrome_bright', 'tail_panel_ribs': 'chrome_bright',
           'tail_grille_surround': 'chrome_bright', 'tail_grille': 'mech_grille_argent', 'tail_grille_bars': 'chrome_bright', 'tail_grille_centre_bar': 'chrome_bright', 'tail_grille_boss': 'chrome_bright'}
mat('lamp_halo', (240, 244, 255), 0.0, 0.2, emit=(235, 240, 255))
def badge_node(k):
    """Comet script, hash marks and the deck emblem are the badge layer (pulled off for a game file)."""
    return {'badge_script_front': 'badge__script__badge_script_front', 'badge_script_rear': 'badge__script__badge_script_rear',
            'badge_letters_side': 'badge__script__badge_letters_side', 'deck_emblem': 'badge__emblem__deck_emblem'}.get(k, k)

for k, vfs in build_front().items():
    add(badge_node(k), merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille_') else None)
fb, rbm, guards, brk, plate_f, pocket_f = build_bumpers()
mat('lamp_park', (236, 236, 230), 0.0, 0.2)
add('bumper_front', fb, 'bumper_chrome', body, sharp=35); add('bumper_rear', rbm, 'bumper_chrome', body, sharp=35)
add('lamp_park', guards, 'lamp_park', body); add('bumper_brackets', brk, 'chassis_mech', body)
add('bumper_ribs', merge(*BUMPER_RIBS), 'chrome_bright', body)
add('plate_front', plate_f, 'plate_number', body); add('bumper_plate_pocket', pocket_f, 'mech_plate_pocket', body)
LK.materials(master=False)            # tail lenses defined now: make them see-through too
tl, pl, hd, ex = build_rear()
for k, vfs in tl.items(): add(k, merge(*vfs), KIT_MAT[k], body)
add('plate_pocket', merge(*pl['plate_pocket']), 'mech_plate_pocket', body); add('plate', merge(*pl['plate']), 'plate_number', body)
add(badge_node('badge_script_rear'), merge(*hd['badge_script_rear']), 'chrome', body); add(badge_node('deck_emblem'), merge(*hd['deck_emblem']), 'chrome', body)
add('exhaust', ex, 'chrome', body)
add('deck_lip', build_deck_lip(), 'paint_body', body)
sp, wedge, letters = build_spears()
add('side_trim', sp, 'chrome', body); add('livery_quarter_insert', wedge, 'paint_livery_dark', body)
add(badge_node('badge_letters_side'), letters, 'chrome', body)
# v3: no fin tips (Edgar 2026-11-29: the rear rolls down, it does not swoop up)
ht, vent, dice = build_hood_trim()
add('hood_trim', ht, 'chrome', body); add('cowl_vent', vent, 'satin_black', body)
it, seat, carp, headl, swh = build_interior()
cab = bpy.data.objects.new('interior', None); G.COLL.objects.link(cab); cab.parent = body
add('interior_trim', it, 'interior_trim', cab); add('interior_seats', seat, 'interior_seat', cab)
add('interior_floor', carp, 'interior_carpet', cab); add('interior_headliner', headl, 'interior_headliner', cab)
add('interior_steering', swh, 'interior_wheel', cab); add('interior_dice', dice, 'dice_white', cab)
add('underbody', build_under(), 'chassis_mech', body); add('wheel_wells', build_wells(), 'wheel_well_satin', body)

for nm, (x, y, z), side in (('wheel_front_l', S['wheel_front'], -1), ('wheel_front_r', S['wheel_front'], 1),
                             ('wheel_rear_l', S['wheel_rear'], -1), ('wheel_rear_r', S['wheel_rear'], 1)):
    V, F, mi = wheel(side)
    w = obj(nm, V, F, ['rubber_tyre', 'wheel_alloy', 'wheel_alloy', 'brake_disc', 'brake_caliper'], mi=mi, parent=root)
    xm = (np.asarray(V)[:, 0].min() + np.asarray(V)[:, 0].max()) / 2      # the cover stands out: centre the wheel's box on the game's centre
    w.location = (side * x - xm, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
for o in [o for o in SC.objects if o.type == 'MESH' and o.name in ('mirror_l', 'mirror_r', 'body_shell')]: G.drop_loose(o)
_m = bmesh.new(); _m.from_mesh(shell.data)            # arch-cut slivers that survive as 1-face islands (orphan gate)
bmesh.ops.remove_doubles(_m, verts=_m.verts[:], dist=2e-4); bmesh.ops.dissolve_degenerate(_m, dist=2e-4, edges=_m.edges[:])
bmesh.ops.triangulate(_m, faces=_m.faces[:])
_m.faces.ensure_lookup_table()
_k = [f for f in _m.faces if f.calc_area() < 1e-6 or (f.calc_area() < 1e-5 and f.calc_center_median().z < 0.40) or (f.calc_area() < 1e-4 and any(len(e.link_faces) > 2 for e in f.edges))]   # 3-face edges
if _k: bmesh.ops.delete(_m, geom=_k, context='FACES')
bmesh.ops.delete(_m, geom=[v for v in _m.verts if not v.link_faces], context='VERTS')
_m.to_mesh(shell.data); _m.free(); shell.data.update(); G.drop_loose(shell)

if AO:
    G.bake_ao(fixed={'bumper_': 0.95, 'glass': 0.98, 'trim_surround_black': 0.9, 'trim_surround_pillar_feet': 0.9, 'trim_bright_reveal': 1.0, 'mirror_r_glass': 1.0, 'mirror_l_glass': 1.0,
                     'lamp_': 1.0, 'grille': 0.85, 'plate': 1.0, 'shut_lines': 0.8, 'livery_': 0.97, 'side_trim': 1.0,
                     'hood_trim': 1.0, 'door_handles': 1.0, 'badge_': 1.0, 'deck_emblem': 1.0, 'tail_panel': 1.0, 'tail_grille': 1.0, 'trim_fender_tips': 1.0}, samples=48)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'comet_g1', 'base': 'sedan_4door',
                          'method': 'analytic one-skin body + parts laid on the skin + open windows over an interior + baked AO; no textures'})
print('REPORT', json.dumps({'opened_faces': nopen, 'tris_total': int(sum(G.TRIS.values())),
                            'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
feature_lines()
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (comet_g1.py feature_lines); recon/sedan/gates.py MF_FEATURES',
               tol=0.03, max_deg=40.0, lines=[np.round(np.asarray(l), 4).tolist() for l in FEATURES]),
          open(OUT.replace('.glb', '.features.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)

# orphan clean-up as the gate sees it: weld the exported shell, split into connected pieces and delete any piece under 50 cm2 from the
# Blender shell (boolean slivers can join the skin in Blender yet fall apart after export), then export again
import trimesh
for _pass in range(3):
    _sc = trimesh.load(OUT, force='scene'); _bad = []
    for _nm, _g in _sc.geometry.items():
        if not _nm.startswith('body_shell'): continue
        _T = _sc.graph.get(_sc.graph.geometry_nodes[_nm][0])[0]
        _m = trimesh.Trimesh(trimesh.transform_points(_g.vertices, _T), _g.faces, process=False); _m.merge_vertices(digits_vertex=6)
        for _c in _m.split(only_watertight=False):
            if _c.area < 0.005: _bad += [tuple(p) for p in _c.triangles_center]
    if not _bad: break
    _B = np.array(_bad); _B = np.c_[_B[:, 0], -_B[:, 2], _B[:, 1]]          # glTF y-up back to Blender z-up
    _bm = bmesh.new(); _bm.from_mesh(shell.data); _bm.faces.ensure_lookup_table()
    _ctr = np.array([tuple(shell.matrix_world @ f.calc_center_median()) for f in _bm.faces])
    from scipy.spatial import cKDTree
    _d, _i = cKDTree(_ctr).query(_B)
    _kill = list({int(i) for d, i in zip(_d, _i) if d < 2e-3})
    # first try to stitch the sliver back on (weld its corners to skin vertices within 1.5 mm); delete only what stays loose
    _vs = {v for i in _kill for v in _bm.faces[i].verts}
    _P = np.array([tuple(v.co) for v in _vs]); _all = list(_bm.verts); _A = np.array([tuple(v.co) for v in _all])
    _near = {_all[j] for js in cKDTree(_A).query_ball_point(_P, 0.0015) for j in js}
    bmesh.ops.remove_doubles(_bm, verts=list(_vs | _near), dist=0.0015)
    bmesh.ops.dissolve_degenerate(_bm, dist=1e-5, edges=_bm.edges[:])
    _bm.faces.ensure_lookup_table()
    print('ORPHAN_FIX pass', _pass, 'pieces faces', len(_bad), 'welded near', len(_near))
    if _pass == 2:
        _ctr = np.array([tuple(shell.matrix_world @ f.calc_center_median()) for f in _bm.faces]); _d, _i = cKDTree(_ctr).query(_B)
        bmesh.ops.delete(_bm, geom=[_bm.faces[int(i)] for d, i in zip(_d, _i) if d < 2e-3], context='FACES')
    bmesh.ops.delete(_bm, geom=[v for v in _bm.verts if not v.link_faces], context='VERTS')
    _bm.to_mesh(shell.data); _bm.free(); shell.data.update()
    for o in SC.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                              export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
