"""ModelForge plant toolkit (2026-11-29, landscape library lane 3: shrubs, flowers, grass, desert, wetland).

Real plant parts instead of blobs: every leaf, petal, sepal and grass blade is its own shaped surface (outline by species,
folded along the midrib, arched, twisted), placed on real stems. One shared detail atlas (veins, midribs, floret dots,
blade lines) is drawn in greyscale and tinted per part by vertex colour, so a species' colour is data, not a new texture.
Everything is numpy, no Blender; metres, Y up.

GLB layout matches the scenery kits (recon/scenery/scnlib.py): a node per variant, under it <variant>__lod<k>__<part>,
so a game loader (car-game src/mfkit.js) can pick a LOD by name. Two materials: 'leaf' (double-sided, atlas) and 'wood'
(stems, bark, soil, single-sided, atlas). LOD0 = close-up detail (under 100k tris, rule R8), LOD1 = fewer, larger parts,
LOD2 = a dark core plus a few hundred large parts for distance and mass instancing.
"""
import io, json, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def lin(c):
    """sRGB hex or (r,g,b 0-1) -> linear rgb array"""
    if isinstance(c, int): c = [((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255]
    return np.array(c, float) ** 2.2


def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-12)


def basis(d, up=(0, 1, 0)):
    """orthonormal frame with X along d, Z as close to up as possible"""
    x = unit(d); up = np.asarray(up, float)
    if abs(np.dot(x, unit(up))) > .97: up = np.array([1., 0, 0]) if abs(x[0]) < .9 else np.array([0, 0, 1.])
    y = unit(np.cross(up, x)); z = np.cross(x, y); return x, y, z


def rotv(v, axis, ang):
    """Rodrigues rotation"""
    k = unit(axis); v = np.asarray(v, float)
    return v * math.cos(ang) + np.cross(k, v) * math.sin(ang) + k * np.dot(k, v) * (1 - math.cos(ang))


# ------------------------------------------------------------------------------------------------ atlas (4 x 4 tiles)
TILE = 256; GRID = 4
TILES = dict(leaf=0, leaf_gloss=1, leaf_small=2, needle=3, blade=4, petal=5, petal_vein=6, disc=7,
             bark=8, stem=9, soil=10, pad=11, spike=12, succulent=13, plume=14, sepal=15)


def tile_uv(name, u, v):
    """map u,v in 0..1 to the atlas tile (inset half a texel ring so mips don't bleed)"""
    i = TILES[name]; tx, ty = i % GRID, i // GRID; m = 4 / (TILE * GRID); s = 1 / GRID
    return np.stack([tx * s + m + np.clip(u, 0, 1) * (s - 2 * m), ty * s + m + np.clip(v, 0, 1) * (s - 2 * m)], -1)


def _noise(sz, sc, seed):
    r = np.random.default_rng(seed); a = r.random((sz // sc + 2, sz // sc + 2))
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((sz, sz), Image.BICUBIC); return np.asarray(im, float) / 255


def make_atlas(seed=11):
    """greyscale-ish detail atlas; vertex colour supplies the hue. Values sit near 1.0 so a tinted part keeps its colour."""
    S = TILE; A = np.ones((S * GRID, S * GRID, 3))
    yy, xx = np.mgrid[0:S, 0:S] / (S - 1.0)           # xx = across (u), yy = along (v, 0 = base)
    def put(name, img):
        i = TILES[name]; tx, ty = i % GRID, i // GRID; A[ty * S:(ty + 1) * S, tx * S:(tx + 1) * S] = img
    n1, n2 = _noise(S, 6, seed), _noise(S, 24, seed + 1)
    def leafimg(vein_n=7, gloss=0., small=False):
        c = np.abs(xx - .5) * 2                           # 0 at midrib, 1 at margin
        mid = np.exp(-((xx - .5) / .018) ** 2)
        lat = 0
        for k in range(1, vein_n + 1):                    # lateral veins run from midrib toward margin and tip
            t0 = k / (vein_n + 1) * .95
            d = yy - (t0 + c * .22)
            lat = np.maximum(lat, np.exp(-(d / .010) ** 2) * (c < .92) * (1 - c * .6))
        base = .78 + .10 * n1 + .06 * n2 - .10 * c ** 3 + .06 * (1 - yy)
        img = base + .22 * mid + (0 if small else .12) * lat
        img += gloss * .5 * np.exp(-((xx - .40) / .10) ** 2) * (.6 + .4 * np.sin(yy * 3.1))
        return np.repeat(np.clip(img, 0, 1.25)[..., None], 3, -1) * np.array([1, 1.02, .97])
    put('leaf', leafimg(7)); put('leaf_gloss', leafimg(8, .22)); put('leaf_small', leafimg(3, .1, True))
    put('needle', np.repeat((.85 + .1 * n1 + .1 * np.exp(-((xx - .5) / .08) ** 2))[..., None], 3, -1))
    lines = .5 + .5 * np.sin(xx * math.pi * 14 + n2 * 2)
    put('blade', np.repeat((.80 + .08 * lines + .08 * n1 + .10 * np.exp(-((xx - .5) / .05) ** 2) - .06 * (1 - yy) ** 4)[..., None], 3, -1))
    pv = .90 + .05 * np.sin(xx * math.pi * 22 + yy * 2) * (yy < .9) + .05 * n1
    put('petal', np.repeat((pv - .10 * (1 - yy) ** 6)[..., None], 3, -1))
    veins = np.exp(-(((xx - .5) * 18 + 0.0) % 2 - 1) ** 2 / .08) * (1 - yy) ** .6
    put('petal_vein', np.repeat((.95 - .30 * veins + .04 * n1)[..., None], 3, -1))
    # disc florets: phyllotaxis dots in a square tile (u,v = position on the disc)
    d = np.ones((S, S)) * .62; im = Image.fromarray((d * 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
    for k in range(900):
        r = math.sqrt(k / 900) * S * .72; a = k * 2.39996
        x, y = S / 2 + r * math.cos(a), S / 2 + r * math.sin(a); s = 2.0 + 1.6 * (r / S)
        dr.ellipse([x - s, y - s, x + s, y + s], fill=int(255 * (.95 + .05 * math.sin(k))))
    put('disc', np.repeat(np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), float)[..., None] / 255, 3, -1))
    bark = .70 + .18 * _noise(S, 3, seed + 3) * np.abs(np.sin(xx * math.pi * 9 + _noise(S, 16, seed + 4) * 3)) + .1 * n2
    put('bark', np.repeat(bark[..., None], 3, -1))
    put('stem', np.repeat((.88 + .08 * np.sin(xx * math.pi * 6) + .04 * n1)[..., None], 3, -1))
    soil = .62 + .25 * _noise(S, 2, seed + 5) + .18 * _noise(S, 9, seed + 6)
    put('soil', np.repeat(soil[..., None], 3, -1))
    rr = np.hypot(xx - .5, yy - .5) * 2; ang = np.arctan2(yy - .5, xx - .5)
    padv = .82 + .08 * n1 + .10 * np.exp(-((np.sin(ang * 11) * rr) / .02) ** 2) * (rr < .95) - .08 * rr ** 4
    put('pad', np.repeat(padv[..., None], 3, -1))
    put('spike', np.repeat((.80 + .2 * ((np.sin(yy * math.pi * 40) > .3) * (np.abs(xx - .5) < .4)) + .05 * n1)[..., None], 3, -1))
    put('succulent', np.repeat((.86 + .06 * n2 + .08 * (1 - np.abs(xx - .5) * 2) ** 2 + .05 * (_noise(S, 5, seed + 9) > .72))[..., None], 3, -1))
    put('plume', np.repeat((.85 + .15 * _noise(S, 2, seed + 7))[..., None], 3, -1))
    put('sepal', leafimg(3, .05))
    img = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)); b = io.BytesIO(); img.save(b, 'PNG', optimize=True)
    return b.getvalue(), img


# ------------------------------------------------------------------------------------------------ cut-out leaf atlas (RGBA)
CUT = dict(elliptic=0, ovate=1, obovate=2, lanceolate=3, holly=4, linear=5, cordate=6, serrate=7, needle=8, round=9,
           sprig_opp=10, sprig_alt=11, sprig_needle=12, fern=13, palmate=14, spoon=15)


def cut_uv(name, u, v):
    i = CUT[name]; tx, ty = i % GRID, i // GRID; m = 4 / (TILE * GRID); s = 1 / GRID
    return np.stack([tx * s + m + np.clip(u, 0, 1) * (s - 2 * m), ty * s + m + np.clip(v, 0, 1) * (s - 2 * m)], -1)


def _leaf_poly(kind, cx, cy0, cy1, half_w, n=48, rot=0.0):
    """outline polygon (pixel coords) of a leaf whose midrib runs from (cx,cy0) base to tip at (cx,cy1)"""
    t = np.linspace(0, 1, n)
    if kind == 'holly':   # wavy margin with sharp spines at the crests
        w = outline('elliptic', t) * .78 * (1 + .30 * np.abs(np.sin(t * math.pi * 4.5)) ** 6)
    elif kind == 'serrate':
        w = outline('ovate', t) * (1 - .07 * (np.abs(((t * 22) % 1) - .5) * 2))
    else:
        w = outline({'linear': 'lanceolate'}.get(kind, kind), t) if kind != 'needle' else np.sin(np.pi * t ** .5) ** .4 * (1 - t) ** .2
    L = cy1 - cy0; ca, sa = math.cos(rot), math.sin(rot)
    def tr(x, y):   # rotate about base
        return (cx + x * ca - y * sa, cy0 + x * sa + y * ca)
    pts = [tr(w[k] * half_w, t[k] * L) for k in range(n)] + [tr(-w[k] * half_w, t[k] * L) for k in range(n - 1, -1, -1)]
    return pts


def make_cut_atlas(seed=5):
    """RGBA atlas of leaf outlines (alpha) with veins in RGB; v = 0 at the leaf base, u across. Sprig tiles hold a whole
    twig of leaves for LOD1/LOD2 cards."""
    S = TILE; SS = S * 4
    big = Image.new('RGBA', (SS * GRID, SS * GRID), (200, 200, 200, 0))
    det, _ = make_atlas(seed)
    detail = np.asarray(Image.open(io.BytesIO(det)).convert('L'), float) / 255
    def leaf_px(kind, tile):
        tx, ty = CUT[tile] % GRID, CUT[tile] // GRID
        mask = Image.new('L', (SS, SS), 0); d = ImageDraw.Draw(mask)
        d.polygon(_leaf_poly(kind, SS / 2, 2, SS - 3, SS / 2 - 3), fill=255)
        return tx, ty, mask
    def paint(tx, ty, mask, vein_img):
        rgb = Image.fromarray((np.clip(vein_img, 0, 1) * 255).astype(np.uint8)).resize((SS, SS), Image.BICUBIC).convert('RGB')
        tile = Image.merge('RGBA', (*rgb.split(), mask))
        big.paste(tile, (tx * SS, ty * SS))
    # detail for single leaves: reuse the vein drawing of the 'leaf'/'leaf_gloss' tiles of the detail atlas
    def dtile(name):
        i = TILES[name]; tx, ty = i % GRID, i // GRID; return detail[ty * S:(ty + 1) * S, tx * S:(tx + 1) * S]
    for kind in ('elliptic', 'ovate', 'obovate', 'lanceolate', 'holly', 'linear', 'cordate', 'serrate', 'needle', 'round'):
        tx, ty, mask = leaf_px(kind if kind != 'round' else 'round', kind)
        paint(tx, ty, mask, dtile('leaf_gloss' if kind in ('holly', 'elliptic') else 'leaf'))
    # sprigs: a twig with leaves (drawn) for cheap far cards
    rng = np.random.default_rng(seed)
    for tile, opp, kind, nleaf in (('sprig_opp', True, 'elliptic', 9), ('sprig_alt', False, 'ovate', 9), ('sprig_needle', True, 'needle', 22)):
        tx, ty = CUT[tile] % GRID, CUT[tile] // GRID
        im = Image.new('RGBA', (SS, SS), (40, 40, 30, 0)); d = ImageDraw.Draw(im)
        d.line([(SS / 2, 0), (SS / 2, SS * .96)], fill=(95, 85, 60, 255), width=10)
        for k in range(nleaf):
            t = (k + .6) / (nleaf + .4); y = t * SS * .92; sz = SS * (.30 if kind != 'needle' else .22) * (1 - .35 * t)
            for sgn in ((1, -1) if opp else ((1,) if k % 2 else (-1,))):
                rot = sgn * (.9 + .25 * rng.random()) * (1 if kind != 'needle' else 1.15)
                poly = _leaf_poly(kind, SS / 2, y, y + sz, sz * (.28 if kind != 'needle' else .06), rot=-rot)
                g = int(150 + 70 * rng.random()); d.polygon(poly, fill=(g, g, int(g * .95), 255))
                ex = SS / 2 + math.sin(rot) * sz * .5; ey = y + math.cos(rot) * sz * .5
                d.line([(SS / 2, y), (ex, ey)], fill=(int(g * 1.12), int(g * 1.12), int(g * 1.05), 255), width=3)
        if opp or kind == 'needle':
            tsz = SS * .18; d.polygon(_leaf_poly(kind, SS / 2, SS * .9, SS * .9 + tsz * .9, tsz * (.25 if kind != 'needle' else .06)), fill=(200, 200, 190, 255))
        big.paste(im, (tx * SS, ty * SS))
    out = big.resize((S * GRID, S * GRID), Image.LANCZOS)
    a = np.asarray(out).copy(); al = a[..., 3]
    # bleed colour into transparent texels so mips don't halo dark
    rgb = a[..., :3].astype(float); m = (al > 8)
    if m.any(): rgb[~m] = rgb[m].mean(0)
    a[..., :3] = rgb.astype(np.uint8)
    img = Image.fromarray(a, 'RGBA'); b = io.BytesIO(); img.save(b, 'PNG', optimize=True)
    return b.getvalue(), img


def leafcard(M, base, d, up, L, W, col, kind='elliptic', fold=.2, arch=.1, bias=None, bias_k=.45, twist=0.):
    """cut-out leaf: a 2 x 3 vertex folded card, outline from the alpha atlas (4 triangles a leaf)"""
    x, y, z = basis(d, up)
    if twist: y, z = y * math.cos(twist) + z * math.sin(twist), -y * math.sin(twist) + z * math.cos(twist)
    hw = W * .5 * (1.08 if kind != 'needle' else 1.4)
    P = []; U = []
    for t in (0., .5, 1.):
        ax = L * t * (1 - .5 * arch * t); az = -arch * L * t * t
        for s in (-1, 1):
            P.append(np.asarray(base) + x * ax + z * (az + fold * hw * .6) + y * s * hw); U.append(((s + 1) / 2, t))
    P = np.array(P); F = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]])
    N = vnormals(P, F)
    if bias is not None:
        b = unit(np.asarray(bias, float))
        if np.sum(N @ b) < 0: F = F[:, ::-1]; N = -N
        N = unit(N * (1 - bias_k) + b * bias_k)
    U = np.array(U); M.add(P, N, col, cut_uv(kind, U[:, 0], U[:, 1]), F)


