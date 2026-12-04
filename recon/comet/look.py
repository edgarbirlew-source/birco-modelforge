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
    'side_low': (75, 2, 0.6), 'thumb': (38, 10, 1.3), 'ref_l': (-32, 7, 0.62), 'ref_r': (42, 4, 0.62), 'deck_l': (248, 15, 0.40),
    # v3.4 (Edgar 2026-11-29): close-ups of the four lower glass corners (windshield left/right, back glass left/right)
    'ws_l': (-50, 22, 0.13), 'ws_r': (50, 22, 0.13), 'bl_l': (-130, 24, 0.13), 'bl_r': (130, 24, 0.13),
    'ws_rz': (50, 22, 0.06), 'ws_r2': (60, 30, 0.09), 'bl_r2': (120, 30, 0.09), 'ws_l2': (-60, 30, 0.09), 'bl_l2': (-120, 30, 0.09), 'ws_lz': (-50, 22, 0.06), 'bl_rz': (130, 24, 0.06), 'bl_lz': (-130, 24, 0.06), 'deck_r': (150, 35, 0.22), 'lid_r': (140, 45, 0.12), 'lid_l': (-140, 45, 0.12), 'lidc_r': (135, 35, 0.22), 'lidc_l': (-135, 35, 0.22), 'nose_close': (0, 6, 0.30), 'tail_close': (180, 8, 0.30),
}
GLASS_CORNERS = {'lid_r': (1, 'b'), 'lid_l': (-1, 'b'), 'ws_rz': (1, 'f'), 'ws_r2': (1, 'f'), 'bl_r2': (1, 'b'), 'ws_l2': (-1, 'f'), 'bl_l2': (-1, 'b'), 'ws_lz': (-1, 'f'), 'bl_rz': (1, 'b'), 'bl_lz': (-1, 'b'), 'ws_l': (-1, 'f'), 'ws_r': (1, 'f'), 'bl_l': (-1, 'b'), 'bl_r': (1, 'b')}
pick = ([a[8:] for a in A if a.startswith('--views=')] or ['front34,side,rear34,front,rear,top,front_close,rear_close'])[0].split(',')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
_pa = [a[8:] for a in A if a.startswith('--paint=')]
if _pa:                                # repaint the body colour for colour-option sheets (linear RGB, as in the glTF)
    for m in bpy.data.materials:
        if m.use_nodes and m.name.startswith('paint_body') and m.node_tree.nodes.get('Principled BSDF'):
            col = [float(v) for v in _pa[0].split(',')] + [1.0]
            m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = col
            for n in m.node_tree.nodes:                 # glTF import: base colour factor x vertex colour in a MIX node
                if n.type == 'MIX':
                    for i_ in n.inputs:
                        if i_.type == 'RGBA' and not i_.is_linked: i_.default_value = col
for m in bpy.data.materials:          # multiply baked AO (vertex colour) into base colour
    if not m.use_nodes: continue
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
_g0 = [o for o in sc.objects if o.type == 'MESH' and o.name == 'glass']
GLASS_V = np.array([_g0[0].matrix_world @ v.co for v in _g0[0].data.vertices]) if _g0 else None   # before --hide
for o in list(sc.objects):
    for h in ([a[7:] for a in A if a.startswith('--hide=')] or [''])[0].split(','):
        if h and o.name.startswith(h): bpy.data.objects.remove(o); break
if '--clay' in A:                      # clay: one matte grey for everything but glass and lenses, to judge the shape alone
    clay = bpy.data.materials.new('clay'); clay.use_nodes = True
    cb = clay.node_tree.nodes['Principled BSDF']; cb.inputs['Base Color'].default_value = (0.16, 0.16, 0.155, 1); cb.inputs['Roughness'].default_value = 0.65
    for o in sc.objects:
        if o.type != 'MESH': continue
        for i, ms in enumerate(o.material_slots):
            if ms.material and ms.material.name.startswith(('glass', 'lamp_', 'light_', 'mirror_glass')): continue
            ms.material = clay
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
if '--zebra' in A:                     # v3.5: zebra test - mirror paint under a striped sky shows every shading kink, like the phone viewer
    wn = w.node_tree; tc = wn.nodes.new('ShaderNodeTexCoord'); wv = wn.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 6; wv.inputs['Distortion'].default_value = 0
    wn.links.new(tc.outputs['Generated'], wv.inputs['Vector']); wn.links.new(wv.outputs['Fac'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    for o in sc.objects:
        for ms in getattr(o, 'material_slots', []):
            m = ms.material
            if m and m.name.startswith(('paint_body', 'clay')) and m.node_tree.nodes.get('Principled BSDF'):
                pb = m.node_tree.nodes['Principled BSDF']
                for l in list(m.node_tree.links):
                    if l.to_socket == pb.inputs['Base Color']: m.node_tree.links.remove(l)
                pb.inputs['Base Color'].default_value = (0.6, 0.6, 0.6, 1); pb.inputs['Metallic'].default_value = 1.0; pb.inputs['Roughness'].default_value = 0.02
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
from PIL import Image
tiles = []
for name in pick:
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
    cam.data.lens = 28 if name.startswith('ref') else 50                  # ref_*: a close, low, wide phone-photo camera
    if name == 'deck_l': tgt = np.array([c[0] - 0.3, lo[1] + 0.9, lo[2] + 0.75])
    if name in GLASS_CORNERS:            # corner of the glass object's lower edge at that end
        G = GLASS_V if GLASS_V is not None else P
        sx, end = GLASS_CORNERS[name]
        G = G[(G[:, 1] > c[1]) if end == 'f' else (G[:, 1] < c[1])]
        G = G[G[:, 2] < G[:, 2].min() + 0.06]
        k = np.argmax(G[:, 0] * sx); tgt = G[k].copy()
        a, e = math.radians(az), math.radians(el); d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    if name.startswith('lid_'): tgt[1] -= 0.10                     # trunk lid front corner, just behind the back glass
    if name.startswith('lidc_'):                                     # trunk lid rear corner by the quarter
        sx = 1 if name.endswith('_r') else -1; Q = P[(np.abs(P[:, 0] - sx * 0.6) < 0.03) & (np.abs(P[:, 1] - lo[1] - 0.3) < 0.05)]
        tgt = np.array([sx * 0.6, lo[1] + 0.3, Q[:, 2].max() if len(Q) else lo[2] + 0.85])
        a, e = math.radians(az), math.radians(el); d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    if name == 'nose_close': tgt = np.array([c[0], hi[1], lo[2] + 0.55])
    if name == 'tail_close': tgt = np.array([c[0], lo[1], lo[2] + 0.65])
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
