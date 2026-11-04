"""Shared geometry helpers for the Apprentice: load a parts GLB in one coordinate system, weld by position, hash,
ray probes (embree when installed), conforming refinement. Nothing here knows about a particular vehicle."""
import hashlib
import numpy as np, trimesh

WELD_DIGITS = 6          # positions equal to 1 micron are one vertex (shading seams, UV seams, glTF splits)
WHEEL_PREFIX = ('wheel_',)


class Part:
    """one node of the scene, in world space; `mesh` keeps the original vertices/faces/material, `welded` is the
    position-welded copy every topology check uses"""
    def __init__(self, name, mesh, parent=None, local=None):
        self.name = name; self.mesh = mesh; self.parent = parent; self.local = local
        self._w = None

    @property
    def welded(self):
        if self._w is None:
            m = trimesh.Trimesh(np.asarray(self.mesh.vertices).copy(), np.asarray(self.mesh.faces).copy(), process=False)
            m.merge_vertices(digits_vertex=WELD_DIGITS); self._w = m
        return self._w

    def set_mesh(self, m):
        self.mesh = m; self._w = None

    def ghash(self):
        """geometry hash: positions (1e-6 m) and topology only, never material (MF-R002)"""
        w = self.welded
        v = np.round(np.asarray(w.vertices), WELD_DIGITS); f = np.sort(np.asarray(w.faces), 1)
        order = np.lexsort(v.T[::-1]); rank = np.empty(len(v), int); rank[order] = np.arange(len(v))
        f = np.sort(rank[f], 1); f = f[np.lexsort(f.T[::-1])]
        h = hashlib.sha256(); h.update(v[order].tobytes()); h.update(f.astype(np.int64).tobytes()); return h.hexdigest()


def load(path):
    s = trimesh.load(path, force='scene'); parts = {}
    for n in s.graph.nodes_geometry:
        T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T)
        par = s.graph.transforms.parents.get(n)
        parts[n] = Part(n, m, parent=par if par != s.graph.base_frame else None)
    return parts, s


def save(parts, src_scene, path):
    """write parts back; children of a frame (wheels under hubs) keep their parent frame so the game can spin them"""
    sc = trimesh.Scene()
    for n, p in parts.items():
        if p.parent and p.parent in src_scene.graph.nodes:
            if p.parent not in sc.graph.nodes:
                sc.graph.update(frame_to=p.parent, frame_from=sc.graph.base_frame, matrix=src_scene.graph[p.parent][0])
            Tl = np.linalg.inv(src_scene.graph[p.parent][0])
            sc.add_geometry(p.mesh, node_name=n, geom_name=n, parent_node_name=p.parent, transform=Tl)
        else:
            sc.add_geometry(p.mesh, node_name=n, geom_name=n)
    sc.export(path)


def group_of(name):
    """part group for reporting: strip generated suffixes (_0, _3cd43a)"""
    import re
    k = re.sub(r'_[0-9a-f]{6}$', '', name); return re.sub(r'_\d+$', '', k)


def scene_mesh(parts, skip=()):
    names, ms = [], []
    for n, p in parts.items():
        if n.startswith(skip): continue
        names.append(n); ms.append(trimesh.Trimesh(np.asarray(p.mesh.vertices), np.asarray(p.mesh.faces), process=False))   # geometry only: concatenating textures repacks images (minutes)
    idx = np.concatenate([np.full(len(m.faces), i) for i, m in enumerate(ms)])
    return trimesh.util.concatenate(ms), idx, names


def first_hits(mesh, origins, dirs, batch=2000):
    """first hit per ray: (triangle index or -1, hit point)"""
    I = mesh.ray if trimesh.ray.has_embree else trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    tri = np.full(len(origins), -1); pts = np.full((len(origins), 3), np.nan)
    b = batch if trimesh.ray.has_embree else 200
    for k in range(0, len(origins), b):
        o, d = origins[k:k + b], dirs[k:k + b]
        loc, ir, it = I.intersects_location(o, d, multiple_hits=False)
        tri[k + ir] = it; pts[k + ir] = loc
    return tri, pts


def refine(m, region, L, max_iter=12):
    """conforming longest-edge bisection of faces whose centroid is in `region` and whose longest edge exceeds L.
    Both faces that share a split edge are split, so no crack opens. Weld first (a split edge must be shared by
    index, not just by position). Shape is unchanged: new vertices are edge midpoints."""
    w = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), process=False); w.merge_vertices(digits_vertex=WELD_DIGITS)
    V = [tuple(v) for v in np.asarray(w.vertices)]; F = [list(f) for f in np.asarray(w.faces)]
    for _ in range(max_iter):
        Va = np.array(V); Fa = np.array(F); c = Va[Fa].mean(1)
        e = np.stack([Fa[:, [0, 1]], Fa[:, [1, 2]], Fa[:, [2, 0]]], 1)
        ln = np.linalg.norm(Va[e[:, :, 0]] - Va[e[:, :, 1]], axis=2)
        todo = np.where(region(c) & (ln.max(1) > L))[0]
        if not len(todo): break
        emap = {}
        for fi, f in enumerate(F):
            for k in range(3): emap.setdefault(tuple(sorted((f[k], f[(k + 1) % 3]))), []).append(fi)
        used = set(); newF = {}
        for fi in todo:
            if fi in used: continue
            k = int(np.argmax(ln[fi])); a, b = F[fi][k], F[fi][(k + 1) % 3]
            fs = emap[tuple(sorted((a, b)))]
            if any(g in used for g in fs): continue
            V.append(tuple((np.array(V[a]) + V[b]) / 2)); mid = len(V) - 1
            for g in fs:
                f = F[g]; i = f.index(a); j = f.index(b); c3 = f[3 - i - j]
                newF[g] = [[a, mid, c3], [mid, b, c3]] if (i + 1) % 3 == j else [[b, mid, c3], [mid, a, c3]]
                used.add(g)
        F2 = []
        for fi, f in enumerate(F): F2 += newF.get(fi, [f])
        F = F2
    out = trimesh.Trimesh(np.array(V), np.array(F), process=False)
    if hasattr(m.visual, 'material'): out.visual = trimesh.visual.TextureVisuals(material=m.visual.material)
    return out


def with_material(new, old):
    if hasattr(old.visual, 'material'): new.visual = trimesh.visual.TextureVisuals(material=old.visual.material)
    return new
