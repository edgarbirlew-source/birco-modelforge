"""ModelForge scenery kit: cacti v3 (2026-11-28).

Edgar on v2 (Workbench screenshots): "Cacti need to be closed up and fix intersections".
v3 keeps the v2 detail (wandering ribs, areoles with real spines, flowers and fruit) and fixes the build:
  * saguaro, barrel and prickly pear are each ONE closed solid: every stem and pad is a signed distance field and they are
    joined with a smooth union (cactsdf.py), so arms grow out of the trunk with a real fillet instead of open tubes poking
    through it; ends are rounded domes, the base is closed. Meshed with marching cubes, then simplified per LOD, so the
    game versions keep smooth bends instead of kinked elbows.
  * ocotillo canes are closed tubes (both ends capped) rising out of a closed woody crown; agave leaves are closed
    (base and tip capped) around a closed core.
  * every spine pad, fruit and flower sits on the surface it grows from (snapped onto the body).
Parts per variant: plant (smooth vertex colour), spine (thin double-sided slivers), flower (petals, double-sided).
LODs: lod0 detail (Workbench), lod1 game near, lod2 game far. Rule-built, no photos, no AI images, no third-party meshes.

    python recon/scenery/scn_cacti_g3.py [--game DIR]      (needs scikit-image, trimesh, fast-simplification, scipy)
    python recon/scenery/check_closed.py host/public/models/data/scn_cacti_v3.glb
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Part, Kit, Rng, s2l, nrm, spline, ico, vnoise3, fbm
from cactsdf import Stem, Pad, Body, onmesh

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


def outward(P, F):
    """closed piece: make the triangles face outward (positive volume)"""
    P = np.asarray(P, float); F = np.asarray(F, np.int64).reshape(-1, 3)
    vol = np.einsum('ij,ij->i', P[F[:, 0]], np.cross(P[F[:, 1]], P[F[:, 2]])).sum()
    return F[:, ::-1] if vol < 0 else F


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
    # closed start: fan over the first ring (buried in the ground or the crown, but the tube is a closed solid)
    s0 = len(V); V.append(ring_c[0] - nrm(ring_c[1] - ring_c[0]) * ring_r[0] * .5); C.append(C[0])
    for j in range(M): F.append(((j + 1) % M, s0, j))
    if cap:
        apex = len(V); V.append(ring_c[-1] + T_end * rr * .75 * (1 - math.cos(math.pi / 2 / (caps + 1))) * .5 + T_end * rr * .08)
        C.append((L(crown) if crown is not None else base) * .95); last = (nR - 1) * M
        for j in range(M): F.append((last + j, apex, last + (j + 1) % M))
    emit(plant, V, outward(V, F), C)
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


CACHE = {}


def body_colour(body, V, base, cork=None, crown=None, seed=0):
    """vertex colours from the field: darker grooves, pale crests, streaks, corky base, felted crown"""
    C = np.zeros((len(V), 3)); dark = base * .58; crestc = base * 1.12
    for s0 in range(0, len(V), 3000):
        P = V[s0:s0 + 3000]; c = P.mean(0); ball = (c, float(np.linalg.norm(P - c, axis=1).max()) + 1e-6)
        d, lab, ex = body.field(P, ball, labels=True)
        prof = ex['prof']; tip = ex['tip']; cum = ex['cum']
        col = dark[None] + (crestc - dark)[None] * (prof ** .8)[:, None]
        col = col * (.9 + .2 * vnoise3(np.stack([P[:, 0] * 3, P[:, 1] * 2.5, P[:, 2] * 3], 1), seed + 9))[:, None]
        if cork:
            f = np.clip((cork[0] - P[:, 1]) / (cork[0] * .5), 0, 1) * (.6 + .4 * vnoise3(P * np.array([4, 6, 4]), seed + 11))
            col = col + (L(cork[1])[None] - col) * f[:, None]
        if crown is not None:
            col = col + (L(crown)[None] - col) * (tip ** 2 * .7)[:, None]
        C[s0:s0 + 3000] = col
    return C


def emit_body(plant, mesh, C):
    emit(plant, mesh.vertices, mesh.faces, C, nrows(mesh.vertex_normals))


def place_areoles(body, stem, si, plant, spines, A, rng, start, mesh=None):
    """real spine clusters on this stem's rib crests, snapped onto the joined surface; none inside a joint"""
    for p, d, T, cm in stem.crest_points(A['spacing'], start, rng, A.get('end_gap'), A.get('dome', False)):
        q, err = body.snap(p, d)
        if abs(err) > .01: continue
        dd, lab, _ = body.field(q[None], labels=True)
        if lab[0] != si: continue  # nearer to another stem: inside the fillet of a joint
        d = body.normal(q)
        if np.dot(d, T) > .95: continue
        if mesh is not None: q = onmesh(mesh, q, d, .1)  # sit on the mesh actually drawn (its crests are a little lower)
        areole(plant, spines, q + d * A['size'] * .05, d, T, A['size'], A['felt'], A['col'], A['n'], A['len'], rng, A.get('droop', .25))


