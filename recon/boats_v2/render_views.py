# Studio renders of a vehicle GLB for review: front 3/4, rear 3/4, side (orthographic) and top (orthographic).
# usage: python3 render_views.py model.glb outprefix [samples]
# Front is found from the 'bumper_F' node when there is one (glTF nose -Z imports as Blender +Y).
import bpy, sys, math, os
from mathutils import Vector
GLB, PRE = sys.argv[1], sys.argv[2]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 32
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1000, 620; scn.view_settings.view_transform = 'AgX'
try: scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
mn = Vector((1e9,) * 3); mx = -mn
for o in bpy.data.objects:
    if o.type == 'MESH':
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
ctr = (mn + mx) / 2; size = mx - mn; Lg = max(size.x, size.y)
fy = 1
for o in bpy.data.objects:
    if o.name.startswith('bumper_F'): fy = 1 if (o.matrix_world @ Vector(o.bound_box[0])).y > ctr.y else -1
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'HOSEK_WILKIE'
except Exception: pass
bg = nt.nodes['Background']; bg.inputs[1].default_value = 0.35; nt.links.new(sky.outputs[0], bg.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=80, location=(ctr.x, ctr.y, mn.z)); fl = bpy.context.active_object; m = bpy.data.materials.new('floor'); m.use_nodes = True
pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (0.42, 0.43, 0.45, 1); pb.inputs['Roughness'].default_value = 0.45; fl.data.materials.append(m)
for loc, en, sz in (((5, -5, 7), 1400, 7), ((-6, 5, 6), 700, 7), ((0, 0, 9), 900, 9), ((0, 9 * fy, 2), 300, 5)):
    Lt = bpy.data.lights.new('a', 'AREA'); Lt.energy = en; Lt.size = sz; o = bpy.data.objects.new('a', Lt); scn.collection.objects.link(o); o.location = Vector(loc) + ctr
    o.rotation_euler = (ctr - o.location).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam
def shot(name, loc, ortho=None, lens=50, tgt=None):
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: cam.data.ortho_scale = ortho
    cam.data.lens = lens; cam.location = loc; t = tgt if tgt is not None else Vector((ctr.x, ctr.y, mn.z + size.z * 0.42))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = f'{PRE}_{name}.png'; bpy.ops.render.render(write_still=True)
d = Lg * 1.55
shot('front34', ctr + Vector((0.78 * d, 0.95 * d * fy, 0.42 * d)), lens=55)
shot('rear34', ctr + Vector((-0.78 * d, -0.95 * d * fy, 0.42 * d)), lens=55)
shot('side', ctr + Vector((-12, 0, size.z * 0.0)) + Vector((0, 0, 0)), ortho=Lg * 1.12, tgt=Vector((ctr.x, ctr.y, mn.z + size.z * 0.5)))
cam.data.type = 'ORTHO'; cam.data.ortho_scale = Lg * 1.12; cam.location = ctr + Vector((0, 0, 12)); cam.rotation_euler = (0, 0, math.pi / 2 if fy > 0 else -math.pi / 2)
scn.render.filepath = f'{PRE}_top.png'; bpy.ops.render.render(write_still=True)
print('VIEWS', PRE, 'size', [round(v, 3) for v in size])
