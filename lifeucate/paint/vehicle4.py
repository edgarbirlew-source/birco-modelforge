"""Lifeucate pickup and hatchback, v4: built part by part with plain colours (no image stickers).

Edgar rejected v3 (2026-12-17): "Stickers over a solid model. Not good." v4 follows the method of the cars he approved
in ModelForge (Fifties Cruiser, School Bus, Groovy Van): one clean body skin with the cabin rising out of the shoulder,
and every other piece (glass and its rubber seals, lamps, grille, bumpers, flares, mirrors, handles, door shut lines,
wheels) modelled as its own part with its own material colour. Shapes and sizes are read off Grokbot's approved
four-view drawings (refs/<id>-views.png, measured into dims/<id>.json).

World: Y up, +Z = front, +X = the vehicle's left, 1 unit = 1 m, origin on the ground at the middle of the wheelbase.

Run: python3 vehicle4.py <pickup|hatchback> <out.glb>
"""
import json
import os
import sys

import numpy as np

from carkit import Car, lathe, loft, mirror_x, orient, pchip, resample, roundpoly, rrect, slab, _unit

HERE = os.path.dirname(os.path.abspath(__file__))

MAT = {
    'glass': dict(rgb=(40, 52, 62), rough=0.1, metal=0.1),
    'rubber_seal': dict(rgb=(28, 30, 32), rough=0.8),
    'rubber_trim': dict(rgb=(38, 40, 43), rough=0.7),
    'trim_dark': dict(rgb=(45, 47, 50), rough=0.6),
    'chrome_trim': dict(rgb=(190, 192, 195), metal=0.6, rough=0.35),
    'lamp_head': dict(rgb=(250, 245, 225), rough=0.2, glow=0.35),
    'lamp_amber': dict(rgb=(255, 150, 30), rough=0.3, glow=0.3),
    'lamp_red': dict(rgb=(210, 30, 25), rough=0.3, glow=0.3),
    'rubber_tyre': dict(rgb=(32, 32, 34), rough=0.95),
    'satin_wheel': dict(rgb=(195, 195, 198), metal=0.4, rough=0.4),
    'rubber_liner': dict(rgb=(22, 22, 24), rough=0.9),
    'rubber_bedliner': dict(rgb=(40, 40, 42), rough=0.9),
}
COLOURS = {
    'pickup': dict(body=(62, 108, 132), lower=(196, 176, 152)),
    'hatchback': dict(body=(240, 118, 78), lower=(226, 182, 142)),
}


# ------------------------------------------------------------------ shape helpers

def section(x0, x1, b, t, rt, rb, crown=0.0, k=3, nt=6, ns=4, nb=6, kb=None):
    """Ring of a body section in the XY plane: x from x0 to x1, y from b to t, top corners rt, bottom corners rb.
    The point count is fixed by (k, nt, ns, nb) so rings from different stations line up."""
    hw = (x1 - x0) / 2
    cx = (x1 + x0) / 2
    h = t - b
    rt = max(0.004, min(rt, hw * 0.95, h * 0.6))
    rb = max(0.004, min(rb, hw * 0.95, h - rt - 0.002))
    pts = []

    kb = k if kb is None else kb

    def arc(c, r, a0, k=k):
        for s in np.linspace(0, 90, k + 1):
            a = np.radians(a0 + s)
            pts.append((c[0] + r * np.cos(a), c[1] + r * np.sin(a)))

    def line(p0, p1, n):
        for q in np.linspace(0, 1, n + 1)[1:-1]:
            pts.append((p0[0] + q * (p1[0] - p0[0]), p0[1] + q * (p1[1] - p0[1])))

    arc((cx + hw - rt, t - rt), rt, 0)
    line((cx + hw - rt, t), (cx - hw + rt, t), nt)
    arc((cx - hw + rt, t - rt), rt, 90)
    line((cx - hw, t - rt), (cx - hw, b + rb), ns)
    arc((cx - hw + rb, b + rb), rb, 180, kb)
    line((cx - hw + rb, b), (cx + hw - rb, b), nb)
    arc((cx + hw - rb, b + rb), rb, 270, kb)
    line((cx + hw, b + rb), (cx + hw, t - rt), ns)
    P = np.array(pts)
    if crown:
        up = P[:, 1] > t - rt - 1e-9
        P[up, 1] += crown * np.clip(1 - ((P[up, 0] - cx) / hw) ** 2, 0, 1)
    return P


def round_in(d, R):
    """How far a corner of radius R pulls a surface in at distance d from the end (0 beyond R)."""
    d = np.clip(R - d, 0, R)
    return R - np.sqrt(np.maximum(R * R - d * d, 0))


