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


# ------------------------------------------------------------------------------------------------------- G2 export --
def _lin(c):
    """sRGB 0-255 -> linear 0-1 (glTF baseColorFactor is linear; G1 passed sRGB values, which washed the orange out)."""
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


MATS2 = {  # sRGB base colour, metallic, roughness, alpha, textured
    'glass':     ((14, 20, 26), 0.0, 0.03, 0.62, False),   # dark tint, see-through (alpha blend)
    'interior':  ((24, 24, 26), 0.0, 0.85, 1.0, False),
    'rim_well':  ((28, 28, 30), 0.3, 0.6, 1.0, False),
    'chrome':    ((225, 226, 230), 1.0, 0.12, 1.0, False),
    'tyre':      ((255, 255, 255), 0.0, 0.85, 1.0, True),  # sidewall atlas (GOODYEAR lettering)
    'tread':     ((22, 22, 23), 0.0, 0.92, 1.0, False),
    'spokes':    ((232, 92, 14), 0.25, 0.35, 1.0, False),  # Gulf orange 5-spoke
}
WHEEL_MAT = {0: 'rim_well', 5: 'rim_well', 1: 'chrome', 7: 'chrome', 2: 'tyre', 4: 'tyre', 3: 'tread', 6: 'spokes'}


def material2(name, tex=None):
    col, met, rough, alpha, use_tex = MATS2[name]
    lc = _lin(col).tolist()
    kw = dict(name=name, baseColorFactor=[1, 1, 1, alpha] if (use_tex and tex is not None) else lc + [alpha],
              metallicFactor=met, roughnessFactor=rough, doubleSided=name == 'glass')
    if alpha < 1: kw['alphaMode'] = 'BLEND'
    if use_tex and tex is not None: kw['baseColorTexture'] = tex
    return trimesh.visual.material.PBRMaterial(**kw)


def material_g1_linear(name, tex=None):
    """G1 part materials with the colour factors converted to linear."""
    col, met, rough, alpha, use_tex = MATS[name]
    m = material(name, tex)
    if not (use_tex and tex is not None): m.baseColorFactor = (np.r_[_lin(col), alpha] * 255).round().astype(np.uint8)
    return m


def scene2(b, P, inner, W, livery=None, tyre_tex=None, wheel_specs=None):
    from . import wheels as WH
    sc = trimesh.Scene(); specs = wheel_specs or WH.specs()
    for name, p in P.items():
        m = trimesh.Trimesh(p['vertices'], p['faces'], process=False)
        n = vertex_normals(b, p['vertices'], p['st'], m)
        st = p['st']; uv = np.c_[np.where(st[:, 1] >= 0, st[:, 1], 0.0), np.where(st[:, 0] >= 0, st[:, 0], 0.0)]
        g = trimesh.Trimesh((p['vertices'] * IN) @ GL.T, p['faces'], vertex_normals=n @ GL.T, process=False)
        mat = material2('glass') if name.startswith('glass_') else material_g1_linear(name, livery)
        g.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
        sc.add_geometry(g, node_name=name, geom_name=name)
    g = trimesh.Trimesh((inner.vertices * IN) @ GL.T, inner.faces, process=False)
    g.visual = trimesh.visual.TextureVisuals(material=material2('interior')); sc.add_geometry(g, node_name='interior', geom_name='interior')
    for k, (wm, lab) in W.items():
        sp = specs[k]
        for mname in sorted(set(WHEEL_MAT.values())):
            ids = [i for i, v in WHEEL_MAT.items() if v == mname]; f = np.nonzero(np.isin(lab, ids))[0]
            if not len(f): continue
            used = np.unique(wm.faces[f]); remap = -np.ones(len(wm.vertices), int); remap[used] = np.arange(len(used))
            V = wm.vertices[used]; d = V - sp['center']; od = sp['od'] + 0.4
            uv = np.c_[0.5 - sp['outward'] * d[:, 0] / od, 0.5 + d[:, 2] / od]
            g = trimesh.Trimesh((V * IN) @ GL.T, remap[wm.faces[f]], process=False)
            # flat-shade the spokes / nut / lip edges: split vertices so the hard edges stay crisp
            if mname in ('spokes', 'chrome', 'rim_well'): g = g.copy(); g.unmerge_vertices(); uv = uv[remap[wm.faces[f]]].reshape(-1, 2) if False else np.zeros((len(g.vertices), 2))
            g.visual = trimesh.visual.TextureVisuals(uv=uv, material=material2(mname, tyre_tex))
            sc.add_geometry(g, node_name=f'wheel_{k}_{mname}', geom_name=f'wheel_{k}_{mname}')
    return sc
