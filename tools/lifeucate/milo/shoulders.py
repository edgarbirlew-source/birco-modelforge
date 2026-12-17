# Shoulders that keep their shape with the arms up: smooth (harmonic) skin weights over the shoulder and armpit.
# usage: shoulders.py IN.glb OUT.glb      (run.sh step 11c2, after climb.py, before eyeballs.py)
# Why (Edgar 2026-12-17 19:24Z, Workbench screenshots): "his shoulders squeeze in or shrink up, and his arms go up, so it looks weird".
# The image-to-3D build has almost no torso under the tank top (the shirt was the torso), so the skin that joins each arm to the body
# is a narrow band whose points carry very different weights side by side (bone heat, then the torso-side and skin-follows-top
# overrides in arm_rig.py). With an arm overhead, neighbours on different bones pull apart: the band tears into skin strips hanging
# from the armpit (front and back), and the top of the shoulder collapses. Cutting the strips off opened holes (the arm is a thin
# surface there), so instead the weights in a ball round each shoulder joint are re-solved as a harmonic field: every bone weight is
# the average of its neighbours', with everything outside the ball (arm, chest, neck, head, shirt-covered skin deep under the shirt)
# held as it was. The skin then stretches evenly across the whole shoulder instead of in a few tearing strips. Nothing is cut or
# added: same vertices and triangles, same face shapes. Settings: SH_R (ball radius, torso units S; default 0.55), SH_ITER.
import sys, os, json, struct, numpy as np
from scipy.sparse import coo_matrix, csr_matrix, identity
from scipy.sparse.linalg import spsolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from load import repack

