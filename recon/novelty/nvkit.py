# Shared kit for the Cross Country Chaos novelty vehicles (groovy van, shaggy dog van, hot dog car, stone age roller),
# built the hot rod / police / muscle coupe way: clean analytic surfaces, real separate parts, lamp kit, baked AO, no textures.
#
# What is here:
#   box_body(...)   one-skin van body lofted from rounded-rectangle sections with tight corners, a crisp belt crease
#                   (greenhouse leans in above it) and end turn-overs; window cells tagged on the grid so they open exactly
#   arch_cut()      wheel wells by exact boolean (cutter material = wheel_well_satin)
#   open_tagged()   lift the tagged window cells out of the skin -> glass panes + rubber gasket round each hole
#   wheel()         tyre + rim + hub cap (dish / chrome / white wall) lathed about x
#   Hits / kit_on() put lamp-kit parts on the body by ray cast
#   finish()        clean, AO bake, features file, export
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z): the game frame.
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, rbox, merge, mirror_x, obj, mat, patch, grid_faces
import lampkit as LK


def args():
    A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = [a for a in A if a.endswith('.glb')][0]
    q = float(([a[4:] for a in A if a.startswith('--q=')] or ['1.0'])[0])
    return out, q, '--noao' not in A, A


def tube(path, r, seg=12, cap=True, step=0.25):
    """mfgeom.tube with long straight runs split (stretched triangles, PFX-M01)"""
    P_ = np.asarray(path, float); out = [P_[0]]; rr = [r[0]] if np.ndim(r) else None
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / step)))
        for j in range(1, k + 1):
            out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
            if rr is not None: rr.append(r[i - 1] + (r[i] - r[i - 1]) * j / k)
    return G.tube(np.array(out), rr if rr is not None else r, seg, cap)


def sbox(c, size, step=0.2):
    """box split so no edge is longer than step (PFX-M01 thin-triangle rule)"""
    hx, hy, hz = np.asarray(size, float) / 2
    nx, ny, nz = [max(1, int(math.ceil(2 * h / step))) for h in (hx, hy, hz)]
    V = []; F = []
    def face(o, u, v, nu, nv):
        base = len(V)
        for i in range(nu + 1):
            for j in range(nv + 1): V.append(o + u * i / nu + v * j / nv)
        for i in range(nu):
            for j in range(nv):
                a = base + i * (nv + 1) + j; F.append((a, a + nv + 1, a + nv + 2, a + 1))
    c = np.asarray(c, float); ex, ey, ez = np.array([2 * hx, 0, 0]), np.array([0, 2 * hy, 0]), np.array([0, 0, 2 * hz])
    lo = c - [hx, hy, hz]; hi = c + [hx, hy, hz]
    face(lo, ey, ex, ny, nx); face(np.array([lo[0], lo[1], hi[2]]), ex, ey, nx, ny)          # bottom, top
    face(lo, ex, ez, nx, nz); face(np.array([lo[0], hi[1], lo[2]]), ez, ex, nz, nx)          # back, front
    face(lo, ez, ey, nz, ny); face(np.array([hi[0], lo[1], lo[2]]), ey, ez, ny, nz)          # left, right
    return G.weld(np.array(V), F, 1e-6)


def chaikin(P_, it=2, closed=True):
    P_ = np.asarray(P_, float)
    for _ in range(it):
        Q = []
        n = len(P_)
        rng = range(n) if closed else range(n - 1)
        if not closed: Q.append(P_[0])
        for i in rng:
            a, b = P_[i], P_[(i + 1) % n]; Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        if not closed: Q.append(P_[-1])
        P_ = np.array(Q)
    return P_


