"""Cohen v3 basketball player (issue #663, round 7: Edgar 2026-12-06 chose "New clean body and rework hair").
Input: the clean MakeHuman CC0 kid build with his approved v7 head (COHEN_V3=1 MESHOPT=0 tools/build_cohen_talk.py ->
cohen_talk_v3.glb, unpacked). This step dresses him as a basketball player and finishes the head:
  - clean CC0 ears (tools/kid_avatar_lib.ear_transplant) in place of his crumpled scanned ears
  - red jersey with white trim, red shorts with white side stripes and hem, white sneakers with laces and a red heel tab
  - his hair lifted to the golden blond of his photos (round 10: replaced by a modelled hair layer, tools/cohen_hair_v3.py)
  - one self-contained GLB (no file outside it), packed with meshopt.
Round 9 input: COHEN_V3=1 MESHOPT=0 V2_SLIM=0 V2_MUSCLE=0.6 V3_TRAP=0.03 (fuller arms, squarer shoulders).
Run: python3 tools/cohen_player_v3.py <cohen_talk_v3 unpacked.glb> <out.glb>   (EAR_OBJ = MakeHuman base.obj)"""
import os, sys, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from glb_edit import Glb
from scipy.spatial import cKDTree
import scipy.sparse as sp

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'host', 'public')
src, out = sys.argv[1], sys.argv[2]
g = Glb(src, os.path.join(ROOT, 'models', 'data'))
def env(k, d): return os.environ.get(k, d)
def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def setc(name, C, p=0):
    pr = g.prim(name, p); pr['attributes']['COLOR_0'] = g.add(np.asarray(C, np.float32)[:, :3])
def adj(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    W = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); W.data[:] = 1; return W, np.maximum(np.asarray(W.sum(1)).ravel(), 1)
def loops(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True)
    return np.unique(u[c == 1])