def stations(z0, z1, ends, arches, ra, step=0.17, n_end=5, n_arch=11):
    zs = [z0, z1]
    for L, a, s in ((ends[0], z0, 1), (ends[1], z1, -1)):
        for i in range(1, n_end + 1):
            zs.append(a + s * L * (1 - np.cos(np.pi / 2 * i / n_end)))
    for az in arches:
        for phi in np.linspace(0, np.pi, n_arch):
            zs.append(az + ra * np.cos(phi))
        zs += [az - ra - 0.004, az + ra + 0.004]
    zs = np.unique(np.round([z for z in zs if z0 <= z <= z1], 5))
    out = [zs[0]]
    for z in zs[1:]:
        n = int(np.ceil((z - out[-1]) / step))
        out += list(out[-1] + (z - out[-1]) * np.arange(1, n + 1) / n)
    return np.array(out)


def arch_bottom(z, arches, ra, ay, clear):
    b = np.full_like(np.asarray(z, float), clear)
    for az in arches:
        dz = z - az
        inside = np.abs(dz) < ra
        b = np.where(inside, np.maximum(b, ay + np.sqrt(np.maximum(ra * ra - dz * dz, 0))), b)
    return b


def xy_ring_at(P2, z):
    return np.stack([P2[:, 0], P2[:, 1], np.full(len(P2), z)], 1)


def offset2d(P, d):
    """Offset a convex counter-clockwise polygon outward by d (mitred corners)."""
    P = np.asarray(P, float)
    n = len(P)
    lines = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        e = _unit(b - a)
        nrm = np.array([e[1], -e[0]])
        lines.append((a + nrm * d, e))
    out = []
    for i in range(n):
        (p0, e0), (p1, e1) = lines[i - 1], lines[i]
        A = np.array([e0, -e1]).T
        if abs(np.linalg.det(A)) < 1e-9:
            out.append(p1)
            continue
        s = np.linalg.solve(A, p1 - p0)
        out.append(p0 + e0 * s[0])
    return np.array(out)


def ccw(P):
    P = np.asarray(P, float)
    a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1]


def abox(c, size, r=0.01, rc=None, ax='y', maxlen=0.6):
    """Rounded box. ax names the axis whose edges are rounded by r; the other two carry plan corners rc.
    ax='z': a plate facing front/back (rounded outline in XY); ax='x': a plate facing the side (outline in ZY)."""
    sx, sy, sz = size
    if ax == 'y':
        V, F = slab((0, 0, 0), (sx, sy, sz), r, rc, maxlen=maxlen)
    elif ax == 'z':
        V, F = slab((0, 0, 0), (sx, sz, sy), r, rc, maxlen=maxlen)
        V = V[:, [0, 2, 1]]
    else:
        V, F = slab((0, 0, 0), (sz, sx, sy), r, rc, maxlen=maxlen)
        V = V[:, [1, 2, 0]]
    F = orient(V, F)
    return V + np.asarray(c, float), F


def cyl(c, radius, length, seg=20, ax='z', bevel=0.0):
    """Closed cylinder (optional bevelled front) along an axis, centred at c."""
    h = length / 2
    b = min(bevel, radius * 0.5, h)
    prof = [(0.0, -h), (radius, -h), (radius, h - b)]
    if b:
        prof.append((radius - b * 0.6, h - b * 0.2))
    prof += [(radius - b, h), (0.0, h)] if b else [(radius, h), (0.0, h)]
    V, F = lathe(prof, seg)
    if ax == 'z':
        V = V[:, [1, 2, 0]]
    elif ax == 'y':
        V = V[:, [2, 0, 1]]
    F = orient(V, F)
    return V + np.asarray(c, float), F


def merge(*parts):
    Vs, Fs, n = [], [], 0
    for V, F in parts:
        Vs.append(V)
        Fs.append(F + n)
        n += len(V)
    return np.concatenate(Vs), np.concatenate(Fs)


def mirror(VF):
    return mirror_x(*VF)


def ray_z(VF, x, y, z_from, direction=-1):
    """Where a ray along Z from (x, y, z_from) first meets the mesh (for sitting a part on a curved surface)."""
    V, F = VF
    o = np.array([x, y, z_from], float)
    d = np.array([0, 0, direction], float)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - a
    u = np.einsum('ij,ij->i', s, p) * inv
    q = np.cross(s, e1)
    v = (q @ d) * inv
    t = np.einsum('ij,ij->i', e2, q) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    return z_from + direction * t[hit].min() if hit.any() else None


# ------------------------------------------------------------------ wheels

