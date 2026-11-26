# Monster truck, built the hot rod / police car way: clean analytic surfaces sampled densely (no scan noise),
# one continuous cab-and-front skin with the greenhouse rising out of the shoulder (no cab set on top), and real separate parts:
# pickup bed and tailgate, glass and black window surround, mirrors on mounts, lamps, grille, bumpers, fender flares,
# tube frame, four-link suspension with coil-over shocks, axles and differentials, roll cage, huge lugged tyres on deep-dish wheels.
# Ambient occlusion baked to vertex colour; no textures and no photo pixels; the side stripe is vector geometry (livery).
#
# Size and stance: the Cross Country Chaos monster truck the game ships (car-game assets/vehicles/monster.glb = ModelForge
# host/public/models/data/ccc_monster.glb, 2026-11-24): wheel centres, tyre size, body length, width, belt and roof height measured
# from that file (recon/monster/README.md). Shape cleaned up, generic pickup, no badges.
# The roof is a clean flat crown (no roof lamp pods), so the shop's roof scoop and roof light bar seat on it; the driving lamps
# that sat on the old roof moved to the front bumper.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), same frame as the game file.
# usage: python3 monster_g1.py out.glb [--q=0.8] [--noao]       (--q: sampling density; game LOD0 / Low use smaller values)
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, tube, rbox, merge, mirror_x, obj, mat, patch
import lampkit as LK


def tube(path, r, seg=12, cap=True):
    """mfgeom.tube with long straight runs split under 1 m (v7: the lighter game file tipped the axle and roll cage
    slivers over the PFX-M01 stretched-triangle share)"""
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
QB = float(_qb[0][8:]) if _qb else Q    # body skin density on its own: the game file keeps the full body (smooth A-pillar feet)
                                        # and samples wheels, glass and the chassis less densely

# ------------------------------------------------------------------ SPEC (metres), measured from the game truck
S = dict(
    name='monster',
    nose=2.343, tail=-0.22,                                   # regular cab and front skin (cab back where the game truck's is); the bed is its own part behind it
    wheel_front=(1.237, 1.731, 0.733), wheel_rear=(1.237, -1.715, 0.733), tyre_r=0.733, tyre_w=0.77, rim_r=0.37,
    arch_r=0.92, arch_r_rear=0.80,                         # the old truck's rear arches sit lower than the front ones
    # nose: a flat hood running right to a crisp front edge (end_r 3 cm) over a flat upright grille face, and square front
    # corners in plan (Edgar 2026-11-26: the old 22 cm roll-over read as a soft, wavy band across the nose)
    ZT=[(2.373, 1.966), (2.343, 1.975), (2.31, 1.986), (2.25, 1.994), (2.15, 1.998), (1.90, 2.005), (1.50, 2.02), (1.10, 2.03),
        (0.98, 2.035), (0.50, 2.03), (0.12, 2.025), (-0.13, 2.02), (-0.22, 2.018), (-0.25, 2.016)],
    ZB=[(2.40, 1.30), (2.37, 1.28), (2.30, 1.255), (2.10, 1.245), (1.00, 1.235), (-0.08, 1.235), (-0.22, 1.238), (-0.25, 1.24)],
    HW=[(2.373, 0.862), (2.343, 0.868), (2.31, 0.873), (2.25, 0.877), (2.10, 0.879), (1.00, 0.88), (-0.13, 0.88), (-0.22, 0.88), (-0.25, 0.88)],
    # greenhouse height above the shoulder: windshield from the cowl (0.98) to the roof, near-upright backlight at the cab back
    # v7 (Edgar 2026-11-26 "cab isn't designed right"): the 90s Ford cab. Windshield stood up to ~38 deg from vertical (v6 leaned
    # 52 deg, a sports-car rake), a tight windshield-to-roof corner, a level roof (v6 sagged 4 cm to the back), upright backlight
    HC=[(1.20, 0.0), (1.03, 0.0), (1.00, 0.002), (0.97, 0.016), (0.94, 0.046), (0.90, 0.098), (0.85, 0.165), (0.80, 0.232), (0.75, 0.30), (0.71, 0.356),
        (0.67, 0.405), (0.64, 0.435), (0.61, 0.452), (0.57, 0.46), (0.45, 0.466), (0.15, 0.47), (0.00, 0.469), (-0.12, 0.466),
        (-0.18, 0.462), (-0.21, 0.455), (-0.235, 0.44), (-0.25, 0.40), (-0.27, 0.002), (-0.28, 0.0)],    # cab back: the greenhouse runs to the end, the end plate is the back panel
    gh_inset=0.10, tumble=0.11, roof_full=0.47,     # v5: cab 8.5 cm taller (Edgar: "cab is too short/low"). v7: glass sides near upright (tumblehome 0.18 -> 0.11), like the 90s Ford
    NT=26.0, NB=17.0, ZC=0.5,                       # v5: squarer sections, tighter shoulder and sill corners (Edgar: still not crisp)
    # crisp-line style (Edgar 2026-11-26: "needs crisper lines"): a sharp horizontal body crease along the cab and bed sides
    # just above the arch flares, tight end radii, a crisp roof edge
    arch_sq=(0.97, 0.56, 1.02),     # squared arch: flat top at 0.97 R, top corners at 0.56 R, feet at 1.02 R, 9 cm radii
    crease_z=1.765, crease_h=0.0055, crease_w=0.04, crease_tuck=10.0, crease_d=0.018, end_r=0.03, end_r_back=0.03, roof_edge=0.013, shoulder_a=0.04,   # v7: shoulder handle 2.8 -> 4 cm, the more upright glass wall turns off the belt ledge without a crease
    door_y=(0.90, -0.10), hood_x=0.74, hood_y=(1.08, 2.30), hood_front_z=1.895,
    bed=(-0.285, -2.45), bed_top=1.945, bed_bot=1.245, bed_floor=1.44, bed_wall=0.045,
    paint=(31, 160, 42),         # the game's monster green; the paint shop and the Workbench colour picker recolour paint_body
)
if '--spec' in ARGS: S.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.35, 0.22, coat=1.0)            # clear coat over the paint (VG21: no plastic look)
mat('paint_livery_black', (42, 42, 45), 0.0, 0.35)           # blacks lifted to >= 0.02 linear (VG21: crushed blacks read as plastic); side stripe: livery paint, the colour picker leaves it black
mat('glass', (52, 60, 68), 0.0, 0.05)
mat('trim_surround_black', (42, 42, 44), 0.0, 0.45)   # v8: not 'window_trim': car-game's loader treats any material named glass/window as glass (mirror-like), so the black surrounds rendered as speckled glass in the game
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('mech_grille_black', (42, 42, 44), 0.1, 0.55)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('polished_alu', (205, 208, 212), 1.0, 0.22)
mat('rubber_tyre', (42, 42, 43), 0.0, 0.88)
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('mech_gunmetal', (70, 72, 76), 0.8, 0.45)
mat('mech_spring_red', (170, 24, 22), 0.3, 0.4)
mat('lamp_head_lens', (230, 234, 238), 0.0, 0.05)
mat('lamp_reflector', (200, 204, 210), 1.0, 0.15)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_amber', (230, 120, 20), 0.0, 0.2)
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('mech_bed_liner_satin', (44, 44, 46), 0.0, 0.8)     # spray-in bed liner: never takes paint (not a body panel)
mat('mech_cage_satin', (44, 44, 46), 0.0, 0.6)          # roll cage tubes: chassis, never paint
mat('mech_flare_satin', (44, 44, 46), 0.0, 0.6)         # bolt-on black plastic fender flares, never paint
mat('mech_mirror_satin', (44, 44, 46), 0.0, 0.6)        # v6: bolt-on truck mirrors (foot, arms, housing) are hardware like the flares, never paint
mat('mech_step_black', (40, 40, 42), 0.0, 0.75)        # v7: step pads, plate pocket, tailgate handle pocket (black hardware, never paint)
mat('lamp_pod_housing', (44, 44, 46), 0.0, 0.6)         # driving lamp bodies are part of the lamps

AR = lambda y: S['arch_r'] if y > 0 else S['arch_r_rear']
ZT, ZB, HW, HCp = P(S['ZT']), P(S['ZB']), P(S['HW']), P(S['HC'])
NT, NB = S['NT'], S['NB']
Y_WS0 = min(y for y, h in S['HC'] if h == 0 and y > 0)
Y_BL0 = max(y for y, h in S['HC'] if h == 0 and y < 0)


def hc(y):
    h = float(np.clip(HCp(y), 0.0, S['roof_full'] + 0.02)) if Y_BL0 < y < Y_WS0 else 0.0
    return h if h > 0.002 else 0.0


def low(y, t):
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    zc = zb + (zt - zb) * S['ZC']
    s, c = np.sin(t), np.cos(t)
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
    wtop, wbot = w - 0.02, w - 0.035
    ww = np.where(s >= 0, w + (wtop - w) * np.abs(s) ** 3, w + (wbot - w) * np.abs(s) ** 4)
    ww = ww + crease(zs) * crease_fade(y)
    n = np.where(s >= 0, NT, NB)
    return ww * np.sign(c) * np.abs(c) ** (2 / n), zs


