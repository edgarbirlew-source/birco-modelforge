# decimate the skin and give every face its class from v11 (nearest face), wells and underside dark
import sys, numpy as np, pymeshlab, trimesh, igl
IN, OUT, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
t0 = trimesh.load(IN, process=False); V = np.asarray(t0.vertices, float); F = np.asarray(t0.faces, np.int64); print('decimated', len(F))
s = trimesh.load('/tmp/claude-0/sc/v11/f5.glb'); CL = {'paint_body': 0, 'satin_trim': 1, 'glass': 2, 'light_tail': 3, 'light_head': 4}
RV, RF, RC = [], [], []; off = 0
for name in s.graph.nodes_geometry:
    T, g = s.graph[name]; gm = s.geometry[g]
    mat = gm.visual.material.name if hasattr(gm.visual, 'material') else ''
    if mat not in CL: continue
    x = gm.copy(); x.apply_transform(T); RV.append(x.vertices); RF.append(x.faces + off); RC.append(np.full(len(x.faces), CL[mat])); off += len(x.vertices)
RV = np.vstack(RV); RF = np.vstack(RF); RC = np.concatenate(RC); print('ref faces', len(RF), np.bincount(RC))
C = V[F].mean(1); d2, fi, _ = igl.point_mesh_squared_distance(C, RV, RF.astype(np.int64)); cls = RC[fi]
dist = np.sqrt(d2); print('transfer dist mm median/95/max', np.round(np.percentile(dist, [50, 95, 100]) * 1000, 1))
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
for cy, cz, ra in ((0.395, -1.269, 0.435), (0.39, 1.437, 0.445)):
    r = np.hypot(C[:, 1] - cy, C[:, 2] - cz); well = (r < ra + 0.012) & (np.abs(C[:, 0]) > 0.57) & (np.abs(C[:, 0]) < 0.99)
    cls[well] = 1
    # the arch lip just outside the well is body colour (no ragged black rim around the tyre)
    rad = np.c_[np.zeros(len(C)), C[:, 1] - cy, C[:, 2] - cz]; rad /= np.linalg.norm(rad, axis=1, keepdims=True) + 1e-9
    nr = (nrm * rad).sum(1); nx = nrm[:, 0] * np.sign(C[:, 0])
    lip = (r >= ra + 0.012) & (r < ra + 0.12) & (np.abs(C[:, 0]) > 0.62) & (cls == 1) & (C[:, 1] > 0.22) & ((nr > 0.2) | (nx > 0.5))
    cls[lip] = 0
cls[(nrm[:, 1] < -0.6) & (C[:, 1] < 0.30)] = 1     # underside
cls[(dist > 0.03) & (cls == 0) & (C[:, 1] < 0.35)] = 1
np.savez(OUT, V=V, F=F, cls=cls); print('classes', np.bincount(cls, minlength=5))
