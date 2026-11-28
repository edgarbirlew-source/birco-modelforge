# '70 Muscle Coupe (Cross Country Chaos slot ccc_mopar), built the hot rod / police / monster truck way: clean analytic
# surfaces sampled densely (no scan noise), one continuous body skin with the fastback greenhouse rising out of the shoulder,
# and real separate parts: pillarless hardtop glass in black surrounds with bright reveals, chrome drip rails, a full-width
# chrome grille with four round headlamps, pressed chrome bumpers, full-width tail lamps, twin hood scoops with hood pins,
# chrome arch lips, a pop-open fuel cap, body-colour racing mirrors, an interior (buckets, bench, dash, wheel) and Rallye-style
# steel wheels. Ambient occlusion baked to vertex colour; no textures and no photo pixels.
#
# Size, stance and identity: the game's current muscle coupe (host/public/models/data/ccc_mopar.glb, cleaned AI scan,
# 2026-11-24): length 4.90 m over the bumpers, body 2.04 m wide, roof 1.36 m, wheelbase 2.80 m, wheel centres and tyre size,
# windshield base, roof and fastback backlight positions measured from that file (recon/coupe/README.md). Generic design, no
# maker badges. Default paint = the game car's purple (paintHue 265; the paint shop recolours paint_body).
#
# Style (Edgar 2026-11-26, recipes/vehicles/types.json coupe style): long flat hood with crisp edges, a hard horizontal body
# crease along the whole side, a hip kick over the rear wheel, tight end radii, not soft rounded corners.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), same frame as the game file.
# usage: python3 coupe_g1.py out.glb [--q=1] [--qbody=1] [--noao]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, rbox, merge, mirror_x, obj, mat, patch
import lampkit as LK


def tube(path, r, seg=12, cap=True):
    """mfgeom.tube with long straight runs split under 1 m (keeps stretched slivers out of the PFX-M01 share)"""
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
GAME = '--game' in ARGS          # a game file: fine shut lines at any detail level (Perceptifx PFX-M11)
_qa = [a for a in ARGS if a.startswith('--q=')]
Q = float(_qa[0][4:]) if _qa else 1.0
_qb = [a for a in ARGS if a.startswith('--qbody=')]
QB = float(_qb[0][8:]) if _qb else Q

# ------------------------------------------------------------------ SPEC (metres), measured from the game car
S = dict(
    name='muscle_coupe',
    nose=2.355, tail=-2.355,                     # end stations; the 3 cm end turn-overs put the faces at +-2.385, bumpers at +-2.45
    wheel_front=(0.847, 1.513, 0.35), wheel_rear=(0.848, -1.288, 0.35), tyre_r=0.35, tyre_w=0.265, rim_r=0.19,
    arch_r=0.405, arch_up=0.015,
    # centre top of the lower body: long hood falling a little to a crisp front edge, deck lid falling to the tail
    ZT=[(2.355, 0.862), (2.30, 0.875), (2.20, 0.888), (2.00, 0.905), (1.60, 0.928), (1.20, 0.945), (0.90, 0.955), (0.76, 0.96),
        (0.40, 0.966), (0.00, 0.970), (-0.60, 0.975), (-1.20, 0.978), (-1.70, 0.975), (-1.95, 0.963), (-2.15, 0.945),
        (-2.30, 0.928), (-2.355, 0.920)],
    ZB=[(2.355, 0.25), (2.30, 0.235), (2.15, 0.215), (1.90, 0.20), (1.00, 0.19), (-1.00, 0.19), (-1.90, 0.205), (-2.15, 0.23),
        (-2.30, 0.28), (-2.355, 0.31)],
    # half width at the widest line: slab sides, a hip kick over the rear wheel, ends pulled in a little in plan
    HW=[(2.355, 0.935), (2.30, 0.958), (2.20, 0.975), (2.00, 0.990), (1.60, 0.998), (1.10, 1.000), (0.60, 0.997), (0.00, 0.995),
        (-0.50, 0.998), (-0.85, 1.008), (-1.10, 1.018), (-1.35, 1.022), (-1.70, 1.017), (-2.00, 1.003), (-2.20, 0.985),
        (-2.30, 0.968), (-2.355, 0.952)],
    # greenhouse height above the shoulder: windshield from the cowl, level roof, long fastback down to the deck lid
    HC=[(1.00, 0.0), (0.775, 0.0), (0.755, 0.003), (0.72, 0.018), (0.67, 0.055), (0.60, 0.120), (0.52, 0.195), (0.44, 0.262),
        (0.36, 0.318), (0.28, 0.358), (0.18, 0.384), (0.05, 0.396), (-0.25, 0.398), (-0.45, 0.392), (-0.62, 0.372),
        (-0.80, 0.330), (-1.00, 0.270), (-1.20, 0.205), (-1.40, 0.135), (-1.56, 0.075), (-1.66, 0.035), (-1.72, 0.012),
        (-1.75, 0.003), (-1.77, 0.0), (-2.00, 0.0)],
    gh_inset=0.135, tumble=0.25, roof_full=0.398,
    NT=14.0, NB=9.0, ZC=0.56, wtop=0.045, wbot=0.070,
    # crisp lines: a sharp horizontal body crease the whole length of the side, tight end turn-overs, a crisp roof edge
    crease_z=0.785, crease_h=0.006, crease_w=0.045, crease_tuck=11.0, crease_d=0.020,
    end_r=0.03, end_r_back=0.03, roof_edge=0.012, shoulder_a=0.035,
    door_y=(0.70, -0.56), zsill=0.265,
    hood_x=0.80, hood_y=(0.86, 2.355), hood_front_z=0.842,
    deck_x=0.80, deck_y0=-1.80, deck_rear_z=0.885,
    paint=(90, 32, 168),       # the game car's purple (texture mean ~(88, 32, 168), paintHue 265)
)
if '--spec' in ARGS: S.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.35, 0.22, coat=1.0)            # clear coat over the paint (VG21)
mat('glass', (52, 60, 68), 0.0, 0.05)
mat('trim_surround_black', (42, 42, 44), 0.0, 0.45)            # not 'window_*': car-game treats glass/window names as glass
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.88)
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('wheel_argent', (168, 172, 178), 0.6, 0.35)                # Rallye wheel face: argent silver paint
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('mech_scoop_black', (40, 40, 42), 0.0, 0.7)                # scoop mouths and plate pocket: openings, never paint
mat('interior_black', (34, 32, 32), 0.0, 0.75)                 # cabin tub, dash
mat('interior_seat', (46, 40, 38), 0.0, 0.55)                  # vinyl buckets and bench

