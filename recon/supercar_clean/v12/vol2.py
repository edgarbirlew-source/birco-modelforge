# clean closed body skin: generalized winding number of the scan on a grid -> smoothed -> marching cubes (glTF Y-up frame)
import sys, numpy as np, igl, trimesh, scipy.ndimage as nd, time
from skimage.measure import marching_cubes
d = np.load(sys.argv[1]); V, F = d['V'], d['F']; H = float(sys.argv[2]); SIG = float(sys.argv[3]); OUT = sys.argv[4]
lo = V.min(0) - 4 * H; hi = V.max(0) + 4 * H; dims = np.ceil((hi - lo) / H).astype(int) + 1; print('dims', dims, dims.prod() / 1e6, 'M')
xs, ys, zs = [lo[i] + H * np.arange(dims[i]) for i in range(3)]
w = np.zeros(dims, np.float32); t = time.time()
for i in range(dims[0]):
    X, Y, Z = np.meshgrid([xs[i]], ys, zs, indexing='ij'); Q = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    w[i] = igl.fast_winding_number(V, F, Q).reshape(dims[1], dims[2])
print('winding', round(time.time() - t, 1), 's')
np.save(OUT + '.w.npy', w)
f = np.clip(w, 0, 1)
if SIG > 0: f = nd.gaussian_filter(f, SIG)
v, fc, _, _ = marching_cubes(f, 0.5); v = v * H + lo
out = trimesh.Trimesh(v, fc, process=True); parts = [p for p in out.split(only_watertight=False) if len(p.faces) > 500]
print('mc faces', len(out.faces), 'parts', len(parts), sorted(len(p.faces) for p in parts)[-6:])
trimesh.util.concatenate(parts).export(OUT)
