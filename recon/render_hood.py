"""Render one component on its own: clay (geometry only), wireframe (the actual mesh edges over clay) and material,
from four views. Run with Blender's Python (bpy).
usage: python recon/render_hood.py part.glb out_dir [label]
Axes: glTF Y up, truck front toward -Z, passenger side +X (Blender after import: front +Y, Z up).
"""
import bpy, sys, os, math, mathutils
import numpy as np
glb, out = sys.argv[1], sys.argv[2]; label = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(glb)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene
objs = [o for o in scn.objects if o.type == 'MESH']
for o in objs:
    for p in o.data.polygons: p.use_smooth = True
V = np.array([o.matrix_world @ v.co for o in objs for v in o.data.vertices])
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; L = float((hi - lo).max())


def mat(name, rgb, rough, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = coat
    return m


CLAY = mat('clay', (0.62, 0.62, 0.6), 0.55)
PAINT = mat('paint', (0.015, 0.017, 0.02), 0.25, 0.6, 1.0)          # the owner truck's black metallic paint, clear-coated
WIRE = mat('wire', (0.05, 0.05, 0.08), 0.8)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam; cd.type = 'ORTHO'
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.82, 0.85, 1)
for rot, e in (((0.9, 0.2, 0.6), 3.0), ((1.2, 0, -2.2), 1.2), ((0.3, 0, 3.0), 0.8)):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; lo_ = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo_); lo_.rotation_euler = rot
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 640, 400
VIEWS = {'front_threequarter': ((0.8, 0.9, 0.55), 1.05), 'passenger_side': ((1, 0, 0.05), 1.05), 'top': ((0, 0, 1), 1.05), 'front': ((0, 1, 0.12), 1.05)}


def aim(d, scale):
    d = mathutils.Vector(d).normalized(); cam.location = mathutils.Vector(ctr) + d * L * 2
    cam.rotation_euler = (0, 0, 0) if abs(d.z) > 0.99 else (-d).to_track_quat('-Z', 'Y').to_euler(); cd.ortho_scale = L * scale; cd.clip_end = L * 6


wires = []
for mode in ('clay', 'wireframe', 'material'):
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(PAINT if mode == 'material' else CLAY)
    for wo in wires: bpy.data.objects.remove(wo)
    wires = []
    if mode == 'wireframe':
        for o in objs:
            wo = o.copy(); wo.data = o.data.copy(); scn.collection.objects.link(wo); wo.data.materials.clear(); wo.data.materials.append(WIRE)
            mod = wo.modifiers.new('w', 'WIREFRAME'); mod.thickness = 0.004; mod.use_replace = True; mod.offset = 1.0; wires.append(wo)
    for v, (d, s) in VIEWS.items():
        aim(d, s); scn.render.filepath = os.path.join(out, f'{mode}_{v}.png'); bpy.ops.render.render(write_still=True)
print('rendered', label)
