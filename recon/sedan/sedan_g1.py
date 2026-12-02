# Reusable four-door sedan base + Police Interceptor kit, built the hot rod / GT40 way:
# clean analytic surfaces sampled densely (no scan noise), one continuous body skin with the greenhouse rising out of the
# shoulder (no cab set on top), real separate parts (glass, window trim, lamps, grille, mirrors on mounts, handles, wheels),
# kit parts (light bar, push bar, spotlight, antennas) as their own nodes so they can be swapped or left off,
# ambient occlusion baked to vertex colour, no textures and no photo pixels in the paint.
#
# Size and stance: the Cross Country Chaos police car the game ships (host/public/models/data/ccc_police.glb, 2026-11-24):
# wheel centres, wheel size, length, width and roof height measured from that file; shape cleaned up, no badges.
# The base is driven by SPEC (all sizes in metres); another sedan = another SPEC (python3 sedan_g1.py out.glb --spec x.json).
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), same frame as the game file.
# usage: python3 sedan_g1.py out.glb [--lo] [--noao] [--nokit] [--spec spec.json]
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, tube, rbox, merge, mirror_x, both, obj, mat, patch

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
LO = '--lo' in ARGS; AO = '--noao' not in ARGS; KIT = '--nokit' not in ARGS
Q = float(os.environ.get("SEDAN_Q", 0)) or (0.5 if LO else 0.68)       # 0.68: LOD0 under 100k triangles (rule R8)

# ------------------------------------------------------------------ SPEC: the sedan base (police car values)
SPEC = dict(
    name='police',
    nose=2.46, tail=-2.50,
    wheel_front=(0.794, 1.4985, 0.346), wheel_rear=(0.794, -1.387, 0.346), tyre_r=0.345, tyre_w=0.215, rim_d=0.44,
    arch_r=0.395,
    # centre top of the lower body (hood, cowl, belt under the greenhouse, deck)
    ZT=[(2.50, 0.76), (2.46, 0.82), (2.42, 0.90), (2.35, 0.97), (2.20, 1.03), (2.00, 1.07), (1.70, 1.10), (1.40, 1.12),
        (1.10, 1.14), (0.90, 1.15), (0.50, 1.16), (-0.50, 1.17), (-1.20, 1.185), (-1.70, 1.198), (-2.20, 1.203), (-2.38, 1.19),
        (-2.46, 1.14), (-2.52, 1.03)],
    ZB=[(2.50, 0.42), (2.44, 0.30), (2.30, 0.235), (2.00, 0.225), (1.00, 0.22), (-1.00, 0.22), (-2.00, 0.235), (-2.30, 0.27),
        (-2.44, 0.33), (-2.52, 0.43)],
    HW=[(2.50, 0.45), (2.46, 0.55), (2.42, 0.64), (2.35, 0.72), (2.20, 0.80), (2.00, 0.855), (1.80, 0.885), (1.60, 0.90),
        (1.00, 0.902), (0.00, 0.902), (-1.00, 0.904), (-1.60, 0.904), (-2.00, 0.89), (-2.25, 0.855), (-2.40, 0.79), (-2.46, 0.73),
        (-2.52, 0.62)],
    # greenhouse: height above the shoulder (0 = no greenhouse), windshield in front, backlight at the back
    HC=[(1.30, 0.0), (1.20, 0.0), (1.15, 0.005), (1.09, 0.026), (1.00, 0.075), (0.88, 0.15), (0.74, 0.235), (0.62, 0.30), (0.50, 0.355), (0.35, 0.405),
        (0.20, 0.432), (0.05, 0.445), (-0.60, 0.445), (-0.85, 0.432), (-1.05, 0.40), (-1.25, 0.335), (-1.45, 0.245),
        (-1.62, 0.155), (-1.74, 0.08), (-1.84, 0.028), (-1.92, 0.005), (-1.97, 0.0), (-2.05, 0.0)],
    gh_inset=0.09,       # greenhouse base this far inside the body side (shoulder ledge)
    tumble=0.26,         # roof half width = (1 - tumble) x greenhouse base at full height
    roof_full=0.445,
    NT=6.0, NB=5.0, ZC=0.50,
    # openings
    door_y=(1.00, -0.035, -0.955), bpillar=(0.03, -0.10),
    hood_x=0.78, hood_y=(1.215, 2.33), deck=(-1.99, -2.47, 0.78),
    paint=(14, 14, 16),  # black (paint shop recolours it); was navy (22, 30, 52) in v2
    livery='bw',         # police kit livery: 'bw' = white doors and roof laid over the black paint, None = plain paint
    unit='17',           # roof and deck unit number
)
if '--spec' in ARGS: SPEC.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))
S = SPEC

G.reset(); SC = G.SC
# materials (names follow the game classes: paint_body takes paint, everything else keeps its own colour)
mat('paint_body', S['paint'], 0.35, 0.22)          # no clearcoat extension: the file stays inside the game contract
mat('glass', (52, 60, 68), 0.0, 0.05)
mat('window_trim', (16, 16, 18), 0.0, 0.45)
mat('satin_black', (24, 24, 26), 0.0, 0.6)
# grille insert, lower intake and fog lamp pockets are openings to the radiator, not body panels (never take paint)
mat('mech_grille_black', (20, 20, 22), 0.1, 0.55)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('rubber_tyre', (22, 22, 23), 0.0, 0.85)
mat('satin_wheel', (28, 29, 31), 0.4, 0.45)
mat('wheel_well_satin', (18, 18, 19), 0.0, 0.75)
mat('chassis_mech', (30, 30, 32), 0.2, 0.55)
mat('lamp_head_lens', (230, 234, 238), 0.0, 0.05)
mat('lamp_reflector', (200, 204, 210), 1.0, 0.15)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_amber', (230, 120, 20), 0.0, 0.2)
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('light_red', (220, 20, 24), 0.0, 0.15, emit=(220, 20, 24), estr=2.0)
mat('light_blue', (20, 60, 230), 0.0, 0.15, emit=(20, 60, 230), estr=2.0)
mat('light_clear', (235, 238, 240), 0.0, 0.1)
mat('light_bar_housing', (22, 22, 24), 0.2, 0.5)     # part of the light unit, never takes paint
# police livery (vector, no pixels): white panels are paint (Perceptifx counts them as painted body) but the colour
# pickers leave anything named *livery* alone, so a recolour changes the black and keeps the white doors and roof
mat('paint_livery_white', (238, 239, 241), 0.0, 0.25)
mat('paint_livery_black', (12, 12, 14), 0.0, 0.4)        # lettering: livery paint too, so recolours never touch it
mat('paint_livery_gold', (232, 186, 72), 0.45, 0.3)       # brighter, less metallic: reads gold without a reflection map

