import bpy, sys, math, mathutils, json, numpy as np
glb, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene; objs = [o for o in scn.objects if o.type == 'MESH']
# textured surface: SfM needs texture; flat clay has no features to match
m = bpy.data.materials.new('tex'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8
vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 25
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = 0.5
tc = nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
nt.links.new(nz.outputs['Color'], mix.inputs[6]); nt.links.new(vor.outputs['Color'], mix.inputs[7]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
for o in objs: o.data.materials.clear(); o.data.materials.append(m)
V = np.array([o.matrix_world @ v.co for o in objs for v in list(o.data.vertices)[::10]]); ctr = (V.min(0) + V.max(0)) / 2
cd = bpy.data.cameras.new('c'); cd.lens = 26; cd.sensor_width = 36; cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.9, 0.9, 0.9, 1)
ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3; lo = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo); lo.rotation_euler = (0.8, 0.2, 0.7)
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 8; scn.cycles.use_denoising = False
scn.render.resolution_x, scn.render.resolution_y = 1200, 800
poses = []
for i in range(30):
    a = 2 * math.pi * i / 30; h = 1.6 if i % 2 else 2.6
    cam.location = mathutils.Vector(ctr) + mathutils.Vector((7.5 * math.cos(a), 7.5 * math.sin(a), h - ctr[2] + 0.0))
    cam.rotation_euler = (mathutils.Vector(ctr) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = f'{out}/v{i:02d}.jpg'; scn.render.image_settings.file_format = 'JPEG'; bpy.ops.render.render(write_still=True)
    poses.append(list(cam.location))
json.dump({'camera_centres_blender': poses, 'focal_px': 26 / 36 * 1200}, open(f'{out}/../truth.json', 'w'))
