"""G9 surface measures on a triangle mesh (generic, used on G9 and on the G6 GLB alike so the comparison is fair).

roughness  the mesh is sampled as orthographic height fields on a 1 in grid: from above (z over x, y), from the left
           side (y over x, z) and from the front (y over z... x over y, z). Third differences along each grid axis
           (the change of curvature between neighbouring inches) are taken where all four samples hit the same
           surface sheet and the surface is within 50 deg of facing the view (steep flanks are measured by the other
           views). p95 over all views, inches. A lumpy skin (fitting noise) raises it; smooth curvature does not.
zebra      isophote stripes of the reflection of a striped environment, rendered from the height field normals.
"""
import numpy as np


def zbuffer(V, F, axes, res=1.0, lo=None, hi=None):
    """Orthographic max-height raster: project on axes (a, b), height along the third axis c (max = nearest to a
    viewer at +c). Returns grid coordinates and height (nan = miss)."""
    a, b, c = axes
    P = V[:, [a, b]]; H = V[:, c]
    lo = P.min(0) - 1 if lo is None else lo; hi = P.max(0) + 1 if hi is None else hi
    ga = np.arange(lo[0], hi[0] + 1e-9, res); gb = np.arange(lo[1], hi[1] + 1e-9, res)
    Z = np.full((len(ga), len(gb)), -np.inf)
    T = P[F]; HT = H[F]
    tmin = np.floor((T.min(1) - lo) / res).astype(int); tmax = np.ceil((T.max(1) - lo) / res).astype(int)
    ext = (tmax - tmin).max(1)
    for size in np.unique(ext):
        sel = np.nonzero(ext == size)[0]
        if len(sel) == 0: continue
        n = int(size) + 1
        oa, ob = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); oa = oa.ravel(); ob = ob.ravel()
        ch = max(50, int(1.5e6 // (n * n)))
        for k in range(0, len(sel), ch):
            s = sel[k:k + ch]
            ia = tmin[s, 0][:, None] + oa[None]; ib = tmin[s, 1][:, None] + ob[None]
            pa = lo[0] + ia * res; pb = lo[1] + ib * res
            t = T[s]; x0, y0 = t[:, 0, 0][:, None], t[:, 0, 1][:, None]; x1, y1 = t[:, 1, 0][:, None], t[:, 1, 1][:, None]
            x2, y2 = t[:, 2, 0][:, None], t[:, 2, 1][:, None]
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            den = np.where(np.abs(den) < 1e-12, 1e-12, den)
            w0 = ((y1 - y2) * (pa - x2) + (x2 - x1) * (pb - y2)) / den
            w1 = ((y2 - y0) * (pa - x2) + (x0 - x2) * (pb - y2)) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9) & (ia >= 0) & (ib >= 0) & (ia < len(ga)) & (ib < len(gb))
            h = w0 * HT[s, 0][:, None] + w1 * HT[s, 1][:, None] + w2 * HT[s, 2][:, None]
            ii, jj, hh = ia[inside], ib[inside], h[inside]
            np.maximum.at(Z, (ii, jj), hh)
    Z[~np.isfinite(Z)] = np.nan
    return ga, gb, Z


def third_diff(Z, res, max_slope=1.19):
    """|third difference| along both axes where the 4-sample stencil is valid and not steep (tan 50 deg)."""
    out = []
    for ax in (0, 1):
        Zm = np.moveaxis(Z, ax, 0)
        d1 = np.diff(Zm, axis=0) / res
        d3 = np.diff(Zm, n=3, axis=0)
        ok = np.isfinite(d3)
        steep = np.zeros_like(ok)
        for k in range(3): steep |= ~(np.abs(d1[k:k + d3.shape[0]]) <= max_slope)
        # a jump between sheets (edge of a panel, a gap) is not roughness
        jump = np.zeros_like(ok)
        for k in range(3): jump |= np.abs(d1[k:k + d3.shape[0]]) > 3
        out.append(np.abs(d3[ok & ~steep & ~jump]))
    return np.concatenate(out)


def roughness(V, F, res=1.0, exclude=None):
    """exclude = (V, F) of solids whose footprint is left out (the openings cut for real parts: a pocket's rim is a
    designed edge, not a lumpy panel). The footprint is grown by 2 grid cells."""
    vals = {}
    for name, axes, sign in (('top', (0, 1, 2), 1), ('left', (0, 2, 1), 1), ('right', (0, 2, 1), -1), ('front', (1, 2, 0), 1), ('rear', (1, 2, 0), -1)):
        VV = V.copy(); VV[:, axes[2]] *= sign
        ga, gb, Z = zbuffer(VV, F, axes, res)
        if exclude is not None:
            from scipy import ndimage
            XV = exclude[0].copy(); XV[:, axes[2]] *= sign
            P = VV[:, [axes[0], axes[1]]]; lo = P.min(0) - 1; hi = P.max(0) + 1
            _, _, Zx = zbuffer(XV, exclude[1], axes, res, lo, hi)
            Z = np.where(ndimage.binary_dilation(np.isfinite(Zx), iterations=2), np.nan, Z)
        vals[name] = third_diff(Z, res)
    allv = np.concatenate(list(vals.values()))
    return dict(p95_in=round(float(np.percentile(allv, 95)), 4), p50_in=round(float(np.percentile(allv, 50)), 4),
                n=int(len(allv)), per_view_p95={k: round(float(np.percentile(v, 95)), 4) for k, v in vals.items() if len(v)})


def zebra(V, F, axes, out, res=0.15, lo=None, hi=None, period=0.12, sign=1, title=''):
    import cv2
    VV = V.copy(); VV[:, axes[2]] *= sign
    ga, gb, Z = zbuffer(VV, F, axes, res, lo, hi)
    gx, gy = np.gradient(np.nan_to_num(Z, nan=np.nanmin(Z) if np.isfinite(Z).any() else 0), res)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # reflection of a view along -c, environment stripes along a: stripe = cos of reflected direction's a-angle
    r = 2 * n[..., 2:3] * n - np.array([0, 0, 1.0])
    ang = np.arctan2(r[..., 0], r[..., 2] + 1.5)
    s = (np.sin(ang / period * np.pi) > 0).astype(np.uint8) * 255
    img = np.where(np.isfinite(Z), s, 60).astype(np.uint8).T[::-1]
    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if title: cv2.putText(img, title, (10, 30), 0, 0.8, (0, 0, 255), 2)
    cv2.imwrite(out, img)