# ------------------------------------------------------------------ box body
class BoxBody:
    """Van-type one-skin body. Section at y: rounded rectangle with bottom radius rb, top radius rt, vertical slab side up to the
    belt crease zbelt, greenhouse leaning in by tum at the roof, end turn-overs of radius re_front / re_rear.
    keys: dict of name -> [(y, value)] profiles (w, zb, zt, zbelt, tum, rt, rb). Stations: list of y (nose first is fine)."""

    def __init__(self, keys, y_front, y_rear, re_front=0.06, re_rear=0.06, n=(5, 5, 8, 10, 5, 7), crease_out=0.006,
                 re_top_front=None):
        self.k = {k: P(v) for k, v in keys.items()}
        self.yf, self.yr = y_front, y_rear; self.ref, self.rer = re_front, re_rear
        self.n = n; self.cout = crease_out; self.ret = re_top_front

    def par(self, y):
        g = {k: float(f(y)) for k, f in self.k.items()}
        # end turn-overs: shrink the section on a quarter circle over the last re of length
        for ye, re, sgn in ((self.yf, self.ref, 1), (self.yr, self.rer, -1)):
            d = (ye - y) * sgn
            if d < re:
                s = re - math.sqrt(max(re * re - (re - max(d, 0)) ** 2, 0))
                g['w'] -= s; g['zb'] += s * 0.8
                g['zt'] -= s * (1.0 if sgn > 0 and self.ret is None else (self.ret if sgn > 0 else 1.0))
                g['rt'] = max(0.004, g['rt'] - s * 0.5); g['rb'] = max(0.004, g['rb'] - s * 0.5)
        return g

    def half(self, y):
        """right half from bottom centre to top centre; returns points (x, z) and region tags per point"""
        g = self.par(y); w, zb, zt, zbl, tum, rt, rb = g['w'], g['zb'], g['zt'], g['zbelt'], g['tum'], g['rt'], g['rb']
        nbf, nba, nls, nus, nta, ntf = self.n
        zbl = min(max(zbl, zb + rb + 0.01), zt - rt - 0.01)
        pts = []; tag = []
        for t in np.linspace(0, 1, nbf, endpoint=False): pts.append((t * (w - rb), zb)); tag.append('bot')
        for a in np.linspace(-math.pi / 2, 0, nba, endpoint=False): pts.append((w - rb + rb * math.cos(a), zb + rb + rb * math.sin(a))); tag.append('barc')
        co = self.cout
        for t in np.linspace(0, 1, nls, endpoint=False):
            z = zb + rb + t * (zbl - zb - rb)
            bulge = co * math.sin(math.pi * min(1, t * 1.0)) * 0.3 + co * t ** 3          # slab side, rising to the crease lip
            pts.append((w + bulge, z)); tag.append('low')
        for t in np.linspace(0, 1, nus, endpoint=False):
            pts.append((w + co * (1 - t) ** 6 - tum * t, zbl + t * (zt - rt - zbl))); tag.append('up')
        x0 = w - tum - rt
        for a in np.linspace(0, math.pi / 2, nta, endpoint=False): pts.append((x0 + rt * math.cos(a), zt - rt + rt * math.sin(a))); tag.append('tarc')
        for t in np.linspace(0, 1, ntf, endpoint=False): pts.append((x0 * (1 - t), zt)); tag.append('top')
        pts.append((0.0, zt)); tag.append('top')
        return np.array(pts), tag

    def side(self, y, z, s=1, off=0.0):
        """point on the slab side / greenhouse at (y, z), right side s=1 or left s=-1, with its outward normal"""
        h, tag = self.half(y)
        idx = [i for i, t in enumerate(tag) if t in ('barc', 'low', 'up', 'tarc')]
        H = h[idx]; k = np.argsort(H[:, 1]); H = H[k]
        x = float(np.interp(z, H[:, 1], H[:, 0]))
        dz = 0.01; x1 = float(np.interp(z + dz, H[:, 1], H[:, 0])); x0 = float(np.interp(z - dz, H[:, 1], H[:, 0]))
        n = np.array([2 * dz, 0.0, -(x1 - x0)]); n /= np.linalg.norm(n)
        p = np.array([x, y, z]) + n * off
        return p * [s, 1, 1], n * [s, 1, 1]

    def ring(self, y):
        h, tag = self.half(y)
        R = list(h) + [(-x, z) for x, z in h[::-1][1:-1]]
        T = [(t, 1) for t in tag] + [(t, -1) for t in tag[::-1][1:-1]]
        R = np.array(R); return np.c_[R[:, 0], np.full(len(R), y), R[:, 1]], T

    def build(self, stations, cell_tag=None):
        """loft over stations (descending y = nose first). cell_tag(y0, y1, tagA, tagB, side) -> material index or 0.
        Returns V, F, mi (material index per face)"""
        st = sorted(set(np.round(stations, 5)), reverse=True)
        rings = []; T = None
        for y in st:
            r, T = self.ring(y); rings.append(r)
        V, F = loft(rings, cap0=True, cap1=True)
        nc = len(rings[0]); mi = []
        for f in F:
            if len(f) == 3: mi.append(0); continue
            r0 = f[0] // nc; c0 = f[0] % nc; c1 = f[1] % nc
            y0, y1 = st[r0], st[r0 + 1]
            m = 0
            if cell_tag is not None:
                m = cell_tag(y0, y1, T[c0], T[c1], V[f[0]], V[f[2]])
            mi.append(m)
        self.stations = st; self.nc = nc; self.tags = T
        return V, F, mi


