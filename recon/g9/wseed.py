"""G9 step 2b': seed each camera from the tyres found in the photo (recon.g9.tyres) and the spec wheel positions.

For every heading (5 deg), camera height, focal length and every assignment of the found tyres to the four spec
wheels, the camera distance and image shift are solved in closed form from the tyre centres (one tyre: from its
size). The tyre score is centre residual + log size error + ellipse shape error. The best 40 are scored with the spec
proxy outline as well (recon.g9.seed splat overlap), and the best 6 are refined on the tyres (recon.g9.cameras.refine,
proxy outline at low weight). The candidates are written for the hull rounds (recon.g9.solve), which pick between
them by consistency with the other photos.

usage: python -m recon.g9.wseed MASK_DIR TYRES_JSON SEED_JSON OUT_JSON [NAME ...]
"""
import os, sys, json, itertools
import numpy as np, cv2, torch
from multiprocessing import Pool
from . import geom as G, spec as S, wheels as WH, cameras as CM, seed as SD, solve as SV

SPEC = SV.SPEC


def tyre_proj(cam, size):
    out = []
    for c, (r, w) in zip(G.wheel_centres(SPEC), G.wheel_dims(SPEC)):
        uv, z = G.project(cam, WH.tyre_points(c, r, w, 32), size)
        ctr, _ = G.project(cam, c[None], size)
        e = cv2.fitEllipse(uv[:32].astype(np.float32)) if (z > 1).all() else None
        out.append((ctr[0], e, (z > 1).all()))
    return out


def score_tyres(D, P, assign):
    """D detected ellipses, P projected (centre, ellipse) per wheel; returns (residual, s, shift)."""
    A = np.array([P[j][0] for j in assign]); B = np.array([d[:2] for d in D])
    if len(D) >= 2:
        Am, Bm = A.mean(0), B.mean(0); a, b = A - Am, B - Bm
        s = (a * b).sum() / max((a * a).sum(), 1e-9)
        if s <= 0: return 1e9, 1, 0
    else:
        e = P[assign[0]][1]
        if e is None: return 1e9, 1, 0
        s = max(D[0][2], D[0][3]) / max(max(e[1]), 1e-6); Am, Bm = A[0], B[0]
    shift = Bm - s * Am
    res = 0.0; diag = 0.0
    for d, j in zip(D, assign):
        e = P[j][1]
        if e is None: return 1e9, 1, 0
        pc = s * P[j][0] + shift; ma = max(d[2], d[3])
        res += np.hypot(*(pc - d[:2])) / ma                         # centre error in tyre sizes
        res += abs(np.log(max(d[2], d[3]) / (s * max(e[1]))))       # size
        res += abs(min(d[2], d[3]) / ma - min(e[1]) / max(e[1]))     # ellipse shape
    return res / len(D), s, shift


def seed_photo(args):
    name, mask_path, tyres = args
    torch.set_num_threads(1)
    m = cv2.imread(mask_path, 0) > 127; h, w = m.shape; size = (w, h)
    D = [np.array(t['ellipse']) for t in tyres][:2]       # the two largest: near-side tyres
    tgt = np.array([0, 0, 0.45 * SPEC['height']]); pts = G.proxy_points(SPEC, 3.0)
    cands = []
    for f_rel in (0.72, 0.9, 1.15, 1.5, 2.0):
        f = f_rel * max(w, h)
        for pitch in (2, 6, 10, 15, 21, 28, 36, 45, 56, 68):
            for yaw in range(0, 360, 5):
                R, C = G.lookat(yaw, pitch, 250.0, tgt); cam = G.cam_vec(R, C, f)
                P = tyre_proj(cam, size)
                if not D:
                    cands.append((0.0, yaw, pitch, f, 1.0, np.zeros(2))); continue
                for assign in itertools.permutations(range(4), len(D)):
                    if not all(P[j][2] for j in assign): continue
                    sc, s, sh = score_tyres(D, P, assign)
                    if sc < 1e8: cands.append((sc, yaw, pitch, f, s, sh))
    cands.sort(key=lambda c: c[0]); cands = cands[:60] if D else cands
    # convert similarity (s, shift) to a camera: distance / s about the target, principal-point shift
    out = []
    for sc, yaw, pitch, f, s, sh in cands:
        if D:
            R, C = G.lookat(yaw, pitch, 250.0 / s, tgt); cam = G.cam_vec(R, C, f)
            ct, _ = G.project(cam, tgt[None], size); c0, _ = G.project(G.cam_vec(*G.lookat(yaw, pitch, 250.0, tgt), f), tgt[None], size)
            off = s * c0[0] + sh - ct[0]; cam[8:10] = off
        else:
            continue
        uv, z = G.project(cam, pts, size)
        if (z < 20).any(): continue
        sc_px = max(w, h) / SD.LONG
        P_, _ = SD.splat(uv, z, size, 1 / sc_px)
        M = cv2.resize(m.astype(np.float32), (P_.shape[1], P_.shape[0]), interpolation=cv2.INTER_AREA) > 0.5
        iou = (P_.astype(bool) & M).sum() / max(1, (P_.astype(bool) | M).sum())
        out.append((sc - 2.0 * iou, sc, iou, yaw, pitch, f, cam))
    out.sort(key=lambda t: t[0])
    mesh = SV.proxy_mesh(SPEC); mp = G.contour_points(m, 4)
    tys = [dict(wheel=None, ok=True, points=t['points'], ellipse=t['ellipse']) for t in tyres][:2]
    res = []; seen = []
    for tot, sc, iou, yaw, pitch, f, cam in out:
        if any(abs(((yaw - y2 + 180) % 360) - 180) < 15 and abs(pitch - p2) < 10 for y2, p2 in seen): continue
        seen.append((yaw, pitch))
        # tyre assignment for refine: nearest projected wheel to each found tyre
        P = tyre_proj(cam, size); ty = []
        for t in tys:
            j = int(np.argmin([np.hypot(*(p[0] - t['ellipse'][:2])) if p[2] else 1e9 for p in P])); ty.append(dict(t, wheel=j))
        c2, loss = CM.refine(cam, size, mp, ty, SPEC, mesh, w_sil=0.15, w_tyre=1.0, iters=120)
        rep = CM.report(c2, size, m, ty, SPEC, mesh)
        res.append(dict(cam=c2.tolist(), yaw=yaw, pitch=pitch, f0=f, tyre_score=round(sc, 3), proxy_iou=round(float(iou), 3),
                        loss=round(float(loss), 3), tyres=ty, rep=rep))
        if len(res) == 6: break
    print(name, [(r['yaw'], r['pitch'], r['tyre_score'], r['rep']['tyre_rms_mean_px'], r['rep']['overlap']) for r in res], flush=True)
    return name, res


def run(mask_dir, tyres_json, seed_json, out, names=None):
    ty = json.load(open(tyres_json)); seeds = json.load(open(seed_json))
    jobs = []
    for n in sorted(ty):
        if names and n not in names: continue
        jobs.append((n, os.path.join(mask_dir, 'full_' + n + '.png'), ty[n]))
    with Pool(4) as p:
        res = dict(p.map(seed_photo, jobs, chunksize=1))
    old = json.load(open(out)) if os.path.exists(out) else {}
    old.update(res); json.dump(old, open(out, 'w'))


if __name__ == '__main__':
    run(*sys.argv[1:5], sys.argv[5:] or None)
