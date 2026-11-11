# v6 GLBs: main = one colour-from-photos mesh; evidence = same geometry, outline-filled faces in blue.
import numpy as np, trimesh, sys
W, out, ev = sys.argv[1], sys.argv[2], sys.argv[3]
z = np.load(W + '/mesh_v6.npz'); V = z['V']; F = z['F']; C = z['C']; FM = z['FM']
Vg = np.c_[V[:, 0], V[:, 2], -V[:, 1]] / 1000.0
Vg[:, 1] -= Vg[:, 1].min(); Vg[:, 0] -= (Vg[:, 0].max() + Vg[:, 0].min()) / 2; Vg[:, 2] -= (Vg[:, 2].max() + Vg[:, 2].min()) / 2
# glTF vertex colours are linear; photo colours are sRGB
col = np.c_[(np.clip(C, 0, 1) ** 2.2 * 255).astype(np.uint8), np.full(len(V), 255, np.uint8)]
sc = trimesh.Scene(); m = trimesh.Trimesh(Vg, F, process=False); m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=col)
sc.add_geometry(m, geom_name='slide', node_name='slide'); sc.export(out)
sc = trimesh.Scene()
for name, mask in (('measured_surface', FM), ('filled_in_surface', ~FM)):
    f = F[mask]; u = np.unique(f); rm = -np.ones(len(V), int); rm[u] = np.arange(len(u)); m = trimesh.Trimesh(Vg[u], rm[f], process=False)
    if name == 'measured_surface': m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=col[u])
    else: m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name='filled_in_blue', baseColorFactor=[38, 115, 255, 255], roughnessFactor=0.6, metallicFactor=0.0))
    sc.add_geometry(m, geom_name=name, node_name=name)
sc.export(ev); print('ok')
