"""Rear shut lines for any car GLB: deck-lid (trunk) seam and rear bumper / fascia break, cut as REAL grooves.

Edgar 2026-11-29: "most of the vehicles are missing the trunk lines and the bumper lines on the back of the cars".
Older builds drew shut lines as thin satin-black tubes laid on the paint; on dark paint they vanish and from the rear
they read as painted on. This tool cuts a groove with crisp walls and real depth into the body paint meshes instead:

  1. Paths come from the car's own surface, not from a template: each line is a planar SECTION of the paint shell
     (deck-lid front edge = section across the deck at v0; lid sides = sections at u = +-w; lid rear edge and bumper
     break = horizontal sections at a height, which follow the tail face and wrap round the corners).  So the same
     spec numbers work on procedural bodies and on photo/scan bodies.
  2. Sections are joined, the lid's corners are filleted in place (radius r) and re-snapped to the surface.
  3. A blade (rectangle `gap` wide, from +1.5 mm outside to -`depth` inside along the surface normal) is swept along
     each path and subtracted from every paint mesh it touches (Blender exact boolean). The groove walls and floor
     take the material `shut_gap` (near-black, rough), so the line is a real shadowed gap with sharp edges.

Spec (JSON, metres, car frame: u = across, v = toward the REAR, z = up, origin = car centre at ground):
  {"paint": "regex on material names",           # which meshes are body paint (default: paint|body)
   "lid":   {"v0": 1.55, "w": 0.62, "z_rear": 0.80, "r": 0.06},    # v0 = lid front edge, w = half width
   "bumper":{"z": 0.55, "wrap": 0.55},          # horizontal break at height z, wraps `wrap` m forward along the sides
   "gap": 0.0045, "depth": 0.009}
Several bumper lines may be given as "bumpers": [...]. Omit "lid" for a car without a trunk (pickup, van, hatch).

Run (needs `pip install bpy`):  python3 tools/vehicles/rear_seams.py in.glb spec.json out.glb [--report r.json]
"""
import json, math, re, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def load(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb, merge_vertices=False)


def car_frame():
    """u, v, z axes in Blender world space + centre. v points to the rear: the end where the tail lamps are
    (materials named *tail*), else the end with the lower roof (cabin is forward of centre on most cars)"""
    pts = []
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    P = np.array(pts); mn, mx = P.min(0), P.max(0); size = mx - mn
    ax = 0 if size[0] > size[1] else 1
    ctr = np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    tail = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        names = ' '.join([m.name.lower() for m in o.data.materials if m] + [o.name.lower()])
        if re.search(r'tail|brake|rear_lamp|lamp_rear|taillight', names) and not re.search(r'tailpipe|exhaust', names):
            M = o.matrix_world
            vs = o.data.vertices; st = max(1, len(vs) // 200)
            tail += [(M @ vs[i].co)[ax] for i in range(0, len(vs), st)]
    if tail:
        sgn = 1.0 if np.mean(tail) > ctr[ax] else -1.0
    else:
        sgn = -1.0
    v = np.zeros(3); v[ax] = sgn
    u = np.cross(v, [0, 0, 1.0]); u /= np.linalg.norm(u)
    return ctr, u, v, np.array([0, 0, 1.0]), size[ax] / 2


class Car:
    def __init__(self, spec):
        self.spec = spec
        self.ctr, self.U, self.V, self.Z, self.half = car_frame()
        rx = re.compile(spec.get('paint', r'paint|body'), re.I)
        skip = re.compile(spec.get('skip', r'livery|glass|lamp|light|chrome|tyre|tire|wheel|plate|mech|trim|black|interior'), re.I)
        self.paint = []
        if spec.get('objects'):                  # explicit object-name regex wins (e.g. a satin-black tail panel)
            ro = re.compile(spec['objects'], re.I)
            self.paint = [o for o in bpy.context.scene.objects if o.type == 'MESH' and ro.fullmatch(o.name)]
        for o in ([] if self.paint else bpy.context.scene.objects):
            if o.type != 'MESH' or not o.data.materials: continue
            mats = [m.name for m in o.data.materials if m]
            if any(rx.search(m) for m in mats) and not skip.search(o.name) and not all(skip.search(m) for m in mats):
                self.paint.append(o)
        if not self.paint: raise SystemExit('no paint meshes matched ' + rx.pattern)
        bm = bmesh.new()
        for o in self.paint:
            t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
            me = bpy.data.meshes.new('t'); t.to_mesh(me); bm.from_mesh(me); t.free(); bpy.data.meshes.remove(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        self.bm = bm; self.bvh = BVHTree.FromBMesh(bm)

    def w(self, u, v, z):                       # car frame -> world
        return self.ctr + self.U * u + self.V * v + self.Z * z

    def c(self, p):                             # world -> car frame
        d = np.asarray(p) - self.ctr
        return np.array([d @ self.U, d @ self.V, d @ self.Z])

    def section(self, origin, normal):
        """all segments of the paint shell cut by a plane -> list of (a, b) world points"""
        bm = self.bm.copy()
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                   plane_co=Vector(origin), plane_no=Vector(normal))
        cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        segs = [(np.array(e.verts[0].co), np.array(e.verts[1].co)) for e in cut]
        bm.free(); return segs

    def nearest(self, p):
        loc, nrm, _, _ = self.bvh.find_nearest(Vector(tuple(map(float, p))))
        return np.array(loc), np.array(nrm)


def chain(segs, keep, order_key):
    """keep segments whose midpoint passes keep(), sample their points, order by order_key -> polyline (world)"""
    pts = []
    for a, b in segs:
        if keep((a + b) / 2):
            pts += [a, b]
    if not pts: return None
    P = np.unique(np.round(np.array(pts), 5), axis=0)
    return P[np.argsort([order_key(p) for p in P])]


def envelope(car, segs, keep, bin_axis, pick_axis, order_sign=1, step=0.01):
    """outer skin only: bin the kept section points along bin_axis and keep the extreme (max) of pick_axis in each
    bin, ordered along bin_axis -> world polyline. Avoids zig-zags between stacked layers / the deck's own contour."""
    C = np.array([car.c(p) for ab in segs for p in ab]) if segs else np.zeros((0, 3))
    C = C[[keep(c) for c in C]] if len(C) else C
    if len(C) == 0: return None
    b = np.round(C[:, bin_axis] / step).astype(int); out = []
    for k in np.unique(b):
        q = C[b == k]; out.append(q[np.argmax(q[:, pick_axis])])
    O = np.array(out); O = O[np.argsort(order_sign * O[:, bin_axis])]
    return np.array([car.w(*p) for p in O])


def resample(P, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(d[-1] / step) + 1); t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1)


