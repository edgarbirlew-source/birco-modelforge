# signed distance skin: sign from the winding number (w.npy from vol2), exact distance to the scan in a narrow band,
# wheel wells carved as clean cylinders (radius from the original arch, never closer than tyre + gap), light SDF blur, marching cubes
import sys, numpy as np, igl, trimesh, scipy.ndimage as nd, time
from skimage.measure import marching_cubes
d = np.load(sys.argv[1]); V, F = d['V'], d['F']; H = float(sys.argv[2]); SIG = float(sys.argv[3]); OUT = sys.argv[4]; w = np.load(sys.argv[5])
lo = V.min(0) - 4 * H; dims = np.array(w.shape)
inside = w > 0.5
band = nd.binary_dilation(inside, iterations=4) & ~nd.binary_erosion(inside, iterations=4)
idx = np.argwhere(band); Q = lo + idx * H; t = time.time()
sq, _, _ = igl.point_mesh_squared_distance(Q, V, F); print('band pts', len(Q), round(time.time() - t, 1), 's')
s = np.where(inside, 4 * H, -4 * H).astype(np.float32)
s[band] = np.where(inside[band], 1, -1) * np.sqrt(sq)
# wheel wells (glTF frame: x side, y up, z length)
XS = lo[0] + H * np.arange(dims[0]); YS = lo[1] + H * np.arange(dims[1]); ZS = lo[2] + H * np.arange(dims[2])
X, Y, Z = np.meshgrid(XS, YS, ZS, indexing='ij', sparse=True)
for cy, cz, ra in ((0.395, -1.269, 0.435), (0.39, 1.437, 0.445)):
    r = np.sqrt((Y - cy) ** 2 + (Z - cz) ** 2)
    tops = [V[(np.abs(np.abs(V[:, 0]) - x0) < 0.02) & (np.abs(V[:, 2] - cz) < 0.06), 1].max() for x0 in (0.65, 0.75, 0.85, 0.95)]
    ycap = min(tops) - 0.022; print('well', cz, 'skin top', np.round(tops, 3), 'cap', round(ycap, 3))
    g = np.minimum(np.minimum(ra - r, np.abs(X) - 0.60), ycap - Y)          # > 0 inside the well (keeps 22 mm of fender skin on top)
    s = np.minimum(s, -g)
s = nd.gaussian_filter(s, SIG) if SIG > 0 else s
v, fc, _, _ = marching_cubes(s, 0.0); v = v * H + lo
out = trimesh.Trimesh(v, fc, process=True); parts = [p for p in out.split(only_watertight=False) if len(p.faces) > 500]
print('mc faces', len(out.faces), 'parts', len(parts))
trimesh.util.concatenate(parts).export(OUT)
