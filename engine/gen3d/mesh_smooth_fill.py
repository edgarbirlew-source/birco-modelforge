"""Smooth and fill a scanned mesh (Fine build / photogrammetry), on the CPU, no GPU and no new photos.

Edgar 2026-12-08 on the pink slide: "how do we smooth it out and fill the gaps?" A Fine build is the measured surface:
rough (depth noise), with small gaps where no two photos agreed, white or dark flecks along edges (floor and background
colours caught at the rim) and loose crumbs. This step works for any scanned object:
  1. drops loose crumbs: pieces smaller than `island` of the biggest piece;
  2. fills gaps up to `hole` (a fraction of the object's size) with patches spanned only between the gap's own edge
     points, so the filled skin follows the surface around it; bigger openings (the underside a slide stands on, which
     no photo saw) stay open: nothing is invented there;
  3. smooths the surface with Taubin smoothing (keeps the volume, unlike plain averaging, so a strap does not shrink),
     then checks that no point moved more than `max_move` of the object's size (else it uses fewer passes);
  4. cleans the colours: a vertex much lighter or darker than its neighbours (a fleck) takes their median colour, over
     several rounds so a patch of flecks shrinks from its edge inward, then
     a light blur evens out the speckle. Shape colours stay the photo colours.
The GLB's material is double-sided (capture_mesh.write_glb): a scan is one skin with no thickness, so from inside or
below a viewer that hides back faces would show you straight through it (Edgar's slide, 2026-12-08).
Reads and writes GLB (the capture's vertex-colour mesh, any node transforms applied). Prints a JSON report.
Run: python mesh_smooth_fill.py in.glb out.glb [--hole 0.12] [--passes 40]
"""
import argparse, json, os, struct, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gpu'))
from capture_mesh import write_glb  # noqa: E402  same writer as the Fine build (unlit, linear u16 colours)

COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def _quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _node_mat(n):
    M = np.eye(4)
    if 'matrix' in n:
        return np.array(n['matrix'], float).reshape(4, 4).T
    S = np.diag(list(n.get('scale', [1, 1, 1])) + [1])
    R = np.eye(4); R[:3, :3] = _quat(n.get('rotation', [0, 0, 0, 1]))
    T = np.eye(4); T[:3, 3] = n.get('translation', [0, 0, 0])
    return T @ R @ S @ M


def read_glb(path):
    """Every triangle primitive of the GLB, in world space: V (n,3), F (m,3), C (n,3) sRGB 0..1 or None."""
    b = open(path, 'rb').read()
    jl = struct.unpack_from('<I', b, 12)[0]
    gl = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]

    def acc(i):
        a = gl['accessors'][i]; v = gl['bufferViews'][a['bufferView']]
        dt = COMP[a['componentType']]; k = NCOMP[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = v.get('byteStride', 0) or np.dtype(dt).itemsize * k
        raw = np.frombuffer(bin_, np.uint8, count=stride * (a['count'] - 1) + np.dtype(dt).itemsize * k, offset=off)
        arr = np.lib.stride_tricks.as_strided(raw, (a['count'], np.dtype(dt).itemsize * k), (stride, 1)).copy().view(dt).reshape(a['count'], k)
        if a.get('normalized'):
            arr = arr.astype(np.float64) / np.iinfo(dt).max
        return arr

    Vs, Fs, Cs, n0 = [], [], [], 0
    def walk(ni, M):
        nonlocal n0
        n = gl['nodes'][ni]; M = M @ _node_mat(n)
        if 'mesh' in n:
            for p in gl['meshes'][n['mesh']]['primitives']:
                if p.get('mode', 4) != 4:
                    continue
                V = acc(p['attributes']['POSITION']).astype(np.float64)
                V = V @ M[:3, :3].T + M[:3, 3]
                F = acc(p['indices']).reshape(-1, 3).astype(np.int64) if 'indices' in p else np.arange(len(V)).reshape(-1, 3)
                if 'COLOR_0' in p['attributes']:
                    c = acc(p['attributes']['COLOR_0'])[:, :3].astype(np.float64)
                    if c.max() > 1.0:
                        c = c / 255.
                    c = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, 1), 1 / 2.4) - 0.055)   # linear -> sRGB
                else:
                    c = np.full((len(V), 3), 0.8)
                Vs.append(V); Fs.append(F + n0); Cs.append(c); n0 += len(V)
        for c in n.get('children', []):
            walk(c, M)
    for r in gl['scenes'][gl.get('scene', 0)]['nodes']:
        walk(r, np.eye(4))
    if not Vs:
        raise ValueError('no triangle mesh in ' + path)
    return np.vstack(Vs), np.vstack(Fs), np.vstack(Cs)


