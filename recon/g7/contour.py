"""G7 Contour match: model outline and body lines against every photo, in that photo's fitted camera.

  overlay      red = model sticks out of the photo's car, green = model falls short (the photo's car is there and
               the model isn't), grey = both. Drawn over the photo.
  overlap      intersection over union of the model's outline and the photo cut-out (full car: body, wheels, mirrors)
  lines        each named body line is a 3D curve on the model, projected into the photos that see it, and compared
               with the same line found in the photo (outline points or paint edges); distances are converted to
               inches with the camera's pixel footprint at the line's depth.
  profiles     side / front / rear top contours compared column by column at named stations (fender peaks, the
               hood dip, the haunches, the tail).
"""
import os, json
import numpy as np, cv2, trimesh
from recon.photoset import pose
from ..gt40_body import sil as SIL
from . import render as RD

IN = 0.0254


def fitted_views(photo_dir, fit, cut_dir):
    """Views with the fitted cameras (K, R, t, C) and the full / body cut-outs."""
    out = []
    for f, prm in fit['cams'].items():
        p = os.path.join(photo_dir, f); full = cv2.imread(os.path.join(cut_dir, 'full_' + f), 0) > 127
        body = cv2.imread(os.path.join(cut_dir, 'body_' + f), 0) > 127; h, w = full.shape
        K, R, t, C = RD.numpy_camera(prm, (w, h))
        pos = f.split('_')[3][:2]
        out.append(dict(file=f, pos=pos, path=p, size=(w, h), K=K, R=R, t=t, C=C, mask=body, full=full, body=body, prm=prm))
    return out


def raster(mesh_m, v):
    return SIL.raster(mesh_m, v)


def overlay(v, model, target, title=None):
    img = cv2.imread(v['path']).astype(np.float32)
    both = model & target; out_ = model & ~target; short = target & ~model
    img[both] = img[both] * 0.55 + np.array([200, 200, 200]) * 0.45
    img[out_] = img[out_] * 0.25 + np.array([0, 0, 255]) * 0.75
    img[short] = img[short] * 0.25 + np.array([0, 210, 0]) * 0.75
    img = np.clip(img, 0, 255).astype(np.uint8)
    for m, col in ((target, (255, 255, 255)),):
        c, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, c, -1, col, 1)
    if title:
        cv2.rectangle(img, (0, 0), (img.shape[1], 44), (0, 0, 0), -1)
        cv2.putText(img, title, (12, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))


def footprint_in(v, depth_m):
    """Inches per photo pixel at a depth (metres)."""
    return depth_m / v['K'][0, 0] / IN


def outline_dist_in(model, target, v, mesh_m):
    """Per-outline-point distances (in) both ways, with the pixel footprint at the car's median depth."""
    _, z = pose.project(mesh_m.vertices, v['K'], v['R'], v['t'])
    fp = footprint_in(v, float(np.median(z)))
    def edge(img):
        e = np.zeros(img.shape, np.uint8); c, _ = cv2.findContours(img.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(e, c, -1, 1, 1); return e.astype(bool)
    ea, eb = edge(model), edge(target)
    da = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 5)[ea] * fp
    db = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, 5)[eb] * fp
    return da, db, fp


def top_profile(mask, cols):
    """Topmost mask row in each column (nan where empty)."""
    out = []
    for c in cols:
        c = int(round(c))
        if c < 0 or c >= mask.shape[1]: out.append(np.nan); continue
        r = np.nonzero(mask[:, c])[0]; out.append(float(r.min()) if len(r) else np.nan)
    return np.array(out)


def side_profile(mask, rows, side):
    out = []
    for r in rows:
        r = int(round(r))
        if r < 0 or r >= mask.shape[0]: out.append(np.nan); continue
        c = np.nonzero(mask[r])[0]
        out.append(float((c.min() if side < 0 else c.max())) if len(c) else np.nan)
    return np.array(out)
