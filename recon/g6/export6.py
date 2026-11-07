"""G6 game GLB: G5's export (body atlas, clear coat + orange peel, glass, lamp circuits, running gear, cabin) with the
baked G6 body maps, plus the G6 library parts. Each library unit is written as one node per material
('<part>__<material>'), with materials named as G5's so the viewer and a game keep the same lamp circuits:
lens_amber -> lamp_turn_lens (turn), lens_red -> lamp_tail_lens (tail / brake), lamp_glass -> lamp_head_lens (head).
The honeycomb vents use their own alpha-masked hex texture ('mesh_hex')."""
import numpy as np, trimesh
from PIL import Image
from ..gt40_body import export5 as X5
from . import build6 as B6

HEX_TILE_IN = 0.42 * 3.0       # one texture tile = 2 x 2 hex cells (cell pitch 0.42 in -> 1.5 * 0.42 x sqrt(3) * 0.42)
EXTRA_FLAT = {'polished_alu': ((232, 233, 236), 1.0, 0.09), 'satin_steel': ((150, 148, 145), 1.0, 0.32),
              'black_satin': ((12, 12, 13), 0.0, 0.45), 'hood_pin': ((230, 232, 236), 1.0, 0.07)}


def hex_mesh(size=256, wire=0.11):
    """Tileable honeycomb alpha texture (black strands opaque, cells transparent): 2 x 2 cells per tile."""
    h = size; w = size
    y, x = np.mgrid[0:h, 0:w].astype(float)
    # hex lattice in tile units: cell pitch px = w/2 across, rows of height h/2
    pts = []
    for i in range(-1, 4):
        for j in range(-1, 4):
            pts.append((i * w / 2 + (w / 4 if j % 2 else 0), j * h / 2))
    P = np.array(pts); d1 = np.full((h, w), 1e9); d2 = np.full((h, w), 1e9)
    for px, py in P:
        d = np.hypot(x - px, (y - py) * (w / 2) / (h / 2) * 0.866)
        m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1)
    strand = (d2 - d1) < wire * w / 2
    img = np.zeros((h, w, 4), np.uint8); img[..., :3] = 18; img[..., 3] = np.where(strand, 255, 0)
    return Image.fromarray(img, 'RGBA')


def _material(name, cache, ext, tyre):
    if name in cache: return cache[name]
    if name in X5.LAMPS:
        col, tr, rough, circ, glow, st_ = X5.LAMPS[name]
        m = X5._pbr(name, col, 0.0, rough); ext[name] = dict(t='lamp', transmission=tr, circuit=circ, glow=list(glow), strength=st_)
    elif name == 'tyre':
        m = X5._pbr('tyre', (255, 255, 255), 0.0, 1.0, *tyre)
    elif name == 'mesh_hex':
        m = X5._pbr('mesh_hex', (255, 255, 255), 0.5, 0.45, hex_mesh(), double=True, mode='MASK')
    elif name in EXTRA_FLAT:
        col, met, rough = EXTRA_FLAT[name]; m = X5._pbr(name, col, met, rough)
    else:
        col, met, rough = X5.FLAT[name]; m = X5._pbr(name, col, met, rough)
        if name == 'wheel_spokes': ext[name] = dict(t='clearcoat')
    cache[name] = m; return m


def g6_material(lib_mat, part):
    if part.startswith('hood_pin'): return 'hood_pin'
    if lib_mat == 'black_mesh': return 'mesh_hex'
    if lib_mat in ('polished_alu', 'satin_steel', 'black_satin'): return lib_mat
    return B6.MAT_TO_G5.get(lib_mat, 'chrome')


def add_units(sc, parts, ext, tyre):
    cache = {}
    for pname, p in parts.items():
        if p['kind'] != 'g6unit': continue
        mesh = p['mesh']; lab = np.asarray(p['labels'])
        for l in np.unique(lab):
            lm = p['mats'][int(l)] if int(l) < len(p['mats']) else p['mats'][0]
            mname = g6_material(lm, pname)
            f = np.nonzero(lab == l)[0]; used, Fs = X5._sub(mesh, f); Vw = mesh.vertices[used]
            uv = None
            if mname == 'tyre':
                sp = p['spec']; d = Vw - sp['center']; od = sp['od'] + 0.4
                uv = np.c_[0.5 - sp['outward'] * d[:, 0] / od, 0.5 + d[:, 2] / od]
                n = trimesh.Trimesh(Vw, Fs, process=False).vertex_normals; Vs, Fz = Vw, Fs
            else:
                Vs, Fz, n = X5._smooth(Vw, Fs, 35.0)
                if mname == 'mesh_hex':
                    c = Vs.mean(0); _, _, vt = np.linalg.svd(Vs - c, full_matrices=False)
                    uv = np.c_[(Vs - c) @ vt[0], (Vs - c) @ vt[1]] / HEX_TILE_IN
            g = X5._gl(Vs, Fz, n)
            g.visual = trimesh.visual.TextureVisuals(uv=uv if uv is not None else np.zeros((len(Vs), 2)), material=_material(mname, cache, ext, tyre))
            node = f'{pname}__{mname}'
            sc.add_geometry(g, node_name=node, geom_name=node)


def export(path, b, parts, maps, tyre, layout, dense_V, dense_ST):
    g5 = {k: v for k, v in parts.items() if v['kind'] != 'g6unit'}
    maps = dict(maps); maps.setdefault('wire', X5.wire_mesh()); maps.setdefault('dial', X5.gauge_dial())
    sc, ext = X5.scene(b, g5, maps, tyre, layout, dense_V, dense_ST)
    span_in = layout.N * layout.t; ext['paint']['tiles'] = float(round(span_in / X5.PEEL_TILE_IN))
    add_units(sc, parts, ext, tyre)
    sc.export(path)
    return X5.patch(path, ext, X5.orange_peel())