# 1. ears
EAR_OBJ = env('EAR_OBJ', '')
if EAR_OBJ:
    from kid_avatar_lib import ear_transplant
    for k_, v_ in (('EAR_DY', '0.004'), ('EAR_OUT', '0.5'), ('EAR_H', '0.044')): os.environ.setdefault(k_, v_)   # round 7: higher, closer
    pr = g.prim('head__v7_ears13_talk'); A = pr['attributes']
    P = g.get(A['POSITION']); F = g.get(pr['indices']).reshape(-1, 3).astype(np.int64); C = g.get(A['COLOR_0'])
    n0 = len(P); P2, F2, C2, rep = ear_transplant(P, F, C, EAR_OBJ); print('ears', rep)
    orphan = np.ones(n0, bool); orphan[np.unique(F2[F2 < n0])] = False; P2[:n0][orphan] = P[orphan]   # points no triangle uses: as they were
    keepv = np.ones(len(P2), bool); keepv[n0:] = False; keepv[np.unique(F2)] = True   # new points no triangle uses go
    rm = -np.ones(len(P2), np.int64); rm[keepv] = np.arange(keepv.sum()); P2, C2, F2 = P2[keepv], C2[keepv], rm[F2]
    print('ears: new points kept', int(keepv[n0:].sum()))
    nn = cKDTree(P).query(P2[n0:])[1]
    JT = g.raw(A['JOINTS_0']); WT = g.raw(A['WEIGHTS_0'])
    A['POSITION'] = g.add(P2.astype(np.float32)); A['COLOR_0'] = g.add(C2.astype(np.float32))
    A['JOINTS_0'] = g.add(np.vstack([JT, JT[nn]])); A['WEIGHTS_0'] = g.add(np.vstack([WT, WT[nn]]), normalized=True)
    pr['indices'] = g.add(F2.reshape(-1).astype(np.uint32))
    pr['targets'] = [{'POSITION': g.add(np.vstack([g.raw(t['POSITION']).astype(np.float32), np.zeros((len(P2) - n0, 3), np.float32)]), sparse=True)} for t in pr['targets']]
    # his scanned ears live in the hair layer (skin-painted points round the ear): those go, the hair over the ear stays
    ER = float(env('EAR_HAIR_R', '0.036')); GR = float(env('EAR_HAIR_GR', '0.58'))
    for name_ in ('hair__own',):
        for pi, hp in enumerate(g.J['meshes'][g.J['nodes'][g.node(name_)]['mesh']]['primitives']):
            HP = g.get(hp['attributes']['POSITION']); HC = g.get(hp['attributes']['COLOR_0']); HF = g.get(hp['indices']).reshape(-1, 3)
            skin = HC[:, 1] / np.maximum(HC[:, 0], 1e-4) < GR
            # skin paint in the hair layer: the colour of the head right under it (the hair's edge is where that stops)
            ih = cKDTree(P2).query(HP)[1]; dcol = np.abs(HC - C2[ih]).sum(1) / np.maximum(C2[ih].sum(1), 1e-4)
            paint = (dcol < float(env('HAIR_PAINT_D', '0.12'))) & (np.abs(HP[:, 0]) > 0.05) & (HP[:, 1] < float(env('HAIR_PAINT_Y', '1.42'))) & (HP[:, 2] < float(env('HAIR_PAINT_ZMAX', '0.045')))   # not at the temples (gaps under the fringe)
            # only paint joined to the skin below the ear (spots of paint inside the hair stay, else they show as holes)
            Wp, _ = adj(HF, len(HP)); grow = paint & (HP[:, 1] < float(env('HAIR_PAINT_SEED', '1.36')))
            for _ in range(200):
                nxt = grow | (paint & ((Wp @ grow.astype(float)) > 0))
                if nxt.sum() == grow.sum(): break
                grow = nxt
            gone = grow
            for r in rep:
                cy, cz = r['centre_yz']; d = np.hypot(HP[:, 1] - cy, HP[:, 2] - cz)
                sd_ = (np.sign(HP[:, 0]) == r['side']) & (np.abs(HP[:, 0]) > 0.05)
                gone |= sd_ & (d < ER) & (skin | (HP[:, 1] < cy - 0.005))
                # skin-painted hair points beside the ear and cheek (they stood out as flaps from the front)
                gone |= sd_ & skin & (HP[:, 1] < cy + float(env('EAR_SKIN_UP', '0.02'))) & (np.abs(HP[:, 2] - cz) < float(env('EAR_SKIN_DZ', '0.06')))
            if env('HAIR_LINE', '0') == '1':   # round 8: one drawn hairline arcing over each ear (reviewers: jagged cut-out patches)
                # angle round the head: 0 front, 90 side, 180 back; the line in metres above the ear centre per angle
                KT = [float(v) for v in env('HAIR_LINE_TH', '35,48,60,72,86,100,114,128,140').split(',')]
                KY = [float(v) for v in env('HAIR_LINE_DY', '-9,0.034,0.030,0.028,0.027,0.022,0.012,0.000,-9').split(',')]
                gf = np.ones(len(HP)); fill = np.zeros(len(HP), bool); inl = np.zeros(len(HP), bool); TH = np.zeros(len(HP))
                for r in rep:
                    cy, cz = r['centre_yz']; sl_ = np.abs(P2[:, 1] - cy) < 0.01; zc = 0.5 * (P2[sl_, 2].max() + P2[sl_, 2].min())
                    sd_ = (np.sign(HP[:, 0]) == r['side']) & (np.abs(HP[:, 0]) > 0.035)
                    th = np.degrees(np.arctan2(np.abs(HP[:, 0]), HP[:, 2] - zc)); TH = np.where(sd_, th * r['side'], TH)
                    ky = np.array([cy + v if v > -1 else -9 for v in KY]); lv = np.interp(th, KT, ky)
                    on = sd_ & (th > KT[0]) & (th < KT[-1]) & (lv > 0)
                    gf = np.where(on, HP[:, 1] - lv, gf); inl |= on
                    fill |= on & (HP[:, 1] >= lv) & (HP[:, 1] < cy + 0.07) & (skin | gone)
                gf = np.where(gone & ~inl, -1.0, gf)
                # skin points kept above the line take the colour of the hair straight above them (strands run down)
                ref = ~skin & ~gone & ~fill & inl
                if ref.any() and fill.any():
                    Q = np.c_[TH * 0.0013, HP[:, 1]]; idx = cKDTree(Q[ref]).query(Q[fill] + np.array([0, float(env('HAIR_FILL_UP', '0.03'))]))[1]
                    HC = HC.copy(); HC[fill] = HC[ref][idx]
                # cut exactly along the line (no saw teeth from whole triangles)
                from cohen_body_v3 import clip
                TG = [g.raw(t['POSITION']).astype(np.float32) for t in hp.get('targets', [])]
                n0h = len(HP); P3, F3, A3 = clip(HP, HF.astype(np.int64), gf, [HC] + TG, keep=True)
                JT = g.raw(hp['attributes']['JOINTS_0']); WT = g.raw(hp['attributes']['WEIGHTS_0'])
                nn_ = cKDTree(HP).query(P3[n0h:])[1] if len(P3) > n0h else np.zeros(0, int)
                hp['attributes']['POSITION'] = g.add(P3.astype(np.float32)); hp['attributes']['COLOR_0'] = g.add(A3[0].astype(np.float32))
                hp['attributes']['JOINTS_0'] = g.add(np.vstack([JT, JT[nn_]])); hp['attributes']['WEIGHTS_0'] = g.add(np.vstack([WT, WT[nn_]]), normalized=g.J['accessors'][hp['attributes']['WEIGHTS_0']].get('normalized', False))
                if TG: hp['targets'] = [{'POSITION': g.add(A3[1 + k].astype(np.float32), sparse=True)} for k in range(len(TG))]
                hp['indices'] = g.add(F3.reshape(-1).astype(np.uint32))
                print('hair', pi, 'cut along a drawn hairline over the ears;', int(fill.sum()), 'skin points under it take the hair colour')
                continue
            keep = ~gone[HF].any(1)
            print('hair', pi, 'ear-zone triangles removed', int((~keep).sum()), 'of', len(HF))
            # drop small loose bits, then smooth the new lower edge of the hair along itself (no saw teeth)
            from kid_avatar_lib import components
            K = HF[keep]; lab = components(len(HP), K); u_, c_ = np.unique(lab[np.unique(K)], return_counts=True)
            big = set(u_[c_ >= min(int(env('HAIR_MIN_PIECE', '200')), c_.max())]) if len(c_) else set(); K = K[np.isin(lab[K[:, 0]], list(big))]
            NE = int(env('HAIR_EDGE_ITERS', '60'))
            if NE:
                e = np.sort(np.concatenate([K[:, [0, 1]], K[:, [1, 2]], K[:, [2, 0]]]), 1); ue, ce = np.unique(e, axis=0, return_counts=True); be = ue[ce == 1]
                side = HP[:, 1] < 1.43   # sides and nape
                be = be[side[be].all(1)]
                if len(be):
                    nb = sp.csr_matrix((np.ones(2 * len(be)), (np.r_[be[:, 0], be[:, 1]], np.r_[be[:, 1], be[:, 0]])), shape=(len(HP), len(HP)))
                    dg = np.asarray(nb.sum(1)).ravel(); bv = dg == 2; HP2 = HP.copy()
                    for _ in range(NE): HP2[bv] = 0.5 * HP2[bv] + 0.5 * ((nb @ HP2)[bv] / 2)
                    # the ring next to the edge follows half way so no triangle folds
                    Wk, dk = adj(K, len(HP)); d1 = bv | (((Wk @ bv.astype(float)) > 0) & ~bv)
                    mv = HP2 - HP; mv1 = (Wk @ mv) / dk[:, None]
                    HP3 = np.where(bv[:, None], HP2, np.where(d1[:, None], HP + 0.5 * mv1, HP))
                    hp['attributes']['POSITION'] = g.add(HP3.astype(np.float32)); print('hair', pi, 'edge points smoothed', int(bv.sum()))
            hp['indices'] = g.add(K.reshape(-1).astype(np.uint32))


    # round 9: the skin round each new ear was one flat colour with a hard edge and a seam in front of the ear (all three
    # reviewers). Fill it from the face skin around it (harmonic fill on the head mesh: no edge, no seam) and give it the
    # face's fine mottling so it is not a flat decal.
    if env('EAR_BLEND', '1') == '1':
        Fh = F2; Wh, dh = adj(Fh, len(P2)); Ch = C2[:, :3].astype(np.float64).copy()
        _, nb_ = cKDTree(P2).query(P2, 12); var_ = Ch[nb_].std(1).sum(1)
        # neighbours in space, not along the mesh: the face paint and the ear patch meet at a seam with split points
        ri = np.repeat(np.arange(len(P2)), 11); ci = nb_[:, 1:].ravel()
        Wh = sp.csr_matrix((np.ones(len(ri)), (ri, ci)), shape=(len(P2), len(P2))); Wh = ((Wh + Wh.T) > 0).astype(float); dh = np.asarray(Wh.sum(1)).ravel()
        Lh = Ch.mean(1); front = (np.abs(P2[:, 0]) < 0.04) & (P2[:, 2] > 0.05)
        Lmed = np.median(Lh[front]); zone = np.zeros(len(P2), bool)
        for r in rep:
            cy, cz = r['centre_yz']
            sd_ = (np.sign(P2[:, 0]) == r['side']) & (np.abs(P2[:, 0]) > float(env('EAR_BLEND_X', '0.045')))
            inz = sd_ & (P2[:, 1] > cy - float(env('EAR_BLEND_DN', '0.075'))) & (P2[:, 1] < cy + float(env('EAR_BLEND_UP', '0.06'))) & (np.abs(P2[:, 2] - cz) < 0.075)
            zone |= inz & ((var_ < float(env('EAR_BLEND_VAR', '0.0035'))) | (Lh < 0.8 * Lmed) | (np.arange(len(P2)) >= n0))
        # the zone grows one ring so the old hard edge itself is refilled
        for _ in range(int(env('EAR_BLEND_GROW', '6'))): zone = zone | (((Wh @ zone.astype(float)) > 0) & (np.abs(P2[:, 0]) > 0.04))
        X = Ch.copy()
        for _ in range(int(env('EAR_BLEND_ITERS', '600'))): X[zone] = ((Wh @ X) / dh[:, None])[zone]
        # fine mottling like the photo skin (low-pass noise on the mesh), strongest inside the zone
        rng = np.random.default_rng(9); nz = rng.normal(0, 1, len(P2))
        for _ in range(int(env('EAR_BLEND_NSM', '12'))): nz = 0.5 * nz + 0.5 * (Wh @ nz) / dh
        nz = nz / max(nz[zone].std(), 1e-6) * float(env('EAR_BLEND_NOISE', '0.035'))
        dep = zone.astype(float)
        for _ in range(8): dep = np.where(zone, 0.5 * dep + 0.5 * (Wh @ dep) / dh, 0)
        X = np.where(zone[:, None], X * (1 + (nz * np.clip(dep * 2, 0, 1))[:, None]), Ch)
        # the ear itself keeps its painted shading (its detail over its own smooth colour) on the new base colour
        Cs_ = Ch.copy()
        for _ in range(40): Cs_ = 0.5 * Cs_ + 0.5 * (Wh @ Cs_) / dh[:, None]
        er = np.zeros(len(P2))
        for r in rep:
            cy, cz = r['centre_yz']; d = np.hypot(P2[:, 1] - cy, P2[:, 2] - cz)
            er = np.maximum(er, ((np.sign(P2[:, 0]) == r['side']) & (np.abs(P2[:, 0]) > 0.055)) * sstep(float(env('EAR_KEEP_R', '0.034')), 0.026, d))
        det = np.clip(Ch / np.maximum(Cs_, 1e-4), 0.4, 1.6)
        X = X * (1 - er[:, None]) + X * det * er[:, None]
        C2 = np.c_[X, C2[:, 3:]] if C2.shape[1] > 3 else X
        A['COLOR_0'] = g.add(np.clip(C2, 0, 1).astype(np.float32)); print('ears: skin round the ears refilled from the face,', int(zone.sum()), 'points')