ZT, ZB, HW, HCp = P(S['ZT']), P(S['ZB']), P(S['HW']), P(S['HC'])
NT, NB = S['NT'], S['NB']
Y_WS0 = min(y for y, h in S['HC'] if h == 0 and y > 0)        # windshield base (cowl)
Y_BL0 = max(y for y, h in S['HC'] if h == 0 and y < 0)        # backlight base


def hc(y):
    h = float(np.clip(HCp(y), 0.0, S['roof_full'] + 0.02)) if Y_BL0 < y < Y_WS0 else 0.0
    return h if h > 0.002 else 0.0          # below 2 mm there is no wall to sample (avoids micro-walls at the pillar feet)


def low(y, t):
    """lower body section (superellipse), t array: returns x, z"""
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    zc = zb + (zt - zb) * S['ZC']
    s, c = np.sin(t), np.cos(t)
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
    wtop, wbot = w - 0.03, w - 0.06
    ww = np.where(s >= 0, w + (wtop - w) * np.abs(s) ** 3, w + (wbot - w) * np.abs(s) ** 4)
    n = np.where(s >= 0, NT, NB)
    return ww * np.sign(c) * np.abs(c) ** (2 / n), zs


def cut_t(y):
    """t on the upper right quarter where x = greenhouse base half width"""
    xg = float(HW(y)) - S['gh_inset']
    t = np.linspace(0, math.pi / 2, 2000); x, _ = low(y, t)
    return float(np.interp(-xg, -x, t))


def upper(y, n_wall, n_cap):
    """greenhouse at station y: right wall (cut -> roof edge), cap (roof / windshield / backlight surface), left wall.
    Returns dict of point arrays (x, z) so glass can be laid on exactly the same surface."""
    tc = cut_t(y); H = hc(y)
    td = np.linspace(tc, math.pi - tc, n_cap); xd, zd = low(y, td)
    x0, z0 = xd[0], zd[0]
    # inward run of the wall: tumblehome, plus a soft lean where the greenhouse is low (pillar feet at the cowl and the
    # deck), so the windshield and backlight corners ramp out of the body instead of stepping up
    run = x0 * S['tumble'] * H / S['roof_full'] + 2.0 * H * max(0.0, 1 - H / 0.12) ** 2
    k = (x0 - run) / x0
    # wall: cubic blend, leaving the shoulder along its own slope and arriving on the roof edge along the roof's slope,
    # so the belt and the drip rail are rounded (no crease) while the side still stands up with tumblehome
    p0 = np.array([x0, z0]); p3 = np.array([x0 * k, z0 + H])
    d0 = np.array([xd[1] - xd[0], zd[1] - zd[0]]); d0 /= max(np.linalg.norm(d0), 1e-9)          # shoulder slope, inward/up
    d3 = np.array([(xd[1] - xd[0]) * k, zd[1] - zd[0]]); d3 /= max(np.linalg.norm(d3), 1e-9)    # roof edge slope, inward/up
    a = min(0.05, 0.45 * math.hypot(H, run))
    p1 = p0 + d0 * a; p2 = p3 - d3 * a
    s = np.linspace(0, 1, n_wall)[:, None]
    wr = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
    cap = np.c_[xd * k, zd + H]
    return dict(wall=wr, cap=cap, H=H, k=k, tc=tc)


def body_section(y, nc):
    """closed ring CCW seen from the nose: cap (right cut, over the top, left cut) by arc length, then the lower body"""
    tc = cut_t(y); M = nc // 2; nl = nc - M
    tl = np.linspace(math.pi - tc, 2 * math.pi + tc, nl, endpoint=False)
    xl, zl = low(y, tl)
    u = upper(y, 60, 400); wr = u['wall']; wl = wr[::-1] * [-1, 1]
    poly = np.r_[wr, u['cap'][1:-1], wl]
    # spacing by arc length plus turning: the tight blends at the belt and the pillar feet get more points, so the
    # G1 surface is not cut into visible facets
    keep = np.r_[True, np.linalg.norm(np.diff(poly, axis=0), axis=1) > 1e-5]; poly = poly[keep]
    seg = np.diff(poly, axis=0); sl = np.linalg.norm(seg, axis=1)
    cr = seg[:-1, 0] * seg[1:, 1] - seg[:-1, 1] * seg[1:, 0]
    ang = np.r_[0, np.abs(np.arctan2(cr, np.sum(seg[:-1] * seg[1:], axis=1)))]
    L = np.r_[0, np.cumsum(sl + 0.20 * min(1.0, u["H"] / 0.12) * ang)]   # turning weight fades out with the wall height
    q = np.linspace(0, L[-1], M + 2)[1:-1]
    xu = np.interp(q, L, poly[:, 0]); zu = np.interp(q, L, poly[:, 1])
    xs = np.r_[xu, xl]; zs = np.r_[zu, zl]
    return np.c_[xs, np.full(len(xs), y), zs]


