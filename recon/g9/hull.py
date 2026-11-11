"""G9 step 3a: symmetric visual hull from the solved cameras (generic).

Every voxel (1 in) of a box a little larger than the spec is projected into each fitted photo, and so is its mirror
image (the car is left-right symmetric, so every photo is also a photo of the other side). A voxel is kept if, in
every photo where it lands inside the frame, it is inside the cut-out or within `tol` px of its outline (the
tolerance absorbs the camera error; it is tightened as the cameras improve). The signed distance of the kept set is
smoothed and meshed (marching cubes).
"""
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes
from . import geom as G


def grid(spec, step=1.0, pad=6.0):
    L, W, H = spec['length'], spec['width'], spec['height']
    xs = np.arange(-L / 2 - pad - 6, L / 2 + pad + 6 + 1e-6, step)
    ys = np.arange(-W / 2 - pad, W / 2 + pad + 1e-6, step)
    zs = np.arange(-1.0, H + pad + 1e-6, step)
    return xs, ys, zs


def signed_px(mask):
    """+ inside / - outside distance to the outline, px."""
    m = mask.astype(bool)
    return distance_transform_edt(m) - distance_transform_edt(~m)


def carve(views, spec, step=1.0, tol=4.0, sym=True, allow=0):
    xs, ys, zs = grid(spec, step)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij'); P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    score = np.full(len(P), np.inf); bad = np.zeros(len(P), np.int16)
    for v in views:
        sd = signed_px(v['mask']); w, h = v['size']
        for Q in ((P, P * [1, -1, 1]) if sym else (P,)):
            uv, z = G.project(v['cam'], Q, (w, h))
            q = np.round(uv).astype(int); ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
            s = np.full(len(P), np.inf); s[ok] = sd[q[ok, 1], q[ok, 0]]
            score = np.minimum(score, s); bad += (s <= -tol)
    # `allow` photos may disagree (a voxel survives one bad camera; the mirrored copy of a photo counts separately)
    occ = (bad <= allow).reshape(X.shape) if allow else (score > -tol).reshape(X.shape)
    occ[:, :, zs < 0] = False
    return occ, (xs, ys, zs)


def sdf(occ, step):
    return (distance_transform_edt(~occ) - distance_transform_edt(occ)) * step     # + outside, inches


def mesh(phi, axes, smooth=1.0, level=0.0):
    xs, ys, zs = axes; step = xs[1] - xs[0]
    # pad with 'outside' so the surface closes where the shape touches the grid edge
    pad = 3; phi = np.pad(phi, pad, mode='constant', constant_values=float(np.abs(phi).max()) + 5 * step)
    xs = np.r_[xs[0] - step * np.arange(pad, 0, -1), xs, xs[-1] + step * np.arange(1, pad + 1)]
    ys = np.r_[ys[0] - step * np.arange(pad, 0, -1), ys, ys[-1] + step * np.arange(1, pad + 1)]
    zs = np.r_[zs[0] - step * np.arange(pad, 0, -1), zs, zs[-1] + step * np.arange(1, pad + 1)]
    p = gaussian_filter(phi, smooth / step) if smooth else phi
    V, F, _, _ = marching_cubes(-p, -level, spacing=(step, step, step))      # inside positive for skimage winding
    V = V + [xs[0], ys[0], zs[0]]
    return V, F[:, ::-1].copy()          # outward winding
