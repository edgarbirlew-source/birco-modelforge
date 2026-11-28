"""Shrubs, grass and flowers scenery kit v1 (2026-11-28) for the Cross Country Chaos maps (today drawn in code by car-game
src/flora.js shrub()/tuft(), src/fielddress.js and the alpine wildflower patches; 46 maps, about 27,000 plants).

Same method as the farm kit (scn_farm_g1.py): every variant and every LOD is ONE closed solid. Leaf clumps are faceted
convex hulls (crisp facets, no soft blobs), blades and fronds are chains of closed hulls, stems are closed rods, and
everything is joined with a real boolean union (manifold3d), so nothing pokes through and nothing floats.
Game LODs are cheap because these are drawn thousands of times per map. Metres, Y up.

    pip install manifold3d trimesh scipy rtree
    python recon/scenery/scn_shrubs_g1.py          -> host/public/models/data/scn_shrubs_v1.glb  (+ check report)
"""
import math, os, sys
import numpy as np
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Kit, Part, s2l, fbm
from scn_farm_g1 import Build, rot, align, lathe, prism, sweep, check

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')
ICO = [trimesh.creation.icosphere(subdivisions=s).vertices for s in (0, 1, 2)]


def mottled(hexes, f=1.6, amp=.28, seed=3):
    """leaf colour: picks between the given greens with fbm patches, so a clump is not one flat colour"""
    cs = np.array([s2l(h) for h in hexes])
    def col(P):
        n = fbm(P * f, 2, seed); k = np.clip(((n + 1) * .5 * len(cs)).astype(int), 0, len(cs) - 1)
        return cs[k] * (1 - amp / 2 + amp * fbm(P * f * 3.1, 1, seed + 1))[:, None]
    return col


class Plant(Build):
    def __init__(self, lod, seed):
        super().__init__(lod); self.rng = np.random.default_rng(seed)

    def blob(self, c, r, col, sy=1., sub=None, jit=.16, sx=1., sz=1.):
        """faceted leaf clump: jittered icosphere -> convex hull (crisp facets)"""
        V = ICO[(1, 1, 0)[self.lod] if sub is None else sub].copy()
        V = V * (1 + self.rng.uniform(-jit, jit, len(V)))[:, None] * r * np.array([sx, sy, sz])
        return self.put(trimesh.convex.convex_hull(V), col, None, c)

    def blade(self, base, az, lean, length, width, col, bend=.35, segs=4, th=.35, flat=False, rise=0.):
        """closed tapering blade: triangular (or flat) sections joined by convex hulls; returns the centreline"""
        sd = np.array([-math.sin(az), 0, math.cos(az)]); out = np.array([math.cos(az), 0, math.sin(az)])
        pts, P = [], np.asarray(base, float).copy(); ds = length / segs
        for k in range(segs + 1):
            t = k / segs; ang = lean + bend * t
            tg = out * math.sin(ang) + np.array([0, 1., 0]) * math.cos(ang)
            if k: P = P + tg * ds
            pts.append((P.copy(), tg))
        secs = []
        for k, (c, tg) in enumerate(pts):
            t = k / segs; w = width * (1 - t) ** .8 * (1 if t > 0 else .9)
            if k == segs: secs.append(np.array([c])); continue
            n = np.cross(tg, sd); n /= np.linalg.norm(n) + 1e-12
            if flat: secs.append(np.array([c + sd * w / 2, c + n * w * th * .5, c - sd * w / 2, c - n * w * th * .5]))
            else: secs.append(np.array([c + sd * w / 2, c - sd * w / 2, c + n * w * th]))
        self.put(sweep(secs), col)
        return [p for p, _ in pts]

    def mound(self, r, h, col, at=(0, 0, 0)):
        return self.lathe([(0, -.06), (r, -.06), (r * .8, h * .55), (r * .35, h * .95), (0, h)], col, at=at, sec=(12, 8, 6)[self.lod])

    def part(self):
        U, col = self.solid()
        p = Part('solid', 'plant'); N = U.face_normals
        for f, (a, b, c) in enumerate(U.faces):
            i = p.v(U.vertices[a], N[f], col[f]); p.v(U.vertices[b], N[f], col[f]); p.v(U.vertices[c], N[f], col[f]); p.tri(i, i + 1, i + 2)
        return [p], U


GREEN = [0x4e6a34, 0x5a7a3a, 0x445e2e, 0x66823e]
BARK = 0x5a4a3a


