"""Kid avatar v3 helpers (issue #663): reusable for every kid avatar (Cohen now; Sawyer, Emerie later).
A kid = an approved head (vertex-painted, with face morphs) + the shared kid body base (a ModelForge build) joined by a
lofted neck, recoloured so head and body skin match, then rigged with Rig it. numpy only."""
import json, struct, numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
DIM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def load(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    bs = 20 + n + 8; return j, bytearray(b[bs:bs + struct.unpack('<I', b[20 + n:24 + n])[0]])

def _raw(j, b, bv, off, comp, d, count):
    v = j['bufferViews'][bv]; dt = np.dtype(CT[comp]); st = v.get('byteStride', dt.itemsize * d); off = v.get('byteOffset', 0) + off
    raw = np.frombuffer(bytes(b[off:off + st * (count - 1) + dt.itemsize * d]), dtype=np.uint8)
    return np.lib.stride_tricks.as_strided(raw, shape=(count, d * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(count, d)

def acc(j, b, i):
    a = j['accessors'][i]
    if 'bufferView' not in a:   # sparse-only accessor (morph shapes)
        d = DIM[a['type']]; out = np.zeros((a['count'], d), CT[a['componentType']]); sp_ = a.get('sparse')
        if sp_:
            ix = _raw(j, b, sp_['indices']['bufferView'], sp_['indices'].get('byteOffset', 0), sp_['indices']['componentType'], 1, sp_['count']).ravel()
            out[ix] = _raw(j, b, sp_['values']['bufferView'], sp_['values'].get('byteOffset', 0), a['componentType'], d, sp_['count'])
        return out
    v = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); d = DIM[a['type']]
    st = v.get('byteStride', dt.itemsize * d); off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(bytes(b[off:off + st * (a['count'] - 1) + dt.itemsize * d]), dtype=np.uint8)
    out = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], d * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], d)
    if a.get('normalized'): out = out.astype(np.float32) / np.iinfo(dt).max
    return out

def components(nv, F):
    par = np.arange(nv)
    def find(x):
        r = x
        while par[r] != r: r = par[r]
        while par[x] != r: par[x], x = r, par[x]
        return r
    for a, b in np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]):
        ra, rb = find(a), find(b)
        if ra != rb: par[ra] = rb
    return np.array([find(i) for i in range(nv)])

def boundary_loops(F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = np.sort(e, 1); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    b = e[cnt[inv] == 1]; nxt = {int(a): int(c) for a, c in b}; loops = []; seen = set()
    for s in list(nxt):
        if s in seen: continue
        L = [s]; seen.add(s); x = nxt.get(s)
        while x is not None and x != s and x not in seen: L.append(x); seen.add(x); x = nxt.get(x)
        loops.append(L)
    return sorted(loops, key=len, reverse=True)

def compact(P, F, keep_faces, *extra):
    F = F[keep_faces]; used = np.unique(F); remap = -np.ones(len(P), np.int64); remap[used] = np.arange(len(used))
    return (remap[F], used) + tuple(x[used] if x is not None else None for x in extra)

def ring_by_angle(P, loop, n, centre):
    """Resample a closed loop to n points at equal angles round the vertical axis through centre."""
    Q = P[loop]; ang = np.arctan2(Q[:, 0] - centre[0], Q[:, 2] - centre[2])
    o = np.argsort(ang); Q = Q[o]; ang = ang[o]
    t = np.linspace(-np.pi, np.pi, n, endpoint=False)
    A = np.concatenate([ang - 2 * np.pi, ang, ang + 2 * np.pi]); QQ = np.concatenate([Q, Q, Q])
    return np.stack([np.interp(t, A, QQ[:, k]) for k in range(3)], 1)

def ear_flare(P, F, gain=1.2, dens_r=0.002, dens_min=150, box=(0.05, 1.325, 1.40, -0.06, 0.05), feather=0.006, radius=0.03, base=0.002, smooth=0):
    """Flat scanned ears: the refined ear zones are the dense parts of the head mesh. Inside each zone (feathered), the
    sideways part of how far the surface stands off a heavily smoothed copy of the head (the ear flap) is scaled up by
    1 + gain, so the ear rim stands further out while its root, the face and the hair stay where they are."""
    from scipy.spatial import cKDTree
    T = cKDTree(P); S = P.copy()
    near = (np.abs(P[:, 0]) > box[0] - 0.02) & (P[:, 1] > box[1] - 0.03) & (P[:, 1] < box[2] + 0.03)
    sub = P[::7]; Ts = cKDTree(sub)
    for i in np.where(near)[0]:
        nb = Ts.query_ball_point(P[i], radius); S[i] = sub[nb].mean(0) if nb else P[i]
    cnt = np.array([len(x) for x in T.query_ball_point(P, dens_r)])
    xm, y0, y1, z0, z1 = box; out = P.copy(); info = []
    for side in (1, -1):
        zone = (np.sign(P[:, 0]) == side) & (np.abs(P[:, 0]) > xm) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] > z0) & (P[:, 2] < z1) & (cnt >= dens_min)
        if zone.sum() < 200: continue
        dz, _ = cKDTree(P[zone]).query(P, distance_upper_bound=feather * 2)
        w = np.clip(1 - np.nan_to_num(dz, posinf=feather * 2) / feather, 0, 1); w = w * w * (3 - 2 * w) * (np.sign(P[:, 0]) == side)
        stand = np.clip(side * (P[:, 0] - S[:, 0]) - base, 0, None)
        out[:, 0] += side * gain * w * stand
        info.append({'side': side, 'zone': int(zone.sum()), 'max_out_mm': round(float(1000 * np.max(gain * w * stand)), 1)})
        wall = w if side == 1 else np.maximum(wall, w)
    if smooth and info:
        # the scanned ear surface is crumpled (noise of the scan): Taubin smoothing inside the ear zones only, on the
        # welded surface so split points move together and nothing cracks
        _, wid = np.unique(np.round(out / 5e-5).astype(np.int64), axis=0, return_inverse=True); wid = wid.ravel()
        nW = wid.max() + 1; Q = np.zeros((nW, 3)); np.add.at(Q, wid, out); Q /= np.bincount(wid, minlength=nW)[:, None]
        ww = np.zeros(nW); np.maximum.at(ww, wid, wall)
        G = wid[F]; e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.concatenate([e, e[:, ::-1]])
        import scipy.sparse as sp
        A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nW, nW)); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
        for _ in range(int(smooth)):
            for lam in (0.5, -0.53): Q = Q + (lam * ww)[:, None] * ((A @ Q) / dg[:, None] - Q)
        out = Q[wid]
    return out, info


