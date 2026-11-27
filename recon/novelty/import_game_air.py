# Library copy of a game aircraft as it is (Gunship Helicopter heli.glb, TR-3B triangle.glb; Edgar 2026-11-27: these two look
# good in the game, leave them untouched). The only change: long sliver triangles (rotor blades, tail boom, hull edges) are split
# along their own edges so the Perceptifx clean-mesh rule (PFX-M01 stretched triangles) passes. Splitting a flat triangle along
# its edge adds vertices on the same plane, so the surface, normals, materials, node names and hierarchy stay as they were.
# usage: python3 import_game_air.py in.glb out.glb [--max=0.12]   (max edge as a share of the model's longest side)
import sys, math
import bpy, bmesh
import numpy as np

A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
src, dst = A[0], A[1]
share = float(([a[6:] for a in A if a.startswith('--max=')] or ['0.12'])[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
L = float((P.max(0) - P.min(0)).max()); lim = share * L
before = sum(len(o.data.polygons) for o in meshes); split = 0
for o in meshes:
    me = o.data
    sc = np.array(o.matrix_world.to_scale())
    for _ in range(6):
        bm = bmesh.new(); bm.from_mesh(me)
        long_ = [e for e in bm.edges if np.linalg.norm((np.array(e.verts[0].co) - np.array(e.verts[1].co)) * sc) > lim]
        if not long_: bm.free(); break
        split += len(long_)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
        bmesh.ops.bisect_edges(bm, edges=long_, cuts=1)
        # each split triangle (a, m, b, c) is cut from the new mid point m to its opposite corner: never a zero-area sliver
        for f in list(bm.faces):
            if len(f.verts) != 4: continue
            vs = list(f.verts); best = None
            for i in range(4):
                a, m, b = vs[i - 1], vs[i], vs[(i + 1) % 4]
                u = np.array(m.co) - np.array(a.co); w = np.array(b.co) - np.array(m.co)
                if np.linalg.norm(np.cross(u, w)) < 1e-9 * max(1e-9, np.linalg.norm(u) * np.linalg.norm(w)) * 1e6: best = i
            if best is not None: bmesh.utils.face_split(f, vs[best], vs[(best + 2) % 4])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
        bm.to_mesh(me); bm.free(); me.update()
after = sum(len(o.data.polygons) for o in meshes)
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT')
print('IMPORT', dict(src=src, longest_side=round(L, 3), max_edge=round(lim, 3), edges_split=split, faces_before=before, tris_after=after))
