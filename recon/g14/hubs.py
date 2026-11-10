"""G14 camera step: wheel hubs as known points. The spec puts every wheel centre at a known 3-D position, and the rim is a
circle on the wheel's outer face, so the centre of the rim's ellipse in a photo is the projection of a known point.
That pins a camera's distance and focal length, which the outline alone barely separates.

For each photo and each wheel facing the camera, SAM is prompted at the projected hub (current camera); of its masks the
one that is a clean ellipse (filled share of the fitted ellipse >= FILL) with a radius about the rim's (RIM_LO..RIM_HI of
the projected tyre radius) is the rim, and its ellipse centre is the observation.

usage: python -m recon.g14.hubs PHOTO_DIR MASK_DIR CAMERAS_JSON OUT_JSON [DEBUG_DIR]
"""
import os, sys, json
import numpy as np, cv2
from ..g9 import geom as G, solve as SV
from .features import predictor
from engine.trust.camera import from_row

FILL = 0.88; RIM_LO = 0.45; RIM_HI = 0.9
OUT_FACE = 3.0       # in: the rim face sits this far outboard of the tyre's mid-plane


def hub_points(spec):
    C = G.wheel_centres(spec).copy(); C[:, 1] += np.sign(C[:, 1]) * OUT_FACE; return C


def cams_from(path):
    d = json.load(open(path))['cameras']; out = {}
    for n, r in d.items():
        out[n] = np.asarray(r['cam'], float) if 'cam' in r else from_row(r)
    return out


def detect(pred, img, cam, size, spec):
    H = hub_points(spec); dims = G.wheel_dims(spec); res = []
    p, z = G.project(cam, H, size); Cc = G.cam_centre(cam); pred.set_image(img)
    for k in range(4):
        axis = np.array([0, np.sign(H[k, 1]), 0.0]); vd = (Cc - H[k]) / np.linalg.norm(Cc - H[k])
        cos = float(axis @ vd)
        if cos < 0.35 or z[k] <= 1: continue
        u, v = p[k]
        if not (0 < u < size[0] and 0 < v < size[1]): continue
        # projected tyre radius at that depth
        r_t = float(np.exp(cam[6])) * dims[k][0] / z[k]
        r = pred(points=[[float(u), float(v)]], labels=[1], multimask_output=True)[0]
        best = None
        for m in r.masks.data.cpu().numpy().astype(np.uint8):
            cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            if not cs: continue
            c = max(cs, key=cv2.contourArea)
            if len(c) < 20: continue
            (ex, ey), (a, b), ang = cv2.fitEllipse(c); R = max(a, b) / 2
            em = np.zeros_like(m); cv2.ellipse(em, ((ex, ey), (a, b), ang), 1, -1)
            fill = (em & m).sum() / max(1, (em | m).sum())
            ratio = R / r_t
            if fill < FILL or not (RIM_LO < ratio < RIM_HI): continue
            sc = fill - abs(ratio - 0.65)
            if best is None or sc > best[0]: best = (sc, ex, ey, R, fill, ratio)
        if best: res.append(dict(wheel=k, uv=[round(best[1], 2), round(best[2], 2)], radius_px=round(best[3], 1),
                                 fill=round(best[4], 3), ratio=round(best[5], 3), cos=round(cos, 3), pred_uv=[round(u, 1), round(v, 1)]))
    return res


def run(photo_dir, mask_dir, cams_json, out_json, debug=None):
    pred = predictor(); cams = cams_from(cams_json); out = {}
    for n in sorted(cams):
        img, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0])
        out[n] = detect(pred, img, cams[n], size, SV.SPEC)
        print(n, [(o['wheel'], o['uv'], o['pred_uv'], o['fill'], o['ratio']) for o in out[n]], flush=True)
        if debug:
            os.makedirs(debug, exist_ok=True); o = img.copy()
            for h in out[n]:
                cv2.circle(o, tuple(int(x) for x in h['uv']), int(h['radius_px']), (0, 255, 0), 3)
                cv2.drawMarker(o, tuple(int(x) for x in h['uv']), (0, 255, 0), cv2.MARKER_CROSS, 30, 3)
                cv2.drawMarker(o, tuple(int(x) for x in h['pred_uv']), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 30, 3)
            cv2.imwrite(os.path.join(debug, n + '.jpg'), cv2.resize(o, (1024, int(1024 * o.shape[0] / o.shape[1]))))
    json.dump(dict(points='rim ellipse centres; 3-D = spec wheel centres moved %.1f in outboard' % OUT_FACE, photos=out),
              open(out_json, 'w'), indent=1)


if __name__ == '__main__':
    run(*sys.argv[1:6])
