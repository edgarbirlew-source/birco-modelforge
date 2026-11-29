# v19 roof rear: the roof runs as one smooth surface to the rear-glass edge (the scan's groove and kick before the edge go).
import bpy
# HF median+gaussian (lip.py method) on a height field where the cover beyond the edge is replaced by the roof's own
# polynomial extrapolation, so the filter never sees the drop. Zone verts projected to it (closest point), blended at the
# zone edge; the step face below the edge follows its top corner. Writes the edge line for the cut hook (paint above it).
import numpy as np, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import median_filter, gaussian_filter
SH, HF, OUT = sys.argv[1:4]
d = np.load(HF); H, xs, zs = d['H'], d['xs'], d['zs']
H = 0.5 * (H + H[:, ::-1]); X, Z = np.meshgrid(xs, zs)
def basis(x, z, I=3, J=3): return np.stack([(x ** 2) ** i * z ** j for i in range(I + 1) for j in range(J + 1)], -1)
m = (np.abs(X) < 0.64) & (Z > 0.05) & (Z < 0.62) & np.isfinite(H)
cf, *_ = np.linalg.lstsq(basis(X[m], Z[m]), H[m], rcond=None)
P = basis(X, Z) @ cf
ZE = 0.704; XE = 0.37                                           # cover front edge (straight across) and its half width
# v19b: per column cubic y(z) fitted on the clean roof (z 0.25-0.60), coefficients smoothed across x: no filter bias, no ripple
from scipy.ndimage import gaussian_filter1d
mm = (np.abs(X) < 0.60) & (Z > 0.40) & (Z < 0.60) & np.isfinite(H)
cf2, *_ = np.linalg.lstsq(basis(X[mm], Z[mm], 3, 2), H[mm], rcond=None)
_r = H[mm] - basis(X[mm], Z[mm], 3, 2) @ cf2; print('roof fit rms mm %.2f p99 %.2f' % (np.sqrt((_r ** 2).mean()) * 1000, np.percentile(abs(_r), 99) * 1000))
Hs = np.nan_to_num(H.copy(), nan=0.9); band = (zs > 0.3) & (zs < 0.80)
Hs[band] = basis(X[band], Z[band], 3, 2) @ cf2
j = np.abs(xs) < 0.75; i = (zs > 0.25) & (zs < 0.95); XX, ZZ = np.meshgrid(xs[j], zs[i]); HS = Hs[np.ix_(i, j)]
nz, nx = XX.shape; idx = np.arange(nz * nx).reshape(nz, nx)
q = np.c_[idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()]
T = BVHTree.FromPolygons([tuple(v) for v in np.c_[XX.ravel(), HS.ravel(), ZZ.ravel()]], [tuple(f) for f in q])
s = np.load(SH); V, F, cls = s['V'].copy(), s['F'].copy(), s['cls'].copy()
def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
ax = np.abs(V[:, 0])
zt = np.where(ax < XE, ZE - 0.001, 0.70)                        # zone end: the edge behind the cover, else 0.70
ii = np.where((ax < 0.62) & (V[:, 2] > 0.42) & (V[:, 2] < zt) & (V[:, 1] > 1.0))[0]
w = ramp(0.62, 0.57, ax[ii]) * ramp(0.42, 0.49, V[ii, 2]) * np.where(ax[ii] < XE, 1.0, ramp(0.70, 0.66, V[ii, 2]))
w *= np.where(ax[ii] < XE, 1.0, ramp(XE + 0.03, XE + 0.0, ax[ii]) * 0 + 1)
NP = np.array([T.find_nearest(Vector(V[k]), 0.3)[0] or Vector(V[k]) for k in ii])
D = NP - V[ii]; V[ii] += w[:, None] * D
print('roof verts %d move mm p50 %.1f p95 %.1f max %.1f' % (len(ii), *np.percentile(np.linalg.norm(D, axis=1) * 1000, [50, 95, 100])))
# step face under the edge follows its top corner
xe = np.linspace(-XE, XE, 149); ye_old = np.interp(xe, xs, H[np.argmin(abs(zs - (ZE - 0.004)))])
ye_new = np.array([Hs[np.argmin(abs(zs - (ZE - 0.004))), np.argmin(abs(xs - x))] for x in xe])
st = np.where((ax < XE) & (V[:, 2] >= ZE - 0.001) & (V[:, 2] < ZE + 0.03) & (V[:, 1] > 1.06))[0]
yo = np.interp(V[st, 0], xe, ye_old); dy = np.interp(V[st, 0], xe, ye_new) - yo
f = np.clip((V[st, 1] - 1.06) / np.maximum(yo - 1.06, 1e-3), 0, 1); V[st, 1] += dy * f
print('step verts %d corner move mm p50 %.1f max %.1f' % (len(st), np.median(dy) * 1000, np.abs(dy).max() * 1000))
np.savez(OUT, V=V, F=F, cls=cls)
np.save(OUT.replace('.npz', '_edge.npy'), np.c_[xe, ye_new])