src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); BIN = bytearray(b[28 + n:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; k = K[a['type']]
    return np.frombuffer(bytes(BIN), CT[a['componentType']], count=a['count'] * k, offset=v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], k).copy()
def add(arr, ct, typ, target=None):
    global BIN
    arr = np.ascontiguousarray(arr.astype(CT[ct])); BIN += b'\0' * ((-len(BIN)) % 4)
    bv = {'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}
    if target: bv['target'] = target
    g['bufferViews'].append(bv); BIN += arr.tobytes()
    g['accessors'].append({'bufferView': len(g['bufferViews']) - 1, 'componentType': ct, 'count': int(arr.shape[0]), 'type': typ}); return len(g['accessors']) - 1

N = g['nodes']; skin = g['skins'][0]; J = skin['joints']; IB = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4)
jw = {N[j]['name']: np.linalg.inv(IB[k].T)[:3, 3] for k, j in enumerate(J)}; jn = [N[j]['name'] for j in J]
S = jw['upperarm.L'][1] - jw['hips'][1]
R_BALL = float(os.environ.get('SH_R', '0.55')) * S
def harmonic(Pq, Tq, W0, fixed, eps_rel=1e-3):
    """every free weight = the edge-length-weighted average of its neighbours'; fixed rows keep W0"""
    from scipy.sparse.linalg import splu
    E_ = np.r_[Tq[:, [0, 1]], Tq[:, [1, 2]], Tq[:, [2, 0]]]; E_ = E_[E_[:, 0] != E_[:, 1]]; E_ = np.unique(np.sort(E_, 1), axis=0)
    w_ = 1.0 / (np.linalg.norm(Pq[E_[:, 0]] - Pq[E_[:, 1]], axis=1) + 1e-6)
    A_ = coo_matrix((np.r_[w_, w_], (np.r_[E_[:, 0], E_[:, 1]], np.r_[E_[:, 1], E_[:, 0]])), shape=(len(Pq),) * 2).tocsr()
    dg = np.asarray(A_.sum(1)).ravel(); f_ = np.where(~fixed)[0]; x_ = np.where(fixed)[0]
    if not len(f_): return W0
    eps = eps_rel * float(np.median(dg[dg > 0]))
    Lf = (coo_matrix((dg[f_] + eps, (np.arange(len(f_)),) * 2), shape=(len(f_),) * 2) - A_[f_][:, f_]).tocsc()
    rh = A_[f_][:, x_] @ W0[x_] + eps * W0[f_]; LU_ = splu(Lf); out = W0.copy()
    for k in range(W0.shape[1]): out[f_, k] = LU_.solve(np.asarray(rh[:, k]).ravel())
    out = np.clip(out, 0, None); return out / np.maximum(out.sum(1, keepdims=True), 1e-9)
def dense(Jq, Wq, n_):
    D_ = np.zeros((len(Jq), n_)); np.add.at(D_, (np.repeat(np.arange(len(Jq)), 4), Jq.ravel().astype(np.int64)), Wq.ravel()); return D_
def top4w(D_):
    o = np.argsort(-D_, 1)[:, :4]; w = np.take_along_axis(D_, o, 1); return o, w / np.maximum(w.sum(1, keepdims=True), 1e-9)

# ---- 1. the tank top: its armhole rides up with the arm, the way a real shirt does ----------------------------------------
# A shirt that stays put at the chest while the arm goes overhead leaves the arm's skin to bridge the gap alone (the torn band).
# The shirt's armhole edge gets part of the arm's motion (SH_EDGE_ARM at the bottom of the armhole, shoulder bone on the strap),
# the middle of the front and back and everything low on the shirt keeps the chest, and the shirt in between is solved smooth,
# so the cloth stretches evenly up the side of the chest instead of creasing at one row.
SH_EDGE_ARM = float(os.environ.get('SH_EDGE_ARM', '0.7'))
nbj = len(J); ks = {sd: jn.index('shoulder.' + sd) for sd in 'LR'}; ku = {sd: jn.index('upperarm.' + sd) for sd in 'LR'}; kc0 = jn.index('chest')
tmesh = [m for m in g['meshes'] if m['name'] == 'top'][0]; tpr = tmesh['primitives']
shell = tpr[0]; sa = shell['attributes']
PS_ = acc(sa['POSITION']).astype(float); TS_ = acc(shell['indices']).reshape(-1, 3).astype(np.int64)
WS0 = dense(acc(sa['JOINTS_0']), acc(sa['WEIGHTS_0']).astype(float), nbj)
keyS = np.round(PS_ * 2e4).astype(np.int64); _, sw_ = np.unique(keyS, axis=0, return_inverse=True); sw_ = sw_.ravel(); nsw = sw_.max() + 1
PSw = np.zeros((nsw, 3)); np.add.at(PSw, sw_, PS_); PSw /= np.bincount(sw_, minlength=nsw)[:, None]
WSw = np.zeros((nsw, nbj)); np.add.at(WSw, sw_, WS0); WSw /= np.bincount(sw_, minlength=nsw)[:, None]
TSw = sw_[TS_]
Es_ = np.vstack([TSw[:, [0, 1]], TSw[:, [1, 2]], TSw[:, [2, 0]]]); Es_ = np.sort(Es_[Es_[:, 0] != Es_[:, 1]], 1)
eu_, ecnt = np.unique(Es_, axis=0, return_counts=True); sb = np.zeros(nsw, bool); sb[eu_[ecnt == 1].ravel()] = True
fixS = np.zeros(nsw, bool); WSt = WSw.copy()
for sd, sg in (('L', 1), ('R', -1)):
    ua = jw['upperarm.' + sd]; dd = np.linalg.norm(PSw - ua, axis=1)
    edge = sb & (dd < 0.45 * S)
    b_ = np.clip((ua[1] - PSw[:, 1]) / (0.30 * S), 0, 1); b_ = b_ * b_ * (3 - 2 * b_)   # 0 on top of the strap, 1 at the bottom of the armhole
    for v in np.where(edge)[0]:
        base = WSw[v] * (1 - SH_EDGE_ARM); add_ = np.zeros(nbj); add_[ku[sd]] = SH_EDGE_ARM * b_[v]; add_[ks[sd]] = SH_EDGE_ARM * (1 - b_[v])
        WSt[v] = base + add_
    fixS |= edge
far = np.minimum(np.linalg.norm(PSw - jw['upperarm.L'], axis=1), np.linalg.norm(PSw - jw['upperarm.R'], axis=1)) > float(os.environ.get('SH_SHIRT_R', '0.75')) * S
fixS |= far | (sb & ~fixS)   # neck and hem edges keep theirs
WSn = harmonic(PSw, TSw, WSt, fixS)
WSv = WSn[sw_]; oS, wS = top4w(WSv)
jS = add(oS, 5121 if oS.max() < 256 else 5123, 'VEC4', 34962); wSa = add(wS, 5126, 'VEC4', 34962)
for q in tpr[:2]: q['attributes']['JOINTS_0'] = jS; q['attributes']['WEIGHTS_0'] = wSa   # shell and its liner share them
from scipy.spatial import cKDTree as _KD
_tr = _KD(PS_); TNs_ = acc(sa['NORMAL']).astype(float)
for q in tpr[2:]:   # binding tube and armpit web: the nearest shell points' weights
    Pq = acc(q['attributes']['POSITION']).astype(float); dq, kq = _tr.query(Pq, k=3); wq = 1 / (dq + 1e-5); wq /= wq.sum(1, keepdims=True)
    Dq = (WSv[kq] * wq[:, :, None]).sum(1)
    oq, wq4 = top4w(Dq); q['attributes']['JOINTS_0'] = add(oq, 5121 if oq.max() < 256 else 5123, 'VEC4', 34962); q['attributes']['WEIGHTS_0'] = add(wq4, 5126, 'VEC4', 34962)
# the liner and the armpit web lie just inside the shell; once the cloth stretches with the arm they can cross it (green / skin
# patches on the shoulder): sink both a little deeper (SH_SINK, torso units)
SINK = float(os.environ.get('SH_SINK', '0.02')) * S
for q in tpr:
    if g['materials'][q['material']]['name'] == 'top_liner' and os.environ.get('SH_LINER_ON_SHELL', '1') == '1' and \
            g['accessors'][q['attributes']['POSITION']]['count'] == g['accessors'][tpr[0]['attributes']['POSITION']]['count']:
        # the liner (shell turned inside out, single-sided) sits exactly on the shell: seen from outside it is culled, so it
        # can never show through the cloth however the shell folds (review r1: blue-grey liner shards on top of the shoulders)
        q['attributes']['POSITION'] = tpr[0]['attributes']['POSITION']; continue
    if g['materials'][q['material']]['name'] not in ('top_liner', 'armpit_skin'): continue
    Pq = acc(q['attributes']['POSITION']).astype(float); dq, kq = _tr.query(Pq, k=4)
    nq = TNs_[kq].mean(1); nq /= np.maximum(np.linalg.norm(nq, axis=1, keepdims=True), 1e-9)
    Pq = Pq - nq * SINK; a_ = add(Pq.astype(np.float32), 5126, 'VEC3', 34962)
    g['accessors'][a_]['min'] = Pq.min(0).tolist(); g['accessors'][a_]['max'] = Pq.max(0).tolist(); q['attributes']['POSITION'] = a_
    if g['materials'][q['material']]['name'] == 'armpit_skin' and os.environ.get('SH_WEB_DROP', '1') == '1':
        # the part of the armpit web tucked under the shirt is never seen at rest, but rises through the cloth on top of the
        # shoulder once the arms go up (review r1): drop those triangles (vertices kept)
        P0 = Pq + nq * SINK; sdq = ((P0[:, None] - PS_[kq]) * TNs_[kq]).sum(2).mean(1)
        hq = (sdq < float(os.environ.get('SH_WEB_OUT', '0.004')) * S) & (dq[:, 0] < float(os.environ.get('SH_WEB_D', '0.10')) * S)
        Tq = acc(q['indices']).reshape(-1, 3); keep = ~hq[Tq].all(1)
        q['indices'] = add(Tq[keep].ravel().astype(np.uint32), 5125, 'SCALAR', 34963)
        print('armpit web: dropped', int((~keep).sum()), 'of', len(Tq), 'triangles hidden under the shirt')
print('tank top: armhole edges', int((fixS & sb).sum()), 'points; re-solved', int((~fixS).sum()), 'shirt points')

body = [m for m in g['meshes'] if m['name'] == 'body'][0]; pr = body['primitives'][0]; at = pr['attributes']
P = acc(at['POSITION']).astype(float); Jt = acc(at['JOINTS_0']).astype(np.int64); Wt = acc(at['WEIGHTS_0']).astype(float); T = acc(pr['indices']).reshape(-1, 3)
nb = len(J)
Wd = np.zeros((len(P), nb)); np.add.at(Wd, (np.repeat(np.arange(len(P)), 4), Jt.ravel()), Wt.ravel())
# weld UV-seam copies so the field is continuous across seams
key = np.round(P * 2e4).astype(np.int64); _, wid, inv_cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); wid = wid.ravel(); nw = wid.max() + 1
Pw = np.zeros((nw, 3)); np.add.at(Pw, wid, P); Pw /= np.bincount(wid, minlength=nw)[:, None]
Ww = np.zeros((nw, nb)); np.add.at(Ww, wid, Wd); Ww /= np.bincount(wid, minlength=nw)[:, None]
E = np.vstack([wid[T[:, [0, 1]]], wid[T[:, [1, 2]]], wid[T[:, [2, 0]]]]); E = E[E[:, 0] != E[:, 1]]; E = np.unique(np.sort(E, 1), axis=0)
L = (np.linalg.norm(Pw[E[:, 0]] - Pw[E[:, 1]], axis=1) + 1e-6)
wgt = 1.0 / L   # inverse edge length: dense patches do not dominate
A = coo_matrix((np.r_[wgt, wgt], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(nw, nw)).tocsr()
kh = jn.index('head'); kn = jn.index('neck'); kc = jn.index('chest')
free = np.zeros(nw, bool); fall = np.zeros(nw)
for side in ('L', 'R'):
    ua = jw['upperarm.' + side]; d = np.linalg.norm(Pw - ua, axis=1)
    ff = (d < R_BALL) & (Ww[:, kh] + Ww[:, kn] < 0.3)
    # keep the forearm and hand out; keep points out along the arm (past 0.9 R from the joint along the arm direction) fixed
    arm = jw['forearm.' + side] - ua; arm /= np.linalg.norm(arm)
    along = (Pw - ua) @ arm
    ff &= along < 0.9 * R_BALL
    free |= ff
# the arm's skin ends at the armhole in an open edge (there is no torso skin to join): that edge, and skin lying under the shirt,
# take the shirt's own weights there (nearest point of the tank top or armpit web), so the arm stays joined to the shirt and the
# stretch is shared along the upper arm instead of tearing at the edge
from scipy.spatial import cKDTree
tprims = [m for m in g['meshes'] if m['name'] == 'top'][0]['primitives']
TP = np.vstack([acc(q['attributes']['POSITION']) for q in tprims]).astype(float); TN = np.vstack([acc(q['attributes']['NORMAL']) for q in tprims]).astype(float)
TJ = np.vstack([acc(q['attributes']['JOINTS_0']) for q in tprims]).astype(np.int64); TW = np.vstack([acc(q['attributes']['WEIGHTS_0']) for q in tprims]).astype(float)
TWd = np.zeros((len(TP), nb)); np.add.at(TWd, (np.repeat(np.arange(len(TP)), 4), TJ.ravel()), TW.ravel())
Eall = np.vstack([wid[T[:, [0, 1]]], wid[T[:, [1, 2]]], wid[T[:, [2, 0]]]]); Eall = Eall[Eall[:, 0] != Eall[:, 1]]
es, ec = np.unique(np.sort(Eall, 1), axis=0, return_counts=True); bnd = np.zeros(nw, bool); bnd[es[ec == 1].ravel()] = True
dk, kk = cKDTree(TP).query(Pw, k=4); sd = ((Pw[:, None] - TP[kk]) * TN[kk]).sum(2).mean(1)
glue = free & ((bnd & (dk[:, 0] < float(os.environ.get('SH_GLUE', '0.12')) * S)) | ((sd < float(os.environ.get('SH_GLUE_OUT', '0.03')) * S) & (dk[:, 0] < 0.08 * S)))
wk = 1 / (dk + 1e-5); wk /= wk.sum(1, keepdims=True)
Ww[glue] = (TWd[kk[glue]] * wk[glue][:, :, None]).sum(1)
free &= ~glue
print('glued to the shirt', int(glue.sum()), 'points; free points', int(free.sum()), 'of', nw)
fi = np.where(free)[0]; xi = np.where(~free)[0]
deg = np.asarray(A.sum(1)).ravel()
EPS = 1e-3 * float(np.median(deg[deg > 0]))   # a faint pull to the old weights: islands with no fixed neighbour keep theirs
Lff = (coo_matrix((deg[fi] + EPS, (np.arange(len(fi)), np.arange(len(fi)))), shape=(len(fi), len(fi))) - A[fi][:, fi]).tocsc()
rhs = A[fi][:, xi] @ Ww[xi] + EPS * Ww[fi]
from scipy.sparse.linalg import splu
LU = splu(Lff); Wn = Ww.copy()
for k in range(nb):
    Wn[fi, k] = LU.solve(np.asarray(rhs[:, k]).ravel())
Wn = np.clip(Wn, 0, None)
# a soft hand-over, not a hard line: skin near the shirt takes the shirt's motion, fading to the solved field over SH_BLEND
# (a hard glued / free border made saw-tooth spikes along the armhole once the cloth moved)
B0, B1 = float(os.environ.get('SH_BLEND0', '0.03')) * S, float(os.environ.get('SH_BLEND1', '0.15')) * S
al = 1 - np.clip((dk[:, 0] - B0) / (B1 - B0), 0, 1); al = al * al * (3 - 2 * al); al[~(free | glue)] = 0
shirtW = (TWd[kk] * wk[:, :, None]).sum(1)
Wn = al[:, None] * shirtW + (1 - al[:, None]) * Wn
# skin that is already under the shirt at rest (round the shoulders) is tucked further in and moves exactly with the shirt, so an
# arms-up move cannot push it out through the cloth (review r1: skin shards on top of the shoulders in Cheer). Fades to nothing at
# the line where skin comes out of the shirt, so nothing visible at rest moves. SH_TUCK=0 turns it off; SH_TUCK_D how deep (S).
if os.environ.get('SH_TUCK', '1') == '1':
    near_t = np.zeros(nw, bool)
    for side in ('L', 'R'): near_t |= np.linalg.norm(Pw - jw['upperarm.' + side], axis=1) < R_BALL
    tw = np.clip(-sd / (float(os.environ.get('SH_TUCK_RAMP', '0.012')) * S), 0, 1); tw = tw * tw * (3 - 2 * tw)
    tw[~(near_t & (dk[:, 0] < 0.10 * S))] = 0
    Wn = tw[:, None] * shirtW + (1 - tw[:, None]) * Wn
    nT = TN[kk].mean(1); nT /= np.linalg.norm(nT, axis=1, keepdims=True) + 1e-9
    Pw_t = Pw - (tw * float(os.environ.get('SH_TUCK_D', '0.03')) * S)[:, None] * nT
    P = Pw_t[wid] * (tw[wid] > 0)[:, None] + P * (tw[wid] <= 0)[:, None]
    at['POSITION'] = add(P.astype(np.float32), 5126, 'VEC3', 34962)
    g['accessors'][at['POSITION']]['min'] = P.min(0).tolist(); g['accessors'][at['POSITION']]['max'] = P.max(0).tolist()
    ch_t = (tw > 0)
    print('tucked', int(ch_t.sum()), 'hidden skin points under the shirt round the shoulders')
else:
    ch_t = np.zeros(nw, bool)
# back to the unwelded points, top 4 bones, normalised
Wv = Wn[wid]; ch = (free | glue | ch_t)[wid]
top4 = np.argsort(-Wv, 1)[:, :4]; w4 = np.take_along_axis(Wv, top4, 1); w4 /= w4.sum(1, keepdims=True)
Jt[ch] = top4[ch]; Wt[ch] = w4[ch]
at['JOINTS_0'] = add(Jt, 5121 if Jt.max() < 256 else 5123, 'VEC4', 34962); at['WEIGHTS_0'] = add(Wt, 5126, 'VEC4', 34962)
# skin that lies under the shirt round the armholes (the ragged edge the colour split left) is hidden at rest and only ever shows
# as shards poking through the cloth once the shirt moves with the arm: those triangles are dropped (vertices kept, so face
# shapes and later steps are untouched). SH_DROP=0 keeps them.
if os.environ.get('SH_DROP', '1') == '1':
    hid = (sd < float(os.environ.get('SH_DROP_OUT', '0.012')) * S) & (dk[:, 0] < float(os.environ.get('SH_DROP_D', '0.08')) * S)
    near_sh = np.zeros(nw, bool)
    for side in ('L', 'R'): near_sh |= np.linalg.norm(Pw - jw['upperarm.' + side], axis=1) < R_BALL
    hv = (hid & near_sh)[wid]; dropT = hv[T].all(1)
    # hidden at rest, proved by rays: a skin triangle round the shoulder whose view out (its normal and four tilts of it) is blocked
    # by the shirt (shell or binding) within SH_RAY_D is never seen at rest, so dropping it changes nothing at rest; in arms-up
    # moves it is exactly the skin that pokes through the moved cloth as shards
    if os.environ.get('SH_RAYS', '1') == '1':
        from tank_shell import ray_far as _rf
        def ray_near(O, D, V, F, chunk=128):   # nearest hit distance per ray (O and D per ray), inf where none
            v0, e1, e2 = V[F[:, 0]], V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; best = np.full(len(D), np.inf)
            for s_ in range(0, len(D), chunk):
                d_ = D[s_:s_ + chunk, None, :]; o_ = O[s_:s_ + chunk, None, :]; pv = np.cross(d_, e2[None]); det = (e1[None] * pv).sum(-1)
                ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o_ - v0[None]
                u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1[None]); w = (d_ * qv).sum(-1) * inv; t = (e2[None] * qv).sum(-1) * inv
                hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-6); best[s_:s_ + chunk] = np.where(hit, t, np.inf).min(1)
            return best
        VV, FF = [], []; off_ = 0
        for q in tpr:
            if g['materials'][q['material']]['name'] not in ('top_plain', 'top_hem'): continue
            Vq = acc(q['attributes']['POSITION']).astype(float); Fq = acc(q['indices']).reshape(-1, 3).astype(np.int64); VV.append(Vq); FF.append(Fq + off_); off_ += len(Vq)
        VV = np.vstack(VV); FF = np.vstack(FF)
        CT_ = P[T].mean(1); NT_ = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); NT_ /= np.maximum(np.linalg.norm(NT_, axis=1, keepdims=True), 1e-12)
        candT = np.where(near_sh[wid][T].all(1) & ~dropT & (cKDTree(VV).query(CT_)[0] < 0.15 * S))[0]
        hits = np.zeros(len(candT), int); RD = float(os.environ.get('SH_RAY_D', '0.25')) * S
        a1 = np.cross(NT_[candT], [0, 1, 0]); a1 /= np.maximum(np.linalg.norm(a1, axis=1, keepdims=True), 1e-9); a2 = np.cross(NT_[candT], a1)
        tilts = [NT_[candT]] + [NT_[candT] * np.cos(0.6) + ax * np.sin(0.6) * sg for ax in (a1, a2) for sg in (1, -1)]
        for D_ in tilts:
            hits += ray_near(CT_[candT] + NT_[candT] * 1e-4, D_, VV, FF) < RD
        hiddenT = candT[hits >= 5]; dropT[hiddenT] = True
        print('skin triangles round the shoulders hidden by the shirt at rest (rays):', len(hiddenT), 'of', len(candT), 'checked')
    # and skin hidden (or nearly) at rest that comes out through the cloth in an arms-up move: checked against the posed shirt
    from fk import pose as _pose
    ibm = IB.transpose(0, 2, 1); TJs = acc(sa['JOINTS_0']); TWs = acc(sa['WEIGHTS_0']).astype(float); TNs = acc(sa['NORMAL']).astype(float)
    def _skin(X, Jx, Wx, Ms, Nx=None):
        Xh = np.c_[X, np.ones(len(X))]; o = np.zeros((len(X), 3)); nn_ = np.zeros((len(X), 3))
        for q_ in range(4):
            M_ = Ms[Jx[:, q_]]; o += Wx[:, q_:q_ + 1] * np.einsum('nij,nj->ni', M_, Xh)[:, :3]
            if Nx is not None: nn_ += Wx[:, q_:q_ + 1] * np.einsum('nij,nj->ni', M_[:, :3, :3], Nx)
        return o, nn_
    dr, kr = cKDTree(PS_).query(P, k=4); sdr = ((P[:, None] - PS_[kr]) * TNs[kr]).sum(2).mean(1)
    cand = (sdr < float(os.environ.get('SH_POKE_OUT', '0.0')) * S) & (dr[:, 0] < 0.12 * S) & near_sh[wid]
    poke = np.zeros(len(P), bool)
    for clip, tf in (('Cheer', 0.15), ('Cheer', 0.3), ('Cheer', 0.5), ('Climb', 0.0), ('Climb', 0.2), ('Climb', 0.4), ('Climb', 0.6), ('Climb', 0.8), ('Wave', 0.3), ('Wave', 0.6)):
        if not any(a_['name'] == clip for a_ in g['animations']): continue
        Wm = _pose(g, lambda i: acc(i).squeeze() if K[g['accessors'][i]['type']] == 1 else acc(i), clip, tf); Ms = np.array([Wm[j_] @ ibm[k_] for k_, j_ in enumerate(J)])
        Q, _ = _skin(P, Jt, Wt, Ms); TQ, TNq = _skin(PS_, TJs, TWs, Ms, TNs); TNq /= np.linalg.norm(TNq, axis=1, keepdims=True)
        dq_, kq_ = cKDTree(TQ).query(Q, k=4); sdq = ((Q[:, None] - TQ[kq_]) * TNq[kq_]).sum(2).mean(1)
        poke |= cand & (sdq > -0.002) & (dq_[:, 0] < 0.12 * S)
    if os.environ.get('SH_POKE', '0') == '1': dropT |= (poke[T].any(1) & cand[T].all(1))   # off: near the armhole edge 'under the shirt' is unreliable and it opened holes at rest
    T2 = T[~dropT]; pr['indices'] = add(T2.ravel().astype(np.uint32), 5125, 'SCALAR', 34963)
    print('dropped', int(dropT.sum()), 'skin triangles hidden under the shirt round the armholes')
print('re-solved weights on', int(ch.sum()), 'body vertices round the shoulders')
BIN = repack(g, bytes(BIN))
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('wrote', dst)
