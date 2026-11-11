"""Curve-based surfaces for smooth, uniform parts (general: no vehicle names, coordinates or sizes).

Lesson from the F-350 (owner 2026-11-05 11:18Z): glass, pillars and mirrors assembled from edited or snapped vertices
show facets, folds and torn edges. Parts that are smooth on the real vehicle are built here from a few edge curves:

  coons(c_lo, c_hi, d_lo, d_hi, bulge)  one bilinearly blended (Coons) patch on 4 boundary curves -> f(u, v)
  slab(f, t)                            the patch given a thickness, closed (front, back, edge wall)
  ring_slab(f, w, t, inset)             a closed border band of width w on the patch (e.g. a ceramic border)
  loft_rings(rings)                     closed sections lofted into one closed solid (sweeps, two-rail sweeps)
  sweep(path, profile, up)              one profile swept along one path (rotation-minimising frames)
  mirror_x(mesh)                        left -> right copy (winding fixed)

Every solid is built closed with shared vertices, oriented outward from that, then shaded smooth with hard edges only
where neighbouring faces meet at more than the crease angle (the real panel edges)."""
import numpy as np
import trimesh

CREASE_DEG = 35.0


def finish(V, F, crease_deg=CREASE_DEG):
    m = trimesh.Trimesh(np.asarray(V, float), np.asarray(F, int), process=True)
    if m.is_watertight: m.fix_normals()
    s = trimesh.graph.smooth_shade(m, angle=np.radians(crease_deg))
    s.vertex_normals                       # cached: the glTF export writes them
    s.metadata['closed'] = bool(m.is_watertight)
    return s


def grid_faces(nu, nv, closed_u=False, off=0):
    F = []
    cols = nu if closed_u else nu - 1
    for j in range(nv - 1):
        for i in range(cols):
            a = off + j * nu + i; b = off + j * nu + (i + 1) % nu; c = off + (j + 1) * nu + (i + 1) % nu; d = off + (j + 1) * nu + i
            F += [[a, b, c], [a, c, d]]
    return F


def coons(c_lo, c_hi, d_lo, d_hi, bulge=None):
    """c_lo(u), c_hi(u): bottom/top boundary curves (u in [0,1]); d_lo(v), d_hi(v): left/right boundary curves
    (v in [0,1]); the corners must agree. bulge(u, v) -> (3,) optional smooth offset (crown). Returns f(u, v)."""
    P00, P10, P01, P11 = map(np.asarray, (c_lo(0.0), c_lo(1.0), c_hi(0.0), c_hi(1.0)))
    def f(u, v):
        Lc = (1 - v) * np.asarray(c_lo(u)) + v * np.asarray(c_hi(u))
        Ld = (1 - u) * np.asarray(d_lo(v)) + u * np.asarray(d_hi(v))
        B = (1 - u) * (1 - v) * P00 + u * (1 - v) * P10 + (1 - u) * v * P01 + u * v * P11
        return Lc + Ld - B + (np.asarray(bulge(u, v)) if bulge else 0)
    return f


def normal(f, u, v, h=1e-4):
    du = (f(min(u + h, 1), v) - f(max(u - h, 0), v)); dv = (f(u, min(v + h, 1)) - f(u, max(v - h, 0)))
    n = np.cross(du, dv); return n / np.linalg.norm(n)


def grid(f, nu, nv, u0=0.0, u1=1.0, v0=0.0, v1=1.0):
    return np.array([[f(u, v) for u in np.linspace(u0, u1, nu)] for v in np.linspace(v0, v1, nv)])


def boundary_params(nu, nv):
    """(u, v) around the unit square, counter-clockwise, no repeats"""
    us = np.linspace(0, 1, nu); vs = np.linspace(0, 1, nv)
    return [(u, 0.0) for u in us[:-1]] + [(1.0, v) for v in vs[:-1]] + [(u, 1.0) for u in us[::-1][:-1]] + [(0.0, v) for v in vs[::-1][:-1]]


