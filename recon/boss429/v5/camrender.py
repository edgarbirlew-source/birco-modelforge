# render a model at each photo's solved camera, next to the photo. usage: python3 camrender.py model.glb camdir out.jpg [idx...]
import sys, os, json, math
sys.path.insert(0, '/home/claude/birco-modelforge/recon')
import numpy as np, bpy
from mathutils import Vector, Matrix
import photo_fit as PF
from PIL import Image
M, CD, OUT = sys.argv[1:4]; IDX = [int(a) for a in sys.argv[4:]] or [0, 1, 2, 3, 4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=M)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SAMPLES', '24')); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes
bg = N['Background']; tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); mr = N.new('ShaderNodeMapRange')
nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs[0])
mr.inputs[1].default_value = -0.2; mr.inputs[2].default_value = 0.6; mr.inputs[3].default_value = 0.15; mr.inputs[4].default_value = 1.6
nt.links.new(mr.outputs[0], bg.inputs['Strength']); bg.inputs[0].default_value = (0.92, 0.93, 0.95, 1)
L = bpy.data.lights.new('a', 'AREA'); L.energy = 2500; L.size = 6; lo = bpy.data.objects.new('a', L); sc.collection.objects.link(lo)
lo.location = (2, 3, 7); lo.rotation_euler = (0.3, 0.2, 0)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
tiles = []
for i in IDX:
    p = json.load(open(os.path.join(CD, f'p{i}', f'cam_{i}.json')))
    ph = Image.open(f'/home/claude/b4/photo_{i}.jpg').convert('RGB'); Wd, Ht = ph.size
    b = PF.blender_camera(p, Wd, Ht)
    co.location = b['location']; f = Vector(b['forward']); u = Vector(b['up']); r = f.cross(u)
    co.matrix_world = Matrix.Translation(Vector(b['location'])) @ Matrix((r, u, -f)).transposed().to_4x4()
    cam.lens = b['lens_mm']; cam.sensor_width = b['sensor_mm']; cam.sensor_fit = 'HORIZONTAL'; cam.shift_x = b['shift_x']; cam.shift_y = b['shift_y']
    sc.render.resolution_x, sc.render.resolution_y = Wd, Ht; sc.render.resolution_percentage = 100
    fn = os.environ.get('TILE', '/tmp/_cr') + f'_{i}.png'; sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
    rr = Image.open(fn).convert('RGB'); t = Image.new('RGB', (Wd * 2, Ht), 'white'); t.paste(ph, (0, 0)); t.paste(rr, (Wd, 0)); tiles.append(t.resize((1400, int(Ht * 1400 / (2 * Wd)))))
O = Image.new('RGB', (1400, sum(t.height for t in tiles)), 'white'); y = 0
for t in tiles: O.paste(t, (0, y)); y += t.height
O.save(OUT, quality=88)