def stations():
    n0, n1 = S['nose'], S['tail']
    parts = [np.linspace(n1, n1 + 0.25, int(16 * Q)), np.linspace(n1 + 0.25, Y_BL0 - 0.1, int(18 * Q)),
             np.linspace(Y_BL0 - 0.1, -0.70, int(40 * Q)), np.linspace(-0.70, 0.10, int(18 * Q)),
             np.linspace(0.10, Y_WS0 + 0.08, int(44 * Q)), np.linspace(Y_WS0 + 0.08, n0 - 0.22, int(22 * Q)),
             np.linspace(n0 - 0.22, n0, int(16 * Q)),
             np.linspace(Y_BL0 + 0.02, Y_BL0 + 0.36, 36), np.linspace(Y_WS0 - 0.34, Y_WS0 - 0.02, 34)]   # pillar feet: dense rings
    return np.unique(np.round(np.concatenate(parts), 5))


def build_body():
    nc = int(176 * Q) // 4 * 4
    ys = stations(); rings = [body_section(y, nc) for y in ys]
    def close(r, dy):     # round the end off: rings shrinking towards the centre, moving out a little
        c = r.mean(0); return [c + (r - c) * kk + [0, dy * (1 - kk) ** 0.6, 0] for kk in (0.96, 0.88, 0.76, 0.60, 0.40, 0.20, 0.06)]
    rings = close(rings[0], -0.035)[::-1] + rings + close(rings[-1], 0.04)
    V, F = loft(rings, cap0=True, cap1=True)
    return np.asarray(V), F


# ------------------------------------------------------------------ surface sampling (analytic, so parts sit on the true skin)
def surf_normals(Gr):
    """outward normals of a grid (nr, nc, 3) whose rows run along y and columns across: fixed by the outward test later"""
    du = np.gradient(Gr, axis=1); dv = np.gradient(Gr, axis=0)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    return n


def orient(n, Gr, out):
    """flip normals to point along 'out' (callable p -> rough outward vector)"""
    o = out(Gr); s = np.sign(np.sum(n * o, axis=2, keepdims=True)); s[s == 0] = 1
    return n * s


def side_glass_grid(y0, y1, s0, s1, nr, nc, side=1):
    """grid on the right greenhouse wall between stations y0 > y1 and wall fractions s0 < s1"""
    rows = []
    for y in np.linspace(y0, y1, nr):
        w = upper(y, 400, 40)['wall']; L = np.linspace(0, 1, len(w))
        ss = np.linspace(s0, s1, nc)
        rows.append(np.c_[np.interp(ss, L, w[:, 0]) * side, np.full(nc, y), np.interp(ss, L, w[:, 1])])
    return np.array(rows)


def cap_grid(y0, y1, xin, nr, nc):
    """grid on the cap (windshield / backlight / roof) between stations, |x| <= cap edge - xin"""
    rows = []
    for y in np.linspace(y0, y1, nr):
        c = upper(y, 40, 600)['cap']                 # x from +edge to -edge
        e = c[0, 0] - xin; xs = np.linspace(e, -e, nc)
        rows.append(np.c_[xs, np.full(nc, y), np.interp(-xs, -c[:, 0], c[:, 1])])
    return np.array(rows)


def laid(Gr, off, out, thick=0.0):
    n = orient(surf_normals(Gr), Gr, out)
    return patch(Gr + n * off, thick, n)


OUT_SIDE = lambda Gr: np.dstack([np.sign(Gr[..., 0]), np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2])])
OUT_UP = lambda Gr: np.dstack([np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2]), np.ones(Gr.shape[:2])])


def wall_frac_at(y, z):
    w = upper(y, 400, 40)['wall']; return float(np.interp(z, w[:, 1], np.linspace(0, 1, len(w))))


def y_where_h(h, front=True):
    ys = np.linspace(0.0, Y_WS0, 3000) if front else np.linspace(Y_BL0, 0.0, 3000)
    hs = np.array([hc(y) for y in ys])
    # front: H falls as y grows towards the cowl; back: H rises as y grows towards the roof (np.interp wants rising H)
    return float(np.interp(h, hs[::-1], ys[::-1])) if front else float(np.interp(h, hs, ys))


def build_glass():
    """window trim (black surround) and glass laid on the body skin; every window edge follows a grid line"""
    trim, glass = [], []
    yA = y_where_h(0.16, True); yC = y_where_h(0.16, False)       # side window ends: where the greenhouse is 16 cm tall
    bf, bb = S['bpillar']
    nr = int(40 * Q); nc = int(14 * Q)
    for side in (1, -1):
        # one black surround from A to C pillar (blacked-out B pillar), then the two door glasses on it
        trim.append(laid(side_glass_grid(yA + 0.02, yC - 0.02, 0.035, 0.955, nr, nc, side), 0.0025, OUT_SIDE))
        glass.append(laid(side_glass_grid(yA - 0.01, bf, 0.07, 0.92, nr, nc, side), 0.0045, OUT_SIDE))
        glass.append(laid(side_glass_grid(bb, yC + 0.02, 0.07, 0.92, nr, nc, side), 0.0045, OUT_SIDE))
    # windshield and backlight: on the cap, inside the A / C pillars
    yt = y_where_h(S['roof_full'] - 0.035, True); yb = y_where_h(0.012, True)
    trim.append(laid(cap_grid(yt + 0.03, yb - 0.005, 0.045, int(40 * Q), int(36 * Q)), 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt, yb + 0.02, 0.075, int(40 * Q), int(36 * Q)), 0.0045, OUT_UP))
    yt2 = y_where_h(S['roof_full'] - 0.04, False); yb2 = y_where_h(0.02, False)
    trim.append(laid(cap_grid(yt2 - 0.02, yb2 + 0.005, 0.05, int(36 * Q), int(32 * Q)), 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt2 - 0.045, yb2 + 0.03, 0.085, int(36 * Q), int(32 * Q)), 0.0045, OUT_UP))
    return merge(*trim), merge(*glass)


