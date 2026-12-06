import os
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


def load_obj(path):
    """Positions and triangles of the 'body' group of a Wavefront OBJ (quads split in two)."""
    V, F, g = [], [], None
    for l in open(path):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f ') and g == 'body':
            f = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]
            F += [[f[0], f[k], f[k + 1]] for k in range(1, len(f) - 1)]
    return np.array(V), np.array(F, np.int64)


def ear_transplant(P, F, C, obj_path, box=(0.05, 1.325, 1.40, -0.06, 0.05), dens_r=0.002, dens_min=150, sink=0.0015):
    """Scanned ears are crumpled scan noise that smoothing can't fix. Each of his ear flaps is pressed back onto the
    skull and a clean CC0 ear (MakeHuman base mesh, mirrored for the right side) is set in its place: same height,
    depth, centre and stand-off as his ear, its root sunk under his skin, painted in his own ear colour with the
    ear's shape as soft shading. Returns new P, F, C (ears appended) and a report."""
    from scipy.spatial import cKDTree
    V, MF = load_obj(obj_path)
    if os.environ.get('EAR_DUMP'): np.savez(os.environ['EAR_DUMP'], P=P, F=F, C=C)
    used = np.unique(MF); top = V[used, 1].max()
    # MakeHuman left ear (x > 0): stand-off from a smoothed head, in MakeHuman units
    # the MakeHuman ear is a dense cluster (neighbour gap < 3.5 cm) at y 6.75-7.45, z 0.25-0.75; head side x ~0.66
    reg = np.zeros(len(V), bool); reg[used] = (V[used, 0] > 0.45) & (V[used, 1] > 6.70) & (V[used, 1] < 7.50) & (V[used, 2] > 0.20) & (V[used, 2] < 0.80)
    gap = np.full(len(V), 9.0); gap[used] = cKDTree(V[used]).query(V[used], 2)[0][:, 1]
    flap_m = reg & (gap < 0.035) & (V[:, 0] > 0.66)
    sd_m = np.clip(V[:, 0] - 0.66, 0, None) * reg
    # flap plus two rings of root
    keep = flap_m.copy()
    for _ in range(2):
        f_ = keep[MF].any(1) & reg[MF].all(1); keep[np.unique(MF[f_])] = True
    ef = MF[keep[MF].all(1)]; ev = np.unique(ef); r = -np.ones(len(V), np.int64); r[ev] = np.arange(len(ev))
    EP = V[ev]; EF = r[ef]; esd = sd_m[ev]; eflap = flap_m[ev]
    T = cKDTree(P); cnt = np.array([len(x) for x in T.query_ball_point(P, dens_r)])
    xm, y0, y1, z0, z1 = box; ER = float(os.environ.get('EAR_DISC_R', 0.032))
    P = P.copy(); C = C.copy(); F = F.copy(); rep = []; n0 = len(P); add_P, add_F, add_C = [], [], []
    import scipy.sparse as sp
    for side in (1, -1):
        zone = (np.sign(P[:, 0]) == side) & (np.abs(P[:, 0]) > xm) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] > z0) & (P[:, 2] < z1) & (cnt >= dens_min)
        if zone.sum() < 200: continue
        cy, cz = P[zone, 1].mean(), P[zone, 2].mean()
        # his ear = the disc of the head side round the dense scan patch; the skull under it = a quadric fitted to the ring
        # just outside the disc (side, 3.2-5.5 cm from the ear centre)
        sidev = (np.sign(P[:, 0]) == side) & (np.abs(P[:, 0]) > 0.035)
        rr = np.hypot(P[:, 1] - cy, P[:, 2] - cz)
        ring = sidev & (rr > ER) & (rr < ER + 0.023)
        # the ring's outermost layer only (hair overhang and folds sit further out or in): keep points near the ring's median shell
        Y, Z = P[ring, 1] - cy, P[ring, 2] - cz; A_ = np.stack([np.ones_like(Y), Y, Z, Y * Y, Y * Z, Z * Z], 1)
        coef = np.linalg.lstsq(A_, P[ring, 0], rcond=None)[0]
        for _ in range(2):   # trim outliers (hair standing off the skull) and refit
            res = P[ring, 0] - A_ @ coef; ok = np.abs(res) < 2.5 * np.median(np.abs(res)) + 1e-4
            coef = np.linalg.lstsq(A_[ok], P[ring, 0][ok], rcond=None)[0]
        def skull(y, z):
            Y, Z = y - cy, z - cz; return np.stack([np.ones_like(Y), Y, Z, Y * Y, Y * Z, Z * Z], -1) @ coef
        res0 = P[:, 0] - skull(P[:, 1], P[:, 2])
        disc = sidev & (rr < ER + 0.008)
        di = np.where(disc)[0]
        w = np.clip((ER + 0.008 - rr[di]) / 0.012, 0, 1); w = w * w * (3 - 2 * w)
        sx = skull(P[di, 1], P[di, 2]) - side * 0.001
        # pressed only inward: a point already inside the skull surface stays
        inward = side * (P[di, 0] - sx) > 0
        P[di, 0] = np.where(inward, P[di, 0] * (1 - w) + sx * w, P[di, 0])
        # untangle the pressed folds (uniform Laplacian in y,z only over the disc)
        mv = np.zeros(len(P), bool); mv[di[w > 0.05]] = True
        fz = F[mv[F].any(1)]; e = np.vstack([fz[:, [0, 1]], fz[:, [1, 2]], fz[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
        A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P), len(P))); A.data[:] = 1
        deg = np.asarray(A.sum(1)).ravel(); wl = np.zeros(len(P)); wl[di] = w; wl[~mv] = 0
        for _ in range(int(os.environ.get('EAR_ZONE_SMOOTH', 30))):
            P = P + 0.6 * wl[:, None] * ((A @ P) / np.maximum(deg, 1)[:, None] - P)
            P[di, 0] = np.where(wl[di] > 0.5, skull(P[di, 1], P[di, 2]) - side * 0.001, P[di, 0])
        # membrane: the disc's stand-off from the quadric is solved as a harmonic patch fixed to the surface round it,
        # so the pressed skin meets the head with no step
        inner = np.zeros(len(P), bool); inner[di[rr[di] < ER + 0.004]] = True
        fz = F[inner[F].any(1)]; e = np.vstack([fz[:, [0, 1]], fz[:, [1, 2]], fz[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
        e = e[inner[e[:, 0]]]
        ii = np.where(inner)[0]; loc = -np.ones(len(P), np.int64); loc[ii] = np.arange(len(ii))
        res_all = P[:, 0] - skull(P[:, 1], P[:, 2])
        rows_, cols_ = loc[e[:, 0]], e[:, 1]
        Lm = sp.csr_matrix((np.ones(len(e)), (rows_, np.where(inner[cols_], loc[cols_], 0))), shape=(len(ii), len(ii)))
        Lm = sp.csr_matrix((np.where(inner[cols_], 1.0, 0.0), (rows_, np.where(inner[cols_], loc[cols_], 0))), shape=(len(ii), len(ii)))
        dg = np.bincount(rows_, minlength=len(ii)).astype(float)
        bnd = np.bincount(rows_, weights=np.where(inner[cols_], 0.0, res_all[cols_]), minlength=len(ii))
        from scipy.sparse.linalg import spsolve
        Msys = sp.diags(dg + 1e-9) - Lm
        r_in = spsolve(Msys.tocsc(), bnd)
        P[ii, 0] = skull(P[ii, 1], P[ii, 2]) + r_in
        # soften the disc's rim (a ridge showed as a ring round the new ear): Laplacian over a 2 cm band across the rim
        bw = np.zeros(len(P)); RC, RW = ER + 0.008, 0.008; bnd_ = sidev & (np.abs(rr - RC) < RW)
        bw[bnd_] = 0.5 * (1 + np.cos(np.pi * np.clip(np.abs(rr[bnd_] - RC) / RW, 0, 1)))
        fb = F[bnd_[F].any(1)]; eb = np.vstack([fb[:, [0, 1]], fb[:, [1, 2]], fb[:, [2, 0]]]); eb = np.vstack([eb, eb[:, ::-1]])
        Ab = sp.csr_matrix((np.ones(len(eb)), (eb[:, 0], eb[:, 1])), shape=(len(P), len(P))); Ab.data[:] = 1; db = np.maximum(np.asarray(Ab.sum(1)).ravel(), 1)
        for _ in range(int(os.environ.get('EAR_RIM_SMOOTH', 25))):
            P = P + 0.5 * bw[:, None] * ((Ab @ P) / db[:, None] - P)
        if os.environ.get('EAR_DBG'):
            r2 = side * (P[:, 0] - skull(P[:, 1], P[:, 2])); r0 = side * res0
            for b_ in np.arange(0.0, 0.06, 0.004):
                m_ = sidev & (rr >= b_) & (rr < b_ + 0.004); print(side, round(b_, 3), int(m_.sum()), np.percentile(r0[m_], [10, 50, 90]).round(4), np.percentile(r2[m_], [10, 50, 90]).round(4))
        # ear colour: his own ear's lit colour (upper half of the disc's brightness)
        dc = C[di[rr[di] < ER]]; col = np.median(dc[dc.mean(1) > np.percentile(dc.mean(1), 50)], 0)
        rs = C[ring & (P[:, 1] < cy)]; col = 0.5 * col + 0.5 * np.median(rs, 0)   # halfway to the cheek and neck skin round it
        # the old ear's paint is gone with its shape: each disc point takes the colour of the head round it at its own angle
        # (hair above, cheek and neck skin below), feathered into the disc edge
        ang = np.arctan2(P[:, 1] - cy, P[:, 2] - cz); nb_ = 36; bins = ((ang + np.pi) / (2 * np.pi) * nb_).astype(int) % nb_
        band = sidev & (rr > ER + 0.006) & (rr < ER + 0.016)
        bc = np.array([np.median(C[band & (bins == k)], 0) if (band & (bins == k)).sum() > 5 else np.median(C[band], 0) for k in range(nb_)])
        bc = (bc + np.roll(bc, 1, 0) + np.roll(bc, -1, 0)) / 3
        t_ = ((ang[di] + np.pi) / (2 * np.pi) * nb_ - 0.5); k0 = np.floor(t_).astype(int) % nb_; fr = (t_ - np.floor(t_))[:, None]
        tc = bc[k0] * (1 - fr) + bc[(k0 + 1) % nb_] * fr
        wc_ = np.clip((ER + 0.008 - rr[di]) / 0.010, 0, 1)[:, None]
        C[di] = C[di] * (1 - wc_) + tc * wc_
        # the v7 paint of his ear reaches further back than its shape: repaint a second disc 1.5 cm behind, same angle rule
        PB = float(os.environ.get('EAR_PAINT_BACK', 0.015)); rp = np.hypot(P[:, 1] - cy, P[:, 2] - (cz - PB))
        pi_ = np.where(sidev & (rp < ER + 0.004) & (rr >= ER + 0.004))[0]
        if len(pi_):
            t_ = ((ang[pi_] + np.pi) / (2 * np.pi) * nb_ - 0.5); k0 = np.floor(t_).astype(int) % nb_; fr = (t_ - np.floor(t_))[:, None]
            band2 = sidev & (rr > ER + 0.006) & (rp > ER + 0.006) & (rp < ER + 0.016)
            ang2 = np.arctan2(P[:, 1] - cy, P[:, 2] - (cz - PB)); bins2 = ((ang2 + np.pi) / (2 * np.pi) * nb_).astype(int) % nb_
            bc2 = np.array([np.median(C[band2 & (bins2 == k)], 0) if (band2 & (bins2 == k)).sum() > 5 else bc[k] for k in range(nb_)])
            t2 = ((ang2[pi_] + np.pi) / (2 * np.pi) * nb_ - 0.5); k2 = np.floor(t2).astype(int) % nb_; f2 = (t2 - np.floor(t2))[:, None]
            tc2 = bc2[k2] * (1 - f2) + bc2[(k2 + 1) % nb_] * f2
            w2 = np.clip((ER + 0.004 - rp[pi_]) / 0.010, 0, 1)[:, None]; C[pi_] = C[pi_] * (1 - w2) + tc2 * w2
        hgt = float(os.environ.get('EAR_H', 0.047))
        mf = EP[eflap]; s = hgt / np.ptp(mf[:, 1])
        Q = (EP - mf.mean(0)) * s; Q[:, 1] += cy + float(os.environ.get('EAR_DY', -0.008)); Q[:, 2] += cz + float(os.environ.get('EAR_DZ', -0.012))
        root_x = np.percentile(Q[~eflap, 0], 50)
        Q[:, 0] = side * (Q[:, 0] - root_x)
        Q[:, 0] *= float(os.environ.get('EAR_OUT', 0.8))   # a boy's ear lies a little closer to the head than the base's
        Q[:, 0] += skull(Q[:, 1], Q[:, 2]) - side * sink   # root follows the skull's curve, sunk under the skin
        # the bowl of the ear (concha) must not dip under his skin (it showed as a hole)
        sk_ = skull(Q[:, 1], Q[:, 2])
        # the real skin there (after the rim smoothing) can stand above the quadric: measure it under each ear point
        hs = np.where(sidev & (rr < ER + 0.02))[0]; Tyz = cKDTree(P[hs][:, 1:])
        nbl = Tyz.query_ball_point(Q[:, 1:], 0.003)
        surf = np.array([side * np.max(side * P[hs[n_], 0]) if len(n_) else sk_[i] for i, n_ in enumerate(nbl)])
        sh_ = np.percentile(np.clip(0.0008 - side * (Q[eflap, 0] - surf[eflap]), 0, None), 85); Q[:, 0] += side * sh_   # one shift for the whole ear (per-point pushes made it rough)
        # root rings lie under the skin (a root piece stood up as a tab above the ear)
        rx = surf - side * 0.0025
        import scipy.sparse as sp2
        ee = np.vstack([EF[:, [0, 1]], EF[:, [1, 2]], EF[:, [2, 0]]]); ee = np.vstack([ee, ee[:, ::-1]])
        Ae = sp2.csr_matrix((np.ones(len(ee)), (ee[:, 0], ee[:, 1])), shape=(len(Q), len(Q))); Ae.data[:] = 1; de = np.maximum(np.asarray(Ae.sum(1)).ravel(), 1)
        for _ in range(15): rx = 0.5 * rx + 0.5 * (Ae @ rx) / de
        Q[~eflap, 0] = rx[~eflap]
        EF1 = EF[eflap[EF].any(1)]   # one ring of root only: the outer root ring hung below the lobe as a flap
        QF = EF1 if side == 1 else EF1[:, ::-1]
        # baked cavity shading (the head's photo paint carries its own shading; a plain ear looks like a flat cut-out):
        # concave points (folds, bowl) darker, ridges lighter
        en = np.zeros_like(EP); fnm = np.cross(EP[EF[:, 1]] - EP[EF[:, 0]], EP[EF[:, 2]] - EP[EF[:, 0]])
        for c_ in range(3): np.add.at(en, EF[:, c_], fnm)
        en /= np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-12)
        Te = cKDTree(EP); cav = np.array([((EP[nb].mean(0) - EP[i]) @ en[i]) for i, nb in enumerate(Te.query_ball_point(EP, 0.12))])
        cav = np.clip(cav / (np.percentile(np.abs(cav), 95) + 1e-9), -1, 1)
        shade = 1.0 - 0.38 * np.clip(cav, 0, 1) + 0.10 * np.clip(-cav, 0, 1)
        QC = np.clip(col[None] * shade[:, None], 0, 1)
        add_F.append(QF + n0 + sum(len(x) for x in add_P)); add_P.append(Q); add_C.append(QC)
        rep.append({'side': side, 'centre_yz': [round(float(cy), 3), round(float(cz), 3)], 'pressed': int((w > 0.5).sum()), 'scale': round(float(s), 4), 'new_points': len(Q)})
    if add_P: P = np.vstack([P] + add_P); F = np.vstack([F] + add_F); C = np.vstack([C] + add_C)
    return P, F, C, rep
