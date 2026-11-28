# Look renders for creatures (Cycles): vertex colour drives the base colour of every material.
# usage: python3 look.py in.glb out.jpg [--views=side,front34,...] [--size=640] [--samples=24]
import sys, os, math, tempfile
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

A = sys.argv[1:]; GLB, OUT = A[0], A[1]
opt = lambda k, d: ([a[len(k) + 3:] for a in A if a.startswith('--' + k + '=')] or [d])[0]
SZ = int(opt('size', '640'))
VIEWS = {  # azimuth (0 = in front of the nose), elevation, zoom, target (fraction of the bounding box: x, y(len, 0=nose), z(height))
    'front34': (38, 12, 1.0, None), 'rear34': (142, 16, 1.0, None), 'side': (90, 3, 1.0, None), 'front': (0, 5, 1.0, None),
    'top': (90, 88, 1.0, None), 'head': (40, 10, .32, 'head'), 'head_side': (90, 4, .3, 'head'), 'feet': (60, 8, .35, 'feet'),
    'low': (20, -2, .8, None),
}
pick = opt('views', 'side,front34,rear34,head').split(',')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b or b.inputs['Base Color'].is_linked: continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    if m.name == 'eye':
        b.inputs['Coat Weight'].default_value = 1.0
meshes = [o for o in sc.objects if o.type == 'MESH']
P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo)
head = None
for o in meshes:
    if o.name.startswith('head'):
        Q = np.array([o.matrix_world @ v.co for v in o.data.vertices]); head = (Q.min(0) + Q.max(0)) / 2; hl = np.linalg.norm(Q.max(0) - Q.min(0))
bpy.ops.mesh.primitive_plane_add(size=L * 6, location=(c[0], c[1], lo[2]))
fl = bpy.context.active_object; fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.42, 0.40, 0.34, 1); fl.data.materials.append(fm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.55, 0.65, 0.8, 1); bg.inputs['Strength'].default_value = 0.55
for rot, e in (((48, 0, 35), 2.2), ((65, 0, 215), 0.5)):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; ld.angle = math.radians(3); o = bpy.data.objects.new('sun', ld); sc.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt('samples', '24'))
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x = SZ; sc.render.resolution_y = int(SZ * 0.62)
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
tiles = []
for name in pick:
    az, el, zoom, tg = VIEWS[name]
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    tgt = c.copy()
    if tg == 'head' and head is not None: tgt = head; dist = hl * 2.6 / max(zoom, .01) * zoom * 1.0
    else: dist = L * 1.15 * zoom
    if tg == 'feet': tgt = np.array([c[0], c[1], lo[2] + (hi[2] - lo[2]) * .12])
    if name in ('side', 'top', 'front'):
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(hi[1] - lo[1], (hi[2] - lo[2]) * 1.7) * 1.06 if name != 'front' else max(hi[0] - lo[0], hi[2] - lo[2]) * 1.9
    else: cam.data.type = 'PERSP'
    cam.location = Vector(tgt + d * dist)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    f = os.path.join(tempfile.mkdtemp(), f'look_{name}.png'); sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    tiles.append(Image.open(f).convert('RGB'))
cols = 2 if len(tiles) > 1 else 1; rows = (len(tiles) + cols - 1) // cols; tw, th = tiles[0].size
sheet = Image.new('RGB', (tw * cols, th * rows), (255, 255, 255))
for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
sheet.save(OUT, quality=88)
print('SHEET', OUT, lo.round(2).tolist(), hi.round(2).tolist())
