# v19 generic zone smoothing (lip.py method, any axis): height field of the skin seen along one axis (outermost hit), median
# (removes dents, bumps and scan marks smaller than the window) + gaussian, then every zone vert whose normal faces that axis is
# moved to the closest point of the smooth field, blended out at the zone edge and where the normal turns away.
# python3 zsmooth.py in.npz out.npz AXIS SIGN box  (box = a0,a1,b0,b1,c0,c1 in glTF x,y,z) [MED cells] [GAUSS cells] [RAMP m]
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import median_filter, gaussian_filter
a = sys.argv[1:]; IN, OUT, AX, SG = a[0], a[1], int(a[2]), float(a[3]); B = [float(t) for t in a[4].split(',')]
MED = int(a[5]) if len(a) > 5 else 25; GA = float(a[6]) if len(a) > 6 else 3; RP = float(a[7]) if len(a) > 7 else 0.04
NMIN = float(a[8]) if len(a) > 8 else 0.55; ST = 0.004
import os
PO = bool(os.environ.get('PAINTONLY'))
s = np.load(IN); V, F, cls = s['V'].copy(), s['F'].copy(), s['cls'].copy()
T0 = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F])
o = [k for k in range(3) if k != AX]; lo = np.array(B[0::2]); hi = np.array(B[1::2]); pad = 0.12
us = np.arange(lo[o[0]] - pad, hi[o[0]] + pad + 1e-9, ST); vs = np.arange(lo[o[1]] - pad, hi[o[1]] + pad + 1e-9, ST)
Hm = np.full((len(vs), len(us)), np.nan); dn = Vector(tuple(-SG if k == AX else 0 for k in range(3)))
for i, v_ in enumerate(vs):
    for j, u_ in enumerate(us):
        p = [0, 0, 0]; p[o[0]] = u_; p[o[1]] = v_; p[AX] = 3.0 * SG
        loc, nrm, idx, dist = T0.ray_cast(Vector(p), dn)
        if loc is not None and -nrm[AX] * SG > 0.25 and (not PO or cls[idx] == 0): Hm[i, j] = loc[AX]
from scipy.ndimage import distance_transform_edt
import os
if os.environ.get('HOLE'):
    _G = np.zeros(Hm.shape + (3,)); _U, _W = np.meshgrid(us, vs); _G[..., o[0]] = _U; _G[..., o[1]] = _W
    x, y, z = _G[..., 0], _G[..., 1], _G[..., 2]; Hm[eval(os.environ['HOLE'])] = np.nan
ok = np.isfinite(Hm); _ix = distance_transform_edt(~ok, return_distances=False, return_indices=True); fill = Hm[_ix[0], _ix[1]]
Hs = gaussian_filter(median_filter(fill, size=MED, mode='nearest'), GA)
# cells with no valid hit stay out of the field
UU, VV = np.meshgrid(us, vs); P = np.zeros(UU.shape + (3,)); P[..., o[0]] = UU; P[..., o[1]] = VV; P[..., AX] = Hs
nz, nx = UU.shape; idx = np.arange(nz * nx).reshape(nz, nx)
q = np.c_[idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()]
qk = ok[:-1, :-1].ravel() & ok[1:, :-1].ravel() & ok[1:, 1:].ravel() & ok[:-1, 1:].ravel()
T = BVHTree.FromPolygons([tuple(v) for v in P.reshape(-1, 3)], [tuple(f) for f in q[qk]])
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
for k in range(3): np.add.at(vn, F[:, k], fn)
vn = -vn; vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
def ramp(a_, b_, x): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
inb = np.all((V > lo) & (V < hi), axis=1) & (vn[:, AX] * SG > NMIN - 0.1)
ii = np.where(inb)[0]; w = np.ones(len(ii))
for k in range(3):
    if k == AX: continue
    w *= ramp(lo[k], lo[k] + RP, V[ii, k]) * ramp(hi[k], hi[k] - RP, V[ii, k])
w *= ramp(NMIN - 0.1, NMIN + 0.1, vn[ii, AX] * SG)
import os
if os.environ.get('WEXPR'):
    x, y, z = V[ii, 0], V[ii, 1], V[ii, 2]; w *= eval(os.environ['WEXPR'])
if PO:
    from scipy.spatial import cKDTree
    _np = V[F[cls != 0]].mean(1); _d, _ = cKDTree(_np).query(V[ii]); w *= np.clip((_d - float(os.environ.get('PO_D0', '0.008'))) / float(os.environ.get('PO_R', '0.03')), 0, 1)
# only verts that ARE the outermost skin along the axis (not a part behind it)
NP = np.zeros((len(ii), 3)); good = np.zeros(len(ii), bool)
for n, k in enumerate(ii):
    r = T.find_nearest(Vector(V[k]), 0.03)
    if r[0] is not None: NP[n] = r[0]; good[n] = True
ii, w, NP = ii[good], w[good], NP[good]
D = NP - V[ii]
if os.environ.get('MAXMV'): _m = float(os.environ['MAXMV']); w *= np.clip((_m - np.linalg.norm(D, axis=1)) / (_m * 0.4), 0, 1)
V[ii] += w[:, None] * D
print('%s zone verts %d move mm p50 %.1f p95 %.1f max %.1f' % (OUT, len(ii), *np.percentile(np.linalg.norm(D, axis=1) * 1000, [50, 95, 100])))
np.savez(OUT, V=V, F=F, cls=cls)
