# Look renders (heli close-up views h_*) based on the novelty look (copy of recon/cruiser/look.py): baked AO multiplied in only where the file has it (the game's
# catalog files have no vertex colour, so they render in their own material colours). usage: python3 look.py in.glb out.jpg [--views=..]
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector

A = sys.argv[1:]; GLB, OUT = A[0], A[1]
SZ = int(([a[7:] for a in A if a.startswith('--size=')] or ['560'])[0])
CLOSE = {   # heli close-ups: (az, el, dist, target x, y, z) in the import frame (nose +Y, metres)
    'h_front34': (35, 10, 9.0, 0, 3.0, 1.6), 'h_side': (90, 4, 10.5, 0, 0.5, 1.7), 'h_rear34': (140, 14, 11, 0, -1.5, 1.9),
    'h_nose': (25, 6, 4.2, 0, 5.2, 1.45), 'h_engine': (65, 32, 4.6, 0, 1.6, 2.5), 'h_tail': (105, 8, 4.4, 0, -5.8, 2.3),
    'h_cockpit': (55, 30, 4.0, 0, 3.8, 2.0), 'h_belly': (60, -12, 5.0, 0, 3.0, 0.9),
}
VIEWS = {
    'front34': (35, 12, 1.0), 'rear34': (145, 14, 1.0), 'side': (90, 2, 1.0), 'front': (0, 4, 1.0), 'rear': (180, 4, 1.0),
    'top': (90, 89, 1.0), 'front_close': (20, 8, 0.45), 'rear_close': (160, 10, 0.45), 'interior': (60, 28, 0.55),
    'side_low': (75, 2, 0.6),
}
pick = ([a[8:] for a in A if a.startswith('--views=')] or ['front34,side,rear34,front,rear,top,front_close,rear_close'])[0].split(',')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:          # multiply baked AO (vertex colour) into base colour
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    if b.inputs['Base Color'].is_linked: continue
    if not any(o.type == 'MESH' and o.data.color_attributes and m.name in [mm.name for mm in o.data.materials if mm] for o in bpy.data.objects): continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(ca.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
for o in list(sc.objects):
    for h in ([a[7:] for a in A if a.startswith('--hide=')] or [''])[0].split(','):
        if h and o.name.startswith(h): bpy.data.objects.remove(o); break
meshes = [o for o in sc.objects if o.type == 'MESH']
P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo)
# floor
bpy.ops.mesh.primitive_plane_add(size=40, location=(c[0], c[1], lo[2]))
fl = bpy.context.active_object; fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.55, 0.56, 0.58, 1); fl.data.materials.append(fm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; sky = w.node_tree.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
w.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.22
for rot, e in (((50, 0, 30), 1.6), ((60, 0, 200), 0.6)):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; lo_ = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo_)
    lo_.rotation_euler = [math.radians(a) for a in rot]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(([a[10:] for a in A if a.startswith('--samples=')] or ['24'])[0])
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x = SZ; sc.render.resolution_y = int(SZ * 0.62); sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
from PIL import Image
tiles = []
for name in pick:
    if name in CLOSE:
        az, el, dd, tx, ty, tz = CLOSE[name]; a, e = math.radians(az), math.radians(el)
        d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); tgt = np.array([tx, ty, tz]); cam.data.type = 'PERSP'
        cam.location = Vector(tgt + d * dd); cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        import tempfile; f = os.path.join(tempfile.mkdtemp(), f'look_{name}.png'); sc.render.filepath = f
        bpy.ops.render.render(write_still=True); tiles.append(Image.open(f).convert('RGB')); continue
    az, el, zoom = VIEWS[name]
    # Blender frame of the import: glTF Y-up nose -Z becomes Blender +Y nose? check by bounds: use our frame (nose +Y in Blender)
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    tgt = c.copy()
    if name == 'front_close': tgt = np.array([c[0], hi[1] - 0.3, lo[2] + 0.7])
    if name == 'rear_close': tgt = np.array([c[0], lo[1] + 0.3, lo[2] + 0.7])
    if name == 'interior': tgt = np.array([c[0], c[1] + 0.2, lo[2] + 1.0])
    dist = L * 1.25 * zoom
    if name in ('side', 'front', 'rear', 'top'): cam.data.type = 'ORTHO'; cam.data.ortho_scale = (hi[1] - lo[1]) * 1.08 if name in ('side', 'top') else (hi[0] - lo[0]) * 1.5
    else: cam.data.type = 'PERSP'
    cam.location = Vector(tgt + d * dist)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    import tempfile; f = os.path.join(tempfile.mkdtemp(), f'look_{name}.png'); sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    tiles.append(Image.open(f).convert('RGB'))
cols = 2; rows = (len(tiles) + 1) // 2; tw, th = tiles[0].size
sheet = Image.new('RGB', (tw * cols, th * rows), (255, 255, 255))
for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
sheet.save(OUT, quality=88)
print('SHEET', OUT, P.min(0).round(3).tolist(), P.max(0).round(3).tolist())
