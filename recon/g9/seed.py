"""G9 step 2a: seed every photo's camera by a coarse search against the spec-sized proxy (recon.g9.geom.proxy_points).

For each photo: yaw every 10 deg, 7 camera heights, 3 focal lengths, 6 distances. Each candidate's proxy outline is
splatted at low resolution and slid over the photo's cut-out by FFT correlation; the score is the in-frame overlap
(the part of the proxy that falls outside a cropped photo is not counted). The image shift of the best candidate
becomes a principal-point offset, which the next step (recon.g9.cameras) turns into a rotation.

usage: python -m recon.g9.seed MASK_DIR SPEC_MAKE SPEC_MODEL OUT_JSON [PHOTO ...]
"""
import os, sys, json, glob
import numpy as np, cv2
from scipy.signal import fftconvolve
from . import geom as G, spec as S

LONG = 192


def splat(uv, z, size, sc):
    w, h = int(round(size[0] * sc)), int(round(size[1] * sc))
    m = np.zeros((h, w), np.float32)
    q = np.round(uv * sc).astype(int); ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
    m[q[ok, 1], q[ok, 0]] = 1
    m = cv2.dilate(m, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return m, int((~ok).sum())


def seed_one(mask, spec, pts, yaws=range(0, 360, 10)):
    h, w = mask.shape; sc = LONG / max(w, h)
    M = cv2.resize(mask.astype(np.float32), (int(round(w * sc)), int(round(h * sc))), interpolation=cv2.INTER_AREA)
    M = (M > 0.5).astype(np.float32); mh, mw = M.shape; aM = M.sum()
    ones = np.ones_like(M)
    tgt = np.array([0, 0, 0.45 * spec['height']]); best = (-1, None); per_yaw = {}
    for f_rel in (0.75, 1.0, 1.4):
        f = f_rel * max(w, h)
        for pitch in (3, 9, 16, 24, 33, 44, 58):
            for yaw in yaws:
                # distance at which the proxy covers the cut-out's area (a crop makes this an over-estimate)
                R, C = G.lookat(yaw, pitch, 400.0, tgt); cam = G.cam_vec(R, C, f)
                uv, z = G.project(cam, pts, (w, h)); P, _ = splat(uv - np.array([w / 2, h / 2]) + np.array([w / 2, h / 2]), z, (w, h), sc)
                d0 = 400.0 * np.sqrt(max(P.sum(), 1) / max(aM, 1))
                for dr in (0.6, 0.75, 0.9, 1.0, 1.15, 1.35):
                    R, C = G.lookat(yaw, pitch, d0 * dr, tgt); cam = G.cam_vec(R, C, f)
                    uv, z = G.project(cam, pts, (w, h))
                    if (z < 20).any(): continue
                    # render on a canvas twice the photo so the shift search sees the whole proxy
                    big = (2 * w, 2 * h); P, _ = splat(uv + np.array([w / 2, h / 2]), z, big, sc)
                    aP = P.sum()
                    if aP < 10: continue
                    I = fftconvolve(M, P[::-1, ::-1], mode='full')
                    Pin = fftconvolve(ones, P[::-1, ::-1], mode='full')
                    iou = I / np.maximum(Pin + aM - I, 1)
                    k = np.unravel_index(np.argmax(iou), iou.shape); s = iou[k]
                    if s > per_yaw.get(yaw, (-1,))[0]:
                        dy = k[0] - (P.shape[0] - 1); dx = k[1] - (P.shape[1] - 1)
                        per_yaw[yaw] = (float(s), dict(yaw=yaw, pitch=pitch, dist=float(d0 * dr), f=f, shift=[dx / sc + w / 2, dy / sc + h / 2]))
                    if s > best[0]:
                        # full-mode index k -> shift of P relative to M: P(x - dx) aligns, dx = k - (P.shape - 1)
                        dy = k[0] - (P.shape[0] - 1); dx = k[1] - (P.shape[1] - 1)
                        # P was drawn with the image centre at (w, h) of the big canvas (scaled); M's centre is (w/2, h/2)
                        ox = dx / sc + 0 - w / 2 * 0; oy = dy / sc
                        # pixel shift in full resolution: model point at canvas (u + w/2) lands on M at (u + w/2)*sc + dx
                        sh = np.array([dx / sc + w / 2, dy / sc + h / 2])
                        best = (float(s), dict(yaw=yaw, pitch=pitch, dist=float(d0 * dr), f=f, shift=sh.tolist()))
    # keep the best few distinct headings (a box-like proxy cannot always tell the nose from the tail)
    cands = sorted(per_yaw.values(), key=lambda t: -t[0]); keep = []
    for c in cands:
        if all(min(abs(c[1]['yaw'] - k[1]['yaw']), 360 - abs(c[1]['yaw'] - k[1]['yaw'])) >= 30 for k in keep): keep.append(c)
        if len(keep) == 5: break
    return best, keep


def run(mask_dir, make, model, out, only=None):
    spec = S.lookup(make, model); pts = G.proxy_points(spec, 3.0)
    res = json.load(open(out)) if os.path.exists(out) else {}
    files = sorted(glob.glob(os.path.join(mask_dir, 'body_*.png')))
    for fn in files:
        name = os.path.basename(fn)[5:-4]
        if only and name not in only: continue
        m = cv2.imread(fn, 0) > 127
        (s, b), keep = seed_one(m, spec, pts)
        h, w = m.shape; tgt = np.array([0, 0, 0.45 * spec['height']])
        def cv(b):
            R, C = G.lookat(b['yaw'], b['pitch'], b['dist'], tgt)
            return G.cam_vec(R, C, b['f'], 0.0, b['shift'][0], b['shift'][1]).tolist()
        res[name] = dict(seed_iou=round(s, 4), seed=b, cam=cv(b), size=[w, h],
                         candidates=[dict(iou=round(q, 4), seed=bb, cam=cv(bb)) for q, bb in keep])
        print(name, round(s, 3), b, flush=True)
        json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:] or None)
