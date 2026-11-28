# Shared mesh helpers for the procedural vehicle builds (sedan base and its kits).
# Same helpers as recon/hotrod/hr_g7.py, split out so the sedan base, its kits and later bodies (cruiser, coupe) reuse them.
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from scipy.interpolate import PchipInterpolator

SC = None; COLL = None
TRIS = {}
MATS = {}


def reset():
    global SC, COLL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SC = bpy.context.scene; COLL = SC.collection
    TRIS.clear(); MATS.clear()
    return SC


def s2l(c):
    c = c / 255.0; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, rgb, metal=0.0, rough=0.5, emit=None, coat=0.0, estr=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[s2l(c) for c in rgb], 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    if emit:
        b.inputs['Emission Color'].default_value = (*[s2l(c) for c in emit], 1); b.inputs['Emission Strength'].default_value = estr
    MATS[name] = m; return m


def obj(name, V, F, matnames, mi=None, smooth=True, parent=None, sharp=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    for n in matnames: me.materials.append(MATS[n])
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, dtype=np.int32))
    me.validate(clean_customdata=False); me.update()
    o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    if smooth:
        me.shade_smooth()
        if sharp:
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                bpy.ops.object.shade_auto_smooth(angle=math.radians(sharp))
    if parent: o.parent = parent
    TRIS[name] = TRIS.get(name, 0) + sum(len(f) - 2 for f in F)
    return o


def grid_faces(nr, nc, closed_c=True, closed_r=False, off=0):
    F = []
    for r in range(nr - 1 + (1 if closed_r else 0)):
        r1 = (r + 1) % nr
        for c in range(nc if closed_c else nc - 1):
            c1 = (c + 1) % nc
            F.append((off + r * nc + c, off + r * nc + c1, off + r1 * nc + c1, off + r1 * nc + c))
    return F


def loft(rings, cap0=False, cap1=False, closed_c=True):
    R = np.asarray(rings, float); nr, nc = R.shape[:2]; V = list(R.reshape(-1, 3)); F = grid_faces(nr, nc, closed_c)
    if cap0: c = len(V); V.append(R[0].mean(0)); F += [(c, (i + 1) % nc, i) for i in range(nc)]
    if cap1: c = len(V); V.append(R[-1].mean(0)); o = (nr - 1) * nc; F += [(c, o + i, o + (i + 1) % nc) for i in range(nc)]
    return np.array(V), F


def lathe(prof, seg, axis='y'):
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False); rings = []
    for r, a in prof:
        if axis == 'y': rings.append(np.c_[r * np.cos(t), np.full(seg, a), r * np.sin(t)])
        elif axis == 'z': rings.append(np.c_[r * np.cos(t), r * np.sin(t), np.full(seg, a)])
        else: rings.append(np.c_[np.full(seg, a), r * np.cos(t), r * np.sin(t)])
    return loft(rings)


def xf(V, R=None, t=(0, 0, 0)):
    V = np.asarray(V, float)
    if R is not None: V = V @ np.asarray(R).T
    return V + np.asarray(t)


def rotm(axis, ang):
    return np.array(Matrix.Rotation(ang, 3, axis))


def tube(path, r, seg=12, cap=True):
    P_ = np.asarray(path, float); n = len(P_); rings = []
    T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    up = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.cross(T[0], up); N /= np.linalg.norm(N)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    for i in range(n):
        if i: N = N - T[i] * (N @ T[i]); N /= np.linalg.norm(N)
        B = np.cross(T[i], N); rr = r[i] if np.ndim(r) else r
        rings.append(P_[i] + rr * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B))
    return loft(rings, cap, cap)


def weld(V, F, tol=1e-7):
    V = np.asarray(V); key = np.round(V / max(tol, 1e-9)).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1); F2 = []
    for f in F:
        g = [int(inv[i]) for i in f]
        g2 = [x for k, x in enumerate(g) if x != g[k - 1]]
        if len(set(g2)) >= 3: F2.append(tuple(g2))
    return V[idx], F2


def rbox(c, size, rad, n=6):
    m = max(4, n); u = np.linspace(-1, 1, m + 1); V = []; F = []
    hx, hy, hz = np.asarray(size, float) / 2; r = min(rad, hx, hy, hz)
    for ax in range(3):
        for s in (-1, 1):
            off = len(V)
            for i in u:
                for j in u:
                    p = [0, 0, 0]; p[ax] = s; p[(ax + 1) % 3] = i; p[(ax + 2) % 3] = j; V.append(p)
            for i in range(m):
                for j in range(m):
                    a, b, cc, d = off + i * (m + 1) + j, off + (i + 1) * (m + 1) + j, off + (i + 1) * (m + 1) + j + 1, off + i * (m + 1) + j + 1
                    F.append((a, b, cc, d) if s > 0 else (a, d, cc, b))
    V = np.array(V, float); h = np.array([hx, hy, hz]); inner = h - r
    P_ = V * h; q = np.clip(P_, -inner, inner); d = P_ - q; L = np.linalg.norm(d, axis=1); L[L < 1e-9] = 1
    P_ = q + d / L[:, None] * r
    return weld(P_ + np.asarray(c), F)


