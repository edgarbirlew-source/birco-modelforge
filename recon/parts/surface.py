"""Surface tools for any vehicle body given as a parametric surface F(s, u) (inches) with outward normals.

  DenseSurface        a fine triangulation of the body with per-vertex position, normal and (s, u)
  loops()             iso-contour loops of a region field phi(P, N) on that triangulation (phi < 0 inside, ~inches)
  opening_cutter()    a closed cutter for an opening: rolled edge (quarter-round lip) at the skin, then straight walls
                      to a set depth, with a flat floor for pockets (lamp buckets, intakes) or open into a cavity
                      (windows). Subtracting it from the body solid gives real depth and a panel edge that folds inward.
  band_solid()        a closed panel that sits inside an opening: glass (phi < lo) or a seal ring (lo < phi < hi),
                      between two depths below the skin. Edge points come from the exact iso-contour; the interior is
                      a coarse triangulation, so a large glass panel costs few triangles.
  groove_cutter()     a panel-gap groove (width, depth, rounded edges) along the zero set of a seam field.
Everything is generic: the regions and seams are functions of the surface point and normal, nothing GT40-specific.
"""
import numpy as np, trimesh
import manifold3d as mf
import triangle as tr
from scipy.interpolate import LinearNDInterpolator
from shapely.geometry import Polygon


def _unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-12)


