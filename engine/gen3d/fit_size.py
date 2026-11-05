# usage: python engine/gen3d/fit_size.py GEN.glb REF.glb OUT_DIR -> OUT_DIR/T_bbox.npy, fitted.glb
# TRELLIS.2 meshes come out axis-aligned (x across, y up, z along, front at +z). Turn 180 deg about y so the front is
# at -z like G3, then scale each axis so the overall width, height and length match the reference (G3).
import sys, os, numpy as np, trimesh
g, r, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
a = trimesh.load(g, force='mesh', process=False); ref = trimesh.load(r, force='mesh', process=False)
R = np.diag([-1., 1., -1., 1.]); v = a.vertices @ R[:3, :3].T
lo, hi = v.min(0), v.max(0); rlo, rhi = ref.bounds
s = (rhi - rlo) / (hi - lo); t = rlo - lo * s
T = np.eye(4); T[:3, :3] = np.diag(s) @ R[:3, :3]; T[:3, 3] = t
print('per-axis scale x,y,z', s.round(3), 'length/height stretch vs uniform', round(s[2] / s[1], 3), 'width', round(s[0] / s[1], 3))
np.save(out + '/T_bbox.npy', T); b = a.copy(); b.apply_transform(T); b.export(out + '/fitted.glb'); print('extents', b.extents.round(3), 'ref', ref.extents.round(3))