def prims(name): return g.J['meshes'][g.J['nodes'][g.node(name)]['mesh']]['primitives']
def geo(pr):
    P = g.get(pr['attributes']['POSITION']); F = g.get(pr['indices']).reshape(-1, 3).astype(np.int64); return P, F
def soften(C, F, mask, n=2):
    W, d = adj(F, len(C))
    for _ in range(n): C = np.where(mask[:, None], (0.5 * C + 0.5 * (W @ C) / d[:, None]), C)
    return C
def subdivide(name, levels=1):
    """midpoint split of every triangle (positions, normals, colours, uv; skin weights merged to the 4 largest), so painted
    trim lines follow a finer mesh"""
    pr = g.prim(name); A = pr['attributes']
    for _ in range(levels):
        F = g.get(pr['indices']).reshape(-1, 3).astype(np.int64); n = len(g.get(A['POSITION']))
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True)
        inv = inv.reshape(3, -1).T + n; a, b = u[:, 0], u[:, 1]
        for k in list(A):
            if k in ('JOINTS_0', 'WEIGHTS_0'): continue
            X = g.get(A[k]).astype(np.float32); M = 0.5 * (X[a] + X[b])
            if k == 'NORMAL': M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-8)
            A[k] = g.add(np.vstack([X, M]).astype(np.float32))
        Jt = g.raw(A['JOINTS_0']).astype(np.int64); Wt = g.get(A['WEIGHTS_0']).astype(np.float32)
        nj = int(Jt.max()) + 1; D = sp.csr_matrix((Wt.ravel(), (np.repeat(np.arange(n), 4), Jt.ravel())), shape=(n, nj))
        Dm = (0.5 * (D[a] + D[b])).toarray(); top = np.argsort(-Dm, 1)[:, :4]; tw = np.take_along_axis(Dm, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-8)
        A['JOINTS_0'] = g.add(np.vstack([Jt, top]).astype(g.raw(A['JOINTS_0']).dtype)); A['WEIGHTS_0'] = g.add(np.vstack([Wt, tw]).astype(np.float32))
        m01, m12, m20 = inv[:, 0], inv[:, 1], inv[:, 2]
        NF = np.concatenate([np.stack([F[:, 0], m01, m20], 1), np.stack([m01, F[:, 1], m12], 1), np.stack([m20, m12, F[:, 2]], 1), np.stack([m01, m12, m20], 1)])
        pr['indices'] = g.add(NF.reshape(-1).astype(np.uint32))
# round 11 (reviewers: kit shrink-wrapped, navel/pecs/groin show through, no drape): the garments are smoothed (Taubin, so they
# do not shrink), then stand off the body a little, more toward the hems (a loose basketball cut)
def vnorm(P, F):
    N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
def loosen(name, lift, flare, hem_y, flare_h, up):
    pr = g.prim(name); A = pr['attributes']; P, F = geo(pr); n = len(P)
    W, d = adj(F, n); bd = np.zeros(n, bool); bd[loops(F)] = True; Q = P.copy()
    for _ in range(int(env('KIT_SMOOTH', '25'))):
        for lam in (0.5, -0.53):
            L = (W @ Q) / d[:, None] - Q; Q = np.where(bd[:, None], Q, Q + lam * L)
    N = vnorm(Q, F)
    t = sstep(hem_y + flare_h * up, hem_y, Q[:, 1]) if up else np.zeros(n)
    Q = Q + N * (lift + flare * t)[:, None]
    A['POSITION'] = g.add(Q.astype(np.float32)); A['NORMAL'] = g.add(vnorm(Q, F).astype(np.float32))
if env('KIT_LOOSE', '1') == '1':
    Pt, _ = geo(g.prim('top__tank')); Ps, _ = geo(g.prim('bottoms__shorts'))
    loosen('top__tank', float(env('KIT_LIFT', '0.004')), float(env('KIT_FLARE_TOP', '0.012')), Pt[:, 1].min(), 0.18, 1)
    loosen('bottoms__shorts', float(env('KIT_LIFT', '0.004')), float(env('KIT_FLARE_SHORTS', '0.010')), Ps[:, 1].min(), 0.16, 1)
for nm, lv in zip(('top__tank', 'bottoms__shorts'), env('CLOTH_SUBDIV', '1,0').split(',')): subdivide(nm, int(lv))   # (under 500k triangles in all)
def crisp(name, gv, labels=()):
    """round 9 (reviewers: fuzzy trim): split the garment along gv = 0 with the cut points doubled, so a colour can change
    exactly on that line instead of across a triangle. Returns positions, faces, colours, labels and side (gv >= 0)."""
    pr = g.prim(name); A = pr['attributes']; P, F = geo(pr); N = g.get(A['NORMAL']); C0 = g.get(A['COLOR_0'])[:, :3]
    gv = np.where(gv == 0, 1e-7, gv); n0 = len(P); L = [np.asarray(l, float)[:, None] for l in labels]
    from cohen_body_v3 import clip
    Pa, Fa, Aa = clip(P, F, gv, [N, C0] + L, keep=True); Pb, Fb, Ab = clip(P, F, -gv, [N, C0] + L, keep=True)
    nA = len(Pa); Fb = np.where(Fb >= n0, Fb - n0 + nA, Fb)
    Pm = np.vstack([Pa, Pb[n0:]]); Am = [np.vstack([a, b[n0:]]) for a, b in zip(Aa, Ab)]; Fm = np.vstack([Fa, Fb])
    side = np.r_[gv >= 0, np.ones(nA - n0, bool), np.zeros(len(Pb) - n0, bool)]
    nn = cKDTree(P).query(Pm[n0:])[1]; JT = g.raw(A['JOINTS_0']); WT = g.raw(A['WEIGHTS_0'])
    Nm = Am[0] / np.maximum(np.linalg.norm(Am[0], axis=1, keepdims=True), 1e-9)
    A['POSITION'] = g.add(Pm.astype(np.float32)); A['NORMAL'] = g.add(Nm.astype(np.float32)); A['COLOR_0'] = g.add(Am[1].astype(np.float32))
    A['JOINTS_0'] = g.add(np.vstack([JT, JT[nn]])); A['WEIGHTS_0'] = g.add(np.vstack([WT, WT[nn]]), normalized=g.J['accessors'][A['WEIGHTS_0']].get('normalized', False))
    for k in [k for k in A if k.startswith('TEXCOORD')]: del A[k]
    pr['indices'] = g.add(Fm.reshape(-1).astype(np.uint32))
    return Pm, Fm, Am[1], [a[:, 0] for a in Am[2:]], side