class DenseSurface:
    """Fine triangulation of the closed body surface: V (inches), N (unit normals), ST (s, u), F (triangles)."""
    def __init__(self, b, normals, ns=760, nu=880):
        s = np.linspace(0, 1, ns + 1); u = np.arange(nu) / nu
        S, U = np.meshgrid(s, u, indexing='ij'); idx = np.arange(S.size).reshape(S.shape)
        a = idx[:-1, :]; c = idx[1:, :]; d = np.roll(idx[1:, :], -1, 1); e = np.roll(idx[:-1, :], -1, 1)
        j = np.arange(nu)[None, :].repeat(ns, 0); flip = j >= nu // 2          # mirror-symmetric diagonals
        t1 = np.where(flip[..., None], np.stack([a, c, e], -1), np.stack([a, c, d], -1))
        t2 = np.where(flip[..., None], np.stack([e, c, d], -1), np.stack([a, d, e], -1))
        F = np.concatenate([t1.reshape(-1, 3), t2.reshape(-1, 3)])
        # weld each pole ring (s = 0 and s = 1) into one vertex, so contours round a pole close properly
        remap = np.arange(S.size); remap[idx[0, :]] = idx[0, 0]; remap[idx[-1, :]] = idx[-1, 0]; F = remap[F]
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        self.F = F
        self.ST = np.c_[S.ravel(), U.ravel()]
        self.V = b.eval(self.ST[:, 0], self.ST[:, 1])
        N = normals(b, self.ST[:, 0], self.ST[:, 1])
        # analytic normals can flip sign on the end caps and degrade near the poles: orient them by a coarse,
        # consistently wound mesh of the same surface (its outward vertex normals), and use those where they fail
        from scipy.spatial import cKDTree
        cs = max(ns // 4, 60); cu = max(nu // 4, 60)
        s2 = np.linspace(0, 1, cs + 1); u2 = np.arange(cu) / cu; S2, U2 = np.meshgrid(s2, u2, indexing='ij')
        id2 = np.arange(S2.size).reshape(S2.shape)
        a2 = id2[:-1, :]; c2 = id2[1:, :]; d2 = np.roll(id2[1:, :], -1, 1); e2 = np.roll(id2[:-1, :], -1, 1)
        F2 = np.concatenate([np.stack([a2, c2, d2], -1).reshape(-1, 3), np.stack([a2, d2, e2], -1).reshape(-1, 3)])
        V2 = b.eval(S2.ravel(), U2.ravel()); m2 = trimesh.Trimesh(V2, F2, process=False); m2.merge_vertices()
        m2.update_faces(m2.nondegenerate_faces()); m2.remove_unreferenced_vertices()
        Nr = m2.vertex_normals * (1.0 if m2.volume > 0 else -1.0)
        _, j = cKDTree(m2.vertices).query(self.V); Nr = Nr[j]
        ok = np.isfinite(N).all(1) & (np.linalg.norm(N, axis=1) > 0.5)
        N = np.where(ok[:, None], N, Nr); dp = np.einsum('ij,ij->i', _unit(N), Nr)
        N = np.where((dp < 0)[:, None], -N, N); N = np.where((np.abs(dp) < 0.9)[:, None], Nr, N)
        for attr, sgn in (('x_nose', 1.0), ('x_tail', -1.0)):           # flat end panels (if the body has them)
            xe = getattr(b, attr, None)
            if xe is not None: N[np.abs(self.V[:, 0] - xe) < 1e-3] = [sgn, 0.0, 0.0]
        self.N = _unit(N); self.b = b; self.normals = normals
        self.edge = float(np.median(np.linalg.norm(self.V[self.F[:, 0]] - self.V[self.F[:, 1]], axis=1)))

    def field(self, fn):
        return fn(self.V, self.N)

    def loops(self, f, level=0.0, min_len=3.0, continuity=None):
        """Closed iso-contour loops of the vertex field f at `level`. Each loop: dict(P, N, ST) arrays (ordered).
        Crossings where the field jumps (|f| large on both ends: a discontinuous seam field) are dropped."""
        g = f - level; F = self.F; sg = g[F] > 0
        cross = sg.any(1) & ~sg.all(1); Fc = F[cross]
        E = np.sort(np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]]), 1)
        E = np.unique(E, axis=0); E = E[(g[E[:, 0]] > 0) != (g[E[:, 1]] > 0)]
        ok = (np.abs(g[E[:, 0]]) + np.abs(g[E[:, 1]]) < continuity * max(self.edge, 1e-3) + 1.0) if continuity else np.ones(len(E), bool)
        key = {(int(p), int(q)): k for k, (p, q) in enumerate(E) if ok[k]}
        t = g[E[:, 0]] / (g[E[:, 0]] - g[E[:, 1]])
        P = self.V[E[:, 0]] + t[:, None] * (self.V[E[:, 1]] - self.V[E[:, 0]])
        N = _unit(self.N[E[:, 0]] + t[:, None] * (self.N[E[:, 1]] - self.N[E[:, 0]]))
        sa, sb = self.ST[E[:, 0]], self.ST[E[:, 1]]; du = sb[:, 1] - sa[:, 1]; du -= np.round(du)
        ST = np.c_[sa[:, 0] + t * (sb[:, 0] - sa[:, 0]), np.mod(sa[:, 1] + t * du, 1.0)]
        adj = {}
        for tri in Fc:
            ks = []
            for p, q in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                k = key.get((min(int(p), int(q)), max(int(p), int(q))))
                if k is not None: ks.append(k)
            if len(ks) == 2:
                adj.setdefault(ks[0], []).append(ks[1]); adj.setdefault(ks[1], []).append(ks[0])
        seen = set(); out = []
        for start in adj:
            if start in seen: continue
            chain = [start]; seen.add(start); prev = None; cur = start; closed = False
            while True:
                nxt = [k for k in adj[cur] if k != prev]
                if not nxt: break
                n_ = nxt[0]
                if n_ == start: closed = True; break
                if n_ in seen: break
                chain.append(n_); seen.add(n_); prev, cur = cur, n_
            if not closed:     # walk the other way from the start to collect the whole open chain
                prev = chain[1] if len(chain) > 1 else None; cur = start; head = []
                while True:
                    nxt = [k for k in adj[cur] if k != prev and k not in seen]
                    if not nxt: break
                    n_ = nxt[0]; head.append(n_); seen.add(n_); prev, cur = cur, n_
                chain = head[::-1] + chain
            c = np.array(chain); L = np.linalg.norm(np.diff(P[c], axis=0), axis=1).sum()
            if L >= min_len: out.append(dict(P=P[c], N=N[c], ST=ST[c], closed=closed))
        return out


def smooth_loop(loop, it=6, w=0.5):
    """Light Laplacian smoothing of a closed contour (removes cusps where a region's corner is sharp), so offsets of
    the loop (rolled edges, seals) never fold. The same smoothing is applied to every loop of an opening."""
    P = loop['P'].copy()
    for _ in range(it): P = (1 - w) * P + w * 0.5 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    return dict(loop, P=P)


def resample(loop, h, closed=True):
    """Resample a loop / polyline to spacing ~h (inches) by 3D arc length (positions, normals, (s, u))."""
    if closed: loop = smooth_loop(resample_raw(loop, 0.12))
    return resample_raw(loop, h, closed)


