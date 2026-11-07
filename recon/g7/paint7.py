"""G7 paint edges: the orange nose outline and the centre stripe width fitted to the orange seen in every photo.

G3-G6 read the nose boundary as one straight line under the lamps (livery3), which is why the G6 orange nose was too
small: the photos' orange climbs between the headlamps in a wide tongue up to the hood roundel. G7 keeps the same
two-edge description but as smooth curves:

    nose = (z < zo(|y|)) and (x > xo(z)) and x > 40         zo: PCHIP over |y| = 0, 3, ... 36 in
                                                            xo: PCHIP over z  = 4, 8, ... 32 in
    stripe = top surfaces with |y| < w

Votes: every point of the fitted body surface is projected into each photo that sees it (depth test against the body
and wheels in that photo's fitted camera) and takes that photo's orange / not-orange (HSV class of livery.classify,
inside the cut-out); votes are weighted by cos^2 of the viewing angle. The curves are fitted to the votes with a soft
model (sigmoid edges) and Adam. Wheels and tail lamps are orange too: the depth test removes the wheels, the fit only
uses points ahead of x = 30 in for the nose.
"""
import numpy as np, torch, cv2
from ..gt40_body import livery as L1, build
from recon.photoset import pose
from .tbody import pchip, T

M = 0.0254
YK = np.arange(0, 37, 3.0)
ZK = np.arange(4, 33, 4.0)


def orange_mask(path, full):
    im = cv2.imread(path); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, S, V = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    o = (H >= 4) & (H <= 42) & (S > 0.42) & (V > 0.3) & full
    return cv2.morphologyEx(o.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)


def surface_points(b, ns=700, nu=900):
    s = np.linspace(0, 1, ns); u = (np.arange(nu) + 0.5) / nu
    S, U = np.meshgrid(s, u, indexing='ij'); S, U = S.ravel(), U.ravel()
    return b.eval(S, U), build.surface_normals(b, S, U)


def votes(b, views, occ_m, P, N, scale=0.5, log=print):
    num = np.zeros(len(P)); den = np.zeros(len(P)); per = {}
    for v in views:
        D = L1.depth_map(occ_m, v, scale); O = orange_mask(v['path'], v['full'])
        uv, z = pose.project(P * M, v['K'], v['R'], v['t']); q = uv * scale
        xi, yi = np.round(q[:, 0]).astype(int), np.round(q[:, 1]).astype(int)
        inb = (xi >= 0) & (yi >= 0) & (xi < D.shape[1]) & (yi < D.shape[0]) & (z > 0)
        vis = np.zeros(len(P), bool); vis[inb] = z[inb] <= D[yi[inb], xi[inb]] + 0.02
        d = v['C'] - P * M; d /= np.linalg.norm(d, axis=1)[:, None]; cosv = (N * d).sum(1); vis &= cosv > 0.2
        px = np.clip(np.round(uv[:, 0]).astype(int), 0, v['size'][0] - 1); py = np.clip(np.round(uv[:, 1]).astype(int), 0, v['size'][1] - 1)
        o = O[py, px].astype(float); w = np.where(vis, cosv ** 2, 0)
        num += w * o; den += w; per[v['file']] = int(vis.sum())
        log(f'  votes {v["file"]}: {vis.sum()} points seen')
    return num / np.maximum(den, 1e-9), den, per


def mirror_average(P, frac, wt):
    """Left / right votes averaged (the livery is symmetric): nearest mirrored point."""
    from scipy.spatial import cKDTree
    Q = P * [1, -1, 1]; d, j = cKDTree(P).query(Q)
    f2 = (frac * wt + frac[j] * wt[j]) / np.maximum(wt + wt[j], 1e-9)
    return f2, wt + wt[j]


def nose_soft(P, zo, xo, sharp=0.6):
    x, y, z = P[:, 0], P[:, 1].abs(), P[:, 2]
    a = torch.sigmoid((pchip(torch.tensor(YK, dtype=T), zo, y) - z) / sharp)
    bb = torch.sigmoid((x - pchip(torch.tensor(ZK, dtype=T), xo, z)) / sharp)
    return a * bb * torch.sigmoid((x - 40) / 0.5)


def fit_nose(P, N, frac, wt, zo0=None, xo0=None, iters=600, log=print):
    sel = (P[:, 0] > 30) & (wt > 0.05) & (np.abs(P[:, 1]) > 0.0)
    idx = np.nonzero(sel)[0]
    if len(idx) > 60000: idx = np.random.default_rng(0).choice(idx, 60000, replace=False)
    sel = np.zeros(len(P), bool); sel[idx] = True
    # the stripe is orange too: points on the top centre band are explained by the stripe, not the nose
    Pt = torch.tensor(P[sel], dtype=T); f = torch.tensor(frac[sel], dtype=T); w = torch.tensor(np.minimum(wt[sel], 2.0), dtype=T)
    zo = torch.tensor(zo0 if zo0 is not None else np.full(len(YK), 14.0), dtype=T, requires_grad=True)
    xo = torch.tensor(xo0 if xo0 is not None else np.full(len(ZK), 68.0), dtype=T, requires_grad=True)
    opt = torch.optim.Adam([zo, xo], lr=0.3)
    for it in range(iters):
        opt.zero_grad(); m = nose_soft(Pt, zo, xo)
        tgt = f
        L = (w * (m - tgt) ** 2).sum() / w.sum()
        L = L + 1e-4 * (((zo[2:] - 2 * zo[1:-1] + zo[:-2]) ** 2).sum() + ((xo[2:] - 2 * xo[1:-1] + xo[:-2]) ** 2).sum())
        L.backward(); opt.step()
        if it % 150 == 0 or it == iters - 1: log(f'  nose fit {it}: {float(L.detach()):.4f}')
    with torch.no_grad():
        m = nose_soft(Pt, zo, xo).numpy() > 0.5
    agree = float((w.numpy() * (m == (f.numpy() > 0.5))).sum() / w.numpy().sum())
    return zo.detach().numpy(), xo.detach().numpy(), agree


def stripe_width(P, N, frac, wt):
    top = (N[:, 2] > 0.75) & (((P[:, 0] > -12) & (P[:, 0] < 8)) | ((P[:, 0] < -45) & (P[:, 0] > -70)) | ((P[:, 0] > 30) & (P[:, 0] < 44))) & (wt > 0.05)
    edges = np.arange(0, 12.01, 0.25); fr = []
    for lo in edges[:-1]:
        s = top & (np.abs(P[:, 1]) >= lo) & (np.abs(P[:, 1]) < lo + 0.25)
        fr.append(float((frac[s] * wt[s]).sum() / max(wt[s].sum(), 1e-9)) if s.sum() > 20 else np.nan)
    fr = np.array(fr); lvl = np.nanmax(fr[:12]); k = int(np.nanargmax(fr < 0.5 * lvl)) if (fr < 0.5 * lvl).any() else len(fr)
    return float(edges[k]), fr


class NoseFn:
    """Picklable nose test: (z < zo(|y|)) & (x > xo(z)) & (x > 40)."""
    def __init__(self, zo, xo):
        self.zo = [float(v) for v in zo]; self.xo = [float(v) for v in xo]

    def __call__(self, P):
        from scipy.interpolate import PchipInterpolator
        fz = PchipInterpolator(YK, self.zo, extrapolate=True); fx = PchipInterpolator(ZK, self.xo, extrapolate=True)
        x, ay, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
        return (z < fz(ay)) & (x > fx(z)) & (x > 40)


def nose_fn(zo, xo):
    return NoseFn(zo, xo)
