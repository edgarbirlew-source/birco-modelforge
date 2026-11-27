# Small shared helpers for the procedural CCC vehicle builds (hover, amphibious, crawler, sky hopper, tri-raider):
# polylines and tubes split for Perceptifx PFX-M01, chamfered boxes, flat struts, Chaikin plan smoothing, closed lofts,
# and a generic tyre + wheel (road or lugged tread). Frame as the builders: +Y nose, +Z up, X right.
import math
import numpy as np
import mfgeom as G
from mfgeom import loft, lathe, merge, grid_faces


def polyline(pts, step, closed=False):
    P_ = np.asarray(pts, float)
    if closed: P_ = np.r_[P_, P_[:1]]
    out = [P_[0]]
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / step)))
        for j in range(1, k + 1): out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
    return np.array(out)


def tube(path, r, seg=6, cap=True, step=0.25):
    return G.tube(polyline(path, step), r, seg, cap)


def loop_tube(pts, r, seg=6, step=0.2):
    return G.tube(polyline(pts, step, closed=True), r, seg, cap=False)


def cbox(c, size, ch=0.004, R=None):
    """chamfered box (crisp machined part); R rotates it about its centre"""
    from scipy.spatial import ConvexHull
    h = np.asarray(size, float) / 2; ch = min(ch, *(h * 0.45)); pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for k in range(3):
                    d = np.array([sx * h[0], sy * h[1], sz * h[2]]); d[k] -= np.sign(d[k]) * ch; pts.append(d)
    pts = np.array(pts); hull = ConvexHull(pts)
    if R is not None: pts = pts @ np.asarray(R).T
    return pts + np.asarray(c, float), [tuple(int(i) for i in t) for t in hull.simplices]


