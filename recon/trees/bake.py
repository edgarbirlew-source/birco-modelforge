"""Blender (bpy) helper for the tree library.
  python3 bake.py billboard tree.glb out.png      -> 1024x1024 RGBA atlas: left half = view from +Z, right = from -X (+ out.png.json)
  python3 bake.py look tree.glb out_dir [--size=900] [--samples=24] -> full.png crown.png base.png lods.png sheet.jpg
Cycles on CPU, sky + sun, vertex colour (baked ambient occlusion) multiplied into the base colour.
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
mode, GLB, OUT = args[:3]
A = args[3:]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b or not b.inputs['Base Color'].is_linked: continue
    src = b.inputs['Base Color'].links[0].from_socket
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    nt.links.new(src, mix.inputs[6]); nt.links.new(vc.outputs['Color'], mix.inputs[7]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    if mode == 'billboard':
        # Keep the source albedo and baked AO. Runtime lighting supplies directional shading.
        nt.links.remove(b.inputs['Base Color'].links[0])
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        nt.links.new(mix.outputs[2], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1
    if 'leaves' in m.name or 'billboard' in m.name:      # thin leaves let light through
        try:
            b.inputs['Subsurface Weight'].default_value = 0.0
            b.inputs['Transmission Weight'].default_value = 0.0
        except Exception: pass
meshes = [o for o in sc.objects if o.type == 'MESH']
lod_of = lambda o: int(o.name.split('__lod')[1][0]) if '__lod' in o.name else 0

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.use_denoising = '--denoise' in A
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']


def show(lod):
    for o in meshes: o.hide_render = lod_of(o) != lod


def bbox(objs):
    P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs if len(o.data.vertices)])
    return P.min(0), P.max(0)


def sun(rot, e, ang=2):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; ld.angle = math.radians(ang)
    o = bpy.data.objects.new('sun', ld); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    return o


def aim(loc, target):
    cam.location = Vector(loc); cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()


if mode == 'billboard':
    show(0)
    bg.inputs['Strength'].default_value = 0
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.film_transparent = True; sc.cycles.samples = 24
    lo, hi = bbox([o for o in meshes if lod_of(o) == 0])
    vertical_pad = (hi[2] - lo[2]) * .015
    y0 = lo[2] - vertical_pad
    Hh = hi[2] + vertical_pad - y0
    cam.data.type = 'ORTHO'
    halves = []
    for k, (loc, rotz) in enumerate((((0, -500, 0), 0), ((-500, 0, 0), -90))):
        Wd = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.04
        ar = Hh / Wd
        cam.data.ortho_scale = max(Wd, Hh)
        sc.render.resolution_x, sc.render.resolution_y = (1024, int(1024 * ar)) if ar < 1 else (int(1024 / ar), 1024)
        c = Vector(((lo[0] + hi[0]) / 2 if k == 0 else 0, (lo[1] + hi[1]) / 2 if k == 1 else 0, y0 + Hh / 2))
        cam.location = Vector((c.x if k == 0 else -200, -200 if k == 0 else c.y, c.z))
        cam.rotation_euler = (math.radians(90), 0, math.radians(rotz))
        f = OUT + f'.v{k}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        halves.append((Image.open(f).convert('RGBA').resize((512, 1024), Image.LANCZOS), Wd)); os.remove(f)
    atlas = Image.new('RGBA', (1024, 1024))
    for k, (im, _) in enumerate(halves): atlas.paste(im, (512 * k, 0))
    # bleed colour under transparent pixels so mips don't fringe
    a = np.array(atlas).astype(float); rgb = a[..., :3]; al = a[..., 3:] / 255
    from PIL import ImageFilter
    im = Image.fromarray(rgb.astype(np.uint8))
    for _ in range(8):
        im2 = np.array(im.filter(ImageFilter.MaxFilter(5))).astype(float); rgb = np.where(al > .05, rgb, im2); im = Image.fromarray(rgb.astype(np.uint8))
    out = np.dstack([rgb, a[..., 3]]).astype(np.uint8); Image.fromarray(out).save(OUT, optimize=True)
    json.dump(dict(w=halves[0][1], h=Hh, y0=y0), open(OUT + '.json', 'w'))
    print('BILLBOARD', OUT)

elif mode == 'look':
    os.makedirs(OUT, exist_ok=True)
    SZ = int(opt('size', '900')); sc.cycles.samples = int(opt('samples', '24'))
    sky = w.node_tree.nodes.new('ShaderNodeTexSky')
    try: sky.sky_type = 'NISHITA'
    except Exception: pass
    try: sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(210)
    except Exception: pass
    w.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = float(opt('sky', '0.25'))
    sun((52, 0, 55), float(opt('sun', '3.0')), 1.5)
    fm = bpy.data.materials.new('ground'); fm.use_nodes = True
    fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.2, 0.09, 1)
    fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
    show(0); lo, hi = bbox([o for o in meshes if lod_of(o) == 0]); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo)
    bpy.ops.mesh.primitive_plane_add(size=L * 30, location=(c[0], c[1], 0)); gr = bpy.context.active_object; gr.data.materials.append(fm)
    cam.data.lens = 50; shots = []

    def shot(name, loc, target, size=(SZ, SZ), lens=50):
        cam.data.lens = lens; aim(loc, target)
        sc.render.resolution_x, sc.render.resolution_y = size
        f = os.path.join(OUT, name + '.png'); sc.render.filepath = f; bpy.ops.render.render(write_still=True); shots.append(f); return f
    az = math.radians(float(opt('az', '35')))
    d = np.array([math.sin(az), -math.cos(az), 0])
    H = hi[2]; R = max(hi[0] - lo[0], hi[1] - lo[1]) / 2
    dist = max(H, 2 * R) * 1.45
    shot('full', c + d * dist + np.array([0, 0, H * .12]), np.array([c[0], c[1], H * .48]))
    # crown close-up: a point on the crown edge facing the camera, 2.5 m away
    edge = np.array([c[0], c[1], 0]) + d * R * .85 + np.array([0, 0, lo[2] + (H - 0) * .62])
    shot('crown', edge + d * 3.2 + np.array([0, 0, .6]), edge, lens=40)
    shot('base', np.array([c[0], c[1], 0]) + d * 3.8 + np.array([0, 0, 1.3]), np.array([c[0], c[1], .9]), lens=35)
    # LOD row (lod0..lod3) from the same view, smaller
    tiles = []
    for k in range(4):
        if not any(lod_of(o) == k for o in meshes): continue
        show(k)
        f = shot(f'lod{k}', c + d * dist + np.array([0, 0, H * .12]), np.array([c[0], c[1], H * .48]), size=(SZ // 2, SZ // 2))
        tiles.append(f)
    show(0)
    ims = [Image.open(f).convert('RGB') for f in shots[:3]]
    sheet = Image.new('RGB', (SZ * 3, SZ + SZ // 2), (255, 255, 255))
    for i, im in enumerate(ims): sheet.paste(im, (SZ * i, 0))
    for i, f in enumerate(tiles): sheet.paste(Image.open(f).convert('RGB'), (SZ // 2 * i, SZ))
    sheet.save(os.path.join(OUT, 'sheet.jpg'), quality=88)
    print('SHEET', os.path.join(OUT, 'sheet.jpg'))
