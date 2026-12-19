"""Export one finished, rigged ModelForge animal to every delivery format, plus LODs, collision, texture and animation packs.

    python3 tools/animal_export/export_pack.py <master.glb> <out_dir> --id <animal id>

Writes <out_dir>/ (see docs/ANIMAL_EXPORT.md for the layout) and <out_dir>/manifest.json with a SHA-256 per file.
Every file is written by Blender's own exporters from the imported master; reimport_check.py then reads each one back.
"""
import os, sys, json, shutil, argparse, math, time, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mfa
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# LOD targets (whole-model triangles, longest texture side, animation key tolerance in radians / quaternion units).
# Cinematic master is the file as built. LOD0 "high game" stays under 100k (project rule R8).
LODS = [
    {'name': 'lod0_high', 'label': 'High game', 'tris': 90000, 'tex': 2048, 'anim_tol': 0.0015},
    {'name': 'lod1_standard', 'label': 'Standard game', 'tris': 35000, 'tex': 1024, 'anim_tol': 0.003},
    {'name': 'lod2_mobile', 'label': 'Mobile', 'tris': 12000, 'tex': 512, 'anim_tol': 0.006},
]
SMALL_MIN_RATIO = {'lod0_high': 1.0, 'lod1_standard': 0.7, 'lod2_mobile': 0.5}
SMALL_MIN_TRIS = 48
REBAKE_BELOW = float(os.environ.get('MFA_REBAKE_BELOW', '0'))  # opt-in: new UV layout + baked maps below this ratio


def gltf_out(path, fmt='GLB', anims=True, morph=True):
    bpy.ops.export_scene.gltf(filepath=path, export_format=fmt, export_animations=anims, export_animation_mode='ACTIONS',
                              export_skins=True, export_morph=morph, export_morph_normal=False, export_def_bones=False,
                              export_influence_nb=4, export_image_format='AUTO', export_yup=True, export_apply=False,
                              export_force_sampling=False, export_optimize_animation_size=False, export_extras=True,
                              export_reset_pose_bones=True, export_rest_position_armature=True, use_selection=False)


def fbx_out(path, anims=True):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, object_types={'ARMATURE', 'MESH', 'EMPTY'},
                             add_leaf_bones=False, use_armature_deform_only=False, armature_nodetype='NULL',
                             bake_anim=anims, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                             bake_anim_use_all_bones=True, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                             mesh_smooth_type='FACE', use_tspace=False, path_mode='COPY', embed_textures=True,
                             axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
                             use_mesh_modifiers=False)


def usd_out(path, anim=True):
    bpy.ops.wm.usd_export(filepath=path, export_animation=anim, export_armatures=True, export_shapekeys=True,
                          export_materials=True, export_uvmaps=True, export_normals=True, generate_preview_surface=True,
                          export_textures_mode='NEW', overwrite_textures=True, relative_paths=True,
                          convert_orientation=True, export_global_forward_selection='NEGATIVE_Z', export_global_up_selection='Y',
                          only_deform_bones=False, evaluation_mode='RENDER', export_subdivision='IGNORE')


def set_range(action):
    sc = bpy.context.scene
    f0, f1 = mfa.set_clip(action)
    sc.frame_start, sc.frame_end = int(math.floor(f0)), int(math.ceil(f1))
    sc.frame_set(sc.frame_start)


# ---------------------------------------------------------------- LOD helpers

def shape_key_snapshot(o):
    sk = o.data.shape_keys
    if not sk:
        return None
    n = len(o.data.vertices)
    base = np.empty(n * 3, np.float32)
    sk.key_blocks[0].data.foreach_get('co', base)
    keys = []
    for kb in sk.key_blocks[1:]:
        a = np.empty(n * 3, np.float32)
        kb.data.foreach_get('co', a)
        keys.append((kb.name, kb.relative_key.name, kb.slider_min, kb.slider_max, kb.value, (a - base).reshape(-1, 3)))
    # the BVH of the original basis, to carry deltas over to the reduced mesh
    me = o.data
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    verts = base.reshape(-1, 3).astype(np.float64)
    bvh = BVHTree.FromPolygons([Vector(v) for v in verts], tri.tolist())
    o.shape_key_clear()
    return {'keys': keys, 'tri': tri, 'verts': verts, 'bvh': bvh, 'basis_name': sk.key_blocks[0].name}