ZT, ZB, HW, HCp = P(S['ZT']), P(S['ZB']), P(S['HW']), P(S['HC'])
NT, NB = S['NT'], S['NB']
Y_WS0 = min(y for y, h in S['HC'] if h == 0 and y > 0)
Y_BL0 = max(y for y, h in S['HC'] if h == 0 and y < 0)


def hc(y):
    h = float(np.clip(HCp(y), 0.0, S['roof_full'] + 0.02)) if Y_BL0 < y < Y_WS0 else 0.0
    return h if h > 0.002 else 0.0


def crease(z):
    """the body crease: above it the side leans in crease_h over crease_w; below it the lower panel tucks under the line"""
    z = np.asarray(z, float); zr, h, w = S['crease_z'], S['crease_h'], S['crease_w']
    up = h * np.clip(1 - (z - zr) / w, 0, 1)
    tk = math.tan(math.radians(S['crease_tuck'])); d = S['crease_d']
    dn = h - d * (1 - np.exp(-np.clip(zr - z, 0, None) * tk / d))
    return np.where(z >= zr, up, dn)


def crease_fade(y):
    return float(min(np.clip((S['nose'] - 0.06 - y) / 0.12, 0, 1), np.clip((y - S['tail'] - 0.06) / 0.12, 0, 1)))


def low(y, t):
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    zc = zb + (zt - zb) * S['ZC']
    s, c = np.sin(t), np.cos(t)
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
    ww = np.where(s >= 0, w - S['wtop'] * np.abs(s) ** 3, w - S['wbot'] * np.abs(s) ** 4)
    ww = ww + crease(zs) * crease_fade(y)
    n = np.where(s >= 0, NT, NB)
    return ww * np.sign(c) * np.abs(c) ** (2 / n), zs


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
    xc = xd * k; cam = 0.018 * (H / S['roof_full']) * (1 - (xc / max(abs(xc[0]), 1e-6)) ** 2)    # roof crown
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
    zz = np.unique(np.r_[np.linspace(zb + 0.002, zt - 0.002, 400), np.linspace(S['crease_z'] - 0.06, S['crease_z'] + 0.06, 121)])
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
    if crease_fade(y) > 0:                     # a ring point exactly on the crease on each side: the fold is one sharp line
        zr = S['crease_z']
        for sd in (1, -1):
            near = np.where((np.sign(lowp[:, 0]) == sd) & (np.abs(lowp[:, 1] - zr) < 0.004))[0]
            if not len(near): continue
            pk = lowp[near[np.argmax(np.abs(lowp[near, 0]))]]
            cand = np.where(np.sign(lo[:, 0]) == sd)[0]
            lo[cand[np.argmin(np.abs(lo[cand, 1] - zr))]] = pk
    R = np.r_[up, lo]
    return np.c_[R[:, 0], np.full(nc, y), R[:, 1]]


def stations():
    n0, n1 = S['nose'], S['tail']
    parts = [np.linspace(n1, n1 + 0.16, max(6, int(12 * QB))), np.linspace(n1 + 0.16, Y_BL0 - 0.05, int(16 * QB)),
             np.linspace(Y_BL0 - 0.05, Y_BL0 + 0.32, 26), np.linspace(Y_BL0 + 0.32, -0.40, int(34 * QB)),
             np.linspace(-0.40, 0.25, int(12 * QB)), np.linspace(0.25, Y_WS0 - 0.26, int(14 * QB)),
             np.linspace(Y_WS0 - 0.26, Y_WS0 - 0.004, 26), np.linspace(Y_WS0 + 0.02, n0 - 0.16, int(30 * QB)),
             np.linspace(n0 - 0.16, n0, max(6, int(12 * QB)))]
    return np.unique(np.round(np.concatenate(parts), 5))


FEATURES = []


def feature_lines():
    """deliberate crisp lines for recon/sedan/gates.py smooth check: roof edge, shoulder and sill corners, the body crease"""
    ys = np.linspace(Y_BL0 + 0.01, Y_WS0 - 0.01, 160)
    for sd in (1, -1):
        FEATURES.append(np.array([[sd * upper(y, 60, 60)['wall'][-1, 0], y, upper(y, 60, 60)['wall'][-1, 1]] for y in ys]))
        yy = np.linspace(S['tail'], S['nose'], 220)
        for t in (math.pi / 4, -math.pi / 4):
            P_ = [low(y, np.array([t])) for y in yy]
            FEATURES.append(np.array([[sd * float(px[0]), y, float(pz[0])] for (px, pz), y in zip(P_, yy)]))
        tt = np.linspace(-1.2, 1.2, 4000); cl = []
        for y in yy:
            x, z = low(y, tt); i = int(np.argmin(np.abs(z - S['crease_z']))); cl.append([sd * x[i], y, z[i]])
        FEATURES.append(np.array(cl))
    for front in (True, False):         # windshield and backlight feet: the glass leaves the hood / deck on a crisp line under the cowl / reveal
        for h in (0.0025, 0.006):
            y = y_where_h(h, front); c = upper(y, 40, 200)['cap']
            FEATURES.append(np.c_[c[:, 0], np.full(len(c), y), c[:, 1]])