def resample_raw(loop, h, closed=True):
    P, N, ST = loop['P'], loop['N'], loop['ST']
    if closed: P, N, ST = np.r_[P, P[:1]], np.r_[N, N[:1]], np.r_[ST, ST[:1]]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(int(np.ceil(d[-1] / h)), 4 if closed else 2)
    q = np.linspace(0, d[-1], n + (0 if closed else 1), endpoint=not closed)
    Pi = np.stack([np.interp(q, d, P[:, k]) for k in range(3)], -1)
    Ni = _unit(np.stack([np.interp(q, d, N[:, k]) for k in range(3)], -1))
    u = np.unwrap(ST[:, 1] * 2 * np.pi) / (2 * np.pi)
    STi = np.c_[np.interp(q, d, ST[:, 0]), np.mod(np.interp(q, d, u), 1.0)]
    return dict(P=Pi, N=Ni, ST=STi, closed=closed)


def simplify_path(loop, tol=0.025, closed=True, hmax=4.0):
    """Ramer-Douglas-Peucker on a dense 3D path (keeps (s, u) and normals), with a maximum spacing."""
    P = loop['P']; n = len(P); keep = np.zeros(n, bool); keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1: continue
        a, b = P[i], P[j]; ab = b - a; L = np.linalg.norm(ab)
        seg = P[i + 1:j] - a
        dist = np.linalg.norm(np.cross(seg, ab / max(L, 1e-9)), axis=1) if L > 1e-9 else np.linalg.norm(seg, axis=1)
        k = int(np.argmax(dist)); far = dist[k] > tol or L > hmax
        if far:
            m = i + 1 + k if dist[k] > tol else (i + j) // 2; keep[m] = True; stack += [(i, m), (m, j)]
    idx = np.nonzero(keep)[0]
    return dict(P=P[idx], N=loop['N'][idx], ST=loop['ST'][idx], closed=closed)


def frame(loop, phi):
    """Per-point outward in-surface direction O (pointing out of the region phi < 0)."""
    P, N = loop['P'], loop['N']
    T = np.roll(P, -2, 0) - np.roll(P, 2, 0); O = _unit(np.cross(T, N))
    e = 0.05; up = phi(P + e * O, N) - phi(P - e * O, N)
    if (up < 0).mean() > 0.5: O = -O
    return O


def _cap(points3, axis, reverse=False):
    """Triangulate a closed polygon (3D points) by projecting onto the plane normal to `axis`."""
    import mapbox_earcut as earcut
    e1 = _unit(np.cross(axis, [0.0, 0.0, 1.0] if abs(axis[2]) < 0.9 else [1.0, 0.0, 0.0])); e2 = np.cross(axis, e1)
    q = np.c_[points3 @ e1, points3 @ e2]
    tris = earcut.triangulate_float64(q, np.array([len(q)], np.uint32)).reshape(-1, 3)
    return tris[:, ::-1] if reverse else tris


def _closed_loft(layers, cap_axis, labels_band, label_top, label_bot, props):
    """Closed tube from ring layers (list of (n, 3)), capped at both ends. Returns (V, F, face_labels, vertex props)."""
    n = len(layers[0]); V = np.concatenate(layers); F = []; FL = []
    for k in range(len(layers) - 1):
        a = np.arange(n) + k * n; b = np.roll(a, -1); c = b + n; d = a + n
        F.append(np.r_[np.c_[a, b, c], np.c_[a, c, d]]); FL.append(np.full(2 * n, labels_band[k]))
    Ft = _cap(layers[0], cap_axis); Fb = _cap(layers[-1], cap_axis) + (len(layers) - 1) * n
    F = np.concatenate(F + [Ft, Fb]); FL = np.concatenate(FL + [np.full(len(Ft), label_top), np.full(len(Fb), label_bot)])
    m = trimesh.Trimesh(V, F, process=False)
    if not m.is_winding_consistent:
        trimesh.repair.fix_winding(m)
    if m.volume < 0: m.invert()
    return m.vertices, m.faces, FL, np.tile(props, (len(layers), 1))


