"""Cohen v3 body (Edgar 2026-12-04: "use 1 of a million online 3d models of humans and put his head on the models").

v3 keeps the WHOLE base person (head, neck and shoulders included), fits the base head to the shape of his scanned head,
and lays only his own head surface above the jaw-neck crease (face, ears, skull) over it. The base neck comes up out of
its own head, so there is no torn scan edge and no separate neck patch: the one join runs along the crease under his jaw,
behind the ears and under the hair at the nape, where his surface tucks under the base skin. Everything else is v2:

Cohen v2 body (Edgar 2026-12-01 6:52 AM: "Yes, rebuild Cohen's body below the head").

His scanned head, face shapes (talking, blink, smile), eyes, mouth, own hair, rig and moves are kept exactly. Everything below
the head is replaced by a clean base body: the MakeHuman base mesh (CC0, released September 2020 by Data Collection AB, Joel
Palmius and Jonas Hauquier; the same source as his v6 hands), aged to 12 with its own child targets and slimmed, scaled to his
rig (shoulders to ankles), its limbs bent onto his rig's joints, and skinned with MakeHuman's own default weights mapped onto
his 47 bones. One even skin tone (his legs' tone, with the same baked light as his face) over arms, legs and torso; the neck
is fitted into the bottom edge of his head so there is no gap or step. A fitted tank top and shorts are made from the body
itself (offset from its skin, same weights), so they move with him and cannot tear. Called from tools/build_cohen_talk.py
with COHEN_V2=1; the MakeHuman files are read from MH_DIR (base.obj, the macro targets and default_weights.mhw)."""
import os, json, math
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator

MH_DIR = os.environ.get('MH_DIR', '/workspace/mf-hair-work/mh')

def _obj():
    V = []; G = {}; cur = None
    for line in open(os.path.join(MH_DIR, 'base.obj')):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('g '): cur = line.split()[1]
        elif line.startswith('f '): G.setdefault(cur, []).append([int(t.split('/')[0]) - 1 for t in line.split()[1:]])
    return np.array(V, np.float64), G

def _target(name):
    T = [l.split() for l in open(os.path.join(MH_DIR, name)) if l[:1].isdigit()]
    T = np.array(T, np.float64); return T[:, 0].astype(int), T[:, 1:4]

def kid_mesh(age=12.0, slim=0.35):
    V, G = _obj(); y = np.clip((age - 11) / 14, 0, 1); c = 1 - y
    for nm, w in [('caucasian-male-child.target', c), ('caucasian-male-young.target', y),
                  ('universal-male-child-averagemuscle-minweight.target', c * slim), ('universal-male-young-averagemuscle-minweight.target', y * slim)]:
        i, d = _target(nm); V[i] += w * d
    mus = float(os.environ.get('V2_MUSCLE', '0'))   # v3 round 9: fuller arms/shoulders (reviewers: thin arms, narrow shoulders)
    if mus:
        for nm, w in [('universal-male-child-maxmuscle-averageweight.target', c * mus), ('universal-male-young-maxmuscle-averageweight.target', y * mus)]:
            i, d = _target(nm); V[i] += w * d
    return V, G

def jpos(V, G, n): return V[np.unique(sum(G['joint-' + n], []))].mean(0)

def cohen_bone(b):
    s = '.L' if b.endswith('.L') else '.R' if b.endswith('.R') else ''; k = b.split('.')[0]
    if k in ('root', 'pelvis', 'spine05'): return 'hips'
    if k in ('spine04', 'spine03'): return 'spine'
    if k in ('spine02', 'spine01', 'breast', 'clavicle'): return 'chest'
    if k in ('neck01', 'neck02', 'levator05', 'levator06'): return 'neck'
    if k in ('shoulder01', 'upperarm01', 'upperarm02'): return 'upperarm' + s
    if k in ('lowerarm01', 'lowerarm02'): return 'forearm' + s
    if k in ('wrist',) or k.startswith(('metacarpal', 'finger')): return 'hand' + s
    if k in ('upperleg01', 'upperleg02'): return 'thigh' + s
    if k in ('lowerleg01', 'lowerleg02'): return 'shin' + s
    if k == 'foot' or k.startswith('toe'): return 'foot' + s
    return 'head'

def catmull_clark(P, Q, X=None):
    """one Catmull-Clark step on a quad mesh with open edges; X (per point data) gets the same (linear) weights"""
    nV = len(P); nQ = len(Q)
    E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); Es = np.sort(E, 1)
    U, inv, cnt = np.unique(Es, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); nE = len(U)
    fq = np.tile(np.arange(nQ), 4)
    def step(D):
        Fp = D[Q].mean(1)
        Es_ = np.zeros((nE,) + D.shape[1:]); np.add.at(Es_, inv, Fp[fq]); 
        mid = D[U].mean(1); bnd = cnt == 1
        Ep = np.where(bnd.reshape((-1,) + (1,) * (D.ndim - 1)), mid, (D[U[:, 0]] + D[U[:, 1]] + Es_) / 4.0)
        # vertex points
        n = np.zeros(nV); np.add.at(n, Q.ravel(), 1)
        Fs = np.zeros_like(D); np.add.at(Fs, Q.ravel(), np.repeat(Fp, 4, 0))
        Rs = np.zeros_like(D); rc = np.zeros(nV); np.add.at(Rs, U[:, 0], mid); np.add.at(Rs, U[:, 1], mid); np.add.at(rc, U[:, 0], 1); np.add.at(rc, U[:, 1], 1)
        isb = np.zeros(nV, bool); isb[U[bnd].ravel()] = True
        Bs = np.zeros_like(D); bc = np.zeros(nV); np.add.at(Bs, U[bnd][:, 0], D[U[bnd][:, 1]]); np.add.at(Bs, U[bnd][:, 1], D[U[bnd][:, 0]]); np.add.at(bc, U[bnd][:, 0], 1); np.add.at(bc, U[bnd][:, 1], 1)
        sh = (-1,) + (1,) * (D.ndim - 1); nn = np.maximum(n, 1).reshape(sh)
        Vp = (Fs / nn + 2 * Rs / np.maximum(rc, 1).reshape(sh) + (nn - 3) * D) / nn
        Vb = 0.75 * D + 0.25 * Bs / np.maximum(bc, 1).reshape(sh)
        Vp = np.where(isb.reshape(sh), Vb, Vp); Vp = np.where((n == 0).reshape(sh), D, Vp)
        return np.concatenate([Vp, Ep, Fp])
    P2 = step(P); X2 = step(X) if X is not None else None
    ei = inv.reshape(4, nQ).T + nV; fi = np.arange(nQ) + nV + nE
    Q2 = np.concatenate([np.stack([Q[:, k], ei[:, k], fi, ei[:, (k + 3) % 4]], 1) for k in range(4)])
    return P2, Q2, X2

def ordered_loops(I):
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); key = np.sort(e, 1)
    u, inv, c = np.unique(key, axis=0, return_inverse=True, return_counts=True); b = e[c[inv.ravel()] == 1]
    nxt = {int(a): int(z) for a, z in b}; seen = set(); out = []
    for s0 in nxt:
        if s0 in seen: continue
        L = [s0]; seen.add(s0); x = nxt[s0]
        while x != s0 and x not in seen: L.append(x); seen.add(x); x = nxt.get(x, s0)
        out.append(np.array(L))
    return out

def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def vnormals(P, T):
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, T[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

def clip(P, T, g, attrs, keep=False):
    """keep the part of a triangle mesh where g >= 0, cutting triangles along g = 0 (attrs are interpolated on the cut)"""
    pos = g >= 0; n = pos[T].sum(1); keepT = [T[n == 3]]; newP = [P]; newA = [a for a in attrs]; cache = {}; base = len(P)
    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k in cache: return cache[k]
        t = g[a] / (g[a] - g[b]); i = base + len(cache); cache[k] = i
        newP.append(P[a] + (P[b] - P[a]) * t)
        for j, A in enumerate(attrs): newA[j] = newA[j]; extra[j].append(A[a] + (A[b] - A[a]) * t)
        return i
    extra = [[] for _ in attrs]; newP = [P]; pts = []
    out = []
    for tri in T[(n == 1) | (n == 2)]:
        p_ = [v for v in tri if pos[v]]; q_ = [v for v in tri if not pos[v]]
        # keep the winding: rotate the triangle so the odd vertex is first
        tl = list(tri)
        if len(p_) == 1:
            k = tl.index(p_[0]); a, b, c = tl[k], tl[(k + 1) % 3], tl[(k + 2) % 3]
            out.append([a, cut(a, b), cut(a, c)])
        else:
            k = tl.index(q_[0]); a, b, c = tl[k], tl[(k + 1) % 3], tl[(k + 2) % 3]
            ab = cut(a, b); ac = cut(a, c); out += [[ab, b, c], [ab, c, ac]]
    newPts = np.array([x for x in newP[1:]]) if len(newP) > 1 else np.zeros((0, 3))
    P2 = np.vstack([P] + ([newPts] if len(newPts) else []))
    A2 = [np.vstack([A] + ([np.array(e)] if len(e) else [])) for A, e in zip(attrs, extra)]
    T2 = np.vstack([T[n == 3]] + ([np.array(out, np.int64)] if out else []))
    if keep: return P2, T2, A2   # every old point keeps its index (new cut points are added at the end)
    ids = np.unique(T2); rm = -np.ones(len(P2), np.int64); rm[ids] = np.arange(len(ids))
    return P2[ids], rm[T2], [A[ids] for A in A2]

def _adj(T, n):
    from scipy.sparse import coo_matrix
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1
    return A, np.maximum(np.asarray(A.sum(1)).ravel(), 1)

def _umeyama(X, Y):   # similarity (s, R, t) with s R X + t ~ Y
    mx, my = X.mean(0), Y.mean(0); Xc, Yc = X - mx, Y - my
    U, D, Vt = np.linalg.svd(Yc.T @ Xc / len(X)); Sg = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0: Sg[2, 2] = -1
    R = U @ Sg @ Vt; s = np.trace(np.diag(D) @ Sg) / Xc.var(0).sum(); return s, R, my - s * R @ mx

def fit_head(P, T, W, names, BW, HP, HI, TG, cxz):
    """v3: fit the base (MakeHuman) head onto his scanned head and decide what of each is kept.
    Returns the base body (P, T, W) with its head fitted and the part under his face cut away, MD (per base point, his face
    shapes carried onto the base skin round the jaw), and KS (his head: signed distance inside the kept surface, tuck)."""
    # his head's normals
    FN = np.cross(HP[HI[:, 1]] - HP[HI[:, 0]], HP[HI[:, 2]] - HP[HI[:, 0]]); HN = np.zeros_like(HP)
    for k in range(3): np.add.at(HN, HI[:, k], FN)
    HN /= np.maximum(np.linalg.norm(HN, axis=1, keepdims=True), 1e-12)
    # --- what of his head is kept: everything above the crease where his jaw meets his neck, behind the ears and at the nape.
    # His neck (inside a cylinder round the neck axis, below the jaw) and the torn band below it go.
    rr_ = np.hypot(HP[:, 0] - cxz[0], HP[:, 2] - cxz[1]); a_ = np.arctan2(HP[:, 0] - cxz[0], HP[:, 2] - cxz[1])
    RN = float(os.environ.get('V3_NECKR', '0.060')); YJ = float(os.environ.get('V3_JAWY', '1.312')); YLO = float(os.environ.get('V3_LOWY', '1.288'))
    # the nape: his hairline at the back is lower than the jaw line
    yb = np.interp(np.abs(a_), [0, 1.6, 2.3, np.pi], [YJ, YJ, float(os.environ.get('V3_NAPEY', '1.300'))] * 1 + [float(os.environ.get('V3_NAPEY', '1.300'))])
    neck = (rr_ < RN + 0.006 * np.cos(a_)) & (HP[:, 1] < yb)
    # behind the ears and at the nape his scanned skin below the hair is the hair-painted scalp: the base skin takes over there
    # up to just under his hairline
    _ea = float(os.environ.get('V3_EARBACKA', '1.55'))   # r3: from just behind the jaw corner (was 1.75: a tongue of scan hung down there)
    ynape = np.interp(np.abs(a_), [0, _ea, 2.3, np.pi], [0, float(os.environ.get('V3_EARBACKY', '1.305')), float(os.environ.get('V3_NAPETOP', '1.340')), float(os.environ.get('V3_NAPETOP', '1.340'))])
    # r5: below the ear lobes, behind the jaw corner, his scan hung down the neck sides in thin strips: the floor rises there
    _yl = np.interp(np.abs(a_), [0, float(os.environ.get('V3_LOBEA0', '0.65')), float(os.environ.get('V3_LOBEA1', '0.95')), np.pi], [YLO, YLO, float(os.environ.get('V3_LOBEY', '1.318')), float(os.environ.get('V3_LOBEY', '1.318'))])
    K = ~neck & (HP[:, 1] > _yl) & ~((np.abs(a_) > _ea) & (HP[:, 1] < ynape))
    # keep only the largest connected piece (no loose scraps of the torn band)
    from scipy.sparse.csgraph import connected_components
    A, dg = _adj(HI, len(HP)); kk = K[HI].all(1); Ak, _ = _adj(HI[kk], len(HP))
    nc, lab = connected_components(Ak, directed=False); big = np.bincount(lab[K]).argmax(); K &= lab == big
    # r3 (reviewers: 'an orphaned strand hanging down the side of the neck'): thin slivers of the kept surface go (an
    # opening: shrink by a few rings, grow back), so its edge has no narrow tongues
    _no = int(os.environ.get('V3_KOPEN', '6'))
    if _no:
        Kf = K.astype(float); Ke = K.copy()
        for _ in range(_no): Ke = Ke & (np.asarray(A @ (~Ke).astype(float)).ravel() == 0)
        Kd = Ke.copy()
        for _ in range(_no): Kd = Kd | (np.asarray(A @ Kd.astype(float)).ravel() > 0)
        print('v3 head: %d points in thin slivers of the kept edge dropped' % int((K & ~Kd).sum())); K &= Kd
    _od = float(os.environ.get('V3_KOPEND', '0.007'))
    if _od > 0:   # r5 (reviewers: 'a detached, dangling spike of mesh under the left ear', 'thin hair sliver on the nape'): the
        # same opening by distance (not rings), so tongues narrower than ~1.4 cm along the cut go too, however dense the mesh
        _nk = cKDTree(HP[~K]); _dk = _nk.query(HP[K])[0]; Ke2 = np.zeros_like(K); Ke2[np.flatnonzero(K)[_dk > _od]] = True
        _dd2 = cKDTree(HP[Ke2]).query(HP[K])[0]; Kd2 = np.zeros_like(K); Kd2[np.flatnonzero(K)[_dd2 <= _od * 1.05]] = True
        _drop = K & ~Kd2 & (HP[:, 1] < float(os.environ.get('V3_KOPENY', '1.37')))
        print('v3 head: %d points in tongues narrower than %.0f mm along the cut dropped' % (int(_drop.sum()), 2 * _od * 1000)); K &= ~_drop
        A_, _ = _adj(HI[K[HI].all(1)], len(HP)); nc, lab = connected_components(A_, directed=False); big = np.bincount(lab[K]).argmax(); K &= lab == big
    # signed distance (along the surface, roughly: straight-line to the nearest edge point), + inside
    edge = K & (np.asarray(A @ (~K).astype(float)).ravel() > 0)
    d_edge = cKDTree(HP[edge]).query(HP)[0]; s_head = np.where(K, d_edge, -d_edge)
    # smooth the field a little over his mesh, so the cut line follows a smooth curve, not the triangles
    for _ in range(int(os.environ.get('V3_SSMOOTH', '6'))): s_head = 0.5 * s_head + 0.5 * (A @ s_head) / dg
    TUCKH = float(os.environ.get('V3_TUCKH', '0.0020')); tuck_head = -TUCKH * (1 - sstep(0.0, 0.008, s_head))
    print('v3 head: %d of %d points kept above the jaw-neck crease (edge %d points)' % (int((s_head > 0).sum()), len(HP), int(edge.sum())))
    # --- the base head onto his: similarity by ICP onto his kept surface (base head points only) ---
    hi_ = names.index('head'); ni_ = names.index('neck'); Wh = W[:, hi_]; Wn = W[:, ni_]
    src_m = Wh > 0.6; X = P[src_m]; Y = HP[s_head > 0.004]; kY = cKDTree(Y)
    s, R, t = 1.0, np.eye(3), Y.mean(0) - X.mean(0)
    s = np.sqrt(((Y - Y.mean(0)) ** 2).sum(1).mean() / ((X - X.mean(0)) ** 2).sum(1).mean())
    t = Y.mean(0) - s * X.mean(0)
    for it in range(40):
        Xt = s * X @ R.T + t; d, j = kY.query(Xt); keep_ = d < np.percentile(d, 85)
        s, R, t = _umeyama(X[keep_], Y[j[keep_]])
    Xt = s * X @ R.T + t; d, _ = kY.query(Xt)
    print('v3 fit: base head scaled %.3f, turned %.1f deg, moved %s; mean gap %.1f mm' % (s, np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))), np.round(t + (s * R - np.eye(3)) @ X.mean(0), 3).tolist(), d.mean() * 1000))
    # blend: the head takes it fully, the neck part-way (more toward the head), the shoulders not at all
    Ad, dd = _adj(T, len(P))
    yn0 = BW['neck'][1] - 0.01; yh = BW['head'][1]
    b = np.clip(Wh + Wn * sstep(yn0, yh + 0.02, P[:, 1]), 0, 1)
    for _ in range(int(os.environ.get('V3_BSMOOTH', '20'))): b = 0.5 * b + 0.5 * (Ad @ b) / dd
    b = np.where(Wh > 0.95, 1.0, b)
    Pf = s * P @ R.T + t; P = P + b[:, None] * (Pf - P)
    # --- non-rigid: each base head point under his kept surface goes onto it; the rest follows smoothly ---
    kS = cKDTree(HP); dS, jS = kS.query(P)
    nrm_ok = True
    known = (b > 0.98) & (s_head[jS] > 0.004) & (dS < 0.035)
    D = np.zeros_like(P); D[known] = HP[jS[known]] - P[known]
    fixed0 = b < 0.05
    for _ in range(int(os.environ.get('V3_DIFFUSE', '400'))):
        Dn = (Ad @ D) / dd[:, None]; D = np.where(known[:, None], D, Dn); D[fixed0] = 0
    for _ in range(4): D = 0.5 * D + 0.5 * (Ad @ D) / dd[:, None]
    P = P + D
    # --- the base skin goes just under his surface where his surface is kept, and is cut away well inside it ---
    N0 = vnormals(P, T); dS, jS = kS.query(P); s_mh = np.where(b > 0.5, s_head[jS], -1.0)
    s_mh = np.where(dS < 0.02, s_mh, -1.0)
    TUCKM = float(os.environ.get('V3_TUCKM', '0.0025'))
    P = P - N0 * (TUCKM * sstep(-0.003, 0.004, s_mh))[:, None]
    # his face shapes (jaw open, smile, talking) carried onto the base skin round the jaw and neck
    fm = (1 - sstep(float(os.environ.get('V3_MD0', '0.006')), float(os.environ.get('V3_MD1', '0.025')), dS)) * sstep(0.3, 0.8, b)
    # r2 (reviewers: 'tank neckline torn in Talk'): only near his kept surface and well above the collarbones, so the skin
    # under the tank straps never moves with his jaw (it pushed through the straps when he talked)
    fm = fm * sstep(-0.03, 0.0, s_head[jS]) * sstep(float(os.environ.get('V3_MDY0', '1.225')), float(os.environ.get('V3_MDY0', '1.225')) + 0.03, P[:, 1])
    MD = np.zeros((len(P), 3 * len(TG)))
    for k, tg in enumerate(TG): MD[:, 3 * k:3 * k + 3] = tg[jS] * fm[:, None]
    # the base head's skin follows his head bone fully where it lies under or beside his surface
    hw_ = sstep(-0.012, 0.0, s_mh) * (b > 0.9)
    W = W * (1 - hw_[:, None]); W[:, hi_] += hw_
    g = float(os.environ.get('V3_DEEP', '0.015')) - s_mh
    P, T, (W, MD) = clip(P, T, g, [W, MD])
    ids = np.unique(T); rm = -np.ones(len(P), np.int64); rm[ids] = np.arange(len(ids)); T = rm[T]; P = P[ids]; W = W[ids]; MD = MD[ids]
    print('v3 base: %d points kept, %d carry his face shapes' % (len(P), int((np.abs(MD).max(1) > 1e-7).sum())))
    return P, T, W, MD, dict(s_head=s_head, tuck_head=tuck_head, HN=HN, K=K)

