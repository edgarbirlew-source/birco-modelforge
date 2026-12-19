# Look renders for a plant kit GLB (Cycles): atlas texture x vertex colour, soft sun + sky, ground plane.
# usage: python plant_look.py kit.glb out_dir [--lod=0] [--size=640] [--samples=24] [--views=34,close,top,side] [--only=a,b]
# Writes <variant>_<view>.png per variant and sheet_<view>.jpg. 'close' frames the upper part at ~3x zoom.
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

A = sys.argv[1:]; GLB, OUT = A[0], A[1]
opt = lambda k, d: ([a[len(k) + 3:] for a in A if a.startswith('--' + k + '=')] or [d])[0]
LOD, SZ, SAMP = int(opt('lod', '0')), int(opt('size', '640')), int(opt('samples', '24'))
VIEWS = opt('views', '34,close').split(','); ONLY = [x for x in opt('only', '').split(',') if x]
GROUND = opt('ground', '0.30,0.27,0.20')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    nt.links.new(ca.outputs['Color'], mul.inputs['A'])
    if tex: nt.links.new(tex[0].outputs['Color'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    if m.name.startswith('leaf'):   # thin leaves pass some light (real foliage glows when backlit)
        try:
            b.inputs['Subsurface Weight'].default_value = 0.0
            b.inputs['Transmission Weight'].default_value = 0.0
            b.inputs['Sheen Weight'].default_value = 0.0
        except Exception: pass
meshes = [o for o in sc.objects if o.type == 'MESH']
groups = {}
for o in meshes:
    n = o.name.split('.')[0]
    if f'__lod{LOD}__' in n:
        vid = n.split('__lod')[0]
        if not ONLY or vid in ONLY: groups.setdefault(vid, []).append(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.62, 0.74, 0.92, 1); bg.inputs['Strength'].default_value = 0.75
for rot, e in (((48, 0, 35), 3.2), ((70, 0, 210), 0.5)):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; ld.angle = math.radians(2.5); o = bpy.data.objects.new('sun', ld); sc.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x = SZ; sc.render.resolution_y = SZ
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = [float(x) for x in GROUND.split(',')] + [1]
fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
tiles = {v: [] for v in VIEWS}
for vid, objs in groups.items():
    for o in meshes: o.hide_render = o not in objs
    P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
    lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo)
    bpy.ops.mesh.primitive_plane_add(size=L * 10, location=(c[0], c[1], lo[2] - 0.002)); fl = bpy.context.active_object; fl.data.materials.append(fm)
    for view in VIEWS:
        az, el, zoom, tgt = 35, 16, 1.2, c.copy()
        if view == 'close': az, el, zoom = 25, 22, .45; tgt = c + np.array([0, 0, (hi[2] - lo[2]) * .22])
        if view == 'top': az, el, zoom = 10, 75, 1.15
        if view == 'side': az, el, zoom = 90, 4, 1.15
        if view == 'low': az, el, zoom = 200, 6, 1.1
        a, e = math.radians(az), math.radians(el)
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        cam.location = Vector(tgt + d * L * zoom)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        f = os.path.join(OUT, f'{vid}_{view}.png'); sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        im = Image.open(f).convert('RGB'); ImageDraw.Draw(im).text((8, 6), f'{vid} {view}', fill=(15, 15, 15)); tiles[view].append(im)
    bpy.data.objects.remove(fl)
for view, ts in tiles.items():
    if not ts: continue
    cols = min(4, len(ts)); rows = (len(ts) + cols - 1) // cols
    sheet = Image.new('RGB', (SZ * cols, SZ * rows), (255, 255, 255))
    for i, t in enumerate(ts): sheet.paste(t, ((i % cols) * SZ, (i // cols) * SZ))
    sheet.save(os.path.join(OUT, f'sheet_{view}.jpg'), quality=88); print('SHEET', os.path.join(OUT, f'sheet_{view}.jpg'), len(ts))
