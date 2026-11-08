"""G9 step 2b: find each visible tyre in a photo (generic: every car has four tyres at the spec wheelbase / track).

With the current camera, every tyre whose outer face looks towards the camera is projected (a cylinder of the spec
tyre diameter and width). SAM 2.1 is prompted with that box and its centre point; the outline it returns is clipped
to the car cut-out, the bottom 12 % (ground contact and shadow) is dropped, and an ellipse is fitted. A detection is
kept only if it is a plausible tyre: ellipse axis ratio >= 0.3, area within x0.4..x2.5 of the prediction, centre
within 0.8 tyre radii of it. The kept ellipses are the camera solve's point constraints (recon.g9.cameras).
"""
import numpy as np, cv2
from . import geom as G


def tyre_points(c, r, w, n=48):
    """3-D points on the two rims of a tyre cylinder (axis along y)."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.stack([r * np.cos(a), np.zeros(n), r * np.sin(a)], 1)
    s = np.sign(c[1]) or 1.0
    return np.concatenate([c + ring + [0, s * w / 2, 0], c + ring - [0, s * w / 2, 0]])


def visible_tyres(cam, spec, size, margin=0.02, any_face=False):
    C = G.cam_centre(cam); out = []
    for i, (c, (r, w)) in enumerate(zip(G.wheel_centres(spec), G.wheel_dims(spec))):
        n = np.array([0, np.sign(c[1]), 0]); face = c + n * w / 2
        if not any_face and np.dot(C - face, n) <= 0.15 * np.linalg.norm(C - face): continue      # outer face must look at the camera
        uv, z = G.project(cam, tyre_points(c, r, w), size)
        if (z < 5).any(): continue
        lo, hi = uv.min(0), uv.max(0)
        if lo[0] < -margin * size[0] or lo[1] < -margin * size[1] or hi[0] > size[0] * (1 + margin) or hi[1] > size[1] * (1 + margin): continue
        out.append((i, uv))
    return out


def detect_many(img, carmask, cams, spec, sam):
    """Tyres for several candidate cameras with ONE SAM image encoding (box prompts only)."""
    size = (img.shape[1], img.shape[0]); jobs = []
    for k, cam in enumerate(cams):
        for i, uv in visible_tyres(cam, spec, size):
            lo, hi = uv.min(0), uv.max(0); c = (lo + hi) / 2; half = (hi - lo) / 2 * 1.25
            box = [max(0, c[0] - half[0]), max(0, c[1] - half[1]), min(size[0] - 1, c[0] + half[0]), min(size[1] - 1, c[1] + half[1])]
            if box[2] - box[0] < 8 or box[3] - box[1] < 8: continue
            jobs.append((k, i, uv, box))
    out = [[] for _ in cams]
    if not jobs: return out
    r = sam(img, bboxes=[j[3] for j in jobs], verbose=False)[0]
    ms = r.masks.data.cpu().numpy() > 0.5
    for (k, i, uv, box), m in zip(jobs, ms):
        d = fit_tyre(m & carmask, uv, i)
        if d: out[k].append(d)
    return out


def fit_tyre(m, uv, i):
    hull = cv2.convexHull(uv.astype(np.float32))[:, 0]
    lo, hi = uv.min(0), uv.max(0); c = (lo + hi) / 2; half = (hi - lo) / 2
    if m.sum() < 50: return None
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    p = max(cs, key=cv2.contourArea)[:, 0].astype(np.float32)
    y0, y1 = p[:, 1].min(), p[:, 1].max(); p = p[p[:, 1] < y1 - 0.12 * (y1 - y0)]
    if len(p) < 20: return None
    (ex, ey), (a, b), ang = cv2.fitEllipse(p)
    pred_area = cv2.contourArea(hull); area = np.pi * a * b / 4
    ok = min(a, b) / max(a, b) >= 0.3 and 0.4 <= area / max(pred_area, 1) <= 2.5 and np.hypot(ex - c[0], ey - c[1]) <= 0.8 * max(half)
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False); ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    E = np.stack([ex + a / 2 * np.cos(t) * ca - b / 2 * np.sin(t) * sa, ey + a / 2 * np.cos(t) * sa + b / 2 * np.sin(t) * ca], 1)
    return dict(wheel=i, ok=bool(ok), ellipse=[float(ex), float(ey), float(a), float(b), float(ang)],
                area_ratio=round(float(area / max(pred_area, 1)), 3), points=E.tolist())


def detect(img, carmask, cam, spec, sam):
    size = (img.shape[1], img.shape[0]); found = []
    for i, uv in visible_tyres(cam, spec, size):
        hull = cv2.convexHull(uv.astype(np.float32))[:, 0]
        lo, hi = uv.min(0), uv.max(0); c = (lo + hi) / 2; half = (hi - lo) / 2 * 1.3
        box = [max(0, c[0] - half[0]), max(0, c[1] - half[1]), min(size[0] - 1, c[0] + half[0]), min(size[1] - 1, c[1] + half[1])]
        cen = uv[:len(uv) // 2].mean(0)
        r = sam(img, bboxes=[box], points=[[[float(cen[0]), float(cen[1])]]], labels=[[1]], verbose=False)[0]
        ms = r.masks.data.cpu().numpy() > 0.5
        m = (ms[0] if ms.ndim == 3 else ms) & carmask
        if m.sum() < 50: continue
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        p = max(cs, key=cv2.contourArea)[:, 0].astype(np.float32)
        y0, y1 = p[:, 1].min(), p[:, 1].max(); p = p[p[:, 1] < y1 - 0.12 * (y1 - y0)]
        if len(p) < 20: continue
        (ex, ey), (a, b), ang = cv2.fitEllipse(p)
        pred_area = cv2.contourArea(hull); area = np.pi * a * b / 4
        ok = min(a, b) / max(a, b) >= 0.3 and 0.4 <= area / max(pred_area, 1) <= 2.5 and \
            np.hypot(ex - c[0], ey - c[1]) <= 0.8 * max(half) / 1.3
        t = np.linspace(0, 2 * np.pi, 72, endpoint=False); ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        E = np.stack([ex + a / 2 * np.cos(t) * ca - b / 2 * np.sin(t) * sa, ey + a / 2 * np.cos(t) * sa + b / 2 * np.sin(t) * ca], 1)
        found.append(dict(wheel=i, ok=bool(ok), ellipse=[float(ex), float(ey), float(a), float(b), float(ang)],
                          area_ratio=round(float(area / max(pred_area, 1)), 3), points=E.tolist()))
    return found