def plank(a, b, w, t, up=(0, 0, 1)):
    """flat strut from a to b: width w along 'up', thickness t"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); ex = d / L
    up = np.asarray(up, float); ez = up - ex * (up @ ex); ez /= np.linalg.norm(ez); ey = np.cross(ez, ex)
    return cbox((a + b) / 2, (L, t, w), min(0.003, t * 0.4), np.c_[ex, ey, ez])


def chaikin(pts, it=3, closed=True):
    P_ = np.asarray(pts, float)
    for _ in range(it):
        Q_ = []; n = len(P_)
        for i in range(n if closed else n - 1):
            a, b = P_[i], P_[(i + 1) % n]
            Q_ += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        P_ = np.array(Q_)
    return P_


def torus_loft(rings):
    """rings closed in both directions (a bag / ring loft)"""
    R = np.asarray(rings, float); nr, nc = R.shape[:2]
    return R.reshape(-1, 3), grid_faces(nr, nc, closed_c=True, closed_r=True)


def end_cap(ring, flip=False, steps=3):
    """flat end face from concentric shrunk rings (no fan streaks)"""
    ring = np.asarray(ring, float); c = ring.mean(0); rings = [ring]
    for k in range(1, steps + 1): rings.append(c + (ring - c) * (1 - k / (steps + 0.6)))
    V, F = loft(rings, cap1=True)
    if flip: F = [tuple(reversed(f)) for f in F]
    return V, F


def section_loft(rings, flip0=False, flip1=True):
    """lofted closed sections with flat concentric end faces"""
    V, F = loft(rings)
    return merge((V, F), end_cap(rings[0], flip0), end_cap(rings[-1], flip1))


def wheel(R, width, rim_r, side=1, q=1.0, tread='lug', lugs=None, spokes=6, lug_h=None, dish=0.3):
    """tyre + wheel, local frame: axle along x, outer face toward +x*side. Returns V, F, material index list:
    0 tyre rubber, 1 rim, 2 rim lip / bright, 3 hub and lugs"""
    seg = max(14, int(round(32 * q))); hw = width / 2; parts = []
    lh = lug_h if lug_h is not None else (0.10 * R if tread == 'lug' else 0.0)
    Rc = R - lh
    prof = [(rim_r + 0.006, -hw * 0.82), (rim_r + 0.05 * R / 0.4, -hw * 0.99), (Rc - 0.08 * R, -hw * 1.0), (Rc - 0.02 * R, -hw * 0.95),
            (Rc, -hw * 0.80), (Rc, hw * 0.80), (Rc - 0.02 * R, hw * 0.95), (Rc - 0.08 * R, hw * 1.0), (rim_r + 0.05 * R / 0.4, hw * 0.99),
            (rim_r + 0.006, hw * 0.82)]
    if tread != 'lug':      # road tyre: grooved tread band, slight crown
        prof = [(rim_r + 0.006, -hw * 0.82), (rim_r + 0.05 * R / 0.4, -hw * 0.99), (R - 0.07 * R, -hw * 1.0), (R - 0.015 * R, -hw * 0.94),
                (R, -hw * 0.75), (R - 0.012, -hw * 0.40), (R, -hw * 0.30), (R, hw * 0.30), (R - 0.012, hw * 0.40), (R, hw * 0.75),
                (R - 0.015 * R, hw * 0.94), (R - 0.07 * R, hw * 1.0), (rim_r + 0.05 * R / 0.4, hw * 0.99), (rim_r + 0.006, hw * 0.82)]
    V, F = lathe(prof, seg, 'x'); parts.append((V, F, 0))
    if tread == 'lug':
        nk = lugs or max(10, int(round(16 * q * R / 0.4 + 2)))
        KV = []
        def lug(a, x, wa, wx, h, r0, skew=0.0):
            ca, sa = math.cos(a), math.sin(a); t = np.array([0, -sa, ca]); n = np.array([0, ca, sa]); ax = np.array([1.0, 0, 0])
            pts = []
            for lev, sc in ((0.0, 1.0), (1.0, 0.82)):
                for dx, dt in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    pts.append(n * (r0 + h * lev - 0.005 * (1 - lev)) + ax * (x + dx * wx / 2 * sc) + t * (dt * wa / 2 * sc + dx * skew))
            return np.array(pts), [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for k in range(nk):
            a = 2 * math.pi * k / nk; a2 = a + math.pi / nk; wa = 2 * math.pi * R / nk * 0.42
            KV.append(lug(a, -hw * 0.45, wa, hw * 0.78, lh, Rc, wa * 0.25))
            KV.append(lug(a2, hw * 0.45, wa, hw * 0.78, lh, Rc, -wa * 0.25))
            if q >= 0.8:
                for sx in (-1, 1): KV.append(lug(a if sx < 0 else a2, sx * hw * 0.95, wa * 0.8, hw * 0.12, lh * 0.7, Rc - 0.03 * R))
        V, F = merge(*KV); parts.append((V, F, 0))
    rr = rim_r
    V, F = lathe([(rr + 0.008, -hw * 0.86), (rr - 0.006, -hw * 0.80), (rr - 0.014, -hw * 0.6), (rr - 0.014, hw * 0.55),
                  (rr - 0.006, hw * 0.80), (rr + 0.008, hw * 0.86)], seg, 'x'); parts.append((V, F, 1))
    xo = hw * dish
    V, F = lathe([(0.06, xo - 0.03), (0.09, xo - 0.025), (rr - 0.025, xo - 0.03), (rr - 0.014, xo - 0.05)], seg, 'x'); parts.append((V, F, 1))
    V, F = lathe([(rr - 0.014, hw * 0.86), (rr + 0.016, hw * 0.86), (rr + 0.018, hw * 0.92), (rr - 0.010, hw * 0.92)], seg, 'x'); parts.append((V, F, 2))
    SV = []
    for k in range(spokes):
        a = 2 * math.pi * k / spokes; ca, sa = math.cos(a), math.sin(a); rad = np.array([0, ca, sa]); tg = np.array([0, -sa, ca])
        pts = []
        for x in (xo - 0.045, xo - 0.012):
            for rd, hwid in ((0.06, 0.035 * rr / 0.2), (rr - 0.018, 0.018 * rr / 0.2)):
                for sg in (-1, 1): pts.append(np.array([x, 0, 0]) + rad * rd + tg * sg * hwid)
        SV.append((np.array(pts), [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]))
    V, F = merge(*SV); parts.append((V, F, 1))
    V, F = lathe([(0.0, xo - 0.004), (0.04, xo - 0.006), (0.06, xo - 0.02), (0.065, xo - 0.045)], max(10, int(16 * q)), 'x'); parts.append((V, F, 3))
    LV = []
    for k in range(5 if q >= 0.8 else 0):
        a = 2 * math.pi * (k + 0.5) / 5; c = np.array([xo - 0.012, math.cos(a) * 0.048, math.sin(a) * 0.048])
        LV.append(G.tube([c - [0.01, 0, 0], c + [0.008, 0, 0]], 0.008, 6, True))
    if LV: V, F = merge(*LV); parts.append((V, F, 3))
    Vs, Fs, mi = [], [], []; o = 0
    for V, F, m in parts:
        V = np.asarray(V, float).copy(); V[:, 0] *= side
        F = [tuple(reversed(f)) for f in F] if side < 0 else F
        Vs.append(V); Fs += [tuple(i + o for i in f) for f in F]; mi += [m] * len(F); o += len(V)
    return np.concatenate(Vs), Fs, mi


def ducted_fan(RI, RO, DL, q=1.0, blades=6, guard=True):
    """lift / thrust fan in a duct, local frame, axis = z (lift fan) -- returns dict of parts:
    duct (outer, paint), liner, blades (spinning), hub, struts, guard"""
    seg = max(20, int(48 * q))
    outer = [(RI + 0.02, DL + 0.008), (RI + 0.04, DL + 0.016), (RO - 0.015, DL + 0.010), (RO, DL - 0.015), (RO, -DL + 0.02),
             (RO - 0.006, -DL + 0.003), (RO - 0.025, -DL)]
    inner = [(RO - 0.025, -DL), (RI + 0.015, -DL), (RI + 0.003, -DL + 0.008), (RI, -DL + 0.04), (RI, DL - 0.04), (RI + 0.005, DL - 0.012),
             (RI + 0.02, DL + 0.008)]
    out = {'duct': lathe(outer, seg, 'z'), 'liner': lathe(inner, seg, 'z')}
    BL = []; nrad = max(4, int(6 * q))
    for k in range(blades):
        a0 = 2 * math.pi * k / blades; Gd = np.zeros((nrad, 3, 3)); Nn = np.zeros_like(Gd)
        for i, r in enumerate(np.linspace(RI * 0.25, RI - 0.01, nrad)):
            t = (r - RI * 0.25) / (RI * 0.75); pitch = math.radians(45 - 22 * t); chord = RI * (0.32 - 0.08 * t)
            for j, c in enumerate((-0.5, 0, 0.5)):
                a = a0 + c * chord * math.cos(pitch) / r; zz = -c * chord * math.sin(pitch)
                Gd[i, j] = (r * math.cos(a), r * math.sin(a), zz)
                tang = np.array([-math.sin(a) * math.cos(pitch), math.cos(a) * math.cos(pitch), -math.sin(pitch)])
                rad = np.array([math.cos(a), math.sin(a), 0]); nn = np.cross(rad, tang); Nn[i, j] = nn / np.linalg.norm(nn)
        BL.append(G.patch(Gd, 0.007, Nn))
    hub = lathe([(0.0, 0.06), (RI * 0.12, 0.055), (RI * 0.24, 0.03), (RI * 0.26, -0.02), (RI * 0.25, -0.05)], max(10, int(16 * q)), 'z')
    out['blades'] = merge(merge(*BL), hub)
    ST = []
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        ST.append(plank((RI * 0.2 * math.cos(a), RI * 0.2 * math.sin(a), -DL * 0.6), ((RI + 0.01) * math.cos(a), (RI + 0.01) * math.sin(a), -DL * 0.6),
                        0.05, 0.012, up=(0, 0, 1)))
    ST.append(lathe([(0.0, -DL * 0.4), (RI * 0.2, -DL * 0.45), (RI * 0.22, -DL * 0.7), (RI * 0.12, -DL * 0.95), (0.0, -DL)], max(10, int(14 * q)), 'z'))
    out['struts'] = merge(*ST)
    if guard:
        GV = []; zg = DL + 0.03
        for r in (RI * 0.4, RI * 0.72, RI + 0.015):
            a = np.linspace(0, 2 * math.pi, max(12, int(28 * q * r / 0.4)), endpoint=False)
            GV.append(loop_tube(np.c_[r * np.cos(a), r * np.sin(a), np.full(len(a), zg)], 0.005, 5))
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            GV.append(tube([(0.03 * math.cos(a), 0.03 * math.sin(a), zg), ((RI + 0.02) * math.cos(a), (RI + 0.02) * math.sin(a), zg - 0.008)], 0.005, 5, step=0.12))
        out['guard'] = merge(*GV)
    return out


def lbox(c, size, ch=0.004, R=None, step=0.4):
    """chamfered box split into pieces no longer than step along its longest axis (no long thin triangles: PFX-M01)"""
    size = np.asarray(size, float); ax = int(np.argmax(size)); n = max(1, int(math.ceil(size[ax] / step)))
    if n == 1: return cbox(c, size, ch, R)
    out = []; s = size.copy(); s[ax] = size[ax] / n
    for k in range(n):
        off = np.zeros(3); off[ax] = -size[ax] / 2 + s[ax] * (k + 0.5)
        if R is not None: off = np.asarray(R) @ off
        out.append(cbox(np.asarray(c, float) + off, s, ch, R))
    return merge(*out)
