# v14 step 1: clean feature-free body shell from the original scan's winding-number volume.
# Removes thin/detached parts (wing, mirrors, wipers, fins), fills pockets (vents, intakes, cowl holes), mirrors L/R,
# smooths, carves clean wheel wells, marching cubes. Output: shell.npz (V, F) glTF frame + parts.json (wing/mirror boxes).
import numpy as np, scipy.ndimage as nd, json, trimesh, sys
from skimage.measure import marching_cubes
d = np.load('../v12/bodyVF.npz'); V0 = d['V']; H = 0.007; lo = V0.min(0) - 4 * H
ins = np.load('../v12/skinA.ply.w.npy') > 0.5; dims = np.array(ins.shape)
XS = lo[0] + H * np.arange(dims[0]); YS = lo[1] + H * np.arange(dims[1]); ZS = lo[2] + H * np.arange(dims[2])
E_ = 4
e = nd.binary_erosion(ins, iterations=E_); lab, n = nd.label(e); sz = nd.sum(e, lab, range(1, n + 1)); o = np.argsort(-sz)
parts = {}; rem = np.zeros_like(ins)
for k in o[1:4]:
    m = lab == k + 1; mm = nd.binary_dilation(m, iterations=E_ + 1) & ins; rem |= mm; idx = np.argwhere(mm)
    P = lo + idx * H; c = P.mean(0); parts['wing' if abs(c[0]) < 0.3 else ('mirror_r' if c[0] > 0 else 'mirror_l')] = {'min': P.min(0).tolist(), 'max': P.max(0).tolist()}
body = ins & ~rem
body[:, YS > 0.97, :] &= (ZS <= 1.75)[None, None, :]
for k_, b_ in parts.items():
    if k_.startswith('mirror'):
        mn, mx = np.array(b_['min']) - 0.03, np.array(b_['max']) + 0.03
        sx = (np.abs(XS) > 0.90)[:, None, None] & ((YS > mn[1]) & (YS < mx[1]))[None, :, None] & ((ZS > mn[2]) & (ZS < mx[2]))[None, None, :]
        body &= ~sx          # wing + stands go; rebuilt as parts
print('parts', json.dumps(parts))
# column fill (x,z), top surface only (y > 0.70): closes hood vents, cowl holes, roof/engine pockets
any_y = body.any(1); ylo = np.argmax(body, 1); yhi = dims[1] - 1 - np.argmax(body[:, ::-1, :], 1)
J = np.arange(dims[1])[None, :, None]
body = body | (any_y[:, None, :] & (J >= ylo[:, None, :]) & (J <= yhi[:, None, :]) & (YS > 0.70)[None, :, None])
# side intakes: fill along x inside their box only (rebuilt as clean recessed parts)
bx = (((YS > 0.33) & (YS < 1.02))[None, :, None] & ((ZS > 0.30) & (ZS < 1.06))[None, None, :]) | (((YS > 0.20) & (YS < 0.93))[None, :, None] & ((np.abs(ZS + 1.269) < 0.62) | (np.abs(ZS - 1.437) < 0.62))[None, None, :])
anyx = body.any(0); xlo = np.argmax(body, 0); xhi = dims[0] - 1 - np.argmax(body[::-1], 0); I = np.arange(dims[0])[:, None, None]
body = body | (bx & anyx[None] & (I >= xlo[None]) & (I <= xhi[None]))
# mirror L/R about x = 0
xm = np.clip(np.round((-XS - lo[0]) / H).astype(int), 0, dims[0] - 1)
f = 0.5 * (body.astype(np.float32) + body[xm].astype(np.float32))
orig = (ins & ~rem); orig = 0.5 * (orig.astype(np.float32) + orig[xm].astype(np.float32)) >= 0.5
fb = f >= 0.5
def topH(b):
    a = b.any(1); return np.where(a, YS[dims[1] - 1 - np.argmax(b[:, ::-1, :], 1)], np.nan)
Hs, Ho = topH(fb), topH(orig)
dep = np.nan_to_num(Hs - Ho, nan=0.0)
pm = nd.gaussian_filter((dep > 0.025).astype(np.float32), 1.5) > 0.5
pm = nd.binary_opening(pm, iterations=2)
lab2, n2 = nd.label(pm); keep = np.zeros_like(pm)
POCK = []
for k in range(1, n2 + 1):
    mk = lab2 == k; area = mk.sum() * H * H
    if area < 0.004: continue
    d_ = float(np.clip(np.median(dep[mk]), 0.02, 0.06)); keep |= mk
    c = np.argwhere(mk).mean(0); POCK.append(dict(x=float(XS[int(c[0])]), z=float(ZS[int(c[1])]), area=round(area, 4), depth=round(d_, 3)))
    dep[mk] = d_
print('top pockets', POCK)
np.save('pockets_top.npy', keep); np.save('Hs.npy', Hs)
pocket_depth = np.where(keep, dep, 0.0)
np.save('filled.npy', f >= 0.5); np.save('grid.npy', np.r_[lo, H])
if len(sys.argv) > 4: sys.exit()
s = nd.distance_transform_edt(f >= 0.5) - nd.distance_transform_edt(f < 0.5)
s = (s * H).astype(np.float32)
s = nd.gaussian_filter(s, (float(sys.argv[1]), float(sys.argv[1]), float(sys.argv[2])))
X, Y, Z = np.meshgrid(XS, YS, ZS, indexing='ij', sparse=True)
for cy, cz, ra, yc in ((0.395, -1.269, 0.435, 0.80), (0.39, 1.437, 0.445, 0.86)):
    r = np.sqrt((Y - cy) ** 2 + (Z - cz) ** 2)
    g = np.minimum(np.minimum(ra - r, np.abs(X) - 0.62), yc - Y)
    s = np.minimum(s, -g)
# crisp vents: carve each top pocket as a clean prism (smoothed 2D outline, flat-ish floor following the skin)
sd2 = nd.distance_transform_edt(~keep) - nd.distance_transform_edt(keep); sd2 = nd.gaussian_filter(sd2.astype(np.float32), 1.0) * H   # + outside
floor = np.nan_to_num(Hs, nan=-9) - nd.gaussian_filter(pocket_depth, 2.0)
YY = YS[None, :, None]
carve = np.maximum(sd2[:, None, :], floor[:, None, :] - YY)          # < 0 inside the pocket
if __import__("os").environ.get("CARVE"): s = np.minimum(s, carve.astype(np.float32))
v, fc, _, _ = marching_cubes(s, 0.0); v = v * H + lo
m = trimesh.Trimesh(v, fc, process=True); trimesh.smoothing.filter_taubin(m, iterations=int(sys.argv[3]) if len(sys.argv) > 3 else 0); ps = m.split(only_watertight=False); m = max(ps, key=lambda p: len(p.faces))
print('shell faces', len(m.faces), 'watertight', m.is_watertight, 'bounds', np.round(m.bounds, 3).tolist())
np.savez('shell.npz', V=m.vertices, F=m.faces); json.dump(parts, open('parts.json', 'w'), indent=1); m.export('shell.ply')
