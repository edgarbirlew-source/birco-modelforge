"""Standard review set for a parts GLB: front, rear, driver side, passenger side, top, front and rear three-quarter,
each as clay (geometry only, no colour, no texture) and as material render; plus an exploded component view.
Writes one PNG per view and a labelled contact sheet. Geometry is reviewed on the clay sheet.
usage: python recon/render_views.py model.glb out_dir [label]
Axes: glTF Y up, truck front toward -Z, passenger side +X (Blender: front -Y... converted by the importer to Z up, front +Y).
"""
import bpy, sys, os, math, colorsys, mathutils
glb, out = sys.argv[1], sys.argv[2]; label = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(glb)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene
objs = [o for o in scn.objects if o.type == 'MESH']
for o in objs:
    for p in o.data.polygons: p.use_smooth = True
orig_mats = {o.name: [m for m in o.data.materials] for o in objs}
clay = bpy.data.materials.new('clay'); clay.use_nodes = True
b = clay.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.62, 0.62, 0.6, 1); b.inputs['Roughness'].default_value = 0.55
# bounds (Blender coords: x = passenger side, y = -glTF z = toward the front, z up)
import numpy as np
V = np.array([o.matrix_world @ v.co for o in objs for v in list(o.data.vertices)[::20]])
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; L = float((hi - lo).max())
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam
cd.type = 'ORTHO'
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.82, 0.85, 1)
for rot, e in (((0.9, 0.2, 0.6), 3.0), ((1.2, 0, -2.2), 1.2), ((0.3, 0, 3.0), 0.8)):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; lo_ = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo_); lo_.rotation_euler = rot
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 720, 420; scn.render.film_transparent = False
VIEWS = {  # name: (direction from centre to camera in Blender coords, ortho scale factor)
    'front': ((0, 1, 0.02), 0.8), 'rear': ((0, -1, 0.02), 0.8), 'driver_side': ((-1, 0, 0.02), 1.02), 'passenger_side': ((1, 0, 0.02), 1.02),
    'top': ((0, 0, 1), 1.02), 'front_threequarter': ((0.75, 0.9, 0.35), 0.95), 'rear_threequarter': ((0.75, -0.9, 0.35), 0.95)}


def aim(d, scale):
    d = mathutils.Vector(d).normalized(); cam.location = mathutils.Vector(ctr) + d * L * 2
    cam.rotation_euler = (0, 0, math.pi / 2) if abs(d.z) > 0.99 else (-d).to_track_quat('-Z', 'Y').to_euler(); cd.ortho_scale = L * scale; cd.clip_end = L * 6


def shot(name):
    scn.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)


def set_mats(mode):
    for i, o in enumerate(sorted(objs, key=lambda o: o.name)):
        o.data.materials.clear()
        if mode == 'clay': o.data.materials.append(clay)
        elif mode == 'material':
            for m in orig_mats[o.name]: o.data.materials.append(m)
        else:
            h = (i * 0.61803) % 1.0; r, g, bb = colorsys.hsv_to_rgb(h, 0.5, 0.85)
            m = bpy.data.materials.new(o.name + '_seg'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (r, g, bb, 1)
            o.data.materials.append(m)


for mode in ('clay', 'material'):
    set_mats(mode)
    for v, (d, s) in VIEWS.items(): aim(d, s); shot(f'{mode}_{v}')
# exploded: each component pushed away from the centre along its own offset, wheels sideways
set_mats('parts')
for o in objs:
    c = sum((o.matrix_world @ v.co for v in o.data.vertices), mathutils.Vector()) / max(1, len(o.data.vertices))
    off = c - mathutils.Vector(ctr); off.z = max(off.z, 0) * 0.6
    o.location += off * 0.45
aim((0.75, 0.9, 0.45), 1.25); shot('exploded_front_threequarter')

from PIL import Image, ImageDraw
names = [f'clay_{v}' for v in VIEWS] + [f'material_{v}' for v in VIEWS] + ['exploded_front_threequarter']
tiles = [Image.open(os.path.join(out, n + '.png')).convert('RGB') for n in names]
cols = 4; tw, th = 360, 210; rows = math.ceil(len(tiles) / cols)
sheet = Image.new('RGB', (cols * tw, rows * th + 30), (255, 255, 255)); dr = ImageDraw.Draw(sheet)
dr.text((8, 8), label, fill=(0, 0, 0))
for i, (n, t) in enumerate(zip(names, tiles)):
    x, y = (i % cols) * tw, 30 + (i // cols) * th; sheet.paste(t.resize((tw, th)), (x, y)); dr.text((x + 6, y + 4), n.replace('_', ' '), fill=(20, 20, 20))
sheet.save(os.path.join(out, 'review_sheet.jpg'), quality=88)
print('SHEET', os.path.join(out, 'review_sheet.jpg'))
