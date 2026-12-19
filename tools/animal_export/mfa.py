"""ModelForge animal export + QC: shared Blender helpers (runs with the `bpy` Python module, Blender 5.x).

Everything here works on a real Blender scene: the master GLB is imported with Blender's own glTF importer, posed with
its own armature modifier and written out with its own exporters. Nothing is faked from file names or thumbnails.

Units: metres, +Y up (Blender's glTF importer converts to Blender Z-up internally; every number we report is in the
glTF frame, X left/right, Y up, Z forward, so it matches the Workbench and the game).
"""
import os, re, math, json, hashlib
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

FPS = 30
SMALL_PART = re.compile(r'(teeth|tooth|tongue|eye|lip|mouth|throat|gum|claw|horn|nail)', re.I)
# Blender Z-up -> glTF Y-up (x, y, z) -> (x, z, -y)
B2G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)


def norm_name(n):
    """Component identity that survives every format: drop Blender's .001 suffix and the rigger's _rigged tag."""
    n = re.sub(r'\.\d{3}$', '', n or '')
    n = re.sub(r'_rigged$', '', n)
    return n


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.fps_base = 1.0
    return sc


def import_any(path):
    fresh()
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.glb', '.gltf'):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=path, use_anim=True, automatic_bone_orientation=False, ignore_leaf_bones=False)
    elif ext in ('.usd', '.usdc', '.usda', '.usdz'):
        bpy.ops.wm.usd_import(filepath=path, import_skeletons=True, import_blendshapes=True)
    elif ext == '.obj':
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == '.blend':
        bpy.ops.wm.open_mainfile(filepath=path)
        bpy.context.scene.render.fps = FPS
    else:
        raise ValueError('unknown format ' + ext)
    # drop objects the importer created outside the scene (bone display shapes etc.)
    scene_objs = set(bpy.context.scene.objects)
    shapes = set()
    for a in bpy.context.scene.objects:
        if a.type == 'ARMATURE':
            for pb in a.pose.bones:
                if pb.custom_shape:
                    shapes.add(pb.custom_shape)
                    pb.custom_shape = None
    for o in list(bpy.data.objects):
        if o not in scene_objs or o in shapes:  # importer-made bone display shapes are not part of the model
            bpy.data.objects.remove(o)
    return bpy.context.scene


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and len(o.data.polygons)
            and not o.name.startswith(('UCX_', 'COL_')) and not o.name.endswith(('-convcolonly', '-colonly'))]


def armature():
    a = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
    return a[0] if a else None


# ---------------------------------------------------------------- actions (Blender 5 layered actions)

def fcurves(action):
    out = []
    if getattr(action, 'is_action_layered', False):
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    else:
        out.extend(getattr(action, 'fcurves', []))
    return out


def actions_for(obj):
    """Actions that drive `obj` (armature or mesh shape keys): its active action plus every NLA strip."""
    acts = []
    ad = obj.animation_data if obj else None
    if ad:
        if ad.action:
            acts.append(ad.action)
        for tr in ad.nla_tracks:
            for st in tr.strips:
                if st.action and st.action not in acts:
                    acts.append(st.action)
    return acts


def clip_name(a):
    # importers name actions "<clip>", "<clip>_<object>" (glTF) or "<armature>|<clip>" (FBX/USD)
    n = a.name.split('|')[-1]
    n = re.sub(r'\.\d{3}$', '', n)
    n = re.sub(r'_(rig_root|Armature|body.*|ShapeKeys)$', '', n)
    return n


def all_clips():
    """{clip name: action} for the armature (skeleton clips only; shape-key tracks are listed separately)."""
    arm = armature()
    acts = actions_for(arm) if arm else []
    if not acts:  # some importers leave actions unassigned
        acts = [a for a in bpy.data.actions if any('pose.bones' in f.data_path for f in fcurves(a))]
    return {clip_name(a): a for a in acts}


def set_clip(action):
    arm = armature()
    ad = arm.animation_data or arm.animation_data_create()
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = action
    if getattr(action, 'slots', None) and len(action.slots):
        try:
            ad.action_slot = action.slots[0]
        except Exception:
            pass
    fr = action.frame_range
    return fr[0], fr[1]


def rest_pose():
    arm = armature()
    if arm and arm.animation_data:
        arm.animation_data.action = None
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
    if arm:
        for pb in arm.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- geometry access

