"""G6 Blender stage (headless bpy, Cycles CPU).

  bake OUT SIZE      bake from the hi model onto the game body's atlas UVs: tangent-space normal (SIZE), the frame /
                     rivet colour mask (SIZE, emission bake: red = frame band, green = rivet head) and ambient
                     occlusion (SIZE / 4) -> OUT/bake_{normal,mask,ao}.png
  stills OUT JOBS    Cycles renders of the hi model (and, with "model": "game", of the game GLB) under the Poly Haven
                     outdoor HDRI with a concrete ground that catches the shadows -> OUT/stills/<name>.png

Units: the stage pickle is in inches (model frame x forward, y left, z up); Blender gets metres (x IN).
"""
import os, sys, json, pickle, time
import numpy as np, bpy, bmesh
from . import bscene as BS
from ..gt40_body import export5 as X5

IN = BS.IN


def mesh_obj(name, V, F, mat, uv=None, n=None):
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(V) * IN).tolist(), [], np.asarray(F, int).tolist())
    me.validate(); me.update()
    if uv is not None:
        lay = me.uv_layers.new(name='UVMap'); nl = len(me.loops); vi = np.zeros(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
        data = np.ascontiguousarray(np.asarray(uv, np.float32)[vi].reshape(-1))
        assert data.size == 2 * len(lay.data), (data.size, len(lay.data))
        lay.data.foreach_set('uv', data)
    if n is None:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.shade_smooth()
    if n is not None:
        nn = np.asarray(n, float); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
        try: me.normals_split_custom_set_from_vertices(nn.tolist())
        except Exception as e: print('custom normals failed', name, e)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat is not None: o.data.materials.append(mat)
    return o


def g5_material(name):
    """Blender material for a G5 export material name (colour / metal / roughness tables of export5)."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    if name in ('glass', 'glass_cover'):
        col, tr = X5.GLASS_TINT if name == 'glass' else X5.COVER
        return BS.material(name, dict(c=col, m=0.0, r=0.01, trans=tr, ior=1.5))
    if name in X5.LAMPS:
        col, tr, rough, *_ = X5.LAMPS[name]
        return BS.material(name, dict(c=col, m=0.0, r=rough, trans=tr, ior=1.5))
    if name == 'mesh': return BS.material('mesh', dict(c=(16, 16, 17), m=0.5, r=0.45))
    if name == 'gauge_dial': return BS.material('gauge_dial', dict(c=(14, 14, 15), m=0.0, r=0.35))
    if name in X5.FLAT:
        col, met, rough = X5.FLAT[name]; return BS.material(name, dict(c=col, m=met, r=rough))
    return BS.material(name)


def paint_material(atlas_path, normal_path=None, orm_path=None, name='paint'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(atlas_path); tex.interpolation = 'Cubic'
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.32; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.025
    b.inputs['Coat IOR'].default_value = 1.5
    if normal_path:
        nimg = nt.nodes.new('ShaderNodeTexImage'); nimg.image = bpy.data.images.load(normal_path); nimg.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nimg.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    # fine orange peel on the clear coat only (bump from a noise texture)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2600.0; nz.inputs['Detail'].default_value = 2.0
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.035; bp.inputs['Distance'].default_value = 0.0004
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Coat Normal'])
    return m


def load_stage(out):
    return pickle.load(open(os.path.join(out, 'stage', 'scene.pkl'), 'rb'))


# ------------------------------------------------------------------ bake
def bake(out, size):
    t0 = time.time(); log = lambda s: print(f'[bake {time.time() - t0:5.0f}s] {s}', flush=True)
    S = load_stage(out); BS.clear_scene(); sc = bpy.context.scene
    BS.cycles(samples=1, res=(64, 64), denoise=False)
    sc.cycles.bake_type = 'NORMAL'
    low = None
    for node, mat, V, F, n, uv in S['game_body']:
        if mat == 'paint': low = mesh_obj('low', V, F, None, uv, n)
    lm = bpy.data.materials.new('low'); lm.use_nodes = True; low.data.materials.append(lm)
    img_node = lm.node_tree.nodes.new('ShaderNodeTexImage')
    lm.node_tree.nodes.active = img_node
    src_mats = {}
    srcs = []
    for node, mat, V, F, n, uv in S['hi_body']:
        o = mesh_obj('hi_' + node, V, F, None, None, n); srcs.append(o)
    for node, mat, V, F, kind in S['hi_parts']:
        if node.startswith(('frame_bands', 'frame_rivets')) or (node.startswith('wheel_') and False):
            o = mesh_obj('hi_' + node, V, F, None); srcs.append(o)
    log(f'low {len(low.data.polygons)} faces; sources {sum(len(o.data.polygons) for o in srcs)} faces')

    def em(name, rgb):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        for n_ in list(nt.nodes):
            if n_.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n_)
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*rgb, 1.0); e.inputs['Strength'].default_value = 1.0
        nt.links.new(e.outputs['Emission'], nt.nodes['Material Output'].inputs['Surface']); return m
    m_body = em('src_body', (0, 0, 0)); m_band = em('src_band', (1, 0, 0)); m_riv = em('src_rivet', (0, 1, 0))
    for o in srcs:
        o.data.materials.append(m_band if 'frame_bands' in o.name else (m_riv if 'frame_rivets' in o.name else m_body))

    uvl = low.data.uv_layers['UVMap']; uv0 = np.zeros(2 * len(uvl.data), np.float32); uvl.data.foreach_get('uv', uv0)
    TILE = 4096                       # an 8192 bake in one go needs > 15 GB: larger maps are baked as TILE-sized quadrants

    def run(kind, sz, name, samples=1, colorspace='Non-Color'):
        n = max(1, sz // TILE)
        if n == 1: return run1(kind, sz, name, samples, colorspace)
        full = np.zeros((sz, sz, 4), np.float32); t = time.time()
        for i in range(n):
            for j in range(n):
                uv = uv0.reshape(-1, 2) * n - np.array([i, j], np.float32); uvl.data.foreach_set('uv', np.ascontiguousarray(uv.reshape(-1)))
                img = run1(kind, sz // n, f'{name}_{i}{j}', samples, colorspace, keep=True)
                px = np.zeros(4 * (sz // n) ** 2, np.float32); img.pixels.foreach_get(px)
                full[j * (sz // n):(j + 1) * (sz // n), i * (sz // n):(i + 1) * (sz // n)] = px.reshape(sz // n, sz // n, 4)
                bpy.data.images.remove(img)
        uvl.data.foreach_set('uv', uv0)
        img = bpy.data.images.new(name, sz, sz, alpha=False, float_buffer=False); img.colorspace_settings.name = colorspace
        img.pixels.foreach_set(full.reshape(-1)); del full
        img.filepath_raw = os.path.join(out, f'bake_{name}.png'); img.file_format = 'PNG'; img.save()
        log(f'{kind} {sz}px ({n}x{n} tiles) in {time.time() - t:.0f}s -> bake_{name}.png'); bpy.data.images.remove(img)

    def run1(kind, sz, name, samples=1, colorspace='Non-Color', keep=False):
        img = bpy.data.images.new(name, sz, sz, alpha=False, float_buffer=False); img.colorspace_settings.name = colorspace
        img_node.image = img; lm.node_tree.nodes.active = img_node
        bpy.ops.object.select_all(action='DESELECT')
        for o in srcs: o.select_set(True)
        low.select_set(True); bpy.context.view_layer.objects.active = low
        sc.cycles.samples = samples
        bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = 0.12 * IN; bk.max_ray_distance = 0.30 * IN
        bk.margin = 12; bk.margin_type = 'EXTEND'; bk.target = 'IMAGE_TEXTURES'
        if kind == 'NORMAL': bk.normal_space = 'TANGENT'
        t = time.time(); bpy.ops.object.bake(type=kind, use_selected_to_active=True)
        if keep: return img
        img.filepath_raw = os.path.join(out, f'bake_{name}.png'); img.file_format = 'PNG'; img.save()
        log(f'{kind} {sz}px in {time.time() - t:.0f}s -> bake_{name}.png')
        bpy.data.images.remove(img)

    run('NORMAL', size, 'normal')
    run('EMIT', size, 'mask')
    run('AO', max(1024, size // 4), 'ao', samples=24, colorspace='sRGB')


# ------------------------------------------------------------------ stills
def build_hi(out, atlas='atlas_base_g5.png'):
    S = load_stage(out)
    pm = paint_material(os.path.join(out, atlas))
    for node, mat, V, F, n, uv in S['hi_body']:
        mesh_obj(node, V, F, pm if mat == 'paint' else g5_material(mat), uv if mat == 'paint' else None, n)
    for node, mat, V, F, src in S['hi_parts']:
        o = mesh_obj(node, V, F, BS.material(mat) if src == 'lib' else g5_material(mat))
        BS.sharp_edges(o, 50)
    return S


def import_game(glb):
    bpy.ops.import_scene.gltf(filepath=glb)
    # three.js-equivalent: the GLB paint clear coat is kept; mesh alpha textures set to clip
    for m in bpy.data.materials:
        if m.name.startswith(('mesh', 'mesh_hex')) and hasattr(m, 'blend_method'): m.blend_method = 'CLIP'


def stills(out, jobs_path, hdri='forest_slope_1k.hdr', strength=1.0, rot=0.0):
    jobs = json.load(open(jobs_path)); os.makedirs(os.path.join(out, 'stills'), exist_ok=True)
    groups = {}
    for j in jobs: groups.setdefault(j.get('model', 'hi'), []).append(j)
    for model, js in groups.items():
        BS.clear_scene()
        if model == 'hi': build_hi(out)
        else: import_game(os.path.join(out, 'gt40_candidate_G6_lod0.glb'))
        BS.world_hdri(os.path.join(BS.HDRI_DIR, js[0].get('hdri', hdri)), js[0].get('strength', strength), js[0].get('rot', rot))
        BS.ground(60.0)
        for j in js:
            cam = BS.camera(j['name'], loc=np.asarray(j['loc']) * IN, target=np.asarray(j['target']) * IN, lens=j.get('lens', 50))
            BS.cycles(j.get('samples', 64), tuple(j.get('size', (1600, 1000))), exposure=j.get('exposure', 0.0))
            t = time.time(); BS.render(os.path.join(out, 'stills', j['name'] + '.png'))
            print(f'[stills] {model} {j["name"]} {time.time() - t:.0f}s', flush=True)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'bake': bake(sys.argv[2], int(sys.argv[3]))
    elif mode == 'stills': stills(sys.argv[2], sys.argv[3])
