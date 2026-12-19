#!/usr/bin/env python3
"""ModelForge character builder, vertical slice: one parameter file in, one rigged GLB out, close-up gate run on it.  No image model, no scan.
usage: mfchar.py PARAMS.json OUTDIR [--no-gate]

  head, ears, hands, hair  distance-field solids (smooth unions of ellipsoids and capsules), extracted by marching cubes, smoothed, reduced by
                           quadric decimation, then flipped and relaxed along the surface so the triangles are even (no needles by construction)
  neck, torso, arms, legs  elliptical-ring lofts from the charkit spec (loft.py), radii scaled by the parameters
  tank top, spandex shorts, socks   ring lofts that follow the body rings plus a few millimetres of ease; sneakers from shoes.py (modelled, laced)
  colour                   analytic: skin, face (eyes, brows, mouth, blush), hair, ear hollow; baked to the one atlas with xatlas charts
Everything is in cm, y up, the face looks toward +z, the character's left is +x.  The rig is lifeucate-rig-v1 (rigweights.py).
"""
import sys, os, json, copy, argparse, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import rodin_finish as R, head_remesh as H, rigweights, shoes as shoes_mod

sm01 = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


# ------------------------------------------------------------------ distance field helpers (open grids: nothing bigger than one volume is ever held)
class Grid:
    def __init__(s, lo, hi, vox):
        s.lo = np.array(lo, float); s.vox = vox; s.n = np.ceil((np.array(hi) - s.lo) / vox).astype(int)
        s.x, s.y, s.z = [(s.lo[i] + (np.arange(s.n[i]) + 0.5) * vox).astype(np.float32).reshape([-1 if j == i else 1 for j in range(3)]) for i in range(3)]

    def ell(s, c, r):
        a = (s.x - c[0]) / r[0]; b = (s.y - c[1]) / r[1]; d = (s.z - c[2]) / r[2]; k0 = np.sqrt(a * a + b * b + d * d)
        k1 = np.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (d / r[2]) ** 2); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)

    def cap(s, a, b, ra, rb=None):
        rb = ra if rb is None else rb; a = np.array(a, float); b = np.array(b, float); ba = b - a; px, py, pz = s.x - a[0], s.y - a[1], s.z - a[2]
        h = np.clip((px * ba[0] + py * ba[1] + pz * ba[2]) / (ba @ ba), 0, 1)
        return np.sqrt((px - ba[0] * h) ** 2 + (py - ba[1] * h) ** 2 + (pz - ba[2] * h) ** 2) - (ra + (rb - ra) * h)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def solid_mesh(G, f, smooth=10, sigma=0.8):
    """marching cubes of a distance field, Taubin smoothed; faces point outward"""
    from skimage import measure
    import scipy.sparse as sp
    from scipy import ndimage as ndi
    f = ndi.gaussian_filter(f.astype(np.float32), sigma)
    v, fc, _, _ = measure.marching_cubes(f, 0.0, spacing=(G.vox,) * 3); v = v + G.lo; fc = fc.astype(np.int64)
    n = len(v); E = np.vstack([fc[:, [0, 1]], fc[:, [1, 2]], fc[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(); A = ((A + A.T) > 0).astype(float)
    L = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(smooth):
        for lam in (0.5, -0.53): v = v + lam * (L @ v - v)
    return v, fc


def nm_edges(F):
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); return int((c > 2).sum())


def reduce_mesh(V, F, target, warps=(), relax_rounds=3, centres=()):
    """quadric decimation (areas around the warp centres get more of the budget), then flip slivers and relax along the surface"""
    import fast_simplification as fs, trimesh
    from scipy.spatial import cKDTree
    W = V.copy()
    for c, f, r0, r1 in warps: W = R._radial(W, np.array(c), f, r0, r1)
    v, f = fs.simplify(W.astype(np.float32), F.astype(np.int32), target_reduction=1 - target / len(F), agg=5); v = v.astype(np.float64)
    for c, f_, r0, r1 in warps[::-1]: v = R._radial(v, np.array(c), f_, r0, r1, inverse=True)
    m = trimesh.Trimesh(v, f.astype(np.int64), process=False); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); P, Fd = np.asarray(m.vertices), np.asarray(m.faces)
    surf = cKDTree(V[::3]); cs = list(centres); print('   nonmanifold after decimation', nm_edges(Fd))
    for _ in range(relax_rounds):
        Pd, Fd, _n = R.clean_region(P, Fd, cs, 40.0, flips=12, smooth=0) if cs else (P, Fd, 0); P = H.relax(Pd, Fd, np.ones(len(Pd), bool), surf, iters=10)
    return weld_clean(P, Fd)


def weld_clean(P, F, eps=2e-3):
    """merge vertices that landed on the same point, drop collapsed and duplicate triangles, so the shell stays manifold"""
    key = np.round(P / eps).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    F = inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    _, ui = np.unique(np.sort(F, 1), axis=0, return_index=True); F = F[np.sort(ui)]
    used = np.unique(F); remap = -np.ones(len(first), np.int64); remap[used] = np.arange(len(used)); print('   welded; nonmanifold edges', nm_edges(remap[F]))
    return P[first][used], remap[F]


# ------------------------------------------------------------------ the parts, as distance fields
def head_field(G, p):
    h = p['head']; e = p['ears']; w, ht, d, jaw = h['width'], h['height'], h['depth'], h['jaw']
    c = np.array([0, 104.8, 0.4]); sk = G.ell(c, (11.0 * w, 14.5 * ht, 11.6 * d))
    jw = G.ell((0, 96.3, 2.2), (8.5 * w * jaw, 7.4, 8.8 * d * jaw)); f = smin(sk, jw, 2.6)
    f = smin(f, G.ell((0, 91.8, 5.4 * d), (3.5 * jaw, 2.5, 3.3)), 1.5)                                       # chin
    for s in (1, -1): f = smin(f, G.ell((s * 5.4 * w, 98.3, 5.8 * d), (4.4, 4.0, 4.5)), 2.0)                # cheeks
    f = smin(f, G.ell((0, 100.2, 11.9 * d), (1.35, 1.5, 1.7)), 1.0)                                          # nose
    for s in (1, -1): f = smax(f, -G.ell((s * 4.35 * w, 103.6, 11.4 * d), (2.7, 3.0, 1.9)), 0.9)           # shallow eye sockets
    hh, so, lobe = e['height_cm'], e['stand_off_cm'], e['lobe']
    for s in (1, -1):
        x0 = s * (10.5 * w + so * 0.62); cy, cz = 99.0, -1.6
        ry = hh * 0.5; rz = ry / 1.65; ear = G.ell((x0, cy, cz), (1.3, ry, rz))                             # the rim: a deep disc
        ear = smin(ear, G.ell((s * (x0 * 1 - s * 0.2), cy - ry * 0.72, cz + 0.2), (1.3, 0.95 * lobe, 0.95 * lobe)), 0.7)   # lobe
        ear = smin(ear, G.cap((s * (10.0 * w), cy, cz + 0.4), (x0 - s * 0.4, cy, cz + 0.4), 1.0), 0.9)                    # root on the skull
        f = smin(f, ear, 1.0)
        f = smax(f, -G.ell((x0 + s * 1.2, cy + ry * 0.06, cz - rz * 0.05), (2.4, ry * 0.68, rz * 0.62)), 0.3)             # the concha, cut after the union so the skull cannot fill it
    return f


def hair_field(G, p):
    hp = p['hair']; w, ht, d = p['head']['width'], p['head']['height'], p['head']['depth']
    shell = G.ell((0, 106.0, -0.5), (12.3 * w, 16.0 * ht, 12.9 * d))
    z, y, x = G.z, G.y, G.x
    hl = np.where(z > 6, 108.0, np.where(z > 0, 99 + 9 * (z / 6), 99 + 8 * (z / 11.0)))                     # hairline height above the head: front 108, ears 99, nape 91
    side = np.clip((np.abs(x) - 8.5) / 2.0, 0, 1) * (1 - np.clip((z - 2.0) / 3.0, 0, 1)); hl = hl + side * np.maximum(106.0 - hl, 0)   # above the ears the hairline rises, so the hair never touches the ear rim
    f = np.maximum(shell, hl - y)
    for s in (1, -1): f = smax(f, -G.ell((s * 12.4 * w, 99.0, -1.4), (3.9, 5.9, 5.2)), 0.8)                  # clearance round the ears
    n = int(hp.get('fringe', 5)); xs = np.linspace(-7.5, 7.5, n) if n > 1 else [0.0]
    for i, xx in enumerate(xs): f = smin(f, G.ell((xx, 108.0 - 0.5 * (i % 2), 11.4 * d - 0.5 * abs(xx) * 0.2), (3.3, 2.6, 1.9)), 1.0)
    for i, xx in enumerate(np.linspace(-6.5, 6.5, 5)): f = smin(f, G.ell((xx, 93.5 + 0.8 * (i % 2), -11.2 * d), (3.2, 3.0, 2.0)), 1.0)        # nape locks
    for i in range(int(hp.get('tufts', 3))):
        a = 0.9 + 1.7 * i / max(int(hp.get('tufts', 3)) - 1, 1); f = smin(f, G.cap((np.cos(a * 2) * 2, 118.5, 1 - 3 * i), (np.cos(a * 2) * 5, 124.0, 2 - 4 * i), 2.7, 1.3), 1.5)
    return f


def hand_field(G, p, o):
    """left hand, wrist at o; right is the mirror.  fingers hang toward -y, palm toward -x, thumb +z"""
    hs, curl = p['hands']['scale'], p['hands']['curl']; o = np.array(o, float)
    q = lambda *a: o + hs * np.array(a)
    f = G.cap(q(0, 3.0, 0), q(0, -0.8, 0), 2.1 * hs, 2.35 * hs)                                              # wrist, inside the arm tube
    pal = G.ell(q(0, -3.7, 0.05), (1.45 * hs, 3.4 * hs, 2.45 * hs)); f = smin(f, pal, 1.2)
    lens = [4.6, 5.0, 4.5, 3.5]; zs = [-1.75, -0.6, 0.6, 1.75]; spl = [-0.07, -0.02, 0.03, 0.09]
    for z0, L, sp_ in zip(zs, lens, spl):
        pos = q(0, -6.7, z0); ang = 0.0; a_ = pos
        for k, (frac, cu) in enumerate(((0.43, 0.10), (0.33, 0.24), (0.24, 0.20))):
            ang += cu * curl; d = np.array([-np.sin(ang), -np.cos(ang), sp_]); d /= np.linalg.norm(d); b_ = a_ + d * L * hs * frac
            f = smin(f, G.cap(a_, b_, 0.52 * hs * (1 - 0.1 * k), 0.50 * hs * (1 - 0.1 * (k + 1))), 0.25); a_ = b_
    t0 = q(-0.1, -2.3, 2.1); t1 = q(-0.5, -4.6, 3.5); t2 = q(-0.9, -6.9, 4.1)
    f = smin(f, G.cap(t0, t1, 0.86 * hs, 0.7 * hs), 0.5); f = smin(f, G.cap(t1, t2, 0.7 * hs, 0.58 * hs), 0.3)
    return f


def foot_field(G, p, o=(7.7, 0.0, -1.2)):
    """left bare foot: ankle, heel, arch, ball, five toes; the sole is the plane y = 0.  o = x of the leg axis, y of the floor, z of the ankle"""
    k = p['body'].get('foot_scale', 1.0); o = np.array(o, float); q = lambda *a: o + k * np.array(a)
    f = G.cap(q(0, 15.0, 0), q(0, 7.0, 0), 2.75 * k, 2.55 * k)                                                  # ankle, inside the leg tube
    f = smin(f, G.ell(q(0, 3.0, -1.6), (2.55 * k, 3.1 * k, 3.0 * k)), 1.2)                                       # heel
    f = smin(f, G.ell(q(0.25, 2.1, 2.6), (2.9 * k, 2.2 * k, 4.6 * k)), 1.4)                                      # arch and mid foot
    f = smin(f, G.ell(q(0.35, 1.5, 6.9), (3.15 * k, 1.5 * k, 3.1 * k)), 1.0)                                     # ball
    for i, (dx, zz, rr) in enumerate(((-1.95, 10.4, 0.95), (-0.75, 10.9, 0.72), (0.4, 10.6, 0.68), (1.4, 10.0, 0.64), (2.3, 9.2, 0.6))):   # big toe first (medial = toward the other leg)
        f = smin(f, G.cap(q(dx * 0.9, 1.2, zz - 2.4), q(dx, 1.0 if i else 1.15, zz), rr * k, rr * 0.92 * k), 0.35)
    return smax(f, -(G.y - o[1]) * 1.0 - 0.0, 0.25)


# ------------------------------------------------------------------ colour
def colour_fn(p, kind, hair_mask=None):
    pal = {k: np.array(v, np.float32) for k, v in p['palette'].items()}; hair_c = np.array(p['hair']['colour'], np.float32); skin = pal['skin']; shade = pal['skin_shade']
    def fn(P, N):
        n = len(P); col = np.tile(skin, (n, 1)); x, y, z = P[:, 0], P[:, 1], P[:, 2]
        if kind == 'hair':
            t = np.clip((y - 90) / 35, 0, 1)[:, None]; low = hair_c * 0.55; hi = pal['hair_hi']; col = low + (hair_c - low) * np.clip(t * 1.6, 0, 1)
            lock = (np.sin(x * 1.7 + z * 0.9) * np.sin(y * 1.3 + x * 0.4) * 0.5 + 0.5)[:, None]; return col + (hi - hair_c) * 0.45 * lock * np.clip(N[:, 1:2] * 0.6 + 0.4, 0, 1)
        col = col * (0.9 + 0.1 * np.clip(N[:, 1:2] * 0.5 + 0.5, 0, 1)) + shade * 0 
        hm = hair_mask(P) if hair_mask is not None else np.zeros(n, bool)
        if hm.any(): col[hm] = colour_fn(p, 'hair')(P[hm], N[hm])
        head = (y > 88.5) & ~hm; front = head & (z > 3.5) & (N[:, 2] > 0.1)
        def over(m, c, a=1.0): col[m] = col[m] * (1 - a) + np.array(c, np.float32) * a
        for s in (1, -1):
            e = np.array([s * 4.35, 103.6]); dx = (x - e[0]) / 2.05; dy = (y - e[1]) / 2.65; r = np.sqrt(dx * dx + dy * dy)
            over(front & (r < 1.0), (250, 248, 244)); over(front & (r > 0.93) & (r < 1.08) & (y > e[1] - 0.6), pal['outline'])
            ir = np.sqrt(((x - e[0]) / 1.55) ** 2 + ((y - e[1] + 0.25) / 1.75) ** 2); over(front & (ir < 1.0) & (r < 1.0), pal['iris']); over(front & (ir < 0.5), (24, 10, 6))
            over(front & (np.sqrt(((x - e[0] - 0.55) / 0.5) ** 2 + ((y - e[1] - 0.8) / 0.5) ** 2) < 1.0), (255, 255, 255))
            bx = (x - s * 4.6); over(front & (np.abs(bx) < 2.2) & (np.abs(y - (107.6 + 0.12 * s * bx * s)) < 0.4), pal['hair_lo'])
            over(front & (((x - s * 6.3) / 2.1) ** 2 + ((y - 97.9) / 1.2) ** 2 < 1.0), pal['blush'], 0.45)
        over(front & (np.abs(x) < 3.2) & (np.abs(y - (94.6 + 0.1 * x * x)) < 0.32), pal['outline'])
        over(front & (np.abs(x) < 1.6) & (np.abs(y - 99.0) < 0.5) & (z > 11), shade, 0.5)
        for s in (1, -1):   # inside of the ear
            hol = (s * x > 11.0) & (((s * x - (10.5 + p['ears']['stand_off_cm'] * 0.62 + 0.9)) / 1.4) ** 2 + ((y - 99.4) / (p['ears']['height_cm'] * 0.3)) ** 2 + ((z + 1.0) / (p['ears']['height_cm'] * 0.22)) ** 2 < 1.0)
            over(hol, pal['blush'], 0.55)
        return np.clip(col, 0, 255)
    return fn


def surface_samples(V, F, fn, n=900_000, seed=1):
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1)
    fi = rng.choice(len(F), n, p=area / area.sum()); r1 = np.sqrt(rng.random(n)); r2 = rng.random(n); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    pts = a[fi] * w[:, :1] + b[fi] * w[:, 1:2] + c[fi] * w[:, 2:]; nr = cr[fi] / np.maximum(area[fi, None], 1e-12)
    return cKDTree(pts), fn(pts, nr).astype(np.float32)