def wheel(r, tw, seg=20):
    """Tyre and rim at the origin, axle along X, outer face toward +X. Returns (tyre, rim, dark) parts."""
    h = tw / 2
    rr = r * 0.62
    tyre = lathe([(rr, -h + 0.02), (r - 0.06, -h), (r - 0.02, -h + 0.025), (r, -h + 0.07), (r, h - 0.07),
                  (r - 0.02, h - 0.025), (r - 0.06, h), (rr, h - 0.02)], seg, closed=True)
    xo = h - 0.035
    rim = lathe([(0.0, xo + 0.01), (rr * 0.30, xo + 0.01), (rr * 0.36, xo - 0.01), (rr * 0.80, xo - 0.025),
                 (rr * 0.92, xo - 0.005), (rr * 1.02, xo - 0.005), (rr * 1.02, -h + 0.05), (0.0, -h + 0.05)], seg)
    holes = []
    for i in range(5):
        a = 2 * np.pi * i / 5
        holes.append(cyl((xo - 0.012, rr * 0.60 * np.sin(a), rr * 0.60 * np.cos(a)), rr * 0.10, 0.03, 6, ax='x'))
    hub = cyl((xo + 0.012, 0, 0), rr * 0.16, 0.03, 10, ax='x')
    return tyre, rim, merge(*holes, hub)


def put_wheels(car, spec, z0):
    r, tw, track, ay = spec['r'], spec['tw'], spec['track'], spec['ay']
    tyre, rim, dark = wheel(r, tw)
    for name, side, az in (('wheel_fl', 1, spec['axles'][0]), ('wheel_fr', -1, spec['axles'][0]),
                           ('wheel_rl', 1, spec['axles'][1]), ('wheel_rr', -1, spec['axles'][1])):
        t = np.array([side * track / 2, ay, az - z0])
        car.node(name, t)
        for mat, VF in (('rubber_tyre', tyre), ('satin_wheel', rim), ('rubber_seal', dark)):
            V, F = VF
            if side < 0:
                V, F = mirror_x(V, F)
            car.add(name, mat, (V + t, F), smooth=50)


# ------------------------------------------------------------------ cabins and glass

class Cabin:
    """Greenhouse: rings along Y. Sides lean in (half-width w(y) linear), windscreen and back glass are planes."""

    def __init__(self, y0, roof, w, zf, zr, Rf, rc, nx=4, nz=6, k=3):
        self.y0, self.roof, self.w, self.zf, self.zr, self.Rf, self.rc = y0, roof, w, zf, zr, Rf, rc
        self.nx, self.nz, self.k = nx, nz, k

    def ring(self, y, d=0.0):
        hx = self.w(y) - d
        z1, z0 = self.zf(y) - d, self.zr(y) + d
        P = rrect(hx, (z1 - z0) / 2, max(self.rc - d, 0.03), self.k, 0, (z1 + z0) / 2, self.nx, self.nz)
        return np.stack([P[:, 0], np.full(len(P), y), P[:, 1]], 1)

    def mesh(self):
        ys = list(np.arange(self.y0, self.roof - self.Rf, 0.18)) + [self.roof - self.Rf]
        rings = [self.ring(y) for y in ys]
        yt = self.roof - self.Rf
        for a in np.radians([30, 60, 90]):
            d = self.Rf * (1 - np.cos(a))
            R = self.ring(yt, d)
            R[:, 1] = yt + self.Rf * np.sin(a)
            rings.append(R)
        return loft(rings, cap0=True, cap1=True, inset=3)


def glass_on(poly2, to3, nrm, mat_t=(-0.03, 0.012), seal=0.035, seal_t=(-0.03, 0.006), r=0.035):
    """Window: glass outline (2D, convex) mapped onto a body plane by to3, with a rubber seal border round it."""
    P = ccw(roundpoly(ccw(poly2), r, 3))
    S = ccw(roundpoly(ccw(offset2d(ccw(poly2), seal)), r + seal, 3))
    P = resample(P, 0.32)
    S = resample(S, 0.32)
    g = loft([to3(P) + nrm * mat_t[0], to3(P) + nrm * mat_t[1]], inset=1)
    s = loft([to3(S) + nrm * seal_t[0], to3(S) + nrm * seal_t[1]], inset=1)
    return g, s


# ------------------------------------------------------------------ the pickup

