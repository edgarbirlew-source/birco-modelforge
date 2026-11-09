"""G9 export: body (UV atlas, solid-colour base texture) + four generic wheels (tyre + rim at the spec positions and
sizes) as a glTF 2.0 binary. glTF frame: metres, +X = nose, +Y = up, +Z = car's right (our y is the car's left).
"""
import os
import numpy as np, trimesh
from PIL import Image
from . import geom as G

IN = 0.0254


def to_gltf(V):
    V = np.asarray(V, float) * IN
    return np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)


def from_gltf(V):
    V = np.asarray(V, float) / IN
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)


def revolve(profile, n=48):
    """profile: (r, y) points; revolve about the y axis (wheel axle). Returns V, F (closed by the profile ends)."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); m = len(profile)
    V = np.array([[r * np.cos(t), y, r * np.sin(t)] for t in a for (r, y) in profile])
    F = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            p, q, r_, s = i * m + k, j * m + k, j * m + k + 1, i * m + k + 1
            F += [[p, q, r_], [p, r_, s]]
    return V, np.array(F)


def tyre_mesh(r, w, rim_r):
    hw = w / 2; sw = min(1.2, 0.12 * w)
    prof = [(rim_r, -hw * 0.92), (r - sw, -hw), (r - 0.25 * sw, -hw + 0.4 * sw), (r, -hw + sw), (r, hw - sw),
            (r - 0.25 * sw, hw - 0.4 * sw), (r - sw, hw), (rim_r, hw * 0.92), (rim_r, -hw * 0.92)]
    return revolve(prof, 56)


def rim_mesh(rim_r, w, outer_sign):
    hw = w / 2 * 0.9; dish = 1.2
    prof = [(0.0, outer_sign * (hw - dish)), (rim_r * 0.3, outer_sign * (hw - dish)), (rim_r * 0.92, outer_sign * (hw - 0.3)),
            (rim_r, outer_sign * hw), (rim_r, -outer_sign * hw), (0.0, -outer_sign * hw * 0.5)]
    return revolve(prof, 40)


def wheels(spec, rim_rgb):
    out = []
    names = ['FL', 'FR', 'RL', 'RR']
    if os.environ.get('G14_WHEELS') == 'detailed':
        # detailed running gear from the parts library (recon.parts.running): grooved tyre with tread, alloy barrel,
        # 5 spokes, hub and knock-off, vented disc; split by material so the game can shade each one
        from ..parts import running as RN
        groups = (('tyre', (2, 3, 4), (18, 18, 18), 0.85, 0.0), ('rim', (0, 5, 6), tuple(int(x) for x in rim_rgb), 0.35, 0.6),
                  ('chrome', (1, 7), (200, 200, 205), 0.15, 1.0), ('disc', (8,), (90, 90, 95), 0.5, 0.8))
        for nm, c, tyre in zip(names, G.wheel_centres(spec), [spec['tyre_f']] * 2 + [spec['tyre_r']] * 2):
            m, fl = RN.wheel(dict(width=tyre['width'], od=tyre['diameter'], rim_d=tyre['rim'], center=c, outward=np.sign(c[1])), nseg=32)
            for g, labs, rgb, rough, metal in groups:
                sel = np.isin(fl, labs)
                if not sel.any(): continue
                sub = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces)[sel], process=False); sub.remove_unreferenced_vertices()
                out.append((g + '_' + nm, np.asarray(sub.vertices), np.asarray(sub.faces), rgb, rough, metal))
        return out
    for nm, c, (r, w), tyre in zip(names, G.wheel_centres(spec), G.wheel_dims(spec), [spec['tyre_f']] * 2 + [spec['tyre_r']] * 2):
        rim_r = tyre['rim'] / 2 + 0.6
        V, F = tyre_mesh(r, w, rim_r); out.append(('tyre_' + nm, V + c, F, (18, 18, 18), 0.85, 0.0))
        V, F = rim_mesh(rim_r, w, np.sign(c[1])); out.append(('rim_' + nm, V + c, F, tuple(int(x) for x in rim_rgb), 0.35, 0.6))
    return out


def build(body_V, body_F, uv, atlas_rgb, spec, rim_rgb, path, extra=()):
    sc = trimesh.Scene()
    mat = trimesh.visual.material.PBRMaterial(name='paint', baseColorTexture=Image.fromarray(atlas_rgb), metallicFactor=0.0,
                                              roughnessFactor=0.32)
    body = trimesh.Trimesh(to_gltf(body_V), body_F, process=False,
                           visual=trimesh.visual.TextureVisuals(uv=np.c_[uv[:, 0], 1 - uv[:, 1]], material=mat))
    sc.add_geometry(body, node_name='body_paint', geom_name='body_paint')
    for nm, V, F, rgb, rough, metal in wheels(spec, rim_rgb):
        m = trimesh.visual.material.PBRMaterial(name=nm.split('_')[0], baseColorFactor=list(rgb) + [255], roughnessFactor=rough, metallicFactor=metal)
        g = trimesh.Trimesh(to_gltf(V), F, process=False, visual=trimesh.visual.TextureVisuals(material=m))
        trimesh.repair.fix_normals(g)
        sc.add_geometry(g, node_name=nm, geom_name=nm)
    for nm, V, F, rgb, *rm in extra:      # add-on and feature parts: plain colour (optional roughness, metal)
        rough, metal = (rm + [0.32, 0.0])[:2] if len(rm) < 2 else rm[:2]
        m = trimesh.visual.material.PBRMaterial(name=nm, baseColorFactor=list(rgb) + [255], roughnessFactor=rough, metallicFactor=metal)
        g = trimesh.Trimesh(to_gltf(V), F, process=False, visual=trimesh.visual.TextureVisuals(material=m))
        if g.is_watertight: trimesh.repair.fix_normals(g)     # an open sheet keeps its own winding
        sc.add_geometry(g, node_name=nm, geom_name=nm)
    # vertex normals in the file: without them a glTF viewer lights the model black
    open(path, 'wb').write(trimesh.exchange.gltf.export_glb(sc, include_normals=True))
    return sc


def load(path):
    """GLB -> {name: (V inches in the G9 frame, F)}."""
    sc = trimesh.load(path, force='scene'); out = {}
    for name, g in sc.geometry.items():
        out[name] = (from_gltf(g.vertices), np.asarray(g.faces))
    return out
