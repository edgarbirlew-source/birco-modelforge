"""ModelForge scenery kit, pilot batch 1 (2026-11-26): trees, rocks, roadside.

Builds three kit GLBs (one node per variant, LOD0 in front and LOD1 behind it), written to
  host/public/models/data/scn_trees_v2.glb (v2 2026-11-27: curved limbs, root flare, bark furrows), scn_rocks_v1.glb, scn_roadside_v1.glb
  (rocks v2: scn_rocks_g2.py)
and the game copies (same files) when --game <car-game>/assets/props/mf is given.

Every piece is built from rules (no photos, no third-party meshes). Leaf cards use the game's own leaf atlas
(car-game src/jungle_leaf.js, tile 2 broadleaf clump and tile 1 frond), so the Workbench shows the same leaves the game draws.
Node names: <variant>__lod<k>__<part>. Parts: bark (vertex colour), crown (vertex colour solid core that carries the far view),
leaf (alpha-tested cards), rock, wood, steel, paint, sign_face ...

    python recon/scenery/scn_g1.py [--game DIR]
"""
import io, json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Part, Kit, Rng, s2l, nrm, tube, box, extrude, ico, fbm, spline

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')
LMEAN = [[0.0808, 0.1687, 0.0153], [0.0788, 0.1761, 0.0155], [0.0683, 0.1524, 0.0131], [0.0714, 0.1563, 0.0145]]
SOFTEN = .75  # leaf texture contrast kept (see leaf_tile_png)
LEAF_K = 0.5  # leaf texture exported at tex/LMEAN*0.5, so leaf vertex colours are stored x2 (the game divides by 2)