def to_manifold(V, F, labels, props):
    vp = np.c_[V, props].astype(np.float32)
    out = mf.Manifold(mf.Mesh(vert_properties=vp, tri_verts=np.asarray(F, np.uint32), face_id=np.asarray(labels, np.uint32)))
    if out.status() != mf.Error.NoError: raise RuntimeError(f'cutter not manifold: {out.status()}')
    return out


def opening_cutter(loop, phi, region_V, lid, depth, lip=0.2, walls='normal', h=0.45, above=0.35, axis=None, floor=None):
    """Cutter for one opening. loop: iso-contour loop of the region (level 0); region_V: skin points inside the region
    (so the top cap clears the whole skin); lid = (lip_label, wall_label, floor_label).
    walls='normal': walls follow the local normal to `depth` (windows into a cavity);
    walls='axis':   walls run along the opening's mean axis to a flat floor `depth` below the shallowest edge point
                    (or at the plane axis . X = floor when given)."""
    L = resample(loop, h); P, N, ST = L['P'], L['N'], L['ST']; O = frame(L, phi)
    ax = _unit(N.mean(0)) if axis is None else np.asarray(axis, float)
    top = P + lip * O + above * N
    c_top = max(float((region_V @ ax).max()), float((top @ ax).max())) + 1.0
    layers = [top + (c_top - top @ ax)[:, None] * ax, top]
    k = 3
    for d in np.linspace(0, lip, k)[:]:
        o = lip - np.sqrt(max(lip ** 2 - (lip - d) ** 2, 0.0))
        layers.append(P + o * O - d * N)
    base = layers[-1]
    if walls == 'normal':
        layers.append(base - (depth - lip) * N)
    else:
        c_bot = (float((P @ ax).min()) - depth) if floor is None else float(floor)
        layers.append(base + (c_bot - base @ ax)[:, None] * ax)
    lab_lip, lab_wall, lab_floor = lid
    bands = [lab_lip, lab_lip] + [lab_lip] * (k - 1) + [lab_wall]
    V, F, FL, pr = _closed_loft(layers, ax, bands, lab_lip, lab_floor, ST)
    return to_manifold(V, F, FL, pr), dict(axis=ax, n=len(P), P=P, N=N, O=O, floor=float((layers[-1] @ ax).min()),
                                           rim=float((P @ ax).min()), lip=lip)


def pocket_core(P, N, ax, floor, clear=0.06, lip=0.2, top=3.0):
    """The free space inside a pocket cut by opening_cutter(walls='axis'): the opening's outline seen along the axis
    (the rim and the bottom of its rolled lip), shrunk by `clear` in the plane normal to the axis, from `clear` above
    the floor to `top` above the rim. Parts placed inside are clipped to it, so they sit `clear` from the walls."""
    ax = _unit(ax); e1 = _unit(np.cross(ax, [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0])); e2 = np.cross(ax, e1)
    to2 = lambda X: np.c_[X @ e1, X @ e2].astype(float).tolist()
    cs = mf.CrossSection([to2(P)], mf.FillRule.NonZero) ^ mf.CrossSection([to2(P - lip * N)], mf.FillRule.NonZero)
    cs = cs.offset(-clear, mf.JoinType.Round, 2.0, 16)
    z0 = floor + clear; z1 = float((P @ ax).max()) + top
    m = cs.extrude(z1 - z0).translate([0.0, 0.0, z0])
    return m.transform(np.c_[e1, e2, ax, np.zeros(3)])