def close_round(r, rp, rr=0.035, n=8):
    """square end: each point turns over on a circle of radius rr towards the ring's own edge normal, then a flat end plate"""
    c = r.mean(0); t = r - rp; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    T = np.roll(r, -1, 0) - np.roll(r, 1, 0); m = np.c_[T[:, 2], np.zeros(len(r)), -T[:, 0]]
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    d = c - r; d[:, 1] = 0; m *= np.sign(np.sum(m * d, axis=1))[:, None]; d = m
    nn = d - t * np.sum(d * t, axis=1, keepdims=True); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    Th = np.arccos(np.clip(np.sum(d * t, axis=1), -1, 1))[:, None]
    out = [r + rr * (np.sin(Th * k / n) * t + (1 - np.cos(Th * k / n)) * nn) for k in range(1, n + 1)]
    sg = np.sign(t[:, 1].mean())
    ye = out[-1][:, 1].max() if sg > 0 else out[-1][:, 1].min()
    dy = ye - out[-1][:, 1]
    out = [o + np.c_[np.zeros(len(o)), dy * (k + 1) / n, np.zeros(len(o))] for k, o in enumerate(out)]
    e = out[-1]; ce = e.mean(0)
    out += [ce + (e - ce) * kk for kk in (0.9, 0.78, 0.64, 0.5, 0.36, 0.22, 0.08)]
    return out


def build_body():
    nc = int(176 * QB) // 4 * 4
    ys = stations(); rings = [body_section(y, nc) for y in ys]
    FEATURES.append(rings[0]); FEATURES.append(rings[-1])
    cb = close_round(rings[0], rings[1], S['end_r_back'], 11); cf = close_round(rings[-1], rings[-2], S['end_r'], 11)
    for c_ in (cb, cf): FEATURES.extend([c_[5], c_[10]])           # the crisp end turn-overs (tail and nose edges)
    rings = cb[::-1] + rings + cf
    V, F = loft(rings, cap0=True, cap1=True)
    return np.asarray(V), F


# ------------------------------------------------------------------ grids on the skin (glass, trim)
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
    ys = np.linspace(0.0, Y_WS0, 3000) if front else np.linspace(Y_BL0, -0.30, 3000)
    hs = np.maximum.accumulate(np.array([hc(y) for y in ys])) if not front else np.array([hc(y) for y in ys])
    return float(np.interp(h, hs[::-1], ys[::-1])) if front else float(np.interp(h, hs, ys))


def y_where_wall(L, front=True):
    ys = np.linspace(0.0, Y_WS0, 600) if front else np.linspace(Y_BL0 + 0.01, -0.3, 600)
    Ls = np.array([wall_len(y) for y in ys])
    return float(np.interp(-L, -Ls, ys)) if front else float(np.interp(L, Ls, ys))


def grid_loop(Gr, out):
    n = orient(surf_normals(Gr), Gr, out)
    pick = lambda A: np.r_[A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]]
    return pick(Gr), pick(n)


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


PIL, REV = 0.045, 0.022