RED = lin([int(v) for v in env('JERSEY', '140,22,32').split(',')]); WHITE = lin([236, 236, 232]); TRIM = float(env('TRIM_W', '0.011'))

# 2. jersey: red with white trim round the neck and arm holes (the tank's own shading kept)
pr = g.prim('top__tank'); P, F = geo(pr); C0 = g.get(pr['attributes']['COLOR_0'])
shade = np.clip(C0.mean(1) / np.median(C0.mean(1)), 0.8, 1.12)[:, None]
bd = loops(F); top_b = bd[P[bd, 1] > 1.0]
dtrim = cKDTree(P[top_b]).query(P)[0]
if env('CRISP', '1') == '1':
    Wt_, dt_ = adj(F, len(P)); ds_ = dtrim.copy()
    for _ in range(int(env('TRIM_SMOOTH', '0'))): ds_ = 0.5 * ds_ + 0.5 * (Wt_ @ ds_) / dt_   # (a coarse mesh: the line follows a smoothed distance)
    P, F, C0, _, side = crisp('top__tank', ds_ - TRIM)
    shade = np.clip(C0.mean(1) / np.median(C0.mean(1)), 0.8, 1.12)[:, None]
    setc('top__tank', np.where(side[:, None], RED, WHITE) * shade)
else:
    t = sstep(TRIM, TRIM - 0.0012, dtrim)[:, None]
    C = (RED * (1 - t) + WHITE * t) * shade
    setc('top__tank', soften(C, F, dtrim < TRIM + 0.004, 1))

# 3. shorts: red, white stripe down each outer side and a white hem
pr = g.prim('bottoms__shorts'); P, F = geo(pr); C0 = g.get(pr['attributes']['COLOR_0'])
shade = np.clip(C0.mean(1) / np.median(C0.mean(1)), 0.85, 1.1)[:, None]
bd = loops(F); hem = bd[P[bd, 1] < 0.6]
dh = cKDTree(P[hem]).query(P)[0]
stripe = np.zeros(len(P))
for sd in (1, -1):
    m = (np.sign(P[:, 0]) == sd) & (P[:, 1] < 0.62)
    if not m.any(): continue
    cx, cz = np.median(P[m, 0]), np.median(P[m, 2])
    side = (np.sign(P[:, 0]) == sd) & (P[:, 1] < 0.70)
    stripe = np.maximum(stripe, side * sstep(0.017, 0.012, np.abs(P[:, 2] - cz)) * sstep(0.0, 0.02, (P[:, 0] - cx) * sd))
if env('CRISP', '1') == '1':
    ymax = P[:, 1].max()
    P, F, C0, _, s1 = crisp('bottoms__shorts', dh - (TRIM + 0.0015))
    sf = np.full(len(P), 1.0)   # the stripe: positive outside it
    for sd in (1, -1):
        m = (np.sign(P[:, 0]) == sd) & (P[:, 1] < 0.62)
        if not m.any(): continue
        cx, cz = np.median(P[m, 0]), np.median(P[m, 2]); side_ = (np.sign(P[:, 0]) == sd) & (P[:, 1] < 0.70) & ((P[:, 0] - cx) * sd > 0.0)
        sf = np.where(side_, np.minimum(sf, np.abs(P[:, 2] - cz) - 0.0145), sf)
    P, F, C0, (l1,), s2 = crisp('bottoms__shorts', sf, [s1.astype(float)])
    shade = np.clip(C0.mean(1) / np.median(C0.mean(1)), 0.85, 1.1)[:, None]
    white = (l1 < 0.5) | ~s2
    C = np.where(white[:, None], WHITE, RED) * shade
    waist = P[:, 1] > ymax - 0.03; C[waist & ~white] *= 0.8
    setc('bottoms__shorts', C)
else:
    t = np.maximum(sstep(TRIM + 0.003, TRIM, dh), stripe)[:, None]
    C = (RED * (1 - t) + WHITE * t) * shade
    waist = P[:, 1] > P[:, 1].max() - 0.03; C[waist] *= 0.8
    setc('bottoms__shorts', soften(C, F, (dh < TRIM + 0.006) | (stripe > 0.02) | (np.abs(P[:, 1] - (P[:, 1].max() - 0.03)) < 0.006)))