# ------------------------------------------------------------------ outfit spec derived from the parameters
def derive_spec(base, p):
    spec = copy.deepcopy(base); P = {q['name']: q for q in spec['parts']}; bd = p['body']; of = p['outfit']
    for k, v in p['palette'].items(): spec['palette'][k] = v
    spec['palette']['green'] = of['top']['colour']; spec['palette']['green_dk'] = [int(c * .8) for c in of['top']['colour']]; spec['palette']['green_hi'] = [min(255, int(c * 1.15)) for c in of['top']['colour']]
    spec['palette']['khaki'] = of['bottoms']['colour']; spec['palette']['khaki_dk'] = [int(c * .75) for c in of['bottoms']['colour']]; spec['palette']['khaki_hi'] = [min(255, int(c * 1.2)) for c in of['bottoms']['colour']]
    for r in P['torso_body']['rings']: r['a'] *= bd['torso_width']; r['b'] *= bd['torso_depth']
    for nm in ('arm_l', 'arm_r', 'leg_l', 'leg_r'):
        for r in P[nm]['rings']: r['a'] *= bd['limb_thickness']; r['b'] *= bd['limb_thickness']
    ty = np.array([r['y'] for r in P['torso_body']['rings']]); ta = np.array([r['a'] for r in P['torso_body']['rings']]); tb = np.array([r['b'] for r in P['torso_body']['rings']])
    tz = np.array([r['cz'] for r in P['torso_body']['rings']]); o = np.argsort(ty); ease = of['ease_cm']
    ys = [50.6, 55, 59, 63, 67, 71, 75, 79, 82, 84.5, 86.4]   # the tank: hem, body rings plus ease, scoop neck
    P['hoodie']['name'] = 'tank'; P['hoodie']['paint'] = 'sleeve'
    P['hoodie']['rings'] = [dict(y=y, cx=0.0, cz=float(np.interp(y, ty[o], tz[o])), a=float(np.interp(y, ty[o], ta[o])) + ease, b=float(np.interp(y, ty[o], tb[o])) + ease) for y in ys]
    P['hoodie']['rings'][-1]['a'] = max(P['hoodie']['rings'][-1]['a'], 4.6); P['hoodie']['rings'][-1]['b'] = max(P['hoodie']['rings'][-1]['b'], 4.4)
    for s in 'lr':   # spandex legs: the leg rings plus ease
        lg = P[f'leg_{s}']['rings']; ly = np.array([r['y'] for r in lg]); o2 = np.argsort(ly)
        for r in P[f'shorts_leg_{s}']['rings']: r['a'] = float(np.interp(r['y'], ly[o2], np.array([q['a'] for q in lg])[o2])) + 0.4 * ease; r['b'] = float(np.interp(r['y'], ly[o2], np.array([q['b'] for q in lg])[o2])) + 0.4 * ease
    for r in P['shorts_pelvis']['rings']:
        r['a'] = (float(np.interp(r['y'], ty[o], ta[o])) + 0.4 * ease) if r['a'] > 0 else 0.0; r['b'] = (float(np.interp(r['y'], ty[o], tb[o])) + 0.4 * ease) if r['b'] > 0 else 0.0
    for q in spec['parts']:
        if q['name'].startswith('shorts_leg'): q['paint'] = 'spandex'
        if q['name'] == 'shorts_pelvis': q['paint'] = 'spandex_pelvis'
    drop = {'head', 'ear_l', 'ear_r', 'hand_l', 'hand_r', 'thumb_l', 'thumb_r', 'hair', 'sleeve_l', 'sleeve_r', 'cord_l', 'cord_r'}
    spec['parts'] = [q for q in spec['parts'] if q['name'] not in drop]
    return spec