def crease(z):
    """body crease: a sharp horizontal line at crease_z. Above it the side leans back crease_h over crease_w; below it the
    lower panel tucks in under the line (crease_tuck degrees, easing back to upright over crease_d), the square-body look.
    The fold turns ~17 degrees at one line, so it reads as a crisp edge while the paint smoothness gate stays at 20."""
    z = np.asarray(z, float); zr, h, w = S['crease_z'], S['crease_h'], S['crease_w']
    up = h * np.clip(1 - (z - zr) / w, 0, 1)
    tk = math.tan(math.radians(S['crease_tuck'])); d = S['crease_d']
    dn = h - d * (1 - np.exp(-np.clip(zr - z, 0, None) * tk / d))
    return np.where(z >= zr, up, dn)


def crease_fade(y):
    return float(np.clip((S['nose'] - 0.08 - y) / 0.14, 0, 1))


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
    f = float(np.clip((H - 0.12) / 0.15, 0, 1)); a3 = a * (1 - f) + min(S['roof_edge'], a) * f    # shoulder eased, roof edge crisp (not on the pillar feet)
    p1 = p0 + d0 * a; p2 = p3 - d3 * a3
    s = np.linspace(0, 1, n_wall)[:, None]
    wr = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
    # roof crown: 1.5 cm of camber across the roof (rain runs off, still flat enough for roof gear)
    xc = xd * k; cam = 0.015 * (H / S['roof_full']) * (1 - (xc / max(abs(xc[0]), 1e-6)) ** 2)
    cap = np.c_[xc, zd + H + cam]
    return dict(wall=wr, cap=cap, H=H, k=k, tc=tc)


def resample(poly, n, w=0.12, ends=True):
    """n points along a polyline by arc length plus turning (tight corners get more points)"""
    keep = np.r_[True, np.linalg.norm(np.diff(poly, axis=0), axis=1) > 1e-7]; poly = poly[keep]
    seg = np.diff(poly, axis=0); sl = np.linalg.norm(seg, axis=1)
    cr = seg[:-1, 0] * seg[1:, 1] - seg[:-1, 1] * seg[1:, 0]
    ang = np.r_[0, np.abs(np.arctan2(cr, np.sum(seg[:-1] * seg[1:], axis=1)))]
    L = np.r_[0, np.cumsum(sl + w * ang)]
    q = np.linspace(0, L[-1], n) if ends else np.linspace(0, L[-1], n + 2)[1:-1]
    return np.c_[np.interp(q, L, poly[:, 0]), np.interp(q, L, poly[:, 1])]


def body_section(y, nc):
    """closed ring CCW seen from the nose: greenhouse (right cut, over the top, left cut), then the lower body from the left
    cut round the bottom to the right cut. Each half is resampled by arc length plus turning on its own (fixed point counts,
    so rings line up station to station), and the boxy shoulder corners get enough points on both sides."""
    tc = cut_t(y); M = nc // 2; nl = nc - M
    tl = np.linspace(math.pi - tc, 2 * math.pi + tc, 2400)
    # the boxy superellipse races through the flat sides in t, so add samples evenly spaced in height there (dense round the
    # body crease), or the crease and the tuck under it fall between two samples
    zt, zb = float(ZT(y)), float(ZB(y)); zc = zb + (zt - zb) * S['ZC']
    zz = np.unique(np.r_[np.linspace(zb + 0.002, zt - 0.002, 400), np.linspace(S['crease_z'] - 0.06, S['crease_z'] + 0.06, 121)])
    zz = zz[(zz > zb) & (zz < zt)]
    sv = np.where(zz >= zc, ((zz - zc) / (zt - zc)) ** (NT / 2), -((zc - zz) / (zc - zb)) ** (NB / 2))
    asn = np.arcsin(np.clip(sv, -1, 1))
    tx = np.r_[2 * math.pi + asn, math.pi - asn]
    tl = np.unique(np.r_[tl, tx[(tx >= math.pi - tc) & (tx <= 2 * math.pi + tc)]])
    lowp = np.c_[low(y, tl)[0], low(y, tl)[1]]
    u = upper(y, 60, 400); wr = u['wall']; wl = wr[::-1] * [-1, 1]
    poly = np.r_[wr, u['cap'][1:-1], wl]
    up = resample(poly, M, 0.35 * min(1.0, u["H"] / 0.12), ends=False)
    lo = resample(lowp, nl, 0.30, ends=True)
    if crease_fade(y) > 0:                     # put a ring point exactly on the crease on each side, so the fold is one sharp line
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
    parts = [np.linspace(n1, 0.06, int(12 * QB)), np.linspace(0.06, 0.40, int(5 * QB)),
             np.linspace(0.40, Y_WS0 + 0.06, int(36 * QB)), np.linspace(Y_WS0 + 0.06, n0 - 0.16, int(17 * QB)),
             np.linspace(n0 - 0.16, n0, int(14 * QB)),
             np.linspace(Y_WS0 - 0.25, Y_WS0 - 0.005, int(24 * QB))]   # windshield pillar feet: dense rings (the cowl panel covers the lowest 4 cm)
    return np.unique(np.round(np.concatenate(parts), 5))


FEATURES = []      # deliberate crisp feature lines (world polylines), written next to the glb for the smoothness gate


def feature_lines():
    """roof edge and A-pillar corner (greenhouse wall meets cap), and the shoulder and sill corners of the lower body: the
    lines Edgar asked to be crisp. recon/sedan/gates.py lets the paint fold up to max_deg within tol of these, nowhere else."""
    ys = np.linspace(Y_BL0 + 0.005, Y_WS0 - 0.005, 160)
    for sd in (1, -1):
        FEATURES.append(np.array([[sd * upper(y, 60, 60)['wall'][-1, 0], y, upper(y, 60, 60)['wall'][-1, 1]] for y in ys]))
        for t in (math.pi / 4, -math.pi / 4):
            yy = np.linspace(S['tail'], S['nose'], 200); P_ = [low(y, np.array([t])) for y in yy]
            FEATURES.append(np.array([[sd * float(px[0]), y, float(pz[0])] for (px, pz), y in zip(P_, yy)]))


def build_body():
    nc = int(168 * QB) // 4 * 4
    ys = stations(); rings = [body_section(y, nc) for y in ys]
    FEATURES.append(rings[0]); FEATURES.append(rings[-1])          # cab back and nose outlines: crisp turn-overs
    def close(r, sgn, rr=0.06, n=8):
        # round the end off on a quarter circle of radius rr (each step turns ~11 degrees), then a flat end plate
        c = r.mean(0); d = c - r; d[:, 1] = 0; L = np.linalg.norm(d, axis=1, keepdims=True); d = d / np.maximum(L, 1e-9)
        out = [r + d * rr * (1 - math.cos(th)) + [0, sgn * rr * math.sin(th), 0] for th in np.radians(np.linspace(90 / n, 90, n))]
        out += [c + (out[-1] - c) * kk for kk in (0.75, 0.45, 0.15)]
        return out
    def close_nose(r, dy):
        c = r.mean(0); return [c + (r - c) * kk + [0, dy * (1 - kk) ** 0.6, 0] for kk in (0.97, 0.90, 0.78, 0.60, 0.40, 0.20, 0.06)]
    def close_round(r, rp, rr=0.035, n=8, inplane=False):
        """round the end over on circles tangent to the surface: each point leaves along its own longitudinal tangent t and
        turns towards the centre of the end face (d) on a circle of radius rr, so no ring-to-ring step turns more than a few
        degrees; then a flat end plate"""
        c = r.mean(0); t = r - rp; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        d = c - r; d[:, 1] = 0; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        if inplane:   # square end (the nose): turn square to the ring's own edge, not towards its centre, or the corners twist
            T = np.roll(r, -1, 0) - np.roll(r, 1, 0); m = np.c_[T[:, 2], np.zeros(len(r)), -T[:, 0]]
            m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); m *= np.sign(np.sum(m * d, axis=1))[:, None]
            d = m
        nn = d - t * np.sum(d * t, axis=1, keepdims=True); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        Th = np.arccos(np.clip(np.sum(d * t, axis=1), -1, 1))[:, None]
        out = [r + rr * (np.sin(Th * k / n) * t + (1 - np.cos(Th * k / n)) * nn) for k in range(1, n + 1)]
        if inplane:     # square end: spread each point's small y difference over the turn, so the end plate is flat
            dy = out[-1][:, 1].max() - out[-1][:, 1]
            out = [o + np.c_[np.zeros(len(o)), dy * (k + 1) / n, np.zeros(len(o))] for k, o in enumerate(out)]
        e = out[-1]; ce = e.mean(0)
        out += [ce + (e - ce) * kk for kk in ((0.9, 0.78, 0.64, 0.5, 0.36, 0.22, 0.08) if inplane else (0.8, 0.55, 0.3, 0.08))]
        return out
    rings = close_round(rings[0], rings[1], S['end_r_back'], 16)[::-1] + rings + close_round(rings[-1], rings[-2], S['end_r'], 11, inplane=True)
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
    """side window on the greenhouse wall: from d_bot above the belt to d_top below the roof edge, measured along the wall
    (constant widths, so the A-pillar and the belt reveal are even; v4 used fractions of the wall and the pillar tapered)"""
    rows = []
    for y in np.linspace(y0, y1, nr):
        w = upper(y, 400, 40)['wall']; L = _arc(w); a_, b_ = d_bot, max(d_bot + 1e-4, L[-1] - d_top)
        ss = np.linspace(a_, b_, nc)
        rows.append(np.c_[np.interp(ss, L, w[:, 0]) * side, np.full(nc, y), np.interp(ss, L, w[:, 1])])
    return np.array(rows)


def wall_len(y): return float(_arc(upper(y, 400, 40)['wall'])[-1])


