"""G14 step 19 (issue #76): windows from whole-window photo segments.

Darkness alone finds glass only in patches (windscreens reflect the sky, interiors show seats and frames), so a glass
part read from it is ragged. Here each rough window patch (recon.g9.build.photo_glass) is projected into every fitted
photo that sees it, and SAM is prompted with one point there: it returns the whole window, with the frame edge as its
border. A face is glass where the photos that see it face-on put it inside such a window segment.

Generic: photos, cut-outs and solved cameras only; no car part, colour or size is named. A segment counts as a window
only when it is grey (low colour), not a roundel or plate (white and black together), and small next to the car.
"""
import os
import numpy as np, cv2, trimesh
from ..g9 import geom as G, paint as PT

SIZE = 1024


def prompts(V, F, sel, min_area=40.0):
    """one surface point per connected piece of the rough selection (the vertex nearest the piece's centre)"""
    tm = trimesh.Trimesh(V, F[sel], process=False); tm.merge_vertices()
    out = []
    for c in tm.split(only_watertight=False):
        if c.area < min_area: continue
        out.append(c.vertices[np.argmin(np.linalg.norm(c.vertices - c.vertices.mean(0), axis=1))])
    return np.array(out)


def window_segments(pred, img, car, pts, upper=None):
    """whole-window masks (full resolution) from SAM prompted at the image points pts"""
    sc = SIZE / max(img.shape[:2]); im = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    carS = cv2.resize(car.astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    lab = PT.lab(im); A = carS.sum(); pred.set_image(im); out = np.zeros(im.shape[:2], bool)
    upS = None if upper is None else cv2.resize(upper.astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    body = np.median(lab[carS], 0)        # the car's main paint: a segment that looks like it is a panel, not glass
    for p in pts:
        r = pred(points=[[[float(p[0] * sc), float(p[1] * sc)]]], labels=[[1]], multimask_output=True)[0]
        best = None
        for mk in r.masks.data.cpu().numpy().astype(bool):
            if mk.shape != im.shape[:2]: mk = cv2.resize(mk.astype(np.uint8), (im.shape[1], im.shape[0])) > 0
            mk &= carS
            if not mk.any() or mk.sum() > float(os.environ.get('G14_WIN_MAXFRAC', 0.15)) * A: continue
            px = lab[mk]; C = np.hypot(px[:, 1], px[:, 2]); L = px[:, 0]
            if np.median(C) >= float(os.environ.get('G14_WIN_CHROMA', 20)): continue
            if ((L > 78) & (C < 12)).mean() > 0.25 and (L < 25).mean() > 0.1: continue      # roundel / plate
            # glass is in the upper body: a segment reaching well down the side (a whole door) is a panel
            if upS is not None and upS[mk].mean() < float(os.environ.get('G14_WIN_UPPER', 0.7)): continue
            if np.linalg.norm(np.median(px, 0) - body) < float(os.environ.get('G14_WIN_BODY_DE', 0)): continue
            if best is None or mk.sum() > best.sum(): best = mk
        if best is not None: out |= best
    return cv2.resize(out.astype(np.uint8), (car.shape[1], car.shape[0]), interpolation=cv2.INTER_NEAREST) > 0


def sam_glass(views, V, F, cand, seed_sel, debug_dir=None):
    """glass faces: candidates the photos that see them face-on place inside whole-window segments (share >= G14_WIN_SHARE)"""
    from ..g14.features import predictor
    pred = predictor(); P = prompts(V, F, seed_sel)
    Fc = V[F].mean(1); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    nf /= np.linalg.norm(nf, axis=1, keepdims=True) + 1e-12
    hit = np.zeros(len(F)); wt = np.zeros(len(F))
    for v in views:
        cam, size, m = v['cam'], v['size'], v['mask'] > 0
        ids, zv = PT.depth_buffer(cam, V, F, size)
        uv, z = G.project(cam, P, size); q = np.round(uv).astype(int); pts = []
        for (x, y), zz in zip(q, z):
            if 0 <= x < size[0] and 0 <= y < size[1] and m[y, x] and ids[y, x] >= 0 and abs(zv[F[ids[y, x]]].mean() - zz) < 3:
                pts.append((x, y))
        if not pts: continue
        win = window_segments(pred, v['img'], m, pts)
        if debug_dir:
            o = v['img'].copy(); o[win] = (0.4 * o[win] + 0.6 * np.array([0, 255, 0])).astype(np.uint8)
            cv2.imwrite(os.path.join(debug_dir, 'windows_' + v['name'] + '.jpg'), cv2.resize(o, None, fx=0.35, fy=0.35))
        idx = np.nonzero(cand)[0]; p, zf = G.project(cam, Fc[idx], size); qq = np.round(p).astype(int)
        ok = (zf > 1) & (qq[:, 0] >= 0) & (qq[:, 1] >= 0) & (qq[:, 0] < size[0]) & (qq[:, 1] < size[1]); idx, qq = idx[ok], qq[ok]
        vis = ids[qq[:, 1], qq[:, 0]] == idx
        vd = G.cam_centre(cam) - Fc[idx]; cosv = (nf[idx] * vd).sum(1) / np.linalg.norm(vd, axis=1)
        vis &= cosv > 0.3; idx, qq, cosv = idx[vis], qq[vis], cosv[vis]
        hit[idx] += cosv * win[qq[:, 1], qq[:, 0]]; wt[idx] += cosv
        print('windows:', v['name'], 'prompts', len(pts), 'window px', int(win.sum()), flush=True)
    share = hit / np.maximum(wt, 1e-9)
    return cand & (wt > 0.5) & (share >= float(os.environ.get('G14_WIN_SHARE', 0.5)))
