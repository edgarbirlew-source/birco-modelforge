"""Shrub generator: real twigs and shaped leaves inside a species envelope, with real flowers.

pruned=True  -> leaves packed in a thin outer shell of the clipped shape (boxwood ball, formal hedge): the dense
               sheared face you see on a maintained shrub, dark shaded interior behind it.
pruned=False -> twigs reach to an irregular (noise-modulated) envelope, leaves cluster on the twigs, gaps between
               branches, main stems visible at the base.
"""
import math
import numpy as np
from plantlib import Mesh, leaf, leafcard, tube, lathe, hull_blob, box_core, lin, unit, basis, rotv, jitter_col, outline, vnormals, tile_uv, cut_uv

UP = np.array([0, 1., 0])


# ------------------------------------------------------------------------------------------------ envelopes
def env_r(E, d):
    """distance from the envelope centre to its surface along unit direction d (round envelopes)"""
    k = E['kind']; rx, ry, rz = E['r']
    if k == 'vase': sq = .62 + .38 * (d[1] + 1) / 2; rx *= sq; rz *= sq
    if k == 'cone': sq = max(.08, 1 - (d[1] + 1) / 2) ** .8; rx *= sq * 1.6; rz *= sq * 1.6
    R = 1.0
    if E.get('rough'):
        R *= 1 + E['rough'] * (math.sin(d[0] * 4.1 + E['ph'][0]) * math.sin(d[2] * 3.7 + E['ph'][1]) + .5 * math.sin(d[1] * 6.3 + d[0] * 3 + E['ph'][2]))
    return R / math.sqrt((d[0] / rx) ** 2 + (d[1] / ry) ** 2 + (d[2] / rz) ** 2)


def env_core(M, E, f, col, sub=3):
    """the shaded interior: the envelope shrunk by f, floor clipped at ground level"""
    import trimesh
    ico = trimesh.creation.icosphere(subdivisions=sub); V = np.asarray(ico.vertices); Fc = np.asarray(ico.faces)
    rng = np.random.default_rng(7); j = 1 + rng.uniform(-.07, .07, len(V))
    lowcut = {'mound': -.12, 'vase': -.05, 'fountain': -.05}.get(E['kind'], -.5)
    def shrink(d): return 1.0 if d[1] > lowcut else max(.35, 1 + (d[1] - lowcut) * 1.6)
    P = np.array([E['c'] + d * env_r(E, d) * f * j[i] * shrink(d) for i, d in enumerate(V)]); P[:, 1] = np.maximum(P[:, 1], .01)
    M.add(P, vnormals(P, Fc), col, tile_uv('leaf_small', (P[:, 0] * 3) % 1, (P[:, 1] * 3) % 1), Fc)


def env_point(E, rng, shell):
    """random point in the outer shell of envelope E; returns (pos, outward normal)"""
    k = E['kind']
    if k in ('globe', 'mound', 'vase', 'cone', 'fountain'):
        while True:
            d = unit(rng.normal(size=3))
            if k == 'mound' and d[1] < -.15: continue
            if k in ('vase', 'fountain') and d[1] < -.05: continue
            if k == 'globe' and d[1] < -.55: continue
            break
        rr = env_r(E, d); depth = 1 - shell * rng.random() ** 1.6
        p = d * rr * depth + E['c']
        eps = .05; n = unit(d * env_r(E, d) - unit(d + np.array([eps, 0, 0])) * env_r(E, unit(d + np.array([eps, 0, 0]))) * 0 )
        rx, ry, rz = E['r']; n = unit(np.array([d[0] / rx, d[1] / ry, d[2] / rz]))
        return p, n
    if k == 'box':
        lo, hi = np.array(E['lo']), np.array(E['hi']); sz = hi - lo
        areas = np.array([sz[1] * sz[2], sz[1] * sz[2], sz[0] * sz[2], 0, sz[0] * sz[1], sz[0] * sz[1]])
        f = rng.choice(6, p=areas / areas.sum()); p = lo + rng.random(3) * sz; n = np.zeros(3)
        ax, side = f // 2, f % 2
        p[ax] = hi[ax] if side == 0 else lo[ax]; n[ax] = 1 if side == 0 else -1
        if ax == 1: p[1] = hi[1]; n = UP.copy()
        r = E.get('round', .06)          # sheared hedges round over at the edges
        q = np.clip(p, lo + r, hi - r); dv = p - q
        if np.linalg.norm(dv) > 1e-6: n = unit(dv); p = q + n * r
        p = p - n * shell * rng.random() ** 1.6
        p[1] = max(p[1], lo[1] + .02)
        return p, n
    raise KeyError(k)