def shape_key_restore(o, snap):
    """Re-create every shape key on the reduced mesh: each new vertex takes the barycentric blend of the deltas of the
    original triangle it lies on (closest point), so the expression moves the same skin by the same amount."""
    if not snap:
        return
    n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32)
    o.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3).astype(np.float64)
    tri, V, bvh = snap['tri'], snap['verts'], snap['bvh']
    fidx = np.zeros(n, np.int64)
    bary = np.zeros((n, 3))
    for i, p in enumerate(co):
        loc, nrm, fi, d = bvh.find_nearest(Vector(p))
        fi = 0 if fi is None else fi
        a, b, c = V[tri[fi]]
        q = np.array(loc) if loc is not None else p
        v0, v1, v2 = b - a, c - a, q - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01 or 1e-30
        wv = (d11 * d20 - d01 * d21) / den
        ww = (d00 * d21 - d01 * d20) / den
        fidx[i] = fi
        bary[i] = (1 - wv - ww, wv, ww)
    o.shape_key_add(name=snap['basis_name'], from_mix=False)
    for name, rel, lo, hi, val, delta in snap['keys']:
        d = (delta[tri[fidx]] * bary[:, :, None]).sum(1)
        kb = o.shape_key_add(name=name, from_mix=False)
        kb.slider_min, kb.slider_max, kb.value = lo, hi, val
        kb.data.foreach_set('co', (co + d).astype(np.float32).ravel())
    o.data.update()


