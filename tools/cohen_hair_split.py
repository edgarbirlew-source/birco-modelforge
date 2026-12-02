"""Cohen's head: split the hair off the v7 talking head and build the bald scalp under it."""
import numpy as np, math
def welded(P, I):
    key = np.round(P * 1e4).astype(np.int64); _, g = np.unique(key, axis=0, return_inverse=True); g = g.ravel()
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); e = g[e]; e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.sort(e, 1), axis=0)
    return g, int(g.max()) + 1, e
def nb_mean(X, e, ng):
    S = np.zeros((ng,) + X.shape[1:], np.float64); c = np.zeros(ng); np.add.at(S, e[:, 0], X[e[:, 1]]); np.add.at(S, e[:, 1], X[e[:, 0]]); np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1)
    has = c > 0; S[has] /= c[has].reshape((-1,) + (1,) * (X.ndim - 1)); S[~has] = X[~has]; return S
def oldmask(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    lo = np.interp(z, [-0.12, -0.07, -0.03, 0.02, 0.06, 0.13], [1.27, 1.29, 1.35, 1.395, 1.42, 1.43]) - 0.012 * np.clip((np.abs(x) - 0.04) / 0.04, 0, 1) * (z > 0)
    ear = (np.abs(x) > 0.072) & (z > -0.06) & (z < 0.045) & (y < 1.398)
    return (y > lo) & ~ear, lo, ear
# spherical harmonics (real), for a smooth skull r(direction)
def sh_basis(D, L):
    x, y, z = D[:, 0], D[:, 1], D[:, 2]; th = np.arccos(np.clip(y, -1, 1)); ph = np.arctan2(x, z)
    from scipy.special import sph_harm_y
    cols = []
    for l in range(L + 1):
        for m in range(-l, l + 1):
            Y = sph_harm_y(l, abs(m), th, ph)
            cols.append(np.sqrt(2) * (Y.imag if m < 0 else Y.real) if m != 0 else Y.real)
    return np.stack(cols, 1)
class Skull:
    def __init__(self, c, coef, L): self.c = c; self.coef = coef; self.L = L
    def r(self, D): return sh_basis(D, self.L) @ self.coef
    def point(self, D, off=0.0): return self.c + D * (self.r(D) + off)[:, None]
def split(P, C, I, nose=None):
    """P,C,I: head positions, linear colours, triangles. Returns dict with hair weight per vertex, hair triangles,
    bald positions and colours, and the skull."""
    P = P.astype(np.float64); C = C[:, :3].astype(np.float64)
    g, ng, e = welded(P, I)
    cnt = np.maximum(np.bincount(g, minlength=ng), 1)
    G = np.zeros((ng, 3)); np.add.at(G, g, P); G /= cnt[:, None]
    GC = np.zeros((ng, 3)); np.add.at(GC, g, C); GC /= cnt[:, None]
    m0, lo, ear = oldmask(G)
    x, y, z = G.T
    gb = GC[:, 1] / np.maximum(GC[:, 2], 1e-4)
    Lum = GC.mean(1)
    sc = np.maximum(np.clip((gb - 1.33) / 0.12, 0, 1), np.clip((0.05 - Lum) / 0.03, 0, 1))   # yellow/brown or very dark (hair) against red-brown skin (g/b 1.27)
    face = (z > 0.02) & (y < 1.408) & (np.abs(x) < 0.056)        # eyes, brows, nose: never hair
    allow = (y > lo - 0.05) & ~face & (y > 1.29)
    h = np.maximum(m0.astype(float), sc * allow); h[ear] = np.clip(sc[ear] * 1.3, 0, 1)   # the ear box: hair only where the colour says so
    for it in range(4): h = 0.5 * h + 0.5 * nb_mean(h, e, ng)
    h[~allow] = 0; h[m0] = np.maximum(h[m0], 0.75)
    for it in range(3): h = 0.5 * h + 0.5 * nb_mean(h, e, ng)
    hair = (h > 0.5) & allow
    # keep the largest connected hair region (plus anything touching the old mask)
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    ee = e[hair[e[:, 0]] & hair[e[:, 1]]]
    A = sp.coo_matrix((np.ones(len(ee)), (ee[:, 0], ee[:, 1])), shape=(ng, ng))
    ncomp, lab = cg.connected_components(A, directed=False)
    big = np.bincount(lab[hair], minlength=ncomp); keep = big >= 200
    hair &= keep[lab]
    # fill small holes (skin islands inside the hair)
    nh = ~hair; ee = e[nh[e[:, 0]] & nh[e[:, 1]]]
    A = sp.coo_matrix((np.ones(len(ee)), (ee[:, 0], ee[:, 1])), shape=(ng, ng)); ncomp, lab = cg.connected_components(A, directed=False)
    sz = np.bincount(lab[nh], minlength=ncomp); hair |= nh & (sz[lab] < 400)
    # distance from each hair point to the nearest non-hair point (the hairline)
    from scipy.spatial import cKDTree
    tn = cKDTree(G[~hair]); dh, _ = tn.query(G[hair]); dist = np.zeros(ng); dist[hair] = dh
    ringc0 = (~hair) & (cKDTree(G[hair]).query(G)[0] < 0.008) & (sc > 0.25) & ~face
    hair = hair | ringc0
    dh, _ = cKDTree(G[~hair]).query(G[hair]); dist = np.zeros(ng); dist[hair] = dh
    # skull: an egg-shaped ellipsoid through the bare skin round the hair (forehead, temples, nape) and inside the hair by
    # its thickness (crown and sides about 1.5 cm, back 1 cm), so the bald head has the size of a real skull under that hair
    from scipy.optimize import least_squares
    hn = cKDTree(G[hair]); dnear = hn.query(G)[0]
    skin = (~hair) & (~ear) & (dnear < 0.012) & (y > 1.30) & (sc < 0.3) & ~face
    skin_fore = skin & (z > 0.04)
    Dg0 = G - np.array([0, 1.385, 0]); Dn = Dg0 / np.linalg.norm(Dg0, axis=1)[:, None]
    T = np.interp(Dn[:, 1], [-0.6, -0.2, 0.2, 0.6, 1.0], [0.006, 0.010, 0.016, 0.014, 0.012])
    T = T * np.interp(Dn[:, 2], [-1, -0.5, 0.3, 1], [0.8, 0.9, 1.0, 1.0])
    deep = hair & (dist > 0.015)
    sel_h = np.where(deep)[0][::3]; sel_s = np.where(skin)[0]
    Q = np.concatenate([G[sel_h], G[sel_s]]); off = np.concatenate([T[sel_h], np.zeros(len(sel_s))]); wq = np.concatenate([np.ones(len(sel_h)), 2.5 * np.ones(len(sel_s))])
    def rad(prm, D):
        cy, cz, ax, by, bd, cf, cb = prm
        A = np.stack([np.full(len(D), ax), np.where(D[:, 1] > 0, by, bd), np.where(D[:, 2] > 0, cf, cb)], 1)
        return 1 / np.linalg.norm(D / A, axis=1)
    def res(prm):
        cc = np.array([-0.004, prm[0], prm[1]]); q = Q - cc; r = np.linalg.norm(q, axis=1); D = q / r[:, None]
        return (r - off - rad(prm, D)) * wq
    p0 = [1.385, -0.005, 0.075, 0.105, 0.09, 0.095, 0.105]
    sol = least_squares(res, p0, loss='soft_l1', f_scale=0.004); prm = sol.x
    c = np.array([-0.004, prm[0], prm[1]])
    print('skull', np.round(prm, 4), 'cost', round(sol.cost, 5))
    q = G - c; rr = np.linalg.norm(q, axis=1); Dg = q / rr[:, None]; rsk = rad(prm, Dg)
    rh = rr[hair]
    u = rh - rsk[hair]; soft = np.where(u > 0, u / (1 + (u / 0.0025) ** 2), u)   # skin at the skull stays, hair volume goes down onto it
    rt = rsk[hair] + soft
    Dh = Dg[hair]; wf = np.clip((Dh[:, 2] - 0.55) / 0.2, 0, 1) * np.clip((0.52 - Dh[:, 1]) / 0.18, 0, 1) * np.clip((0.42 - np.abs(Dh[:, 0])) / 0.2, 0, 1)
    wf = wf * wf * (3 - 2 * wf)
    rt = rt + (rh - 0.0008 - rt) * wf                     # the forehead under the fringe is his own forehead (the fringe lies flat on it)
    rt = np.minimum(rt, rh - 0.0008 * np.clip(dist[hair] / 0.01, 0, 1))   # never outside the hair (it has to cover the scalp)
    GB = G.copy(); GB[hair] = c + Dg[hair] * rt[:, None]
    # the hairline: a smooth membrane between the skull (inside the hair) and his own skin (outside), so there is no ledge
    import scipy.sparse as sp2, scipy.sparse.linalg as sla
    band = (~hair) & (dnear < 0.007) & ~ear & ~(face | ((z > 0.02) & (y < 1.405) & (np.abs(x) < 0.075)))
    free = (hair & (dist < 0.006)) | band
    fi = np.where(free)[0]; pos = -np.ones(ng, np.int64); pos[fi] = np.arange(len(fi))
    ee = np.concatenate([e, e[:, ::-1]]); ee = ee[free[ee[:, 0]]]
    deg = np.bincount(ee[:, 0], minlength=ng).astype(float)
    rows = pos[ee[:, 0]]; isf = free[ee[:, 1]]
    A = sp2.coo_matrix((np.concatenate([deg[fi], -np.ones(isf.sum())]), (np.concatenate([np.arange(len(fi)), rows[isf]]), np.concatenate([np.arange(len(fi)), pos[ee[isf, 1]]]))), shape=(len(fi), len(fi))).tocsr() + sp2.identity(len(fi)) * 1e-3
    rhs = GB[fi] * 1e-3; np.add.at(rhs, rows[~isf], GB[ee[~isf, 1]])
    for k in range(3): GB[fi, k] = sla.spsolve(A, rhs[:, k])
    print('hairline membrane', len(fi), 'points (', int(band.sum()), 'of them skin just outside the hair)')
    inner = hair & (dist > 0.010)
    for it in range(30):
        for lam in (0.5, -0.52):
            M = nb_mean(GB, e, ng); GB[inner] += lam * (M[inner] - GB[inner])
    # last pass: even out the hairline strip (photo fringe tips left little steps on the forehead and temples)
    strip = (hair & (dist < 0.02)) | ((~hair) & (dnear < 0.010) & ~ear & (y > 1.402))
    for it in range(60):
        for lam in (0.6, -0.62):
            M = nb_mean(GB, e, ng); GB[strip] += lam * (M[strip] - GB[strip])
    R_band = band | strip; f = np.clip(dist / 0.01, 0, 1)
    sk = (c, prm)
    near = cKDTree(G[hair]).query(G)[0]
    ringc = (~hair) & (near < 0.008) & (sc > 0.25) & ~face   # strand tips next to the hair: recoloured when bald, part of the hair layer
    return dict(g=g, ng=ng, e=e, G=G, GC=GC, hair=hair, ringc=ringc, sc=sc, band=R_band, dist=dist, f=f, GB=GB, skull=sk, face=face, ear=ear)
def vnormals(P, I, g, ng):
    n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros((ng, 3))
    for k in range(3): np.add.at(N, g[I[:, k]], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def bald_colours(R, I):
    """colours of the bald head (per welded point): his forehead skin on the scalp with soft baked light (the head is unlit,
    its light is in the photo colours) and a faint mottle; hair-tinted skin just outside the hair is cleaned to skin"""
    from scipy.spatial import cKDTree
    G, GC, hair, e, ng, g, sc, ear = R['G'], R['GC'], R['hair'], R['e'], R['ng'], R['g'], R['sc'], R['ear']
    x, y, z = G.T
    gbv = GC[:, 1] / np.maximum(GC[:, 2], 1e-4)
    fore = (~hair) & (z > 0.07) & (y > 1.40) & (y < 1.41) & (np.abs(x) < 0.035) & (gbv < 1.33)
    ref = np.median(GC[fore], 0) if fore.sum() > 30 else np.median(GC[(~hair) & (gbv < 1.33) & (z > 0.05)], 0)
    cheek = (y > 1.33) & (y < 1.37) & (np.abs(x) > 0.03) & (np.abs(x) < 0.06) & (z > 0.06)
    ref = 0.5 * ref + 0.5 * GC[cheek].mean(0)
    dnear = cKDTree(G[hair]).query(G)[0]
    Lr = ref.mean(); shadow = (~hair) & (dnear < 0.02) & (z > 0.04) & (y > 1.402) & (GC.mean(1) < 0.85 * Lr)
    sc = np.maximum(sc, np.where(shadow, np.clip((0.85 * Lr - GC.mean(1)) / (0.35 * Lr), 0, 1) * 0.6, 0))
    tint = (~hair) & (dnear < 0.015) & (sc > 0.06) & ~((z > 0.02) & (y < 1.400) & (np.abs(x) < 0.056))
    okskin = (~hair) & (dnear < 0.02) & (dnear > 0.004) & ~ear & (sc < 0.05) & (GC.mean(1) > 0.06)
    tk = cKDTree(G[okskin]); Z = hair | tint
    d, ix = tk.query(G[Z], k=24); wt = 1 / (d + 0.004) ** 2; loc = (GC[okskin][ix] * wt[..., None]).sum(1) / wt.sum(1)[:, None]
    N = vnormals(R['GB'][g], I, g, ng)[Z]
    Lt = np.array([0.15, 0.75, 0.65]); Lt /= np.linalg.norm(Lt)
    sh = 0.86 + 0.24 * np.clip(N @ Lt, 0, 1)
    rng = np.random.default_rng(7); Pk = G[Z]
    mot = 1 + 0.03 * sum(np.sin(Pk @ rng.normal(size=3) * f0 + rng.uniform(0, 6.3)) for f0 in (60, 90, 140, 210)) / 4
    scalp = ref * np.array([1.12, 1.08, 1.06]) * sh[:, None] * mot[:, None]
    dz = np.where(hair[Z], R['dist'][Z], 0)
    a = np.clip(dz / 0.02, 0, 1)[:, None]; a = a * a * (3 - 2 * a)
    tgt = loc * (1 - a) + scalp * a
    k = np.where(hair[Z], 1.0, np.clip(sc[Z] / 0.2, 0, 1) * np.clip(1.3 - dnear[Z] / 0.015, 0, 1))[:, None]
    out = GC.copy(); out[Z] = GC[Z] * (1 - k) + tgt * k
    return ref, out, Z
def scalp_colour(R, I):
    """skin colour for the bald cap: his forehead skin, the skin just outside the hairline spread inward, soft baked light
    (the head is unlit: its light is baked into the photo colours, so the scalp gets the same kind of light)"""
    from scipy.spatial import cKDTree
    G, GC, hair, e, ng, g = R['G'], R['GC'], R['hair'], R['e'], R['ng'], R['g']
    x, y, z = G.T
    gbv = GC[:, 1] / np.maximum(GC[:, 2], 1e-4)
    fore = (~hair) & (z > 0.07) & (y > 1.405) & (np.abs(x) < 0.04) & (gbv < 1.33)
    ref = np.median(GC[fore], 0) if fore.sum() > 50 else np.median(GC[(~hair) & (gbv < 1.33) & (z > 0.05)], 0)
    edge = (~hair) & (cKDTree(G[hair]).query(G)[0] < 0.010) & ~R['ear'] & (gbv < 1.36) & (GC.mean(1) > 0.05)
    tk = cKDTree(G[edge]); d, ix = tk.query(G[hair], k=24)
    wt = 1 / (d + 0.004) ** 2; loc = (GC[edge][ix] * wt[..., None]).sum(1) / wt.sum(1)[:, None]
    a = np.clip(R['dist'][hair] / 0.025, 0, 1)[:, None]; a = a * a * (3 - 2 * a)
    N = vnormals(R['GB'][g], I, g, ng)[hair]
    Lt = np.array([0.15, 0.75, 0.65]); Lt /= np.linalg.norm(Lt)
    sh = 0.74 + 0.36 * np.clip(N @ Lt, 0, 1) ** 1.2      # 0.74 .. 1.10
    # very soft mottling so the scalp is not a flat clay colour
    rng = np.random.default_rng(7); Pk = G[hair]
    mot = sum(np.sin(Pk @ rng.normal(size=3) * f0 + rng.uniform(0, 6.3)) for f0 in (60, 90, 140, 210)) / 4
    mot = 1 + 0.035 * mot
    col = ref * sh[:, None] * mot[:, None] * 1.0
    base = loc * (1 - a) + col * a
    return ref, base
