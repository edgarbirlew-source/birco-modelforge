"""Offline check for ModelForge's FBX export (host/public/mf-fbx.mjs).

Blender is NOT part of the app (AGENTS.md: no Blender in the pipeline). This script is only a
second opinion run by a developer: it opens the GLB and the FBX that ModelForge made from it in
Blender (pip install bpy) and compares what survived the trip.

  python tools/fbx_reimport_check.py model.glb model.fbx [--clip Walk] [--json out.json]

It reports bones, skinned meshes and their weight groups, shape keys (names), embedded images and
animation clips, then compares the FBX surface (as Blender's FBX importer deforms it) with where
the GLB's vertices really are (tools/fbx_truth.mjs, plain glTF maths, needs node) in two poses of a
clip and with every shape key fully on (rest pose when there is no clip).
The surfaces must agree within 0.5 mm (0.1 % of the model's size for large models). Exit code 1 when something is missing or the
surfaces disagree.
"""
import argparse, array, json, os, subprocess, sys, tempfile

import bpy
from mathutils import Vector, kdtree

HERE = os.path.dirname(os.path.abspath(__file__))


def truth(glb, clip=None, frac=0.0, shapes=False):
    """Vertex positions computed straight from the glTF rules by tools/fbx_truth.mjs (no importer), in Blender axes."""
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as f: out = f.name
    args = ['node', os.path.join(HERE, 'fbx_truth.mjs'), glb, out, clip or '', str(frac)] + (['shapes'] if shapes else [])
    subprocess.run(args, check=True, capture_output=True)
    a = array.array('d'); a.frombytes(open(out, 'rb').read()); os.unlink(out)
    return [Vector((a[i], -a[i + 2], a[i + 1])) for i in range(0, len(a), 3)]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load(path):
    reset()
    if path.lower().endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=False, automatic_bone_orientation=False)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    arms = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
    # the glTF importer also brings in nodes that are not in the file's scene (hidden); they are not part of the model
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.visible_get()]
    return arms, meshes


def summary(arms, meshes):
    bones = sorted({b.name for a in arms for b in a.data.bones})
    skinned = [m for m in meshes if any(md.type == 'ARMATURE' for md in m.modifiers)]
    shapes = sorted({k.name for m in meshes if m.data.shape_keys for k in m.data.shape_keys.key_blocks[1:]})
    images = {n.image.name for m in meshes for ms in m.material_slots if ms.material and ms.material.node_tree
              for n in ms.material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and (n.image.packed_file or n.image.has_data)}
    return {
        'bones': len(bones), 'bone_names': bones,
        'meshes': len(meshes), 'skinned_meshes': len(skinned),
        'weight_groups': sum(len(m.vertex_groups) for m in skinned),
        'shape_keys': len(shapes), 'shape_key_names': shapes,
        'images': len(images),
        'actions': sorted(a.name for a in bpy.data.actions),
    }


def pick_action(clip, obj):
    """glTF import names an action after the clip; FBX import names it '<object>|<clip>|<layer>'."""
    for a in bpy.data.actions:
        parts = a.name.split('|')
        if a.name == clip or (len(parts) == 3 and parts[0] == obj.name and parts[1] == clip):
            return a
    return None


def object_slot(act, obj):
    slots = [s for s in getattr(act, 'slots', []) if getattr(s, 'target_id_type', 'OBJECT') == 'OBJECT']
    return next((s for s in slots if s.name_display == obj.name), slots[0] if slots else None)


