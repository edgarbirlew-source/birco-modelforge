"""Silhouette + quarter fit of the parametric mug to the owner's photos.

Per photo: a pinhole camera (look-at az/el/dist/roll, target, focal) and the quarter's spot on the counter.
Shared: the mug shape vector. Scale comes ONLY from the quarter (US quarter, 24.26 mm, lying on the counter,
same plane as the mug foot) in the photos where it is fully visible.

Holdout: the shape is fit on FIT photos only. For HOLDOUT photos the shape is frozen and only that photo's
camera is solved, then the outline is scored. That is a real independent check of the SHAPE (the camera
has to be solved for any photo, the model has no knowledge of that view).
"""
import json, os, sys, time, cv2, numpy as np
from scipy.optimize import minimize
import mugmodel as mm

HERE = os.path.dirname(os.path.abspath(__file__))
W, Hh = 750, 1000
QUARTER_D = 24.26
FIT = ['p1_front_WIFEY', 'p2_left_rim', 'p3_handle_rear34', 'p4_handle_side']
HOLDOUT = ['p5_blank_side']
# coarse starting azimuths (camera position around the mug, deg; handle=+x, letters=-y). Grid-refined below.
AZ0 = {'p1_front_WIFEY': -90, 'p2_left_rim': -160, 'p3_handle_rear34': -30, 'p4_handle_side': 75, 'p5_blank_side': 165}
CAM_KEYS = ['az', 'el', 'd', 'roll', 'f', 'tx', 'ty', 'tz', 'qx', 'qy']


def look_at(az, el, d, roll, target):
    az, el, roll = np.radians([az, el, roll])
    C = target + d * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    fwd = (target - C) / d
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    # OpenCV camera: x right, y down, z forward
    R = np.stack([right, -up, fwd])
    cr, sr = np.cos(roll), np.sin(roll)
    R = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ R
    return R, -R @ C, C


def project(cam, X):
    R, t, _ = look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
    Xc = X @ R.T + t
    z = np.maximum(Xc[:, 2], 1e-3)
    return np.stack([cam['f'] * Xc[:, 0] / z + W / 2, cam['f'] * Xc[:, 1] / z + Hh / 2], -1)


def raster(uv, F):
    img = np.zeros((Hh, W), np.uint8)
    tri = np.round(uv[F] * 16).astype(np.int32)
    for t in tri:
        cv2.fillConvexPoly(img, t, 1, lineType=cv2.LINE_8, shift=4)
    return img


def coin_pts(cam, k=48):
    th = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return np.stack([cam['qx'] + QUARTER_D / 2 * np.cos(th), cam['qy'] + QUARTER_D / 2 * np.sin(th), np.zeros(k)], -1)


