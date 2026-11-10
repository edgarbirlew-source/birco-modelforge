"""Fit the lathe profile + per-photo cameras to the bucket silhouettes.

Only the body below the rim's widest row is compared (above it the photos show candy and the strap handle,
which are not the bucket's outline). Holdout: t4 is never used for the profile; its camera alone is solved
with the frozen profile, then scored.
"""
import json, os, sys, time, cv2, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util as _iu
_spec = _iu.spec_from_file_location('mug_fit', os.path.join(HERE, '..', 'mug_wifey', 'fit.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'mug_wifey')); ft = _iu.module_from_spec(_spec); _spec.loader.exec_module(ft); sys.path.pop(0)
import cupmodel as cm

ft.W, ft.Hh = 1000, 750
FIT = ['t1_face_front', 't2_eye_side', 't3_back', 't5_face_left']
HOLDOUT = ['t4_back_low']
EL0 = {'t1_face_front': 28, 't2_eye_side': 25, 't3_back': 30, 't4_back_low': 12, 't5_face_left': 12}
CAM = ['el', 'd', 'roll', 'f', 'tx', 'tz']


class P:
    def __init__(s, n):
        s.name = n; s.mask = (cv2.imread(f'{HERE}/work/masks/{n}.png', 0) > 0).astype(np.uint8)
        # fixed cut just below the rim lip, taken from the PHOTO mask so the model can't move it
        s.rim = rim_row(s.mask); s.cut = s.rim + 3; s.rim_w = _run(s.mask[s.rim])
        s.sag = foot_sag(s.mask, s.cut)


def body_mesh(r):
    V, F = cm.lathe(r, nt=64)
    Vr, Fr = cm.top_rim(r)
    return np.concatenate([V, Vr]), np.concatenate([F, Fr + len(V)])


def _run(row):
    r = np.concatenate([[0], row.astype(np.int8), [0]]); d = np.diff(r); a = np.nonzero(d == 1)[0]; b = np.nonzero(d == -1)[0]
    return int((b - a).max()) if len(a) else 0


def rim_row(sil):
    """Rim lip row: the LOWEST row whose longest solid run is within 1% of the widest in the upper 60%.
    The strap handle drops straight down onto the lugs, so on some views (t3) many rows above the rim are as wide
    as the rim itself; the lowest of that plateau is the rim lip. Same rule for photo and model silhouettes."""
    ys = np.nonzero(sil.any(1))[0]
    if len(ys) == 0: return 0
    top, bot = ys[0], ys[-1]
    L = np.array([_run(sil[y]) for y in range(top, top + max(2, int(0.6 * (bot - top))))])
    return int(top + np.nonzero(L >= 0.99 * L.max())[0][-1])


def cut_row(sil):
    ys = np.nonzero(sil.any(1))[0]
    if len(ys) == 0: return 0
    top, bot = ys[0], ys[-1]
    w = sil.sum(1)[top: top + max(2, int(0.3 * (bot - top)))]
    return top + int(np.argmax(w))


def foot_sag(sil, cut):
    """Foot-bottom ellipse: (sag below the widest foot row, half-width). sag/half-width ~ sin(elevation):
    this is what pins the camera elevation (otherwise elevation trades off against the profile's proportions).
    Foot = rows below the neck (narrowest row in the lower 45% between the rim cut and the bottom)."""
    ys = np.nonzero(sil[cut:].any(1))[0]
    if len(ys) < 10: return 0.0, 1.0
    bot = cut + ys[-1]
    w = np.array([(np.nonzero(r)[0][-1] - np.nonzero(r)[0][0]) if r.any() else 0 for r in sil[cut:bot + 1]])
    lo, hi = int(0.55 * len(w)), int(0.86 * len(w)); neck = lo + int(np.argmin(w[lo:hi]))
    k = neck + int(np.argmax(w[neck:]))
    return float(len(w) - 1 - k), w[k] / 2.0


def sil_of(cam, V, F):
    return ft.raster(ft.project(cam, V), F)


def err(ph, cam, V, F, details=False):
    sil = sil_of(cam, V, F); y = ph.cut
    a, b = sil[y:], ph.mask[y:]
    xor = float((a ^ b).sum()); union = float((a | b).sum()) + 1e-9
    per = 2.0 * (b.sum(1) > 0).sum() + 1e-9          # two outline sides per row
    sr, wr = foot_sag(sil, ph.cut); sm, wm = ph.sag
    sag_err = abs(sr / max(wr, 1) - sm / max(wm, 1)) * wm      # px at the photo's foot scale
    # rim row: the model's widest row near the top (its rim lip) must land on the photo's rim row; without this
    # the part of the model above the cut is unconstrained and the bucket grows taller than the photo shows
    mr = rim_row(sil); rim_err = abs(mr - ph.rim) + abs(_run(sil[mr]) - ph.rim_w) / 2   # lip height + lip width
    if details:
        return dict(iou_below_rim=round(float((a & b).sum()) / union, 4), outline_err_px_1000w=round(xor / per, 2),
                    foot_sag_px_model=round(sr, 1), foot_sag_px_photo=round(sm, 1), rim_row_model=int(mr),
                    rim_row_photo=int(ph.rim), rim_width_px_model=_run(sil[mr]), rim_width_px_photo=int(ph.rim_w), cut_row=int(y)), sil
    return xor / per + 2.0 * sag_err + 0.5 * rim_err


def fit_cam(ph, cam, V, F, iters=800):
    x0 = np.array([cam[k] for k in CAM]); sc = np.array([dict(el=3, d=40, roll=2, f=40, tx=6, tz=6.0)[k] for k in CAM])
    def fn(z):
        c = dict(cam); c.update(zip(CAM, x0 + z * sc))
        if not (350 < c['f'] < 1300 and 0 < c['el'] < 80 and c['d'] > 150): return 1e3
        return err(ph, c, V, F)
    r = minimize(fn, np.zeros(len(CAM)), method='Powell', options=dict(maxfev=iters, xtol=1e-3, ftol=1e-5))
    c = dict(cam); c.update(zip(CAM, x0 + r.x * sc)); return c, r.fun


def fit_profile(phs, cams, r0, iters=2500, lam=0.4):
    def fn(z):
        r = r0 + z * 0.01
        if (r < 0.05).any(): return 1e3
        V, F = body_mesh(r)
        e = sum(err(p, cams[p.name], V, F) for p in phs) / len(phs)
        return e + lam * np.abs(np.diff(r * 100, 2)).sum() / len(r)       # L1 curvature: allows the neck crease
    res = minimize(fn, np.zeros(len(r0)), method='Powell', options=dict(maxfev=iters, xtol=1e-3, ftol=1e-6))
    return r0 + res.x * 0.01, res.fun


def init_cam(ph, n):
    ys, xs = np.nonzero(ph.mask); f = 664.0
    hpx = ys.max() - ys.min()
    d = f * cm.H_ASSUMED * 1.25 / hpx
    cam = dict(az=-90.0, el=EL0[n], d=d, roll=0.0, f=f, tx=0.0, ty=0.0, tz=cm.H_ASSUMED * 0.5, qx=0, qy=0)
    # shift target so the body centre lands on the mask centre (coarse)
    cx = (xs.min() + xs.max()) / 2 - ft.W / 2
    cam['tx'] = -cx * d / f
    return cam


def main():
    phs = {n: P(n) for n in FIT + HOLDOUT}
    r = cm.default_profile(); V, F = body_mesh(r); cams = {}; t0 = time.time(); rounds = 4
    warm = os.environ.get('WARM')            # warm start from an earlier fit.json (profile + cameras)
    if warm:
        w = json.load(open(warm)); r = np.array(w['profile_frac']); V, F = body_mesh(r)
        cams = {n: w['cams'][n] for n in FIT}; rounds = int(os.environ.get('ROUNDS', 2))
    for n in ([] if warm else FIT):
        best = None
        for del_ in (-10, 0, 10):
            c = init_cam(phs[n], n); c['el'] += del_
            c, e = fit_cam(phs[n], c, V, F, iters=600)
            if best is None or e < best[1]: best = (c, e)
        cams[n] = best[0]; print('init', n, round(best[1], 2), 'el %.0f' % cams[n]['el'], flush=True)
    for it in range(rounds):
        r, e = fit_profile([phs[n] for n in FIT], cams, r, iters=2500)
        V, F = body_mesh(r)
        for n in FIT: cams[n], _ = fit_cam(phs[n], cams[n], V, F, iters=700)
        print(f'round {it}: {e:.3f} {time.time() - t0:.0f}s', flush=True)
    for n in HOLDOUT:
        best = None
        for del_ in (-10, 0, 10, 20):
            c = init_cam(phs[n], n); c['el'] += del_
            c, e = fit_cam(phs[n], c, V, F, iters=700)
            if best is None or e < best[1]: best = (c, e)
        cams[n], _ = fit_cam(phs[n], best[0], V, F, iters=1500)
    rep = dict(profile_frac=[round(float(x), 4) for x in r], H_assumed_mm=cm.H_ASSUMED, size_status='NOT MEASURED (no scale object in photos)',
               fit_photos=FIT, holdout_photos=HOLDOUT, cams=cams, per_photo={})
    os.makedirs(f'{HERE}/work/fit', exist_ok=True)
    for n in FIT + HOLDOUT:
        d, sil = err(phs[n], cams[n], V, F, details=True)
        d['role'] = 'holdout (profile frozen, camera solved only)' if n in HOLDOUT else 'fit'
        rep['per_photo'][n] = d; cv2.imwrite(f'{HERE}/work/fit/{n}_sil.png', sil * 255); print(n, d, flush=True)
    json.dump(rep, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
