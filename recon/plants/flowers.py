"""Flowers: species clumps built from real parts (stems, basal leaves, petals/tepals, discs, coronas, stamens).
Each builder returns {'leaf','leafcut','wood': Mesh} for one LOD. Sizes in species_flowers.py, sources in SPECS.md."""
import math
import numpy as np
from plantlib import Mesh, leaf, leafcard, tube, lathe, lin, unit, basis, rotv, jitter_col, grid_faces, vnormals, tile_uv
from shrubs import disc_flower, funnel, rose

UP = np.array([0, 1., 0])


def curve(p0, d0, L, bend, n, rng, wob=.02):
    """stem centreline: starts at p0 heading d0, bends by `bend` radians toward its lean, small wobble"""
    pts = [np.asarray(p0, float)]; d = unit(d0); lean = unit(np.array([d[0], 0, d[2]]) + 1e-6)
    for k in range(n):
        t = (k + 1) / n; dd = unit(d + lean * bend * t + rng.normal(size=3) * wob)
        pts.append(pts[-1] + dd * L / n)
    return np.array(pts)


def stem(W, pts, r0, r1, col, lod, rng):
    tube(W, pts, np.linspace(r0, r1, len(pts)), jitter_col(rng, col, .08), sides=(6, 4, 3)[lod], tile='stem', cap=True)


def strap_fountain(M, c, n, L, Wd, col, rng, lod, lean=(.15, .9), arch=.35, kind='strap', tile='blade', twist=.4):
    """basal strap/sword leaves arching out from a crown (daylily, daffodil, liriope, iris)"""
    seg = (5, 3, 2)[lod]
    for i in range(int(n * (1, .6, .35)[lod])):
        az = rng.uniform(0, 2 * math.pi); le = rng.uniform(*lean)
        out = np.array([math.cos(az), 0, math.sin(az)])
        d = unit(UP * math.cos(le) + out * math.sin(le))
        upn = unit(out * math.cos(le) - UP * math.sin(le))
        leaf(M, np.asarray(c) + out * .01, d, upn, L * rng.uniform(.75, 1.1), Wd * rng.uniform(.85, 1.1), jitter_col(rng, col, .10, .03),
             kind=kind, fold=.35, arch=arch * rng.uniform(.6, 1.3), twist=rng.uniform(-twist, twist), seg=seg, tile=tile, cols=3)


def rosette(M, CM, c, n, L, Wd, col, rng, lod, kind='lanceolate', lean=(.9, 1.35), cut=None, arch=.2, tile='leaf'):
    """basal rosette of leaves lying outward (daisy, coneflower, hosta, pansy)"""
    for i in range(int(n * (1, .6, .4)[lod])):
        az = i * 2.39996 + rng.uniform(-.2, .2); le = rng.uniform(*lean)
        out = np.array([math.cos(az), 0, math.sin(az)])
        d = unit(UP * math.cos(le) + out * math.sin(le)); upn = unit(UP * .8 + out * .2)
        Ls = L * rng.uniform(.7, 1.1)
        if cut:
            leafcard(CM, np.asarray(c) + out * .01, d, upn, Ls, Wd * Ls / L, jitter_col(rng, col, .1, .03), kind=cut, fold=.25, arch=arch, bias=UP, bias_k=.3)
        else:
            leaf(M, np.asarray(c) + out * .01, d, upn, Ls, Wd * Ls / L, jitter_col(rng, col, .1, .03), kind=kind, fold=.3, arch=arch, seg=(4, 3, 2)[lod], tile=tile, cols=3, bias=UP, bias_k=.3)


def cauline(M, CM, pts, n, L, Wd, col, rng, lod, kind='lanceolate', cut=None, opposite=False, droop=.25):
    """leaves along a stem (alternate or opposite), shrinking toward the top"""
    for k in range(int(n * (1, .6, .3)[lod])):
        t = .12 + .7 * k / max(n, 1); i = min(int(t * (len(pts) - 1)), len(pts) - 2)
        p = pts[i] + (pts[i + 1] - pts[i]) * ((t * (len(pts) - 1)) % 1); sd = unit(pts[i + 1] - pts[i])
        for sg in ((1, -1) if opposite else (1,)):
            az = k * (math.pi / 2 if opposite else 2.39996) + (0 if sg > 0 else math.pi)
            out = rotv(basis(sd)[1], sd, az); d = unit(out * .85 + sd * .5 - UP * droop * .3)
            s = 1 - .5 * t
            if cut: leafcard(CM, p, d, unit(UP + out * .2), L * s, Wd * s, jitter_col(rng, col, .1, .03), kind=cut, fold=.25, arch=.2, bias=UP, bias_k=.3)
            else: leaf(M, p, d, unit(UP + out * .2), L * s, Wd * s, jitter_col(rng, col, .1, .03), kind=kind, fold=.3, arch=.25, seg=(4, 3, 2)[lod], tile='leaf', cols=3)


