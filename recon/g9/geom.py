"""G9 shared geometry: camera model, projection, spec proxy, rasteriser, mask contour helpers. Generic (any car).

World frame (inches): x forward (nose +x), y to the car's left, z up, origin on the ground under the middle of the
wheelbase. Camera: x right, y down, z forward. Pinhole + one radial term k1 (observed = ideal * (1 + k1 r^2), r in
focal units), principal point at the image centre + (ox, oy).

Camera vector (10 numbers): rotation vector (3, world -> camera), camera centre C (3, inches), log f (px), k1, ox, oy.
"""
import numpy as np, torch, cv2
from scipy.spatial.transform import Rotation

T = torch.float64


def lookat(yaw, pitch, dist, target):
    """Camera on a sphere round target: yaw (deg, 0 = in front of the nose, 90 = car's left side), pitch (deg)."""
    a, p = np.radians(yaw), np.radians(pitch)
    C = np.asarray(target, float) + dist * np.array([np.cos(p) * np.cos(a), np.cos(p) * np.sin(a), np.sin(p)])
    fwd = np.asarray(target, float) - C; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    R = np.stack([right, -up, fwd])
    return R, C


def cam_vec(R, C, f, k1=0.0, ox=0.0, oy=0.0):
    return np.r_[Rotation.from_matrix(R).as_rotvec(), C, np.log(f), k1, ox, oy]


def rodrigues_t(r):
    th = torch.sqrt((r * r).sum() + 1e-18); k = r / th
    Kx = torch.stack([torch.stack([0 * th, -k[2], k[1]]), torch.stack([k[2], 0 * th, -k[0]]), torch.stack([-k[1], k[0], 0 * th])])
    return torch.eye(3, dtype=r.dtype) + torch.sin(th) * Kx + (1 - torch.cos(th)) * (Kx @ Kx)


def project_t(cam, X, size):
    """cam (10,) tensor, X (n, 3) tensor inches -> uv (n, 2) px, depth (n,)."""
    R = rodrigues_t(cam[:3]); C = cam[3:6]; f = torch.exp(cam[6]); k1 = cam[7]
    Xc = (X - C) @ R.T; z = Xc[:, 2]
    zs = torch.where(z > 1.0, z, torch.ones_like(z))
    xn, yn = Xc[:, 0] / zs, Xc[:, 1] / zs; g = 1 + k1 * (xn * xn + yn * yn)
    u = f * xn * g + size[0] / 2 + cam[8]; v = f * yn * g + size[1] / 2 + cam[9]
    return torch.stack([u, v], 1), z


def project(cam, X, size):
    uv, z = project_t(torch.as_tensor(cam, dtype=T), torch.as_tensor(X, dtype=T), size)
    return uv.numpy(), z.numpy()


def cam_centre(cam):
    return np.asarray(cam[3:6], float)


def view_dir(cam):
    R = Rotation.from_rotvec(cam[:3]).as_matrix(); return R[2]


# ---------------------------------------------------------------- spec proxy (only the spec numbers, no car shape)
def wheel_centres(spec):
    rf, rr = spec['tyre_f']['diameter'] / 2, spec['tyre_r']['diameter'] / 2
    a = spec['wheelbase'] / 2
    return np.array([[a, spec['track_f'] / 2, rf], [a, -spec['track_f'] / 2, rf], [-a, spec['track_r'] / 2, rr], [-a, -spec['track_r'] / 2, rr]])


def wheel_dims(spec):
    return [(spec['tyre_f']['diameter'] / 2, spec['tyre_f']['width'])] * 2 + [(spec['tyre_r']['diameter'] / 2, spec['tyre_r']['width'])] * 2


