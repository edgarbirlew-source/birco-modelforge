"""A-pillar crops: each A-pillar cropped from the photo and from the G5 photoreal render of the same camera.

Three tiles per pillar: the photo | the render at the solved camera | the render aligned to the photo's car outline
(the 2D silhouette alignment of fit_greenhouse.py, which takes out the size difference between the photos' car and
the spec car, so the pillar's position on the car can be compared).
usage: python -m recon.gt40_body.pillars5 PHOTOS report_full8.json RUN_DIR FIT_DIR
Writes RUN_DIR/pillars_photo_vs_render.jpg.
"""
import sys, json
import numpy as np, cv2
from . import views as VW

PAIRS = (('02_front_left', 'L'), ('03_left', 'L'), ('08_front_right', 'R'), ('07_right_v2', 'R'), ('01_front', 'L'), ('01_front', 'R'))
T = 300


def main():
    photos, report, run, fit_dir = sys.argv[1:5]
    V = {v['file'][13:-4]: v for v in VW.primary(VW.load(photos, report))}
    fit = json.load(open(f'{fit_dir}/greenhouse_fit.json'))
    J = {j['name']: j for j in json.load(open(f'{run}/render_jobs.json'))}
    PL = {'L': np.array(J['close_pillar_L_front34']['target']), 'R': np.array(J['close_pillar_R_front34']['target'])}
    tiles = []
    for k, side in PAIRS:
        v = V[k]; K, R, t = np.array(v['K']), np.array(v['R']), np.asarray(v['t']).ravel()
        x = K @ (R @ PL[side] + t); u = np.array([x[0] / x[2], x[1] / x[2]])
        ph = cv2.imread(v['path']); H, W = ph.shape[:2]
        cp = cv2.resize(cv2.imread(f'{run}/photoreal/cam_{k}_composite.jpg'), (W, H))
        w = np.array(fit['silhouette_alignment'][k]['warp'], np.float64)
        wf = w.copy(); wf[:, 2] *= 4                                      # alignment was fitted at 1/4 resolution
        al = cv2.warpAffine(cp, wf, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        wi = np.linalg.inv(np.r_[wf, [[0, 0, 1]]]); ua = wi[:2, :2] @ u + wi[:2, 2]     # the pillar in photo pixels
        r = int(0.09 * W)

        def crop(img, c):
            x0 = int(np.clip(c[0] - r, 0, W - 2 * r)); y0 = int(np.clip(c[1] - r, 0, H - 2 * r))
            return cv2.resize(img[y0:y0 + 2 * r, x0:x0 + 2 * r], (T, T))
        gap = np.full((T, 8, 3), 255, np.uint8)
        row = np.hstack([crop(ph, ua), gap, crop(cp, u), gap, crop(al, ua)])
        bar = np.full((24, row.shape[1], 3), 255, np.uint8)
        cv2.putText(bar, f'{k} {side} A-pillar:  photo | G5 render, same camera | render aligned to the photo car outline',
                    (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
        tiles.append(np.vstack([bar, row]))
    gap = np.full((tiles[0].shape[0], 14, 3), 255, np.uint8)
    rows = [np.hstack([tiles[i], gap, tiles[i + 1]]) for i in range(0, len(tiles), 2)]
    cv2.imwrite(f'{run}/pillars_photo_vs_render.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    main()
