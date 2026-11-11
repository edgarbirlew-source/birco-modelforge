"""Hard-surface part library (CSG with manifold3d, sweeps and lathes with trimesh). Every part is built in metres in
the caller's frame from explicit dimensions, so a part can be rebuilt alone when one dimension changes.
Edges stay crisp: shapes are hulls, extrusions and boolean cuts, never smoothed or remeshed."""
import numpy as np, trimesh
import manifold3d as mf, os
SEC = int(os.environ.get("SEC", "96"))   # round-part resolution (game LOD builds lower it)


def M(mesh):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))


def T(man):
    m = man.to_mesh(); return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)   # keep manifold output as is (merging creates non-manifold edges)


def hull(points):
    return trimesh.convex.convex_hull(np.asarray(points, float))


def chamfer_box(lo, hi, c):
    """box with every edge chamfered by c (hull of three shrunken boxes)"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); pts = []
    for ax in range(3):
        d = np.full(3, c); d[ax] = 0
        a, b = lo + d, hi - d
        pts += [[(a, b)[i][0], (a, b)[j][1], (a, b)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    return hull(pts)


def rounded_rect(hw, y0, y1, r, n=8):
    """2D outline (x, y) of a rectangle with rounded corners"""
    pts = []
    for cx, cy, a0 in ((hw - r, y1 - r, 0), (-hw + r, y1 - r, 90), (-hw + r, y0 + r, 180), (hw - r, y0 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)): pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts)


def extrude_xy(outline, z0, z1):
    """prism from an (x, y) outline between z0 and z1"""
    import shapely.geometry as sg
    m = trimesh.creation.extrude_polygon(sg.Polygon(outline), z1 - z0); m.apply_translation([0, 0, z0]); return m


def ring_xy(outer, inner, z0, z1):
    return T(M(extrude_xy(outer, z0, z1)) - M(extrude_xy(inner, z0 - 0.01, z1 + 0.01)))


def chaikin(P, it=3):
    P = np.asarray(P, float)
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1]); P = np.array(Q)
    return P


def tube(path, r, sections=20, smooth=3):
    path = chaikin(path, smooth)
    circ = trimesh.path.polygons.Polygon([(r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, sections, endpoint=False)])
    m = trimesh.creation.sweep_polygon(circ, path, cap=True)
    return m


def lathe(profile, sections=72):
    """revolve an (r, a) profile about the local x axis (a = axial position, outward +); returns a mesh"""
    prof = np.asarray(profile, float)
    m = trimesh.creation.revolve(prof[:, [0, 1]], sections=sections)   # revolve about z, profile (r, z)
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))  # z -> x
    return m


def tyre(R, w, rim_r, blocks=40, rows=2, sections=None):
    sections = sections or SEC
    """A/T tyre about local x: rounded crown, sidewall bulge, two rows of staggered tread blocks"""
    h = w / 2; c = 0.035
    prof = [(rim_r, -h + 0.01), (rim_r + 0.02, -h), (R - 0.10, -h - 0.008), (R - c - 0.012, -h + 0.004), (R - 0.012, -h + c),
            (R - 0.012, h - c), (R - c - 0.012, h - 0.004), (R - 0.10, h + 0.008), (rim_r + 0.02, h), (rim_r, h - 0.01),
            (rim_r, -h + 0.01)]
    base = lathe(prof, sections)
    parts = [M(base)]
    if not blocks: return base
    bw = 2 * np.pi * R / blocks * 0.62
    for row in range(rows):
        a0 = (np.pi / blocks) * row
        x0, x1 = (-h + 0.008, -0.01) if row == 0 else (0.01, h - 0.008)
        for k in range(blocks):
            a = a0 + 2 * np.pi * k / blocks
            b = chamfer_box([x0, -bw / 2, R - 0.018], [x1, bw / 2, R], 0.003)
            b.apply_transform(trimesh.transformations.rotation_matrix(a, [1, 0, 0])); parts.append(M(b))
    return T(mf.Manifold.batch_boolean(parts, mf.OpType.Add))


def disc_x(r, x0, x1, sections=None):
    sections = sections or SEC
    """solid cylinder about local x from x0 to x1"""
    c = trimesh.creation.cylinder(radius=r, height=abs(x1 - x0), sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); c.apply_translation([(x0 + x1) / 2, 0, 0]); return c


def circle_pts(r, x, n=None):
    n = n or SEC
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.c_[np.full(n, x), r * np.cos(a), r * np.sin(a)]


def dually_wheel(rim_r, w, dish, outward=True, holes=5, lugs=8, bolt_r=0.10, hub_out=0.06, t=0.012):
    """17-inch steel dually wheel about local x (+x = the side seen from outside when outward=True).
    dish = how far the centre disc sits inboard of the outer rim lip. Hand holes are cut through the cone."""
    s = 1.0 if outward else -1.0; h = w / 2
    barrel = M(disc_x(rim_r, -h, h)) - M(disc_x(rim_r - 0.008, -h - 0.01, h + 0.01))
    lips = [M(disc_x(rim_r + 0.02, e - 0.008, e + 0.008)) - M(disc_x(rim_r - 0.006, e - 0.02, e + 0.02)) for e in (-h + 0.008, h - 0.008)]
    xo, xd = s * (h - 0.02), s * (h - dish)                      # cone from the lip plane down to the disc plane
    cone_o = M(hull(np.r_[circle_pts(rim_r - 0.004, xo), circle_pts(0.135, xd)]))
    cone_i = M(hull(np.r_[circle_pts(rim_r - 0.004 - t, xo - s * t), circle_pts(0.135 - t, xd - s * t)]))
    cone = (cone_o - cone_i.translate([-s * 0.001, 0, 0])) - M(disc_x(rim_r - 0.02, xo - s * 0.002, xo + s * 0.05))
    cone = cone + M(disc_x(0.14, xd, xd - s * t))
    cut = []
    for k in range(holes):
        a = 2 * np.pi * (k + 0.5) / holes; rr = (0.135 + rim_r) / 2 - 0.01
        c = trimesh.creation.cylinder(radius=0.030, height=0.5, sections=24); c.apply_scale([1.4, 1, 1])
        c.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))   # stretch tangentially
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        c.apply_translation([0, rr * np.cos(a), rr * np.sin(a)]); cut.append(M(c))
    cone = cone - mf.Manifold.batch_boolean(cut, mf.OpType.Add)
    hubc = M(disc_x(0.085, xd, xd + s * 0.025)) + M(hull(np.r_[circle_pts(0.075, xd + s * 0.025, 48), circle_pts(0.05, xd + s * hub_out, 48)]))
    add = [barrel, *lips, cone, hubc]
    for k in range(lugs):
        a = 2 * np.pi * k / lugs
        n = trimesh.creation.cylinder(radius=0.0125, height=0.03, sections=6)
        n.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        n.apply_translation([xd + s * 0.015, bolt_r * np.cos(a), bolt_r * np.sin(a)]); add.append(M(n))
    return T(mf.Manifold.batch_boolean(add, mf.OpType.Add))


def slab(top, bot):
    """closed mesh between two (N, M, 3) point grids (top and bottom skins of a panel); the four rims are walled.
    Used for panels that follow measured edges on both sides (fender tops, shrouds)."""
    top = np.asarray(top, float); bot = np.asarray(bot, float); N, Mm = top.shape[:2]
    V = np.r_[top.reshape(-1, 3), bot.reshape(-1, 3)]; o = N * Mm; F = []
    idx = lambda i, j: i * Mm + j
    for i in range(N - 1):
        for j in range(Mm - 1):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [[a, b, c], [a, c, d], [o + a, o + c, o + b], [o + a, o + d, o + c]]
    rim = [idx(i, 0) for i in range(N)] + [idx(N - 1, j) for j in range(1, Mm)] + [idx(i, Mm - 1) for i in range(N - 2, -1, -1)] + [idx(0, j) for j in range(Mm - 2, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        F += [[a, o + a, o + b], [a, o + b, b]]
    m = trimesh.Trimesh(V, np.array(F), process=False); m.fix_normals(); return m


def solidify(m, t):
    """gives a single-sided sheet a real thickness t (inward, against its normals) and walls its open rims, so a
    panel edge reads as a crisp lip instead of a paper-thin edge and the mesh becomes closed. Vertices are welded
    first; the outer skin keeps its exact positions."""
    m = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), process=False); m.merge_vertices(digits_vertex=6)
    m.remove_unreferenced_vertices()
    n = m.vertex_normals; V = m.vertices; F = m.faces; o = len(V)
    inner = V - n * t
    Fi = F[:, ::-1] + o
    e = np.c_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]].reshape(-1, 2)   # directed edges in face order
    es = np.sort(e, 1); _, inv, cnt = np.unique(es, axis=0, return_inverse=True, return_counts=True)
    b = e[cnt[inv.ravel()] == 1]
    W = np.r_[np.c_[b[:, 1], b[:, 0], b[:, 0] + o], np.c_[b[:, 1], b[:, 0] + o, b[:, 1] + o]]
    return trimesh.Trimesh(np.r_[V, inner], np.r_[F, Fi, W], process=False)


def round_hull(points, r, sub=None):
    """convex part with every edge rounded to radius r (a bevel, not a smoothing): the hull is shrunk by r along its
    vertex normals and the hull of small spheres at the shrunk vertices is taken (a Minkowski sum). Flat faces stay
    flat and in place; only edges and corners turn round."""
    import os
    sub = int(os.environ.get('RSUB', '2')) if sub is None else sub   # game builds: RSUB=1 (coarser rounding)
    h = hull(points); n = h.vertex_normals; inner = h.vertices - n * r
    sph = trimesh.creation.icosphere(sub, r).vertices
    return hull((inner[:, None, :] + sph[None, :, :]).reshape(-1, 3))