def build_glass():
    """pillarless hardtop: door glass and quarter glass meet on a thin bright divider with no B-pillar, both inside one black
    surround from the A-pillar back along the fastback sail; windshield and the long fastback backlight on the cap, every
    opening with a bright reveal moulding"""
    trim, glass, bright = [], [], []
    RB, SB = 0.0075, max(6, int(8 * Q))
    yA = y_where_wall(PIL + 0.03 + 0.06, True)               # door glass starts where the wall is tall enough
    yC = y_where_wall(0.17, False)                           # quarter glass ends where the fastback wall gets short
    yD = S['door_y'][1] + 0.06                               # door glass / quarter glass split (no pillar, a thin divider)
    nr = max(10, int(40 * Q)); nc = max(6, int(12 * Q))
    for side in (1, -1):
        tg = side_glass_grid(yA - 0.012, yC + 0.012, 0.03 - 0.012, PIL - REV, nr, nc, side)
        trim.append(laid(tg, 0.0025, OUT_SIDE))
        glass.append(laid(side_glass_grid(yA, yD + 0.008, 0.03, PIL, nr, nc, side), 0.0045, OUT_SIDE))
        glass.append(laid(side_glass_grid(yD - 0.008, yC, 0.03, PIL, max(6, nr // 2), nc, side), 0.0045, OUT_SIDE))
        bright.append(bead_loop(*grid_loop(tg, OUT_SIDE), RB, SB, 0.0025))
        dv = side_glass_grid(yD, yD - 0.0001, 0.03, PIL, 2, 12, side)[0]          # the bright divider between the two glasses
        nv = np.array([side, 0, 0.0]); bright.append(tube(dv + nv * 0.007, 0.0045, 6))
    yt = y_where_h(S['roof_full'] - 0.03, True); yb = y_where_h(0.012, True)
    wg = cap_grid(yt + 0.022, yb - 0.005, PIL - REV, int(40 * Q), int(36 * Q))
    trim.append(laid(wg, 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt, yb + 0.02, PIL, int(40 * Q), int(36 * Q)), 0.0045, OUT_UP))
    bright.append(bead_loop(*grid_loop(wg, OUT_UP), RB, SB, 0.0025))
    BLI = 0.10                                                 # fastback backlight sits inside wide sail pillars
    yt2 = y_where_h(S['roof_full'] - 0.035, False); yb2 = y_where_h(0.035, False)
    bg = cap_grid(yt2 - 0.022, yb2 + 0.005, BLI - REV, int(40 * Q), int(30 * Q))
    trim.append(laid(bg, 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt2, yb2 + 0.025, BLI, int(40 * Q), int(30 * Q)), 0.0045, OUT_UP))
    bright.append(bead_loop(*grid_loop(bg, OUT_UP), RB, SB, 0.0025))
    return merge(*trim), merge(*glass), merge(*bright)


def build_drip_rails():
    yt = y_where_h(S['roof_full'] - 0.03, True); ye = y_where_h(S['roof_full'] - 0.06, False)
    out = []
    for side in (1, -1):
        path = []
        for y in np.linspace(yt - 0.02, ye, max(12, int(40 * Q))):
            w = upper(y, 200, 40)['wall']; p = w[-4]
            path.append((side * (p[0] + 0.006), y, p[1]))
        out.append(tube(np.array(path), 0.005, max(6, int(8 * Q)), cap=True))
    return merge(*out)


# ------------------------------------------------------------------ ray helpers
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


def face_grid(x0, x1, z0, z1, off, nx=16, nz=8, rear=False, rc=0.0):
    yy = 4.0 if not rear else -4.0; d = (0, -1, 0) if not rear else (0, 1, 0)
    us = np.linspace(x0, x1, nx); vs = np.linspace(z0, z1, nz)
    def f(u, v):
        if rc:
            cx = min(max(u, x0 + rc), x1 - rc); cz = min(max(v, z0 + rc), z1 - rc); dx, dz = u - cx, v - cz; L = math.hypot(dx, dz)
            if L > rc: u, v = cx + dx * rc / L, cz + dz * rc / L
        return (u, yy, v)
    Gr, Nn = ray_grid(us, vs, f, d, off)
    if rear: Gr = Gr[:, ::-1]; Nn = Nn[:, ::-1]
    return Gr, Nn


def build_cowl():
    """black cowl / wiper panel across the base of the windshield: covers the pillar feet and gives the hood a crisp back edge"""
    xe = float(HW(Y_WS0)) - S['gh_inset'] + 0.008
    us = np.r_[np.linspace(-xe, -xe + 0.24, 13), np.linspace(-xe + 0.30, xe - 0.30, 9), np.linspace(xe - 0.24, xe, 13)]
    y0, y1 = Y_WS0 - 0.075, Y_WS0 + 0.075; vs = np.linspace(y0, y1, 9)
    ky = lambda u: 1.0 + 0.25 * (lambda t: t * t * (3 - 2 * t))(float(np.clip((abs(u) - (xe - 0.28)) / 0.24, 0, 1)))
    Gr, Nn = ray_grid(us, vs, lambda u, v: (u, y1 - (y1 - v) * ky(u), 3.0), (0, 0, -1), 0.0)
    off = np.interp(vs, [y0, y0 + 0.05, y1 - 0.035, y1], [0.011, 0.011, 0.003, 0.003])[:, None, None]
    return patch(Gr + Nn * off, 0.004, Nn)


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
    """door shut line at station y: up the side over the crease and the shoulder to under the window surround"""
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


def lid_lines(hx, y_in, y_edge, z_face, sgn, ev, off, r):
    """hood (sgn +1) or deck lid (sgn -1): a line across at y_in, side lines along the top to the end edge, each swinging round
    the crisp end turn-over down onto the end face, and the line across the end face at z_face"""
    lines = [surf_line([(x, y_in, 3.0) for x in np.linspace(-hx, hx, 80)], (0, 0, -1), off, r, every=ev)]
    yE, zE = y_edge - sgn * 0.03, z_face + 0.03
    for s in (1, -1):
        pts, dirs = [], []
        for y in np.linspace(y_in, yE, 70 if Q >= 0.8 else 36): pts.append((s * hx, y, 3.0)); dirs.append((0, 0, -1))
        for ph in np.radians(np.linspace(5, 85, 12 if Q >= 0.8 else 8)):
            u = np.array([0, sgn * math.sin(ph), math.cos(ph)]); pts.append(tuple(np.array([s * hx, yE, zE]) + u)); dirs.append(tuple(-u))
        path = []
        for p_, d_ in zip(pts, dirs):
            q, n = hit(p_, d_)
            if q is not None: path.append(q + n * off)
        q, n = hit((s * hx, sgn * 4.0, z_face), (0, -sgn, 0)); path.append(q + n * off)
        lines.append(tube(np.array(path), r, 4, cap=False))
    lines.append(surf_line([(x, sgn * 4.0, z_face) for x in np.linspace(-hx, hx, 80)], (0, -sgn, 0), off, r, every=ev))
    return lines


def build_shut_lines():
    lines = []; r, off = (0.0028, 0.0016) if Q >= 0.8 and not GAME else (0.0015, 0.0004)   # game LODs: finer, flatter lines (thicker tubes
    # caught the game's edge light as white tear lines: Perceptifx PFX-M11 seams 2.29% / tears 0.48%, fine lines 1.80% / 0.28%)
    ev = 2 if Q >= 0.8 else 4
    yf, yr = S['door_y']; zs = S['zsill']
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        for y in (yf, yr):
            lines += section_line(y, s, zs, off, r, None if Q >= 0.8 else 0.016)
        lines.append(surf_line([(X, y, zs) for y in np.linspace(yf, yr, 90)], d, off, r, every=ev))
    lines += lid_lines(S['hood_x'], S['hood_y'][0], S['nose'] + S['end_r'], S['hood_front_z'], 1, ev, off, r)
    lines += lid_lines(S['deck_x'], S['deck_y0'], S['tail'] - S['end_r_back'], S['deck_rear_z'], -1, ev, off, r)
    return merge(*lines)


def build_handles():
    """chrome pull handles in the door skin under the belt, near the rear of the door"""
    out = []; yr = S['door_y'][1]
    for s in (1, -1):
        p, n = hit((3.0 * s, yr + 0.15, 0.86), (-s, 0, 0))
        V, F = rbox((0, 0, 0), (0.022, 0.16, 0.03), 0.010, 4); out.append((V + p + n * 0.006, F))
    return merge(*out)


def build_mirrors():
    """body-colour racing mirrors: a foot on the door skin under the front corner of the glass (7 mm into it), a short stem,
    a bullet head pointing forward, mirror glass on its back"""
    parts = []; y_m = S['door_y'][0] - 0.12
    for s in (1, -1):
        z = zbelt(y_m) - 0.035
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        foot = rbox((0, 0, 0), (0.03, 0.10, 0.05), 0.012, 4); foot = (foot[0] + p + n * 0.008, foot[1])
        hc_ = p + n * 0.04 + [0, -0.01, 0.05]
        stem = tube([p + n * 0.012, p + n * 0.045 + [0, 0, 0.03], hc_ - n * 0.03 + [0, 0, -0.02]], 0.011, 10)
        R = 0.046
        prof = [(0.0, 0.080), (0.017, 0.073), (0.030, 0.055), (0.040, 0.028), (R, 0.0), (R, -0.012), (0.0, -0.012)]   # bullet nose forward
        head = lathe(prof, 20, 'y'); head = (np.asarray(head[0]) + hc_, head[1])
        gl = lathe([(0.0, -0.0135), (R - 0.006, -0.0135)], 20, 'y'); gl = (np.asarray(gl[0]) + hc_, [tuple(reversed(f)) for f in gl[1]])
        parts.append((s, [foot, stem, head], gl))
    return parts


def kit_on_face(P, x, z, out, sink=0.0, rear=False, rename=None):
    yy, d = (-4.0, (0, 1, 0)) if rear else (4.0, (0, -1, 0))
    q, n = hit((x, yy, z), d); n = np.array([0.0, -1.0 if rear else 1.0, 0.0]) if n is None else n
    n = np.array([0.0, n[1], 0.0]); n /= np.linalg.norm(n)            # lamps and grille stand square to the car's axis
    for k, vfs in P.items():
        k2 = (rename or {}).get(k, k)
        for vf in vfs: out.setdefault(k2, []).append(LK.place(vf, q - n * sink, n))


HEAD = {'lamp_head_bucket': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
        'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'}
GZ, GW, GH = 0.668, 1.64, 0.235       # grille centre z, opening width and height


def build_front():
    """full-width chrome grille filling the face under the hood edge: one chrome surround, black back, four round headlamps in
    the outer bays behind chrome dividers, a fine egg crate in the middle; amber park lamps in the valance under the bumper"""
    out = {}; t = 0.045
    kit_on_face({'grille_surround': [LK.frame_ring(GW, GH, 0.02, [(0.026, -0.003), (0.026, t), (0.020, t + 0.010), (0.006, t + 0.010),
                                                                  (0.0, t + 0.002), (0.0, 0.002)], 5 if Q >= 0.8 else 4)],
                 'grille': [LK.lens_grid(GW + 0.004, GH + 0.004, 0.02, 0.005, 8, 4, dome=0)]}, 0.0, GZ, out)
    cw = 0.86; bars = []
    for i in (1, 2): bars.append(LK.box((0, 0.022, -GH / 2 + GH * i / 3), (cw, 0.034, 0.012)))
    for j in range(1, 14): bars.append(LK.box((-cw / 2 + cw * j / 14, 0.022, 0), (0.010, 0.034, GH)))
    kit_on_face({'grille_bars': [merge(*bars)]}, 0.0, GZ, out)
    dv = [LK.box((sx * (cw / 2 + 0.012), t / 2, 0), (0.022, t, GH)) for sx in (-1, 1)]
    kit_on_face({'grille_centre_bar': [merge(*dv, LK.box((0, t - 0.004, 0), (cw, 0.012, 0.020)))]}, 0.0, GZ, out)
    for x in (-0.735, -0.565, 0.565, 0.735):
        kit_on_face(LK.round_lamp(0.068, depth=0.05, q=Q, housing='lamp_head_bucket'), x, GZ, out, sink=-(t - 0.006), rename=HEAD)
    for s in (1, -1):
        kit_on_face(LK.turn_lamp(0.20, 0.050, stand=0.036, q=Q), s * 0.56, 0.305, out)
    return out


def build_bumpers():
    """pressed chrome bumpers (C-channel, swage lines, wrapped ends) on brackets; the rear one turned to face backwards"""
    yF = 2.45; zF = 0.432
    fb = LK.channel_bumper(0.955, 0.15, wrap=0.10, wrap_r=0.06, depth=0.08, q=Q)['bumper_front'][0]
    fb = (np.asarray(fb[0]) + [0, yF, zF], fb[1])
    yR = -2.45; zR = 0.43
    V, F = LK.channel_bumper(0.965, 0.15, wrap=0.10, wrap_r=0.06, depth=0.08, q=Q)['bumper_front'][0]
    rb = (np.asarray(V) * [-1, -1, 1] + [0, yR, zR], [tuple(reversed(f)) for f in F])
    br = []
    for x in (-0.50, 0.50):
        br.append(rbox((x, (2.30 + yF - 0.075) / 2, zF - 0.02), (0.07, yF - 0.075 - 2.30, 0.08), 0.01, 3))
        br.append(rbox((x, (-2.30 + yR + 0.075) / 2, zR - 0.02), (0.07, -2.30 - yR - 0.075, 0.08), 0.01, 3))
    return fb, rb, merge(*br)


def build_rear():
    """full-width tail: one chrome surround round both wide tail lamps and the two reverse lamps between them, on a black
    panel; number plate in a black pocket under it; twin chrome exhaust tips under the bumper"""
    out = {}; tz = 0.78
    kit_on_face({'lamp_tail_bezel': [LK.frame_ring(1.52, 0.135, 0.02, [(0.018, -0.003), (0.018, 0.028), (0.012, 0.034),
                                                                       (0.004, 0.032), (0.0, 0.024)], 4)],
                 'tail_panel': [LK.lens_grid(1.524, 0.139, 0.02, 0.004, 8, 3, dome=0)]}, 0.0, tz, out, rear=True)
    for s in (1, -1):
        kit_on_face(LK.tail_lamp(0.56, 0.115, 0.014, cells=1, stand=0.022, q=Q), s * 0.46, tz, out, rear=True)
        P = LK.tail_lamp(0.12, 0.08, 0.010, cells=1, stand=0.020, q=Q)
        kit_on_face(P, s * 0.085, tz, out, rear=True, rename={'lamp_tail': 'lamp_reverse', 'lamp_tail_bezel': 'lamp_reverse_bezel',
                                                              'lamp_tail_reflector': 'lamp_reverse_reflector', 'lamp_tail_bulb': 'lamp_reverse_bulb'})
    kit_on_face({'plate_pocket': [LK.frame_ring(0.33, 0.150, 0.012, [(0.010, -0.004), (0.010, 0.008), (0.006, 0.011), (0.0, 0.009), (0.0, 0.002)], 4),
                                  LK.lens_grid(0.332, 0.152, 0.012, 0.0015, 4, 2, dome=0)],
                 'plate': [rbox((0, 0.006, 0), (0.30, 0.006, 0.14), 0.006, 3)]}, 0.0, 0.600, out, rear=True)
    ex = []
    for s in (1, -1):
        V, F = lathe([(0.0, 0.0), (0.036, 0.0), (0.036, 0.20), (0.032, 0.205), (0.028, 0.20), (0.028, 0.01), (0.0, 0.01)], 20)
        ex.append((xf(V, rotm('Z', math.pi), (s * 0.60, -2.27, 0.255)), F))
    out['exhaust'] = [merge(*ex)]
    return out


# ------------------------------------------------------------------ hood scoops, hood pins, fuel cap, arch lips
def hood_z(x, y):
    p, n = hit((x, y, 3.0), (0, 0, -1)); return p


def build_scoops():
    """twin forward-facing hood scoops (the muscle car's signature): each a crisp-edged body-colour ramp rising from the hood to
    a tall open mouth at the front, its black mouth set 2 cm back inside the lip; two chrome hood pins at the front edge"""
    scoops, mouths, pins = [], [], []
    y0, y1, w = 1.25, 1.78, 0.24
    for sx in (-0.255, 0.255):
        rings = []
        ys = np.linspace(y0, y1, max(8, int(16 * Q)))
        for y in ys:
            tt = (y - y0) / (y1 - y0); h = 0.006 + 0.062 * tt ** 1.4; ww = w * (0.86 + 0.14 * tt)
            zb = hood_z(sx, y)[2] - 0.008
            pr = LK.rrect(ww, h + 0.008, min(0.014, (h + 0.008) / 2 - 1e-3), 4)
            rings.append(np.c_[sx + pr[:, 0], np.full(len(pr), y), zb + (h + 0.008) / 2 + pr[:, 1]])
        V, F = loft(rings, cap0=True, cap1=True); scoops.append((V, F))
        top = rings[-1]; zc = top[:, 2].mean(); hh = top[:, 2].max() - top[:, 2].min()
        m = LK.rrect(w - 0.04, hh - 0.026, 0.008, 4)
        Vm = np.c_[sx + m[:, 0], np.full(len(m), y1 - 0.02), zc + 0.004 + m[:, 1]]
        mouths.append((np.r_[Vm, [[sx, y1 - 0.02, zc + 0.004]]], [(len(m), i, (i + 1) % len(m)) for i in range(len(m))]))
        rim = LK.rrect(w * 1.0 - 0.012, hh - 0.010, 0.010, 4)
        ring_o = np.c_[sx + rim[:, 0], np.full(len(rim), y1 + 0.0005), zc + rim[:, 1]]
        ring_i = np.c_[sx + m[:, 0], np.full(len(m), y1 + 0.0005), zc + 0.004 + m[:, 1]]
        ring_b = ring_i.copy(); ring_b[:, 1] = y1 - 0.02
        Vr, Fr = loft([ring_o, ring_i, ring_b])
        mouths.append((Vr, Fr))
    for s in (1, -1):
        p = hood_z(s * 0.52, 2.20)
        V, F = lathe([(0.0, -0.003), (0.024, -0.003), (0.024, 0.004), (0.020, 0.008), (0.0, 0.009)], 16, 'z'); pins.append((V + p, F))
        pins.append(tube([p + [0, 0, 0.004], p + [0, -0.06, 0.007], p + [0, -0.10, 0.004]], 0.0028, 6))
    return merge(*scoops), merge(*mouths), merge(*pins)


def build_fuel_cap():
    """pop-open chrome fuel filler on the driver-side rear quarter, above the crease"""
    p, n = hit((-3.0, -1.80, 0.875), (1, 0, 0))
    V, F = lathe([(0.0, 0.0), (0.050, 0.0), (0.050, 0.006), (0.044, 0.012), (0.030, 0.016), (0.0, 0.017)], 24, 'z')
    V = np.asarray(V) @ np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float).T     # axis z -> -x (outward on the left side)
    return (V + p - n * 0.003, F)


def arch_profile(y, z, R, n):
    """round arch in the side view: a circle a little above the axle, feet running straight down past the sill"""
    zc = z + S['arch_up']
    a0 = math.asin(np.clip((S['zsill'] - 0.06 - zc) / R, -1, 1))
    ang = np.linspace(math.pi - a0, a0, n)
    pts = np.c_[y + R * np.cos(ang), zc + R * np.sin(ang)]
    feet0 = [y + R * math.cos(math.pi - a0), zc - 0.75]; feet1 = [y + R * math.cos(a0), zc - 0.75]
    return np.r_[[feet0], pts, [feet1]]


def build_arch_lips():
    """bright arch lip mouldings: a half-round chrome bead along each arch edge, on the skin"""
    out = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        R = S['arch_r'] + 0.008; zc = z + S['arch_up']
        for s in (1, -1):
            path = []
            for a in np.linspace(math.pi, 0, max(30, int(70 * Q))):
                py, pz = y + R * math.cos(a), zc + R * math.sin(a)
                if pz < S['zsill'] - 0.02: continue
                q, nn = hit((3.0 * s, py, pz), (-s, 0, 0))
                if q is None or abs(q[0]) < 0.80: continue
                path.append(q + nn * 0.001)
            if len(path) > 4: out.append(tube(np.array(path), 0.0065, 8))
            fl = []                                     # the arch cut edge is a deliberate crisp line too (feet past the sill)
            for py, pz in arch_profile(y, z, S['arch_r'], 160)[1:-1]:
                q, nn = hit((3.0 * s, py, pz), (-s, 0, 0))
                if q is not None and abs(q[0]) > 0.80: fl.append(q)
            if len(fl) > 4: FEATURES.append(np.array(fl))
    return merge(*out)


# ------------------------------------------------------------------ interior (seen through the glass)
def build_interior():
    tub = [rbox((0, -0.05, 0.33), (1.58, 1.60, 0.06), 0.02, 3),                 # front floor (between the wheel wells)
           rbox((0, -1.13, 0.43), (1.12, 0.56, 0.06), 0.02, 3),                 # rear floor, raised over the axle, inside the wells
           rbox((0, 0.72, 0.62), (1.56, 0.06, 0.56), 0.02, 3)]                  # firewall under the dash
    for s in (1, -1):
        tub.append(rbox((s * 0.78, -0.05, 0.64), (0.05, 1.50, 0.56), 0.02, 3))   # door trim panels
        tub.append(rbox((s * 0.58, -1.10, 0.70), (0.05, 0.50, 0.50), 0.02, 3))   # rear quarter trim, inside the wheel wells
    tub.append(rbox((0, -1.42, 0.74), (1.16, 0.08, 0.56), 0.02, 3))           # rear bulkhead behind the bench
    seats = []
    for s in (1, -1):                                                           # high-back buckets
        seats.append(rbox((s * 0.40, -0.20, 0.42), (0.52, 0.52, 0.12), 0.05, 4))
        V_, F_ = rbox((0, 0, 0), (0.50, 0.11, 0.62), 0.05, 4); seats.append((xf(V_, rotm('X', math.radians(-14)), (s * 0.40, -0.48, 0.78)), F_))
    seats.append(rbox((0, -1.05, 0.52), (1.08, 0.46, 0.12), 0.05, 4))          # rear bench
    V_, F_ = rbox((0, 0, 0), (1.08, 0.11, 0.40), 0.05, 4); seats.append((xf(V_, rotm('X', math.radians(-20)), (0, -1.31, 0.76)), F_))
    seats.append(rbox((0, 0.10, 0.48), (0.22, 0.70, 0.18), 0.03, 3))           # centre console
    dash = [rbox((0, 0.58, 0.86), (1.56, 0.30, 0.16), 0.05, 4)]
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False); R_ = 0.19
    c = np.array([-0.40, 0.36, 0.85]); tilt = math.radians(25)
    ring = np.c_[R_ * np.cos(a), R_ * np.sin(a) * math.sin(tilt), R_ * np.sin(a) * math.cos(tilt)] + c
    wheel_ = [tube(np.r_[ring, ring[:1]], 0.014, 8), tube([c, c + [0, 0.20, -0.07]], 0.022, 8)]
    return merge(*tub), merge(*seats), merge(*dash), merge(*wheel_)


