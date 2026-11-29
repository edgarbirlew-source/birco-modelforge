"""Truck customization kit: shared Blender helpers (base prep, recipe assembly, checks).

Approach (Edgar 2026-11-09): common production vehicles start from an existing base model.
The base body is frozen; customization only adds parts, changes materials, or moves whole
nodes (lift, wheels). The base geometry hash must survive every recipe.

Blender is used as a library (pip `bpy`). Coordinates inside Blender are Z-up, nose +Y
(the glTF importer's conversion of Y-up, nose -Z). Exports go back to glTF Y-up, nose -Z.
"""
import bpy, bmesh, hashlib, json, math, os, struct
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

IN = 0.0254


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def export_glb(path, objs=None, extras=True):
    bpy.ops.object.select_all(action='DESELECT')
    if objs is None:
        objs = list(bpy.context.scene.objects)
    for o in objs:
        o.select_set(True)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_extras=extras, export_yup=True, export_apply=False,
                              export_draco_mesh_compression_enable=False, export_cameras=False,
                              export_lights=False, export_animations=False)


def mesh_hash(o):
    """sha256 of an object's surface in its own local space: the sorted list of triangles, each a canonical
    rotation of its three vertex positions (rounded to 0.01 mm). Independent of vertex order and of how an
    exporter splits vertices, so a GLB round trip keeps the hash. Node transforms are excluded on purpose:
    lift and wheel moves change transforms, never meshes."""
    me = o.data
    me.calc_loop_triangles()
    P = [tuple(round(c * 1e5) for c in v.co) for v in me.vertices]
    tri = []
    for t in me.loop_triangles:
        a, b, c = (P[i] for i in t.vertices)
        k = min((a, b, c), (b, c, a), (c, a, b))
        tri.append(k)
    tri.sort()
    h = hashlib.sha256()
    for t in tri:
        h.update(struct.pack('<9i', *t[0], *t[1], *t[2]))
    return h.hexdigest()


def combined_hash(hashes):
    h = hashlib.sha256()
    for k in sorted(hashes):
        h.update(k.encode()); h.update(hashes[k].encode())
    return h.hexdigest()


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons) if o.type == 'MESH' else 0


def world_bounds(objs):
    lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def bvh_of(objs):
    """One BVH over several meshes in world space."""
    verts, polys = [], []
    for o in objs:
        if o.type != 'MESH':
            continue
        M = o.matrix_world; b = len(verts)
        verts += [M @ v.co for v in o.data.vertices]
        polys += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(verts, polys) if polys else None


def world_verts(o, step=1):
    M = o.matrix_world
    vs = o.data.vertices
    return [M @ vs[i].co for i in range(0, len(vs), step)]


def empty(name, loc, parent=None, extras=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.15
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
        e.matrix_parent_inverse = parent.matrix_world.inverted()
    for k, v in (extras or {}).items():
        e[k] = v
    return e


def parent_keep(child, parent):
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_world = mw


def join(objs, name):
    """Join meshes into one object (fewer draw calls). Returns the joined object."""
    objs = [o for o in objs if o.type == 'MESH']
    if not objs:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name; o.data.name = name
    return o


def set_origin(o, point):
    """Move an object's origin to a world point without moving its geometry."""
    mw = o.matrix_world.copy()
    local = mw.inverted() @ Vector(point)
    o.data.transform(Matrix.Translation(-local))
    o.matrix_world = mw @ Matrix.Translation(local)


def decimate_to(o, max_tris):
    t = tris(o)
    if t <= max_tris:
        return t
    m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = max_tris / t; m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.modifier_apply(modifier='dec')
    return tris(o)


def material(name, color_srgb_hex, metallic=0.0, roughness=0.5, emission=None, emission_strength=0.0,
             clearcoat=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = srgb_to_linear(color_srgb_hex) + (1.0,)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = roughness
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = clearcoat
    if emission:
        b.inputs['Emission Color'].default_value = srgb_to_linear(emission) + (1.0,)
        b.inputs['Emission Strength'].default_value = emission_strength
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


def srgb_to_linear(hexstr):
    hexstr = hexstr.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(hexstr[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def raycast_down(bvh, x, y, z_top=5.0):
    hit = bvh.ray_cast(Vector((x, y, z_top)), Vector((0, 0, -1)))
    return hit[0]


def raycast_side(bvh, x_out, y, z, inward):
    hit = bvh.ray_cast(Vector((x_out, y, z)), Vector((inward, 0, 0)))
    return hit


def load_json(p):
    with open(p) as f:
        return json.load(f)


def save_json(p, d):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, 'w') as f:
        json.dump(d, f, indent=1, sort_keys=False)
        f.write('\n')


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''):
            h.update(ch)
    return h.hexdigest()
