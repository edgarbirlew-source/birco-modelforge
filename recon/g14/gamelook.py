"""Game-look render (Edgar 2026-11-08 visual target): the built model on a sunny beach track with game-style lighting,
from the photo's solved camera, next to the real photo. Evidence only, not a gate; Tom and Edgar judge it.

The scene is generic (works for any car): an asphalt track with white edge lines and red-white kerbs along the car's
length axis, sand either side, the sea on one side, a warm sky, a hard sun shadow under the car, glossy paint
highlights and a light bloom.

usage: python -m recon.g14.gamelook PHOTO_DIR BUILD_GLB CAMERAS_JSON OUT_DIR [holdout|all]
"""
import os, sys, json
import numpy as np, cv2
from scipy.spatial.transform import Rotation
from . import looks as LK
from ..g9 import geom as G

SUN = np.array([0.35, 0.45, 0.82]); SUN = SUN / np.linalg.norm(SUN)
TRACK_HALF = 180.0          # in: a 30 ft wide track centred on the car
LINE = 8.0; KERB = 30.0


def rays(cam, size):
    w, h = size; f = np.exp(cam[6]); k1 = cam[7]
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    xd = (u - w / 2 - cam[8]) / f; yd = (v - h / 2 - cam[9]) / f
    xn, yn = xd.copy(), yd.copy()
    for _ in range(3):                      # undo the k1 distortion
        g = 1 + k1 * (xn * xn + yn * yn); xn, yn = xd / g, yd / g
    R = Rotation.from_rotvec(cam[:3]).as_matrix()
    d = np.stack([xn, yn, np.ones_like(xn)], -1) @ R          # camera -> world (R^T d)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def ground_colour(P, dist):
    x, y = P[..., 0], P[..., 1]; ay = np.abs(y)
    col = np.zeros(P.shape[:-1] + (3,))
    sand = np.array([150, 200, 228.])                          # BGR warm sand
    asphalt = np.array([78, 74, 70.]); white = np.array([235, 235, 235.]); red = np.array([40, 40, 205.])
    sea = np.array([185, 150, 40.])
    col[:] = sand
    col[ay < TRACK_HALF + KERB] = np.where(((np.floor(x / 40) % 2) == 0)[ay < TRACK_HALF + KERB][:, None], red, white)
    col[ay < TRACK_HALF] = asphalt
    line = (ay > TRACK_HALF - LINE - 6) & (ay < TRACK_HALF - 6)
    col[line] = white
    col[y < -2200] = sea
    # gentle grain so the asphalt and sand are not flat
    grain = (np.sin(x * 0.37) * np.sin(y * 0.41) * 4)[..., None]
    col = np.clip(col + grain, 0, 255)
    return col


def sky(d):
    t = np.clip(d[..., 2], 0, 1) ** 0.6
    horizon = np.array([200, 225, 250.]); top = np.array([225, 150, 70.])
    return horizon * (1 - t[..., None]) + top * t[..., None]


def shadow_mask(cam, size, parts):
    """car vertices pushed along the sun direction onto the ground, splatted and closed into a soft shadow"""
    w, h = size; m = np.zeros((h, w), np.uint8)
    for p in parts:
        V = p['V']; t = V[:, 2] / SUN[2]; Pg = V - t[:, None] * SUN; Pg[:, 2] = 0
        uv, z = G.project(cam, Pg, size); F = p['F']
        ok = (z[F] > 1).all(1)
        tri = np.round(uv[F[ok]] * 4).astype(np.int32)
        cv2.fillPoly(m, list(tri), 255, lineType=cv2.LINE_8, shift=2)
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, w / 600))
    return m.astype(float) / 255


def render(cam, size, parts):
    w, h = size
    img, cov = LK.shade(cam, size, parts, 'paint')
    img = img.astype(float)
    # glossy clear-coat: a second, tighter sun highlight on the car
    d = rays(cam, size); C = np.asarray(cam[3:6], float)
    bg = sky(d)
    down = d[..., 2] < -1e-6
    t = np.where(down, -C[2] / np.where(down, d[..., 2], -1), np.inf)
    P = C + d * np.where(np.isfinite(t), t, 0)[..., None]
    gcol = ground_colour(P, t)
    fog = np.clip((np.where(np.isfinite(t), t, 1e9) - 600) / 6000, 0, 1)[..., None]
    gcol = gcol * (1 - fog) + np.array([200, 225, 250.]) * fog
    sh = shadow_mask(cam, size, parts)[..., None]
    gcol = gcol * (1 - 0.55 * sh)
    bg = np.where(down[..., None], gcol, bg)
    out = np.where(cov[..., None], img, bg)
    # game grade: a little more saturation and contrast, then bloom on the brightest pixels
    hsv = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(float)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.18, 0, 255); hsv[..., 2] = np.clip((hsv[..., 2] - 128) * 1.08 + 136, 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(float)
    bright = np.clip(out - 215, 0, 255)
    out = np.clip(out + cv2.GaussianBlur(bright, (0, 0), w / 120) * 1.5, 0, 255)
    return out.astype(np.uint8)


def run(photo_dir, glb, cams_json, out_dir, role='holdout'):
    os.makedirs(out_dir, exist_ok=True); parts = LK.load_model(glb)
    cams = json.load(open(cams_json))['cameras']; done = []
    for name, c in sorted(cams.items()):
        if role != 'all' and c.get('role') != role: continue
        photo = cv2.imread(os.path.join(photo_dir, name + '.jpg')); H, W = photo.shape[:2]; D = W / LK.W_OUT
        cam = LK.cam_vector(c); cam[6] -= np.log(D); cam[8:] /= D; size = (int(round(W / D)), int(round(H / D)))
        ph = cv2.resize(photo, size, interpolation=cv2.INTER_AREA)
        g = render(cam, size, parts)

        def lab(im, t):
            im = im.copy(); cv2.rectangle(im, (0, 0), (im.shape[1], 30), (0, 0, 0), -1); cv2.putText(im, t, (8, 21), 0, 0.65, (255, 255, 255), 2); return im
        short = name.replace('GT40REAL_', '')
        sheet = np.hstack([lab(ph, f'{short}: real photo ({c.get("role")})'), lab(g, 'game look: sunny beach track, same camera')])
        sheet = cv2.resize(sheet, (sheet.shape[1] // 2, sheet.shape[0] // 2), interpolation=cv2.INTER_AREA)
        p = os.path.join(out_dir, f'game_{short}.jpg'); cv2.imwrite(p, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88]); done.append(p)
        print(p, flush=True)
    return done


if __name__ == '__main__':
    a = sys.argv[1:]; run(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else 'holdout')
