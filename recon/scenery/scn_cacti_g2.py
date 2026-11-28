"""ModelForge scenery kit: cacti v2 (2026-11-28).

Edgar on v1 (Workbench, Edit with instructions, problem report 20261128T001753Z-178f4b): "The cacti need more detail".
v2 rebuilds every plant with real surface detail:
  * saguaro: deep rounded ribs that wander a little, uneven bulges and growth constrictions, a corky grey-brown base on the old
    plant, areoles (felt pads) along every rib crest with clusters of real spines, arms that leave the trunk with a collar, bend up
    in a natural elbow and lean outward, domed crowns where the ribs close in; white flowers with yellow centres and red fruit
  * barrel: 20 deep ribs, big areoles with stout red and yellow spines, a ring of yellow flowers and fruit on the crown
  * prickly pear: thick uneven pads with a staggered grid of areoles, glochid tufts and long white spines, yellow flowers and
    magenta pear-shaped fruit on the rims
  * ocotillo: whip stems with small leaf clusters and clusters of red tubular flowers at the tips
  * agave: thick fleshy leaves with toothed edges, a dark terminal spine and leaf-imprint banding
Parts per variant: plant (smooth vertex colour), spine (thin double-sided slivers), flower (petals, double-sided).
LODs (same shape at every level): lod0 detail (Workbench), lod1 game near, lod2 game far (no spine geometry below lod0).
Rule-built, no photos, no AI images, no third-party meshes.

    python recon/scenery/scn_cacti_g2.py
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Part, Kit, Rng, s2l, nrm, spline, ico, vnoise3, fbm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')
# per LOD: samples per rib around, rings per metre, spine/areole geometry, sphere subdivision for blobs
Q = [dict(per=6, rpm=7.0, areole=True, blob=2), dict(per=2, rpm=1.4, areole=False, blob=1), dict(per=1, rpm=.55, areole=False, blob=0)]


def L(c, k=1.0):
    return np.array(s2l(c)) * k


def nrows(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)


def vnorm(P, F):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return nrows(N)


def emit(part, P, F, C, N=None):
    P = np.asarray(P, float); F = np.asarray(F, np.int64).reshape(-1, 3); C = np.clip(np.asarray(C, float), 0, 1)
    if N is None: N = vnorm(P, F)
    b = part.n
    for p, n, c in zip(P, N, C): part.v(p, n, c)
    for a, bb, c in F: part.tri(b + a, b + bb, b + c)


OCTA_V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
OCTA_F = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]


def areole(plant, spines, p, n, up, size, felt, spcol, nsp, splen, rng, droop=.25):
    """felt pad (flattened octahedron, pale) sitting on the surface, and nsp spines radiating out and a little down"""
    n = nrm(n); t = nrm(np.cross(n, up) if abs(np.dot(n, up)) < .95 else np.cross(n, [1, 0, 0])); b = np.cross(n, t)
    M = np.stack([t * size, b * size * 1.2, n * size * .45])
    P = p + OCTA_V @ M; N = nrows(OCTA_V @ np.stack([t, b, n]))
    emit(plant, P, OCTA_F, [felt] * 6, N)
    for k in range(nsp):
        a = k / max(1, nsp) * 6.283 + rng() * .6
        d = nrm(n * (1.0 + rng() * .3) + (t * math.cos(a) + b * math.sin(a)) * (.75 + rng() * .4) - up * droop)
        ln = splen * (.6 + rng() * .7) * (1.4 if k == 0 else 1)
        side = nrm(np.cross(d, n)) * size * .13
        P = [p + n * size * .3 - side, p + n * size * .3 + side, p + d * ln]
        nn = nrm(np.cross(P[1] - P[0], P[2] - P[0]))
        c = spcol * (.85 + rng() * .3)
        emit(spines, P, [(0, 1, 2)], [c, c, c * 1.15], [nn, nn, nn])


def ribbed(plant, spines, path, radii, ribs, base, lod, rng, depth=.18, sharp=.75, wander=.25, bulge=.05, cap=True, seed=0,
           areoles=None, collar=0.0, cork=None, crown=None, rpm=1.0, fade=0.0):
    """ribbed succulent stem with smooth normals. areoles = dict(spacing, size, felt, col, n, len) puts real spines on the crests.
    cork = (height, colour): woody grey-brown base. crown = colour of the felt on the domed tip"""
    q = Q[lod]; per = q['per']; M = ribs * per if per > 1 else ribs * 2
    path = [np.asarray(p, float) for p in path]; n0 = len(path)
    seglen = sum(np.linalg.norm(path[k + 1] - path[k]) for k in range(n0 - 1))
    nr = max(3, int(seglen * q['rpm'] * rpm) + 2)
    P0, R0 = spline(path, radii, nr)
    # dome cap: extra rings that close in over the tip while the ribs fade out
    caps = (5 if lod == 0 else 2 if lod == 1 else 1) if cap else 0
    T_end = nrm(P0[-1] - P0[-2]); rr = R0[-1]
    ring_c, ring_r, ring_d = list(P0), list(R0), [1.0] * len(P0)
    for s in range(1, caps + 1):
        f = s / (caps + 1) * math.pi / 2
        ring_c.append(P0[-1] + T_end * rr * .75 * math.sin(f)); ring_r.append(rr * math.cos(f)); ring_d.append(math.cos(f) ** 1.5)
    nR = len(ring_c)
    dark = base * .58; crestc = base * 1.12
    V, C, crest_pts = [], [], []
    X0 = None; cum = 0.0
    for k in range(nR):
        c = ring_c[k]; T = nrm(ring_c[min(nR - 1, k + 1)] - ring_c[max(0, k - 1)])
        X = nrm(np.cross(np.cross(T, X0), T)) if X0 is not None else nrm(np.cross(T, [0, 1, 0] if abs(T[1]) < .9 else [1, 0, 0]))
        X0 = X; Y = np.cross(T, X)
        if k: cum += np.linalg.norm(ring_c[k] - ring_c[k - 1])
        tw = wander * (vnoise3(np.array([[cum * .45, seed * 1.7, 0.]]), seed)[0] - .5)  # ribs wander a little along the stem
        constr = 1 - bulge * .6 * max(0, math.sin(cum * 2.1 + seed)) ** 8  # growth constrictions
        for j in range(M):
            a = j / M * 2 * math.pi + tw
            w = .5 + .5 * math.cos(ribs * (a - tw))
            prof = w ** sharp if per > 1 else (1.0 if j % 2 == 0 else 0.0)
            bump = 1 + bulge * (vnoise3(np.array([[math.cos(a) * 2 + cum * .7, math.sin(a) * 2, cum * 1.3]]), seed + 5)[0] - .5) * 2
            fd = 1.0 if not fade or cum >= fade else (cum / fade) ** 2 * (3 - 2 * cum / fade)  # ribs grow in out of a smooth joint
            r = ring_r[k] * (1 - depth * ring_d[k] * fd * (1 - prof)) * bump * constr
            if collar and cum < collar: r *= 1 + .18 * (1 - cum / collar) ** 2
            d = X * math.cos(a) + Y * math.sin(a)
            V.append(c + d * r)
            col = dark + (crestc - dark) * (.5 + fd * (prof ** .8 - .5))
            col = col * (.9 + .2 * vnoise3(np.array([[math.cos(a) * 3, cum * 2.5, math.sin(a) * 3]]), seed + 9)[0])  # streaks
            if cork and c[1] < cork[0]:
                f = min(1, (cork[0] - c[1]) / (cork[0] * .5)) * (.6 + .4 * vnoise3(np.array([[math.cos(a) * 4, cum * 6, 0.]]), seed + 11)[0])
                col = col + (L(cork[1]) - col) * f
            if k >= len(P0) and crown is not None: col = col + (L(crown) - col) * (1 - ring_d[k]) * .7
            C.append(col)
            if prof > .999 and per > 1 and k < len(P0): crest_pts.append((k, j, c + d * r, d, T, cum))
    F = []
    for k in range(nR - 1):
        for j in range(M):
            a = k * M + j; b = k * M + (j + 1) % M; c2 = a + M; d2 = b + M
            F += [(a, c2, b), (b, c2, d2)]
    if cap:
        apex = len(V); V.append(ring_c[-1] + T_end * rr * .75 * (1 - math.cos(math.pi / 2 / (caps + 1))) * .5 + T_end * rr * .08)
        C.append((L(crown) if crown is not None else base) * .95); last = (nR - 1) * M
        for j in range(M): F.append((last + j, apex, last + (j + 1) % M))
    emit(plant, V, F, C)
    if areoles and q['areole']:
        A = areoles; nxt = {}
        for k, j, p, d, T, cm in crest_pts:
            key = j
            if cm < nxt.get(key, A.get('start', .25)): continue
            nxt[key] = cm + A['spacing'] * (.85 + rng() * .3)
            areole(plant, spines, p + d * A['size'] * .2, d, T, A['size'], A['felt'], A['col'], A['n'], A['len'], rng, A.get('droop', .25))
        # the crown: a tuft of felt and spines where the ribs meet
        if cap: areole(plant, spines, V[-1], T_end, X0, A['size'] * 2.2, A['felt'], A['col'], A['n'] + 2, A['len'] * .8, rng, -.2)


def blob(part, c, r, col, sub, squash=(1, 1, 1), noise=0.0, seed=0):
    Vu, F = ico(sub); S = np.array(squash, float)
    k = 1 + (fbm(Vu * 3 + seed, 2, seed) - .5) * noise if noise else 1
    P = np.asarray(c, float) + Vu * S * r * (k[:, None] if noise else 1)
    emit(part, P, F, [col] * len(P), nrows(Vu / S))


def flower(fl, plant, c, up, r, petal, centre, n=10, lod=0, cup=.55):
    """open cup flower: n petals (double-sided quads) around a centre"""
    up = nrm(up); t = nrm(np.cross(up, [0, 0, 1] if abs(up[2]) < .9 else [1, 0, 0])); b = np.cross(up, t)
    if lod >= 2: blob(plant, c, r * .7, petal, 0, (1, .6, 1)); return
    n = n if lod == 0 else max(5, n // 2)
    for k in range(n):
        a = k / n * 6.283; d = t * math.cos(a) + b * math.sin(a)
        w = nrm(np.cross(up, d)) * r * .32
        p0 = c + up * r * .1; p1 = c + d * r * .55 + up * r * cup * .6; p2 = c + d * r + up * r * cup
        P = [p0 - w * .4, p0 + w * .4, p1 + w, p2 + w * .5, p2 - w * .5, p1 - w]
        F = [(0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)]
        nn = nrm(up * .7 + d * .3)
        emit(fl, P, F, [petal * .85, petal * .85, petal, petal * 1.08, petal * 1.08, petal], [nn] * 6)
    blob(plant, c + up * r * .15, r * .28, centre, 1 if lod == 0 else 0, (1, .6, 1))


# ---------------------------------------------------------------- plants
SAG = dict(base=0x7d9658, cork=0x8a7a62, felt=0xd8cfb4, spine=0xb8ab90)


def saguaro(parts, kind, seed, lod):
    plant, spines, fl = parts; rng = Rng(seed * 811 + 5)
    base = L(SAG['base'], 1.25 + rng() * .1)
    H = {'tall': 9.5, 'young': 6.5, 'spear': 4.2}[kind]; R0 = .42 * (H / 8) ** .3
    ribs = (14, 10, 6)[lod]
    ar = dict(spacing=.13, size=.02, felt=L(SAG['felt']), col=L(SAG['spine']), n=4, len=.06)
    lean = (rng() - .5) * .05
    trunk = [np.array([lean * H * t * t + .04 * math.sin(t * 5 + seed), -.3 + H * t, .03 * math.cos(t * 4 + seed)]) for t in np.linspace(0, 1, 6)]
    rad = [R0 * 1.08, R0 * 1.03, R0 * 1.0, R0 * .99, R0 * .95, R0 * .86]
    ribbed(plant, spines, trunk, rad, ribs, base, lod, rng, depth=.2, seed=seed, areoles=ar,
           cork=(1.1, SAG['cork']) if kind == 'tall' else ((.45, SAG['cork']) if kind == 'young' else None), crown=0xb8b48a)
    arms = {'tall': 4, 'young': 2, 'spear': 0}[kind]
    for k in range(arms):
        if lod == 2 and k >= 3: break
        a = k / max(1, arms) * 6.283 + (rng() - .5) * .9; hy = H * (.3 + rng() * .3); out = .7 + rng() * .5; up = H * (.16 + rng() * .2)
        ra = R0 * (.6 + rng() * .1); dx, dz = math.cos(a), math.sin(a); o = np.array([dx, 0, dz]); side = np.array([-dz, 0, dx]) * (rng() - .5) * .3
        p0 = o * R0 * .15 + np.array([0, hy - .2, 0])  # starts inside the trunk, thin, and swells out of it
        p1 = o * (R0 + out * .45) + np.array([0, hy - .1 - .1 * rng(), 0])  # out and a touch down (the arm sags before it turns)
        p2 = o * (R0 + out * .95) + np.array([0, hy + out * .35, 0]) + side
        p3 = o * (R0 + out * 1.1) + np.array([0, hy + out * .45 + up * .55, 0]) + side * 1.4
        p4 = o * (R0 + out * 1.18) + np.array([0, hy + out * .45 + up, 0]) + side * 1.6  # leans out a little at the top
        ribbed(plant, spines, [p0, p1, p2, p3, p4], [ra * .55, ra * 1.02, ra, ra * .96, ra * .86], max(5, ribs - 2), base * (.96 + rng() * .06), lod, rng,
               depth=.2, seed=seed + 7 * k, areoles=dict(ar, start=R0 + .25), collar=.55, crown=0xb8b48a, fade=R0 + .2)
        if kind == 'tall' and lod < 2:
            tip = p4 + nrm(p4 - p3) * ra * .5
            for f in range(2 if lod == 0 else 1):
                ang = f * 2.4 + rng(); flower(fl, plant, tip + np.array([math.cos(ang), 0, math.sin(ang)]) * ra * .35 - np.array([0, ra * .1, 0]), np.array([math.cos(ang) * .4, 1, math.sin(ang) * .4]), .09, L(0xf6f2e6), L(0xe8c040), lod=lod)
    if lod < 2 and kind != 'spear':  # crown: white flowers and red fruit
        top = np.array([lean * H, H - .3 + R0 * .5, 0]) + np.array([.04 * math.sin(5 + seed), 0, .03 * math.cos(4 + seed)])
        nfl = 6 if lod == 0 else 3
        for f in range(nfl):
            ang = f / nfl * 6.283 + rng() * .4; d = np.array([math.cos(ang), 0, math.sin(ang)])
            if f % 3 == 2: blob(plant, top + d * R0 * .45 + np.array([0, .02, 0]), .07, L(0xb8283a), Q[lod]['blob'], (1, 1.3, 1))
            else: flower(fl, plant, top + d * R0 * .45, d * .5 + np.array([0, 1, 0]), .1, L(0xf6f2e6), L(0xe8c040), lod=lod)
    return dict(height=round(H, 2), radius=round(R0, 2))


def barrel(parts, seed, lod):
    plant, spines, fl = parts; rng = Rng(seed * 313 + 9); base = L(0x7a9050, 1.2); H = 1.25; R0 = .55
    ts = np.linspace(0, 1, 7)
    P = [np.array([.06 * H * t * t, -.12 + H * t, 0]) for t in ts]; R = [R0 * max(.35, math.sin(.42 + t * 2.25) * 1.04) for t in ts]
    ar = dict(spacing=.075, size=.03, felt=L(0xc8b890), col=L(0xc8483a), n=6, len=.09, droop=.05, start=.05)
    ribbed(plant, spines, P, R, (20, 12, 7)[lod], base, lod, rng, depth=.24, sharp=1.2, bulge=.03, seed=seed, areoles=ar, crown=0xc8b890)
    top = P[-1] + np.array([0, R[-1] * .7, 0])
    if lod < 2:
        n = 7 if lod == 0 else 4
        for k in range(n):
            a = k / n * 6.283; d = np.array([math.cos(a), 0, math.sin(a)])
            if k % 3 == 2: blob(plant, top + d * R0 * .26, .05, L(0xe8c040), Q[lod]['blob'], (1, 1.4, 1))
            else: flower(fl, plant, top + d * R0 * .26, d * .6 + np.array([0, 1, 0]), .08, L(0xf0c028), L(0xb04020), n=12, lod=lod)
    return dict(height=H, radius=R0)


def pad(parts, c, M, sz, col, lod, rng, fruit=False):
    """one prickly-pear pad: thick uneven oval, staggered grid of areoles with glochids and long spines on both faces"""
    plant, spines, fl = parts
    sub = (3, 1, 0)[lod]; Vu, F = ico(sub); S = np.array([.42, .55, .085]) * sz
    k = 1 + (fbm(Vu * 2.5 + rng() * 9, 2, 3) - .5) * .16
    Pl = Vu * S * k[:, None]
    Pw = Pl @ M.T + c
    N = nrows((Vu / S) @ M.T)
    shade = np.array([col * (.88 + .16 * v[1]) * (1 - .12 * max(0, -v[1])) for v in Vu])
    emit(plant, Pw, F, shade, N)
    if Q[lod]['areole']:
        for side in (-1, 1):
            for iu in range(-3, 4):
                for iv in range(-4, 5):
                    u = (iu + (.5 if iv % 2 else 0)) / 3.7; v = iv / 4.4
                    if u * u + v * v > .8: continue
                    z = math.sqrt(max(0, 1 - u * u - v * v)) * side
                    pl = np.array([u, v, z]) * S; nl = nrm(np.array([u / S[0], v / S[1], z / S[2]]) * S.mean())
                    nsp = 1 if rng() < .35 else 0
                    areole(plant, spines, pl @ M.T + c, nl @ M.T, M @ np.array([0, 1, 0]), .012 * sz, L(0xc8b070), L(0xe8e4d8), nsp, .05 * sz, rng, .3)
    top = (np.array([0, .55, 0]) * sz) @ M.T + c
    if fruit and lod < 2:
        upv = M @ np.array([0, 1, 0])
        for f in range(3 if lod == 0 else 2):
            off = (M @ np.array([(f - 1) * .16, 0, 0])) * sz
            if f == 1 and lod == 0: flower(fl, plant, top + off + upv * .02, upv, .07, L(0xf4d040), L(0xc8a020), n=10, lod=lod)
            else: blob(plant, top + off + upv * .05, .055 * sz, L(0x9a1a48), Q[lod]['blob'], (1, 1.45, 1))
    return top


def prickly(parts, seed, lod):
    rng = Rng(seed * 97 + 1); base = L(0x6e9256, 1.0)
    def rot(yaw, tilt):
        ct, st, cy, sy = math.cos(tilt), math.sin(tilt), math.cos(yaw), math.sin(yaw)
        return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[ct, -st, 0], [st, ct, 0], [0, 0, 1]])
    def grow(c, yaw, tilt, sz, depth):
        M = rot(yaw, tilt); leaf_end = depth <= 0 or (lod == 2 and depth <= 1)
        top = pad(parts, c, M, sz, base * (.9 + rng() * .2), lod, rng, fruit=leaf_end and rng() < .7)
        if leaf_end: return
        for k in range(2 if rng() < .65 else 1):
            t2 = tilt + (rng() - .5) * 1.6; y2 = yaw + (rng() - .5) * 1.1; M2 = rot(y2, t2)
            grow(top + (np.array([0, .5, 0]) * sz * (.85 + rng() * .1)) @ M2.T - (M2 @ np.array([0, .05, 0])) * sz, y2, t2, sz * (.82 + rng() * .1), depth - 1)
    for k in range(3):
        a = k / 3 * 6.283 + rng(); grow(np.array([math.cos(a) * .3, .48, math.sin(a) * .3]), a + 1.57, (rng() - .5) * .5, 1.0 + rng() * .25, 2)
    return dict(height=2.2, radius=1.0)


def ocotillo(parts, seed, lod):
    plant, spines, fl = parts; rng = Rng(seed * 59 + 3); stem = L(0x7a7450); leaf = L(0x6e8c3a); red = L(0xe0401e)
    n = (18, 11, 6)[lod]
    for k in range(n):
        a = k / n * 6.283 + rng() * .4; sp = .12 + rng() * .3; Ln = 3.4 + rng() * 2.6; bend = (rng() - .5) * .35
        pts = [np.array([math.cos(a) * (math.sin(sp) * Ln * t + bend * Ln * t * t + .05), -.1 + math.cos(sp) * Ln * t, math.sin(a) * (math.sin(sp) * Ln * t + bend * Ln * t * t + .05)]) for t in np.linspace(0, 1, 5)]
        ribbed(plant, spines, pts, [.065, .055, .045, .032, .02], (4, 3, 3)[lod], stem, lod, rng, depth=.12, bulge=.08, cap=True, seed=seed + k, rpm=.45,
               areoles=dict(spacing=.22, size=.012, felt=L(0x5a4a30), col=L(0x8a7a5a), n=1, len=.05, droop=-.2) if lod == 0 else None)
        if lod < 2:  # leaf clusters along the whip
            pp, _ = spline(pts, [1] * 5, 10 if lod == 0 else 5)
            for j in range(2, len(pp) - 2, 1 if lod == 0 else 2):  # leaf clusters
                d = nrm(pp[j + 1] - pp[j]); t = nrm(np.cross(d, [0, 1, 0]) if abs(d[1]) < .99 else np.cross(d, [1, 0, 0])); b = np.cross(d, t)
                for m in range(2):
                    ang = m * 2.1 + rng(); o = t * math.cos(ang) + b * math.sin(ang)
                    p0 = pp[j]; p1 = p0 + (o * .7 + d * .5) * .09; w = np.cross(o, d) * .025
                    nn = nrm(np.cross(w, p1 - p0)); c = leaf * (.85 + rng() * .3)
                    emit(fl, [p0 - w * .3, p0 + w * .3, p1 + w, p1 - w, p1 + (p1 - p0) * .5], [(0, 1, 2), (0, 2, 3), (3, 2, 4)], [c] * 5, [nn] * 5)
        # flower cluster at the tip: tubular red flowers on a short spike
        tipd = nrm(pts[-1] - pts[-2]); tip = pts[-1]
        nf = (7, 3, 1)[lod]
        for f in range(nf):
            o = np.array([math.cos(f * 2.4), 0, math.sin(f * 2.4)]) * .03
            c = tip + tipd * (.03 + f * .035) + o
            blob(plant, c + tipd * .035, .022, red * (.9 + rng() * .2), 1 if lod == 0 else 0, (1, 2.4, 1))
    return dict(height=5.5, radius=1.4)


def agave(parts, seed, lod):
    plant, spines, fl = parts; rng = Rng(seed * 41 + 7); base = L(0x7a9a98)
    n = (26, 14, 8)[lod]; seg = (14, 5, 2)[lod]
    for k in range(n):
        a = k / n * 6.283 * 2.3 + rng() * .3; up = .3 + k / n * .95 + rng() * .15; Ln = (1.0 + rng() * .5) * (1.1 - k / n * .45)
        col = base * (.9 + rng() * .2); side = np.array([-math.sin(a), 0, math.cos(a)])
        P, C, F, edges = [], [], [], []
        prof = ((-1, .45), (-.5, .85), (0, 1), (.5, .85), (1, .45), (0, -.7)) if lod < 2 else ((-1, .4), (1, .4), (0, -.6))
        npf = len(prof)
        for j in range(seg + 1):
            t = j / seg; droop = t * t * .4; w = .14 * (1 - t ** 1.6) + .004; th = .055 * (1 - t ** 1.2) + .003
            c = np.array([math.cos(a) * math.cos(up - droop) * Ln * t, .05 + math.sin(up - droop) * Ln * t, math.sin(a) * math.cos(up - droop) * Ln * t])
            dirv = nrm(np.array([math.cos(a) * math.cos(up - droop), math.sin(up - droop), math.sin(a) * math.cos(up - droop)]))
            nup = nrm(np.cross(side, dirv))
            for s, (sx, sy) in enumerate(prof):
                P.append(c + side * w * sx + nup * th * sy)
                band = .92 + .08 * math.cos(t * 26 + k)  # leaf imprint banding
                cc = col * band * (.78 if sy < 0 else 1)
                if abs(sx) > .9: cc = cc * .8 + L(0xc8b070) * .2  # pale margin
                C.append(cc * (1 - .5 * t ** 8) + L(0x3a2a1a) * .5 * t ** 8)
            edges.append((c, side, w, nup))
        for j in range(seg):
            for s in range(npf):
                a0 = j * npf + s; a1 = j * npf + (s + 1) % npf
                F += [(a0, a1, a0 + npf), (a1, a1 + npf, a0 + npf)]
        emit(plant, P, F, C)
        tipc, _, _, nup = edges[-1]; tipd = nrm(edges[-1][0] - edges[-2][0])
        if Q[lod]['areole']:  # terminal spine and marginal teeth
            sp = [tipc - edges[-1][1] * .006, tipc + edges[-1][1] * .006, tipc + tipd * .09]
            nn = nrm(np.cross(sp[1] - sp[0], sp[2] - sp[0])); emit(spines, sp, [(0, 1, 2)], [L(0x3a2a1a)] * 3, [nn] * 3)
            for j in range(1, seg - 1):
                c, sd, w, nu = edges[j]; fwd = nrm(edges[j + 1][0] - c)
                for sx in (-1, 1):
                    e = c + sd * w * sx; tooth = [e - fwd * .012, e + fwd * .012, e + sd * sx * .022 + fwd * .012]
                    nn = nrm(np.cross(tooth[1] - tooth[0], tooth[2] - tooth[0])); emit(spines, tooth, [(0, 1, 2)], [L(0x5a3a22)] * 3, [nn] * 3)
    return dict(height=1.2, radius=1.2)


PLANTS = [('saguaro_tall', lambda p, l: saguaro(p, 'tall', 1, l)), ('saguaro_young', lambda p, l: saguaro(p, 'young', 2, l)),
          ('saguaro_spear', lambda p, l: saguaro(p, 'spear', 3, l)), ('barrel', lambda p, l: barrel(p, 1, l)),
          ('prickly_pear', lambda p, l: prickly(p, 1, l)), ('ocotillo', lambda p, l: ocotillo(p, 1, l)), ('agave', lambda p, l: agave(p, 1, l))]


def make(fn, lod):
    parts = [Part('plant', 'cactus'), Part('spine', 'spine'), Part('flower', 'petal')]
    info = fn(parts, lod)
    return [p for p in parts if p.I], info


def build(game_dir=None):
    K = Kit('scn_cacti'); K.mat('cactus', .78); K.mat('spine', .6, double=True); K.mat('petal', .7, double=True)
    rows = []; x = 0
    for vid, fn in PLANTS:
        lods = []
        for l in range(3):
            ps, info = make(fn, l); lods.append(ps)
        info.update(family='cactus', lod_tris=[sum(p.tris for p in ps) for ps in lods], version=2)
        K.variant(vid, (x, 0, 0), lods, info, lod_dz=5); rows.append((vid, info)); x += 6.5 if vid.startswith('saguaro') else 4.5
    n = K.write(os.path.join(OUT, 'scn_cacti_v2.glb'), dict(kit='scn_cacti', version=2, lod_note='LOD1 and LOD2 stand behind LOD0'))
    if game_dir:  # game copy: near and far only, as lod0 / lod1
        G = Kit('scn_cacti'); G.mat('cactus', .78); G.mat('spine', .6, double=True); G.mat('petal', .7, double=True)
        for i, (vid, fn) in enumerate(PLANTS):
            G.variant(vid, (i * 5, 0, 0), [make(fn, 1)[0], make(fn, 2)[0]], dict(game=True), lod_dz=4)
        os.makedirs(game_dir, exist_ok=True); G.write(os.path.join(game_dir, 'scn_cacti.glb'), dict(kit='scn_cacti', version=2, game=True))
    return n, rows


if __name__ == '__main__':
    gd = sys.argv[sys.argv.index('--game') + 1] if '--game' in sys.argv else None
    n, rows = build(gd)
    print('scn_cacti_v2', f'{n:,} bytes')
    for vid, info in rows: print('   ', vid, info['lod_tris'])
