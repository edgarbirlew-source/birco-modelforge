# Shared parts for the procedural motorcycles and the trike (recon/bikes/bike_g1.py): crisp lofted panels, tyres, spoked / cast /
# dish wheels, brake discs, telescopic forks, finned engine cylinders, a rider figure, and small machined pieces.
# Same conventions as the ATV and hot rod builds: Blender frame x right, +y nose, z up; every builder returns (V, F) or
# {part: [(V, F)]}; mfgeom makes the Blender objects. Q scales tessellation (1 = master, 0.5 = phone file).
import math
import numpy as np
import mfgeom as G
from mfgeom import loft, lathe, merge, P as pchip

Q = 1.0


def set_q(q):
    global Q
    Q = q


def n_(k, lo=4):
    return max(lo, int(round(k * Q)))


def polyline(pts, step):
    """resample a polyline so no straight run is longer than step (long thin triangles fail Perceptifx PFX-M01)"""
    P_ = np.asarray(pts, float); out = [P_[0]]
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / step)))
        for j in range(1, k + 1): out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
    return np.array(out)


def bent(pts, r_bend=0.04, n=3):
    """tube centre line with rounded bends (bent tubing): each corner replaced by a short arc"""
    P_ = np.asarray(pts, float); out = [P_[0]]
    for i in range(1, len(P_) - 1):
        a, b, c = P_[i - 1], P_[i], P_[i + 1]
        u = a - b; v = c - b; la, lc = np.linalg.norm(u), np.linalg.norm(v); u /= la; v /= lc
        d = min(r_bend, la * 0.45, lc * 0.45); p0, p1 = b + u * d, b + v * d
        for t in np.linspace(0, 1, n + 2): out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p1)
    out.append(P_[-1]); return np.array(out)


def tube(path, r, seg=None, cap=True, bend=0.0):
    p = bent(path, bend) if bend else np.asarray(path, float)
    if np.ndim(r):          # radii spread evenly along the length (any count), sampled at the resampled points
        pr = polyline(p, 0.3); dr = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]; dr /= max(dr[-1], 1e-9)
        return G.tube(pr, np.interp(dr, np.linspace(0, 1, len(r)), r), seg or n_(10, 6), cap)
    return G.tube(polyline(p, 0.3), r, seg or n_(10, 6), cap)


def cyl(a, b, r, seg=None, cap=True):
    return tube([a, b], r, seg, cap)


def cbox(c, size, ch=0.004):
    """chamfered box (crisp machined part)"""
    from scipy.spatial import ConvexHull
    h = np.asarray(size, float) / 2; ch = min(ch, *(h * 0.45)); pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for k in range(3):
                    d = np.array([sx * h[0], sy * h[1], sz * h[2]]); d[k] -= np.sign(d[k]) * ch; pts.append(d)
    pts = np.array(pts); hull = ConvexHull(pts)
    return pts + np.asarray(c, float), [tuple(int(i) for i in t) for t in hull.simplices]


def prism(poly_yz, x0, x1, chamfer=0.004, split=0.12):
    """flat plate: a (y, z) outline extruded across x, chamfered rim. Outline edges longer than split are subdivided."""
    poly = np.asarray(poly_yz, float); pts = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; k = max(1, int(math.ceil(np.linalg.norm(b - a) / split)))
        for j in range(k): pts.append(a + (b - a) * j / k)
    poly = np.array(pts); c = poly.mean(0); nn = len(poly)
    inner = c + (poly - c) * (1 - chamfer / max(1e-6, np.linalg.norm(poly - c, axis=1).mean()))
    xs = (x0, x0 + chamfer * np.sign(x1 - x0), x1 - chamfer * np.sign(x1 - x0), x1) if chamfer else (x0, x1)
    rings = [np.c_[np.full(nn, x), (inner if (chamfer and k in (0, 3)) else poly)] for k, x in enumerate(xs)]
    return loft(rings, cap0=True, cap1=True)