def neighbours(F, n):
    """Vertex adjacency as CSR (indptr, indices)."""
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
    e = np.unique(e, axis=0)
    ptr = np.zeros(n + 1, np.int64); np.add.at(ptr, e[:, 0] + 1, 1); ptr = np.cumsum(ptr)
    return ptr, e[:, 1]


def ring_mean(X, ptr, idx):
    s = np.add.reduceat(X[idx], ptr[:-1], axis=0) if len(idx) else X.copy()
    cnt = np.diff(ptr)[:, None]
    out = X.copy(); has = cnt[:, 0] > 0
    out[has] = s[has] / cnt[has]
    return out


def ring_median(C, ptr, idx, k=12):
    """Median colour of each vertex's ring (first k neighbours), vectorised."""
    n = len(C); deg = np.minimum(np.diff(ptr), k)
    J = np.full((n, k), -1, np.int64)
    pos = np.arange(k)[None, :]
    take = pos < deg[:, None]
    J[take] = idx[(ptr[:-1, None] + pos)[take]]
    R = np.where(take[..., None], C[np.maximum(J, 0)], np.nan)
    med = np.nanmedian(R, axis=1) if k else C
    return np.where(deg[:, None] > 0, med, C)


def clean_colours(C, F, flecks=0.18, blur=2, rounds=5):
    """Flecks (a vertex far from its neighbours' median brightness) take the neighbours' median colour; then a light blur."""
    ptr, idx = neighbours(F, len(C))
    w = np.array([0.2126, 0.7152, 0.0722])
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        med = ring_median(C, ptr, idx)
    C = C.copy(); bad = np.zeros(len(C), bool)
    for it in range(rounds):   # a patch of flecks shrinks from its edge inward, one ring per round
        if it:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', RuntimeWarning)
                med = ring_median(C, ptr, idx)
        b = (np.diff(ptr) > 0) & (np.abs(C @ w - med @ w) > flecks)
        if not b.any():
            break
        C[b] = med[b]; bad |= b
    for _ in range(blur):
        C = 0.5 * C + 0.5 * ring_mean(C, ptr, idx)
    return C, int(bad.sum())


def boundary_loops(F):
    """Closed loops of open edges, each a simple vertex list in the faces' winding order. Scans have pinch points (two
    openings touching at one vertex): the walk splits off a loop whenever it comes back to a vertex already on its path."""
    d = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    u = np.sort(d, 1)
    _, inv, cnt = np.unique(u, axis=0, return_inverse=True, return_counts=True)
    b = d[cnt[inv.ravel()] == 1]
    out = {}
    for i, a in enumerate(b[:, 0].tolist()):
        out.setdefault(a, []).append(i)
    used = np.zeros(len(b), bool); loops = []
    for e0 in range(len(b)):
        if used[e0]:
            continue
        path, where, e = [], {}, e0
        while True:
            used[e] = True
            a, c = int(b[e, 0]), int(b[e, 1])
            where[a] = len(path); path.append(a)
            if c in where:                                     # closed a loop: split it off, keep walking from c
                k = where[c]; loop = path[k:]
                if len(loop) >= 3:
                    loops.append(loop)
                for v in loop:
                    where.pop(v, None)
                path = path[:k]
            nxt = [j for j in out.get(c, []) if not used[j]]
            if not nxt:
                break
            e = nxt[0]
    return loops