# ------------------------------------------------------------------------------------------------ flower heads
def tulip(M, top, d, H, col, rng, lod, open_=.18):
    """6 tepals in two whorls forming a cup"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    for k in range(6):
        a = k * math.pi / 3 + (0 if k % 2 == 0 else 0); inner = k % 2
        out = y * math.cos(a) + z * math.sin(a)
        dd = unit(x * math.cos(open_ + .06 * inner) + out * math.sin(open_ + .06 * inner))
        leaf(M, top + out * H * (.10 - .03 * inner), dd, -out, H * (1 - .05 * inner), H * .72, jitter_col(rng, col, .06, .02), kind='tepal', fold=-.05, arch=-.12,
             curl=.75, seg=(4, 2, 2)[lod], tile='petal', cols=(5, 3, 3)[lod])


def daffodil(M, top, d, R, col, cor_col, rng, lod):
    """6 spreading tepals (perianth) + a trumpet corona"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    for k in range(6):
        a = k * math.pi / 3; out = y * math.cos(a) + z * math.sin(a)
        leaf(M, top, unit(out + x * .15), x, R, R * .55, jitter_col(rng, col, .05, .02), kind='tepal', fold=.1, arch=.05, curl=.1, seg=(3, 2, 2)[lod], tile='petal_vein', cols=3)
    L = R * .75
    lathe(M, [(R * .12, 0), (R * .26, L * .3), (R * .30, L * .75), (R * .42, L * .95), (R * .40, L)], cor_col, at=top, axis=x, sides=(14, 8, 6)[lod], tile='petal', uvmode='rev',
          wave=(lambda a, j: .07 * math.cos(a * 6) * (j >= 3)))