def build_under():
    parts = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        parts.append(tube([(-x + 0.08, y, z), (x - 0.08, y, z)], 0.035, 12))
    return merge(*parts)


# ------------------------------------------------------------------ wheels: Rallye-style steel wheel, trim ring, cap, tyre
def wheel(side):
    R, W, rr = S['tyre_r'], S['tyre_w'], S['rim_r']
    seg = int(56 * Q) // 2 * 2
    prof = []
    for t in np.linspace(0, 1, 9):
        prof.append((rr + 0.012 + (R - 0.03 - rr - 0.012) * t, -W / 2 * (0.84 + 0.14 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.03 + 0.03 * math.sin(a), -(W / 2 - 0.03) - 0.03 * math.cos(a)))
    gro = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(-(W / 2 - 0.03), W / 2 - 0.03, 14):
        prof.append((R - (0.007 if min(abs(x / W - g) for g in gro) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.03 + 0.03 * math.cos(a), (W / 2 - 0.03) + 0.03 * math.sin(a)))
    for t in np.linspace(0, 1, 9)[1:]:
        prof.append((R - 0.03 - (R - 0.03 - rr - 0.012) * t, W / 2 * (0.84 + 0.14 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.50
    rim = lathe([(rr - 0.03, -W / 2 * 0.9), (rr + 0.008, -W / 2 * 0.86), (rr + 0.012, -W / 2 * 0.78), (rr - 0.008, -W / 2 * 0.7),
                 (rr - 0.008, W / 2 * 0.70), (rr - 0.02, f + 0.006), (rr * 0.70, f), (rr * 0.52, f + 0.016), (rr * 0.36, f + 0.020),
                 (0.0, f + 0.020)], seg, 'x')
    trim = lathe([(rr - 0.024, f + 0.008), (rr - 0.004, W / 2 * 0.80), (rr + 0.014, W / 2 * 0.86), (rr + 0.014, W / 2 * 0.80),
                  (rr - 0.004, W / 2 * 0.70), (rr - 0.024, f + 0.004)], seg, 'x')      # chrome trim ring
    slots = []
    for k in range(5):                                       # five Rallye slots (dark recesses through the wheel face)
        a = (k + 0.5) * 2 * math.pi / 5
        V, F = rbox((0, 0, 0), (0.010, 0.030, 0.062), 0.012, 3)
        slots.append((xf(V, rotm('X', a), (f + 0.004, rr * 0.62 * math.cos(a), rr * 0.62 * math.sin(a))), F))
    cap = lathe([(0.0, f + 0.058), (0.035, f + 0.055), (0.058, f + 0.040), (0.066, f + 0.022), (0.066, f + 0.016), (0.0, f + 0.016)], 28, 'x')
    nuts = []
    for k in range(5):
        a = k * 2 * math.pi / 5
        V, F = lathe([(0.0, 0), (0.010, 0), (0.010, 0.022), (0.0, 0.026)], 8, 'x')
        nuts.append((xf(V, None, (f + 0.016, 0.086 * math.cos(a), 0.086 * math.sin(a))), F))
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x')
    parts = [tyre, rim, merge(*slots), merge(cap, trim, *nuts), back]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


# ------------------------------------------------------------------ assemble
SKIP = set(filter(None, os.environ.get('MF_SKIP', '').split(',')))   # experiments only: leave named parts out


def add(name, VF, m, parent, sharp=None):
    if name in SKIP: return None
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp)


def boolean(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = cutter; m.material_mode = 'TRANSFER'
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)


def arch_cut(o):
    import bmesh as _b
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        for s_ in (-1, 1):
            Pp = arch_profile(y, z, S['arch_r'], int(120 * max(Q, 0.6)))
            x0, x1 = s_ * 0.98 - 0.36, s_ * 0.98 + 0.36; n_ = len(Pp)
            Vc = [(x0, py, pz) for py, pz in Pp] + [(x1, py, pz) for py, pz in Pp]
            Fc = [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]
            c = obj('arch_cutter', Vc, Fc, ['wheel_well_satin'], smooth=False)
            _m = _b.new(); _m.from_mesh(c.data); _b.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
            boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('arch_cutter', None)
    _m = _b.new(); _m.from_mesh(o.data)
    _b.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    for _ in range(3): _b.ops.dissolve_degenerate(_m, dist=1e-4, edges=[e for e in _m.edges if min(v.co.z for v in e.verts) < 0.80])
    _b.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    _m.to_mesh(o.data); _m.free(); o.data.update()
    G.drop_loose(o)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))


root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

V, F = build_body()
shell = obj('body_shell', V, F, ['paint_body'], parent=body)
import bmesh
_bm = bmesh.new(); _bm.from_mesh(shell.data)
bmesh.ops.triangulate(_bm, faces=_bm.faces[:], quad_method='BEAUTY')
_bm.to_mesh(shell.data); _bm.free(); shell.data.update()
arch_cut(shell)
G.TRIS['body_shell'] = len(shell.data.polygons)


def bvh_of(objs):
    VV, FF, o_ = [], [], 0
    for ob_ in objs:
        me = ob_.data; me.calc_loop_triangles()
        VV.append(np.array([v.co[:] for v in me.vertices])); FF += [tuple(i + o_ for i in t.vertices) for t in me.loop_triangles]; o_ += len(me.vertices)
    VV = np.vstack(VV)
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in VV], FF)