def pickup():
    S = dict(L=5.3, W=2.269, r=0.466, tw=0.406, track=1.884, axles=(1.744, -1.598), ay=0.459, clear=0.42)
    W2 = S['W'] / 2
    ra = S['r'] + 0.10
    arches = S['axles']
    z0 = (arches[0] + arches[1]) / 2
    car = Car('lifeucate_pickup_v4')
    car.node('body')
    parts = []  # (mat, VF)

    # lower body of cab and hood: one skin, z from the cab back (-0.76) to the nose (2.55)
    top = pchip([-0.76, 0.2, 1.3, 1.55, 2.0, 2.55], [1.56, 1.562, 1.568, 1.578, 1.54, 1.47])
    zA, zB = -0.76, 2.55
    zs = stations(zA, zB, (0.10, 0.22), [arches[0]], ra)
    rings = []
    for z in zs:
        dr, df = z - zA, zB - z
        inset = round_in(dr, 0.06) + round_in(df, 0.16)
        t = top(z) - round_in(df, 0.14) - round_in(dr, 0.03)
        b = arch_bottom(z, [arches[0]], ra, S['ay'], S['clear']) + round_in(df, 0.08) + round_in(dr, 0.02)
        P = section(-W2 + inset, W2 - inset, b, t, 0.16, 0.04, crown=0.02, nt=6, ns=3, nb=4, kb=1)
        rings.append(xy_ring_at(P, z))
    body = loft(rings, inset=3)

    def body_mat(cen, n):
        return np.where(n[:, 1] < -0.55, 'rubber_liner', 'paint_body')
    parts.append((body_mat, body))

    # cabin (greenhouse) rising out of the shoulder
    cab = Cabin(1.42, 2.20, w=lambda y: 0.96 - 0.36 * (y - 1.6), zf=lambda y: 1.27 - 0.98 * (y - 1.69),
                zr=lambda y: -0.735 + 0.10 * (y - 1.42), Rf=0.10, rc=0.12)
    parts.append(('paint_body', cab.mesh()))

    # side windows (both sides), windscreen, back glass
    g_side = 0.36
    n_left = _unit(np.array([1.0, g_side, 0.0]))

    def side_to3(sgn):
        return lambda P: np.stack([sgn * (cab.w(P[:, 1])), P[:, 1], P[:, 0]], 1)
    yb, yt = 1.62, 2.06
    front_win = [(0.22, yb), (0.93, yb), (0.93 - 0.98 * (yt - yb) * 0.92, yt), (0.22, yt)]
    rear_win = [(-0.50, yb), (-0.03, yb), (-0.03, yt), (-0.50, yt)]
    for sgn in (1, -1):
        nrm = n_left * np.array([sgn, 1, 1])
        for poly in (front_win, rear_win):
            P = np.array(poly)
            if sgn < 0:
                P = P[::-1]
            g, s = glass_on(P, side_to3(sgn), nrm)
            parts += [('glass', g), ('rubber_seal', s)]
    nf = _unit(np.array([0.0, 0.98, 1.0]))
    wy = np.array([1.60, 1.60, 2.08, 2.08])
    wx = np.array([cab.w(1.60) - 0.15, -(cab.w(1.60) - 0.15), -(cab.w(2.08) - 0.14), cab.w(2.08) - 0.14])
    to3f = lambda P: np.stack([P[:, 0], P[:, 1], cab.zf(P[:, 1])], 1)
    g, s = glass_on(np.stack([wx, wy], 1), to3f, nf, r=0.06)
    parts += [('glass', g), ('rubber_seal', s)]
    nb_ = _unit(np.array([0.0, 0.10, -1.0]))
    to3b = lambda P: np.stack([P[:, 0], P[:, 1], cab.zr(P[:, 1])], 1)
    by = np.array([1.68, 1.68, 2.04, 2.04])
    bx = np.array([0.62, -0.62, -0.60, 0.60])
    g, s = glass_on(np.stack([bx, by], 1), to3b, nb_, r=0.05)
    parts += [('glass', g), ('rubber_seal', s)]
    # third brake light on the cab back, above the glass
    parts.append(('lamp_red', abox((0, 2.13, cab.zr(2.13) - 0.01), (0.30, 0.04, 0.04), 0.01, 0.015, ax='z')))

    # bed: two side walls over the rear arch, front bulkhead, floor, rear corner posts, tailgate
    zb0, zb1 = -2.57, -0.785
    rail = 1.60
    bz = stations(zb0, zb1, (0.06, 0.03), [arches[1]], ra, step=0.22, n_end=2)
    for sgn in (1, -1):
        wr = []
        for z in bz:
            dr, df = z - zb0, zb1 - z
            inset = round_in(dr, 0.05) + round_in(df, 0.03)
            b = arch_bottom(z, [arches[1]], ra, S['ay'], S['clear'])
            x1 = W2 - inset
            P = section(x1 - 0.075, x1, b, rail - round_in(df, 0.02), 0.03, 0.02, k=1, nt=1, ns=3, nb=1)
            if sgn < 0:
                P[:, 0] *= -1
            wr.append(xy_ring_at(P, z))
        wall = loft(wr, inset=2)

        def wall_mat(cen, n, sgn=sgn):
            inner = (n[:, 0] * sgn < -0.5) & (np.abs(cen[:, 0]) < W2 - 0.04)
            return np.where(n[:, 1] < -0.55, 'rubber_liner', np.where(inner, 'rubber_bedliner', 'paint_body'))
        parts.append((wall_mat, wall))
    parts.append(('paint_body', abox((0, 1.31, -0.82), (S['W'] - 0.16, 0.58, 0.07), 0.025, 0.02)))
    parts.append(('rubber_bedliner', abox((0, 1.05, -1.68), (S['W'] - 0.14, 0.06, 1.74), 0.01, 0.01)))
    for sgn in (1, -1):
        post = abox((sgn * (W2 - 0.11), 1.19, -2.505), (0.22, 0.80, 0.13), 0.025, 0.04)
        parts.append(('paint_body', post))
    gate = abox((0, 1.21, -2.53), (1.78, 0.70, 0.08), 0.025, 0.03, ax='y')
    parts.append(('paint_body', gate))
    parts.append(('trim_dark', abox((0, 1.43, -2.575), (0.28, 0.07, 0.02), 0.008, 0.02, ax='z')))
    parts.append(('rubber_trim', abox((0, 0.90, -2.40), (S['W'] - 0.10, 0.10, 0.30), 0.01, 0.02)))

    # beige: rear flares, rocker between the arches, bumpers
    flare = arch_flare(arches[1], S['ay'], ra + 0.035, W2 + 0.01, 0.085, 0.07)
    parts += [('paint_lower', flare), ('paint_lower', mirror(flare))]
    fflare = arch_flare(arches[0], S['ay'], ra + 0.03, W2 + 0.005, 0.07, 0.05, a0=8, a1=172)
    parts += [('paint_lower', fflare), ('paint_lower', mirror(fflare))]
    rock_z0, rock_z1 = arches[1] + ra + 0.05, arches[0] - ra - 0.04
    for sgn in (1, -1):
        parts.append(('paint_lower', abox((sgn * (W2 + 0.005), 0.62, (rock_z0 + rock_z1) / 2),
                                          (0.06, 0.36, rock_z1 - rock_z0), 0.02, 0.03, ax='x')))
    fb = abox((0, 0.63, 2.53), (2.16, 0.50, 0.26), 0.06, 0.10)
    parts.append(('paint_lower', fb))
    parts.append(('rubber_trim', abox((0, 0.58, 2.66), (1.00, 0.14, 0.03), 0.01, 0.03, ax='z')))
    parts.append(('rubber_trim', abox((0, 0.58, 2.655), (0.30, 0.10, 0.03), 0.01, 0.02, ax='z')))
    rb = abox((0, 0.68, -2.57), (2.30, 0.32, 0.20), 0.05, 0.08)
    parts.append(('paint_lower', rb))
    parts.append(('rubber_trim', abox((0, 0.70, -2.675), (0.50, 0.12, 0.02), 0.01, 0.02, ax='z')))
    parts.append(('rubber_liner', abox((0, 0.46, 0.0), (1.6, 0.14, 4.6), 0.02, 0.05, maxlen=1.0)))

    # grille: beige surround, dark slots, a chrome bar
    parts.append(('paint_lower', abox((0, 1.10, 2.565), (1.16, 0.44, 0.06), 0.02, 0.04, ax='z')))
    for yy in (1.20, 1.10, 1.00):
        parts.append(('rubber_trim', abox((0, yy, 2.592), (1.02, 0.065, 0.02), 0.006, 0.015, ax='z')))
    parts.append(('chrome_trim', abox((0, 1.15, 2.598), (1.04, 0.022, 0.02), 0.006, 0.01, ax='z')))

    # headlights with amber corner, tail lamps on the posts (lamp nodes)
    for sgn, name in ((1, 'lamp_front_l'), (-1, 'lamp_front_r')):
        c = np.array([sgn * 0.80, 1.155, 2.55])
        car.node(name, c)
        car.add(name, 'lamp_head', abox(c + [sgn * -0.03, 0, 0.02], (0.30, 0.22, 0.05), 0.015, 0.04, ax='z'))
        car.add(name, 'lamp_amber', abox(c + [sgn * 0.165, 0, 0.0], (0.10, 0.22, 0.06), 0.015, 0.03, ax='z'))
        parts.append(('rubber_seal', abox(c + [0, 0, -0.005], (0.44, 0.27, 0.05), 0.01, 0.05, ax='z')))
    for sgn, name in ((1, 'lamp_rear_l'), (-1, 'lamp_rear_r')):
        c = np.array([sgn * (W2 - 0.11), 1.21, -2.575])
        car.node(name, c)
        car.add(name, 'lamp_red', abox(c, (0.16, 0.40, 0.04), 0.012, 0.03, ax='z'))
        car.add(name, 'lamp_amber', abox(c + [0, -0.235, 0], (0.16, 0.06, 0.036), 0.01, 0.02, ax='z'))

    # side details: door shut lines, handles, mirrors, side marker, step-side fuel flap
    xs = W2 + 0.002
    for zz in (1.17, 0.07, -0.73):
        y0_ = 0.56 if zz > 0.5 else 0.60
        parts.append(('rubber_seal', side_strip(xs, zz, y0_, 1.54, 0.012)))
    parts.append(('rubber_seal', side_hstrip(xs, 0.60, -0.73, 1.17, 0.012)))
    for zz in (0.17, -0.65):
        parts.append(('trim_dark', side_plate(xs + 0.008, zz, 1.40, 0.16, 0.04, 0.016)))
    parts.append(('lamp_amber', side_plate(xs + 0.006, 2.42, 1.27, 0.05, 0.05, 0.012)))
    mir = mirror_part(cab.w(1.62), 1.62, cab.zf(1.62) - 0.16, 0.30, 0.22, 0.10)
    parts += [('trim_dark', mir), ('trim_dark', mirror(mir))]
    # wipers
    for xw in (0.30, -0.40):
        parts.append(('trim_dark', abox((xw, 1.62, cab.zf(1.62) + 0.035), (0.62, 0.025, 0.025), 0.008, 0.01)))

    # inner arch liners hide the see-through under the arches
    for az in arches:
        for sgn in (1, -1):
            xi = sgn * (S['track'] / 2 - S['tw'] / 2 - 0.06)
            parts.append(('rubber_liner', abox((xi, S['ay'] + ra * 0.45, az), (0.03, ra * 0.95, 2 * ra * 0.92), 0.01, 0.12, ax='x')))

    # left-side-only detail mirrored: symmetric parts above built for +X, add their mirrors
    sym = []
    for mat, VF in parts:
        sym.append((mat, VF))
    return car, sym, S, z0