def decimate(P, F, attrs, target_faces, max_pass=12):
    """Shortest-edge collapse to about target_faces triangles, in passes of independent collapses (no two collapses touch
    the same neighbourhood in one pass). Open edges (cuts, holes) and their points never move; a collapse that would
    flip a neighbouring triangle is skipped. attrs: per-point arrays averaged with the positions. Returns P, F, attrs."""
    P = P.astype(np.float64).copy(); F = F.astype(np.int64).copy(); attrs = [a.astype(np.float64).copy() for a in attrs]
    for _ in range(max_pass):
        if len(F) <= target_faces: break
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); key = np.sort(e, 1)
        u, cnt = np.unique(key, axis=0, return_counts=True)
        bnd = np.zeros(len(P), bool); bnd[u[cnt == 1].ravel()] = True
        u = u[cnt == 2]; u = u[~bnd[u[:, 0]] & ~bnd[u[:, 1]]]
        L = np.linalg.norm(P[u[:, 0]] - P[u[:, 1]], axis=1); u = u[np.argsort(L)]
        nb = [[] for _ in range(len(P))]
        for a, b in key: nb[a].append(b); nb[b].append(a)
        vf = [[] for _ in range(len(P))]
        for fi, (a, b, c) in enumerate(F): vf[a].append(fi); vf[b].append(fi); vf[c].append(fi)
        need = (len(F) - target_faces) // 2 + 1; lock = np.zeros(len(P), bool); remap = np.arange(len(P)); done = 0
        N0 = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        for a, b in u:
            if done >= need: break
            if lock[a] or lock[b]: continue
            m = 0.5 * (P[a] + P[b]); ok = True
            for fi in set(vf[a]) | set(vf[b]):
                f = F[fi]
                if a in f and b in f: continue
                q = P[f].copy(); q[(f == a) | (f == b)] = m
                if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), N0[fi]) <= 0: ok = False; break
            if not ok: continue
            P[a] = m
            for x in attrs: x[a] = 0.5 * (x[a] + x[b])
            remap[b] = a; lock[a] = lock[b] = True; lock[nb[a]] = True; lock[nb[b]] = True; done += 1
        if not done: break
        F = remap[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
        used = np.unique(F); r = -np.ones(len(P), np.int64); r[used] = np.arange(len(used))
        F = r[F]; P = P[used]; attrs = [x[used] for x in attrs]
    return P, F, attrs
