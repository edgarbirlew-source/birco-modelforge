# Put a car-game vehicle file into the Workbench library without changing its look: rename materials to ModelForge's
# classes (paint_body, paint_livery_*, mech_*), weld duplicate verts, drop zero-area triangles and split edges over 0.8 m.
# The surface stays where it is.
# usage: python3 tools/vehicles/workbench_copy.py in.glb out.glb old=new [old=new ...]
import sys, bpy, bmesh
src, dst = sys.argv[1], sys.argv[2]
ren = dict(a.split('=') for a in sys.argv[3:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for m in bpy.data.materials:
    if m.name in ren: m.name = ren[m.name]
dropped = 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    thin = [f for f in bm.faces if f.calc_area() < 1e-8]; dropped += len(thin)
    if thin: bmesh.ops.delete(bm, geom=thin, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for _ in range(4):                    # split long edges (low-poly rails, running boards): no stretched slivers, same shape
        long_ = [e for e in bm.edges if e.calc_length() > 0.8]
        if not long_: break
        bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.data.update()
print('renamed', ren, 'zero-area dropped', dropped)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True)