def lily6(M, top, d, R, col, throat, rng, lod, recurve=.35):
    """daylily / lily: 6 tepals from a short tube, recurving at the tips"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    for k in range(6):
        a = k * math.pi / 3 + (.5 if k % 2 else 0) * 0; inner = k % 2
        out = y * math.cos(a) + z * math.sin(a); dd = unit(x * .75 + out * .65)
        c = jitter_col(rng, col, .05, .02)
        leaf(M, top + out * R * .05, dd, -out + x * .3, R * (1.0 - .08 * inner), R * (.36 + .08 * inner), c, kind='tepal', fold=.25, arch=recurve, curl=.2,
             seg=(4, 3, 2)[lod], tile='petal_vein', cols=3)
    if lod == 0:
        for k in range(6):   # stamens
            o = rotv(y, x, k * 1.05)
            tube(M, [top, top + unit(x + o * .25) * R * .55, top + unit(x + o * .35) * R * .8], [.0012, .001, .0008], throat, sides=3, tile='stem', cap=False)


def pompom(M, top, d, R, col, rng, lod, layers=6):
    """double marigold / zinnia: ruffled petals in many layers, outer ones flat, inner upright"""
    x, y, z = basis(d, unit(rng.normal(size=3)))
    nl = (layers, 3, 2)[lod]
    for L_ in range(nl):
        t = L_ / max(nl - 1, 1); n = int((16 - 8 * t) * (1, .7, .5)[lod])
        for k in range(n):
            a = 2 * math.pi * k / n + L_ * .4; out = y * math.cos(a) + z * math.sin(a)
            ang = 1.35 - 1.1 * t
            dd = unit(x * math.cos(ang) + out * math.sin(ang))
            leaf(M, top + x * R * .25 * t, dd, x * .6 - out * .4, R * (.85 - .35 * t), R * .55, jitter_col(rng, col, .06, .02), kind='petal_round', fold=.1, arch=-.05,
                 curl=.15 + .5 * t, twist=rng.uniform(-.5, .5), seg=2, tile='petal', cols=3)


def pansy(M, top, d, R, col, face, rng, lod):
    """5 overlapping petals: 2 upper, 2 side, 1 broad lower with the dark 'face' blotch (painted by vertex colour)"""
    x, y, z = basis(d, UP)
    for k, (a, s, c) in enumerate(((115, 1.0, col), (65, 1.0, col), (160, .9, col), (20, .9, col), (270, 1.1, col))):
        out = y * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
        leaf(M, top + x * R * .02 * (k < 2), unit(out + x * .25), x, R * s, R * s * .95, jitter_col(rng, c, .04, .02), kind='petal_round', fold=.0, arch=.05, curl=.08,
             seg=(3, 2, 2)[lod], tile='petal_vein', cols=3)
    if lod < 2:
        lathe(M, [(0, 0), (R * .28, R * .01), (R * .2, R * .03), (0, R * .035)], face, at=top + x * R * .03, axis=x, sides=10, tile='petal', uvmode='polar')


# ------------------------------------------------------------------------------------------------ plants
def plant(S, lod, seed):
    rng = np.random.default_rng(seed); M, CM, W = Mesh('leaf'), Mesh('leafcut'), Mesh('wood')
    k = S['kind']; stemc = lin(S.get('stem_col', 0x5a7a3a)); leafc = lin(S.get('leaf_col', 0x4a6e2e))
    cols = [lin(c) for c in S.get('cols', [0xffffff])]
    nst = max(1, int(S.get('stems', 1) * (1, .7, .45)[lod])); spread = S.get('spread', .12)
    if S.get('mulch'):   # small soil disc under a clump so it sits on the ground
        lathe(W, [(0, .006), (spread * 1.25, .002), (spread * 1.3, -.01)], lin(0x3a2c20), sides=12, tile='soil', uvmode='polar')
    if k in ('daylily', 'daffodil', 'tulip', 'iris'):
        strap_fountain(M, (0, 0, 0), S['nleaves'], S['leaf_L'], S['leaf_W'], leafc, rng, lod, lean=S.get('lean', (.1, .8)), arch=S.get('arch', .35),
                       kind=S.get('leaf_kind', 'strap'), tile='blade')
    if k in ('daisy', 'coneflower', 'rudbeckia', 'pansy'):
        rosette(M, CM, (0, 0, 0), S['nleaves'], S['leaf_L'], S['leaf_W'], leafc, rng, lod, kind=S.get('leaf_kind', 'lanceolate'), cut=S.get('cut'),
                lean=S.get('lean', (.9, 1.35)), arch=S.get('arch', .2), tile=S.get('tile', 'leaf'))
    for i in range(nst):
        a = i * 2.39996 + rng.uniform(-.3, .3); r = spread * math.sqrt((i + .5) / nst)
        base = np.array([math.cos(a) * r, 0, math.sin(a) * r])
        H = S['H'] * rng.uniform(.82, 1.08); lean = S.get('stem_lean', .12) * (.4 + r / max(spread, 1e-6))
        d0 = unit(UP + np.array([math.cos(a), 0, math.sin(a)]) * lean + rng.normal(size=3) * .04)
        col = cols[rng.integers(len(cols))]
        if k == 'sunflower':
            pts = curve(base, d0, H, .05, 8, rng, .01); stem(W, pts, S['stem_r'], S['stem_r'] * .6, stemc, lod, rng)
            cauline(M, CM, pts[:-1], S['nleaves'], S['leaf_L'], S['leaf_W'], leafc, rng, lod, cut='cordate', droop=.6)
            top = pts[-1]; fd = unit(pts[-1] - pts[-2] + np.array([0, -.6, -.9]))
            disc_flower(M, top, fd, S['R'] * .42, (34, 22, 14)[lod], S['R'] * .62, S['R'] * .17, col, lin(S['disc']), rng, disc_h=.12, droop=.05,
                        seg=(2, 1, 1)[lod], layers=(2, 1, 1)[lod])
            # green bracts behind the head
            for j in range((14, 8, 0)[lod]):
                xb, yb, zb = basis(fd); o = rotv(yb, fd, j * 2 * math.pi / 14)
                leaf(M, top - fd * .01, unit(o - fd * .3), fd, S['R'] * .25, S['R'] * .09, stemc, kind='lanceolate', fold=.2, arch=.3, seg=2, tile='sepal', cols=3)
            continue
        pts = curve(base, d0, H, S.get('bend', .15), (6, 4, 3)[lod], rng, .015)
        stem(W, pts, S.get('stem_r', .0025), S.get('stem_r', .0025) * .7, stemc, lod, rng)
        top = pts[-1]; fd = unit(pts[-1] - pts[-2])
        if k == 'tulip':
            tulip(M, top, fd, S['R'], col, rng, lod)
        elif k == 'daffodil':
            nod = unit(fd * .25 + unit(np.array([d0[0], 0, d0[2]]) + 1e-6) * .9 - UP * .1)
            tube(W, [top, top + nod * .025], [.003, .0025], lin(0xb8a878), sides=4, tile='stem')
            daffodil(M, top + nod * .025, nod, S['R'], col, lin(S['corona']), rng, lod)
        elif k == 'daylily':
            for j in range((3, 2, 1)[lod]):
                dd = unit(fd + rng.normal(size=3) * .5 + UP * .2)
                lily6(M, top + rng.normal(size=3) * .03, dd, S['R'], col, lin(S.get('throat', 0xe8c040)), rng, lod)
        elif k in ('daisy', 'coneflower', 'rudbeckia'):
            if k != 'daisy' or True: cauline(M, CM, pts[:-1], S.get('cauline', 3), S['leaf_L'] * .6, S['leaf_W'] * .6, leafc, rng, lod, cut=S.get('cut'))
            disc_flower(M, top, unit(fd + UP * .3), S['R'] * S.get('disc_f', .3), (S['rays'], max(8, S['rays'] * 2 // 3), 8)[lod], S['R'] * (1 - S.get('disc_f', .3)) * 1.05,
                        S['R'] * S.get('ray_w', .32), col, lin(S['disc']), rng, disc_h=S.get('disc_h', .3), droop=S.get('droop', .1), seg=(2, 1, 1)[lod],
                        cone=(k == 'coneflower'), tile='petal_vein' if k != 'daisy' else 'petal')
            if k == 'coneflower' and lod == 0:   # spiky orange-brown cone florets
                x_, y_, z_ = basis(unit(fd + UP * .3)); Rd = S['R'] * S.get('disc_f', .3)
                for j in range(60):
                    rr = math.sqrt((j + .5) / 60) * Rd * .9; aa = j * 2.39996; h = Rd * .66 * (1 - (rr / Rd) ** 2)
                    p = top + x_ * h + (y_ * math.cos(aa) + z_ * math.sin(aa)) * rr
                    tube(W, [p, p + unit(x_ + (y_ * math.cos(aa) + z_ * math.sin(aa)) * rr / Rd) * Rd * .18], [.0016, .0003], lin(0xc0601e), sides=3, tile='stem', cap=False)
        elif k == 'marigold':
            cauline(M, CM, pts[:-1], 4, S['leaf_L'], S['leaf_W'], leafc, rng, lod, cut='serrate')
            pompom(M, top, unit(fd + UP * .5), S['R'], col, rng, lod)
        elif k == 'petunia':
            cauline(M, CM, pts[:-1], 3, S['leaf_L'], S['leaf_W'], leafc, rng, lod, cut='ovate', droop=.8)
            funnel(M, top, unit(fd * .3 + unit(rng.normal(size=3)) * .5 + UP * .4), S['R'] * .9, S['R'], col, lin(S.get('throat', 0xf0e060)), rng, seg=((5, 3) if lod == 0 else (3, 1)))
        elif k == 'pansy':
            pansy(M, top, unit(fd * .2 + unit(np.array([base[0], 0, base[2]]) + 1e-6) * .6 + UP * .4), S['R'], col, lin(S.get('face', 0x2a1a40)), rng, lod)
        elif k == 'hosta':
            pass
    if k == 'hosta':   # big cordate leaves on long petioles
        for i in range(int(S['nbig'] * (1, .6, .4)[lod])):
            a = i * 2.39996; le = rng.uniform(.45, 1.05); out = np.array([math.cos(a), 0, math.sin(a)])
            pd = unit(UP * math.cos(le) + out * math.sin(le)); pl = S['pet_L'] * rng.uniform(.7, 1.1)
            tube(W, [np.zeros(3), pd * pl * .5, pd * pl + UP * .01], [.004, .0035, .003], stemc, sides=(4, 3, 3)[lod], tile='stem', cap=False)
            col = leafc if not S.get('variegated') or rng.random() < .0 else leafc
            leaf(M, pd * pl, unit(out * .9 - UP * .25), unit(UP + out * .3), S['leaf_L'] * rng.uniform(.8, 1.1), S['leaf_W'], jitter_col(rng, col, .08, .02),
                 kind='cordate', fold=.35, arch=.35, curl=.1, seg=(6, 4, 2)[lod], tile='leaf_gloss', cols=(5, 3, 3)[lod], bias=UP, bias_k=.3)
            if S.get('variegated') and lod < 2:   # cream margin: a slightly larger pale leaf under the green one
                leaf(M, pd * pl - UP * .002, unit(out * .9 - UP * .25), unit(UP + out * .3), S['leaf_L'] * 1.0, S['leaf_W'] * 1.12, lin(0xe8e4c0),
                     kind='cordate', fold=.35, arch=.35, curl=.1, seg=(6, 4, 2)[lod], tile='leaf', cols=(5, 3, 3)[lod], bias=UP, bias_k=.3)
    return dict(leaf=M, leafcut=CM, wood=W)
