"""Camera model shared with recon.g9 (numpy only, no torch): 10-number vector = rotation vector (world -> camera),
camera centre (inches), log focal (px), radial k1, principal-point offset (px). Also reads recon cameras.json rows."""
import numpy as np, cv2
from scipy.spatial.transform import Rotation


def from_row(row):
    """cameras.json row (recon.g9.holdout.row) -> 10-vector."""
    return np.r_[row['rotation_vector'], row['camera_centre_in'], np.log(row['focal_px']), row.get('k1', 0.0), row.get('principal_offset_px', [0, 0])]


def load_cameras(path):
    import json
    d = json.load(open(path))['cameras']
    return {n: from_row(r) for n, r in d.items()}, {n: r.get('role', 'fitted') for n, r in d.items()}


def project(cam, X, centre=(0.0, 0.0)):
    """X (n,3) inches -> uv (n,2) px relative to an arbitrary image centre, depth (n,). The image size only shifts every
    projection by the same constant, so comparisons between two renders do not need it."""
    cam = np.asarray(cam, float)
    R = Rotation.from_rotvec(cam[:3]).as_matrix(); Xc = (np.asarray(X, float) - cam[3:6]) @ R.T; z = Xc[:, 2]
    zs = np.where(z > 1.0, z, 1.0); xn, yn = Xc[:, 0] / zs, Xc[:, 1] / zs; g = 1 + cam[7] * (xn * xn + yn * yn); f = np.exp(cam[6])
    return np.stack([f * xn * g + centre[0] + cam[8], f * yn * g + centre[1] + cam[9]], 1), z


def silhouettes(V, F, cams, pad=0.15, max_px=1400):
    """Render one or more meshes' silhouettes on ONE shared canvas per camera list so they can be compared pixel to
    pixel. cams: list of 10-vectors (one per mesh in V/F lists). Returns list of bool masks and the pixel scale (px of
    the photo per canvas px)."""
    uvs = []
    for Vi, Fi, c in zip(V, F, cams):
        uv, z = project(c, Vi); uvs.append((uv, z, Fi))
    allp = np.concatenate([u[(z > 1)] for u, z, _ in uvs]); lo, hi = allp.min(0), allp.max(0); span = hi - lo
    lo = lo - pad * span; span = span * (1 + 2 * pad); s = max_px / span.max(); size = (int(span[0] * s) + 2, int(span[1] * s) + 2)
    out = []
    for uv, z, Fi in uvs:
        m = np.zeros((size[1], size[0]), np.uint8); good = (z[Fi] > 1).all(1)
        P = np.round((uv[Fi[good]] - lo) * s * 4).astype(np.int32)
        for q in P: cv2.fillConvexPoly(m, q, 1, lineType=cv2.LINE_8, shift=2)
        out.append(m.astype(bool))
    return out, 1 / s


def iou(a, b):
    return float((a & b).sum() / max(1, (a | b).sum()))


def reproject_px(Xs, camA, camB):
    """How far (px, in the photo) the same 3-D points land under two camera estimates: camera drift on fixed points."""
    a, _ = project(camA, Xs); b, _ = project(camB, Xs)
    return np.linalg.norm(a - b, axis=1)
