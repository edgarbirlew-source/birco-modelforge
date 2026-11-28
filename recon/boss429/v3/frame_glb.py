# frame.json (from pony_g1.py --frame=) + photo top-line guides -> boss429 wire frame GLB (thin tubes), Y-up nose -Z like the car
import json, sys, numpy as np, trimesh
J = json.load(open(sys.argv[1])); OUT = sys.argv[2]
guides = [np.load(p) for p in sys.argv[3:]]          # photo top profiles (y from front axle, z), drawn on the centre line
yf = J['wheels'][0][1]
def tube(P, r, seg=6):
    P = np.asarray(P, float); P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
    if len(P) < 2: return None
    V = []; F = []
    for i, p in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t) + 1e-12
        a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(t, a); u /= np.linalg.norm(u); v = np.cross(t, u)
        for k in range(seg):
            th = 2 * np.pi * k / seg; V.append(p + r * (np.cos(th) * u + np.sin(th) * v))
    for i in range(len(P) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg; F += [[a, b, b + seg], [a, b + seg, a + seg]]
    return trimesh.Trimesh(np.array(V), np.array(F), process=False)
def yup(m):  # blender z-up nose +Y -> glTF y-up nose -Z
    V = m.vertices.copy(); m.vertices = np.c_[V[:, 0], V[:, 2], -V[:, 1]]; return m
def mat(rgb, emit=False):
    return trimesh.visual.material.PBRMaterial(baseColorFactor=[*rgb, 255], metallicFactor=0.0, roughnessFactor=0.6,
                                               emissiveFactor=[c / 255 * 0.6 for c in rgb] if emit else None)
groups = {'frame_sections': ([tube(r + [r[0]], 0.0035) for r in J['rings']], (40, 120, 255)),
          'frame_long_lines': ([tube(l, 0.0025) for l in J['long']], (90, 170, 255)),
          'frame_design_curves': ([tube(c, 0.006) for c in J['curves'].values()], (255, 150, 20))}
wl = []
for (x, y, z) in J['wheels']:
    for sd in (1, -1):
        a = np.linspace(0, 2 * np.pi, 73); wl.append(tube(np.c_[np.full(73, sd * x), y + J['tyre_r'] * np.cos(a), z + J['tyre_r'] * np.sin(a)], 0.005))
groups['frame_wheels'] = (wl, (60, 60, 64))
gl = []
for g in guides:
    P = np.c_[np.zeros(len(g)), g[:, 0] + yf, g[:, 1]][::3]
    gl.append(tube(P, 0.005))
if gl: groups['photo_top_lines'] = (gl, (230, 30, 40))
sc = trimesh.Scene()
for name, (ms, rgb) in groups.items():
    m = trimesh.util.concatenate([x for x in ms if x is not None]); yup(m)
    m.visual = trimesh.visual.TextureVisuals(material=mat(rgb, emit=True)); sc.add_geometry(m, node_name=name, geom_name=name)
sc.export(OUT); print(OUT, {k: len(v[0]) for k, v in groups.items()})
