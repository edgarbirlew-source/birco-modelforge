# Hunyuan mesh -> builder frame (x right, y nose, z up), largest part only, scaled per axis to published size, grey paint material
import sys, numpy as np, trimesh
src, dst = sys.argv[1], sys.argv[2]; L, W, H = 4.549, 1.945, 1.220
m = trimesh.load(src, force='mesh')
parts = m.split(only_watertight=False); parts = sorted(parts, key=lambda p: -len(p.faces))
print('parts', [len(p.faces) for p in parts[:6]])
m = trimesh.util.concatenate([p for p in parts if len(p.faces) > 2000])
v = m.vertices.copy()   # hunyuan: x width, y up, z length
P = np.c_[v[:, 0], v[:, 2], v[:, 1]]
if '--flip' in sys.argv: P[:, 0] *= -1; P[:, 1] *= -1
lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
P = (P - [c[0], c[1], lo[2]]) / (hi - lo) * [W, L, H]
np.save(dst + '.npy', P)   # builder frame copy
G = np.c_[P[:, 0], P[:, 2], -P[:, 1]]   # glTF is Y-up, nose -Z
m = trimesh.Trimesh(G, m.faces, process=False)
m.fix_normals()
m.visual = trimesh.visual.ColorVisuals(m, face_colors=[150, 150, 160, 255])
mat = trimesh.visual.material.PBRMaterial(name='paint_body', baseColorFactor=[0.42, 0.16, 0.75, 1], metallicFactor=0.2, roughnessFactor=0.4)
m.visual = trimesh.visual.TextureVisuals(material=mat)
m.export(dst); print('ok', m.extents, len(m.faces))