def merge(*parts):
    V = []; F = []; o = 0
    for v, f in parts:
        V.append(np.asarray(v, float)); F += [tuple(i + o for i in ff) for ff in f]; o += len(v)
    return np.concatenate(V), F


def mirror_x(V, F):
    return np.asarray(V) * [-1, 1, 1], [tuple(reversed(f)) for f in F]


def both(VF):
    return merge(VF, mirror_x(*VF))


def P(keys):
    k = np.array(sorted(keys), float); return PchipInterpolator(k[:, 0], k[:, 1], extrapolate=True)


def patch(G, thick=0.0, nrm=None):
    """G: (nr, nc, 3) surface grid -> V,F. With thick>0 and nrm (nr,nc,3 outward), a closed thin slab (front, back, rim)."""
    nr, nc = G.shape[:2]
    if not thick:
        return G.reshape(-1, 3), grid_faces(nr, nc, closed_c=False)
    A = G; B = G - nrm * thick
    V = np.r_[A.reshape(-1, 3), B.reshape(-1, 3)]; off = nr * nc
    F = grid_faces(nr, nc, closed_c=False) + [tuple(reversed(f)) for f in grid_faces(nr, nc, closed_c=False, off=off)]
    ring = [(0, c) for c in range(nc)] + [(r, nc - 1) for r in range(1, nr)] + [(nr - 1, c) for c in range(nc - 2, -1, -1)] + [(r, 0) for r in range(nr - 2, 0, -1)]
    idx = [r * nc + c for r, c in ring]
    for k in range(len(idx)):
        a, b = idx[k], idx[(k + 1) % len(idx)]
        F.append((b, a, a + off, b + off))
    return V, F


def clean_mesh(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bm.to_mesh(o.data); bm.free(); o.data.update()


def bake_ao(fixed=None, samples=64, smooth=0):
    """ambient occlusion -> vertex colour (grey 0.38..1). fixed: {object name: shade} for parts laid on the paint
    (glass, lamp lenses, trim): a bake would see them as shut in (hot rod v4 lesson), so they get a set shade.
    smooth: neighbour-averaging passes over each baked mesh (cruiser hi-poly 2026-11-27: at ~400k triangles single noisy
    dark vertices on long thin loft triangles showed as dark streaks on the doors)."""
    fixed = fixed or {}
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = samples
    meshes = [o for o in SC.objects if o.type == 'MESH']
    for o in meshes:
        o.data.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); o.data.color_attributes.active_color = o.data.color_attributes['Col']
    SC.world = bpy.data.worlds.new('w')
    for o in meshes:
        ca = o.data.color_attributes['Col']; n = len(ca.data); a = np.ones(n * 4)
        shade = next((v for k, v in fixed.items() if o.name.startswith(k)), None)
        if shade is None:
            for s in SC.objects: s.select_set(False)
            o.select_set(True); bpy.context.view_layer.objects.active = o
            SC.render.bake.target = 'VERTEX_COLORS'; SC.cycles.bake_type = 'AO'
            bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
            ca.data.foreach_get('color', a); a = a.reshape(-1, 4)
            g = 0.38 + 0.62 * a[:, 0] ** 0.8
            if smooth and len(o.data.edges):
                E = np.zeros(len(o.data.edges) * 2, int); o.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
                deg = np.bincount(E.ravel(), minlength=n).astype(float)
                for _ in range(smooth):
                    acc = np.bincount(E[:, 0], g[E[:, 1]], n) + np.bincount(E[:, 1], g[E[:, 0]], n)
                    g = np.where(deg > 0, 0.5 * g + 0.5 * acc / np.maximum(deg, 1), g)
        else:
            a = a.reshape(-1, 4); g = np.full(len(a), shade)
        a[:, 0] = a[:, 1] = a[:, 2] = g; a[:, 3] = 1; ca.data.foreach_set('color', a.reshape(-1))


def drop_loose(o, min_faces=8):
    """remove stray pieces a boolean can leave (zero-area slivers): connected parts with fewer than min_faces faces"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])          # boolean n-gons: triangulate here, so export cannot leave slivers
    thin = [f for f in bm.faces if f.calc_area() < 1e-8]
    if thin: bmesh.ops.delete(bm, geom=thin, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.faces.ensure_lookup_table()
    seen = set(); kill = []
    for f in bm.faces:
        if f.index in seen: continue
        comp = []; stack = [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        if len(comp) < min_faces or sum(g.calc_area() for g in comp) < 1e-5: kill += comp
    if kill: bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(kill)
