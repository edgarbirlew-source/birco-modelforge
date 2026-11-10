"""Smooth parametric shoe ("last") fitted to the photo outlines.

Why: the carved visual hull scores well on outlines but looks like a lumpy box (each slightly-off camera chops a facet).
A shoe is a smooth loft, so the surface here is a loft of cross-sections along the length, with per-station
parameters, and it is fitted to the same masks with the same cameras (then cameras are re-solved, alternating).

Frame (built from the carved hull, no hand input): x = hull's long axis (heel -> toe, heel = the end nearer the foot
opening), z = up (toward the opening), y = z x x. Stations i = 0..K-1 along x.
Per station: lateral half-width wl, medial half-width wm, bottom height zb, top height zt.
Cross-section: superellipse, flat at the bottom (exponent NB) and rounder on top (NT).
Heel block: a separate extrusion of the rear outline from the floor up to the body's bottom at the heel.
"""
import json, os, sys, time, cv2, numpy as np, trimesh
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shoefit as sf

K = 18; NSEC = 28
NB, NT = 6.0, 2.4
XS = np.linspace(0, 1, K)


def frame_from_hull(hull, opening_pts):
    """z = the scene's up (the box lid the shoe stands on, as the solved cameras define it), x = the hull's long axis
    in the horizontal plane, heel at low x (the end nearer the foot opening)."""
    v = hull.vertices; mu = v.mean(0); z = np.array([0, 0, 1.0])
    w, U = np.linalg.eigh(np.cov((v[:, :2] - mu[:2]).T)); x = np.r_[U[:, 1], 0]
    if (opening_pts.mean(0) - mu) @ x > 0: x = -x
    y = np.cross(z, x)
    # level the shoe on its own sole: the solved cameras fix "up" only to within ~10 deg (the whole scene can tip
    # together), so pitch the frame until the heel's lowest point and the ball's lowest point sit at the same height
    p = (v - mu) @ np.stack([x, y, z]).T; t = (p[:, 0] - p[:, 0].min()) / np.ptp(p[:, 0])
    h = p[t < 0.2][np.argmin(p[t < 0.2][:, 2])]; b = p[(t > 0.6) & (t < 0.85)]; b = b[np.argmin(b[:, 2])]
    a = np.arctan2(b[2] - h[2], b[0] - h[0]); x, z = np.cos(a) * x + np.sin(a) * z, -np.sin(a) * x + np.cos(a) * z
    Rf = np.stack([x, y, z])
    p = (v - mu) @ Rf.T
    org = mu + Rf.T @ np.array([p[:, 0].min(), 0.5 * (p[:, 1].min() + p[:, 1].max()), p[:, 2].min()])
    return Rf, org, p[:, 0].max() - p[:, 0].min()


def init_params(hull, Rf, org, L):
    p = (hull.vertices - org) @ Rf.T; t = p[:, 0] / L
    P = np.zeros((K, 4))
    for i, x in enumerate(XS):
        s = np.abs(t - x) < 0.5 / (K - 1) + 0.01
        q = p[s] if s.sum() > 10 else p[np.argsort(np.abs(t - x))[:30]]
        P[i] = [max(q[:, 1].max(), 3), max(-q[:, 1].min(), 3), q[:, 2].min(), q[:, 2].max()]
    yc = (P[:, 0] - P[:, 1]) / 2                            # keep the shape centred on its own axis per station
    return P


