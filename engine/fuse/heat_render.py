"""Render a coverage heat map (PLY with vertex colours) from four fixed views, Blender workbench, vertex colours.
usage: python heat_render.py -- HEAT.ply OUT.png [W]"""
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; src, out = a[:2]; W = int(a[2]) if len(a) > 2 else 900
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.ply_import(filepath=src)
ob = bpy.context.selected_objects[0]
ob.rotation_euler = (math.pi / 2, 0, 0)           # y-up record frame -> Blender z-up (x stays, -z (front) -> +y)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'
sc.render.resolution_x = W; sc.render.resolution_y = int(W * 0.62); sc.render.film_transparent = False
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.08, 0.08, 0.09)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 40
views = {'front34_L': (-5.5, 5.0, 2.6), 'front34_R': (5.5, 5.0, 2.6), 'rear34_L': (-5.5, -9.5, 2.6), 'top': (0.01, -2.2, 9.0)}
target = mathutils.Vector((0, -2.2, 0.7))
import os
paths = []
for k, p in views.items():
    cam.location = p
    cam.rotation_euler = (target - mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = out.replace('.png', f'_{k}.png'); bpy.ops.render.render(write_still=True); paths.append(sc.render.filepath)
print('\n'.join(paths))
