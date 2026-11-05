"""Replace-and-delete step (owner process rule 2026-11-05 13:48Z): when a part is replaced, the old part and every
fragment of it are deleted in the same step, and each removal is logged by name.

  remove(parts, names, log, reason)                 delete whole parts
  purge(parts, name, region, log, reason, cuts)     delete the faces of one part inside a region (centroid test); the
                                                    faces the region boundary crosses are first split exactly along
                                                    the given cut fields, so no jagged edge is left
  drop_fragments(parts, name, log, reason)          delete the disconnected pieces under 50 cm2 that a purge left
Every call appends rows to log['removed'] (part, what, faces, area_cm2, reason)."""
import os, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hardsurface'))
import curves as K
from engine.apprentice import geom

ORPHAN_AREA = 0.005


def _row(log, **kw):
    log.setdefault('removed', []).append(kw)


def remove(parts, names, log, reason):
    for n in names:
        if n not in parts: continue
        m = parts[n].welded
        _row(log, part=n, what='whole part', faces=int(len(m.faces)), area_cm2=round(float(m.area) * 1e4, 1), reason=reason)
        del parts[n]


def _rebuild(old, V, F, N=None, UV=None):
    m = trimesh.Trimesh(V, F, vertex_normals=N, process=False)
    mat = getattr(old.visual, 'material', None)
    m.visual = trimesh.visual.TextureVisuals(uv=UV, material=mat)
    m.metadata.update(old.metadata)
    keep = np.unique(m.faces); m.update_vertices(np.isin(np.arange(len(m.vertices)), keep))   # drop unused vertices
    return m


def purge(parts, name, region, log, reason, cuts=(), spans=False):
    """region(P) -> bool per point; cuts: fields field(V) -> float (zero on the region boundary) used to split faces.
    A face goes when its centre is in the region; with spans=True also when the middle of any of its edges is (a large
    face whose corners are all outside can still reach across the region)."""
    old = parts[name].mesh
    V = np.asarray(old.vertices); F = np.asarray(old.faces); N = np.asarray(old.vertex_normals)
    uv = getattr(old.visual, 'uv', None); ex = [N] + ([np.asarray(uv)] if uv is not None else [])
    for fld in cuts:
        V, F, _, ex = K.split_by_field(V, F, fld(V), ex)
    C = V[F].mean(1); kill = region(C)
    if spans:
        for i, j in ((0, 1), (1, 2), (2, 0)): kill |= region(0.5 * (V[F[:, i]] + V[F[:, j]]))
    if not kill.any(): return 0
    area = trimesh.Trimesh(V, F[kill], process=False).area
    N = ex[0] / np.maximum(np.linalg.norm(ex[0], axis=1, keepdims=True), 1e-12)
    parts[name].set_mesh(_rebuild(old, V, F[~kill], N, ex[1] if len(ex) > 1 else None))
    _row(log, part=name, what='faces in region', faces=int(kill.sum()), area_cm2=round(float(area) * 1e4, 1), reason=reason)
    return int(kill.sum())


def small_pieces(parts, name, min_area=ORPHAN_AREA):
    """keys (centre, mm) of the pieces of `name` under min_area: taken before a purge, so that drop_fragments can tell
    the pieces the purge left from the ones that were already loose"""
    w = parts[name].welded
    lab = trimesh.graph.connected_component_labels(w.face_adjacency, node_count=len(w.faces))
    areas = np.bincount(lab, weights=w.area_faces)
    return {tuple(np.round(1000 * w.triangles_center[lab == c].mean(0)).astype(int)) for c in np.where(areas < min_area)[0]}


def drop_fragments(parts, name, log, reason, before=None, min_area=ORPHAN_AREA):
    """delete the disconnected pieces of `name` under min_area (pieces = connected components after position welding);
    pieces whose key is in `before` were already loose before the purge and are logged as such"""
    p = parts[name]; w = p.welded
    lab = trimesh.graph.connected_component_labels(w.face_adjacency, node_count=len(w.faces))
    areas = np.bincount(lab, weights=w.area_faces)
    small = np.where(areas < min_area)[0]
    if not len(small): return 0
    kill = np.isin(lab, small)                       # welded faces map 1:1 onto the original faces (same order)
    old = p.mesh; V = np.asarray(old.vertices); F = np.asarray(old.faces)
    uv = getattr(old.visual, 'uv', None)
    for c in small:
        k = lab == c; C = w.triangles_center[k].mean(0)
        was = before is not None and tuple(np.round(1000 * C).astype(int)) in before
        _row(log, part=name, what='disconnected piece', faces=int(k.sum()), area_cm2=round(float(areas[c]) * 1e4, 2),
             centre=[round(float(v), 3) for v in C],
             reason=("loose piece under 50 cm2 already in C12, not a listed small part (orphan rule)" if was else reason))
    p.set_mesh(_rebuild(old, V, F[~kill], np.asarray(old.vertex_normals), uv))
    return int(len(small))
