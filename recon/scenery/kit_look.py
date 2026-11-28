# Look renders for a scenery kit GLB (Cycles, vertex colours): one 3/4 tile per variant at one LOD, plus a contact sheet.
# usage: python3 kit_look.py kit.glb out_dir [--lod=0] [--size=520] [--samples=20] [--az=35] [--el=14]
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

A = sys.argv[1:]; GLB, OUT = A[0], A[1]
opt = lambda k, d: ([a[len(k) + 3:] for a in A if a.startswith('--' + k + '=')] or [d])[0]
LOD, SZ, AZ, EL = int(opt('lod', '0')), int(opt('size', '520')), float(opt('az', '35')), float(opt('el', '14'))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b or b.inputs['Base Color'].is_linked: continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
meshes = [o for o in sc.objects if o.type == 'MESH']
groups = {}
for o in meshes:
    n = o.name.split('.')[0]
    if f'__lod{LOD}__' in n: groups.setdefault(n.split('__lod')[0], []).append(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.6, 0.7, 0.85, 1); bg.inputs['Strength'].default_value = 0.6
for rot, e in (((50, 0, 30), 2.4), ((65, 0, 215), 0.5)):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; ld.angle = math.radians(3); o = bpy.data.objects.new('sun', ld); sc.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt('samples', '20'))
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x = SZ; sc.render.resolution_y = SZ
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.36, 0.42, 0.26, 1)
tiles = []
for vid, objs in groups.items():
    for o in meshes: o.hide_render = o not in objs
    P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
    lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo)
    bpy.ops.mesh.primitive_plane_add(size=L * 8, location=(c[0], c[1], lo[2])); fl = bpy.context.active_object; fl.data.materials.append(fm)
    a, e = math.radians(AZ), math.radians(EL)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    cam.location = Vector(c + d * L * 1.15)
    cam.rotation_euler = (Vector(c) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    f = os.path.join(OUT, f'{vid}_lod{LOD}.png'); sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(fl)
    im = Image.open(f).convert('RGB'); ImageDraw.Draw(im).text((8, 6), f'{vid}  lod{LOD}', fill=(20, 20, 20)); tiles.append(im)
cols = 4; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (SZ * cols, SZ * rows), (255, 255, 255))
for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * SZ, (i // cols) * SZ))
sheet.save(os.path.join(OUT, f'sheet_lod{LOD}.jpg'), quality=88)
print('SHEET', os.path.join(OUT, f'sheet_lod{LOD}.jpg'), len(tiles))
