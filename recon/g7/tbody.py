"""G7: the G2 cross-section body (recon.gt40_body.body2) as a differentiable PyTorch field.

Body2 defines every cross-section x = const as the region {phi(x, y, z) < 0}: floor zb(x), side wall hwall(x, z)
(plan half-width hw, widest line zsw, tuck, tumblehome, wheel-arch flares, side scoop) and top ztop(x, |y|) (smooth max
of the hood / deck centre zd, the fender crest at (yfen, zfen) and the cabin bubble zcab / wcab). Those profile curves
are monotone cubic (PCHIP) splines through knot values at fixed stations; the knot values ARE the body's
cross-section points, and they are what G7 fits.

This module evaluates the same field in torch (same PCHIP rule as scipy, same smooth max, same end rounding as
body.Body.eval: the section is drawn in towards its centre with a quarter-circle edge of radius r_nose / r_tail), so
the photo outline loss can be differentiated with respect to every knot. |y| makes it left-right symmetric by
construction. G7Body (below) turns fitted values back into a normal numpy Body2 for the G5 / G6 build.
"""
import numpy as np, torch
from ..gt40_body import body2 as B2

T = torch.float64

CURVES_REF = ('zb', 'hw', 'zsw', 'yfen', 'zfen', 'zd', 'tuck_c', 'tumble_c')   # G7: tuck / tumblehome per station
CURVES_CAB = ('zcab', 'wcab')
# global section constants that G7 also fits (G2 module constants / G4 crease values as the start)
GLOBALS0 = dict(tuck=B2.TUCK, tumble=B2.TUMBLE, crown=B2.CROWN, p_cab=B2.P_CAB, flare=B2.FLARE)


def pchip_d(xk, yk):
    """PCHIP knot slopes (scipy's rule: weighted harmonic mean, zero at extrema, one-sided 3-point ends)."""
    h = xk[1:] - xk[:-1]; dl = (yk[1:] - yk[:-1]) / h
    w1 = 2 * h[1:] + h[:-1]; w2 = h[1:] + 2 * h[:-1]
    same = (dl[:-1] * dl[1:]) > 0
    safe0 = torch.where(same, dl[:-1], torch.ones_like(dl[:-1])); safe1 = torch.where(same, dl[1:], torch.ones_like(dl[1:]))
    dint = torch.where(same, (w1 + w2) / (w1 / safe0 + w2 / safe1), torch.zeros_like(w1))

    def end(h0, h1, m0, m1):
        d = ((2 * h0 + h1) * m0 - h0 * m1) / (h0 + h1)
        d = torch.where(torch.sign(d) != torch.sign(m0), torch.zeros_like(d), d)
        d = torch.where((torch.sign(m0) != torch.sign(m1)) & (d.abs() > 3 * m0.abs()), 3 * m0, d)
        return d
    d0 = end(h[0], h[1], dl[0], dl[1]); dn = end(h[-1], h[-2], dl[-1], dl[-2])
    return torch.cat([d0[None], dint, dn[None]])


