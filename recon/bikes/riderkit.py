# Rider figure v2 for the procedural bikes (recon/bikes/bike_g1.py): a shaped body in riding gear and a real helmet.
# Replaces bikekit.rider (v1: round tubes, ellipsoid fists, egg helmet).
#   body    lofted torso with chest, waist, hips and shoulder blades; arms and legs swept through the joints with muscle-shaped,
#           slightly flattened sections; gloves with a palm, four curled fingers and a thumb wrapped round the real grip;
#           boots with a heel, toe box, sole and shaft (MX buckles, race toe slider, engineer strap)
#   gear    per outfit: 'mx' jersey + pants + knee guards + roost cups (dirt), 'leathers' one-piece with hump, armour caps and knee
#           sliders (sport), 'jeans' jacket + denim (cruiser), 'touring' jacket with panels (trike)
#   helmet  shell with a real chin bar and a neck opening; 'race' tinted visor over a dark eye port, pivots, vents, spoiler;
#           'mx' long beak chin bar, peak, goggles with strap; 'touring' rounder shell, visor, chrome chin strip
# Frame as everywhere in the bikes: Blender x right, +y nose, z up. Right-side parts are built once and mirrored.
import math
import numpy as np
import mfgeom as G
from mfgeom import loft
import bikekit as K


def n_(k, lo=4): return K.n_(k, lo)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)


def catmull(pts, k=6):
    P = np.asarray(pts, float); P = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        for t in np.linspace(0, 1, k, endpoint=False):
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)


def se(a, n):
    c, s = np.cos(a), np.sin(a)
    return np.sign(c) * np.abs(c) ** (2 / n), np.sign(s) * np.abs(s) ** (2 / n)


def tris(F):
    out = []
    for f in F:
        out += [(f[0], f[1], f[2])] + ([(f[0], f[2], f[3])] if len(f) == 4 else [])
    return out


def orient(VF):
    """flip a closed mesh so its normals face out (positive signed volume)"""
    V, F = VF; V = np.asarray(V, float); T = np.array(tris(F))
    vol = np.einsum('ij,ij->i', V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    return (V, [tuple(reversed(f)) for f in F]) if vol < 0 else (V, list(F))


def mirror(VF):
    V, F = VF; return np.asarray(V, float) * [-1, 1, 1], [tuple(reversed(f)) for f in F]


def slab(Go, Gi):
    """closed thin shell between two (nr, nc, 3) grids (outer, inner): a panel with real edges"""
    Go, Gi = np.asarray(Go, float), np.asarray(Gi, float); nr, nc = Go.shape[:2]; o = nr * nc
    V = np.r_[Go.reshape(-1, 3), Gi.reshape(-1, 3)]
    F = G.grid_faces(nr, nc, False) + [tuple(x + o for x in reversed(f)) for f in G.grid_faces(nr, nc, False)]
    ring = [(0, j) for j in range(nc)] + [(i, nc - 1) for i in range(1, nr)] + [(nr - 1, j) for j in range(nc - 2, -1, -1)] + \
           [(i, 0) for i in range(nr - 2, 0, -1)]
    idx = [i * nc + j for i, j in ring]; m = len(idx)
    for k in range(m):
        a, b = idx[k], idx[(k + 1) % m]; F.append((b, a, a + o, b + o))
    return orient((V, F))


def band(path, r, seg=None, closed=True):
    """round tube along a closed loop (neck roll, buckle straps)"""
    P = np.asarray(path, float); n = len(P); seg = seg or n_(8, 5); rings = []
    for i in range(n):
        T = unit(P[(i + 1) % n] - P[i - 1]); X = unit(np.cross(T, [0, 0, 1.0]) if abs(T[2]) < 0.9 else np.cross(T, [1.0, 0, 0])); Y = np.cross(X, T)
        a = np.linspace(0, 2 * math.pi, seg, endpoint=False); rings.append(P[i] + np.outer(r * np.cos(a), X) + np.outer(r * np.sin(a), Y))
    rings.append(rings[0]); return loft(rings)


class Sweep:
    """surface swept along a smooth path through control points. prof(t) -> (rxp, rxn, ryp, ryn, n): superellipse section,
    x along ref (projected square to the path), y = x cross tangent; t is normalised arclength."""
    def __init__(s, ctrl, prof, ref, k=None):
        P = catmull(ctrl, k or n_(7, 4)); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s.t = d / d[-1]; s.P = P; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        ref = np.asarray(ref, float); X = ref - T * (T @ ref)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None]
        s.X, s.Y, s.prof = X, np.cross(X, T), prof

    def frame(s, t):
        f = lambda A: np.array([np.interp(t, s.t, A[:, k]) for k in range(3)])
        X = unit(f(s.X)); Y = f(s.Y); Y = unit(Y - X * (X @ Y)); return f(s.P), X, Y

    def pts(s, ts, as_, off=0.0):
        out = []
        for t in ts:
            P, X, Y = s.frame(t); rxp, rxn, ryp, ryn, n = s.prof(t); c, sn = se(np.asarray(as_, float), n)
            x = np.where(c > 0, c * (rxp + off), c * (rxn + off)); y = np.where(sn > 0, sn * (ryp + off), sn * (ryn + off))
            out.append(P + np.outer(x, X) + np.outer(y, Y))
        return np.array(out)

    def mesh(s, seg, nt=None, t0=0.0, t1=1.0, cap=(True, True), off=0.0):
        ts = np.linspace(t0, t1, nt) if nt else s.t[(s.t >= t0) & (s.t <= t1)]
        return orient(loft(s.pts(ts, np.linspace(0, 2 * math.pi, seg, endpoint=False), off), *cap))

    def patch(s, t0, t1, a0, a1, o_in=-0.002, o_out=0.004, nt=8, na=8):
        ts, as_ = np.linspace(t0, t1, nt), np.linspace(a0, a1, na)
        return slab(s.pts(ts, as_, o_out), s.pts(ts, as_, o_in))

    def ring(s, t, h, off, seg=None):
        """raised band round the sweep at t, h long (cuffs, waist bands, buckle straps)"""
        dt = h / (2 * max(np.linalg.norm(s.P[-1] - s.P[0]), 1e-6)); seg = seg or n_(16, 10)
        ts = [max(0, t - dt), t + 0 * dt, min(1, t + dt)]; a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
        rings = [s.pts([ts[0]], a, off * 0.4)[0], s.pts([ts[0]], a, off)[0], s.pts([ts[2]], a, off)[0], s.pts([ts[2]], a, off * 0.4)[0]]
        return orient(loft(rings, True, True))


