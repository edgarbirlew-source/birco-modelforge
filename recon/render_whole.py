"""Render a whole-vehicle GLB from the eight review views (front, rear, both sides, top, two front and two rear
three-quarters) in clay (geometry only) and, when the GLB carries vertex colours, as the evidence layer
(green measured, amber inferred, red unknown). Run with Blender's Python (bpy).
usage: python recon/render_whole.py model.glb out_dir [clay|evidence|material ...]
Axes: body frame x+ passenger, y up, z+ rear (glTF); after import Blender has z up and the truck front toward +y.
"""
import bpy, sys, os, mathutils
import numpy as np
glb, out = sys.argv[1], sys.argv[2]; modes = sys.argv[3:] or ['clay']
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene; objs = [o for o in scn.objects if o.type == 'MESH']
V = np.array([o.matrix_world @ v.co for o in objs for v in o.data.vertices]); lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; L = float((hi - lo).max())
orig = {o.name: [m for m in o.data.materials] for o in objs}


def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m


CLAY = mat('clay', (0.62, 0.62, 0.6), 0.55)
EVM = bpy.data.materials.new('ev'); EVM.use_nodes = True; nt = EVM.node_tree; bsdf = nt.nodes['Principled BSDF']
at = nt.nodes.new('ShaderNodeVertexColor'); nt.links.new(at.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.6
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam; cd.type = 'ORTHO'
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.82, 0.84, 0.87, 1)
for rot, e in (((0.9, 0.2, 0.6), 3.0), ((1.2, 0, -2.2), 1.2), ((0.3, 0, 3.0), 0.8)):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; lo_ = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo_); lo_.rotation_euler = rot
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 16; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 800, 450
VIEWS = {'front': (0, 1, 0.08), 'rear': (0, -1, 0.08), 'passenger_side': (1, 0, 0.03), 'driver_side': (-1, 0, 0.03), 'top': (0, 0, 1),
         'front_threequarter_passenger': (0.8, 0.9, 0.45), 'front_threequarter_driver': (-0.8, 0.9, 0.45), 'rear_threequarter_driver': (-0.8, -0.9, 0.45)}


def aim(d):
    d = mathutils.Vector(d).normalized(); cam.location = mathutils.Vector(ctr) + d * L * 2
    cam.rotation_euler = (0, 0, 1.5708) if abs(d.z) > 0.99 else (-d).to_track_quat('-Z', 'Y').to_euler(); cd.ortho_scale = L * 1.08; cd.clip_end = L * 6   # top: length across the frame


for mode in modes:
    for o in objs:
        o.data.materials.clear()
        if mode == 'material': [o.data.materials.append(m) for m in orig[o.name]]
        else: o.data.materials.append(EVM if mode == 'evidence' else CLAY)
    for v, d in VIEWS.items():
        aim(d); scn.render.filepath = os.path.join(out, f'{mode}_{v}.png'); bpy.ops.render.render(write_still=True)
print('rendered', glb)