def run(J, B, acc, add, nF, NECK, HAIR_NODE, HEAD_NODE, ji, **kw):
    nodes = J['nodes']; nidx = lambda n: next(i for i, x in enumerate(nodes) if x.get('name') == n)
    sk = J['skins'][0]; IB = acc(J, B, sk['inverseBindMatrices']).reshape(-1, 4, 4); names = [nodes[j]['name'] for j in sk['joints']]
    BW = {n: np.linalg.inv(m.T)[:3, 3].astype(np.float64) for n, m in zip(names, IB)}
    # --- 1. the MakeHuman kid, scaled to his rig: shoulders to ankles, centred on his shoulders ---
    V, G = kid_mesh(float(os.environ.get('V2_AGE', '12')), float(os.environ.get('V2_SLIM', '0.35')))
    body = np.array(G['body'], np.int64)
    sh_mh = 0.5 * (jpos(V, G, 'l-shoulder') + jpos(V, G, 'r-shoulder')); an_mh = 0.5 * (jpos(V, G, 'l-ankle') + jpos(V, G, 'r-ankle'))
    sh_c = 0.5 * (BW['upperarm.L'] + BW['upperarm.R']); an_c = 0.5 * (BW['foot.L'] + BW['foot.R'])
    s = (sh_c[1] - an_c[1]) / (sh_mh[1] - an_mh[1])
    T0 = lambda X: (X - sh_mh) * s + sh_c
    P = T0(V)
    # --- 2. limbs bent onto his joints (thin-plate warp; the trunk, neck and head stay as scaled) ---
    src, dst = [], []
    for side, S in (('l', 'L'), ('r', 'R')):
        for mj, cb in (('shoulder', 'upperarm'), ('elbow', 'forearm'), ('hand', 'hand'), ('upper-leg', 'thigh'), ('knee', 'shin'), ('ankle', 'foot')):
            src.append(T0(jpos(V, G, side + '-' + mj))); dst.append(BW[cb + '.' + S])
        # a point a hand's length past the wrist, along his own hand, keeps the forearm straight into the hand
        a = T0(jpos(V, G, side + '-hand')); b = T0(jpos(V, G, side + '-elbow')); src.append(a + (a - b) * 0.35)
        cb = BW['hand.' + S]; ce = BW['forearm.' + S]; dst.append(cb + (cb - ce) * 0.35 * np.linalg.norm(a - b) / np.linalg.norm(cb - ce))
        t1 = T0(jpos(V, G, side + '-toe-3-1')); a2 = T0(jpos(V, G, side + '-ankle')); src.append(t1); dst.append(BW['foot.' + S] + (t1 - a2))
    for n in ('pelvis', 'spine-3', 'neck', 'head', 'head-2'):
        try: q = T0(jpos(V, G, n)); src.append(q); dst.append(q)
        except KeyError: pass
    for q in np.array([[0, 1.45, 0], [0, 1.2, 0.12], [0, 1.2, -0.14], [0, 0.95, 0.1], [0, 0.95, -0.13], [0, 0.72, 0.1], [0, 0.72, -0.14]]): src.append(q); dst.append(q)
    src = np.array(src); dst = np.array(dst)
    rbf = RBFInterpolator(src, dst - src, kernel='thin_plate_spline', smoothing=0.0)
    P = P + rbf(P)
    trap = float(os.environ.get('V3_TRAP', '0'))   # round 9: the slope from neck to shoulder lifted (reviewers: sloped shoulders, long neck)
    if trap:
        ys = sh_c[1]; ax = np.abs(P[:, 0] - sh_c[0])
        def _ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
        P[:, 1] += trap * _ss(0.03, 0.075, ax) * _ss(0.21, 0.13, ax) * _ss(ys - 0.10, ys - 0.02, P[:, 1]) * _ss(ys + 0.10, ys + 0.035, P[:, 1])
    # --- 3. weights: MakeHuman's own, onto his bones ---
    W = np.zeros((len(V), len(names)))
    mw = json.load(open(os.path.join(MH_DIR, 'default_weights.mhw')))['weights']
    for b, lst in mw.items():
        cbn = cohen_bone(b); k = names.index(cbn)
        a = np.array(lst); W[a[:, 0].astype(int), k] += a[:, 1]
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    # --- 4. cut: his head (and the hands: his own rigged hands stay) ---
    used = np.unique(body); keep = np.zeros(len(V), bool); keep[used] = True
    hk = [names.index(n) for n in names if n == 'head']; Wh = W[:, hk].sum(1)
    # the hands: past the wrist, along the forearm
    drop = np.zeros(len(V), bool)
    for S in ('L', 'R'):
        hw = BW['hand.' + S]; el = BW['forearm.' + S]; ax = hw - el; L = np.linalg.norm(ax); ax /= L
        t = (P - el) @ ax; side = np.sign(P[:, 0]) == (1 if S == 'L' else -1)
        drop |= side & (t > L + 0.010) & (np.abs(P[:, 0]) > 0.2)   # (the smooth cut under his hand's cuff is made after smoothing, 6b)
    # the head: above his neck's top
    # (v3: the base head stays; it is fitted to his head in 6-v3)
    q = body[~drop[body].any(1)]
    # --- 5. one Catmull-Clark step (smooth skin, ~4x points) ---
    ids = np.unique(q); rm = -np.ones(len(V), np.int64); rm[ids] = np.arange(len(ids))
    q = rm[q]; P = P[ids]; W = W[ids]
    P, q, W = catmull_clark(P, q, W)
    T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    # --- 5b. posture (reviewers: 'tech neck'): his scanned head sits forward of the kid's neck; the upper chest and neck lean
    # forward under it (arms and everything below the chest stay put), so the neck stands upright under his head ---
    _nb = (P[:, 1] > 1.09) & (P[:, 1] < 1.13) & (np.hypot(P[:, 0] - BW['neck'][0], P[:, 2] - BW['neck'][2]) < 0.09)
    if _nb.sum() > 20:
        dz_ = (BW['neck'][2] + 0.005) - np.median(P[_nb, 2]) * 1.0
        lean = float(os.environ.get('V2_LEAN', '0')) * dz_
        print('v2 posture: neck base %.3f behind his head ring, upper chest and neck moved %.3f forward' % (dz_, lean))
        P[:, 2] += lean * sstep(1.00, 1.16, P[:, 1]) * (1 - sstep(0.12, 0.20, np.abs(P[:, 0])))
    # --- 6. neck into the bottom edge of his head ---
    hn = nodes[HEAD_NODE]; hp = J['meshes'][hn['mesh']]['primitives']
    HP = acc(J, B, hp[0]['attributes']['POSITION']).astype(np.float64)
    HC = acc(J, B, hp[0]['attributes']['COLOR_0']).astype(np.float64)[:, :3]
    HI = acc(J, B, hp[0]['indices']).reshape(-1, 3).astype(np.int64)
    e_ = np.sort(np.concatenate([HI[:, [0, 1]], HI[:, [1, 2]], HI[:, [2, 0]]]), 1); u_, c_ = np.unique(e_, axis=0, return_counts=True)
    ring = np.unique(u_[c_ == 1].ravel()); ring = ring[(HP[ring, 1] < 1.31)]
    cxz = BW['neck'][[0, 2]] + [0, 0.005]; _rr = np.hypot(HP[ring, 0] - cxz[0], HP[ring, 2] - cxz[1]); ring = ring[(_rr > 0.03) & (_rr < 0.10)]
    RP = HP[ring]
    th = lambda X: np.arctan2(X[:, 0] - cxz[0], X[:, 2] - cxz[1]); rr = lambda X: np.hypot(X[:, 0] - cxz[0], X[:, 2] - cxz[1])
    nb = 72; bins = np.linspace(-np.pi, np.pi, nb + 1); rt = th(RP); ry = np.zeros(nb); rrad = np.zeros(nb); rcol = np.zeros((nb, 3))
    ok = np.zeros(nb, bool)
    for k in range(nb):
        m = (rt >= bins[k]) & (rt < bins[k + 1])
        if m.sum() < 2: continue
        ok[k] = True; ry[k] = np.percentile(RP[m, 1], 30); rrad[k] = np.median(rr(RP[m])); rcol[k] = np.median(HC[ring][m], 0)
    kk = np.flatnonzero(ok); miss = np.flatnonzero(~ok)
    for arr in (ry, rrad): arr[miss] = np.interp(miss, kk, arr[kk], period=nb)
    for c in range(3): rcol[miss, c] = np.interp(miss, kk, rcol[kk, c], period=nb)
    print('v2 neck: head edge found in', len(kk), 'of', nb, 'directions; edge height %.3f..%.3f, radius %.3f..%.3f' % (ry[kk].min(), ry[kk].max(), rrad[kk].min(), rrad[kk].max()))
    for _ in range(3):
        ry = 0.5 * ry + 0.25 * (np.roll(ry, 1) + np.roll(ry, -1)); rrad = 0.5 * rrad + 0.25 * (np.roll(rrad, 1) + np.roll(rrad, -1))
    # the scanned edge is torn (3.7 to 8.7 cm out): the neck follows a smooth, clipped version of it, and so does its colour
    rs = rrad.copy(); rcs = rcol.copy()
    for _ in range(12):
        rs = 0.5 * rs + 0.25 * (np.roll(rs, 1) + np.roll(rs, -1)); rcs = 0.5 * rcs + 0.25 * (np.roll(rcs, 1, 0) + np.roll(rcs, -1, 0))
    ang_ = np.degrees((bins[:-1] + bins[1:]) / 2)   # under the jaw the neck meets the scanned throat (no gap); at the nape no flare
    rs = np.clip(rs, 0.048, np.where(np.abs(ang_) < 70, 0.070, np.where(np.abs(ang_) > 110, float(os.environ.get('V2_NAPE', '0.060')), 0.062))); rrad = rs; rcol = rcs
    def at(X, arr):
        u = (th(X) + np.pi) / (2 * np.pi) * nb - 0.5; i0 = np.floor(u).astype(int) % nb; f = u - np.floor(u)
        return arr[i0] * (1 - f[:, None] if arr.ndim > 1 else 1 - f) + arr[(i0 + 1) % nb] * (f[:, None] if arr.ndim > 1 else f)
    # the colour the two meet at is his own neck skin a little above the torn edge (the edge itself is dark and pale bits)
    if os.environ.get('V2_EDGECOL', '1') == '1':
        hy_ = HP[:, 1] - at(HP, ry); sel_ = (hy_ > 0.04) & (hy_ < 0.06) & (rr(HP) < 0.09); ha_ = ((th(HP[sel_]) + np.pi) / (2 * np.pi) * nb).astype(int) % nb
        rc2 = rcol.copy()
        for k in range(nb):
            m_ = ha_ == k
            if m_.sum() >= 5: rc2[k] = np.median(HC[sel_][m_], 0)
        for _ in range(6): rc2 = 0.5 * rc2 + 0.25 * (np.roll(rc2, 1, 0) + np.roll(rc2, -1, 0))
        rcol = rc2
    # the one smooth line his head is cut along (9d): just above the chin at the front, higher at the sides and nape, and
    # never below the scan's own torn edge there (behind the ears that edge rides up; left uncut it showed as a jagged patch)
    ryc = ry.copy()
    for _ in range(int(os.environ.get('V2_HEADCLIP_SMOOTH', '10'))): ryc = 0.5 * ryc + 0.25 * (np.roll(ryc, 1) + np.roll(ryc, -1))
    angb = np.abs((np.arange(nb) + 0.5) / nb * 2 * np.pi - np.pi)
    cutb = ryc + np.interp(angb, [0, 0.9, 1.4, np.pi], [float(os.environ.get('V2_HEADCUT_FRONT', '0.010'))] * 2 + [float(os.environ.get('V2_HEADCUT_SIDE', '0.034'))] * 2)
    if os.environ.get('V2_CUTEDGE', '1') == '1':
        rmax = np.full(nb, -np.inf); kb_ = ((th(RP) + np.pi) / (2 * np.pi) * nb).astype(int) % nb; np.maximum.at(rmax, kb_, RP[:, 1])
        okm = np.isfinite(rmax)
        if okm.sum() > 4:
            rmax[~okm] = np.interp(np.flatnonzero(~okm), np.flatnonzero(okm), rmax[okm], period=nb)
            for _ in range(3): rmax = np.maximum(rmax, 0.5 * rmax + 0.25 * (np.roll(rmax, 1) + np.roll(rmax, -1)))
            want = np.minimum(rmax + 0.004, ryc + 0.06) * sstep(0.9, 1.3, angb) + cutb * (1 - sstep(0.9, 1.3, angb))
            cutb = np.maximum(cutb, want)
            for _ in range(4): cutb = np.maximum(cutb, 0.5 * cutb + 0.25 * (np.roll(cutb, 1) + np.roll(cutb, -1)))
            print('v2 neck: head cut line %.3f..%.3f (raised over the torn edge in %d of %d directions)' % (cutb.min(), cutb.max(), int((cutb > ryc + 0.035).sum()), nb))
    if os.environ.get('V2_EARDUMP'):
        _a = np.degrees(th(HP)); _r = rr(HP)
        for lo_, hi_ in ((-120, -100), (-100, -80), (-80, -60), (-60, -45), (45, 60), (60, 80), (80, 100), (100, 120)):
            m_ = (_a > lo_) & (_a < hi_) & (HP[:, 1] < 1.40) & (HP[:, 1] > 1.22)
            ys_ = np.arange(1.24, 1.38, 0.01); out_ = []
            for y_ in ys_:
                mm_ = m_ & (np.abs(HP[:, 1] - y_) < 0.005)
                out_.append('%.0f/%.0f' % (np.percentile(_r[mm_], 10) * 1000, np.percentile(_r[mm_], 90) * 1000) if mm_.sum() > 5 else '-')
            print('v2 EAR', lo_, hi_, 'cut %.3f' % np.interp(np.radians((lo_ + hi_) / 2), (bins[:-1] + bins[1:]) / 2, cutb), ' '.join(out_))
    if os.environ.get('V2_NAPEUP', '1') == '1':   # behind the ears and at the nape his head is cut just under his hairline, so
        # the scan's blotchy hair-painted skin there goes and the clean neck reaches up under the hair
        _hp2 = J['meshes'][nodes[HAIR_NODE]['mesh']]['primitives'][0]; _RH = acc(J, B, _hp2['attributes']['POSITION']).astype(np.float64)
        _ah = th(_RH); _kh = ((_ah + np.pi) / (2 * np.pi) * nb).astype(int) % nb; _hb = np.full(nb, np.nan)
        _sel = (rr(_RH) < 0.13) & (_RH[:, 1] < 1.45)
        for k in range(nb):
            m_ = (_kh == k) & _sel
            if m_.sum() > 20: _hb[k] = np.percentile(_RH[m_, 1], float(os.environ.get('V2_HAIRPCT', '14')))
        _okh = np.isfinite(_hb)
        if _okh.sum() > 8:
            _hb[~_okh] = np.interp(np.flatnonzero(~_okh), np.flatnonzero(_okh), _hb[_okh], period=nb)
            for _ in range(6): _hb = 0.5 * _hb + 0.25 * (np.roll(_hb, 1) + np.roll(_hb, -1))
            _wb = sstep(np.radians(float(os.environ.get('V2_NAPEUP_A0', '95'))), np.radians(float(os.environ.get('V2_NAPEUP_A1', '150'))), angb)
            _want = np.minimum(_hb + float(os.environ.get('V2_NAPEUPOFF', '0.010')), ryc + float(os.environ.get('V2_NAPEUPMAX', '0.08')))
            _old = cutb.copy(); cutb = np.maximum(cutb, _want * _wb + cutb * (1 - _wb))
            for _ in range(3): cutb = np.maximum(cutb, 0.5 * cutb + 0.25 * (np.roll(cutb, 1) + np.roll(cutb, -1)))
            if os.environ.get('V2_NAPEDUMP'): print('NAPEDUMP', [(int(round(np.degrees(angb[k]) * (1 if k >= nb // 2 else -1))), round(float(ryc[k]), 3), round(float(_hb[k]), 3), round(float(_old[k]), 3), round(float(cutb[k]), 3)) for k in range(0, nb, 3)])
            print('v2 nape: head cut raised to just under the hairline at the back (up to %.3f, %d directions)' % ((cutb - _old).max(), int((cutb > _old + 0.003).sum())))
    _cutpre = cutb.copy(); _ec = float(os.environ.get('V2_EARCUT', '0.055'))
    if _ec > 0:   # under each ear the scan's torn flap (two layers, 4.5 to 7.5 cm out) is cut away up to just under the lobe;
        # the ear itself is kept (9d leaves anything standing out past the neck), and the clean neck reaches up there
        _we = sstep(np.radians(48), np.radians(62), angb) * (1 - sstep(np.radians(100), np.radians(115), angb))
        cutb = np.maximum(cutb, (ryc + _ec) * _we + cutb * (1 - _we))
        for _ in range(3): cutb = np.maximum(cutb, 0.5 * cutb + 0.25 * (np.roll(cutb, 1) + np.roll(cutb, -1)))
        print('v2 ears: head cut raised under both ears by up to %.3f (%d directions)' % ((cutb - _cutpre).max(), int((cutb > _cutpre + 0.003).sum())))
    zone = (P[:, 1] > 1.12) & (rr(P) < np.where(P[:, 1] > 1.2, 0.16, 0.11))   # (the base head's jaw reaches 11+ cm forward)
    Z = P[zone]; yr = at(Z, ry); r0 = rr(Z); rt_ = at(Z, rrad) + 0.0005
    w = sstep(yr - 0.05, yr - 0.004, Z[:, 1])
    r1 = r0 + (rt_ - r0) * w
    # inside his head the neck stays 2 mm under the head's own surface (looked up by direction and height)
    hsel = (HP[:, 1] > 1.22) & (HP[:, 1] < 1.40) & (rr(HP) > 0.02) & (rr(HP) < 0.11)
    Hq = HP[hsel]; ha = ((th(Hq) + np.pi) / (2 * np.pi) * 48).astype(int) % 48; hy = np.clip(((Hq[:, 1] - 1.22) / 0.006).astype(int), 0, 29)
    hmin = np.full((48, 30), np.inf); np.minimum.at(hmin, (ha, hy), rr(Hq))
    # holes in the scan (the torn band under the ear and at the nape): the limit there comes from the directions beside them
    for j_ in range(30):
        f_ = np.isfinite(hmin[:, j_])
        if 2 <= f_.sum() < 48: hmin[~f_, j_] = np.interp(np.flatnonzero(~f_), np.flatnonzero(f_), hmin[f_, j_], period=48)
    for _ in range(int(os.environ.get('V2_HMINSMOOTH', '2'))): hmin = np.where(np.isfinite(hmin), 0.5 * hmin + 0.25 * (np.roll(hmin, 1, 0) + np.roll(hmin, -1, 0)), hmin)
    za = ((th(Z) + np.pi) / (2 * np.pi) * 48).astype(int) % 48; zy = np.clip(((Z[:, 1] - 1.22) / 0.006).astype(int), 0, 29)
    lim = hmin[za, zy] - 0.002; above = Z[:, 1] > yr
    if os.environ.get('V2_HMINLERP', '1') == '1':   # read the head's inside between the bins (a bin-by-bin limit made a stair-stepped neck)
        hm_ = hmin.copy(); bad_ = ~np.isfinite(hm_)
        for j_ in range(30):
            if bad_[:, j_].all(): hm_[:, j_] = np.nan
        for i_ in range(48):
            f_ = np.isfinite(hm_[i_])
            if f_.sum() >= 2: hm_[i_, ~f_] = np.interp(np.flatnonzero(~f_), np.flatnonzero(f_), hm_[i_, f_])
        fu = (th(Z) + np.pi) / (2 * np.pi) * 48 - 0.5; i0 = np.floor(fu).astype(int); fa = fu - i0; i0 %= 48; i1 = (i0 + 1) % 48
        fv = np.clip((Z[:, 1] - 1.22) / 0.006 - 0.5, 0, 28.999); j0 = np.floor(fv).astype(int); fb = fv - j0; j1 = j0 + 1
        bl = (hm_[i0, j0] * (1 - fa) + hm_[i1, j0] * fa) * (1 - fb) + (hm_[i0, j1] * (1 - fa) + hm_[i1, j1] * fa) * fb
        lim = np.where(np.isfinite(bl), bl - 0.002, lim)
    r1 = np.where(above & np.isfinite(lim), np.minimum(r1, lim), r1)
    # where the head is cut away (9d, up to its smooth line) the neck takes the head's own shape just inside it, so there is
    # no step between the neck and the head
    ryc6 = ry.copy()
    for _ in range(int(os.environ.get('V2_HEADCLIP_SMOOTH', '10'))): ryc6 = 0.5 * ryc6 + 0.25 * (np.roll(ryc6, 1) + np.roll(ryc6, -1))
    bz = np.interp(np.abs(th(Z)), [0, 0.9, 1.4, np.pi], [float(os.environ.get('V2_HEADCUT_FRONT', '0.010'))] * 2 + [float(os.environ.get('V2_HEADCUT_SIDE', '0.034'))] * 2)
    fol = above & np.isfinite(lim) & (Z[:, 1] < at(Z, cutb) + 0.012) & (np.abs(th(Z)) > 0.9) & (os.environ.get('V2_HEADCLIP', '1') == '1')
    r1 = np.where(fol, np.maximum(lim - 0.001, 0.03), r1)
    if int(os.environ.get('V2_NECKSMOOTH', '8')):   # the neck's radius smoothed over its own mesh: no notches from the scan's bumps
        from scipy.sparse import coo_matrix
        zi = -np.ones(len(P), np.int64); zi[np.flatnonzero(zone)] = np.arange(int(zone.sum())); Tz = zi[T]; Tz = Tz[(Tz >= 0).all(1)]
        ez = np.vstack([Tz[:, [0, 1]], Tz[:, [1, 2]], Tz[:, [2, 0]]]); ez = np.vstack([ez, ez[:, ::-1]])
        Az = coo_matrix((np.ones(len(ez)), (ez[:, 0], ez[:, 1])), shape=(len(Z), len(Z))).tocsr(); Az.data[:] = 1; dz = np.maximum(np.asarray(Az.sum(1)).ravel(), 1)
        wz = sstep(yr - 0.05, yr - 0.01, Z[:, 1])   # only where the neck was reshaped (the shoulders below stay as they are)
        for _ in range(int(os.environ.get('V2_NECKSMOOTH', '8'))): r1 = r1 * (1 - 0.5 * wz) + (Az @ r1) / dz * 0.5 * wz
        # smoothing must not push the neck out through his head (two skins crossing drew stepped patches under the ears)
        hcut_ = Z[:, 1] > at(Z, cutb) - 0.002
        r1 = np.where(above & np.isfinite(lim) & hcut_, np.minimum(r1, lim - float(os.environ.get('V2_INSIDE', '0.003'))), r1)
    a_ = th(Z); Z2 = Z.copy(); Z2[:, 0] = cxz[0] + r1 * np.sin(a_); Z2[:, 2] = cxz[1] + r1 * np.cos(a_)
    _BZ = Z2.copy()
    # --- 6-v3. the base head fitted to his head; his surface above the crease kept, the base skin tucked under it ---
    hp0_targets = [kw['accs'](J, B, t_['POSITION']).astype(np.float64) for t_ in hp[0].get('targets', [])]
    P, T, W, MD, KS = fit_head(P, T, W, names, BW, HP, HI, hp0_targets, cxz)
    # --- 6b. wrists: the forearm runs a little inside his own hand's cuff and ends smoothly under it ---
    WT = float(os.environ.get('V2_WRIST', '0.032'))
    gw = np.full(len(P), 1.0)
    for S in ('L', 'R'):
        hw_ = BW['hand.' + S]; el_ = BW['forearm.' + S]; ax_ = hw_ - el_; L_ = np.linalg.norm(ax_); ax_ /= L_
        sd_ = (np.sign(P[:, 0]) == (1 if S == 'L' else -1)) & (np.abs(P[:, 0]) > 0.2); t_ = (P - el_) @ ax_
        rad_ = P - el_ - np.outer(t_, ax_); k_ = sd_ & (t_ > L_ - 0.09)
        sc = 1 - (1 - float(os.environ.get('V2_WRISTSHRINK', '0.92'))) * sstep(L_ - WT - 0.008, L_ - WT + 0.002, t_) - float(os.environ.get('V2_WRISTTAPER', '0.40')) * sstep(L_ - WT + 0.002, L_ - 0.012, t_)   # tapers inside the cuff
        P[k_] = (el_ + np.outer(t_, ax_) + rad_ * sc[:, None])[k_]
        gw = np.where(sd_, np.minimum(gw, (L_ - float(os.environ.get('V2_WRISTEND', '0.012'))) - t_), gw)
        # the part under the cuff turns with his hand (as his hand's own cuff does), so a bent wrist keeps it covered
        hb_ = sstep(L_ - WT - 0.010, L_ - 0.012, t_) * sd_; hi_ = names.index('hand.' + S)
        W[:] = W * (1 - hb_[:, None]); W[:, hi_] += hb_   # 3 cm under the cuff, so a bent wrist opens no gap
    P, T, (W, MD) = clip(P, T, gw, [W, MD])
    # --- 7. clean up, normals, skin colour with his legs' baked light ---
    ids = np.unique(T); rm = -np.ones(len(P), np.int64); rm[ids] = np.arange(len(ids)); T = rm[T]; P = P[ids]; W = W[ids]; MD = MD[ids]
    N = vnormals(P, T)
    bn = nodes[nidx('body__base_1')]; bpr = J['meshes'][bn['mesh']]['primitives'][-1]
    LC = acc(J, B, bpr['attributes']['COLOR_0']).astype(np.float64)
    tone = np.median(LC, 0) / 1.02 / 0.95 * float(os.environ.get('V2_TONE', '1.0'))
    Lt = np.array([0.2, 0.55, 0.8]); Lt /= np.linalg.norm(Lt)
    shd = 0.80 + 0.26 * np.clip(N @ Lt, 0, 1) + 0.06 * np.clip(N[:, 1], -1, 1)
    # soft occlusion: points with many others close by in front of their normal (armpits, between the legs, under the chin)
    kd = cKDTree(P); occ = np.zeros(len(P))
    probe = P + N * 0.02; d, _ = kd.query(probe, k=1); occ = np.clip(1 - d / 0.02, 0, 1)
    if os.environ.get('V2_SKIN', 'head') == 'head':   # one tone with his scanned face and neck (the reviewers saw two skins)
        tone = np.median(rcol, 0) / 1.02 / 0.97 * float(os.environ.get('V2_TONE', '1.0'))
        # reviewers: the face reads lighter and pinker than the body -> lean the body toward his cheeks and forehead
        fm_ = (np.abs(th(HP)) < 0.6) & (HP[:, 1] > at(HP, ry) + 0.05) & (HP[:, 1] < at(HP, ry) + 0.17) & (rr(HP) > 0.05)
        if fm_.sum() > 200:
            ftone = np.median(HC[fm_], 0) / 1.02 / 0.97; mx_ = float(os.environ.get('V2_FACEMIX', '0.8'))
            print('v2 skin: neck tone %s, cheek/forehead tone %s' % (np.round(tone, 3).tolist(), np.round(ftone, 3).tolist())); tone = tone * (1 - mx_) + ftone * mx_
    C = tone[None, :] * 1.02 * shd[:, None] * (1 - 0.25 * occ)[:, None]
    # soft, low-contrast skin variation (a few cm across) so the body is not one flat colour beside the photo-scanned face
    rng_ = np.random.default_rng(7); dirs_ = rng_.normal(size=(9, 3)); dirs_ /= np.linalg.norm(dirs_, axis=1, keepdims=True)
    fr_ = rng_.uniform(35, 110, 9); ph_ = rng_.uniform(0, 6.3, 9)
    nz_ = (np.sin((P @ dirs_.T) * fr_ + ph_)).mean(1)
    amp_ = float(os.environ.get('V2_SKINVAR', '0.05'))
    # finer grain too (about 2-3 cm across, plus a little per point) so it reads as skin, not plastic
    d2_ = rng_.normal(size=(12, 3)); d2_ /= np.linalg.norm(d2_, axis=1, keepdims=True); f2_ = rng_.uniform(200, 420, 12); p2_ = rng_.uniform(0, 6.3, 12)
    nz_ = nz_ + float(os.environ.get('V2_SKINFINE', '0.6')) * (np.sin((P @ d2_.T) * f2_ + p2_)).mean(1) + float(os.environ.get('V2_SKINGRAIN', '0.45')) * rng_.uniform(-1, 1, len(P))
    C = C * (1 + amp_ * nz_)[:, None] * (1 + np.array([0.6, -0.1, -0.3]) * amp_ * 0.5 * nz_[:, None])
    # the neck takes his head's own colour at its edge, fading down over 4 cm
    _nk = (rr(P) < 0.11) & (P[:, 1] > at(P, ry) - 0.16) & (P[:, 1] < at(P, ry) - 0.06)
    if os.environ.get('V2_MATCH', '1') == '1' and _nk.sum() > 50:   # the body's lit skin made as bright as his scanned neck skin
        _ratio = np.median(at(P[_nk], rcol), 0) / np.maximum(np.median(C[_nk], 0), 1e-4); _ratio = np.clip(_ratio, 0.8, 1.35) ** float(os.environ.get('V2_MATCHPOW', '0.6'))
        print('v2 skin: body scaled %s to match the scan at the neck' % np.round(_ratio, 3).tolist()); C = C * _ratio[None, :]
    wn = (sstep(at(P, ry) - float(os.environ.get('V2_NECKBLEND', '0.14')), at(P, ry) - 0.005, P[:, 1]) * (rr(P) < 0.11))[:, None]
    _sat = float(os.environ.get('V2_BODYSAT', '1.0')); _lit = float(os.environ.get('V2_BODYLIGHT', '1.16'))
    _Lm = C.mean(1, keepdims=True); C = (_Lm + (C - _Lm) * _sat) * _lit   # reviewers: body greyer and darker than his face
    _hb2 = float(os.environ.get('V2_HEADBAND', '1'))
    if _hb2 > 0: wn = wn * 0   # (r17: the head's bottom band takes the body's colour instead, 10b, so the neck keeps the body's own)
    _tg = np.array([float(v) for v in os.environ.get('V2_TONEGAIN', '0.985,1.02,1.023').split(',')])
    C = C * (1 + float(os.environ.get('V2_NECKLIFT', '0.06')) * (sstep(at(P, ry) - 0.14, at(P, ry) - 0.04, P[:, 1]) * (rr(P) < 0.11))[:, None])   # (renders: neck 5% darker than his face)
    C = C * _tg[None, :]   # body toward his face's measured average in the renders (live16: face/chest, linear)
    C = C * (1 - wn) + at(P, rcol) * wn
    _st = float(os.environ.get('V2_SCANTEX', '0.6'))
    if _st > 0:   # his scanned skin's own mottling (freckles, pores, blotches) tiled over the body, so it is not flat next to the head
        hy_ = HP[:, 1] - at(HP, ry); t_ = th(HP)
        sl_ = (hy_ > 0.022) & (hy_ < float(os.environ.get('V2_SCANTEX_TOP', '0.05'))) & (rr(HP) < 0.09) & (np.abs(t_) < 1.2)
        lum_ = HC[:, :3].mean(1); sl_ &= lum_ > 0.03
        ia_ = ((t_[sl_] + np.pi) / (2 * np.pi) * 36).astype(int); iy_ = (hy_[sl_] / 0.008).astype(int); cell_ = ia_ * 100 + iy_
        CH_ = HC[sl_, :3]; ratio_ = np.ones_like(CH_)
        for c_ in np.unique(cell_):
            m_ = cell_ == c_
            if m_.sum() >= 8: ratio_[m_] = CH_[m_] / np.maximum(np.median(CH_[m_], 0), 1e-4)
        ratio_ = np.clip(ratio_, 0.88, 1.12)
        U_ = np.c_[t_[sl_] * 0.06, hy_[sl_]]; W_ = U_[:, 0].max() - U_[:, 0].min(); H_ = U_[:, 1].max() - U_[:, 1].min()
        ub_ = np.c_[np.mod(P[:, 0] + 0.37 * P[:, 2], W_) + U_[:, 0].min(), np.mod(P[:, 1] + 0.53 * P[:, 2] + 0.61 * P[:, 0], H_) + U_[:, 1].min()]
        _, j_ = cKDTree(U_).query(ub_)
        C = C * ratio_[j_] ** _st
        print('v2 skin: scan mottling from %d head points (%.0f x %.0f mm tile), spread %s' % (sl_.sum(), W_ * 1000, H_ * 1000, np.round(ratio_.std(0), 3).tolist()))
    if os.environ.get('V2_DBG'): C[P[:, 1] > 1.2] = [0, 0.6, 0]
    if os.environ.get('V2_DBG2'): C[:] = [0.55, 0.55, 0.55]
    if os.environ.get('V2_DBG'): C[(np.abs(P[:, 0]) > 0.25) & (P[:, 1] < 0.98)] = [0, 0.6, 0]
    # --- 7b. shoulders: chest/upper-arm weights smoothed over the shoulder and armpit so raising the arms (Cheer) bends
    # the skin over a wider area instead of folding it at one line ---
    if int(os.environ.get('V2_SHSMOOTH', '8')):
        from scipy.sparse import coo_matrix
        e_ = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e_ = np.vstack([e_, e_[:, ::-1]])
        Ad = coo_matrix((np.ones(len(e_)), (e_[:, 0], e_[:, 1])), shape=(len(P), len(P))).tocsr(); Ad.data[:] = 1
        dg = np.asarray(Ad.sum(1)).ravel(); ax7 = np.abs(P[:, 0])
        sm = (sstep(0.06, 0.10, ax7) * (1 - sstep(0.17, 0.22, ax7)) * sstep(0.90, 0.98, P[:, 1]) * (1 - sstep(1.20, 1.26, P[:, 1])))[:, None]
        for _ in range(int(os.environ.get('V2_SHSMOOTH', '8'))): W = W * (1 - 0.6 * sm) + (Ad @ W) / np.maximum(dg, 1)[:, None] * 0.6 * sm
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    # --- 8. weights: top four ---
    top = np.argsort(-W, 1)[:, :4]; tw = np.take_along_axis(W, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    r = dict(P=P, T=T, N=N, C=C, J4=top, W4=tw, W=W, ring=(cxz, ry, rrad), BW=BW, names=names)
    if kw.get('dry'): return r
    # --- 8b. the fitted tank top and shorts: made from his own skin, a few mm out, with his own weights ---
    wn_ = lambda *bs: W[:, [names.index(b) for b in bs]].sum(1)
    arm = wn_('upperarm.L', 'upperarm.R', 'forearm.L', 'forearm.R', 'hand.L', 'hand.R')
    leg = wn_('thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R')
    ax = np.abs(P[:, 0]); front = sstep(-0.05, 0.03, P[:, 2])
    neckline = front * (1.075 + 0.11 * np.clip(ax / 0.075, 0, 1.4) ** 2) + (1 - front) * (1.125 + 0.065 * np.clip(ax / 0.075, 0, 1.4) ** 2)
    g_tank = np.minimum.reduce([P[:, 1] - float(os.environ.get('V2_HEM', '0.73')), np.maximum(neckline - P[:, 1], ax - float(os.environ.get('V2_STRAPIN', '0.066'))), float(os.environ.get('V2_STRAP', '0.108')) + 0.7 * np.clip(float(os.environ.get('V2_ARMHOLE', '1.075')) - P[:, 1], 0, None) - ax, (0.45 - arm) * 0.1 + 10 * np.clip(P[:, 1] - 1.0, 0, None), 1.26 - P[:, 1]])   # (v3: never on the base head)  # a straight hem over the shorts (no leg holes: it is not a leotard)
    if int(os.environ.get('V2_TANKSMOOTH', '2')):   # the cut follows a smooth line, not the mesh's own steps
        from scipy.sparse import coo_matrix
        e8 = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e8 = np.vstack([e8, e8[:, ::-1]])
        A8 = coo_matrix((np.ones(len(e8)), (e8[:, 0], e8[:, 1])), shape=(len(P), len(P))).tocsr(); A8.data[:] = 1; d8 = np.maximum(np.asarray(A8.sum(1)).ravel(), 1)
        for _ in range(int(os.environ.get('V2_TANKSMOOTH', '2'))): g_tank = 0.5 * g_tank + 0.5 * (A8 @ g_tank) / d8
    g_short = np.minimum.reduce([P[:, 1] - 0.455, 0.765 - P[:, 1], (0.3 - arm) * 0.1, np.maximum((leg - 0.08) * 0.1, P[:, 1] - 0.62)])
    def garment(g, off, name, colour, rough, hem=True):
        Q0, Tq, (Nq, Jw, Oq, Gq) = clip(P, T, g, [N, W, occ[:, None], g[:, None]]); Gq = Gq[:, 0]
        # a folded hem along every edge: 1.2 cm, raised 1.5 mm, a shade darker, with a stitch line
        hem_ = 1 - sstep(0.006, 0.014, Gq) if hem else np.zeros(len(Q0))
        hem_ = hem_ * (Q0[:, 1] < 0.85)   # straps, armholes and neckline: a clean cut edge (a darker band there showed the mesh's steps)
        # r2 (reviewers: 'torn neckline / ragged straps'): straps, neckline and armholes lie down onto the skin at their edges
        # (6 mm out there showed a gap with the skin cutting through it at grazing angles)
        tp_ = np.where(Q0[:, 1] > 0.85, float(os.environ.get('V3_EDGEOFF', '0.3')) + (1 - float(os.environ.get('V3_EDGEOFF', '0.3'))) * sstep(0.0, 0.012, Gq), 1.0)
        Q = Q0 + Nq / np.maximum(np.linalg.norm(Nq, axis=1, keepdims=True), 1e-9) * (off(Q0) * tp_ + 0.0015 * hem_)[:, None]
        Ng = vnormals(Q, Tq)
        shd2 = 0.80 + 0.26 * np.clip(Ng @ Lt, 0, 1) + 0.06 * np.clip(Ng[:, 1], -1, 1)
        stitch_ = np.zeros(len(Q0))   # (a printed stitch line came out dotted at this mesh size)
        Cg = colour(Q0) * shd2[:, None] * (1 - 0.20 * Oq) * (1 - 0.05 * hem_ - 0.10 * stitch_)[:, None]
        J['materials'].append({'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': rough},
                               'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_as_painted': True, 'mf_touchup': 'Cohen v2: fitted, made from his body (Edgar 2026-12-01)'}})
        jt = np.argsort(-Jw, 1)[:, :4]; wt = np.take_along_axis(Jw, jt, 1); wt /= np.maximum(wt.sum(1, keepdims=True), 1e-9)
        pr = {'attributes': {'POSITION': add(Q.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962), 'NORMAL': add(Ng.astype(np.float32), 'VEC3', 5126, target=34962),
              'COLOR_0': add(np.clip(Cg, 0, 1).astype(np.float32), 'VEC3', 5126, target=34962), 'JOINTS_0': add(jt.astype(np.uint8), 'VEC4', 5121, target=34962),
              'WEIGHTS_0': add(wt.astype(np.float32), 'VEC4', 5126, target=34962)}, 'indices': add(Tq.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': len(J['materials']) - 1}
        J['meshes'].append({'name': name, 'primitives': [pr]}); nodes.append({'name': name, 'mesh': len(J['meshes']) - 1, 'skin': 0})
        print('v2 %s: %d triangles' % (name, len(Tq)))
        return len(nodes) - 1
    WHITE = np.array([0.60, 0.60, 0.58]); BLACK = np.array([0.014, 0.014, 0.016])
    t_node = garment(g_tank, lambda X: 0.006 + 0.0055 * sstep(0.98, 0.70, X[:, 1]), 'top__tank', lambda X: np.tile(WHITE, (len(X), 1)), 0.9)
    def sh_col(X):
        c = np.tile(BLACK, (len(X), 1)); band = sstep(0.725, 0.735, X[:, 1]); return c * (1 + 0.8 * band[:, None])
    s_node = garment(g_short, lambda X: 0.006 + 0.016 * sstep(0.66, 0.47, X[:, 1]), 'bottoms__shorts', sh_col, 0.9)
    kw.setdefault('extra_nodes', []).extend([t_node, s_node])
    # his skin under them never shows: left out (away from their edges), so it cannot poke through when he bends
    # (r2: over the shoulders the skin stays under the straps: the edge of the hole left under them showed through as notches)
    hid = (g_tank > np.where(P[:, 1] > float(os.environ.get('V3_STRAPKEEPY', '1.05')), 0.03, float(os.environ.get('V2_TANKHIDE', '0.002')))) | (g_short > 0.012)
    # r2: and right up to the tank's edges his skin sits 2.5 mm further in, so it never pushes through a strap or the neckline
    # when he moves (the reviewers saw torn, ragged strap edges)
    P = P - N * (float(os.environ.get('V3_UNDERIN', '0.0025')) * sstep(-0.002, 0.005, g_tank) * (P[:, 1] > 0.70))[:, None]
    # low sneakers, not boots: the black crew socks end 1 cm above the shoe collar (were 5 cm), so his ankles show
    SOCK = float(os.environ.get('V2_SOCKTOP', '0.092'))
    for i_, nd_ in enumerate(nodes):
        nm_ = nd_.get('name', '')
        if not nm_.startswith('shoes__') or 'mesh' not in nd_: continue
        for pq in J['meshes'][nd_['mesh']]['primitives']:
            if J['materials'][pq['material']]['name'] == 'sneaker_upper' and 'NORMAL' in pq['attributes']:
                # v3: the shoe's upper sits a little outside the sock everywhere (it dipped under it in spots: grey patches)
                Up_ = acc(J, B, pq['attributes']['POSITION']).astype(np.float64); Un_ = acc(J, B, pq['attributes']['NORMAL']).astype(np.float64)
                Un_ = Un_ / np.maximum(np.linalg.norm(Un_, axis=1, keepdims=True), 1e-9)
                # (r3: not at the heel and toe tips, where the end caps' centre points made small spikes: 'grey tabs at the heels')
                Up_ += Un_ * (float(os.environ.get('V3_UPPEROUT', '0.004')) * (1 - np.abs(Un_[:, 2]) ** 4))[:, None]
                pq['attributes']['POSITION'] = add(Up_.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
            if J['materials'][pq['material']]['name'] != 'crew_sock': continue
            Sp = acc(J, B, pq['attributes']['POSITION']).astype(np.float64)
            if Sp[:, 1].min() >= 0.125:   # the rolled cuff: moved down to the new sock top
                Sp[:, 1] -= Sp[:, 1].min() - (SOCK - 0.004)
                # and pulled in to the leg there (it was fitted 3.5 cm higher)
                for sgn in (1, -1):
                    m_ = Sp[:, 0] * sgn > 0
                    if m_.any():
                        c_ = Sp[m_][:, [0, 2]].mean(0); Sp[m_][:, [0, 2]]
                        Sp[np.ix_(m_, [0, 2])] = c_ + (Sp[np.ix_(m_, [0, 2])] - c_) * float(os.environ.get('V2_CUFFSC', '0.92'))
                pq['attributes']['POSITION'] = add(Sp.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
            else:
                Iq = acc(J, B, pq['indices']).reshape(-1, 3).astype(np.int64)
                pq['indices'] = add(Iq[~(Sp[Iq][:, :, 1].max(1) > SOCK)].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
    # r2 (reviewers: 'the shoes read as bulky platform clogs'): a white rubber sole, as on a kid's everyday sneaker, so the
    # shoe reads as a low sneaker (black upper, white sole) rather than one dark block
    _sc = [float(v) for v in os.environ.get('V3_SOLECOL', '0.62,0.62,0.60').split(',')]
    for m_ in J['materials']:
        if m_.get('name') == 'sneaker_sole': m_['pbrMetallicRoughness']['baseColorFactor'] = _sc + [1]
    if os.environ.get('V3_NOSOCK', '1') == '1':   # r2: no-show socks (the black crew sock stood out over the instep in flaps and
        # its cut top was ragged): the ankle goes straight into the shoe collar
        for nd_ in nodes:
            if nd_.get('name', '').startswith('shoes__') and 'mesh' in nd_:
                m__ = J['meshes'][nd_['mesh']]; m__['primitives'] = [pq for pq in m__['primitives'] if J['materials'][pq['material']]['name'] != 'crew_sock']
        for i_ in range(len(nodes)):
            nd_ = nodes[i_]
            if nd_.get('name', '').startswith('shoes__') and 'mesh' in nd_ and not J['meshes'][nd_['mesh']]['primitives']: nd_.pop('mesh'); nd_.pop('skin', None)
    # and his feet stay inside the sneakers: the bare kid foot (longer than the scanned one) is left out below the sock tops
    SP = np.vstack([acc(J, B, pq['attributes']['POSITION'])[np.unique(acc(J, B, pq['indices']))] for i_, nd_ in enumerate(nodes) if nd_.get('name', '').startswith('shoes__') and 'mesh' in nd_
                    for pq in J['meshes'][nd_['mesh']]['primitives']]).astype(np.float64)
    gf_ = np.ones(len(P))
    for sgn in (1, -1):
        sp_ = SP[SP[:, 0] * sgn > 0]; top_ = np.percentile(sp_[:, 1], 99.5) - 0.01
        gf_ = np.where(P[:, 0] * sgn > 0, P[:, 1] - top_, gf_) if sgn == 1 else np.where(P[:, 0] * sgn > 0, P[:, 1] - top_, gf_)
        print('v2 feet: side %+d kept inside the shoe below y %.3f' % (sgn, top_))
    # r2: below the ankle only the leg itself goes into the shoe; the top of the foot (which lay over the low upper in flat
    # skin flaps) is left out, along a smooth line
    _ar = float(os.environ.get('V3_ANKLER', '0.06')); _ay = float(os.environ.get('V3_ANKLEY', '0.095'))
    for sgn in (1, -1):
        sd_ = P[:, 0] * sgn > 0; ak_ = sd_ & (P[:, 1] > 0.10) & (P[:, 1] < 0.13)
        if ak_.sum() > 10:
            c_ = np.median(P[ak_][:, [0, 2]], 0); dh_ = np.hypot(P[:, 0] - c_[0], P[:, 2] - c_[1])
            gf_ = np.where(sd_, np.minimum(gf_, np.maximum(P[:, 1] - _ay, _ar - dh_)), gf_)
    T = T[~hid[T].all(1)]
    # v3: the leg ends along one smooth ring inside each shoe (triangle-by-triangle left a ragged edge above the sock)
    n0_ = len(P); P, T, (N, C, W, MD) = clip(P, T, gf_, [N, C, W, MD], keep=True)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    top = np.argsort(-W, 1)[:, :4]; tw = np.take_along_axis(W, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    hid = np.concatenate([hid, np.zeros(len(P) - n0_, bool)])
    r['T'] = T
    # --- 9. his hands: the same skin tone as the new forearms (their creases, nails and palms kept) ---
    hn_ = nodes[nidx('hands__base')]; hq = J['meshes'][hn_['mesh']]['primitives'][0]
    HCc = acc(J, B, hq['attributes']['COLOR_0']).astype(np.float64)[:, :3]; HPp = acc(J, B, hq['attributes']['POSITION']).astype(np.float64)
    near = cKDTree(HPp).query(P)[0] < 0.03
    ratio = np.median(C[near], 0) / np.maximum(np.median(HCc, 0), 1e-4) if near.any() else np.ones(3)
    hq['attributes']['COLOR_0'] = add((HCc * ratio[None, :]).astype(np.float32), 'VEC3', 5126, target=34962)
    # his hands' own cuffs start ragged 6 cm before the wrist: they now start 4.5 cm before it, over the forearm's end
    HIq = acc(J, B, hq['indices']).reshape(-1, 3).astype(np.int64); cut_ = np.zeros(len(HPp), bool)
    for S in ('L', 'R'):
        hw_ = BW['hand.' + S]; el_ = BW['forearm.' + S]; ax_ = hw_ - el_; L_ = np.linalg.norm(ax_); ax_ /= L_
        cut_ |= (np.sign(HPp[:, 0]) == (1 if S == 'L' else -1)) & ((HPp - el_) @ ax_ < L_ - WT)
    # and the cuff's last 2 cm takes the forearm's own colour there (the scan's cuff edge is pale)
    HC2 = HCc * ratio[None, :]; fw = np.zeros(len(HPp))
    for S in ('L', 'R'):
        hw_ = BW['hand.' + S]; el_ = BW['forearm.' + S]; ax_ = hw_ - el_; L_ = np.linalg.norm(ax_); ax_ /= L_
        sd_ = np.sign(HPp[:, 0]) == (1 if S == 'L' else -1); th_ = (HPp - el_) @ ax_
        fw = np.where(sd_, 1 - sstep(L_ - WT + 0.008, L_ - WT + 0.022, th_), fw)
    nb_ = cKDTree(P).query(HPp)[1]
    HC2 = HC2 * (1 - fw[:, None]) + C[nb_] * fw[:, None]
    if os.environ.get('V2_DBG'): HC2[:] = [0, 0, 0.8]
    hq['attributes']['COLOR_0'] = add(HC2.astype(np.float32), 'VEC3', 5126, target=34962)
    # the cuff's torn top edge tucks just under the forearm skin (pulled 15% toward the wrist's axis over its last 1.2 cm)
    HPn = HPp.copy()
    for S in ('L', 'R'):
        hw_ = BW['hand.' + S]; el_ = BW['forearm.' + S]; ax_ = hw_ - el_; L_ = np.linalg.norm(ax_); ax_ /= L_
        sd_ = np.sign(HPp[:, 0]) == (1 if S == 'L' else -1); th_ = (HPp - el_) @ ax_; rad_ = HPp - el_ - np.outer(th_, ax_)
        sc_ = 1 - float(os.environ.get('V2_CUFFTUCK', '0.22')) * (1 - sstep(L_ - WT, L_ - WT + 0.012, th_))
        HPn[sd_] = (el_ + np.outer(th_, ax_) + rad_ * sc_[:, None])[sd_]
    hq['attributes']['POSITION'] = add(HPn.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    # r2 (reviewers: 'a jagged skin flap or spike at the wrist'): the cuff is cut along one smooth ring (9-r2 below), not
    # triangle by triangle
    gcuff_ = np.ones(len(HPp))
    for S in ('L', 'R'):
        hw_ = BW['hand.' + S]; el_ = BW['forearm.' + S]; ax_ = hw_ - el_; L_ = np.linalg.norm(ax_); ax_ /= L_
        sd_ = np.sign(HPp[:, 0]) == (1 if S == 'L' else -1); gcuff_ = np.where(sd_, (HPp - el_) @ ax_ - (L_ - WT), gcuff_)
    def seam_cut(pr, Pv, g, islands=0, label='', low=None):
        """cut primitive pr along g = 0 (keep g >= 0): whole triangles keep the original data (indices only change), the
        triangles the line crosses are re-made in a small extra primitive with colours, weights and all face shapes"""
        I_ = acc(J, B, pr['indices']).reshape(-1, 3).astype(np.int64)
        C_ = acc(J, B, pr['attributes']['COLOR_0']).astype(np.float64); W_ = acc(J, B, pr['attributes']['WEIGHTS_0']).astype(np.float64)
        J_ = acc(J, B, pr['attributes']['JOINTS_0']); TG_ = [kw['accs'](J, B, t_['POSITION']).astype(np.float64) for t_ in pr.get('targets', [])]
        n_ = (g >= 0)[I_].sum(1); keep_ = n_ >= 1
        if islands:   # small loose pieces (old collar scraps) left after the cut go too
            from scipy.sparse import coo_matrix
            from scipy.sparse.csgraph import connected_components
            K = I_[keep_]; ee = np.vstack([K[:, [0, 1]], K[:, [1, 2]]])
            nc, lab = connected_components(coo_matrix((np.ones(len(ee)), (ee[:, 0], ee[:, 1])), shape=(len(Pv), len(Pv))), directed=False)
            cnt = np.bincount(lab[K[:, 0]], minlength=nc); hi_ = np.zeros(nc, bool)
            if low is not None: np.logical_or.at(hi_, lab[K.ravel()], ~low[K.ravel()])   # a piece reaching above the neck band stays
            small = (cnt[lab[I_[:, 0]]] < islands) & ~hi_[lab[I_[:, 0]]]
            print('v2 %s: %d triangles in %d loose pieces left out' % (label, int((small & keep_).sum()), int(len(np.unique(lab[I_[small & keep_, 0]])))))
            keep_ &= ~small
        SX = I_[keep_ & (n_ < 3)]; uv_ = np.unique(SX); lm = -np.ones(len(Pv), np.int64); lm[uv_] = np.arange(len(uv_))
        P2, T2, A2 = clip(Pv[uv_], lm[SX], g[uv_], [C_[uv_], W_[uv_]] + [t_[uv_] for t_ in TG_])
        J2 = J_[uv_][cKDTree(Pv[uv_]).query(P2)[1]]
        W2 = A2[1] / np.maximum(A2[1].sum(1, keepdims=True), 1e-9)
        wq = np.round(W2 * 255).astype(np.int64); wq[:, 0] += 255 - wq.sum(1); wq = np.clip(wq, 0, 255).astype(np.uint8)
        pr['indices'] = add(I_[keep_ & (n_ == 3)].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
        sp = {'attributes': {'POSITION': add(P2.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962),
                             'COLOR_0': add(A2[0].astype(np.float32), J['accessors'][pr['attributes']['COLOR_0']]['type'], 5126, target=34962),
                             'JOINTS_0': add(J2.astype(np.uint8), 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(wq, 'VEC4', 5121, normalized=True, target=34962)},
              'indices': add(T2.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': pr['material']}
        if TG_: sp['targets'] = [{'POSITION': add(A_.astype(np.float32), 'VEC3', 5126, minmax=True)} for A_ in A2[2:]]
        print('v2 %s: cut along a smooth line, %d whole + %d re-made triangles' % (label, int((keep_ & (n_ == 3)).sum()), len(T2)))
        return sp
    cutl = at(HP, cutb)
    cutl = at(HP, cutb)
    J['meshes'][hn_['mesh']]['primitives'].append(seam_cut(hq, HPn, gcuff_, label='wrist cuff'))
    # --- 9b (v2's trim of the torn bottom edge and its colour fades) is not needed in v3: that band is cut away in 9d-v3 ---
    # --- 9c. the nape hairline: the hair's lowest 1.8 cm at the back fades into his nape skin, stray bits below it go ---
    hn2 = nodes[HAIR_NODE]; hp2 = J['meshes'][hn2['mesh']]['primitives'][0]
    RP2 = acc(J, B, hp2['attributes']['POSITION']).astype(np.float64); RC2 = acc(J, B, hp2['attributes']['COLOR_0']).astype(np.float32)
    RI2 = acc(J, B, hp2['indices']).reshape(-1, 3).astype(np.int64)
    a2 = th(RP2); back2 = np.abs(a2) > np.radians(float(os.environ.get('V2_HAIRBACK', '95'))); nb2 = 36; k2 = ((a2 + np.pi) / (2 * np.pi) * nb2).astype(int) % nb2
    bot = np.full(nb2, np.nan)
    for k in range(nb2):
        m_ = (k2 == k) & back2
        if m_.sum() > 20: bot[k] = np.percentile(RP2[m_, 1], float(os.environ.get('V2_HAIRPCT', '14')))
    okb = np.isfinite(bot)
    if okb.sum() >= 2:
        bot[~okb] = np.interp(np.flatnonzero(~okb), np.flatnonzero(okb), bot[okb], period=nb2)
        for _ in range(4): bot = 0.5 * bot + 0.25 * (np.roll(bot, 1) + np.roll(bot, -1))
        by = np.interp((a2 + np.pi) / (2 * np.pi) * nb2 - 0.5, np.arange(nb2), bot, period=nb2); FE = float(os.environ.get('V2_NAPEFEATHER', '0.015'))
        wf = (1 - sstep(by, by + FE, RP2[:, 1])) * back2
        if os.environ.get('V2_NAPEFADE', 'hair') == 'hair':   # its bottom edge evened to his own hair colour (no pale band)
            _hm = (RP2[:, 1] > by + 0.02) & (RP2[:, 1] < by + 0.06) & back2; _hc = np.median(RC2[_hm, :3], 0) if _hm.sum() > 50 else at(RP2, rcol).mean(0)
            RC2[:, :3] = RC2[:, :3] * (1 - 0.6 * wf[:, None]) + _hc[None, :] * 0.6 * wf[:, None]
        else: RC2[:, :3] = RC2[:, :3] * (1 - 0.75 * wf[:, None]) + at(RP2, rcol) * 0.75 * wf[:, None]
        hp2['attributes']['COLOR_0'] = add(RC2, J['accessors'][hp2['attributes']['COLOR_0']]['type'], 5126)
        # a smooth hairline: the hair is cut along the (interpolated, not binned) bottom line, ends re-made, loose wisps dropped
        bys = np.interp((a2 + np.pi) / (2 * np.pi) * nb2 - 0.5, np.arange(nb2), bot, period=nb2)
        gh2 = np.where(np.abs(a2) > np.radians(70), RP2[:, 1] - bys - float(os.environ.get('V2_NAPECUT', '0.010')) * sstep(np.radians(70), np.radians(95), np.abs(a2)), 1.0)
        gh2 = np.where(np.abs(a2) > np.radians(70), gh2, 1.0)
        _hl = float(os.environ.get('V2_HAIRLINE', '0.008'))
        if _hl > 0:   # a natural hairline (reviewers: 'hard, straight cut'): it dips a little at the middle of the nape and
            # waves gently, instead of one level line
            _da = np.pi - np.abs(a2)
            gh2 = np.where(np.abs(a2) > np.radians(70), gh2 + _hl * np.exp(-(_da / 0.38) ** 2) + 0.0015 * np.sin(11 * a2) * sstep(np.radians(85), np.radians(110), np.abs(a2)), gh2)
        if _ec > 0:   # under the ears a flap of the hair scan (skin-painted) hung down onto the neck: cut it at the ear line too
            _mr = (at(RP2, cutb) > at(RP2, _cutpre) + 0.003) & (rr(RP2) < 0.12)
            gh2 = np.where(_mr, np.minimum(gh2, RP2[:, 1] - at(RP2, cutb) - float(os.environ.get('V2_HAIRSIDECUT', '0.008'))), gh2)
        _tr = float(os.environ.get('V3_HAIRTRIM', '0.003'))
        if _tr > 0:   # r4 (reviewers: 'the hair ends in a wavy, scalloped edge with slivers hanging down the neck'): the hair at the
            # sides and back is trimmed along one smooth line just above its own ragged bottom edge (an even, cut hairline)
            _e = np.sort(np.vstack([RI2[:, [0, 1]], RI2[:, [1, 2]], RI2[:, [2, 0]]]), 1); _ue, _uc = np.unique(_e, axis=0, return_counts=True)
            _bv = np.unique(_ue[_uc == 1]); _bv = _bv[(RP2[_bv, 1] < float(os.environ.get('V3_TRIMTOP', '1.40'))) & (np.abs(a2[_bv]) > 1.2)]
            _nb = 72; _bk = ((a2[_bv] + np.pi) / (2 * np.pi) * _nb).astype(int) % _nb; _yb = np.full(_nb, np.nan)
            for k_ in range(_nb):
                m_ = _bk == k_
                if m_.sum() >= 2: _yb[k_] = np.percentile(RP2[_bv[m_], 1], float(os.environ.get('V3_TRIMPCT', '90')))
            _ac = np.abs(-np.pi + (np.arange(_nb) + 0.5) * 2 * np.pi / _nb)
            _yb[_ac < np.radians(float(os.environ.get('V3_TRIMEARA', '100')))] = np.nan   # the ear tops (the hair's edge round the ears) are not its bottom
            _okt = np.isfinite(_yb); _xs = np.arange(_nb)
            if _okt.sum() > 8:
                _yb = np.interp(_xs, _xs[_okt], _yb[_okt], period=_nb)
                _ead = float(os.environ.get('V3_TRIMEAR', '1'))
                if _ead > 0:   # behind the ears the hair scan's bottom is skin-painted (pale, ragged): the line there follows the
                    # bottom of the real (hair-coloured) hair instead
                    _lm2 = RC2[:, :3].mean(1); _gb2 = RC2[:, 1] / np.maximum(RC2[:, 2], 1e-4)
                    _isk = (_gb2 < float(os.environ.get('V3_TRIM_GB', '1.335'))) & (_lm2 > float(os.environ.get('V3_TRIM_L', '0.05')))
                    _hh = ~_isk & (RP2[:, 1] < 1.43) & (np.abs(a2) > 1.2); _hk = ((a2[_hh] + np.pi) / (2 * np.pi) * _nb).astype(int) % _nb
                    for k_ in range(_nb):
                        ac_ = abs(-np.pi + (k_ + 0.5) * 2 * np.pi / _nb)
                        if 1.45 < ac_ < 2.4 and (_hk == k_).sum() > 30:
                            _yb[k_] = max(_yb[k_], np.percentile(RP2[_hh][_hk == k_, 1], float(os.environ.get('V3_TRIM_DPCT', '3'))))
                _w = int(os.environ.get('V3_TRIMWIN', '3')); _env = np.max(np.stack([np.roll(_yb, s_) for s_ in range(-_w, _w + 1)]), 0)
                for _ in range(int(os.environ.get('V3_TRIMSMOOTH', '6'))): _env = 0.5 * _env + 0.25 * (np.roll(_env, 1) + np.roll(_env, -1))
                if os.environ.get('V3_HAIRDIAG'): print('v3 hair bottom (deg: raw/env):', [(int(np.degrees(-np.pi + (k_ + 0.5) * 2 * np.pi / _nb)), round(float(_yb[k_]), 3), round(float(_env[k_]), 3)) for k_ in range(_nb) if _okt[k_]])
                _yc = np.interp((a2 + np.pi) / (2 * np.pi) * _nb - 0.5, _xs, _env, period=_nb) + _tr
                # behind the ears the line rises smoothly from the nape to just under the ear lobe (no step where it meets the ear)
                _e0, _e1 = np.radians(float(os.environ.get('V3_TRIME0', '84'))), np.radians(float(os.environ.get('V3_TRIME1', '115')))
                _y1 = np.interp((np.sign(a2) * _e1 + np.pi) / (2 * np.pi) * _nb - 0.5, _xs, _env, period=_nb) + _tr
                _ty = sstep(_e0, _e1, np.abs(a2)); _ye = float(os.environ.get('V3_TRIMEARY', '1.335')) * (1 - _ty) + _y1 * _ty
                _yc = np.where(np.abs(a2) < _e1, _ye, _yc)
                _wt = sstep(np.radians(float(os.environ.get('V3_TRIMA0', '78'))), np.radians(float(os.environ.get('V3_TRIMA1', '86'))), np.abs(a2))
                _gt = RP2[:, 1] - _yc + float(os.environ.get('V3_TRIMDIP', '0')) * np.exp(-((np.pi - np.abs(a2)) / 0.35) ** 2)
                gh2 = np.where(_wt > 0, _wt * _gt + (1 - _wt) * gh2, gh2)   # replaces v2's binned cut there (it was the wavy line)
                print('v3 hair trim: bottom edge evened at the sides and back, line %.3f..%.3f' % (_env[_okt].min(), _env[_okt].max()))
        _tp = float(os.environ.get('V3_HAIRTAPER', '0.05'))
        if _tp > 0 and _tr > 0:   # r5 (reviewers: 'the back of the hair is a flat, angular helmet ending in a sharp point at the
            # nape'): the hair's last few cm above its trimmed edge at the sides and back come in onto the skin under it, so the
            # hair follows the head into the nape instead of standing off it
            _sk = np.vstack([P[(P[:, 1] > 1.22) & (P[:, 1] < 1.45)], HP[(KS['s_head'] > 0) & (HP[:, 1] < 1.45)]])
            _sk = _sk[np.abs(th(_sk)) > 1.0]; _ks = cKDTree(np.c_[th(_sk) * 0.07, _sk[:, 1]])
            _dq, _jq = _ks.query(np.c_[a2 * 0.07, RP2[:, 1]], k=16, distance_upper_bound=0.005)
            _rs = np.where(np.isfinite(_dq), rr(_sk)[np.minimum(_jq, len(_sk) - 1)], -np.inf).max(1)
            _yc2 = np.where(np.abs(a2) > np.radians(80), _yc, np.inf)
            _wtp = (1 - sstep(0.0, _tp, RP2[:, 1] - _yc2)) * sstep(np.radians(80), np.radians(95), np.abs(a2)) * np.isfinite(_rs)
            _r0 = rr(RP2); _gap = float(os.environ.get('V3_HAIRGAP', '0.005'))
            _rs = np.where(np.isfinite(_rs), _rs, _r0); _rn = np.where(_r0 > _rs + _gap, _r0 - _wtp * (_r0 - (_rs + _gap)), _r0)
            _sc = np.where(_r0 > 1e-6, _rn / _r0, 1.0)
            _Ah, _dh = _adj(RI2, len(RP2))   # smoothed over the hair, so its edge stays an even line
            for _ in range(int(os.environ.get('V3_TAPERSMOOTH', '12'))): _sc = np.minimum(_sc, 0.5 * _sc + 0.5 * (_Ah @ _sc) / np.maximum(_dh, 1))
            RP2[:, 0] = cxz[0] + (RP2[:, 0] - cxz[0]) * _sc; RP2[:, 2] = cxz[1] + (RP2[:, 2] - cxz[1]) * _sc
            hp2['attributes']['POSITION'] = add(RP2.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
            print('v3 hair taper: %d hair points brought in onto the nape (by up to %.1f mm)' % (int((_r0 - _rn > 0.0005).sum()), (_r0 - _rn).max() * 1000))
        hseam = seam_cut(hp2, RP2, gh2, islands=int(os.environ.get('V2_HAIRISLAND', '600')), label='nape hair', low=RP2[:, 1] < bys + 0.03)
        J['meshes'][hn2['mesh']]['primitives'].append(hseam)
        print('v2 nape: hair bottom %.3f..%.3f' % (bot.min(), bot.max()))
    # --- 9d-v3. his head is kept above the crease only (smooth cut, face shapes carried), its edge tucked under the base skin ---
    HPt = HP + KS['tuck_head'][:, None] * KS['HN']
    # the dark and pale specks of the scan behind the ears and at the nape (hair painted onto skin) evened out
    HCa = acc(J, B, hp[0]['attributes']['COLOR_0']).astype(np.float32); ca = J['accessors'][hp[0]['attributes']['COLOR_0']]
    _m = (np.abs(th(HP)) > 0.9) & (KS['s_head'] > -0.01) & (KS['s_head'] < float(os.environ.get('V3_DESPECK', '0.05'))) & (HP[:, 1] < 1.40)
    _ix = np.flatnonzero(_m)
    if len(_ix):
        _L = HCa[_ix, :3].mean(1); _nn = cKDTree(HP[_ix]).query_ball_point(HP[_ix], float(os.environ.get('V2_DESPECK_R', '0.012')))
        _med = np.array([np.median(HCa[_ix[n_], :3], 0) for n_ in _nn]); _ml = _med.mean(1)
        _wd = np.clip((0.90 * _ml - _L) / np.maximum(0.20 * _ml, 1e-4), 0, 1); _wd = np.maximum(_wd, np.clip((_L - 1.15 * _ml) / np.maximum(0.25 * _ml, 1e-4), 0, 1))
        HCa[_ix, :3] = HCa[_ix, :3] * (1 - _wd[:, None]) + _med * _wd[:, None]
        hp[0]['attributes']['COLOR_0'] = add(HCa, ca['type'], 5126)
        print('v3 head: %d dark/pale specks behind the ears and at the nape evened out' % int((_wd > 0.3).sum()))
    # r2 (reviewers: 'lighter patch with a hard, jagged boundary from the ear down the jaw'): the photo-paint edges on his
    # lower cheeks, in front of the ears and along the jaw are evened out: the colour between ~3 mm and ~1.5 cm across is
    # replaced by a smooth one (his fine skin detail stays, the hard patch edges go)
    _fe = float(os.environ.get('V3_FACEEVEN', '1.0'))
    if _fe > 0:
        _A, _dg = _adj(HI, len(HP)); _a = np.abs(th(HP)); _hy = HP[:, 1]
        _z = (sstep(0.35, 0.6, _a) * (1 - sstep(float(os.environ.get('V3_FE_A1', '1.22')), float(os.environ.get('V3_FE_A1', '1.22')) + 0.15, _a))
              * (1 - sstep(float(os.environ.get('V3_FE_Y1', '1.39')), float(os.environ.get('V3_FE_Y1', '1.39')) + 0.02, _hy)))
        _z = np.maximum(_z, (1 - sstep(float(os.environ.get('V3_FE_S0', '0.03')), float(os.environ.get('V3_FE_S1', '0.06')), KS['s_head'])) * (1 - sstep(1.39, 1.41, _hy)))   # and all round the jaw edge band
        _z *= _fe
        if os.environ.get('V3_DBGZONE'): HCa[:, :3] = HCa[:, :3] * (1 - _z[:, None]) + np.array([0, 0.8, 0]) * _z[:, None]
        else:
            _c = HCa[:, :3].astype(np.float64); _cs = _c.copy()
            for _ in range(int(os.environ.get('V3_FE_SMALL', '4'))): _cs = 0.5 * _cs + 0.5 * (_A @ _cs) / _dg[:, None]
            _cb = _cs.copy()
            for _ in range(int(os.environ.get('V3_FE_BIG', '200'))): _cb = 0.5 * _cb + 0.5 * (_A @ _cb) / _dg[:, None]
            _det = np.clip(_c / np.maximum(_cs, 1e-4), 0.9, 1.1)
            HCa[:, :3] = (_c * (1 - _z[:, None]) + (_cb * _det) * _z[:, None]).astype(np.float32)
        hp[0]['attributes']['COLOR_0'] = add(HCa, ca['type'], 5126)
        print('v3 head: photo-paint edges evened out on the lower cheeks and jaw (%d points)' % int((_z > 0.5).sum()))
        # the hair layer's skin-painted sideburn fringe (in front of the ears) lies over that skin: where it is skin, not hair,
        # it takes the evened skin colour under it, so its jagged edge no longer shows
        _lit_ = HCa[:, :3].mean(1) > float(os.environ.get('V3_SB_SKINL', '0.07')); _kh = cKDTree(HP[_lit_]); _HCl = HCa[_lit_]; _nsk = 0   # (skin only: not the eye sockets, ear holes or the scan's shadows)
        for _pr in J['meshes'][nodes[HAIR_NODE]['mesh']]['primitives']:
            _Pv = acc(J, B, _pr['attributes']['POSITION']).astype(np.float64); _ca = J['accessors'][_pr['attributes']['COLOR_0']]
            _Cv = acc(J, B, _pr['attributes']['COLOR_0']).astype(np.float32).copy(); _c3 = _Cv[:, :3].astype(np.float64)
            _gb = _c3[:, 1] / np.maximum(_c3[:, 2], 1e-4); _lm = _c3.mean(1)
            _sk = np.clip((1.335 - _gb) / 0.05, 0, 1) * np.clip((_lm - 0.045) / 0.03, 0, 1)
            _nn = cKDTree(_Pv).query(_Pv, k=12)[1]; _sk = _sk[_nn].mean(1)
            _ws = np.clip(_sk * 1.6 - 0.2, 0, 1) * (1 - sstep(1.40, 1.425, _Pv[:, 1])) * (1 - sstep(1.65, 1.85, np.abs(th(_Pv))))
            # in front of the ears below the temples it is skin unless it is dark (his hair there is darker than his skin)
            _zs = (1 - sstep(float(os.environ.get('V3_SB_Y', '1.385')), float(os.environ.get('V3_SB_Y', '1.385')) + 0.015, _Pv[:, 1])) * (1 - sstep(1.40, 1.55, np.abs(th(_Pv))))
            _ws = np.maximum(_ws, _zs * np.clip((_lm - float(os.environ.get('V3_SB_L', '0.055'))) / 0.025, 0, 1))
            # well below the temple it is all skin; the weight is smoothed so the sideburn ends softly, not in dark specks
            _ws = np.maximum(_ws, _zs * (1 - sstep(float(os.environ.get('V3_SB_Y0', '1.365')), float(os.environ.get('V3_SB_Y0', '1.365')) + 0.012, _Pv[:, 1])))
            _nn2 = cKDTree(_Pv).query(_Pv, k=24)[1]
            for _ in range(3): _ws = _ws[_nn2].mean(1)
            _zm = _zs > 0.5
            if _zm.any(): print('v3 hair sideburn zone: %d points, g/b %s, lum %s' % (int(_zm.sum()), np.round(np.percentile(_gb[_zm], [10, 50, 90]), 3).tolist(), np.round(np.percentile(_lm[_zm], [10, 50, 90]), 3).tolist()))
            # the skin under it: the median of the nearest head points (a few under the hair are the scan's black shadow)
            _hn = np.median(_HCl[_kh.query(_Pv, k=24)[1], :3], 1)
            _Cv[:, :3] = (_c3 * (1 - _ws[:, None]) + _hn * _ws[:, None]).astype(np.float32)
            _pr['attributes']['COLOR_0'] = add(_Cv, _ca['type'], 5126); _nsk += int((_ws > 0.5).sum())
        print('v3 hair: %d skin-painted sideburn points take the evened skin under them' % _nsk)
    hp[0]['attributes']['POSITION'] = add(HPt.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    _others = list(J['meshes'][hn['mesh']]['primitives'][1:])
    J['meshes'][hn['mesh']]['primitives'].append(seam_cut(hp[0], HPt, KS['s_head'], islands=int(os.environ.get('V2_HEADISLAND', '400')), label='v3 head', low=None))
    # r3: the head's other pieces (the v7 ears' extra parts) are cut along the same line (a tongue of them hung down behind
    # the jaw: the reviewers' 'strand hanging down the neck' and 'ragged fringes behind the ears')
    if os.environ.get('V3_CUTOTHERS', '1') == '1':
        _kq = cKDTree(HP)
        for _pr in _others:
            if 'COLOR_0' not in _pr['attributes'] or 'WEIGHTS_0' not in _pr['attributes']: continue
            Pv = acc(J, B, _pr['attributes']['POSITION']).astype(np.float64); gq = KS['s_head'][_kq.query(Pv)[1]]
            if (gq < 0).any(): J['meshes'][hn['mesh']]['primitives'].append(seam_cut(_pr, Pv, gq, label='v3 head piece'))
    if os.environ.get('V3_DBGDROP'):
        _hpl = J['meshes'][hn['mesh']]['primitives']; _dr = [int(x) for x in os.environ['V3_DBGDROP'].split(',')]
        J['meshes'][hn['mesh']]['primitives'] = [q_ for i_, q_ in enumerate(_hpl) if i_ not in _dr]
    # --- 9e. posture (reviewers: 'tech neck'): his head, hair, eyes and mouth and the top of the new neck sit a little further
    # back on his neck bone, in the rest pose and in every move, so the neck stands more upright over the shoulders ---
    hb_ = float(os.environ.get('V2_HEADBACK', '0.018'))
    if hb_:
        nk_ = next(i for i, n_ in enumerate(nodes) if n_.get('name') == 'neck' and i in sk['joints'])
        t0_ = list(nodes[nk_].get('translation', [0, 0, 0])); t0_[2] -= hb_; nodes[nk_]['translation'] = t0_
        nch = 0
        for an_ in J.get('animations', []):
            for ch_ in an_['channels']:
                if ch_['target'].get('node') == nk_ and ch_['target']['path'] == 'translation':
                    sm_ = an_['samplers'][ch_['sampler']]; V_ = acc(J, B, sm_['output']).astype(np.float32).copy(); V_[:, 2] -= hb_
                    sm_['output'] = add(V_, 'VEC3', 5126, minmax=True); nch += 1
        print('v2 posture: head set %.3f back on the neck bone (rest pose + %d moves)' % (hb_, nch))
        # the new neck's points that do not fully follow the neck bone are moved back by the rest, near his head, so the neck
        # leans back smoothly with it (no ledge where the neck would otherwise come out behind his head)
        wnh = W[:, names.index('neck')] + W[:, names.index('head')]
        P[:, 2] -= hb_ * np.clip(1 - wnh, 0, 1) * sstep(at(P, ry) - 0.10, at(P, ry) - 0.02, P[:, 1]) * (1 - sstep(0.07, 0.09, rr(P)))   # the neck only (not the tank's shoulders)
        # r2: the tank moves with the skin under it there (its strap tops by the neck were left behind: the skin came through
        # them in saw-tooth notches)
        _ni, _hi = names.index('neck'), names.index('head')
        for _nd in [n_ for n_ in nodes if n_.get('name') == 'top__tank' and 'mesh' in n_]:
            for _pr in J['meshes'][_nd['mesh']]['primitives']:
                _Q = acc(J, B, _pr['attributes']['POSITION']).astype(np.float64); _jt = acc(J, B, _pr['attributes']['JOINTS_0']).astype(np.int64)
                _wt = acc(J, B, _pr['attributes']['WEIGHTS_0']).astype(np.float64); _wnh = (_wt * ((_jt == _ni) | (_jt == _hi))).sum(1)
                _Q[:, 2] -= hb_ * np.clip(1 - _wnh, 0, 1) * sstep(at(_Q, ry) - 0.10, at(_Q, ry) - 0.02, _Q[:, 1]) * (1 - sstep(0.07, 0.09, rr(_Q)))
                _pr['attributes']['POSITION'] = add(_Q.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    np_ = float(os.environ.get('V2_NECKPITCH', '3'))
    if np_:   # 9f. his neck bone tipped back a few degrees (chest to head), his head turned forward by part of it, so the neck
        # stands up over the shoulders and his face stays level (rest pose and every move alike)
        def qm(a, b):
            x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
            return np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])
        qc = lambda q: np.array([-q[0], -q[1], -q[2], q[3]])
        par = {c_: i for i, n_ in enumerate(nodes) for c_ in n_.get('children', [])}
        def wrot(i):
            q = np.array([0, 0, 0, 1.0])
            while i in par: i = par[i]; q = qm(np.array(nodes[i].get('rotation', [0, 0, 0, 1]), float), q)
            return q
        nk_ = next(i for i, n_ in enumerate(nodes) if n_.get('name') == 'neck' and i in sk['joints'])
        hd_ = next(i for i, n_ in enumerate(nodes) if n_.get('name') == 'head' and i in sk['joints'])
        def tip(i, ang):
            G = wrot(i); h_ = np.radians(ang) / 2; qx = np.array([np.sin(h_), 0, 0, np.cos(h_)]); qp = qm(qm(qc(G), qx), G)
            nodes[i]['rotation'] = [float(v) for v in qm(qp, np.array(nodes[i].get('rotation', [0, 0, 0, 1]), float))]; n_ = 0
            for an_ in J.get('animations', []):
                for ch_ in an_['channels']:
                    if ch_['target'].get('node') == i and ch_['target']['path'] == 'rotation':
                        sm_ = an_['samplers'][ch_['sampler']]; V_ = acc(J, B, sm_['output']).astype(np.float64)
                        V_ = np.array([qm(qp, v) for v in V_]); V_ /= np.linalg.norm(V_, axis=1, keepdims=True)
                        sm_['output'] = add(V_.astype(np.float32), 'VEC4', 5126, minmax=True); n_ += 1
            return n_
        n1 = tip(nk_, -np_); n2 = tip(hd_, np_ * float(os.environ.get('V2_HEADCOUNTER', '0.5')))
        print('v2 posture: neck tipped back %.1f deg, head forward %.1f deg (rest + %d/%d moves)' % (np_, np_ * float(os.environ.get('V2_HEADCOUNTER', '0.5')), n1, n2))
    # r4 (reviewers, 3 rounds: 'the nape skin climbs into the hair as a wavy cut-out', 'hard wavy skin line over the hair'):
    # the base head's back stood outside his hair shell, so the skin came through the hair along a wavy line. Where the base
    # skin at the sides and back is outside (or within V3_UNDERHAIR of) his hair, it goes under the hair: the push is found on
    # the points under the hair and spread smoothly over the skin round them (no dents), so the hair's own cut edge is the hairline
    _uh = float(os.environ.get('V3_UNDERHAIR', '0'))
    if _uh > 0:
        _hb = float(os.environ.get('V2_HEADBACK', '0.018')); _wnh = W[:, names.index('neck')] + W[:, names.index('head')]
        _Pp = P.copy(); _Pp[:, 2] -= _hb * np.clip(_wnh, 0, 1)   # roughly where the rest pose puts the skin (the neck bone moved back)
        _hpr3 = J['meshes'][nodes[HAIR_NODE]['mesh']]['primitives']
        _H = np.vstack([acc(J, B, q_['attributes']['POSITION']) for q_ in _hpr3]).astype(np.float64); _H[:, 2] -= _hb
        _Hc = np.vstack([acc(J, B, q_['attributes']['COLOR_0'])[:, :3] for q_ in _hpr3]).astype(np.float64)
        _H = _H[(np.abs(th(_H)) > 1.0) & (_Hc.mean(1) > 0.0)]
        _rm = 0.07; _kq2 = cKDTree(np.c_[th(_H) * _rm, _H[:, 1]])
        _q = np.c_[th(_Pp) * _rm, _Pp[:, 1]]; _dd, _jj = _kq2.query(_q, k=12)
        _rH = rr(_H)[np.minimum(_jj, len(_H) - 1)]; _rH = np.where(_dd < 0.004, _rH, np.nan)
        _Rh = np.nanmax(_rH, 1); _cov = np.isfinite(_Rh) & (np.abs(th(_Pp)) > 1.1) & (rr(_Pp) < 0.12) & (_Pp[:, 1] > 1.2)
        _over = np.where(_cov, rr(_Pp) - (_Rh - _uh), 0.0); _over = np.clip(_over, 0, float(os.environ.get('V3_UNDERMAX', '0.03')))
        _kn = _cov & (_over > 0)
        print('v3 under hair: %d skin points outside his hair (by up to %.1f mm, median %.1f mm)' % (int(_kn.sum()), _over.max() * 1000, np.median(_over[_kn]) * 1000 if _kn.any() else 0))
        # smooth spread: fixed where measured (covered by hair), free elsewhere near it, zero far away
        _Ad3, _dd3 = _adj(T, len(P)); _u = _over.copy(); _free = ~_cov & (_Pp[:, 1] > 1.15)
        for _ in range(int(os.environ.get('V3_UNDERDIFF', '60'))):
            _un = (_Ad3 @ _u) / _dd3; _u = np.where(_kn, np.maximum(_over, _un), np.where(_free | _cov, _un, 0.0))
        for _ in range(3): _u = 0.5 * _u + 0.5 * (_Ad3 @ _u) / _dd3
        _rad = np.c_[P[:, 0] - cxz[0], np.zeros(len(P)), P[:, 2] - cxz[1] + _hb * np.clip(_wnh, 0, 1)]
        _rad /= np.maximum(np.linalg.norm(_rad, axis=1, keepdims=True), 1e-9)
        P = P - _rad * _u[:, None]; N = vnormals(P, T)
        print('v3 under hair: base skin moved in by up to %.1f mm at %d points' % (_u.max() * 1000, int((_u > 0.0005).sum())))
    # --- 10. the new body node; the scanned body, hoodie, shorts and neck patches leave the scene ---
    J['materials'].append({'name': 'kid_skin', 'doubleSided': False, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 1.0},
                           'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_as_painted': True, 'mf_touchup': 'Cohen v2: MakeHuman (CC0) kid base body, his skin tone (Edgar 2026-12-01)'}})
    _tex = os.environ.get('V2_SKINTEX', '1') == '1' and kw.get('view') is not None
    if _tex:   # 10a. a real skin texture made from his own scanned skin: the scan's skin detail (cheek, jaw and throat, its
        # light and shade evened out) is measured, and a seamless tile with the same blotches and grain is grown from it and laid over
        # the whole body (box-projected, 1 tile per V2_TEXTILE m), so the body is no longer flat next to his photo-lit head
        from scipy.interpolate import griddata
        import io
        from PIL import Image as _Im
        hy_ = HP[:, 1] - at(HP, ry); t_ = th(HP)
        sl_ = (hy_ > 0.02) & (hy_ < 0.055) & (rr(HP) < 0.09) & (np.abs(t_) < 1.2) & (HC[:, :3].mean(1) > 0.03)
        Uq = np.c_[t_[sl_] * at(HP[sl_], rrad), hy_[sl_]]; Cq = np.log(np.maximum(HC[sl_, :3], 1e-3))
        px = 0.0004; gx = np.arange(Uq[:, 0].min(), Uq[:, 0].max(), px); gy = np.arange(Uq[:, 1].min(), Uq[:, 1].max(), px)
        GX, GY = np.meshgrid(gx, gy); Im = np.stack([griddata(Uq, Cq[:, c], (GX, GY), method='linear') for c in range(3)], -1)
        ok_ = np.isfinite(Im).all(-1)
        # take out the scan's light and shade (anything wider than ~1.5 cm), keep the skin's own detail
        from scipy.ndimage import gaussian_filter
        Im0 = np.where(ok_[..., None], Im, 0); wgt = gaussian_filter(ok_.astype(float), 15)
        low = np.stack([gaussian_filter(Im0[..., c], 15) for c in range(3)], -1) / np.maximum(wgt, 1e-6)[..., None]
        R_ = np.where(ok_[..., None], Im - low, 0); L_ = R_.mean(-1)
        sd_ = float(L_[ok_].std()); beta = np.array([np.polyfit(L_[ok_], R_[..., c][ok_], 1)[0] for c in range(3)])
        # its spectrum (how much blotch at each size), radially averaged
        Lw = np.where(ok_, L_, 0) * np.outer(np.hanning(L_.shape[0]), np.hanning(L_.shape[1]))
        F_ = np.abs(np.fft.fft2(Lw)) ** 2; fy = np.fft.fftfreq(L_.shape[0], px); fx = np.fft.fftfreq(L_.shape[1], px)
        FR = np.hypot(*np.meshgrid(fx, fy)); fb = np.geomspace(20, 1.0 / (2 * px), 18); pw = np.array([F_[(FR >= fb[i]) & (FR < fb[i + 1])].mean() if ((FR >= fb[i]) & (FR < fb[i + 1])).any() else np.nan for i in range(17)])
        fc = np.sqrt(fb[:-1] * fb[1:]); g_ = np.isfinite(pw) & (pw > 0); slope = np.polyfit(np.log(fc[g_]), np.log(pw[g_]), 1)[0]
        # the tile: random phases with that spectrum (periodic, so it repeats without a seam), extended to finer pores at the same slope
        TS = float(os.environ.get('V2_TEXTILE', '0.06')); NPX = int(os.environ.get('V2_TEXPX', '512')); tp = TS / NPX
        ky = np.fft.fftfreq(NPX, tp); KR = np.hypot(*np.meshgrid(ky, ky)); KR[0, 0] = 1
        amp = np.exp(0.5 * np.interp(np.log(KR), np.log(fc[g_]), np.log(pw[g_]), left=np.nan, right=np.nan))
        ext = np.exp(0.5 * (np.log(pw[g_][-1]) + slope * (np.log(KR) - np.log(fc[g_][-1]))))
        amp = np.where(np.isfinite(amp), amp, np.where(KR > fc[g_][-1], ext * float(os.environ.get('V2_TEXFINE', '0.8')), 0)); amp[0, 0] = 0; amp[KR < 1 / TS * 1.5] = 0
        rg = np.random.default_rng(16); Z_ = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * rg.random((NPX, NPX)))))
        Z_ = Z_ / Z_.std() * sd_ * float(os.environ.get('V2_TEXAMP', '1.5'))
        # plus the skin's fine grain and pores (finer than the scan could hold; ~0.5 to 1.5 mm), seamless as well
        _nz = rg.standard_normal((NPX, NPX)); _po = gaussian_filter(_nz, 1.5, mode='wrap') - gaussian_filter(_nz, 5, mode='wrap'); _po /= _po.std()
        _dots = gaussian_filter((rg.random((NPX, NPX)) < 0.004).astype(float), 1.2, mode='wrap'); _dots /= max(_dots.max(), 1e-6)
        Z_ = Z_ + float(os.environ.get('V2_TEXPORE', '0.03')) * _po - float(os.environ.get('V2_TEXDOTS', '0.06')) * _dots
        lvl = float(os.environ.get('V2_TEXLEVEL', '0.78'))
        TX = np.clip(lvl * np.exp(Z_[..., None] * (beta[None, None, :] / max(beta.mean(), 1e-6))), 0, 1)   # linear, mean about lvl
        mlin = TX.reshape(-1, 3).mean(0)
        srgb = np.where(TX <= 0.0031308, 12.92 * TX, 1.055 * TX ** (1 / 2.4) - 0.055)
        buf_ = io.BytesIO(); _Im.fromarray((np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(buf_, 'JPEG', quality=92)
        print('v2 skin texture: from %d scan points, detail %.3f (log), slope %.2f, colour %s; tile %d px over %.0f mm, mean %s'
              % (int(sl_.sum()), sd_, slope, np.round(beta, 2).tolist(), NPX, TS * 1000, np.round(mlin, 3).tolist()))
        if os.environ.get('V2_TEXDUMP'): _Im.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save('/tmp/v2_skintex.png')
        C = C / mlin[None, :]   # the vertex colours carry the tone, the texture only the detail around 1
        # box projection: each triangle takes the plane its normal faces most; its corners are split from the others' there
        fn_ = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); ax_ = np.argmax(np.abs(fn_), 1)
        key = T * 3 + ax_[:, None]; uk, inv_ = np.unique(key.ravel(), return_inverse=True); src = uk // 3; axv = uk % 3
        Pq = P[src]; UVq = np.where(axv[:, None] == 0, Pq[:, [2, 1]], np.where(axv[:, None] == 1, Pq[:, [0, 2]], Pq[:, [0, 1]])) / TS + np.array([[0.37, 0.11], [0.73, 0.59], [0.19, 0.83]])[axv]
        P, N, C, top, tw, MD = P[src], N[src], C[src], top[src], tw[src], MD[src]; T = inv_.reshape(-1, 3)
        J.setdefault('images', []).append({'bufferView': kw['view'](buf_.getvalue()), 'mimeType': 'image/jpeg', 'name': 'cohen_skin_detail'})
        J.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497})
        J.setdefault('textures', []).append({'source': len(J['images']) - 1, 'sampler': len(J['samplers']) - 1})
        J['materials'][-1]['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(J['textures']) - 1}
    prim = {'attributes': {'POSITION': add(P.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962), 'NORMAL': add(N.astype(np.float32), 'VEC3', 5126, target=34962),
            'COLOR_0': add(np.clip(C, 0, 1).astype(np.float32), 'VEC3', 5126, target=34962), 'JOINTS_0': add(top.astype(np.uint8), 'VEC4', 5121, target=34962),
            'WEIGHTS_0': add(tw.astype(np.float32), 'VEC4', 5126, target=34962), **({'TEXCOORD_0': add(UVq.astype(np.float32), 'VEC2', 5126, target=34962)} if _tex else {})}, 'indices': add(T.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': len(J['materials']) - 1}
    if _hb2 > 0:   # 10b. his head's bottom 3-4 cm (under the jaw, the neck sides under the ears, the nape under the hair) painted with
        # the body's own colour and skin texture, fading softly into the scan above, so the seam lies on one clean skin
        _bodyC = np.clip(C, 0, 1)
        if _tex:
            _uv = np.mod(UVq, 1.0) * NPX - 0.5; _i0 = np.floor(_uv).astype(int); _f = _uv - _i0
            _x0 = _i0[:, 0] % NPX; _y0 = _i0[:, 1] % NPX; _x1 = (_x0 + 1) % NPX; _y1 = (_y0 + 1) % NPX
            _tv = (TX[_y0, _x0] * ((1 - _f[:, 0]) * (1 - _f[:, 1]))[:, None] + TX[_y0, _x1] * (_f[:, 0] * (1 - _f[:, 1]))[:, None]
                   + TX[_y1, _x0] * ((1 - _f[:, 0]) * _f[:, 1])[:, None] + TX[_y1, _x1] * (_f[:, 0] * _f[:, 1])[:, None])
            _bodyC = np.clip(_bodyC * _tv, 0, 1)
        _kb = cKDTree(P)
        _ksk = cKDTree(HP)
        def _band(Pv):   # v3: his surface's last 1.4 cm before the crease takes the base skin's colour (the join is one skin)
            sv = KS['s_head'][_ksk.query(Pv)[1]]
            return (1 - sstep(float(os.environ.get('V3_BAND0', '0.016')), float(os.environ.get('V3_BAND1', '0.05')), sv)) * _hb2
        _hps = J['meshes'][hn['mesh']]['primitives']; _np_ = 0
        for _ip, _pr in enumerate(_hps):
            if 'COLOR_0' not in _pr['attributes']: continue
            Pv = acc(J, B, _pr['attributes']['POSITION']).astype(np.float64); ca_ = J['accessors'][_pr['attributes']['COLOR_0']]
            Cv = acc(J, B, _pr['attributes']['COLOR_0']).astype(np.float32).copy()
            w_ = _band(Pv) if _ip in (0, len(_hps) - 1) else np.zeros(len(Pv))
            _be = float(os.environ.get('V3_BEHINDEAR', '1'))
            if _be > 0:   # r4 (reviewers: 'pale, torn patches behind both ears'): his scalp skin behind the ears, where it lies on the
                # base head (not the ear itself, which stands off it), takes the base skin's colour too
                _db = _kb.query(Pv)[0]; _ab = np.abs(th(Pv))
                _zb = sstep(1.45, 1.6, _ab) * (1 - sstep(2.5, 2.7, _ab)) * sstep(1.30, 1.32, Pv[:, 1]) * (1 - sstep(1.41, 1.43, Pv[:, 1]))
                w_ = np.maximum(w_, _be * _zb * (1 - sstep(float(os.environ.get('V3_BE_D0', '0.004')), float(os.environ.get('V3_BE_D1', '0.009')), _db)))
            # r2: a smooth average of the body skin round it (4 nearest points left pale blobs on the neck sides)
            d_, j_ = _kb.query(Pv, k=int(os.environ.get('V3_BANDK', '48'))); tgt = np.median(_bodyC[j_], 1)
            if os.environ.get('V3_DBGBE'): tgt = np.tile([0.0, 0.9, 0.0], (len(Pv), 1))
            Cv[:, :3] = Cv[:, :3] * (1 - w_[:, None]) + tgt * w_[:, None]; _pr['attributes']['COLOR_0'] = add(Cv, ca_['type'], 5126); _np_ += int((w_ > 0.5).sum())
        print('v2 neck: head\'s bottom band painted with the body skin at %d points (soft fade above)' % _np_)
        if float(os.environ.get('V3_BEHINDEAR', '1')) > 0:   # r4: the hair layer's skin-painted bits beside the backs of the ears
            # (pale, ragged) take the same body skin colour, so they read as the skin under them
            _nh_ = 0
            for _pr in J['meshes'][nodes[HAIR_NODE]['mesh']]['primitives']:
                if 'COLOR_0' not in _pr['attributes']: continue
                Pv = acc(J, B, _pr['attributes']['POSITION']).astype(np.float64); ca_ = J['accessors'][_pr['attributes']['COLOR_0']]
                Cv = acc(J, B, _pr['attributes']['COLOR_0']).astype(np.float32).copy(); _ab = np.abs(th(Pv))
                _lm = Cv[:, :3].mean(1); _gb = Cv[:, 1] / np.maximum(Cv[:, 2], 1e-4)
                _sk = np.clip((_lm - float(os.environ.get('V3_BEH_L', '0.045'))) / 0.02, 0, 1) * np.clip((float(os.environ.get('V3_BEH_GB', '1.40')) - _gb) / 0.05, 0, 1)
                _zh = sstep(1.35, 1.45, _ab) * (1 - sstep(2.2, 2.4, _ab)) * (1 - sstep(1.395, 1.415, Pv[:, 1]))
                w_ = _sk * _zh
                if (w_ > 0.01).any():
                    d_, j_ = _kb.query(Pv, k=int(os.environ.get('V3_BANDK', '48'))); tgt = np.median(_bodyC[j_], 1)
                    if os.environ.get('V3_DBGBE'): tgt = np.tile([0.9, 0.0, 0.9], (len(Pv), 1))
                    Cv[:, :3] = Cv[:, :3] * (1 - w_[:, None]) + tgt * w_[:, None]; _pr['attributes']['COLOR_0'] = add(Cv, ca_['type'], 5126); _nh_ += int((w_ > 0.5).sum())
            print('v3 hair: %d skin-painted points beside the backs of the ears take the body skin' % _nh_)
    # r3 (reviewers: 'the nape skin climbs into the hair as a flat cut-out', 'ragged hair edges behind the ears'): a soft,
    # tapered hairline. Skin within ~2 cm of his hair at the sides and back takes a little of the hair's colour, most at the
    # hair's edge, so the hair fades into the skin instead of ending at a hard line
    _hf = float(os.environ.get('V3_HAIRFADE', '0'))
    if _hf > 0:
        _hpr2 = J['meshes'][nodes[HAIR_NODE]['mesh']]['primitives']
        _HPh = np.vstack([acc(J, B, q_['attributes']['POSITION']) for q_ in _hpr2]).astype(np.float64)
        _HCh = np.vstack([acc(J, B, q_['attributes']['COLOR_0'])[:, :3] for q_ in _hpr2]).astype(np.float64)
        _okh = (_HCh.mean(1) > 0.02) & (_HPh[:, 1] < 1.42) & (np.abs(th(_HPh)) > 1.0)
        # the hair's lower edge, per direction round the head (smoothed), and its colour there
        _nbh = 48; _ah = th(_HPh[_okh]); _bi = ((_ah + np.pi) / (2 * np.pi) * _nbh).astype(int) % _nbh
        _yb = np.full(_nbh, np.nan); _cb = np.zeros((_nbh, 3))
        for k_ in range(_nbh):
            m_ = _bi == k_
            if m_.sum() > 20:
                y_ = _HPh[_okh][m_, 1]; _yb[k_] = np.percentile(y_, 2); lo_ = y_ < _yb[k_] + 0.012; _cb[k_] = np.median(_HCh[_okh][m_][lo_], 0)
        ok_ = np.isfinite(_yb); xs_ = np.arange(_nbh)
        _yb = np.interp(xs_, xs_[ok_], _yb[ok_], period=_nbh); _cb = np.stack([np.interp(xs_, xs_[ok_], _cb[ok_, c], period=_nbh) for c in range(3)], 1)
        for _ in range(3): _yb = 0.5 * _yb + 0.25 * (np.roll(_yb, 1) + np.roll(_yb, -1)); _cb = 0.5 * _cb + 0.25 * (np.roll(_cb, 1, 0) + np.roll(_cb, -1, 0))
        _R0 = float(os.environ.get('V3_HAIRFADE_R', '0.018'))
        def _fade(Pv, Cv):
            f_ = (th(Pv) + np.pi) / (2 * np.pi) * _nbh - 0.5
            yb_ = np.interp(f_, xs_, _yb, period=_nbh); tone_ = np.stack([np.interp(f_, xs_, _cb[:, c], period=_nbh) for c in range(3)], 1) * 0.9
            w_ = _hf * (1 - sstep(-0.002, _R0, yb_ - Pv[:, 1])) ** 2 * sstep(1.2, 1.5, np.abs(th(Pv))) * (rr(Pv) < 0.12)
            return Cv * (1 - w_[:, None]) + tone_ * w_[:, None], w_
        C, _w0 = _fade(P, C)
        for _pr in J['meshes'][hn['mesh']]['primitives']:
            Pv = acc(J, B, _pr['attributes']['POSITION']).astype(np.float64); ca_ = J['accessors'][_pr['attributes']['COLOR_0']]
            Cv = acc(J, B, _pr['attributes']['COLOR_0']).astype(np.float32).copy(); c3_, _w1 = _fade(Pv, Cv[:, :3].astype(np.float64))
            Cv[:, :3] = c3_.astype(np.float32); _pr['attributes']['COLOR_0'] = add(Cv, ca_['type'], 5126)
        print('v3 hairline: soft fade on %d body points and the head round the hair at the sides and back' % int((_w0 > 0.1).sum()))
    # 10-v3. the base skin round his jaw, neck and nape carries his face shapes: it is its own node (body__kidhead) with the
    # head's morph targets and the same weights animation; its edge points are exact copies of the body's, so no seam shows
    hv = np.abs(MD).max(1) > 1e-7; th_ = hv[T].any(1)
    def piece(tm, targets):
        ids_ = np.unique(T[tm]); rm_ = -np.ones(len(P), np.int64); rm_[ids_] = np.arange(len(ids_))
        at_ = {'POSITION': add(P[ids_].astype(np.float32), 'VEC3', 5126, minmax=True, target=34962), 'NORMAL': add(N[ids_].astype(np.float32), 'VEC3', 5126, target=34962),
               'COLOR_0': add(np.clip(C[ids_], 0, 1).astype(np.float32), 'VEC3', 5126, target=34962), 'JOINTS_0': add(top[ids_].astype(np.uint8), 'VEC4', 5121, target=34962),
               'WEIGHTS_0': add(tw[ids_].astype(np.float32), 'VEC4', 5126, target=34962)}
        if _tex: at_['TEXCOORD_0'] = add(UVq[ids_].astype(np.float32), 'VEC2', 5126, target=34962)
        pr_ = {'attributes': at_, 'indices': add(rm_[T[tm]].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': prim['material']}
        if targets: pr_['targets'] = [{'POSITION': add(MD[ids_, 3 * k:3 * k + 3].astype(np.float32), 'VEC3', 5126, minmax=True)} for k in range(MD.shape[1] // 3)]
        return pr_
    J['meshes'].append({'name': 'body__kid', 'primitives': [piece(~th_, False)]}); nodes.append({'name': 'body__kid', 'mesh': len(J['meshes']) - 1, 'skin': 0}); BODY = len(nodes) - 1
    hm_ = J['meshes'][hn['mesh']]
    J['meshes'].append({'name': 'body__kidhead', 'primitives': [piece(th_, True)], **({'weights': hm_['weights']} if 'weights' in hm_ else {}), **({'extras': {'targetNames': hm_['extras']['targetNames']}} if 'targetNames' in hm_.get('extras', {}) else {})})
    nodes.append({'name': 'body__kidhead', 'mesh': len(J['meshes']) - 1, 'skin': 0}); KH = len(nodes) - 1
    for _an in J['animations']:
        _an['channels'] += [{'sampler': c['sampler'], 'target': {'node': KH, 'path': 'weights'}} for c in list(_an['channels']) if c['target']['node'] == HEAD_NODE and c['target']['path'] == 'weights']
    kw.setdefault('extra_nodes', []).append(KH)
    print('v3 body: %d triangles carry his face shapes (body__kidhead), %d do not' % (int(th_.sum()), int((~th_).sum())))
    gone = ('body__base', 'top__', 'bottoms__')
    J['scenes'][0]['nodes'] = [i for i in J['scenes'][0]['nodes'] if not nodes[i].get('name', '').startswith(gone)] + kw.get('extra_nodes', [])
    print('v2 body: MakeHuman kid, %d points, %d triangles; tone %s' % (len(P), len(T), np.round(tone, 3).tolist()))
    r['NECK'] = BODY
    return r