def fill_gaps(V, F, C, max_span, log=print):
    """Close every open loop whose span (widest distance across it) is at most max_span with a patch that spans only that loop:
    concentric rings shrunk toward the loop's centre, then relaxed (edge points fixed) so the patch is a smooth
    membrane continuing the surface around it. Colours are blended from the loop's own edge colours.
    Loops longer than that (the underside nobody photographed) stay open. Returns V, F, C, n_filled, n_left_open."""
    loops = boundary_loops(F)
    if not loops:
        return V, F, C, 0, 0
    lens = [float(np.linalg.norm(V[l] - V[np.roll(l, -1)], axis=1).sum()) for l in loops]
    from scipy.spatial.distance import pdist
    spans = [float(pdist(V[l]).max()) for l in loops]
    big = int(np.argmax(spans))
    Vn, Fn, Cn, filled, left = [V], [F], [C], 0, 0
    n = len(V)
    edge = float(np.median(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1)))
    for i, (l, L) in enumerate(zip(loops, lens)):
        # the widest opening is the side nobody photographed (what the object stood on): never closed
        if spans[i] > max_span or i == big:
            left += 1; continue
        l = np.array(l); P = V[l]; c0 = P.mean(0); col = C[l].mean(0)
        k = len(l)
        rings = int(np.clip(round((spans[i] / 2) / max(edge, 1e-9)), 0, 20))   # rings so patch triangles ~ edge size
        prev = l
        newpts, newcol, tris = [], [], []
        for r in range(1, rings + 1):
            t = r / (rings + 1)
            ring = np.arange(n, n + k); n += k
            newpts.append(P + t * (c0 - P)); newcol.append(C[l] + t * (col - C[l]))
            for a in range(k):
                b_ = (a + 1) % k
                # boundary edge prev[a]->prev[b_] belongs to a face with that winding; patch uses the reverse
                tris.append([prev[b_], prev[a], ring[a]]); tris.append([prev[b_], ring[a], ring[b_]])
            prev = ring
        ci = n; n += 1
        newpts.append(c0[None]); newcol.append(col[None])
        for a in range(k):
            tris.append([prev[(a + 1) % k], prev[a], ci])
        Vn.append(np.vstack(newpts)); Cn.append(np.vstack(newcol)); Fn.append(np.array(tris, np.int64))
        filled += 1
    V2, F2, C2 = np.vstack(Vn), np.vstack(Fn), np.vstack(Cn)
    # relax only the new points: repeated neighbour averaging with every original point fixed -> smooth membrane
    if len(V2) > len(V):
        ptr, idx = neighbours(F2, len(V2))
        free = np.arange(len(V), len(V2))
        for _ in range(60):
            V2[free] = ring_mean(V2, ptr, idx)[free]
    return V2, F2, C2, filled, left


def tidy(V, F, C):
    """Drop repeated-corner and repeated triangles and points no triangle uses."""
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    _, k = np.unique(np.sort(F, 1), axis=0, return_index=True); F = F[np.sort(k)]
    used = np.zeros(len(V), bool); used[F.ravel()] = True
    idx = -np.ones(len(V), np.int64); idx[used] = np.arange(used.sum())
    return V[used], idx[F], C[used]