def lod_pick(key, builder, lod):
    if key not in CACHE: CACHE[key] = builder()
    return CACHE[key]


# ---------------------------------------------------------------- plants
SAG = dict(base=0x7d9658, cork=0x8a7a62, felt=0xd8cfb4, spine=0xb8ab90)
SAG_T = {'tall': (26000, 2400, 420), 'young': (15000, 1500, 280), 'spear': (6000, 360, 110)}


def saguaro_body(kind, seed):
    rng = Rng(seed * 811 + 5)
    base = L(SAG['base'], 1.25 + rng() * .1)
    H = {'tall': 9.5, 'young': 6.5, 'spear': 4.2}[kind]; R0 = .42 * (H / 8) ** .3
    body = Body(voxel={'tall': .022, 'young': .02, 'spear': .018}[kind], k=.12 * (H / 9.5) ** .5)
    lean = (rng() - .5) * .05
    trunk = [np.array([lean * H * t * t + .04 * math.sin(t * 5 + seed), -.35 + (H - .05) * t, .03 * math.cos(t * 4 + seed)]) for t in np.linspace(0, 1, 6)]
    rad = [R0 * 1.08, R0 * 1.03, R0 * 1.0, R0 * .99, R0 * .95, R0 * .86]
    stems = [body.add(Stem(trunk, rad, 14, depth=.2, seed=seed))]
    arms = {'tall': 4, 'young': 2, 'spear': 0}[kind]; tips = []
    for k in range(arms):
        a = k / max(1, arms) * 6.283 + (rng() - .5) * .9; hy = H * (.3 + rng() * .3); out = .7 + rng() * .5; up = H * (.16 + rng() * .2)
        ra = R0 * (.6 + rng() * .1); dx, dz = math.cos(a), math.sin(a); o = np.array([dx, 0, dz]); side = np.array([-dz, 0, dx]) * (rng() - .5) * .3
        sag = .1 + .1 * rng()
        cx = lean * H * (hy / H) ** 2
        p0 = np.array([cx, hy - .15, 0])  # starts on the trunk's axis: the smooth union grows it out of the trunk
        p1 = o * (R0 + out * .45) + np.array([cx, hy - sag, 0])
        p2 = o * (R0 + out * .95) + np.array([cx, hy + out * .3, 0]) + side
        p3 = o * (R0 + out * 1.1) + np.array([cx, hy + out * .45 + up * .55, 0]) + side * 1.4
        p4 = o * (R0 + out * 1.18) + np.array([cx, hy + out * .45 + up, 0]) + side * 1.6
        st = body.add(Stem([p0, p1, p2, p3, p4], [ra * .8, ra * 1.02, ra, ra * .96, ra * .86], 12, depth=.2, seed=seed + 7 * k, fade=R0 + .25))
        stems.append(st); tips.append((p4, nrm(p4 - p3), ra * .86))
    meshes, full = body.lods(SAG_T[kind], smooth=(1, 1, 0))
    cols = [body_colour(body, m.vertices, base, (1.1, SAG['cork']) if kind == 'tall' else ((.45, SAG['cork']) if kind == 'young' else None), 0xb8b48a, seed) for m in meshes]
    top_c = trunk[-1]; top_r = R0 * .86
    return dict(body=body, stems=stems, meshes=meshes, cols=cols, tips=tips, top=(top_c, top_r), H=H, R0=R0, full=full)


