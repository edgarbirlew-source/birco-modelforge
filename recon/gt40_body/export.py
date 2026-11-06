"""Write the GT40 candidate as a GLB: one node per part, PBR materials, analytic smooth normals, livery UVs.

Coordinates: the model is built in inches, x forward, y left, z up. The GLB is metres in glTF convention
(X = x forward, Y = z up, Z = -y). Blender's glTF importer maps this back to x, y, z.
UVs of body parts: U = u (around the section), V = s (tail -> nose); texture row 0 = nose.
"""
import numpy as np, trimesh
from PIL import Image
from . import build, wheels as WH

IN = 0.0254
GL = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)     # (x, y, z) -> glTF

MATS = {  # base colour (sRGB 0-255), metallic, roughness, alpha, uses livery texture
    'paint':            ((126, 186, 226), 0.0, 0.32, 1.0, True),
    'glass_windshield': ((16, 20, 26), 0.0, 0.04, 1.0, False),     # opaque tinted glass: the body is a closed
    'glass_side':       ((16, 20, 26), 0.0, 0.04, 1.0, False),     # shell with no interior, so see-through glass
    'glass_rear':       ((16, 20, 26), 0.0, 0.04, 1.0, False),     # would show the inside of the paint
    'rear_louvres':     ((18, 18, 20), 0.2, 0.6, 1.0, True),
    'headlamp_covers':  ((235, 240, 245), 0.3, 0.08, 1.0, True),
    'driving_lamps':    ((230, 232, 236), 0.4, 0.1, 1.0, True),
    'grille':           ((14, 14, 16), 0.2, 0.7, 1.0, True),
    'vents':            ((10, 10, 12), 0.0, 0.8, 1.0, False),
    'taillights':       ((200, 60, 30), 0.1, 0.2, 1.0, True),
    'rear_grilles':     ((16, 16, 18), 0.2, 0.7, 1.0, True),
    'wheelhouse':       ((12, 12, 13), 0.0, 0.9, 1.0, False),
    'exhaust':          ((190, 190, 195), 1.0, 0.25, 1.0, False),
    'mirror':           ((215, 218, 222), 1.0, 0.12, 1.0, False),
    'mirror_glass':     ((200, 205, 210), 1.0, 0.03, 1.0, False),
    'tyre':             ((22, 22, 23), 0.0, 0.85, 1.0, True),
    'rim':              ((236, 120, 32), 0.3, 0.35, 1.0, True),
}


def vertex_normals(b, verts_in, st, mesh):
    n = mesh.vertex_normals.copy()
    ok = st[:, 0] >= 0
    if ok.any():
        n[ok] = build.surface_normals(b, st[ok, 0], st[ok, 1])
    return n


def material(name, tex=None):
    col, met, rough, alpha, use_tex = MATS[name]
    kw = dict(name=name, baseColorFactor=[col[0] / 255, col[1] / 255, col[2] / 255, alpha] if not (use_tex and tex is not None) else [1, 1, 1, alpha],
              metallicFactor=met, roughnessFactor=rough, doubleSided=False)
    if alpha < 1: kw['alphaMode'] = 'BLEND'
    if use_tex and tex is not None: kw['baseColorTexture'] = tex
    return trimesh.visual.material.PBRMaterial(**kw)


def scene(b, P, livery=None, wheel_tex=None):
    """P: parts from build.parts(); livery: PIL image (body atlas); wheel_tex: PIL image (wheel atlas)."""
    sc = trimesh.Scene()
    for name, p in P.items():
        m = trimesh.Trimesh(p['vertices'], p['faces'], process=False)
        n = vertex_normals(b, p['vertices'], p['st'], m)
        st = p['st']; uv = np.c_[np.where(st[:, 1] >= 0, st[:, 1], 0.0), np.where(st[:, 0] >= 0, st[:, 0], 0.0)]
        g = trimesh.Trimesh((p['vertices'] * IN) @ GL.T, p['faces'], vertex_normals=n @ GL.T, process=False)
        g.visual = trimesh.visual.TextureVisuals(uv=uv, material=material(name, livery))
        sc.add_geometry(g, node_name=name, geom_name=name)
    for k, sp in WH.specs().items():
        wm, lab, uv = WH.wheel_mesh(sp, 96, with_uv=True)
        for part, ids in (('tyre', (2, 3, 4)), ('rim', (0, 1, 5))):
            sel = np.isin(lab, ids)
            sub = wm.submesh([np.nonzero(sel)[0]], append=True)
            # keep uv by re-deriving from the face selection
            fidx = np.nonzero(sel)[0]; used = np.unique(wm.faces[fidx]); remap = -np.ones(len(wm.vertices), int); remap[used] = np.arange(len(used))
            g = trimesh.Trimesh((wm.vertices[used] * IN) @ GL.T, remap[wm.faces[fidx]], process=False)
            g.vertex_normals  # computed
            g.visual = trimesh.visual.TextureVisuals(uv=uv[used], material=material(part, wheel_tex))
            sc.add_geometry(g, node_name=f'wheel_{k}_{part}', geom_name=f'wheel_{k}_{part}')
    return sc
