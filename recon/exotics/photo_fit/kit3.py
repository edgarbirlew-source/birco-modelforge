# Shared helpers for stage3 clean parts: load a stage2 game GLB, raycast the body, recess the skin, lay surface-following parts.
# Blender coords: nose +Y, up +Z. side=+1 works on the front face (rays travel -Y), side=-1 on the rear face (rays travel +Y).
import math, bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

class Car:
    def __init__(self, path):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
        self.root = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY'][0]
        self.body = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('body_shell', 'trim_black', 'lamp_head', 'lamp_tail')]
        self.rebuild()
        self.YN = max(self.face_y(1, 0, z) or -9 for z in np.linspace(0.2, 0.6, 9))
        self.YT = min(self.face_y(-1, 0, z) or 9 for z in np.linspace(0.2, 0.8, 13))
    def rebuild(self):
        bm = bmesh.new()
        for o in self.body:
            t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); m = bpy.data.meshes.new('t'); t.to_mesh(m); bm.from_mesh(m); t.free()
        self.bvh = BVHTree.FromBMesh(bm)
    def face_y(self, side, x, z):
        h = self.bvh.ray_cast(Vector((x, side * 6, z)), Vector((0, -side, 0)))
        return h[0].y if h[0] and side * h[0].y > 0.8 else None   # a ray that crosses the whole car missed this end
    def half_w(self, y, z):
        hs = [self.bvh.ray_cast(Vector((sx * 3, y, z)), Vector((-sx, 0, 0)))[0] for sx in (-1, 1)]
        return min(abs(h.x) for h in hs if h) if all(hs) else None
    def top_z(self, x, y):
        h = self.bvh.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))
        return h[0].z if h[0] else None
    def conform(self, bm, side, poly, off, n=8, flat_y=None):
        """quad poly [(x,z)*4] (counter-clockwise seen from outside) laid on the front/rear face, offset `off` outward (+) or inward (-)"""
        (a, b, c, d) = [np.array(p, float) for p in poly]; vs = {}; new = []
        P = {}; Y = {}
        for i in range(n + 1):
            for k in range(n + 1):
                u, v = i / n, k / n; P[i, k] = p = (1 - v) * ((1 - u) * a + u * b) + v * ((1 - u) * d + u * c)
                Y[i, k] = flat_y if flat_y is not None else self.face_y(side, p[0], p[1])
        good = [y for y in Y.values() if y is not None]; med = float(np.median(good)) if good else (self.YN - 0.3 if side > 0 else self.YT + 0.3)
        for key, y in Y.items():   # a ray that slipped through a gap into the car (or missed) takes the median depth instead
            if y is None or abs(y - med) > 0.12: Y[key] = med
        for (i, k), p in P.items(): vs[i, k] = bm.verts.new(Vector((p[0], Y[i, k] + side * off, p[1])))
        for i in range(n):
            for k in range(n):
                new.append(bm.faces.new((vs[i, k], vs[i + 1, k], vs[i + 1, k + 1], vs[i, k + 1])))
        bm.normal_update()
        if sum(f.normal.y for f in new) * side < 0:
            for f in new: f.normal_flip()
    def recess(self, side, poly, depth, pad=0.004):
        """push the skin inside the quad back by `depth` (into the car) so parts sit in a real opening"""
        def inside(px, pz):
            c = False; m = len(poly)
            for i in range(m):
                (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % m]
                if (z1 > pz) != (z2 > pz) and px < x1 + (pz - z1) * (x2 - x1) / (z2 - z1): c = not c
            return c
        n = 0
        for o in self.body:
            mw = o.matrix_world; inv = mw.inverted()
            for v in o.data.vertices:
                w = mw @ v.co
                if (side > 0 and w.y < self.YN - 0.9) or (side < 0 and w.y > self.YT + 0.9): continue
                if not inside(w.x, w.z): continue
                fy = self.face_y(side, w.x, w.z)
                if fy is not None and abs(w.y - fy) < 0.03: w.y -= side * depth; v.co = inv @ w; n += 1
        return n
    def disc(self, bm, side, x, z, r, off, seg=32, depth=0.0):
        y = self.face_y(side, x, z); y = y if y is not None else (self.YN if side > 0 else self.YT)
        if depth:
            res = bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=r, radius2=r, depth=depth)
        else:
            res = bmesh.ops.create_circle(bm, cap_ends=True, segments=seg, radius=r)
        bmesh.ops.rotate(bm, verts=res['verts'], cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(math.radians(-90 * side), 3, 'X'))
        bmesh.ops.translate(bm, verts=res['verts'], vec=Vector((x, y + side * off, z)))
    def add(self, name, bm, m):
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
        for p in me.polygons: p.use_smooth = False
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.parent = self.root
        ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        for c in ca.data: c.color = (1, 1, 1, 1)
        return ob
    def export(self, out):
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True)
        tris = 0
        for o in bpy.data.objects:
            if o.type == 'MESH': o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        print('TRIS', tris); return tris

def mat(name, rgb, rough=0.4, metal=0.0, emit=None, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 0.6
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    return m

class Photo:
    """pixel -> metres for a straight front/rear photo: body edge pixels give scale, ground row gives z=0; kx scales x to the model's width there"""
    def __init__(self, x0, x1, ground, width_m, kx=1.0):
        self.c = (x0 + x1) / 2; self.s = width_m / (x1 - x0); self.g = ground; self.kx = kx
    def X(self, px): return (px - self.c) * self.s * self.kx
    def Z(self, py): return (self.g - py) * self.s
    def poly(self, pts, mirror=False):
        p = [(self.X(x), self.Z(y)) for x, y in pts]
        if mirror: p = [(-x, z) for x, z in p][::-1]
        return p