def cap_shell(c, axes, r, tmax, thick=0.006, nt=None, na=None):
    """hard armour cup: an ellipsoid cap from the pole (axes column 2) to polar angle tmax, with a real rim"""
    nt, na = nt or n_(6, 4), na or n_(16, 10); ax = np.asarray(axes, float); r = np.asarray(r, float)
    ts = np.linspace(0.03, tmax, nt); a = np.linspace(0, 2 * math.pi, na + 1)
    g = lambda rr: np.array([[np.asarray(c) + ax @ (rr * [math.sin(t) * math.cos(b), math.sin(t) * math.sin(b), math.cos(t)]) for b in a] for t in ts])
    return slab(g(r), g(r - thick))


def two_bone(a, c, la, lb, hint):
    return K.two_bone(a, c, la, lb, hint)


# ------------------------------------------------------------------ hands
def glove(H, g, wrist_dir, kind, rg=0.019):
    """right glove closed round a grip: H grip point, g bar axis (outward). Returns ({role: [VF]}, wrist point)."""
    g = unit(g); u = unit(np.array([0, 0, 1.0]) - g * g[2]); f = np.cross(u, g)           # f: forward (away from the rider)
    out = {'glove': [], 'accent': [], 'trim': []}
    rad = lambda th, R, go=0.0: H + g * go + R * (u * math.cos(th) + f * math.sin(th))
    kn = rad(math.radians(28), rg + 0.024); W = H - f * 0.072 + u * 0.034 - g * 0.004
    # hand body (palm + back of hand) from wrist to knuckles
    d = unit(kn - W); side = unit(np.cross(d, g)); L = np.linalg.norm(kn - W)
    out['glove'].append(orient(K.ellip((kn + W) / 2 + side * 0.002, (0.047, 0.026, L / 2 + 0.012), axes=np.c_[g, side, d], n=2.7)))
    # four fingers curled round the grip (index inboard), each in three phalanges with knuckle bulges
    for go, fr, end in ((-0.029, 0.0105, 238), (-0.0095, 0.0110, 242), (0.0095, 0.0105, 236), (0.0285, 0.0093, 222)):
        th = np.radians([22, 60, 100, 140, 180, end]); R = [rg + 0.024, rg + fr + 0.004, rg + fr + 0.001, rg + fr + 0.001, rg + fr + 0.001, rg + fr]
        path = [rad(t, r_, go) for t, r_ in zip(th, R)]
        prof = lambda t, fr=fr: (fr * (1.06 - 0.12 * t + 0.08 * math.exp(-((t - 0.36) / 0.07) ** 2) + 0.06 * math.exp(-((t - 0.68) / 0.06) ** 2)),) * 2 + \
            (fr * (0.96 - 0.12 * t),) * 2 + (2.2,)
        out['glove'].append(Sweep(path, prof, g).mesh(n_(9, 6), n_(12, 6)))
    # thumb: from the palm's inboard edge, under the bar
    tp = [W + g * -0.030 + u * -0.010 + f * 0.020, rad(math.radians(-115), rg + 0.016, -0.046), rad(math.radians(-160), rg + 0.012, -0.040),
          rad(math.radians(-200), rg + 0.011, -0.030)]
    out['glove'].append(Sweep(tp, lambda t: (0.0135 - 0.003 * t,) * 2 + (0.012 - 0.002 * t,) * 2 + (2.2,), g).mesh(n_(9, 6), n_(10, 6)))
    # knuckle plate (MX / race), gauntlet or cuff
    if kind in ('mx', 'leathers'):
        out['accent'].append(orient(K.ellip(kn + unit(kn - H) * 0.008, (0.042, 0.007, 0.016), axes=np.c_[g, unit(kn - H), np.cross(g, unit(kn - H))], n=3.2)))
    wd = unit(wrist_dir); cuff_len = {'leathers': 0.10, 'touring': 0.09, 'mx': 0.04, 'jeans': 0.05}[kind]
    rr = {'leathers': 0.050, 'touring': 0.049, 'mx': 0.040, 'jeans': 0.042}[kind]
    cuff = Sweep([W + wd * 0.010, W - wd * cuff_len * 0.5, W - wd * cuff_len], lambda t: (rr * 0.98, rr * 0.98, rr * 0.80, rr * 0.80, 2.4), g)
    out['glove'].append(cuff.mesh(n_(14, 8), 4))
    if kind in ('leathers', 'touring'):
        out['trim'].append(cuff.ring(0.65, 0.016, 0.004))
    return out, W