def pchip(xk, yk, x, extrapolate=True):
    d = pchip_d(xk, yk); n = len(xk)
    i = torch.clamp(torch.searchsorted(xk, x.detach().contiguous()) - 1, 0, n - 2)
    x0 = xk[i]; h = xk[i + 1] - x0; t = (x - x0) / h
    y0, y1, d0, d1 = yk[i], yk[i + 1], d[i], d[i + 1]
    t2 = t * t; t3 = t2 * t
    y = (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * h * d0 + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * h * d1
    if not extrapolate:
        y = torch.where((x < xk[0]) | (x > xk[-1]), torch.full_like(y, float('nan')), y)
    return y


def smax(a, k):
    a = torch.stack(a); m = a.max(0).values.detach(); return m + k * torch.log(torch.exp((a - m) / k).sum(0))


DISP = dict(x0=-96.0, dx=12.0, nx=17, dy=8.0, ny=7, z0=-2.0, dz=8.0, nz=8, step=1.0)


def bspline_matrix(n, d0, dd, q):
    """Uniform cubic B-spline basis (coefficients at d0 + i dd, index clamped like scipy map_coordinates
    'nearest', prefilter off) evaluated at points q: (len(q), n)."""
    t = (np.asarray(q, float) - d0) / dd; i = np.floor(t); M = np.zeros((len(t), n))
    for k in (-1, 0, 1, 2):
        u = np.abs(t - (i + k)); w = np.where(u < 1, (4 - 6 * u ** 2 + 3 * u ** 3) / 6, np.where(u < 2, (2 - u) ** 3 / 6, 0.0))
        j = np.clip(i + k, 0, n - 1).astype(int)
        np.add.at(M, (np.arange(len(t)), j), w)
    return M


class Disp:
    """Smooth, left-right symmetric offset of the body surface (inches, outward +): a cubic B-spline lattice
    (12 in x 8 in x 8 in) evaluated onto a 1 in grid and read trilinearly. Lets the fit move the surface locally where
    the G2 section form cannot follow the photos; regularised for smoothness and size."""

    def __init__(self, C=None, spec=DISP):
        self.s = dict(spec); s = self.s
        self.gx = np.arange(s['x0'], s['x0'] + s['dx'] * (s['nx'] - 1) + 1e-9, s['step'])
        ymax = s['dy'] * (s['ny'] - 1); self.gy = np.arange(-ymax, ymax + 1e-9, s['step'])
        self.gz = np.arange(s['z0'], s['z0'] + s['dz'] * (s['nz'] - 1) + 1e-9, s['step'])
        nyf = 2 * s['ny'] - 1
        self.Bx = bspline_matrix(s['nx'], s['x0'], s['dx'], self.gx)
        self.By = bspline_matrix(nyf, -ymax, s['dy'], self.gy)
        self.Bz = bspline_matrix(s['nz'], s['z0'], s['dz'], self.gz)
        self.C = np.zeros((s['nx'], s['ny'], s['nz'])) if C is None else np.asarray(C, float)

    def full(self, C):
        """mirror the |y| >= 0 half lattice to -y (node ny-1 is y = 0)."""
        if isinstance(C, torch.Tensor): return torch.cat([C.flip(1)[:, :-1], C], 1)
        return np.concatenate([C[:, ::-1][:, :-1], C], 1)

    def dense_t(self, C):
        Bx, By, Bz = (torch.tensor(m, dtype=T) for m in (self.Bx, self.By, self.Bz))
        A = torch.einsum('kc,abc->abk', Bz, self.full(C)); A = torch.einsum('jb,abk->ajk', By, A)
        return torch.einsum('ia,ajk->ijk', Bx, A)

    def dense_np(self):
        A = np.einsum('kc,abc->abk', self.Bz, self.full(self.C)); A = np.einsum('jb,abk->ajk', self.By, A)
        return np.einsum('ia,ajk->ijk', self.Bx, A)

    def eval_t(self, G, x, y, z):
        import torch.nn.functional as Fn
        def nrm(v, g): return 2 * (v - g[0]) / (g[-1] - g[0]) - 1
        shp = x.shape
        grid = torch.stack([nrm(z, self.gz), nrm(y, self.gy), nrm(x, self.gx)], -1).reshape(1, -1, 1, 1, 3)
        out = Fn.grid_sample(G[None, None], grid, mode='bilinear', padding_mode='border', align_corners=True)
        return out.reshape(shp)

    def eval_np(self, x, y, z, G=None):
        from scipy.ndimage import map_coordinates
        G = self.dense_np() if G is None else G; st = self.s['step']
        c = [(np.asarray(x, float) - self.gx[0]) / st, (np.asarray(y, float) - self.gy[0]) / st, (np.asarray(z, float) - self.gz[0]) / st]
        shp = np.shape(c[0]); c = [np.clip(np.ravel(q), 0, n - 1) for q, n in zip(c, G.shape)]
        return map_coordinates(G, c, order=1, mode='nearest').reshape(shp)


class TBody:
    """Differentiable Body2. Parameters (inches) live in self.p (dict of leaf tensors)."""

    def __init__(self, ref=None, cab=None, x_tail=B2.X_TAIL, x_nose=B2.X_NOSE, crease=None, wheel_specs=None, ysc=1.0,
                 globals_=None, xk=None, xc=None):
        c = {'k_top': B2.K_TOP, 'k_sec': B2.K_SEC, 'cf': B2.CF, 'r_tail': B2.R_TAIL, 'r_nose': B2.R_NOSE, **(crease or {})}
        self.xk = torch.tensor(B2.XK if xk is None else xk, dtype=T); self.xc = torch.tensor(B2.XC if xc is None else xc, dtype=T)
        ref = ref or B2.REF; cab = cab or B2.CAB; g = {**GLOBALS0, **(globals_ or {})}
        nk = len(self.xk)
        ref = {**ref}; ref.setdefault('tuck_c', [g['tuck']] * nk); ref.setdefault('tumble_c', [g['tumble']] * nk)
        P = {k: torch.tensor(np.asarray(ref[k], float), dtype=T) for k in CURVES_REF}
        P.update({k: torch.tensor(np.asarray(cab[k], float), dtype=T) for k in CURVES_CAB})
        P['x_tail'] = torch.tensor(float(x_tail), dtype=T); P['x_nose'] = torch.tensor(float(x_nose), dtype=T)
        P['cf'] = torch.tensor(float(c['cf']), dtype=T); P['ysc'] = torch.tensor(float(ysc), dtype=T)
        P['lip'] = torch.tensor(float(c.get('lip', 0.0)), dtype=T)
        for k, v in g.items(): P[k] = torch.tensor(float(v), dtype=T)
        P['wb'] = torch.tensor(95.0, dtype=T)          # wheelbase (in): wheels at +-wb/2
        from ..gt40_body import wheels as WH
        ws0 = wheel_specs or WH.specs()
        fl = [sp for sp in ws0.values() if sp['center'][0] > 0][0]; rl = [sp for sp in ws0.values() if sp['center'][0] < 0][0]
        P['od_f'] = torch.tensor(float(fl['od']), dtype=T); P['od_r'] = torch.tensor(float(rl['od']), dtype=T)
        P['tr_f'] = torch.tensor(2 * abs(float(fl['center'][1])), dtype=T); P['tr_r'] = torch.tensor(2 * abs(float(rl['center'][1])), dtype=T)
        self.squash = {+1: float(fl['od']) / 2 - float(fl['center'][2]), -1: float(rl['od']) / 2 - float(rl['center'][2])}
        self.p = P; self.k_top, self.k_sec = c['k_top'], c['k_sec']; self.r_tail, self.r_nose = c['r_tail'], c['r_nose']
        ws = ws0
        self.wheels = [{k: (np.asarray(v, float) if k == 'center' else v) for k, v in sp.items()} for sp in ws.values()]
        self.scoop = B2.SCOOP; self.tail_x = B2.TAIL_X
        self.disp = Disp(); P['disp'] = torch.zeros(self.disp.C.shape, dtype=T); self._G = None

    def begin(self):
        """Call once per optimisation step (after the parameters change): evaluates the offset lattice."""
        self._G = self.disp.dense_t(self.p['disp'])

    def wheel(self, sp):
        """(cx, cy, cz, od) of a wheel with the fitted wheelbase, tracks and tyre sizes (tyre stays on the ground)."""
        p = self.p; fr = 1 if sp['center'][0] > 0 else -1; sy = 1.0 if sp['center'][1] > 0 else -1.0
        od = p['od_f'] if fr > 0 else p['od_r']; tr = p['tr_f'] if fr > 0 else p['tr_r']
        return fr * p['wb'] / 2, sy * tr / 2, od / 2 - self.squash[fr], od

    def refine_knots(self):
        """Insert a knot midway between every pair (same curve at insertion), for a finer fit."""
        for names, attr in ((CURVES_REF, 'xk'), (CURVES_CAB, 'xc')):
            xk = getattr(self, attr); xm = 0.5 * (xk[1:] + xk[:-1]); xn = torch.sort(torch.cat([xk, xm])).values
            for k in names:
                with torch.no_grad():
                    v = pchip(xk, self.p[k].detach(), xn)
                self.p[k] = v.clone()
            setattr(self, attr, xn)

    def params(self, names):
        out = []
        for n in names: self.p[n].requires_grad_(True); out.append(self.p[n])
        return out

    # profile curves
    def g(self, name, x):
        if name in CURVES_CAB: return pchip(self.xc, self.p[name], x, extrapolate=False)
        return pchip(self.xk, self.p[name], x)

    def _cab(self, x):
        zc = self.g('zcab', x); ok = torch.isfinite(zc)
        zc = torch.where(ok, zc, torch.full_like(x, -1e3))
        wc = torch.where(ok, self.g('wcab', torch.where(ok, x, torch.zeros_like(x))), torch.ones_like(x))
        zcb = torch.where(ok, self.g('zfen', x) - 0.3, torch.zeros_like(x))
        return zc, wc, zcb

    def ztop(self, x, y):
        p = self.p; y = y.abs(); hw = self.g('hw', x)
        deck = self.g('zd', x) + p['crown'] * (1 - (y / hw) ** 2)
        fender = self.g('zfen', x) - p['cf'] * (y - self.g('yfen', x)) ** 2
        zc, wc, zcb = self._cab(x)
        D = torch.clamp(zc - zcb, min=3.0)
        r = torch.clamp(y / wc, 0, 1)
        cabin = torch.where(y < wc, zc - D * r ** p['p_cab'], zc - D - p['p_cab'] * D / wc * (y - wc))
        top = smax([deck, fender, cabin], self.k_top)
        xa = p['x_tail'] + self.r_tail
        top = top + p['lip'] * torch.clamp(1 - (x - xa) / 5.0, 0, 1) ** 2
        return top

    def hwall(self, x, z):
        p = self.p; hw = self.g('hw', x); zsw = self.g('zsw', x); zb = self.g('zb', x); zf = self.g('zfen', x)
        xa = p['x_tail'] + self.r_tail
        t_lo = torch.clamp((zsw - z) / torch.clamp(zsw - zb, min=1e-3), 0, 1)
        t_hi = torch.clamp((z - zsw) / torch.clamp(zf - zsw, min=1e-3), min=0)
        k = torch.clamp((self.tail_x - x) / (self.tail_x - xa), 0, 1)
        w = hw - self.g('tuck_c', x) * (1 - 0.6 * k) * t_lo ** 2 - self.g('tumble_c', x) * (1 - 0.4 * k) * t_hi ** 2
        for sp in self.wheels:
            if sp['outward'] <= 0: continue
            cx, _, cz, od = self.wheel(sp)
            ra = od / 2 + 1.6 + 1.3
            r = torch.sqrt((x - cx) ** 2 + (z - (cz + 0.6)) ** 2 + 1e-9)
            up = torch.clamp((z - (cz - 3.0)) / 4.0, 0, 1)
            w = w + p['flare'] * torch.exp(-((r - ra) / 1.7) ** 2) * up
        sx, sz, lx, lz, d = self.scoop
        w = w - d * torch.exp(-((x - sx) / lx) ** 4 - ((z - sz) / lz) ** 4)
        return w

    def phi_sec(self, x, y, z):
        return smax([self.g('zb', x) - z, y.abs() - self.hwall(x, z), z - self.ztop(x, y)], self.k_sec)

    def phi(self, x, y, z):
        """< 0 inside the body (inches, approximately a distance near the surface). y is the real (scaled) y."""
        p = self.p; y = y / p['ysc']
        xa = p['x_tail'] + self.r_tail; xb = p['x_nose'] - self.r_nose
        xc = torch.minimum(torch.maximum(x, xa), xb)
        f = self.phi_sec(xc, y, z)
        if self._G is not None:                      # G7 local offset (outward +), read at the clamped station
            f = f - self.disp.eval_t(self._G, xc, y * p['ysc'], z)
        # end rounding (body.Body.eval): beyond xa / xb the section is inset by R (1 - sqrt(1 - (dx / R)^2))
        for R, dx in ((self.r_tail, xa - x), (self.r_nose, x - xb)):
            e = torch.clamp(dx / R, 0, 1)
            inset = R * (1 - torch.sqrt(torch.clamp(1 - e ** 2, min=1e-9)))
            beyond = torch.clamp(dx - R, min=0)
            f = f + torch.where(dx > 0, inset + 4 * beyond, torch.zeros_like(f))
        return f

    def phi_wheels(self, x, y, z):
        out = None; p = self.p
        for sp in self.wheels:
            cx, cy, cz, od = self.wheel(sp)
            rr = torch.sqrt((x - cx) ** 2 + (z - cz) ** 2 + 1e-9) - od / 2
            ry = (y - cy).abs() - sp['width'] / 2
            q = torch.stack([rr, ry]); f = torch.where((q > 0).all(0), torch.sqrt(torch.clamp(rr, min=0) ** 2 + torch.clamp(ry, min=0) ** 2), q.max(0).values)
            f = f - 0.0
            out = f if out is None else torch.minimum(out, f)
        return out

    def phi_all(self, x, y, z):
        return torch.minimum(self.phi(x, y, z), self.phi_wheels(x, y, z))

    # ---- export ------------------------------------------------------------------------------------------------
    def values(self):
        out = {k: (v.detach().numpy().tolist() if v.dim() else float(v.detach())) for k, v in self.p.items()}
        out['xk'] = self.xk.numpy().tolist(); out['xc'] = self.xc.numpy().tolist(); out['squash'] = {str(k): v for k, v in self.squash.items()}
        return out


def wheel_specs_for(fit, ws):
    """Wheel specs (owner.wheel_specs layout) moved / resized to the fitted wheelbase, tracks and tyres."""
    import copy
    ws = copy.deepcopy(ws); f = fit
    for k, sp in ws.items():
        fr = sp['center'][0] > 0; od = float(f.get('od_f' if fr else 'od_r', sp['od'])); tr = float(f.get('tr_f' if fr else 'tr_r', 2 * abs(sp['center'][1])))
        sq = sp['od'] / 2 - sp['center'][2]
        sp['center'] = np.array([np.sign(sp['center'][0]) * float(f.get('wb', 95.0)) / 2, np.sign(sp['center'][1]) * tr / 2, od / 2 - sq])
        sp['od'] = od
    return ws


class G7Body(B2.Body2):
    """Body2 with fitted knot values and fitted section constants (G2 used module constants) and a fitted width
    scale (Body2 forces the widest point to exactly 70.0 in; G7 keeps what the photos give and reports it)."""

    def __init__(self, fit, crease=None, wheel_specs=None, **kw):
        self.gl = {k: float(fit[k]) for k in GLOBALS0}
        cr = dict(crease or {}); cr['cf'] = float(fit['cf']); cr['lip'] = float(fit['lip'])
        nk = len(fit.get('xk', B2.XK))
        ref = {k: list(fit[k]) if k in fit else [float(fit[k[:-2]])] * nk for k in CURVES_REF}; cab = {k: list(fit[k]) for k in CURVES_CAB}
        self._ysc_fit = float(fit['ysc'])
        self.disp = Disp(fit.get('disp')); self._G = self.disp.dense_np() if 'disp' in fit else None
        xk0, xc0 = B2.XK, B2.XC
        try:      # Body2.__init__ reads the module's knot stations: use the fitted (refined) stations
            if 'xk' in fit: B2.XK = np.asarray(fit['xk'], float); B2.XC = np.asarray(fit['xc'], float)
            super().__init__(ref=ref, cab=cab, x_tail=float(fit['x_tail']), x_nose=float(fit['x_nose']), crease=cr,
                             wheel_specs=wheel_specs, **kw)
        finally:
            B2.XK, B2.XC = xk0, xc0
        self.ysc = self._ysc_fit
        self.kind = 'G2'; self.fit = fit

    def phi(self, x, y, z):
        f = super().phi(x, y, z)
        if self._G is not None:
            ysc = getattr(self, '_ysc_fit', 1.0)
            f = f - self.disp.eval_np(np.broadcast_to(x, np.shape(f)), np.asarray(y) * ysc, z, self._G)
        return f

    def half_section(self, x):
        """Body2.half_section on a taller / wider sampling grid (the fitted roof and offsets can pass 44 in / 38 in)."""
        from skimage import measure
        xs = np.atleast_1d(np.asarray(x, float)); n = self.n_half; out = np.empty((len(xs), n, 2)); r = self.res
        ys = np.arange(-46.0 + r / 2, 46.0, r); zs = np.arange(0.5, 54.0, r)
        Y, Z = np.meshgrid(ys, zs, indexing='ij')
        for i, xx in enumerate(xs):
            xx = float(np.clip(xx, self.xa, self.xb))
            F = self.phi(xx, Y, Z)
            c = max(measure.find_contours(F, 0.0), key=len)
            yz = np.c_[ys[0] + c[:, 0] * r, zs[0] + c[:, 1] * r]
            h = self._half(yz)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; d /= d[-1]
            q = np.linspace(0, 1, n)
            out[i, :, 0] = np.interp(q, d, h[:, 0]); out[i, :, 1] = np.interp(q, d, h[:, 1])
            out[i, :, 0] *= self.ysc; out[i, 0, 0] = 0.0; out[i, -1, 0] = 0.0
        return out

    def ztop(self, x, y):
        y = np.abs(y); hw = self.g['hw'](x)
        deck = self.g['zd'](x) + self.gl['crown'] * (1 - (y / hw) ** 2)
        fender = self.g['zfen'](x) - self.cf * (y - self.g['yfen'](x)) ** 2
        zc, wc, zcb = self._cab(x)
        D = np.maximum(zc - zcb, 3.0); P = self.gl['p_cab']
        cabin = np.where(y < wc, zc - D * np.clip(y / wc, 0, 1) ** P, zc - D - P * D / wc * (y - wc))
        top = B2._smax([deck, fender, cabin], self.k_top)
        if self.lip:
            top = top + self.lip * np.clip(1 - (np.asarray(x, float) - self.xa) / 5.0, 0, 1) ** 2
        return top

    def hwall(self, x, z):
        hw = self.g['hw'](x); zsw = self.g['zsw'](x); zb = self.g['zb'](x); zf = self.g['zfen'](x)
        t_lo = np.clip((zsw - z) / np.maximum(zsw - zb, 1e-3), 0, 1)
        t_hi = np.clip((z - zsw) / np.maximum(zf - zsw, 1e-3), 0, None)
        k = np.clip((B2.TAIL_X - x) / (B2.TAIL_X - self.xa), 0, 1)
        w = hw - self.g['tuck_c'](x) * (1 - 0.6 * k) * t_lo ** 2 - self.g['tumble_c'](x) * (1 - 0.4 * k) * t_hi ** 2
        for sp in self.wheels:
            c = sp['center']; ra = sp['od'] / 2 + 1.6 + 1.3
            r = np.hypot(x - c[0], z - (c[2] + 0.6))
            up = np.clip((z - (c[2] - 3.0)) / 4.0, 0, 1)
            w = w + self.gl['flare'] * np.exp(-((r - ra) / 1.7) ** 2) * up
        sx, sz, lx, lz, d = B2.SCOOP
        w = w - d * np.exp(-((x - sx) / lx) ** 4 - ((z - sz) / lz) ** 4)
        return w
