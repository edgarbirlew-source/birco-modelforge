"""G10: re-seed every fitted photo's camera against the CURRENT fitted body (+ spec wheels), with no heading prior.

G9 seeded each camera against a box-like spec proxy and limited the heading to the capture-guide slot. A mislabelled
slot (or a high view whose proxy outline is ambiguous) then locks the camera into a wrong pose basin that the joint
fit cannot leave. Here every heading (every 10 deg) is searched against the fitted body, the best distinct headings
are refined on the outline of body + wheels, and the photo's camera is replaced when the overlap improves, the new
pose is near upright (roll under 25 deg), and, for a heading change over 45 deg, the overlap gain is at least 0.04.

usage: python -m recon.g10.reseed PHOTO_DIR MASK_DIR FIT_DIR OUT_JSON
"""
import os, sys, json
import numpy as np, torch
from multiprocessing import Pool
from ..g9 import geom as G, cameras as CM, solve as SV, seed as SD, export as X

SPEC = SV.SPEC


def model(fit_dir):
    z = np.load(os.path.join(fit_dir, 'fit_mesh.npz')); Vs, Fs, off = [z['V']], [z['F']], len(z['V'])
    for _, Vw, Fw, *_ in X.wheels(SPEC, np.array([0, 0, 0])):
        Vs.append(Vw); Fs.append(Fw + off); off += len(Vw)
    return np.concatenate(Vs), np.concatenate(Fs)


def overlap(cam, V, F, m, size):
    uv, z = G.project(cam, V, size); return G.iou_in_frame(G.raster_mask_fast(uv, z, F, size).astype(bool), m)


def roll_deg(cam):
    """camera roll: angle between the world's up direction, seen in the image, and the image's up. Phone photos of a car
    standing on the ground are taken near upright, so a pose that only fits the outline when rolled sideways is wrong
    (a symmetric outline, e.g. a straight rear view, also fits a rolled top-side view)."""
    from scipy.spatial.transform import Rotation
    up = Rotation.from_rotvec(cam[:3]).as_matrix()[:, 2]
    return float(np.degrees(np.arctan2(up[0], -up[1])))


MAX_ROLL = float(os.environ.get('G10_MAX_ROLL', 25))


def heading(cam):
    C = np.asarray(cam[3:6]); return float(np.degrees(np.arctan2(C[1], C[0])) % 360)


MIN_GAIN_FLIP = float(os.environ.get('G10_MIN_GAIN_FLIP', 0.04))


def job(a):
    photo_dir, mask_dir, n, cam0, V, F = a
    torch.set_num_threads(1)
    _, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0]); mp = G.contour_points(m, 4)
    c0, _ = CM.refine(np.asarray(cam0), size, mp, [], SPEC, (V, F), w_sil=1.0, iters=150)
    cands = [(c0, overlap(c0, V, F, m, size), 'current')]
    start = cands[0][1]
    idx = np.random.default_rng(0).choice(len(V), min(len(V), 8000), replace=False)
    (_, _), keep = SD.seed_one(m, SPEC, V[idx])
    tgt = np.array([0, 0, 0.45 * SPEC['height']])
    for q, b in keep:
        R, C = G.lookat(b['yaw'], b['pitch'], b['dist'], tgt); cam = G.cam_vec(R, C, b['f'], 0.0, b['shift'][0], b['shift'][1])
        cam, _ = CM.refine(cam, size, mp, [], SPEC, (V, F), w_sil=1.0, iters=150)
        cam, _ = CM.refine(cam, size, mp, [], SPEC, (V, F), w_sil=1.0, iters=150, lr=0.01)
        ov = overlap(cam, V, F, m, size)
        if abs(roll_deg(cam)) > MAX_ROLL: continue
        cands.append((cam, ov, f"yaw {b['yaw']} pitch {b['pitch']}"))
    # a near-symmetric outline (a straight rear or front view) also fits a quite different pose almost as well, so a
    # pose more than 45 deg of heading away from the current one must earn a clear overlap gain to replace it
    best = cands[0]
    for c in cands[1:]:
        dh = abs((heading(c[0]) - heading(c0) + 180) % 360 - 180)
        need = MIN_GAIN_FLIP if dh > 45 else 0.005
        if c[1] >= start + need and c[1] > best[1]: best = c
    print(n, 'start', round(start, 4), '->', round(best[1], 4), best[2], flush=True)
    return n, best[0].tolist(), round(start, 4), round(best[1], 4), best[2]


def run(photo_dir, mask_dir, fit_dir, out):
    V, F = model(fit_dir); cj = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']
    with Pool(4) as p:
        res = p.map(job, [(photo_dir, mask_dir, n, cj[n]['cam'], V, F) for n in sorted(cj)], chunksize=1)
    cams = {n: dict(cam=c, tyres=cj[n].get('tyres', [])) for n, c, *_ in res}
    json.dump(dict(cameras=cams, reseed={n: dict(before=a, after=b, source=s) for n, _, a, b, s in res}), open(out, 'w'), indent=1)


if __name__ == '__main__':
    run(*sys.argv[1:5])
