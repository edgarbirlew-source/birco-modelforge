# Look renders for a landscape kit GLB (Blender Cycles): one tile per variant, plus contact sheets of up to 12 tiles.
# usage: python3 look.py kit.glb out_dir [--lod=0] [--size=480] [--samples=24] [--az=35] [--el=28] [--zoom=1.0] [--only=regex] [--cols=4] [--frame=0]
# Vertex colours are wired into the base colour (multiplied with any texture). Animated water is posed at --frame.
import sys, os, math, re
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

A = sys.argv[1:]; GLB, OUT = A[0], A[1]
opt = lambda k, d: ([a[len(k) + 3:] for a in A if a.startswith('--' + k + '=')] or [d])[0]
LOD, SZ, AZ, EL, ZOOM = int(opt('lod', '0')), int(opt('size', '480')), float(opt('az', '35')), float(opt('el', '28')), float(opt('zoom', '1.0'))
ONLY = opt('only', ''); COLS = int(opt('cols', '4')); FRAME = int(opt('frame', '0'))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    if b.inputs['Base Color'].is_linked:
        src = b.inputs['Base Color'].links[0].from_socket
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        nt.links.new(src, mul.inputs[6]); nt.links.new(ca.outputs['Color'], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
sc.frame_set(FRAME)
meshes = [o for o in sc.objects if o.type == 'MESH']
groups = {}
for o in meshes:
    n = o.name.split('.')[0]
    if f'__lod{LOD}__' in n:
        vid = n.split('__lod')[0]
        if ONLY and not re.search(ONLY, vid): continue
        groups.setdefault(vid, []).append(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.62, 0.72, 0.88, 1); bg.inputs['Strength'].default_value = 0.7
for rot, e in (((48, 0, 30), 3.0), ((65, 0, 215), 0.5)):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; ld.angle = math.radians(2.5); o = bpy.data.objects.new('sun', ld); sc.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt('samples', '24'))
sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x = SZ; sc.render.resolution_y = SZ
sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.30, 0.34, 0.24, 1)
floor_on = opt('floor', '1') == '1'
tiles = []
for vid, objs in sorted(groups.items(), key=lambda kv: kv[0]):
    for o in meshes: o.hide_render = o not in objs
    dg = bpy.context.evaluated_depsgraph_get()
    P = np.vstack([np.array([o.matrix_world @ v.co for v in o.evaluated_get(dg).data.vertices]) for o in objs])
    lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo)
    fl = None
    if floor_on:
        bpy.ops.mesh.primitive_plane_add(size=L * 10, location=(c[0], c[1], lo[2] + 0.002)); fl = bpy.context.active_object; fl.data.materials.append(fm)
    a, e = math.radians(AZ), math.radians(EL)
    d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    cam.location = Vector(c + d * L * 1.1 / ZOOM)
    cam.rotation_euler = (Vector(c) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    f = os.path.join(OUT, f'{vid}_lod{LOD}.png'); sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    if fl: bpy.data.objects.remove(fl)
    im = Image.open(f).convert('RGB'); dr = ImageDraw.Draw(im); dr.rectangle((0, 0, 8 + 7 * len(vid), 20), fill=(255, 255, 255)); dr.text((6, 5), vid, fill=(20, 20, 20)); tiles.append(im)
    im.save(f)
per = COLS * 3
for s in range(0, len(tiles), per):
    chunk = tiles[s:s + per]; rows = (len(chunk) + COLS - 1) // COLS
    sheet = Image.new('RGB', (SZ * COLS, SZ * rows), (255, 255, 255))
    for i, t in enumerate(chunk): sheet.paste(t, ((i % COLS) * SZ, (i // COLS) * SZ))
    p = os.path.join(OUT, f'sheet_lod{LOD}_{s // per + 1}.jpg'); sheet.save(p, quality=88); print('SHEET', p, len(chunk))