def cap_grid(y0, y1, d_in, nr, nc):
    """windshield / roof patch on the greenhouse cap, inset d_in from each roof edge measured along the cap (even A-pillars)"""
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
OUT_BACK = lambda Gr: np.dstack([np.zeros(Gr.shape[:2]), -np.ones(Gr.shape[:2]), np.zeros(Gr.shape[:2])])


def y_where_h(h, front=True):
    ys = np.linspace(0.0, Y_WS0, 3000) if front else np.linspace(Y_BL0, 0.0, 3000)
    hs = np.array([hc(y) for y in ys])
    return float(np.interp(h, hs[::-1], ys[::-1])) if front else float(np.interp(h, hs, ys))


def grid_loop(Gr, out):
    """the closed outer edge of a grid on the skin, with the outward skin normal at each point"""
    n = orient(surf_normals(Gr), Gr, out)
    pick = lambda A: np.r_[A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]]
    return pick(Gr), pick(n)


def bead_loop(P_, N_, r, seg, lift):
    """a round moulding along a closed loop on the skin: centre lifted `lift` off the skin, so part of it sits in the gasket"""
    P_ = np.asarray(P_, float); N_ = np.asarray(N_, float)
    if Q < 0.8: P_, N_ = P_[::2], N_[::2]                  # game files: every other point
    T = np.roll(P_, -1, 0) - np.roll(P_, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); rings = []
    for p, n, t in zip(P_, N_, T):
        n = n - t * (n @ t); n /= max(np.linalg.norm(n), 1e-9); b_ = np.cross(t, n)
        c = p + n * lift; rings.append(c + r * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * b_))
    rings.append(rings[0])
    return loft(rings)


def build_glass():
    """glass in black surrounds with even reveals. The A-pillar is the painted corner between the windshield (on the cap) and
    the door glass (on the wall): both glass edges sit a fixed distance from that corner, so the pillar is one straight, even
    strip from the cowl to the roof (Edgar 2026-11-26 circled v4's stepped windshield corner).
    v7 (Edgar: "windshield trim missing, and trim around back glass and side windows"): the black surround alone vanished
    against the dark glass, so every opening now also gets a bright reveal moulding round its outer edge, the way the 90s Ford
    windshield, door glass and back glass are trimmed. The door glass stops at the door's rear frame, leaving the wide painted
    rear pillar of a regular cab (v6 ran it to within 9 cm of the cab back)."""
    trim, glass, bright = [], [], []
    PIL, REV = 0.045, 0.022                                 # half pillar (corner to glass edge), black reveal round the glass
    RB, SB = 0.0085, max(6, int(8 * Q))                     # reveal moulding radius, sides
    ys = np.linspace(0.0, Y_WS0, 4000); Ls = np.array([wall_len(y) for y in ys[::40]])
    yA = float(np.interp(-(PIL + 0.03 + 0.06), -Ls, ys[::40]))   # door glass starts where the wall is tall enough for it
    yC = S['door_y'][1] + 0.03                              # v7: glass ends 3 cm ahead of the door's rear edge
    nr = max(10, int(34 * Q)); nc = max(6, int(12 * Q))
    for side in (1, -1):
        tg = side_glass_grid(yA - 0.012, yC - 0.01, 0.03 - 0.012, PIL - REV, nr, nc, side)
        trim.append(laid(tg, 0.0025, OUT_SIDE))
        glass.append(laid(side_glass_grid(yA, yC + 0.035 - 0.022, 0.03, PIL, nr, nc, side), 0.0045, OUT_SIDE))
        bright.append(bead_loop(*grid_loop(tg, OUT_SIDE), RB, SB, 0.0025))
    yt = y_where_h(S['roof_full'] - 0.03, True); yb = y_where_h(0.012, True)
    wg = cap_grid(yt + 0.022, yb - 0.005, PIL - REV, int(40 * Q), int(36 * Q))
    trim.append(laid(wg, 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt, yb + 0.02, PIL, int(40 * Q), int(36 * Q)), 0.0045, OUT_UP))
    bright.append(bead_loop(*grid_loop(wg, OUT_UP), RB, SB, 0.0025))
    # backlight: on the near-upright cab back, between the C-pillars
    zr = float(ZT(S['tail'])) + S['roof_full'] - 0.048      # roof edge at the cab back
    bg, bn = face_grid(-0.60, 0.60, 2.10, zr - 0.035, 0.0, int(28 * Q), int(10 * Q), rear=True, rc=0.03)
    trim.append(patch(bg + bn * 0.0025, 0.0, bn))
    glass.append(face_patch(-0.578, 0.578, 2.122, zr - 0.057, 0.0045, int(28 * Q), int(10 * Q), rear=True, rc=0.02))
    bright.append(bead_loop(*grid_loop(bg, OUT_BACK), RB, SB, 0.0025))
    return merge(*trim), merge(*glass), merge(*bright)


def build_drip_rails():
    """v7: roof drip rails, the 90s Ford's crisp line along each roof edge from the windshield corner to the cab back"""
    yt = y_where_h(S['roof_full'] - 0.03, True); ye = S['tail'] - 0.005
    out = []
    for side in (1, -1):
        path = []
        for y in np.linspace(yt - 0.02, ye, max(12, int(40 * Q))):
            u = upper(y, 200, 40); w = u['wall']; p = w[-4]          # just under the roof edge
            path.append((side * (p[0] + 0.006), y, p[1]))
        out.append(tube(np.array(path), 0.0055, max(6, int(8 * Q)), cap=True))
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


def face_patch(x0, x1, z0, z1, off, nx=16, nz=8, thick=0.0, rear=False, rc=0.0, y_from=None):
    Gr, Nn = face_grid(x0, x1, z0, z1, off, nx, nz, rear, rc, y_from)
    return patch(Gr, thick, Nn)


def face_grid(x0, x1, z0, z1, off, nx=16, nz=8, rear=False, rc=0.0, y_from=None):
    yy = (4.0 if not rear else -4.0) if y_from is None else y_from
    d = (0, -1, 0) if not rear else (0, 1, 0)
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
    """black cowl / wiper panel across the base of the windshield: covers the windshield pillar feet, where the greenhouse
    leaves the hood, and gives the hood a crisp back edge"""
    us = np.r_[np.linspace(-0.80, -0.56, 13), np.linspace(-0.50, 0.50, 9), np.linspace(0.56, 0.80, 13)]; vs = np.linspace(0.95, 1.07, 9)   # fixed: dense over the pillar feet at every LOD. v5: starts 3 cm further forward in the middle; on the taller, steeper windshield its back strip faced forward (PFX-M04 front view)
    ky = lambda u: 1.0 + 0.25 * (lambda t: t * t * (3 - 2 * t))(float(np.clip((abs(u) - 0.52) / 0.24, 0, 1)))   # v5: back edge eases from y 0.95 in the middle to 0.92 over the pillar feet, where the door lines end
    Gr, Nn = ray_grid(us, vs, lambda u, v: (u, 1.07 - (1.07 - v) * ky(u), 3.0), (0, 0, -1), 0.0)
    off = np.interp(vs, [0.95, 1.00, 1.035, 1.07], [0.011, 0.011, 0.003, 0.003])[:, None, None]
    return patch(Gr + Nn * off, 0.004, Nn)


def surf_line(pts, d, off, r, every=2, smooth=5):
    """a groove line laid on the skin: rays along d from each point, a 4-sided tube just proud of the hits. every/smooth thin
    and average the hits (fine on flat panels; lines that cross the crease use section_line instead)"""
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
    """door shut line at station y: up the side from z_from, over the body crease and the shoulder, across the belt ledge to the
    window surround, following the analytic section exactly (sampled every 6 mm, a point on the crease itself), each point
    snapped onto the mesh along the section normal (12 mm steps in the game files). Points over an arch opening are dropped (the line splits there).
    Edgar 2026-11-26: the old line stopped short under the crease and its 2-point chords cut through the crease peak."""
    step = step or (0.006 if Q >= 0.8 else 0.012)
    tc = cut_t(y); t = np.linspace(-math.pi / 2 + 1e-3, tc, 8000)
    x, z = low(y, t); keep = z >= z_from; x, z = x[keep], z[keep]
    w = upper(y, 200, 40)['wall']; Lw = _arc(w); k_ = Lw <= 0.026            # and 2.6 cm up the greenhouse wall, ending under the window surround (glass starts at 3 cm)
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
    for rn in runs:                                          # light 3-point average: hits jump a little between skin triangles
        rn = np.array(rn); rn[1:-1] = (rn[:-2] + rn[1:-1] + rn[2:]) / 3; out.append(tube(rn, r, 4, cap=False))
    return out


def zbelt(y): return upper(y, 60, 60)['wall'][0, 1]