def _patch_mesh(ds, f, outer, inner, ax, h_in=1.5, h_edge=0.4):
    """Triangulated patch between an outer loop and an optional inner loop (2D constrained triangulation in the plane
    normal to ax), lifted onto the surface. Returns V (on the surface), N, ST, F, boundary loops (vertex index arrays)."""
    e1 = _unit(np.cross(ax, [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0])); e2 = np.cross(ax, e1)
    to2 = lambda X: np.c_[X @ e1, X @ e2]
    rings = [resample(outer, h_edge)] + ([resample(inner, h_edge)] if inner is not None else [])
    pts = []; segs = []; bnd = []; o = 0
    for r in rings:
        q = to2(r['P']); n = len(q); pts.append(q); segs.append(np.c_[np.arange(n), (np.arange(n) + 1) % n] + o)
        bnd.append(np.arange(n) + o); o += n
    poly = Polygon(pts[0], [pts[1]] if inner is not None else None)
    mn, mx = pts[0].min(0), pts[0].max(0)
    gx, gy = np.meshgrid(np.arange(mn[0], mx[0], h_in), np.arange(mn[1], mx[1], h_in)); G = np.c_[gx.ravel(), gy.ravel()]
    from shapely import contains_xy
    keep = contains_xy(poly.buffer(-0.6 * h_in), G[:, 0], G[:, 1]); G = G[keep]
    A = dict(vertices=np.r_[np.concatenate(pts), G], segments=np.concatenate(segs))
    if inner is not None:
        rp = Polygon(pts[1]).representative_point(); A['holes'] = np.array([[rp.x, rp.y]])
    T = tr.triangulate(A, 'p')
    V2 = T['vertices']; F = T['triangles']
    # lift: interpolate the dense surface (points of the region and a margin) over the projection
    sel = f < (np.max([0.0]) + 2.0)
    sel &= (ds.N @ ax) > 0.05
    src2 = to2(ds.V[sel]); box = (src2[:, 0] > mn[0] - 3) & (src2[:, 0] < mx[0] + 3) & (src2[:, 1] > mn[1] - 3) & (src2[:, 1] < mx[1] + 3)
    src2 = src2[box]; idx = np.nonzero(sel)[0][box]
    I = LinearNDInterpolator(src2, np.c_[ds.V[idx], ds.N[idx], np.c_[ds.ST[idx, 0], np.cos(2 * np.pi * ds.ST[idx, 1]), np.sin(2 * np.pi * ds.ST[idx, 1])]])
    Z = I(V2)
    nb = o
    Vb = np.concatenate([r['P'] for r in rings]); Nb = np.concatenate([r['N'] for r in rings]); STb = np.concatenate([r['ST'] for r in rings])
    V = Z[:, :3].copy(); N = _unit(Z[:, 3:6]); ST = np.c_[Z[:, 6], np.mod(np.arctan2(Z[:, 8], Z[:, 7]) / (2 * np.pi), 1.0)]
    V[:nb] = Vb; N[:nb] = Nb; ST[:nb] = STb                        # boundary points exactly on the iso-contour
    if not np.isfinite(V).all(): raise RuntimeError('patch lift failed (point outside the surface projection)')
    return V, N, ST, F, bnd


def band_solid(ds, f, loops_hi, loops_lo, d0, d1, ax, h_in=1.5, h_edge=0.4):
    """Closed panel over the surface between two depths (d0 < d1, inches below the skin):
    loops_hi = boundary at the outer level, loops_lo = optional inner boundary (a seal ring)."""
    V, N, ST, F, bnd = _patch_mesh(ds, f, loops_hi, loops_lo, ax, h_in, h_edge)
    n = len(V); Vt = V - d0 * N; Vb = V - d1 * N
    Ft = F; Fb = F[:, ::-1] + n
    side = []
    for ring in bnd:
        a = ring; b_ = np.roll(ring, -1)
        side.append(np.c_[a, b_ + n, b_]); side.append(np.c_[a, a + n, b_ + n])
    Fall = np.concatenate([Ft, Fb] + side)
    m = trimesh.Trimesh(np.r_[Vt, Vb], Fall, process=False)
    trimesh.repair.fix_winding(m)
    if m.volume < 0: m.invert()
    return m, np.r_[ST, ST]


def groove_cutter(path, w=0.12, depth=0.22, ch=0.05, up=0.4, closed=True, label=0):
    """Panel-gap groove along a surface path: hull of consecutive convex cross-sections (rounded-off edges via a
    chamfer `ch` either side at the skin), united."""
    P, N = path['P'], path['N']; n = len(P)
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
    O = _unit(np.cross(T, N))
    secs = []
    for i in range(n):
        p, nn, o = P[i], N[i], O[i]
        q = [p + s * (w / 2 + ch) * o + up * nn for s in (-1, 1)] + [p + s * (w / 2 + ch) * o for s in (-1, 1)]
        q += [p + s * (w / 2) * o - ch * nn for s in (-1, 1)] + [p + s * (w / 2) * o - depth * nn for s in (-1, 1)]
        secs.append(np.array(q))
    parts = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        parts.append(mf.Manifold.hull_points(np.r_[secs[i], secs[j]].astype(np.float32)))
    g = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    return g