def arch_flare(az, ay, R, x_out, depth, width, a0=6, a1=174, n=14):
    """A flare running round a wheel arch: a rounded section swept along the arch (left side, +X)."""
    rings = []
    for a in np.radians(np.linspace(a0, a1, n)):
        c = np.array([az + R * np.cos(a), ay + R * np.sin(a)])
        u = np.array([np.cos(a), np.sin(a)])  # radial direction in (z, y)
        sec = rrect(depth / 2, width / 2, 0.022, 1)  # (along x, along radial)
        pts = [(x_out - depth / 2 + p[0], c[1] + u[1] * p[1], c[0] + u[0] * p[1]) for p in sec]
        rings.append(np.array(pts))
    return loft(rings, inset=1)


def side_strip(x, z, y0, y1, w):
    return abox((x, (y0 + y1) / 2, z), (0.008, y1 - y0, w), 0.003, 0.004, ax='x')


def side_hstrip(x, y, z0, z1, w):
    return abox((x, y, (z0 + z1) / 2), (0.008, w, z1 - z0), 0.003, 0.004, ax='x')


def side_plate(x, z, y, lz, ly, t):
    return abox((x, y, z), (t, ly, lz), min(t, ly, lz) * 0.3, min(ly, lz) * 0.4, ax='x')