def smooth(P, it=3, closed=False):
    P = P.copy()
    for _ in range(it):
        Q = P.copy()
        if closed:
            Q = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        else:
            Q[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        P = Q
    return P


def side_profile(car, u, v0, zlo, zhi=9.0, tail_only=False):
    """outer skin of the section at u (car frame), from the deck at v0 round the tail down to zlo (ordered)"""
    segs = car.section(car.w(u, 0, 0), car.U)
    C = np.array([car.c((a + b) / 2) for a, b in segs]) if segs else np.zeros((0, 3))
    sel = C[(C[:, 1] >= v0 - 0.01) & (C[:, 2] >= zlo - 0.01) & (C[:, 2] <= zhi + 0.01)] if len(C) else C
    if len(sel) == 0: raise SystemExit('lid side section empty at u=%.2f' % u)
    out = []
    if not tail_only:
        vb = np.round(sel[:, 1], 2)
        for vv in np.unique(vb):
            q = sel[vb == vv]; out.append(q[np.argmax(q[:, 2])])
    zb = np.round(sel[:, 2], 2)
    for zz in np.unique(zb):
        q = sel[zb == zz]; out.append(q[np.argmax(q[:, 1])])
    O = np.unique(np.round(np.array(out), 3), axis=0)
    if tail_only:
        O = O[np.argsort(-O[:, 2])]               # top of the tail face down
    else:
        piv = np.array([0, v0, zlo])
        ang = np.arctan2(O[:, 2] - piv[2], O[:, 1] - piv[1])
        O = O[np.argsort(-ang)]                   # from the deck (high angle) round to the tail face (low angle)
    keep = [O[0]]
    for p in O[1:]:
        if np.linalg.norm(p - keep[-1]) > 0.004: keep.append(p)
    return np.array(keep)


def tail_cross(car, z, u_from, u_to):
    """horizontal run across the tail face at height z from u_from to u_to (car frame, rearmost skin)"""
    segs = car.section(car.w(0, 0, z), car.Z)
    lo, hi = sorted((u_from, u_to))
    vmax = max(car.c((a + b) / 2)[1] for a, b in segs)
    E = envelope(car, segs, lambda c: lo - 0.005 <= c[0] <= hi + 0.005 and c[1] > vmax - 0.25, 0, 1, 1 if u_to > u_from else -1)
    return None if E is None else np.array([car.c(p) for p in E])


def lid_path(car, L):
    """deck-lid outline: front edge across the deck at v0, sides at u=+-w running back over the deck and down the tail
    face to z_rear, rear edge across the tail face at z_rear. Returns a closed polyline (world)."""
    v0, w, zr, rad = L['v0'], L['w'], L['z_rear'], L.get('r', 0.05)
    top = lambda p: car.c(p)[2]
    # front edge: plane v = v0, keep the top skin within |u| <= w
    segs = car.section(car.w(0, v0, 0), car.V)
    zs = {}
    for a, b in segs:
        m = car.c((a + b) / 2)
        if abs(m[0]) <= w + 0.02:
            k = round(m[0], 2); zs[k] = max(zs.get(k, -9), m[2])
    zmax_front = max(zs.values()) if zs else 9
    front = envelope(car, segs, lambda c: abs(c[0]) <= w and c[2] > zmax_front - 0.25, 0, 2, 1)
    step = L.get('step')                      # {'z': z_step, 'w': w_tail}: lid narrows on the tail face (between lamps)
    sides = []
    for s in (1, -1):
        if step:
            up = side_profile(car, s * w, v0, step['z'])
            cross = tail_cross(car, step['z'], s * w, s * step['w'])
            low = side_profile(car, s * step['w'], v0, zr, zhi=step['z'], tail_only=True)
            pts = np.vstack([p for p in (up, cross, low) if p is not None and len(p)])
        else:
            pts = side_profile(car, s * w, v0, zr)
        sides.append(np.array([car.w(*p) for p in pts]))
    # rear edge: horizontal plane z = zr on the tail face within |u| <= w
    segs = car.section(car.w(0, 0, zr), car.Z)
    vmax = max(car.c((a + b) / 2)[1] for a, b in segs)
    wr = step['w'] if step else w
    rear = envelope(car, segs, lambda c: abs(c[0]) <= wr and c[1] > vmax - 0.25, 0, 1, -1)
    if front is None or rear is None: raise SystemExit('lid front/rear section empty')
    if L.get('open_bottom'):                  # the bumper break forms the lid's bottom edge: U-shaped open path
        R, Lf = sides[0], sides[1][::-1]
        P = resample(np.vstack([R[::-1], front[::-1], Lf[::-1]]), 0.004)
        n_it = max(2, int((rad / 0.004) ** 2 / 2))
        P = smooth(P, min(n_it, 400), closed=False)
        return np.array([car.nearest(p)[0] for p in P]), False
    # loop: front (u: -w -> +w), right side (+w) front -> rear, rear (u: +w -> -w), left side rear -> front
    R, Lf = sides[0], sides[1][::-1]
    loop = np.vstack([front, R, rear, Lf])
    loop = resample(loop, 0.004)
    # fillet the corners: smooth in car-frame then snap back to the surface
    n_it = max(2, int((rad / 0.004) ** 2 / 2))
    loop = smooth(loop, min(n_it, 400), closed=True)
    loop = np.array([car.nearest(p)[0] for p in loop])
    return loop, True


def bumper_path(car, B):
    """horizontal break at height z round the tail, wrapping `wrap` m forward along each side"""
    z, wrap = B['z'], B.get('wrap', 0.45)
    segs = car.section(car.w(0, 0, z), car.Z)
    if not segs: raise SystemExit('bumper section empty at z=%.2f' % z)
    C = np.array([car.c((a + b) / 2) for a, b in segs])
    vmax = C[:, 1].max()
    C = C[C[:, 1] > vmax - wrap]
    # outermost ring only: for each u bin keep the rearmost, for each v bin keep the widest (both sides)
    out = []
    ub = np.round(C[:, 0], 2)
    for uu in np.unique(ub):
        q = C[ub == uu]; out.append(q[np.argmax(q[:, 1])])
    vb = np.round(C[:, 1], 2)
    for vv in np.unique(vb):
        q = C[vb == vv]
        out.append(q[np.argmax(q[:, 0])]); out.append(q[np.argmin(q[:, 0])])
    O = np.unique(np.round(np.array(out), 3), axis=0)
    piv = np.array([0, vmax - wrap - 0.3, z])
    ang = np.arctan2(O[:, 1] - piv[1], O[:, 0] - piv[0])
    O = O[np.argsort(ang)]
    keep = [O[0]]
    for p in O[1:]:
        if np.linalg.norm(p - keep[-1]) > 0.004: keep.append(p)
    P = resample(np.array([car.w(*p) for p in keep]), 0.004)
    P = smooth(P, 20)
    P = np.array([car.nearest(p)[0] for p in P])
    return P, False


def blade(car, P, closed, gap, depth, out=0.0015):
    """sweep a rectangle (gap wide, +out .. -depth along the surface normal) along P -> closed mesh object"""
    n = len(P); V = []; F = []
    for i in range(n):
        p, nr = car.nearest(P[i])
        a = P[(i + 1) % n] if closed or i < n - 1 else P[i]
        b = P[i - 1] if closed or i > 0 else P[i]
        t = a - b; t /= (np.linalg.norm(t) + 1e-12)
        nr = nr - t * (nr @ t); nr /= (np.linalg.norm(nr) + 1e-12)
        bi = np.cross(t, nr)
        for (s, d) in ((-1, out), (1, out), (1, -depth), (-1, -depth)):
            V.append(p + bi * s * gap / 2 + nr * d)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(4):
            k2 = (k + 1) % 4
            F.append((4 * i + k, 4 * i + k2, 4 * j + k2, 4 * j + k))
    if not closed:
        F.append((3, 2, 1, 0)); F.append((4 * (n - 1), 4 * (n - 1) + 1, 4 * (n - 1) + 2, 4 * (n - 1) + 3))
    me = bpy.data.meshes.new('blade'); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    me.validate()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('blade', me); bpy.context.scene.collection.objects.link(o)
    return o


def gap_material():
    m = bpy.data.materials.get('shut_gap') or bpy.data.materials.new('shut_gap')
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1)
    bsdf.inputs['Roughness'].default_value = 0.85
    return m


