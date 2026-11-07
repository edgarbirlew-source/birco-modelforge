"""Blender (bpy) scene helpers for G6: objects from numpy meshes, the PBR material set, Poly Haven HDRI world with a
concrete ground that catches shadows, cameras, Cycles CPU rendering, baking. Units: Blender metres; the parts library
works in inches, so `obj()` scales by IN."""
import os, numpy as np, bpy, bmesh
from mathutils import Vector, Matrix

IN = 0.0254
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HDRI_DIR = os.path.join(REPO, 'assets', 'third_party', 'polyhaven')

# sRGB 0-255 -> linear
def lin(c):
    c = np.asarray(c, float) / 255.0
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


GULF_BLUE = (84, 166, 222)       # base colour (sRGB) before clear coat; tuned so photo-lit renders match the photos
GULF_ORANGE = (247, 104, 18)

MATS = {   # name: dict(base sRGB, metallic, roughness, extra)
    'paint': dict(c=GULF_BLUE, m=0.0, r=0.32, coat=1.0, coat_r=0.03),
    'paint_orange': dict(c=GULF_ORANGE, m=0.0, r=0.32, coat=1.0, coat_r=0.03),
    'chrome': dict(c=(235, 235, 238), m=1.0, r=0.04),
    'chrome_dark': dict(c=(170, 170, 175), m=1.0, r=0.18),
    'polished_alu': dict(c=(232, 233, 235), m=1.0, r=0.09),
    'satin_steel': dict(c=(150, 148, 145), m=1.0, r=0.32),
    'wheel_paint': dict(c=GULF_ORANGE, m=0.0, r=0.28, coat=0.6, coat_r=0.05),
    'rubber': dict(c=(16, 16, 17), m=0.0, r=0.82),
    'tyre_letter': dict(c=(205, 205, 200), m=0.0, r=0.7),
    'lamp_glass': dict(c=(250, 250, 250), m=0.0, r=0.02, trans=1.0, ior=1.5),
    'clear_cover': dict(c=(252, 252, 252), m=0.0, r=0.01, trans=1.0, ior=1.49),
    'glass': dict(c=(225, 232, 228), m=0.0, r=0.01, trans=1.0, ior=1.52),
    'lens_amber': dict(c=(255, 120, 10), m=0.0, r=0.05, trans=0.9, ior=1.49),
    'lens_red': dict(c=(200, 8, 6), m=0.0, r=0.05, trans=0.9, ior=1.49),
    'mirror_glass': dict(c=(240, 240, 240), m=1.0, r=0.0),
    'black_satin': dict(c=(10, 10, 11), m=0.0, r=0.45),
    'black_mesh': dict(c=(14, 14, 15), m=0.5, r=0.4),
    'rubber_seal': dict(c=(12, 12, 12), m=0.0, r=0.6),
    'frame_black': dict(c=(9, 9, 10), m=0.0, r=0.35),
    'rivet': dict(c=(190, 190, 192), m=1.0, r=0.25),
    'bulb': dict(c=(240, 240, 235), m=0.0, r=0.05, trans=0.8),
    'dark': dict(c=(20, 20, 21), m=0.0, r=0.6),
}


def material(name, spec=None):
    if name in bpy.data.materials and spec is None: return bpy.data.materials[name]
    s = dict(MATS.get(name, dict(c=(128, 128, 128), m=0.0, r=0.5)))
    if spec: s.update(spec)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(s['c']); b.inputs['Metallic'].default_value = s['m']
    b.inputs['Roughness'].default_value = s['r']
    if s.get('coat'): b.inputs['Coat Weight'].default_value = s['coat']; b.inputs['Coat Roughness'].default_value = s.get('coat_r', 0.03)
    if s.get('trans'): b.inputs['Transmission Weight'].default_value = s['trans']; b.inputs['IOR'].default_value = s.get('ior', 1.5)
    return m


def obj(name, V, F, mat, scale=IN, smooth=True, coll=None, auto_smooth=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(V, float) * scale).tolist(), [], np.asarray(F, int).tolist())
    me.validate(); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    if mat is not None: o.data.materials.append(material(mat) if isinstance(mat, str) else mat)
    if smooth:
        me.shade_smooth() if hasattr(me, 'shade_smooth') else [setattr(p, 'use_smooth', True) for p in me.polygons]
        if auto_smooth is not None:
            mod = o.modifiers.new('smooth_by_angle', 'NODES') if False else None
            sharp_edges(o, auto_smooth)
    return o


def sharp_edges(o, angle_deg):
    """Mark edges sharper than angle_deg as sharp (crisp shading at real creases, smooth elsewhere)."""
    bm = bmesh.new(); bm.from_mesh(o.data); th = np.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > th: e.smooth = False
    bm.to_mesh(o.data); bm.free()


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def world_hdri(path, strength=1.0, rot_z=0.0):
    sc = bpy.context.scene; w = bpy.data.worlds.new('hdri'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(path)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value[2] = rot_z
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = strength
    return w


def ground(size=40.0, color=(150, 147, 140), catcher=False):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0)); g = bpy.context.object; g.name = 'ground'
    m = bpy.data.materials.new('concrete'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    nt = m.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60.0; nz.inputs['Detail'].default_value = 8
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin(np.asarray(color) * 0.82)
    ramp.color_ramp.elements[1].color = lin(np.minimum(np.asarray(color) * 1.12, 255))
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    g.data.materials.append(m)
    if catcher: g.is_shadow_catcher = True
    return g


def camera(name='cam', loc=(5, -5, 2), target=(0, 0, 0.5), lens=50.0, sensor=36.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = sensor
    c = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(c)
    c.location = Vector(loc); d = Vector(target) - Vector(loc); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c
    return c


def cycles(samples=64, res=(1600, 1000), denoise=True, exposure=0.0, view='AgX', look='AgX - Medium High Contrast'):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = denoise; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8; sc.cycles.glossy_bounces = 6
    sc.render.threads_mode = 'AUTO'
    try:
        sc.view_settings.view_transform = view; sc.view_settings.look = look
    except TypeError:
        pass
    sc.view_settings.exposure = exposure
    sc.render.film_transparent = False


def render(path):
    sc = bpy.context.scene; sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