def saguaro(parts, kind, seed, lod):
    plant, spines, fl = parts
    B = lod_pick(('sag', kind, seed), lambda: saguaro_body(kind, seed), lod)
    emit_body(plant, B['meshes'][lod], B['cols'][lod])
    rng = Rng(seed * 811 + 77 + lod)
    body = B['body']; R0 = B['R0']
    if lod == 0:
        ar = dict(spacing=.13, size=.02, felt=L(SAG['felt']), col=L(SAG['spine']), n=4, len=.06, end_gap=.03, dome=True)
        for si, st in enumerate(B['stems']):
            place_areoles(body, st, si, plant, spines, ar, rng, .25 if si == 0 else R0 + .3, B['meshes'][0])
        for c, T, r in [(B['top'][0], np.array([0, 1., 0]), B['top'][1])] + B['tips']:
            q, _ = body.snap(c + T * r * 1.3, T); q = onmesh(B['meshes'][0], q, T, .15); areole(plant, spines, q, T, np.array([1., 0, 0]), ar['size'] * 2.2, ar['felt'], ar['col'], 6, ar['len'] * .8, rng, -.2)
    if kind == 'tall' and lod < 2:
        for c, T, r in B['tips']:
            for f in range(2 if lod == 0 else 1):
                ang = f * 2.4 + rng(); v = np.array([math.cos(ang), 0, math.sin(ang)]); d = nrm(v - T * np.dot(v, T))
                dirv = nrm(T + d * .6)  # on the shoulder of the tip dome, facing up and out
                q, _ = body.snap(c + dirv * r * 1.5, dirv, grad=False); q = onmesh(B['meshes'][lod], q, dirv)
                flower(fl, plant, q - dirv * .01, dirv, .09, L(0xf6f2e6), L(0xe8c040), lod=lod)
    if lod < 2 and kind != 'spear':  # crown: white flowers and red fruit, sitting on the dome
        c, r = B['top']; nfl = 6 if lod == 0 else 3
        for f in range(nfl):
            ang = f / nfl * 6.283 + rng() * .4; d = np.array([math.cos(ang), 0, math.sin(ang)])
            dirv = nrm(d * .55 + np.array([0, 1, 0]))
            q, _ = body.snap(c + dirv * r * 1.5, dirv, grad=False); q = onmesh(B['meshes'][lod], q, dirv)
            if f % 3 == 2: blob(plant, q + dirv * .04, .07, L(0xb8283a), Q[lod]['blob'], (1, 1.3, 1))
            else: flower(fl, plant, q - dirv * .01, nrm(d * .5 + np.array([0, 1, 0])), .1, L(0xf6f2e6), L(0xe8c040), lod=lod)
    return dict(height=round(B['H'], 2), radius=round(R0, 2), closed_body=bool(B['full'].is_watertight))


def barrel_body(seed):
    rng = Rng(seed * 313 + 9); base = L(0x7a9050, 1.2); H = 1.25; R0 = .55
    ts = np.linspace(0, 1, 7)
    P = [np.array([.06 * H * t * t, -.1 + (H - .2) * t, 0]) for t in ts]; R = [R0 * max(.22, math.sin(.3 + t * 2.6) * 1.04) for t in ts]
    body = Body(voxel=.011, k=.03)
    st = body.add(Stem(P, R, 20, depth=.24, sharp=1.2, bulge=.03, seed=seed, per_m=30))
    meshes, full = body.lods((5000, 420, 100), smooth=(1, 1, 0))
    cols = [body_colour(body, m.vertices, base, None, 0xc8b890, seed) for m in meshes]
    return dict(body=body, stems=[st], meshes=meshes, cols=cols, top=(P[-1], R[-1]), H=H, R0=R0, full=full)