def slab(f, t, nu=56, nv=36, inward=None):
    """closed solid: the patch f and a copy t behind it (towards `inward`, a point inside the vehicle)."""
    S = grid(f, nu, nv)
    N = np.array([[normal(f, u, v) for u in np.linspace(0, 1, nu)] for v in np.linspace(0, 1, nv)])
    if inward is not None and ((np.asarray(inward) - S[nv // 2, nu // 2]) @ N[nv // 2, nu // 2]) < 0: N = -N
    B = S + t * N
    V = np.vstack([S.reshape(-1, 3), B.reshape(-1, 3)]); n = nu * nv
    F = grid_faces(nu, nv) + [tuple(x[::-1]) for x in grid_faces(nu, nv, off=n)]
    ring = [(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] + [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)]
    k = len(ring)
    for a in range(k):
        b = (a + 1) % k
        fa = ring[a][0] * nu + ring[a][1]; fb = ring[b][0] * nu + ring[b][1]
        F += [(fa, fb, fb + n), (fa, fb + n, fa + n)]
    return finish(V, F)


def ring_slab(f, width_uv, t, inset, n=160, inward=None):
    """closed border band on the patch: outer edge = the patch edge, inner edge = width_uv (du, dv) inside it,
    placed `inset` behind the patch surface and `t` thick."""
    du, dv = width_uv
    outer = boundary_params(n // 4 + 1, n // 4 + 1)
    inner = [(du + u * (1 - 2 * du), dv + v * (1 - 2 * dv)) for u, v in outer]
    c = f(0.5, 0.5); nc = normal(f, 0.5, 0.5); sgn = 1.0
    if inward is not None and (np.asarray(inward) - c) @ nc < 0: sgn = -1.0
    def P(uv, d):
        u, v = uv; return f(u, v) + sgn * d * normal(f, u, v)
    rings = [[P(q, inset) for q in outer], [P(q, inset) for q in inner], [P(q, inset + t) for q in inner], [P(q, inset + t) for q in outer]]
    k = len(outer); V = np.vstack(rings); F = []
    for r in range(4):
        F += grid_faces(k, 2, closed_u=True, off=0) if False else []
        a0, b0 = r * k, ((r + 1) % 4) * k
        for i in range(k):
            j = (i + 1) % k
            F += [(a0 + i, a0 + j, b0 + j), (a0 + i, b0 + j, b0 + i)]
    return finish(V, F)


def loft_rings(rings, caps=True):
    """rings (n, k, 3): closed sections in order; lofted into one closed solid with flat end caps."""
    R = np.asarray(rings, float); n, k, _ = R.shape
    V = list(R.reshape(-1, 3)); F = grid_faces(k, n, closed_u=True)
    if caps:
        for end, flip in ((0, True), (n - 1, False)):
            c = len(V); V.append(R[end].mean(0))
            for i in range(k):
                tri = (c, end * k + i, end * k + (i + 1) % k)
                F.append(tri[::-1] if flip else tri)
    return finish(np.array(V), F)


def frames(path, up):
    """rotation-minimising frames (double reflection) along a polyline path"""
    path = np.asarray(path, float)
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    r = np.cross(T[0], up); r /= np.linalg.norm(r); Rs = [r]
    for i in range(len(path) - 1):
        v1 = path[i + 1] - path[i]; c1 = v1 @ v1
        rL = Rs[-1] - (2 / c1) * (v1 @ Rs[-1]) * v1; tL = T[i] - (2 / c1) * (v1 @ T[i]) * v1
        v2 = T[i + 1] - tL; c2 = v2 @ v2
        Rs.append(rL - (2 / c2) * (v2 @ rL) * v2 if c2 > 1e-12 else rL)
    Rs = np.array(Rs); Us = np.cross(Rs, T)
    return T, Rs, Us


def sweep(path, profile, up=(0, 1, 0), side=None):
    """one closed profile (k, 2) in the (r, u) plane of each rotation-minimising frame, swept along path (n, 3).
    side: optional (n, 3) vectors; when given, r is the component of side across the path (the profile keeps facing
    that way, e.g. outward from a panel)."""
    path = np.asarray(path, float); T, Rf, Uf = frames(path, np.asarray(up, float))
    if side is not None:
        S = np.asarray(side, float); Rf = S - (S * T).sum(1, keepdims=True) * T; Rf /= np.linalg.norm(Rf, axis=1, keepdims=True)
        Uf = np.cross(T, Rf)
    P = np.asarray(profile, float)
    rings = [[p + a * r + b * u for a, b in P] for p, r, u in zip(path, Rf, Uf)]
    return loft_rings(rings)


def mirror_x(m):
    V = np.asarray(m.vertices).copy(); V[:, 0] *= -1
    N = np.asarray(m.vertex_normals).copy(); N[:, 0] *= -1
    out = trimesh.Trimesh(V, np.asarray(m.faces)[:, ::-1], vertex_normals=N, process=False)
    out.metadata.update(m.metadata)
    return out


def rounded_box(size, radius, center, subdiv=3):
    """box with rounded edges and corners (convex hull of 8 spheres = Minkowski sum of a box and a sphere)"""
    sx, sy, sz = np.asarray(size, float) / 2 - radius
    sph = trimesh.creation.icosphere(subdivisions=subdiv, radius=radius)
    pts = np.vstack([sph.vertices + [a * sx, b * sy, c * sz] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
    h = trimesh.convex.convex_hull(pts); h.apply_translation(center); return h


def union(meshes):
    """boolean union into one connected solid (manifold3d engine)"""
    return trimesh.boolean.union(meshes, engine='manifold')


def circle_profile(r, k=24):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False); return np.c_[r * np.cos(a), r * np.sin(a)]


def rounded_rect_profile(w, h, r, k_corner=6):
    """closed rounded rectangle (w x h, corner radius r) centred on 0, counter-clockwise"""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, k_corner)):
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts)


def sheet(f, us, vs):
    """open grid sheet of the patch f at the given u and v values (rows = v): vertices (nv*nu, 3), faces"""
    V = np.array([[f(u, v) for u in us] for v in vs]).reshape(-1, 3)
    return V, np.array(grid_faces(len(us), len(vs)))


def thicken(V, F, t, direction=None):
    """an open sheet (V, F) given thickness t: back layer = V + t * d, d = minus the unit vertex normal (behind the face
    side) or `direction(V, N)` -> (n, 3) unit vectors pointing to the back; boundary loops closed by walls.
    Index-closed (watertight) when the sheet is manifold."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    m = trimesh.Trimesh(V, F, process=False); N = np.asarray(m.vertex_normals)
    D = -N if direction is None else np.asarray(direction(V, N), float)
    n = len(V); B = V + t * D
    E = np.sort(m.edges, 1); u, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True)
    bd = np.asarray(m.edges)[cnt[inv.ravel()] == 1]                       # boundary edges, in face winding order
    W = [(a, b, b + n) for a, b in bd] + [(a, b + n, a + n) for a, b in bd]
    W = [w[::-1] for w in W]
    return np.vstack([V, B]), np.vstack([F, F[:, ::-1] + n, np.array(W, int).reshape(-1, 3)])


def split_by_field(V, F, g, extra=()):
    """split every triangle that the zero set of the vertex field g crosses (linear along each edge), so that afterwards
    no face has vertices on both sides; new vertices are shared between neighbouring faces. extra: per-vertex arrays
    (normals, uv) interpolated the same way. Returns V, F, g, extra."""
    V = np.asarray(V, float); F = np.asarray(F, int); g = np.where(np.abs(g) < 1e-12, -1e-12, np.asarray(g, float))
    extra = [np.asarray(e, float) for e in extra]
    s = g[F] > 0; mixed = s.any(1) & ~s.all(1)
    newV, newG, newE, key = [], [], [[] for _ in extra], {}
    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in key:
            t = g[a] / (g[a] - g[b]); key[k] = len(V) + len(newV)
            newV.append(V[a] + t * (V[b] - V[a])); newG.append(0.0)
            for i, e in enumerate(extra): newE[i].append(e[a] + t * (e[b] - e[a]))
        return key[k]
    out = [F[~mixed]]
    for f, sf in zip(F[mixed], s[mixed]):
        lone = [k for k in range(3) if (sf[k] != (sf.sum() > 1))][0]          # the vertex alone on its side
        a, b, c = f[lone], f[(lone + 1) % 3], f[(lone + 2) % 3]
        p, q = cut(a, b), cut(a, c)
        out.append(np.array([[a, p, q], [p, b, c], [p, c, q]]))
    V2 = np.vstack([V] + ([np.array(newV)] if newV else []))
    g2 = np.concatenate([g, np.array(newG)])
    ex = [np.vstack([e] + ([np.array(ne)] if ne else [])) for e, ne in zip(extra, newE)]
    return V2, np.vstack(out), g2, ex