def pieces(F, n):
    """Connected piece of each triangle, and the triangle count of every piece."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    tl = lab[F[:, 0]]
    return tl, np.bincount(tl)


def taubin(V, F, n, lam=0.5, mu=-0.53, fixed=None):
    """Taubin smoothing (a shrink step then an inflate step, so the volume stays: a strap does not get thinner)."""
    ptr, idx = neighbours(F, len(V)); X = V.copy()
    for _ in range(n):
        for k in (lam, mu):
            D = ring_mean(X, ptr, idx) - X
            if fixed is not None:
                D[fixed] = 0
            X = X + k * D
    return X


def vertex_normals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, F[:, i], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def smooth_fill(V, F, C, hole=0.12, island=0.02, passes=40, max_move=0.012, noise_cap=3.0, log=print):
    """numpy + scipy only (no open3d), so it installs in seconds on any build runner.
    noise_cap (2026-12-10, centrepiece needles): no point moves more than noise_cap x the measured surface noise (the
    median distance of a point from its neighbours' average before smoothing). Depth noise is that small; a needle,
    strap or finger is much bigger than that, so it keeps its shape instead of melting. 0 = no cap (the old step)."""
    rep = {'in': {'vertices': int(len(V)), 'triangles': int(len(F))}}
    nb0 = boundary_edges(F)
    size = float(np.linalg.norm(np.ptp(V, 0)))
    V, F, C = tidy(V, F, np.clip(C, 0, 1))
    # 1. crumbs: pieces much smaller than the main one
    tl, nc = pieces(F, len(V))
    small = nc[tl] < island * nc.max()
    rep['crumbs_removed'] = {'pieces': int((nc[nc > 0] < island * nc.max()).sum()), 'triangles': int(small.sum())}
    V, F, C = tidy(V, F[~small], C)
    # 2. gaps: a patch spanning each small open loop; the widest opening (never photographed) stays open
    nt0 = len(F)
    V, F, C, nfill, nleft = fill_gaps(V, F, C, max_span=hole * size, log=log)
    rep['gaps_filled'] = {'gaps': nfill, 'left_open': nleft, 'triangles_added': int(len(F) - nt0), 'max_gap_m': round(hole * size, 4)}
    ptr0, idx0 = neighbours(F, len(V))
    noise = float(np.median(np.linalg.norm(ring_mean(V, ptr0, idx0) - V, axis=1)))
    # 3. smooth, but never move the surface more than max_move of the size (99.5% of points); else fewer passes
    for n in (passes, passes * 3 // 4, passes // 2, passes // 4, 2, 1):
        S = taubin(V, F, max(1, n))
        if noise_cap:
            D = S - V; L = np.linalg.norm(D, axis=1); cap = noise_cap * noise
            S = V + D * np.minimum(1.0, cap / np.maximum(L, 1e-12))[:, None]
        mv = np.linalg.norm(S - V, axis=1)
        if np.percentile(mv, 99.5) <= max_move * size:
            break
    ptr, idx = neighbours(F, len(V))
    rough = lambda X: round(float(np.median(np.linalg.norm(ring_mean(X, ptr, idx) - X, axis=1))) * 1000, 3)   # bumpiness: distance to the neighbours' average
    rep['roughness_mm'] = {'before': rough(V), 'after': rough(S)}
    rep['smoothing'] = {'passes': int(max(1, n)), 'noise_cap_mm': round(noise_cap * noise * 1000, 3) if noise_cap else None, 'moved_mm_median': round(float(np.median(mv)) * 1000, 2), 'moved_mm_p99': round(float(np.percentile(mv, 99)) * 1000, 2)}
    # 4. colours
    Co, fl = clean_colours(C, F)
    rep['colour_flecks_fixed'] = fl
    rep['out'] = {'vertices': int(len(S)), 'triangles': int(len(F)), 'dims_m': [round(float(d), 4) for d in np.ptp(S, 0)]}
    rep['open_edges'] = {'before': nb0, 'after': boundary_edges(F)}
    rep['openings'] = openings(S, F)
    log(json.dumps(rep))
    return S, F, vertex_normals(S, F), Co, rep


def openings(V, F):
    """What is still open after finishing, honestly (2026-12-10, Edgar: "it needs to underside or side under as much as we
    can get"): the openings at the bottom (the side it stood on: Y is up, the floor is the lowest point) as a share of
    the footprint seen from below, and how many other openings are left anywhere else."""
    loops = boundary_loops(F)
    y0, h = float(V[:, 1].min()), float(np.ptp(V[:, 1])) or 1.0
    from scipy.spatial import ConvexHull
    try:
        foot = float(ConvexHull(V[:, [0, 2]]).volume)   # 2-D hull: volume = area
    except Exception:
        foot = 0.0
    bottom_area, bottom_n, other = 0.0, 0, []
    for l in loops:
        P = V[l]
        span = float(np.ptp(P, 0).max())
        if float(P[:, 1].mean()) - y0 < 0.15 * h and float(P[:, 1].min()) - y0 < 0.05 * h:
            x, z = P[:, 0], P[:, 2]
            bottom_area += abs(float(np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1)))) / 2; bottom_n += 1
        else:
            other.append(span)
    share = min(1.0, bottom_area / foot) if foot > 0 else 0.0
    return {'underside_open': bool(bottom_n and share >= 0.02), 'underside_open_pct': round(share * 100, 1), 'underside_openings': bottom_n,
            'other_openings': len(other), 'largest_other_mm': round(max(other) * 1000, 1) if other else 0.0}


def boundary_edges(F):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c == 1).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--hole', type=float, default=0.12, help='largest gap filled, as a fraction of the size (diagonal)')
    ap.add_argument('--passes', type=int, default=40)
    ap.add_argument('--noise-cap', type=float, default=3.0, help='largest move per point, in multiples of the surface noise (0 = no cap)')
    ap.add_argument('--report', default='')
    a = ap.parse_args()
    V, F, C = read_glb(a.src)
    Vo, Fo, No, Co, rep = smooth_fill(V, F, C, hole=a.hole, passes=a.passes, noise_cap=a.noise_cap)
    write_glb(a.dst, Vo, Fo, No, np.clip(Co, 0, 1) * 255, name='smoothed')
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1)


if __name__ == '__main__':
    main()