def build_shut_lines():
    lines = []; r, off = 0.0028, 0.0016
    ev = 2 if Q >= 0.8 else 4                                  # v7: straight runs every 4th point in the game files (R8 budget)
    yf, yr = S['door_y']; zsill = 1.31
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        for y in (yf, yr):
            lines += section_line(y, s, zsill, off, r, None if Q >= 0.8 else 0.016)
        lines.append(surf_line([(X, y, zsill) for y in np.linspace(yf, yr, 90)], d, off, r, every=ev))
    # hood: side lines along the top, over the crisp front edge, and the front line across the nose face under the edge
    hx = S['hood_x']; y0, y1 = S['hood_y']; zf = S['hood_front_z']
    lines.append(surf_line([(x, y0, 3.0) for x in np.linspace(-hx, hx, 80)], (0, 0, -1), off, r, every=ev))
    yE, zE = S['nose'] - 0.03, zf + 0.03                       # centre of the swing round the front edge
    for s in (1, -1):
        pts, dirs = [], []
        for y in np.linspace(y0, yE, 70 if Q >= 0.8 else 36): pts.append((s * hx, y, 3.0)); dirs.append((0, 0, -1))
        for ph in np.radians(np.linspace(5, 85, 12 if Q >= 0.8 else 8)):
            u = np.array([0, math.sin(ph), math.cos(ph)]); pts.append(tuple(np.array([s * hx, yE, zE]) + u)); dirs.append(tuple(-u))
        path = []
        for p_, d_ in zip(pts, dirs):
            q, n = hit(p_, d_)
            if q is not None: path.append(q + n * off)
        q, n = hit((s * hx, 4.0, zf), (0, -1, 0)); path.append(q + n * off)
        lines.append(tube(np.array(path), r, 4, cap=False))
    lines.append(surf_line([(x, 4.0, zf) for x in np.linspace(-hx, hx, 80)], (0, -1, 0), off, r, every=ev))
    return merge(*lines)


def build_handles():
    out = []; yr = S['door_y'][1]
    for s in (1, -1):
        p, n = hit((3.0 * s, yr + 0.16, 1.855), (-s, 0, 0))
        V, F = rbox((0, 0, 0), (0.03, 0.17, 0.035), 0.012, 4); out.append((V + p + n * 0.01, F))
    return merge(*out)


def build_mirrors():
    """big truck mirrors: foot on the door skin under the front corner of the window (7 mm into the skin), two arms out,
    tall housing, glass on its back face"""
    parts = []; y_m = S['door_y'][0] - 0.09
    for s in (1, -1):
        z = zbelt(y_m) - 0.05
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        foot = rbox((0, 0, 0), (0.03, 0.12, 0.08), 0.012, 4); foot = (foot[0] + p + n * 0.008, foot[1])
        hc_ = p + n * 0.092 + [0, -0.02, -0.012]          # head just outside the door skin, level with the old truck's mirrors
        arm1 = tube([p + n * 0.012 + [0, 0, 0.02], p + n * 0.035 + [0, 0, 0.035], hc_ - n * 0.05 + [0, 0, 0.05]], 0.013, 10)
        arm2 = tube([p + n * 0.012 + [0, 0, -0.02], p + n * 0.035 + [0, 0, -0.04], hc_ - n * 0.05 + [0, 0, -0.03]], 0.011, 10)
        head = rbox((0, 0, 0), (0.13, 0.08, 0.20), 0.028, 6); head = (head[0] + hc_, head[1])
        gl = rbox((0, 0, 0), (0.11, 0.006, 0.175), 0.024, 4); gl = (gl[0] + hc_ + [0, -0.0415, 0], gl[1])
        parts.append((s, [foot, arm1, arm2, head], gl))
    return parts


def kit_on_face(P, x, z, out, y_from=4.0, sink=0.0):
    """put a lampkit part set on the nose face at (x, z): local y along the face normal"""
    q, n = hit((x, y_from, z), (0, -1, 0)); n = np.array([0.0, 1.0, 0.0]) if n is None else n
    for k, vfs in P.items():
        for vf in vfs: out.setdefault(k, []).append(LK.place(vf, q - n * sink, n))


def build_front():
    """lifted-90s-Ford front (Edgar's reference photos, 2026-11-26 v6): a big chrome-surround grille, 3 x 3 openings with deep
    argent bars set back behind the surround lip, filling the face from just under the hood edge down to the bumper; tall
    composite headlamps right against it, each with its amber park/turn lamp under it in one shared chrome housing. Below them
    the chrome bumper (build_bumpers) runs straight across, so no painted band is left between the lamps and the bumper.
    v4/v5 had a 0.84 x 0.29 m grille and 0.25 x 0.175 m lamps floating in a 0.67 m tall green face."""
    out = {}
    gw, gh, gz = 0.88, 0.35, 1.682                     # grille opening; surround 2.8 cm round it: x +-0.468, z 1.479 to 1.885 (hood line 1.895)
    kit_on_face(LK.egg_crate_grille(gw, gh, 0.016, 0.028, rows=3, cols=3, depth=0.075, bar=0.030, recess=0.022, q=Q), 0.0, gz, out)
    lw, hx = 0.29, 0.660                               # composite lamp width and centre (housing x 0.479 to 0.841: 1 cm off the grille, inside the corner turn)
    hz, hh, tz, th = 1.752, 0.20, 1.560, 0.090         # headlamp z 1.632-1.872 with bezel, amber 1.506-1.614
    for s in (1, -1):
        kit_on_face(LK.rect_headlamp(lw, hh, 0.016, cells=2, stand=0.046, q=Q), s * hx, hz, out)
        kit_on_face(LK.turn_lamp(lw, th, stand=0.040, q=Q), s * hx, tz, out)
        # the shared chrome housing round headlamp and park lamp: one fitted unit, its sides standing 5 cm off the face
        zc, hc = (hz + hh / 2 + 0.020 + tz - th / 2 - 0.009) / 2, (hz + hh / 2 + 0.020) - (tz - th / 2 - 0.009)
        kit_on_face({'lamp_head_bezel': [LK.frame_ring(lw + 0.040, hc, 0.020, [(0.016, -0.003), (0.016, 0.050), (0.010, 0.056),
                                                                                (0.002, 0.052), (0.0, 0.040)], 5)]}, s * hx, zc, out)
    return out


def build_bumpers():
    """pressed chrome front bumper (C-channel, swage lines, wrapped ends) on brackets to the frame rails; rear bumper and step.
    v6: 22 cm tall with its top just under the grille surround and the lamp housings (the reference trucks' bumper sits right
    under the grille), so the old green band below the lamps is gone; brackets taller to reach it"""
    yF = S['nose'] + 0.118; yR = S['bed'][1] - 0.045        # v6: 1.3 cm further out, clear of the nose's lower lip now it is level with it
    fb = LK.channel_bumper(0.81, 0.22, wrap=0.06, wrap_r=0.06, depth=0.08, q=Q)['bumper_front'][0]   # v6: short wraps, now level with the body they stop 4.5 cm ahead of it
    fb = (fb[0] + [0, yF, 1.358], fb[1])          # top lip 1.474, bottom 1.242
    br = []
    for x in (-0.47, 0.47):
        br.append(rbox((x, (2.24 + yF - 0.08) / 2, 1.15), (0.07, yF - 0.08 - 2.24 + 0.02, 0.18), 0.01, 3))      # up to the bumper's bottom lip, under the body
        yb = S['bed'][1] - 0.077 + 0.08                      # v7: rear brackets end at the back of the new rear bumper
        br.append(rbox((x, (-2.32 + yb) / 2, 1.10), (0.07, -2.32 - yb + 0.004, 0.07), 0.01, 3))
    return fb, merge(*br)


def build_pods():
    """four round driving lamps bolted to the face of the front bumper (they sat on the roof of the old truck): kit round lamps,
    each on a base plate, a short stub and a U-bracket with its pivot bolts. v6: moved down off the old green band"""
    yF = S['nose'] + 0.118 + 0.006; out = {}; z = 1.358; R = 0.068; dp = 0.046
    for x in (-0.62, -0.36, 0.36, 0.62):
        P = LK.round_lamp(R, depth=dp, q=Q); yl = yF + 0.015 + dp            # lamp front; its housing back 1.5 cm off the bumper face (keeps the truck within 2% of its length)
        for k, vfs in P.items():
            for V, F in vfs: out.setdefault(k, []).append((np.asarray(V) + [x, yl, z], F))
        yy = yl - 0.3 * dp; zb = z - R - 0.012                                 # yoke plane through the housing's widest part
        plate = rbox((x, yF + 0.002, zb), (0.07, 0.012, 0.05), 0.004, 3)    # bolted to the bumper face
        stub = tube([(x, yF + 0.004, zb), (x, yy, zb)], 0.012, 8)
        yoke = [LK.box((x, yy, zb), (2 * R + 0.044, 0.022, 0.012))]                       # U-bracket under the lamp
        for sx in (-1, 1):
            yoke.append(LK.box((x + sx * (R + 0.016), yy, (zb + z) / 2), (0.010, 0.022, z - zb + 0.012)))
            yoke.append(tube([(x + sx * (R + 0.024), yy, z), (x + sx * (R - 0.006), yy, z)], 0.008, 8))   # pivot bolt into the housing
        out.setdefault('lamp_drive_housing', []).extend([plate, stub] + yoke)
    return out


# ------------------------------------------------------------------ pickup bed (its own part, 4 cm behind the cab)
def build_bed():
    y0, y1 = S['bed']; zb, zt, zf, t = S['bed_bot'], S['bed_top'], S['bed_floor'], S['bed_wall']; hw = 0.88
    n = max(4, int(6 * Q))
    outer = bed_outer(y0, y1, zb, zt, hw)
    inner = rbox((0, (y0 + y1) / 2, (zf + zt + 0.3) / 2), (2 * (hw - t), y0 - y1 - 2 * t, zt + 0.3 - zf), 0.02, 4)
    return outer, inner