def _bush(B, cols, R=1.0, H=1.3, n=(7, 5, 3)):
    rng = B.rng; k = n[B.lod]
    B.rod((0, -.05, 0), (0, H * .45, 0), .07 * R, BARK, sec=6)
    centres = []
    for i in range(k):
        a = 2 * math.pi * i / max(1, k - 1) + rng.uniform(-.3, .3)
        if i == 0: c = np.array([0, H * .62, 0]); r = .55 * R
        else:
            d = rng.uniform(.35, .55) * R; c = np.array([math.cos(a) * d, H * rng.uniform(.38, .55), math.sin(a) * d]); r = rng.uniform(.38, .5) * R
            B.rod((0, H * .3, 0), c, .035 * R, BARK, sec=5)
        if B.lod == 2: r *= 1.08
        B.blob(c, r, mottled(cols), sy=.8); centres.append((c, r))
    return centres


def bush_round(lod):
    B = Plant(lod, 11); _bush(B, GREEN); return B


def bush_flowering(lod):
    B = Plant(lod, 12); cs = _bush(B, [0x4a6a36, 0x557838, 0x3e5a2c], R=.95, H=1.2)
    if lod < 2:
        petal = [0xe890b8, 0xf0b0cc, 0xd8709c]; rng = B.rng
        m = (8, 2)[lod]
        for c, r in cs:
            for _ in range(m):
                v = rng.normal(size=3); v[1] = abs(v[1]) + .4; v /= np.linalg.norm(v)
                B.blob(c + v * r * np.array([1, .8, 1]) * .88, .1 if lod == 0 else .15, petal[int(rng.integers(3))], sub=0, jit=.05, sy=.7)
    return B


def sagebrush(lod):
    B = Plant(lod, 13); rng = B.rng; cols = [0x8a9478, 0x7a8670, 0x98a284]
    k = (9, 4, 3)[lod]
    for i in range(k):
        a = 2 * math.pi * i / k + rng.uniform(-.3, .3); d = rng.uniform(.25, .55)
        top = np.array([math.cos(a) * d, rng.uniform(.45, .75), math.sin(a) * d])
        B.rod((math.cos(a) * .05, -.05, math.sin(a) * .05), top, .03, 0x6a5a48, sec=5)
        B.blob(top + [0, .08, 0], rng.uniform(.26, .34), mottled(cols, 2.2), sy=.65, jit=.22)
    B.blob((0, .55, 0), .34, mottled(cols, 2.2), sy=.7)
    B.lathe([(0, -.06), (.16, -.06), (.1, .2), (0, .45)], 0x6a5a48, sec=(8, 6, 5)[lod])
    return B


def hedge(lod):
    B = Plant(lod, 14); L, H, W, ch = 3.0, 1.3, .9, .12
    pts = [(sx * L / 2, y, sz * W / 2) for sx in (-1, 1) for sz in (-1, 1) for y in (-.04, H - ch)]
    pts += [(sx * (L / 2 - ch), H, sz * (W / 2 - ch)) for sx in (-1, 1) for sz in (-1, 1)]
    hull = trimesh.convex.convex_hull(np.array(pts, float))
    B.put(hull, mottled([0x3e5e2c, 0x4a6a32, 0x36522a], 2.5, .22))
    if lod < 2:
        n = (9, 4)[lod]
        for i in range(n):
            x = (i / (n - 1) - .5) * (L - .5)
            if lod == 0:
                for e in (-1, 1):
                    for y in (.45, .9): B.blob((x + B.rng.uniform(-.1, .1), y, e * (W / 2 - .06)), B.rng.uniform(.22, .3), mottled([0x3e5e2c, 0x4a6a32, 0x36522a], 2.5, .22), sy=1.1, sz=.35, sub=0, jit=.12)
            B.blob((x, H - .05, B.rng.uniform(-.15, .15)), B.rng.uniform(.28, .36), mottled([0x3e5e2c, 0x4a6a32, 0x36522a], 2.5, .22), sy=.45, sx=1.3, sz=1.1, jit=.12)
    return B


def grass_tuft(lod):
    B = Plant(lod, 15); rng = B.rng; cols = [0x7a8a3e, 0x8a9a48, 0x6a7a36, 0x9aa052]
    B.mound(.16, .1, cols[2])
    n = (28, 10, 5)[lod]
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.25, .25)
        B.blade((math.cos(az) * .05, 0, math.sin(az) * .05), az, rng.uniform(.15, .55), rng.uniform(.45, .75), (.06, .08, .11)[lod], cols[i % 4],
                bend=rng.uniform(.3, .7), segs=(4, 2, 1)[lod])
    return B


