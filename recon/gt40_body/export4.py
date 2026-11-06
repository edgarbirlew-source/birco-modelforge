"""G4 GLB: physically based car materials.

  paint        base colour atlas (paint + decals in one layer) + normal map (panel gaps, rivets, seals, mesh, flake)
               + ORM (cavity occlusion, roughness, metal), under a glossy clear coat (KHR_materials_clearcoat 1.0,
               roughness 0.03). Metallic flake only when the paint code has it.
  glass        KHR_materials_transmission + ior 1.5, slight grey-green tint, roughness 0.02: real reflections, the
               interior shows through
  lamp lenses  clear coat over the drawn reflector / lens
  chrome       metal 1.0, roughness 0.08; alloy rim barrel metal 1.0, roughness 0.28; spokes orange paint + clear coat
  tyres        matte rubber (roughness 0.9) with raised GOODYEAR lettering in the normal map
  interior     dark vinyl / painted metal (roughness 0.7)
glTF extensions are written into the JSON chunk after trimesh exports the file (trimesh has no clear-coat support).
"""
import json, struct, io
import numpy as np, trimesh
from PIL import Image
from . import export as E1, wheels as WH

IN, GL = E1.IN, E1.GL
_lin = E1._lin

# per body part: (sRGB factor, metallic, roughness, textured, extension key)
BODY = {
    'paint':            ((255, 255, 255), 0.0, 1.0, True, 'clearcoat'),
    'rear_louvres':     ((255, 255, 255), 0.0, 1.0, True, None),
    'headlamp_covers':  ((255, 255, 255), 0.0, 1.0, True, 'clearcoat'),
    'driving_lamps':    ((255, 255, 255), 0.0, 1.0, True, 'clearcoat'),
    'grille':           ((255, 255, 255), 1.0, 1.0, True, None),
    'vents':            ((255, 255, 255), 0.0, 1.0, True, None),
    'taillights':       ((255, 255, 255), 0.0, 1.0, True, 'clearcoat'),
    'rear_grilles':     ((255, 255, 255), 1.0, 1.0, True, None),
    'wheelhouse':       ((14, 14, 15), 0.0, 0.92, False, None),
    'exhaust':          ((200, 200, 204), 1.0, 0.22, False, None),
    'mirror':           ((228, 230, 234), 1.0, 0.07, False, None),
    'mirror_glass':     ((210, 214, 220), 1.0, 0.02, False, None),
}
GLASS = ((150, 166, 160), 0.0, 0.02)      # grey-green tint: transmission colour
WHEEL = {'rim_well': ((40, 40, 42), 1.0, 0.45, None), 'chrome': ((230, 232, 236), 1.0, 0.07, None),
         'alloy': ((196, 198, 202), 1.0, 0.28, None), 'tread': ((20, 20, 21), 0.0, 0.93, None),
         'spokes': ((232, 92, 14), 0.0, 0.4, 'clearcoat')}
WHEEL_MAT4 = {0: 'rim_well', 5: 'rim_well', 1: 'chrome', 7: 'chrome', 2: 'tyre', 4: 'tyre', 3: 'tread', 6: 'spokes'}
INTERIOR = ((70, 70, 74), 0.0, 0.7)


def _pbr(name, col, met, rough, tex=None, nrm=None, orm=None, alpha=1.0, double=False):
    kw = dict(name=name, baseColorFactor=list(_lin(col)) + [alpha] if tex is None else [1, 1, 1, alpha],
              metallicFactor=met, roughnessFactor=rough, doubleSided=double)
    if tex is not None: kw['baseColorTexture'] = tex
    if nrm is not None: kw['normalTexture'] = nrm
    if orm is not None: kw['metallicRoughnessTexture'] = orm; kw['occlusionTexture'] = orm
    return trimesh.visual.material.PBRMaterial(**kw)


