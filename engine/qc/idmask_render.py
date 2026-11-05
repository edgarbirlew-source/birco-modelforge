"""Part-ID mask at a solved photo camera: every part drawn in one flat colour per group, no lighting, no anti-aliasing,
so each pixel says which part group is in front there.

Run inside Blender's Python (pip bpy):
  python idmask_render.py -- GLB RECORD.json CAM_ID GROUPS.json OUT.png
GROUPS.json  {"group name": ["part-name prefix", ...], ...}; group k (from 1) is drawn with red = 20 * k / 255 (decode:
             round(red / 20)); any other part red = 255 (decodes to 13), background transparent (alpha 0). At most 12 groups.
The GLB is in the record frame (x+ passenger, y up, z+ rear), as every candidate is.
"""
import bpy, sys, json, math
import numpy as np, mathutils

a = sys.argv[sys.argv.index('--') + 1:]
glb, recp, cid, gp, out = a[:5]
groups = json.load(open(gp))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                       # record (y up) -> Blender (z up)


def gid(name):
    for k, (g, prefixes) in enumerate(groups.items()):
        if any(name.startswith(p) for p in prefixes): return 20 * (k + 1)
    return 255


scn = bpy.context.scene
for o in scn.objects:
    if o.type == 'MESH':
        nm = o.name.split('.')[0]
        o.color = (gid(nm) / 255.0, 0, 0, 1)
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading; sh.light = 'FLAT'; sh.color_type = 'OBJECT'
sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = False; sh.show_shadows = False
scn.display.render_aa = 'OFF'
scn.view_settings.view_transform = 'Raw'; scn.view_settings.look = 'None'; scn.sequencer_colorspace_settings.name = 'Non-Color'
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_mode = 'RGBA'
scn.render.film_transparent = True

c = json.load(open(recp))['cameras'][cid]
w, h = c['image_size']
rv = np.array(c['r'], float); th = np.linalg.norm(rv); k = rv / th if th else rv
Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
R = np.eye(3) + math.sin(th) * Kx + (1 - math.cos(th)) * Kx @ Kx
o = -R.T @ np.array(c['t'], float)
M = np.eye(4); M[:3, :3] = C @ (R.T @ np.diag([1, -1, -1])); M[:3, 3] = C @ o
cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); scn.collection.objects.link(co); scn.camera = co
co.matrix_world = mathutils.Matrix(M.tolist())
cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = c['f_px'] * 36 / w
cd.shift_x = -(c['cx'] - w / 2) / w; cd.shift_y = (c['cy'] - h / 2) / w
cd.clip_start = 0.05; cd.clip_end = 100
scn.render.resolution_x, scn.render.resolution_y = int(w), int(h); scn.render.resolution_percentage = 100
scn.render.filepath = out
bpy.ops.render.render(write_still=True)
print('DONE', out)