def cap_open_bottoms(parts, names):
    """close the open lower end of tube parts (legs, socks): a fan to a centre vertex, so no visible open loop remains inside the shoes"""
    for q in parts:
        if q['name'] not in names: continue
        P = np.array(q['pos']).reshape(-1, 3); I = np.array(q['idx']).reshape(-1, 3); key = np.round(P * 1e4).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
        E = np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); wk = np.sort(inv[E], 1); u, c = np.unique(wk, axis=0, return_counts=True); bad = {tuple(r) for r in u[c == 1]}
        ymin = P[:, 1].min(); ring = [(a, b) for a, b in E if tuple(sorted((inv[a], inv[b]))) in bad and P[a, 1] < ymin + 1e-4 and P[b, 1] < ymin + 1e-4]
        if not ring: continue
        ids = sorted({a for a, b in ring} | {b for a, b in ring}); cen = P[ids].mean(0); n0 = len(P); a0 = ring[0][0]
        q['pos'] = list(q['pos']) + cen.tolist(); q['nrm'] = list(q['nrm']) + [0.0, -1.0, 0.0]; q['uv'] = list(q['uv']) + list(q['uv'][2 * a0:2 * a0 + 2]); q['wj'] = list(q['wj']) + [q['wj'][a0]]
        q['idx'] = list(q['idx']) + [int(v) for a, b in ring for v in (b, a, n0)]


