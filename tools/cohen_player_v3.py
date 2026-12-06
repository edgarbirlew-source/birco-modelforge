"""Cohen v3 basketball player (issue #663, round 7: Edgar 2026-12-06 chose "New clean body and rework hair").
Input: the clean MakeHuman CC0 kid build with his approved v7 head (COHEN_V3=1 MESHOPT=0 tools/build_cohen_talk.py ->
cohen_talk_v3.glb, unpacked). This step dresses him as a basketball player and finishes the head:
  - clean CC0 ears (tools/kid_avatar_lib.ear_transplant) in place of his crumpled scanned ears
  - red jersey with white trim, red shorts with white side stripes and hem, white sneakers with laces and a red heel tab
  - his hair lifted to the golden blond of his photos
  - one self-contained GLB (no file outside it), packed with meshopt.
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
            if env('HAIR_EDGE_SMOOTH', '0') == '1':   # one smooth hair line over each ear instead of a ragged colour edge
                th = np.degrees(np.arctan2(np.abs(HP[:, 0]), HP[:, 2] - float(env('HEAD_ZC', '0.0'))))
                new = np.zeros(len(HP), bool); fill = np.zeros(len(HP), bool)
                for r in rep:
                    cy, cz = r['centre_yz']; sd_ = (np.sign(HP[:, 0]) == r['side']) & (np.abs(HP[:, 0]) > 0.04)
                    th_e = np.degrees(np.arctan2(0.075, cz - float(env('HEAD_ZC', '0.0'))))
                    bins = np.arange(40, 181, 2); line = np.full(len(bins), np.nan)
                    for k, b0 in enumerate(bins):
                        m = sd_ & (th >= b0 - 1.5) & (th < b0 + 1.5) & (HP[:, 1] < cy + 0.07)
                        if m.sum() < 20: continue
                        ys = np.arange(HP[m, 1].max(), HP[m, 1].min() - 0.003, -0.003); had = False
                        for y_ in ys:   # walk down until the hair stops being continuous
                            sl = m & (HP[:, 1] <= y_) & (HP[:, 1] > y_ - 0.003)
                            if sl.sum() < 3: continue
                            fr = 1 - skin[sl].mean()
                            if fr > 0.6: had = True
                            elif had and fr < float(env('HAIR_FRAC', '0.45')): line[k] = y_; break
                        if np.isfinite(line[k]) and abs(b0 - th_e) < float(env('EAR_TH_SPAN', '14')):
                            line[k] = max(line[k], cy + float(env('EAR_TOP', '0.022')))   # the hair stops above his ear
                    ok = np.isfinite(line)
                    if ok.sum() < 3: continue
                    lo, hi = np.where(ok)[0][[0, -1]]; li = np.interp(np.arange(len(bins)), np.where(ok)[0], line[ok])
                    for _ in range(int(env('HAIR_EDGE_PASSES', '6'))): li = np.convolve(np.pad(li, 3, mode='edge'), np.ones(7) / 7, 'valid')
                    li[:lo] = -9; li[hi + 1:] = -9
                    lv = np.interp(th, bins, li, left=-9, right=-9)
                    new |= sd_ & (HP[:, 1] < lv); fill |= sd_ & (lv > 0) & (HP[:, 1] >= lv) & skin
                gone = new
                # skin points left inside the hair take the hair colour round them (no bald holes in the hair)
                Wh, dh_ = adj(HF, len(HP)); hairm = ~skin & ~gone; HCn = HC.copy(); HCn[~hairm] = 0; wt = hairm.astype(float)
                for _ in range(40):
                    s_ = (Wh @ HCn) / np.maximum((Wh @ wt)[:, None], 1e-6); have = (Wh @ wt) > 0
                    upd = fill & have; HCn[upd] = s_[upd]; wt = np.where(upd, 1.0, wt)
                HC = np.where(fill[:, None] & (wt[:, None] > 0), HCn, HC); hp['attributes']['COLOR_0'] = g.add(HC.astype(np.float32))
                print('hair: smooth line over the ears;', int(fill.sum()), 'skin points in the hair recoloured')
            keep = ~gone[HF].any(1)
            print('hair', pi, 'ear-zone triangles removed', int((~keep).sum()), 'of', len(HF))
            hp['indices'] = g.add(HF[keep].reshape(-1).astype(np.uint32))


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
for nm, lv in zip(('top__tank', 'bottoms__shorts'), env('CLOTH_SUBDIV', '2,1').split(',')): subdivide(nm, int(lv))   # (under 500k triangles in all)
RED = lin([int(v) for v in env('JERSEY', '140,22,32').split(',')]); WHITE = lin([236, 236, 232]); TRIM = float(env('TRIM_W', '0.011'))

# 2. jersey: red with white trim round the neck and arm holes (the tank's own shading kept)
pr = g.prim('top__tank'); P, F = geo(pr); C0 = g.get(pr['attributes']['COLOR_0'])
shade = np.clip(C0.mean(1) / np.median(C0.mean(1)), 0.8, 1.12)[:, None]
bd = loops(F); top_b = bd[P[bd, 1] > 1.0]
dtrim = cKDTree(P[top_b]).query(P)[0]
t = sstep(TRIM, TRIM - 0.002, dtrim)[:, None]
C = (RED * (1 - t) + WHITE * t) * shade
setc('top__tank', soften(C, F, dtrim < TRIM + 0.004))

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
t = np.maximum(sstep(TRIM + 0.003, TRIM, dh), stripe)[:, None]
C = (RED * (1 - t) + WHITE * t) * shade
waist = P[:, 1] > P[:, 1].max() - 0.03; C[waist] *= 0.8
setc('bottoms__shorts', soften(C, F, (dh < TRIM + 0.006) | (stripe > 0.02) | (np.abs(P[:, 1] - (P[:, 1].max() - 0.03)) < 0.006)))

# 4. sneakers: white leather upper, grey lace panel, red heel tab, dark collar lining; light sole
mats = g.J['materials']
pr = g.prim('shoes__photo_1'); P, F = geo(pr); C = np.tile(lin([232, 232, 228]), (len(P), 1))
for sd in (1, -1):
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
pr['attributes']['COLOR_0'] = g.add(soften(C, F, np.ones(len(P), bool), 1).astype(np.float32))
mats[pr['material']]['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1]; mats[pr['material']]['pbrMetallicRoughness']['roughnessFactor'] = 0.5
ps = g.prim('shoes__photo_2'); mats[ps['material']]['pbrMetallicRoughness']['baseColorFactor'] = [0.80, 0.80, 0.78, 1]
for k_, n_ in ((71, 'White sneakers'), (72, 'Red basketball jersey'), (73, 'Red basketball shorts')):
    if g.J['nodes'][k_].get('extras'): g.J['nodes'][k_]['extras']['mf_label'] = n_

# 5. hair: golden blond (his photos), the strand shading kept
HG = np.array([float(v) for v in env('HAIR_GAIN', '1.9,1.75,1.25').split(',')])
for hp in prims('hair__own'):
    Hc = g.get(hp['attributes']['COLOR_0']); Hn = Hc * HG; Hn = Hn / (1 + 0.35 * np.maximum(Hn.max(1, keepdims=True) - 0.6, 0))
    # skin-painted points of the hair layer (fringe edge, round the ears) take the skin lift, not the hair one
    gr = Hc[:, 1] / np.maximum(Hc[:, 0], 1e-4); hw = sstep(0.55, 0.61, gr)[:, None]
    Hn = Hn * hw + Hc * np.array([float(v) for v in env('SKIN_GAIN', '1.3,1.32,1.3').split(',')]) * (1 - hw)
    hp['attributes']['COLOR_0'] = g.add(np.clip(Hn, 0, 1).astype(np.float32))

mats[prims('hair__own')[0]['material']]['doubleSided'] = True   # the inside of the fringe shows hair, not a see-through gap

# 6. skin: one lift for head, neck, body and hands toward his daylight photos (face and body keep matching)
SG = np.array([float(v) for v in env('SKIN_GAIN', '1.3,1.32,1.3').split(',')])
for nm in ('head__v7_ears13_talk', 'body__kid', 'body__kidhead', 'hands__base', 'body__neck_smooth'):
    try: ps_ = prims(nm)
    except StopIteration: continue
    for q in ps_:
        if 'COLOR_0' in q['attributes']: q['attributes']['COLOR_0'] = g.add(np.clip(g.get(q['attributes']['COLOR_0'])[:, :3] * SG, 0, 1).astype(np.float32))

g.write(out + '.raw.glb') if env('KEEP_RAW', '0') == '1' else None
g.write(out)
if env('MESHOPT', '1') == '1':
    subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'meshopt_views.mjs'), out, out], check=True)
print('wrote', out, os.path.getsize(out) // 1024, 'KB')