# ------------------------------------------------------------------------------------------------ flowers
def funnel(M, pos, d, L, R, col, throat, rng, lobes=5, seg=(5, 3), spots=None):
    """trumpet/funnel flower (azalea, petunia): parametric tube flaring into scalloped lobes"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    na, ns = lobes * (3 if seg[0] >= 5 else 2), seg[1] + 1
    P, C, U = [], [], []
    for j in range(ns + 1):
        s = j / ns
        for k in range(na + 1):
            a = 2 * math.pi * k / na; lob = .5 + .5 * math.cos(a * lobes)
            r = R * (.18 + .82 * s ** 1.7) * (1 - .22 * (1 - lob) * s ** 2)
            h = L * (s ** .7) - L * .25 * s ** 3 * (.6 + .4 * lob)
            P.append(pos + x * h + (y * math.cos(a) + z * math.sin(a)) * r)
            c = throat * (1 - s) ** 2 + col * (1 - (1 - s) ** 2)
            if spots is not None and s > .25 and s < .7 and abs(((a / (2 * math.pi)) * lobes) % 1 - .5) < .15 and math.cos(a) > .3: c = spots
            C.append(c); U.append((k / na, s))
    from plantlib import grid_faces, vnormals, tile_uv
    P = np.array(P); F = grid_faces(na + 1, ns + 1)
    M.add(P, vnormals(P, F), np.array(C), tile_uv('petal_vein', np.array(U)[:, 0], np.array(U)[:, 1]), F)
    if seg[0] >= 5:     # stamens (azalea: long curved filaments)
        for k in range(3):
            dd = unit(x + rotv(y, x, k * 1.2) * .25)
            tube(M, [pos + x * L * .1, pos + dd * L * .7, pos + dd * L * 1.05 + y * L * .08], [.0012, .0010, .0008], lin(0xf2d0e0), sides=3, tile='stem', cap=False)


def rose(M, pos, d, R, col, rng, n=13, seg=2, inner=None):
    """cupped rose: petals in a spiral, inner ones upright and tight, outer ones opening (golden-angle placement)"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    for i in range(n):
        t = i / max(n - 1, 1)                     # 0 = innermost
        a = i * 2.39996; rad = R * (.30 + .70 * t)
        out = unit(y * math.cos(a) + z * math.sin(a))
        open_ = .15 + 1.05 * t ** 1.3             # tilt outward
        dirp = unit(x * math.cos(open_) + out * math.sin(open_))
        base = pos + out * R * .10 * t + x * R * .05 * (1 - t)
        c = inner * (1 - t) + col * t if inner is not None else col
        leaf(M, base, dirp, -out, rad * 1.05, rad * 1.0, jitter_col(rng, c, .06, .02), kind='petal_round', fold=-.05, arch=-.10 * t,
             curl=.55 - .25 * t, seg=seg, tile='petal', cols=3 if seg <= 2 else 5)