def world_verts(obj, evaluated=True):
    """Vertex positions (glTF frame, metres) of the mesh as Blender deforms it right now."""
    dg = bpy.context.evaluated_depsgraph_get()
    src = obj.evaluated_get(dg) if evaluated else obj
    me = src.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3).astype(np.float64)
    mw = np.array(src.matrix_world)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    src.to_mesh_clear()
    return co @ B2G.T


def tris(obj):
    me = obj.data
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    return t.reshape(-1, 3)


def tri_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def edges(obj):
    e = np.empty(len(obj.data.edges) * 2, np.int32)
    obj.data.edges.foreach_get('vertices', e)
    return e.reshape(-1, 2)


def bounds(points):
    return points.min(0), points.max(0)


# ---------------------------------------------------------------- materials + images

def material_maps(mat):
    """{slot: image name} for the Principled BSDF inputs that have an image plugged in (any depth)."""
    out = {}
    if not mat or not mat.use_nodes:
        return out
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        return out

    def find_img(sock, depth=0):
        if depth > 6 or not sock.is_linked:
            return None
        n = sock.links[0].from_node
        if n.type == 'TEX_IMAGE' and n.image:
            return n.image
        for s in n.inputs:
            r = find_img(s, depth + 1)
            if r:
                return r
        return None

    for slot, key in (('Base Color', 'baseColor'), ('Normal', 'normal'), ('Roughness', 'roughness'), ('Metallic', 'metallic'),
                      ('Emission Color', 'emissive'), ('Alpha', 'opacity'), ('Subsurface Weight', 'subsurface'),
                      ('Specular IOR Level', 'specular')):
        s = bsdf.inputs.get(slot)
        if s is not None:
            im = find_img(s)
            if im:
                out[key] = im.name
    # glTF occlusion lives in a separate group node ("glTF Material Output" / "glTF Settings")
    for n in nt.nodes:
        if n.type == 'GROUP' and n.node_tree and 'gltf' in n.node_tree.name.lower():
            s = n.inputs.get('Occlusion')
            if s is not None:
                im = find_img(s)
                if im:
                    out['occlusion'] = im.name
    return out


def image_info(im):
    try:
        w, h = im.size[:]
    except Exception:
        w = h = 0
    return {'size': [int(w), int(h)], 'packed': bool(im.packed_file), 'file': bpy.path.basename(im.filepath or '')}


# ---------------------------------------------------------------- summary (the identity record compared across formats)

def summary(sample_pose=True):
    arm = armature()
    ms = meshes()
    rest_pose()
    info = {'meshes': {}, 'bones': [], 'bone_parents': {}, 'clips': {}, 'materials': {}, 'images': {}, 'morphs': {}}
    allp = []
    for o in ms:
        sk = o.data.shape_keys
        keys = [k.name for k in sk.key_blocks[1:]] if sk else []
        v = world_verts(o)
        allp.append(v)
        groups = [g.name for g in o.vertex_groups]
        info['meshes'][norm_name(o.name)] = {
            'verts': len(o.data.vertices), 'tris': tri_count(o),
            'materials': [norm_name(m.name) for m in o.data.materials if m],
            'shape_keys': keys, 'skinned': any(m.type == 'ARMATURE' for m in o.modifiers) and bool(groups),
            'bbox': [np.round(v.min(0), 4).tolist(), np.round(v.max(0), 4).tolist()],
            'centroid': np.round(v.mean(0), 4).tolist(),
            'uv': len(o.data.uv_layers) > 0,
        }
        if keys:
            info['morphs'][norm_name(o.name)] = keys
        for m in o.data.materials:
            if m:
                info['materials'][norm_name(m.name)] = material_maps(m)
    for im in bpy.data.images:
        if im.type == 'IMAGE' and im.name not in ('Render Result', 'Viewer Node'):
            info['images'][im.name] = image_info(im)
    if arm:
        info['bones'] = [b.name for b in arm.data.bones]
        info['bone_parents'] = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        for name, act in all_clips().items():
            f0, f1 = act.frame_range
            info['clips'][name] = {'seconds': round((f1 - f0) / FPS, 3), 'channels': len(fcurves(act)),
                                   'keys': int(sum(len(fc.keyframe_points) for fc in fcurves(act)))}
    P = np.concatenate(allp) if allp else np.zeros((1, 3))
    info['bbox'] = [np.round(P.min(0), 4).tolist(), np.round(P.max(0), 4).tolist()]
    info['size_m'] = np.round(P.max(0) - P.min(0), 4).tolist()
    info['verts'] = int(sum(m['verts'] for m in info['meshes'].values()))
    info['tris'] = int(sum(m['tris'] for m in info['meshes'].values()))
    return info


def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def select_only(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=1, default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