def barrel(parts, seed, lod):
    plant, spines, fl = parts
    B = lod_pick(('barrel', seed), lambda: barrel_body(seed), lod)
    emit_body(plant, B['meshes'][lod], B['cols'][lod]); body = B['body']; rng = Rng(seed * 313 + 50 + lod)
    ar = dict(spacing=.075, size=.03, felt=L(0xc8b890), col=L(0xc8483a), n=6, len=.09, droop=.05, end_gap=.02)
    if lod == 0: place_areoles(body, B['stems'][0], 0, plant, spines, ar, rng, .05, B['meshes'][0])
    c, r = B['top']; up = np.array([0, 1., 0])
    if lod < 2:
        n = 7 if lod == 0 else 4
        for k in range(n):
            a = k / n * 6.283; d = np.array([math.cos(a), 0, math.sin(a)]); dirv = nrm(d * 1.2 + up)
            q, _ = body.snap(c + dirv * r * 1.6, dirv, grad=False); q = onmesh(B['meshes'][lod], q, dirv)
            if k % 3 == 2: blob(plant, q + dirv * .03, .05, L(0xe8c040), Q[lod]['blob'], (1, 1.4, 1))
            else: flower(fl, plant, q - dirv * .01, nrm(d * .6 + up), .08, L(0xf0c028), L(0xb04020), n=12, lod=lod)
    return dict(height=B['H'], radius=B['R0'], closed_body=bool(B['full'].is_watertight))


def prickly_body(seed):
    rng = Rng(seed * 97 + 1); body = Body(voxel=.013, k=.04); pads = []
    def rot(yaw, tilt):
        ct, st, cy, sy = math.cos(tilt), math.sin(tilt), math.cos(yaw), math.sin(yaw)
        return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[ct, -st, 0], [st, ct, 0], [0, 0, 1]])
    def grow(c, yaw, tilt, sz, depth):
        M = rot(yaw, tilt); S = np.array([.42, .55, .085]) * sz
        pads.append(dict(c=c, M=M, S=S, sz=sz, end=depth <= 0, fruit=depth <= 0 and rng() < .7, col=.9 + rng() * .2))
        body.add(Pad(c, M, S, seed=len(pads)))
        if depth <= 0: return
        top = c + M @ np.array([0, .55, 0]) * sz
        for k in range(2 if rng() < .65 else 1):
            t2 = tilt + (rng() - .5) * 1.6; y2 = yaw + (rng() - .5) * 1.1; M2 = rot(y2, t2)
            grow(top + M2 @ (np.array([0, .5, 0]) * sz * (.85 + rng() * .1)) - (M2 @ np.array([0, .08, 0])) * sz, y2, t2, sz * (.82 + rng() * .1), depth - 1)
    for k in range(3):
        a = k / 3 * 6.283 + rng(); grow(np.array([math.cos(a) * .3, .45, math.sin(a) * .3]), a + 1.57, (rng() - .5) * .5, 1.0 + rng() * .25, 2)
    meshes, full = body.lods((19000, 1500, 260), smooth=(1, 1, 0))
    base = L(0x6e9256, 1.0)
    cols = []
    for m in meshes:  # pads: lighter rims, darker shaded undersides
        V = m.vertices; C = np.zeros((len(V), 3))
        for s0 in range(0, len(V), 3000):
            P = V[s0:s0 + 3000]; c = P.mean(0)
            d, lab, ex = body.field(P, (c, float(np.linalg.norm(P - c, axis=1).max()) + 1e-6), labels=True)
            k = np.array([pads[i]['col'] for i in lab])
            C[s0:s0 + 3000] = base[None] * (k * (.8 + .3 * ex['prof']) * (.9 + .2 * vnoise3(P * 5, 3)))[:, None]
        cols.append(C)
    return dict(body=body, pads=pads, meshes=meshes, cols=cols, full=full)