def bed_outer(y0, y1, zb, zt, hw, rc=0.02, re=0.02):
    """bed box lofted along y: square section with tight corners (rc), the cab's body crease on both sides, ends turned
    over on radius re, flat end plates"""
    nk = 6; zr, cw = S['crease_z'], S['crease_w']
    zs = np.r_[np.linspace(zb + rc, zr - 0.30, 3), zr - np.array([0.20, 0.13, 0.08, 0.045, 0.02, 0.0]), zr + cw / 2, zr + cw,
               np.linspace(zr + cw + 0.04, zt - rc, 3)]
    def sec(inset):
        w = hw - inset; b, t = zb + inset, zt - inset; pts = []
        side = [(w + float(crease(z)) * (1 - inset / re), z) for z in np.clip(zs, b + rc, t - rc)]; pts += side      # right side, up
        for a in np.linspace(0, math.pi / 2, nk)[1:-1]: pts.append((w - rc + rc * math.cos(a), t - rc + rc * math.sin(a)))
        pts += [(x, t) for x in np.linspace(w - rc, -(w - rc), 9)]
        for a in np.linspace(math.pi / 2, math.pi, nk)[1:-1]: pts.append((-w + rc + rc * math.cos(a), t - rc + rc * math.sin(a)))
        pts += [(-x, z) for x, z in reversed(side)]
        for a in np.linspace(math.pi, 1.5 * math.pi, nk)[1:-1]: pts.append((-w + rc + rc * math.cos(a), b + rc + rc * math.sin(a)))
        pts += [(x, b) for x in np.linspace(-(w - rc), w - rc, 9)]
        for a in np.linspace(1.5 * math.pi, 2 * math.pi, nk)[1:-1]: pts.append((w - rc + rc * math.cos(a), b + rc + rc * math.sin(a)))
        return np.array(pts)
    ring0 = sec(0.0)
    def at(y, inset):
        r = sec(inset) if inset > 0 else ring0
        return np.c_[r[:, 0], np.full(len(r), y), r[:, 1]]
    def plate(r):              # v7: flat end plate as shrinking rings, not one fan (the fan shaded as an X across the tailgate)
        c = r.mean(0); return [c + (r - c) * kk for kk in ((0.93, 0.84, 0.72, 0.58, 0.44, 0.30, 0.16, 0.05) if Q >= 0.8 else (0.90, 0.72, 0.50, 0.28, 0.07))]
    rings = []
    for k in range(1, 6)[::-1]:                                  # rear end turned over
        th = math.pi / 2 * k / 5; rings.append(at(y1 + re * (1 - math.sin(th)), re * (1 - math.cos(th))))
    rings = plate(rings[0])[::-1] + rings
    for y in np.linspace(y1 + re, y0 - re, 14): rings.append(at(y, 0.0))
    for k in range(1, 6):
        th = math.pi / 2 * k / 5; rings.append(at(y0 - re * (1 - math.sin(th)), re * (1 - math.cos(th))))
    rings += plate(rings[-1])
    return loft(rings, cap0=True, cap1=True)


def build_tubs():
    """wheel tubs inside the bed over the rear wheels: an arched shell 3 cm thick from the bed floor up, inner side wall to
    the bed side, so the arch cut in the bed floor is closed (no hole into the wheel well)"""
    x, y, z = S['wheel_rear']; R = AR(y); t = 0.03; out = []
    zf = S['bed_floor'] - 0.01
    P, NR = arch_profile(y, z, R, int(60 * Q) + 20)        # same squared opening the arch cut uses
    keep = P[:, 1] >= zf
    i0, i1 = np.argmax(keep), len(keep) - np.argmax(keep[::-1])
    P, NR = P[i0 - 1:i1 + 1].copy(), NR[i0 - 1:i1 + 1]
    for k in (0, -1):                                       # end rows meet the floor exactly
        j = 1 if k == 0 else -2; d = P[k] - P[j]; P[k] = P[j] + d * (zf - P[j][1]) / (d[1] if abs(d[1]) > 1e-9 else 1e-9)
    for s in (1, -1):
        xa, xb = s * 0.58, s * (0.88 - S['bed_wall'] + 0.008)
        rings = []
        for (py, pz), (ny, nz) in zip(P, NR):
            ri = np.array([py, pz]) - np.array([ny, nz]) * 0.002; ro = np.array([py, pz]) + np.array([ny, nz]) * t
            rings.append([(xa, ri[0], ri[1]), (xa, ro[0], ro[1]), (xb, ro[0], ro[1]), (xb, ri[0], ri[1])])
        V, F = loft(rings, cap0=True, cap1=True)
        if s < 0: F = [tuple(reversed(f)) for f in F]
        out.append((V, F))
    return merge(*out)


def kit_on_rear(P, x, z, out, sink=0.0):
    """put a lampkit-style part set on the bed's rear face at (x, z): local y along the face normal (backwards)"""
    q, n = hit((x, -4.0, z), (0, 1, 0)); n = np.array([0.0, -1.0, 0.0]) if n is None else n
    for k, vfs in P.items():
        for vf in vfs: out.setdefault(k, []).append(LK.place(vf, q - n * sink, n))


def build_bed_parts():
    """v7 rear (Edgar 2026-11-26: "do the rear end and the tailgate the same way" as the v6 front, lifted 90s Ford references):
    tall tail lamps (red over a clear reverse lamp) in deep chrome housings on the bed corners, lenses 3 cm proud; the tailgate's
    stamped field as a raised, chamfered paint frame, a top rail, and the handle in a black pocket with a chrome pull"""
    out = {}
    for s in (1, -1):
        kit_on_rear(LK.tail_lamp(0.15, 0.40, 0.018, cells=2, rev_h=0.08, stand=0.030, q=Q), s * 0.775, 1.665, out, sink=0.004)
        kit_on_rear({'lamp_tail_bezel': [LK.frame_ring(0.15 + 0.026, 0.40 + 0.026, 0.028, [(0.010, -0.004), (0.010, 0.038), (0.005, 0.043),
                                                                                         (0.0, 0.040), (0.0, 0.030)], 4)]}, s * 0.775, 1.665, out, sink=0.004)
    # tailgate: stamped field (raised frame 7 mm, chamfered both sides), handle pocket and pull. v8: no top rail (Edgar: the line across the top doesn't belong)
    kit_on_rear({'tailgate_panel': [LK.frame_ring(1.08, 0.34, 0.03, [(0.034, -0.003), (0.034, 0.002), (0.028, 0.007), (0.006, 0.007),
                                                                     (0.0, 0.002), (0.0, -0.003)], 5)]}, 0.0, 1.565, out)
    kit_on_rear({'tailgate_pocket': [LK.frame_ring(0.20, 0.06, 0.018, [(0.014, -0.003), (0.014, 0.004), (0.010, 0.007), (0.002, 0.006),
                                                                      (0.0, 0.002)], 4), LK.lens_grid(0.202, 0.062, 0.018, 0.0015, 4, 2, dome=0)]}, 0.0, 1.815, out)
    pull = rbox((0, 0.013, 0.012), (0.15, 0.012, 0.022), 0.006, 4)
    posts = [rbox((sx * 0.07, 0.007, 0.012), (0.012, 0.014, 0.018), 0.003, 3) for sx in (-1, 1)]
    kit_on_rear({'tailgate_handle': [merge(pull, *posts)]}, 0.0, 1.815, out)
    return out


def build_tailgate_line():
    """tailgate shut gaps. v8 (Edgar 2026-11-26 on the tailgate: "The line across the top of the tailgate doesn't belong there.
    Looks like the tailgate is opening from a frame and that's not how a tailgate works"): a drop-down tailgate's top edge IS
    the top of the bed's back, so there is no gap line across its face. The two side gaps run from the bottom gap straight up
    beside the tail lamp housings, over the top edge and across the tailgate's top to the bed, and the bottom gap runs across
    over the hinges."""
    r, off = 0.0028, 0.0012; zt = S['bed_top']; xg = 0.672; yR = S['bed'][1]; zb = 1.30
    out = [surf_line([(x, -4.0, zb) for x in np.linspace(-xg, xg, 60)], (0, 1, 0), off, r, every=2 if Q >= 0.8 else 4)]
    yE, zE, R_ = yR + 0.04, zt - 0.04, 1.0                      # centre of the swing round the top back edge
    for sd in (1, -1):
        pts, dirs = [], []
        for z in np.linspace(zb, zE, 40 if Q >= 0.8 else 20): pts.append((sd * xg, -4.0, z)); dirs.append((0, 1, 0))
        for ph in np.radians(np.linspace(5, 85, 12 if Q >= 0.8 else 8)):
            u = np.array([0, -math.cos(ph), math.sin(ph)]); pts.append(tuple(np.array([sd * xg, yE, zE]) + u * R_)); dirs.append(tuple(-u))
        for y in np.linspace(yE, yR + S['bed_wall'] - 0.004, 4): pts.append((sd * xg, y, 3.0)); dirs.append((0, 0, -1))
        path = []
        for p_, d_ in zip(pts, dirs):
            q, n = hit(p_, d_)
            if q is not None and (not path or np.linalg.norm(q - path[-1][0]) > 1e-4): path.append((q, n))
        out.append(tube(np.array([q + n * off for q, n in path]), r, 4, cap=False))
    return merge(*out)


def build_tailgate_hinges():
    """v8: the tailgate's hinge pivots at its bottom corners on the bed side posts (black hardware), so it reads as a drop-down
    gate hung between the bed sides"""
    out = []; xg = 0.672; yR = S['bed'][1]
    for sd in (1, -1):
        q, n = hit((sd * (xg + 0.012), -4.0, 1.30), (0, 1, 0))
        V, F = lathe([(0.0, 0.0), (0.016, 0.0), (0.016, 0.008), (0.012, 0.012), (0.0, 0.013)], max(8, int(14 * Q)), axis='y')
        out.append((np.asarray(V) * [1, -1, 1] + q + n * -0.002, F))
    return merge(*out)