def sdf_weights(P):
    out = []
    for q in P:
        if q[1] < 16: w = rigweights.weights('leg_l' if q[0] > 0 else 'leg_r', q[None])[0]
        elif q[1] < 57 and abs(q[0]) > 13: w = rigweights.weights('arm_l' if q[0] > 0 else 'arm_r', q[None])[0]
        else: w = rigweights.weights('head', q[None])[0]
        out.append(w)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('params'); ap.add_argument('out', nargs='?', default='out'); ap.add_argument('--no-gate', action='store_true'); ap.add_argument('--base', action='store_true', help='neutral base body: tank, shorts, bare feet (for profile sheets)'); a = ap.parse_args()
    p = json.load(open(a.params)); base_mode = a.base; p['id'] = p['id'] + ('_base' if base_mode else ''); os.makedirs(a.out, exist_ok=True); base = json.load(open(os.path.join(ROOT, 'tools', 'charkit', 'specs', 'milo.charkit.json')))
    spec = derive_spec(base, p); p['palette'] = spec['palette']; sp = os.path.join(a.out, 'outfit.charkit.json'); json.dump(spec, open(sp, 'w'))
    od = os.path.join(a.out, '_outfit'); subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'charkit', 'gen.py'), sp, od, '--skip-gate', '--layers', 'body,top,bottoms' + ('' if base_mode else ',shoes')], check=True, capture_output=True)
    ox = json.load(open(os.path.join(od, 'export.json'))); oat = cv2.imread(os.path.join(od, 'atlas.png'))[:, :, ::-1]
    used = np.where((np.abs(oat.astype(int) - oat[-1, -1].astype(int)).sum(2) > 6).any(1))[0].max() + 1; y0 = int(used + 10); H_ = 2048 - y0; print('outfit rows', used)
    oat = oat.copy()
    if not base_mode:
        sw = (1296, y0 + 8); pl, pr, _ = shoes_mod.build_pair(spec, sw); ox['parts'] = [q for q in ox['parts'] if not q['name'].startswith('shoe_')] + [pl, pr]
        sim = shoes_mod.paint_swatch(spec['palette']); oat[sw[1]:sw[1] + sim.shape[0], sw[0]:sw[0] + sim.shape[1]] = sim
    # the distance-field parts
    vox = p['quality']['voxel_cm']; Gh = Grid((-17, 84.5, -16), (17, 128, 17), vox); fh = head_field(Gh, p); fw = hair_field(Gh, p); fh = smin(fh, fw, 0.5)   # hair and head are one closed shell
    from scipy.ndimage import map_coordinates
    hair_mask = lambda P: map_coordinates(fw, ((P - Gh.lo) / Gh.vox).T, order=1, mode='nearest') < 0.35
    Vh, Fh = solid_mesh(Gh, fh); del fh
    print('head solid', len(Fh), 'tris'); ear_c = [((s * 12.5, 99.5, -1.6), 1.5, 4.0, 9.0) for s in (1, -1)]
    Vh, Fh = reduce_mesh(Vh, Fh, p['quality']['head_tris'], warps=ear_c, centres=[np.array([0, 104.0, 0])] )
    Gm = Grid((15, 36, -9), (26, 56, 7), p['quality']['hand_voxel_cm']); hands = []
    for s in (1, -1):
        Gl = Grid((15, 36, -9), (26, 56, 7), p['quality']['hand_voxel_cm']); fl = hand_field(Gl, p, (19.1, 52.0, -1.2)); V, F = solid_mesh(Gl, fl, smooth=6, sigma=0.7)
        V, F = reduce_mesh(V, F, p['quality']['hand_tris'], relax_rounds=2, centres=[np.array([19.2, 44.0, -1.0])]); V[:, 0] *= 1; hands.append((V, F))
    # right hand = exact mirror of the left
    Vr = hands[0][0] * np.array([-1, 1, 1.0]); Fr = hands[0][1][:, [0, 2, 1]]; hands[1] = (Vr, Fr)
    feet = []
    if base_mode:
        Gf = Grid((1.0, -0.6, -6.5), (14.5, 16.5, 14.5), p['quality']['hand_voxel_cm'] * 1.2); V, F = solid_mesh(Gf, foot_field(Gf, p), smooth=6, sigma=0.7); V, F = reduce_mesh(V, F, p['quality'].get('foot_tris', 700), relax_rounds=2, centres=[np.array([8.0, 2.0, 5.0])])
        feet = [(V, F), (V * np.array([-1, 1, 1.0]), F[:, [0, 2, 1]])]
    print('tris: head+hair', len(Fh), 'hands', len(hands[0][1]), 'feet', len(feet[0][1]) if feet else 0)
    # skin mesh = head + both hands; hair separate layer
    Vs, Fs = Vh, Fh
    for Vx, Fx in [hands[0], hands[1]] + feet: Fs = np.vstack([Fs, Fx + len(Vs)]); Vs = np.vstack([Vs, Vx])
    blocks = []; atlas = oat.copy(); x_ = 0
    for name, V, F, kind, res, layer in (('skin_sdf', Vs, Fs, 'skin', p['quality']['skin_atlas'], 'body'),):
        tree, col = surface_samples(V, F, colour_fn(p, kind, hair_mask)); Pb, Ib, vm, uvb, img, cov = R.unwrap_bake(V, F, tree, col, res, pad=4, cost=0.6)
        Pb = V[vm]; Nb = R.vertex_normals(V, vm[Ib])[vm]; atlas[y0:y0 + res, x_:x_ + res] = img
        uvf = np.stack([(uvb[:, 0] * res + x_) / 2048, (y0 + uvb[:, 1] * res) / 2048], 1)
        wj = sdf_weights(Pb) if kind == 'skin' else [[['head', 1.0]] for _ in Pb]
        ox['parts'].append(dict(name=name, layer=layer, pos=(Pb / 100.0).ravel().round(6).tolist(), nrm=Nb.ravel().round(4).tolist(), uv=uvf.ravel().round(6).tolist(), idx=Ib.ravel().tolist(), wj=wj)); x_ += res
    assert x_ <= 1290, 'atlas blocks overlap the colour swatch'
    cap_open_bottoms(ox['parts'], {'leg_l', 'leg_r', 'sock_l', 'sock_r'})
    ox['id'] = p['id']; json.dump(ox, open(os.path.join(a.out, 'export.json'), 'w')); cv2.imwrite(os.path.join(a.out, 'atlas.png'), atlas[:, :, ::-1])
    r = subprocess.run(['node', os.path.join(ROOT, 'lifeucate', 'bake_parts.mjs'), os.path.join(a.out, 'export.json'), os.path.join(a.out, 'atlas.png'), a.out, p['id']], capture_output=True, text=True, cwd=os.path.join(ROOT, 'lifeucate'))
    print(r.stdout.strip(), r.stderr.strip()[-300:]); tot = sum(len(q['idx']) // 3 for q in ox['parts']); print('total tris', tot)
    for q in ox['parts']: print('  ', q['name'], q['layer'], len(q['idx']) // 3)
    if base_mode: print('base body: close-up gate not run (it checks the dressed build: shoes, outfit seams)'); sys.exit(0)
    if not a.no_gate: sys.exit(subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'charkit', 'closeup_gate.py'), os.path.join(a.out, p['id'] + '.glb'), '--name', p['id'], '--out', os.path.join(a.out, 'gate')]).returncode)


if __name__ == '__main__':
    main()