# ------------------------------------------------------------------ ray helpers for parts on the front / rear faces and sides
BVH = None
def hit(p, d):
    loc, nrm, _, _ = BVH.ray_cast(Vector(tuple(map(float, p))), Vector(tuple(map(float, d))))
    if loc is None: return None, None
    n = np.array(nrm); n = n if np.dot(n, d) < 0 else -n
    return np.array(loc), n


def ray_grid(us, vs, f, d, off):
    """f(u, v) -> ray origin; returns grid of surface points pushed off along the surface normal"""
    Gr = np.zeros((len(vs), len(us), 3)); Nn = np.zeros_like(Gr)
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            p, n = hit(f(u, v), d)
            if p is None: p, n = np.array(f(u, v)), -np.asarray(d, float)
            Gr[i, j] = p + n * off; Nn[i, j] = n
    return Gr, Nn


def front_patch(x0, x1, z0, z1, off, nx=16, nz=8, thick=0.0, rear=False, rc=0.0):
    """patch on the nose (or tail) face seen from the front: rectangle x0..x1, z0..z1 with corner radius rc"""
    yy = 4.0 if not rear else -4.0; d = (0, -1, 0) if not rear else (0, 1, 0)
    us = np.linspace(x0, x1, nx); vs = np.linspace(z0, z1, nz)
    def f(u, v):
        if rc:
            cx = min(max(u, x0 + rc), x1 - rc); cz = min(max(v, z0 + rc), z1 - rc); dx, dz = u - cx, v - cz; L = math.hypot(dx, dz)
            if L > rc: u, v = cx + dx * rc / L, cz + dz * rc / L
        return (u, yy, v)
    Gr, Nn = ray_grid(us, vs, f, d, off)
    if rear: Gr = Gr[:, ::-1]; Nn = Nn[:, ::-1]
    return patch(Gr, thick, Nn)


def surf_line(pts, d, off, r):
    """pts: ray origins along a line; d: ray direction -> a thin tube on the surface (shut line)"""
    path = []
    pts = list(pts); pts = pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else [])     # every other ray: 2-4 cm steps are enough
    for p in pts:
        q, n = hit(p, d)
        if q is not None: path.append(q + n * off)
    path = np.array(path)
    k = np.ones(5) / 5
    for c in range(3): path[2:-2, c] = np.convolve(path[:, c], k, 'valid')
    return tube(path, r, 4, cap=False)


def build_shut_lines():
    lines = []
    r, off = 0.0028, 0.0012
    yf, ym, yr = S['door_y']
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        def zbelt(y): return upper(y, 60, 60)['wall'][0, 1]
        zsill = 0.36
        for y in (yf, ym, yr):                                    # vertical door edges, belt down to the sill
            zt = zbelt(y) - 0.022
            lines.append(surf_line([(X, y, z) for z in np.linspace(zt, zsill, 40)], d, off, r))
        lines.append(surf_line([(X, y, zsill) for y in np.linspace(yf, yr, 120)], d, off, r))   # door bottoms
        # fuel door on the rear quarter (driver side only in real cars; both here keeps the base symmetric? no: left only)
    # hood: across the cowl and down both fender tops to the nose, across the nose top
    hx = S['hood_x']; y0, y1 = S['hood_y']
    pts = [(x, y0, 3.0) for x in np.linspace(-hx, hx, 80)]
    lines.append(surf_line(pts, (0, 0, -1), off, r))
    for s in (1, -1):
        lines.append(surf_line([(s * hx, y, 3.0) for y in np.linspace(y0, y1, 80)], (0, 0, -1), off, r))
    lines.append(surf_line([(x, 4.0, float(ZT(y1)) - 0.02) for x in np.linspace(-hx + 0.02, hx - 0.02, 80)], (0, -1, 0), off, r))
    # deck lid: across behind the backlight, down both sides, across the tail face
    yd0, yd1, dx = S['deck']
    lines.append(surf_line([(x, yd0, 3.0) for x in np.linspace(-dx, dx, 80)], (0, 0, -1), off, r))
    for s in (1, -1):
        lines.append(surf_line([(s * dx, y, 3.0) for y in np.linspace(yd0, yd1, 60)], (0, 0, -1), off, r))   # lid sides to the tail edge
    lines.append(surf_line([(x, -4.0, 1.066) for x in np.linspace(-dx, dx, 80)], (0, 1, 0), off, r))   # lid rear edge above the tail lamps
    # fuel door (driver side rear quarter)
    a = np.linspace(0, 2 * np.pi, 48); cy, cz, rr = -1.88, 0.93, 0.075
    lines.append(surf_line([(-3.0, cy + rr * math.cos(t), cz + rr * math.sin(t)) for t in a], (1, 0, 0), off, r))
    return merge(*lines)


def build_handles():
    out = []
    yf, ym, yr = S['door_y']
    for s in (1, -1):
        for y in (ym + 0.22, yr + 0.22):
            p, n = hit((3.0 * s, y, 0.985), (-s, 0, 0))
            V, F = rbox((0, 0, 0), (0.026, 0.15, 0.028), 0.011, 4)
            out.append((V + p + n * 0.008, F))
    return merge(*out)