def ellip(c, r, seg=None, rings=None, axes=None, n=2.0):
    """ellipsoid (superellipsoid when n > 2) with radii r=(rx, ry, rz) along axes (3x3, columns), centred at c"""
    seg = seg or n_(14, 8); rings = rings or n_(8, 5); rr = []
    for i in range(1, rings):
        t = math.pi * i / rings; ct, st = math.cos(t), math.sin(t)
        z = np.sign(ct) * abs(ct) ** (2 / n); s = abs(st) ** (2 / n)
        a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
        x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / n) * s; y = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / n) * s
        rr.append(np.c_[x, y, np.full(seg, z)])
    V, F = loft(rr)
    top = len(V); bot = top + 1
    V = np.r_[V, [[0, 0, 1], [0, 0, -1]]]
    F += [(top, (j + 1) % seg, j) for j in range(seg)]
    o = (rings - 2) * seg; F += [(bot, o + j, o + (j + 1) % seg) for j in range(seg)]
    V = V * np.asarray(r, float)
    if axes is not None: V = V @ np.asarray(axes, float).T
    return V + np.asarray(c, float), F


def frame_axes(d, up=(0, 0, 1)):
    """3x3 with column 2 = d (normalised), columns 0/1 square to it"""
    d = np.asarray(d, float); d /= np.linalg.norm(d); up = np.asarray(up, float)
    if abs(d @ up) > 0.95: up = np.array([1.0, 0, 0])
    x = np.cross(up, d); x /= np.linalg.norm(x); y = np.cross(d, x)
    return np.c_[x, y, d]