BVH = bvh_of([shell])
LK.materials(master=False)       # see-through lenses by blended alpha (the game does not load transmission)
trim, glass, bright = build_glass()
add('window_trim', trim, 'trim_surround_black', body, sharp=60); add('glass', glass, 'glass', body)
add('window_reveal', bright, 'chrome_bright', body); add('drip_rails', build_drip_rails(), 'chrome_bright', body)
add('front_black_cowl', build_cowl(), 'satin_black', body, sharp=60)
add('shut_lines', build_shut_lines(), 'satin_black', body)
add('door_handles', build_handles(), 'chrome_bright', body)
for s, mparts, mg in build_mirrors():
    nm = 'mirror_r' if s > 0 else 'mirror_l'
    add(nm, merge(*mparts), 'paint_body', body)
    add(nm + '_glass', mg, 'mirror_glass', body)
mat('bumper_chrome', (228, 231, 236), 1.0, 0.26)
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright',
           'lamp_turn_reflector': 'lamp_reflector', 'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber',
           'grille_surround': 'chrome_bright', 'grille': 'mech_grille_back', 'grille_bars': 'mech_grille_argent',
           'grille_centre_bar': 'chrome_bright',
           'lamp_tail_bezel': 'chrome_bright', 'tail_panel': 'mech_grille_back', 'lamp_tail_reflector': 'lamp_reflector',
           'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail', 'lamp_reverse_bezel': 'chrome_bright',
           'lamp_reverse_reflector': 'lamp_reflector', 'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse',
           'plate_pocket': 'mech_scoop_black', 'plate': 'plate_number', 'exhaust': 'chrome'}
