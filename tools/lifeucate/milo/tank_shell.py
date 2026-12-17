# A tank top made fresh over the torso, for garment.py (TANK_SHELL=1, the default).
# Why: the build's own top was split from one fused scan by texel colour. Its armholes dip into a deep wavy notch down the side, so
# with the arms up the armpit showed torn shirt, skin shards and streaks (Edgar 2026-12-17 17:21Z "Armpits are worse", with
# Workbench shots; reviews r15-r16). Smoothing that edge could not fix the shape. Here the shirt surface is found again by rays
# cast out from the middle of the torso onto the old top and the torso skin (arms left out), and cut by simple smooth shapes: an
# ellipsoid per armhole around the shoulder joint, one for the neckline, and a level hem. The cut runs through the triangles
# (marching triangles), so the edges are smooth curves, not stairs.
import os, numpy as np
from scipy.spatial import cKDTree

def ray_far(O, D, V, F, chunk=256):
    """farthest hit (largest t > 0) of rays O + t*D on triangles V[F]; nan where a ray misses"""
    v0, e1, e2 = V[F[:, 0]], V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
    best = np.full(len(D), np.nan)
    for s in range(0, len(D), chunk):
        d = D[s:s + chunk, None, :]; pv = np.cross(d, e2[None]); det = (e1[None] * pv).sum(-1)
        ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = O[None, None, :] - v0[None]; u = (tv * pv).sum(-1) * inv
        qv = np.cross(tv, e1[None]); w = (d * qv).sum(-1) * inv; t = (e2[None] * qv).sum(-1) * inv
        hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-6)
        t = np.where(hit, t, -1); m = t.max(1); best[s:s + chunk] = np.where(m > 0, m, np.nan)
    return best