def build_rear_bumper():
    """v7: pressed chrome step bumper like the front (C-channel, swage lines, short wraps), black step pads on its top, the number
    plate in a black pocket in the middle, and a square hitch receiver with its pin on a crossmember between the frame brackets"""
    yf = S['bed'][1] - 0.077; zc = 1.155                   # bumper face y (back lip 3 mm clear of the bed end), centre z (top lip under the bed)
    V, F = LK.channel_bumper(0.81, 0.16, wrap=0.06, wrap_r=0.06, depth=0.08, q=Q)['bumper_front'][0]
    V = np.asarray(V) * [-1, -1, 1] + [0, yf, zc]; F = [tuple(reversed(f)) for f in F]   # turned to face backwards
    pads = merge(*[rbox((sx * 0.46, yf + 0.028, zc + 0.086 + 0.006), (0.40, 0.05, 0.010), 0.003, 3) for sx in (-1, 1)])
    pocket = LK.place(LK.frame_ring(0.31, 0.135, 0.012, [(0.010, -0.004), (0.010, 0.010), (0.006, 0.013), (0.0, 0.011), (0.0, 0.002)], 4),
                      np.array([0.0, yf + 0.004, zc]), np.array([0.0, -1.0, 0.0]))
    plate = rbox((0, yf - 0.006, zc), (0.30, 0.006, 0.13), 0.006, 3)   # 9 mm proud of the bumper face (VG01 length still under 2%)
    zh = 1.04; hitch = [rbox((0, -2.43, zh), (0.99, 0.05, 0.05), 0.006, 3),                         # crossmember under the bracket ends
                        rbox((0, (-2.43 + yf) / 2 + 0.012, zh), (0.06, -2.43 - yf, 0.06), 0.005, 3)]   # 2 in receiver, mouth 1 cm inside the bumper face
    pin = tube([(-0.045, yf + 0.03, zh), (0.045, yf + 0.03, zh)], 0.007, 8)
    return (V, F), pads, merge(pocket), plate, merge(*hitch, pin)


# ------------------------------------------------------------------ squared wheel arches (square-body / OBS truck style)
def arch_profile(y, z, R, n=None):
    """the arch opening in the side view: straight sides that lean in, a flat top, 9 cm corner radii (S['arch_sq']).
    Returns points from the front foot over the top to the rear foot and the unit direction pointing away from the wheel."""
    n = n or int(90 * max(Q, 0.6))
    top = z + R * S['arch_sq'][0]; hw = R * S['arch_sq'][1]; bw = R * S['arch_sq'][2]; zb = z - 0.05
    pts = [(y + bw, zb - 0.70), (y + bw, zb), (y + hw, top), (y - hw, top), (y - bw, zb), (y - bw, zb - 0.70)]
    out = rounded_polyline(pts, 0.09, 10)
    P = resample(np.array(out), n)
    d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nrm = np.c_[d[:, 1], -d[:, 0]]                    # path runs front -> rear over the top: the right-hand normal points out
    c = np.array([y, z]); flip = np.sum((P - c) * nrm, axis=1) < 0; nrm[flip] *= -1
    return P, nrm


def rounded_polyline(pts, r, k):
    """open polyline with every inner corner rounded on an arc of radius r (k points per arc)"""
    P = [np.array(p, float) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u = (a - b) / np.linalg.norm(a - b); v = (c - b) / np.linalg.norm(c - b)
        th = math.acos(np.clip(np.dot(u, v), -1, 1)); t = r / math.tan(th / 2)
        p0, p1 = b + u * t, b + v * t; bis = (u + v) / np.linalg.norm(u + v); cc = b + bis * (r / math.sin(th / 2))
        a0 = math.atan2(*(p0 - cc)[::-1]); a1 = math.atan2(*(p1 - cc)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [cc + r * np.array([math.cos(a0 + da * j / k), math.sin(a0 + da * j / k)]) for j in range(k + 1)]
    out.append(P[-1]); return out


# ------------------------------------------------------------------ fender flares: black flares round every arch, on the body and bed
def build_flares():
    out = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        R = AR(y)
        for s in (1, -1):
            P, NR = arch_profile(y, z, R)
            pts = []
            for (py, pz), (ny, nz) in zip(P, NR):
                if pz < 1.26: continue
                if py > S['nose'] - 0.02 or py < S['bed'][1] + 0.02: continue
                pts.append((py, pz, math.atan2(nz, ny)))
            # flare cross-section: a band 9 cm wide around the arch edge, standing 3.5 cm out from the skin, sunk 5 mm into it
            rows = []
            for py, pz, a in pts:
                q, nn = hit((3.0 * s, py + 0.0, pz + 0.045 * math.sin(a)), (-s, 0, 0))
                xs_ = abs(q[0]) if q is not None else 0.88
                rad = np.array([0, math.cos(a), math.sin(a)])
                inn = np.array([s * (xs_ - 0.005), py, pz]) - rad * 0.0
                ring = [inn + rad * 0.09, inn + rad * 0.09 + [s * 0.02, 0, 0], inn + rad * 0.03 + [s * 0.035, 0, 0],
                        inn + rad * -0.01 + [s * 0.035, 0, 0], inn + rad * -0.01 + [s * 0.0, 0, 0]]
                rows.append(ring)
            if len(rows) < 3: continue
            V, F = loft(rows, cap0=True, cap1=True)
            if s < 0: F = [tuple(reversed(f)) for f in F]
            out.append((V, F))
    return merge(*out)


# ------------------------------------------------------------------ side stripe (vector livery): black sweep along the belt
def build_stripe():
    out = []
    for s in (1, -1):
        ys = np.linspace(2.20, S['tail'] + 0.02, int(70 * Q) + 10)
        Gr = np.zeros((len(ys), 5, 3))
        for i, y in enumerate(ys):
            zt = min(zbelt(y), float(ZT(y))) - 0.07
            for j, z in enumerate(np.linspace(zt - 0.075, zt, 5)):
                p, n = hit((3.0 * s, y, z), (-s, 0, 0))
                Gr[i, j] = p + n * 0.002
        V, F = patch(Gr)
        if s > 0: F = [tuple(reversed(f)) for f in F]
        out.append((V, F))
        ys = np.linspace(S['bed'][0] - 0.03, S['bed'][1] + 0.05, int(50 * Q) + 8)
        Gr = np.zeros((len(ys), 5, 3))
        for i, y in enumerate(ys):
            for j, z in enumerate(np.linspace(S['bed_top'] - 0.145, S['bed_top'] - 0.07, 5)):
                p, n = hit((3.0 * s, y, z), (-s, 0, 0))
                Gr[i, j] = p + n * 0.002
        V, F = patch(Gr)
        if s > 0: F = [tuple(reversed(f)) for f in F]
        out.append((V, F))
    return merge(*out)


# ------------------------------------------------------------------ chassis: frame, suspension, axles, drivetrain, roll cage
def build_chassis():
    fr, mech, shocks, springs, chrome_ = [], [], [], [], []
    nb = 3 if Q >= 0.8 else 2                                    # chassis box corners: one step fewer in the game files
    hb = (lambda c, sz, r: rbox(c, sz, r, nb)) if Q >= 0.8 else (lambda c, sz, r: box(c, sz))   # mounts hidden under the body: plain boxes in the game files
    wf, wr = S['wheel_front'], S['wheel_rear']
    zfr = 1.18
    for x in (-0.48, 0.48):                                      # frame rails (box tube)
        fr.append(rbox((x, 0.0, zfr), (0.10, 4.66, 0.10), 0.015, 4))
    for y in (2.15, 1.20, 0.25, -0.85, -1.70, -2.25):            # crossmembers
        fr.append(rbox((0, y, zfr), (0.90, 0.09, 0.10), 0.012, nb))
    for x in (-0.48, 0.48):                                      # body and bed mounts, frame top to the body floor
        for y in (1.95, 0.75, -0.40, -1.00, -2.05):
            fr.append(hb((x, y, (zfr + 0.04 + 1.255) / 2), (0.07, 0.07, 1.255 - zfr - 0.04 + 0.02), 0.01))
    for (x, y, z) in (wf, wr):
        mech.append(tube([(-x + 0.08, y, z), (x - 0.08, y, z)], 0.085, 14))            # axle tube into the hubs
        V, F = lathe([(0.0, -0.17), (0.11, -0.16), (0.17, -0.09), (0.19, 0.0), (0.17, 0.09), (0.11, 0.15), (0.0, 0.16)], 18, 'y')
        mech.append((xf(V, None, (0.12, y, z)), F))                                     # differential
        for s in (1, -1):
            mech.append(lathe([(0.0, x - 0.30), (0.11, x - 0.30), (0.11, x - 0.22), (0.0, x - 0.22)], 16, 'x'))   # hub carrier
            mech[-1] = (mech[-1][0] * [s, 1, 1] + [0, y, z], mech[-1][1] if s > 0 else [tuple(reversed(f)) for f in mech[-1][1]])
            sgn = 1 if y > 0 else -1
            for dz in (-0.10, 0.12):                                                     # four-link bars, axle to frame
                fr.append(tube([(s * 0.62, y, z + dz), (s * 0.50, y - sgn * 0.95, zfr - 0.02 + dz * 0.3)], 0.032, 10))
            for dy in (-0.17, 0.17):                                                     # two coil-over shocks per wheel
                b = np.array([s * 0.71, y + dy, z + 0.08]); t = np.array([s * 0.62, y + dy * 1.2, 1.215])
                d = (t - b) / np.linalg.norm(t - b); L = np.linalg.norm(t - b)
                shocks.append(tube([b, b + d * 0.55 * L], 0.042, 12))
                chrome_.append(tube([b + d * 0.5 * L, t], 0.018, 8))
                ax = d; perp = np.cross(ax, [1, 0, 0]); perp /= np.linalg.norm(perp); bi = np.cross(ax, perp)
                nh = int(80 * Q) + 20 if Q >= 0.8 else int(60 * Q) + 16
                hel = [b + d * (0.18 + 0.68 * k / nh) * L + 0.056 * (math.cos(k * 0.42 * 120 / nh) * perp + math.sin(k * 0.42 * 120 / nh) * bi) for k in range(nh + 1)]
                springs.append(tube(hel, 0.011, 4, cap=True))
                fr.append(hb(t + [0, 0, 0.015], (0.10, 0.10, 0.05), 0.01))                 # upper mount under the body floor
    # chassis side plates (boxed belly sides): from the frame rails down into a shallow belly between the axles, filling the
    # side the way the game truck's lower chassis does
    plates = [[(1.30, 1.235), (1.30, 1.00), (1.12, 0.74), (0.85, 0.70), (-0.85, 0.70), (-1.12, 0.74), (-1.30, 1.00), (-1.30, 1.235)]]
    for s in (1, -1):
        for prof in plates:
            xi, xo = s * 0.525, s * 0.541
            V = [(xi, y, z) for y, z in prof] + [(xo, y, z) for y, z in prof]; n = len(prof)
            F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            area = sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n))
            if (s > 0) == (area > 0): F = [tuple(reversed(f)) for f in F]
            fr.append((np.array(V, float), F))
    fr.append(rbox((0, 2.097, 1.115), (0.92, 0.016, 0.17), 0.006, nb))                     # front skid plate behind the bumper
    for y_ in (0.78, -0.76):                                                                  # four-link mount crossmembers
        fr.append(rbox((0, y_, 0.85), (1.00, 0.08, 0.08), 0.01, nb))
        for s in (1, -1): fr.append(hb((s * 0.44, y_, 0.995), (0.06, 0.08, 0.27), 0.008))
    for (x, y, z) in (wf, wr):                                                                # axle truss under each axle tube
        mech.append(tube([(-x + 0.40, y, z - 0.10), (x - 0.40, y, z - 0.10)], 0.035, 10))
    mech.append(rbox((0, 0.35, 1.02), (0.36, 0.60, 0.26), 0.05, 4))                         # transmission and transfer case
    mech.append(tube([(0.12, 0.10, 1.00), (0.12, wf[1] - 0.17, wf[2] + 0.02)], 0.04, 10))  # driveshafts
    mech.append(tube([(0.12, 0.05, 1.00), (0.12, wr[1] + 0.17, wr[2] + 0.02)], 0.045, 10))
    mech.append(tube([(-0.95, wf[1] + 0.22, wf[2] + 0.05), (0.95, wf[1] + 0.22, wf[2] + 0.05)], 0.022, 10))   # tie rod
    return merge(*fr), merge(*mech), merge(*shocks), merge(*springs), merge(*chrome_)


