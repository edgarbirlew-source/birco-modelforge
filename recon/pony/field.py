"""ModelForge sculpted-volume body engine (MF-PONY, 2026-11-21).

A car body is one signed field F(u, y, z) (< 0 inside), built from shaped primitives with smooth unions and
subtractions, then turned into a surface by marching cubes. Unlike a loft, this gives real recesses (grille openings
under a hood brow, tail-lamp panels, side scoops), crisp character creases that lean in above and below, flares that
grow out of the side, and fillets wherever two shapes meet.

Frame: u = metres back from the front of the car, y = metres to the side (field is symmetric in y), z = metres up.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d


def tab(points):
    """monotone smooth curve through [[u, value], ...] (constant outside the keys)"""
    p = np.asarray(points, float)
    if len(p) == 1:
        v = float(p[0, 1]); return lambda u: np.full_like(np.asarray(u, float), v)
    f = PchipInterpolator(p[:, 0], p[:, 1], extrapolate=False); lo, hi = p[0], p[-1]
    # mf14 (Edgar's close-ups: wavy reflections): PCHIP is only C1, so the curvature jumps at every key and the
    # reflections kink there. Resample, blur lightly and refit a C2 spline so reflections flow across the keys.
    n = max(int((hi[0] - lo[0]) / 0.005), 8); xs = np.linspace(lo[0], hi[0], n + 1)
    ys = gaussian_filter1d(f(xs), sigma=max(0.03 / ((hi[0] - lo[0]) / n), 0.5), mode='nearest')
    f = CubicSpline(xs, ys, bc_type='clamped')
    def g(u):
        u = np.asarray(u, float); r = f(np.clip(u, lo[0], hi[0])); return r
    return g


def smax(a, b, k):
    if k <= 0: return np.maximum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.maximum(a, b) + h * h * h * k / 6.0       # mf14: cubic blend (C2), no curvature step at the fillet edge


def smin(a, b, k):
    return -smax(-a, -b, k)


def ssub(a, b, k):
    """a minus b"""
    return smax(a, -b, k)


def sstep(t):
    t = np.clip(t, 0.0, 1.0); return t * t * t * (t * (6 * t - 15) + 10)     # mf14: quintic (C2) so shaped areas reflect smoothly


def rbox(u, y, z, c, h, r):
    """rounded box SDF, centre c=(u,y,z), half sizes h, corner radius r (y already abs or signed)"""
    qx = np.abs(u - c[0]) - h[0] + r; qy = np.abs(y - c[1]) - h[1] + r; qz = np.abs(z - c[2]) - h[2] + r
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r


def poly2d(px, py, poly):
    """exact signed distance to a simple polygon [(x, y), ...] in 2-D (negative inside)"""
    P = np.asarray(poly, float); n = len(P)
    d = (px - P[0, 0]) ** 2 + (py - P[0, 1]) ** 2; s = np.ones(px.shape)
    j = n - 1
    for i in range(n):
        ex, ey = P[j, 0] - P[i, 0], P[j, 1] - P[i, 1]; wx, wy = px - P[i, 0], py - P[i, 1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); bx, by = wx - ex * t, wy - ey * t
        d = np.minimum(d, bx * bx + by * by)
        c1 = py >= P[i, 1]; c2 = py < P[j, 1]; c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3); s = np.where(flip, -s, s); j = i
    return s * np.sqrt(d)


class Grid:
    def __init__(self, L, W, H, step=0.012, pad=0.06):
        self.step = step
        self.u = np.arange(-pad, L + pad, step, dtype=np.float32)
        self.y = np.arange(-W / 2 - pad, W / 2 + pad + 1e-6, step, dtype=np.float32)
        self.z = np.arange(0.05, H + pad, step, dtype=np.float32)
        self.U, self.Y, self.Z = np.meshgrid(self.u, self.y, self.z, indexing='ij')
        self.AY = np.abs(self.Y)

    def mesh(self, F):
        from skimage import measure
        v, f, n, _ = measure.marching_cubes(F, 0.0, spacing=(self.step,) * 3)
        v[:, 0] += self.u[0]; v[:, 1] += self.y[0]; v[:, 2] += self.z[0]
        return v, f   # skimage winding is outward for this grid (checked: positive volume)


class Pts:
    """field evaluation at arbitrary points (for placing parts on the body surface)"""
    def __init__(self, u, y, z):
        self.U, self.Y, self.Z = (np.asarray(a, float) for a in np.broadcast_arrays(u, y, z)); self.AY = np.abs(self.Y)


def surface(fieldfn, p0, d, span=1.5, n=600):
    """first point along p0 + t*d (t in 0..span) where the body field turns negative (the body surface); None if none"""
    t = np.linspace(0, span, n); P = np.asarray(p0, float)[None] + t[:, None] * np.asarray(d, float)[None]
    F = fieldfn(Pts(P[:, 0], P[:, 1], P[:, 2])); i = np.nonzero(F < 0)[0]
    if not len(i): return None
    i = i[0]
    if i == 0: return P[0]
    a, b = F[i - 1], F[i]; s = a / (a - b); return P[i - 1] + s * (P[i] - P[i - 1])
