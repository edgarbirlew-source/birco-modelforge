"""ModelForge scenery kit: cacti and desert plants (2026-11-27), next family after trees and rocks.

The game's cacti (car-game src/cactus.js) are the heaviest scenery item: about 1,413 triangles each, 20M over 17 desert maps.
This kit gives each plant a smooth, natural detail version for ModelForge and two light game versions with the same outline:
  saguaro (3 shapes: tall with 3-4 arms, young with 1-2 arms, a spear with none), barrel, prickly pear, ocotillo, agave
  lod0  detail (Workbench), lod1  game near (about 300-500), lod2  game far (about 60-120)
Ribs are rounded ridges with darker grooves and pale spine lines on the crests, colour baked per vertex, smooth shaded.
Rule-built, no photos, no third-party meshes.

    python recon/scenery/scn_cacti_g1.py [--game DIR]
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Part, Kit, Rng, s2l, nrm, spline, ico, fbm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')
# per LOD: samples per rib around, rings along a trunk, rings along an arm, sphere subdivision for blobs
Q = [dict(per=4, ring=22, arm=14, blob=2, leaf=7), dict(per=2, ring=7, arm=5, blob=1, leaf=4), dict(per=1, ring=4, arm=3, blob=0, leaf=2)]
GREEN = [0x7d9658, 0x84995a, 0x78925c]  # sunlit desert green (the old ones read near-black on a phone)


def L(c, k=1.0):
    return np.array(s2l(c)) * k


def vnorm(P, F):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def emit(part, P, F, C, N=None):
    P = np.asarray(P, float); F = np.asarray(F, np.int64); C = np.asarray(C, float)
    if N is None: N = vnorm(P, F)
    b = part.n
    for p, n, c in zip(P, N, np.clip(C, 0, 1)): part.v(p, n, c)
    for a, bb, c in F: part.tri(b + a, b + bb, b + c)


def ribbed(part, path, radii, ribs, base, lod, depth=.16, cap=True, spine=True, seed=0):
    """ribbed stem along a path: star cross-section of rounded ridges; grooves darker, crests with a pale spine line"""
    q = Q[lod]; M = max(3, ribs * q['per']) if q['per'] > 1 else ribs
    n = len(path); P, C = [], []
    dark = base * .7; pale = base * .55 + L(0xd8d0a8) * .45
    X0 = None
    for k in range(n):
        T = nrm(path[min(n - 1, k + 1)] - path[max(0, k - 1)])
        X = nrm(np.cross(np.cross(T, X0), T)) if X0 is not None else nrm(np.cross(T, [0, 1, 0] if abs(T[1]) < .9 else [1, 0, 0]))
        X0 = X; Y = np.cross(T, X); t = k / (n - 1)
        for j in range(M + 1):
            a = j / M * 2 * math.pi; w = .5 + .5 * math.cos(a * ribs)  # 1 on the crest, 0 in the groove
            r = radii[k] * (1 - depth * (1 - w) if q['per'] > 1 else (1 if j % 2 == 0 else 1 - depth))
            d = X * math.cos(a) + Y * math.sin(a)
            P.append(path[k] + d * r)
            c = dark + (base - dark) * w ** .6
            if spine and w > .93 and lod == 0: c = c + (pale - c) * .7
            c = c * (.86 + .14 * min(1, t * 3 + .2))  # a little darker at the foot
            C.append(c)
    F = []
    for k in range(n - 1):
        for j in range(M):
            a = k * (M + 1) + j; c = a + M + 1
            F += [(a, c, a + 1), (a + 1, c, c + 1)]
    if cap:  # rounded dome on the last ring
        T = nrm(path[-1] - path[-2]); r = radii[-1]; rb = (n - 1) * (M + 1)
        rings = 3 if lod == 0 else 1
        last = list(range(rb, rb + M + 1))
        for s in range(1, rings + 1):
            f = s / (rings + 1); h = math.sin(f * math.pi / 2); sc = math.cos(f * math.pi / 2)
            ring = []
            for j in range(M + 1):
                p0 = P[rb + j]; d = (p0 - path[-1]) * sc
                P.append(path[-1] + d + T * r * .6 * h); C.append(C[rb + j] * (1 - .2 * f) + L(0xb8b088) * .2 * f)  # crown a little paler
                ring.append(len(P) - 1)
            for j in range(M):
                F += [(last[j], ring[j], last[j + 1]), (last[j + 1], ring[j], ring[j + 1])]
            last = ring
        P.append(path[-1] + T * r * .6); C.append(base * .8 + L(0xb8b088) * .2); top = len(P) - 1
        for j in range(M): F.append((last[j], top, last[j + 1]))
    emit(part, P, F, C)


def blob(part, c, r, col, lod, squash=(1, 1, 1)):
    V, F = ico(Q[lod]['blob'])
    P = np.asarray(c) + V * np.array(squash) * r
    emit(part, P, F, [col] * len(P), N=nrm_rows(V / np.array(squash)))


def nrm_rows(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)


def saguaro(part, kind, seed, lod):
    rng = Rng(seed * 811 + 5)
    base = L(GREEN[seed % 3], 1.3 + rng() * .15)  # x1.3: reads as sunlit olive in the Workbench and the game
    H = {'tall': 9.5, 'young': 6.5, 'spear': 4.5}[kind]; R0 = .42 * (H / 8) ** .3; ribs = 14 if lod == 0 else (8 if lod == 1 else 6)
    lean = (rng() - .5) * .06
    trunk = [np.array([lean * H * t * t, -.3 + H * t, 0]) for t in np.linspace(0, 1, 5)]
    tp, tr = spline(trunk, [R0 * 1.06, R0 * 1.02, R0, R0 * .96, R0 * .84], Q[lod]['ring'])
    ribbed(part, tp, tr, ribs, base, lod, seed=seed)
    arms = {'tall': 4, 'young': 2, 'spear': 0}[kind]
    for k in range(arms):
        if lod == 2 and k >= 2: break
        a = k / max(1, arms) * 6.283 + rng() * .8; hy = H * (.32 + rng() * .3); out = .9 + rng() * .6; up = H * (.18 + rng() * .22)
        ra = R0 * (.62 + rng() * .12); dx, dz = math.cos(a), math.sin(a)
        # the arm starts inside the trunk, goes out level, turns up in a round elbow, then straight up
        pts = [np.array([dx * R0 * .2, hy - .2, dz * R0 * .2]), np.array([dx * (R0 + out * .55), hy - .05, dz * (R0 + out * .55)]),
               np.array([dx * (R0 + out), hy + out * .45, dz * (R0 + out)]), np.array([dx * (R0 + out * 1.05), hy + out * .45 + up, dz * (R0 + out * 1.05)])]
        ap, ar = spline(pts, [ra * .95, ra, ra * .96, ra * .86], Q[lod]['arm'])
        ribbed(part, ap, ar, ribs - 2 if lod < 2 else 5, base * .97, lod, seed=seed + k)
    if lod == 0 and kind == 'tall':  # white flowers on the crown
        for k in range(5):
            a = k / 5 * 6.283; blob(part, [lean * H + math.cos(a) * R0 * .45, H - .15, math.sin(a) * R0 * .45], .1, L(0xf2eee0), lod, (1.2, .8, 1.2))
    return dict(height=round(H, 2), radius=round(R0, 2))


def barrel(part, seed, lod):
    rng = Rng(seed * 313 + 9); base = L(0x748c4c, .95 + rng() * .1); H = 1.25; R0 = .55
    ts = np.linspace(0, 1, Q[lod]['ring'] // 2 + 3)
    P = [np.array([.05 * H * t, -.12 + H * t, 0]) for t in ts]; R = [R0 * max(.22, math.sin(.35 + t * 2.4) * 1.05) for t in ts]
    ribbed(part, P, R, 16 if lod == 0 else (10 if lod == 1 else 6), base, lod, depth=.2, seed=seed)
    if lod < 2:
        fc = L(0xe8c040)
        for k in range(6 if lod == 0 else 3):
            a = k / (6 if lod == 0 else 3) * 6.283; blob(part, [.05 * H + math.cos(a) * R0 * .25, H - .08, math.sin(a) * R0 * .25], .08, fc, lod, (1, .8, 1))
    return dict(height=H, radius=R0)


def pad(part, c, yaw, tilt, sz, col, lod, spines=True):
    """one prickly-pear pad: a flat smooth oval with a thick rim, areole dots baked into the colour"""
    sub = (2, 1, 0)[lod]
    V, F = ico(sub)
    S = np.array([.42, .55, .09]) * sz
    P = V * S
    if spines and lod == 0:
        cols = []
        for v in V:
            u = (v[0] * 5.3 + v[1] * 4.1) % 1; w = (v[0] * 3.7 - v[1] * 5.9) % 1
            dot = (abs(u - .5) < .07 and abs(w - .5) < .07) and abs(v[2]) > .3
            cols.append(col * .75 + L(0xe0d8b0) * .25 if dot else col * (.9 + .1 * v[1]))
    else:
        cols = [col * (.9 + .1 * v[1]) for v in V]
    ct, st, cy, sy = math.cos(tilt), math.sin(tilt), math.cos(yaw), math.sin(yaw)
    Rz = np.array([[ct, -st, 0], [st, ct, 0], [0, 0, 1]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    M = Ry @ Rz
    Pw = (M @ P.T).T + np.asarray(c)
    N = nrm_rows((M @ (V / np.array([.42, .55, .09])).T).T)
    emit(part, Pw, F, cols, N=N)
    return M @ np.array([0, .55 * sz, 0])  # top of the pad


def prickly(part, seed, lod):
    rng = Rng(seed * 97 + 1); base = L(0x678a52, .95)
    fruit = L(0xb02a4a); out = []
    def grow(c, yaw, tilt, sz, depth):
        col = base * (.9 + rng() * .2)
        top = pad(part, c, yaw, tilt, sz, col, lod)
        if depth <= 0 or (lod == 2 and depth <= 1):
            if lod < 2 and rng() < .6:
                for k in range(3): blob(part, np.asarray(c) + top * (1.0 + .02 * k) + np.array([(k - 1) * .12 * sz * math.cos(yaw), 0, (k - 1) * .12 * sz * -math.sin(yaw)]), .07 * sz, fruit, lod, (1, 1.3, 1))
            return
        for k in range(2 if rng() < .6 else 1):
            t2 = tilt + (rng() - .5) * 1.9; y2 = yaw + (rng() - .5) * 1.0
            tip = np.asarray(c) + top * .85
            grow(tip + np.array([-math.sin(t2) * .45 * sz * math.cos(y2), .5 * sz * math.cos(t2), math.sin(t2) * .45 * sz * math.sin(y2)]), y2, t2, sz * (.85 + rng() * .1), depth - 1)
    for k in range(3):
        a = k / 3 * 6.283 + rng(); grow(np.array([math.cos(a) * .35, .5, math.sin(a) * .35]), a + 1.57, (rng() - .5) * .5, 1.0 + rng() * .3, 2)
    return dict(height=2.2, radius=1.0)


def ocotillo(part, seed, lod):
    rng = Rng(seed * 59 + 3); stem = L(0x6e6a48); leaf = L(0x6a7a3a); tip = L(0xd8401e)
    n = {0: 16, 1: 10, 2: 6}[lod]
    for k in range(n):
        a = k / n * 6.283 + rng() * .4; sp = .15 + rng() * .3; Ln = 3.4 + rng() * 2.6; bend = (rng() - .5) * .3
        pts = [np.array([math.cos(a) * (math.sin(sp) * Ln * t + bend * Ln * t * t + .06), -.1 + math.cos(sp) * Ln * t, math.sin(a) * (math.sin(sp) * Ln * t + bend * Ln * t * t + .06)]) for t in np.linspace(0, 1, 4)]
        pp, pr = spline(pts, [.07, .055, .04, .02], Q[lod]['arm'] - 2 if lod < 2 else 3)
        ribbed(part, pp, pr, 5 if lod == 0 else 3, stem, lod, depth=.1, cap=False, spine=False)
        if lod == 0:  # tiny leaves along the whip and a red flower spike at the tip
            for j in range(2, len(pp) - 1, 2): blob(part, pp[j], .09, leaf * (.9 + rng() * .2), 1, (1.4, .5, 1.4))
        if lod < 2: blob(part, pp[-1] + np.array([0, .15, 0]), .06, tip, lod * 2, (1, 3, 1))
    return dict(height=5.5, radius=1.4)


def agave(part, seed, lod):
    rng = Rng(seed * 41 + 7); base = L(0x6a8a88)
    n = {0: 24, 1: 14, 2: 8}[lod]; seg = Q[lod]['leaf']
    for k in range(n):
        a = k / n * 6.283 * 2.3 + rng() * .3; up = .35 + k / n * .9 + rng() * .15; Ln = (.9 + rng() * .5) * (1.1 - k / n * .4)
        col = base * (.9 + rng() * .2)
        # a thick leaf: V-shaped cross-section that narrows to a sharp dark tip, bends down near the end
        P, C, F = [], [], []
        for j in range(seg + 1):
            t = j / seg; droop = t * t * .35; w = .13 * (1 - t ** 1.4) + .004; th = .05 * (1 - t)
            c = np.array([math.cos(a) * math.cos(up - droop) * Ln * t, .05 + math.sin(up - droop) * Ln * t, math.sin(a) * math.cos(up - droop) * Ln * t])
            side = np.array([-math.sin(a), 0, math.cos(a)]); upv = np.array([0, 1, 0])
            for s, (sx, sy) in enumerate(((-1, .5), (0, 0), (1, .5), (0, -.6))):
                P.append(c + side * w * sx + upv * th * sy)
                C.append(col * (.8 if s == 3 else 1) * (1 - .45 * t ** 6) + L(0x3a2a1a) * .45 * t ** 6)
        for j in range(seg):
            for s in range(4):
                a0 = j * 4 + s; a1 = j * 4 + (s + 1) % 4; b0 = a0 + 4; b1 = a1 + 4
                F += [(a0, b0, a1), (a1, b0, b1)]
        emit(part, P, F, C)
    return dict(height=1.1, radius=1.1)


PLANTS = [('saguaro_tall', lambda p, l: saguaro(p, 'tall', 1, l)), ('saguaro_young', lambda p, l: saguaro(p, 'young', 2, l)),
          ('saguaro_spear', lambda p, l: saguaro(p, 'spear', 3, l)), ('barrel', lambda p, l: barrel(p, 1, l)),
          ('prickly_pear', lambda p, l: prickly(p, 1, l)), ('ocotillo', lambda p, l: ocotillo(p, 1, l)), ('agave', lambda p, l: agave(p, 1, l))]


def build(game_dir=None):
    K = Kit('scn_cacti'); K.mat('cactus', .8)
    rows = []; x = 0
    for vid, fn in PLANTS:
        lods = []
        for l in range(3):
            p = Part('plant', 'cactus'); info = fn(p, l); lods.append([p])
        info.update(family='cactus', lod_tris=[l[0].tris for l in lods], version=1)
        K.variant(vid, (x, 0, 0), lods, info, lod_dz=4.5); rows.append((vid, info)); x += 7 if vid.startswith('saguaro') else 4.5
    n = K.write(os.path.join(OUT, 'scn_cacti_v1.glb'), dict(kit='scn_cacti', version=1, lod_note='LOD1 and LOD2 stand behind LOD0'))
    if game_dir:  # game copy: near and far only, as lod0 / lod1
        G = Kit('scn_cacti'); G.mat('cactus', .8)
        for i, (vid, fn) in enumerate(PLANTS):
            ls = []
            for l in (1, 2):
                p = Part('plant', 'cactus'); fn(p, l); ls.append([p])
            G.variant(vid, (i * 4, 0, 0), ls, dict(game=True), lod_dz=4)
        os.makedirs(game_dir, exist_ok=True); G.write(os.path.join(game_dir, 'scn_cacti.glb'), dict(kit='scn_cacti', version=1, game=True))
    return n, rows


if __name__ == '__main__':
    gd = sys.argv[sys.argv.index('--game') + 1] if '--game' in sys.argv else None
    n, rows = build(gd)
    print('scn_cacti_v1', f'{n:,} bytes')
    for vid, info in rows: print('   ', vid, info['lod_tris'])
