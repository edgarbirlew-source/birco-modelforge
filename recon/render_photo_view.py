"""Render a parts GLB from the camera solved against a real photo (photo_fit.py), next to that photo.
usage: python recon/render_photo_view.py model.glb fit.json photo.png out.jpg
"""
import bpy, sys, json, mathutils
glb, fitp, photo, out = sys.argv[1:5]
cam = json.load(open(fitp))['blender']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = True
        for m in o.data.materials:
            if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes and m.name.startswith('paint'):
                b = m.node_tree.nodes['Principled BSDF']
                if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
scn = bpy.context.scene
cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); scn.collection.objects.link(co); scn.camera = co
co.location = cam['location']
fwd = mathutils.Vector(cam['forward']); up = mathutils.Vector(cam['up'])
right = fwd.cross(up); M = mathutils.Matrix((right, up, -fwd)).transposed()     # camera looks down -Z, Y up
co.rotation_euler = M.to_euler()
cd.lens = cam['lens_mm']; cd.sensor_width = cam['sensor_mm']; cd.sensor_fit = 'HORIZONTAL'; cd.shift_x = cam['shift_x']; cd.shift_y = cam['shift_y']
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.77, 0.8, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
for rot, e in (((0.9, 0.2, 0.6), 3.5), ((1.2, 0, -2.2), 1.2)):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; lo = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo); lo.rotation_euler = rot
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 32; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = cam['resolution']; scn.render.film_transparent = True
scn.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
tmp = out + '.render.png'; scn.render.filepath = tmp; bpy.ops.render.render(write_still=True)
# side by side: photo | render (on the same neutral ground)
import numpy as np
from PIL import Image
ph = Image.open(photo).convert('RGBA'); rd = Image.open(tmp).convert('RGBA')
bg = Image.new('RGBA', ph.size, (200, 202, 206, 255))
a = Image.alpha_composite(bg, ph); b = Image.alpha_composite(bg, rd.resize(ph.size))
o = Image.new('RGB', (ph.size[0] * 2 + 8, ph.size[1]), (255, 255, 255)); o.paste(a.convert('RGB'), (0, 0)); o.paste(b.convert('RGB'), (ph.size[0] + 8, 0))
o.save(out, quality=90); b.convert('RGB').save(out.replace('.jpg', '_render.jpg'), quality=90)
print('RENDERED', out)