# ------------------------------------------------------------------------------------------------ mesh builder
class Mesh:
    """accumulates triangles for one material; arrays are concatenated once at the end"""
    def __init__(self, mat):
        self.mat = mat; self.P, self.N, self.C, self.U, self.I = [], [], [], [], []; self.nv = 0

    def add(self, P, N, C, U, I):
        P = np.asarray(P, float); n = len(P)
        C = np.broadcast_to(np.asarray(C, float), (n, 3)) if np.ndim(C) == 1 else np.asarray(C, float)
        self.P.append(P); self.N.append(unit(N)); self.C.append(C); self.U.append(np.asarray(U, float)); self.I.append(np.asarray(I, np.int64) + self.nv)
        self.nv += n

    def arrays(self):
        if not self.P: return None
        return (np.vstack(self.P), np.vstack(self.N), np.vstack(self.C), np.vstack(self.U), np.concatenate([i.ravel() for i in self.I]))

    @property
    def tris(self):
        return sum(i.size for i in self.I) // 3


def grid_faces(nu, nv):
    """quad grid indices for (nv rows) x (nu cols) vertices, row-major"""
    I = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j * nu + i; I += [a, a + 1, a + nu + 1, a, a + nu + 1, a + nu]
    return np.array(I).reshape(-1, 3)


