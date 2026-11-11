"""Tyre size from the photo (owner spec C15: tyre size within 3 % of the photo).

usage: python -m engine.fuse.tyre_fit PHOTO.png RECORD.json CAM_ID IDMASK.png GROUP_NO CENTRE_X,Y,Z WIDTH R_MODEL OUT.json

The photo outline pixels along the tyre (the stretch of the truck's outline that the model's tyre forms at this camera,
widened 40 px) are compared with the outline of a tyre of radius R and width WIDTH centred on the model's hub, projected
with the solved camera. R is scanned 0.30-0.50 m in 1 mm steps; the R with the smallest mean distance is the photo's
tyre radius. A second fit frees the hub height too (body lift relative to the axle, with the tyre as the scale). Reported: fitted R, model R, difference in %, and the mean fit distance (px) at both radii.
"""
import sys, json
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import ConvexHull


def camera(rec, cid):
    c = json.load(open(rec))['cameras'][cid]
    K = np.array([[c['f_px'], 0, c['cx']], [0, c['f_px'], c['cy']], [0, 0, 1.]])
    return lambda P: cv2.projectPoints(np.asarray(P, float).reshape(-1, 3), np.array(c['r'], float), np.array(c['t'], float), K, None)[0].reshape(-1, 2)


def tyre_outline(proj, ctr, R, W, shoulder=0.03, n=720):
    """projected outline (closed polygon) of a tyre: tread cylinder plus rounded shoulders, axis along x"""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); pts = []
    for u in np.linspace(-1, 1, 9):                                          # across the tread
        dx = u * W / 2; dr = shoulder * (1 - np.sqrt(max(0.0, 1 - max(0.0, abs(u) * W / 2 - (W / 2 - shoulder)) ** 2 / shoulder ** 2)))
        r = R - dr
        pts.append(np.c_[np.full(n, ctr[0] + dx), ctr[1] + r * np.cos(th), ctr[2] + r * np.sin(th)])
    p = proj(np.concatenate(pts)); h = ConvexHull(p); return p[h.vertices]


def poly_dist(P, poly):
    """distance from points P to a closed polygon's edges"""
    A = poly; B = np.roll(poly, -1, 0); AB = B - A; L2 = (AB ** 2).sum(1)
    t = np.clip(((P[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None], 0, 1)
    Q = A[None] + t[..., None] * AB[None]; return np.sqrt(((P[:, None, :] - Q) ** 2).sum(2)).min(1)


def run(php, rec, cid, idp, k, ctr, W, Rm, outp):
    proj = camera(rec, cid)
    pa = nd.binary_fill_holes(np.array(Image.open(php).convert('RGBA'))[:, :, 3] > 127); pe = pa & ~nd.binary_erosion(pa)
    ids = np.array(Image.open(idp)); al = ids[:, :, 3] > 0; g = np.round(ids[:, :, 0] / 20).astype(int); g[~al] = 0
    tm = g == int(k); te = tm & ~nd.binary_erosion(tm); sil = te & nd.binary_dilation(~nd.binary_fill_holes(al), iterations=2)
    near = nd.binary_dilation(sil, iterations=40) & pe
    ys, xs = np.nonzero(near); P = np.c_[xs, ys].astype(float)
    if len(P) > 4000: P = P[np.linspace(0, len(P) - 1, 4000).astype(int)]
    Rs = np.round(np.arange(0.30, 0.5005, 0.001), 3); D = np.array([poly_dist(P, tyre_outline(proj, ctr, R, W)).mean() for R in Rs])
    i = int(D.argmin()); Rf = float(Rs[i]); dm = float(D[np.argmin(abs(Rs - Rm))])
    # hub height free as well (lift): the hub moves in y against the body; coarse grid, then 1 mm / 2 mm refine
    best = (1e9, 0, 0)
    for dy in np.arange(-0.10, 0.1001, 0.01):
        for R in np.arange(0.36, 0.4601, 0.005):
            v = poly_dist(P, tyre_outline(proj, [ctr[0], ctr[1] + dy, ctr[2]], R, W, n=360)).mean()
            if v < best[0]: best = (v, dy, R)
    for dy in np.arange(best[1] - 0.01, best[1] + 0.0101, 0.002):
        for R in np.arange(best[2] - 0.005, best[2] + 0.0051, 0.001):
            v = poly_dist(P, tyre_outline(proj, [ctr[0], ctr[1] + dy, ctr[2]], R, W, n=360)).mean()
            if v < best[0]: best = (v, dy, R)
    out = dict(rule='tyre radius fitted to the photo outline along the tyre; PASS when the model radius is within 3 % of it',
               photo_outline_px=int(near.sum()), centre_m=list(map(float, ctr)), width_m=W,
               fitted_R_m=Rf, model_R_m=Rm, diff_pct=round(100 * (Rm - Rf) / Rf, 2),
               fit_mean_px_at_fitted_R=round(float(D[i]), 1), fit_mean_px_at_model_R=round(dm, 1),
               fitted_diameter_in=round(2 * Rf / 0.0254, 1), model_diameter_in=round(2 * Rm / 0.0254, 1),
               free_hub=dict(note='radius and hub height both fitted; hub height is relative to the body, so a lower hub = a lifted body',
                             R_m=round(float(best[2]), 3), hub_dy_m=round(float(best[1]), 3), body_lift_vs_model_m=round(float(-best[1]), 3),
                             fit_mean_px=round(float(best[0]), 1)))
    out['status'] = 'PASS' if abs(out['diff_pct']) <= 3 else 'FAIL'
    json.dump(out, open(outp, 'w'), indent=1); return out


if __name__ == '__main__':
    a = sys.argv[1:]
    print(run(a[0], a[1], a[2], a[3], a[4], [float(v) for v in a[5].split(',')], float(a[6]), float(a[7]), a[8]))
