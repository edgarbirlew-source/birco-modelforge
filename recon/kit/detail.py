# Shared detail pass for the procedural CCC vehicles (Sky Hopper v2 method, Edgar 2026-11-27 "needs more detail"):
# panel gaps, louvres, inset panels and light strips are ray-cast onto a finished body mesh, so they sit on the paint
# whatever its shape. Frame as the builders: +Y nose, +Z up, X right.
#
#   S = Surface(V, F)                      # the body mesh (or several merged)
#   S.side(sx, y, z) / S.top(x, y) / S.front(x, z) / S.rear(x, z)  -> surface point (pulled 2 mm toward the viewer) or None
#   S.seam(points, r)                      # panel gap tube along cast points, resampled to a fixed step
#   S.louvre_top(x0, x1, y0, y1, n) / S.louvre_side(sx, y0, y1, z0, z1, n) -> (black well, slats)
#   S.inset_side / S.inset_front / S.inset_rear / S.inset_top  -> a thin plate conforming to the body (pods, plates)
#   S.strip(points, r)                     # light strip / trim tube along cast points
import math
import numpy as np
import mfgeom as G
from mfgeom import merge, patch
import vkit as K
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def rrect2(a0, a1, b0, b1, r, n=4):
    """rounded rectangle outline in a 2-D (a, b) plane, CCW"""
    r = min(r, (a1 - a0) / 2 - 1e-3, (b1 - b0) / 2 - 1e-3); pts = []
    for (ca, cb, t0) in ((a1 - r, b0 + r, -90), (a1 - r, b1 - r, 0), (a0 + r, b1 - r, 90), (a0 + r, b0 + r, 180)):
        for t in np.linspace(math.radians(t0), math.radians(t0 + 90), n):
            pts.append((ca + r * math.cos(t), cb + r * math.sin(t)))
    return pts


def soft_poly(pts2, step=0.04, it=2):
    """polygon with locally rounded corners: densify, then Chaikin (corners round, straight edges stay straight)"""
    dense = K.polyline(np.array([(a, b, 0) for a, b in pts2]), step, closed=True)[:-1, :2]
    return [tuple(p) for p in K.chaikin(dense, it, closed=True)]


def resample(P_, step, closed):
    P_ = np.asarray(P_, float)
    if closed: P_ = np.r_[P_, P_[:1]]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    n = max(6, int(L[-1] / step))
    t = np.linspace(0, L[-1], n, endpoint=not closed)
    out = np.c_[[np.interp(t, L, P_[:, k]) for k in range(3)]].T
    return np.r_[out, out[:1]] if closed else out