def weld(o):
    """glTF stores a vertex once per UV island, so an imported skin is a quilt of separate patches. Reducing patches
    shrinks each one away from its neighbours and the background shows through the cracks. Weld coincident vertices
    first (UVs live on face corners, so seams and paint are kept); the exporter splits them again on the way out."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    n0 = len(bm.verts)
    d = 1e-6 * max(o.dimensions) if max(o.dimensions) else 1e-7
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d)
    n1 = len(bm.verts)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return n0 - n1


def decimate(o, ratio):
    if ratio >= 0.999:
        return
    snap = shape_key_snapshot(o)
    weld(o)
    mfa.select_only([o])
    m = o.modifiers.new('lod_decimate', 'DECIMATE')
    m.decimate_type = 'COLLAPSE'
    m.ratio = max(0.001, ratio)
    m.use_collapse_triangulate = True
    m.use_symmetry = True
    m.symmetry_axis = 'X'
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        bpy.ops.object.modifier_apply(modifier=m.name)
    shape_key_restore(o, snap)


def _surface_dev(V0, T0, o):
    """95th-percentile distance (metres, object space) between the original skin and the reduced one, both ways."""
    V1 = np.array([v.co for v in o.data.vertices])
    T1 = mfa.tris(o)
    b0 = BVHTree.FromPolygons([Vector(v) for v in V0], T0.tolist())
    b1 = BVHTree.FromPolygons([Vector(v) for v in V1], T1.tolist())
    rng = np.random.default_rng(0)
    s0 = V0[rng.choice(len(V0), min(3000, len(V0)), replace=False)]
    s1 = V1[rng.choice(len(V1), min(3000, len(V1)), replace=False)]
    d = [b1.find_nearest(Vector(p))[3] or 0 for p in s0] + [b0.find_nearest(Vector(p))[3] or 0 for p in s1]
    return float(np.percentile(d, 95))


def decimate_checked(o, ratio, tol, log=None):
    """Reduce, then measure how far the reduced skin moved from the original. If it moved more than `tol` the
    reduction is undone and retried gentler, so a lip, tooth or eyelid keeps its shape (anatomy before triangle count)."""
    if ratio >= 0.999:
        return 1.0, 0.0
    V0 = np.array([v.co for v in o.data.vertices])
    T0 = mfa.tris(o)
    keep = o.data.copy()
    r = ratio
    while True:
        decimate(o, r)
        dev = _surface_dev(V0, T0, o)
        if dev <= tol or r >= 0.999:
            bpy.data.meshes.remove(keep)
            return r, dev
        old = o.data
        o.data = keep.copy()
        o.data.name = old.name
        bpy.data.meshes.remove(old)
        r = min(1.0, r * 1.6)
        if r >= 0.999:
            bpy.data.meshes.remove(keep)
            return 1.0, 0.0


def rebake(o, src, size, tex_px, log=None):
    """Heavy reduction breaks the image-to-3D UV atlas (hundreds of tiny islands; collapsed triangles start to span
    islands and sample the wrong fur). So a strongly reduced skin gets its own clean UV layout and its colour and surface
    detail are BAKED from the full master skin (Cycles, selected-to-active): base colour + tangent-space normal map."""
    import math as _m
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 1
    me = o.data
    old_uv = me.uv_layers.active.name if me.uv_layers else None
    new = me.uv_layers.new(name='UV_lod')
    me.uv_layers.active = new
    new.active_render = True
    mfa.select_only([o])
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=_m.radians(60), island_margin=0.004, area_weight=0.0, scale_to_bounds=False)
        bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
        bpy.ops.object.mode_set(mode='OBJECT')
    imgs = {}
    for kind in ('base', 'normal'):
        im = bpy.data.images.new(f'{o.name}_{kind}_lod', tex_px, tex_px, alpha=False)
        if kind == 'normal':
            im.colorspace_settings.name = 'Non-Color'
            im.generated_color = (0.5, 0.5, 1.0, 1.0)
        imgs[kind] = im
    mats = []
    for i, m in enumerate(me.materials):
        if not m:
            continue
        nm = m.copy()
        nm.name = m.name  # same material identity in every format
        m.name = m.name + '_master'
        me.materials[i] = nm
        mats.append(nm)
    def target(kind):
        for nm in mats:
            nt = nm.node_tree
            for n in nt.nodes:
                n.select = False
            t = nt.nodes.get('lod_bake') or nt.nodes.new('ShaderNodeTexImage')
            t.name = 'lod_bake'
            t.image = imgs[kind]
            t.select = True
            nt.nodes.active = t
    src.hide_render = False
    bpy.ops.object.select_all(action='DESELECT')
    src.select_set(True)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    ext = 0.01 * size
    target('base')
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=True, cage_extrusion=ext,
                        max_ray_distance=ext * 4, margin=6, margin_type='EXTEND', target='IMAGE_TEXTURES')
    target('normal')
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', use_selected_to_active=True, cage_extrusion=ext,
                        max_ray_distance=ext * 4, margin=6, margin_type='EXTEND', target='IMAGE_TEXTURES')
    for im in imgs.values():
        im.pack()
    for nm in mats:  # wire the baked maps in, drop the old atlas from this material
        nt = nm.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for l in list(bsdf.inputs['Base Color'].links):
            nt.links.remove(l)
        tb = nt.nodes['lod_bake']
        tb.image = imgs['base']
        nt.links.new(tb.outputs['Color'], bsdf.inputs['Base Color'])
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = imgs['normal']
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nmap.uv_map = 'UV_lod'
        nt.links.new(tn.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        for n in list(nt.nodes):
            if n.type == 'TEX_IMAGE' and n not in (tb, tn):
                nt.nodes.remove(n)
    if old_uv:
        me.uv_layers.remove(me.uv_layers[old_uv])
    return {'uv': 'new layout (smart project)', 'baked': ['baseColor', 'normal'], 'size': tex_px}


def limit_weights(o, n=4):
    if not o.vertex_groups:
        return
    mfa.select_only([o])
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=n)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)


def rdp(t, v, tol):
    """Ramer-Douglas-Peucker on one channel: indices of keys to keep so linear interpolation stays within tol."""
    keep = np.zeros(len(t), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(t) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        tt = t[a + 1:b]
        lin = v[a] + (v[b] - v[a]) * (tt - t[a]) / ((t[b] - t[a]) or 1)
        err = np.abs(v[a + 1:b] - lin)
        i = int(np.argmax(err))
        if err[i] > tol:
            m = a + 1 + i
            keep[m] = True
            stack += [(a, m), (m, b)]
    return keep


def compress_actions(tol):
    before = after = 0
    for act in bpy.data.actions:
        for fc in mfa.fcurves(act):
            kp = fc.keyframe_points
            n = len(kp)
            before += n
            if n < 3:
                after += n
                continue
            co = np.empty(n * 2, np.float32)
            kp.foreach_get('co', co)
            co = co.reshape(-1, 2).astype(np.float64)
            t_tol = tol * (0.05 if 'location' in fc.data_path else 1.0)  # translations in metres: tighter
            keep = rdp(co[:, 0], co[:, 1], t_tol)
            kept = co[keep]
            while len(kp):
                kp.remove(kp[0], fast=True)
            kp.add(len(kept))
            kp.foreach_set('co', kept.astype(np.float32).ravel())
            for k in kp:
                k.interpolation = 'LINEAR'
            fc.update()
            after += len(kept)
    return before, after


def sample_bones(times_per_clip=12):
    """World-space bone head positions (glTF frame) at fixed times for every clip: used to measure LOD animation error."""
    arm = mfa.armature()
    out = {}
    if not arm:
        return out
    sc = bpy.context.scene
    for name, act in sorted(mfa.all_clips().items()):
        f0, f1 = mfa.set_clip(act)
        rows = []
        for k in range(times_per_clip):
            f = f0 + (f1 - f0) * k / max(1, times_per_clip - 1)
            sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f))
            mw = np.array(arm.matrix_world)
            P = np.array([(mw @ np.append(np.array(pb.head), 1))[:3] for pb in arm.pose.bones])
            rows.append(P @ mfa.B2G.T)
        out[name] = np.array(rows)
    mfa.rest_pose()
    return out


def pad_images():
    """Edge padding: fill every texel no UV triangle uses with the colour of the nearest used texel. Image-to-3D atlases
    leave white gaps between UV islands; once a texture is shrunk (or mip-mapped) those gaps bleed in as white speckle
    along every seam. Returns {image: fraction of texels filled}."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    users = {}
    for o in mfa.meshes():
        if not o.data.uv_layers:
            continue
        for mi, m in enumerate(o.data.materials):
            for slot, imname in mfa.material_maps(m).items():
                users.setdefault(imname, []).append((o, mi))
    done = {}
    for imname, objs in users.items():
        im = bpy.data.images.get(imname)
        if not im or not im.size[0]:
            continue
        w, h = im.size[:]
        mask = Image.new('L', (w, h), 0)
        dr = ImageDraw.Draw(mask)
        for o, mi in objs:
            me = o.data
            me.calc_loop_triangles()
            uv = np.empty(len(me.uv_layers.active.data) * 2, np.float32)
            me.uv_layers.active.data.foreach_get('uv', uv)
            uv = uv.reshape(-1, 2)
            lt = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get('loops', lt)
            mat = np.empty(len(me.loop_triangles), np.int32)
            me.loop_triangles.foreach_get('material_index', mat)
            lt = lt.reshape(-1, 3)[mat == mi]
            P = uv[lt] * [w, h]
            P[:, :, 1] = h - P[:, :, 1]
            for t in P:
                dr.polygon([tuple(t[0]), tuple(t[1]), tuple(t[2])], fill=255, outline=255)
        used = np.array(mask)[::-1] > 0  # back to Blender's bottom-up pixel rows
        used = ndimage.binary_dilation(used, iterations=1)
        if used.all() or not used.any():
            continue
        px = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        _, (iy, ix) = ndimage.distance_transform_edt(~used, return_indices=True)
        px = px[iy, ix]
        im.pixels.foreach_set(px.ravel())
        im.update()
        done[imname] = round(1 - float(used.mean()), 4)
    return done