# ------------------------------------------------------------------ boots
def boot(F, A, Kj, kind):
    """right boot: F ball of the foot on the peg / board, A ankle, Kj knee. Returns {role: [VF]}."""
    out = {'boots': [], 'trim': [], 'accent': [], 'chrome': []}
    y0 = F[1]; zs = F[2] + 0.014                                                  # sole bottom just over the peg
    # foot: lofted along y, (dy, half width, height over sole, n)
    st = [(-0.112, 0.036, 0.070, 2.6), (-0.090, 0.045, 0.110, 2.8), (-0.040, 0.049, 0.115, 2.8), (0.020, 0.051, 0.090, 2.8),
          (0.080, 0.050, 0.064, 2.6), (0.125, 0.043, 0.050, 2.4), (0.152, 0.028, 0.034, 2.2)]
    ys = np.array([y0 + s[0] for s in st])
    pf = lambda t: (lambda i: (np.interp(t, ts, [s[1] for s in st]),) * 2 + (np.interp(t, ts, [s[2] for s in st]) / 2,) * 2 + (np.interp(t, ts, [s[3] for s in st]),))(0)
    ts = (ys - ys[0]) / (ys[-1] - ys[0])
    ctrl = [[F[0], y, zs + 0.012 + np.interp(y, ys, [s[2] for s in st]) / 2] for y in ys]
    foot = Sweep(ctrl, pf, [1.0, 0, 0], k=n_(3, 2))
    out['boots'].append(foot.mesh(n_(16, 10), n_(16, 9)))
    # sole and heel block
    sole = Sweep([[F[0], ys[0] - 0.004, zs + 0.011], [F[0], ys[-1] + 0.006, zs + 0.011]],
                 lambda t: (0.040 + 0.016 * math.sin(math.pi * min(1, t * 1.25)),) * 2 + (0.011, 0.011, 4.0), [1.0, 0, 0])
    out['trim'].append(sole.mesh(n_(16, 10), n_(12, 8)))
    out['trim'].append(K.cbox([F[0], y0 - 0.085, zs + 0.004], (0.074, 0.06, 0.022), 0.006))
    # shaft up the shin
    h = {'mx': 0.40, 'leathers': 0.30, 'touring': 0.20, 'jeans': 0.17}[kind]
    sd = unit(Kj - A); top = np.array([F[0], y0 - 0.06, zs]) + sd * h
    r0 = {'mx': 0.060, 'leathers': 0.054, 'touring': 0.054, 'jeans': 0.052}[kind]
    shaft = Sweep([[F[0], y0 - 0.055, zs + 0.06], [F[0], y0 - 0.05, zs + 0.12], top], lambda t: (r0 - 0.004 * t, r0 - 0.004 * t, r0 + 0.006 - 0.012 * t, r0 - 0.008 * t, 2.4), [1.0, 0, 0])
    out['boots'].append(shaft.mesh(n_(16, 10), n_(10, 6)))
    if kind == 'mx':                                       # three buckle straps, buckles on the outside, shin plate
        for t in (0.42, 0.66, 0.9):
            out['trim'].append(shaft.ring(t, 0.020, 0.005))
            p, X, Y = shaft.frame(t); out['chrome'].append(K.cbox(p + X * (r0 + 0.006), (0.012, 0.03, 0.022), 0.003))
        out['accent'].append(shaft.patch(0.25, 0.98, -math.pi / 2 - 0.7, -math.pi / 2 + 0.7, 0.002, 0.008, 8, 8))
        out['trim'].append(foot.patch(0.62, 0.97, -math.pi / 2 - 0.9, -math.pi / 2 + 0.9, 0.0, 0.006, 6, 6))      # toe cap
    elif kind == 'leathers':                               # toe slider and a shin vent
        out['trim'].append(K.cbox([F[0] + 0.045, y0 + 0.11, zs + 0.03], (0.014, 0.06, 0.024), 0.005))
        out['accent'].append(shaft.patch(0.5, 0.95, -0.5, 0.5, 0.0, 0.005, 6, 6))
    elif kind == 'jeans':                                  # engineer boot strap + buckle over the instep
        out['trim'].append(foot.ring(0.30, 0.022, 0.004))
        p, X, Y = foot.frame(0.30); out['chrome'].append(K.cbox(p + X * 0.055, (0.008, 0.026, 0.026), 0.003))
    else:
        out['trim'].append(shaft.ring(0.92, 0.018, 0.004))
    return out