# ------------------------------------------------------------------ assembly helpers
class Hits:
    def __init__(self, V, F):
        self.bvh = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])

    def hit(self, p, d, dist=20.0):
        loc, n, _, _ = self.bvh.ray_cast(Vector(p), Vector(d), dist)
        if loc is None: return None, None
        n = np.array(n); d = np.asarray(d, float)
        if n @ d > 0: n = -n
        return np.array(loc), n

    def on(self, p, d, off=0.0):
        q, n = self.hit(p, d)
        if q is None: return np.asarray(p, float), -np.asarray(d, float)
        return q + n * off, n


def add_kit(out, Pp, c, n, up=(0, 0, 1), rename=None):
    for k, vfs in Pp.items():
        kk = rename.get(k, k) if rename else k
        for vf in vfs: out.setdefault(kk, []).append(LK.place(vf, c, n, up))


def boolean(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = cutter; m.material_mode = 'TRANSFER'
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)


def cyl_cutter(name, y, z, R, x0, x1, n=96, matname='wheel_well_satin', flat_z=None):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    Pc = np.c_[y + R * np.cos(a), z + R * np.sin(a)]
    if flat_z is not None: Pc[:, 1] = np.maximum(Pc[:, 1], flat_z)
    Vc = [(x0, py, pz) for py, pz in Pc] + [(x1, py, pz) for py, pz in Pc]
    Fc = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    c = obj(name, Vc, Fc, [matname], smooth=False)
    _m = bmesh.new(); _m.from_mesh(c.data); bmesh.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
    return c


def arch_cut(o, wheels, R, x_in, x_out, zlift=0.02, n=96):
    """wheels: [(y, z)]; cut a round well each side from |x| = x_in to x_out"""
    for (y, z) in wheels:
        for s in (-1, 1):
            x0, x1 = sorted((s * x_in, s * x_out))
            c = cyl_cutter('arch_cutter', y, z + zlift, R, x0, x1, n)
            boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('arch_cutter', None)
    tidy(o)


def belt_split(o, z, below, above, y_min=None, y_max=None):
    """Cut the skin exactly along the plane z (release review 2026-11-29: the green/teal edge was a sawtooth where coarse
    corner faces crossed the belt). Faces in slots `below`/`above` are then re-assigned by which side of z they lie on,
    optionally only between y_min and y_max."""
    names = [m.name for m in o.data.materials]; ib, ia = names.index(below), names.index(above)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
    for f in bm.faces:
        if f.material_index not in (ib, ia): continue
        c = f.calc_center_median()
        if (y_min is not None and c.y < y_min) or (y_max is not None and c.y > y_max): continue
        f.material_index = ia if c.z >= z else ib
    bm.to_mesh(o.data); bm.free(); o.data.update()


def tidy(o, dist=1e-4):
    _m = bmesh.new(); _m.from_mesh(o.data)
    bmesh.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    for _ in range(3): bmesh.ops.dissolve_degenerate(_m, dist=dist, edges=_m.edges[:])
    bmesh.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    _m.faces.ensure_lookup_table()
    k = [f for f in _m.faces if f.calc_area() < 1e-7 or (f.calc_area() < 1e-4 and any(len(e.link_faces) > 2 for e in f.edges))]
    if k: bmesh.ops.delete(_m, geom=k, context='FACES')
    bmesh.ops.delete(_m, geom=[v for v in _m.verts if not v.link_faces], context='VERTS')
    _m.to_mesh(o.data); _m.free(); o.data.update(); G.drop_loose(o)


