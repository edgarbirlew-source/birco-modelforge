"""Zebra (reflection-line) test render of the windshield: the glass reflects an environment of parallel stripes, so a
smooth surface shows smooth, evenly bending stripes and any kink, fold or facet breaks or jumps them. Everything else
is drawn flat dark grey. Blender Cycles, reflection vector per pixel from the exported (shading) normals.

usage: blender python zebra_render.py -- GLB OUT_PREFIX [PART=windshield_glass]
writes OUT_PREFIX_<view>.png (windshield: front, 34L; hood_0: 34L, front, side)
"""
import sys, bpy, mathutils

a = sys.argv[sys.argv.index('--') + 1:]
glb, out = a[0], a[1]; part = a[2] if len(a) > 2 else 'windshield_glass'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 16; scn.cycles.use_denoising = False; scn.cycles.device = 'CPU'
scn.render.resolution_x, scn.render.resolution_y = 1400, 900
scn.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.9, 0.9, 1); scn.world = w


def emission(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(e.outputs[0], o.inputs[0])
    build(nt, e); return m


def grey(nt, e):
    e.inputs[0].default_value = (0.08, 0.08, 0.09, 1)


def zebra(nt, e):
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Reflection'], sp.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 40.0; nt.links.new(sp.outputs['Z'], mul.inputs[0])
    sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'; nt.links.new(mul.outputs[0], sn.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0; nt.links.new(sn.outputs[0], gt.inputs[0])
    nt.links.new(gt.outputs[0], e.inputs['Strength']); e.inputs[0].default_value = (1, 1, 1, 1)


G = emission('flat_grey', grey); Z = emission('zebra', zebra)
found = False
for o in scn.objects:
    if o.type != 'MESH': continue
    on = o.name.startswith(tuple(part.split(',')))            # PART may be a comma list of name prefixes
    mat = Z if on else G
    if on: found = True
    o.data.materials.clear(); o.data.materials.append(mat)
    for pl in o.data.polygons: pl.material_index = 0
print('ZEBRA_PART_FOUND', found)
cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); scn.collection.objects.link(co); scn.camera = co; cd.lens = 35
rb = lambda p: mathutils.Vector((p[0], -p[2], p[1]))    # record (x, y up, z rear) -> Blender
VIEWS = {'windshield_glass': (('front', (0.0, 1.75, -2.2), (0.0, 1.22, 0.8)), ('34L', (-2.0, 1.9, -1.0), (-0.35, 1.22, 0.85))),
         'hood_0': (('34L', (-2.0, 1.9, -2.4), (-0.1, 0.95, -0.2)), ('front', (0.0, 1.6, -3.2), (0.0, 0.95, -0.1)), ('side', (-2.6, 1.15, -0.1), (-0.3, 1.0, -0.1))),
         # C13: fender tops (both sides) and the rear flares
         'fender_top_': (('34L', (-2.0, 1.6, -2.0), (-0.75, 0.88, -0.05)), ('34R', (2.0, 1.6, -2.0), (0.75, 0.88, -0.05)), ('sideL', (-2.6, 1.3, 0.0), (-0.85, 0.88, 0.0))),
         # C14: hood and fender tops together, front 3/4 both sides and front (the owner's reflection test)
         'hood_0,fender_top_': (('front34L', (-2.3, 1.75, -2.6), (-0.2, 0.90, -0.15)), ('front34R', (2.3, 1.75, -2.6), (0.2, 0.90, -0.15)),
                                ('front', (0.0, 1.6, -3.2), (0.0, 0.95, -0.1))),
         'flare_R': (('sideR', (3.4, 0.7, 4.38), (1.0, 0.45, 4.38)), ('34R', (3.0, 1.0, 6.4), (1.0, 0.45, 4.4)), ('sideL', (-3.4, 0.7, 4.38), (-1.0, 0.45, 4.38)))}
for name, p, t in VIEWS.get(part, VIEWS['windshield_glass']):
    co.location = rb(p); co.rotation_euler = (rb(t) - rb(p)).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)
print('DONE')
