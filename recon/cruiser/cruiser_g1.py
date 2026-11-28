# Fifties Cruiser (the Cross Country Chaos '57-style two-door hardtop, library id ccc_chevy), built the hot rod / police car /
# monster truck way: clean analytic surfaces sampled densely (no scan noise), one continuous body skin with the greenhouse rising
# out of the shoulder, real separate parts, baked ambient occlusion, no textures and no photo pixels.
#
# Identity kept from the game's current car (host/public/models/data/ccc_chevy.glb, the cleaned AI scan, 2026-11-24): same size,
# wheel centres and wheel size, turquoise paint (the file's paintHue 180), pillarless hardtop with one long door a side, hooded
# round headlamps in the fender ends, a wide oval grille with a round centre boss, a chrome bumper with two bullet guards and the
# plate in the middle, a chrome side spear from headlamp to tail and a dark flash on each rear quarter, fender skirts on the rear
# wheels, whitewall tyres on chrome full covers, fender-top mirrors. No maker badges or names.
# Crisp lines (Edgar 2026-11-26): a sharp belt crease the length of the car, tight roof edge and end turn-overs, flat slab sides.
# Realism (VG19-22): round headlamps and park lamps built as lamp assemblies (lampkit), a recessed grille, clear-coated paint,
# shut lines that run round their panels; the windows are open (real glass over a trimmed interior: seats, dash, door panels).
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), same frame as the game file.
# usage: python3 cruiser_g1.py out.glb [--q=1.0] [--qbody=Q] [--noao]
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

# ------------------------------------------------------------------ SPEC (metres), measured from the game car
S = dict(
    name='cruiser',
    nose=2.36, tail=-2.38,                                    # body ends; bumpers and guards take the car to the old 5.0 m
    wheel_front=(0.749, 1.659, 0.368), wheel_rear=(0.749, -1.275, 0.368), tyre_r=0.355, tyre_w=0.205, rim_r=0.19,
    arch_r=0.43, skirt_z=0.43,                                # rear arches skirted down to just over the wheel centre
    # centre top of the lower body: hood and fenders, cowl, belt under the greenhouse, deck
    ZT=[(2.39, 0.90), (2.36, 0.985), (2.33, 1.04), (2.28, 1.075), (2.20, 1.10), (2.00, 1.125), (1.60, 1.145), (1.20, 1.16),
        (0.80, 1.155), (0.00, 1.15), (-0.80, 1.148), (-1.40, 1.145), (-1.90, 1.12), (-2.20, 1.105), (-2.33, 1.09), (-2.38, 1.06),
        (-2.41, 0.99)],
    ZB=[(2.39, 0.44), (2.36, 0.40), (2.28, 0.33), (2.10, 0.28), (1.60, 0.24), (1.00, 0.222), (-0.80, 0.222), (-1.60, 0.245),
        (-2.00, 0.30), (-2.25, 0.36), (-2.38, 0.40), (-2.41, 0.43)],
    HW=[(2.39, 0.90), (2.36, 0.935), (2.33, 0.962), (2.28, 0.985), (2.18, 1.003), (2.00, 1.012), (1.50, 1.018), (0.00, 1.02),
        (-1.50, 1.018), (-2.00, 1.012), (-2.20, 1.004), (-2.30, 0.99), (-2.36, 0.965), (-2.41, 0.93)],
    # greenhouse height above the belt, measured off the game car (v3): windshield from the cowl (1.13) up to the roof, a roof
    # level from 0.55 to -1.1, then a steep notchback backlight down to the deck at -1.70 (long trunk behind it)
    HC=[(1.30, 0.0), (1.13, 0.0), (1.10, 0.004), (1.07, 0.027), (1.02, 0.081), (0.94, 0.15), (0.85, 0.235), (0.75, 0.35), (0.68, 0.42),
        (0.60, 0.47), (0.50, 0.50), (0.35, 0.513), (0.00, 0.515), (-0.60, 0.513), (-0.90, 0.505), (-1.05, 0.49), (-1.15, 0.455),
        (-1.25, 0.40), (-1.35, 0.30), (-1.45, 0.20), (-1.55, 0.10), (-1.62, 0.045), (-1.67, 0.012), (-1.70, 0.0), (-1.85, 0.0)],
    gh_inset=0.19, tumble=0.15, roof_full=0.515,
    NT=12.0, NB=11.0, ZC=0.55,
    crease_z=1.035, crease_h=0.005, crease_w=0.035, crease_tuck=9.0, crease_d=0.016,
    end_r=0.028, end_r_back=0.028, roof_edge=0.05, shoulder_a=0.035,
    door_y=(1.06, -0.12), hood_x=0.56, hood_y=(1.16, 2.33), hood_front_z=0.895,
    deck=(-1.76, -2.36, 0.66), deck_z=0.965,
    spear_z=0.875,
    ridge_x=(0.66, 0.86), dip_front=0.015, dip_rear=0.045,     # hood / deck below the fender ridges
    paint=(52, 176, 172),        # the game car's turquoise (paintHue 180); the paint shop and Workbench picker recolour paint_body
)
if '--spec' in ARGS: S.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.35, 0.22, coat=1.0)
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
mat('interior_seat', (232, 226, 210), 0.0, 0.55)          # ivory vinyl
mat('interior_trim', (34, 120, 118), 0.0, 0.5)            # darker turquoise door cards and dash
mat('interior_carpet', (44, 48, 50), 0.0, 0.9)
mat('interior_headliner', (220, 216, 204), 0.0, 0.8)
mat('interior_wheel', (230, 226, 214), 0.1, 0.35)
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
    return float(np.clip((S['nose'] - 0.06 - y) / 0.12, 0, 1) * np.clip((y - S['tail'] - 0.06) / 0.12, 0, 1))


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
        wz = np.clip((zs - (zt - 0.12)) / 0.12, 0, 1)
        zs = zs - D * wx * wz * (s >= 0)
    return x, zs