def build_cage():
    """roll cage: main hoop behind the cab standing on the bed floor, X brace in it, two bars back to the tailgate corners
    (stays under the roof line, so the roof keeps the highest crown for roof gear)"""
    yH = S['bed'][0] - 0.09; zf = S['bed_floor']; ztop = float(ZT(S['tail'])) + S['roof_full'] - 0.06; xL = 0.70; r = 0.038
    def bend(a, b, c, n=8):
        out = []
        for t in np.linspace(0, 1, n): out.append((1 - t) ** 2 * np.array(a) + 2 * (1 - t) * t * np.array(b) + t ** 2 * np.array(c))
        return out
    xT, zK = 0.56, 1.95                   # legs stand straight inside the bed walls, then lean in with the cab's greenhouse
    hoop = [np.array((-xL, yH, zf - 0.01)), np.array((-xL, yH, zK))] + bend((-xT - 0.03, yH, ztop - 0.14), (-xT, yH, ztop), (-xT + 0.14, yH, ztop)) + \
        bend((xT - 0.14, yH, ztop), (xT, yH, ztop), (xT + 0.03, yH, ztop - 0.14)) + [np.array((xL, yH, zK)), np.array((xL, yH, zf - 0.01))]
    bars = [tube(hoop, r, 12)]
    bars.append(tube([(-xL + 0.03, yH, zf + 0.25), (xT - 0.02, yH, ztop - 0.08)], r * 0.85, 10))
    bars.append(tube([(xL - 0.03, yH, zf + 0.25), (-xT + 0.02, yH, ztop - 0.08)], r * 0.85, 10))
    yT = -1.50
    for s in (1, -1):
        bars.append(tube([(s * (xT + 0.01), yH - 0.02, ztop - 0.06), (s * 0.80, yT, S['bed_top'] - 0.005)], r, 12))
        bars.append(tube([(s * (xL - 0.03), yH - 0.02, 2.06), (s * 0.80, -1.10, S['bed_top'] - 0.005)], r * 0.85, 10))   # lower back brace
    plates = [rbox((s * xL, yH, zf + 0.004), (0.12, 0.12, 0.012), 0.004, 3) for s in (1, -1)]
    plates += [rbox((s * 0.80, yy, S['bed_top'] + 0.004), (0.08, 0.12, 0.012), 0.004, 3) for s in (1, -1) for yy in (yT, -1.10)]
    return merge(*bars), merge(*plates)


def box(c, size):
    """plain box (12 triangles): small dark pockets that need no rounding"""
    h = np.asarray(size, float) / 2
    V = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * h + np.asarray(c)
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return V, F