def grass_tall(lod):
    B = Plant(lod, 16); rng = B.rng; cols = [0x8a8a4a, 0x9a9a56, 0x7a7a40]
    B.mound(.28, .16, cols[2])
    n = (36, 10, 6)[lod]
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.2, .2)
        B.blade((math.cos(az) * .1, 0, math.sin(az) * .1), az, rng.uniform(.1, .4), rng.uniform(1.0, 1.5), (.07, .1, .16)[lod], cols[i % 3],
                bend=rng.uniform(.4, .9), segs=(5, 2, 1)[lod])
    k = (5, 3, 2)[lod]
    for i in range(k):
        az = rng.uniform(0, 2 * math.pi); tip = np.array([math.cos(az) * .3, rng.uniform(1.8, 2.2), math.sin(az) * .3])
        B.rod((0, .05, 0), tip, .015 if lod == 0 else .025, 0x9a9050, sec=(5, 4, 3)[lod])
        d = tip / np.linalg.norm(tip)
        B.blob(tip + d * .16, .065, mottled([0xe8dcb8, 0xd8ccA4, 0xf0e6c8], 4), sy=4.0, sub=(1, 0, 0)[lod], jit=.12)
    return B


def spinifex(lod):
    B = Plant(lod, 17); rng = B.rng; cols = [0xa89a58, 0xb8aa64, 0x9a8c4e]
    B.blob((0, .12, 0), .7, mottled(cols, 3), sy=.5, sub=(2, 1, 0)[lod], jit=.1)
    n = (90, 24, 8)[lod]
    for i in range(n):
        az = rng.uniform(0, 2 * math.pi); d = rng.uniform(0, .55)
        base = np.array([math.cos(az) * d, .1 + .3 * (1 - (d / .7) ** 2) ** .5 * .55, math.sin(az) * d])
        B.blade(base, az, .15 + d * 1.4 + rng.uniform(-.15, .15), rng.uniform(.45, .7), (.04, .07, .12)[lod], cols[i % 3], bend=.15, segs=(2, 1, 1)[lod], th=.6)
    return B


def fern(lod):
    B = Plant(lod, 18); rng = B.rng; cols = [0x3e6e2a, 0x4a7e32, 0x36622a]
    B.blob((0, .08, 0), .16, cols[2], sy=.8, sub=0)
    n = (9, 6, 4)[lod]
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.2, .2)
        cl = B.blade((0, .1, 0), az, rng.uniform(.25, .45), rng.uniform(.9, 1.2), (.1, .26, .34)[lod], cols[i % 3], bend=1.2, segs=(6, 3, 2)[lod], th=.12, flat=True)
        if lod == 0:
            sd = np.array([-math.sin(az), 0, math.cos(az)])
            for k in range(1, len(cl) - 1):
                for e in (-1, 1):
                    L = .32 * (1 - k / len(cl)) + .06
                    a2 = math.atan2((sd * e)[2], (sd * e)[0])
                    B.blade(cl[k] - (sd * e) * .02, a2, 1.35, L, .07, cols[(i + k) % 3], bend=.5, segs=2, th=.12, flat=True)
    return B


def wildflowers(lod):
    B = Plant(lod, 19); rng = B.rng
    B.blob((0, 0, 0), .9, mottled([0x557a34, 0x4a6e30, 0x62863a], 3), sy=.07, sub=(2, 1, 0)[lod], jit=.06)
    heads = [('daisy', 0xf4f2ea, 0xe8b830), ('poppy', 0xd8382a, 0x2a2420), ('lupine', 0x6a5ab8, None), ('buttercup', 0xf0c830, 0xd89a20), ('daisy', 0xf0a0c0, 0xe8c040)]
    n = (9, 6, 4)[lod]
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); d = rng.uniform(.1, .65); kind, c1, c2 = heads[i % len(heads)]
        h = rng.uniform(.3, .55); base = np.array([math.cos(a) * d, .02, math.sin(a) * d]); top = np.array([math.cos(a) * d + rng.uniform(-.06, .06), h, math.sin(a) * d + rng.uniform(-.06, .06)])
        B.rod((math.cos(a) * d, .02, math.sin(a) * d), top, (.012, .02, .03)[lod], 0x4a7030, sec=(5, 4, 3)[lod])
        if lod == 2:
            B.blob(top + [0, .03, 0], .09, c1, sy=.6, sub=0, jit=.05); continue
        if kind in ('daisy', 'buttercup'):
            np_ = (10 if kind == 'daisy' else 5) if lod == 0 else 5
            ro, ri = (.1, .03) if kind == 'daisy' else (.07, .035)
            star = [((ro if j % 2 == 0 else ri) * math.cos(math.pi * j / np_), (ro if j % 2 == 0 else ri) * math.sin(math.pi * j / np_)) for j in range(2 * np_)]
            B.put(prism(star, -.008, .008), c1, rot(pitch=math.pi / 2), top)
            B.lathe([(0, -.01), (.03, -.01), (.025, .02), (0, .03)], c2, at=top, sec=(8, 5)[lod])
        elif kind == 'poppy':
            B.lathe([(0, -.03), (.03, -.03), (.08, .03), (.09, .07), (.07, .07), (.025, .0), (0, .0)][:4] + [(0, .07)], c1, at=top, sec=(10, 6)[lod])
            B.lathe([(0, .05), (.025, .05), (.02, .09), (0, .09)], c2, at=top, sec=6)
        else:
            B.lathe([(0, -.02), (.05, -.02), (.045, .1), (.03, .2), (0, .27)], c1, at=top, sec=(8, 5)[lod])
        if lod == 0:
            for e in (-1, 1):
                B.blade(base + .35 * (top - base), a + e * 1.4, 1.0, .12, .05, 0x4a7030, bend=.4, segs=2, th=.15, flat=True)
    if lod == 0:
        for i in range(14):
            az = rng.uniform(0, 2 * math.pi); d = rng.uniform(.1, .7)
            B.blade((math.cos(az) * d, .04, math.sin(az) * d), az, rng.uniform(.1, .5), rng.uniform(.18, .3), .04, [0x6a8a3a, 0x5a7a34][i % 2], bend=.4, segs=2)
    return B