class Photo:
    def __init__(self, name, coins):
        self.name = name
        self.mask = (cv2.imread(f'{HERE}/work/masks/{name}.png', 0) > 0).astype(np.uint8)
        self.perim = cv2.arcLength(max(cv2.findContours(self.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len), True)
        c = coins[name]; self.coin = c
        self.coin_mask = np.zeros_like(self.mask)
        cv2.ellipse(self.coin_mask, ((c['cx'], c['cy']), (c['a'], c['b']), c['ang']), 1, -1)
        self.coin_perim = np.pi * (c['a'] + c['b']) / 2
        self.use_coin = c['fully_visible']

    def outline_err(self, sil):
        """Mean outline distance in px ~= XOR area / perimeter."""
        return float((sil ^ self.mask).sum()) / self.perim

    def iou(self, sil):
        return float((sil & self.mask).sum()) / float((sil | self.mask).sum())

    def coin_err(self, cam):
        uv = project(cam, coin_pts(cam))
        cm = np.zeros_like(self.mask); cv2.fillPoly(cm, [np.round(uv * 16).astype(np.int32)], 1, shift=4)
        return float((cm ^ self.coin_mask).sum()) / self.coin_perim


def loss_photo(ph, cam, V, F, w_coin=3.0):
    sil = raster(project(cam, V * cam.get('scale', 1.0)), F)
    if w_coin == 0:
        return ph.outline_err(sil)
    e = ph.outline_err(sil)
    if ph.use_coin:
        e += w_coin * ph.coin_err(cam)
    return e


def init_cam(ph, shape, az):
    ys, xs = np.nonzero(ph.mask)
    h_px = ys.max() - ys.min()
    el = np.degrees(np.arcsin(np.clip(ph.coin['a'] / ph.coin['b'], 0.15, 0.95))) if ph.use_coin else 20.0
    f = 664.0
    d = f * shape['H'] * 1.25 / h_px
    cam = dict(az=az, el=el, d=d, roll=0.0, f=f, tx=0.0, ty=0.0, tz=shape['H'] / 2, qx=0.0, qy=0.0)
    # put the quarter roughly where it is seen: back-project its image centre onto z=0
    R, t, C = look_at(cam['az'], cam['el'], cam['d'], 0, np.array([0, 0, cam['tz']]))
    ray = R.T @ np.array([(ph.coin['cx'] - W / 2) / f, (ph.coin['cy'] - Hh / 2) / f, 1.0])
    s = -C[2] / ray[2]; P = C + s * ray
    cam['qx'], cam['qy'] = P[0], P[1]
    return cam


def place_coin(ph, cam):
    """Back-project the detected coin centre onto the counter plane z=0 (deterministic re-seed)."""
    R, t, C = look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
    ray = R.T @ np.array([(ph.coin['cx'] - W / 2) / cam['f'], (ph.coin['cy'] - Hh / 2) / cam['f'], 1.0])
    if ray[2] >= -1e-6: return cam
    s = -C[2] / ray[2]; P = C + s * ray
    cam = dict(cam); cam['qx'], cam['qy'] = float(P[0]), float(P[1]); return cam


def fit_camera(ph, cam, V, F, iters=1500, keys=CAM_KEYS, w_coin=3.0):
    keys = [k for k in keys if (ph.use_coin and w_coin > 0) or k not in ('qx', 'qy', 'scale')]
    x0 = np.array([cam[k] for k in keys]); sc = np.array([{'az': 5, 'el': 5, 'd': 30, 'roll': 2, 'f': 40, 'tx': 5, 'ty': 5, 'tz': 5, 'qx': 10, 'qy': 10, 'scale': 0.03}[k] for k in keys])
    def fn(z):
        c = dict(cam); c.update(zip(keys, x0 + z * sc))
        if not (300 < c['f'] < 1400 and -5 < c['el'] < 85 and c['d'] > 80 and abs(c['qx']) < 500 and abs(c['qy']) < 500
                and 0.7 < c.get('scale', 1.0) < 1.4): return 1e3
        pen = 0.2 * max(0.0, abs(((c['az'] - AZ0[ph.name] + 180) % 360) - 180) - 60)   # coarse view label prior (quadrant only)
        return loss_photo(ph, c, V, F, w_coin) + pen
    r = minimize(fn, np.zeros(len(keys)), method='Powell', options=dict(maxfev=iters, xtol=1e-3, ftol=1e-5))
    c = dict(cam); c.update(zip(keys, x0 + r.x * sc))
    return c, r.fun


def fit_shape(photos, cams, shape, keys, iters=1500):
    x0 = np.array([shape[k] for k in keys]); sc = np.array([max(1.0, abs(shape[k]) * 0.05) if k not in ('taper', 'bulge', 'lean') else 0.02 for k in keys])
    def fn(z):
        s = dict(shape); s.update(zip(keys, x0 + z * sc))
        for k in keys:
            lo, hi = mm.BOUNDS[k]
            if not lo <= s[k] <= hi: return 1e3
        V, F = mm.mug_mesh(s, lo=True)
        return sum(loss_photo(ph, cams[ph.name], V, F) for ph in photos) / len(photos)
    r = minimize(fn, np.zeros(len(keys)), method='Powell', options=dict(maxfev=iters, xtol=1e-3, ftol=1e-5))
    s = dict(shape); s.update(zip(keys, x0 + r.x * sc))
    return s, r.fun


def score(ph, cam, shape):
    V, F = mm.mug_mesh(shape)
    sil = raster(project(cam, V), F)
    # px -> mm at the mug: f / distance-to-mug-axis
    _, _, C = look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
    mm_per_px = np.linalg.norm(C - [0, 0, shape['H'] / 2]) / cam['f']
    oe = ph.outline_err(sil)
    out = dict(iou=round(ph.iou(sil), 4), outline_err_px_750w=round(oe, 2), outline_err_mm=round(oe * mm_per_px, 2),
               coin_used_for_scale=ph.use_coin)
    if ph.use_coin:
        out['coin_outline_err_px'] = round(ph.coin_err(cam), 2)
    return out, sil


def main():
    coins = json.load(open(f'{HERE}/work/coins.json'))
    photos = {n: Photo(n, coins) for n in FIT + HOLDOUT}
    shape = dict(mm.SHAPE0)
    V, F = mm.mug_mesh(shape, lo=True)
    cams = {}
    t0 = time.time()
    # 1) camera init, outline only (scale-free): coarse azimuth sweep around the guess
    for n in FIT:
        best = None
        for daz in (-20, 0, 20):
            c = init_cam(photos[n], shape, AZ0[n] + daz)
            c, e = fit_camera(photos[n], c, V, F, iters=500, w_coin=0)
            if best is None or e < best[1]: best = (c, e)
        cams[n] = best[0]; print('init', n, 'az %.0f' % best[0]['az'], 'outline %.2f px' % best[1], flush=True)
    # 2) alternate: quarter-scaled cameras (per-photo scale estimate) -> rescale shape -> shape fit
    body = ['H', 'a', 'b', 'n', 'taper', 'bulge', 'rb']; handle = ['zt', 'zb', 'L', 'rc', 'hw', 'ht', 'lean']
    LEN = ['H', 'a', 'b', 'rb', 'zt', 'zb', 'L', 'rc', 'hw', 'ht']
    scale_log = []
    for it in range(5):
        for n in FIT:
            cams[n]['scale'] = 1.0
            if photos[n].use_coin: cams[n] = place_coin(photos[n], cams[n])
            keys = CAM_KEYS + (['scale'] if photos[n].use_coin else [])
            cams[n], _ = fit_camera(photos[n], cams[n], V, F, iters=1500, keys=keys)
        sc = {n: round(cams[n]['scale'], 4) for n in FIT if photos[n].use_coin}
        s_med = float(np.median(list(sc.values()))); scale_log.append(sc)
        for k in LEN: shape[k] *= s_med
        for n in FIT:
            cams[n]['scale'] = 1.0
            if not photos[n].use_coin:   # metric cameras (quarter) stay; others scale with the scene
                for k in ('d', 'tx', 'ty', 'tz'): cams[n][k] *= s_med
        V, F = mm.mug_mesh(shape, lo=True)
        for n in FIT:
            cams[n], _ = fit_camera(photos[n], cams[n], V, F, iters=800)
        shape, e1 = fit_shape([photos[n] for n in FIT], cams, shape, body, iters=900)
        shape, e2 = fit_shape([photos[n] for n in FIT], cams, shape, handle, iters=900)
        V, F = mm.mug_mesh(shape, lo=True)
        print(f'round {it}: per-photo quarter scale {sc}  loss {e2:.3f}  H={shape["H"]:.1f} a={shape["a"]:.1f} b={shape["b"]:.1f} n={shape["n"]:.2f}  {time.time() - t0:.0f}s', flush=True)
    for n in FIT:
        cams[n], _ = fit_camera(photos[n], cams[n], V, F, iters=1500)
    # 3) holdout: shape frozen, camera only
    for n in HOLDOUT:
        best = None
        for daz in (-20, 0, 20):
            c = init_cam(photos[n], shape, AZ0[n] + daz)
            c, e = fit_camera(photos[n], c, V, F, iters=600, w_coin=0)
            if best is None or e < best[1]: best = (c, e)
        cams[n], _ = fit_camera(photos[n], best[0], V, F, iters=1500)
    report = dict(shape={k: round(v, 2) for k, v in shape.items()}, wall_mm_assumed=mm.WALL, rim_radius_mm_assumed=mm.RIM_R,
                  fit_photos=FIT, holdout_photos=HOLDOUT, quarter_scale_rounds=scale_log, per_photo={}, cams=cams)
    os.makedirs(f'{HERE}/work/fit', exist_ok=True)
    for n in FIT + HOLDOUT:
        s, sil = score(photos[n], cams[n], shape)
        s['role'] = 'holdout (shape frozen, camera solved only)' if n in HOLDOUT else 'fit'
        report['per_photo'][n] = s
        cv2.imwrite(f'{HERE}/work/fit/{n}_sil.png', sil * 255)
        print(n, s, flush=True)
    json.dump(report, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