def open_tagged(o, slot_names, inset=0.008, gasket_r=0.014, gasket_mat='rubber_gasket_black', glass_mats=None, parent=None,
                chaikin_it=1):
    """faces whose material is one of slot_names are lifted out of the skin: each becomes a glass pane (inset towards the inside)
    and its hole gets a rubber gasket tube running round the boundary. Returns {slot: (glass obj)}"""
    me = o.data; names = [m.name for m in me.materials]
    res = {}
    gk = []
    for sn in slot_names:
        if sn not in names: continue
        si = names.index(sn)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        sel = [f for f in bm.faces if f.material_index == si]
        if not sel: bm.free(); continue
        # glass: copy of the faces, inset along their normals
        Vg = []; Fg = []; vid = {}
        for f in sel:
            ids = []
            for v in f.verts:
                if v.index not in vid:
                    vid[v.index] = len(Vg); Vg.append(np.array(v.co) - np.array(v.normal) * inset)
                ids.append(vid[v.index])
            Fg.append(tuple(ids))
        gm = (glass_mats or {}).get(sn, 'glass')
        go = obj(sn.replace('tmp_', 'glass_'), np.array(Vg), Fg, [gm], parent=parent)
        res[sn] = go
        # boundary loops of the selection -> gasket
        fs = set(f.index for f in sel)
        bedges = [e for e in bm.edges if sum(1 for lf in e.link_faces if lf.index in fs) == 1]
        adj = {}
        for e in bedges:
            a, b = e.verts[0].index, e.verts[1].index; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
        co = {v.index: np.array(v.co) for v in bm.verts}; nr = {v.index: np.array(v.normal) for v in bm.verts}
        seen = set()
        for s0 in list(adj):
            if s0 in seen: continue
            loop = [s0]; seen.add(s0); prev = None; cur = s0
            while True:
                nx = [x for x in adj[cur] if x != prev and x not in seen]
                if not nx: break
                prev, cur = cur, nx[0]; seen.add(cur); loop.append(cur)
            if len(loop) < 4: continue
            pts = np.array([co[i] for i in loop]); nrm = np.array([nr[i] for i in loop])
            pts = chaikin(pts, chaikin_it); nrm = chaikin(nrm, chaikin_it)
            pts = pts + nrm * (gasket_r * 0.15)
            pts = np.vstack([pts, pts[:1]])
            gk.append(G.tube(pts, gasket_r, 6, cap=False))
        bmesh.ops.delete(bm, geom=sel, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
    if gk:
        V, F = merge(*gk); obj('trim_gasket', V, F, [gasket_mat], parent=parent)
    return res


def wheel(R, W, rr, side, seg=48, cap='dish', whitewall=False, tread=0):
    """tyre lathed about x, rim and a hub cap; parts: 0 tyre, 1 whitewall, 2 rim/cap, 3 cap detail, 4 well-black back"""
    prof = []
    for t in np.linspace(0, 1, 7):
        prof.append((rr + 0.012 + (R - 0.035 - rr - 0.012) * t, W / 2 * (0.84 + 0.14 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.035 + 0.035 * math.sin(a), W / 2 - 0.035 + 0.035 * math.cos(a)))
    for x in np.linspace(W / 2 - 0.035, -(W / 2 - 0.035), 12):
        prof.append((R - (0.006 if min(abs(x / W - g) for g in (-0.25, 0.0, 0.25)) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.035 + 0.035 * math.cos(a), -(W / 2 - 0.035) - 0.035 * math.sin(a)))
    for t in np.linspace(0, 1, 7)[1:]:
        prof.append((R - 0.035 - (R - 0.035 - rr - 0.012) * t, -W / 2 * (0.84 + 0.14 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    parts = [tyre]
    xw = lambda r_: W / 2 * (0.84 + 0.14 * math.sin(((r_ - rr - 0.012) / (R - 0.035 - rr - 0.012)) * math.pi * 0.85)) + 0.0015
    if whitewall:
        h = (R - rr) * 0.45
        parts.append(lathe([(rr + 0.03, xw(rr + 0.03)), (rr + 0.03 + h / 2, xw(rr + 0.03 + h / 2)), (rr + 0.03 + h, xw(rr + 0.03 + h))], seg, 'x'))
    else:
        parts.append((np.zeros((0, 3)), []))
    f = W / 2 * 0.86
    if cap == 'dish':        # 60s painted steel rim with a chrome dog-dish cap
        rim = lathe([(rr + 0.014, f - 0.006), (rr + 0.006, f + 0.004), (rr - 0.012, f + 0.006), (rr - 0.02, f - 0.01), (rr * 0.72, f - 0.012),
                     (rr * 0.70, f + 0.0)], seg, 'x')
        dish = lathe([(rr * 0.70, f + 0.002), (rr * 0.66, f + 0.03), (rr * 0.55, f + 0.045), (rr * 0.35, f + 0.055), (rr * 0.12, f + 0.06),
                      (0.0, f + 0.061)], seg, 'x')
        parts += [rim, dish]
    else:                    # full chrome cover with radial flutes
        cover = lathe([(rr + 0.014, f - 0.006), (rr + 0.008, f + 0.004), (rr - 0.01, f + 0.010), (rr - 0.03, f + 0.012), (rr - 0.034, f + 0.018),
                       (rr * 0.62, f + 0.026), (rr * 0.40, f + 0.046), (rr * 0.22, f + 0.058), (0.0, f + 0.062)], seg, 'x')
        ribs = []
        for k in range(10):
            a = (k + 0.5) * 2 * math.pi / 10
            V, F = rbox((0, 0, 0), (0.008, rr * 0.25, 0.010), 0.004, 2)
            ribs.append((xf(V, rotm('X', a), (f + 0.024, rr * 0.80 * math.cos(a), rr * 0.80 * math.sin(a))), F))
        parts += [cover, merge(*ribs)]
    parts.append(lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x'))
    if side < 0: parts = [mirror_x(*p) if len(p[1]) else p for p in parts]
    V, F = merge(*[p for p in parts if len(p[1])])
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts) if len(p[1])), [])
    return V, F, mi


def add(name, VF, m, parent, sharp=None, smooth=True):
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp, smooth=smooth)


def recalc(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); o.data.update()
    return o


def empty(name, parent, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); G.COLL.objects.link(e)
    if parent is not None: e.parent = parent
    e.location = loc; return e


def finish(out, report, ao=True, fixed=None, features=None, blueprint='', extra_meta=None):
    for o in [o for o in G.SC.objects if o.type == 'MESH']: G.clean_mesh(o)
    if ao: G.bake_ao(fixed=fixed or {}, samples=40)
    G.SC['birco'] = json.dumps(dict({'vehicle': blueprint, 'blueprint': blueprint,
                                     'method': 'analytic one-skin body + real separate parts + lamp kit + baked AO; no textures, no photo pixels'},
                                    **(extra_meta or {})))
    tris = {o.name: len(o.data.loop_triangles) for o in G.SC.objects if o.type == 'MESH' and (o.data.calc_loop_triangles() or True)}
    report.update({'tris_total': int(sum(tris.values())), 'tris': dict(sorted(tris.items(), key=lambda kv: -kv[1])[:25])})
    print('REPORT', json.dumps(report))
    if features is not None:
        json.dump(dict(about='deliberate crisp lines (' + blueprint + '); recon/sedan/gates.py MF_FEATURES', tol=0.03, max_deg=40.0,
                       lines=[np.round(np.asarray(l), 4).tolist() for l in features]), open(out.replace('.glb', '.features.json'), 'w'))
    for o in G.SC.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                              export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    json.dump(report, open(out.replace('.glb', '.report.json'), 'w'), indent=1)


def cab_interior(keys, y_front, y_back, ws, win, parent, seat_mat='interior_seat', dash_mat='interior_dash', liner_mat='interior_trim',
                 wheel_mat='interior_wheel', seat_z=0.80, dash_y=1.80, dash_z=1.12, steer_y=1.50, steer_z=1.20, half=0.45):
    """cab liner (the body sections pulled in 3.5 cm, faces turned in, window cells left open), two bucket seats, dash, steering"""
    LK_ = dict(w=[(k, v - 0.035) for k, v in keys['w']], zb=[(k, v + 0.06) for k, v in keys['zb']], zt=[(k, v - 0.03) for k, v in keys['zt']],
               zbelt=keys['zbelt'], tum=keys['tum'], rt=keys['rt'], rb=keys['rb'])
    IB = BoxBody(LK_, y_front, y_back, re_front=0.02, re_rear=0.02, n=(3, 3, 4, 9, 4, 8), crease_out=0.0)

    def icell(y0, y1, ta, tb, va, vb):
        yl, yh = min(y0, y1), max(y0, y1); g = IB.par((yl + yh) / 2); tags = {ta[0], tb[0]}
        zl = min(va[2], vb[2])
        if tags <= {'top'} and ws[0] - 0.02 <= yl and yh <= ws[1] + 0.03: return 1
        if tags <= {'up'} and zl > g['zbelt'] + 0.02 and win[0] - 1e-6 <= yl and yh <= win[1] + 1e-6: return 1
        return 0
    st = list(np.linspace(y_front, y_back, max(2, int(abs(y_front - y_back) / 0.05) + 1))) + list(win) + list(ws)
    Vi, Fi, mii = IB.build(st, icell)
    Fi = [tuple(reversed(f)) for f, m in zip(Fi, mii) if m == 0]
    cab = empty('interior', parent)
    add('interior_liner', (Vi, Fi), liner_mat, cab)
    seat = []
    for s in (1, -1):
        seat.append(rbox((s * half, steer_y - 0.55, seat_z), (0.52, 0.50, 0.14), 0.05, 4))
        seat.append(rbox((s * half, steer_y - 0.80, seat_z + 0.33), (0.52, 0.12, 0.60), 0.05, 4))
        seat.append(rbox((s * half, steer_y - 0.84, seat_z + 0.70), (0.34, 0.10, 0.16), 0.04, 3))
    add('interior_seats', merge(*seat), seat_mat, cab)
    add('interior_dash', merge(rbox((0, dash_y, dash_z), (2 * half + 0.86, 0.34, 0.16), 0.05, 4),
                               rbox((0, dash_y - 0.14, dash_z - 0.10), (2 * half + 0.80, 0.10, 0.12), 0.03, 3)), dash_mat, cab)
    a = np.linspace(0, 2 * np.pi, 25)
    sw = tube(np.c_[-half + 0.19 * np.cos(a), steer_y + 0.06 * np.sin(a), steer_z + 0.18 * np.sin(a)], 0.014, 8, cap=False)
    col = tube([(-half, steer_y, steer_z), (-half, dash_y - 0.08, dash_z - 0.15)], 0.025, 10)
    add('interior_steering', merge(sw, col, rbox((-half, steer_y, steer_z), (0.09, 0.03, 0.09), 0.02, 2)), wheel_mat, cab)
    return cab


def poisson(u0, u1, v0, v1, dmin, rng, tries=20000, ok=None, kv=1.0):
    """dart-throwing scatter on a rectangle; ok(u, v) filters; kv squashes v distances (locks hang, so rows pack closer)"""
    pts = []; cell = dmin; grid = {}
    for _ in range(tries):
        u = u0 + (u1 - u0) * rng.random(); v = v0 + (v1 - v0) * rng.random()
        if ok is not None and not ok(u, v): continue
        gu, gv = int(u / cell), int(v * kv / cell); bad = False
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                for pu, pv in grid.get((gu + du, gv + dv), ()):
                    if (u - pu) ** 2 + ((v - pv) * kv) ** 2 < dmin * dmin: bad = True; break
                if bad: break
            if bad: break
        if bad: continue
        pts.append((u, v)); grid.setdefault((gu, gv), []).append((u, v))
    return pts


def lock(p, n, d, L, w, rng, seg=4):
    """one shag lock: a faceted tapering strand rooted 1 cm inside the skin at p, standing off along n, hanging along d (12 tris)"""
    n = np.asarray(n, float); n /= np.linalg.norm(n); d = np.asarray(d, float); d = d - n * (d @ n) * 0.6; d /= np.linalg.norm(d)
    side = np.cross(d, n); side /= np.linalg.norm(side)
    drift = side * (rng.random() - 0.5) * 0.3 * L
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False) + math.pi / seg
    def ring(c, r, t):
        return np.array([c + side * r * math.cos(x) + n * r * t * math.sin(x) for x in a])
    p = np.asarray(p, float)
    r0 = ring(p - n * 0.012, w * 0.5, 0.5)
    r1 = ring(p + n * (0.28 * w) + d * L * 0.45 + drift * 0.4, w * 0.42, 0.55)
    tip = p + n * 0.20 * w + d * L + drift
    V = np.vstack([r0, r1, tip[None]]); F = grid_faces(2, seg, True)
    t = 2 * seg; F += [(i + seg, (i + 1) % seg + seg, t) for i in range(seg)]
    return V, F
