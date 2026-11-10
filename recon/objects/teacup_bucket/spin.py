"""Solve each photo's rotation of the bucket about its own axis (a round body's outline can't tell the angle).
Uses the painted features: photo pixels on the body that are clearly paint (saturated or dark) vs the vector paint
layer looked up through the solved camera. Writes 'spin' (deg) into work/fit/fit.json cams."""
import json, os, numpy as np, cv2, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
import cupmodel as cm, fit as bf


def main():
    rep = json.load(open(f'{HERE}/work/fit/fit.json')); r = np.array(rep['profile_frac'])
    tex = cv2.imread(f'{HERE}/out/paint_texture.png'); TH, TW = tex.shape[:2]
    th = cv2.cvtColor(tex, cv2.COLOR_BGR2HSV)
    tex_paint = ((th[..., 1] > 90) | (th[..., 2] < 80)).astype(np.uint8)
    z_neck = cm.ZS[int(np.argmin(r[: len(r) // 2]))] * cm.H_ASSUMED + 3.0
    V, F = cm.lathe(r, nt=192); mesh = trimesh.Trimesh(V, F, process=False)
    inter = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    for n, cam in rep['cams'].items():
        img = cv2.resize(cv2.imread(f'{HERE}/photos/{n}.jpg'), (1000, 750), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        mask = cv2.erode(cv2.imread(f'{HERE}/work/masks/{n}.png', 0), np.ones((17, 17), np.uint8)) > 0   # skip the shaded outline
        P = bf.P(n); cut = P.cut
        R, t, C = bf.ft.look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
        ys, xs = np.nonzero(mask); keep = (ys > cut) & (ys % 4 == 0) & (xs % 4 == 0); ys, xs = ys[keep], xs[keep]
        D = (R.T @ np.stack([(xs - 500) / cam['f'], (ys - 375) / cam['f'], np.ones_like(xs, float)])).T
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        loc, ir, _ = inter.intersects_location(np.repeat(C[None], len(D), 0), D, multiple_hits=False)
        theta = np.arctan2(loc[:, 1], loc[:, 0]); z = loc[:, 2]
        py, px = ys[ir], xs[ir]
        v_body = np.median(hsv[py, px, 2])
        photo_paint = (hsv[py, px, 1] > 110) | (hsv[py, px, 2] < 0.45 * v_body)
        row = np.clip(((1 - z / cm.H_ASSUMED) * TH).astype(int), 0, TH - 1)
        best = (-1, 0)
        for a in np.arange(0, 360, 2.0):
            u = (((theta - np.radians(a)) % (2 * np.pi)) / (2 * np.pi) * TW).astype(int) % TW
            mp = tex_paint[row, u] > 0
            # score the face (above the neck) and the petal band separately: the petals repeat every 45 deg, so on
            # the back views only the face term (face hidden in the photo -> must be hidden in the model) breaks the tie
            sc = 0.0
            for part, wgt in ((z > z_neck, 2.0), (z <= z_neck, 1.0)):     # the face is the unique feature: weight 2
                pm, pp = mp & part, photo_paint & part
                sc += wgt * ((pm & pp).sum() + 20) / ((pm | pp).sum() + 20)
            iou = sc / 3
            if iou > best[0]: best = (iou, a)
        cam['spin'] = float(best[1]); cam['paint_score'] = round(float(best[0]), 3); cam.pop('paint_iou', None)
        print(n, 'spin', best[1], 'paint score (2 x face IoU + petal IoU) / 3: %.3f' % best[0], flush=True)
    json.dump(rep, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
