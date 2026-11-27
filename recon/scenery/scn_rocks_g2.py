"""ModelForge scenery kit: rocks v2 (2026-11-27).

Edgar on v1 (faceted 320-triangle rocks): "This need more polygons so they don't look so computer generated".
v2 rebuilds every rock as a smooth, dense, irregular surface:
  * shape: a warped noise boulder, then 5-9 fracture planes cut in with soft (rounded) edges, the way real rock breaks
  * erosion: the fracture edges are worn round, small pits, and a fine grain bump so no face is perfectly flat
  * cracks: a few thin crack lines cut into the surface (darker inside)
  * strata: sandstone gets horizontal bedding grooves
  * colour per vertex, smooth-shaded: mineral bands, darker crevices (cavity), sun-bleached tops, ground-contact shadow,
    lichen flecks on granite, snow and moss sit on the up-facing surfaces with a ragged edge
LODs (same shape at every level, so a rock never changes outline when it swaps):
  lod0  20,480 triangles (detail view, Workbench, close-up hero rocks; the finish row uses 5,120)
  lod1   1,280 triangles (game near)
  lod2     320 triangles (game far; the game's old boulder was 80)
Writes host/public/models/data/scn_rocks_v2.glb; with --game DIR also the game copy (near 1,280 and far 320 only, as lod0/lod1).

    python recon/scenery/scn_rocks_g2.py [--game DIR]
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Part, Kit, Rng, s2l, ico, fbm, vnoise3

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')
LOD_SUB = (5, 3, 2)

MATS = {  # sRGB: mineral bands, weathered top, crevice colour, optional cover (colour, how flat a surface must be), lichen
    'granite':   dict(cols=[0x85868a, 0x76787c, 0x8f897e, 0x6a6d71, 0x9a968e], top=0xa9a8a2, dark=0x3c3d3f, cover=None, lichen=(0xb8b07a, .05), fleck=.5),
    'sandstone': dict(cols=[0xb87a4e, 0xc78f60, 0xa8693f, 0xd29d6c, 0xb98458], top=0xdcb48c, dark=0x6a3f24, cover=None, lichen=None, strata=True),
    'basalt':    dict(cols=[0x3d3b39, 0x474441, 0x33312f, 0x504b46, 0x403c38], top=0x5e5852, dark=0x1c1b1a, cover=None, lichen=(0x7a7a5a, .03)),
    'snowcap':   dict(cols=[0x7f8186, 0x6e7176, 0x8a8478, 0x62666a, 0x939089], top=0x9d9d99, dark=0x35373a, cover=(0xf0f4f8, .5), lichen=None, fleck=.4),
    'mossy':     dict(cols=[0x7d7f83, 0x6c6f73, 0x878176, 0x5f6366, 0x8f8b83], top=0x9a9a96, dark=0x33352f, cover=(0x4f6b2c, .55), lichen=(0x9aa35a, .06), fleck=.4),
}
SHAPES = {  # size (x, y, z) m, lumpiness, fracture planes (count, depth 0..1), sink below ground
    'round':    dict(s=(1.6, 1.15, 1.4), lump=.16, planes=(8, .44), sink=.16),
    'slab':     dict(s=(2.6, .75, 1.9), lump=.14, planes=(9, .5), sink=.12),
    'standing': dict(s=(1.0, 2.5, .9), lump=.15, planes=(9, .46), sink=.08),
    'outcrop':  dict(s=(4.2, 1.6, 3.2), lump=.24, planes=(12, .44), sink=.22),
    'split':    dict(s=(1.7, 1.25, 1.5), lump=.16, planes=(7, .46), sink=.14),
    'cluster':  dict(s=(1.0, .8, .9), lump=.16, planes=(7, .44), sink=.14),
    'pebbles':  dict(s=(.32, .2, .28), lump=.15, planes=(5, .5), sink=.1),
}

_ICO = {}


def sphere(sub):
    if sub not in _ICO:
        V, F = ico(sub); _ICO[sub] = (V, np.array(F, np.int64))
    return _ICO[sub]


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def ridge(p, seed):
    """thin crack lines: 1 at the crack, 0 away from it"""
    n = vnoise3(p, seed) * .65 + vnoise3(p * 2.1, seed + 3) * .35
    n = np.clip(1 - np.abs(n - .5) * 2 / .1, 0, 1); return n * n * (3 - 2 * n)


def vnorm(P, F):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def nbr_mean(P, F):
    S = np.zeros_like(P); c = np.zeros(len(P))
    for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
        np.add.at(S, F[:, a], P[F[:, b]]); np.add.at(c, F[:, a], 1)
    return S / c[:, None]


def shape_fn(V, shape, seed, scale, detail, cut=None):
    """unit-sphere directions V -> rock surface points (before grounding). detail 0..1 fades the fine features (far LODs)"""
    S = SHAPES[shape]; rng = Rng(seed * 7919 + 3)
    sx, sy, sz = [v * scale for v in S['s']]; ext = np.array([sx, sy, sz])
    w = np.stack([fbm(V * 1.1 + o, 3, seed + i) for i, o in enumerate((0, 17.3, 41.7))], 1) - .5  # domain warp
    q = V * 1.4 + w * .9 + seed * 2.3
    r = 1 + S['lump'] * (fbm(q, 4, seed) - .5) * 2
    P = V * r[:, None] * ext
    # fracture planes, rounded where they meet (worn edges)
    cnt, depth = S['planes']
    for k in range(cnt):
        th = rng() * 6.283; ph = np.arccos(rng() * 1.6 - .8)  # mostly sideways and up, not the base
        n = np.array([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)])
        reach = np.abs(n) @ ext
        d = reach * (depth + rng() * .16)
        s = P @ n
        s2 = smin(s, np.full_like(s, d), reach * .045)
        P = P - np.outer(s - s2, n)
    if cut is not None:  # split boulder: keep one side of a plane, the other half sits next to it
        n = np.array(cut); s = P @ n
        P = P - np.outer(s - smin(s, np.full_like(s, -.02 * sx), .05 * sx), n)
    D = np.linalg.norm(P, axis=1, keepdims=True); U = P / np.maximum(D, 1e-9)
    size = ext.mean()
    if detail > 0:
        bump = (fbm(V * 6 + seed, 3, seed + 21) - .5) * .05 * size + (fbm(V * 22 + seed, 2, seed + 23) - .5) * .012 * size          # grain: no face perfectly flat
        pits = -np.clip(fbm(V * 12 + seed * .7, 2, seed + 31) - .72, 0, 1) * .08 * size  # small weathering pits
        crack = ridge(V * 1.15 + seed * 1.9, seed + 41) * np.clip((fbm(V * 1.3, 2, seed + 47) - .5) * 4, 0, 1)
        P = P + U * ((bump + pits) * detail - crack * .035 * size * detail)[:, None]
    else:
        crack = np.zeros(len(V))
    return P, crack, ext


def rock_part(part, shape, seed, sub, mat, off=(0, 0, 0), scale=1.0, cut=None, detail=1.0):
    M = MATS[mat]; S = SHAPES[shape]
    V, F = sphere(sub)
    P, crack, ext = shape_fn(V, shape, seed, scale, detail, cut)
    sx, sy, sz = ext
    if M.get('strata'):  # sandstone bedding: shallow horizontal grooves that wander a little
        y = P[:, 1] / sy + (fbm(V * 1.5 + seed, 2, seed + 51) - .5) * .08
        g = np.abs(np.sin(y * 7)) ** 10
        U = P / np.maximum(np.linalg.norm(P, axis=1, keepdims=True), 1e-9)
        P = P - U * (g * .03 * ext.mean() * (.4 + .6 * detail))[:, None]
    floor = -sy * S['sink']
    lo = P[:, 1].min(); P[:, 1] = np.maximum(P[:, 1], lo + sy * .3)  # flat base
    P[:, 1] += -P[:, 1].min() + floor
    N = vnorm(P, F)
    cav = np.einsum('ij,ij->i', nbr_mean(P, F) - P, N) / (ext.mean() * (.02 if sub >= 4 else .05))  # >0 in crevices
    cav = np.clip(cav, -1, 1)
    # colour
    cols = np.array([s2l(c) for c in M['cols']]); top = np.array(s2l(M['top'])); dark = np.array(s2l(M['dark']))
    rng = Rng(seed * 31 + 7); band = rng() * 5
    yy = (P[:, 1] - floor) / sy
    t = (yy * 3.2 + band + (fbm(V * 3 + seed, 3, seed + 61) - .5) * 2.2) % len(cols)
    i0 = np.floor(t).astype(int) % len(cols); i1 = (i0 + 1) % len(cols); f = (t - np.floor(t))[:, None]
    f = f * f * (3 - 2 * f)
    C = cols[i0] * (1 - f) + cols[i1] * f
    C = C * (.82 + .36 * fbm(V * 7 + seed, 3, seed + 71))[:, None]              # mottling
    if M.get('fleck'): C = C * (1 + (np.clip(vnoise3(V * 60 + seed, seed + 75) - .5, -.5, .5) * M['fleck']))[:, None]  # mineral grain
    C = C + (top - C) * (np.clip(N[:, 1], 0, 1) * .45)[:, None]                  # sun-bleached tops
    C = C + (dark - C) * np.clip(np.maximum(cav, 0) * .6 + crack * .85 * detail, 0, .9)[:, None]  # crevices, cracks
    C = C * (1 + np.clip(-cav, 0, 1) * .12)[:, None]                             # worn edges a touch lighter
    C = C * (.55 + .45 * np.clip((yy + .05) * 2.2, 0, 1))[:, None]               # contact shadow at the foot
    if M['lichen']:
        lc, amt = M['lichen']; l = np.clip((fbm(V * 11 + seed * 1.3, 3, seed + 81) - (1 - amt * 3.5)) * 9, 0, 1) * np.clip(N[:, 1] + .3, 0, 1)
        C = C + (np.array(s2l(lc)) - C) * (l * .8)[:, None]
    if M['cover']:
        cc, flat = M['cover']; edge = flat + (fbm(V * 3 + seed, 3, seed + 91) - .5) * .3
        m = np.clip((N[:, 1] - edge) * 5, 0, 1) * np.clip(1 - np.maximum(cav, 0) * .3, 0, 1)
        cv = np.array(s2l(cc)) * (.9 + .15 * fbm(V * 13, 2, seed + 97))[:, None]
        C = C + (cv - C) * m[:, None]
    C = np.clip(C, 0, 1)
    o = np.array(off, float); base = part.n
    for p, n, c in zip(P + o, N, C): part.v(p, n, c)
    for a, b, c in F: part.tri(base + a, base + b, base + c)


CLUSTER = (((0, 0, 0), 1.25, 0), ((1.35, 0, .4), .8, 1), ((-.6, 0, 1.1), .6, 1), ((.7, 0, -1.0), .5, 2), ((-1.1, 0, -.5), .35, 2))
PEBBLES = [((np.cos(a) * r, 0, np.sin(a) * r), s) for a, r, s in
           ((0, 0, 1.4), (1.1, .55, 1.0), (2.3, .7, .8), (3.4, .5, 1.2), (4.4, .8, .7), (5.4, .45, .9), (.6, 1.0, .6), (2.9, 1.05, .75), (4.9, 1.15, .65))]


def rock(shape, seed, lod, mat='granite', sub=None):
    p = Part('rock', 'rock'); sub = sub or LOD_SUB[lod]; det = (1.0, .55, .0)[lod]
    if shape == 'split':
        rock_part(p, 'split', seed, sub, mat, off=(-.12, 0, 0), cut=(1, 0, 0), detail=det)
        rock_part(p, 'split', seed + 1, sub, mat, off=(.14, 0, 0), cut=(-1, 0, 0), scale=.92, detail=det)
    elif shape == 'cluster':
        for k, (o, sc, rank) in enumerate(CLUSTER):
            if rank > (2 - lod): continue  # far versions drop the smallest stones
            rock_part(p, 'cluster', seed + k * 13, max(1, sub - rank), mat, off=o, scale=sc, detail=det)
    elif shape == 'pebbles':
        for k, (o, sc) in enumerate(PEBBLES):
            if lod == 2 and k > 4: continue
            rock_part(p, 'pebbles', seed + k * 17, max(1, sub - 3), mat, off=o, scale=sc, detail=det)
    else:
        rock_part(p, shape, seed, sub, mat, detail=det)
    P = np.array(p.P); return [p], dict(size=[round(float(v), 2) for v in (P.max(0) - P.min(0))], material=mat)


def build(game_dir=None):
    K = Kit('scn_rocks'); K.mat('rock', .92)
    rows = []; x = 0
    for si, shape in enumerate(SHAPES):
        seed = 5 + si * 12  # each shape its own crack and pit layout
        lods = [rock(shape, seed, l) for l in range(3)]
        info = dict(lods[0][1]); info.update(family='rock', shape=shape, lod_tris=[l[0][0].tris for l in lods], options=list(MATS), version=2)
        w = info['size'][0]
        K.variant(shape, (x + w / 2, 0, 0), [l[0] for l in lods], info, lod_dz=max(4.5, info['size'][2] + 2.5)); rows.append((shape, info)); x += w + 2.2
    x = 0
    for mat in MATS:  # the same boulder in every finish, side by side
        # 5,120 triangles: this row is for comparing colours (keeps the kit under the 200k gate)
        l0, info = rock('round', 5, 0, mat, sub=4); info.update(family='rock_finish', shape='round', lod_tris=[l0[0].tris])
        K.variant(f'finish_{mat}', (x, 0, -16), [l0], info); rows.append((f'finish_{mat}', info)); x += 4.5
    path = os.path.join(OUT, 'scn_rocks_v2.glb')
    if game_dir:  # game copy: no detail version and no finish row (the game tints the finish); lod0 = near 320, lod1 = far 80, smooth shaded
        # (frame budget, Edgar 2026-11-27 iPad: 1,280 near more than doubled a forest map's triangles)
        G = Kit('scn_rocks'); G.mat('rock', .92)
        for si, shape in enumerate(SHAPES):
            seed = 5 + si * 12; G.variant(shape, (si * 8, 0, 0), [rock(shape, seed, 2)[0], rock(shape, seed, 2, sub=1)[0]], dict(shape=shape, version=2, game=True), lod_dz=6)  # 320 near / 80 far: the old boulder was 80
        os.makedirs(game_dir, exist_ok=True); G.write(os.path.join(game_dir, 'scn_rocks.glb'), dict(kit='scn_rocks', version=2, game=True))
    n = K.write(path, dict(kit='scn_rocks', version=2, finishes=list(MATS), lod_note='LOD1 and LOD2 stand behind LOD0'))
    return n, rows


if __name__ == '__main__':
    gd = sys.argv[sys.argv.index('--game') + 1] if '--game' in sys.argv else None
    n, rows = build(gd)
    print('scn_rocks_v2', f'{n:,} bytes')
    for vid, info in rows: print('   ', vid, info['lod_tris'], info['size'])
    ev = os.path.join(ROOT, 'evidence', 'scenery_g2')
    os.makedirs(ev, exist_ok=True); json.dump(rows, open(os.path.join(ev, 'rocks_report.json'), 'w'), indent=1)