def disc_flower(M, pos, d, R, ray_n, ray_L, ray_W, ray_col, disc_col, rng, disc_h=.3, droop=.15, seg=2, layers=1, cone=False, tile='petal'):
    """composite head (daisy, coneflower, black-eyed Susan, sunflower): ray petals round a domed floret disc"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    h = R * disc_h * (2.2 if cone else 1)
    prof = [(R * 1.02, 0), (R, h * .35), (R * .8, h * .75), (R * .45, h * .95), (0, h)] if not cone else \
           [(R, 0), (R * .95, h * .3), (R * .7, h * .65), (R * .35, h * .92), (0, h)]
    lathe(M, prof, disc_col, at=pos, axis=x, sides=14 if seg >= 2 else 8, tile='disc')
    for L_ in range(layers):
        for i in range(ray_n):
            a = 2 * math.pi * (i + .5 * L_) / ray_n + rng.uniform(-.06, .06)
            out = unit(y * math.cos(a) + z * math.sin(a))
            dr = droop + rng.uniform(-.08, .08) + .12 * L_
            dirp = unit(out * math.cos(dr) - x * math.sin(dr))
            leaf(M, pos + out * R * .85 + x * h * .15, dirp, x, ray_L * rng.uniform(.9, 1.08), ray_W, jitter_col(rng, ray_col, .07, .02),
                 kind='petal_ray', fold=.12, arch=.10, twist=rng.uniform(-.25, .25), seg=seg + 1, tile=tile, cols=3)


def mophead(M, pos, R, col, rng, florets=60, seg=2, col2=None):
    """hydrangea mophead: a ball of sterile florets, each four broad sepals around a tiny centre"""
    for i in range(florets):
        dz = 1 - 2 * (i + .5) / florets; r = math.sqrt(max(0, 1 - dz * dz)); a = i * 2.39996
        n = np.array([r * math.cos(a), dz, r * math.sin(a)])
        if n[1] < -.55: continue
        c0 = pos + n * R * rng.uniform(.88, 1.0)
        x, y, z = basis(n, unit(rng.normal(size=3)))
        c = jitter_col(rng, col if col2 is None or rng.random() < .6 else col2, .10, .04)
        for k in range(4):
            aa = k * math.pi / 2 + rng.uniform(-.2, .2); dd = unit(y * math.cos(aa) + z * math.sin(aa) + x * .25)
            leaf(M, c0, dd, n, R * .30, R * .26, c, kind='petal_round', fold=.05, arch=.2, curl=.08, seg=seg, tile='petal_vein', cols=3)


def fringe(M, pos, d, L, col, rng, n=5):
    """loropetalum fringe flower: a cluster of narrow strap petals"""
    for k in range(n):
        dd = unit(d + unit(rng.normal(size=3)) * .9)
        leaf(M, pos, dd, unit(rng.normal(size=3)), L * rng.uniform(.8, 1.1), L * .12, jitter_col(rng, col, .08), kind='strap', fold=.1, arch=.4,
             twist=rng.uniform(-1, 1), seg=3, tile='petal', cols=3)


def berries(M, pos, col, rng, n=8, r=.004, spread=.02):
    for k in range(n):
        p = pos + rng.normal(size=3) * spread
        lathe(M, [(0, -r), (r * .7, -r * .7), (r, 0), (r * .7, r * .7), (0, r)], jitter_col(rng, col, .1), at=p, axis=(0, 1, 0), sides=6, tile='stem')


# ------------------------------------------------------------------------------------------------ the shrub
def shrub(S, lod, seed):
    """S: species/form dict (species_shrubs.py). Returns {'leaf','leafcut','wood': Mesh}.
    LOD0: every leaf its own cut-out card (or shaped surface for big leaves) on real twigs.
    LOD1/LOD2: sprig cards (a drawn twig of leaves on one card) over the same envelope, plus the shaded core."""
    rng = np.random.default_rng(seed); leafM, cutM, woodM = Mesh('leaf'), Mesh('leafcut'), Mesh('wood')
    E = dict(S['env']); E['c'] = np.array(E.get('c', (0, 0, 0)), float); E['ph'] = rng.uniform(0, 6, 3)
    lcols = [lin(c) for c in S['leaf_cols']]
    bark = lin(S.get('bark', 0x5b4a3a)); box = E['kind'] == 'box'
    # main stems from the root crown out toward the envelope
    nst = S.get('stems', 7)
    if lod < 2:
        for i in range(nst):
            a = 2 * math.pi * i / nst + rng.uniform(-.3, .3)
            if box:
                lo, hi = np.array(E['lo']), np.array(E['hi']); bx = lo[0] + (i + .5) / nst * (hi[0] - lo[0])
                base = np.array([bx, 0, (lo[2] + hi[2]) / 2 + rng.uniform(-.05, .05)])
                tip = np.array([bx + rng.uniform(-.2, .2), hi[1] * .75, base[2] + rng.uniform(-.15, .15)])
            else:
                rr = E['r']; base = np.array([math.cos(a) * .04, 0, math.sin(a) * .04]) + np.array([E['c'][0], 0, E['c'][2]])
                tip = E['c'] + np.array([math.cos(a) * rr[0] * .5, rr[1] * rng.uniform(.2, .5), math.sin(a) * rr[2] * .5])
                tip[1] = max(tip[1], rr[1] * .35)
            mid = base * .5 + tip * .5 + rng.normal(size=3) * .04
            r0 = S.get('stem_r', .014)
            tube(woodM, [base + np.array([0, -.03, 0]), base * .7 + mid * .3, mid, tip], [r0, r0 * .85, r0 * .6, r0 * .35],
                 jitter_col(rng, bark, .1), sides=(6, 5, 4)[lod], tile='bark')
    # shaded interior
    core = lin(S.get('core', 0x1f2a17))
    if S.get('core_on', True):
        if box:
            sh = S['shell'] * (1.1 if lod == 0 else 1.4)
            box_core(woodM, np.array(E['lo']) + [sh, 0.03, sh], np.array(E['hi']) - [sh, sh, sh], core)
        else:
            env_core(woodM, E, S.get('core_f', 1 - S['shell'] * 1.05) * (1 if lod == 0 else .97), core, sub=(3, 2, 1)[lod])
    L0, W0 = S['leaf_L'], S['leaf_W']; kind = S['leaf_kind']; geo = S.get('geo_leaf', False)
    if lod == 0:
        twig_k = S.get('twig', 1); ntw = max(1, S['leaves'] // twig_k)
        for i in range(ntw):
            p, n = env_point(E, rng, S['shell'])
            if not box and p[1] < S.get('min_y', .05): continue
            col0 = lcols[rng.integers(len(lcols))]
            depth_dark = 1.0
            if not box:
                dd = np.linalg.norm((p - E['c']) / np.array(E['r'])); depth_dark = np.clip(.55 + .5 * dd, .55, 1.0)
            col0 = col0 * depth_dark
            if not box and rng.random() < S.get('inner', .0):   # second, deeper, shaded layer
                p = E['c'] + (p - E['c']) * rng.uniform(.6, .85); col0 = col0 * .55
            if twig_k > 1:          # a short twig with leaves along it (alternate or opposite)
                td = unit(n * .8 + rng.normal(size=3) * .5 + UP * .3)
                tl = L0 * S.get('twig_len', 1.6); tw0 = p - td * tl; tr = S.get('twig_r', .0025)
                tube(woodM, [tw0, tw0 + td * tl * .5, p], [tr, tr * .8, tr * .5], jitter_col(rng, lin(S.get('twig_col', S.get('bark', 0x5b4a3a))), .1),
                     sides=3, tile='stem', cap=False)
                for k in range(twig_k):
                    t = (k + 1) / twig_k; q = tw0 + td * tl * t
                    ang = k * (math.pi / 2 if S.get('opposite') else 2.39996)
                    side = rotv(basis(td)[1], td, ang)
                    up = unit(UP * .6 + n * .5 + rng.normal(size=3) * .25)
                    L = L0 * rng.uniform(.8, 1.15) * (.75 + .35 * t)
                    for sg in ((1, -1) if S.get('opposite') else (1,)):
                        _leaf(leafM, cutM, S, q, unit(td * .55 + side * .85 * sg + UP * .15), up, L, col0, rng, n, geo)
            else:
                dl = unit(n * S.get('out', .55) + rng.normal(size=3) * .6 + UP * S.get('upward', .2))
                up = unit(n * .7 + UP * .4 + rng.normal(size=3) * .3)
                L = L0 * rng.uniform(.8, 1.2)
                _leaf(leafM, cutM, S, p - dl * L * .4, dl, up, L, col0, rng, n, geo)
    else:
        # sprig cards: one drawn twig of leaves per card
        tile = S.get('sprig', 'sprig_opp' if S.get('opposite') or box or E['kind'] == 'globe' else 'sprig_alt')
        size = L0 * (5.5, 9.0)[lod - 1] * S.get('sprig_scale', 1.0); nc = int(S.get('cards', S['leaves'] * S.get('twig', 1) / 18) * (1, .3)[lod - 1])
        for i in range(max(nc, 12)):
            p, n = env_point(E, rng, S['shell'] * 1.2)
            if not box and p[1] < S.get('min_y', .05): continue
            d = unit(n * .7 + rng.normal(size=3) * .5 + UP * .2)
            col = jitter_col(rng, lcols[rng.integers(len(lcols))], .1, .03)
            leafcard(cutM, p - d * size * .45, d, unit(n + UP * .3), size, size * .55, col, kind=tile, fold=.0, arch=.15, bias=n, bias_k=.5)
    # flowers / berries
    fl = S.get('flowers')
    if fl:
        nfl = int(fl['n'] * (1, .45, .2)[lod])
        for i in range(nfl):
            p, n = env_point(E, rng, S['shell'] * .25)
            if p[1] < S.get('min_y', .05) + .1: continue
            d = unit(n + UP * .4 + rng.normal(size=3) * .25)
            fk = fl['kind']; R = fl['R'] * rng.uniform(.9, 1.1) * (1 if lod == 0 else 1.25)
            c = lin(fl['cols'][rng.integers(len(fl['cols']))])
            fseg = (2, 1, 1)[lod]
            if fk == 'funnel':
                for k in range(fl.get('cluster', 1) if lod == 0 else 1):
                    dd = unit(d + rng.normal(size=3) * .35); funnel(leafM, p + dd * R * .2 + n * R * .1, dd, R * .9, R, c, lin(fl.get('throat', 0xffffff)), rng,
                                                                      seg=((6, 3) if lod == 0 else (3, 1)), spots=lin(fl['spots']) if 'spots' in fl and lod == 0 else None)
            elif fk == 'rose':
                for k in range(fl.get('cluster', 1) if lod == 0 else 1):
                    dd = unit(d + rng.normal(size=3) * .3) if k else d; pp = p + n * R * .15 + (rng.normal(size=3) * R * 1.3 if k else 0)
                    rose(leafM, pp, dd, R, c, rng, n=(fl.get('petals', 13), 8, 5)[lod], seg=fseg, inner=lin(fl['inner']) if 'inner' in fl else None)
                if fl.get('stamens') and lod == 0:
                    lathe(leafM, [(0, 0), (R * .22, R * .05), (R * .18, R * .2), (0, R * .22)], lin(fl['stamens']), at=p + n * R * .15 + d * R * .05, axis=d, sides=8, tile='disc')
            elif fk == 'mophead':
                mophead(leafM, p + n * R * .35, R, c, rng, florets=(fl.get('florets', 70), 30, 14)[lod], seg=fseg, col2=lin(fl['col2']) if 'col2' in fl else None)
            elif fk == 'fringe':
                fringe(leafM, p, d, R, c, rng, n=(6, 4, 3)[lod])
            elif fk == 'berries':
                if lod < 2: berries(woodM, p + n * .01, c, rng, n=fl.get('per', 8) if lod == 0 else 4, r=fl['R'], spread=fl.get('spread', .025))
            elif fk == 'spike':
                spike_flower(leafM, woodM, p, d, R, c, rng, lod)
    return dict(leaf=leafM, leafcut=cutM, wood=woodM)


def _leaf(M, CM, S, q, d, up, L, col, rng, n, geo):
    W = S['leaf_W'] * (L / S['leaf_L'])
    c = jitter_col(rng, col, S.get('vary', .10), .03); kind = S['leaf_kind']
    def one(q2, d2, L2, W2):
        if geo:
            leaf(M, q2, d2, up, L2, W2, c, kind=kind, fold=S.get('fold', .25), arch=S.get('arch', .15), curl=S.get('curl', 0),
                 twist=rng.uniform(-.3, .3), seg=S.get('seg', 3), tile=S.get('tile', 'leaf'), bias=n, bias_k=S.get('bias_k', .45), cols=3)
        else:
            leafcard(CM, q2, d2, up, L2, W2, c, kind=S.get('cut', kind), fold=S.get('fold', .25), arch=S.get('arch', .15), bias=n,
                     bias_k=S.get('bias_k', .45), twist=rng.uniform(-.3, .3))
    if S.get('compound'):     # pinnate leaf (rose, nandina): a rachis with paired leaflets and one at the tip
        k = S['compound']; x = unit(d); side = basis(x, up)[1]; npair = (k - 1) // 2
        for j in range(npair):
            q2 = q + x * L * 1.4 * (j + .6) / (npair + .6)
            for sgn in (1, -1): one(q2, unit(x * .55 + side * sgn), L * .55, W * .55)
        one(q + x * L * 1.4, x, L * .62, W * .6)
        return
    one(q, d, L, W)


def spike_flower(M, W, p, d, L, col, rng, lod):
    """lavender/salvia: a stalk ending in whorls of tiny florets"""
    d = unit(d * .4 + UP)
    top = p + d * L
    tube(W, [p - d * L * .3, p + d * L * .4, top], [.0016, .0013, .0009], lin(0x7d8a6a), sides=3, tile='stem', cap=False)
    nw = (11, 6, 3)[lod]
    for k in range(nw):
        q = p + d * L * (.70 + .30 * k / nw)
        for j in range(5 if lod == 0 else 3):
            a = j * 2 * math.pi / 5 + k * .7; o = rotv(basis(d)[1], d, a)
            leaf(M, q, unit(o * .8 + d * .6), unit(-o + d), L * .05, L * .04, jitter_col(rng, col, .1), kind='petal_round', fold=.3, arch=.0, curl=.4, seg=2, tile='petal', cols=3)