def on_mesh(o, P, tol=0.004):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bv = BVHTree.FromBMesh(bm); bm.free()
    for p in P[:: max(1, len(P) // 300)]:
        loc, _, _, d = bv.find_nearest(Vector(tuple(map(float, p))))
        if loc is not None and d < tol: return True
    return False


def cut(car, blades, paths):
    mat = gap_material()
    for b in blades:
        b.data.materials.append(mat); b.hide_render = True
    report = []
    for o in car.paint:
        mn = np.array([min((o.matrix_world @ Vector(c))[k] for c in o.bound_box) for k in range(3)])
        mx = np.array([max((o.matrix_world @ Vector(c))[k] for c in o.bound_box) for k in range(3)])
        nf0 = len(o.data.polygons)
        used = 0
        keep_me = o.data.copy()
        for b, P in zip(blades, paths):
            B = np.array([b.matrix_world @ v.co for v in b.data.vertices])
            if (B.max(0) < mn - 0.01).any() or (B.min(0) > mx + 0.01).any(): continue
            if not on_mesh(o, P): continue
            if mat.name not in [m.name for m in o.data.materials if m]: o.data.materials.append(mat)
            md = o.modifiers.new('seam', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
            md.object = b; md.use_hole_tolerant = True
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name); used += 1
        if used and len(o.data.polygons) < 0.95 * nf0:      # boolean failed on this mesh: keep the original
            o.data = keep_me; report.append({'mesh': o.name, 'faces_before': nf0, 'reverted': True}); continue
        if used: report.append({'mesh': o.name, 'faces_before': nf0, 'faces_after': len(o.data.polygons), 'blades': used})
    for b in blades: bpy.data.objects.remove(b)
    return report


def drop_old_lines(car, spec):
    """replaced part: delete the old laid-on shut-line tube faces behind the lid's front edge (they would double the
    new groove). Object regex `old_lines` (default shut_lines); only faces with v > v0 - 3 cm go. Returns a log."""
    L = spec.get('lid'); B = spec.get('bumpers', [spec['bumper']] if spec.get('bumper') else [])
    if not L and not B: return []
    vcut = (L['v0'] if L else car.half - max(b.get('wrap', 0.45) for b in B)) - 0.03
    rx = re.compile(spec.get('old_lines', r'shut_lines'), re.I); log = []
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and rx.fullmatch(o.name)]:
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
        dead = [f for f in bm.faces if car.c(M @ f.calc_center_median())[1] > vcut]
        n0 = len(bm.faces); bmesh.ops.delete(bm, geom=dead, context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(o.data); bm.free()
        log.append({'mesh': o.name, 'faces_before': n0, 'faces_removed': len(dead), 'rule': 'v > %.3f' % vcut})
    return log


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    glb, spec_p, out = a[0], a[1], a[2]
    spec = json.load(open(spec_p))
    load(glb)
    car = Car(spec)
    gap, depth = spec.get('gap', 0.0055), spec.get('depth', 0.012)
    paths = []
    if spec.get('lid'): paths.append(('lid',) + lid_path(car, spec['lid']))
    for i, B in enumerate(spec.get('bumpers', [spec['bumper']] if spec.get('bumper') else [])):
        paths.append(('bumper%d' % i,) + bumper_path(car, B))
    blades = [blade(car, P, cl, gap, depth) for _, P, cl in paths]
    rep = cut(car, blades, [P for _, P, _ in paths])
    removed = drop_old_lines(car, spec)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=False)
    R = {'in': glb, 'out': out, 'spec': spec, 'paths': {k: len(P) for k, P, _ in paths}, 'cuts': rep,
         'paint_meshes': [o.name for o in car.paint], 'removed_old_lines': removed}
    if '--report' in a: json.dump(R, open(a[a.index('--report') + 1], 'w'), indent=1)
    print(json.dumps(R)[:2000])


if __name__ == '__main__':
    main()
