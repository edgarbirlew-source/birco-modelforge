import bpy, sys
src, dst, ratio = sys.argv[-3], sys.argv[-2], float(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('body_', 'glass', 'lamp_')):
        md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
import re
groups = {}
for o in list(bpy.data.objects):
    mm = re.match(r'^(wheel_(front|rear)_[lr])', o.name)
    if o.type == 'MESH' and mm: groups.setdefault(mm.group(1), []).append(o)
for k, obs in groups.items():           # one node per wheel (car-game contract: four wheel_* nodes)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs[0].name = k; obs[0].data.name = k
t = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_apply=True)
print('TRIS', t)
