"""Matched-camera review renders of a pony GLB.
usage: python3 -m recon.pony.render model.glb outprefix view[,view...] [samples]
A view is name:az:el:lens:dist[:x:y:z]  (az 0 = looking at the nose, +90 = the car's left side; el degrees up; dist in car lengths)
Built-in views: f34, r34, side, front, rear, top, photo_<car> (camera matched to Edgar's photo by eye)."""
import bpy, sys, math
from mathutils import Vector

PRESET = {'f34': (40, 14, 55, 1.6), 'r34': (140, 16, 55, 1.6), 'side': (90, 2, 85, 2.6), 'front': (0, 6, 85, 2.4), 'rear': (180, 8, 85, 2.4),
          'top': (90, 89, 85, 2.6), 'low': (28, 4, 40, 1.15),
          'photo_fastback70': (47, 9, 28, 1.95), 'photo_restomod69': (312, 4, 35, 2.0), 'photo_widebody': (38, 10, 40, 1.8), 'photo_trackgt': (316, 16, 30, 1.85)}


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    glb, pre, views = a[0], a[1], a[2].split(','); samples = int(a[3]) if len(a) > 3 else 24
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
    scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = 1100, 700; scn.view_settings.view_transform = 'AgX'
    try: scn.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    mn = Vector((1e9,) * 3); mx = -mn
    for o in bpy.data.objects:
        if o.type == 'MESH':
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    ctr = (mn + mx) / 2; size = mx - mn; L = size.y
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky')
    try: sky.sky_type = 'HOSEK_WILKIE'
    except Exception: pass
    bg = nt.nodes['Background']; bg.inputs[1].default_value = 0.4; nt.links.new(sky.outputs[0], bg.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=60, location=(ctr.x, ctr.y, mn.z)); fl = bpy.context.active_object; m = bpy.data.materials.new('floor'); m.use_nodes = True
    pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (0.35, 0.36, 0.38, 1); pb.inputs['Roughness'].default_value = 0.5; fl.data.materials.append(m)
    for loc, en, sz in (((5, 6, 7), 1500, 7), ((-6, 4, 6), 900, 7), ((0, 0, 9), 900, 9), ((0, -8, 3), 400, 6)):
        Lt = bpy.data.lights.new('a', 'AREA'); Lt.energy = en; Lt.size = sz; o = bpy.data.objects.new('a', Lt); scn.collection.objects.link(o); o.location = Vector(loc) + ctr
        o.rotation_euler = (ctr - o.location).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam
    for v in views:
        if ':' in v:
            p = v.split(':'); name = p[0]; az, el, lens, dist = map(float, p[1:5])
        else:
            name = v; az, el, lens, dist = PRESET[v]
        az, el = math.radians(az), math.radians(el); d = dist * L * (lens / 50)
        tgt = Vector((ctr.x, ctr.y, mn.z + size.z * 0.45))
        if ':' in v and len(p) >= 8: tgt = Vector(tuple(map(float, p[5:8])))     # close-up: name:az:el:lens:dist:x:y:z (world target)
        cam.data.lens = lens; cam.location = tgt + d * Vector((-math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scn.render.filepath = f'{pre}_{name}.png'; bpy.ops.render.render(write_still=True)
    print('size', [round(x, 3) for x in size])


main()