def downscale_images(cap):
    done = {}
    for im in bpy.data.images:
        if im.type != 'IMAGE':
            continue
        w, h = im.size[:]
        if max(w, h) > cap:
            s = cap / max(w, h)
            im.scale(max(1, int(round(w * s))), max(1, int(round(h * s))))
            done[im.name] = [w, h, im.size[0], im.size[1]]
    return done


# ---------------------------------------------------------------- collision

def dominant_bone(o):
    names = [g.name for g in o.vertex_groups]
    dom = np.full(len(o.data.vertices), -1, np.int32)
    for v in o.data.vertices:
        best, bw = -1, 0.0
        for g in v.groups:
            if g.weight > bw:
                best, bw = g.group, g.weight
        dom[v.index] = best
    return names, dom


def farthest_points(P, k):
    if len(P) <= k:
        return P
    idx = [0]
    d = np.linalg.norm(P - P[0], axis=1)
    for _ in range(k - 1):
        i = int(np.argmax(d))
        idx.append(i)
        d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    return P[idx]


def build_collision(animal_id, min_verts=60, hull_points=48):
    """Compound collision: one convex hull per bone region of the body skin (bone-parented, so it follows the skeleton),
    plus a capsule per bone for engines that want primitives. Hull names follow Unreal's UCX_ rule; the glTF copy also
    carries Godot's -convcolonly suffix in the node name."""
    arm = mfa.armature()
    body = max(mfa.meshes(), key=lambda o: len(o.data.vertices))
    mfa.rest_pose()
    names, dom = dominant_bone(body)
    V = mfa.world_verts(body)  # glTF frame
    Vb = np.array([v.co for v in body.data.vertices]) @ np.array(body.matrix_world)[:3, :3].T + np.array(body.matrix_world)[:3, 3]
    hulls, capsules = [], {}
    coll = bpy.data.collections.new('collision')
    bpy.context.scene.collection.children.link(coll)
    for gi, bname in enumerate(names):
        sel = dom == gi
        if sel.sum() < min_verts or (arm and bname not in arm.data.bones):
            continue
        pts_b = farthest_points(Vb[sel], hull_points)
        bm = bmesh.new()
        for p in pts_b:
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(f'UCX_{animal_id}_{bname}')
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(f'UCX_{animal_id}_{bname}', me)
        coll.objects.link(ob)
        if arm:
            b = arm.data.bones[bname]
            mw = ob.matrix_world.copy()
            ob.parent = arm
            ob.parent_type = 'BONE'
            ob.parent_bone = bname
            bpy.context.view_layer.update()
            ob.matrix_world = mw
        hulls.append({'name': ob.name, 'bone': bname, 'tris': len(me.polygons), 'verts': len(me.vertices)})
        # capsule along the bone
        if arm:
            b = arm.data.bones[bname]
            mw = np.array(arm.matrix_world)
            h = (mw @ np.append(np.array(b.head_local), 1))[:3]
            t = (mw @ np.append(np.array(b.tail_local), 1))[:3]
            P = Vb[sel]
            ax = t - h
            L = np.linalg.norm(ax) or 1e-6
            u = ax / L
            s = np.clip((P - h) @ u, 0, L)
            r = np.linalg.norm(P - (h + np.outer(s, u)), axis=1)
            capsules[bname] = {'head': (h @ mfa.B2G.T).round(4).tolist(), 'tail': (t @ mfa.B2G.T).round(4).tolist(),
                               'radius': round(float(np.percentile(r, 85)), 4), 'verts': int(sel.sum())}
    return coll, hulls, capsules


