"""Blender part library for the sculpted pony cars (lamps, wheels, bumpers, mirrors, scoops, wings).
Blender frame: +Y = front, +Z = up, +X = car's right. Body frame u (back from nose) -> Blender y = L/2 - u."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix

MATS = {}
COLL = None
PARTS = {}


def setup():
    global COLL
    bpy.ops.wm.read_factory_settings(use_empty=True); COLL = bpy.context.scene.collection; MATS.clear(); PARTS.clear()


def mat(name, rgb, metal=0.0, rough=0.5, emit=None, coat=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.0
    MATS[name] = m; return m


def std_mats(paint_rgb, paint_metal=0.3, paint_rough=0.18, stripe=(0.02, 0.02, 0.022), rim=(0.6, 0.6, 0.62), caliper=(0.1, 0.1, 0.1)):
    mat('paint_gloss', paint_rgb, paint_metal, paint_rough, coat=1.0)
    mat('livery_stripe', stripe, 0.05, 0.75)
    mat('glass_tinted', (0.01, 0.012, 0.016), 0.0, 0.05)
    g = MATS['glass_tinted']; g.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.45
    try: g.surface_render_method = 'BLENDED'
    except Exception: pass
    mat('interior_satin', (0.03, 0.031, 0.034), 0.0, 0.7)
    mat('grille_mesh', (0.012, 0.012, 0.013), 0.2, 0.7)
    mat('trim_black_satin', (0.025, 0.025, 0.027), 0.0, 0.6)
    mat('trim_black_gloss', (0.01, 0.01, 0.011), 0.2, 0.2)
    mat('underbody', (0.04, 0.04, 0.045), 0.3, 0.7)
    mat('chrome', (0.8, 0.81, 0.83), 1.0, 0.06)
    mat('rubber_tyre', (0.028, 0.028, 0.03), 0.0, 0.85)
    mat('rim_metal', rim, 1.0, 0.22)
    mat('rim_polished', (0.82, 0.83, 0.85), 1.0, 0.08)
    mat('brake_disc', (0.3, 0.3, 0.31), 1.0, 0.4)
    mat('caliper', caliper, 0.2, 0.35)
    mat('lens_clear', (0.85, 0.87, 0.9), 0.0, 0.03)
    mat('lamp_reflector', (0.85, 0.86, 0.88), 1.0, 0.12)
    mat('led_drl', (0.95, 0.97, 1.0), 0.0, 0.2, emit=(2.0, 2.1, 2.3))
    mat('lens_red', (0.6, 0.02, 0.02), 0.0, 0.08, emit=(0.9, 0.02, 0.0))
    mat('lens_amber', (0.95, 0.45, 0.02), 0.0, 0.1, emit=(1.4, 0.6, 0.0))
    mat('exhaust_tip', (0.6, 0.6, 0.62), 1.0, 0.2)
    mat('carbon_gloss', (0.02, 0.02, 0.022), 0.4, 0.2)
    mat('plate_blank', (0.85, 0.86, 0.84), 0.0, 0.5)


def obj(name, bm, mats, smooth=True, sharp=35):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(MATS[m] if isinstance(m, str) else m)
    o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(sharp))
    PARTS[name] = o; return o


def from_arrays(name, v, f, mname, L, sharp=38, n=None):
    """n: per-vertex normals from the body field (smooth reflections); kept as custom normals in the GLB"""
    bm = bmesh.new(); vv = [bm.verts.new((float(p[1]), L / 2 - float(p[0]), float(p[2]))) for p in v]
    for t in f:
        try: bm.faces.new((vv[t[0]], vv[t[1]], vv[t[2]]))   # (u,y,z)->(y, L/2-u, z) is a rotation: winding kept
        except ValueError: pass
    o = obj(name, bm, [mname], sharp=sharp)
    if n is not None:
        o.data.normals_split_custom_set_from_vertices([(float(q[1]), -float(q[0]), float(q[2])) for q in n])
    return o


# ---------- primitives ----------
def lathe(bm, prof, seg, mi=0, axis_pos=(0, 0, 0), axis='x', a0=0.0, cap=False, mis=None):
    """revolve [(axial, radius), ...] around an axis through axis_pos"""
    rings = []
    for k in range(seg):
        a = a0 + 2 * math.pi * k / seg; ca, sa = math.cos(a), math.sin(a); ring = []
        for x, r in prof:
            if axis == 'x': p = (x, r * ca, r * sa)
            elif axis == 'y': p = (r * ca, x, r * sa)
            else: p = (r * ca, r * sa, x)
            ring.append(bm.verts.new(Vector(p) + Vector(axis_pos)))
        rings.append(ring)
    for k in range(seg):
        A, B = rings[k], rings[(k + 1) % seg]
        for i in range(len(prof) - 1):
            f = bm.faces.new((A[i], A[i + 1], B[i + 1], B[i])); f.material_index = mis[i] if mis else mi
    return rings


def box(bm, c, h, mi=0, rot=None):
    r = bmesh.ops.create_cube(bm, size=2.0)
    M = Matrix.Diagonal((*h, 1.0)).to_4x4() if False else None
    for v in r['verts']:
        p = Vector((v.co.x * h[0], v.co.y * h[1], v.co.z * h[2]))
        if rot is not None: p = rot @ p
        v.co = p + Vector(c)
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = mi
    return r['verts']


def tube(bm, path, r, seg=10, mi=0, caps=True, rs=None):
    path = [Vector(p) for p in path]; rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(a).normalized(); w = t.cross(u); rr = rs[i] if rs else r
        rings.append([bm.verts.new(p + rr * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * w)) for k in range(seg)])
    for i in range(len(rings) - 1):
        for k in range(seg): bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k])).material_index = mi
    if caps: bm.faces.new(rings[0][::-1]).material_index = mi; bm.faces.new(rings[-1]).material_index = mi


def sweep(bm, path, section, mi=0, caps=True, up=Vector((0, 0, 1))):
    """sweep a 2-D section [(side, up), ...] (closed) along a path; side axis = path tangent x up"""
    path = [Vector(p) for p in path]; rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); s = t.cross(up).normalized(); w = s.cross(t).normalized()
        sec = section(i) if callable(section) else section
        rings.append([bm.verts.new(p + s * a + w * b) for a, b in sec])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for k in range(n): bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k])).material_index = mi
    if caps: bm.faces.new(rings[0][::-1]).material_index = mi; bm.faces.new(rings[-1]).material_index = mi


def mirror_x(bm):
    d = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
    vs = [g for g in d['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in vs: v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=[g for g in d['geom'] if isinstance(g, bmesh.types.BMFace)])


def two_sided(bm):
    d = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:]); bmesh.ops.reverse_faces(bm, faces=[g for g in d['geom'] if isinstance(g, bmesh.types.BMFace)])


# ---------- wheels ----------
def tyre_profile(R, rr, hw):
    return [(-hw * 0.88, rr - 0.004), (-hw * 0.97, rr + 0.02), (-hw * 1.02, rr + (R - rr) * 0.45), (-hw * 0.98, R - 0.035), (-hw * 0.85, R - 0.006),
            (-hw * 0.5, R), (hw * 0.5, R), (hw * 0.85, R - 0.006), (hw * 0.98, R - 0.035), (hw * 1.02, rr + (R - rr) * 0.45), (hw * 0.97, rr + 0.02), (hw * 0.88, rr - 0.004)]


def wheel(name, pos, R, rr, width, style, side, mats=('rubber_tyre', 'rim_metal', 'rim_polished', 'brake_disc', 'caliper', 'trim_black_satin'), spokes=5, letters=False):
    """one wheel node; side = +1 (right, rim face to +x) or -1. style: magnum | five | deep5 | forged10 | track"""
    bm = bmesh.new(); hw = width / 2
    lathe(bm, tyre_profile(R, rr, hw), 120, 0)          # mf17 (review: faceted tyre edge in profile)
    face = hw * 0.86
    # barrel and outer lip
    lip = [(face + 0.006, rr + 0.012), (face + 0.012, rr - 0.004), (face - 0.004, rr - 0.018), (face - 0.03, rr - 0.022), (-hw * 0.8, rr - 0.022)]
    lathe(bm, lip, 96, 0, mis=[2, 2, 1, 1])
    add = lambda f: f(bm)
    if style == 'magnum':      # chrome five-slot dish with a trim ring and bullet cap ('70 rally wheel)
        dish = [(face - 0.02, rr - 0.025), (face - 0.03, rr * 0.8), (face - 0.022, rr * 0.55), (face - 0.008, 0.09), (face + 0.004, 0.05), (face + 0.02, 0.0)]
        lathe(bm, dish, 60, 2)
        for k in range(5):     # dark slots between the spokes
            a = 2 * math.pi * k / 5 + math.pi / 5; d = Vector((0, math.cos(a), math.sin(a))); t = Vector((0, -math.sin(a), math.cos(a)))
            pts = []
            for s, (rad, wd) in enumerate([(0.10, 0.03), (rr * 0.55, 0.06), (rr * 0.8, 0.055)]):
                x = face - 0.02 + 0.0015
                pts.append((Vector((x, 0, 0)) + d * rad - t * wd, Vector((x, 0, 0)) + d * rad + t * wd))
            vs = [bm.verts.new(p) for pr in pts for p in pr]
            for i in range(2): bm.faces.new((vs[2 * i], vs[2 * i + 1], vs[2 * i + 3], vs[2 * i + 2])).material_index = 5
    else:
        n = {'five': 5, 'deep5': 5, 'forged10': 10, 'track': 5, 'rally': 5, 'y10': 20}.get(style, spokes)
        dish_d = {'deep5': 0.11, 'five': 0.06, 'forged10': 0.05, 'track': 0.075, 'rally': 0.035, 'y10': 0.045}.get(style, 0.05)
        if style == 'y10':     # open barrel so the caliper shows through the spokes
            lathe(bm, [(face - 0.03, rr - 0.02), (face - 0.06, rr - 0.03), (-hw * 0.6, rr - 0.03)], 48, 1)
        else:
            lathe(bm, [(face - 0.03, rr - 0.02), (face - dish_d - 0.05, rr * 0.5), (-hw * 0.5, rr * 0.45)], 48, 5 if style == 'rally' else 1)     # inner barrel face
        lathe(bm, [(-0.02, 0.0), (-0.02, 0.17), (0.005, 0.17), (0.005, 0.0)], 40, 3)                              # brake disc
        for k in range(n):
            a = 2 * math.pi * k / n; d = Vector((0, math.cos(a), math.sin(a))); t = Vector((0, -math.sin(a), math.cos(a)))
            sw0 = 0.036 if n == 5 else 0.018; sw1 = (0.05 if n == 5 else 0.022) * (1.25 if style == 'track' else 1.0)
            xo = face - 0.012; xi = face - dish_d
            if style == 'y10':     # ten Y spokes: each pair shares a root at the hub and splits toward the rim
                ai = 2 * math.pi * (k // 2) / 10; ao = ai + (0.14 if k % 2 else -0.14)
                d = Vector((0, math.cos(ai), math.sin(ai))); t = Vector((0, -math.sin(ai), math.cos(ai)))
                d2 = Vector((0, math.cos(ao), math.sin(ao))); t2 = Vector((0, -math.sin(ao), math.cos(ao)))
                rf = 0.14             # fork radius: a single wide trunk inside it, two thin arms out to the rim
                if k % 2 == 0:
                    tp = [Vector((xi, 0, 0)) + d * 0.075 - t * 0.021, Vector((xi, 0, 0)) + d * 0.075 + t * 0.021,
                          Vector((xi + 0.6 * (xo - xi), 0, 0)) + d * (rf + 0.01) + t * 0.024, Vector((xi + 0.6 * (xo - xi), 0, 0)) + d * (rf + 0.01) - t * 0.024]
                    tq = [v - Vector((0.035, 0, 0)) for v in tp]; tv = [bm.verts.new(v) for v in tp + tq]
                    for ix in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]: bm.faces.new([tv[i] for i in ix]).material_index = 1
                ao = ai + (0.27 if k % 2 else -0.27); d2 = Vector((0, math.cos(ao), math.sin(ao))); t2 = Vector((0, -math.sin(ao), math.cos(ao)))
                xm = xi + 0.6 * (xo - xi)
                p = [Vector((xm, 0, 0)) + d * rf - t * 0.013, Vector((xm, 0, 0)) + d * rf + t * 0.013,
                     Vector((xo, 0, 0)) + d2 * (rr - 0.02) + t2 * 0.014, Vector((xo, 0, 0)) + d2 * (rr - 0.02) - t2 * 0.014]
            else:
                p = [Vector((xi, 0, 0)) + d * 0.075 - t * sw0, Vector((xi, 0, 0)) + d * 0.075 + t * sw0, Vector((xo, 0, 0)) + d * (rr - 0.02) + t * sw1, Vector((xo, 0, 0)) + d * (rr - 0.02) - t * sw1]
            q = [v - Vector((0.035, 0, 0)) for v in p]; vs = [bm.verts.new(v) for v in p + q]
            for ix in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]: bm.faces.new([vs[i] for i in ix]).material_index = 1
        lathe(bm, [(face - dish_d - 0.02, 0.0), (face - dish_d - 0.02, 0.09), (face - dish_d + 0.012, 0.085), (face - dish_d + 0.018, 0.04), (face - dish_d + 0.022, 0.0)], 30, 1)
        if style == 'track':   # mf18 (release review: flat rims, no hub): a six-sided centre-lock nut on the deeper dish
            lathe(bm, [(face - dish_d + 0.02, 0.0), (face - dish_d + 0.02, 0.042), (face - dish_d + 0.04, 0.040), (face - dish_d + 0.046, 0.026), (face - dish_d + 0.048, 0.0)], 6, 2)
        for k in range(5):
            a = 2 * math.pi * k / 5 + math.pi / 5
            lathe(bm, [(face - dish_d + 0.012, 0.0), (face - dish_d + 0.012, 0.011), (face - dish_d + 0.026, 0.009), (face - dish_d + 0.026, 0.0)], 8, 2,
                  axis_pos=(0, 0.06 * math.cos(a), 0.06 * math.sin(a)))
        # caliper at the top-rear of the disc
        cb = bmesh.new()
        for i, th in enumerate(np.linspace(math.radians(100), math.radians(160), 6)):
            pass
        bm2 = bm
        if style == 'y10':     # big caliper close behind the spokes, so its colour reads through them
            pts = [(0.0, 0.178 * math.cos(th), 0.178 * math.sin(th)) for th in np.linspace(math.radians(70), math.radians(200), 13)]
            tube(bm2, [Vector((face - dish_d - 0.068, p[1], p[2])) for p in pts], 0.040, 8, 4)
        else:
            pts = [(0.0, 0.15 * math.cos(th), 0.15 * math.sin(th)) for th in np.linspace(math.radians(110), math.radians(170), 7)]
            tube(bm2, [Vector((-0.01, p[1], p[2])) for p in pts], 0.03, 8, 4)
    if side < 0:
        for v in bm.verts: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj(name, bm, list(mats), sharp=40); o.location = pos; return o


def export(path, *, tangents=False):
    import bmesh as _bm
    for o in bpy.data.objects:          # polish 2026-11-28: drop the zero-area fan triangles lathes leave on their axis (PFX-M01)
        if o.type != 'MESH' or o.name.startswith('body'): continue
        m_ = _bm.new(); m_.from_mesh(o.data)
        _bm.ops.remove_doubles(m_, verts=m_.verts[:], dist=1e-6)        # lathe poles: coincident verts make quads that triangulate to slivers
        dead = [f for f in m_.faces if f.calc_area() < 1e-8]
        if dead: _bm.ops.delete(m_, geom=dead, context='FACES')
        m_.to_mesh(o.data)
        m_.free()
    bpy.context.scene['birco'] = 1     # game (src/glb.js) keeps authored normals only when the scene carries this flag
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False, export_apply=True, export_yup=True,
                              export_materials='EXPORT', export_extras=True, export_cameras=False, export_lights=False,
                              export_tangents=tangents)