def prickly(parts, seed, lod):
    plant, spines, fl = parts
    B = lod_pick(('pear', seed), lambda: prickly_body(seed), lod)
    emit_body(plant, B['meshes'][lod], B['cols'][lod]); body = B['body']; rng = Rng(seed * 97 + 40 + lod)
    for pi, pd in enumerate(B['pads']):
        c, M, S, sz = pd['c'], pd['M'], pd['S'], pd['sz']
        if Q[lod]['areole']:
            for side in (-1, 1):
                for iu in range(-3, 4):
                    for iv in range(-4, 5):
                        u = (iu + (.5 if iv % 2 else 0)) / 3.7; v = iv / 4.4
                        if u * u + v * v > .8: continue
                        z = math.sqrt(max(0, 1 - u * u - v * v)) * side
                        nl = nrm(np.array([u / S[0], v / S[1], z / S[2]]) * S.mean()); n = M @ nl
                        q, err = body.snap(c + M @ (np.array([u, v, z]) * S) + n * .02, n)
                        if abs(err) > .008: continue
                        dd, lab, _ = body.field(q[None], labels=True)
                        if lab[0] != pi: continue
                        q = onmesh(B['meshes'][lod], q, n, .06)
                        areole(plant, spines, q, n, M @ np.array([0, 1, 0]), .012 * sz, L(0xc8b070), L(0xe8e4d8), 1 if rng() < .35 else 0, .05 * sz, rng, .3)
        if pd['fruit'] and lod < 2:
            upv = M @ np.array([0, 1, 0])
            for f in range(3 if lod == 0 else 2):
                off = M @ np.array([(f - 1) * .16, 0, 0]) * sz
                q, _ = body.snap(c + M @ np.array([0, .55, 0]) * sz + off + upv * .1, upv, grad=False); q = onmesh(B['meshes'][lod], q, upv)
                if f == 1 and lod == 0: flower(fl, plant, q, upv, .07, L(0xf4d040), L(0xc8a020), n=10, lod=lod)
                else: blob(plant, q + upv * .045 * sz, .055 * sz, L(0x9a1a48), Q[lod]['blob'], (1, 1.45, 1))
    return dict(height=2.2, radius=1.0, closed_body=bool(B['full'].is_watertight))


def ocotillo(parts, seed, lod):
    plant, spines, fl = parts; rng = Rng(seed * 59 + 3); stem = L(0x7a7450); leaf = L(0x6e8c3a); red = L(0xe0401e)
    n = (14, 10, 6)[lod]
    # closed woody crown the canes rise out of
    crown_top = .24
    blob(plant, np.array([0, .03, 0]), .3, L(0x6a6046), (3, 2, 1)[lod], (1, .7, 1), noise=.25, seed=seed)
    for attempt in range(40):  # re-roll the layout until no two canes touch above the crown (2 cm clearance)
        lr = Rng(seed * 59 + 3 + attempt * 101)
        canes = []
        for k in range(n):
            a = k / n * 6.283 + lr() * .25; ring = .07 if k % 2 else .17; sp = .14 + lr() * .28 + (.08 if k % 2 == 0 else 0); Ln = 3.4 + lr() * 2.6; bend = (lr() - .5) * .3
            pts = [np.array([math.cos(a) * (ring + math.sin(sp) * Ln * t + bend * Ln * t * t), -.05 + math.cos(sp) * Ln * t, math.sin(a) * (ring + math.sin(sp) * Ln * t + bend * Ln * t * t)]) for t in np.linspace(0, 1, 5)]
            canes.append((pts, [.05, .045, .038, .028, .018]))
        # clearance between canes above the crown (a cane must not run through another one)
        dense = [np.array(spline(p, r, 40)[0]) for p, r in canes]; rads = [np.array(spline(p, r, 40)[1]) for p, r in canes]
        clear = 9.0
        for i in range(n):
            for j in range(i + 1, n):
                mi = dense[i][:, 1] > crown_top; mj = dense[j][:, 1] > crown_top
                D = np.linalg.norm(dense[i][mi][:, None] - dense[j][mj][None], axis=2) - rads[i][mi][:, None] - rads[j][mj][None]
                clear = min(clear, float(D.min()))
        if clear >= .02: break
    for k, (pts, rr) in enumerate(canes):
        ribbed(plant, spines, pts, rr, (4, 3, 3)[lod], stem, lod, rng, depth=.12, bulge=.08, cap=True, seed=seed + k, rpm=.45,
               areoles=dict(spacing=.22, size=.012, felt=L(0x5a4a30), col=L(0x8a7a5a), n=1, len=.05, droop=-.2, start=.35) if lod == 0 else None)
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
            c = tip - tipd * (f * .04) + o * (1.15 if lod == 0 else .3)  # a spiral of flowers round the last few cm of the cane, each touching it
            blob(plant, c, .022, red * (.9 + rng() * .2), 1 if lod == 0 else 0, (1, 1.6, 1))
    return dict(height=5.5, radius=1.4, cane_clearance_m=round(clear, 3))


