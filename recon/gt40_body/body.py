"""Curve-built GT40 body surface.

The body is ONE smooth parametric surface F(s, u) -> (x, y, z) (inches; x forward, y left, z up, ground z = 0, origin
midway between the axles):

  s in [0, 1]  runs tail -> nose. [0, s_t] is the Kamm tail panel (the section shrinks to its centre with a rounded
               edge of radius R_TAIL), [s_t, s_n] is the body proper (x from X_TAIL+R_TAIL to X_NOSE-R_NOSE),
               [s_n, 1] is the rounded nose (radius R_NOSE).
  u in [0, 1)  runs around the cross-section: 0 = bottom centre, 0.25 ~ left side, 0.5 = top centre, 0.75 ~ right
               side. u and 1 - u are exact mirror images (y -> -y), so the body is left/right symmetric by
               construction.

Every cross-section is built from smooth curves (rounded floor corner, tucked side wall, elliptic shoulder, crowned top
with a smooth greenhouse / hood-valley step) driven by seven longitudinal profile curves (monotone cubic splines over
x). The profile control values are the fitted parameters; nothing is sampled from the lumpy shell directly.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

# accepted / given (inches)
L, W, H, WB = 164.5, 70.0, 40.5, 95.0
TRACK_F, TRACK_R = 57.5, 58.5
R_TAIL, R_NOSE = 2.5, 7.0

# profile knots (x, inches). Values are initial GT40 estimates, refined by fit.py against the photo silhouettes.
XK = np.array([-80.0, -66.0, -47.5, -30.0, -12.0, 4.0, 20.0, 34.0, 47.5, 62.0, 74.0, 84.0])
PROFILES = {
    #        tail   -66   RAxle   -30    -12      4     20     34   FAxle    62     74   nose
    'zb':  [12.0,  8.5,   6.0,   4.5,   4.3,   4.3,   4.5,   5.0,   5.5,   5.5,   6.0,   7.0],   # floor
    'hw':  [33.2, 34.6,  35.0,  34.4,  33.4,  33.2,  33.4,  33.6,  33.8,  33.0,  30.5,  25.0],   # half width
    'zs':  [19.0, 18.0,  17.5,  16.0,  15.0,  15.0,  15.5,  17.0,  18.0,  17.0,  14.5,  11.5],   # height of max width
    'zf':  [31.2, 30.1,  31.5,  31.5,  30.5,  30.0,  30.0,  30.5,  31.1,  28.5,  22.7,  17.5],   # shoulder / fender crown
    'zc':  [32.0, 33.0,  33.6,  35.5,  39.2,  40.5,  37.5,  30.0,  27.5,  25.5,  22.5,  16.5],   # centreline top
    'gw':  [24.0, 22.0,  20.0,  19.0,  19.0,  18.5,  17.5,  17.0,  17.0,  17.0,  17.0,  16.0],   # greenhouse / valley half width
    'tw':  [5.0,   5.5,   6.0,   7.0,   7.0,   7.0,   7.0,   7.0,   7.0,   7.0,   7.0,   7.0],   # greenhouse tumblehome / valley transition
}
X_TAIL, X_NOSE = -80.2, 84.3          # set by fit (overhang split from the photos, total = L)
SW = 5.5                               # shoulder width (crown sits SW inside the max width)
TUCK = 2.2                             # side-wall tuck under at the floor
CROWN = 0.8                            # top crown


class Body:
    def __init__(self, prof=None, x_tail=X_TAIL, x_nose=X_NOSE, n_half=241, dx=0.25):
        self.prof = {k: np.array(v, float) for k, v in (prof or PROFILES).items()}
        self.x_tail, self.x_nose = x_tail, x_nose
        self.f = {k: PchipInterpolator(XK, v, extrapolate=True) for k, v in self.prof.items()}
        self.n_half = n_half; self.dx = dx; self._tab = None
        # s layout: tail panel, body, nose, proportional to approximate surface length along the spine
        self.xa, self.xb = x_tail + R_TAIL, x_nose - R_NOSE
        lt = 0.5 * (self.f['zc'](self.xa) - self.f['zb'](self.xa)) + R_TAIL * (np.pi / 2 - 1)
        ln = 0.5 * (self.f['zc'](self.xb) - self.f['zb'](self.xb)) + R_NOSE * (np.pi / 2 - 1)
        tot = lt + (self.xb - self.xa) + ln
        self.s_t, self.s_n = lt / tot, 1 - ln / tot

    # ---- cross-section -------------------------------------------------------------------------------------------
    def stations(self, x):
        x = np.clip(np.asarray(x, float), self.xa, self.xb)
        return {k: f(x) for k, f in self.f.items()}

    def half_section(self, x):
        """Left half-section polylines for stations x (N,), from bottom centre to top centre: (N, n_half, 2) [y, z]."""
        p = self.stations(np.atleast_1d(x)); N = len(np.atleast_1d(x)); n = self.n_half
        zb, hw, zs, zf, zc, gw, tw = (p[k][:, None] for k in ('zb', 'hw', 'zs', 'zf', 'zc', 'gw', 'tw'))
        zs = np.maximum(zs, zb + 3.0); zf = np.maximum(zf, zs + 2.0)
        rb = np.minimum(3.5, 0.6 * (zs - zb))
        yf = hw - SW
        segs = []
        t = np.linspace(0, 1, 40)[None, :]
        # 1 floor
        segs.append(np.stack([t * (hw - TUCK - rb), np.broadcast_to(zb, (N, 40))], -1))
        # 2 floor corner (quarter arc into the tucked side wall)
        a = np.linspace(-np.pi / 2, 0, 30)[None, :]
        segs.append(np.stack([hw - TUCK - rb + rb * np.cos(a), zb + rb + rb * np.sin(a)], -1))
        # 3 side wall: tucked at the bottom, max width at zs
        t = np.linspace(0, 1, 50)[None, :]
        z = zb + rb + t * (zs - zb - rb)
        segs.append(np.stack([hw - TUCK * (1 - t) ** 2, z], -1))
        # 4 shoulder: elliptic quarter from (hw, zs) to the crown (yf, zf)
        a = np.linspace(0, np.pi / 2, 60)[None, :]
        segs.append(np.stack([yf + (hw - yf) * np.cos(a), zs + (zf - zs) * np.sin(a)], -1))
        # 5 top: crown at yf -> centre, greenhouse (zc > zf) or hood/deck valley (zc < zf) as a smooth step at gw
        t = np.linspace(0, 1, 90)[None, :]
        y = yf * (1 - t)
        g = np.clip((gw + tw - y) / np.maximum(tw, 1e-3), 0, 1); step = g * g * (3 - 2 * g)
        crown = CROWN * (1 - (y / np.maximum(yf, 1e-3)) ** 2)
        segs.append(np.stack([y, zf + (zc - zf) * step + crown * np.where(zc > zf, step * 0.6 + 0.4, 1.0)], -1))
        P = np.concatenate([s[:, 1:] if i else s for i, s in enumerate(segs)], axis=1)
        # arc-length reparametrisation to n samples
        d = np.r_['1', np.zeros((N, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)]
        d /= d[:, -1:]
        q = np.linspace(0, 1, n); out = np.empty((N, n, 2))
        for i in range(N):
            out[i, :, 0] = np.interp(q, d[i], P[i, :, 0]); out[i, :, 1] = np.interp(q, d[i], P[i, :, 1])
        return out

    # ---- surface map ---------------------------------------------------------------------------------------------
    def x_of_s(self, s):
        s = np.asarray(s, float)
        return np.where(s < self.s_t, self.xa, np.where(s > self.s_n, self.xb,
                                                          self.xa + (s - self.s_t) / (self.s_n - self.s_t) * (self.xb - self.xa)))

    def eval(self, s, u, sections=None):
        """F(s, u) for arrays s, u of the same shape. Returns (..., 3) inches."""
        s = np.asarray(s, float); u = np.mod(np.asarray(u, float), 1.0); shp = s.shape
        s = s.ravel(); u = u.ravel()
        x0 = self.x_of_s(s)
        uh = np.where(u <= 0.5, u, 1 - u) * 2          # 0..1 half-section param
        side = np.where(u <= 0.5, 1.0, -1.0)
        # section lookup on a fine x table (exact at table stations, linear between: table spacing 0.25 in)
        if sections is None:
            if self._tab is None: self._tab = self.section_table(self.dx)
            sections = self._tab
        xs, tab = sections
        fi = np.clip((x0 - xs[0]) / (xs[1] - xs[0]), 0, len(xs) - 1.000001); i0 = fi.astype(int); w = fi - i0
        k = uh * (self.n_half - 1); j0 = np.clip(k.astype(int), 0, self.n_half - 2); v = k - j0
        def at(i, j): return tab[i, j]
        Pa = at(i0, j0) * (1 - v)[:, None] + at(i0, j0 + 1) * v[:, None]
        Pb = at(np.minimum(i0 + 1, len(xs) - 1), j0) * (1 - v)[:, None] + at(np.minimum(i0 + 1, len(xs) - 1), j0 + 1) * v[:, None]
        yz = Pa * (1 - w)[:, None] + Pb * w[:, None]
        # end caps: shrink the section towards its centre with a rounded edge
        x = x0.copy(); y = yz[:, 0] * side; z = yz[:, 1]
        for lo, end_x, R, sgn in ((True, self.x_tail, getattr(self, 'r_tail', R_TAIL), -1.0), (False, self.x_nose, getattr(self, 'r_nose', R_NOSE), 1.0)):
            m = (s < self.s_t) if lo else (s > self.s_n)
            if not m.any(): continue
            sig = (s[m] / self.s_t) if lo else ((1 - s[m]) / (1 - self.s_n))      # 1 at the body, 0 at the pole
            p = self.stations(np.full(m.sum(), self.xa if lo else self.xb))
            zmid = 0.5 * (p['zb'] + p['zc'])
            ry, rz = y[m], z[m] - zmid
            rho = np.hypot(ry, rz); dmax = rho                          # distance to the centre
            d = (1 - sig) * dmax                                        # inward distance travelled
            e = np.clip(d / R, 0, 1)
            xo = R * np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1))           # quarter-circle edge, then flat panel
            # inside the flat part the point moves on the end plane; ease the last part so the pole is smooth
            y[m] = ry * sig; z[m] = zmid + rz * sig
            x[m] = (self.xa if lo else self.xb) + sgn * xo
        return np.stack([x, y, z], -1).reshape(shp + (3,))

    def section_table(self, dx):
        xs = np.arange(self.xa, self.xb + dx, dx); return xs, self.half_section(xs)

    def grid_mesh(self, ns=180, nu=96):
        """Quick structured mesh (for fitting / silhouettes)."""
        import trimesh
        s = np.linspace(0, 1, ns); u = np.linspace(0, 1, nu, endpoint=False)
        S, U = np.meshgrid(s, u, indexing='ij'); P = self.eval(S, U)
        idx = np.arange(ns * nu).reshape(ns, nu); f = []
        a = idx[:-1, :]; b = idx[1:, :]; c = np.roll(idx[1:, :], -1, axis=1); d = np.roll(idx[:-1, :], -1, axis=1)
        f = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        m = trimesh.Trimesh(P.reshape(-1, 3), f, process=False)
        return m