def surface(arms, meshes, clip=None, shapes_on=False, frame_frac=0.5):
    scene = bpy.context.scene
    acts = [(a, pick_action(clip, a)) for a in arms] if clip else []
    if any(act for _, act in acts):
        for a, act in acts:
            if not act: continue
            a.animation_data_create(); a.animation_data.action = act
            slot = object_slot(act, a)
            if slot is not None: a.animation_data.action_slot = slot   # Blender 4.4+ layered actions
        act = next(act for _, act in acts if act)
        f0, f1 = act.frame_range
        f = f0 + (f1 - f0) * frame_frac
        scene.frame_set(int(f), subframe=f - int(f))
    else:
        for a in arms:
            if a.animation_data: a.animation_data.action = None
            for pb in a.pose.bones: pb.matrix_basis.identity()
        for m in meshes:
            if m.data.shape_keys and m.data.shape_keys.animation_data: m.data.shape_keys.animation_data.action = None
        scene.frame_set(0)
    for m in meshes:
        if m.data.shape_keys:
            if m.data.shape_keys.animation_data: m.data.shape_keys.animation_data.action = None
            for k in m.data.shape_keys.key_blocks[1:]: k.value = 1.0 if shapes_on else 0.0
            if shapes_on: m.data.shape_keys.use_relative = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for m in meshes:
        ev = m.evaluated_get(dg); me = ev.to_mesh()
        mw = ev.matrix_world
        pts += [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    return pts


def distance(a, b):
    """For each point of a, the distance to the nearest point of b: (max, mean, size of b's bounding box)."""
    t = kdtree.KDTree(len(b))
    for i, p in enumerate(b): t.insert(p, i)
    t.balance()
    d = [t.find(p)[2] for p in a]
    xs = [p.x for p in b]; ys = [p.y for p in b]; zs = [p.z for p in b]
    size = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    return max(d), sum(d) / len(d), size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb'); ap.add_argument('fbx'); ap.add_argument('--clip'); ap.add_argument('--json')
    a = ap.parse_args()
    out = {'glb': a.glb, 'fbx': a.fbx, 'blender': bpy.app.version_string, 'checks': {}}

    # The GLB is opened in Blender only to list what it holds (bones, shape keys, clips). Where its surface really is
    # comes from tools/fbx_truth.mjs, straight from the glTF rules, so a quirk of Blender's glTF importer cannot hide
    # or invent a difference. The FBX surface is compared with that truth both ways (nothing moved, nothing missing).
    ga, gm = load(a.glb); out['glb_summary'] = summary(ga, gm)
    clips = sorted({x.name for x in bpy.data.actions})
    clip = a.clip or (clips[0] if clips else None)
    fa, fm = load(a.fbx); out['fbx_summary'] = summary(fa, fm)
    problems = []
    if clip and any(pick_action(clip, o) for o in fa):
        plan = [('pose:%s@25%%' % clip, clip, 0.25, False), ('pose:%s@75%%' % clip, clip, 0.75, False), ('pose:%s@75%% + all shape keys on' % clip, clip, 0.75, True)]
    else:
        if clip: problems.append('clip %s is not in the FBX' % clip)
        plan = [('rest', None, 0.0, False), ('all shape keys on', None, 0.0, True)]
    g_states, f_states = {}, {}
    for name, c, frac, sh in plan:
        g_states[name] = truth(a.glb, c, frac, sh)
        f_states[name] = surface(fa, fm, c, shapes_on=sh, frame_frac=frac)
    gs, fs = out['glb_summary'], out['fbx_summary']
    for k in ('bones', 'skinned_meshes', 'shape_keys'):
        if fs[k] < gs[k]: problems.append(f'{k}: glb {gs[k]} fbx {fs[k]}')
    missing_bones = sorted(set(gs['bone_names']) - set(fs['bone_names']))
    if missing_bones: problems.append('bones missing in fbx: ' + ', '.join(missing_bones[:10]))
    missing_shapes = sorted(set(gs['shape_key_names']) - set(fs['shape_key_names']))
    if missing_shapes: problems.append('shape keys missing in fbx: ' + ', '.join(missing_shapes[:10]))
    if fs['images'] < gs['images']: problems.append(f"images: glb {gs['images']} fbx {fs['images']}")
    for name, g in g_states.items():
        f = f_states.get(name)
        if f is None: problems.append(name + ': missing in the FBX (no matching clip)'); continue
        mx, mean, size = distance(f, g)       # every FBX vertex is where the GLB says
        mx2, mean2, _ = distance(g, f)        # every GLB vertex has an FBX vertex there
        tol = max(0.0005, 0.001 * size)
        out['checks'][name] = {'max_m': round(max(mx, mx2), 6), 'mean_m': round(max(mean, mean2), 6), 'model_size_m': round(size, 4), 'tolerance_m': round(tol, 6), 'pass': max(mx, mx2) <= tol}
        if mx > tol: problems.append(f'{name}: FBX surface is up to {mx*1000:.2f} mm from the GLB (allowed {tol*1000:.2f} mm)')
        if mx2 > tol: problems.append(f'{name}: part of the GLB surface is missing in the FBX (gap up to {mx2*1000:.2f} mm)')
    out['problems'] = problems; out['pass'] = not problems
    for s in (gs, fs): s.pop('bone_names'); s['shape_key_names'] = s['shape_key_names'][:12]
    txt = json.dumps(out, indent=1)
    print(txt)
    if a.json: open(a.json, 'w').write(txt)
    sys.exit(0 if out['pass'] else 1)


if __name__ == '__main__':
    main()