def build_mirrors():
    """door mirrors: foot pad on the door skin just under the belt at the front corner of the window (sunk 7 mm into the
    skin, so it is mounted, not floating), an arm out and up, the housing behind it, mirror glass on the back face"""
    parts = []
    y_m = S['door_y'][0] - 0.14
    for s in (1, -1):
        z = upper(y_m, 60, 60)['wall'][0, 1] - 0.035
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        foot = rbox((0, 0, 0), (0.03, 0.11, 0.065), 0.012, 4); foot = (foot[0] + p + n * 0.008, foot[1])
        hc_ = p + n * 0.10 + [0, -0.02, 0.07]
        arm = tube([p + n * 0.012, p + n * 0.05 + [0, 0, 0.02], hc_ - n * 0.05 + [0, 0, -0.01]], 0.018, 12)
        head = rbox((0, 0, 0), (0.16, 0.085, 0.115), 0.032, 6); head = (head[0] + hc_, head[1])
        glass_ = rbox((0, 0, 0), (0.14, 0.006, 0.095), 0.028, 4); glass_ = (glass_[0] + hc_ + [0, -0.0435, 0], glass_[1])
        parts.append((s, [foot, arm, head], glass_))
    return parts


def build_front():
    """grille, intake, headlamps, fog lamps on the nose face; all laid on the true surface"""
    grille, lens, refl, black, amber = [], [], [], [], []
    grille.append(front_patch(-0.42, 0.42, 0.66, 0.85, 0.006, 30, 10, 0.010, rc=0.035))
    for z in np.linspace(0.69, 0.82, 4):                        # grille bars
        pts = []
        for x in np.linspace(-0.40, 0.40, 30):
            p, n = hit((x, 4.0, z), (0, -1, 0)); pts.append(p + n * 0.014)
        black.append(tube(pts, 0.0065, 8))
    black.append(front_patch(-0.58, 0.58, 0.33, 0.50, 0.006, 30, 8, 0.010, rc=0.05))    # lower intake
    for s in (1, -1):
        xa, xb = sorted((s * 0.44, s * 0.80))
        refl.append(front_patch(xa, xb, 0.785, 0.885, 0.0035, 22, 8, 0.004, rc=0.03))    # bezel / reflector
        lens.append(front_patch(xa + 0.012, xb - 0.012, 0.795, 0.875, 0.008, 22, 8, rc=0.025))
        amber.append(front_patch(*sorted((s * 0.72, s * 0.79)), 0.805, 0.845, 0.0095, 6, 4))
        fx = s * 0.70; out_ = front_patch(fx - 0.06, fx + 0.06, 0.39, 0.47, 0.0035, 10, 8, 0.004, rc=0.035); black.append(out_)
        lens.append(front_patch(fx - 0.045, fx + 0.045, 0.40, 0.46, 0.0075, 10, 6, rc=0.028))
    return merge(*grille), merge(*lens), merge(*refl), merge(*black), merge(*amber)


def build_rear():
    tail, rev, black, chrome_, plate = [], [], [], [], []
    for s in (1, -1):
        xa, xb = sorted((s * 0.48, s * 0.83))
        black.append(front_patch(xa, xb, 0.88, 1.05, 0.003, 22, 10, 0.004, rear=True, rc=0.03))
        tail.append(front_patch(xa + 0.012, xb - 0.012, 0.89, 1.04, 0.007, 22, 10, rear=True, rc=0.025))
        xr0, xr1 = sorted((s * 0.50, s * 0.60))
        rev.append(front_patch(xr0, xr1, 0.905, 0.95, 0.0095, 6, 4, rear=True))
        # exhaust tip under the bumper
        V, F = lathe([(0.0, 0.0), (0.038, 0.0), (0.038, 0.16), (0.034, 0.165), (0.030, 0.16), (0.030, 0.01), (0.0, 0.01)], 20)
        chrome_.append((xf(V, rotm('Z', math.pi), (s * 0.55, -2.28, 0.33)), F))
    black.append(front_patch(-0.20, 0.20, 0.70, 0.88, 0.0025, 12, 8, 0.004, rear=True, rc=0.02))   # plate pocket
    plate.append(front_patch(-0.165, 0.165, 0.72, 0.86, 0.0075, 10, 6, rear=True, rc=0.01))
    black.append(front_patch(-0.62, 0.62, 0.36, 0.46, 0.003, 30, 6, 0.004, rear=True, rc=0.04))     # diffuser strip
    return merge(*tail), merge(*rev), merge(*black), merge(*chrome_), merge(*plate)


def build_under():
    """axles and crossmembers at the wheel centres (the body skin is closed underneath)"""
    parts = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        parts.append(tube([(-x + 0.06, y, z), (x - 0.06, y, z)], 0.035, 12))
        parts.append(rbox((0, y, z + 0.03), (1.10, 0.10, 0.08), 0.02, 3))
    return merge(*parts)