def vnormals(P, F):
    N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return unit(N)


# ------------------------------------------------------------------------------------------------ outlines (width 0..1 along t 0..1)
def outline(kind, t):
    t = np.asarray(t, float)
    if kind == 'elliptic': return np.sin(np.pi * t) ** .85
    if kind == 'ovate': return np.sin(np.pi * t ** .72) ** .8
    if kind == 'obovate': return np.sin(np.pi * t ** 1.45) ** .8
    if kind == 'lanceolate': return np.sin(np.pi * t ** .55) ** .9 * (1 - t) ** .25
    if kind == 'linear': return np.clip((1 - t) * 3.2, 0, 1) ** .7 * (.75 + .25 * np.clip(t * 6, 0, 1))
    if kind == 'strap': return np.clip((1 - t) * 6, 0, 1) ** .6 * (.85 + .15 * np.clip(t * 8, 0, 1))
    if kind == 'needle': return np.clip((1 - t) * 1.5, 0, 1) ** .5
    if kind == 'cordate': return np.sin(np.pi * t ** .62) ** .7 * (.55 + .45 * np.clip(t * 5, 0, 1))
    if kind == 'round': return np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1))
    if kind == 'spoon': return np.sin(np.pi * t ** 1.8) ** .6 * (.25 + .75 * np.clip(t * 1.4, 0, 1))
    if kind == 'petal_round': return np.sin(np.pi * t ** 1.25) ** .55 * (.35 + .65 * t ** .4)
    if kind == 'petal_ray': return (np.sin(np.pi * np.clip(t, 0, 1) ** .9) ** .35) * (.55 + .45 * np.clip(t * 3, 0, 1)) * (1 - .25 * (t > .93))
    if kind == 'tepal': return np.sin(np.pi * t ** .9) ** .7
    if kind == 'sword': return np.clip((1 - t) * 2.2, 0, 1) ** .9 * (.7 + .3 * np.clip(t * 10, 0, 1))
    raise KeyError(kind)


