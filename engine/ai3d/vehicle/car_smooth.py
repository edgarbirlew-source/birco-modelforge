# Finished CCC car GLB (car_fit.py output) -> denser, smooth viewer GLB.
#  - lines the raw Rodin scan up with the finished car (same bbox transform car_fit.py used: nose to +Y, length L, tyres on z=0)
#  - subdivides every part LEVELS times and shrink-wraps the new vertices onto the raw scan, so the extra polygons follow
#    the real surface instead of the decimated facets
#  - welds the UV-seam copies and exports smooth normals (edges sharper than SHARP_DEG stay crisp) (the faceted paint came from the 58k mesh with
#    no normals: viewers then light each flat triangle on its own)
# usage: python3 car_smooth.py -- finished.glb raw.glb out.glb [LEVELS=1] [BODY_TRIS=200000] [SHARP_DEG=50] [NORMALS=angle|scan]
#  wheels keep their polygon count (they read round already) and only get the raw scan's smooth normals
import bpy, bmesh, sys, math
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
fin, raw, out = a[0], a[1], a[2]; LEVELS = int(a[3]) if len(a) > 3 else 1; BODY_TRIS = int(a[4]) if len(a) > 4 else 200000
SHARP = float(a[5]) if len(a) > 5 else 50.0; NORMALS = a[6] if len(a) > 6 else 'angle'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=fin)
parts = [o for o in bpy.data.objects if o.type == 'MESH']
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=raw, merge_vertices=True)
rs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
for o in bpy.context.selected_objects: o.select_set(False)
for o in rs: o.select_set(True)
bpy.context.view_layer.objects.active = rs[0]
if len(rs) > 1: bpy.ops.object.join()
R = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def bbox(objs):
    mn = V((1e9,) * 3); mx = -mn
    for o in objs:
        for v in o.data.vertices: g = o.matrix_world @ v.co; mn = V(map(min, mn, g)); mx = V(map(max, mx, g))
    return mn, mx
fmn, fmx = bbox(parts); rmn, rmx = bbox([R])
L = fmx.y - fmn.y; s = L / (rmx.y - rmn.y); c = V(((rmn.x + rmx.x) / 2, (rmn.y + rmx.y) / 2, rmn.z))
T = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-c)
R.data.transform(T); R.data.update()
# alignment check: finished vertices should sit on the raw surface
bm = bmesh.new(); bm.from_mesh(R.data); bvh = BVHTree.FromBMesh(bm)
d = []
for o in parts:
    for v in list(o.data.vertices)[::7]:
        hit = bvh.find_nearest(o.matrix_world @ v.co)
        if hit[0] is not None: d.append(hit[3])
d.sort(); print("ALIGN median %.4f m  p95 %.4f m  (L %.3f)" % (d[len(d) // 2], d[int(len(d) * .95)], L))
if d[len(d) // 2] > 0.01: raise SystemExit("raw scan does not line up with the finished car")
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
for o in parts:
    n0 = tris(o)
    bpy.context.view_layer.objects.active = o
    for o2 in bpy.context.selected_objects: o2.select_set(False)
    o.select_set(True)
    if not o.name.startswith('wheel'):
        m = o.modifiers.new('sub', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = m.render_levels = LEVELS
        bpy.ops.object.modifier_apply(modifier='sub')
        m = o.modifiers.new('wrap', 'SHRINKWRAP'); m.target = R; m.wrap_method = 'NEAREST_SURFACEPOINT'
        bpy.ops.object.modifier_apply(modifier='wrap')
        if tris(o) > BODY_TRIS:  # even out the dense mesh to the target (keeps the scan's shape, drops the old long facets)
            m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = BODY_TRIS / tris(o) * 0.98; m.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier='dec')
    # weld the UV-seam copies (UVs stay per corner), then smooth shading with real creases kept sharp
    bm2 = bmesh.new(); bm2.from_mesh(o.data); bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-5); bm2.to_mesh(o.data); bm2.free()
    if NORMALS == 'scan':  # copy the raw scan's normals (can pick the wrong side of thin panels; kept as an option)
        for p in o.data.polygons: p.use_smooth = True
        m = o.modifiers.new('nrm', 'DATA_TRANSFER'); m.object = R; m.use_loop_data = True; m.data_types_loops = {'CUSTOM_NORMAL'}; m.loop_mapping = 'POLYINTERP_NEAREST'
        bpy.ops.object.modifier_apply(modifier='nrm')
    else: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(SHARP))
    bm2 = bmesh.new(); bm2.from_mesh(o.data); bmesh.ops.triangulate(bm2, faces=bm2.faces); bm2.to_mesh(o.data); bm2.free()
    print("PART %-14s %6d -> %6d tris" % (o.name, n0, tris(o)))
bpy.data.objects.remove(R)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=False,
                          export_skins=False, export_morph=False, export_normals=True, export_tangents=False, export_draco_mesh_compression_enable=False)
print("WROTE", out)
