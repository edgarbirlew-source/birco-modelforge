"""Model-based camera solving from vehicle-specific observations only.

Generic feature SfM fails on this set (see cameras.py report): with the background masked out, a glossy, mirror-
symmetric car gives too few cross-view matches, and RANSAC accepts left/right look-alike matches (the '6' roundel
and Gulf badge exist on both flanks). So each camera is solved against the accepted vehicle dimensions instead:

  observations  wheel centres from the trained wheel detector (identity from the photo position), and the subject
                vehicle's mask outline (extremes and silhouette)
  model         wheel hubs at +-WB/2, +-(track/2 + hub offset), height r; body envelope from the accepted L, W, H
  unknowns      yaw, pitch, roll, camera distance, focal length, image-plane offset (7)
  solver        robust least squares (soft-L1) over all wheel-identity hypotheses; best hypothesis kept, the margin to
                the second best is recorded as identity confidence

Reported per photo: wheel-centre reprojection error (px and % of image width), silhouette IoU after refinement,
outliers, and a confidence grade. Feature correspondences from cameras.py are then checked against these poses
(epipolar residual); those that fail are rejected as outliers.
"""
import itertools
import numpy as np, cv2
from scipy.optimize import least_squares

IN = 0.0254
# expected visible wheels, image-x order hypotheses per position (vehicle frame: x forward, y left, z up)
WHEEL_ORDER = {'01': ['FR', 'FL'], '02': ['FL', 'RL'], '03': ['FL', 'RL'], '04': ['FL', 'RL'], '05': ['RL', 'RR'],
               '06': ['RR', 'FR'], '07': ['RR', 'FR'], '08': ['RR', 'FR']}
YAW0 = {'01': 0, '02': 45, '03': 90, '04': 135, '05': 180, '06': -135, '07': -90, '08': -45}   # camera azimuth (deg) about +z from +x


def wheel_points(dims):
    wb, tr, r = dims['wheelbase_m'], dims['track_m'], dims['wheel_center_height_m']; off = dims.get('hub_offset_m', 0.07)
    y = tr / 2 + off
    return {'FL': [wb / 2, y, r], 'FR': [wb / 2, -y, r], 'RL': [-wb / 2, y, r], 'RR': [-wb / 2, -y, r]}


def envelope(dims, n=24):
    """Points on a coarse GT40-like envelope (lower body + narrower cabin), used only to fit the outline extremes."""
    L, W, H, gc = dims['length_m'], dims['width_m'], dims['height_m'], 0.10
    xs = np.linspace(-L / 2, L / 2, n); pts = []
    for x in xs:
        t = abs(x) / (L / 2)
        top = gc + (H - gc) * (0.68 + 0.32 * max(0.0, 1 - (x / (0.33 * L)) ** 2))   # cabin hump mid-car
        top = min(top, H); halfw = W / 2 * (1 - 0.18 * t ** 4)
        for y in (-halfw, halfw):
            pts += [[x, y, gc], [x, y, top * (0.75 if abs(y) == halfw else 1)]]
        pts += [[x, 0, top]]
    for k in wheel_points(dims).values():
        for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
            pts.append([k[0] + dims['wheel_center_height_m'] * np.cos(a), k[1], k[2] + dims['wheel_center_height_m'] * np.sin(a)])
    return np.array(pts)


def camera(params, size):
    yaw, pitch, roll, dist, f, ox, oy = params; w, h = size
    a, p = np.radians(yaw), np.radians(pitch)
    C = np.array([dist * np.cos(p) * np.cos(a), dist * np.cos(p) * np.sin(a), 0.45 + dist * np.sin(p)])
    target = np.array([0, 0, 0.45]); fwd = target - C; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    cr, sr = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    right, up = cr * right + sr * up, -sr * right + cr * up
    R = np.stack([right, -up, fwd]); t = -R @ C
    K = np.array([[f, 0, w / 2 + ox], [0, f, h / 2 + oy], [0, 0, 1]])
    return K, R, t, C


def project(P, K, R, t):
    X = (R @ np.asarray(P).T).T + t; z = X[:, 2:3]
    return (K @ (X / np.maximum(z, 1e-6)).T).T[:, :2], z[:, 0]


def outline_extremes(mask):
    ys, xs = np.nonzero(mask); return np.array([xs.min(), xs.max(), ys.min(), ys.max()], float)


