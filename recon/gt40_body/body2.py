"""GT40 body G2: built from cross-sections and GT40 reference shapes (the photo shell is NOT used to shape it).

Each cross-section (plane x = const) is the region

    floor:  z >= zb(x)
    sides:  |y| <= hwall(x, z)          plan half-width hw(x) with tuck under the sill, tumblehome above the
                                        widest line zsw(x), raised arch flares around the four wheel openings and
                                        the side intake scoop behind the door
    top:    z <= ztop(x, |y|)            smooth max of three reference shapes:
              deck    the hood / rear-deck centre surface zd(x) with a light crown
              fender  a crest at y = yfen(x), height zfen(x), falling off inboard (into the hood / deck valley) and
                      outboard (into the shoulder): the fender humps over all four wheels, biggest at the rear
              cabin   the bubble greenhouse: centre height zcab(x) (windshield, roof 40.5 in, rear window) with an
                      elliptic section of half-width wcab(x) sitting on the beltline (the fender crest line)

with all corners rounded (smooth max, k in inches). The outline of the region is traced with marching squares and
resampled by arc length from bottom centre to top centre, which gives the same half-section interface as body.Body
(so the region cuts, wheel openings, livery projection and gates are shared with G1).

Plan view: front fenders 68 in, narrow cockpit (64.4 in at the doors, greenhouse 41 in), rear fenders 70.0 in: the
GT40 hourglass. Side view: low rounded nose (crest 16.5 in), small bubble cabin with the roof at 40.5 in, long
sloped rear deck down to a flat Kamm tail. The reference values are GT40 Mk I proportions scaled to Edgar's spec
(L 164.5, W 70.0, H 40.5, WB 95.0 in) and checked against the photos with a projected inch grid.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from skimage import measure
from . import body as B

L, W, H, WB = B.L, B.W, B.H, B.WB
R_TAIL, R_NOSE = 3.0, 3.0           # rounded edges of the flat Kamm tail panel and the blunt nose face
X_TAIL, X_NOSE = -79.6, 84.9                     # overhang split read from the photos (G1), total = L

# ---- reference curves over x (inches). Knots chosen at the GT40's structural stations.
XK = np.array([-80.0, -66.0, -47.5, -32.0, -18.0, -6.0, 6.0, 18.0, 30.0, 40.0, 47.5, 58.0, 68.0, 78.0, 85.0])
REF = {
    #          tail   -66  RAxle   -32    -18    -6      6     18     30     40   FAxle   58     68     78   nose
    'zb':   [11.0,   7.5,   5.6,   5.0,   4.8,   4.8,   4.8,   4.8,   5.0,   5.0,   5.2,   5.0,   4.6,   4.8,   5.4],   # floor / sill
    'hw':   [31.0,  34.0,  35.0,  34.0,  32.6,  32.2,  32.2,  32.6,  33.3,  33.8,  34.0,  33.6,  32.4,  30.2,  27.5],   # plan half-width
    'zsw':  [20.0,  20.0,  19.5,  17.5,  15.5,  14.5,  14.5,  15.0,  16.5,  18.0,  18.5,  17.5,  15.0,  12.0,  10.0],   # height of max width
    'yfen': [25.0,  27.0,  28.0,  27.6,  27.0,  26.8,  26.8,  26.6,  26.0,  25.8,  25.8,  25.6,  25.0,  23.0,  20.0],   # fender crest |y|
    'zfen': [31.0,  33.6,  34.8,  34.0,  31.0,  29.7,  29.7,  29.9,  30.4,  31.0,  31.2,  30.0,  27.0,  22.4,  17.5],   # fender crest height
    'zd':   [30.6,  31.4,  32.0,  32.5,  31.0,  29.0,  29.0,  28.6,  28.2,  27.2,  26.5,  25.0,  22.3,  17.8,  15.0],   # hood / deck centre
}
XC = np.array([-80.0, -66.0, -50.0, -36.0, -24.0, -14.0, -4.0, 6.0, 14.0, 24.0, 33.0, 40.0])
CAB = {   # bubble cabin flowing into the fastback rear deck between the rear fender humps
    'zcab': [31.4,  33.2,  34.6,  36.0,  38.2,  39.8,  40.5,  40.3,  38.5,  34.2,  29.9,  25.0],   # centre line (roof 40.5)
    'wcab': [21.0,  22.5,  23.5,  24.0,  24.6,  25.4,  25.6,  25.6,  25.8,  26.3,  26.6,  26.0],   # half-width at the beltline
}
# G5 cabin (Edgar 2026-11-07 02:24Z: "Raise the cabin to the photos"): the photos' cabin stands about 4 in taller than
# the 40.5 in spec roof, so G5 raises the roof and windshield by up to 4.0 in (roof 44.5 in), tapering to nothing at the
# cowl (x 40) and the tail. Everything below the beltline keeps Edgar's spec. G2-G4 keep CAB.
CAB5_RAISE = [0.0, 0.5, 1.5, 2.5, 3.3, 3.8, 4.0, 4.0, 3.4, 2.0, 0.6, 0.0]
CAB5 = {'zcab': [round(z + r, 2) for z, r in zip(CAB['zcab'], CAB5_RAISE)], 'wcab': list(CAB['wcab'])}
ROOF5 = max(CAB5['zcab'])        # 44.5 in
TUCK, TUMBLE = 2.0, 2.8          # tuck under at the sill, tumblehome from the widest line to the shoulder
TAIL_X = -58.0                   # behind this the rear fenders come down near-vertical to the tail panel
CF = 0.065                       # fender crest fall-off (in / in^2)
CROWN = 0.8
P_CAB = 3.0                      # greenhouse section exponent (bubble)
K_TOP, K_SEC = 1.3, 1.1          # rounding of the top blend and of the section corners
FLARE = 0.9                      # arch flare (raised lip around the wheel openings), inches
SCOOP = (-21.5, 26.5, 5.0, 3.6, 2.6)   # side intake behind the door: x, z, half-length, half-height, depth
# G7 side scoop read off photos 03/07 (close-up crops back-projected with the fitted cameras): a pocket with a steep front
# wall at the intake slot (x -20.5), full depth back to x -29.5, fading out by x -33.5; top edge z 26.2 at the front rising
# to 27.6 at the rear, bottom edge z 17.7; crisp top and bottom edges
SCOOP7 = dict(xf=-20.5, xr=-33.5, ramp=4.0, zb=17.7, zt=26.2, zt_k=0.13, edge=0.6, d=2.6, wall=0.35)


def scoop7(x, z, sc=SCOOP7, lib=np):
    """Depth (in) of the G7 side scoop at (x, z); lib is numpy or torch."""
    sig = lambda a: 1.0 / (1.0 + lib.exp(-a))
    cl = (lambda a, lo, hi: lib.clamp(a, lo, hi)) if lib is not np else np.clip
    u = cl((x - sc['xr']) / sc['ramp'], 0.0, 1.0); ramp = u * u * (3 - 2 * u)
    zt = sc['zt'] + sc['zt_k'] * (sc['xf'] - x)                  # top edge rises towards the rear
    band = sig((z - sc['zb']) / sc['edge']) * sig((zt - z) / sc['edge'])
    return sc['d'] * ramp * sig((sc['xf'] - x) / sc['wall']) * band


def _smax(a, k):
    a = np.stack(a); m = a.max(0); return m + k * np.log(np.exp((a - m) / k).sum(0))


class Body2(B.Body):
    def __init__(self, ref=None, cab=None, x_tail=X_TAIL, x_nose=X_NOSE, n_half=241, dx=0.25, res=0.2, wheel_specs=None, crease=None):
        # crease sharpness (G4 passes sharper values): top blend, section corners, fender crest fall-off, end radii
        c = {'k_top': K_TOP, 'k_sec': K_SEC, 'cf': CF, 'r_tail': R_TAIL, 'r_nose': R_NOSE, **(crease or {})}
        self.k_top, self.k_sec, self.cf = c['k_top'], c['k_sec'], c['cf']; self.crease = c
        self.lip = float(c.get('lip', 0.0))          # G4: tail spoiler lip, the deck's rear edge flicks up by this much (in)
        self.ref = {k: np.array(v, float) for k, v in (ref or REF).items()}
        self.cab = {k: np.array(v, float) for k, v in (cab or CAB).items()}
        self.prof = {**self.ref, **self.cab}
        self.x_tail, self.x_nose = x_tail, x_nose
        self.g = {k: PchipInterpolator(XK, v, extrapolate=True) for k, v in self.ref.items()}
        self.g.update({k: PchipInterpolator(XC, v, extrapolate=False) for k, v in self.cab.items()})
        self.n_half = n_half; self.dx = dx; self.res = res; self._tab = None
        if wheel_specs is None:
            from . import wheels as WH
            wheel_specs = WH.specs()
        self.wheels = [sp for sp in wheel_specs.values() if sp['outward'] > 0]
        self.kind = 'G2'; self.r_tail, self.r_nose = c['r_tail'], c['r_nose']
        self.xa, self.xb = x_tail + self.r_tail, x_nose - self.r_nose
        # profile functions used by regions / livery (beltline 'zf', centre top 'zc', floor 'zb')
        self.f = {'zb': self.g['zb'], 'zf': self._belt, 'zc': self._ctop, 'zs': self.g['zsw'], 'hw': self.g['hw']}
        self.ysc = 1.0
        xs = np.arange(self.xa, self.xb, 2.0); self.ysc = (W / 2) / float(self.half_section(xs)[:, :, 0].max())   # exact 70.0 in
        lt = 0.5 * (self._ctop(self.xa) - self.g['zb'](self.xa)) + self.r_tail * (np.pi / 2 - 1)
        ln = 0.5 * (self._ctop(self.xb) - self.g['zb'](self.xb)) + self.r_nose * (np.pi / 2 - 1)
        tot = lt + (self.xb - self.xa) + ln
        self.s_t, self.s_n = lt / tot, 1 - ln / tot

    # ---- profile helpers ------------------------------------------------------------------------------------------
    def _cab(self, x):
        x = np.asarray(x, float); z = self.g['zcab'](x); ok = np.isfinite(z)
        return np.where(ok, z, -1e3), np.where(ok, self.g['wcab'](x), 1.0), np.where(ok, self.g['zfen'](x) - 0.3, 0.0)

    def _belt(self, x):
        """Beltline / fender crest height (used by the glass regions)."""
        return self.g['zfen'](np.asarray(x, float))

    def _ctop(self, x):
        x = np.asarray(x, float); zc, _, _ = self._cab(x)
        return np.maximum(zc, self.g['zd'](x) + CROWN)

    def stations(self, x):
        x = np.clip(np.asarray(x, float), self.xa, self.xb)
        return {'zb': self.g['zb'](x), 'zc': self._ctop(x), 'zf': self._belt(x)}

    # ---- the section field ----------------------------------------------------------------------------------------
    def ztop(self, x, y):
        """Top surface height at (x, |y|): smooth max of deck, fender crest and cabin bubble."""
        y = np.abs(y); hw = self.g['hw'](x)
        deck = self.g['zd'](x) + CROWN * (1 - (y / hw) ** 2)
        fender = self.g['zfen'](x) - self.cf * (y - self.g['yfen'](x)) ** 2
        zc, wc, zcb = self._cab(x)
        D = np.maximum(zc - zcb, 3.0)                 # drop from the centre line to the beltline
        cabin = np.where(y < wc, zc - D * (y / wc) ** P_CAB, zc - D - P_CAB * D / wc * (y - wc))
        top = _smax([deck, fender, cabin], self.k_top)
        if self.lip:                                  # spoiler lip across the tail: rises over the last 5 in of the deck
            top = top + self.lip * np.clip(1 - (np.asarray(x, float) - self.xa) / 5.0, 0, 1) ** 2
        return top

    def hwall(self, x, z):
        hw = self.g['hw'](x); zsw = self.g['zsw'](x); zb = self.g['zb'](x); zf = self.g['zfen'](x)
        t_lo = np.clip((zsw - z) / np.maximum(zsw - zb, 1e-3), 0, 1)
        t_hi = np.clip((z - zsw) / np.maximum(zf - zsw, 1e-3), 0, None)
        k = np.clip((TAIL_X - x) / (TAIL_X - self.xa), 0, 1)
        w = hw - TUCK * (1 - 0.6 * k) * t_lo ** 2 - TUMBLE * (1 - 0.4 * k) * t_hi ** 2
        for sp in self.wheels:                       # raised arch lips just outside the wheel openings
            c = sp['center']; ra = sp['od'] / 2 + 1.6 + 1.3
            r = np.hypot(x - c[0], z - (c[2] + 0.6))
            up = np.clip((z - (c[2] - 3.0)) / 4.0, 0, 1)
            w = w + FLARE * np.exp(-((r - ra) / 1.7) ** 2) * up
        sx, sz, lx, lz, d = SCOOP                    # side intake scoop (concave) ahead of the rear wheel
        w = w - d * np.exp(-((x - sx) / lx) ** 4 - ((z - sz) / lz) ** 4)
        return w

    def phi(self, x, y, z):
        """< 0 inside the body (inches)."""
        return _smax([self.g['zb'](x) - z, np.abs(y) - self.hwall(x, z), z - self.ztop(x, y)], self.k_sec)

    def half_section(self, x):
        xs = np.atleast_1d(np.asarray(x, float)); n = self.n_half; out = np.empty((len(xs), n, 2)); r = self.res
        ys = np.arange(-38.0 + r / 2, 38.0, r); zs = np.arange(1.0, 44.0, r)
        Y, Z = np.meshgrid(ys, zs, indexing='ij')
        for i, xx in enumerate(xs):
            xx = float(np.clip(xx, self.xa, self.xb))
            F = self.phi(xx, Y, Z)
            c = max(measure.find_contours(F, 0.0), key=len)
            yz = np.c_[ys[0] + c[:, 0] * r, zs[0] + c[:, 1] * r]
            # keep the right half (y >= 0), start at the bottom centre, end at the top centre
            h = self._half(yz)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; d /= d[-1]
            q = np.linspace(0, 1, n)
            out[i, :, 0] = np.interp(q, d, h[:, 0]); out[i, :, 1] = np.interp(q, d, h[:, 1])
            out[i, :, 0] *= self.ysc; out[i, 0, 0] = 0.0; out[i, -1, 0] = 0.0
        return out

    @staticmethod
    def _half(P):
        """From a closed contour around the full section, the y >= 0 polyline bottom-centre -> top-centre."""
        if np.linalg.norm(P[0] - P[-1]) < 1e-9: P = P[:-1]
        n = len(P); Q = np.r_[P, P[:1]]
        s = Q[:, 0]; idx = np.nonzero((s[:-1] < 0) != (s[1:] < 0))[0]
        cr = []
        for i in idx:
            a, b = Q[i], Q[i + 1]; t = a[0] / (a[0] - b[0]); cr.append((i, a + t * (b - a)))
        lo = min(cr, key=lambda p: p[1][1]); hi = max(cr, key=lambda p: p[1][1])
        def seg(i0, i1, step):
            out = []; i = (i0 + 1) % n if step > 0 else i0 % n
            stop = i1 % n if step > 0 else (i1 + 1) % n
            while True:
                out.append(P[i])
                if i == stop: break
                i = (i + step) % n
            return np.array(out)
        f = seg(lo[0], hi[0], 1)
        if f[:, 0].mean() < 0: f = seg(lo[0], hi[0], -1)
        h = np.r_[[lo[1]], f, [hi[1]]]; h[:, 0] = np.maximum(h[:, 0], 0.0)
        return h
