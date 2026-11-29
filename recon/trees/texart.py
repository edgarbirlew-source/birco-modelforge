"""Procedural texture painter for the ModelForge tree library (no photos, no AI images, no third-party textures).

bark(kind, ...)   -> tileable bark albedo (RGB) + normal map + height, one recipe per bark family
leaf_atlas(sp)    -> 2x2 atlas RGBA (front spray, back spray, bloom/fruit spray, tuft/single) + normal map

Everything is drawn from botanical descriptions (leaf outline, lobing, margin, venation, arrangement, bark pattern);
see recon/trees/SPECIES.md for the sources each species preset follows.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# ---------------------------------------------------------------- periodic noise (tileable)
def _lattice(p, seed):
    r = np.random.default_rng(seed)
    return r.random((p, p))


def pnoise(w, h, px, py, seed=0):
    """periodic value noise, px x py cells over the image; smooth (quintic) interpolation; wraps both ways"""
    g = _lattice(max(px, py), seed)[:py, :px]
    y = np.linspace(0, py, h, endpoint=False)[:, None]; x = np.linspace(0, px, w, endpoint=False)[None, :]
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); xf, yf = x - xi, y - yi
    q = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    u, v = q(xf), q(yf)
    x0, x1, y0, y1 = xi % px, (xi + 1) % px, yi % py, (yi + 1) % py
    a, b, c, d = g[y0, x0], g[y0, x1], g[y1, x0], g[y1, x1]
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def pfbm(w, h, px, py, oct=5, seed=0, gain=.5):
    s, a, tot = 0, 1.0, 0
    for o in range(oct):
        s = s + a * pnoise(w, h, px * 2 ** o, py * 2 ** o, seed + 17 * o); tot += a; a *= gain
    return s / tot


def warp(f, dx, dy):
    """sample image f at (x+dx, y+dy) pixels, wrapping (bilinear)"""
    h, w = f.shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    xs, ys = (x + dx) % w, (y + dy) % h
    x0, y0 = np.floor(xs).astype(int), np.floor(ys).astype(int); fx, fy = xs - x0, ys - y0
    x1, y1 = (x0 + 1) % w, (y0 + 1) % h
    return (f[y0, x0] * (1 - fx) + f[y0, x1] * fx) * (1 - fy) + (f[y1, x0] * (1 - fx) + f[y1, x1] * fx) * fy


def pvoronoi(w, h, n, seed=0, sy=1.0):
    """periodic Voronoi: returns F1, F2 distances (in cell units) and cell id. sy>1 stretches cells vertically"""
    r = np.random.default_rng(seed); pts = r.random((n, 2))
    y, x = np.mgrid[0:h, 0:w].astype(float); x /= w; y /= h
    F1 = np.full((h, w), 9.0); F2 = np.full((h, w), 9.0); ID = np.zeros((h, w), int)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(x - px); dx = np.minimum(dx, 1 - dx)
        dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy)
        d = np.sqrt(dx * dx + (dy / sy) ** 2) * math.sqrt(n)
        m1 = d < F1
        F2 = np.where(m1, F1, np.minimum(F2, d)); ID = np.where(m1, i, ID); F1 = np.where(m1, d, F1)
    return F1, F2, ID


def normal_from_height(hgt, strength=4.0):
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * .5 * strength
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * .5 * strength
    n = np.dstack([-gx, -gy, np.ones_like(hgt)])     # both derivatives follow increasing glTF UV coordinates
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * .5 + .5) * 255).astype(np.uint8)


def ramp(t, stops):
    """t in 0..1 -> rgb by colour stops [(t, (r,g,b)), ...] (sRGB 0-255)"""
    t = np.clip(t, 0, 1); out = np.zeros(t.shape + (3,))
    ts = [s[0] for s in stops]; cs = [np.array(s[1], float) for s in stops]
    for i in range(len(stops) - 1):
        m = (t >= ts[i]) & (t <= ts[i + 1]); k = ((t - ts[i]) / max(1e-6, ts[i + 1] - ts[i]))[..., None]
        out = np.where(m[..., None], cs[i] * (1 - k) + cs[i + 1] * k, out)
    return out


# ---------------------------------------------------------------- bark
def cells(W, H, n, seed, sy=1.0, wamp=0.0, wfreq=3):
    """periodic Voronoi on domain-warped coords. returns F1, F2 (cell units), ID"""
    r = np.random.default_rng(seed); pts = r.random((n, 2))
    y, x = np.mgrid[0:H, 0:W].astype(float); x /= W; y /= H
    if wamp:
        x = x + (pfbm(W, H, wfreq, wfreq, 3, seed + 11) - .5) * wamp
        y = y + (pfbm(W, H, wfreq, wfreq, 3, seed + 12) - .5) * wamp
    F1 = np.full((H, W), 9.0); F2 = np.full((H, W), 9.0); ID = np.zeros((H, W), int)
    k = math.sqrt(n)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(x - px) % 1; dx = np.minimum(dx, 1 - dx)
        dy = np.abs(y - py) % 1; dy = np.minimum(dy, 1 - dy)
        d = np.sqrt((dx * sy) ** 2 + dy ** 2) * k / math.sqrt(sy)
        m1 = d < F1
        F2 = np.where(m1, F1, np.minimum(F2, d)); ID = np.where(m1, i, ID); F1 = np.where(m1, d, F1)
    return F1, F2, ID


def smooth01(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def bark(kind, size=1024, seed=1, col=None, moss=0.0):
    """kind: furrowed | ridged_flat | blocky | plates | smooth | mottled | fibrous
    returns (albedo uint8 HxWx3, normal uint8 HxWx3). Tileable; the texture spans tile_m (preset) around and along the stem."""
    W = H = size; rs = seed * 101; c = col or {}
    fine = pfbm(W, H, 32, 32, 4, rs + 50)
    streak = pfbm(W, H, 48, 4, 3, rs + 51)                       # vertical fibre streaks
    rid = None
    if kind in ('furrowed', 'ridged_flat'):
        # long interlacing ridges (diamond pattern): Voronoi cells stretched along the stem, wide dark furrows between
        n, sy = (70, 5.0) if kind == 'furrowed' else (110, 6.5)
        F1, F2, ID = cells(W, H, n, rs, sy=sy, wamp=.06, wfreq=4)
        e = F2 - F1
        h = smooth01(e, .02, c.get('furrow', .32))                # bevelled ridge profile
        F1b, F2b, IDb = cells(W, H, 260, rs + 3, sy=2.0, wamp=.03)  # cross breaks on the ridge tops
        brk = smooth01(F2b - F1b, .0, .06)
        hgt = h * (.75 + .25 * brk) + .10 * (fine - .5) + .08 * (streak - .5) * h
        rid = ID
    elif kind == 'blocky':
        F1, F2, ID = cells(W, H, 170, rs, sy=2.6, wamp=.05, wfreq=5)
        h = smooth01(F2 - F1, .03, .22)
        hgt = h * (.85 + .3 * (np.random.default_rng(rs).random(150)[ID] - .5)) + .12 * (fine - .5) * h
        rid = ID
    elif kind == 'plates':
        F1, F2, ID = cells(W, H, 30, rs, sy=2.0, wamp=.08, wfreq=3)
        h = smooth01(F2 - F1, .02, .11)
        F1b, F2b, IDb = cells(W, H, 220, rs + 7, sy=1.3, wamp=.05)   # thin flaky layers on each plate
        layer = (np.random.default_rng(rs + 1).random(220)[IDb] * .25) * smooth01(F2b - F1b, 0, .05)
        hgt = h * (.7 + layer) + .08 * (fine - .5) * h
        rid = ID
    elif kind == 'smooth':
        hgt = .55 + .18 * (pfbm(W, H, 6, 6, 5, rs) - .5) + .06 * (fine - .5)
        F1, F2, ID = cells(W, H, 120, rs + 3, sy=.25)                # short horizontal lenticels
        hgt = hgt - .25 * (1 - smooth01(F1, .0, .12))
        hgt = hgt - .06 * np.clip(1 - np.abs(2 * pnoise(W, H, 3, 30, rs + 4) - 1) - .8, 0, 1) * 5
    elif kind == 'mottled':
        hgt = .5 + .15 * (pfbm(W, H, 6, 6, 5, rs) - .5) + .05 * (fine - .5)
        F1, F2, ID = cells(W, H, 26, rs + 2, sy=2.5, wamp=.08)
        hgt = hgt + smooth01(F2 - F1, 0, .03) * .06
        rid = ID
    elif kind == 'fibrous':
        F1, F2, ID = cells(W, H, 90, rs, sy=12.0, wamp=.05, wfreq=3)
        h = smooth01(F2 - F1, .0, .25)
        hgt = h * .8 + .2 * streak
        rid = ID
    else:
        raise ValueError(kind)
    hgt = (hgt - hgt.min()) / (np.ptp(hgt) + 1e-9)
    stops = c.get('stops') or [(0, (40, 33, 28)), (.45, (92, 82, 72)), (1, (140, 130, 118))]
    alb = ramp(hgt, stops)
    var = pfbm(W, H, 4, 4, 4, rs + 9)[..., None]
    alb = alb * (.85 + .3 * var) * (.92 + .16 * fine[..., None])
    if rid is not None:          # each ridge / plate / block slightly different in tone
        tone = np.random.default_rng(rs + 2).random(int(rid.max()) + 1)[rid][..., None]
        alb = alb * (.9 + .2 * tone)
    if kind == 'mottled':
        pal = np.array(c.get('patches', [(160, 140, 115), (120, 110, 100), (175, 120, 85), (200, 180, 150)]), float)
        pick = np.random.default_rng(rs).integers(0, len(pal), 400)[rid]
        alb = alb * .3 + pal[pick] * .7 * (.9 + .2 * var)
    if kind == 'plates':
        face = np.array(c.get('plate', (122, 72, 48)), float); grey = np.array(c.get('weather', (110, 100, 92)), float)
        g = np.random.default_rng(rs + 1).random(int(rid.max()) + 1)[rid][..., None]
        top = (face * (1 - .5 * g) + grey * .5 * g) * (.85 + .3 * fine[..., None])
        m = smooth01(hgt, .3, .5)[..., None]
        alb = alb * (1 - m) + top * m
    if moss > 0:                 # lichen / moss patches (mostly on ridge tops: lichen, in furrows: moss)
        mm = smooth01(pfbm(W, H, 5, 5, 5, rs + 30), 1 - moss, 1.12 - moss)
        lich = np.array(c.get('lichen', (150, 158, 130)), float)
        alb = alb * (1 - .55 * mm[..., None]) + lich * .55 * mm[..., None]
    cavity = c.get('cavity_albedo', .55)
    alb = alb * (1 - cavity + cavity * smooth01(hgt, 0, .55))[..., None]
    alb = np.clip(alb, 0, 255).astype(np.uint8)
    nrm = normal_from_height(hgt, c.get('normal', 7.0) * size / 1024)
    return alb, nrm


# ---------------------------------------------------------------- leaf outlines (leaf space: base (0,0), tip (0,1))
def _saw(t, n, amp):
    f = (t * n) % 1.0
    return amp * (f - .5) * 2 * (f < .8) + amp * (1 - (f - .8) / .2 * 2) * (f >= .8)


def outline_pinnate(L, nl=200, seed=0):
    """half-width profile leaf (elliptic, ovate, obovate, lanceolate, pinnately lobed). returns Nx2 polygon"""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, nl)
    w = L.get('w', .35)
    a = L.get('widest', .5)                      # where the blade is widest (0..1)
    # blade envelope: beta-like curve with chosen widest point
    p = math.log(.5) / math.log(max(1e-3, a)) if a != .5 else 1.0
    tt = t ** p
    env = np.sin(math.pi * tt) ** L.get('round', .8)
    if L.get('acuminate', 0):                    # drip tip
        env *= 1 - L['acuminate'] * np.clip((t - .75) / .25, 0, 1) ** 1.5
    if L.get('base_cut', 0):                     # truncate / cordate base
        env = np.maximum(env, L['base_cut'] * (t < .12) * np.sin(math.pi * np.clip(t / .12, 0, 1) * .5))
    sides = []
    for s in (-1, 1):
        hw = w * env
        if L.get('lobes', 0):
            nlob = L['lobes']; d = L.get('depth', .5); ph = L.get('phase', .25) + (.07 if s > 0 else 0) + r.uniform(-.03, .03)
            lt = np.clip((t - L.get('lobe_start', .1)) / (L.get('lobe_end', .95) - L.get('lobe_start', .1)), 0, 1)
            wave = .5 - .5 * np.cos(2 * math.pi * (lt * nlob + ph))
            if L.get('pointed'):
                wave = wave ** 2.2
            else:
                wave = wave ** .6
            hw = hw * (1 - d + d * wave) * (lt > 0) + hw * (1 - d * .4) * (lt <= 0)
        if L.get('teeth', 0):
            hw = hw * (1 + _saw(t, L['teeth'], L.get('tooth', .04)) * (t > .1))
        x = s * hw; y = t + L.get('lean', .08) * np.abs(x)       # lobes lean toward the tip
        if L.get('notch', 0):                     # tulip poplar notched tip
            y = y - L['notch'] * np.clip(1 - np.abs(x) / (w * .6), 0, 1) ** 2 * (t > .7)
        sides.append(np.stack([x, y], 1))
    pts = np.vstack([sides[0], sides[1][::-1]])
    return pts


def outline_palmate(L, nl=720, seed=0):
    """polar outline around the petiole point for palmate leaves (maple, sweetgum, tulip poplar)."""
    r = np.random.default_rng(seed)
    th = np.linspace(-math.pi, math.pi, nl)
    R = np.full(nl, L.get('core', .32))
    for (ang, ln, wd) in L['lobe_list']:         # angle from tip (deg), length, angular half-width (deg)
        a = math.radians(ang + r.uniform(-3, 3)); wdr = math.radians(wd)
        d = np.angle(np.exp(1j * (th - a)))
        prof = np.clip(1 - (np.abs(d) / wdr), 0, 1)
        prof = prof ** L.get('sharp', 1.6) if L.get('pointed', True) else np.sqrt(prof)
        R = np.maximum(R, ln * (.15 + .85 * prof) * (np.abs(d) < wdr) + 0)
    if L.get('teeth', 0):
        R = R * (1 + _saw((th + math.pi) / (2 * math.pi), L['teeth'], L.get('tooth', .025)))
    # cut the back (petiole side)
    back = np.abs(np.angle(np.exp(1j * (th - math.pi))))
    R = R * np.clip(back / math.radians(L.get('sinus', 18)), .05, 1) ** .4
    x = R * np.sin(th); y = R * np.cos(th) + L.get('cy', .38)
    return np.stack([x, y], 1)


def _blade_veins(L):
    """vein polylines in leaf space"""
    V = [[(0, -.06), (0, .99)]]
    if L.get('palmate'):
        V = []
        for (ang, ln, wd) in L['lobe_list']:
            a = math.radians(ang); V.append([(0, L.get('cy', .38)), (ln * .95 * math.sin(a), L.get('cy', .38) + ln * .95 * math.cos(a))])
        V.append([(0, -.06), (0, L.get('cy', .38))])
        return V
    n = L.get('veins', 7)
    for i in range(1, n + 1):
        t = i / (n + 1)
        for s in (-1, 1):
            ang = math.radians(L.get('vein_ang', 50))
            l = L.get('w', .35) * 1.05 * math.sin(math.pi * min(.98, t ** .9))
            V.append([(0, t), (s * l * math.sin(ang) * .9, t + l * math.cos(ang) * .7), (s * l * math.sin(ang), t + l * math.cos(ang) * 1.1)])
    return V


# ---------------------------------------------------------------- drawing a spray
class Canvas:
    """supersampled RGBA canvas + height channel"""
    def __init__(self, S, ss=2):
        self.S, self.ss = S, ss; N = S * ss
        self.rgb = Image.new('RGB', (N, N), (0, 0, 0)); self.a = Image.new('L', (N, N), 0); self.h = Image.new('L', (N, N), 0)
        self.d, self.da, self.dh = ImageDraw.Draw(self.rgb), ImageDraw.Draw(self.a), ImageDraw.Draw(self.h)

    def P(self, pts):           # cell coords 0..1 (y up) -> pixels
        N = self.S * self.ss
        return [(float(x) * N, (1 - float(y)) * N) for x, y in pts]

    def poly(self, pts, col, height=160):
        q = self.P(pts); self.d.polygon(q, fill=tuple(int(c) for c in col)); self.da.polygon(q, fill=255); self.dh.polygon(q, fill=height)

    def line(self, pts, col, wpx, height=200):
        q = self.P(pts); w = max(1, int(wpx * self.ss))
        self.d.line(q, fill=tuple(int(c) for c in col), width=w, joint='curve'); self.da.line(q, fill=255, width=w, joint='curve'); self.dh.line(q, fill=height, width=w, joint='curve')

    def ellipse(self, c, r, col, height=200):
        (x, y), = self.P([c]); rr = r * self.S * self.ss
        self.d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(int(v) for v in col)); self.da.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255); self.dh.ellipse([x - rr, y - rr, x + rr, y + rr], fill=height)

    def done(self):
        S = self.S
        return (np.array(self.rgb.resize((S, S), Image.LANCZOS)), np.array(self.a.resize((S, S), Image.LANCZOS)),
                np.array(self.h.resize((S, S), Image.LANCZOS)).astype(float) / 255)


def _xf(pts, at, ang, size, flip=1):
    c, s = math.cos(ang), math.sin(ang)
    p = np.asarray(pts, float) * size; p[:, 0] *= flip
    return np.stack([at[0] + p[:, 0] * c - p[:, 1] * s, at[1] + p[:, 0] * s + p[:, 1] * c], 1)


def draw_leaf(cv, L, at, ang, size, rng, back=False, tint=None):
    """one leaf with petiole, blade shading, veins. leaf space y along the midrib"""
    pts = outline_palmate(L, seed=int(rng.integers(1 << 30))) if L.get('palmate') else outline_pinnate(L, seed=int(rng.integers(1 << 30)))
    pet = L.get('petiole', .15)
    flip = -1 if rng.random() < .5 else 1
    a0 = np.array(at); d = np.array([-math.sin(ang), math.cos(ang)])
    base = a0 + d * pet * size
    pc = np.array(L.get('petiole_col', (95, 105, 45)), float)
    cv.line([a0, base + d * .02 * size], pc * (.8 if back else 1), max(1.5, size * cv.S * .018), 150)
    col = np.array(L['back' if back else 'front'], float)
    var = rng.normal(0, 1, 3) * np.array(L.get('var', (8, 10, 6))) + (tint if tint is not None else 0)
    col = np.clip(col + var, 0, 255)
    P = _xf(pts, base, ang, size, flip)
    cv.poly(P, col * .92, 150)
    # inner lighter blade (gives a soft shaded edge + bulge)
    Pin = _xf(pts * np.array([.86, .93]) + np.array([0, .03]), base, ang, size, flip)
    cv.poly(Pin, np.clip(col * 1.0, 0, 255), 175)
    Pin2 = _xf(pts * np.array([.6, .8]) + np.array([0, .08]), base, ang, size, flip)
    cv.poly(Pin2, np.clip(col * 1.06, 0, 255), 190)
    vc = np.clip(col * np.array(L.get('vein_mul', (1.18, 1.15, 1.05))) + (8 if back else 0), 0, 255)
    for k, v in enumerate(_blade_veins(L)):
        V = _xf(v, base, ang, size, flip)
        cv.line(V, vc, max(1, size * cv.S * (.012 if k == 0 else .006)), 120)


def _shoot(p0, ang, length, rng, n=12, bend=.15):
    """polyline shoot from p0 leaving at angle ang (radians from vertical, + = left)"""
    pts = []; p = np.array(p0, float); a = ang; dl = length / (n - 1)
    for i in range(n):
        pts.append(p.copy()); a += rng.normal(0, .05) - bend * a * .08
        p = p + np.array([-math.sin(a), math.cos(a)]) * dl
    return pts


def spray(S, sp, rng, mode='front'):
    """draw one leafy branchlet cluster (main shoot + side shoots, leaves at true size) filling the cell.
    mode front|back|bloom|fruit. Leaf size = leaf_len / cell_m of the cell."""
    cv = Canvas(S)
    L = sp['leaf']; arr = sp.get('arrange', 'alternate')
    tw = np.array(sp.get('twig_col', (90, 70, 55)), float)
    cm = sp['cell_m']; size = sp['leaf_len'] / cm
    n = sp.get('spray_leaves', 7)
    main = _shoot((.5, .02), rng.normal(0, .08), .62, rng, 16)
    shoots = [(main, 0)]
    ns = sp.get('shoots', 4)
    for i in range(ns):
        t = .25 + .6 * (i + rng.uniform(.1, .9)) / ns
        k = int(t * 15); side = 1 if i % 2 else -1
        if arr == 'opposite' and i % 2: k = shoots[-1][1]
        a = side * math.radians(rng.uniform(32, 50))
        shoots.append((_shoot(main[k], a, (.62 - t * .5) * rng.uniform(.75, 1.0) + .12, rng, 12), k))
    for (pts, k0) in list(shoots[1:]):
        for j in range(sp.get('sub', 2)):
            t = .35 + .5 * (j + rng.uniform(.1, .9)) / max(1, sp.get('sub', 2)); k = int(t * (len(pts) - 1))
            dv = np.array(pts[min(len(pts) - 1, k + 1)]) - np.array(pts[k - 1]); sa = math.atan2(-dv[0], dv[1])
            shoots.append((_shoot(pts[k], sa + (1 if j % 2 else -1) * math.radians(rng.uniform(30, 50)), rng.uniform(.12, .2), rng, 8), k))
    leaf_draws = []
    for si, (pts, k0) in enumerate(shoots):
        w = S * (.009 if si == 0 else .006)
        cv.line(pts, tw, w, 210)
        m = len(pts); nn = max(2, int(round(n * (1.0 if si == 0 else .7 if si <= ns else .4))))
        nodes = np.linspace(.2, 1.0, nn)
        if arr == 'tip_whorl': nodes = np.concatenate([np.linspace(.3, .7, max(1, nn // 3)), np.full(nn - max(1, nn // 3), 1.0)])
        for i, t in enumerate(nodes):
            k = min(m - 1, int(t * (m - 1))); p = np.array(pts[k])
            dv = np.array(pts[min(m - 1, k + 1)]) - np.array(pts[max(0, k - 1)]); sa = math.atan2(-dv[0], dv[1])
            if arr == 'opposite': sides = [-1, 1]
            elif arr == 'tip_whorl' and t >= 1.0: sides = [None]
            else: sides = [1 if (i + si) % 2 else -1]
            for s_ in sides:
                if s_ is None: ang = sa + rng.uniform(-1.4, 1.4)
                else: ang = sa + s_ * math.radians(rng.uniform(38, 65) * (1.1 - .35 * t)) + rng.normal(0, .1)
                sz = size * rng.uniform(.8, 1.1) * (.7 + .35 * t if arr != 'tip_whorl' else 1)
                leaf_draws.append((p, ang, sz, int(rng.integers(1 << 30)), t))
    for (p, ang, sz, sd, t) in leaf_draws:
        tint = np.array(sp.get('young_tint', (0, 0, 0))) * (t > .85)
        draw_leaf(cv, L, p, ang, sz, np.random.default_rng(sd), back=(mode == 'back'), tint=tint)
    twigs = [pt for pts, _ in shoots for pt in pts]
    if mode == 'bloom' and sp.get('bloom'):
        draw_bloom(cv, dict(sp['bloom'], size=sp['bloom'].get('size', .1) / cm), twigs, rng, shoots)
    if mode == 'fruit' and sp.get('fruit'):
        draw_fruit(cv, dict(sp['fruit'], size=sp['fruit'].get('size', .03) / cm), twigs, rng)
    return cv.done()


def draw_bloom(cv, B, twig, rng, shoots=None):
    kind = B['kind']
    if kind == 'dogwood':         # 4 white bracts, notched tips, green-yellow button of tiny flowers
        for k in range(B.get('n', 4)):
            c = np.array(shoots[k % len(shoots)][0][-1]) + rng.normal(0, .01, 2) if shoots else np.array([.25 + rng.random() * .5, .35 + rng.random() * .55])
            r = B.get('size', .11) * rng.uniform(.85, 1.1); rot = rng.uniform(0, math.pi)
            for j in range(4):
                a = rot + j * math.pi / 2
                br = outline_pinnate(dict(w=.42, widest=.65, round=.7), 60)
                br[:, 1] = br[:, 1] - .07 * (np.abs(br[:, 0]) < .08) * (br[:, 1] > .85)     # notch at the tip
                P = _xf(br, c, a, r, 1)
                cv.poly(P, np.array(B.get('col', (246, 244, 236))) * rng.uniform(.93, 1.0), 200)
                tip = _xf([(0, .93)], c, a, r)[0]
                cv.ellipse(tip, r * .035, B.get('notch_col', (150, 90, 90)), 190)
            cv.ellipse(c, r * .12, (165, 175, 70), 230)
            for q in range(10):
                cv.ellipse(c + rng.normal(0, r * .05, 2), r * .025, (200, 200, 90), 240)
    elif kind == 'magnolia':      # big cup of 6-12 creamy white tepals
        c = np.array(shoots[0][0][-1]) if shoots else np.array([.5, .62]); r = B.get('size', .2)
        for j in range(9):
            a = math.radians(-70 + j * 140 / 8) + rng.normal(0, .05)
            te = outline_pinnate(dict(w=.4, widest=.6, round=.6), 60)
            cv.poly(_xf(te, c, a, r * rng.uniform(.85, 1.05)), np.array((244, 240, 222)) * rng.uniform(.9, 1), 210)
        cv.ellipse(c + np.array([0, r * .15]), r * .1, (190, 170, 120), 240)
    elif kind == 'panicle':       # crape myrtle: cone of crinkled florets
        c0 = np.array([.5, .5])
        for q in range(B.get('n', 140)):
            t = rng.random(); y = .35 + t * .55; wdt = .22 * (1 - t) + .04
            p = np.array([.5 + rng.uniform(-wdt, wdt), y])
            col = np.array(B['col']) * rng.uniform(.8, 1.08)
            for j in range(6):
                a = j * math.pi / 3 + rng.random()
                cv.ellipse(p + np.array([math.cos(a), math.sin(a)]) * .012, .011, col, 200)


def draw_fruit(cv, F, twig, rng):
    kind = F['kind']
    for q in range(F.get('n', 3)):
        k = int(rng.integers(0, len(twig))); p = np.array(twig[k]) + np.array([rng.uniform(-.05, .05), rng.uniform(-.08, -.02)])
        if kind == 'gumball':     # sweetgum: spiky ball on a long stalk
            cv.line([twig[k], p], (95, 85, 55), cv.S * .006, 150)
            r = F.get('size', .05)
            col = np.array(F.get('col', (95, 110, 50)))
            for j in range(26):
                a = j / 26 * 2 * math.pi
                cv.line([p, p + np.array([math.cos(a), math.sin(a)]) * r * 1.25], col * .8, cv.S * .006, 200)
            cv.ellipse(p, r, col, 230)
        elif kind == 'acorn':
            r = F.get('size', .03); c = np.array(F.get('col', (150, 110, 60)))
            cv.ellipse(p, r * .9, c, 220)
            cv.ellipse(p + np.array([0, r * .5]), r * .8, (115, 95, 60), 230)
        elif kind == 'cone':
            r = F.get('size', .06)
            cv.ellipse(p, r, (130, 95, 60), 220)
        elif kind == 'drupe':     # dogwood red fruit clusters
            for j in range(4):
                cv.ellipse(p + rng.normal(0, .012, 2), F.get('size', .015), F.get('col', (200, 30, 30)), 230)


# ---------------------------------------------------------------- needles / scale foliage
def needle_tuft(S, sp, rng, mode='front'):
    """pine shoot: fascicles of long needles radiating from a twig, seen from the side"""
    cv = Canvas(S); N = sp['needle']
    tw = np.array(sp.get('twig_col', (120, 90, 60)), float)
    twig = [(.5 + .02 * math.sin(t * 4), .05 + .55 * t) for t in np.linspace(0, 1, 12)]
    cv.line(twig, tw, S * .018, 200)
    col0 = np.array(N['col'], float) * (1.08 if mode == 'back' else 1)
    nf = N.get('fascicles', 70); ln = N.get('len', .42)
    for i in range(nf):
        t = (i / nf) ** .8; k = min(11, int(t * 11)); p = np.array(twig[k])
        up = math.radians(rng.uniform(-75, 75) * (1 - .55 * t))       # tips point forward/up near the tip
        for j in range(N.get('per', 3)):
            a = up + rng.normal(0, .12)
            l = ln * rng.uniform(.75, 1.0) * (.75 + .25 * t)
            mid = p + np.array([-math.sin(a), math.cos(a)]) * l * .5 + rng.normal(0, .01, 2)
            end = p + np.array([-math.sin(a + rng.normal(0, .08)), math.cos(a)]) * l
            c = np.clip(col0 * rng.uniform(.8, 1.15), 0, 255)
            cv.line([p, mid, end], c, S * N.get('w', .0035), int(rng.integers(150, 240)))
    # bud at the tip
    cv.ellipse(twig[-1], .018, (150, 120, 80), 240)
    return cv.done()


def scale_spray(S, sp, rng, mode='front'):
    """flattened fern-like spray of scale/feathery foliage (cedar, cypress, bald cypress feathery needles)"""
    cv = Canvas(S); N = sp['needle']
    col0 = np.array(N['col'], float)

    def branch(p, ang, ln, lev):
        e = p + np.array([-math.sin(ang), math.cos(ang)]) * ln
        c = np.clip(col0 * rng.uniform(.82, 1.12) * (1.06 if mode == 'back' else 1), 0, 255)
        if N.get('feather'):      # bald cypress: two ranks of flat needles along each branchlet
            cv.line([p, e], (130, 110, 70), S * .004, 180)
            for t in np.linspace(.05, 1, int(ln * 120)):
                q = p + (e - p) * t
                for s in (-1, 1):
                    a2 = ang + s * math.radians(75)
                    cv.line([q, q + np.array([-math.sin(a2), math.cos(a2)]) * N.get('nl', .03)], c, S * .0035, 200)
        else:
            cv.line([p, e], c, S * N.get('w', .012) * (1.3 if lev == 0 else 1), 210)
        if lev < N.get('levels', 3):
            for t in np.linspace(.2, .95, N.get('kids', 6)):
                q = p + (e - p) * t
                for s in (-1, 1):
                    branch(q, ang + s * math.radians(rng.uniform(40, 60)), ln * N.get('shrink', .38) * (1.15 - t * .6), lev + 1)
    branch(np.array([.5, .03]), rng.normal(0, .1), .9, 0)
    return cv.done()


def leaf_atlas(sp, S=1024, seed=3):
    """2x2 atlas: [front spray | back spray] / [bloom or fruit spray | front spray b]  -> rgba (2S x 2S x 4), normal"""
    rng = np.random.default_rng(seed)
    fol = sp.get('foliage', 'broadleaf')
    fn = spray if fol == 'broadleaf' else needle_tuft if fol == 'needle' else scale_spray
    cells = []
    s1 = np.random.default_rng(seed + 1)
    cells.append(fn(S, sp, np.random.default_rng(seed + 1), 'front'))
    cells.append(fn(S, sp, np.random.default_rng(seed + 1), 'back'))             # same shape, underside colours
    m3 = 'bloom' if sp.get('bloom') else 'fruit' if sp.get('fruit') else 'front'
    cells.append(fn(S, sp, np.random.default_rng(seed + 2), m3) if fol == 'broadleaf' else fn(S, sp, np.random.default_rng(seed + 2), 'front'))
    cells.append(fn(S, sp, np.random.default_rng(seed + 3), 'front'))
    rgba = np.zeros((2 * S, 2 * S, 4), np.uint8); hgt = np.zeros((2 * S, 2 * S))
    for i, (rgb, a, h) in enumerate(cells):
        y0, x0 = (i // 2) * S, (i % 2) * S
        # bleed colour outward so mip-maps don't fringe dark
        rgbf = rgb.astype(float); af = (a > 8).astype(float)
        im = Image.fromarray(rgb)
        for _ in range(6):
            blur = np.array(im.filter(ImageFilter.MaxFilter(5))).astype(float)
            rgbf = np.where(af[..., None] > 0, rgbf, blur); im = Image.fromarray(rgbf.astype(np.uint8))
        rgba[y0:y0 + S, x0:x0 + S, :3] = rgbf.astype(np.uint8); rgba[y0:y0 + S, x0:x0 + S, 3] = a
        hgt[y0:y0 + S, x0:x0 + S] = h
    # top-left cell of the atlas is cell 0 (image row 0 = v 1 in glTF? no: glTF v=0 is the TOP row of the image)
    nrm = normal_from_height(np.array(Image.fromarray((hgt * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255, 3.0)
    return rgba, nrm
