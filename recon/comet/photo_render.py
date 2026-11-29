# Render a GLB from a camera solved by photo_gates.py (<photo>_fit.json), for photo-vs-model side-by-sides.
# usage: python3 photo_render.py model.glb photo_fit.json out.png
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector

A = sys.argv[1:]; GLB, FIT, OUT = A[0], A[1], A[2]
SZ = int(([a[7:] for a in A if a.startswith('--size=')] or ['560'])[0])
VIEWS = {
    'front34': (35, 12, 1.0), 'rear34': (145, 14, 1.0), 'side': (90, 2, 1.0), 'front': (0, 4, 1.0), 'rear': (180, 4, 1.0),
    'top': (90, 89, 1.0), 'front_close': (20, 8, 0.45), 'rear_close': (160, 10, 0.45), 'interior': (60, 28, 0.55),
    'side_low': (75, 2, 0.6), 'thumb': (38, 10, 1.3), 'ref_l': (-32, 7, 0.62), 'ref_r': (42, 4, 0.62),
}
pick = ([a[8:] for a in A if a.startswith('--views=')] or ['front34,side,rear34,front,rear,top,front_close,rear_close'])[0].split(',')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:          # multiply baked AO (vertex colour) into base colour
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    if b.inputs['Base Color'].is_linked: continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(ca.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
for m in bpy.data.materials:          # see-through lamp lenses (glTF BLEND alpha): Cycles shows a faint alpha lens as a white disc,
    if not (m.use_nodes and m.name.startswith(('lamp_', 'light_'))): continue      # the Workbench shows the lamp inside; render them as clear glass
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b or not b.inputs['Alpha'].is_linked: continue
    fac = [n for n in nt.nodes if n.type == 'MATH']
    if not fac or fac[0].inputs[1].default_value >= 0.99: continue
    for l in list(nt.links):
        if l.to_socket == b.inputs['Alpha']: nt.links.remove(l)
    b.inputs['Alpha'].default_value = 1.0; b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
for o in list(sc.objects):
    for h in ([a[7:] for a in A if a.startswith('--hide=')] or [''])[0].split(','):
        if h and o.name.startswith(h): bpy.data.objects.remove(o); break
import json
B = json.load(open(FIT))['blender']
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.75, 0.78, 0.82, 1); bg.inputs['Strength'].default_value = 0.5
for rot, e in (((50, 0, 30), 2.0), ((60, 0, 200), 0.8)):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; lo_ = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo_)
    lo_.rotation_euler = [math.radians(a) for a in rot]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = B['resolution']; sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = B['sensor_mm']; cam.data.lens = B['lens_mm']
cam.data.shift_x = B['shift_x']; cam.data.shift_y = B['shift_y']
cam.location = Vector(B['location'])
f = Vector(B['forward']); u = Vector(B['up']); r = f.cross(u)
from mathutils import Matrix
M = Matrix((r, u, -f)).transposed(); cam.rotation_euler = M.to_euler()
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
