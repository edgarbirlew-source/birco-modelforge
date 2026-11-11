"""G14 step 20 (issue #76): save whole-window masks (recon.g14.windows) for every fitted photo, for the cabin fit.

The window prompts come from the rough dark-glass patches on an accepted build's body (recon.g9.build.photo_glass);
the cameras are the fitted ones. Hold-out photos are never used.

usage: python -m recon.g14.winmasks PHOTO_DIR MASK_DIR FIT_JSON BUILD_GLB OUT_DIR
"""
import os, sys, json
import numpy as np, cv2
from ..g9 import solve as SV
from ..g9.build import photo_glass
from . import windows as WN, looks as LK


def run(photo_dir, mask_dir, fit_json, glb, out):
    os.makedirs(out, exist_ok=True)
    b = [p for p in LK.load_model(glb) if p['name'] == 'body_paint'][0]; V, F = b['V'], b['F']
    cams = json.load(open(fit_json))['cameras']; views = []
    for n in sorted(cams):
        img, m = SV.load(photo_dir, mask_dir, n)
        views.append(dict(name=n, img=img, mask=m, size=(m.shape[1], m.shape[0]), cam=np.asarray(cams[n]['cam'], float)))
    seed, _ = photo_glass(views, V, F)
    P = WN.prompts(V, F, seed); pred = WN.predictor() if hasattr(WN, 'predictor') else __import__('recon.g14.features', fromlist=['x']).predictor()
    from ..g9 import geom as G, paint as PT
    for v in views:
        ids, zv = PT.depth_buffer(v['cam'], V, F, v['size']); m = v['mask'] > 0
        uv, z = G.project(v['cam'], P, v['size']); q = np.round(uv).astype(int); pts = []
        for (x, y), zz in zip(q, z):
            if 0 <= x < v['size'][0] and 0 <= y < v['size'][1] and m[y, x] and ids[y, x] >= 0 and abs(zv[F[ids[y, x]]].mean() - zz) < 3:
                pts.append((x, y))
        zf = V[F].mean(1)[:, 2]; upper = (ids >= 0) & (zf[np.maximum(ids, 0)] > float(os.environ.get('G14_WIN_ZFRAC', 0.6)) * V[:, 2].max())
        win = WN.window_segments(pred, v['img'], m, pts, upper=upper) if pts else np.zeros(m.shape, bool)
        cv2.imwrite(os.path.join(out, v['name'] + '.png'), win.astype(np.uint8) * 255)
        o = v['img'].copy(); o[win] = (0.4 * o[win] + 0.6 * np.array([0, 255, 0])).astype(np.uint8)
        cv2.imwrite(os.path.join(out, 'check_' + v['name'] + '.jpg'), cv2.resize(o, None, fx=0.3, fy=0.3))
        print(v['name'], 'prompts', len(pts), 'window px', int(win.sum()), flush=True)


if __name__ == '__main__':
    run(*sys.argv[1:6])
