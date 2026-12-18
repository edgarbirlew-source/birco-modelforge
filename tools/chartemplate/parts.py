"""Separate closed parts built on the template body: clothing, hair and brows
(clipped from the skin by a smooth field, then thickened into a closed shell),
eyeballs and teeth (closed primitives fitted to the MakeHuman helpers)."""
import numpy as np


def untangle(V, T, sel, iters=20):
    """Smooth a surface only where it passes through itself (and the two rings round it),
    limited to the vertices in sel, until no fold is left."""
    V = V.copy()
    nb_pairs = ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2))
    for _ in range(iters):
        bad = self_pass(V, T) & sel
        if not bad.any():
            break
        fix = bad.copy()
        for _ in range(2):
            fix |= np.bincount(T[fix[T].any(1)].ravel(), minlength=len(V)) > 0
        fix &= sel
        nb = np.zeros_like(V); cnt = np.zeros(len(V))
        for a, b in nb_pairs:
            np.add.at(nb, T[:, a], V[T[:, b]]); np.add.at(cnt, T[:, a], 1)
        V[fix] += 0.5 * (nb[fix] / np.maximum(cnt[fix, None], 1) - V[fix])
    return V


def vnormals(V, T):
    n = np.zeros_like(V)
    tri = V[T]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(n, T[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True)
    l[l == 0] = 1
    return n / l


def self_pass(V, T, off=0.0005, k=96, reach=0.02):
    """Points of a surface that sit inside that same surface: a ray going out from just above
    each point, along its normal, meets the back of another face of the part within 2 cm.
    That only happens where the surface has folded or passed through itself (an elbow ring
    pushed inside the upper arm shows as a step around the arm)."""
    N = vnormals(V, T); O = V + N * off
    from scipy.spatial import cKDTree
    a = V[T[:, 0]]; e1 = V[T[:, 1]] - a; e2 = V[T[:, 2]] - a; fn = np.cross(e1, e2); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    _, idx = cKDTree(V[T].mean(1)).query(O + N * reach * 0.4, k)
    A, E1, E2, d = a[idx], e1[idx], e2[idx], N[:, None, :]
    h = np.cross(d, E2); det = (E1 * h).sum(2); ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    sv = O[:, None, :] - A; u = (sv * h).sum(2) * inv
    q = np.cross(sv, E1); v = (q * d).sum(2) * inv; t = (q * E2).sum(2) * inv
    back = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < reach) & ((fn[idx] * d).sum(2) > 0)
    back &= ~(T[idx] == np.arange(len(V))[:, None, None]).any(2)
    return back.any(1)


def clip(attrs, T, f, eps=1e-4):
    """Keep the part of a triangle mesh where f > 0, cutting triangles along f = 0.
    attrs: dict of per-vertex arrays (interpolated linearly on cut edges).
    Returns (attrs_out, tris_out)."""
    f = np.asarray(f, float).copy()
    rng = np.ptp(f) or 1.0
    small = np.abs(f) < eps * rng
    f[small] = np.where(f[small] >= 0, eps * rng, -eps * rng)
    n = len(f)
    keep = np.where(f > 0)[0]
    newid = -np.ones(n, int); newid[keep] = np.arange(len(keep))
    out = {k: [v[keep]] for k, v in attrs.items()}
    cnt = [len(keep)]
    edge = {}

    def ev(a, b):
        key = (a, b) if a < b else (b, a)
        if key in edge:
            return edge[key]
        t = f[a] / (f[a] - f[b])
        for k, v in attrs.items():
            out[k].append((v[a] * (1 - t) + v[b] * t)[None])
        edge[key] = cnt[0]; cnt[0] += 1
        return edge[key]

    tris = []
    inside = f > 0
    for tri in T:
        m = inside[tri]
        s = m.sum()
        if s == 3:
            tris.append(newid[tri])
        elif s == 0:
            continue
        else:
            poly = []
            for i in range(3):
                a, b = tri[i], tri[(i + 1) % 3]
                if inside[a]:
                    poly.append(newid[a])
                if inside[a] != inside[b]:
                    poly.append(ev(a, b))
            for i in range(1, len(poly) - 1):
                tris.append([poly[0], poly[i], poly[i + 1]])
    return {k: np.concatenate(v) for k, v in out.items()}, np.array(tris, int)


