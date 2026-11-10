"""Stage 3: handle from its profile view first (p1 shows the handle plane almost face-on), then re-solve the
handle-side camera (p4) multi-start with that handle, then a joint handle+camera polish on all fit photos.
Holdout (p5) is re-solved with the frozen final shape and scored."""
import json, time, numpy as np, cv2
import mugmodel as mm, fit as ft
from refine import clip

HERE = ft.HERE
HANDLE = ['zt', 'zb', 'L', 'rc', 'hw', 'ht', 'lean', 'tk']
BODY = ['H', 'a', 'b', 'n', 'taper', 'bulge', 'rb']


def main():
    rep = json.load(open(f'{HERE}/work/fit/fit.json')); coins = json.load(open(f'{HERE}/work/coins.json'))
    P = {n: ft.Photo(n, coins) for n in ft.FIT + ft.HOLDOUT}
    shape = clip(dict(rep['shape'])); cams = {n: dict(rep['cams'][n], scale=1.0) for n in ft.FIT}; t0 = time.time()
    # (a) handle from p1 profile, several starts
    best = None
    for zt, zb, rc, ht in ((0.78, 0.22, 12, 12), (0.85, 0.2, 18, 9), (0.75, 0.25, 8, 14), (shape['zt'] / shape['H'], shape['zb'] / shape['H'], shape['rc'], shape['ht'])):
        s = dict(shape, zt=zt * shape['H'], zb=zb * shape['H'], rc=rc, ht=ht, tk=0.2); s = clip(s)
        s, e = ft.fit_shape([P['p1_front_WIFEY']], cams, s, [k for k in HANDLE if k != 'hw'], iters=1500)
        print('p1 handle start', zt, zb, rc, ht, '->', round(e, 2), flush=True)
        if best is None or e < best[1]: best = (s, e)
    shape = best[0]; V, F = mm.mug_mesh(shape, lo=True)
    # (b) p4 camera multi-start with the new handle
    n = 'p4_handle_side'; bestc = (cams[n], ft.loss_photo(P[n], cams[n], V, F))
    for az in (10, 25, 40, 55, 70, 90, 110):
        for el in (35, 50):
            c = ft.init_cam(P[n], shape, az); c['el'] = el
            c, e = ft.fit_camera(P[n], c, V, F, iters=900)
            if e < bestc[1]: bestc = (c, e)
    cams[n], _ = ft.fit_camera(P[n], bestc[0], V, F, iters=1500)
    print('p4 camera', round(ft.loss_photo(P[n], cams[n], V, F, 0), 2), 'az %.0f el %.0f' % (cams[n]['az'], cams[n]['el']), f'{time.time() - t0:.0f}s', flush=True)
    # (c) joint polish
    for it in range(3):
        shape, e = ft.fit_shape([P[k] for k in ft.FIT], cams, shape, HANDLE, iters=1200)
        shape, e = ft.fit_shape([P[k] for k in ft.FIT], cams, shape, BODY, iters=600)
        V, F = mm.mug_mesh(shape, lo=True)
        for k in ft.FIT:
            cams[k], _ = ft.fit_camera(P[k], cams[k], V, F, iters=900)
        print(f'polish {it}: {e:.3f}', {k: round(shape[k], 1) for k in HANDLE}, f'{time.time() - t0:.0f}s', flush=True)
    for n in ft.HOLDOUT:
        b = None
        for daz in (-40, -20, 0, 20, 40):
            c = ft.init_cam(P[n], shape, ft.AZ0[n] + daz)
            c, e = ft.fit_camera(P[n], c, V, F, iters=700, w_coin=0)
            if b is None or e < b[1]: b = (c, e)
        cams[n], _ = ft.fit_camera(P[n], b[0], V, F, iters=1500, w_coin=0)
    out = dict(rep); out['shape'] = {k: round(v, 2) for k, v in shape.items()}; out['cams'] = cams; out['per_photo'] = {}
    out['stage3'] = 'refine2.py: handle from p1 profile, p4 camera multi-start, joint polish; holdout re-solved'
    for n in ft.FIT + ft.HOLDOUT:
        s, sil = ft.score(P[n], cams[n], shape)
        s['role'] = 'holdout (shape frozen, camera solved only)' if n in ft.HOLDOUT else 'fit'
        out['per_photo'][n] = s; cv2.imwrite(f'{HERE}/work/fit/{n}_sil.png', sil * 255); print(n, s, flush=True)
    json.dump(out, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
