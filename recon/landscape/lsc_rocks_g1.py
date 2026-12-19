"""ModelForge landscape library: rocks and natural stone formations, g1 (2026-11-29).

Work order "Master Landscape & Environment Asset Library", section 13. Builds on the approved scenery rocks v2 (smooth,
fractured, vertex-coloured; Edgar 2026-11-27 "Rocks and trees look good") but models with signed distance fields,
so arches, caves, overhangs, ledges, hollow vesicles and stacked slabs are possible, and every piece is one closed solid.

Two kits (each under the 200k-triangle file gate):
  lsc_rocks       stones and boulders by rock type: granite, weathered granite, mossy, limestone, sandstone, slate, shale,
                  basalt, quartz, river rocks, jagged, pebbles, riprap, volcanic, gravel and crushed-stone piles
  lsc_formations  granite outcrop, cliff face, canyon wall, cave entrance, cave interior, stalactites and stalagmites,
                  basalt columns, sea stack, coastal shelf, brain coral, branching coral, natural stone steps, retaining rocks
Every variant has three LODs (lod0 detail, lod1 game near, lod2 game far) with the same outline. Every shape is made
from a seed: build(variant, seed) gives a new, different rock of the same type, so a field of 50 boulders is 50 seeds,
not 50 copies (the kit shows three granite seeds side by side).
Colour references and sizes: docs/landscape/ROCKS_SPECS.md.

    python recon/landscape/lsc_rocks_g1.py [rocks|formations|all]
"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sdf import (sphere, ellipsoid, box, capsule, cone_y, hex_prism_y, smin, smax, rot_y, rot, fracture, lods, cavity, fbm, vnoise3)
from glbx import Scene, Mesh

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')


def lin(h):
    h = int(h.lstrip('#'), 16); return np.array([((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]) ** 2.2


PAL = {  # sRGB: mineral bands, weathered top, crevice, flecks (colour, amount), lichen (colour, amount), roughness
    'granite':   dict(cols=['#85868a', '#77797d', '#8f897f', '#6c6f73', '#9b968e'], top='#aaa9a3', dark='#3b3c3e', fleck=[('#c9a79a', .10), ('#1f1f21', .12), ('#e2e0da', .06)], lichen=('#b8b07a', .05)),
    'weathered': dict(cols=['#8e8d88', '#7f7e7a', '#9a958b', '#74736f'], top='#b4b2aa', dark='#46443f', fleck=[('#c3a79a', .06), ('#262628', .08)], lichen=('#a8a874', .09), streak='#5d5c58'),
    'limestone': dict(cols=['#b9b4a6', '#c6c0b0', '#a9a496', '#d0cbbc'], top='#dcd8cc', dark='#6f6a5e', fleck=[('#e8e4da', .05)], lichen=('#9a9a6a', .05), streak='#7d786c'),
    'sandstone': dict(cols=['#b87a4e', '#c78f60', '#a8693f', '#d29d6c', '#b98458'], top='#dcb48c', dark='#6a3f24', fleck=[], lichen=None, strata=True),
    'canyon':    dict(cols=['#b5562f', '#c46a3b', '#a5492a', '#d08250', '#b9643a', '#e0a070'], top='#e2a77a', dark='#5e2a17', fleck=[], lichen=None, strata=True, streak='#4a2e22'),
    'slate':     dict(cols=['#4a5058', '#545a62', '#40464d', '#5b5f66'], top='#6c7279', dark='#22262a', fleck=[('#6b6150', .04)], lichen=('#8a8f6a', .03)),
    'shale':     dict(cols=['#4b463f', '#57514a', '#433e38', '#5e574e'], top='#6e675e', dark='#211e1b', fleck=[], lichen=None, strata=True),
    'basalt':    dict(cols=['#3d3b39', '#474441', '#33312f', '#504b46'], top='#5e5852', dark='#1c1b1a', fleck=[('#6a5a4a', .03)], lichen=('#7a7a5a', .03)),
    'quartz':    dict(cols=['#e6e3df', '#d9d6d2', '#f1efec', '#cfcac4'], top='#f6f5f3', dark='#a8a39b', fleck=[], lichen=None, rough=.25),
    'river':     dict(cols=['#7d7a73', '#8e877b', '#6a6862', '#9c9282', '#5e5d5a', '#a39a8b', '#7b6f62'], top='#a8a296', dark='#4a4843', fleck=[('#d8d4cc', .04)], lichen=None, rough=.6, per_piece=True),
    'volcanic':  dict(cols=['#2a2523', '#3a2a24', '#4d2c22', '#1f1c1b', '#34302d'], top='#4a403a', dark='#0e0d0c', fleck=[('#6e3a26', .1)], lichen=None),
    'coastal':   dict(cols=['#6d6a64', '#78746c', '#615e58', '#827d73'], top='#9a958a', dark='#2a2926', fleck=[], lichen=('#c9b36a', .05), tide=True),
    'cave':      dict(cols=['#a89c86', '#b8ab92', '#94886f', '#c4b89e'], top='#d0c6b0', dark='#4a4234', fleck=[], lichen=None, rough=.55, wet=True),
    'coral_brain': dict(cols=['#c9a77a', '#d4b488', '#bf9a6c', '#dcbf94'], top='#e6cfa6', dark='#7a5c3a', fleck=[], lichen=None, rough=.8),
    'coral_branch': dict(cols=['#d98b72', '#e39a7e', '#cf7f68', '#eaa98d'], top='#f0bba0', dark='#8a4a3a', fleck=[], lichen=None, rough=.8),
}


def colour(mat, V, N, F, seed, size, ground=0.0, moss=0.0, snow=0.0, piece=None):
    M = PAL[mat]; cols = np.array([lin(c) for c in M['cols']]); top = lin(M['top']); dark = lin(M['dark'])
    cav = cavity(V, F, N, size * .012)
    q = V / max(size, 1e-6)
    y = V[:, 1] - ground
    t = (V[:, 1] / max(size, .3) * (5.5 if M.get('strata') else 2.2) + (fbm(q * 2.4 + seed, 3, seed + 61) - .5) * (1.0 if M.get('strata') else 2.4)) % len(cols)
    if M.get('per_piece') and piece is not None: t = (piece * 2.37 + fbm(q * 3, 2, seed) * .6) % len(cols)
    i0 = np.floor(t).astype(int) % len(cols); i1 = (i0 + 1) % len(cols); f = (t - np.floor(t))[:, None]; f = f * f * (3 - 2 * f)
    C = cols[i0] * (1 - f) + cols[i1] * f
    C = C * (.84 + .32 * fbm(q * 7 + seed, 3, seed + 71))[:, None]                     # mottling
    for fc, amt in M['fleck']:                                                       # mineral grains (feldspar, biotite, quartz)
        g = vnoise3(V * (90 / max(size, .5) ** .2) + seed * 1.7, seed + int(amt * 1000))
        m = np.clip((g - (1 - amt * 2.2)) * 8, 0, 1)
        C = C + (lin(fc) - C) * (m * .8)[:, None]
    if M.get('streak'):                                                              # rain streaks down the faces
        st = np.clip((vnoise3(np.c_[V[:, 0] * 9 / size ** .3, V[:, 1] * .6, V[:, 2] * 9 / size ** .3] + seed, seed + 5) - .55) * 3, 0, 1) * np.clip(1 - np.abs(N[:, 1]) * 1.5, 0, 1)
        C = C + (lin(M['streak']) - C) * (st * .45)[:, None]
    C = C + (top - C) * (np.clip(N[:, 1], 0, 1) * .38)[:, None]                       # sun-bleached tops
    C = C + (dark - C) * np.clip(np.maximum(cav, 0) * .75, 0, .9)[:, None]            # crevices
    C = C * (1 + np.clip(-cav, 0, 1) * .14)[:, None]                                  # worn edges catch light
    C = C * (.6 + .4 * np.clip((y + .03) / max(size * .25, .05), 0, 1))[:, None]       # contact shadow at the ground
    if M.get('tide'):                                                                 # dark wet band and barnacle line at the tide mark
        band = np.clip(1 - np.abs(y - .9) / .9, 0, 1) * (.6 + .4 * fbm(q * 9, 2, seed + 7))
        C = C * (1 - band * .55)[:, None]
        bar = np.clip((vnoise3(V * 40, seed + 8) - .6) * 4, 0, 1) * np.clip(1 - np.abs(y - 1.6) / .35, 0, 1)
        C = C + (lin('#d8d2c2') - C) * (bar * .7)[:, None]
    if M['lichen']:
        lc, amt = M['lichen']; l = np.clip((fbm(q * 11 + seed * 1.3, 3, seed + 81) - (1 - amt * 3.5)) * 9, 0, 1) * np.clip(N[:, 1] + .3, 0, 1)
        C = C + (lin(lc) - C) * (l * .75)[:, None]
    if moss > 0:
        edge = 1 - moss + (fbm(q * 3 + seed, 3, seed + 91) - .5) * .5
        m = np.clip((N[:, 1] - edge + .25) * 4, 0, 1) * np.clip(1 - np.maximum(cav, 0) * .2, 0, 1)
        mv = lin('#4f6b2c') * (.75 + .45 * fbm(q * 18, 2, seed + 97))[:, None]
        mv = mv + (lin('#7a8a3a') - mv) * np.clip(fbm(q * 6, 2, seed + 98) - .5, 0, 1)[:, None]
        C = C + (mv - C) * m[:, None]
    if snow > 0:
        m = np.clip((N[:, 1] - (1 - snow) + (fbm(q * 3, 2, seed + 99) - .5) * .3) * 5, 0, 1)
        C = C + (lin('#eef2f6') - C) * m[:, None]
    if M.get('wet'): C = C * .92
    return np.clip(C, 0, 1)


def warp_noise(p, seed, f, amp, oct=4):
    w = np.stack([fbm(p * f * .7 + o, 2, seed + i) for i, o in enumerate((0, 17.3, 41.7))], 1) - .5
    return (fbm(p * f + w * 1.2 + seed * 1.3, oct, seed) - .5) * 2 * amp


def ground_cut(d, p, sink):
    return np.maximum(d, -(p[:, 1] + sink))      # flat closed base just below ground: no floating, no open bottom


# ---------------------------------------------------------------- stones and boulders
def boulder(seed, ext=(1.7, 1.2, 1.5), lump=.13, planes=8, depth=.45, soft=.05, sink=.15, grain=.012):
    r = np.random.default_rng(seed); ext = np.array(ext) / 2; c = np.array([0, ext[1] * (1 - sink * 2), 0])
    def fn(p):
        d = ellipsoid(p, c, ext) - warp_noise(p, seed, 1.1 / ext.mean(), lump * ext.mean())
        d = fracture(d, p, c, r, planes, depth, soft, ext)
        d = d - (fbm(p * 6 / ext.mean() + seed, 2, seed + 21) - .5) * grain * 2 * ext.mean()
        return ground_cut(d, p, 0.0)
    return fn, -ext * 1.2 + c, ext * 1.2 + c


def weathered_granite(seed):
    """exfoliation: rounded dome shedding thin curved sheets (onion-skin weathering, common on Georgia granite)"""
    ext = np.array([1.3, .85, 1.1]); c = np.array([0, .45, 0])
    def fn(p):
        q = (p - c) / ext; rr = np.linalg.norm(q, axis=1) + (fbm(p * 1.3 + seed, 3, seed) - .5) * .25
        sheets = np.clip(np.sin(rr * 19) * 4, -1, 1) * .012 * (q[:, 1] > -.3)
        d = (rr - 1) * ext.mean() * .9 + sheets
        d = fracture(d, p, c, np.random.default_rng(seed), 3, .55, .08, ext)
        return ground_cut(d, p, 0.0)
    return fn, c - ext * 1.25, c + ext * 1.25


def limestone(seed):
    ext = np.array([1.6, 1.1, 1.3]); c = np.array([0, .4, 0]); r = np.random.default_rng(seed)
    pits = r.uniform(-1, 1, (26, 3)) * ext * .55 + c
    def fn(p):
        d = ellipsoid(p, c, ext / 2 * 1.1) - warp_noise(p, seed, 1.6, .1)
        d = fracture(d, p, c, r, 6, .5, .09, ext / 2)
        ang = np.arctan2(p[:, 2] - c[2], p[:, 0] - c[0])
        karren = np.abs(np.sin(ang * 9 + fbm(p * 2, 2, seed) * 3)) ** 4 * .025 * np.clip(1 - np.abs((p[:, 1] - c[1]) / .6), 0, 1)
        d = d + karren
        for k in pits:                                                              # solution pits
            d = smax(d, -(np.linalg.norm(p - k, axis=1) - r.uniform(.04, .09) if False else -(sphere(p, k, .07))), .02) if False else smax(d, -sphere(p, k, r.uniform(.035, .08)), .015)
        return ground_cut(d, p, 0.0)
    return fn, c - ext * .7, c + ext * .7


def sandstone_block(seed):
    r = np.random.default_rng(seed); c = np.array([0, .5, 0]); h = np.array([1.1, .62, .8])
    def fn(p):
        d = box(p, c, h, .12, rot_y(.3)) - warp_noise(p, seed, 1.2, .07)
        bed = (np.abs(np.sin((p[:, 1] + fbm(p * 1.5, 2, seed) * .06) * 2 * np.pi / .16)) ** 6) * .03   # bedding grooves
        d = d + bed
        d = fracture(d, p, c, r, 4, .6, .06, h)
        return ground_cut(d, p, 0.0)
    return fn, c - h * 1.6, c + h * 1.6


def slate_slabs(seed):
    r = np.random.default_rng(seed); slabs = []
    y = 0.0
    for k in range(6):
        t = r.uniform(.035, .07); w = r.uniform(.7, 1.1); l = r.uniform(.9, 1.4)
        slabs.append((np.array([r.normal(0, .08), y + t / 2, r.normal(0, .08)]), np.array([l / 2, t / 2, w / 2]), r.uniform(0, np.pi), r.normal(0, .04)))
        y += t * .98
    def fn(p):
        d = np.full(len(p), 9.0)
        for k, (c, h, a, tilt) in enumerate(slabs):
            R = rot_y(a) @ rot((1, 0, 0), tilt)
            s = box(p, c, h, .006, R)
            s = fracture(s, p, c, np.random.default_rng(seed + k), 5, .62, .01, h * np.array([1, 4, 1]))   # broken edges, flat faces
            s = s - (fbm(p * 8 + k, 2, seed + k) - .5) * .006
            d = np.minimum(d, s)
        return ground_cut(d, p, 0.01)
    return fn, np.array([-.9, -.02, -.9]), np.array([.9, y + .06, .9])


def shale(seed):
    c = np.array([0, .35, 0]); h = np.array([.9, .45, .6]); r = np.random.default_rng(seed)
    def fn(p):
        d = box(p, c, h, .05, rot_y(.5) @ rot((0, 0, 1), .25)) - warp_noise(p, seed, 1.3, .06)
        lay = np.abs(np.sin((p[:, 1] * .97 + p[:, 0] * .25) * 2 * np.pi / .045)) ** 3 * .02    # thin fissile layers
        d = d + lay * (1 + fbm(p * 3, 2, seed) * 1.5)
        d = fracture(d, p, c, r, 7, .5, .03, h)
        return ground_cut(d, p, 0.0)
    return fn, c - h * 1.7, c + h * 1.7


def jagged(seed):
    return boulder(seed, ext=(1.0, 2.2, .9), lump=.12, planes=14, depth=.32, soft=.012, sink=.06, grain=.008)


def quartz_cluster(seed):
    r = np.random.default_rng(seed); xs = []
    for k in range(13):
        a = r.uniform(0, 2 * np.pi); rad = r.uniform(0, .16); L = r.uniform(.18, .55); w = L * r.uniform(.12, .2)
        tilt = r.normal(0, .35); dirv = np.array([np.sin(tilt) * np.cos(a), np.cos(tilt), np.sin(tilt) * np.sin(a)])
        xs.append((np.array([np.cos(a) * rad, .05, np.sin(a) * rad]), dirv / np.linalg.norm(dirv), L, w, r.uniform(0, np.pi)))
    def fn(p):
        d = ellipsoid(p, np.array([0, .02, 0]), np.array([.36, .12, .3])) - warp_noise(p, seed, 3, .03)   # matrix rock
        for c, dv, L, w, spin in xs:                                                # hexagonal prisms with six-sided points
            up = np.array([0, 1.0, 0]); ax = np.cross(up, dv); ang = np.arccos(np.clip(dv @ up, -1, 1))
            R = rot(ax if np.linalg.norm(ax) > 1e-6 else (1, 0, 0), ang) @ rot_y(spin)
            q = (p - c) @ R
            x, z = np.abs(q[:, 0]), np.abs(q[:, 2]); hexd = np.maximum(x * .866025 + z * .5, z)
            taper = np.clip((q[:, 1] - L * .72) / (L * .28), 0, 1)
            pr = np.maximum(hexd - w * (1 - taper * .97), np.maximum(-q[:, 1], q[:, 1] - L))
            d = np.minimum(d, pr)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-.7, -.05, -.7]), np.array([.7, .7, .7])


def river_rocks(seed):
    r = np.random.default_rng(seed); st = []
    for k in range(9):
        a = r.uniform(0, 2 * np.pi); rad = r.uniform(.1, .9); s = r.uniform(.14, .34)
        st.append((np.array([np.cos(a) * rad, s * .3, np.sin(a) * rad]), np.array([s, s * r.uniform(.42, .6), s * r.uniform(.65, .9)]), r.uniform(0, np.pi)))
    def fn(p):
        d = np.full(len(p), 9.0)
        for c, e, a in st:
            q = (p - c) @ rot_y(a)
            d = np.minimum(d, ellipsoid(q, 0, e) - (fbm(p * 3 + a, 2, seed) - .5) * .012)
        return ground_cut(d, p, 0.02)
    return fn, np.array([-1.3, -.05, -1.3]), np.array([1.3, .4, 1.3]), [s[0] for s in st]


def pebbles(seed):
    r = np.random.default_rng(seed); st = []
    for k in range(28):
        a = r.uniform(0, 2 * np.pi); rad = np.sqrt(r.uniform()) * .55; s = r.uniform(.03, .075)
        st.append((np.array([np.cos(a) * rad, s * .25, np.sin(a) * rad]), np.array([s, s * r.uniform(.45, .7), s * r.uniform(.6, .9)]), r.uniform(0, np.pi)))
    def fn(p):
        d = np.full(len(p), 9.0)
        for c, e, a in st: d = np.minimum(d, ellipsoid((p - c) @ rot_y(a), 0, e))
        return ground_cut(d, p, 0.005)
    return fn, np.array([-.7, -.02, -.7]), np.array([.7, .12, .7]), [s[0] for s in st]


def riprap(seed):
    """angular quarry stone pile (erosion control): 14 broken blocks, each overlapping its neighbours"""
    r = np.random.default_rng(seed); st = []
    for k in range(16):
        a = r.uniform(0, 2 * np.pi); rad = np.sqrt(r.uniform()) * 1.1; s = r.uniform(.22, .4)
        st.append((np.array([np.cos(a) * rad, s * .5 + (1.1 - rad) * .35, np.sin(a) * rad]), s, k))
    def fn(p):
        d = np.full(len(p), 9.0)
        for c, s, k in st:
            b = box(p, c, (s, s * .75, s * .9), .015, rot_y(k * 1.3) @ rot((1, 0, 1), k * .4))
            b = fracture(b, p, c, np.random.default_rng(seed + k), 4, .55, .01, (s, s, s))
            d = np.minimum(d, b)
        return ground_cut(d, p, 0.05)
    return fn, np.array([-1.6, -.1, -1.6]), np.array([1.6, 1.0, 1.6]), [s[0] for s in st]


def volcanic(seed):
    ext = np.array([1.2, .8, 1.0]); c = np.array([0, .32, 0]); r = np.random.default_rng(seed)
    ves = r.uniform(-1, 1, (90, 3)) * ext * .6 + c; vr = r.uniform(.015, .05, 90)
    def fn(p):
        d = ellipsoid(p, c, ext / 2) - warp_noise(p, seed, 2.2, .1)
        d = fracture(d, p, c, r, 5, .5, .04, ext / 2)
        for k, v in zip(ves, vr): d = np.maximum(d, -sphere(p, k, v))               # gas vesicles open at the surface
        return ground_cut(d, p, 0.0)
    return fn, c - ext * .75, c + ext * .75


def gravel_pile(seed, angular=False):
    r = np.random.default_rng(seed); st = []
    for k in range(90):
        a = r.uniform(0, 2 * np.pi); rad = np.sqrt(r.uniform()) * .8; s = r.uniform(.035, .07)
        hgt = max(0, (1 - rad / .85)) * .42
        st.append((np.array([np.cos(a) * rad, hgt + r.uniform(-.02, .02), np.sin(a) * rad]), s, k))
    def fn(p):
        rr = np.hypot(p[:, 0], p[:, 2])
        d = (p[:, 1] - np.clip(1 - rr / .85, 0, 1) * .4) * .7 + .02                  # cone core (angle of repose ~ 30 degrees)
        d = np.maximum(d, rr - .9)
        for c, s, k in st:
            if angular: b = box(p, c, (s, s * .7, s * .85), .006, rot_y(k * 1.7) @ rot((1, 0, 1), k * .7))
            else: b = ellipsoid((p - c) @ rot_y(k * 1.3), 0, (s, s * .7, s * .85))
            d = np.minimum(d, b)
        return ground_cut(d, p, 0.01)
    return fn, np.array([-1.0, -.03, -1.0]), np.array([1.0, .55, 1.0]), [s[0] for s in st]


# ---------------------------------------------------------------- formations
def granite_outcrop(seed):
    """low granite dome with exfoliation sheets and shallow weathering pits (Piedmont 'flat rock' outcrop)"""
    c = np.array([0, -1.2, 0]); ext = np.array([4.5, 1.9, 3.4]); r = np.random.default_rng(seed)
    pans = [(np.array([r.uniform(-1.6, 1.6), 0, r.uniform(-1.2, 1.2)]), r.uniform(.25, .5)) for _ in range(5)]
    def fn(p):
        q = (p - c) / ext; rr = np.linalg.norm(q, axis=1) + (fbm(p * .5 + seed, 3, seed) - .5) * .12
        d = (rr - 1) * ext.mean() * .8 + np.clip(np.sin(rr * 14) * 3, -1, 1) * .03
        d = fracture(d, p, c, r, 4, .7, .12, ext)
        for k, (cc, rad) in enumerate(pans):                                        # weathering pans (gnammas) on the top
            top = cc.copy(); top[1] = 0.62
            d = smax(d, -ellipsoid(p, top, (rad, .1, rad * .8)), .05)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-2.6, -.05, -2.0]), np.array([2.6, .9, 2.0])


def cliff_face(seed):
    r = np.random.default_rng(seed)
    def fn(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        face = z - .6 * np.sin(x * .8 + seed) * .4 - warp_noise(p, seed, .45, .55) - (y / 6) * .5
        joints = np.zeros(len(p))
        for k in range(6):                                                          # vertical joints split the face into blocks
            jx = -3.4 + k * 1.35 + r.normal(0, .25)
            joints = np.maximum(joints, np.clip(1 - np.abs(x - jx - fbm(p * .7, 2, seed + k) * .3) / .09, 0, 1) * .22)
        ledges = np.clip(np.sin((y + fbm(p * .6, 2, seed + 9) * .5) * 2 * np.pi / 1.4) * 3, -1, 1) * .07
        d = smax(face + joints + ledges, -(z + 1.6), .1)                               # back of the slab (closed)
        d = smax(d, np.abs(x) - 4.0 - fbm(p * .8, 2, seed + 3) * .4, .2)
        d = smax(d, y - 5.5 - (fbm(p * .7, 3, seed + 4) - .5) * 1.2, .25)
        d = d - (fbm(p * 2.5, 2, seed + 5) - .5) * .06
        return ground_cut(d, p, 0.0)
    return fn, np.array([-4.6, -.05, -1.8]), np.array([4.6, 6.4, 1.6])


def canyon_wall(seed):
    """layered sandstone wall: hard beds stand out as ledges, soft beds recess (stepped profile)"""
    def fn(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        yy = y + (fbm(p * .3, 2, seed) - .5) * .6
        bed = (yy / .9) % 1; hard = (np.floor(yy / .9) % 3 != 1)
        recess = np.where(hard, np.clip(bed - .82, 0, 1) * 2.5, .35 + np.sin(bed * np.pi) * .15)
        face = z + y * .18 + recess * .9 - warp_noise(p, seed, .35, .45) - np.sin(x * .55 + seed) * .35
        d = smax(face, -(z + 2.6), .1)
        d = smax(d, np.abs(x) - 5.0, .3)
        d = smax(d, y - 7.2 - (fbm(p * .5, 2, seed + 4) - .5) * .8, .3)
        d = d - (fbm(p * 3, 2, seed + 5) - .5) * .04
        return ground_cut(d, p, 0.0)
    return fn, np.array([-5.4, -.05, -2.8]), np.array([5.4, 7.8, 2.0])


def cave_entrance(seed):
    def fn(p):
        hill = ellipsoid(p, np.array([0, -.8, -2.2]), np.array([4.2, 4.0, 3.6])) - warp_noise(p, seed, .5, .45)
        hill = smax(hill, p[:, 2] - .7 - (fbm(p * .6, 2, seed) - .5) * .5, .4)        # steep face at the front
        mouth = ellipsoid(p, np.array([0, 1.0, .5]), np.array([1.35, 1.25, 2.4])) - warp_noise(p, seed + 3, 1.1, .18)
        tunnel = capsule(p, (0, .9, .2), (0, .7, -3.6), lambda t: 1.15 - t * .3)
        void = smin(mouth, tunnel, .4)
        d = smax(hill, -void, .12)
        d = d - (fbm(p * 2.5, 2, seed + 5) - .5) * .05
        return ground_cut(d, p, 0.0)
    return fn, np.array([-4.4, -.05, -5.0]), np.array([4.4, 3.6, 1.6])


def stalactite_set(r, n, y_ceiling, y_floor, area):
    tips = []
    for k in range(n):
        x, z = r.uniform(-area[0], area[0]), r.uniform(-area[1], area[1]); L = r.uniform(.25, .9) * (y_ceiling - y_floor) * .5
        tips.append((x, z, L, r.uniform(.06, .14)))
    return tips


def cave_interior(seed):
    """a cut-open chamber: ceiling with stalactites, floor with stalagmites, one joined column, flowstone walls"""
    r = np.random.default_rng(seed)
    st = stalactite_set(r, 16, 3.0, 0.0, (2.2, 1.6)); sg = stalactite_set(r, 11, 3.0, 0.0, (2.2, 1.6))
    def fn(p):
        outer = box(p, np.array([0, 1.6, -.2]), np.array([3.2, 1.8, 2.4]), .4) - warp_noise(p, seed, .6, .2)
        room = ellipsoid(p, np.array([0, 1.4, .6]), np.array([2.8, 1.7, 2.6])) - warp_noise(p, seed + 1, .8, .22)
        d = smax(outer, -room, .25)
        for x, z, L, w in st:                                                        # stalactites hang from the ceiling
            q = p.copy(); q[:, 1] = 3.15 - p[:, 1]
            d = smin(d, cone_y(q, (x, -.4, z), L + .4, w, .008), .06)
        for x, z, L, w in sg:                                                        # stalagmites: blunter, wider
            d = smin(d, cone_y(p, (x, -.1, z), L * .7 + .1, w * 1.5, w * .35), .08)
        col = cone_y(p, (1.1, -.1, -.4), 3.3, .3, .3) - np.abs(np.sin(p[:, 1] * 5)) * .05   # column where the two met
        d = smin(d, col, .25)
        flow = np.abs(np.sin(p[:, 0] * 6 + fbm(p, 2, seed) * 4)) ** 3 * .03              # flowstone ribs
        d = d + flow
        return ground_cut(d, p, 0.0)
    return fn, np.array([-3.5, -.05, -2.8]), np.array([3.5, 3.6, 2.4])


def stalactites(seed):
    r = np.random.default_rng(seed)
    st = stalactite_set(r, 9, 2.4, 0, (.9, .6)); sg = stalactite_set(r, 8, 2.4, 0, (.9, .6))
    def fn(p):
        ceil = box(p, np.array([0, 2.55, 0]), np.array([1.2, .18, .85]), .08) - warp_noise(p, seed, 1.2, .07)
        base = box(p, np.array([0, .05, 0]), np.array([1.2, .1, .85]), .06) - warp_noise(p, seed + 1, 1.2, .05)
        d = np.minimum(ceil, base)
        for x, z, L, w in st:
            q = p.copy(); q[:, 1] = 2.45 - p[:, 1]
            d = smin(d, cone_y(q, (x, -.1, z), L + .1, w, .006) - np.abs(np.sin(p[:, 1] * 14)) * .006, .05)
        for x, z, L, w in sg:
            d = smin(d, cone_y(p, (x, .1, z), L * .8, w * 1.4, w * .3), .06)
        d = smin(d, cone_y(p, (-.5, .1, .2), 2.4, .16, .16) - np.abs(np.sin(p[:, 1] * 9)) * .02, .15)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-1.4, -.05, -1.0]), np.array([1.4, 2.8, 1.0])


def basalt_columns(seed):
    """columnar jointing: hexagonal columns about 0.5 m across, stepped tops"""
    r = np.random.default_rng(seed); cols = []
    R = .26
    for i in range(-5, 6):
        for j in range(-3, 4):
            x = i * R * 1.5; z = (j + (i % 2) * .5) * R * 1.732
            if (x / 2.4) ** 2 + (z / 1.4) ** 2 > 1: continue
            top = 1.0 + 1.6 * np.exp(-((x + .4) ** 2) / 2.2) + r.uniform(-.25, .25)
            cols.append((x + r.normal(0, .015), z + r.normal(0, .015), top, R * r.uniform(.93, .99)))
    def fn(p):
        d = np.full(len(p), 9.0)
        for x, z, top, rr in cols:
            c = hex_prism_y(p, (x, 0, z), rr * .866, -.1, top) - .012                       # flat-to-flat, small chamfer
            c = smax(c, p[:, 1] - top + (p[:, 0] - x) * .08, .02)                        # slightly sloped broken tops
            d = np.minimum(d, c)
        d = d - (fbm(p * 5, 2, seed) - .5) * .01
        return ground_cut(d, p, 0.0)
    return fn, np.array([-2.7, -.05, -1.7]), np.array([2.7, 3.0, 1.7])


def sea_stack(seed):
    def fn(p):
        d = cone_y(p, (0, -.2, 0), 6.5, 1.5, .9) - warp_noise(p, seed, .6, .35)
        d = fracture(d, p, np.array([0, 3, 0]), np.random.default_rng(seed), 6, .55, .06, (1.5, 3.2, 1.5))
        notch = np.exp(-((p[:, 1] - .9) / .45) ** 2) * .32                             # wave-cut notch at the tide line
        d = d + notch
        arch = capsule(p, (-2, 1.1, .3), (2, 1.3, .1), .55) - warp_noise(p, seed + 2, 1.2, .1)   # sea arch through the base
        d = smax(d, -arch, .2)
        ledge = box(p, np.array([1.2, .15, .6]), np.array([1.4, .3, 1.0]), .12) - warp_noise(p, seed + 4, 1, .12)
        d = smin(d, ledge, .3)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-2.8, -.05, -2.2]), np.array([2.8, 6.8, 2.2])


def coastal_shelf(seed):
    """wave-cut rock platform with tide pools and boulders"""
    r = np.random.default_rng(seed); pools = [(np.array([r.uniform(-1.8, 1.8), .55, r.uniform(-1.1, 1.1)]), r.uniform(.3, .6)) for _ in range(4)]
    def fn(p):
        d = p[:, 1] - .55 - warp_noise(p, seed, .7, .2) + np.clip(np.abs(p[:, 2]) - 1.0, 0, None) * .5
        d = smax(d, box(p, np.array([0, .2, 0]), np.array([2.6, .6, 1.7]), .4), .2)
        for c, rad in pools: d = smax(d, -ellipsoid(p, c, (rad, .18, rad * .8)), .06)
        for k in range(4):
            c = np.array([r.uniform(-2, 2), .7, r.uniform(-1.2, 1.2)])
            d = smin(d, ellipsoid(p, c, (r.uniform(.25, .45), .3, .3)) - warp_noise(p, seed + k, 2, .05), .06)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-2.8, -.05, -1.9]), np.array([2.8, 1.2, 1.9])


def coral_brain(seed):
    def fn(p):
        c = np.array([0, .05, 0])
        d = ellipsoid(p, c, (.55, .42, .5)) - warp_noise(p, seed, 1.5, .05)
        q = (p - c); ang = fbm(q * 3, 2, seed) * 6
        groove = np.abs(np.sin((q[:, 0] * np.cos(ang) + q[:, 2] * np.sin(ang)) * 32 + fbm(q * 5, 2, seed + 1) * 9)) ** 2 * .018   # meandering valleys
        d = d + groove * (q[:, 1] > -.1)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-.7, -.05, -.7]), np.array([.7, .5, .7])


def coral_branch(seed):
    r = np.random.default_rng(seed); segs = []
    def grow(a, dv, L, rad, depth):
        b = a + dv * L; segs.append((a, b, rad))
        if depth == 0: return
        for k in range(2 if depth > 1 else r.integers(2, 4)):
            nd = dv + r.normal(0, .55, 3); nd[1] = abs(nd[1]) + .4; nd /= np.linalg.norm(nd)
            grow(b, nd, L * r.uniform(.6, .85), rad * .78, depth - 1)
    for k in range(5):
        a = r.uniform(0, 2 * np.pi); grow(np.array([np.cos(a) * .12, 0, np.sin(a) * .12]), np.array([np.cos(a) * .5, 1, np.sin(a) * .5]) / 1.12, .22, .045, 3)
    def fn(p):
        d = ellipsoid(p, np.array([0, 0, 0]), (.3, .08, .3))
        for a, b, rad in segs: d = smin(d, capsule(p, a, b, lambda t, rad=rad: rad * (1 - t * .25)), .02)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-.9, -.05, -.9]), np.array([.9, 1.0, .9])


def stone_steps(seed):
    r = np.random.default_rng(seed); st = []
    for k in range(5):
        st.append((np.array([r.normal(0, .08), .1 + k * .17, -k * .38]), np.array([r.uniform(.55, .7), .1, r.uniform(.22, .28)]), r.normal(0, .08)))
    def fn(p):
        slope = p[:, 1] - np.clip(-p[:, 2] * .45 + .05, 0, .95) - warp_noise(p, seed, 1, .05)   # earth bank the steps are set into
        slope = smax(slope, np.abs(p[:, 0]) - 1.0, .1); slope = smax(slope, np.abs(p[:, 2] + .8) - 1.2, .1)
        d = slope
        for k, (c, h, a) in enumerate(st):
            s = box(p, c, h, .025, rot_y(a)) - warp_noise(p, seed + k, 3, .012)
            s = fracture(s, p, c, np.random.default_rng(seed + 10 + k), 4, .7, .01, h * np.array([1, 3, 1]))
            d = np.minimum(d, s)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-1.1, -.05, -2.1]), np.array([1.1, 1.1, .5])


def retaining_rocks(seed):
    """dry-stacked boulder retaining wall, battered back against the slope"""
    r = np.random.default_rng(seed); st = []
    for row in range(3):
        n = 5 - row; y = .25 + row * .4
        for k in range(n):
            x = (k - (n - 1) / 2) * .8 + r.normal(0, .06)
            st.append((np.array([x, y, -row * .18]), np.array([r.uniform(.42, .5), r.uniform(.24, .3), r.uniform(.3, .38)]), r.normal(0, .25)))
    def fn(p):
        bank = smax(p[:, 1] - 1.25 + p[:, 2] * .2, -(p[:, 2] + .25), .1)
        bank = smax(bank, np.abs(p[:, 0]) - 2.3, .1); bank = smax(bank, -p[:, 2] - 1.4, .1)
        d = bank
        for k, (c, h, a) in enumerate(st):
            s = ellipsoid(p, c, h * 1.1) - warp_noise(p, seed + k, 2.2, .04)
            s = fracture(s, p, c, np.random.default_rng(seed + 20 + k), 5, .55, .03, h)
            d = np.minimum(d, s)
        return ground_cut(d, p, 0.0)
    return fn, np.array([-2.4, -.05, -1.5]), np.array([2.4, 1.5, .7])


# ---------------------------------------------------------------- catalogue
# id, title, builder, material, seed, grid step (m), lod tris, options, real size note
ROCKS = [
    ('granite_boulder_a', 'Granite boulder (seed 1)', lambda s: boulder(s), 'granite', 101, .022, (8000, 1200, 300), {}, '1.7 m'),
    ('granite_boulder_b', 'Granite boulder (seed 2)', lambda s: boulder(s, ext=(2.1, 1.3, 1.6), planes=9), 'granite', 202, .024, (8000, 1200, 300), {}, '2.1 m'),
    ('granite_boulder_c', 'Granite boulder (seed 3)', lambda s: boulder(s, ext=(1.2, .9, 1.1), planes=7), 'granite', 303, .018, (6000, 900, 240), {}, '1.2 m'),
    ('weathered_granite', 'Weathered granite (exfoliation)', weathered_granite, 'weathered', 104, .022, (8000, 1200, 300), {}, '1.3 m'),
    ('mossy_boulder', 'Moss-covered boulder', lambda s: boulder(s, ext=(1.8, 1.1, 1.5), lump=.16, planes=6, soft=.09), 'granite', 105, .022, (8000, 1200, 300), dict(moss=.55), '1.8 m'),
    ('limestone_rock', 'Limestone rock (solution pits)', limestone, 'limestone', 106, .02, (8000, 1200, 300), {}, '1.6 m'),
    ('sandstone_block', 'Sandstone block (bedding)', sandstone_block, 'sandstone', 107, .02, (8000, 1200, 300), {}, '2.2 m'),
    ('slate_slabs', 'Slate slabs (stacked)', slate_slabs, 'slate', 108, .012, (8000, 1200, 300), {}, '1.3 m'),
    ('shale_outcrop', 'Shale (thin layers)', shale, 'shale', 109, .014, (8000, 1200, 300), {}, '1.8 m'),
    ('basalt_boulder', 'Basalt boulder', lambda s: boulder(s, ext=(1.5, 1.0, 1.3), lump=.1, planes=10, depth=.4, soft=.025), 'basalt', 110, .02, (7000, 1100, 280), {}, '1.5 m'),
    ('quartz_cluster', 'Quartz crystal cluster', quartz_cluster, 'quartz', 111, .008, (8000, 1200, 300), {}, '0.6 m'),
    ('river_rocks', 'River rocks (smooth, rounded)', river_rocks, 'river', 112, .012, (8000, 1200, 300), {}, '2 m group'),
    ('jagged_rock', 'Jagged rock', jagged, 'granite', 113, .02, (8000, 1200, 300), {}, '2.2 m tall'),
    ('pebbles', 'Pebbles', pebbles, 'river', 114, .006, (6000, 900, 300), {}, '1.1 m patch'),
    ('riprap', 'Riprap (angular stone)', riprap, 'granite', 115, .02, (9000, 1400, 360), {}, '3 m pile'),
    ('volcanic_rock', 'Volcanic rock (vesicular)', volcanic, 'volcanic', 116, .014, (8000, 1200, 300), {}, '1.2 m'),
    ('gravel_pile', 'Gravel pile', gravel_pile, 'river', 117, .012, (8000, 1200, 300), {}, '1.8 m pile'),
    ('crushed_stone_pile', 'Crushed stone pile', lambda s: gravel_pile(s, True), 'granite', 118, .012, (8000, 1200, 300), {}, '1.8 m pile'),
]
FORMATIONS = [
    ('granite_outcrop', 'Granite outcrop (dome, weathering pans)', granite_outcrop, 'weathered', 201, .05, (12000, 1800, 450), {}, '5 m'),
    ('cliff_face', 'Cliff face (jointed, ledges)', cliff_face, 'granite', 202, .07, (16000, 2400, 600), dict(moss=.25), '8 m wide, 6 m tall'),
    ('canyon_wall', 'Canyon wall (layered sandstone)', canyon_wall, 'canyon', 203, .08, (16000, 2400, 600), {}, '10 m wide, 7.5 m tall'),
    ('cave_entrance', 'Cave entrance', cave_entrance, 'limestone', 204, .07, (14000, 2100, 520), dict(moss=.35), '8 m, mouth 2.6 m wide'),
    ('cave_interior', 'Cave interior (cut-away chamber)', cave_interior, 'cave', 205, .045, (16000, 2400, 600), {}, '6.5 m'),
    ('stalactites', 'Stalactites and stalagmites', stalactites, 'cave', 206, .02, (10000, 1500, 380), {}, '2.5 m tall'),
    ('basalt_columns', 'Basalt columns (hexagonal)', basalt_columns, 'basalt', 207, .03, (12000, 1800, 450), {}, '5 m'),
    ('sea_stack', 'Sea stack with arch', sea_stack, 'coastal', 208, .06, (12000, 1800, 450), {}, '6.5 m tall'),
    ('coastal_shelf', 'Coastal rock shelf with tide pools', coastal_shelf, 'coastal', 209, .035, (10000, 1500, 380), {}, '5 m'),
    ('coral_brain', 'Brain coral', coral_brain, 'coral_brain', 210, .008, (8000, 1200, 300), {}, '1.1 m'),
    ('coral_branching', 'Branching coral (staghorn)', coral_branch, 'coral_branch', 211, .01, (9000, 1400, 350), {}, '1.5 m'),
    ('stone_steps', 'Natural stone steps', stone_steps, 'sandstone', 212, .025, (9000, 1400, 350), {}, '5 steps, 2 m run'),
    ('retaining_rocks', 'Natural retaining rock wall', retaining_rocks, 'granite', 213, .03, (11000, 1600, 400), dict(moss=.2), '4.4 m long, 1.3 m tall'),
]


def make(entry):
    vid, title, fn, mat, seed, step, tris, opt, size_note = entry
    res = fn(seed); f, lo, hi = res[:3]; centres = res[3] if len(res) > 3 else None
    t0 = time.time(); L = lods(f, lo, hi, step, tris)
    out = []
    size = float(np.max(np.asarray(hi) - np.asarray(lo)))
    for li, (V, F, N) in enumerate(L):
        piece = None
        if centres is not None:
            cc = np.array(centres); piece = np.argmin(((V[:, None, :] - cc[None]) ** 2).sum(-1), 1).astype(float)
        C = colour(mat, V, N, F, seed, size, piece=piece, **opt)
        out.append(Mesh(f'{vid}__lod{li}__rock', 'rock_' + ('gloss' if PAL[mat].get('rough', .9) < .5 else 'matte'), V, F, N, C))
    ext = (L[0][0].max(0) - L[0][0].min(0))
    info = dict(family='rock', title=title, material=mat, seed=seed, size_m=[round(float(v), 2) for v in ext], size_note=size_note,
                lod_tris=[int(len(x[1])) for x in L], closed_solid=True, build_s=round(time.time() - t0, 1), version=1, **{k: v for k, v in opt.items()})
    return out, info


def kit(name, entries, path):
    sc = Scene(name); sc.mat('rock_matte', rough=.9); sc.mat('rock_gloss', rough=.3)
    rows = []; x = 0.0; z = 0.0; rowmax = 0.0; xmax = 26 if name == 'lsc_rocks' else 34
    for e in entries:
        meshes, info = make(e)
        w, dz = info['size_m'][0], info['size_m'][2]
        if x + w > xmax: x = 0.0; z += rowmax + 2.5; rowmax = 0.0
        kids = []
        for li, m in enumerate(meshes):
            kids.append(sc.node(m.name, m, translation=(0, 0, 0 if li == 0 else -(dz + 1.2) * li * .6)))
        sc.node(e[0], None, kids, (x + w / 2, 0, z), info, root=True)
        x += w + 1.6; rowmax = max(rowmax, dz * 2.5)
        rows.append(info); print('  ', e[0], info['lod_tris'], info['size_m'], f"{info['build_s']} s", flush=True)
    nbytes, tris = sc.write(path, dict(kit=name, version=1, lod_note='LOD1 and LOD2 stand behind LOD0', seeds='build(variant, seed) makes a new, different rock of the same type'))
    return nbytes, tris, rows


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    ev = os.path.join(ROOT, 'evidence', 'landscape'); os.makedirs(ev, exist_ok=True)
    for name, ents in (('lsc_rocks', ROCKS), ('lsc_formations', FORMATIONS)):
        if which not in ('all', name.split('_')[1]): continue
        only = [a for a in sys.argv[2:]]
        if only: ents = [e for e in ents if e[0] in only]
        path = os.path.join(OUT, f'{name}_v1.glb')
        n, tris, rows = kit(name, ents, path)
        print(name, f'{n:,} bytes', f'{tris:,} tris')
        if not only: json.dump(rows, open(os.path.join(ev, f'{name}_report.json'), 'w'), indent=1)
