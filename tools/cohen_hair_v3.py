"""Cohen v3 round 10 (issue #663): a clean modelled hair layer in place of his scanned hair shell.
The three reviewers kept scoring the scanned hair as a muddy, lumpy helmet with a ragged edge round the ears. Edgar chose
(2026-12-06 15:38Z) "New clean body and rework hair". This builds the hair from his own bald v7 head:
  - a cap over the scalp, above one smooth hairline (fringe over the forehead, a clean arc over each ear, a tapered nape),
    with small clumped tips along the edge so it reads as hair, not a cut-out
  - lifted off the scalp by a thickness that is fuller on top and thinner over the ears, tapering at the edge, and closed
    down to the skin at the edge (no see-through gap)
  - golden blond strands painted along the hair's flow from the crown (his photos: golden blond, lighter on top)
  - skinned and morphed like the head under it (it follows blink, smile and talking where the head moves)
All numbers are in the head's own metres; nothing is read from photos."""
import os
import numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp


def env(k, d): return os.environ.get(k, d)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _adj(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    W = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); W.data[:] = 1
    return W, np.maximum(np.asarray(W.sum(1)).ravel(), 1)


def _vnorm(P, F):
    N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def _bedges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True); return u[c == 1]


def build_hair(P, F, clip):
    """P, F: his bald head (rest pose). clip: cohen_body_v3.clip. Returns (Q, T, C, src, skirt_mask): positions, faces,
    linear colours, the head point each hair point takes its skin weights and morphs from, and which points are the skirt."""
    F = F.astype(np.int64)
    used = np.zeros(len(P), bool); used[np.unique(F)] = True
    top = used & (P[:, 1] > P[:, 1].max() - 0.07)
    A = np.c_[2 * P[top], np.ones(top.sum())]; b = (P[top] ** 2).sum(1); x = np.linalg.lstsq(A, b, rcond=None)[0]
    c = x[:3]; R = float(np.sqrt(x[3] + c @ c))
    # smooth outward directions (the scalp's own normals, smoothed so the offset surface has no bumps)
    N = _vnorm(P, F); Wa, da = _adj(F, len(P))
    for _ in range(int(env('HAIR_NSMOOTH', '30'))): N = 0.5 * N + 0.5 * (Wa @ N) / da[:, None]
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    radial = (P - c) / np.maximum(np.linalg.norm(P - c, axis=1, keepdims=True), 1e-9)
    N = N * 0.5 + radial * 0.5; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    KA = [float(v) for v in env('HL_A', '0,30,45,60,75,90,105,120,140,160,180').split(',')]
    KY = [float(v) for v in env('HL_Y', '0.005,0.007,0.005,-0.004,-0.012,-0.015,-0.034,-0.058,-0.078,-0.086,-0.089').split(',')]
    def field(X):
        azs = np.degrees(np.arctan2(X[:, 0] - c[0], X[:, 2] - c[2])); az = np.abs(azs)
        yh = c[1] + np.interp(az, KA, KY) - float(env('HL_SWEEP', '0.008')) * sstep(-15, 25, azs) * sstep(70, 35, azs)   # the fringe swept lower to one side
        # clumped tips along the edge: long over the forehead (fringe), short over the ears, medium at the nape
        amp = np.interp(az, [0, 35, 55, 80, 110, 140, 180], [float(env('HL_TIP_F', '0.002')), 0.002, 0.001, 0.0, 0.0, 0.0, 0.0])
        ph = np.radians(azs) * float(env('HL_TIP_N', '52'))
        tip = amp * (np.maximum(np.sin(ph), 0) ** 2 * 0.7 + np.maximum(np.sin(ph * 0.53 + 1.3), 0) ** 3 * 0.3)
        return X[:, 1] - (yh - tip), az
    f0, _ = field(P); f0 = np.where(used, f0, -1.0)
    # the scalp near and above the hairline, split finer (the head's scalp is coarse) so the edge and strands are crisp
    Ts = F[(f0[F] > -0.02).any(1)]; ids = np.unique(Ts); rm = -np.ones(len(P), np.int64); rm[ids] = np.arange(len(ids))
    X = P[ids]; NX = N[ids]; Ts = rm[Ts]
    for _ in range(int(env('HAIR_SUBDIV', '1'))):
        e = np.sort(np.concatenate([Ts[:, [0, 1]], Ts[:, [1, 2]], Ts[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel()
        mid = len(X) + inv.reshape(3, -1).T
        X = np.vstack([X, 0.5 * (X[u[:, 0]] + X[u[:, 1]])]); NX = np.vstack([NX, 0.5 * (NX[u[:, 0]] + NX[u[:, 1]])])
        a, b, cc = Ts[:, 0], Ts[:, 1], Ts[:, 2]; m01, m12, m20 = mid[:, 0], mid[:, 1], mid[:, 2]
        Ts = np.concatenate([np.stack([a, m01, m20], 1), np.stack([m01, b, m12], 1), np.stack([m20, m12, cc], 1), np.stack([m01, m12, m20], 1)])
    NX /= np.maximum(np.linalg.norm(NX, axis=1, keepdims=True), 1e-12)
    f, az = field(X); f = np.where(np.abs(f) < 1e-7, 1e-7, f)
    Pc, Tc, (Nc, AZc, FC) = clip(X, Ts, f, [NX, az[:, None], f[:, None]]); AZc = AZc[:, 0]; FC = FC[:, 0]
    src = cKDTree(P[used]).query(Pc)[1]; src = np.flatnonzero(used)[src]
    # distance from the hair's edge, along the cap
    be = _bedges(Tc); bv = np.unique(be)
    e = cKDTree(Pc[bv]).query(Pc)[0]
    # thickness: fuller on top, thin over the ears, tapering to the edge
    y = Pc[:, 1]
    T0 = (float(env('HAIR_T_SIDE', '0.007')) + float(env('HAIR_T_TOP', '0.011')) * sstep(c[1] + 0.03, c[1] + 0.085, y)
          + float(env('HAIR_T_BACK', '0.005')) * sstep(110, 160, AZc) * sstep(c[1] - 0.09, c[1] - 0.02, y)
          + float(env('HAIR_T_FRONT', '0.007')) * sstep(50, 15, AZc))
    TE = float(env('HAIR_T_EDGE', '0.0008'))
    # round 12: a tapered cut at the sides and back (reviewers r9-r11: "bowl", "helmet"): thinner over a wider band there
    side = sstep(55, 95, AZc); tap = float(env('HAIR_TAPER', '0.03')) + float(env('HAIR_TAPER_SIDE', '0.025')) * side
    Th = TE + (T0 - TE) * sstep(0.0, tap, e)
    # clumps: a smooth random function round the crown, used for a little relief and for strand brightness
    k = np.array([0.0, float(env('HAIR_CROWN_Y', '0.72')), -0.69]); k /= np.linalg.norm(k)
    u1 = np.cross(k, [1.0, 0, 0]); u1 /= np.linalg.norm(u1); u2 = np.cross(k, u1)
    def frame(Y):
        D = Y - c; D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
        return np.arctan2(D @ u2, D @ u1), np.arccos(np.clip(D @ k, -1, 1))
    rng = np.random.default_rng(10)
    def periodic(nk, psi, seed_shift=0):
        kn = rng.normal(0, 1, nk); t = (psi % (2 * np.pi)) / (2 * np.pi) * nk; i0 = np.floor(t).astype(int); w = t - i0; w = w * w * (3 - 2 * w)
        return kn[i0 % nk] * (1 - w) + kn[(i0 + 1) % nk] * w
    psi_c, pol_c = frame(Pc); psi_w = psi_c + 0.18 * np.sin(5 * pol_c + 0.7)
    clump = periodic(int(env('HAIR_CLUMPS', '26')), psi_w)
    Th = Th + float(env('HAIR_RELIEF', '0.005')) * (0.5 + 0.5 * np.clip(clump, -1, 1)) * sstep(0.004, 0.02, e) * sstep(0.25, 0.6, pol_c)
    Q = Pc + Nc * Th[:, None]
    # smooth the hair's outer surface (no lumps), its edge held
    Wq, dq = _adj(Tc, len(Q)); hold = np.zeros(len(Q), bool); hold[bv] = True
    for _ in range(int(env('HAIR_SSMOOTH', '30'))):
        Qn = 0.5 * Q + 0.5 * (Wq @ Q) / dq[:, None]; Q = np.where(hold[:, None], Q, Qn)
    # the skirt: the edge closed down to the scalp
    m = len(Q); rim = {v: i for i, v in enumerate(bv)}
    Qs = Pc[bv] + Nc[bv] * 0.0003
    a_, b_ = be[:, 0], be[:, 1]; ra = np.array([rim[v] for v in a_]) + m; rb = np.array([rim[v] for v in b_]) + m
    Ts = np.concatenate([np.stack([a_, b_, rb], 1), np.stack([a_, rb, ra], 1)])
    Qall = np.vstack([Q, Qs]); Tall = np.vstack([Tc, Ts]); srcall = np.r_[src, src[bv]]
    skirt = np.r_[np.zeros(m, bool), np.ones(len(bv), bool)]
    # round 13 (reviewers r12: "swim cap", his hair is full and shaggy with a long side-swept fringe): the hair's edge
    # hangs past the hairline as a lip of chunky locks, standing off the head, longer over the forehead and to one side
    nl = 0; lipw = np.zeros(0)
    if float(env('HAIR_LIP', '0')) > 0:
        azb = np.degrees(np.arctan2(Q[bv, 0] - c[0], Q[bv, 2] - c[2])); ab = np.abs(azb)
        L = np.interp(ab, [0, 40, 70, 95, 130, 180], [float(env('LIP_F', '0.010')), 0.010, 0.009, float(env('LIP_S', '0.009')), 0.010, float(env('LIP_B', '0.011'))])
        L = L * (1 + float(env('LIP_SWEEP', '0.3')) * sstep(-10, 30, azb) * sstep(80, 30, azb))   # longer to one side over the brow
        lk = np.radians(azb) * float(env('LIP_LOCKS', '13'))
        L = L * (0.62 + 0.38 * (0.6 * (0.5 + 0.5 * np.sin(lk)) ** 1.5 + 0.4 * (0.5 + 0.5 * np.sin(lk * 1.71 + 2.0)) ** 2))
        out = float(env('LIP_OUT', '0.45'))
        dn = np.c_[np.zeros(len(bv)), -np.ones(len(bv)), np.zeros(len(bv))] * (1 - out) + Nc[bv] * out
        # follow the scalp's slope: on the forehead the lip runs down the face, never into it
        dn = dn / np.linalg.norm(dn, axis=1, keepdims=True)
        rows = [Q[bv] + dn * (L * t)[:, None] + Nc[bv] * (0.0025 * np.sin(np.pi * t) * (L / 0.012))[:, None] for t in (0.5, 1.0)]
        # the lock ends run as smooth curves along the rim (the clipped edge itself zig-zags)
        Ar = sp.coo_matrix((np.ones(2 * len(be)), (np.r_[[rim[v] for v in a_], [rim[v] for v in b_]], np.r_[[rim[v] for v in b_], [rim[v] for v in a_]])), shape=(len(bv), len(bv))).tocsr()
        dr = np.maximum(np.asarray(Ar.sum(1)).ravel(), 1)
        for k_ in range(2):
            for _ in range(int(env('LIP_SMOOTH', '12'))): rows[k_] = 0.5 * rows[k_] + 0.5 * (Ar @ rows[k_]) / dr[:, None]
        base = len(Qall); i1 = base + np.arange(len(bv)); i2 = base + len(bv) + np.arange(len(bv))
        ra_ = np.array([rim[v] for v in a_]); rb_ = np.array([rim[v] for v in b_])
        T1 = np.concatenate([np.stack([a_, i1[ra_], b_], 1), np.stack([b_, i1[ra_], i1[rb_]], 1),
                             np.stack([i1[ra_], i2[ra_], i1[rb_]], 1), np.stack([i1[rb_], i2[ra_], i2[rb_]], 1)])
        Qall = np.vstack([Qall] + rows); Tall = np.vstack([Tall, T1]); srcall = np.r_[srcall, src[bv], src[bv]]
        skirt = np.r_[skirt, np.zeros(2 * len(bv), bool)]; nl = 2 * len(bv)
        lipw = np.r_[np.full(len(bv), 0.5), np.ones(len(bv))]
    # colour: golden blond strands running from the crown
    psi, pol = frame(np.r_[Pc, Pc[bv]] if not nl else np.r_[Pc, Pc[bv], Pc[bv], Pc[bv]]); s = np.zeros(len(Qall)); wsum = 0
    for n_, w_ in ((41, 0.7), (73, 1.0), (113, 0.8), (167, 0.6), (241, 0.45)):
        ph_ = rng.uniform(0, 2 * np.pi); wob = rng.uniform(0.6, 1.4)
        s += w_ * np.sin(n_ * psi + ph_ + wob * float(env('HAIR_WAVE', '0.2')) * np.sin(3 * pol + ph_)); wsum += w_
    s /= wsum
    s = 0.75 * s + float(env('HAIR_CLUMP_TONE', '0.12')) * np.r_[clump, clump[bv], clump[bv][:nl // 2], clump[bv][:nl // 2]][:len(Qall)] + 0.12 * periodic(31, psi + 0.3 * np.sin(3 * pol))
    lo = lin([int(v) for v in env('HAIR_LO', '110,82,50').split(',')]); mid = lin([int(v) for v in env('HAIR_MID', '176,140,88').split(',')])
    hi = lin([int(v) for v in env('HAIR_HI', '214,184,128').split(',')])
    v = 0.5 + 0.5 * np.clip(s * float(env('HAIR_STRAND', '0.25')), -1, 1)                      # strand light and dark
    v = v * 0.75 + 0.25 * sstep(c[1] + 0.02, c[1] + 0.085, Qall[:, 1])   # lighter on top (sun-lifted)
    v = v * (float(env('HAIR_LOWDARK', '0.62')) + (1 - float(env('HAIR_LOWDARK', '0.62'))) * sstep(c[1] - 0.07, c[1] + 0.05, Qall[:, 1]))   # darker underneath and low at the back
    v = np.clip(v, 0, 1)[:, None]
    C = np.where(v < 0.5, lo + (mid - lo) * (v / 0.5), mid + (hi - mid) * ((v - 0.5) / 0.5))
    C[skirt] = lo * 1.1
    # round 12: the taper shows the scalp through it: the caller blends toward skin by this weight
    fw = float(env('HAIR_FADE_W', '0.03')); fa = float(env('HAIR_FADE', '0'))
    fade = fa * (1 - sstep(0.0, fw, e)) ** 1.5 * side; fade = np.r_[fade, fade[bv], np.zeros(nl)]
    if nl: C[len(C) - nl:] = C[len(C) - nl:] * (1 + 0.12 * lipw[:, None])   # sun-lit tips
    # round 14 (reviewers r10-r13: every shell reads as a helmet or cap): layered lock cards over the shell, the way game
    # hair is built. Each lock starts on the shell, runs along it away from the crown (the fringe swept to one side),
    # leaves the hairline under gravity, and tapers to a tip: darker at the root, sun-lit at the tip.
    if int(env('HAIR_LOCKS', '2000')) > 0:
        rl = np.random.default_rng(int(env('LOCK_SEED', '14')))
        Ns = _vnorm(Q, Tc)
        for _ in range(4): Ns = 0.5 * Ns + 0.5 * (Wq @ Ns) / dq[:, None]
        Ns /= np.maximum(np.linalg.norm(Ns, axis=1, keepdims=True), 1e-12)
        tq = cKDTree(Q); crown = c + R * k; side_ = float(env('LOCK_SWEEP', '0.8'))
        cand = np.flatnonzero(e > 0.006); nL = int(env('HAIR_LOCKS', '2000'))
        # more locks on top and at the front, so the crown has lift and the fringe is layered
        wsel = 0.4 + sstep(c[1] - 0.02, c[1] + 0.07, Q[cand, 1]) + 0.6 * sstep(60, 20, AZc[cand]); wsel /= wsel.sum()
        starts = rl.choice(cand, nL, replace=False, p=wsel)
        NSEG = int(env('LOCK_SEG', '9')); LP, LT, LC, LS = [], [], [], []; off = len(Qall)
        lo_ = lin([int(v) for v in env('HAIR_LO', '110,82,50').split(',')]); hi_ = lin([int(v) for v in env('HAIR_HI', '214,184,128').split(',')])
        mid_ = lin([int(v) for v in env('HAIR_MID', '176,140,88').split(',')])
        for li, s0 in enumerate(starts):
            p0 = Q[s0]; azd = AZc[s0]
            Ltot = rl.uniform(0.032, 0.055) * (1 + 0.35 * sstep(c[1] + 0.0, c[1] + 0.07, p0[1])) * float(env('LOCK_LEN', '0.85')) * (1 - float(env('LOCK_SIDE', '0.4')) * sstep(c[1] + 0.04, c[1] - 0.04, p0[1]))   # round 15: shorter low on the sides and back (a taper, not a shelf)
            wid = rl.uniform(0.006, 0.011) * float(env('LOCK_W', '1.15')); lift = rl.uniform(0.0012, 0.004) * (1 - 0.5 * sstep(c[1] + 0.03, c[1] - 0.04, p0[1]))
            pts = [p0 + Ns[s0] * lift]; free = False; d = None; st = Ltot / NSEG; nrm = [Ns[s0]]
            for kk in range(NSEG):
                q = pts[-1]; i_ = tq.query(q)[1]; n_ = Ns[i_]
                away = q - crown; away -= n_ * (away @ n_); away /= max(np.linalg.norm(away), 1e-9)
                sw = np.cross(n_, [0, 1.0, 0]); sw /= max(np.linalg.norm(sw), 1e-9)
                fr = sstep(70, 15, AZc[i_]) * side_
                dd = away + fr * sw * 0.9 + np.array([0, -0.35, 0]) * sstep(c[1] + 0.03, c[1] - 0.05, q[1])
                if d is not None: dd = 0.55 * dd / max(np.linalg.norm(dd), 1e-9) + 0.45 * d
                if free or e[i_] < 0.002:
                    free = True; st = st * float(env('LOCK_FREE_ST', '0.45')); dd = 0.6 * dd / max(np.linalg.norm(dd), 1e-9) + np.array([0, -0.55, 0]) + 0.25 * n_
                d = dd / max(np.linalg.norm(dd), 1e-9)
                nq = q + d * st
                if not free:
                    j_ = tq.query(nq)[1]; nq = Q[j_] + Ns[j_] * (lift + 0.0015 * (kk + 1) / NSEG) + (nq - Q[j_]) - Ns[j_] * ((nq - Q[j_]) @ Ns[j_])
                    n_ = Ns[j_]
                pts.append(nq); nrm.append(n_)
            pts = np.array(pts); nrm = np.array(nrm); t_ = np.linspace(0, 1, len(pts))
            tg = np.gradient(pts, axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
            bi = np.cross(tg, nrm); bi /= np.maximum(np.linalg.norm(bi, axis=1, keepdims=True), 1e-9)
            hw = 0.5 * wid * np.clip(1 - t_ ** float(env('LOCK_TAPER', '2.5')), float(env('LOCK_TIPW', '0.2')), 1) * (0.7 + 0.3 * sstep(0, 0.15, t_))
            rows = [pts - bi * hw[:, None], pts + nrm * (0.0009 * hw / max(hw.max(), 1e-9))[:, None], pts + bi * hw[:, None]]
            V = np.stack(rows, 1).reshape(-1, 3); nr = len(pts)
            idx = lambda i, j: off + i * 3 + j
            for i in range(nr - 1):
                for j in range(2):
                    LT.append([idx(i, j), idx(i + 1, j), idx(i + 1, j + 1)]); LT.append([idx(i, j), idx(i + 1, j + 1), idx(i, j + 1)])
            tone = rl.uniform(-0.08, 0.08); tt = np.repeat(t_, 3)
            v_ = np.clip(float(env('LOCK_ROOT', '0.42')) + (1 - float(env('LOCK_ROOT', '0.42'))) * 0.85 * tt ** 0.7 + tone + 0.15 * sstep(c[1], c[1] + 0.08, V[:, 1]), 0, 1)[:, None]
            Cl = np.where(v_ < 0.5, lo_ + (mid_ - lo_) * (v_ / 0.5), mid_ + (hi_ - mid_) * ((v_ - 0.5) / 0.5))
            LP.append(V); LC.append(Cl); LS.append(np.full(len(V), src[s0])); off += len(V)
        nlk = sum(len(v) for v in LP)
        Qall = np.vstack([Qall] + LP); Tall = np.vstack([Tall, np.array(LT)]); C = np.vstack([C] + LC); srcall = np.r_[srcall, np.concatenate(LS)]
        skirt = np.r_[skirt, np.zeros(nlk, bool)]; fade = np.r_[fade, np.zeros(nlk)]
        C[:m] = C[:m] * float(env('SHELL_DARK', '0.78'))   # the shell under the locks reads as shade and roots
    return Qall, Tall, C, srcall, skirt, dict(centre=c.round(4).tolist(), radius=round(R, 4), cap_points=int(m), edge_points=int(len(bv)), fade=fade)