def agave(parts, seed, lod):
    plant, spines, fl = parts; rng = Rng(seed * 41 + 7); base = L(0x7a9a98)
    n = (26, 14, 8)[lod]; seg = (14, 5, 2)[lod]
    blob(plant, np.array([0, .12, 0]), .33, base * .8, (2, 1, 0)[lod], (1, 1.0, 1))  # closed core the leaves grow from
    for k in range(n):
        a = k * 2.39996 + rng() * .1; up = .3 + k / n * .95 + rng() * .05;  # golden-angle spiral: neighbours never share a slot
        Ln = (1.0 + rng() * .5) * (1.1 - k / n * .45)
        col = base * (.9 + rng() * .2); side = np.array([-math.sin(a), 0, math.cos(a)])
        P, C, F, edges = [], [], [], []
        prof = ((-1, .45), (-.5, .85), (0, 1), (.5, .85), (1, .45), (0, -.7)) if lod < 2 else ((-1, .4), (1, .4), (0, -.6))
        npf = len(prof)
        for j in range(seg + 1):
            t = j / seg; droop = t * t * .4; w = .14 * min(1, .35 + t * 3) * (1 - k / n * .4) * (1 - t ** 1.6) + .004; th = .055 * (1 - t ** 1.2) + .003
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
        # close both ends of the leaf (base hidden in the core, tip a point)
        b0 = len(P); P.append(edges[0][0]); C.append(C[0]); b1 = len(P); P.append(edges[-1][0] + nrm(edges[-1][0] - edges[-2][0]) * .01); C.append(C[-1])
        last = seg * npf
        for s_ in range(npf):
            F.append(((s_ + 1) % npf, s_, b0)); F.append((last + s_, last + (s_ + 1) % npf, b1))
        emit(plant, P, outward(P, F), C)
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
        info.update(family='cactus', lod_tris=[sum(p.tris for p in ps) for ps in lods], version=3)
        K.variant(vid, (x, 0, 0), lods, info, lod_dz=5); rows.append((vid, info)); x += 6.5 if vid.startswith('saguaro') else 4.5
    n = K.write(os.path.join(OUT, 'scn_cacti_v3.glb'), dict(kit='scn_cacti', version=3, lod_note='LOD1 and LOD2 stand behind LOD0'))
    if game_dir:  # game copy: near and far only, as lod0 / lod1
        G = Kit('scn_cacti'); G.mat('cactus', .78); G.mat('spine', .6, double=True); G.mat('petal', .7, double=True)
        for i, (vid, fn) in enumerate(PLANTS):
            G.variant(vid, (i * 5, 0, 0), [make(fn, 1)[0], make(fn, 2)[0]], dict(game=True), lod_dz=4)
        os.makedirs(game_dir, exist_ok=True); G.write(os.path.join(game_dir, 'scn_cacti.glb'), dict(kit='scn_cacti', version=3, game=True))
    return n, rows


if __name__ == '__main__':
    gd = sys.argv[sys.argv.index('--game') + 1] if '--game' in sys.argv else None
    n, rows = build(gd)
    print("scn_cacti_v3", f'{n:,} bytes')
    for vid, info in rows: print('   ', vid, info['lod_tris'])