def mirror_part(x_root, y, z, lx, ly, lz):
    """Door mirror on the left: a stalk from the door to a rounded head."""
    head = abox((x_root + lx * 0.62, y + ly * 0.5, z), (lx * 0.55, ly, lz), 0.03, 0.04, ax='z')
    stalk = abox((x_root + lx * 0.20, y + 0.05, z), (lx * 0.45, 0.05, 0.06), 0.015, 0.02)
    return merge(head, stalk)


# ------------------------------------------------------------------ the hatchback

def hatchback():
    S = dict(L=3.8, W=2.131, r=0.367, tw=0.308, track=1.80, axles=(1.188, -1.319), ay=0.38, clear=0.30)
    W2 = S['W'] / 2
    ra = S['r'] + 0.09
    arches = S['axles']
    z0 = (arches[0] + arches[1]) / 2
    car = Car('lifeucate_hatchback_v4')
    car.node('body')
    parts = []

    zA, zB = -1.80, 1.89
    top = pchip([-1.80, -0.5, 0.6, 0.95, 1.2, 1.5, 1.89], [1.45, 1.452, 1.465, 1.462, 1.41, 1.31, 1.20])
    zs = stations(zA, zB, (0.18, 0.40), list(arches), ra)
    rings = []
    for z in zs:
        dr, df = z - zA, zB - z
        inset = round_in(dr, 0.16) + round_in(df, 0.45)
        t = top(z) - round_in(df, 0.42) - round_in(dr, 0.10)
        b = arch_bottom(z, list(arches), ra, S['ay'], S['clear']) + round_in(df, 0.12) + round_in(dr, 0.08)
        P = section(-W2 + inset, W2 - inset, b, t, 0.20, 0.06, crown=0.03, nt=6, ns=3, nb=4, kb=1)
        rings.append(xy_ring_at(P, z))
    body = loft(rings, inset=3)
    parts.append((lambda cen, n: np.where(n[:, 1] < -0.55, 'rubber_liner', 'paint_body'), body))

    cab = Cabin(1.36, 2.22, w=lambda y: 0.97 - (0.28 / 0.77) * (y - 1.45), zf=lambda y: 1.00 - (0.80 / 0.77) * (y - 1.45),
                zr=lambda y: -1.70 + 0.45 * (y - 1.36), Rf=0.14, rc=0.14)
    parts.append(('paint_body', cab.mesh()))

    g_side = 0.28 / 0.77
    n_left = _unit(np.array([1.0, g_side, 0.0]))

    def side_to3(sgn):
        return lambda P: np.stack([sgn * cab.w(P[:, 1]), P[:, 1], P[:, 0]], 1)
    yb, yt = 1.50, 2.05
    a_sl = 0.80 / 0.77
    front_win = [(-0.40, yb), (0.88, yb), (0.88 - a_sl * (yt - yb) * 0.95, yt), (-0.40, yt)]
    rear_win = [(-1.22, yb + 0.01), (-0.58, yb), (-0.58, yt), (-1.12, yt - 0.02)]
    for sgn in (1, -1):
        nrm = n_left * np.array([sgn, 1, 1])
        for poly in (front_win, rear_win):
            P = np.array(poly)
            if sgn < 0:
                P = P[::-1]
            g, s = glass_on(P, side_to3(sgn), nrm)
            parts += [('glass', g), ('rubber_seal', s)]
    nf = _unit(np.array([0.0, a_sl, 1.0]))
    wy = np.array([1.50, 1.50, 2.10, 2.10])
    wx = np.array([cab.w(1.50) - 0.15, -(cab.w(1.50) - 0.15), -(cab.w(2.10) - 0.15), cab.w(2.10) - 0.15])
    g, s = glass_on(np.stack([wx, wy], 1), lambda P: np.stack([P[:, 0], P[:, 1], cab.zf(P[:, 1])], 1), nf, r=0.07)
    parts += [('glass', g), ('rubber_seal', s)]
    nb_ = _unit(np.array([0.0, 0.45, -1.0]))
    by = np.array([1.53, 1.53, 2.08, 2.08])
    bx = np.array([0.76, -0.76, -0.66, 0.66])
    g, s = glass_on(np.stack([bx, by], 1), lambda P: np.stack([P[:, 0], P[:, 1], cab.zr(P[:, 1])], 1), nb_, r=0.07)
    parts += [('glass', g), ('rubber_seal', s)]
    parts.append(('trim_dark', abox((0, 2.15, cab.zr(2.15) + 0.0), (0.40, 0.03, 0.06), 0.01, 0.015)))

    # front: round headlights, slot, bumper with grille and indicators
    for sgn, name in ((1, 'lamp_front_l'), (-1, 'lamp_front_r')):
        x, y = sgn * 0.74, 1.02
        zs_ = ray_z(body, x, y, 3.0)
        c = np.array([x, y, zs_ - 0.03])
        car.node(name, c)
        car.add(name, 'lamp_head', cyl(c + [0, 0, 0.02], 0.15, 0.10, 24, bevel=0.03))
        parts.append(('chrome_trim', cyl(c, 0.175, 0.10, 24, bevel=0.02)))
    zs_ = ray_z(body, 0, 0.89, 3.0)
    parts.append(('rubber_trim', abox((0, 0.89, zs_ - 0.01), (0.88, 0.06, 0.06), 0.012, 0.02, ax='z')))
    fb = abox((0, 0.53, 1.75), (2.08, 0.56, 0.34), 0.13, 0.32)
    parts.append(('paint_lower', fb))
    parts.append(('rubber_trim', abox((0, 0.45, 1.915), (1.00, 0.17, 0.03), 0.012, 0.04, ax='z')))
    for yy in (0.49, 0.42):
        parts.append(('paint_lower', abox((0, yy, 1.93), (0.94, 0.018, 0.012), 0.004, 0.006, ax='z')))
    for sgn in (1, -1):
        parts.append(('lamp_amber', abox((sgn * 0.82, 0.47, 1.89), (0.16, 0.08, 0.04), 0.012, 0.02, ax='z')))
        parts.append(('rubber_trim', abox((sgn * 0.82, 0.47, 1.885), (0.20, 0.12, 0.03), 0.01, 0.03, ax='z')))

    # rear: tail lamps, hatch handle bar, plate recess, bumper with reflectors
    zr_body = ray_z(body, 0.84, 1.18, -3.0, direction=1)
    for sgn, name in ((1, 'lamp_rear_l'), (-1, 'lamp_rear_r')):
        c = np.array([sgn * 0.84, 1.18, zr_body - 0.005])
        car.node(name, c)
        car.add(name, 'lamp_red', abox(c, (0.22, 0.34, 0.06), 0.02, 0.07, ax='z'))
        parts.append(('rubber_seal', abox(c + [0, 0, 0.012], (0.26, 0.38, 0.05), 0.012, 0.08, ax='z')))
    zh = ray_z(body, 0, 1.40, -3.0, direction=1)
    parts.append(('trim_dark', abox((0, 1.40, zh - 0.01), (0.80, 0.07, 0.05), 0.015, 0.03, ax='z')))
    zp = ray_z(body, 0, 1.10, -3.0, direction=1)
    parts.append(('paint_body', abox((0, 1.10, zp - 0.005), (0.52, 0.22, 0.03), 0.01, 0.03, ax='z')))
    rb = abox((0, 0.60, -1.75), (2.10, 0.48, 0.30), 0.12, 0.26)
    parts.append(('paint_lower', rb))
    for sgn in (1, -1):
        parts.append(('lamp_red', abox((sgn * 0.82, 0.60, -1.902), (0.14, 0.05, 0.02), 0.008, 0.015, ax='z')))
    parts.append(('rubber_liner', abox((0, 0.36, -0.06), (1.5, 0.12, 2.6), 0.02, 0.05, maxlen=1.0)))

    # beige lower band all round between the bumpers, doors, handles, mirrors, repeaters
    band_t = 0.78
    zl0, zl1 = -1.60, 1.60
    for sgn in (1, -1):
        parts.append(('paint_lower', band(zl0, zl1, band_t, list(arches), ra + 0.012, S['ay'], S['clear'] + 0.02,
                                          W2, sgn)))
    xs = W2 + 0.002
    for zz in (0.74, -0.47):
        parts.append(('rubber_seal', side_strip(xs, zz, 0.80, 1.43, 0.012)))
    parts.append(('rubber_seal', side_strip(xs, -1.30, 0.86, 1.43, 0.012)))
    for zz in (0.27, -0.86):
        parts.append(('trim_dark', side_plate(xs + 0.008, zz, 1.28, 0.14, 0.035, 0.016)))
    parts.append(('lamp_amber', side_plate(xs + 0.006, 1.15, 1.25, 0.06, 0.035, 0.012)))
    mir = mirror_part(cab.w(1.50), 1.47, cab.zf(1.50) - 0.17, 0.27, 0.22, 0.10)
    parts += [('trim_dark', mir), ('trim_dark', mirror(mir))]
    for xw in (0.28, -0.38):
        parts.append(('trim_dark', abox((xw, 1.51, cab.zf(1.51) + 0.03), (0.60, 0.025, 0.025), 0.008, 0.01)))
    for az in arches:
        for sgn in (1, -1):
            xi = sgn * (S['track'] / 2 - S['tw'] / 2 - 0.06)
            parts.append(('rubber_liner', abox((xi, S['ay'] + ra * 0.45, az), (0.03, ra * 0.95, 2 * ra * 0.92), 0.01, 0.12, ax='x')))
    return car, parts, S, z0


