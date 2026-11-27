# Review renders of a vehicle GLB (Cycles CPU): front 3/4, rear 3/4, left, right, front, rear, top, low front.
# usage: python3 render.py model.glb out_dir [size] [--paint=r,g,b]  -> out_dir/<view>.png + out_dir/sheet.jpg
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
A = sys.argv[1:]; glb, out = A[0], A[1]; size = int(A[2]) if len(A) > 2 and A[2].isdigit() else 640
views_only = [a[8:].split(',') for a in A if a.startswith('--views=')]
_t = [a[9:].split(',') for a in A if a.startswith('--target=')]     # --target=x,y,z,dist (Blender frame after import: nose +Y)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene
objs = [o for o in scn.objects if o.type == 'MESH']
V = np.array([o.matrix_world @ v.co for o in objs for v in o.data.vertices])
lo, hi = V.min(0), V.max(0); ctr = Vector(((lo + hi) / 2).tolist()); L = float(np.linalg.norm(hi - lo))
# ground + world
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, float(lo[2])))
g = bpy.context.object; gm = bpy.data.materials.new('ground'); gm.use_nodes = True
gb = gm.node_tree.nodes['Principled BSDF']; gb.inputs['Base Color'].default_value = (0.42, 0.43, 0.45, 1); gb.inputs['Roughness'].default_value = 0.8
g.data.materials.append(gm)
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.62, 0.66, 0.72, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
for rot, e in (((0.75, 0.15, 0.7), 3.2), ((1.1, 0, -2.3), 1.0)):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; ld.angle = 0.2
    lo_ = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo_); lo_.rotation_euler = rot
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam
cd.lens = 70
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 40; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = size, int(size * 0.68)
scn.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in scn.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
# Blender after import: glTF -Z (nose) -> +Y
VIEWS = {'front34': (35, 18), 'rear34': (215, 20), 'left': (90 + 180, 4), 'right': (90, 4), 'front': (0, 6), 'rear': (180, 6),
         'top': (0, 89), 'low_front34': (-35, 6)}
done = []
for nm, (az, el) in VIEWS.items():
    if views_only and nm not in views_only[0]: continue
    a, e = math.radians(az), math.radians(el)
    d = L * (2.6 if el > 80 else 2.2)
    if _t: ctr = Vector(tuple(float(v) for v in _t[0][:3])); d = float(_t[0][3])
    # az 0 = looking from the front (+Y); 90 = from the right (+X)
    pos = ctr + Vector((math.sin(a) * math.cos(e) * d, math.cos(a) * math.cos(e) * d, math.sin(e) * d))
    cam.location = pos
    cam.rotation_euler = (ctr - pos).to_track_quat('-Z', 'Y').to_euler()
    if el > 80: cam.rotation_euler = (0, 0, math.pi / 2)
    scn.render.filepath = os.path.join(out, nm + '.png'); bpy.ops.render.render(write_still=True); done.append(nm)
from PIL import Image, ImageDraw
ims = [Image.open(os.path.join(out, n + '.png')).convert('RGB') for n in done]
cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
W_, H_ = ims[0].size; sheet = Image.new('RGB', (W_ * cols, H_ * rows), (255, 255, 255))
for i, (im, n) in enumerate(zip(ims, done)):
    ImageDraw.Draw(im).text((8, 6), n, fill=(20, 20, 20)); sheet.paste(im, ((i % cols) * W_, (i // cols) * H_))
sheet.save(os.path.join(out, 'sheet.jpg'), quality=88)