# ---------------------------------------------------------------- texture pack

def texture_pack(out_dir, animal_id):
    tdir = os.path.join(out_dir, 'textures', f'{animal_id}_textures')
    os.makedirs(tdir, exist_ok=True)
    files = {}
    for im in bpy.data.images:
        if im.type != 'IMAGE' or not im.size[0]:
            continue
        fn = f'{animal_id}_{mfa.norm_name(im.name)}.png'.replace(' ', '_')
        cp = im.copy()
        cp.filepath_raw = os.path.join(tdir, fn)
        cp.file_format = 'PNG'
        cp.save()
        bpy.data.images.remove(cp)
        files[im.name] = {'file': fn, 'size': list(im.size[:])}
    mats = {}
    for o in mfa.meshes():
        for m in o.data.materials:
            if not m or m.name in mats:
                continue
            maps = mfa.material_maps(m)
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
            fac = {}
            if bsdf:
                for k in ('Base Color', 'Roughness', 'Metallic', 'Alpha', 'Subsurface Weight', 'IOR'):
                    s = bsdf.inputs.get(k)
                    if s is not None and not s.is_linked:
                        dv = s.default_value
                        fac[k] = [round(x, 4) for x in dv] if hasattr(dv, '__len__') else round(float(dv), 4)
            mats[mfa.norm_name(m.name)] = {'maps': {k: files.get(v, {}).get('file') for k, v in maps.items()},
                                          'factors': fac, 'blend': getattr(m, 'surface_render_method', '')}
    pbr = ['baseColor', 'normal', 'roughness', 'metallic', 'occlusion', 'emissive', 'opacity', 'subsurface']
    present = sorted({k for m in mats.values() for k in m['maps']})
    doc = {'animal': animal_id, 'images': files, 'materials': mats,
           'pbr_maps_present': present, 'pbr_maps_missing': [k for k in pbr if k not in present],
           'note': 'Source-resolution lossless PNG copies of every texture the master uses. Missing maps are listed, not invented.'}
    mfa.write_json(os.path.join(tdir, 'materials.json'), doc)
    zp = os.path.join(out_dir, 'textures', f'{animal_id}_textures.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(tdir)):
            z.write(os.path.join(tdir, fn), fn)
    return doc


# ---------------------------------------------------------------- main

def run(master, out_dir, animal_id, log=print):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    rep = {'animal': animal_id, 'master': os.path.basename(master), 'master_sha256': mfa.file_sha(master),
           'blender': bpy.app.version_string, 'files': {}, 'notes': []}

    def add(kind, path, **kw):
        rel = os.path.relpath(path, out_dir)
        rep['files'][rel] = dict(kind=kind, bytes=os.path.getsize(path), sha256=mfa.file_sha(path), **kw)

    # 1. master, as built
    mdir = os.path.join(out_dir, 'master')
    os.makedirs(mdir, exist_ok=True)
    mcopy = os.path.join(mdir, f'{animal_id}.glb')
    shutil.copyfile(master, mcopy)
    add('master_glb', mcopy, role='cinematic master (as built, untouched)')

    mfa.import_any(master)
    base = mfa.summary()
    rep['master_summary'] = base
    clips = mfa.all_clips()
    log(f'[{animal_id}] master: {base["tris"]} tris, {len(base["bones"])} bones, clips {sorted(clips)}')

    # 2. glTF (separate files), Blender re-export GLB, FBX, .blend
    gdir = os.path.join(out_dir, 'gltf')
    os.makedirs(gdir, exist_ok=True)
    mfa.rest_pose()
    gltf_out(os.path.join(gdir, f'{animal_id}.gltf'), 'GLTF_SEPARATE')
    for fn in os.listdir(gdir):
        add('gltf_part', os.path.join(gdir, fn))
    p = os.path.join(mdir, f'{animal_id}_blender.glb')
    gltf_out(p, 'GLB')
    add('glb', p, role='same master re-written by Blender (check of the GLB round trip)')
    p = os.path.join(out_dir, 'fbx', f'{animal_id}.fbx')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    mfa.rest_pose()
    fbx_out(p)
    add('fbx', p, role='skeleton + all clips + embedded textures (Unity / Unreal / Maya)')
    p = os.path.join(out_dir, 'blend', f'{animal_id}.blend')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        rep['notes'].append(f'pack_all: {e}')
    bpy.ops.wm.save_as_mainfile(filepath=p, copy=True, compress=True)
    add('blend', p, role='Blender scene: armature, every clip as an action, packed textures')

    # 3. USD: one file per clip (USD skeletons carry one animation), plus USDZ with Idle for AR / Apple viewers
    udir = os.path.join(out_dir, 'usd')
    os.makedirs(udir, exist_ok=True)
    first = 'Idle' if 'Idle' in clips else (sorted(clips)[0] if clips else None)
    if first:
        set_range(clips[first])
    p = os.path.join(udir, f'{animal_id}.usdc')
    usd_out(p, anim=bool(first))
    add('usd', p, clip=first)
    p = os.path.join(udir, f'{animal_id}.usdz')
    usd_out(p, anim=bool(first))
    add('usdz', p, clip=first)
    for name, act in sorted(clips.items()):
        set_range(act)
        p = os.path.join(udir, 'clips', f'{animal_id}_{name}.usdc')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        usd_out(p, anim=True)
        add('usd_clip', p, clip=name)
    for fn in os.listdir(udir):
        fp = os.path.join(udir, fn)
        if os.path.isdir(fp) and fn != 'clips':
            for g in os.listdir(fp):
                add('usd_texture', os.path.join(fp, g))
    mfa.rest_pose()

    # 4. OBJ: static bind pose only (OBJ has no skeleton or animation)
    arm = mfa.armature()
    if arm:
        arm.data.pose_position = 'REST'
    odir = os.path.join(out_dir, 'obj')
    os.makedirs(odir, exist_ok=True)
    p = os.path.join(odir, f'{animal_id}.obj')
    for im in bpy.data.images:  # OBJ/MTL can only point at image files: write each texture next to the .obj
        if im.type == 'IMAGE' and im.size[0]:
            im.filepath_raw = os.path.join(odir, f'{animal_id}_{mfa.norm_name(im.name)}.png'.replace(' ', '_'))
            im.file_format = 'PNG'
            im.save()
    bpy.ops.wm.obj_export(filepath=p, export_animation=False, apply_modifiers=True, export_materials=True,
                          export_pbr_extensions=True, path_mode='RELATIVE', export_triangulated_mesh=True,
                          forward_axis='NEGATIVE_Z', up_axis='Y', export_selected_objects=False)
    for fn in os.listdir(odir):
        add('obj_part', os.path.join(odir, fn), note='static bind pose')
    if arm:
        arm.data.pose_position = 'POSE'

    # 5. texture package
    rep['textures'] = texture_pack(out_dir, animal_id)
    add('texture_zip', os.path.join(out_dir, 'textures', f'{animal_id}_textures.zip'))
    add('texture_manifest', os.path.join(out_dir, 'textures', f'{animal_id}_textures', 'materials.json'))

    # 6. animation package: skeleton + clips, no skin (retarget / share clips between productions)
    mfa.import_any(master)
    for o in list(mfa.meshes()):
        bpy.data.objects.remove(o)
    adir = os.path.join(out_dir, 'anim')
    os.makedirs(adir, exist_ok=True)
    p = os.path.join(adir, f'{animal_id}_anims.glb')
    mfa.rest_pose()
    gltf_out(p, 'GLB', morph=False)
    add('anim_glb', p, clips=sorted(clips))
    p = os.path.join(adir, f'{animal_id}_anims.fbx')
    fbx_out(p)
    add('anim_fbx', p, clips=sorted(clips))
    mfa.write_json(os.path.join(adir, 'clips.json'), {k: v for k, v in base['clips'].items()})
    add('clip_list', os.path.join(adir, 'clips.json'))

    # 7. LOD chain
    rep['lods'] = []
    ref_bones = None
    for L in LODS:
        mfa.import_any(master)
        if ref_bones is None:
            ref_bones = sample_bones()
        ms = mfa.meshes()
        counts = {o.name: mfa.tri_count(o) for o in ms}
        small = [o for o in ms if mfa.SMALL_PART.search(o.name)]
        bodyish = [o for o in ms if o not in small]
        small_total = sum(counts[o.name] for o in small)
        body_total = sum(counts[o.name] for o in bodyish) or 1
        sr = SMALL_MIN_RATIO[L['name']]
        if small_total * sr > L['tris'] * 0.25:  # small parts never take more than a quarter of the budget
            sr = max(0.25, L['tris'] * 0.25 / max(1, small_total))
        size0 = max(base['size_m']) or 1
        part_dev = {}
        for o in small:
            if counts[o.name] > SMALL_MIN_TRIS / max(sr, 1e-3):
                r, dev = decimate_checked(o, sr, 0.002 * size0)
                part_dev[mfa.norm_name(o.name)] = {'ratio': round(r, 3), 'p95_dev_rel': round(dev / size0, 5)}
        small_now = sum(mfa.tri_count(o) for o in small)
        ratio = min(1.0, max(0.0, (L['tris'] - small_now) / body_total))
        baked = {}
        for o in bodyish:
            src = None
            textured = any(mfa.material_maps(m) for m in o.data.materials if m)
            if ratio < REBAKE_BELOW and textured:
                src = o.copy()
                src.data = o.data.copy()
                bpy.context.scene.collection.objects.link(src)
            r, dev = decimate_checked(o, ratio, 1.0e9)  # the body takes the budget; its deviation is measured and gated in QC
            part_dev[mfa.norm_name(o.name)] = {'ratio': round(r, 3), 'p95_dev_rel': round(dev / size0, 5)}
            if src:
                baked[mfa.norm_name(o.name)] = rebake(o, src, size0, L['tex'])
                bpy.data.objects.remove(src)
        for o in ms:
            limit_weights(o, 4)
        padded = pad_images()
        tex = downscale_images(L['tex'])
        kb, ka = compress_actions(L['anim_tol'])
        new_bones = sample_bones()
        size = max(base['size_m']) or 1
        anim_err = {k: round(float(np.linalg.norm(new_bones[k] - ref_bones[k], axis=2).max() / size), 5)
                    for k in ref_bones if k in new_bones}
        s = mfa.summary()
        p = os.path.join(out_dir, 'lod', f'{animal_id}_{L["name"]}.glb')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        mfa.rest_pose()
        gltf_out(p, 'GLB')
        add('lod_glb', p, lod=L['name'], tris=s['tris'])
        pf = os.path.join(out_dir, 'lod', f'{animal_id}_{L["name"]}.fbx')
        fbx_out(pf)
        add('lod_fbx', pf, lod=L['name'], tris=s['tris'])
        rep['lods'].append({'name': L['name'], 'label': L['label'], 'target_tris': L['tris'], 'tris': s['tris'],
                            'mesh_tris': {mfa.norm_name(k): v['tris'] for k, v in s['meshes'].items()},
                            'texture_cap': L['tex'], 'textures_resized': tex, 'texture_gap_filled': padded, 'rebaked': baked, 'anim_keys_before': kb, 'anim_keys_after': ka,
                            'anim_max_bone_error_rel': anim_err, 'file': os.path.relpath(p, out_dir),
                            'morphs': s['morphs'], 'bones': len(s['bones']), 'part_deviation': part_dev})
        log(f'[{animal_id}] {L["name"]}: {s["tris"]} tris, keys {kb}->{ka}, worst bone error '
            f'{max(anim_err.values()) if anim_err else 0:.4%} of body size')

    # 8. collision
    mfa.import_any(master)
    coll, hulls, capsules = build_collision(animal_id)
    cdir = os.path.join(out_dir, 'collision')
    os.makedirs(cdir, exist_ok=True)
    # FBX: hulls only (UCX_ names), glTF: hulls with Godot suffix, bone-parented to the armature
    for o in mfa.meshes():
        bpy.data.objects.remove(o)
    for ob in coll.objects:
        ob.data.materials.clear()
    pf = os.path.join(cdir, f'{animal_id}_collision.fbx')
    fbx_out(pf, anims=False)
    add('collision_fbx', pf, hulls=len(hulls))
    for ob in coll.objects:
        ob.name = ob.name + '-convcolonly'
    pg = os.path.join(cdir, f'{animal_id}_collision.glb')
    gltf_out(pg, 'GLB', anims=False, morph=False)
    add('collision_glb', pg, hulls=len(hulls))
    mfa.write_json(os.path.join(cdir, 'capsules.json'), {'animal': animal_id, 'units': 'metres, glTF frame', 'capsules': capsules,
                                                          'hulls': hulls})
    add('collision_capsules', os.path.join(cdir, 'capsules.json'))
    rep['collision'] = {'hulls': len(hulls), 'hull_tris': sum(h['tris'] for h in hulls), 'capsules': len(capsules)}
    rep['seconds'] = round(time.time() - t0, 1)
    mfa.write_json(os.path.join(out_dir, 'manifest.json'), rep)
    log(f'[{animal_id}] export done in {rep["seconds"]} s, {len(rep["files"])} files')
    return rep


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('master')
    ap.add_argument('out')
    ap.add_argument('--id', required=True)
    a = ap.parse_args()
    run(a.master, a.out, a.id)
