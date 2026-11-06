"""Silhouette rasterisation and comparison in the solved photo cameras."""
import numpy as np, cv2
from recon.photoset import pose

M = 0.0254


def raster(mesh_m, v, scale=1.0):
    """Binary silhouette of a mesh (metres, camera frame) in view v at `scale` of the photo resolution."""
    w, h = v['size']; W, Hh = int(round(w * scale)), int(round(h * scale))
    uv, z = pose.project(mesh_m.vertices, v['K'], v['R'], v['t'])
    uv = uv * scale
    F = mesh_m.faces; ok = (z[F] > 0.05).all(1)
    tri = np.round(uv[F[ok]] * 4).astype(np.int32)           # 2 bits of sub-pixel precision
    img = np.zeros((Hh, W), np.uint8)
    fill_tris(img, tri)
    return img.astype(bool)


def fill_tris(img, tri):
    """Union of triangles (fixed point, 2 fractional bits). cv2.fillPoly with many polygons uses the even-odd rule, so
    overlapping front/back faces cancelled and left holes; each triangle is filled on its own instead."""
    for t in tri: cv2.fillConvexPoly(img, t, 1, lineType=cv2.LINE_8, shift=2)
    return img


def iou(a, b):
    u = (a | b).sum(); return float((a & b).sum() / u) if u else 1.0


def extents(sil):
    ys, xs = np.nonzero(sil); return np.array([xs.min(), xs.max(), ys.min(), ys.max()], float)


def compare(a, b):
    """a = model, b = target. Returns IoU, 1 - IoU (%), and bbox width/height difference (% of target)."""
    ea, eb = extents(a), extents(b)
    wa, ha = ea[1] - ea[0], ea[3] - ea[2]; wb, hb = eb[1] - eb[0], eb[3] - eb[2]
    i = iou(a, b)
    return {'iou': i, 'mismatch_pct': 100 * (1 - i), 'width_diff_pct': 100 * (wa - wb) / wb, 'height_diff_pct': 100 * (ha - hb) / hb}


def contour_pts(sil_img, n=240):
    """n points evenly spaced along the outer contour of a binary image (x, y pixels)."""
    import cv2
    c, _ = cv2.findContours(sil_img.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(c, key=len)[:, 0, :].astype(float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    q = np.linspace(0, d[-1], n, endpoint=False)
    return np.c_[np.interp(q, d, c[:, 0]), np.interp(q, d, c[:, 1])]


def outline_dev(model, target):
    """Symmetric outline deviation between two silhouettes, as % of the target's projected length (bbox diagonal
    is not used: length = larger bbox side). Returns mean and 90th percentile of both directions combined."""
    import cv2
    def dt(img): return cv2.distanceTransform((~edge(img)).astype(np.uint8), cv2.DIST_L2, 5)
    def edge(img):
        e = np.zeros(img.shape, bool); c, _ = cv2.findContours(img.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for k in c: e[k[:, 0, 1], k[:, 0, 0]] = True
        return e
    pa = contour_pts(model, 400); pb = contour_pts(target, 400)
    da = dt(target)[np.clip(pa[:, 1].astype(int), 0, model.shape[0] - 1), np.clip(pa[:, 0].astype(int), 0, model.shape[1] - 1)]
    db = dt(model)[np.clip(pb[:, 1].astype(int), 0, model.shape[0] - 1), np.clip(pb[:, 0].astype(int), 0, model.shape[1] - 1)]
    e = extents(target); size = max(e[1] - e[0], e[3] - e[2])
    d = np.r_[da, db] / size * 100
    return {'mean_pct': float(d.mean()), 'p90_pct': float(np.percentile(d, 90)), 'max_pct': float(d.max())}