# ------------------------------------------------------------------ wheels: lugged tyre on a polished deep-dish beadlock wheel
def wheel(side):
    R, W, rr = S['tyre_r'], S['tyre_w'], S['rim_r']
    lug = 0.05; Rc = R - lug; seg = int(56 * Q) // 2 * 2
    prof = []
    for t in np.linspace(0, 1, 8):     # inner sidewall (bulging), crown, outer sidewall
        prof.append((rr + 0.02 + (Rc - 0.05 - rr - 0.02) * t, -W / 2 * (0.86 + 0.13 * math.sin(t * math.pi * 0.9))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((Rc - 0.05 + 0.05 * math.sin(a), -(W / 2 - 0.05) - 0.05 * math.cos(a)))
    for x in np.linspace(-(W / 2 - 0.05), W / 2 - 0.05, 6): prof.append((Rc, x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((Rc - 0.05 + 0.05 * math.cos(a), (W / 2 - 0.05) + 0.05 * math.sin(a)))
    for t in np.linspace(0, 1, 8)[1:]:
        prof.append((Rc - 0.05 - (Rc - 0.05 - rr - 0.02) * t, W / 2 * (0.86 + 0.13 * math.sin((1 - t) * math.pi * 0.9))))
    tyre = lathe(prof, seg, 'x')
    # chevron lugs: two staggered rows, each lug runs from near the centre line over the shoulder onto the sidewall
    lugs = []; NL = 18
    for k in range(NL):
        for row in (1, -1):
            a0 = 2 * math.pi * (k + (0.5 if row < 0 else 0)) / NL
            xs = [row * 0.03, row * 0.18, row * 0.33, row * (W / 2 + 0.005)]
            rads = [R, R, R - 0.01, R - 0.09]
            base = [Rc - 0.01, Rc - 0.01, Rc - 0.02, Rc - 0.11]
            sw = [0.0, 0.10, 0.20, 0.26]      # chevron sweep: angle offset grows away from the centre line
            hw = 0.045
            V = []
            for xx, ro, ri, ds in zip(xs, rads, base, sw):
                a = a0 + ds * 0.8 / R
                for (rad_, da) in ((ro, -hw), (ro, hw), (ri, hw), (ri, -hw)):
                    aa = a + da / R
                    V.append((xx, rad_ * math.cos(aa), rad_ * math.sin(aa)))
            F = []
            for i in range(3):
                o, p = 4 * i, 4 * (i + 1)
                for j in range(4):
                    j1 = (j + 1) % 4
                    F.append((o + j, o + j1, p + j1, p + j) if row > 0 else (o + j, p + j, p + j1, o + j1))
            F.append((0, 3, 2, 1) if row > 0 else (0, 1, 2, 3)); F.append((12, 13, 14, 15) if row > 0 else (12, 15, 14, 13))
            lugs.append((np.array(V), F))
    f = W / 2 * 0.35
    rim = lathe([(rr - 0.03, -W / 2 * 0.86), (rr + 0.01, -W / 2 * 0.84), (rr + 0.012, -W / 2 * 0.74), (rr - 0.01, -W / 2 * 0.70),
                 (rr - 0.01, W / 2 * 0.70), (rr + 0.03, W / 2 * 0.76), (rr + 0.035, W / 2 * 0.86), (rr + 0.01, W / 2 * 0.88),
                 (rr - 0.02, W / 2 * 0.84), (rr - 0.04, f + 0.02), (rr * 0.66, f), (rr * 0.50, f + 0.012), (0.0, f + 0.012)], seg, 'x')
    pockets = []
    for k in range(8):
        a = (k + 0.5) * 2 * math.pi / 8
        V, F = box((0, 0, 0), (0.012, 0.075, 0.10))
        pockets.append((xf(V, rotm('X', a + math.pi / 2), (f + 0.006, rr * 0.58 * math.cos(a), rr * 0.58 * math.sin(a))), F))
    cap = lathe([(0.0, f + 0.09), (0.05, f + 0.085), (0.085, f + 0.06), (0.095, f + 0.015), (0.0, f + 0.015)], 24, 'x')
    nuts, bolts = [], []
    for k in range(8):
        a = k * 2 * math.pi / 8
        V, F = lathe([(0.0, 0), (0.016, 0), (0.016, 0.028), (0.0, 0.032)], 8, 'x')
        nuts.append((xf(V, None, (f + 0.012, 0.15 * math.cos(a), 0.15 * math.sin(a))), F))
    ring = lathe([(rr - 0.005, W / 2 * 0.86), (rr + 0.055, W / 2 * 0.86), (rr + 0.055, W / 2 * 0.90), (rr - 0.005, W / 2 * 0.90)], seg, 'x')
    for k in range(int(16 * min(1, Q + 0.2))):                                           # beadlock ring bolts
        a = k * 2 * math.pi / int(16 * min(1, Q + 0.2))
        V, F = lathe([(0.0, 0), (0.009, 0), (0.009, 0.012), (0.0, 0.014)], 6, 'x')
        bolts.append((xf(V, None, (W / 2 * 0.90, (rr + 0.025) * math.cos(a), (rr + 0.025) * math.sin(a))), F))
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x')
    parts = [tyre, merge(*lugs), rim, merge(*pockets), merge(cap, *nuts), merge(ring, *bolts), back]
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


def arch_cut(o, wheels):
    for (x, y, z) in wheels:
        for s_ in (-1, 1):
            P, _ = arch_profile(y, z, AR(y), int(120 * max(Q, 0.6)))
            x0, x1 = s_ * 0.95 - 0.35, s_ * 0.95 + 0.35; n_ = len(P)
            Vc = [(x0, py, pz) for py, pz in P] + [(x1, py, pz) for py, pz in P]
            Fc = [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]
            c = obj('arch_cutter', Vc, Fc, ['wheel_well_satin'], smooth=False)
            import bmesh as _b; _m = _b.new(); _m.from_mesh(c.data); _b.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
            boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('arch_cutter', None)
    import bmesh as _b; _m = _b.new(); _m.from_mesh(o.data)          # the flat arch top leaves zero-area slivers along the cut
    _b.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    for _ in range(3): _b.ops.dissolve_degenerate(_m, dist=1e-4, edges=[e for e in _m.edges if min(v.co.z for v in e.verts) < 1.75])   # arch region only
    _b.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    _m.to_mesh(o.data); _m.free(); o.data.update()
    G.drop_loose(o)                                                    # and any zero-area sliver dissolving could not collapse
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))


root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

V, F = build_body()
shell = obj('body_shell', V, F, ['paint_body'], parent=body)
import bmesh
_bm = bmesh.new(); _bm.from_mesh(shell.data)
bmesh.ops.triangulate(_bm, faces=_bm.faces[:], quad_method='BEAUTY')   # split each quad along the flatter diagonal
_bm.to_mesh(shell.data); _bm.free(); shell.data.update()
arch_cut(shell, [S['wheel_front']])

ob, ib = build_bed()
bed = add('bed', ob, 'paint_body', body)
_bm = bmesh.new(); _bm.from_mesh(bed.data); bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces[:]); _bm.to_mesh(bed.data); _bm.free()
inner = obj('bed_inner', ib[0], ib[1], ['mech_bed_liner_satin'], smooth=False)
boolean(bed, inner); bpy.data.objects.remove(inner); G.TRIS.pop('bed_inner', None)
arch_cut(bed, [S['wheel_rear']])
G.drop_loose(bed)
G.TRIS['bed'] = len(bed.data.polygons)


def bvh_of(objs):
    VV, FF, o_ = [], [], 0
    for ob_ in objs:
        me = ob_.data; me.calc_loop_triangles()
        VV.append(np.array([v.co[:] for v in me.vertices])); FF += [tuple(i + o_ for i in t.vertices) for t in me.loop_triangles]; o_ += len(me.vertices)
    VV = np.vstack(VV)
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in VV], FF)


BVH = bvh_of([shell])
LK.materials(master=False)   # see-through by blended alpha only: tools/models_check.py blocks KHR_materials_transmission (the game does not load it)
trim, glass, bright = build_glass()
add('window_trim', trim, 'trim_surround_black', body, sharp=60); add('glass', glass, 'glass', body)
add('window_reveal', bright, 'chrome_bright', body); add('drip_rails', build_drip_rails(), 'chrome_bright', body)
add('front_black_cowl', build_cowl(), 'satin_black', body, sharp=60)
add('shut_lines', build_shut_lines(), 'satin_black', body)
add('door_handles', build_handles(), 'satin_black', body)
for s, mparts, mg in build_mirrors():
    nm = 'mirror_r' if s > 0 else 'mirror_l'
    add(nm, merge(*mparts), 'mech_mirror_satin', body)      # foot, arms and housing as one part (they overlap where they join)
    add(nm + '_glass', mg, 'mirror_glass', body)
mat('bumper_chrome', (228, 231, 236), 1.0, 0.26)   # satin-bright chrome, no AO: a mirror bumper under the nose read black on the Models page
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright',
           'lamp_turn_reflector': 'lamp_reflector', 'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber',
           'lamp_drive_housing': 'lamp_pod_housing', 'lamp_drive_rim': 'chrome_bright', 'lamp_drive_reflector': 'lamp_reflector',
           'lamp_drive_bulb': 'lamp_bulb', 'lamp_drive': 'lamp_head_lens', 'grille_surround': 'chrome_bright',
           'grille': 'mech_grille_back', 'grille_bars': 'mech_grille_argent', 'grille_centre_bar': 'chrome_bright'}
for k, vfs in list(build_front().items()) + list(build_pods().items()):
    add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille_') else None)
fb, brk = build_bumpers()
rb, rpads, rpocket, plt, hitch = build_rear_bumper()
add('bumper_front', fb, 'bumper_chrome', body, sharp=35); add('bumper_rear', rb, 'bumper_chrome', body, sharp=35)
add('bumper_brackets', merge(brk, hitch), 'chassis_mech', body); add('bumper_step', rpads, 'mech_step_black', body)
add('bumper_plate_pocket', rpocket, 'mech_step_black', body)

BVH = bvh_of([shell, bed])
tparts = build_bed_parts()
TAIL_MAT = {'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector', 'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail',
            'lamp_reverse_reflector': 'lamp_reflector', 'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse',
            'tailgate_panel': 'paint_body', 'tailgate_pocket': 'mech_step_black', 'tailgate_handle': 'chrome_bright'}
for k, vfs in tparts.items(): add(k, merge(*vfs), TAIL_MAT[k], body, sharp=40 if k == 'tailgate_panel' else None)
add('plate', plt, 'plate_number', body)
add('tailgate_lines', build_tailgate_line(), 'satin_black', body); add('tailgate_hinges', build_tailgate_hinges(), 'chassis_mech', body)
add('fender_flares', build_flares(), 'mech_flare_satin', body, sharp=50)
add('livery_stripe', build_stripe(), 'paint_livery_black', body)
add('bed_arch_tubs', build_tubs(), 'mech_bed_liner_satin', body)   # not 'wheel' in the name: car-game's loader spins every node whose name contains 'wheel' (Edgar's import showed 5 wheels)

ch = bpy.data.objects.new('chassis', None); G.COLL.objects.link(ch); ch.parent = root
fr, mech, shk, spr, chr_ = build_chassis()
add('frame', fr, 'chassis_mech', ch); add('axles_drivetrain', mech, 'mech_gunmetal', ch)
add('shocks', shk, 'chassis_mech', ch); add('shock_springs', spr, 'mech_spring_red', ch); add('shock_shafts', chr_, 'chrome', ch)
cg, cpl = build_cage(); add('roll_cage', cg, 'mech_cage_satin', ch); add('roll_cage_plates', cpl, 'mech_cage_satin', ch)

for nm, (x, y, z), side in (('wheel_front_l', S['wheel_front'], -1), ('wheel_front_r', S['wheel_front'], 1),
                             ('wheel_rear_l', S['wheel_rear'], -1), ('wheel_rear_r', S['wheel_rear'], 1)):
    V, F, mi = wheel(side)
    w = obj(nm, V, F, ['rubber_tyre', 'rubber_tyre', 'polished_alu', 'wheel_well_satin', 'chrome', 'polished_alu', 'wheel_well_satin'], mi=mi, parent=root)
    w.location = (side * x, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
for o in [o for o in SC.objects if o.type == 'MESH' and o.name in ('mirror_l', 'mirror_r', 'bed')]: G.drop_loose(o)

if AO:
    G.bake_ao(fixed={'bumper_': 0.95, 'glass': 0.98, 'window_trim': 0.9, 'mirror_r_glass': 1.0, 'mirror_l_glass': 1.0, 'lamp_': 1.0,
                     'grille': 0.85, 'plate': 1.0, 'shut_lines': 0.8, 'tailgate_': 0.85, 'livery_stripe': 0.95}, samples=48)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'monster_g1', 'base': 'pickup',
                          'method': 'analytic one-skin cab and front + separate bed and parts + baked AO; no textures'})
print('REPORT', json.dumps({'tris_total': int(sum(G.TRIS.values())), 'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
feature_lines()
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (monster_g1.py feature_lines); recon/sedan/gates.py MF_FEATURES',
               tol=0.03, max_deg=40.0, lines=[np.round(np.asarray(l), 4).tolist() for l in FEATURES]),
          open(OUT.replace('.glb', '.features.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
