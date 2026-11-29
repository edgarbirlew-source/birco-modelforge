# Quick look renders of a vehicle GLB (Blender Eevee, studio light, vertex colour shade multiplied in): six views + close-ups
# in one contact sheet. usage: python3 look.py in.glb out.jpg [--views=front34,side,...] [--size=640]
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector

A = sys.argv[1:]; GLB, OUT = A[0], A[1]
SZ = int(([a[7:] for a in A if a.startswith('--size=')] or ['560'])[0])
VIEWS = {
    'front34': (35, 12, 1.0), 'rear34': (145, 14, 1.0), 'side': (90, 2, 1.0), 'front': (0, 4, 1.0), 'rear': (180, 4, 1.0),
    'top': (90, 89, 1.0), 'front_close': (20, 8, 0.45), 'rear_close': (160, 10, 0.45), 'interior': (60, 28, 0.55),
    'side_low': (75, 2, 0.6), 'win_close': (72, 10, 0.32), 'fender_close': (48, 8, 0.32), 'thumb': (38, 10, 1.3), 'ref_l': (-32, 7, 0.62), 'ref_r': (42, 4, 0.62),
}
pick = ([a[8:] for a in A if a.startswith('--views=')] or ['front34,side,rear34,front,rear,top,front_close,rear_close'])[0].split(',')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
# only materials on meshes that carry a 'Color' layer: a missing layer reads as black and turned every base colour off
# (2026-11-29: red paint and bronze rims rendered as grey/black chrome in the look sheets the release reviewers saw)
AO_MATS = {s_.material for o in sc.objects if o.type == 'MESH' and 'Color' in o.data.color_attributes for s_ in o.material_slots}
for m in bpy.data.materials:          # multiply baked AO (vertex colour) into base colour
    if not m.use_nodes or m not in AO_MATS: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    if b.inputs['Base Color'].is_linked: continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(ca.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
for m in bpy.data.materials:          # see-through lamp lenses (glTF BLEND alpha): Cycles shows a faint alpha lens as a white disc,
    if not (m.use_nodes and m.name.startswith(('lamp_', 'light_'))): continue      # the Workbench shows the lamp inside; render them as clear glass
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b or not b.inputs['Alpha'].is_linked: continue
    fac = [n for n in nt.nodes if n.type == 'MATH']
    if not fac or fac[0].inputs[1].default_value >= 0.99: continue
    for l in list(nt.links):
        if l.to_socket == b.inputs['Alpha']: nt.links.remove(l)
    b.inputs['Alpha'].default_value = 1.0; b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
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
sc.view_settings.view_transform = ([a[7:] for a in A if a.startswith('--view=')] or ['Standard'])[0]
sc.view_settings.exposure = float(([a[11:] for a in A if a.startswith('--exposure=')] or ['0'])[0])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
from PIL import Image
tiles = []
for name in pick:
    if name.startswith('s:'):     # spot close-up  s:az:el:dist:u:y:z  (u metres back from the nose, y to the side, z up)
        az, el, dd, su, sy, sz = (float(x) for x in name[2:].split(':')); zoom = dd / (L * 1.25)
    else: az, el, zoom = VIEWS[name]
    # Blender frame of the import: glTF Y-up nose -Z becomes Blender +Y nose? check by bounds: use our frame (nose +Y in Blender)
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    tgt = c.copy()
    if name == 'front_close': tgt = np.array([c[0], hi[1] - 0.3, lo[2] + 0.7])
    if name == 'rear_close': tgt = np.array([c[0], lo[1] + 0.3, lo[2] + 0.7])
    if name == 'win_close': tgt = np.array([c[0] + (hi[0] - lo[0]) / 2, c[1] + 0.15, lo[2] + 0.95 * (hi[2] - lo[2])])
    if name == 'fender_close': tgt = np.array([c[0] + (hi[0] - lo[0]) / 2, hi[1] - 1.0, lo[2] + 0.45 * (hi[2] - lo[2])])
    if name.startswith('s:'): tgt = np.array([sy, hi[1] - su, sz])
    if name == 'interior': tgt = np.array([c[0], c[1] + 0.2, lo[2] + 1.0])
    dist = L * 1.25 * zoom
    if name in ('side', 'front', 'rear', 'top'): cam.data.type = 'ORTHO'; cam.data.ortho_scale = (hi[1] - lo[1]) * 1.08 if name in ('side', 'top') else (hi[0] - lo[0]) * 1.5
    else: cam.data.type = 'PERSP'
    cam.data.lens = 28 if name.startswith('ref') else 50                  # ref_*: a close, low, wide phone-photo camera
    if name.startswith('ref'): tgt = np.array([c[0], c[1] + 0.45, lo[2] + 0.55])
    cam.location = Vector(tgt + d * dist)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    f = OUT + f'.look_{name}.png'; sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    tiles.append(Image.open(f).convert('RGB')); os.remove(f)
cols = int(([a[7:] for a in A if a.startswith('--cols=')] or ['2'])[0]); rows = (len(tiles) + cols - 1) // cols; tw, th = tiles[0].size
sheet = Image.new('RGB', (tw * cols, th * rows), (255, 255, 255))
for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
sheet.save(OUT, quality=88)
print('SHEET', OUT, P.min(0).round(3).tolist(), P.max(0).round(3).tolist())