def loft(P, L, Rf, org, heel_frac=0.25):
    """Mesh in carve coordinates. P[i] = (wl, wm, zb, zt)."""
    th = np.linspace(0, 2 * np.pi, NSEC, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    rings = []
    for i, x in enumerate(XS):
        wl, wm, zb, zt = P[i]; zt = max(zt, zb + 2)
        y = np.where(c >= 0, wl, wm) * np.sign(c) * np.abs(c) ** (2 / np.where(s < 0, NB, NT))
        zc = zb + 0.35 * (zt - zb)                          # the widest point sits low (the sole edge / welt)
        z = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
        rings.append(np.stack([np.full(NSEC, x * L), y, z], -1))
    R = np.array(rings)
    # pinch the two ends a little so the toe and heel are rounded, not cut flat
    for e, k in ((0, 0.75), (K - 1, 0.6)):
        cen = R[e].mean(0); R[e] = cen + (R[e] - cen) * k
    V = R.reshape(-1, 3); F = []
    for i in range(K - 1):
        for j in range(NSEC):
            a = i * NSEC + j; b = i * NSEC + (j + 1) % NSEC; cc = a + NSEC; d = b + NSEC; F += [(a, b, d), (a, d, cc)]
    caps = len(V); V = np.vstack([V, R[0].mean(0), R[-1].mean(0)])
    for j in range(NSEC):
        F.append((caps, (j + 1) % NSEC, j)); F.append((caps + 1, (K - 1) * NSEC + j, (K - 1) * NSEC + (j + 1) % NSEC))
    # heel block: rear stations' bottom outline extruded down to the floor (z = 0)
    nh = max(2, int(round(heel_frac * (K - 1))) + 1)
    bot = []
    for i in range(nh):
        ring = R[i]; lowmask = ring[:, 2] <= np.percentile(ring[:, 2], 40)
        bot.append(ring[lowmask][[np.argmin(ring[lowmask][:, 1]), np.argmax(ring[lowmask][:, 1])]])
    bot = np.array(bot)                                     # (nh, 2, 3): medial / lateral bottom corners
    outline = np.vstack([bot[:, 0], bot[::-1, 1]])
    top = outline.copy(); flo = outline.copy(); flo[:, 2] = 0.0
    hb = len(V); m = len(outline); V = np.vstack([V, top, flo]);
    for j in range(m):
        a = hb + j; b = hb + (j + 1) % m; F += [(a, b, b + m), (a, b + m, a + m)]
    fc = len(V); V = np.vstack([V, flo.mean(0)])
    for j in range(m): F.append((fc, hb + m + (j + 1) % m, hb + m + j))
    V = org + V @ Rf
    return V, np.array(F)


def err_all(phs, cams, V, F, centre):
    return float(np.mean([sf.err(p, cams[p.name], V, F, centre) for p in phs]))


def fit_shape(phs, cams, P0, L, Rf, org, centre, iters=3000, lam=float(os.environ.get('LAM', 0.08))):
    sc = np.array([3.0, 3.0, 3.0, 3.0])
    def fn(z):
        P = P0 + z.reshape(K, 4) * sc
        if (P[:, :2] < 2).any() or (P[:, 3] - P[:, 2] < 4).any(): return 1e3
        V, F = loft(P, L, Rf, org)
        e = err_all(phs, cams, V, F, centre)
        return e + lam * np.abs(np.diff(P, 2, axis=0)).sum() / K
    r = minimize(fn, np.zeros(K * 4), method='Powell', options=dict(maxfev=iters, xtol=1e-3, ftol=1e-6))
    return P0 + r.x.reshape(K, 4) * sc, r.fun


def main():
    import build as bld
    t0 = time.time()
    rep = json.load(open(f'{HERE}/work/fit/fit.json')); cams = rep['cams']; centre = np.array(rep['centre'])
    hull = trimesh.load(f'{HERE}/work/fit/hull.ply')
    Po, _ = bld.hit(hull, cams[bld.OPENING[0]], centre, bld.OPENING[1]); Po = Po[~np.isnan(Po).any(1)]
    Rf, org, L = frame_from_hull(hull, Po)
    P = init_params(hull, Rf, org, L)
    if os.environ.get('WARM_LAST'):
        w = json.load(open(os.environ['WARM_LAST'])); P = np.array(w['P']); Rf = np.array(w['Rf']); org = np.array(w['org']); L = w['L']; cams = w['cams']
    phs = {n: sf.Photo(n) for n in sf.PHOTOS}; fit = [phs[n] for n in sf.FIT]
    V, F = loft(P, L, Rf, org); print('init err', round(err_all(fit, cams, V, F, centre), 2), flush=True)
    for it in range(int(os.environ.get('ROUNDS', 3))):
        P, e = fit_shape(fit, cams, P, L, Rf, org, centre)
        V, F = loft(P, L, Rf, org)
        for n in sf.FIT: cams[n], _ = sf.fit_cam(phs[n], cams[n], V, F, centre, iters=400)
        print(f'round {it}: shape {e:.2f} after cams {err_all(fit, cams, V, F, centre):.2f} {time.time() - t0:.0f}s', flush=True)
        json.dump(dict(P=P.tolist(), Rf=Rf.tolist(), org=org.tolist(), L=float(L), cams=cams), open(f'{HERE}/work/fit/last_tmp.json', 'w'), default=float)
    for n in sf.HOLDOUT:
        best = (cams[n], sf.err(phs[n], cams[n], V, F, centre))
        for el in (20, 35, 50):
            c = dict(cams[n]); c['el'] = el
            c2, e = sf.fit_cam(phs[n], c, V, F, centre, iters=600)
            if e < best[1]: best = (c2, e)
        cams[n], _ = sf.fit_cam(phs[n], best[0], V, F, centre, iters=1500)
    out = dict(P=P.tolist(), Rf=Rf.tolist(), org=org.tolist(), L=float(L), K=K, NB=NB, NT=NT, centre=centre.tolist(), cams=cams,
               fit_photos=sf.FIT, holdout_photos=sf.HOLDOUT, L_assumed_mm=sf.L_ASSUMED, size_status='NOT MEASURED (no scale object)', per_photo={})
    os.makedirs(f'{HERE}/work/last', exist_ok=True)
    for n in sf.PHOTOS:
        d, sil = sf.err(phs[n], cams[n], V, F, centre, details=True)
        d['role'] = 'holdout (shape frozen, camera solved only)' if n in sf.HOLDOUT else 'fit'
        out['per_photo'][n] = d; cv2.imwrite(f'{HERE}/work/last/{n}_sil.png', sil * 255); print(n, d, flush=True)
    json.dump(out, open(f'{HERE}/work/last/last.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