def band(z0, z1, ytop, arches, R, ay, ybot, W2, sgn, step=0.2):
    """Beige cladding on one side: a thin panel from ybot to ytop that follows the wheel arches."""
    # split into pieces between the arches: where an arch rises above the band there is no band
    cuts = [z0]
    for az in sorted(arches):
        h = ytop - 0.05 - ay
        dz = np.sqrt(max(R * R - h * h, 0))
        cuts += [az - dz, az + dz]
    cuts.append(z1)
    pieces = []
    for za, zb in zip(cuts[::2], cuts[1::2]):
        if zb - za < 0.05:
            continue
        zs = stations(za, zb, (0.03, 0.03), arches, R, step=step, n_end=2)
        rings = []
        for z in zs:
            b = np.minimum(arch_bottom(z, arches, R, ay, ybot), ytop - 0.05)
            P = section(W2 - 0.012, W2 + 0.022, b, ytop, 0.012, 0.012, k=1, nt=1, ns=2, nb=1)
            if sgn < 0:
                P[:, 0] *= -1
            rings.append(xy_ring_at(P, z))
        pieces.append(loft(rings, inset=1))
    return merge(*pieces)


def build(vid):
    car, parts, S, z0 = {'pickup': pickup, 'hatchback': hatchback}[vid]()
    col = COLOURS[vid]
    mats = dict(MAT)
    mats['paint_body'] = dict(rgb=col['body'], rough=0.45, extras=dict(paintRef='#%02x%02x%02x' % col['body']))
    mats['paint_lower'] = dict(rgb=col['lower'], rough=0.6)
    shift = np.array([0, 0, -z0])
    # lamps and wheels were placed in sheet coordinates: move their nodes onto the wheelbase origin too
    for name, nd in car.nodes.items():
        if name == 'body':
            continue
        nd['t'] = nd['t'] + shift
        nd['parts'] = [(m, p, n) for m, p, n in nd['parts']]  # positions are relative to t, unchanged
    for mat, (V, F) in parts:
        car.add('body', mat, (V + shift, F))
    put_wheels(car, S, z0)
    return car, mats, S


def save(vid, out):
    car, mats, S = build(vid)
    info = car.write(out, mats, extras=dict(id=f'lifeucate_{vid}_v4', method='carkit: separately modelled parts, plain material colours, no textures',
                                            units='m', up='Y', forward='+Z', origin='ground, middle of the wheelbase'))
    return info


if __name__ == '__main__':
    print(save(sys.argv[1], sys.argv[2]))
