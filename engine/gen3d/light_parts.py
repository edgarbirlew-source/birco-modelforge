# usage: light_parts.py STR_DIR OUT.glb [FACES]  -> parts GLB for the page: decimated, one named node per part, float positions
import sys, json, numpy as np, trimesh, fast_simplification
from scipy.spatial import cKDTree
d, out = sys.argv[1:3]; nf = int(sys.argv[3]) if len(sys.argv) > 3 else 120000
m = trimesh.load(d + '/aligned.glb', force='mesh', process=False); m.merge_vertices(); fl = np.load(d + '/face_labels.npy')
names = sorted(json.load(open(d + '/parts.json'))['parts'])
lab_src = fl; ctr = trimesh.load(d + '/aligned.glb', force='mesh', process=False).triangles_center
v, f = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_reduction=max(0, 1 - nf / len(m.faces)))
lab = lab_src[cKDTree(ctr).query(v[f].mean(1))[1]]
sc = trimesh.Scene()
for k, n in enumerate(names):
    sel = f[lab == k]
    if not len(sel): continue
    u, inv = np.unique(sel.ravel(), return_inverse=True)
    sc.add_geometry(trimesh.Trimesh(v[u], inv.reshape(-1, 3), process=False), node_name=n, geom_name=n)
sc.export(out); print(len(f), 'faces', out)