def proxy_occ(spec, X, Y, Z):
    L, W, H = spec['length'], spec['width'], spec['height']
    lower = (Z >= 0.18 * H) & (Z <= 0.6 * H) & (np.abs(Y) <= W / 2 - (np.maximum(0, Z - 0.45 * H)) * 0.4)
    lower &= np.abs(X) <= L / 2 - np.maximum(0, (Z - 0.35 * H)) * 0.8
    cab = (np.abs(X + 0.05 * L) <= 0.2 * L) & (np.abs(Y) <= 0.375 * W) & (Z <= H) & (Z >= 0)
    occ = lower | cab
    for (c, (r, w)) in zip(wheel_centres(spec), wheel_dims(spec)):
        occ |= ((X - c[0]) ** 2 + (Z - c[2]) ** 2 <= r * r) & (np.abs(np.abs(Y) - abs(c[1])) <= w / 2)
    return occ


def proxy_points(spec, step=2.0):
    """A generic car-sized blob from the spec numbers only: a lower body box (full L x W, up to 60 % of H), a cabin
    (40 % of L, 75 % of W, up to H) and the four tyres, as surface sample points. Used only to seed the camera search."""
    L, W, H = spec['length'], spec['width'], spec['height']
    xs = np.arange(-L / 2, L / 2 + 1e-6, step); ys = np.arange(-W / 2, W / 2 + 1e-6, step); zs = np.arange(0, H + 1e-6, step)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    lower = (Z >= 0.18 * H) & (Z <= 0.6 * H) & (np.abs(Y) <= W / 2 - (np.maximum(0, Z - 0.45 * H)) * 0.4)
    lower &= np.abs(X) <= L / 2 - np.maximum(0, (Z - 0.35 * H)) * 0.8
    cab = (np.abs(X + 0.05 * L) <= 0.2 * L) & (np.abs(Y) <= 0.375 * W) & (Z <= H)
    occ = lower | cab
    for (c, (r, w)) in zip(wheel_centres(spec), wheel_dims(spec)):
        occ |= ((X - c[0]) ** 2 + (Z - c[2]) ** 2 <= r * r) & (np.abs(np.abs(Y) - abs(c[1])) <= w / 2)
    from scipy.ndimage import binary_erosion
    surf = occ & ~binary_erosion(occ)
    return np.stack([X[surf], Y[surf], Z[surf]], 1)


# ---------------------------------------------------------------- raster helpers
def raster_mesh(V2, z, F, size, ids=False):
    """Painter's-algorithm rasteriser: projected vertices V2 (n, 2), depth z (n,), faces F. Returns a mask (or a face id
    buffer, -1 = empty) of the given size. Faces behind the camera are skipped."""
    w, h = size
    out = np.full((h, w), -1, np.int32) if ids else np.zeros((h, w), np.uint8)
    zf = z[F].mean(1); good = (z[F] > 1).all(1)
    order = np.argsort(-zf)
    P = np.round(V2[F] * 4).astype(np.int32)          # 2 bits of sub-pixel precision
    for i in order:
        if not good[i]: continue
        if ids:
            cv2.fillConvexPoly(out, P[i], int(i), lineType=cv2.LINE_8, shift=2)
        else:
            cv2.fillConvexPoly(out, P[i], 1, lineType=cv2.LINE_8, shift=2)
    return out


def raster_mask_fast(V2, z, F, size):
    """Silhouette only (no depth order needed): fill all front triangles at once."""
    w, h = size; out = np.zeros((h, w), np.uint8)
    good = (z[F] > 1).all(1)
    P = np.round(V2[F[good]] * 4).astype(np.int32)
    for q in P: cv2.fillConvexPoly(out, q, 1, lineType=cv2.LINE_8, shift=2)
    return out


def contour_points(mask, step=4, drop_border=3):
    """Outer contour of a mask, every `step` px, without points on the image border (crops are not outlines)."""
    c, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not c: return np.zeros((0, 2))
    p = np.concatenate([q[:, 0] for q in c], 0).astype(float)[::step]
    h, w = mask.shape
    keep = (p[:, 0] > drop_border) & (p[:, 1] > drop_border) & (p[:, 0] < w - 1 - drop_border) & (p[:, 1] < h - 1 - drop_border)
    return p[keep]


def iou_in_frame(a, b):
    a = a.astype(bool); b = b.astype(bool); return float((a & b).sum() / max(1, (a | b).sum()))
