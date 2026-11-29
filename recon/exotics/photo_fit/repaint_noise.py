# Photo-build texture noise: the stage2 split left dark 'satin_black' speckle on painted panels (Perceptifx PFX-M04).
# The clean parts now carry every real black element, so body-skin satin faces become paint, except
# the underside (z < 0.14), wheel-arch liners (inside the arch radius) and faces next to the glass (window rubber).
# usage: python3 repaint_noise.py in.glb out.glb
import sys, bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1])
gl = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] == 'glass']
gp = [o.matrix_world @ v.co for o in gl for v in o.data.vertices]
kd = KDTree(len(gp))
for i, p in enumerate(gp): kd.insert(p, i)
kd.balance()
wh = [(o.matrix_world.translation.copy(), max(o.dimensions) / 2) for o in bpy.data.objects if o.name.startswith('wheel_')]
pm = bpy.data.materials['paint_body']; n = 0; kept = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.split('.')[0] not in ('trim_black', 'body_shell'): continue
    me = o.data; names = [m.name if m else '' for m in me.materials]
    if 'satin_black' not in names: continue
    if 'paint_body' not in names: me.materials.append(pm); names.append('paint_body')
    ks, kp = names.index('satin_black'), names.index('paint_body'); mw = o.matrix_world
    for p in me.polygons:
        if p.material_index != ks: continue
        c = mw @ p.center
        if c.z < 0.14 or (gp and kd.find(c)[2] < 0.025) or any((Vector((c.x, c.y, c.z)) - w).yz.length < r + 0.06 and abs(c.x) < abs(w.x) + 0.05 for w, r in wh):
            kept += 1; continue
        p.material_index = kp; n += 1
print('satin faces repainted', n, 'kept', kept)
bpy.ops.export_scene.gltf(filepath=sys.argv[2], export_format='GLB', export_apply=True)