LK.materials(master=False)       # again, now light_tail / lamp_reverse exist and get their see-through lenses
for k, vfs in list(build_front().items()) + list(build_rear().items()):
    add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille_') else None)
fb, rb, brk = build_bumpers()
add('bumper_front', fb, 'bumper_chrome', body, sharp=35); add('bumper_rear', rb, 'bumper_chrome', body, sharp=35)
add('bumper_brackets', brk, 'chassis_mech', body)
sc, mo, pins = build_scoops()
add('hood_scoops', sc, 'paint_body', body, sharp=45); add('hood_scoop_mouths', mo, 'mech_scoop_black', body)
add('hood_pins', pins, 'chrome_bright', body)
add('fuel_cap', build_fuel_cap(), 'chrome_bright', body)
add('arch_lips', build_arch_lips(), 'chrome_bright', body)     # not 'wheel' in the name (car-game spins nodes named *wheel*)
add('underbody', build_under(), 'chassis_mech', body)
cab = bpy.data.objects.new('cabin', None); G.COLL.objects.link(cab); cab.parent = root
tub, seats, dash, sw = build_interior()
add('interior_tub', tub, 'interior_black', cab); add('seats', seats, 'interior_seat', cab)
add('dash', dash, 'interior_black', cab); add('steering', sw, 'interior_black', cab)

