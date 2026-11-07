"""Side-by-side sheet: each reference photo next to the current G7 model rendered from that photo's fitted camera, and a
third panel with both outlines on the photo (yellow = photo, red = model).

    python -m recon.g7.sidebyside PHOTO_DIR CUTOUT_DIR FIT_JSON BUILD_DIR OUT_JPG [file-key ...]
"""
import sys, json, numpy as np, cv2
from recon.photoset import pose
from . import contour as CT, gate7 as G7

IN = 0.0254


def face_colours(sc, atlas):
    H, W = atlas.shape[:2]; cols = []
    for nm, mat, Vs, Fs, n, uv in sc['game_body']:
        if mat == 'paint' and uv is not None:
            c = uv[Fs].mean(1); px = np.clip((c[:, 0] * W).astype(int), 0, W - 1); py = np.clip(((1 - c[:, 1]) * H).astype(int), 0, H - 1)
            cols.append(atlas[py, px][:, ::-1].astype(float))
        else:
            cols.append(np.tile((40, 34, 30) if 'glass' in mat else (60, 60, 60), (len(Fs), 1)).astype(float))
    for nm, mat, Vs, Fs, src in sc['game_parts']:
        m = mat.lower()
        c = (25, 25, 25) if ('tyre' in m or 'tire' in m or 'rubber' in m) else (40, 34, 30) if 'glass' in m else \
            (20, 110, 245) if 'orange' in m else (200, 200, 205) if ('chrome' in m or 'metal' in m or 'alu' in m) else (90, 90, 90)
        cols.append(np.tile(c, (len(Fs), 1)).astype(float))
    return np.concatenate(cols)


def render(V, F, col, v, FUV=None, atlas=None):
    fid = G7.face_raster(V, F, v); M = fid >= 0
    P = V * IN; n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-12)
    d = v['C'][None, :] - P[F].mean(1); d /= np.linalg.norm(d, axis=1)[:, None]
    lam = np.abs((n * d).sum(1)); key = np.clip(n @ np.array([0.3, -0.2, 0.93]), 0, 1)
    shade = 0.35 + 0.45 * lam + 0.25 * key
    img = np.full((M.shape[0], M.shape[1], 3), 235, np.uint8)
    base = col[fid[M]]
    if FUV is not None:          # paint sampled per pixel (large decimated faces would otherwise take one colour)
        pc, _ = G7.pixel_paint(fid, V, F, FUV, v, atlas); pc = pc[M][:, ::-1]; ok = np.isfinite(pc[:, 0]); base = base.copy(); base[ok] = pc[ok]
    img[M] = np.clip(base * shade[fid[M]][:, None], 0, 255).astype(np.uint8)
    return img, M


def outlines(photo, M, tg):
    o = (photo * 0.75).astype(np.uint8); k = np.ones((3, 3), np.uint8)
    pe = cv2.morphologyEx(tg.astype(np.uint8), cv2.MORPH_GRADIENT, k).astype(bool)
    me = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_GRADIENT, k).astype(bool)
    pe = cv2.dilate(pe.astype(np.uint8), k).astype(bool); me = cv2.dilate(me.astype(np.uint8), k).astype(bool)
    o[pe] = (0, 230, 255); o[me] = (40, 40, 255)
    return o


def label(img, text):
    cv2.rectangle(img, (0, 0), (img.shape[1], 34), (0, 0, 0), -1)
    cv2.putText(img, text, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def main():
    photo_dir, cut, fit_path, build_dir, out = sys.argv[1:6]; keys = sys.argv[6:]
    fit = json.load(open(fit_path)); sc, meta, atlas = G7.load_build(build_dir)
    V, F, K = G7.model_faces(sc, atlas, meta['pal']); col = face_colours(sc, atlas); FUV = G7.model_face_uv(sc)
    views = CT.fitted_views(photo_dir, fit, cut)
    if keys: views = [v for k in keys for v in views if k in v['file']]
    rows = []
    for v in views:
        ph = cv2.imread(v['path']); r, M = render(V, F, col, v, FUV, atlas); tg = v['full']
        iou = CT.iou(M, tg); nm = v['file'][13:-4]
        ys, xs = np.nonzero(tg | M); pad = 30
        y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, ph.shape[0]); x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, ph.shape[1])
        crop = lambda a: a[y0:y1, x0:x1].copy()
        a = label(crop(ph), f'{nm}: reference photo'); b = label(crop(r), 'current G7 model, same camera')
        c = label(crop(outlines(ph, M, tg)), f'yellow photo / red model, overlap {iou:.3f}')
        row = np.concatenate([a, b, c], 1); s = 2400 / row.shape[1]
        rows.append(cv2.resize(row, (2400, int(row.shape[0] * s)), interpolation=cv2.INTER_AREA))
        print(nm, round(iou, 4), flush=True)
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == '__main__':
    main()