def scene(b, P, inner, W, maps, tyre, wheel_specs, warp=None, paint_metallic=False, layout=None):
    """maps: dict(base, normal, orm) PIL images for the body atlas; tyre: (base, normal, orm) PIL images.
    layout: uv4.Layout of the atlas (even G4 mapping); without it the surface parameters are the UVs (G3)."""
    sc = trimesh.Scene(); ext = {}
    wf = warp if (warp is not None and not getattr(warp, 'identity', False)) else None
    for name, p in P.items():
        m = trimesh.Trimesh(p['vertices'], p['faces'], process=False)
        n = E1.vertex_normals(b, p['vertices'], p['st'], m); V = p['vertices']; F = p['faces']; st = p['st']
        if layout is not None:                       # even mapping: chart per face, vertices split on chart borders
            src, F, uv = layout.mesh_uv(V, F, st); V, n = V[src], n[src]
        else:
            uv = np.c_[np.where(st[:, 1] >= 0, st[:, 1], 0.0), np.where(st[:, 0] >= 0, st[:, 0], 0.0)]
        if wf is not None: V, n = wf(V, n)
        g = trimesh.Trimesh((V * IN) @ GL.T, F, vertex_normals=n @ GL.T, process=False)
        if name.startswith('glass_'):
            mat = _pbr(name, GLASS[0], GLASS[1], GLASS[2], double=True); ext[name] = 'glass'
        else:
            col, met, rough, tx, e = BODY[name]
            if tx: mat = _pbr(name, col, met if not (name == 'paint' and paint_metallic) else 1.0, rough, maps['base'], maps['normal'], maps['orm'])
            else: mat = _pbr(name, col, met, rough)
            if e: ext[name] = e
        g.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
        sc.add_geometry(g, node_name=name, geom_name=name)
    V = inner.vertices
    if wf is not None: V = wf(V)
    g = trimesh.Trimesh((V * IN) @ GL.T, inner.faces, process=False); _ = g.vertex_normals     # cached -> exported (three.js needs NORMAL)
    g.visual = trimesh.visual.TextureVisuals(material=_pbr('interior', *INTERIOR)); sc.add_geometry(g, node_name='interior', geom_name='interior')
    tb, tn, to = tyre
    for k, (wm, lab) in W.items():
        sp = wheel_specs[k]
        for mname in ('rim_well', 'chrome', 'tyre', 'tread', 'spokes'):
            ids = [i for i, v in WHEEL_MAT4.items() if v == mname]; f = np.nonzero(np.isin(lab, ids))[0]
            if not len(f): continue
            used = np.unique(wm.faces[f]); remap = -np.ones(len(wm.vertices), int); remap[used] = np.arange(len(used))
            Vw = wm.vertices[used]; d = Vw - sp['center']; od = sp['od'] + 0.4
            uv = np.c_[0.5 - sp['outward'] * d[:, 0] / od, 0.5 + d[:, 2] / od]
            g = trimesh.Trimesh((Vw * IN) @ GL.T, remap[wm.faces[f]], process=False)
            if mname == 'tyre':
                mat = _pbr('tyre', (255, 255, 255), 0.0, 1.0, tb, tn, to)
            else:
                if mname in ('spokes', 'chrome', 'rim_well'): g = g.copy(); g.unmerge_vertices(); uv = np.zeros((len(g.vertices), 2))
                c, met, rough, e = WHEEL[mname if mname != 'rim_well' else 'alloy']
                mat = _pbr('wheel_' + mname, c, met, rough)
                if e: ext['wheel_' + mname] = e
            _ = g.vertex_normals                                 # cached -> exported: without NORMAL three.js shades the wheel black
            g.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
            sc.add_geometry(g, node_name=f'wheel_{k}_{mname}', geom_name=f'wheel_{k}_{mname}')
    return sc, ext


def patch_extensions(path, ext):
    """Add KHR_materials_clearcoat / transmission / ior to the named materials of a GLB in place."""
    data = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<III', data[:12]); jl, jt = struct.unpack('<II', data[12:20])
    js = json.loads(data[20:20 + jl]); rest = data[20 + jl:]
    used = set(js.get('extensionsUsed', []))
    for m in js.get('materials', []):
        e = ext.get(m.get('name'))
        if e == 'clearcoat':
            m.setdefault('extensions', {})['KHR_materials_clearcoat'] = {'clearcoatFactor': 1.0, 'clearcoatRoughnessFactor': 0.03}
            used.add('KHR_materials_clearcoat')
        elif e == 'glass':
            m.setdefault('extensions', {}).update({'KHR_materials_transmission': {'transmissionFactor': 0.92},
                                                   'KHR_materials_ior': {'ior': 1.5}})
            m.pop('alphaMode', None); used |= {'KHR_materials_transmission', 'KHR_materials_ior'}
    js['extensionsUsed'] = sorted(used)
    jb = json.dumps(js, separators=(',', ':')).encode(); jb += b' ' * ((4 - len(jb) % 4) % 4)
    out = struct.pack('<III', magic, ver, 12 + 8 + len(jb) + len(rest)) + struct.pack('<II', len(jb), jt) + jb + rest
    open(path, 'wb').write(out)
    return sorted(used)