def leaf_tile_png(tile):
    """crop one tile of the game's leaf atlas and normalise it the way the game shader does (tex / LMEAN * colour)"""
    im = Image.open(os.path.join(HERE, 'game_leaf_atlas.png')).convert('RGBA')
    x0, y0 = (tile % 2) * 256, (tile // 2) * 256
    a = np.asarray(im.crop((x0, y0, x0 + 256, y0 + 256))).astype(float) / 255
    lin = a[..., :3] ** 2.2 / np.array(LMEAN[tile]) * LEAF_K
    rgb = np.clip(lin, 0, 1) ** (1 / 2.2)
    # colour bleed: see-through texels take the colour of the nearest leaves (blurred), so mipmaps and filtering never pull a
    # dark fringe into the leaf edges (the cut-out shape is the alpha channel and does not change)
    al = a[..., 3] > .5; acc = np.zeros_like(rgb); wsum = np.zeros(al.shape)
    src, w = rgb * al[..., None], al.astype(float)
    for r in (2, 4, 8, 16, 32):
        k = Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r)); kw = np.asarray(k).astype(float) / 255
        kc = np.stack([np.asarray(Image.fromarray((src[..., c] * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r))).astype(float) / 255 for c in range(3)], -1)
        fill = (wsum < 1e-6) & (kw > 1e-3); acc[fill] = kc[fill] / kw[fill][:, None]; wsum[fill] = 1
    acc[wsum < 1e-6] = rgb[al].mean(0)
    rgb = np.where(al[..., None], rgb, acc)
    # soften the baked light/dark between leaves by 25% (Perceptifx PFX-M06 measured the raw clump at 0.102 against the 0.08 prop
    # limit): the tree's own vertex shading already darkens the inside of the crown, so the texture needs less of it
    blur = np.stack([np.asarray(Image.fromarray((rgb[..., c] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(float) / 255 for c in range(3)], -1)
    rgb = np.clip(blur + (rgb - blur) * SOFTEN, 0, 1)
    out = np.concatenate([rgb, a[..., 3:]], -1)
    b = io.BytesIO(); Image.fromarray((out * 255).round().astype(np.uint8), 'RGBA').save(b, 'PNG', optimize=True)
    return b.getvalue()


def jit(c, k):
    return [v * k for v in c]


def mix(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)]


# ================================================================ broadleaf trees
SPECIES = {  # h: height range m; fork: trunk share; crown: clump radius; csy: crown squash; spread: limb reach
    'oak':        dict(h=(8, 10.5), fork=.34, limbs=(5, 6), up=(.35, .6), spread=1.15, crown=(1.7, 2.1), csy=.8, bark=0x5c4a3a,
                       leaf=[0x3f6e2c, 0x4a7a32, 0x36622a], autumn=[0x9a6a24, 0xa8742a, 0x7e5a22]),
    'maple':      dict(h=(9, 12), fork=.3, limbs=(5, 6), up=(.6, .85), spread=.9, crown=(1.7, 2.1), csy=1.0, bark=0x5a4c40,
                       leaf=[0x3c7430, 0x468036, 0x356a2c], autumn=[0xc0441c, 0xd0682a, 0xa83a1a]),
    'cottonwood': dict(h=(12, 15), fork=.42, limbs=(4, 5), up=(.65, .95), spread=.85, crown=(1.9, 2.4), csy=1.1, bark=0x6a5e50,
                       leaf=[0x547c2e, 0x628834, 0x4a7030], autumn=[0xc8a030, 0xd4b040, 0xb08a2a]),
    'birch':      dict(h=(9, 12), fork=.38, limbs=(4, 5), up=(.85, 1.1), spread=.6, crown=(1.2, 1.5), csy=1.25, bark=0xe4e0d6,
                       leaf=[0x5f8c3a, 0x6c9840, 0x557e34], autumn=[0xd8b034, 0xe0c048, 0xc49a2c]),
}


def crown_shade(p, cc, R, up=1.0):
    """baked light for foliage: darker inside and underneath the crown, sunlit outside and on top"""
    d = (np.asarray(p) - cc) / R
    out = min(1.0, np.linalg.norm(d))
    return .42 + .4 * out + .18 * max(-1, min(1, d[1])) * up


def clump(core, leaf, c, r, cc, R, csy, cols, rng, cards=5, lod=0):
    """one foliage clump: a jittered 20-face core (vertex colour) and crossed leaf cards (atlas tile)"""
    V, F = ico(0)
    pts = []
    for v in V:
        j = .78 + rng() * .4
        pts.append(c + np.array([v[0] * r * j, v[1] * r * j * min(1.0, csy * .9), v[2] * r * j]) * .68)
    base = cols[int(rng() * len(cols)) % len(cols)]
    for a, b, d in F:
        P3 = [pts[a], pts[b], pts[d]]; fc = (P3[0] + P3[1] + P3[2]) / 3
        sh = crown_shade(fc, cc, R) * (.9 + rng() * .18)
        col = jit(base, sh * .62)
        ids = []
        for p in P3:
            n = nrm(nrm(p - cc) * .6 + nrm(p - c) * .4)
            ids.append(core.v(p, n, col))
        core.tri(*ids)
    if leaf is None: return
    # leafy shell: cards spread over the clump surface (golden spiral), each facing out of the crown with a random tilt,
    # so the solid core only shows as shade between the leaves; plus two cards across the middle
    n = cards
    for k in range(n + 2):
        if k < n:
            yv = 1 - 2 * (k + .5) / n; rr = math.sqrt(max(0, 1 - yv * yv)); th = k * 2.39996 + rng() * .4
            d = np.array([math.cos(th) * rr, yv * min(1.0, csy * .9), math.sin(th) * rr])
            o = c + d * r * .62; fn = nrm(nrm(d) * .7 + nrm(o - cc) * .3); size = r * (.78 + rng() * .2)
        else:
            o = c + (np.array([rng(), rng(), rng()]) - .5) * r * .3; fn = nrm(np.array([rng() - .5, .3, rng() - .5])); size = r * 1.1
        u = nrm(np.cross(fn, np.array([rng() - .5, 1, rng() - .5]))); w = np.cross(fn, u)
        tl = (rng() - .5) * 1.2  # tilt the card off the surface a little so the shell is not a smooth ball
        w2 = nrm(w * math.cos(tl) + fn * math.sin(tl)); u, w = u * size, w2 * size
        sh = crown_shade(o, cc, R) * (.92 + rng() * .16)
        col = jit(base, sh * 2)  # stored x2 (LEAF_K)
        q = []
        for su, sv, uv in ((-1, -1, (0, 1)), (1, -1, (1, 1)), (1, 1, (1, 0)), (-1, 1, (0, 0))):
            p = o + u * su + w * sv
            q.append(leaf.v(p, nrm(nrm(p - cc) + np.array([0, .35, 0])), col, uv))
        leaf.quad(*q)


def broadleaf(sp, seed, lod=0, season='leaf', game=False):
    S = SPECIES[sp]; rng = Rng(seed * 7919 + 17)
    # near version detail: trunk rings, trunk sides, limb rings, limb sides, twig rings, twig sides (game copy: lighter, same curves)
    TR, TS, LR, LS, BR, BS = (7, 8, 6, 6, 4, 4) if game else (12, 14, 9, 10, 5, 7)
    H = rng.u(*S['h']); fh = H * S['fork']; r0 = .2 + H * .022
    bark, core, leaf = Part('bark', 'bark'), Part('crown', 'leaf_core'), Part('leaf', 'leaf_card')
    bcol = s2l(S['bark']); cols = [s2l(c) for c in S[season]]
    birch = sp == 'birch'
    def barkf(t):
        return bcol
    lean = (rng() - .5) * .5; la = rng() * 6.28
    top = np.array([math.cos(la) * lean, fh, math.sin(la) * lean])
    trunk = [np.array([0, -.3, 0]), np.array([top[0] * .3, fh * .45, top[2] * .3]), top, top + np.array([lean * .2, (H - fh) * .45, 0])]
    seg = 8 if lod == 0 else 5
    ph = rng() * 6.28
    rough = (lambda k, s: (.35 * max(0, math.cos(4 * s / seg * 2 * math.pi + ph)) if k == 0 else 0)) if lod == 0 else None
    # bark colour with darker roots and (birch) black lenticel bands, baked per vertex
    def bark_col(t, k=None):
        c = jit(bcol, 1.05 + .35 * min(1, t * 3))
        if birch and lod == 0 and k is not None and (math.sin(t * 60 + k) > .7): c = jit(c, .35)
        return c
    if lod == 0:  # v2 detail: curved trunk with root flare and bark furrows, 14 sides, 12 rings
        tp, tr = spline(trunk, [r0 * 1.25, r0, r0 * .78, r0 * .45], TR); nr = len(tp)
        def rough0(k, s, nr=nr):
            t = k / (nr - 1); ang = s / TS * 2 * math.pi
            flare = .55 * max(0, math.cos(5 * ang + ph)) ** 2 * max(0, 1 - t * 5)
            furrow = (.07 if not birch else .02) * abs(math.sin(ang * 7 + t * 3 + ph))
            return flare + furrow - .035
        tube(bark, tp, tr, TS, bcol, colf=lambda t: bark_col(t, t * 13), rough=rough0)
    else:
        tube(bark, trunk, [r0 * 1.25, r0, r0 * .78, r0 * .45], seg, bcol, colf=lambda t: bark_col(t, t * 13), rough=rough)
    cc = np.array([top[0], fh + (H - fh) * .55, top[2]]); R = max(S['crown'][1] * 2.2, (H - fh) * .55)
    nl = int(rng.u(S['limbs'][0], S['limbs'][1] + .99)) if lod == 0 else max(3, S['limbs'][0] - 1)
    tips = []
    for k in range(nl):
        a = k / nl * 6.28 + (rng() - .5) * .6; upA = rng.u(*S['up'])
        base = top + np.array([0, (rng() - .3) * (H - fh) * .25, 0])
        L = (H - fh) * (.6 + rng() * .3) * S['spread'] / max(.4, math.sin(upA)) * .62
        d = np.array([math.cos(a) * math.cos(upA), math.sin(upA), math.sin(a) * math.cos(upA)])
        end = base + d * L
        mid = base + d * L * .5 + np.array([0, .35, 0])
        if lod == 0:  # curved limb: leaves the trunk steeper, bends out, tips droop a little; starts inside the trunk
            inner = base - d * r0 * .4 + np.array([0, -r0 * .6, 0])
            bend = base + d * L * .3 + np.array([0, L * .12, 0]); mid2 = base + d * L * .68 + np.array([0, L * .06, 0])
            lp, lr = spline([inner, bend, mid2, end], [r0 * .7, r0 * .46, r0 * .3, r0 * .14], LR)
            tube(bark, lp, lr, LS, bcol, colf=lambda t: bark_col(.4 + t))
        else:
            tube(bark, [base, mid, end], [r0 * .62, r0 * .38, r0 * .16], 4, bcol, colf=lambda t: bark_col(.4 + t))
        tips.append((end, 1.0))
        if lod == 0:
            for q in range(2):
                m0 = base + (end - base) * rng.u(.45, .7); a2 = a + (q - .5) * 1.5 + (rng() - .5) * .5
                d2 = nrm(np.array([math.cos(a2), .55 + rng() * .5, math.sin(a2)])); e2 = m0 + d2 * L * rng.u(.35, .5)
                bp, br = spline([m0 - d2 * r0 * .15, m0 + d2 * L * .2 + np.array([0, L * .04, 0]), e2], [r0 * .28, r0 * .18, r0 * .08], BR)
                tube(bark, bp, br, BS, bcol, colf=lambda t: bark_col(.6 + t))
                tips.append((e2, .8))
    tips.append((np.array([top[0] + lean * .2, H * .93, top[2]]), 1.05))
    CR = rng.u(*S['crown'])
    for p, k in tips:
        if lod == 0:
            clump(core, leaf, p, CR * k, cc, R, S['csy'], cols, rng, cards=8)
            if k >= 1:  # a second, offset clump fills the space under each main limb tip
                o = p + np.array([(rng() - .5) * CR, -CR * .5 * S['csy'], (rng() - .5) * CR])
                clump(core, leaf, o, CR * .75, cc, R, S['csy'], cols, rng, cards=6)
        else:
            clump(core, leaf, p, CR * k * 1.35, cc, R, S['csy'], cols, rng, cards=4)
    return [bark, core, leaf], dict(height=round(H, 2), trunk_r=round(r0 * 1.25, 2), crown_r=round(float(R), 2))


# ================================================================ conifers
CONIFERS = {
    'fir':    dict(h=(10, 15), tiers=11, R=3.2, droop=.42, y0=.12, cols=[0x2a4a2e, 0x2e5232, 0x24402a], snow=0),
    'spruce': dict(h=(12, 17), tiers=12, R=2.8, droop=.55, y0=.08, cols=[0x26402c, 0x2a4630, 0x223a28], snow=0),
    'pine':   dict(h=(11, 16), tiers=7, R=3.0, droop=.3, y0=.34, cols=[0x3a5a30, 0x34502c, 0x42622e], snow=0),
    'fir_snow': dict(h=(10, 14), tiers=11, R=3.1, droop=.45, y0=.12, cols=[0x2a4a2e, 0x2e5232, 0x24402a], snow=.45),
}


def conifer(kind, seed, lod=0):
    S = CONIFERS[kind]; rng = Rng(seed * 104729 + 3)
    H = rng.u(*S['h']); bark, core, leaf = Part('bark', 'bark'), Part('crown', 'leaf_core'), Part('leaf', 'frond_card')
    cols = [s2l(c) for c in S['cols']]; snow = s2l(0xeef3f8)
    tube(bark, [[0, -.3, 0], [0, H * .5, 0], [0, H, 0]], [.32 * H / 13, .2 * H / 13, .04], 6 if lod == 0 else 4, s2l(0x5a4232))
    y0 = H * S['y0']; tiers = S['tiers'] if lod == 0 else max(4, S['tiers'] // 2)
    # dark inner cone: the fronds read as layered needles over shade and never show sky through the middle
    ring_y = [y0, y0 + (H - y0) * .5, H * .98]; ring_r = [S['R'] * .42 * H / 13, S['R'] * .25 * H / 13, .05]
    tube(core, [[0, y, 0] for y in ring_y], ring_r, 8 if lod == 0 else 5, jit(cols[0], .55))
    for k in range(tiers):
        t = k / (tiers - 1); yy = y0 + (H - y0) * t * .94
        R = S['R'] * H / 13 * (1 - t * .85) + .3
        nb = max(4, round((8 - t * 4) * (1 if lod == 0 else .6))); off = rng() * 6.28
        for b in range(nb):
            a = off + b / nb * 6.28 + (rng() - .5) * .35; dx, dz = math.cos(a), math.sin(a)
            droop = (S['droop'] + rng() * .2) * R
            base = np.array([0, yy + .25, 0]); mid = np.array([dx * R * .5, yy - droop * .25 + .2, dz * R * .5])
            tip = np.array([dx * R * 1.08, yy - droop, dz * R * 1.08])
            col = cols[int(rng() * 3) % 3]
            sh = .55 + .45 * (1 - t * .3)
            c = jit(col, sh * 2)  # x2: LEAF_K
            if S['snow'] and rng() < S['snow']: c = mix(c, jit(snow, 2 * .42), .6)  # snow on the frond: still under the x2 scale
            tw = (1 if b % 2 else -1) * (.45 + rng() * .3)
            side = np.array([-dz, 0, dx]) * R * .36 * 1.6
            sd = np.array([side[0] * math.cos(tw), R * .36 * 1.6 * math.sin(tw), side[2] * math.cos(tw)])
            P = [base, mid, tip]; W = [sd * .5, sd, sd * .75]
            ids = []
            for j, (p, w) in enumerate(zip(P, W)):
                n = nrm(np.cross(w, P[min(2, j + 1)] - P[max(0, j - 1)]))
                if n[1] < 0: n = -n
                n = nrm(n * .5 + nrm(np.array([dx, .6, dz])) * .5)
                v = 1 - j / 2
                ids.append((leaf.v(p - w, n, c, (0.0, v)), leaf.v(p + w, n, c, (1.0, v))))
            for j in range(2):
                leaf.quad(ids[j][0], ids[j][1], ids[j + 1][1], ids[j + 1][0])
    return [bark, core, leaf], dict(height=round(H, 2), trunk_r=round(.32 * H / 13, 2), crown_r=round(S['R'] * H / 13 + .3, 2))


# ================================================================ rocks
ROCK_MATS = {  # base colours (sRGB hex): strata bands, weathered top, optional cover on up-facing facets
    'granite':   dict(cols=[0x7d7f84, 0x6b6e73, 0x8a8478, 0x5e6266], top=0x9a9a96, cover=None),
    'sandstone': dict(cols=[0xb5754a, 0xc18a5c, 0xa8683f, 0xd09a6a], top=0xd8b088, cover=None),
    'basalt':    dict(cols=[0x3a3836, 0x45423f, 0x302e2d, 0x4e4a46], top=0x5a5550, cover=None),
    'snowcap':   dict(cols=[0x7d7f84, 0x6b6e73, 0x8a8478, 0x5e6266], top=0x9a9a96, cover=(0xeef3f8, .55)),
    'mossy':     dict(cols=[0x7d7f84, 0x6b6e73, 0x8a8478, 0x5e6266], top=0x9a9a96, cover=(0x4e6a2e, .62)),
}
ROCK_SHAPES = {  # size (x, y, z) m, big noise, small noise, how much sits below ground
    'round':    dict(s=(1.6, 1.15, 1.4), n1=.32, n2=.1, sink=.18),
    'slab':     dict(s=(2.6, .75, 1.9), n1=.28, n2=.08, sink=.12),
    'standing': dict(s=(1.0, 2.5, .9), n1=.3, n2=.09, sink=.1),
    'outcrop':  dict(s=(4.2, 1.5, 3.2), n1=.45, n2=.12, sink=.25),
    'split':    dict(s=(1.7, 1.2, 1.5), n1=.3, n2=.1, sink=.15, split=True),
    'cluster':  dict(s=(1.0, .8, .9), n1=.32, n2=.1, sink=.15, cluster=True),
}


def rock_one(part, shape, seed, lod, mat, off=(0, 0, 0), scale=1.0, cut=None):
    S = ROCK_SHAPES[shape]; M = ROCK_MATS[mat]; rng = Rng(seed * 6007 + 11)
    V, F = ico(2 if lod == 0 else 1)
    sx, sy, sz = [v * scale for v in S['s']]
    big = fbm(V * 1.3 + seed * 3.1, 3, seed); small = fbm(V * 4.2 + seed * 1.7, 2, seed + 9)
    r = 1 + S['n1'] * (big - .5) * 2 + S['n2'] * (small - .5) * 2
    P = V * r[:, None] * np.array([sx, sy, sz])
    if cut is not None:  # split boulder: keep one side of a plane and pull it away
        side = P @ np.array(cut[0])
        P = np.where((side < 0)[:, None], P - np.outer(side, cut[0]) * .9, P)
    floor = -sy * S['sink']
    P[:, 1] = np.maximum(P[:, 1], P[:, 1].min() + sy * .35)  # cut a flat bottom off the lowest part
    P[:, 1] += -P[:, 1].min() + floor  # stand on the ground with the cut face a little below it
    cols = [s2l(c) for c in M['cols']]; top = s2l(M['top'])
    band = rng() * 3
    for a, b, c in F:
        tri = P[[a, b, c]]; n = nrm(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
        if np.dot(n, tri.mean(0)) < 0: n = -n; b, c = c, b; tri = P[[a, b, c]]
        y = tri[:, 1].mean() / max(sy, .1)
        k = int((y * 4 + band) % len(cols)); col = cols[k]
        col = mix(col, top, max(0, n[1]) * .45)                         # weathered, sun-bleached tops
        col = jit(col, .62 + .38 * min(1, (y - floor / sy + .2) * 1.6))  # dark at the foot (contact shadow)
        col = jit(col, .9 + rng() * .2)
        if M['cover'] and n[1] > M['cover'][1] - (.15 if lod else 0): col = jit(s2l(M['cover'][0]), .92 + rng() * .12)
        ids = [part.v(p + np.array(off), n, col) for p in tri]
        part.tri(*ids)


def rock(shape, seed, lod=0, mat='granite'):
    p = Part('rock', 'rock'); S = ROCK_SHAPES[shape]
    if S.get('split'):
        rock_one(p, 'split', seed, lod, mat, off=(-.18, 0, 0), cut=((1, 0, 0),))
        rock_one(p, 'split', seed + 1, lod, mat, off=(.2, 0, 0), cut=((-1, 0, 0),), scale=.92)
    elif S.get('cluster'):
        for k, (o, sc) in enumerate((((0, 0, 0), 1.25), ((1.35, 0, .4), .8), ((-.6, 0, 1.1), .6), ((.7, 0, -1.0), .5))):
            if lod and k == 3: continue
            rock_one(p, 'cluster', seed + k * 13, lod, mat, off=o, scale=sc)
    else:
        rock_one(p, shape, seed, lod, mat)
    P = np.array(p.P); return [p], dict(size=[round(float(v), 2) for v in (P.max(0) - P.min(0))], material=mat)


# ================================================================ roadside
def pole(lod=0):
    wood, steel, glass = Part('wood', 'wood_pole'), Part('steel', 'steel'), Part('insulator', 'glass_insulator')
    w = s2l(0x5e4a36); seg = 8 if lod == 0 else 5
    tube(wood, [[0, -.5, 0], [0, 5, 0], [0, 10.2, 0]], [.16, .14, .12], seg, w, colf=lambda t: jit(w, .75 + .25 * t))
    box(wood, (0, 9.6, 0), (2.6, .12, .14), jit(w, .95))
    if lod == 0:
        for sx in (-1, 1):  # diagonal braces
            a, b = np.array([sx * .9, 9.55, -.09]), np.array([0, 8.9, -.09])
            tube(steel, [a, b], [.025, .025], 4, s2l(0x6a6e74), cap_end=False)
        for x in (-1.15, 0, 1.15) if lod == 0 else ():
            tube(glass, [[x if x else .3, 9.66, 0], [x if x else .3, 9.86, 0]], [.05, .035], 6, s2l(0x4f8a7a))
        box(steel, (0, 7.2, -.17), (.5, .55, .35), s2l(0x8a9096))  # pole-top transformer can (flat box)
    return [wood, steel, glass], dict(height=10.2, wires=[[-1.15, 9.86, 0], [.3, 9.86, 0], [1.15, 9.86, 0]])


def fence(kind, lod=0):
    wood = Part('wood', 'wood_fence' if kind == 'ranch' else 'paint_fence')
    col = s2l(0x7a5e42) if kind == 'ranch' else s2l(0xe8e6e0)
    box(wood, (-2, .65, 0), (.16, 1.5, .16), jit(col, .9))
    for y in ((.35, .75, 1.15) if kind == 'ranch' else (.45, 1.05)):
        box(wood, (0, y, -.1), (4.02, .14 if kind == 'ranch' else .12, .05), col)
    if kind == 'paddock' and lod == 0:  # a mid post
        box(wood, (0, .6, 0), (.12, 1.3, .12), jit(col, .92))
    return [wood], dict(length=4.0, posts_every=4.0 if kind == 'ranch' else 2.0)


def guard_rail(lod=0):
    steel, post = Part('beam', 'steel_galv'), Part('post', 'steel')
    g = s2l(0xa9aeb5)
    prof = [(0, -.16), (.05, -.12), (.07, -.06), (.03, 0), (.07, .06), (.05, .12), (0, .16)] if lod == 0 else [(0, -.16), (.06, 0), (0, .16)]
    extrude(steel, prof, (-2.02, .62, -.15), (2.02, .62, -.15), g)
    extrude(steel, [(p[0] - .012, p[1]) for p in prof[::-1]], (-2.02, .62, -.15), (2.02, .62, -.15), jit(g, .7))  # back face
    for x in ((-2, 0) if lod == 0 else (-2,)):
        box(post, (x, .38, 0), (.1, .9, .15), s2l(0x7a7f88))
        if lod == 0: box(post, (x, .62, -.1), (.1, .3, .1), s2l(0x7a7f88))  # spacer block
    return [steel, post], dict(length=4.0, height=.78)


def arrow_poly(part, pts, z, col, n=(0, 0, -1)):
    """flat convex-ish polygon (fan) on the sign face"""
    c = np.mean(pts, 0); ci = part.v((c[0], c[1], z), n, col)
    ids = [part.v((p[0], p[1], z), n, col) for p in pts]
    for k in range(len(ids)):  # wound to face -Z (the front of a sign)
        part.tri(ci, ids[(k + 1) % len(ids)], ids[k])


def sign(kind, lod=0):
    post, face, ink = Part('post', 'steel'), Part('face', 'paint_sign'), Part('ink', 'paint_sign_ink')
    grey = s2l(0x8a9096); yellow = s2l(0xf2c21a); black = s2l(0x16171a)
    box(post, (0, 1.2, .06), (.07, 2.9, .07), grey)
    if kind == 'curve':
        h = .45; R = np.array([[math.cos(math.pi / 4), -math.sin(math.pi / 4), 0], [math.sin(math.pi / 4), math.cos(math.pi / 4), 0], [0, 0, 1]])
        box(face, (0, 2.35, 0), (h * 1.4, h * 1.4, .03), yellow, R=R)
        box(ink, (0, 2.35, -.004), (h * 1.4 - .05, h * 1.4 - .05, .028), black, R=R)
        box(face, (0, 2.35, -.008), (h * 1.4 - .09, h * 1.4 - .09, .028), yellow, R=R)
        # a right-hand curve arrow: shaft up then bending right, with a head
        sh = [(-.07, 2.05), (.04, 2.05), (.04, 2.32), (-.07, 2.32)]
        arrow_poly(ink, sh, -.024, black)
        arc = [(.04, 2.32), (-.07, 2.32), (-.02, 2.47), (.12, 2.55), (.16, 2.45), (.08, 2.40)]
        arrow_poly(ink, arc, -.024, black)
        arrow_poly(ink, [(.12, 2.62), (.27, 2.47), (.10, 2.40)], -.024, black)
    elif kind == 'chevron':
        box(face, (0, 2.2, 0), (.6, .75, .03), yellow)
        for k in range(2):
            y0 = 2.0 + k * .26
            arrow_poly(ink, [(-.2, y0), (-.06, y0), (.16, y0 + .12), (-.06, y0 + .24), (-.2, y0 + .24), (.02, y0 + .12)], -.02, black)
    elif kind == 'milepost':
        box(post, (0, .7, .06), (.08, 1.6, .08), grey)
        box(face, (0, 1.25, 0), (.3, .6, .03), s2l(0x1f6b3a))
        for k in range(3):
            box(ink, (0, 1.06 + k * .18, -.02), (.16, .045, .01), s2l(0xf2f2ee))
    return [post, face, ink], dict(height=2.9)


def billboard(lod=0, art=0):
    steel, face, art_p = Part('steel', 'steel'), Part('frame', 'paint_frame'), Part('art', 'paint_billboard')
    grey = s2l(0x6a6e74)
    for x in (-3.5, 3.5):
        box(steel, (x, 3.2, .3), (.35, 6.8, .35), grey)
        if lod == 0: box(steel, (x, 3.2, .3), (.12, 6.8, .7), jit(grey, .9))
    box(steel, (0, 6.15, -.35), (12.2, .08, .8), jit(grey, .85))         # catwalk
    if lod == 0:
        for x in np.linspace(-6, 6, 9): box(steel, (x, 6.6, -.72), (.04, .9, .04), grey)
        box(steel, (0, 7.05, -.72), (12.1, .04, .04), grey)
    box(face, (0, 8.3, 0), (12.4, 4.4, .25), s2l(0xf0f0ea))                # frame
    # generic vector art (no brands): sky band, sun, rolling hill, a blank headline bar. art picks the palette.
    pal = [(0x3a8fd8, 0xf6c33c, 0x4f9a3a, 0xffffff), (0x2c2f6a, 0xff7a2a, 0xc23b3b, 0xf6f0d8), (0xe6e2d6, 0x1f6b3a, 0x8a6a3a, 0x1f2a44)][art % 3]
    z = -.135
    box(art_p, (0, 8.3, z), (12, 4, .02), s2l(pal[0]))
    arrow_poly(art_p, [(3.5 + .9 * math.cos(a), 9.3 + .9 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14 if lod == 0 else 8, endpoint=False)], z - .015, s2l(pal[1]))
    hill = [(-6, 6.3)] + [(x, 7.0 + .55 * math.sin(x * .7 + 1)) for x in np.linspace(-6, 6, 10 if lod == 0 else 5)] + [(6, 6.3)]
    for k in range(len(hill) - 1):  # strip under the hill line
        (x0, y0), (x1, y1) = hill[k], hill[k + 1]
        if k == 0 or k == len(hill) - 2: continue
        b = art_p.n
        for p in ((x0, 6.32), (x1, 6.32), (x1, y1), (x0, y0)): art_p.v((p[0], p[1], z - .02), (0, 0, -1), s2l(pal[2]))
        art_p.quad(b, b + 3, b + 2, b + 1)
    box(art_p, (-2.2, 9.6, z - .03), (6, .9, .02), s2l(pal[3]))
    return [steel, face, art_p], dict(height=10.5, art=art)


# ================================================================ build
def tri_count(parts):
    return sum(p.tris for p in parts)


def build(game_dir=None):
    report = {}
    # ---- trees
    K = Kit('scn_trees'); K.mat('bark', .9); K.mat('leaf_core', .9)
    K.mat('leaf_card', .8, tex=leaf_tile_png(2), mask=True, double=True); K.mat('frond_card', .8, tex=leaf_tile_png(1), mask=True, double=True)
    x = 0; rows = []
    for sp in SPECIES:
        for seed in (1, 2):
            l0, info = broadleaf(sp, seed, 0); l1, _ = broadleaf(sp, seed, 1)
            vid = f'{sp}_{"ab"[seed - 1]}'
            info.update(family='broadleaf', species=sp, lod_tris=[tri_count(l0), tri_count(l1)], leaf_scale=1 / LEAF_K, atlas_tile=2,
                        options={'summer': SPECIES[sp]['leaf'], 'autumn': SPECIES[sp]['autumn']})
            K.variant(vid, (x, 0, 0), [l0, l1], info, lod_dz=18); rows.append((vid, info)); x += 11
    x = 0
    for kind in CONIFERS:
        for seed in (1, 2):
            l0, info = conifer(kind, seed, 0); l1, _ = conifer(kind, seed, 1)
            vid = f'{kind}_{"ab"[seed - 1]}'
            info.update(family='conifer', species=kind, lod_tris=[tri_count(l0), tri_count(l1)], leaf_scale=1 / LEAF_K, atlas_tile=1)
            K.variant(vid, (x, 0, -36), [l0, l1], info, lod_dz=-14); rows.append((vid, info)); x += 9
    report['scn_trees'] = dict(bytes=K.write(os.path.join(OUT, 'scn_trees_v2.glb'), dict(kit='scn_trees', version=2, lod_note='LOD1 stands behind LOD0')), variants=rows)
    # ---- rocks
    K = Kit('scn_rocks'); K.mat('rock', .95)
    x = 0; rows = []
    for shape in ROCK_SHAPES:
        l0, info = rock(shape, 5, 0); l1, _ = rock(shape, 5, 1)
        info.update(family='rock', shape=shape, lod_tris=[tri_count(l0), tri_count(l1)], options=list(ROCK_MATS))
        K.variant(f'{shape}', (x, 0, 0), [l0, l1], info, lod_dz=9); rows.append((shape, info)); x += max(5.5, info['size'][0] + 2.5)
    x = 0
    for mat in ROCK_MATS:  # the same round boulder in every finish, so Edgar can compare them side by side
        l0, info = rock('round', 5, 0, mat); info.update(family='rock_finish', shape='round', lod_tris=[tri_count(l0)])
        K.variant(f'finish_{mat}', (x, 0, -16), [l0], info); rows.append((f'finish_{mat}', info)); x += 4.5
    report['scn_rocks'] = dict(bytes=K.write(os.path.join(OUT, 'scn_rocks_v1.glb'), dict(kit='scn_rocks', version=1, finishes=list(ROCK_MATS))), variants=rows)
    # ---- roadside
    K = Kit('scn_roadside')
    for m, r, mt in (('wood_pole', .9, 0), ('steel', .55, .3), ('steel_galv', .45, .35), ('glass_insulator', .2, 0), ('wood_fence', .9, 0), ('paint_fence', .6, 0),
                     ('paint_sign', .5, 0), ('paint_sign_ink', .6, 0), ('paint_frame', .6, 0), ('paint_billboard', .6, 0)):
        K.mat(m, r, mt, double=m.startswith('paint_sign') or m == 'paint_billboard')  # flat sign art is drawn from both sides
    rows = []
    items = [('utility_pole', pole, {}, (0, 0, 0)), ('fence_ranch', fence, dict(kind='ranch'), (5, 0, 0)), ('fence_paddock', fence, dict(kind='paddock'), (10, 0, 0)),
             ('guard_rail', guard_rail, {}, (15, 0, 0)), ('sign_curve', sign, dict(kind='curve'), (19.5, 0, 0)), ('sign_chevron', sign, dict(kind='chevron'), (21.5, 0, 0)),
             ('sign_milepost', sign, dict(kind='milepost'), (23.5, 0, 0)), ('billboard_a', billboard, dict(art=0), (33, 0, 0)), ('billboard_b', billboard, dict(art=1), (48, 0, 0)),
             ('billboard_c', billboard, dict(art=2), (63, 0, 0))]
    for vid, fn, kw, at in items:
        l0, info = fn(lod=0, **kw); l1, _ = fn(lod=1, **kw)
        info.update(family='roadside', lod_tris=[tri_count(l0), tri_count(l1)])
        K.variant(vid, at, [l0, l1], info, lod_dz=6 if 'billboard' not in vid else 10); rows.append((vid, info))
    report['scn_roadside'] = dict(bytes=K.write(os.path.join(OUT, 'scn_roadside_v1.glb'), dict(kit='scn_roadside', version=1)), variants=rows)
    if game_dir:
        os.makedirs(game_dir, exist_ok=True)
        open(os.path.join(game_dir, 'scn_roadside.glb'), 'wb').write(open(os.path.join(OUT, 'scn_roadside_v1.glb'), 'rb').read())  # rocks: scn_rocks_g2.py
        G = Kit('scn_trees'); G.mat('bark', .9); G.mat('leaf_core', .9)  # trees v2, game copy: same shapes, lighter near version (fewer sides)
        G.mat('leaf_card', .8, tex=leaf_tile_png(2), mask=True, double=True); G.mat('frond_card', .8, tex=leaf_tile_png(1), mask=True, double=True)
        for sp in SPECIES:
            for seed in (1, 2):
                G.variant(f'{sp}_{"ab"[seed - 1]}', (0, 0, 0), [broadleaf(sp, seed, 0, game=True)[0], broadleaf(sp, seed, 1)[0]], dict(game=True))
        for kind in CONIFERS:
            for seed in (1, 2):
                G.variant(f'{kind}_{"ab"[seed - 1]}', (0, 0, 0), [conifer(kind, seed, 0)[0], conifer(kind, seed, 1)[0]], dict(game=True))
        G.write(os.path.join(game_dir, 'scn_trees.glb'), dict(kit='scn_trees', version=2, game=True))
    return report


if __name__ == '__main__':
    gd = sys.argv[sys.argv.index('--game') + 1] if '--game' in sys.argv else None
    rep = build(gd)
    for k, v in rep.items():
        print(k, f"{v['bytes']:,} bytes")
        for vid, info in v['variants']:
            print('   ', vid, info.get('lod_tris'), info.get('height', info.get('size', '')))
    json.dump(rep, open(os.path.join(ROOT, 'evidence', 'scenery_g1', 'kit_report.json') if os.path.isdir(os.path.join(ROOT, 'evidence', 'scenery_g1')) else os.devnull, 'w'), indent=1, default=str)