def build(src_P, src_T, src_J, src_W, jw, S, env=os.environ):
    """src_*: the surfaces to wrap (old top + torso skin), with their skin weights. Returns P, T, J, W of the new tank top."""
    neck, ua = jw['neck'], {s: jw['upperarm.' + s] for s in 'LR'}
    used = np.unique(src_T); zc = np.median(src_P[used, 2])
    y_hem = float(env.get('TANK_HEM', 'nan'))
    if np.isnan(y_hem): y_hem = np.percentile(src_P[used, 1], 1)
    C = np.array([neck[0], 0.5 * (y_hem + ua['L'][1]), zc])
    NT, NP = int(env.get('TANK_COLS', '72')), int(env.get('TANK_ROWS', '56'))
    th = np.linspace(0, 2 * np.pi, NT, endpoint=False); ph = np.radians(np.linspace(-72, 84, NP))
    TH, PH = np.meshgrid(th, ph)                       # rows = elevation, cols = azimuth (0 = forward, +z)
    D = np.c_[(np.cos(PH) * np.sin(TH)).ravel(), np.sin(PH).ravel(), (np.cos(PH) * np.cos(TH)).ravel()]
    t = ray_far(C, D, src_P, src_T)
    if env.get('TANK_FILL', '0') == '1':   # fill the rays that missed (the armholes) smoothly from their neighbours on the grid
        tg = t.reshape(NP, NT); miss = np.isnan(tg); tg = np.where(miss, np.nanmean(tg), tg)
        for _ in range(400):
            av = 0.25 * (np.roll(tg, 1, 1) + np.roll(tg, -1, 1) + np.r_[tg[:1], tg[:-1]] + np.r_[tg[1:], tg[-1:]])
            tg = np.where(miss, av, tg)
        t = tg.ravel()
    P = C + D * np.nan_to_num(t)[:, None]; valid = ~np.isnan(t)
    # the cut: positive = shirt
    def ell(p, c, r): return np.sqrt((((p - c) / r) ** 2).sum(-1)) - 1
    f = P[:, 1] - y_hem
    AR = np.array([float(x) for x in env.get('TANK_ARM_R', '0.20,0.34,0.27').split(',')]) * S   # lateral, vertical, depth
    for s, sg in (('L', 1), ('R', -1)):
        A = ua[s] + np.array([float(env.get('TANK_ARM_IN', '0.0')) * -sg, -float(env.get('TANK_ARM_DOWN', '0.12')), 0]) * np.array([S, S, S])
        f = np.minimum(f, ell(P, A, AR) * S)
    NC = neck + np.array([0, float(env.get('TANK_NECK_UP', '0.05')), float(env.get('TANK_NECK_FWD', '0.06'))]) * S
    NR = np.array([float(x) for x in env.get('TANK_NECK_R', '0.17,0.2,0.26').split(',')]) * S
    f = np.minimum(f, ell(P, NC, NR) * S)
    f[~valid] = -1
    # grid triangles, then clip at f = 0
    idx = np.arange(NP * NT).reshape(NP, NT); a = idx[:-1]; b = np.roll(idx[:-1], -1, 1); c = idx[1:]; d = np.roll(idx[1:], -1, 1)
    tris = np.r_[np.c_[a.ravel(), b.ravel(), d.ravel()], np.c_[a.ravel(), d.ravel(), c.ravel()]]
    tris = tris[valid[tris].all(1)]
    outP = list(P); emap = {}; outT = []
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in emap:
            s_ = f[i] / (f[i] - f[j]); emap[k] = len(outP); outP.append(P[i] + s_ * (P[j] - P[i]))
        return emap[k]
    for tri in tris:
        pos = f[tri] > 0
        if pos.all(): outT.append(tri); continue
        if not pos.any(): continue
        poly = []
        for e in range(3):
            i, j = tri[e], tri[(e + 1) % 3]
            if f[i] > 0: poly.append(i)
            if (f[i] > 0) != (f[j] > 0): poly.append(cut(i, j))
        for e in range(1, len(poly) - 1): outT.append([poly[0], poly[e], poly[e + 1]])
    outP = np.array(outP); outT = np.array(outT)
    keep = np.unique(outT); remap = -np.ones(len(outP), int); remap[keep] = np.arange(len(keep)); outP = outP[keep]; outT = remap[outT]
    # skin weights from the nearest wrapped point, then smoothed over the shirt so it moves as one cloth
    nn = cKDTree(src_P[used]).query(outP, k=4)
    nJ = int(max(src_J.max(), 0)) + 1; Dw = np.zeros((len(outP), nJ))
    for q in range(4):
        sv = used[nn[1][:, q]]; wq = 1 / np.maximum(nn[0][:, q], 1e-6)
        np.add.at(Dw, (np.repeat(np.arange(len(outP)), 4), src_J[sv].ravel().astype(int)), (src_W[sv] * wq[:, None]).ravel())
    Dw /= Dw.sum(1, keepdims=True)
    import scipy.sparse as sp
    E = np.r_[outT[:, [0, 1]], outT[:, [1, 2]], outT[:, [2, 0]]]
    A_ = sp.coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (len(outP),) * 2).tocsr(); A_.data[:] = 1
    dg = np.asarray(A_.sum(1)).ravel()
    for _ in range(int(env.get('TANK_WSMOOTH', '10'))): Dw = 0.5 * Dw + 0.5 * (A_ @ Dw) / np.maximum(dg, 1)[:, None]
    o4 = np.argsort(-Dw, 1)[:, :4]; w4 = np.take_along_axis(Dw, o4, 1); w4 /= w4.sum(1, keepdims=True)
    # face winding outward (away from the torso axis)
    fn = np.cross(outP[outT[:, 1]] - outP[outT[:, 0]], outP[outT[:, 2]] - outP[outT[:, 0]]); out_dir = outP[outT].mean(1) - C; out_dir[:, 1] *= 0.3
    flip = (fn * out_dir).sum(1) < 0; outT[flip] = outT[flip][:, ::-1]
    return outP, outT.astype(np.uint32), o4.astype(src_J.dtype), w4.astype(np.float32)
