# Keep only fitted points that lie inside the slide's outline in all but ALLOW photos (with DIL voxels of slack).
# Flaps of the fit that hang off the toe and heel stick out of the outline in other photos, so this removes them.
import numpy as np, open3d as o3d, sys
from scipy import ndimage
W, HC, ALLOW, DIL = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
c = np.load(HC); shape = tuple(c['shape']); lo = c['lo']; vox = 1.0
inside = (c['o'] <= ALLOW).reshape(shape)
if DIL: inside = ndimage.binary_dilation(inside, iterations=DIL)
pc = o3d.io.read_point_cloud(W + '/gs_pts.ply'); P = np.asarray(pc.points)
ijk = np.floor((P - lo) / vox + 0.5).astype(int); ok = np.all((ijk >= 0) & (ijk < np.array(shape)), 1)
keep = np.zeros(len(P), bool); keep[ok] = inside[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
print('points', len(P), 'inside outlines', int(keep.sum()))
o3d.io.write_point_cloud(W + '/gs_pts.ply', pc.select_by_index(np.where(keep)[0]))