def solve(pos, wheels, mask, dims, size):
    w, h = size; obs = [wh['center'] for wh in wheels if wh['accepted']]
    ext = outline_extremes(mask); env = envelope(dims); W3 = wheel_points(dims)
    order = WHEEL_ORDER[pos]
    from .slots import BY_ID
    names = BY_ID[pos][3]                      # only wheels that can be visible from this position
    hyps = [order[:len(obs)]] + [list(p) for p in itertools.permutations(names, len(obs)) if list(p) != order[:len(obs)]] if obs else [[]]
    best = []
    for hyp in hyps[:13]:
        hyp = hyp[:len(obs)]
        P3 = np.array([W3[k] for k in hyp]) if hyp else np.zeros((0, 3)); O2 = np.array(obs[:len(hyp)])
        def res(p):
            K, R, t, _ = camera(p, size)
            r = []
            if len(P3): r += list(((project(P3, K, R, t)[0] - O2) / w).ravel() * 3.0)
            e, _ = project(env, K, R, t)
            r += list((np.array([e[:, 0].min(), e[:, 0].max(), e[:, 1].min(), e[:, 1].max()]) - ext) / w)
            r += [(p[2]) / 30.0]                                  # weak prior: roll ~ 0
            r += [(p[0] - YAW0[pos] + 180) % 360 - 180]           # weak prior to the nominal azimuth (deg/ large)
            r[-1] /= 400.0
            return np.array(r)
        cands = []
        for dyaw in (-25, 0, 25):
            for f0 in (0.9, 1.4, 2.2):
                x0 = [YAW0[pos] + dyaw, 12, 0, 7.0 * f0 / 1.4 + 2, f0 * w, 0, 0]
                try:
                    s = least_squares(res, x0, loss='soft_l1', f_scale=0.01, bounds=([-400, -5, -20, 4, 0.5 * w, -w / 3, -h / 3], [400, 60, 20, 40, 8 * w, w / 3, h / 3]))
                    cands.append(s)
                except Exception: pass
        s = min(cands, key=lambda s: s.cost); best.append((s.cost, hyp, s))
    best.sort(key=lambda b: b[0]); cost, hyp, s = best[0]
    K, R, t, C = camera(s.x, size)
    wh_err = []
    if hyp:
        pr = project(np.array([W3[k] for k in hyp]), K, R, t)[0]; wh_err = list(np.linalg.norm(pr - np.array(obs[:len(hyp)]), axis=1))
    e, _ = project(env, K, R, t); ext_err = np.abs(np.array([e[:, 0].min(), e[:, 0].max(), e[:, 1].min(), e[:, 1].max()]) - ext)
    margin = (best[1][0] / max(cost, 1e-9)) if len(best) > 1 else None
    return {'params': [float(v) for v in s.x], 'K': K, 'R': R, 't': t, 'C': C, 'wheel_identity': hyp,
            'identity_cost_ratio_second_best': None if margin is None else float(margin),
            'wheel_reproj_px': [float(v) for v in wh_err], 'outline_extreme_err_px': [float(v) for v in ext_err], 'cost': float(cost)}


def refine_with_hull(sol, mask, occ_points, size, wheel_obs=None, wheel_3d=None, w_wheel=0.5):
    """Refine pose: maximise silhouette IoU of the projected hull while keeping the detected wheel centres on the model
    wheel hubs (the wheels carry the metric scale; silhouettes alone cannot fix distance vs. focal length)."""
    from scipy.optimize import minimize
    w, h = size; small = cv2.resize(mask.astype(np.uint8), (w // 4, h // 4), interpolation=cv2.INTER_NEAREST) > 0
    def iou(p):
        K, R, t, _ = camera(p, size); uv, z = project(occ_points, K, R, t); uv = (uv / 4).astype(int)
        ok = (z > 0) & (uv[:, 0] >= 0) & (uv[:, 0] < w // 4) & (uv[:, 1] >= 0) & (uv[:, 1] < h // 4)
        img = np.zeros_like(small); img[uv[ok, 1], uv[ok, 0]] = True
        img = cv2.dilate(img.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        return (img & small).sum() / max(1, (img | small).sum())
    def wcost(p):
        if wheel_obs is None or not len(wheel_obs): return 0.0
        K, R, t, _ = camera(p, size); pr = project(wheel_3d, K, R, t)[0]
        return float(np.mean(np.linalg.norm(pr - wheel_obs, axis=1))) / (0.02 * w)
    obj = lambda p: (1 - iou(p)) + w_wheel * wcost(p) * 0.1
    p0 = np.array(sol['params']); i0 = iou(p0)
    lo = np.array([-400, -5, -20, 4, 0.5 * w, -w / 3, -h / 3]); hi = np.array([400, 60, 20, 40, 8 * w, w / 3, h / 3])
    obj0 = obj; obj = lambda p: obj0(np.clip(p, lo, hi)) + 10 * float(np.sum(np.maximum(0, lo - p) + np.maximum(0, p - hi)))
    r = minimize(obj, p0, method='Nelder-Mead', options={'maxiter': 300, 'xatol': 1e-3, 'fatol': 1e-4,
                 'initial_simplex': np.vstack([p0] + [p0 + np.eye(7)[i] * d for i, d in enumerate([3, 2, 1, 0.3, 0.05 * w, 10, 10])])})
    x = np.clip(r.x, lo, hi); return x, i0, iou(x)
