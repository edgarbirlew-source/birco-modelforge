"""Panel refit: replace a lumpy AI-generated side panel with a clean, editable surface that follows it.

The fender's outer skin is treated as a smooth lateral surface x = f(z, y) over its side outline. f is a smoothing
bivariate spline fitted to the AI mesh points (noise and dents averaged out, the overall form kept). The wheel arch
is cut as an exact circle from the photo-detected wheel centre, so the lip is crisp, and becomes an edit parameter.
Outputs a regular quad grid (triangulated) with the arch trimmed out, plus fit statistics.
"""
import numpy as np, trimesh
from scipy.interpolate import SmoothBivariateSpline
from scipy.spatial import cKDTree


def refit_side_panel(part, arch_c, arch_r, side=-1, res=0.025, smooth_mm=6.0, flare_m=0.0, lip_w=0.06):
    V, F, N = part.vertices, part.faces, part.face_normals
    skin = np.abs(N[:, 0]) > 0.25   # AI meshes have inconsistent winding: use |n|                                  # outward-facing side skin only
    sk = part.submesh([np.nonzero(skin)[0]], append=True)
    P, _ = trimesh.sample.sample_surface_even(sk, 40000, seed=0)     # dense, even sampling of the AI skin
    if len(P) < 50: raise RuntimeError('too few skin faces')
    # outermost layer only: AI meshes nest inner wheel-well / liner surfaces behind the skin
    cell = 0.03; key = np.floor(P[:, [2, 1]] / cell).astype(int)
    order = np.lexsort((-(P[:, 0] * side), key[:, 1], key[:, 0]))
    k2 = key[order]; first = np.r_[True, np.any(k2[1:] != k2[:-1], axis=1)]
    P = P[order][first]
    z, y, x = P[:, 2], P[:, 1], P[:, 0]
    keep = np.hypot(z - arch_c[0], y - arch_c[1]) > arch_r * 0.98
    z, y, x = z[keep], y[keep], x[keep]
    # outer skin surface on a regular panel grid: per cell, the outermost lateral position (inner junk ignored);
    # cells far inside the local outer envelope (> 0.12 m) are dropped; then normalised Gaussian smoothing removes
    # dents at the ~4 cm scale and nearest-neighbour fill closes pin holes. No global polynomial (cannot run away).
    from scipy.ndimage import gaussian_filter, binary_closing, binary_fill_holes, maximum_filter, distance_transform_edt
    zg = np.arange(z.min(), z.max() + res, res); yg = np.arange(y.min(), y.max() + res, res)
    Z, Y = np.meshgrid(zg, yg)
    iz = np.clip(((z - zg[0]) / res).round().astype(int), 0, len(zg) - 1); iy = np.clip(((y - yg[0]) / res).round().astype(int), 0, len(yg) - 1)
    O = np.full(Z.shape, -np.inf); np.maximum.at(O, (iy, iz), x * side)          # outermost (positive = outboard)
    has = np.isfinite(O)
    env = maximum_filter(np.where(has, O, -np.inf), size=7)
    good = has & (O > env - 0.12)
    inside = binary_fill_holes(binary_closing(good, iterations=2))
    # fill values: nearest good cell, then smooth with a normalised kernel
    Of = np.where(good, O, 0.0); _, (ni, nj) = distance_transform_edt(~good, return_indices=True); Of = Of[ni, nj]
    sig = 0.04 / res
    Xs = side * gaussian_filter(Of, sig)
    resid = (x * side) - (Xs * side)[iy, iz]
    resid = resid[good[iy, iz] & (np.abs(resid) < 0.5)]
    d_arch = np.hypot(Z - arch_c[0], Y - arch_c[1])
    inside &= d_arch >= arch_r
    X = Xs
    # parametric flare: lip pushed outward with a smooth ramp over lip_w from the arch edge
    ramp = np.clip(1 - (d_arch - arch_r) / lip_w, 0, 1) ** 2
    X = X + side * flare_m * ramp
    # snap the arch boundary row exactly onto the circle (crisp lip)
    idx = -np.ones(Z.shape, int); verts = []
    for i in range(Z.shape[0]):
        for j in range(Z.shape[1]):
            if inside[i, j]:
                zz, yy = Z[i, j], Y[i, j]
                if d_arch[i, j] < arch_r + res:                     # boundary ring -> project to the circle
                    a = np.arctan2(yy - arch_c[1], zz - arch_c[0]); zz, yy = arch_c[0] + arch_r * np.cos(a), arch_c[1] + arch_r * np.sin(a)
                idx[i, j] = len(verts); verts.append((X[i, j], yy, zz))
    faces = []
    for i in range(Z.shape[0] - 1):
        for j in range(Z.shape[1] - 1):
            a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]
            if min(a, b, c, d) >= 0: faces += [(a, b, c), (a, c, d)]
            elif min(a, b, c) >= 0: faces.append((a, b, c))
            elif min(a, c, d) >= 0: faces.append((a, c, d))
    m = trimesh.Trimesh(np.array(verts), np.array(faces), process=True)
    # outward orientation
    if (m.face_normals[:, 0] * side).mean() < 0: m.invert()
    # thickness: a real panel has two skins; give it 1.5 mm so it renders solid from inside the well
    stats = {'ai_points': int(len(z)), 'fit_rms_mm': round(float(np.sqrt((resid ** 2).mean()) * 1000), 2),
             'fit_p95_mm': round(float(np.percentile(np.abs(resid), 95) * 1000), 2), 'grid_res_mm': res * 1000,
             'arch_radius_m': round(float(arch_r), 4), 'flare_m': flare_m, 'faces': int(len(m.faces)),
             'params': {'arch_radius_m': float(arch_r), 'arch_centre_zy': [float(arch_c[0]), float(arch_c[1])], 'flare_m': flare_m, 'lip_width_m': lip_w}}
    return m, stats