class Surface:
    def __init__(self, V, F, q=1.0):
        self.q = q
        self.bvh = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])

    def cast(self, p, d, lift=0.002):
        """hit of a ray along d through p, started 3 m outside; a hit past p (the far skin) counts as a miss"""
        d = np.asarray(d, float); p = np.asarray(p, float)
        loc, _, _, _ = self.bvh.ray_cast(Vector(p - d * 3.0), Vector(d))
        if loc is None or (np.array(loc) - p) @ d > 0: return None
        return np.array(loc) - d * lift

    def side(self, sx, y, z, lift=0.002): return self.cast((0.0, y, z), (-sx, 0, 0), lift)
    def top(self, x, y, lift=0.002): return self.cast((x, y, 0.0), (0, 0, -1), lift)
    def front(self, x, z, lift=0.002): return self.cast((x, 0.0, z), (0, -1, 0), lift)
    def rear(self, x, z, lift=0.002): return self.cast((x, 0.0, z), (0, 1, 0), lift)

    def _step(self): return 0.03 / min(1.0, max(self.q, 0.4))

    def seam(self, pts3, r=0.0045, closed=True):
        P_ = [p for p in pts3 if p is not None]
        if len(P_) < 3: return np.zeros((0, 3)), []
        return G.tube(resample(P_, self._step(), closed), r, 4, cap=not closed)

    def strip(self, pts3, r=0.008, closed=False, seg=6):
        P_ = [p for p in pts3 if p is not None]
        if len(P_) < 2: return np.zeros((0, 3)), []
        return G.tube(resample(P_, self._step(), closed), r, seg, cap=not closed)

    # -- seams on a face: outline given in that face's 2-D coordinates
    def seam_side(self, sx, outline_yz, r=0.0045): return self.seam([self.side(sx, y, z) for y, z in outline_yz], r)
    def seam_top(self, outline_xy, r=0.0045): return self.seam([self.top(x, y) for x, y in outline_xy], r)
    def seam_front(self, outline_xz, r=0.0045): return self.seam([self.front(x, z) for x, z in outline_xz], r)
    def seam_rear(self, outline_xz, r=0.0045): return self.seam([self.rear(x, z) for x, z in outline_xz], r)

    # -- conforming plates
    def _plate(self, fn, us, vs, nrm, lift, th):
        Gd = []
        for v in vs:
            row = [fn(u, v, lift) for u in us]
            if any(p is None for p in row): return np.zeros((0, 3)), []
            Gd.append(row)
        Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[...] = nrm
        return patch(Gd, th, nr)

    def inset_top(self, x0, x1, y0, y1, nu=5, nv=5, lift=0.003, th=0.003):
        return self._plate(lambda u, v, l: self.top(u, v, l), np.linspace(x0, x1, nu), np.linspace(y0, y1, nv), (0, 0, 1), lift, th)

    def inset_side(self, sx, y0, y1, z0, z1, nu=5, nv=5, lift=0.003, th=0.003):
        return self._plate(lambda u, v, l: self.side(sx, u, v, l), np.linspace(y0, y1, nu), np.linspace(z0, z1, nv), (sx, 0, 0), lift, th)

    def inset_front(self, x0, x1, z0, z1, nu=5, nv=3, lift=0.003, th=0.003):
        return self._plate(lambda u, v, l: self.front(u, v, l), np.linspace(x0, x1, nu), np.linspace(z0, z1, nv), (0, 1, 0), lift, th)

    def inset_rear(self, x0, x1, z0, z1, nu=5, nv=3, lift=0.003, th=0.003):
        return self._plate(lambda u, v, l: self.rear(u, v, l), np.linspace(x0, x1, nu), np.linspace(z0, z1, nv), (0, -1, 0), lift, th)

    # -- louvres: black well + slats
    def louvre_top(self, x0, x1, y0, y1, n):
        well = self.inset_top(x0, x1, y0, y1); slats = []
        for y in np.linspace(y0 + 0.025, y1 - 0.025, n):
            a = self.top(x0 + 0.015, y, 0.003); b = self.top(x1 - 0.015, y, 0.003)
            if a is not None and b is not None:
                slats.append(K.plank(a + [0, 0, 0.007], b + [0, 0, 0.007], 0.014, 0.008, up=(0, -0.45, 1)))
        return well, merge(*slats) if slats else (np.zeros((0, 3)), [])

    def louvre_side(self, sx, y0, y1, z0, z1, n):
        well = self.inset_side(sx, y0, y1, z0, z1); slats = []
        for z in np.linspace(z0 + 0.02, z1 - 0.02, n):
            a = self.side(sx, y0 + 0.012, z, 0.003); b = self.side(sx, y1 - 0.012, z, 0.003)
            if a is not None and b is not None:
                slats.append(K.plank(a + [sx * 0.006, 0, 0], b + [sx * 0.006, 0, 0], 0.012, 0.008, up=(sx * 0.5, 0, 1)))
        return well, merge(*slats) if slats else (np.zeros((0, 3)), [])

    def louvre_front(self, x0, x1, z0, z1, n):
        well = self.inset_front(x0, x1, z0, z1); slats = []
        for z in np.linspace(z0 + 0.02, z1 - 0.02, n):
            a = self.front(x0 + 0.012, z, 0.004); b = self.front(x1 - 0.012, z, 0.004)
            if a is not None and b is not None:
                slats.append(K.plank(a + [0, 0.006, 0], b + [0, 0.006, 0], 0.012, 0.008, up=(0, 0.4, 1)))
        return well, merge(*slats) if slats else (np.zeros((0, 3)), [])


def keep(parts):
    """merge only non-empty (V, F) parts"""
    P_ = [p for p in parts if len(p[1])]
    return merge(*P_) if P_ else None


def densify(o, max_edge, rounds=6):
    """split the long edges of a finished Blender mesh object in place (straight cuts, the shape does not change) until no edge is
    longer than max_edge. Game files use it on flat painted panels: a fine, even paint mesh shades and repaints cleanly in car-game."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(rounds):
        long_ = [e for e in bm.edges if e.calc_length() > max_edge]
        if not long_: break
        bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.data.update()


def tuck_under(objs, glass, margin=0.02):
    """push the vertices of cabin parts (seats, headrests) that poke up through a canopy back down under it (margin below
    the glass), so nothing shows through the bubble. Works on finished Blender objects in world space; returns the count."""
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get(); gi = glass.matrix_world.inverted(); bvh = BVHTree.FromObject(glass, dg)
    up, dn, moved = Vector((0, 0, 1)), Vector((0, 0, -1)), 0
    for o in objs:
        M, Mi = o.matrix_world, o.matrix_world.inverted()
        for v in o.data.vertices:
            w = M @ v.co; loc = gi @ w
            h = bvh.ray_cast(loc, dn)
            if h[0] is None or bvh.ray_cast(loc, up)[0] is not None: continue
            hz = (glass.matrix_world @ h[0]).z
            w.z = hz - margin; v.co = Mi @ w; moved += 1
        o.data.update()
    return moved