def leaf(M, base, d, up, L, W, col, kind='elliptic', fold=.25, arch=.15, curl=0., twist=0., seg=4, tile='leaf',
         bias=None, bias_k=.45, cols=3, notch=0., lobes=0):
    """one shaped leaf/petal/blade. d: midrib direction, up: face normal hint. fold: margin lift (fraction of half-width),
    arch: tip droop (fraction of length), curl: cup across, twist: radians base->tip. bias: normal blend direction (crown
    outward) so clumps shade softly like real foliage. Returns the tip position."""
    x, y, z = basis(d, up)
    t = np.linspace(0, 1, seg + 1); w = outline(kind, t) * W / 2
    if lobes: w = w * (1 + .22 * np.cos(t * math.pi * 2 * lobes)) * np.clip(1.4 - t, 0, 1)   # spiny/lobed (holly)
    if notch: w = np.where(t < notch, w * (t / notch) ** .5, w)
    s = np.linspace(-1, 1, cols)
    P = np.zeros((seg + 1, cols, 3)); U = np.zeros((seg + 1, cols, 2))
    for k in range(seg + 1):
        ang = twist * t[k]; yy = math.cos(ang) * y + math.sin(ang) * z; zz = -math.sin(ang) * y + math.cos(ang) * z
        ax = L * t[k] * (1 - .5 * arch * t[k]); az = -arch * L * t[k] ** 2
        for j in range(cols):
            off = s[j] * w[k]; lift = abs(s[j]) * w[k] * fold + (s[j] ** 2) * w[k] * curl
            P[k, j] = np.asarray(base) + x * ax + z * az + yy * off + zz * lift
            U[k, j] = (.5 + .5 * s[j] * (w[k] / (W / 2 + 1e-9)), t[k])
    P = P.reshape(-1, 3); F = grid_faces(cols, seg + 1)
    N = vnormals(P, F)
    if bias is not None:   # face the leaf's front toward the crown outside (winding + normal agree), then soften toward it
        b = unit(np.asarray(bias, float))
        if np.sum(N @ b) < 0: F = F[:, ::-1]; N = -N
        N = unit(N * (1 - bias_k) + b * bias_k)
    uv = tile_uv(tile, U.reshape(-1, 2)[:, 0], U.reshape(-1, 2)[:, 1])
    M.add(P, N, col, uv, F)
    return P[seg * cols + cols // 2]


def tube(M, path, radii, col, sides=6, tile='stem', cap=True, vrep=1.):
    """closed tapering tube along a polyline (stems, canes, trunks)"""
    path = np.asarray(path, float); n = len(path); radii = np.broadcast_to(np.asarray(radii, float), (n,))
    T = np.gradient(path, axis=0); T = unit(T)
    ref = np.array([1., 0, 0]) if abs(T[0][1]) > .5 else np.array([0, 1., 0])
    P, N, U = [], [], []
    nrm = unit(np.cross(T[0], ref))
    seglen = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    for i in range(n):
        nrm = unit(nrm - T[i] * np.dot(nrm, T[i])); b = np.cross(T[i], nrm)
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides; o = nrm * math.cos(a) + b * math.sin(a)
            P.append(path[i] + o * radii[i]); N.append(o); U.append((k / sides, (seglen[i] * vrep / max(radii.max() * 6, 1e-3)) % 1.0))
    F = grid_faces(sides + 1, n)
    P, N, U = np.array(P), np.array(N), np.array(U)
    U[:, 1] = seglen.repeat(sides + 1) / max(seglen[-1], 1e-6)
    M.add(P, N, col, tile_uv(tile, U[:, 0], U[:, 1]), F)
    if cap and radii[-1] > 1e-4:   # tip cap (fan)
        c = len(P); ring = np.arange((n - 1) * (sides + 1), n * (sides + 1) - 1)
        Pc = np.vstack([P[ring], path[-1] + T[-1] * radii[-1] * .5]); Nc = np.vstack([N[ring] * .3 + T[-1], [T[-1]]])
        Fc = np.array([[k, (k + 1) % sides, sides] for k in range(sides)])
        M.add(Pc, Nc, col, tile_uv(tile, np.full(sides + 1, .5), np.full(sides + 1, .99)), Fc)


def lathe(M, prof, col, at=(0, 0, 0), axis=(0, 1, 0), sides=12, tile='disc', uvmode='polar', jit=None, rng=None, wave=None):
    """surface of revolution; prof = [(r, h)...] bottom to top. uvmode polar maps r to a disc tile (flower centres)"""
    x, y, z = basis(axis, (1, 0, 0)) if abs(axis[0]) < .9 else basis(axis, (0, 1, 0))
    ax, e1, e2 = x, y, z
    prof = np.asarray(prof, float); P, U = [], []
    rmax = max(prof[:, 0].max(), 1e-6)
    for j, (r, h) in enumerate(prof):
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides; rr = r * (1 + (wave(a, j) if wave else 0))
            if jit is not None and 0 < j < len(prof) - 1: rr *= 1 + rng.uniform(-jit, jit)
            P.append(np.asarray(at) + ax * h + (e1 * math.cos(a) + e2 * math.sin(a)) * rr)
            U.append((.5 + .5 * math.cos(a) * r / rmax, .5 + .5 * math.sin(a) * r / rmax) if uvmode == 'polar' else (k / sides, j / (len(prof) - 1)))
    P = np.array(P); F = grid_faces(sides + 1, len(prof))
    U = np.array(U); M.add(P, vnormals(P, F), col, tile_uv(tile, U[:, 0], U[:, 1]), F)


def hull_blob(M, c, r, col, rng, sub=2, jit=.12, sx=1., sy=1., sz=1., tile='leaf_small'):
    """dark inner core (keeps light from passing straight through a dense shrub, like the shaded interior of a real one)"""
    import trimesh
    V = trimesh.creation.icosphere(subdivisions=sub).vertices
    n = rng.normal(size=3); V = V * (1 + jit * np.sin(V @ n * 3 + rng.uniform(0, 6)))[:, None]
    V = V * r * np.array([sx, sy, sz]) + np.asarray(c)
    h = trimesh.convex.convex_hull(V) if jit == 0 else trimesh.Trimesh(V, trimesh.creation.icosphere(subdivisions=sub).faces)
    P = np.asarray(h.vertices); F = np.asarray(h.faces)
    M.add(P, vnormals(P, F), col, tile_uv(tile, (P[:, 0] * 3) % 1, (P[:, 1] * 3) % 1), F)


def box_core(M, lo, hi, col, tile='leaf_small'):
    import trimesh
    b = trimesh.creation.box(bounds=[lo, hi]); b = b.subdivide().subdivide()
    P = np.asarray(b.vertices); F = np.asarray(b.faces)
    M.add(P, vnormals(P, F), col, tile_uv(tile, (P[:, 0] * 3) % 1, (P[:, 1] * 3) % 1), F)


def jitter_col(rng, col, amt=.12, hue=.05):
    c = np.asarray(col, float) * (1 + rng.uniform(-amt, amt))
    return np.clip(c * (1 + rng.uniform(-hue, hue, 3)), 0, 1)


# ------------------------------------------------------------------------------------------------ GLB writer
class Kit:
    def __init__(self, name):
        self.name = name; self.vars = []; self.atlas_png, self.atlas_img = make_atlas(); self.cut_png, self.cut_img = make_cut_atlas()

    def variant(self, vid, at, lods, extras=None, lod_dz=0.0):
        """lods: list of dict(mat -> Mesh) LOD0 first"""
        self.vars.append(dict(id=vid, at=at, lods=lods, extras=extras or {}, lod_dz=lod_dz))

    def stats(self):
        out = {}
        for V in self.vars: out[V['id']] = [sum(m.tris for m in L.values()) for L in V['lods']]
        return out

    def write(self, path, extras=None):
        bin_ = bytearray(); bviews, accs = [], []
        def view(data, target=None):
            while len(bin_) % 4: bin_.append(0)
            off = len(bin_); bin_.extend(data); bv = dict(buffer=0, byteOffset=off, byteLength=len(data))
            if target: bv['target'] = target
            bviews.append(bv); return len(bviews) - 1
        def acc(a, typ, comp=5126, target=34962, mm=False):
            a = np.ascontiguousarray(a); r = dict(bufferView=view(a.tobytes(), target), componentType=comp, count=int(a.shape[0]), type=typ)
            if mm: r['min'] = a.min(0).tolist(); r['max'] = a.max(0).tolist()
            accs.append(r); return len(accs) - 1
        img = view(self.atlas_png); img2 = view(self.cut_png)
        mats = [dict(name='leaf', doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.6)),
                dict(name='wood', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.92)),
                dict(name='leafcut', doubleSided=True, alphaMode='MASK', alphaCutoff=.5,
                     pbrMetallicRoughness=dict(baseColorTexture=dict(index=1), metallicFactor=0, roughnessFactor=.6))]
        mi = dict(leaf=0, wood=1, leafcut=2)
        nodes, meshes, roots = [], [], []
        for V in self.vars:
            kids = []
            for li, L in enumerate(V['lods']):
                for mname, M in L.items():
                    A = M.arrays()
                    if A is None: continue
                    P, N, C, U, I = A
                    attrs = dict(POSITION=acc(P.astype(np.float32), 'VEC3', mm=True), NORMAL=acc(N.astype(np.float32), 'VEC3'),
                                 COLOR_0=acc(np.c_[np.clip(C, 0, 1), np.ones(len(C))].astype(np.float32), 'VEC4'),
                                 TEXCOORD_0=acc(U.astype(np.float32), 'VEC2'))
                    big = P.shape[0] > 65000
                    ia = acc(I.astype(np.uint32 if big else np.uint16), 'SCALAR', comp=5125 if big else 5123, target=34963)
                    nm = f"{V['id']}__lod{li}__{mname}"
                    meshes.append(dict(name=nm, primitives=[dict(attributes=attrs, indices=ia, material=mi[mname])]))
                    nodes.append(dict(name=nm, mesh=len(meshes) - 1, translation=[0, 0, V['lod_dz'] * li])); kids.append(len(nodes) - 1)
            nodes.append(dict(name=V['id'], translation=[float(a) for a in V['at']], children=kids, extras=V['extras'])); roots.append(len(nodes) - 1)
        nodes.append(dict(name=self.name, children=roots))
        J = dict(asset=dict(version='2.0', generator='BIRCO ModelForge plant kit (recon/plants)'), scene=0, scenes=[dict(nodes=[len(nodes) - 1])],
                 nodes=nodes, meshes=meshes, materials=mats, accessors=accs, bufferViews=bviews, buffers=[dict(byteLength=0)],
                 images=[dict(bufferView=img, mimeType='image/png'), dict(bufferView=img2, mimeType='image/png')], textures=[dict(source=0, sampler=0), dict(source=1, sampler=0)],
                 samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], extras=extras or {})
        while len(bin_) % 4: bin_.append(0)
        J['buffers'][0]['byteLength'] = len(bin_)
        js = json.dumps(J, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        out = struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
        open(path, 'wb').write(out); return len(out)
