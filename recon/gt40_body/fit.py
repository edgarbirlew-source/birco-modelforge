"""Fit the curve body's profile control values to the silhouette target in all 12 solved photo cameras.

Target (gate): the AI/photo shell from the 8-angle run, scaled to the accepted spec (shell.to_spec), rendered through
each photo's solved camera. The photo masks themselves are reported alongside, for information.
Optimised: the control values of zb, hw, zs, zf, zc, gw at the 12 knots, plus the overhang split. Hard spec
constraints are applied after every step (length = 164.5 exactly; max half-width = 35.0; roof top = 40.5).
"""
import json, time
import numpy as np, trimesh
from scipy.optimize import minimize
from . import body as B, sil, wheels

KEYS = ['zb', 'hw', 'zs', 'zc', 'gw']
# zf (beltline / fender crown) is NOT fitted: silhouettes cannot tell a high beltline from a tall greenhouse, and an
# unconstrained fit raised the beltline to 34 in at the doors (photo: 30-30.5 in). It is fixed to the photo-grid
# reading of 03b (doors, cowl) and the first fit's values at the fenders/nose/tail, where the outline does define it.


def pack(prof, split):
    return np.r_[np.concatenate([prof[k] for k in KEYS]), split]


def unpack(x, base):
    n = len(B.XK); prof = {k: np.array(v, float) for k, v in base.items()}
    for i, k in enumerate(KEYS): prof[k] = np.array(x[i * n:(i + 1) * n])
    return prof, float(x[-1])


def make_body(prof, split, dx=1.0):
    """Apply hard spec constraints and return a Body. split = front overhang fraction of (L - WB)."""
    prof = {k: np.array(v, float) for k, v in prof.items()}
    oh = B.L - B.WB; x_nose = B.WB / 2 + split * oh; x_tail = x_nose - B.L
    prof['hw'] = np.minimum(prof['hw'], B.W / 2); prof['zb'] = np.maximum(prof['zb'], 4.3)
    prof['hw'] *= (B.W / 2) / prof['hw'].max()
    b = B.Body(prof, x_tail, x_nose, n_half=121, dx=dx)
    # roof top exactly H: shift the zc knots near the roof peak
    m = b.grid_mesh(100, 48); top = m.vertices[:, 2].max()
    if abs(top - B.H) > 1e-3:
        prof['zc'] = prof['zc'] + (B.H - top) * np.clip((prof['zc'] - 30) / 10, 0, 1)
        b = B.Body(prof, x_tail, x_nose, n_half=121, dx=dx)
    return b, prof


_WHEELS = None


def wheels_m():
    global _WHEELS
    if _WHEELS is None:
        _WHEELS = trimesh.util.concatenate([wheels.wheel_mesh(sp, 48)[0] for sp in wheels.specs().values()])
        _WHEELS.vertices = _WHEELS.vertices * sil.M
    return _WHEELS


def body_m(b, ns=120, nu=56):
    m = b.grid_mesh(ns, nu); m.vertices = m.vertices * sil.M; return m


def score(b, views, targets, scale, wheel_sils=None):
    m = body_m(b); out = []
    for i, (v, t) in enumerate(zip(views, targets)):
        s = sil.raster(m, v, scale)
        s |= wheel_sils[i] if wheel_sils is not None else sil.raster(wheels_m(), v, scale)
        out.append(sil.iou(s, t))
    return np.array(out)


Z_CLIP = 4.0   # inches: the shell fills the space under the car to the ground (carving cannot see under it), so the
               # silhouette comparison ignores everything below the sill line (z < 4 in) on both target and model


def clip(m_m, z_in=Z_CLIP):
    return m_m.slice_plane([0, 0, z_in * sil.M], [0, 0, 1], cap=True)


def run(views, shell_spec_m, iters=40, scale=0.3, log=None, x0=None, base=None):
    from scipy.optimize import least_squares
    tgt = [sil.raster(clip(shell_spec_m), v, scale) for v in views]
    wsil = [sil.raster(clip(wheels_m()), v, scale) for v in views]
    import cv2
    def edt(img):
        e = np.zeros(img.shape, np.uint8); c, _ = cv2.findContours(img.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(e, c, -1, 1, 1); return cv2.distanceTransform(1 - e, cv2.DIST_L2, 5)
    tdt = [edt(t) for t in tgt]; tpts = [sil.contour_pts(t, 160) for t in tgt]
    size = [max(np.ptp(np.nonzero(t)[1]), np.ptp(np.nonzero(t)[0])) for t in tgt]
    base = base or {k: np.array(v, float) for k, v in B.PROFILES.items()}
    x0 = pack(base, 0.53) if x0 is None else x0
    hist = []; t0 = time.time()
    def look(D, p):
        h, w = D.shape; return D[np.clip(p[:, 1].astype(int), 0, h - 1), np.clip(p[:, 0].astype(int), 0, w - 1)]
    def resid(x):
        prof, split = unpack(x, base)
        b, _ = make_body(prof, split); m = clip(body_m(b)); r = []
        for i, v in enumerate(views):
            a = sil.raster(m, v, scale) | wsil[i]
            r.append(look(edt(a), tpts[i]) / size[i] * 100)                 # target outline -> model outline
            r.append(look(tdt[i], sil.contour_pts(a, 160)) / size[i] * 100)  # model outline -> target outline
        r = np.concatenate(r) / np.sqrt(len(r) * 160)
        reg = np.concatenate([np.diff(prof[k], 2) * 0.02 for k in KEYS] + [(prof['zs'] - base['zs']) * 0.01, (prof['gw'] - base['gw']) * 0.01])
        out = np.r_[r, reg]; hist.append(float(np.sum(r ** 2)))
        if log and len(hist) % 100 == 0: log(f'{len(hist)} evals  rms outline dev={np.sqrt(hist[-1]):.3f}%  {time.time() - t0:.0f}s')
        return out
    r = least_squares(resid, x0, diff_step=0.03, x_scale=np.r_[np.full(len(x0) - 1, 1.0), 0.02], max_nfev=iters, method='trf', loss='soft_l1', f_scale=2.0)
    prof, split = unpack(r.x, base); b, prof = make_body(prof, split)
    return b, prof, split, hist