# ------------------------------------------------------------------ wheels: tyre + black steel wheel + chrome cap (police)
def wheel(side):
    R, W, rr = S['tyre_r'], S['tyre_w'], S['rim_d'] / 2
    seg = int(48 * Q) // 2 * 2
    prof = []
    for t in np.linspace(0, 1, 9):
        prof.append((rr + 0.012 + (R - 0.028 - rr - 0.012) * t, W / 2 * (0.84 + 0.14 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.028 + 0.028 * math.sin(a), W / 2 - 0.028 + 0.028 * math.cos(a)))
    gro = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(W / 2 - 0.028, -(W / 2 - 0.028), 14):
        prof.append((R - (0.007 if min(abs(x / W - g) for g in gro) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.028 + 0.028 * math.cos(a), -(W / 2 - 0.028) - 0.028 * math.sin(a)))
    for t in np.linspace(0, 1, 9)[1:]:
        prof.append((R - 0.028 - (R - 0.028 - rr - 0.012) * t, -W / 2 * (0.84 + 0.14 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.55
    rim = lathe([(rr - 0.03, -W / 2 * 0.9), (rr + 0.008, -W / 2 * 0.86), (rr + 0.012, -W / 2 * 0.78), (rr - 0.008, -W / 2 * 0.7),
                 (rr - 0.008, W / 2 * 0.70), (rr + 0.012, W / 2 * 0.78), (rr + 0.010, W / 2 * 0.86), (rr - 0.01, W / 2 * 0.84),
                 (rr - 0.03, f + 0.004), (rr * 0.62, f - 0.006), (rr * 0.45, f + 0.01), (rr * 0.30, f + 0.012), (0.0, f + 0.012)], seg, 'x')
    holes = []
    for k in range(8):                                    # vent slots in the steel wheel face (dark recesses)
        a = (k + 0.5) * 2 * math.pi / 8
        V, F = rbox((0, 0, 0), (0.008, 0.05, 0.028), 0.01, 3)
        holes.append((xf(V, rotm('X', a), (f + 0.004, rr * 0.75 * math.cos(a), rr * 0.75 * math.sin(a))), F))
    cap = lathe([(0.0, f + 0.05), (0.04, f + 0.045), (0.075, f + 0.025), (0.082, f + 0.008), (0.0, f + 0.008)], 32, 'x')
    nuts = []
    if KIT:      # police kit: chrome dog-dish wheel cover over the hub and lug nuts (the classic patrol car steel wheel)
        cap = lathe([(0.0, f + 0.058), (0.06, f + 0.055), (0.11, f + 0.045), (0.138, f + 0.030), (0.150, f + 0.014),
                     (0.152, f + 0.006), (0.0, f + 0.006)], 28, 'x')
    for k in range(0 if KIT else 5):
        a = k * 2 * math.pi / 5
        V, F = lathe([(0.0, 0), (0.011, 0), (0.011, 0.02), (0.0, 0.024)], 8, 'x')
        nuts.append((xf(V, None, (f + 0.012, 0.105 * math.cos(a), 0.105 * math.sin(a))), F))
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x')
    parts = [tyre, rim, merge(*holes), merge(cap, *nuts) if nuts else cap, back]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


# ------------------------------------------------------------------ police kit (swappable: its own nodes under 'kit')
def roof_z(x, y):
    p, n = hit((x, y, 3.0), (0, 0, -1)); return p, n


def build_lightbar():
    y = -0.30; L, D = 1.04, 0.26
    p, _ = roof_z(0.0, y); z0 = p[2]
    base = [rbox((0, y, z0 + 0.060), (L, D, 0.045), 0.02, 4)]
    feet = []
    for s in (1, -1):
        for dy in (-0.09, 0.09):
            q, _ = roof_z(s * 0.48, y + dy)
            h = (z0 + 0.045) - (q[2] - 0.003)
            feet.append(rbox((s * 0.48, y + dy, q[2] - 0.003 + h / 2), (0.05, 0.05, h), 0.01, 3))
    red, blue, clear = [], [], []
    for s, lst in ((-1, red), (1, blue)):                    # driver side red, passenger side blue
        for k in range(3):
            x = s * (0.105 + 0.138 * k + 0.068)
            lst.append(rbox((x, y, z0 + 0.112), (0.13, D - 0.03, 0.065), 0.022, 4))
    clear.append(rbox((0, y, z0 + 0.112), (0.17, D - 0.03, 0.065), 0.022, 4))
    for s in (1, -1):
        clear.append(rbox((s * (L / 2 - 0.035), y, z0 + 0.108), (0.05, D - 0.04, 0.055), 0.02, 4))
    return merge(*base, *feet), merge(*red), merge(*blue), merge(*clear)


def build_pushbar():
    yN = S['nose']; tubes = []
    xs = (-0.36, 0.36)
    yb = yN + 0.065
    for x in xs:
        tubes.append(tube([(x, yb, 0.30), (x, yb + 0.005, 0.62), (x, yb - 0.01, 0.90), (x, yb - 0.06, 0.98)], 0.024, 12))
    tubes.append(tube([(xs[0] - 0.02, yb - 0.06, 0.975), (xs[1] + 0.02, yb - 0.06, 0.975)], 0.022, 12))
    tubes.append(tube([(xs[0], yb + 0.004, 0.58), (xs[1], yb + 0.004, 0.58)], 0.022, 12))
    pads = [rbox((x, yb + 0.03, 0.46), (0.07, 0.03, 0.30), 0.012, 3) for x in xs]   # rubber push pads
    brackets = []
    for x in xs:                                        # brackets into the bumper fascia (4 mm into the paint, mounted)
        for z in (0.40, 0.62):
            p, n = hit((x, 4.0, z), (0, -1, 0))
            y0 = p[1] - 0.004; L = yb - y0
            brackets.append(rbox((x, y0 + L / 2, z), (0.035, L, 0.03), 0.008, 3))
    return merge(*tubes, *brackets), merge(*pads)


def build_spotlight():
    """driver spotlight on the fender top at the A-pillar base (outside the hood gap): post bolted 3 mm into the paint,
    lamp head facing forward"""
    y = Y_WS0 + 0.05; x = -(S['hood_x'] + 0.045)
    p, n = hit((x, y, 3.0), (0, 0, -1))
    post = tube([p - [0, 0, 0.003], p + [0, 0, 0.06], p + [-0.01, 0, 0.11]], 0.011, 10)
    hc_ = p + [-0.01, 0.02, 0.15]
    V, F = lathe([(0.0, -0.07), (0.05, -0.065), (0.06, -0.02), (0.062, 0.03), (0.055, 0.035)], 24, 'y')
    head = (xf(V, None, hc_), F)
    V, F = lathe([(0.055, 0.03), (0.03, 0.04), (0.0, 0.043)], 24, 'y')
    lens = (xf(V, None, hc_), F)
    return merge(post, head), lens


def build_antennas():
    """low-profile puck antennas on the roof and deck lid (radio, GPS, cellular), each base 2 mm into the paint"""
    out = []
    for (x, y) in ((0.22, -0.70), (-0.22, -0.70), (0.0, 0.0), (0.0, -2.10)):
        p, n = roof_z(x, y)
        V, F = lathe([(0.0, -0.002), (0.040, -0.002), (0.042, 0.006), (0.034, 0.022), (0.018, 0.032), (0.0, 0.034)], 20, 'z')
        out.append((V + p, F))
    return merge(*out)



# ------------------------------------------------------------------ police livery (part of the kit): white door and roof panels
# laid 2 mm over the paint, POLICE lettering, door star, roof unit number. All vector geometry, no textures.
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'      # DejaVu fonts licence (free, Bitstream Vera based)
LIV_OFF = 0.002


def zbelt(y): return upper(y, 60, 60)['wall'][0, 1]


def build_livery_doors():
    """white panel over both doors on each side: from the front door gap to the rear door gap, sill to belt.
    Edges sit under the door gap grooves, so the panel reads as the painted doors."""
    yf, ym, yr = S['door_y']; zsill = 0.36
    ys = np.linspace(yf, yr, int(54 * Q)); out = []
    for s in (1, -1):
        Gr = np.zeros((len(ys), 14, 3)); Nn = np.zeros_like(Gr)
        for i, y in enumerate(ys):
            zt = zbelt(y) - 0.014
            for j, z in enumerate(np.linspace(zsill, zt, 14)):
                p, n = hit((3.0 * s, y, z), (-s, 0, 0))
                Gr[i, j] = p + n * LIV_OFF; Nn[i, j] = n
        V, F = patch(Gr)
        if s < 0: F = [tuple(reversed(f)) for f in F]
        out.append((V, F))
    return merge(*out)


def build_livery_roof():
    yt = y_where_h(S['roof_full'] - 0.035, True); yt2 = y_where_h(S['roof_full'] - 0.04, False)
    return laid(cap_grid(yt - 0.012, yt2 - 0.004, 0.032, int(36 * Q), int(26 * Q)), LIV_OFF, OUT_UP)


def text_outline(txt, size):
    """flat glyph mesh of txt (x along the text, y up, centred), from a Blender text curve"""
    cu = bpy.data.curves.new('t_' + txt, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.resolution_u = 3; cu.fill_mode = 'BOTH'
    o = bpy.data.objects.new('t_' + txt, cu); G.COLL.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); F = [tuple(t.vertices) for t in me.loop_triangles]
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return V, F


def on_side(VF, s, yc, zc, off):
    """lay a flat (u, v) mesh on the body side s, u along the car as read from that side"""
    V, F = VF; out = []
    for u, v, _ in V:
        p, n = hit((3.0 * s, yc + s * u, zc + v), (-s, 0, 0)); out.append(p + n * off)
    return np.array(out), F


def star(r1, r0, k=7):
    a = np.pi / 2 + np.arange(2 * k) * np.pi / k; r = np.where(np.arange(2 * k) % 2 == 0, r1, r0)
    V = np.r_[[[0.0, 0.0, 0.0]], np.c_[r * np.cos(a), r * np.sin(a), np.zeros(2 * k)]]
    F = [(0, 1 + i, 1 + (i + 1) % (2 * k)) for i in range(2 * k)]
    return V, F


def disc(r, n=40, z=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.r_[[[0.0, 0.0, z]], np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)]]
    return V, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]


def fit(VF, width):
    """scale a flat glyph mesh to a given width, centred on (0, 0)"""
    V, F = VF; V = np.asarray(V, float).copy()
    c = (V.min(0) + V.max(0)) / 2; k = width / (V[:, 0].max() - V[:, 0].min())
    V[:, :2] = (V[:, :2] - c[:2]) * k; return V, F


def build_livery_marks():
    """POLICE across the rear doors (most of the door width), big gold star on the front doors, POLICE on the trunk,
    unit number on the roof (read from above with the nose up, for the helicopter)"""
    yf, ym, yr = S['door_y']; letters, gold, ring, trunk = [], [], [], []
    word = fit(text_outline('POLICE', 0.2), 0.76)                    # 0.92 m rear door: 76 cm of lettering, ~20 cm tall
    for s in (1, -1):
        zc = 0.75
        letters.append(on_side(word, s, (ym + yr) / 2 - 0.005, zc, LIV_OFF + 0.0015))
        yc = (yf + ym) / 2 + 0.03                                      # front door, clear of the handle and the mirror foot
        ring.append(on_side(disc(0.175, 56), s, yc, zc, LIV_OFF + 0.0012))     # thin black ring round the star
        gold.append(on_side(disc(0.163, 56), s, yc, zc, LIV_OFF + 0.0020))     # gold disc
        ring.append(on_side(disc(0.150, 56), s, yc, zc, LIV_OFF + 0.0028))     # black field
        gold.append(on_side(star(0.140, 0.072), s, yc, zc, LIV_OFF + 0.0036))  # seven-point gold star
    # trunk: white POLICE on the black tail face between the tail lamps, above the plate
    V, F = fit(text_outline('POLICE', 0.1), 0.66); out = []
    for u, v, _ in V:
        p, n = hit((u, -4.0, 0.965 + v), (0, 1, 0)); out.append(p + n * 0.0025)
    trunk.append((np.array(out), F))
    num = text_outline(S['unit'], 0.24)
    V, F = num; out = []
    for u, v, _ in V:
        p, n = hit((u, -0.56 + v, 3.0), (0, 0, -1)); out.append(p + n * (LIV_OFF + 0.0015))
    letters.append((np.array(out), F))
    return merge(*letters), merge(*gold), merge(*ring), merge(*trunk)


def build_whip():
    """trunk-mounted whip antenna on a spring base (classic patrol car), base 2 mm into the deck lid"""
    p, n = roof_z(0.42, -2.25)
    base = lathe([(0.0, -0.002), (0.022, -0.002), (0.018, 0.03), (0.008, 0.05), (0.0, 0.05)], 12, 'z')
    whip = tube([p + [0, 0, 0.045], p + [0, 0.01, 0.40], p + [0, 0.03, 0.72]], np.linspace(0.0035, 0.0018, 3), 6)
    return merge((base[0] + p, base[1]), whip)


# ------------------------------------------------------------------ assemble
def add(name, VF, m, parent, sharp=None):
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp)

root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

V, F = build_body()
BVH = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])
shell = obj('body_shell', V, F, ['paint_body'], parent=body)


