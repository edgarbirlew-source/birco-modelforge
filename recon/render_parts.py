"""Blender render of a parts GLB: each part a distinct colour (segmentation view) or its PBR material (beauty view).
usage: python recon/render_parts.py in.glb out.png [seg|beauty] [left|front|threeq|fender] [raw.glb for a single-mesh render]"""
import bpy, sys, math, colorsys, mathutils
glb, out, mode, cam = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for i, o in enumerate(sorted(objs, key=lambda o: o.name)):
    if mode == 'seg':
        h = (i * 0.61803) % 1.0; r, g, b = colorsys.hsv_to_rgb(h, 0.55, 0.85)
        mat = bpy.data.materials.new(o.name + '_seg'); mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Base Color'].default_value = (r, g, b, 1); bsdf.inputs['Roughness'].default_value = 0.6
        o.data.materials.clear(); o.data.materials.append(mat)
    elif mode == 'beauty':
        for m in o.data.materials:
            if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes and m.name.startswith('paint'):
                b = m.node_tree.nodes['Principled BSDF']
                if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
    elif mode == 'clay':
        mat = bpy.data.materials.new('clay'); mat.use_nodes = True
        b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.6, 0.6, 0.62, 1); b.inputs['Roughness'].default_value = 0.5
        o.data.materials.clear(); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
# bounds (Blender after glTF import: Z up, glTF -Z front -> Blender +Y front, glTF +X -> Blender +X)
import numpy as np
V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; L = (hi - lo).max()
scn = bpy.context.scene
camd = bpy.data.cameras.new('c'); camo = bpy.data.objects.new('c', camd); scn.collection.objects.link(camo); scn.camera = camo
if cam == 'left':   pos = (c[0] - 2.2 * L, c[1], c[2] + 0.1 * L); camd.type = 'ORTHO'; camd.ortho_scale = L * 1.08
elif cam == 'front': pos = (c[0], c[1] + 2.2 * L, c[2] + 0.05 * L); camd.type = 'ORTHO'; camd.ortho_scale = (hi - lo)[0] * 1.25
elif cam == 'threeq': pos = (c[0] - 0.9 * L, c[1] + 1.0 * L, c[2] + 0.45 * L); camd.lens = 50
elif cam == 'fender':
    pos = (lo[0] - 1.6, hi[1] - 1.0, 1.3); camd.lens = 40; c = mathutils.Vector((lo[0] + 0.3, hi[1] - 1.3, 0.8))
camo.location = pos
d = mathutils.Vector(c) - mathutils.Vector(pos); camo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.62, 0.63, 0.65, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
for loc, e in [((L, L, 2 * L), 4.0), ((-L, -L, 1.5 * L), 2.0)]:
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; lo_ = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo_)
    lo_.rotation_euler = (mathutils.Vector((0, 0, 0)) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=60, location=(c[0], c[1], 0))
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1100, 520 if cam in ('left',) else 700
if cam == 'front': scn.render.resolution_x, scn.render.resolution_y = 700, 600
scn.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
scn.render.filepath = out
bpy.ops.render.render(write_still=True)
print('RENDERED', out)
