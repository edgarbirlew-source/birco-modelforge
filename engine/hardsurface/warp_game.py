"""Approach B trial: warp the clean game F-350 onto the photo-measured proportions (record frame), component by
component. Topology, part names and materials are kept; only vertex positions move. Wheels are rescaled about their
own centres (round stays round) and re-placed at the measured axles."""
import sys, json, numpy as np, trimesh
src, out = sys.argv[1:3]
s = trimesh.load(src); hub = np.array([0, 0.505, -2.42])
zmap = ([-0.964, -0.81, 0, 0.74, 0.788, 2.03, 3.02, 3.07, 4.51, 5.66, 5.802],
        [-1.06, -0.80, 0, 0.669, 0.696, 1.870, 2.753, 2.82, 4.379, 5.49, 5.65])
Y = {  # (game y above front hub -> photo y above hub), per region
 'front': ([-0.505, 0.0, 0.507, 1.055, 1.11, 1.40], [-0.40, 0.0, 0.479, 0.757, 0.888, 1.12]),
 'cab':   ([-0.505, 0.0, 1.045, 1.671, 1.725, 1.80], [-0.40, 0.0, 0.938, 1.448, 1.52, 1.595]),
 'bed':   ([-0.505, 0.0, 1.045, 1.725, 1.80], [-0.40, 0.0, 0.97, 1.487, 1.562])}
sm = lambda a, b, z: np.clip((z - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((z - a) / (b - a), 0, 1))
def ymap(y, zt):
    yf, yc, yb = (np.interp(y, *Y[k]) for k in ('front', 'cab', 'bed'))
    w1 = sm(0.45, 0.80, zt); w2 = sm(2.70, 3.00, zt)
    return yf * (1 - w1) + (yc * (1 - w2) + yb * w2) * w1
R_T = 0.405 / 0.505
out_scene = trimesh.Scene()
for n in s.graph.nodes_geometry:
    T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T); v = m.vertices - hub
    if n.startswith('wheel_'):
        front = n.startswith('wheel_F'); grp = [k for k in s.graph.nodes_geometry if k[:8] == n[:8]]
        b = np.concatenate([trimesh.transform_points(s.geometry[s.graph[k][1]].bounds, s.graph[k][0]) for k in grp]) - hub
        c = (b.min(0) + b.max(0)) / 2; tz = 0.0 if front else 4.379
        sx = (0.245 / 0.357) if front else 0.88
        v = (v - c) * [sx * R_T if front else sx, R_T, R_T] + [c[0] * (1 if front else 0.97), 0.0, tz]
    else:
        zt = np.interp(v[:, 2], *zmap); yt = ymap(v[:, 1], zt); x = v[:, 0].copy()
        if n.startswith('hood'):   # hood leading edge sits behind the grille face (photo: hood corner z -0.679)
            zt = np.where(zt < -0.45, -0.45 + (zt + 0.45) * (0.24 / 0.35), zt)
        if n.startswith('mirror'): x = np.sign(x) * (np.abs(x) - 0.146)
        if n.startswith('fender_R'): x = np.sign(x) * (0.94 + (np.abs(x) - 0.94) * 0.874)
        if n.startswith('step_'): x = np.sign(x) * (np.abs(x) - 0.12)
        v = np.c_[x, yt, zt]
    m.vertices = v; out_scene.add_geometry(m, node_name=n, geom_name=n)
out_scene.export(out); print('wrote', out)
