# zebra close-ups: python3 zclose.py model.glb out.jpg
import sys, math, os, bpy
from mathutils import Vector
sys.argv = [sys.argv[0]] + sys.argv[1:]
IN, OUT = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'CYCLES'
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 6; sc.cycles.use_denoising = False
def zebra():
    m = bpy.data.materials.new('zebra'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 30.0
    si = N.new('ShaderNodeMath'); si.operation = 'SINE'; gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0
    em = N.new('ShaderNodeEmission'); out = N.new('ShaderNodeOutputMaterial')
    L.new(tc.outputs['Reflection'], sx.inputs[0]); L.new(sx.outputs['Z'], mu.inputs[0]); L.new(mu.outputs[0], si.inputs[0]); L.new(si.outputs[0], gt.inputs[0])
    L.new(gt.outputs[0], em.inputs['Color']); L.new(em.outputs[0], out.inputs[0]); return m
Z = zebra(); g = bpy.data.materials.new('g'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.4, 0.15, 0.15, 1)
for o in sc.objects:
    if o.type != 'MESH': continue
    m = Z if (o.name.startswith('body_shell') or o.name.startswith('glass') or o.name.startswith('hood_scoop')) else g
    o.data.materials.clear(); o.data.materials.append(m)
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.9, 0.92, 1)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 50
V = {'side_door': ((5.5, -0.3, 1.25), (0, -0.3, 0.85)), 'rear34': ((3.6, -4.6, 2.0), (0.3, -1.2, 0.9)), 'front34': ((3.6, 4.6, 1.8), (0.3, 1.0, 0.8)),
     'glass_side': ((3.2, 0.2, 1.6), (0.6, -0.4, 1.05))}
from PIL import Image
tiles = []
sc.render.resolution_x = 900; sc.render.resolution_y = 560
for k, (p, t) in V.items():
    co.location = p; d = Vector(t) - Vector(p); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    f = f'/tmp/_z_{k}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); tiles.append(Image.open(f).convert('RGB'))
S = Image.new('RGB', (1800, 1120)); [S.paste(t, ((i % 2) * 900, (i // 2) * 560)) for i, t in enumerate(tiles)]; S.save(OUT, quality=88)
