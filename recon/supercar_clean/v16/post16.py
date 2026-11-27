# v16: after fairing, make the wheel arches exact circles (radial snap of the lip ring) and tidy the sill bottom
import sys, numpy as np, trimesh
m = trimesh.load(sys.argv[1], process=False); V = np.asarray(m.vertices, float).copy()
for cy, cz, ra in ((0.395, -1.269, 0.435), (0.39, 1.437, 0.445)):
    dy, dz = V[:, 1] - cy, V[:, 2] - cz; r = np.hypot(dy, dz)
    sel = (np.abs(V[:, 0]) > 0.60) & (r < ra + 0.006) & (r > ra - 0.03) & (V[:, 1] > 0.08)
    V[sel, 1] = cy + dy[sel] / r[sel] * ra; V[sel, 2] = cz + dz[sel] / r[sel] * ra
    print('arch snapped', int(sel.sum()))
trimesh.Trimesh(V, m.faces, process=False).export(sys.argv[2])
