# usage: python3 car_look.py -- in.glb out.png [hdri]  : renders the car with its own materials under an HDRI (3/4 and side)
# Used to check paint, reflections and wrinkles the way a viewer would show them.
import bpy, sys, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.render.resolution_x = 1000; sc.render.resolution_y = 620
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
bg = nt.nodes['Background']
if len(a) > 2:
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(a[2]); nt.links.new(env.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 1.0
sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60
# car: Y up in glTF -> Blender Z up; nose toward glTF -Z -> Blender +Y
for n, p, t in [('q', V((4.2, 5.2, 1.9)), V((0, 0.2, 0.5))), ('side', V((7.5, 0, 0.9)), V((0, 0, 0.55))), ('rear', V((-3.6, -5.4, 2.2)), V((0, 0, 0.5)))]:
    cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = a[1].replace('.png', '_' + n + '.png'); bpy.ops.render.render(write_still=True)