def reeds(lod):
    B = Plant(lod, 20); rng = B.rng; cols = [0x6a7a3a, 0x7a8a44, 0x5a6a34]
    B.mound(.3, .12, 0x4a5a30)
    n = (24, 9, 5)[lod]
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.2, .2)
        B.blade((math.cos(az) * .12, 0, math.sin(az) * .12), az, rng.uniform(.05, .25), rng.uniform(1.3, 1.8), (.05, .08, .13)[lod], cols[i % 3], bend=rng.uniform(.1, .4), segs=(4, 2, 1)[lod], th=.25, flat=True)
    k = (6, 4, 3)[lod]
    for i in range(k):
        az = rng.uniform(0, 2 * math.pi); d = rng.uniform(.05, .2); tip = np.array([math.cos(az) * d * 2, rng.uniform(1.6, 2.0), math.sin(az) * d * 2])
        B.rod((math.cos(az) * d, .05, math.sin(az) * d), tip + (tip - [0, 0, 0]) / np.linalg.norm(tip) * .15, (.012, .02, .03)[lod], 0x7a8040, sec=(5, 4, 3)[lod])
        lo = tip - tip / np.linalg.norm(tip) * .2
        B.rod(lo, tip, (.045, .05, .055)[lod], 0x6a4428, sec=(8, 6, 4)[lod])
    return B


VARIANTS = [('bush_round', bush_round), ('bush_flowering', bush_flowering), ('sagebrush', sagebrush), ('hedge', hedge),
            ('grass_tuft', grass_tuft), ('grass_tall', grass_tall), ('spinifex', spinifex), ('fern', fern),
            ('wildflowers', wildflowers), ('reeds', reeds)]


def main(only=None):
    K = Kit('scn_shrubs'); K.mat('plant', .9)
    x = 0.; report = {}; bad = 0
    for vid, fn in VARIANTS:
        if only and vid not in only: continue
        lods = []
        for lod in (0, 1, 2):
            parts, U = fn(lod).part(); lods.append(parts); r = check(U); report[f'{vid}__lod{lod}'] = r
            ok = r['watertight'] and r['winding'] and r['volume_positive'] and r['bodies'] == 1
            bad += not ok
            print(f"{vid:15s} lod{lod}  tris {r['tris']:6d}  closed {r['watertight']}  outward {r['volume_positive']}  pieces {r['bodies']}  {'OK' if ok else 'PROBLEM'}", flush=True)
        ext = max(abs(np.array(lods[0][0].P)[:, 0]).max(), .5)
        x += ext; K.variant(vid, (x, 0, 0), lods, dict(lod_note='LOD1 and LOD2 stand behind LOD0'), lod_dz=max(2.5, ext * 3)); x += ext + 1.2
    n = K.write(os.path.join(OUT, 'scn_shrubs_v1.glb'), dict(kit='scn_shrubs', version=1))
    tot = sum(v['tris'] for v in report.values())
    print('file', n, 'bytes; triangles in file', tot, '; ', 'ALL CLOSED, ONE PIECE EACH' if not bad else f'{bad} problems')
    return report, bad, tot


if __name__ == '__main__':
    main(sys.argv[1:] or None)