# 4. sneakers: white leather upper, grey lace panel, red heel tab, dark collar lining; light sole
mats = g.J['materials']
def new_sneakers():
    from cohen_sneaker_v3 import build as build_shoe
    pu, ps_ = g.prim('shoes__photo_1'), g.prim('shoes__photo_2'); PU0, _ = geo(pu); PS0, _ = geo(ps_)
    out = {'u': [], 's': []}
    KPa = g.get(g.prim('body__kid')['attributes']['POSITION'])
    for sd in (1, -1):
        ak = (np.sign(KPa[:, 0]) == sd) & (KPa[:, 1] > 0.13) & (KPa[:, 1] < 0.17) & (np.abs(KPa[:, 0]) < 0.25)
        ankle = np.median(KPa[ak], 0) if ak.sum() > 5 else None
        (A1, B1, C1), (A2, B2, C2) = build_shoe(PS0[np.sign(PS0[:, 0]) == sd], PU0[np.sign(PU0[:, 0]) == sd], ankle)
        out['u'].append((A1, B1, C1)); out['s'].append((A2, B2, C2))
    for pr_, key, P0 in ((pu, 'u', PU0), (ps_, 's', PS0)):
        A = pr_['attributes']; JT = g.raw(A['JOINTS_0']); WT = g.raw(A['WEIGHTS_0']); wn = g.J['accessors'][A['WEIGHTS_0']].get('normalized', False)
        Ps, Fs, Cs, o = [], [], [], 0
        for P_, F_, C_ in out[key]: Ps.append(P_); Fs.append(F_ + o); Cs.append(C_); o += len(P_)
        P_ = np.vstack(Ps); F_ = np.vstack(Fs); C_ = np.vstack(Cs); nn = cKDTree(P0).query(P_)[1]
        A['POSITION'] = g.add(P_.astype(np.float32)); A['NORMAL'] = g.add(vnorm(P_, F_).astype(np.float32)); A['COLOR_0'] = g.add(C_.astype(np.float32))
        A['JOINTS_0'] = g.add(JT[nn]); A['WEIGHTS_0'] = g.add(WT[nn], normalized=wn)
        for k in [k for k in A if k.startswith('TEXCOORD')]: del A[k]
        pr_['indices'] = g.add(F_.reshape(-1).astype(np.uint32))
        mats[pr_['material']]['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1]
        mats[pr_['material']]['pbrMetallicRoughness'].pop('baseColorTexture', None)
    print('sneakers: modelled', sum(len(x[1]) for x in out['u'] + out['s']), 'triangles')
pr = g.prim('shoes__photo_1'); P, F = geo(pr); C = np.tile(lin([232, 232, 228]), (len(P), 1))
for sd in (1, -1) if env('SNEAKER_NEW', '1') != '1' else ():
    m = np.sign(P[:, 0]) == sd
    y0, hg = P[m, 1].min(), np.ptp(P[m, 1]); zb, zf = P[m, 2].min(), P[m, 2].max(); xm = np.median(P[m, 0]); xw = np.ptp(P[m, 0])
    h = (P[:, 1] - y0) / hg; zt = (P[:, 2] - zb) / (zf - zb)
    lace = m & (h > 0.55) & (zt > 0.45) & (zt < 0.80) & (np.abs(P[:, 0] - xm) < 0.22 * xw)
    heel = m & (zt < 0.12) & (h > 0.25)
    collar = m & (h > 0.88) & (zt < 0.55)
    toe = m & (zt > 0.88) & (h < 0.6)
    C[lace] = lin([150, 152, 158]); C[heel] = RED; C[collar] = lin([40, 40, 44]); C[toe] = lin([210, 210, 206])
    for k in range(5):   # lace lines across the panel
        C[lace & (np.abs(zt - (0.50 + 0.065 * k)) < 0.010)] = lin([245, 245, 245])
if env('SNEAKER_NEW', '1') == '1': new_sneakers()
else:
    pr['attributes']['COLOR_0'] = g.add(soften(C, F, np.ones(len(P), bool), 1).astype(np.float32))
    mats[pr['material']]['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1]; mats[pr['material']]['pbrMetallicRoughness']['roughnessFactor'] = 0.5
    ps = g.prim('shoes__photo_2'); mats[ps['material']]['pbrMetallicRoughness']['baseColorFactor'] = [0.80, 0.80, 0.78, 1]
for k_, n_ in ((71, 'White sneakers'), (72, 'Red basketball jersey'), (73, 'Red basketball shorts')):
    if g.J['nodes'][k_].get('extras'): g.J['nodes'][k_]['extras']['mf_label'] = n_

# 4b. socks and wristbands (round 8: reviewers saw gaps at the ankles and ragged wrist joins): real tubes over each join
def skin_src():
    Ps, Js, Ws = [], [], []
    for nm in ('body__kid', 'hands__base', 'shoes__photo_1'):
        q = g.prim(nm); Ps.append(g.get(q['attributes']['POSITION'])); Js.append(g.raw(q['attributes']['JOINTS_0']).astype(np.uint8)); Ws.append(g.get(q['attributes']['WEIGHTS_0']).astype(np.float32))
    return np.vstack(Ps), np.vstack(Js), np.vstack(Ws)
SP, SJ, SW = skin_src(); STree = cKDTree(SP)
def band_mesh(R, col):
    """R: rings (nr, na, 3) -> closed-round triangle strip"""
    nr, na, _ = R.shape; P = R.reshape(-1, 3); F = []
    for i in range(nr - 1):
        for j in range(na):
            a, b, c, d = i * na + j, i * na + (j + 1) % na, (i + 1) * na + j, (i + 1) * na + (j + 1) % na
            F += [[a, c, b], [b, c, d]]
    return P, np.array(F, np.int64), np.broadcast_to(col, (len(P), 3)).copy() if np.ndim(col) == 1 else col
def add_node(name, parts, parent, label):
    P = np.vstack([p[0] for p in parts]); F = []; o = 0
    for p in parts: F.append(p[1] + o); o += len(p[0])
    F = np.vstack(F); C = np.vstack([p[2] for p in parts]); N = vnorm(P, F)
    if np.mean(np.sum(N * (P - P.mean(0)), 1)) < 0: pass
    nn = STree.query(P)[1]
    mat = {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.9}}
    g.J['materials'].append(mat)
    prim = {'attributes': {'POSITION': g.add(P.astype(np.float32)), 'NORMAL': g.add(N.astype(np.float32)), 'COLOR_0': g.add(C.astype(np.float32)),
            'JOINTS_0': g.add(SJ[nn]), 'WEIGHTS_0': g.add(SW[nn])}, 'indices': g.add(F.reshape(-1).astype(np.uint32)), 'material': len(g.J['materials']) - 1}
    g.J['meshes'].append({'name': name, 'primitives': [prim]})
    g.J['nodes'].append({'name': name, 'mesh': len(g.J['meshes']) - 1, 'skin': 0}); g.J['nodes'][parent].setdefault('children', []).append(len(g.J['nodes']) - 1)
    print(name, len(P), 'points', len(F), 'triangles')
NA = 48; ang = np.linspace(0, 2 * np.pi, NA, endpoint=False)
if env('SOCKS', '1') == '1':
    KP = g.get(g.prim('body__kid')['attributes']['POSITION']); SHP, SHF = geo(g.prim('shoes__photo_1')); parts = []
    for sd in (1, -1):
        ms = np.sign(SHP[:, 0]) == sd; top = SHP[ms, 1].max()
        leg = (np.sign(KP[:, 0]) == sd) & (KP[:, 1] > top) & (KP[:, 1] < top + 0.08) & (np.abs(KP[:, 0]) < 0.2)
        cx, cz = np.median(KP[leg, 0]), np.median(KP[leg, 2])
        def rad_at(Q, y0, y1):
            m = (Q[:, 1] > y0) & (Q[:, 1] < y1); a = np.arctan2(Q[m, 2] - cz, Q[m, 0] - cx); r = np.hypot(Q[m, 0] - cx, Q[m, 2] - cz)
            out = np.zeros(NA)
            for k, a0 in enumerate(ang):
                d = np.abs(np.angle(np.exp(1j * (a - a0)))); w = d < 0.25
                out[k] = r[w].max() if w.any() else np.nan
            ok = np.isfinite(out); return np.interp(np.arange(NA), np.where(ok)[0], out[ok], period=NA)
        legm = (np.sign(KP[:, 0]) == sd) & (np.abs(KP[:, 0] - cx) < 0.08) & (np.abs(KP[:, 2] - cz) < 0.08)
        # collar: shoe opening radius and height per angle
        nt = ms & (SHP[:, 1] > top - 0.014) & (np.hypot(SHP[:, 0] - cx, SHP[:, 2] - cz) < 0.07)
        a_b = np.arctan2(SHP[nt, 2] - cz, SHP[nt, 0] - cx); r_b = np.hypot(SHP[nt, 0] - cx, SHP[nt, 2] - cz); y_b = SHP[nt, 1]
        rc = np.zeros(NA); yc = np.zeros(NA)
        for k, a0 in enumerate(ang):   # the collar's inner lip (smallest radius) and its height, per angle
            w = np.abs(np.angle(np.exp(1j * (a_b - a0)))) < 0.2
            rc[k] = r_b[w].min() if w.any() else np.nan; yc[k] = y_b[w].max() if w.any() else np.nan
        for arr in (rc, yc):
            ok = np.isfinite(arr); arr[:] = np.interp(np.arange(NA), np.where(ok)[0], arr[ok], period=NA)
        H = float(env('SOCK_H', '0.055')); rings = []; ys = np.linspace(0, 1, 7)
        r_ref = rad_at(KP[legm], top + 0.02, top + 0.032) + 0.0028   # the ankle above the shoe: the sock never gets wider than this
        for t in ys:
            yy = np.full(NA, top - 0.025 + t * (H + 0.025)); ym = max(yy.mean(), KP[legm, 1].min() + 0.008)
            rr = np.minimum(rad_at(KP[legm], ym - 0.006, ym + 0.006) + 0.0028, r_ref * 1.04)   # fits the leg and runs down inside the shoe
            if env('SOCK_TUBE', '1') == '1':   # round 12: no flare over the heel below; above the shoe it always covers the leg (ragged top)
                rr = np.minimum(rr, r_ref + 0.002 * (1 - t)) if t < 0.4 else rad_at(KP[legm], ym - 0.008, ym + 0.008) + 0.0035
            rings.append(np.stack([cx + rr * np.cos(ang), yy, cz + rr * np.sin(ang)], 1))
        rl_top = np.linalg.norm(rings[-1][:, [0, 2]] - [cx, cz], axis=1) - 0.0028
        rings.append(np.stack([cx + (rl_top + 0.0005) * np.cos(ang), rings[-1][:, 1] + 0.002, cz + (rl_top + 0.0005) * np.sin(ang)], 1))   # rolled cuff edge
        R = np.array(rings); Cs = np.tile(lin([238, 238, 234]), (R.shape[0], NA, 1))
        Cs[-3:] = lin([226, 226, 222])[None, None]; Cs[-3:, ::3] = lin([214, 214, 210])   # ribbed cuff
        parts.append(band_mesh(R, Cs.reshape(-1, 3)))
    add_node('shoes__socks', parts, 71, 'Socks')
    # the foot skin under the sock (it shows at the instep between sock and shoe) is painted sock white
    kq = g.prim('body__kid'); KC = g.get(kq['attributes']['COLOR_0']); KPp = g.get(kq['attributes']['POSITION'])
    foot = (KPp[:, 1] < float(env('SOCK_PAINT_Y', '0.12'))) & (np.abs(KPp[:, 0]) < 0.25)
    KC = KC.copy(); KC[foot] = lin([238, 238, 234]) / 1.3; kq['attributes']['COLOR_0'] = g.add(KC.astype(np.float32))
    if env('SNEAKER_NEW', '1') == '1':   # round 11: the foot inside the modelled shoe goes (it poked through the instep as white flakes)
        KF_ = g.get(kq['indices']).reshape(-1, 3).astype(np.int64); ycut = SHP[:, 1].max() - float(env('FOOT_CUT_DY', '0.012'))
        kq['indices'] = g.add(KF_[~(KPp[KF_, 1] < ycut).all(1)].reshape(-1).astype(np.uint32))
if env('WRISTBANDS', '1') == '1':
    KP, KF = geo(g.prim('body__kid')); HPp = g.get(g.prim('hands__base')['attributes']['POSITION']); parts = []
    bd = loops(KF)
    for sd in (1, -1):
        wb = bd[(np.sign(KP[bd, 0]) == sd) & (np.abs(KP[bd, 0]) > 0.36) & (KP[bd, 1] > 0.6) & (KP[bd, 1] < 1.0)]
        if len(wb) < 6: continue
        c0 = KP[wb].mean(0); up = (np.sign(KP[:, 0]) == sd) & (np.linalg.norm(KP - c0, axis=1) > 0.06) & (np.linalg.norm(KP - c0, axis=1) < 0.09) & (KP[:, 1] > c0[1])
        ax = c0 - KP[up].mean(0); ax /= np.linalg.norm(ax)   # points toward the hand
        u = np.cross(ax, [0, 0, 1.0]); u /= np.linalg.norm(u); v = np.cross(ax, u)
        Q = np.vstack([KP[(np.sign(KP[:, 0]) == sd)], HPp[np.sign(HPp[:, 0]) == sd]]); D = Q - c0; tq = D @ ax; aq = np.arctan2(D @ v, D @ u); rq = np.linalg.norm(D - np.outer(tq, ax), axis=1)
        rings = []; T = np.linspace(-float(env('WB_UP', '0.045')), float(env('WB_DOWN', '0.006')), 8)
        for t in T:
            m = np.abs(tq - t) < 0.005; rr = np.zeros(NA)
            for k, a0 in enumerate(ang):
                w = m & (np.abs(np.angle(np.exp(1j * (aq - a0)))) < 0.3) & (rq < 0.05)
                rr[k] = rq[w].max() if w.any() else np.nan
            ok = np.isfinite(rr); rr = np.interp(np.arange(NA), np.where(ok)[0], rr[ok], period=NA)
            rings.append(rr)
        RR = np.maximum.accumulate(np.array(rings)[::-1], 0)[::-1] * 0 + np.array(rings)
        rmax = RR.max(0) + 0.003   # one smooth band just over the thickest point (covers the step)
        R = []
        for i, t in enumerate(T):
            e = 1 if 0 < i < len(T) - 1 else 0.4
            rr = (np.minimum(rmax, RR[i] + 0.006) if env('WB_TIGHT', '1') == '1' else rmax) * e + (RR[i] + 0.0006) * (1 - e)
            R.append(c0 + t * ax + np.outer(rr * np.cos(ang), u) + np.outer(rr * np.sin(ang), v))
        R = np.array(R); Cw = np.tile(lin([236, 236, 232]), (R.shape[0], NA, 1)); Cw[3:5] = RED
        parts.append(band_mesh(R, Cw.reshape(-1, 3)))
    if parts: add_node('top__wristbands', parts, 72, 'Wristbands')

# 5. hair: golden blond (his photos), the strand shading kept
HG = np.array([float(v) for v in env('HAIR_GAIN', '1.9,1.75,1.25').split(',')])
for hp in prims('hair__own'):
    Hc = g.get(hp['attributes']['COLOR_0'])
    if env('HAIR_EVEN', '1') == '1' and len(Hc) > 1000:   # the scan's light falls off to his left and back: take the slow brightness change out
        Fh = g.get(hp['indices']).reshape(-1, 3).astype(np.int64); Wq, dq = adj(Fh, len(Hc)); L0 = Hc.mean(1); Ls = L0.copy()
        for _ in range(int(env('HAIR_EVEN_ITERS', '300'))): Ls = 0.5 * Ls + 0.5 * (Wq @ Ls) / dq
        hairish = Hc[:, 1] / np.maximum(Hc[:, 0], 1e-4) >= 0.55
        tgt = np.median(Ls[hairish]); k_ = np.clip(tgt / np.maximum(Ls, 1e-4), 0.7, 1.8) ** float(env('HAIR_EVEN_POW', '1.0'))
        Hc = np.where(hairish[:, None], Hc * k_[:, None], Hc)
    if len(Hc) > 1000 and float(env('HAIR_CONTRAST', '0.5')) < 1:   # round 9: the dark scan streaks read as muddy; even them out
        hairish = Hc[:, 1] / np.maximum(Hc[:, 0], 1e-4) >= 0.55; L1 = Hc.mean(1); Lm = np.median(L1[hairish])
        kc = (Lm + (L1 - Lm) * float(env('HAIR_CONTRAST', '0.5'))) / np.maximum(L1, 1e-4)
        Hc = np.where(hairish[:, None], Hc * kc[:, None], Hc)
    if len(Hc) > 1000 and env('HAIR_SHAPE', '1') == '1':   # round 9: crown lumps smoothed, and a little more volume (not a tight cap)
        Ph = g.get(hp['attributes']['POSITION']).astype(np.float64); Fh = g.get(hp['indices']).reshape(-1, 3).astype(np.int64)
        Wq, dq = adj(Fh, len(Ph)); bnd = np.zeros(len(Ph)); bnd[loops(Fh)] = 1
        inner = 1 - bnd
        for _ in range(int(env('HAIR_EDGE_FADE', '25'))): inner = np.where(bnd > 0, 0, 0.5 * inner + 0.5 * (Wq @ inner) / dq)
        inner = np.clip(inner / max(np.percentile(inner, 60), 1e-6), 0, 1)
        top = sstep(1.44, 1.48, Ph[:, 1]) * inner; Q = Ph.copy()
        for _ in range(int(env('HAIR_CROWN_ITERS', '20'))): Q = Q + (0.5 * top)[:, None] * ((Wq @ Q) / dq[:, None] - Q)
        Nh = vnorm(Q, Fh); Q = Q + Nh * (float(env('HAIR_PUFF', '0')) * inner)[:, None]
        hp['attributes']['POSITION'] = g.add(Q.astype(np.float32))
    Hn = Hc * HG; Hn = Hn / (1 + 0.35 * np.maximum(Hn.max(1, keepdims=True) - 0.6, 0))
    Hn = np.clip(Hn, 0, 1) ** float(env('HAIR_GAMMA', '0.8'))   # lift the dark strands (reviewers: muddy brown at the back and left)
    # skin-painted points of the hair layer (fringe edge, round the ears) take the skin lift, not the hair one
    gr = Hc[:, 1] / np.maximum(Hc[:, 0], 1e-4); hw = sstep(0.55, 0.61, gr)[:, None]
    Hn = Hn * hw + Hc * np.array([float(v) for v in env('SKIN_GAIN', '1.3,1.32,1.3').split(',')]) * (1 - hw)
    hp['attributes']['COLOR_0'] = g.add(np.clip(Hn, 0, 1).astype(np.float32))

mats[prims('hair__own')[0]['material']]['doubleSided'] = True   # the inside of the fringe shows hair, not a see-through gap

# 5b. round 10: a clean modelled hair layer replaces his scanned hair shell (reviewers rounds 1-9: muddy, lumpy helmet,
# ragged edge and a patch round the ears). Same node, skin and material; its points follow the head's skin and morphs.
if env('NEW_HAIR', '1') == '1':
    SG_pre = np.array([float(v) for v in env('SKIN_GAIN', '1.3,1.32,1.3').split(',')])
    from cohen_hair_v3 import build_hair
    from cohen_body_v3 import clip as _clip
    hpr = g.prim('head__v7_ears13_talk'); HA = hpr['attributes']
    PH = g.get(HA['POSITION']).astype(np.float64); FH = g.get(hpr['indices']).reshape(-1, 3).astype(np.int64)
    # with the base kid head below his (the nape): the hair can reach down to the neck
    kpr = g.prim('body__kidhead'); KA_ = kpr['attributes']; PK = g.get(KA_['POSITION']).astype(np.float64); FK = g.get(kpr['indices']).reshape(-1, 3).astype(np.int64)
    bpr = g.prim('body__kid'); BA_ = bpr['attributes']; PB = g.get(BA_['POSITION']).astype(np.float64); FB = g.get(bpr['indices']).reshape(-1, 3).astype(np.int64)
    FB = FB[:0]   # (his neck is another mesh: hair laid over both split at the join; the nape gets a painted fade instead)
    FK = FK[:0]   # (the base head under his adds only hidden scalp: left out, under 500k triangles)
    PU = np.vstack([PH, PK, PB]); FU = np.vstack([FH, FK + len(PH), FB + len(PH) + len(PK)])
    Q, TQ, CQ, srcq, skq, rep_h = build_hair(PU, FU, _clip); fadeq = rep_h.pop('fade'); print('new hair', rep_h, len(TQ), 'triangles')
    def cat(a, b): return np.vstack([a, b.astype(a.dtype)])
    JTh = cat(cat(g.raw(HA['JOINTS_0']), g.raw(KA_['JOINTS_0'])), g.raw(BA_['JOINTS_0']))
    wn_h = g.J['accessors'][HA['WEIGHTS_0']].get('normalized', False)
    WTh = np.vstack([g.get(HA['WEIGHTS_0']), g.get(KA_['WEIGHTS_0']), g.get(BA_['WEIGHTS_0'])]).astype(np.float32)
    hps = prims('hair__own'); hp0 = hps[0]; at = hp0['attributes']
    if fadeq is not None and float(env('HAIR_FADE', '0.55')) > 0:   # round 12: tapered sides and back show scalp skin through the hair
        neck_ = (PB[:, 1] > 1.26) & (PB[:, 1] < 1.30); skin_ = np.median(g.get(BA_['COLOR_0'])[:, :3][neck_], 0) * SG_pre * 0.2 + lin([150, 116, 70]) * 0.8   # = the nape fade's colour just below the edge
        rng_f = np.random.default_rng(5); nzf = (0.9 + 0.2 * rng_f.random(len(CQ)))[:, None]
        CQ = CQ * (1 - fadeq[:, None]) + skin_ * nzf * fadeq[:, None]
    at['POSITION'] = g.add(Q.astype(np.float32)); at['COLOR_0'] = g.add(np.clip(CQ, 0, 1).astype(np.float32))
    at['JOINTS_0'] = g.add(JTh[srcq]); at['WEIGHTS_0'] = g.add(WTh[srcq])
    for k_ in [k_ for k_ in at if k_ not in ('POSITION', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0')]: del at[k_]
    hp0['indices'] = g.add(TQ.reshape(-1).astype(np.uint32))
    hp0['targets'] = [{'POSITION': g.add(np.vstack([g.get(t['POSITION']), g.get(tk['POSITION']), np.zeros((len(PB), 3))]).astype(np.float32)[srcq], sparse=True)} for t, tk in zip(hpr['targets'], kpr['targets'])]
    g.J['meshes'][g.J['nodes'][g.node('hair__own')]['mesh']]['primitives'] = [hp0]
    # a short fade below the hair at the back and behind the ears (a boy's tapered cut, not a hard edge on bare skin)
    cH = np.array(rep_h['centre']); edge_ = Q[skq]
    aze = np.degrees(np.arctan2(edge_[:, 0] - cH[0], edge_[:, 2] - cH[2])); bins = np.arange(-180, 181, 6)
    ylow = np.array([edge_[np.abs(((aze - b + 180) % 360) - 180) < 4, 1].min() if (np.abs(((aze - b + 180) % 360) - 180) < 4).any() else np.nan for b in bins])
    ok_ = ~np.isnan(ylow); FADE = float(env('NAPE_FADE', '0.035')); hair_lo = lin([150, 116, 70])
    for nm_ in ('head__v7_ears13_talk', 'body__kidhead', 'body__kid'):
        for q_ in prims(nm_)[:1]:
            Pq = g.get(q_['attributes']['POSITION']); Cq = g.get(q_['attributes']['COLOR_0'])[:, :3].astype(np.float64)
            azq = np.degrees(np.arctan2(Pq[:, 0] - cH[0], Pq[:, 2] - cH[2])); yl = np.interp(azq, bins[ok_], ylow[ok_], period=360)
            back = sstep(95, 125, np.abs(azq)) * (np.hypot(Pq[:, 0] - cH[0], Pq[:, 2] - cH[2]) > 0.03)
            w_ = back * sstep(yl - FADE, yl + 0.002, Pq[:, 1]) * (Pq[:, 1] < yl + 0.01)
            rng_ = np.random.default_rng(3); nz_ = 0.85 + 0.3 * rng_.random(len(Pq))
            Cn = Cq * (1 - 0.8 * w_[:, None]) + hair_lo / SG_pre * nz_[:, None] * 0.8 * w_[:, None]
            q_['attributes']['COLOR_0'] = g.add(np.clip(Cn, 0, 1).astype(np.float32))

# 6. skin: one lift for head, neck, body and hands toward his daylight photos (face and body keep matching)
SG = np.array([float(v) for v in env('SKIN_GAIN', '1.3,1.32,1.3').split(',')])
for nm in ('head__v7_ears13_talk', 'body__kid', 'body__kidhead', 'hands__base', 'body__neck_smooth'):
    try: ps_ = prims(nm)
    except StopIteration: continue
    for q in ps_:
        wm = np.array([float(v) for v in env('BODY_WARM', '1,1,1').split(',')]) if nm in ('body__kid', 'body__kidhead', 'body__neck_smooth') else 1   # round 9: body a touch less grey-mauve than the face
        if 'COLOR_0' in q['attributes']: q['attributes']['COLOR_0'] = g.add(np.clip(g.get(q['attributes']['COLOR_0'])[:, :3] * SG * wm, 0, 1).astype(np.float32))

# 6b. round 12 (reviewers r9-r11: head too big for the body, neck long): the head shrinks a little toward the neck and sits
# lower. One smooth field of position moves every mesh the same way, so the jaw, nape, collar and hair joins stay closed.
def head_fit(s, drop, y0, y1, pz):
    def field(P):
        x, y = np.abs(P[:, 0]), P[:, 1]
        wx = sstep(0.12, 0.075, x); w = sstep(y0, y1, y) * (wx + (1 - wx) * sstep(y1, y1 + 0.03, y))
        k = 1 - w * (1 - s); piv = np.array([0, y1, pz])
        Q = piv + (P - piv) * k[:, None]; Q[:, 1] -= w * drop; return Q, k
    n_ = 0
    for m in g.J['meshes']:
        for pr in m['primitives']:
            A = pr['attributes']; P = g.get(A['POSITION']).astype(float); Q, k = field(P)
            if np.all(k == 1): continue
            A['POSITION'] = g.add(Q.astype(np.float32)); n_ += 1
            if 'targets' in pr:
                pr['targets'] = [{'POSITION': g.add((g.raw(tt['POSITION']).astype(float) * k[:, None]).astype(np.float32), sparse=True)} for tt in pr['targets']]
    print('head fit: scale %.3f, drop %.3f m (%d primitives)' % (s, drop, n_))
if env('HEAD_FIT', '1') == '1':
    head_fit(float(env('HEAD_S', '0.95')), float(env('HEAD_DROP', '0.010')), float(env('HEAD_Y0', '1.245')), float(env('HEAD_Y1', '1.305')), float(env('HEAD_PZ', '-0.02')))

# 7. the Idle pose (arms at his sides) becomes the rest pose: reviewers and the viewer's still shots see him standing
# naturally, not in the A-pose the rig was built in. Every move sets the bones absolutely, so the moves are unchanged.
def bake_pose(clip, t):
    J = g.J; N = len(J['nodes'])
    def q2m(q):
        x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    TRS = [{'translation': np.array(n.get('translation', [0, 0, 0]), float), 'rotation': np.array(n.get('rotation', [0, 0, 0, 1]), float), 'scale': np.array(n.get('scale', [1, 1, 1]), float)} for n in J['nodes']]
    an = next(a for a in J['animations'] if a['name'] == clip)
    for ch in an['channels']:
        pth = ch['target']['path']
        if pth not in ('translation', 'rotation', 'scale'): continue
        smp = an['samplers'][ch['sampler']]; T = g.get(smp['input']).ravel(); V = g.get(smp['output']).astype(float)
        k = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 1)); k2 = min(k + 1, len(T) - 1)
        f = 0 if smp.get('interpolation') == 'STEP' or k2 == k else float(np.clip((t - T[k]) / (T[k2] - T[k]), 0, 1))
        a_, b_ = V[k], V[k2]
        if pth == 'rotation':
            if np.dot(a_, b_) < 0: b_ = -b_
            v = a_ * (1 - f) + b_ * f; v /= np.linalg.norm(v)
        else: v = a_ * (1 - f) + b_ * f
        TRS[ch['target']['node']][pth] = v
    def local(i):
        n = J['nodes'][i]
        if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
        M = np.eye(4); M[:3, :3] = q2m(TRS[i]['rotation']) * TRS[i]['scale']; M[:3, 3] = TRS[i]['translation']; return M
    par = {c: i for i, n in enumerate(J['nodes']) for c in n.get('children', [])}
    Wc = {}
    def world(i):
        if i not in Wc: Wc[i] = (world(par[i]) if i in par else np.eye(4)) @ local(i)
        return Wc[i]
    sk = J['skins'][0]; joints = sk['joints']; IBM = g.get(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    S = np.array([world(j) @ IBM[k] for k, j in enumerate(joints)])
    done = set()
    for n in J['nodes']:
        if 'mesh' not in n or n.get('skin') != 0 or n['mesh'] in done: continue
        done.add(n['mesh'])
        for pr in J['meshes'][n['mesh']]['primitives']:
            A = pr['attributes']; P = g.get(A['POSITION']).astype(float); Jt = g.raw(A['JOINTS_0']).astype(int); Wt = g.get(A['WEIGHTS_0']).astype(float)
            Wt = Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-9)
            M = np.einsum('vk,vkij->vij', Wt, S[Jt])
            A['POSITION'] = g.add((np.einsum('vij,vj->vi', M[:, :3, :3], P) + M[:, :3, 3]).astype(np.float32))
            if 'NORMAL' in A:
                Nn = np.einsum('vij,vj->vi', M[:, :3, :3], g.get(A['NORMAL']).astype(float)); A['NORMAL'] = g.add((Nn / np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)).astype(np.float32))
            if 'targets' in pr:
                pr['targets'] = [{'POSITION': g.add(np.einsum('vij,vj->vi', M[:, :3, :3], g.raw(tt['POSITION']).astype(float)).astype(np.float32), sparse=True)} for tt in pr['targets']]
    newI = np.array([np.linalg.inv(world(j)) for j in joints]).transpose(0, 2, 1).reshape(-1, 16).astype(np.float32)
    sk['inverseBindMatrices'] = g.add(newI)
    for j in set(joints) | {p_ for j in joints for p_ in [par.get(j)] if p_ is not None}:
        n = J['nodes'][j]
        if 'matrix' in n: continue
        n['translation'] = TRS[j]['translation'].tolist(); n['rotation'] = TRS[j]['rotation'].tolist(); n['scale'] = TRS[j]['scale'].tolist()
    print('rest pose = %s at %.2f s (%d skinned meshes)' % (clip, t, len(done)))
if env('BAKE_POSE', 'idle') != 'none': bake_pose(env('BAKE_POSE', 'idle'), float(env('BAKE_T', '0.5')))

g.write(out + '.raw.glb') if env('KEEP_RAW', '0') == '1' else None
g.write(out)
if env('MESHOPT', '1') == '1':
    subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'meshopt_views.mjs'), out, out], check=True)
print('wrote', out, os.path.getsize(out) // 1024, 'KB')