# ------------------------------------------------------------------ crisp lofted panels
# A profile is a closed polygon in normalised (u across, v up) coordinates, [-1, 1] each way. Points that are corners of the
# polygon stay corners along the whole loft, so they read as crisp feature lines (tank knee cut, fairing edge); the curved runs
# between them are sampled finely enough to shade smooth under the auto-smooth angle.
def arc_pts(p0, p1, bulge, n):
    """points from p0 to p1 (excluded) bowed out by bulge (fraction of the chord, + = left of travel)"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; nrm = np.array([-d[1], d[0]])
    return [p0 + d * t + nrm * bulge * 4 * t * (1 - t) for t in np.linspace(0, 1, n, endpoint=False)]


def profile(corners, bulges, n=4):
    """closed profile through corner points, each run bowed by its bulge"""
    out = []
    for i in range(len(corners)):
        out += arc_pts(corners[i], corners[(i + 1) % len(corners)], bulges[i], max(1, n_(n, 2)) if bulges[i] else 1)
    return np.array(out)


PROF = {
    # fuel tank / tail: narrow flat base, flank out to a crisp knee crease, tapered upper flank to a shoulder crease, crowned top
    'tank': ([(0.0, -1.0), (0.62, -1.0), (1.0, -0.15), (0.86, 0.55), (0.0, 1.0), (-0.86, 0.55), (-1.0, -0.15), (-0.62, -1.0)],
             [0.0, 0.04, 0.03, -0.10, -0.10, 0.03, 0.04, 0.0]),
    # fairing / side cover: flat-ish flanks with a sharp crease low and high, rounded nose top
    'fairing': ([(0.0, -1.0), (0.55, -0.95), (1.0, -0.35), (0.92, 0.45), (0.45, 0.95), (0.0, 1.0), (-0.45, 0.95), (-0.92, 0.45), (-1.0, -0.35),
                 (-0.55, -0.95)], [0.0, 0.02, 0.05, -0.06, -0.03, -0.03, -0.06, 0.05, 0.02, 0.0]),
    # seat: flat top with eased edges, straight sides
    'seat': ([(0.0, -1.0), (0.85, -1.0), (1.0, 0.2), (0.75, 0.92), (0.0, 1.0), (-0.75, 0.92), (-1.0, 0.2), (-0.85, -1.0)],
             [0.0, 0.0, -0.12, -0.04, -0.04, -0.12, 0.0, 0.0]),
    # boxy luggage / trike tub: slab sides, a crisp shoulder crease, slightly crowned lid
    'slab': ([(0.0, -1.0), (0.94, -1.0), (1.0, -0.85), (1.0, 0.55), (0.9, 0.9), (0.0, 1.0), (-0.9, 0.9), (-1.0, 0.55), (-1.0, -0.85),
              (-0.94, -1.0)], [0.0, 0.0, 0.0, 0.0, -0.03, -0.03, 0.0, 0.0, 0.0, 0.0]),
}


def crisp_loft(stations, prof='tank', n=None, cap=(True, True), dx=0.0, split=None):
    """stations: [(y, zc, half_width, half_below, half_above), ...] along y; interpolated smoothly (PCHIP).
    Returns a closed body whose profile corners run its whole length as crisp lines. dx shifts it across (x)."""
    S_ = np.asarray(sorted(stations), float)
    ys = np.linspace(S_[0, 0], S_[-1, 0], n or n_(max(8, int(abs(S_[-1, 0] - S_[0, 0]) / 0.03)), 6))
    ys = np.unique(np.r_[ys, S_[:, 0]])
    f = [pchip(list(zip(S_[:, 0], S_[:, k]))) for k in range(1, 5)]
    pr = profile(*PROF[prof]) if isinstance(prof, str) else np.asarray(prof, float)
    rings = []
    for y in ys:
        zc, hw, hb, ht = (float(g(y)) for g in f)
        u, v = pr[:, 0], pr[:, 1]
        z = zc + np.where(v < 0, v * hb, v * ht)
        rings.append(np.c_[dx + u * hw, np.full(len(pr), y), z])
    return loft(rings, cap0=cap[0], cap1=cap[1])


def arc_shell(cy, cz, R, a0, a1, hw, crown=0.025, skirt=0.06, thick=0.006, n=None, flare=0.0, x0=0.0):
    """fender over a wheel: a channel section (crown on top, crisp edges, skirts turned down) swept along an arc in the y-z plane
    round (cy, cz) at radius R from angle a0 to a1 (degrees, 0 = forward +y, 90 = up). flare widens the skirts outward."""
    n = n or n_(16, 8)
    sec = [(-hw - flare, -skirt), (-hw, 0.0), (-hw * 0.7, crown * 0.8), (-hw * 0.3, crown), (0.0, crown), (hw * 0.3, crown), (hw * 0.7, crown * 0.8),
           (hw, 0.0), (hw + flare, -skirt)]
    sec = np.array(sec); inner = sec + [0, -thick]; inner[[0, -1], 0] -= np.sign(inner[[0, -1], 0]) * thick * 0
    pol = np.r_[sec, inner[::-1]]
    rings = []
    for a in np.radians(np.linspace(a0, a1, n)):
        rad = np.array([math.cos(a), math.sin(a)])
        y = cy + rad[0] * (R + pol[:, 1]); z = cz + rad[1] * (R + pol[:, 1])
        rings.append(np.c_[x0 + pol[:, 0], y, z])
    return loft(rings, cap0=True, cap1=True)


# ------------------------------------------------------------------ wheels (local frame: axle along x, centre at the origin)
def tyre(R, w, rim_r, kind='street', seg=None):
    """kind: street (round crown, tread grooves), knobby (blocks), fat (square shoulders), car (trike rear)"""
    seg = seg or n_(36 if kind != 'knobby' else 28, 16); hw = w / 2; parts = []
    if kind == 'knobby':
        Rc = R - 0.022
        prof = [(rim_r + 0.004, -hw * 0.75), (rim_r + 0.03, -hw * 0.95), (Rc - 0.05, -hw), (Rc - 0.015, -hw * 0.85), (Rc, -hw * 0.45), (Rc + 0.004, 0),
                (Rc, hw * 0.45), (Rc - 0.015, hw * 0.85), (Rc - 0.05, hw), (rim_r + 0.03, hw * 0.95), (rim_r + 0.004, hw * 0.75)]
        parts.append(lathe(prof, seg, 'x'))
        nk = n_(22, 14); KV = []
        for k in range(nk):
            a = 2 * math.pi * k / nk; a2 = a + math.pi / nk
            KV.append(knob(a, 0.0, 0.048, hw * 0.55, 0.020, Rc))
            for sx in (-1, 1): KV.append(knob(a2, sx * hw * 0.62, 0.044, hw * 0.42, 0.018, Rc - 0.012, tilt=sx * 0.5))
        parts.append(merge(*KV))
    else:
        sq = {'street': 0.55, 'fat': 0.85, 'car': 0.9}[kind]
        prof = [(rim_r + 0.004, -hw * 0.82), (rim_r + 0.02, -hw * 0.97)]
        for t in np.linspace(-1, 1, n_(11, 7)):
            # crown: superellipse-ish section, flatter for fat / car tyres
            e = abs(t) ** (2 + 6 * sq); prof.append((R - (R - rim_r) * 0.42 * e - 0.004 * (1 - e), t * hw))
        prof += [(rim_r + 0.02, hw * 0.97), (rim_r + 0.004, hw * 0.82)]
        V, F = lathe(prof, seg, 'x'); parts.append((V, F))
        if Q >= 0.8:         # circumferential grooves (thin dark rings sunk a little)
            for gx in ((-hw * 0.32, hw * 0.32) if kind != 'street' else (0.0,)):
                parts.append(lathe([(R - 0.0045, gx - 0.004), (R - 0.0045, gx + 0.004), (R + 0.0005, gx + 0.004), (R + 0.0005, gx - 0.004)], seg, 'x'))
    return merge(*parts)


def knob(a, x, wa, wx, h, r0, tilt=0.0):
    ca, sa = math.cos(a), math.sin(a); t = np.array([0, -sa, ca]); n = np.array([0, ca, sa]); ax = np.array([1.0, 0, 0])
    pts = []
    for lev, sc in ((0.0, 1.0), (1.0, 0.8)):
        for dx, dt in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(n * (r0 + h * lev - 0.004 * (1 - lev)) + ax * (x + dx * wx / 2 * sc + tilt * h * lev * 0.6) + t * (dt * wa / 2 * sc))
    return np.array(pts), [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def rim_hoop(rim_r, w, depth=0.026, seg=None):
    """motorcycle rim: a channel hoop with raised flanges"""
    seg = seg or n_(36, 16); hw = w / 2
    prof = [(rim_r + 0.006, -hw), (rim_r + 0.010, -hw + 0.004), (rim_r - 0.002, -hw + 0.010), (rim_r - 0.004, -hw * 0.3), (rim_r - depth, -hw * 0.25),
            (rim_r - depth, hw * 0.25), (rim_r - 0.004, hw * 0.3), (rim_r - 0.002, hw - 0.010), (rim_r + 0.010, hw - 0.004), (rim_r + 0.006, hw)]
    return lathe(prof, seg, 'x')


def wire_wheel(rim_r, w, hub_w, n_spokes=36):
    """laced wheel: rim hoop, hub with two flanges, spokes crossing between flange and rim"""
    hub = lathe([(0.0, -hub_w / 2 - 0.01), (0.022, -hub_w / 2 - 0.01), (0.05, -hub_w / 2), (0.05, -hub_w / 2 + 0.008), (0.032, -hub_w / 2 + 0.012),
                 (0.032, hub_w / 2 - 0.012), (0.05, hub_w / 2 - 0.008), (0.05, hub_w / 2), (0.022, hub_w / 2 + 0.01), (0.0, hub_w / 2 + 0.01)], n_(16, 10), 'x')
    spokes = []
    ns = n_spokes if Q >= 0.8 else max(16, n_spokes // 2)
    for k in range(ns):
        side = 1 if k % 2 else -1; a = 2 * math.pi * k / ns; a_h = a + side * 0.55 * (1 if (k // 2) % 2 else -1)
        p0 = np.array([side * hub_w * 0.45, 0.046 * math.cos(a_h), 0.046 * math.sin(a_h)])
        p1 = np.array([side * w * 0.12, (rim_r - 0.022) * math.cos(a), (rim_r - 0.022) * math.sin(a)])
        spokes.append(G.tube([p0, p1], 0.0022, 4, False))
    return {'rim': [rim_hoop(rim_r, w)], 'hub': [hub], 'spokes': [merge(*spokes)]}


def cast_wheel(rim_r, w, n=5, split=True, hub_w=0.12, dish=0.0):
    """cast alloy: rim hoop, hub, n spokes (split Y spokes when split)"""
    hub = lathe([(0.0, -hub_w / 2), (0.045, -hub_w / 2), (0.06, -hub_w * 0.35), (0.06, hub_w * 0.35), (0.045, hub_w / 2), (0.0, hub_w / 2)], n_(18, 10), 'x')
    SP = []
    for k in range(n):
        for off in ((-0.10, 0.10) if split else (0.0,)):
            a = 2 * math.pi * k / n; ca = a + off * (1 if split else 0); cr = math.cos(ca), math.sin(ca)
            a0 = a; r0, r1 = 0.055, rim_r - 0.02
            tg0 = np.array([0, -math.sin(a0), math.cos(a0)]); tg1 = np.array([0, -cr[1], cr[0]])
            p0 = np.array([dish, r0 * math.cos(a0), r0 * math.sin(a0)]); p1 = np.array([0.0, r1 * cr[0], r1 * cr[1]])
            hw0, hw1 = (0.016, 0.010) if split else (0.024, 0.016); tk = 0.016
            pts = []
            for p, tg, hw in ((p0, tg0, hw0), (p1, tg1, hw1)):
                for sx in (-1, 1):
                    for st in (-1, 1): pts.append(p + np.array([sx * tk, 0, 0]) + tg * st * hw)
            Fb = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            SP.append((np.array(pts), Fb))
    return {'rim': [rim_hoop(rim_r, w, 0.02)], 'hub': [hub], 'spokes': [merge(*SP)]}


def dish_wheel(rim_r, w, side=1):
    """car-type wheel for the trike rear: deep chrome dish, five lug nuts, centre cap. side = +1 outer face to +x"""
    hw = w / 2; seg = n_(32, 16)
    barrel = lathe([(rim_r + 0.012, -hw), (rim_r - 0.002, -hw + 0.012), (rim_r - 0.01, -hw * 0.5), (rim_r - 0.01, hw * 0.5), (rim_r - 0.002, hw - 0.012),
                    (rim_r + 0.012, hw)], seg, 'x')
    face = lathe([(rim_r - 0.004, hw - 0.012), (rim_r - 0.03, hw - 0.03), (rim_r * 0.62, hw * 0.10), (rim_r * 0.42, hw * 0.05), (rim_r * 0.3, hw * 0.35),
                  (0.06, hw * 0.4), (0.0, hw * 0.42)], seg, 'x')
    lugs = []
    for k in range(5):
        a = 2 * math.pi * k / 5; c = np.array([hw * 0.38, 0.065 * math.cos(a), 0.065 * math.sin(a)])
        lugs.append(cyl(c - [0.008, 0, 0], c + [0.014, 0, 0], 0.011, 6))
    cap = lathe([(0.0, hw * 0.5), (0.032, hw * 0.49), (0.04, hw * 0.43)], n_(14, 8), 'x')
    out = {'rim': [barrel, face], 'hub': [merge(*lugs), cap]}
    if side < 0:
        for k in out: out[k] = [(np.asarray(V) * [-1, 1, 1], [tuple(reversed(f)) for f in F]) for V, F in out[k]]
    return out


def disc(r, x, carrier=0.06, th=0.005, holes=True):
    """floating brake disc at axle offset x: wavy-free plain disc with a drilled look (dark dimples), carrier and bolts"""
    seg = n_(32, 16)
    d = lathe([(carrier, x - th / 2), (r, x - th / 2), (r, x + th / 2), (carrier, x + th / 2)], seg, 'x')
    c = lathe([(0.03, x - 0.006), (carrier + 0.006, x - 0.006), (carrier + 0.006, x + 0.006), (0.03, x + 0.006)], n_(16, 8), 'x')
    bolts = []
    if Q >= 0.8:
        for k in range(6):
            a = 2 * math.pi * k / 6; p = np.array([x, carrier * math.cos(a), carrier * math.sin(a)])
            bolts.append(cyl(p - [0.007, 0, 0], p + [0.007, 0, 0], 0.006, 6))
    return d, merge(c, *bolts) if bolts else c


def caliper(r, x, ang, size=(0.04, 0.07, 0.05)):
    """brake caliper astride the disc rim at angle ang (radians, 0 = forward)"""
    p = np.array([x, (r - 0.02) * math.cos(ang), (r - 0.02) * math.sin(ang)])
    V, F = cbox((0, 0, 0), size, 0.006)
    R = frame_axes([0, -math.sin(ang), math.cos(ang)], up=(1, 0, 0))
    return V @ R.T + p, F


# ------------------------------------------------------------------ forks, lamps, small parts
def fork_leg(top, bot, r_up, r_lo, split=0.5, seg=None):
    """telescopic fork leg: upper tube top..split, lower slider split..bot (+ axle boss). Returns (upper, lower)"""
    top, bot = np.asarray(top, float), np.asarray(bot, float); m = top + (bot - top) * split
    up = cyl(top, m + (bot - top) * 0.05, r_up, seg or n_(14, 8))
    lo = tube([m, m + (bot - m) * 0.1, bot + (bot - top) / np.linalg.norm(bot - top) * 0.03], [r_lo * 0.92, r_lo, r_lo], seg or n_(14, 8))
    return up, lo


def finned_cylinder(base, d, length, r0, r1, n_fins=8, fin_t=0.012, fin_over=0.022):
    """air-cooled cylinder: barrel with n fins along direction d from base"""
    base = np.asarray(base, float); d = np.asarray(d, float); d /= np.linalg.norm(d); R = frame_axes(d)
    barrel = lathe([(0.0, 0.0), (r0 * 0.8, 0.0), (r0 * 0.8, length), (0.0, length)], n_(18, 10), 'z')
    fins = []
    for k in range(n_fins):
        z = length * (0.08 + 0.84 * k / max(1, n_fins - 1)); rr = r0 + (r1 - r0) * k / max(1, n_fins - 1) + fin_over
        fins.append(lathe([(r0 * 0.8, z - fin_t / 2), (rr, z - fin_t / 2 + 0.002), (rr, z + fin_t / 2 - 0.002), (r0 * 0.8, z + fin_t / 2)], n_(20, 10), 'z'))
    f = lambda VF: (np.asarray(VF[0]) @ R.T + base, VF[1])
    return f(barrel), f(merge(*fins))


def mirror(stem0, stem1, w=0.11, h=0.06):
    """round-cornered mirror head on a stem; returns (stem, back, glass) - glass faces back (-y)"""
    stem = tube([stem0, stem1], 0.006, n_(6, 5))
    c = np.asarray(stem1, float) + [0, 0, h * 0.4]
    back = G.rbox(c, (w, 0.03, h), 0.02, n_(4, 3))
    gl = G.rbox(np.asarray(c) + [0, -0.016, 0], (w * 0.86, 0.004, h * 0.8), 0.016, n_(3, 2))
    return stem, back, gl


def grip(a, b):
    return tube([a, b], [0.017, 0.019, 0.019, 0.017], n_(10, 6))


# ------------------------------------------------------------------ rider
def two_bone(a, c, la, lb, hint):
    """joint position between a and c for limbs of length la, lb, bending toward hint"""
    a, c, hint = np.asarray(a, float), np.asarray(c, float), np.asarray(hint, float)
    d = c - a; L = np.linalg.norm(d); dn = d / L
    if L >= la + lb - 1e-4: return a + dn * la * L / (la + lb)
    x = (la * la - lb * lb + L * L) / (2 * L); h = math.sqrt(max(0.0, la * la - x * x))
    hn = hint - dn * (hint @ dn); hn /= np.linalg.norm(hn)
    return a + dn * x + hn * h


def rider(pose, q=1.0):
    """Riding figure: one-piece suit with armour panels, gloves, boots and a full-face helmet with a tinted visor.
    pose: hip, knee(hint), foot, shoulder, hand (right side, x > 0; mirrored), head (centreline). Returns {part: [VF]} keyed
    suit / armour / boots / helmet / visor."""
    P_ = {k: np.asarray(v, float) for k, v in pose.items()}
    out = {'suit': [], 'armour': [], 'boots': [], 'helmet': [], 'visor': [], 'trim': []}
    hc = P_['hip'] * [0, 1, 1]; sc = P_['shoulder'] * [0, 1, 1]; spine = sc - hc; up = spine / np.linalg.norm(spine)
    fwd = np.array([0, 1.0, 0]); fwd = fwd - up * (fwd @ up); fwd /= np.linalg.norm(fwd); side = np.cross(fwd, up)
    sw = max(P_['shoulder'][0], 0.17); hw = max(P_['hip'][0], 0.12)
    # torso: elliptical sections from pelvis to chest (loft), broad chest, narrower waist
    secs = [(-0.10, hw + 0.03, 0.11), (0.0, hw + 0.045, 0.125), (0.25, hw * 0.95, 0.11), (0.55, sw * 0.88, 0.115), (0.82, sw + 0.01, 0.125),
            (1.0, sw * 0.92, 0.11), (1.08, sw * 0.55, 0.08)]
    ax = np.c_[side, fwd, up]; a = np.linspace(0, 2 * math.pi, n_(18, 10), endpoint=False); rings = []
    L = np.linalg.norm(spine)
    for t, rx, ry in secs:
        c = hc + spine * t - fwd * 0.01 * (t > 0.5)
        rings.append(c + (np.c_[rx * np.cos(a), ry * np.sin(a), np.zeros_like(a)]) @ ax.T)
    out['suit'].append(loft(rings, True, True))
    # back protector (armour) and a chest stripe each side
    out['armour'].append(ellip(hc + spine * 0.62 - fwd * 0.1, (sw * 0.6, 0.04, L * 0.3), axes=ax, n=3.0))
    for s in (1, -1):
        out['armour'].append(ellip(hc + spine * 0.68 + side * s * sw * 0.6 + fwd * 0.1, (0.03, 0.025, L * 0.26), axes=ax))
    # neck
    head = P_['head']
    out['suit'].append(tube([sc + up * 0.06, head - [0, 0, 0.1]], [0.06, 0.055], n_(12, 8)))
    for s in (1, -1):
        m = np.array([s, 1, 1.0])
        S, H, K, F, Hp = P_['shoulder'] * m, P_['hand'] * m, P_['knee'] * m, P_['foot'] * m, P_['hip'] * m
        E = two_bone(S, H, 0.30, 0.29, np.array([s * 0.6, -0.4, -1.0]))
        out['armour'].append(ellip(S + [s * 0.015, 0, 0.012], (0.085, 0.09, 0.08)))                       # shoulder pad
        out['suit'].append(tube([S, S + (E - S) * 0.5, E], [0.07, 0.064, 0.052], n_(12, 8)))
        out['armour'].append(ellip(E, (0.05, 0.05, 0.05)))                                                # elbow pad
        dh = (H - E) / np.linalg.norm(H - E)
        out['suit'].append(tube([E, E + (H - E) * 0.5, H - dh * 0.06], [0.052, 0.05, 0.04], n_(12, 8)))
        out['boots'].append(tube([H - dh * 0.085, H - dh * 0.035], [0.046, 0.05], n_(10, 6)))              # glove cuff
        out['boots'].append(ellip(H, (0.042, 0.055, 0.046), n=2.4))                                         # fist round the grip
        # leg: knee placed between hip and foot (thigh 0.44, shin 0.44), bent toward the knee hint
        Kj = two_bone(Hp, F + [0, -0.01, 0.1], 0.44, 0.43, K - (Hp + F) / 2)
        out['suit'].append(tube([Hp, Hp + (Kj - Hp) * 0.45, Kj], [0.095, 0.09, 0.066], n_(14, 8)))
        out['armour'].append(ellip(Kj + (Kj - Hp) / np.linalg.norm(Kj - Hp) * 0.012 + [0, 0.03, 0.006], (0.064, 0.066, 0.07)))   # knee armour
        A = F + [0, -0.01, 0.1]
        out['suit'].append(tube([Kj, Kj + (A - Kj) * 0.35, A + [0, 0, 0.06]], [0.064, 0.066, 0.05], n_(12, 8)))
        out['boots'].append(tube([A + [0, 0, 0.09], A - [0, 0, 0.03]], [0.058, 0.06], n_(12, 8)))
        out['boots'].append(ellip(F + [0, 0.05, 0.035], (0.056, 0.13, 0.052), n=2.6))
        out['trim'].append(cbox(F + [0, 0.05, -0.006], (0.1, 0.25, 0.022), 0.006))                        # sole
    # helmet: shell, chin bar, visor (glass), a small spoiler
    out['helmet'].append(ellip(head, (0.148, 0.168, 0.152), seg=n_(26, 14), rings=n_(14, 8)))
    out['helmet'].append(ellip(head + [0, 0.112, -0.088], (0.11, 0.065, 0.05), n=2.4))
    out['visor'].append(ellip(head + [0, 0.072, 0.004], (0.134, 0.108, 0.062), seg=n_(22, 12), n=2.5))
    out['trim'].append(cbox(head + [0, -0.12, 0.10], (0.12, 0.05, 0.02), 0.008))
    return out