for nm, (x, y, z), side in (('wheel_front_l', S['wheel_front'], -1), ('wheel_front_r', S['wheel_front'], 1),
                             ('wheel_rear_l', S['wheel_rear'], -1), ('wheel_rear_r', S['wheel_rear'], 1)):
    V, F, mi = wheel(side)
    w = obj(nm, V, F, ['rubber_tyre', 'wheel_argent', 'wheel_well_satin', 'chrome', 'wheel_argent'], mi=mi, parent=root)
    w.location = (side * x, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
for o in [o for o in SC.objects if o.type == 'MESH' and o.name in ('mirror_l', 'mirror_r')]: G.drop_loose(o)

if AO:
    G.bake_ao(fixed={'bumper_': 0.95, 'glass': 0.98, 'window_trim': 0.9, 'window_reveal': 0.95, 'mirror_r_glass': 1.0,
                     'mirror_l_glass': 1.0, 'lamp_': 1.0, 'grille': 0.85, 'tail_panel': 0.85, 'plate': 1.0, 'shut_lines': 0.8,
                     'hood_scoop_mouths': 0.7, 'hood_pins': 1.0, 'fuel_cap': 1.0, 'arch_lips': 0.95}, samples=48)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'coupe_g1', 'base': 'coupe',
                          'method': 'analytic one-skin fastback coupe body + parts laid on the skin + baked AO; no textures'})
print('REPORT', json.dumps({'tris_total': int(sum(G.TRIS.values())), 'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
feature_lines()
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (coupe_g1.py feature_lines); recon/sedan/gates.py MF_FEATURES',
               tol=0.03, max_deg=40.0, lines=[np.round(np.asarray(l), 4).tolist() for l in FEATURES]),
          open(OUT.replace('.glb', '.features.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