# ------------------------------------------------------------------ helmet
HS = 0.94           # overall helmet scale (v2: smaller than the v1 egg so the rider is not a bobblehead)
HELMETS = {
    #           top    rx     front  rear   chin   bottom front/side/rear      port (half angle, z0, z1)
    'race':    (0.152, 0.140, 0.150, 0.170, 0.030, (-0.205, -0.172, -0.138), (62, -0.050, 0.032)),
    'touring': (0.150, 0.144, 0.152, 0.168, 0.020, (-0.200, -0.170, -0.140), (64, -0.056, 0.036)),
    'mx':      (0.156, 0.140, 0.150, 0.172, 0.060, (-0.215, -0.172, -0.140), (70, -0.060, 0.046)),
}


def helmet(head, kind):
    """helmet around head centre (facing +y). Returns {role: [VF]}: helmet (shell), graphic, liner, visor (glass), trim, chrome"""
    zt, rx0, rf0, rb0, chin, (bf, bs, bb), (pa, pz0, pz1) = HELMETS[kind]
    head = np.asarray(head, float); out = {k: [] for k in ('helmet', 'graphic', 'liner', 'visor', 'trim', 'chrome')}

    def S(ph, z):
        """shell surface point at azimuth ph (0 = front, + = right) and height z"""
        if z >= 0: k = (1 - min(1.0, z / zt) ** 2.5) ** (1 / 2.5); kb = k; kf = k
        else: q = -z / 0.2; k = 1 - 0.20 * q * q; kb = 1 - 0.26 * q * q; kf = 1 - 0.34 * q ** 2.2
        zz = z; q = min(1.2, max(0.0, -z / 0.2))
        rx = rx0 * k; rb = rb0 * kb
        bump = math.exp(-((z + 0.140) / 0.065) ** 2)
        rf = rf0 * kf + chin * bump + (chin * 0.9 * q ** 1.4 if kind == 'mx' else 0)
        c, s = math.cos(ph), math.sin(ph); n = 2.25
        x = math.copysign(abs(s) ** (2 / n), s) * rx; y = math.copysign(abs(c) ** (2 / n), c) * (rf if c > 0 else rb)
        if kind == 'mx' and z < -0.05: zz = z - 0.018 * max(0, c) ** 3 * min(1, (-z - 0.05) / 0.15)       # the beak drops
        return head + np.array([x, y, zz]) * HS

    def N(ph, z):
        e = 1e-3; a = S(ph + e, z) - S(ph - e, z); b = S(ph, z + e) - S(ph, z - e); n = np.cross(b, a)
        if np.linalg.norm(n) < 1e-9: return np.array([0, 0, 1.0])
        n = unit(n); return n if n @ (S(ph, z) - head - [0, 0, 0.0]) > 0 else -n

    def zb(ph):
        c = math.cos(ph); return bs + (bf - bs) * max(0, c) ** 2 + (bb - bs) * max(0, -c) ** 1.5

    def grid(ph0, ph1, z0, z1, off, nph, nz, zfun=None):
        """surface grid over azimuth x height; zfun(u, v) -> z overrides z0..z1 (u, v in 0..1) for swept graphics"""
        return np.array([[S(p, (z0 + (z1 - z0) * v) if zfun is None else zfun(i / (nph - 1), v)) + N(p, (z0 + (z1 - z0) * v) if zfun is None else zfun(i / (nph - 1), v)) * off
                          for i, p in enumerate(np.linspace(ph0, ph1, nph))] for v in np.linspace(0, 1, nz)])

    # shell: outer and inner skins joined at the neck opening; crown sampled by angle so the top stays round
    na = n_(44, 22); nv = n_(26, 14); ph = np.linspace(-math.pi, math.pi, na, endpoint=False)
    def zv(p, v):
        v0 = 0.55
        return zt * math.cos(max(0.04, v / v0) * math.pi / 2) if v < v0 else zb(p) * (v - v0) / (1 - v0)
    vs = np.linspace(0, 1, nv)
    Ro = np.array([[S(p, zv(p, v)) for p in ph] for v in vs]); th = 0.016
    Ri = np.array([[head + (S(p, zv(p, v)) - head) * (1 - th / 0.16) for p in ph] for v in vs])
    V, F = loft(Ro, cap0=True); o = len(V); Vi, Fi = loft(Ri, cap0=True)
    F = list(F) + [tuple(x + o for x in reversed(f)) for f in Fi]; V = np.r_[V, Vi]
    nr = len(vs); b0 = (nr - 1) * na
    for j in range(na):
        a, b = b0 + j, b0 + (j + 1) % na; F.append((b, a, a + o, b + o))
    out['helmet'].append(orient((V, F)))
    # rubber neck roll round the opening
    out['trim'].append(band([head + (S(p, zb(p) + 0.006) - head) * 0.965 for p in ph], 0.011))
    # dark eye port lining
    P0 = math.radians(pa)
    out['liner'].append(slab(grid(-P0, P0, pz0, pz1, 0.0015, n_(20, 10), 6), grid(-P0, P0, pz0, pz1, -0.004, n_(20, 10), 6)))
    if kind in ('race', 'touring'):
        # visor: curved sheet standing off the shell, covering the port with margin; pivots, lift tab
        zz = np.linspace(pz0 - 0.014, pz1 + 0.020, 7)
        def vg(off):          # visor wraps further back at the top (toward the pivots) than at the bottom: a swept side edge
            rows = []
            for i, z in enumerate(zz):
                V0 = math.radians(pa + 3 + 15 * (i / (len(zz) - 1)) ** 0.7)
                rows.append([S(p, z - 0.012 * (p / V0) ** 2 * (i == len(zz) - 1)) + N(p, z) * off for p in np.linspace(-V0, V0, n_(24, 12))])
            return np.array(rows)
        out['visor'].append(slab(vg(0.010), vg(0.005)))
        for s in (1, -1):
            p = S(s * math.radians(pa + 16), pz0 * 0.3); n = N(s * math.radians(pa + 16), pz0 * 0.3)
            out['trim'].append(K.tube([p - n * 0.002, p + n * 0.011], 0.021, n_(14, 8)))
            out['chrome' if kind == 'touring' else 'trim'].append(K.tube([p + n * 0.010, p + n * 0.014], 0.010, n_(10, 6)))
        out['trim'].append(K.cbox(S(-0.25, pz0 - 0.020) + N(-0.25, pz0 - 0.02) * 0.012, (0.03, 0.012, 0.012), 0.003))
        # chin vent: three slots on a raised pad
        cz = (pz0 + bf) / 2 - 0.01; cp = S(0, cz); cn = N(0, cz)
        out['trim'].append(slab(grid(-0.30, 0.30, cz - 0.022, cz + 0.022, 0.006, 8, 4), grid(-0.30, 0.30, cz - 0.022, cz + 0.022, -0.002, 8, 4)))
        for dz in (-0.011, 0.0, 0.011):
            out['liner'].append(K.cbox(S(0, cz + dz) + N(0, cz + dz) * 0.007, (0.07, 0.004, 0.004), 0.0015))
        # crown vents
        for s in (1, -1):
            p = S(s * 0.30, 0.118); n = N(s * 0.30, 0.118)
            out['trim'].append(orient(K.ellip(p + n * 0.004, (0.016, 0.034, 0.008), axes=np.c_[unit(np.cross(n, [0, 1, 0])), unit(np.cross([1.0, 0, 0], n)) * -1, n], n=3.0)))
        if kind == 'race':
            # ducktail spoiler hugging the back of the shell, and a swept side flash from the port to the back
            def duck(off):
                return np.array([[S(math.pi + p, z) + N(math.pi + p, z) * (off + 0.022 * (1 - v) * (1 - (p / 0.7) ** 2)) for p in np.linspace(-0.7, 0.7, 10)]
                                 for v, z in zip(np.linspace(0, 1, 4), np.linspace(0.0, 0.07, 4))])
            out['trim'].append(slab(duck(0.003), duck(-0.002)))
            sw_ = lambda u, v: -0.095 + 0.050 * u + (0.020 + 0.030 * u * (1 - u) * 2) * v
            for s in (1, -1):
                out['graphic'].append(slab(grid(s * math.radians(pa + 22), s * math.radians(168), 0, 0, 0.0018, 14, 3, sw_),
                                           grid(s * math.radians(pa + 22), s * math.radians(168), 0, 0, -0.003, 14, 3, sw_)))
        else:
            cz2 = bf + 0.030
            out['chrome'].append(slab(grid(-0.55, 0.55, cz2 - 0.004, cz2 + 0.004, 0.003, 12, 2), grid(-0.55, 0.55, cz2 - 0.004, cz2 + 0.004, -0.002, 12, 2)))
            for s in (1, -1):
                out['graphic'].append(slab(grid(s * math.radians(100), s * math.radians(170), 0.040, 0.052, 0.0018, 10, 2),
                                           grid(s * math.radians(100), s * math.radians(170), 0.040, 0.052, -0.003, 10, 2)))
    else:
        # MX: goggles (frame, lens, strap), peak, mouth vents, graphic
        G0 = math.radians(pa + 3); gz0, gz1 = pz0 - 0.006, pz1 + 0.004
        out['trim'].append(slab(grid(-G0, G0, gz0, gz1, 0.024, n_(20, 10), 5), grid(-G0, G0, gz0, gz1, 0.0, n_(20, 10), 5)))
        L0 = math.radians(pa - 6)
        out['visor'].append(slab(grid(-L0, L0, gz0 + 0.010, gz1 - 0.010, 0.0275, n_(20, 10), 5), grid(-L0, L0, gz0 + 0.010, gz1 - 0.010, 0.0245, n_(20, 10), 5)))
        out['trim'].append(slab(grid(G0 - 0.02, 2 * math.pi - G0 + 0.02, -0.020, 0.012, 0.004, n_(28, 14), 3),
                                grid(G0 - 0.02, 2 * math.pi - G0 + 0.02, -0.020, 0.012, -0.002, n_(28, 14), 3)))
        # peak: a crisp plate from the brow, out and up
        nP = n_(16, 9); phs = np.linspace(-math.radians(62), math.radians(62), nP)
        def peak(dz):
            rows = []
            for k, t in enumerate(np.linspace(0, 1, 6)):
                row = []
                for p in phs:
                    base = S(p, 0.066) + N(p, 0.066) * 0.004; fw = math.cos(p) ** 0.6
                    row.append(base + np.array([math.sin(p) * 0.02 * t, 0.13 * t * fw, 0.035 * t * t + 0.012 * t]) + [0, 0, dz])
                rows.append(row)
            return np.array(rows)
        out['graphic'].append(slab(peak(0.003), peak(-0.003)))
        for s in (1, -1):
            out['chrome'].append(K.tube([S(s * 0.95, 0.07), S(s * 0.95, 0.07) + N(s * 0.95, 0.07) * 0.008], 0.007, 8))
        for k, dz in enumerate((-0.135, -0.155, -0.175)):
            w = 0.05 - 0.008 * k; out['liner'].append(K.cbox(S(0, dz) + N(0, dz) * 0.004, (w, 0.008, 0.007), 0.002))
        out['graphic'].append(slab(grid(-0.42, 0.42, -0.19, -0.105, 0.0018, 10, 6), grid(-0.42, 0.42, -0.19, -0.105, -0.003, 10, 6)))
        for s in (1, -1):
            out['graphic'].append(slab(grid(s * math.radians(95), s * math.radians(165), -0.12, 0.08, 0.0018, 10, 6),
                                       grid(s * math.radians(95), s * math.radians(165), -0.12, 0.08, -0.003, 10, 6)))
    return out


