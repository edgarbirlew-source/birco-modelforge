"""Clean vector decals: text and stripes become flat-coloured polygon meshes projected onto the paint surface.

No texture, no alpha, no photo pixels (rule R2): each decal is triangulated outline geometry with one flat material,
so it renders the same in ModelForge, three.js and the game loader (which ignores alpha). The projection casts rays
from outside the truck onto the body shell and lifts each vertex `offset` metres along the surface normal."""
import numpy as np, trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

_FONT = None


def _text_polys(text, height):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    tp = TextPath((0, 0), text, size=1.0, prop=FontProperties(family='DejaVu Sans', weight='bold'))
    rings = [Polygon(p) for p in tp.to_polygons() if len(p) >= 3]
    shape = None
    for r in rings:                       # even-odd fill: counters (holes in 4, A, R...) are subtracted
        r = r.buffer(0)
        shape = r if shape is None else shape.symmetric_difference(r)
    minx, miny, maxx, maxy = shape.bounds
    s = height / (maxy - miny)
    from shapely import affinity
    shape = affinity.translate(shape, -minx, -miny)
    return affinity.scale(shape, s, s, origin=(0, 0))


def shape_2d(spec):
    """spec: {'kind': 'text', 'text', 'height'} | {'kind': 'stripe', 'length', 'height', 'slant'} -> shapely geometry,
    in a 2D frame (u along the panel, v up), lower-left at (0, 0)"""
    if spec['kind'] == 'text':
        return _text_polys(spec['text'], spec['height'])
    if spec['kind'] == 'stripe':
        L, H, sl = spec['length'], spec['height'], spec.get('slant', 0.0)
        return Polygon([(0, 0), (L, 0), (L + sl, H), (sl, H)])
    raise ValueError(spec['kind'])


def triangulate(geom, max_edge=0.02):
    polys = list(geom.geoms) if hasattr(geom, 'geoms') else [geom]
    V, F = [], []; o = 0
    for p in polys:
        if p.area < 1e-8: continue
        v, f = trimesh.creation.triangulate_polygon(p, engine='earcut')
        v3 = np.column_stack([v, np.zeros(len(v))])
        m = trimesh.Trimesh(v3, f, process=False)
        vv, ff = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, max_edge)
        V.append(vv[:, :2]); F.append(ff + o); o += len(vv)
    return np.vstack(V), np.vstack(F)


def project(shell, decal, offset=0.003):
    """decal: {'shape', 'side': 'L'|'R', 'anchor': [z, y] (lower-left of the decal on the side view), 'flip': bool}
    Side decals are placed on the side-view plane and read left to right from outside the truck."""
    geom = shape_2d(decal['shape'])
    v2, f = triangulate(geom)
    side = decal['side']; z0, y0 = decal['anchor']
    # seen from outside, text reads toward the rear (+z) on the left side (-x) and toward the front (-z) on the right
    if side == 'L':
        z = z0 + v2[:, 0]; dirx = 1.0; x0 = -5.0
    else:
        z = z0 - v2[:, 0]; dirx = -1.0; x0 = 5.0
    y = y0 + v2[:, 1]
    origins = np.column_stack([np.full(len(z), x0), y, z]); dirs = np.tile([dirx, 0, 0], (len(z), 1))
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(shell)
    tri, idx, loc = ray.intersects_id(origins, dirs, multiple_hits=False, return_locations=True)
    hit = np.full(len(z), -1); hit[idx] = tri
    pos = np.zeros((len(z), 3)); pos[idx] = loc
    wrong = (hit >= 0) & (np.sign(pos[:, 0]) != np.sign(x0))   # went through a gap and hit the far side
    hit[wrong] = -1
    missed = int((hit < 0).sum())
    n = shell.face_normals[np.maximum(hit, 0)]
    n = n * np.sign((n[:, 0] * -dirx))[:, None]           # make normals face outward (toward the ray origin)
    pos = pos + n * offset
    if side == 'R': f = f[:, ::-1]
    # flatness of the projection (how far the decal bends): spread of the hit depth across the decal
    depth = pos[hit >= 0, 0]
    # stretch: 3-D edge length / 2-D edge length; > 1.3 means the decal folds over a step or seam
    e3 = np.linalg.norm(pos[f[:, [1, 2, 0]]] - pos[f], axis=2); e2 = np.linalg.norm(np.column_stack([z, y])[f[:, [1, 2, 0]]] - np.column_stack([z, y])[f], axis=2)
    long_ = e2 > 0.005                                     # ignore sub-5 mm glyph edges (ratio noise)
    stretch = float(np.max(e3[long_] / e2[long_])) if missed == 0 and long_.any() else None
    step = float(np.max(np.abs(pos[f[:, [1, 2, 0]], 0] - pos[f, 0]))) if missed == 0 else None   # depth jump along any edge
    # conformity: edge midpoints and triangle centres must sit on the paint (a decal spanning a crease, seam or gap
    # leaves its interior floating or buried); distance to the shell surface minus the intended offset
    gap = None
    if missed == 0:
        probe = np.vstack([(pos[f[:, 0]] + pos[f[:, 1]]) / 2, (pos[f[:, 1]] + pos[f[:, 2]]) / 2, (pos[f[:, 2]] + pos[f[:, 0]]) / 2, pos[f].mean(1)])
        _, dist, _ = trimesh.proximity.closest_point(shell, probe)
        gap = float(np.max(np.abs(dist - offset)))
    return {'max_edge_stretch': stretch, 'max_depth_step_m': step, 'max_off_surface_m': gap,'pos': pos.astype(np.float32), 'nrm': n.astype(np.float32), 'idx': f.astype(np.uint32), 'missed': missed,
            'vertices': len(z), 'depth_span_m': float(depth.max() - depth.min()) if len(idx) else None,
            'area_m2': float(geom.area)}