def boundary_loops(T):
    from collections import defaultdict
    cnt = defaultdict(int)
    for t in T:
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            cnt[(a, b)] += 1
    nxt = {}
    for (a, b), c in cnt.items():
        if (b, a) not in cnt:
            nxt[a] = b          # directed boundary edge in face order
    loops, seen = [], set()
    for s in list(nxt):
        if s in seen:
            continue
        L = [s]; seen.add(s); c = nxt[s]
        while c != s and c not in seen:
            L.append(c); seen.add(c); c = nxt.get(c, s)
        loops.append(L)
    return loops


def keep_largest(attrs, T, min_frac=0.02):
    """Drop tiny disconnected islands left by the clip."""
    n = len(next(iter(attrs.values())))
    par = np.arange(n)

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, c in T:
        for u, v in ((a, b), (b, c)):
            ru, rv = find(u), find(v)
            if ru != rv:
                par[ru] = rv
    roots = np.array([find(i) for i in range(n)])
    troot = roots[T[:, 0]]
    ids, counts = np.unique(troot, return_counts=True)
    good = ids[counts >= min_frac * len(T)]
    T = T[np.isin(troot, good)]
    used = np.unique(T)
    remap = -np.ones(n, int); remap[used] = np.arange(len(used))
    return {k: v[used] for k, v in attrs.items()}, remap[T]