# ------------------------------------------------------------------ figure
def rider(pose, outfit='leathers', helmet_kind='race', grip=(1.0, -0.2, 0.1)):
    """pose: hip, knee (hint), foot, shoulder, hand, head as v1 (right side). Returns {role: [VF]} with roles
    suit, pants, accent, glove, boots, trim, chrome, helmet, graphic, liner, visor."""
    P_ = {k: np.asarray(v, float) for k, v in pose.items()}
    R = {k: [] for k in ('suit', 'pants', 'accent', 'glove', 'boots', 'trim', 'chrome', 'helmet', 'graphic', 'liner', 'visor')}
    def add(d, mirror_too=True):
        for k, v in d.items():
            for VF in v:
                R[k].append(VF)
                if mirror_too: R[k].append(mirror(VF))
    hc = P_['hip'] * [0, 1, 1]; sc = P_['shoulder'] * [0, 1, 1]; spine = sc - hc; L = np.linalg.norm(spine); up = spine / L
    fwd = unit(np.array([0, 1.0, 0]) - up * up[1]); side = np.array([1.0, 0, 0])
    sw = max(P_['shoulder'][0], 0.19) + 0.012; hw = max(P_['hip'][0], 0.12)
    loose = {'mx': 0.012, 'leathers': 0.0, 'jeans': 0.008, 'touring': 0.010}[outfit]
    # torso: (t, half width, front, back, n); front/back depth from the spine line
    T = [(-0.16, hw * 0.80, 0.075, 0.085, 2.4), (-0.06, hw + 0.030, 0.095, 0.105, 2.5), (0.06, hw + 0.035, 0.100, 0.100, 2.6),
         (0.22, hw + 0.012, 0.098, 0.090, 2.5), (0.42, 0.158, 0.108, 0.094, 2.6), (0.62, 0.178, 0.122, 0.106, 2.8), (0.80, sw * 0.98, 0.118, 0.108, 3.1),
         (0.93, sw * 0.96, 0.098, 0.098, 3.0), (1.03, sw * 0.70, 0.074, 0.080, 2.6), (1.10, 0.075, 0.060, 0.064, 2.2)]
    ctrl = [hc + spine * t[0] + fwd * (0.022 * math.sin(math.pi * min(1, max(0, (t[0] - 0.25) / 0.7))) - 0.012 * math.sin(math.pi * min(1, max(0, t[0] / 0.45)))) for t in T]
    tt = np.array([t[0] for t in T]); tn = (tt - tt[0]) / (tt[-1] - tt[0])
    tprof = lambda t: (np.interp(t, tn, [a[1] for a in T]) + loose,) * 2 + (np.interp(t, tn, [a[3] for a in T]) + loose, np.interp(t, tn, [a[2] for a in T]) + loose,
                                                                         np.interp(t, tn, [a[4] for a in T]))
    torso = Sweep(ctrl, tprof, side, k=n_(4, 2)); tq = lambda t: (t - tt[0]) / (tt[-1] - tt[0])
    R['suit'].append(torso.mesh(n_(28, 14), n_(30, 14)))
    FRONT = -math.pi / 2; BACK = math.pi / 2
    # neck and collar
    head = P_['head']; nb = sc + up * 0.04
    R['suit'].append(Sweep([nb, nb + (head - [0, 0, 0.13] - nb) * 0.5, head - [0, 0, 0.13]], lambda t: (0.056, 0.056, 0.058, 0.054, 2.2), side).mesh(n_(14, 8), 5))
    if outfit in ('jeans', 'touring', 'leathers'):
        R['trim' if outfit != 'leathers' else 'suit'].append(Sweep([sc + up * 0.03, sc + up * 0.085], lambda t: (0.082 - 0.01 * t, 0.082 - 0.01 * t, 0.08 - 0.01 * t, 0.084 - 0.01 * t, 2.3), side).mesh(n_(18, 10), 3))
    # zip down the front, waist band
    zp = [torso.pts([t], [FRONT], 0.002 + loose * 0)[0][0] for t in np.linspace(tq(0.10), tq(1.0), 10)]
    R['trim'].append(K.tube(zp, 0.0035, 5))
    if outfit == 'jeans':
        R['trim'].append(torso.ring(tq(0.02), 0.040, 0.006))                    # belt
        p, X, Y = torso.frame(tq(0.02)); R['chrome'].append(K.cbox(torso.pts([tq(0.02)], [FRONT], 0.012)[0][0], (0.055, 0.012, 0.040), 0.004))
        R['pants'].append(torso.mesh(n_(28, 14), 6, 0.0, tq(0.0), off=0.003))
    elif outfit == 'mx':
        R['accent'].append(torso.ring(tq(0.03), 0.05, 0.010))                  # pants waist band
        for s in (1, -1):                                                         # jersey side panels and shoulder yokes
            a0 = 0.15 if s > 0 else math.pi - 0.55; a1 = a0 + 0.40
            R['accent'].append(torso.patch(tq(0.12), tq(0.70), a0, a1, -0.002, 0.004, 8, 5))
        R['accent'].append(torso.patch(tq(0.78), tq(1.02), FRONT - 1.1, FRONT + 1.1, -0.002, 0.004, 5, 12))
        R['accent'].append(torso.patch(tq(0.78), tq(1.02), BACK - 1.1, BACK + 1.1, -0.002, 0.004, 5, 12))
    elif outfit == 'leathers':
        # hump behind the helmet, side panels, chest stripes
        R['suit'].append(orient(K.ellip(sc + up * 0.03 - fwd * 0.115, (0.080, 0.070, 0.16), axes=np.c_[side, -fwd, up], n=2.4)))
        for a0 in (-0.25, math.pi - 0.15):
            R['accent'].append(torso.patch(tq(0.05), tq(0.75), a0, a0 + 0.40, -0.002, 0.003, 10, 5))
        for s in (1, -1):
            a = FRONT + s * 0.55; R['accent'].append(torso.patch(tq(0.40), tq(0.95), a - 0.12, a + 0.12, -0.002, 0.003, 8, 4))
    if outfit in ('jeans', 'touring'):
        for s in (1, -1):        # lapel each side of the zip, and a slanted chest pocket welt
            a = FRONT + s * 0.10; R['suit'].append(torso.patch(tq(0.70), tq(1.00), min(a, a + s * 0.55), max(a, a + s * 0.55), -0.002, 0.007, 6, 5))
            pw = [torso.pts([tq(0.50) + 0.04 * k], [FRONT + s * (0.45 + 0.25 * k)], 0.003)[0][0] for k in (0, 1)]
            R['trim'].append(K.tube(pw, 0.004, 5))
    if outfit == 'touring':
        for s in (1, -1):
            a = FRONT + s * 0.9; R['accent'].append(torso.patch(tq(0.35), tq(0.97), a - 0.22, a + 0.22, -0.002, 0.004, 8, 5))
        R['trim'].append(torso.ring(tq(0.06), 0.03, 0.006))
        R['accent'].append(torso.patch(tq(0.55), tq(0.98), BACK - 0.75, BACK + 0.75, -0.002, 0.004, 6, 10))
    # ---- right arm, leg, glove, boot (mirrored)
    S = P_['shoulder']; H = P_['hand']; g = unit(np.asarray(grip, float))
    gl, W = glove(H, g, np.array([0, -1.0, 0.3]), outfit)
    E = two_bone(S, W, 0.30, 0.27, np.array([0.55, -0.45, -1.0]))
    te = np.linalg.norm(E - S) / (np.linalg.norm(E - S) + np.linalg.norm(W - E))
    def aprof(t):
        if t < te: u = t / te; r = 0.060 - 0.010 * u + 0.005 * math.sin(math.pi * u); return (r + loose, r + loose, r * 0.92 + loose, r * 0.92 + loose, 2.2)
        v = (t - te) / (1 - te); r = 0.050 + 0.005 * math.sin(math.pi * min(1.0, v * 1.6)) - 0.013 * v ** 1.5
        return (r * 1.05 + loose * (1 - v), r * 1.05 + loose * (1 - v), r * 0.82 + loose * (1 - v), r * 0.82 + loose * (1 - v), 2.2)
    arm = Sweep([S + up * 0.01 - side * 0.02, E, W - unit(W - E) * 0.03], aprof, np.cross(unit(E - S), unit(W - E)) if np.linalg.norm(np.cross(unit(E - S), unit(W - E))) > 0.05 else up)
    parts = {'suit': [arm.mesh(n_(16, 9), n_(18, 9))], 'accent': [], 'pants': [], 'trim': [], 'boots': [], 'chrome': [], 'glove': []}
    parts['suit'].append(orient(K.ellip(S + side * 0.004 - up * 0.004, (0.064 + loose, 0.066 + loose, 0.062 + loose), axes=np.c_[side, fwd, up], n=2.2)))    # deltoid
    au = unit(E - S); ax_s = np.c_[unit(np.cross(au, side)) if abs(au @ side) < 0.9 else fwd, unit(np.cross(au, np.cross(au, side))) if abs(au @ side) < 0.9 else up, side]
    if outfit in ('mx', 'leathers'):
        sh_axes = np.c_[fwd, np.cross(side, fwd), side]
        parts['accent'].append(cap_shell(S + side * 0.010 + up * 0.012, np.c_[fwd, up, side] @ np.array([[1, 0, 0], [0, math.cos(0.6), -math.sin(0.6)], [0, math.sin(0.6), math.cos(0.6)]]),
                                         (0.086, 0.086, 0.080), 1.15, 0.007))
        ed = unit(unit(E - S) - unit(W - E)); ex = unit(np.cross(ed, unit(W - S)))
        parts['accent' if outfit == 'leathers' else 'trim'].append(cap_shell(E + ed * 0.012, np.c_[ex, np.cross(ed, ex), ed], (0.054, 0.054, 0.046), 1.1, 0.006))
    if outfit == 'touring':
        parts['accent'].append(arm.patch(0.05, te * 0.9, -0.45, 0.45, -0.002, 0.004, 6, 5))
    if outfit == 'leathers':
        parts['accent'].append(arm.patch(0.12, 0.88, -0.22, 0.22, -0.002, 0.003, 12, 4))
    parts['trim'].append(arm.ring(0.965, 0.022, 0.003 + loose * 0.4))                                                       # sleeve cuff
    for k, v in gl.items(): parts[k] += v
    # leg
    Hp = P_['hip']; Fo = P_['foot']; A = np.array([Fo[0], Fo[1] - 0.05, Fo[2] + 0.12])
    Kj = two_bone(Hp, A, 0.44, 0.43, P_['knee'] - (Hp + A) / 2)
    tk = np.linalg.norm(Kj - Hp) / (np.linalg.norm(Kj - Hp) + np.linalg.norm(A - Kj))
    lz = {'jeans': 0.004, 'mx': 0.014, 'touring': 0.008, 'leathers': 0.0}[outfit]
    def lprof(t):
        if t < tk: u = t / tk; r = 0.094 - 0.030 * u ** 1.3 + 0.004 * math.sin(math.pi * u)
        else: v = (t - tk) / (1 - tk); r = 0.062 + 0.008 * math.sin(math.pi * min(1, v * 1.7)) - 0.020 * v ** 1.4 + (0.010 * v if outfit == 'jeans' else 0)
        return (r + lz, r + lz, r * 0.95 + lz, r * 0.95 + lz, 2.2)
    leg = Sweep([Hp - fwd * 0.01 - [0, 0, 0.01], Kj, A], lprof, np.array([1.0, 0, 0]) if abs(unit(Kj - Hp)[0]) < 0.8 else up)
    parts['pants'].append(leg.mesh(n_(18, 10), n_(20, 10)))
    kd = unit(unit(Kj - Hp) - unit(A - Kj)); kx = np.array([1.0, 0, 0]); kx = unit(kx - kd * (kd @ kx))
    if outfit == 'mx':
        parts['trim'].append(cap_shell(Kj + kd * 0.020 + unit(A - Kj) * 0.03, np.c_[kx, np.cross(kd, kx), kd], (0.070, 0.10, 0.060), 1.2, 0.008))
        parts['accent'].append(leg.patch(0.08, tk * 0.85, -0.5, 0.5, -0.002, 0.004 + lz, 8, 5))
    elif outfit == 'leathers':
        parts['accent'].append(cap_shell(Kj + kd * 0.012, np.c_[kx, np.cross(kd, kx), kd], (0.064, 0.072, 0.050), 1.1, 0.006))
        parts['trim'].append(K.cbox(Kj + kx * 0.066 + kd * 0.010, (0.020, 0.075, 0.05), 0.008))                            # knee slider
        parts['accent'].append(leg.patch(0.05, tk * 0.9, -0.35, 0.35, -0.002, 0.003, 8, 4))
    elif outfit == 'jeans':
        parts['pants'].append(leg.ring(0.94, 0.03, lz + 0.006))                                                             # hem over the boot
    for k, v in boot(Fo, A, Kj, outfit).items(): parts[k] += v
    add(parts)
    for k, v in helmet(head, helmet_kind).items(): R[k] += v
    return R