def dip(y):
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(float(np.clip(t, 0, 1)))
    f = S['dip_front'] * sm((y - Y_WS0 - 0.02) / 0.30) * sm((S['nose'] - 0.03 - y) / 0.28)   # eases out before the nose turn-over
    r = S['dip_rear'] * sm((Y_BL0 - 0.02 - y) / 0.30) * sm((y - S['tail'] - 0.03) / 0.28)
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
    parts = [np.linspace(n1, n1 + 0.14, 10),        # end turn-overs and pillar feet keep their rings at every LOD np.linspace(n1 + 0.14, Y_BL0 - 0.04, int(12 * QB)),
             np.linspace(Y_BL0 - 0.04, -0.90, int(36 * QB)), np.linspace(-0.90, 0.35, int(20 * QB)),
             np.linspace(0.35, Y_WS0 + 0.05, int(40 * QB)), np.linspace(Y_WS0 + 0.05, n0 - 0.14, int(22 * QB)),
             np.linspace(n0 - 0.14, n0, 10),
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
        e = out[-1]; ce = e.mean(0)
        out += [ce + (e - ce) * kk for kk in (0.9, 0.78, 0.64, 0.5, 0.36, 0.22, 0.08)]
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


def band(outer, inner, out, lift=0.0025):
    """black window surround as a frame only (outer edge of the surround to 8 mm under the glass edge), so the open window
    shows the interior through the glass"""
    po, no = grid_loop(outer, out); pi_, ni = grid_loop(inner, out)
    return loft([po + no * lift, pi_ + ni * lift])


GLASS_GRIDS = []      # (grid, outward) of every pane: the paint skin under each pane is opened so the interior shows


def build_glass():
    """pillarless hardtop: wraparound windshield on the cap, door glass and quarter glass on the wall with only a thin chrome
    divider between them (no B pillar), backlight on the cap. Black surround with an even reveal, bright moulding round it."""
    trim, glass, bright = [], [], []
    PIL, REV = 0.042, 0.02
    RB, SB = 0.0075, max(6, int(8 * Q))
    thr = PIL + 0.03 + 0.06
    ysf = np.linspace(0.0, Y_WS0, 100); Lf = np.array([wall_len(y) for y in ysf])
    yA = float(np.interp(-thr, -Lf, ysf))
    ysb = np.linspace(Y_BL0, 0.0, 100); Lb = np.array([wall_len(y) for y in ysb])
    yC = float(np.interp(thr, Lb, ysb))
    yd = S['door_y'][1]
    nr = max(10, int(40 * Q)); nc = max(6, int(12 * Q))
    for side in (1, -1):
        tg = side_glass_grid(yA - 0.012, yC + 0.012, 0.03 - 0.012, PIL - REV, nr, nc, side)
        trim.append(band(tg, side_glass_grid(yA + 0.025, yC - 0.025, 0.055, PIL + 0.025, nr, nc, side), OUT_SIDE))
        for a_, b_ in ((yA, yd + 0.006), (yd - 0.006, yC)):
            g = side_glass_grid(a_, b_, 0.03, PIL, max(8, int(nr * abs(b_ - a_) / abs(yA - yC)) + 2), nc, side)
            glass.append(laid(g, 0.0045, OUT_SIDE)); GLASS_GRIDS.append((g, OUT_SIDE))
        bright.append(bead_loop(*grid_loop(tg, OUT_SIDE), RB, SB, 0.0025))
        dv = side_glass_grid(yd + 0.004, yd - 0.004, 0.03, PIL, 2, nc, side)        # chrome division bar between the panes
        bright.append(tube(dv[0] + orient(surf_normals(np.r_[dv, dv]), np.r_[dv, dv], OUT_SIDE)[0] * 0.007, 0.0055, 8))
    yt = y_where_h(S['roof_full'] - 0.03, True); yb = y_where_h(0.012, True)
    wg = cap_grid(yt + 0.022, yb - 0.005, PIL - REV, int(40 * Q), int(40 * Q))
    trim.append(band(wg, cap_grid(yt - 0.025, yb + 0.045, PIL + 0.025, int(40 * Q), int(40 * Q)), OUT_UP))
    g = cap_grid(yt, yb + 0.02, PIL, int(40 * Q), int(40 * Q)); glass.append(laid(g, 0.0045, OUT_UP)); GLASS_GRIDS.append((g, OUT_UP))
    bright.append(bead_loop(*grid_loop(wg, OUT_UP), RB, SB, 0.0025))
    yt2 = y_where_h(S['roof_full'] - 0.035, False); yb2 = y_where_h(0.012, False)
    bg = cap_grid(yt2 - 0.022, y_where_h(0.0025, False), PIL - REV,   # surround's lower edge runs down onto the deck fold
                   int(36 * Q), 64)
    trim.append(band(bg, cap_grid(yt2 + 0.025, yb2 - 0.045, PIL + 0.025, int(36 * Q), 64), OUT_UP))
    g = cap_grid(yt2, yb2 - 0.02, PIL, int(36 * Q), int(40 * Q)); glass.append(laid(g, 0.0045, OUT_UP)); GLASS_GRIDS.append((g, OUT_UP))
    bright.append(bead_loop(*grid_loop(bg, OUT_UP), RB, SB, 0.0025))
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
    yf, yr = S['door_y']; zsill = 0.27
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        for y in (yf, yr):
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
    for s in (1, -1): lines.append(swing_line(s * dx, yd0, S['tail'] + 0.03, float(ZT(S['tail'])) - 0.03, 0.585, off, r, False))
    lines.append(surf_line([(x, -4.0, 0.585) for x in np.linspace(-dx, dx, 80)], (0, 1, 0), off, r, every=ev))
    # rear skirt: its outline round the top of the rear arch, down to the skirt's bottom edge
    x_, y_, z_ = S['wheel_rear']; R = S['arch_r']
    for s in (1, -1):
        a0 = math.asin(np.clip((S['skirt_z'] - z_ - 0.02) / R, -1, 1))
        pts = [(3.0 * s, y_ + R * math.cos(a), z_ + 0.02 + R * math.sin(a)) for a in np.linspace(a0, math.pi - a0, 90)]
        lines.append(surf_line(pts, (-s, 0, 0), off, r, every=ev, smooth=3))
    return merge(*lines)


def build_handles():
    out = []; yr = S['door_y'][1]
    for s in (1, -1):
        p, n = hit((3.0 * s, yr + 0.17, S['crease_z'] - 0.045), (-s, 0, 0))
        V, F = rbox((0, 0, 0), (0.024, 0.16, 0.028), 0.011, 4); out.append((V + p + n * 0.008, F))
        V, F = rbox((0, 0, 0), (0.02, 0.024, 0.024), 0.008, 3); out.append((V + p + n * 0.012 + [0, -0.055, 0], F))   # push button
    return merge(*out)


def build_mirrors():
    """chrome round mirrors on the fender tops just ahead of the cowl (the game car's), base 6 mm into the paint"""
    parts = []
    for s in (1, -1):
        x0, y0 = s * 0.90, Y_WS0 + 0.10
        p, n = hit((x0, y0, 3.0), (0, 0, -1))
        foot = lathe([(0.0, -0.013), (0.05, -0.013), (0.047, 0.004), (0.030, 0.014), (0.014, 0.03), (0.0, 0.032)], 20, 'z'); Vf = np.asarray(foot[0], float).copy(); Vf[:, 2] -= (n[0] * Vf[:, 0] + n[1] * Vf[:, 1]) / max(n[2], 0.3); foot = (Vf + p, foot[1])   # broad flared base, sheared onto the fender's slope
        hc_ = p + [s * 0.03, -0.01, 0.095]
        stalk = tube([p + [0, 0, 0.02], p + [s * 0.015, 0, 0.05], hc_ + [-s * 0.02, 0.01, -0.03]], 0.008, 10)
        V, F = lathe([(0.0, 0.03), (0.04, 0.028), (0.058, 0.018), (0.064, 0.0), (0.064, -0.006), (0.0, -0.006)], 24, 'y')
        head = (np.asarray(V) + hc_ + [0, -0.012, 0], F)                 # domed back to the wind, flat face to the driver
        V, F = lathe([(0.0, 0.0), (0.058, 0.0), (0.058, -0.003), (0.0, -0.003)], 24, 'y')
        gl = (np.asarray(V) + hc_ + [0, -0.0175, 0], F)                 # glass on the flat rear face
        parts.append((s, [foot, stalk, head], gl))
    return parts


def kit_on_face(Pp, x, z, out, y_from=4.0, sink=0.0, rear=False):
    d = (0, 1, 0) if rear else (0, -1, 0); yf = -abs(y_from) if rear else abs(y_from)
    q, n = hit((x, yf, z), d); n = np.array([0.0, -d[1], 0.0]) if n is None else n
    for k, vfs in Pp.items():
        for vf in vfs: out.setdefault(k, []).append(LK.place(vf, q - n * sink, n))


def build_front():
    """the game car's face: hooded round headlamps in the fender ends, a wide oval grille between them with a round chrome boss,
    round amber park lamps under the headlamps; everything a real lamp / grille assembly (VG19/VG20)"""
    out = {}
    LKH = {'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
           'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'}
    R, hx, hz = 0.085, 0.80, 0.94
    pods = []
    for s in (1, -1):
        # painted headlamp nacelle: the fender end standing 9 cm proud of the grille face round the lamp (the hooded '50s
        # fender), its top drawn forward over the lamp as a visor; sunk 4 cm into the body so it is one with the fender
        q, n = hit((s * hx, 4.0, hz), (0, -1, 0)); y0 = q[1] - 0.04; y1 = q[1] + 0.09
        a = np.linspace(0, 2 * np.pi, 41 if Q >= 0.8 else 25)[:-1]; rings = []
        for k_, (yy, rr) in enumerate(((y0, R + 0.05), (y1 - 0.03, R + 0.05), (y1 - 0.008, R + 0.044), (y1, R + 0.034), (y1, R + 0.018))):
            ring = []
            for aa in a:
                vis = max(0.0, math.sin(aa)) ** 1.5 * (0.035 if k_ >= 1 else 0.0)        # visor: the top reaches further forward
                ring.append((s * hx + rr * math.cos(aa), yy + vis, hz + rr * math.sin(aa)))
            rings.append(np.array(ring))
        pods.append(loft(rings, cap1=True))
        Pl = {LKH[k]: v for k, v in LK.round_lamp(R, depth=0.075, rim=0.012, q=Q).items()}
        for k, vfs in Pl.items():
            for V_, F_ in vfs: out.setdefault(k, []).append(LK.place((np.asarray(V_) * [1, 1.2, 1], F_), np.array([s * hx, y1 - 0.004, hz]), np.array([0.0, 1.0, 0.0])))   # 20% deeper bowl (VG19: 4 cm+)
        # chrome bezel ring round the nacelle mouth, deeper under the visor
        a2 = np.linspace(0, 2 * np.pi, 41 if Q >= 0.8 else 25)[:-1]; rings = []
        for rr, dy in ((R + 0.012, -0.002), (R + 0.03, -0.002), (R + 0.03, 0.012), (R + 0.02, 0.018), (R + 0.012, 0.012)):
            rings.append(np.array([(s * hx + rr * math.cos(aa), y1 + dy + max(0.0, math.sin(aa)) ** 1.5 * 0.035, hz + rr * math.sin(aa)) for aa in a2]))
        out.setdefault('lamp_head_bezel', []).append(loft(rings))
        kit_on_face(LK.turn_lamp(0.085, 0.05, r=0.022, stand=0.044, q=Q), s * 0.83, 0.665, out)
    out['body_headlamp_pods'] = pods
    kit_on_face(LK.egg_crate_grille(1.42, 0.26, 0.07, 0.026, rows=2, cols=13, depth=0.07, bar=0.014, recess=0.02, q=Q), 0.0, 0.665, out)
    # round chrome centre boss on the grille's centre bar
    V, F = lathe([(0.0, 0.09), (0.03, 0.088), (0.055, 0.08), (0.068, 0.068), (0.07, 0.05), (0.05, 0.05), (0.05, 0.04), (0.0, 0.04)], 32 if Q >= 0.8 else 20, 'y')
    kit_on_face({'grille_boss': [(V, F)]}, 0.0, 0.665, out)
    return out


def bumper(half_w, face_h, wrap, wrap_r, depth, rear=False):
    V, F = LK.channel_bumper(half_w, face_h, wrap=wrap, wrap_r=wrap_r, depth=depth, q=Q)['bumper_front'][0]
    if rear: V = np.asarray(V) * [-1, -1, 1]; F = [tuple(reversed(f)) for f in F]
    return np.asarray(V), F


def build_bumpers():
    """big chrome bumpers wrapping round the corners; two bullet guards and the plate in the middle at the front; brackets"""
    yF = S['nose'] + 0.09; zF = 0.44
    fb = bumper(0.98, 0.22, 0.28, 0.13, 0.085); fb = (fb[0] + [0, yF, zF], fb[1])
    guards = []
    for x in (-0.40, 0.40):
        V, F = lathe([(0.0, 0.0), (0.045, 0.0), (0.05, 0.02), (0.047, 0.045), (0.036, 0.062), (0.018, 0.072), (0.0, 0.075)], 24 if Q >= 0.8 else 16, 'y')
        guards.append((np.asarray(V) + [x, yF - 0.004, zF + 0.035], F))
        guards.append(rbox((x, yF + 0.002, zF - 0.035), (0.05, 0.03, 0.11), 0.014, 4))              # guard post below the bullet
    yR = S['tail'] - 0.08; zR = 0.47
    rb = bumper(0.98, 0.18, 0.26, 0.12, 0.08, rear=True); rb = (rb[0] + [0, yR, zR], rb[1])
    for x in (-0.40, 0.40):
        guards.append(rbox((x, yR - 0.006, zR), (0.05, 0.03, 0.15), 0.014, 4))
    br = []
    for x in (-0.48, 0.48):
        br.append(rbox((x, (S['nose'] - 0.05 + yF - 0.07) / 2, zF - 0.02), (0.07, yF - 0.07 - S['nose'] + 0.05, 0.07), 0.01, 3))
        br.append(rbox((x, (S['tail'] + 0.05 + yR + 0.065) / 2, zR - 0.02), (0.07, S['tail'] + 0.05 - yR - 0.065, 0.07), 0.01, 3))
    plate = rbox((0, yF + 0.016, zF - 0.005), (0.30, 0.006, 0.14), 0.006, 3)
    pocket = rbox((0, yF + 0.009, zF - 0.005), (0.33, 0.01, 0.16), 0.008, 3)
    return fb, rb, merge(*guards), merge(*br), plate, pocket


def build_rear():
    """tall tail lamps in chrome bezels at the ends of the rear fenders (red over a clear reverse lamp), plate in a black pocket on
    the tail panel, chrome deck lid handle, twin exhaust tips under the bumper"""
    out = {}
    for s in (1, -1):
        kit_on_face(LK.tail_lamp(0.12, 0.25, 0.035, cells=2, rev_h=0.06, stand=0.024, q=Q), s * 0.79, 0.84, out, rear=True, sink=0.004)
    plate = {}; kit_on_face({'plate_pocket': [LK.frame_ring(0.31, 0.15, 0.012, [(0.012, -0.004), (0.012, 0.012), (0.007, 0.015), (0.0, 0.013),
                                                                                (0.0, 0.002)], 4), LK.lens_grid(0.31, 0.15, 0.012, 0.0015, 4, 2, dome=0)],
                             'plate': [rbox((0, 0.006, 0), (0.30, 0.006, 0.14), 0.006, 3)]}, 0.0, 0.69, plate, rear=True)
    hd = {}; kit_on_face({'deck_handle': [rbox((0, 0.008, 0), (0.16, 0.016, 0.03), 0.008, 4)]}, 0.0, 0.82, hd, rear=True)
    ex = []
    for s in (1, -1):
        V, F = lathe([(0.0, 0.0), (0.03, 0.0), (0.03, 0.18), (0.027, 0.185), (0.024, 0.18), (0.024, 0.01), (0.0, 0.01)], 20, 'y')
        ex.append((xf(V, rotm('Z', math.pi), (s * 0.55, S['tail'] + 0.10, 0.32)), F))
    return out, plate, hd, merge(*ex)


def build_spears():
    """chrome side spear from behind the headlamp to the tail, and the rear quarter wedge: an upper spear along the belt and a
    lower one dropping to the tail lamp, the wedge between them filled with a dark insert (livery paint)"""
    sp, wedge = [], []; off = 0.004
    ys = np.linspace(S['nose'] - 0.08, S['tail'] + 0.06, max(40, int(160 * Q)))
    for s in (1, -1):
        path = []
        for y in ys:
            q, n = hit((3.0 * s, y, S['spear_z']), (-s, 0, 0))
            if q is not None: path.append(q + n * off)
        sp.append(tube(np.array(path), np.linspace(0.006, 0.0075, len(path)), 8 if Q >= 0.8 else 6, cap=True))
        y0 = S['door_y'][1] - 0.04; y1 = S['tail'] + 0.10
        yw = np.linspace(y0, y1, max(24, int(70 * Q)))
        zt = lambda y: S['crease_z'] - 0.014
        zb = lambda y: S['crease_z'] - 0.030 - 0.12 * ((y0 - y) / (y0 - y1)) ** 0.8
        up, lo = [], []
        for y in yw:
            q, n = hit((3.0 * s, y, zt(y)), (-s, 0, 0)); up.append(q + n * off)
            q, n = hit((3.0 * s, y, zb(y)), (-s, 0, 0)); lo.append(q + n * off)
        sp.append(tube(np.array(up), 0.0055, 8 if Q >= 0.8 else 6)); sp.append(tube(np.array(lo), 0.0055, 8 if Q >= 0.8 else 6))
        rows = []
        for y in yw[1:]:
            col = []
            for z in np.linspace(zb(y) + 0.004, zt(y) - 0.004, 6):
                q, n = hit((3.0 * s, y, z), (-s, 0, 0)); col.append(q + n * 0.002)
            rows.append(col)
        V, F = patch(np.array(rows))
        if s < 0: F = [tuple(reversed(f)) for f in F]
        wedge.append((V, F))
    # rocker moulding between the arches
    yf, yr = S['wheel_front'][1] - S['arch_r'] - 0.03, S['wheel_rear'][1] + S['arch_r'] + 0.03
    for s in (1, -1):
        path = []
        for y in np.linspace(yf, yr, max(20, int(60 * Q))):
            q, n = hit((3.0 * s, y, 0.30), (-s, 0, 0))
            if q is not None: path.append(q + n * 0.003)
        sp.append(tube(np.array(path), 0.006, 8))
    # skirt bottom edge: a chrome lip along the bottom of each rear skirt
    x_, y_, z_ = S['wheel_rear']; R = S['arch_r']; zs = S['skirt_z']; hw = math.sqrt(max(R ** 2 - (zs - z_ - 0.02) ** 2, 0.01))
    for s in (1, -1):
        path = []
        for y in np.linspace(y_ + hw - 0.01, y_ - hw + 0.01, 30):
            q, n = hit((3.0 * s, y, zs + 0.006), (-s, 0, 0))
            if q is not None: path.append(q + n * 0.002)
        sp.append(tube(np.array(path), 0.0065, 8))
    return merge(*sp), merge(*wedge)


def build_hood_trim():
    """two chrome windsplits along the hood"""
    out = []
    for x in (-0.30, 0.30):
        path = []
        ys = np.linspace(1.50, 2.12, 30)
        for y in ys:
            q, n = hit((x, y, 3.0), (0, 0, -1)); path.append(q + n * 0.004)
        rr = 0.004 + 0.008 * np.sin(np.linspace(0.08, 1, len(ys)) * math.pi / 2) ** 0.5 * np.clip((2.12 - ys) / 0.10, 0, 1) ** 0.5
        out.append(tube(np.array(path), rr, 10 if Q >= 0.8 else 6))
    return merge(*out)


# ------------------------------------------------------------------ interior: door cards, floor, dash, bench seats, steering wheel, headliner
def build_interior():
    trim, seat, carpet, head, wheel_ = [], [], [], [], []
    ys = np.linspace(Y_WS0 - 0.06, Y_BL0 + 0.05, max(16, int(46 * Q)))
    for s in (1, -1):
        rows = []
        for y in ys:
            zb_ = zbelt(y); t = np.linspace(-0.2, cut_t(y), 600); x, z = low(y, t)
            m = (z > 0.44) & (z < zb_ - 0.006)
            xs, zs = x[m], z[m]; k = np.linspace(0, len(xs) - 1, 10).astype(int)
            col = [(s * (xs[i] - 0.05), y, zs[i]) for i in k]
            col.append((s * (xs[-1] - 0.05), y, zb_ - 0.012)); col.append((s * (xs[-1] - 0.008), y, zb_ - 0.012))
            rows.append(col)
        V, F = patch(np.array(rows))
        if s < 0: F = [tuple(reversed(f)) for f in F]
        trim.append((V, F))
    hwc = 0.92
    yw = S['wheel_rear'][1] + S['arch_r'] + 0.02
    carpet.append(rbox((0, (Y_WS0 - 0.04 + yw) / 2, 0.43), (2 * hwc, Y_WS0 - 0.04 - yw, 0.03), 0.01, 3))
    carpet.append(rbox((0, (yw + Y_BL0 + 0.04) / 2, 0.43), (1.0, yw - Y_BL0 - 0.04, 0.03), 0.01, 3))      # between the rear wells
    carpet.append(rbox((0, Y_BL0 + 0.20, zbelt(Y_BL0 + 0.2) - 0.03), (2 * hwc - 0.04, 0.36, 0.02), 0.008, 3))     # parcel shelf
    # dash: padded top under the windshield, face, chrome strip
    yd = Y_WS0 - 0.12
    trim.append(rbox((0, yd, 1.06), (2 * hwc - 0.04, 0.22, 0.12), 0.04, 5))
    trim.append(rbox((0, yd - 0.07, 0.85), (2 * hwc - 0.06, 0.10, 0.30), 0.03, 4))
    wheel_.append(tube([(-hwc + 0.04, yd - 0.115, 0.97), (hwc - 0.04, yd - 0.115, 0.97)], 0.008, 8))
    trim.append(rbox((0, Y_WS0 - 0.02, 0.70), (2 * hwc, 0.04, 0.55), 0.01, 3))                              # kick panel / firewall
    # bench seats: cushion + back, ivory vinyl with pleats
    for yc, w in ((0.08, 1.52), (-1.10, 1.0)):
        NS = 5 if Q >= 0.8 else 3
        seat.append(rbox((0, yc + 0.06, 0.62), (w, 0.52, 0.16), 0.05, NS))
        back = rbox((0, 0, 0), (w, 0.13, 0.52), 0.05, NS)
        seat.append((xf(back[0], rotm('X', math.radians(-12)), (0, yc - 0.24, 0.94)), back[1]))
        for k in (range(-3, 4) if Q >= 0.8 else range(-3, 4, 2)):
            V, F = rbox((0, 0, 0), (0.012, 0.012, 0.44), 0.005, 2)
            seat.append((xf(V, rotm('X', math.radians(-12)), (k * w / 8, yc - 0.17, 0.95)), F))
    # steering wheel (big thin ivory rim, three spokes, chrome horn ring) and column, driver on the left
    sx, sy, sz = -0.40, yd - 0.33, 1.02; tilt = rotm('X', math.radians(-58))
    a = np.linspace(0, 2 * np.pi, 41)
    rim = tube(np.c_[0.205 * np.cos(a), np.zeros(41), 0.205 * np.sin(a)], 0.011, 8, cap=False)
    wheel_.append((xf(rim[0], tilt, (sx, sy, sz)), rim[1]))
    for aa in (math.pi / 2 + 2.1, math.pi / 2 - 2.1, -math.pi / 2):
        sp = tube([(0, 0, 0), (0.19 * math.cos(aa), 0, 0.19 * math.sin(aa))], 0.008, 6)
        wheel_.append((xf(sp[0], tilt, (sx, sy, sz)), sp[1]))
    col = tube([(sx, sy, sz), (sx, yd - 0.05, 0.93)], 0.024, 10)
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
        parts.append(rbox((x, -0.05, 0.30), (0.08, 4.2, 0.10), 0.01, 3))
    parts.append(rbox((0, -1.95, 0.31), (0.9, 0.40, 0.16), 0.03, 3))          # fuel tank
    return merge(*parts)


# ------------------------------------------------------------------ wheels: whitewall bias-ply tyre on a chrome full wheel cover
def wheel(side):
    R, W, rr = S['tyre_r'], S['tyre_w'], S['rim_r']
    seg = int(56 * Q) // 2 * 2
    prof = []
    for t in np.linspace(0, 1, 9):
        prof.append((rr + 0.012 + (R - 0.03 - rr - 0.012) * t, W / 2 * (0.84 + 0.14 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.03 + 0.03 * math.sin(a), W / 2 - 0.03 + 0.03 * math.cos(a)))
    for x in np.linspace(W / 2 - 0.03, -(W / 2 - 0.03), 12):
        prof.append((R - (0.005 if min(abs(x / W - g) for g in (-0.25, 0.0, 0.25)) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.03 + 0.03 * math.cos(a), -(W / 2 - 0.03) - 0.03 * math.sin(a)))
    for t in np.linspace(0, 1, 9)[1:]:
        prof.append((R - 0.03 - (R - 0.03 - rr - 0.012) * t, -W / 2 * (0.84 + 0.14 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    xw = lambda r_: W / 2 * (0.84 + 0.14 * math.sin(((r_ - rr - 0.012) / (R - 0.03 - rr - 0.012)) * math.pi * 0.85)) + 0.0015
    ww = lathe([(rr + 0.035, xw(rr + 0.035)), (rr + 0.07, xw(rr + 0.07)), (rr + 0.105, xw(rr + 0.105))], seg, 'x')   # whitewall band
    f = W / 2 * 0.86
    cover = lathe([(rr + 0.014, f - 0.006), (rr + 0.008, f + 0.004), (rr - 0.01, f + 0.010), (rr - 0.03, f + 0.012), (rr - 0.034, f + 0.018),
                   (rr - 0.05, f + 0.022), (rr * 0.62, f + 0.026), (rr * 0.58, f + 0.034), (rr * 0.40, f + 0.046), (rr * 0.22, f + 0.058),
                   (0.0, f + 0.062)], seg, 'x')
    ribs = []
    for k in range(12 if Q >= 0.8 else 8):              # radial flutes on the cover's outer dish
        a = (k + 0.5) * 2 * math.pi / (12 if Q >= 0.8 else 8)
        V, F = rbox((0, 0, 0), (0.008, 0.05, 0.010), 0.004, 2)
        ribs.append((xf(V, rotm('X', a), (f + 0.026, rr * 0.80 * math.cos(a), rr * 0.80 * math.sin(a))), F))
    cap = lathe([(0.0, f + 0.08), (0.025, f + 0.077), (0.04, f + 0.068), (0.045, f + 0.058), (0.0, f + 0.058)], 24, 'x')
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x')
    parts = [tyre, ww, cover, merge(cap, *ribs), back]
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
    for (x, y, z), skirt in ((S['wheel_front'], None), (S['wheel_rear'], S['skirt_z'])):
        R = S['arch_r']; zc = z + 0.02; n_ = int(120 * max(Q, 0.6))
        a = np.linspace(0, 2 * np.pi, n_, endpoint=False)
        Pc = np.c_[y + R * np.cos(a), zc + R * np.sin(a)]
        if skirt is not None:
            Pc[:, 1] = np.minimum(Pc[:, 1], skirt)
            Pc = Pc[np.r_[True, np.linalg.norm(np.diff(Pc, axis=0), axis=1) > 1e-4]]
        cuts = [(Pc, 0.95 - 0.35, 0.95 + 0.35)]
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
        if c.z < 1.10: continue
        loc, _, _, d = bv.ray_cast(c, n, 0.009)
        if loc is not None:
            # keep a face if any of its corners would show past the glass edge (or only reaches another pane at a corner)
            if all(bv.ray_cast(v.co, n, 0.009)[0] is not None for v in f.verts): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    G.drop_loose(o)                      # single faces left between opened ones
    return len(kill)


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
add('trim_bright_reveal', bright, 'chrome', body); add('trim_surround_pillar_feet', build_pillar_feet(), 'chrome', body)
nopen = open_windows(shell, go)
with bpy.context.temp_override(object=shell, active_object=shell, selected_objects=[shell]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
G.TRIS['body_shell'] = len(shell.data.polygons)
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
           'grille_surround': 'chrome_bright', 'grille': 'mech_grille_back', 'grille_bars': 'mech_grille_argent',
           'grille_centre_bar': 'chrome_bright', 'grille_boss': 'chrome_bright', 'body_headlamp_pods': 'paint_body',
           'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail',
           'lamp_reverse_reflector': 'lamp_reflector', 'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse'}
for k, vfs in build_front().items():
    add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille_') else None)
fb, rbm, guards, brk, plate_f, pocket_f = build_bumpers()
add('bumper_front', fb, 'bumper_chrome', body, sharp=35); add('bumper_rear', rbm, 'bumper_chrome', body, sharp=35)
add('bumper_guards', guards, 'bumper_chrome', body); add('bumper_brackets', brk, 'chassis_mech', body)
add('plate_front', plate_f, 'plate_number', body); add('bumper_plate_pocket', pocket_f, 'mech_plate_pocket', body)
LK.materials(master=False)            # tail lenses defined now: make them see-through too
tl, pl, hd, ex = build_rear()
for k, vfs in tl.items(): add(k, merge(*vfs), KIT_MAT[k], body)
add('plate_pocket', merge(*pl['plate_pocket']), 'mech_plate_pocket', body); add('plate', merge(*pl['plate']), 'plate_number', body)
add('deck_handle', merge(*hd['deck_handle']), 'chrome', body); add('exhaust', ex, 'chrome', body)
sp, wedge = build_spears()
add('side_trim', sp, 'chrome', body); add('livery_quarter_insert', wedge, 'paint_livery_dark', body)
add('hood_windsplits', build_hood_trim(), 'chrome', body)
it, seat, carp, headl, swh = build_interior()
cab = bpy.data.objects.new('interior', None); G.COLL.objects.link(cab); cab.parent = body
add('interior_trim', it, 'interior_trim', cab); add('interior_seats', seat, 'interior_seat', cab)
add('interior_floor', carp, 'interior_carpet', cab); add('interior_headliner', headl, 'interior_headliner', cab)
add('interior_steering', swh, 'interior_wheel', cab)
add('underbody', build_under(), 'chassis_mech', body)

for nm, (x, y, z), side in (('wheel_front_l', S['wheel_front'], -1), ('wheel_front_r', S['wheel_front'], 1),
                             ('wheel_rear_l', S['wheel_rear'], -1), ('wheel_rear_r', S['wheel_rear'], 1)):
    V, F, mi = wheel(side)
    w = obj(nm, V, F, ['rubber_tyre', 'tyre_whitewall', 'chrome', 'chrome', 'wheel_well_satin'], mi=mi, parent=root)
    xm = (np.asarray(V)[:, 0].min() + np.asarray(V)[:, 0].max()) / 2      # the cover stands out: centre the wheel's box on the game's centre
    w.location = (side * x - xm, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
for o in [o for o in SC.objects if o.type == 'MESH' and o.name in ('mirror_l', 'mirror_r', 'body_shell')]: G.drop_loose(o)
_m = bmesh.new(); _m.from_mesh(shell.data)            # arch-cut slivers that survive as 1-face islands (orphan gate)
bmesh.ops.remove_doubles(_m, verts=_m.verts[:], dist=2e-4); bmesh.ops.dissolve_degenerate(_m, dist=2e-4, edges=_m.edges[:])
bmesh.ops.triangulate(_m, faces=_m.faces[:])
_m.faces.ensure_lookup_table()
_ka = 1.0 / max(1.0, QB * QR) ** 0.5      # thresholds follow face size: on the dense master the fixed ones cut real faces and left slits (2026-11-27)
_k = [f for f in _m.faces if f.calc_area() < 1e-6 * _ka or (f.calc_area() < 1e-5 * _ka and f.calc_center_median().z < 0.40) or (f.calc_area() < 1e-4 * _ka and any(len(e.link_faces) > 2 for e in f.edges))]   # 3-face edges
if _k: bmesh.ops.delete(_m, geom=_k, context='FACES')
bmesh.ops.delete(_m, geom=[v for v in _m.verts if not v.link_faces], context='VERTS')
_m.to_mesh(shell.data); _m.free(); shell.data.update(); G.drop_loose(shell)

if AO:
    G.bake_ao(fixed={'bumper_': 0.95, 'glass': 0.98, 'trim_surround_black': 0.9, 'trim_surround_pillar_feet': 0.9, 'trim_bright_reveal': 1.0, 'mirror_r_glass': 1.0, 'mirror_l_glass': 1.0,
                     'lamp_': 1.0, 'grille': 0.85, 'plate': 1.0, 'shut_lines': 0.8, 'livery_': 0.97, 'side_trim': 1.0,
                     'hood_windsplits': 1.0, 'door_handles': 1.0, 'deck_handle': 1.0}, samples=48, smooth=2)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'cruiser_g1', 'base': 'hardtop',
                          'method': 'analytic one-skin body + parts laid on the skin + open windows over an interior + baked AO; no textures'})
print('REPORT', json.dumps({'opened_faces': nopen, 'tris_total': int(sum(G.TRIS.values())),
                            'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
feature_lines()
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (cruiser_g1.py feature_lines); recon/sedan/gates.py MF_FEATURES',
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