def subdivide(attrs, T):
    """1-to-4 midpoint subdivision with attribute interpolation."""
    n = len(next(iter(attrs.values())))
    edge = {}
    new = {k: [v] for k, v in attrs.items()}
    cnt = [n]

    def mid(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in edge:
            for k, v in attrs.items():
                new[k].append(((v[a] + v[b]) * 0.5)[None])
            edge[key] = cnt[0]; cnt[0] += 1
        return edge[key]
    out = []
    for a, b, c in T:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        out += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
    return {k: np.concatenate(v) for k, v in new.items()}, np.array(out, int)


def smooth_loops(P, loops, T, iters=6, lam=0.5):
    """Relax boundary loop points along the loop (removes stair steps)."""
    P = P.copy()
    for L in loops:
        L = np.array(L)
        for _ in range(iters):
            q = P[L]
            P[L] = q + lam * (0.5 * (np.roll(q, 1, 0) + np.roll(q, -1, 0)) - q)
    return P


def shell(P, N, T, d_in, d_out, extra=None):
    """Thicken an open surface into a closed shell. d_in/d_out: scalars or per-vertex.
    Returns (V, T, src) where src maps every new vertex to its surface vertex."""
    n = len(P)
    d_in = np.broadcast_to(np.asarray(d_in, float), (n,))
    d_out = np.broadcast_to(np.asarray(d_out, float), (n,))
    Vo = P + N * d_out[:, None]
    Vi = P + N * d_in[:, None]
    V = [Vo, Vi]
    tris = [T, T[:, [0, 2, 1]] + n]
    src = [np.arange(n), np.arange(n)]
    cnt = 2 * n
    for L in boundary_loops(T):
        L = np.array(L)
        # a tall rim over a finely spaced edge gets extra rows, so no rim triangle is a needle
        step = np.linalg.norm(P[np.roll(L, -1)] - P[L], axis=1)
        thick = np.abs(d_out[L] - d_in[L])
        rows = int(np.clip(np.ceil((thick / np.maximum(step, 1e-6)).max() / 10.0), 1, 6))
        ids = [L]                                   # outer loop
        for k in range(1, rows):
            w = k / rows
            V.append(Vo[L] * (1 - w) + Vi[L] * w); src.append(L.copy())
            ids.append(np.arange(cnt, cnt + len(L))); cnt += len(L)
        ids.append(L + n)                           # inner loop
        for r0, r1 in zip(ids[:-1], ids[1:]):
            a0, b0 = r0, np.roll(r0, -1)
            a1, b1 = r1, np.roll(r1, -1)
            tris.append(np.stack([b0, a0, a1], 1))
            tris.append(np.stack([b0, a1, b1], 1))
    return np.concatenate(V), np.concatenate(tris), np.concatenate(src)


def geodesic_from_boundary(P, T, loops, iters=None):
    """Approximate surface distance to the boundary (Dijkstra on edges)."""
    import heapq
    from collections import defaultdict
    adj = defaultdict(list)
    for t in T:
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            w = float(np.linalg.norm(P[a] - P[b]))
            adj[a].append((b, w)); adj[b].append((a, w))
    d = np.full(len(P), np.inf)
    h = []
    for L in loops:
        for v in L:
            d[v] = 0; h.append((0.0, v))
    heapq.heapify(h)
    while h:
        dv, v = heapq.heappop(h)
        if dv > d[v]:
            continue
        for u, w in adj[v]:
            if dv + w < d[u]:
                d[u] = dv + w; heapq.heappush(h, (d[u], u))
    return d


def uv_sphere(c, r, rings=24, segs=36, axis=np.array([0, 0, 1.0])):
    """Closed sphere with poles on `axis`; uv = azimuthal disc around the front pole
    (continuous, no seam). Returns V, T, UV."""
    th = np.linspace(0, np.pi, rings + 1)[1:-1]
    ph = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    a = axis / np.linalg.norm(axis)
    u = np.cross(a, [0, 1, 0]) if abs(a[1]) < 0.9 else np.cross(a, [1, 0, 0])
    u /= np.linalg.norm(u); v = np.cross(a, u)
    pts, uv = [c + r * a], [[0.5, 0.5]]
    for t in th:
        for p in ph:
            d = np.cos(t) * a + np.sin(t) * (np.cos(p) * u + np.sin(p) * v)
            pts.append(c + r * d)
            rr = 0.5 * t / np.pi
            uv.append([0.5 + rr * np.cos(p), 0.5 + rr * np.sin(p)])
    pts.append(c - r * a); uv.append([0.5, 1.0])
    V = np.array(pts); UV = np.array(uv)
    T = []
    for j in range(segs):
        T.append([0, 1 + (j + 1) % segs, 1 + j])  # winding fixed below
    for i in range(rings - 2):
        for j in range(segs):
            a0 = 1 + i * segs + j; a1 = 1 + i * segs + (j + 1) % segs
            b0 = a0 + segs; b1 = a1 + segs
            T += [[a0, a1, b1], [a0, b1, b0]]
    last = len(V) - 1; base = 1 + (rings - 2) * segs
    for j in range(segs):
        T.append([last, base + j, base + (j + 1) % segs])
    T = np.array(T)
    # make all faces point outward
    tri = V[T]; fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    flip = ((tri.mean(1) - c) * fn).sum(1) < 0
    T[flip] = T[flip][:, [0, 2, 1]]
    return V, T, UV


def eye_texture(size=512, iris=(0.33, 0.19, 0.09), iris_r=0.62, pupil_r=0.27, seed=1):
    """Eyeball texture for the azimuthal uv: centre = front pole.
    iris_r/pupil_r are polar angles in radians."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / (size - 1) - 0.5
    rr = np.hypot(x, y) * 2 * np.pi          # polar angle from the front pole
    ang = np.arctan2(y, x)
    img = np.ones((size, size, 3)) * np.array([0.96, 0.95, 0.93])
    vein = 0.03 * np.clip((rr - 1.2) / 1.0, 0, 1)
    img -= vein[..., None] * np.array([0, 1, 1])
    ir = np.array(iris)
    streak = 0.85 + 0.15 * np.sin(ang * 37 + rng.normal() ) * np.sin(ang * 13)
    radial = 0.75 + 0.55 * (rr / iris_r)
    iris_col = ir[None, None, :] * (streak * radial)[..., None]
    t = np.clip((iris_r - rr) / 0.03, 0, 1)
    img = img * (1 - t[..., None]) + iris_col * t[..., None]
    limb = np.exp(-((rr - iris_r + 0.02) / 0.025) ** 2) * 0.6
    img *= (1 - limb)[..., None]
    p = np.clip((pupil_r - rr) / 0.02, 0, 1)
    img = img * (1 - p[..., None]) + 0.02 * p[..., None]
    img = np.clip(img, 0, 1)
    from PIL import Image
    import io
    buf = io.BytesIO()
    Image.fromarray((img * 255).astype(np.uint8)).save(buf, 'PNG')
    return buf.getvalue()


def tube_arch(pts, radius, closed_ends=True, segs=10):
    """Closed tube along a polyline (used for teeth rows)."""
    pts = np.asarray(pts)
    V, T = [], []
    n = len(pts)
    for i in range(n):
        tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tg /= np.linalg.norm(tg)
        up = np.array([0, 1.0, 0])
        s = np.cross(tg, up); s /= np.linalg.norm(s); u = np.cross(s, tg)
        r = radius[i] if np.ndim(radius) else radius
        for j in range(segs):
            a = 2 * np.pi * j / segs
            V.append(pts[i] + r[0] * np.cos(a) * s + r[1] * np.sin(a) * u if np.ndim(r) else pts[i] + r * (np.cos(a) * s + np.sin(a) * u))
    for i in range(n - 1):
        for j in range(segs):
            a0 = i * segs + j; a1 = i * segs + (j + 1) % segs
            T += [[a0, a1 + segs, a1], [a0, a0 + segs, a1 + segs]]
    V = list(V)
    c0 = len(V); V.append(pts[0]); c1 = len(V); V.append(pts[-1])
    for j in range(segs):
        T.append([c0, j, (j + 1) % segs])
        b = (n - 1) * segs
        T.append([c1, b + (j + 1) % segs, b + j])
    V = np.array(V); T = np.array(T)
    tri = V[T]; fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    cen = V.mean(0)
    # orient using signed volume
    vol = (np.cross(tri[:, 0], tri[:, 1]) * tri[:, 2]).sum()
    if vol < 0:
        T = T[:, [0, 2, 1]]
    return V, T


def clean_slivers(attrs, T, max_aspect=8.0, passes=8):
    """Collapse the short edge of thin triangles (left by clipping and loop smoothing).
    Keeps the mesh manifold (link condition) and never flips a triangle.
    A boundary vertex is never moved off the boundary."""
    A = {k: v.copy() for k, v in attrs.items()}
    T = np.asarray(T).copy()
    for _ in range(passes):
        P = A['P']
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        L = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1)
        area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        asp = L.max(1) ** 2 / np.maximum(area2, 1e-20)
        bad = np.where(asp > max_aspect)[0]
        if not len(bad):
            break
        # adjacency
        from collections import defaultdict
        vt = defaultdict(set)
        ecount = defaultdict(int)
        for ti, t in enumerate(T):
            for i in range(3):
                vt[t[i]].add(ti)
                e = (min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3]))
                ecount[e] += 1
        bvert = set()
        for (u, v), k in ecount.items():
            if k == 1:
                bvert.add(u); bvert.add(v)
        nbr = lambda v: {x for ti in vt[v] for x in T[ti]} - {v}
        dead_t = np.zeros(len(T), bool)
        touched = set()
        remap = np.arange(len(P))
        done = 0
        for ti in bad[np.argsort(-asp[bad])]:
            if dead_t[ti]:
                continue
            t = T[ti]
            k = int(np.argmin(L[ti]))
            u, v = t[k], t[(k + 1) % 3]
            if u in touched or v in touched:
                continue
            e = (min(u, v), max(u, v))
            ub, vb = u in bvert, v in bvert
            if ub and vb and ecount[e] != 1:
                continue            # would pinch two boundary runs together
            # keep the boundary vertex; otherwise keep u and move it to the midpoint
            if vb and not ub:
                u, v = v, u
            keep_pos = P[u] if (u in bvert) else 0.5 * (P[u] + P[v])
            # link condition
            shared = nbr(u) & nbr(v)
            opp = {x for tj in (vt[u] & vt[v]) for x in T[tj]} - {u, v}
            if shared != opp:
                continue
            # flip test on triangles that change
            ok = True
            for tj in (vt[u] | vt[v]) - (vt[u] & vt[v]):
                tt = T[tj].copy()
                p0 = P[tt].copy()
                n0 = np.cross(p0[1] - p0[0], p0[2] - p0[0])
                tt[tt == v] = u
                p1 = P[tt].copy(); p1[tt == u] = keep_pos
                n1 = np.cross(p1[1] - p1[0], p1[2] - p1[0])
                if np.dot(n0, n1) <= 0.2 * np.linalg.norm(n0) * np.linalg.norm(n1):
                    ok = False; break
            if not ok:
                continue
            w = 0.0 if u in bvert else 0.5
            for key in A:
                A[key][u] = A[key][u] * (1 - w) + A[key][v] * w
            A['P'][u] = keep_pos
            for tj in vt[u] & vt[v]:
                dead_t[tj] = True
            for tj in vt[v]:
                T[tj][T[tj] == v] = u
            remap[v] = u
            touched |= {u, v} | nbr(u)
            done += 1
        T = T[~dead_t]
        if not done:
            break
    used = np.unique(T)
    rm = -np.ones(len(A['P']), int); rm[used] = np.arange(len(used))
    A = {k: v[used] for k, v in A.items()}
    if 'N' in A:
        A['N'] = A['N'] / np.maximum(np.linalg.norm(A['N'], axis=1, keepdims=True), 1e-12)
    return A, rm[T]


def relax_slivers(V, T, iters, max_aspect=12.0, min_len=0.004):
    """Even out long thin triangles (where tall lock bumps meet the flat scalp layer) by
    pulling their corners toward the middle of their neighbours, a step at a time."""
    V = V.copy()
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    E = np.concatenate([E, E[:, ::-1]])
    for _ in range(iters):
        a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        L = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1).max(1)
        ar = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
        bad = (L * L / np.maximum(2 * ar, 1e-18) > max_aspect) & (L > min_len)
        if not bad.any():
            break
        fix = np.zeros(len(V), bool); fix[T[bad].ravel()] = True
        nb = np.zeros_like(V); cnt = np.zeros(len(V))
        np.add.at(nb, E[:, 0], V[E[:, 1]]); np.add.at(cnt, E[:, 0], 1)
        V[fix] += 0.5 * (nb[fix] / np.maximum(cnt[fix, None], 1) - V[fix])
    return V


def flip_slivers(V, T, max_aspect=12.0, passes=6):
    """Flip the long edge of thin triangles on a closed mesh when the flip makes both
    neighbours rounder and keeps them facing the same way. Vertices never move."""
    T = T.copy()

    def aspect(a, b, c):
        L = max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c))
        ar = 0.5 * np.linalg.norm(np.cross(b - a, c - a))
        return L * L / max(2 * ar, 1e-18)

    for _ in range(passes):
        edge = {}
        for t, tri in enumerate(T):
            for k in range(3):
                edge[(tri[k], tri[(k + 1) % 3])] = t
        changed = 0
        lmax, asp = None, None
        for t in range(len(T)):
            a, b, c = T[t]
            if aspect(V[a], V[b], V[c]) <= max_aspect:
                continue
            # longest edge of t, as (i, j) with k opposite
            cand = [(a, b, c), (b, c, a), (c, a, b)]
            i, j, k = max(cand, key=lambda e: np.linalg.norm(V[e[0]] - V[e[1]]))
            u = edge.get((j, i))
            if u is None:
                continue
            l = [x for x in T[u] if x != i and x != j][0]
            if (k, l) in edge or (l, k) in edge or k == l:
                continue
            n_old = np.cross(V[j] - V[i], V[k] - V[i]) + np.cross(V[i] - V[j], V[l] - V[j])
            t1, t2 = (k, l, j), (l, k, i)
            n1 = np.cross(V[t1[1]] - V[t1[0]], V[t1[2]] - V[t1[0]])
            n2 = np.cross(V[t2[1]] - V[t2[0]], V[t2[2]] - V[t2[0]])
            if n1 @ n_old <= 0 or n2 @ n_old <= 0:
                continue
            old = max(aspect(*V[[i, j, k]]), aspect(*V[[j, i, l]]))
            new = max(aspect(*V[list(t1)]), aspect(*V[list(t2)]))
            if new >= old:
                continue
            for tri in (T[t], T[u]):
                for m in range(3):
                    edge.pop((tri[m], tri[(m + 1) % 3]), None)
            T[t] = t1; T[u] = t2
            for tt in (t, u):
                for m in range(3):
                    edge[(T[tt][m], T[tt][(m + 1) % 3])] = tt
            changed += 1
        if not changed:
            break
    return T

