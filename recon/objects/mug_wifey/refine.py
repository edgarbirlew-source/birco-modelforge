"""Stage 2: wider camera search where stage 1 was weak (outline > 8 px), richer handle (thickness taper),
more handle iterations, then final scoring with the holdout re-solved (shape frozen)."""
import json, os, time, numpy as np, cv2
import mugmodel as mm, fit as ft

HERE = ft.HERE


def clip(shape):
    for k, (lo, hi) in mm.BOUNDS.items():
        shape[k] = float(np.clip(shape.get(k, mm.SHAPE0[k]), lo + 1e-6, hi - 1e-6))
    return shape


def main():
    rep = json.load(open(f'{HERE}/work/fit/fit.json'))
    coins = json.load(open(f'{HERE}/work/coins.json'))
    photos = {n: ft.Photo(n, coins) for n in ft.FIT + ft.HOLDOUT}
    shape = clip(dict(rep['shape'])); cams = {n: rep['cams'][n] for n in ft.FIT}
    for c in cams.values(): c['scale'] = 1.0
    V, F = mm.mug_mesh(shape, lo=True); t0 = time.time()
    for n in ft.FIT:
        e0 = ft.loss_photo(photos[n], cams[n], V, F, 0)
        if e0 > 8:
            best = (cams[n], ft.loss_photo(photos[n], cams[n], V, F))
            for daz in (-60, -40, -20, 20, 40, 60):
                c = dict(cams[n]); c['az'] += daz
                c = ft.place_coin(photos[n], c) if photos[n].use_coin else c
                c, e = ft.fit_camera(photos[n], c, V, F, iters=700)
                if e < best[1]: best = (c, e)
            cams[n] = best[0]; print('re-search', n, 'outline %.2f -> %.2f' % (e0, ft.loss_photo(photos[n], cams[n], V, F, 0)), 'az %.0f' % cams[n]['az'], flush=True)
    handle = ['zt', 'zb', 'L', 'rc', 'hw', 'ht', 'lean', 'tk']
    body = ['H', 'a', 'b', 'n', 'taper', 'bulge', 'rb']
    for it in range(3):
        shape, e = ft.fit_shape([photos[n] for n in ft.FIT], cams, shape, handle, iters=1500)
        shape, e = ft.fit_shape([photos[n] for n in ft.FIT], cams, shape, body, iters=600)
        V, F = mm.mug_mesh(shape, lo=True)
        for n in ft.FIT:
            cams[n], _ = ft.fit_camera(photos[n], cams[n], V, F, iters=900)
        print(f'refine {it}: loss {e:.3f}', {k: round(shape[k], 1) for k in handle}, f'{time.time() - t0:.0f}s', flush=True)
    for n in ft.HOLDOUT:
        best = None
        for daz in (-40, -20, 0, 20, 40):
            c = ft.init_cam(photos[n], shape, ft.AZ0[n] + daz)
            c, e = ft.fit_camera(photos[n], c, V, F, iters=700, w_coin=0)
            if best is None or e < best[1]: best = (c, e)
        cams[n], _ = ft.fit_camera(photos[n], best[0], V, F, iters=1500, w_coin=0)
    out = dict(rep); out['shape'] = {k: round(v, 2) for k, v in shape.items()}; out['cams'] = cams; out['per_photo'] = {}
    out['stage2'] = 'refine.py: wider camera search for weak views, handle thickness taper, holdout re-solved'
    for n in ft.FIT + ft.HOLDOUT:
        s, sil = ft.score(photos[n], cams[n], shape)
        s['role'] = 'holdout (shape frozen, camera solved only)' if n in ft.HOLDOUT else 'fit'
        out['per_photo'][n] = s; cv2.imwrite(f'{HERE}/work/fit/{n}_sil.png', sil * 255); print(n, s, flush=True)
    json.dump(out, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