def arch_cut(o):
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        for s_ in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=S['arch_r'], depth=0.70, location=(s_ * 0.92, y, z), rotation=(0, math.pi / 2, 0))
            c = bpy.context.active_object; c.data.materials.append(G.MATS['wheel_well_satin'])
            m = o.modifiers.new('arch', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c; m.material_mode = 'TRANSFER'
            with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
            bpy.data.objects.remove(c)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
arch_cut(shell)

trim, glass = build_glass()
add('window_trim', trim, 'window_trim', body, sharp=60); add('glass', glass, 'glass', body)
add('shut_lines', build_shut_lines(), 'satin_black', body)
add('door_handles', build_handles(), 'satin_black', body)
for s, mparts, mg in build_mirrors():
    nm = 'mirror_r' if s > 0 else 'mirror_l'
    os_ = [add(nm + '_%d' % k, vf, 'paint_body', body) for k, vf in enumerate(mparts)]   # body-colour mirror housings
    for o2 in os_[1:]:                                 # one solid piece: foot, arm and head welded by exact boolean union
        m = os_[0].modifiers.new('u', 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'EXACT'; m.object = o2
        with bpy.context.temp_override(object=os_[0], active_object=os_[0]): bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(o2)
    os_[0].name = nm; os_[0].data.name = nm
    G.drop_loose(os_[0])
    G.TRIS[nm] = len(os_[0].data.polygons); [G.TRIS.pop(nm + '_%d' % k, None) for k in range(3)]
    add(nm + '_glass', mg, 'mirror_glass', body)
gr, lens, refl, blk, amb = build_front()
add('grille', gr, 'mech_grille_black', body); add('lamp_head', lens, 'lamp_head_lens', body); add('lamp_head_bezel', refl, 'lamp_reflector', body)
add('front_black', blk, 'mech_grille_black', body); add('lamp_turn', amb, 'lamp_amber', body)
tl, rv, rb, ex, pl = build_rear()
add('lamp_tail', tl, 'light_tail', body); add('lamp_reverse', rv, 'lamp_reverse', body); add('rear_black', rb, 'satin_black', body)
add('exhaust', ex, 'chrome', body); add('plate', pl, 'plate_number', body)
add('underbody', build_under(), 'chassis_mech', body)

if KIT:
    kit = bpy.data.objects.new('kit_police', None); G.COLL.objects.link(kit); kit.parent = root
    lb, red, blue, clr = build_lightbar()
    add('kit_lightbar', lb, 'light_bar_housing', kit); add('kit_lightbar_red', red, 'light_red', kit)
    add('kit_lightbar_blue', blue, 'light_blue', kit); add('kit_lightbar_clear', clr, 'light_clear', kit)
    pb, pads = build_pushbar(); add('kit_pushbar', pb, 'chassis_mech', kit); add('kit_pushbar_pads', pads, 'rubber_tyre', kit)
    sp, spl = build_spotlight(); add('kit_spotlight', sp, 'chrome', kit); add('kit_spotlight_lens', spl, 'lamp_head_lens', kit)
    add('kit_antennas', build_antennas(), 'satin_black', kit)   # build_whip() kept for a non-game look: 72 cm whip breaks the size gate
    if S.get('livery') == 'bw':
        add('kit_livery_doors', build_livery_doors(), 'paint_livery_white', kit)
        add('kit_livery_roof', build_livery_roof(), 'paint_livery_white', kit)
        lt, gd, rg, tk = build_livery_marks()
        add('kit_livery_lettering', lt, 'paint_livery_black', kit); add('badge__emblem__kit_livery_star', gd, 'paint_livery_gold', kit)
        add('badge__emblem__kit_livery_star_ring', rg, 'paint_livery_black', kit); add('kit_livery_lettering_trunk', tk, 'paint_livery_white', kit)

for nm, (x, y, z), side in (('wheel_front_l', S['wheel_front'], -1), ('wheel_front_r', S['wheel_front'], 1),
                             ('wheel_rear_l', S['wheel_rear'], -1), ('wheel_rear_r', S['wheel_rear'], 1)):
    V, F, mi = wheel(side)
    w = obj(nm, V, F, ['rubber_tyre', 'satin_wheel', 'wheel_well_satin', 'chrome', 'satin_wheel'], mi=mi, parent=root)
    w.location = (side * x, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
for o in [o for o in SC.objects if o.type == 'MESH' and o.name in ('mirror_l', 'mirror_r')]: G.drop_loose(o)   # boolean slivers

if AO:
    G.bake_ao(fixed={'glass': 0.98, 'window_trim': 0.9, 'mirror_r_glass': 1.0, 'mirror_l_glass': 1.0, 'lamp_': 1.0,
                     'grille': 0.85, 'front_black': 0.85, 'rear_black': 0.85, 'plate': 1.0, 'shut_lines': 0.8,
                     'kit_lightbar_': 1.0, 'kit_livery_': 0.98}, samples=48 if LO else 64)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'sedan_g1', 'base': 'sedan', 'kit': 'police' if KIT else None,
                          'method': 'analytic one-skin sedan base + parts laid on the skin + baked AO; no textures'})
print('REPORT', json.dumps({'tris_total': int(sum(G.TRIS.values())), 'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
