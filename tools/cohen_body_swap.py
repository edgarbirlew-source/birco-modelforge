"""Cohen v3 (issue #663, Edgar 2026-12-07): his approved v7 head on the owner's body build.
Edgar: "Do the face with ears then the head then the neck then just copy the model I sent ... merge the two together
and you can easily color match the body to the face and scale the body to the neck."
Input 1: cohen_player_v3.py output with the approved head restored (NEW_HAIR=0 HEAD_FIT=0 SKIN_GAIN=1,1,1 ...), unpacked.
Input 2: the owner's rigged body build (one textured mesh, headless, its joints in its 'real size' space).
Steps:
  - the body is scaled so its neck is as wide as his and placed so its neck runs into his (his head is not touched)
  - his skeleton's joints move onto the body's own joints (his moves are rotations, so every move still plays; the
    moves' fixed bone offsets are moved with them); his head keeps its neck and head joints
  - the body mesh: welded and smoothed (Taubin, no shrink), skin weights smoothed (no tearing at the armpits),
    a boy's build (arms, legs and torso slimmed round their bones), speckles out of its texture (median), skin matched
    to his neck colour; its neck above the join is removed and his neck runs down into it
  - his old body, kit, shoes, socks, sweatbands and hands removed
Run: python3 tools/cohen_body_swap.py <player unpacked.glb> <body.glb> <out.glb>"""
import os, sys, io, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from glb_edit import Glb
import scipy.sparse as sp
from PIL import Image, ImageFilter


def env(k, d): return os.environ.get(k, d)
def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
def q2m(q):
    x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


src, bodyf, out = sys.argv[1:4]
g = Glb(src); b = Glb(bodyf)
GN = g.J['nodes']; par = {c: i for i, n in enumerate(GN) for c in n.get('children', [])}


def local(i):
    n = GN[i]
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    M = np.eye(4); M[:3, :3] = q2m(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1])); M[:3, 3] = n.get('translation', [0, 0, 0]); return M
def world(i): return (world(par[i]) if i in par else np.eye(4)) @ local(i)
def depth(j):
    d = 0
    while j in par: j = par[j]; d += 1
    return d


skg = g.J['skins'][0]; gj = skg['joints']; ng = [GN[j]['name'] for j in gj]
Wg = {GN[j]['name']: world(j) for j in gj}
skb = b.J['skins'][0]; Ib = b.get(skb['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
nb = [b.J['nodes'][j]['name'] for j in skb['joints']]; pb = {n: np.linalg.inv(Ib[i])[:3, 3] for i, n in enumerate(nb)}
rs = next((n.get('scale', [1, 1, 1])[0] for n in b.J['nodes'] if n.get('name') == 'mf_real_size'), 1.0)

pr = b.J['meshes'][0]['primitives'][0]; A = pr['attributes']
P = b.get(A['POSITION']).astype(np.float64) * rs; UV = b.get(A['TEXCOORD_0']).astype(np.float64)
JT = b.raw(A['JOINTS_0']).astype(int); WT = b.get(A['WEIGHTS_0']).astype(np.float64); WT /= np.maximum(WT.sum(1, keepdims=True), 1e-9)
F = b.get(pr['indices']).reshape(-1, 3).astype(np.int64)
# the build's auto-rig put the arm joints outside the arms (elbows 9 cm out from the skin): his arm joints are set
# from the mesh itself, on the arm's centre line (shoulder, elbow and wrist heights as fractions of the body height)
Hb = P[:, 1].max()
def arm_c(sd, fy, inner):
    y = fy * Hb; s_ = np.abs(P[:, 1] - y) < 0.006; x = P[s_, 0] * sd
    a = x > (inner * Hb if inner > 0 else x.max() + inner * Hb)
    return np.array([sd * x[a].mean(), y, P[s_][a, 2].mean()])
for sd, side in ((1, 'L'), (-1, 'R')):
    pb['upperarm.' + side] = arm_c(sd, 0.905, -0.053); pb['upperarm.' + side][0] = sd * 0.106 * Hb
    pb['forearm.' + side] = arm_c(sd, 0.758, -0.053)
    pb['hand.' + side] = arm_c(sd, 0.611, 0.1)
    print('arm', side, *(pb[n + side].round(3) for n in ('upperarm.', 'forearm.', 'hand.')))

# 1. scale the body to his neck and place it under his head
kq = g.prim('body__kid'); KP = g.get(kq['attributes']['POSITION']).astype(np.float64); KC = g.get(kq['attributes']['COLOR_0'])[:, :3]
def tex_of(G, prim_):   # a primitive's texture, as an array
    t_ = G.J['materials'][prim_['material']].get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if not t_: return None
    im_ = G.J['images'][G.J['textures'][t_['index']]['source']]; v2 = G.J['bufferViews'][im_['bufferView']]; o2 = v2.get('byteOffset', 0)
    return np.asarray(Image.open(io.BytesIO(G.bufs[v2['buffer']][o2:o2 + v2['byteLength']])).convert('RGB')).astype(np.float64) / 255
KT = tex_of(g, kq)
if KT is not None and 'TEXCOORD_0' in kq['attributes']:   # his neck as shown: texture times vertex colour (unlit)
    KU = g.get(kq['attributes']['TEXCOORD_0']); kh, kw_ = KT.shape[:2]
    KC = lin(KT[np.clip((KU[:, 1] % 1) * (kh - 1), 0, kh - 1).astype(int), np.clip((KU[:, 0] % 1) * (kw_ - 1), 0, kw_ - 1).astype(int)]) * KC

# his neck takes his face's tone (it was a different pink, with a hard line where the head mesh ends), blending into
# the face's own colours at the join; the hair's hard lower edge (nape, sideburns) fades into the skin under it
from scipy.spatial import cKDTree as _KDT
def sst(a, b_, x): t = np.clip((x - a) / (b_ - a), 0, 1); return t * t * (3 - 2 * t)
hq0 = g.prim('head__v7_ears13_talk'); HP0_ = g.get(hq0['attributes']['POSITION']).astype(np.float64); HC0_ = g.get(hq0['attributes']['COLOR_0'])[:, :3].astype(np.float64)
htree = _KDT(HP0_)
def kid_display(q_):
    C_ = g.get(q_['attributes']['COLOR_0']).astype(np.float64); T_ = tex_of(g, q_)
    if T_ is None or 'TEXCOORD_0' not in q_['attributes']: return C_, np.ones((len(C_), 3))
    U_ = g.get(q_['attributes']['TEXCOORD_0']); th, tw = T_.shape[:2]
    return C_, lin(T_[np.clip((U_[:, 1] % 1) * (th - 1), 0, th - 1).astype(int), np.clip((U_[:, 0] % 1) * (tw - 1), 0, tw - 1).astype(int)])
if env('NECK_TONE', '1') == '1':
    sets = []
    for nm_ in ('body__kid', 'body__kidhead'):
        q_ = g.prim(nm_); Pq_ = g.get(q_['attributes']['POSITION']).astype(np.float64); C_, Tl = kid_display(q_)
        d_, ni_ = htree.query(Pq_); sets.append((q_, Pq_, C_, Tl, d_, ni_))
    hb = np.concatenate([s_[4] < 0.02 for s_ in sets]); kd = np.concatenate([s_[2][:, :3] * s_[3] for s_ in sets])
    hn = np.concatenate([HC0_[s_[5]] for s_ in sets])
    Gt = np.median(hn[hb], 0) / np.maximum(np.median(kd[hb], 0), 1e-4); print('neck tone gain', Gt.round(3))
    for q_, Pq_, C_, Tl, d_, ni_ in sets:
        disp = C_[:, :3] * Tl * Gt; wb_ = (1 - sst(0.004, float(env('NECK_BLEND', '0.03')), d_))[:, None]
        disp = disp * (1 - wb_) + HC0_[ni_] * wb_
        C2 = C_.copy(); C2[:, :3] = np.clip(disp / np.maximum(Tl, 1e-3), 0, 1); q_['attributes']['COLOR_0'] = g.add(C2.astype(np.float32))
if env('HAIR_STRIP_DROP', '1') == '1':   # a thin dark strip under the nape (second piece of his hair layer) showed as a line
    _hm = g.J['meshes'][g.J['nodes'][g.node('hair__own')]['mesh']]
    if len(_hm['primitives']) > 1: _hm['primitives'] = _hm['primitives'][:1]; print('hair: stray strip under the nape removed')
if env('HAND_STRAY_DROP', '1') == '1':   # a loose ring of lines beside each wrist (second piece of his hands layer, left from the old sweatbands)
    _hm = g.J['meshes'][g.J['nodes'][g.node('hands__base')]['mesh']]
    if len(_hm['primitives']) > 1: _hm['primitives'] = _hm['primitives'][:1]; print('hands: loose wrist rings removed')
if env('HAIR_EDGE', '1') == '1':
    hr = g.prim('hair__own'); HRP = g.get(hr['attributes']['POSITION']).astype(np.float64); HRC = g.get(hr['attributes']['COLOR_0']).astype(np.float64)
    HRF = g.get(hr['indices']).reshape(-1, 3); Ek = np.sort(np.vstack([HRF[:, [0, 1]], HRF[:, [1, 2]], HRF[:, [2, 0]]]), 1)
    ue, ce = np.unique(Ek, axis=0, return_counts=True); bv = np.unique(ue[ce == 1])
    bv = bv[HRP[bv, 1] < float(env('HAIR_EDGE_Y', '1.41'))]   # the nape and sideburn edge, not the fringe
    if len(bv):
        kc_, kt_ = kid_display(kq); KD_ = kc_[:, :3] * kt_; KPa = g.get(kq['attributes']['POSITION'])
        skin_n = np.median(KD_[(KPa[:, 1] > 1.26) & (KPa[:, 1] < 1.30)], 0)   # his neck skin
        db_, _ = _KDT(HRP[bv]).query(HRP)
        wf_ = (1 - sst(0.0, float(env('HAIR_FADE_W', '0.014')), db_)) * (HRP[:, 1] < float(env('HAIR_EDGE_Y', '1.41')) + 0.01)
        wf_ = wf_ * float(env('HAIR_FADE_MAX', '0.75'))
        HRC[:, :3] = HRC[:, :3] * (1 - wf_[:, None]) + skin_n * wf_[:, None]
        # the scalp paint showing below the hair's edge at the back and sides (dark band) goes to his neck skin
        lum_h = HC0_.mean(1); lum_s = skin_n.mean(); edge_y = np.interp(np.arctan2(HP0_[:, 0], -HP0_[:, 2]), *(lambda a_, y_: (np.sort(a_), y_[np.argsort(a_)]))(np.arctan2(HRP[bv, 0], -HRP[bv, 2]), HRP[bv, 1]))
        below = (HP0_[:, 1] < edge_y + float(env('SCALP_UP', '0.008'))) & (HP0_[:, 2] < 0.03) & (lum_h < lum_s * 0.8)
        wsc = below * (1 - sst(0.0, float(env('SCALP_UP', '0.008')) + 0.004, HP0_[:, 1] - edge_y)) * float(env('SCALP_FADE', '0.85'))
        HC1 = g.get(hq0['attributes']['COLOR_0']).astype(np.float64); HC1[:, :3] = HC1[:, :3] * (1 - wsc[:, None]) + skin_n * wsc[:, None]
        # the head mesh's own lower edge at the back (it ends at the nape) was a dark line: its last few mm take the neck skin
        HF0 = g.get(hq0['indices']).reshape(-1, 3); Eh = np.sort(np.vstack([HF0[:, [0, 1]], HF0[:, [1, 2]], HF0[:, [2, 0]]]), 1)
        uh, chh = np.unique(Eh, axis=0, return_counts=True); hbv = np.unique(uh[chh == 1]); hbv = hbv[(HP0_[hbv, 2] < -0.03) & (HP0_[hbv, 1] < 1.36)]
        if len(hbv):
            dh_, _ = _KDT(HP0_[hbv]).query(HP0_); we_ = (1 - sst(0.0, float(env('NAPE_EDGE_W', '0.007')), dh_)) * (HP0_[:, 2] < -0.03) * (HP0_[:, 1] < 1.37)
            HC1[:, :3] = HC1[:, :3] * (1 - we_[:, None]) + skin_n * we_[:, None]; print('head nape edge recoloured: %d points' % int((we_ > 0.05).sum()))
        hq0['attributes']['COLOR_0'] = g.add(HC1.astype(np.float32)); print('scalp band below the hair recoloured: %d points' % int((wsc > 0.05).sum()))
        # its lower lip (the dark underside showed as a line under the nape) is tucked onto the head
        dhd, hni = htree.query(HRP); wt_ = (1 - sst(0.0, float(env('HAIR_TUCK_W', '0.008')), db_)) * (HRP[:, 1] < float(env('HAIR_EDGE_Y', '1.41')) + 0.01)
        HRP2 = HRP + (HP0_[hni] - HRP) * wt_[:, None] * float(env('HAIR_TUCK', '0.9'))
        hr['attributes']['POSITION'] = g.add(HRP2.astype(np.float32))
        hr['attributes']['COLOR_0'] = g.add(HRC.astype(np.float32)); print('hair edge faded: %d points' % int((wf_ > 0.05).sum()))
kC0, kT0 = kid_display(kq); KC = kC0[:, :3] * kT0
YJ = float(env('JOIN_Y', '1.275')); YF = float(env('JOIN_FRONT', '1.248'))   # where his neck meets the body (below the jaw, above the shoulders)
def neck_at(X, y, xr=0.075):
    s_ = np.abs(X[:, 1] - y) < 0.004; m = s_ & (np.abs(X[:, 0] - np.median(X[s_, 0])) < xr)
    return np.ptp(X[m, 0]), np.ptp(X[m, 2]), X[m].mean(0)
top = P[:, 1].max(); yb = top - float(env('BODY_NECK_DN', '0.02'))
wb, db, cb = neck_at(P, yb); wg, dg, cg = neck_at(KP, YJ)
k = float(env('BODY_SCALE', '0')) or (wg + dg) / (wb + db)
off = cg - cb * k
print('body scale %.3f (neck %.3f x %.3f -> his %.3f x %.3f)' % (k, wb, db, wg, dg))
off[2] += float(env('BODY_FWD', '0.03'))   # his neck leans forward of the body's (measured at the join)
off[1] -= float(env('NECK_LEN', '0.025'))   # the body sits lower and its neck is drawn up to his: a boy's neck shows above the collar
P = P * k + off; pb = {n: p * k + off for n, p in pb.items()}
def sst(a, b_, x): t = np.clip((x - a) / (b_ - a), 0, 1); return t * t * (3 - 2 * t)
yc = YJ - float(env('NECK_LEN', '0.025')) - 0.012
P[:, 1] += float(env('NECK_LEN', '0.025')) * sst(yc - 0.004, yc + 0.02, P[:, 1]) * (np.abs(P[:, 0] - off[0]) < 0.085)

# 2. his joints move onto the body's joints (head and neck stay his)
newpos = {}
for n in ng:
    if n in pb and n not in ('neck', 'head'): newpos[n] = pb[n]
# his own five-finger hands (with finger joints) go on the body's wrists: turned to the body's forearm, sized to its wrist
hq = g.prim('hands__base'); HP0 = g.get(hq['attributes']['POSITION']).astype(np.float64)
def rot_to(a, b_):
    a = a / np.linalg.norm(a); b_ = b_ / np.linalg.norm(b_); v = np.cross(a, b_); c = a @ b_
    K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K_ + K_ @ K_ / (1 + c)
HAND = {}
for sd, side in ((1, 'L'), (-1, 'R')):
    o = Wg['hand.' + side][:3, 3]; e_ = Wg['forearm.' + side][:3, 3]; nh = pb['hand.' + side]; ne = pb['forearm.' + side]
    do = (o - e_) / np.linalg.norm(o - e_); dn = (nh - ne) / np.linalg.norm(nh - ne); R = rot_to(do, dn)
    hs = HP0[:, 0] * sd > 0; h_ = HP0[hs] - o; ax = h_ @ do; cl = -ax.min()   # the hand mesh reaches this far up the forearm
    top = ax < ax.min() + 0.008; rk = np.linalg.norm(h_[top] - np.outer(ax[top], do), axis=1).mean()
    q = P - nh; aq = q @ dn; sl = np.abs(aq + cl) < 0.006; rq = np.linalg.norm(q - np.outer(aq, dn), axis=1)
    rb_ = np.median(rq[sl & (rq < 0.05)]) * (float(env('SLIM_ARM', '0.84')) + 0.05)
    sh = float(env('HAND_SIZE', '0')) or float(np.clip(rb_ / rk, 0.8, 1.25)); HAND[side] = (o, nh, R, sh, dn, cl, hs)
    print('hand', side, 'cuff %.3f, wrist radius %.3f vs %.3f, size %.2f' % (cl, rb_, rk, sh))
for n in ng:   # fingers follow their hand, turned and sized with it
    if n not in newpos and n not in ('neck', 'head'):
        sd_n = n.split('.')[-1] if '.' in n else None
        if sd_n in HAND:
            o, nh, R, sh = HAND[sd_n][:4]; newpos[n] = nh + sh * R @ (Wg[n][:3, 3] - o)
        else: newpos[n] = Wg[n][:3, 3]
for n in ('neck', 'head'): newpos[n] = Wg[n][:3, 3]
told = {}; newW = {}
for j in sorted(gj, key=depth):
    n = GN[j]['name']
    pw = newW[GN[par[j]]['name']] if par.get(j) in gj else world(par[j]) if j in par else np.eye(4)
    t = np.linalg.solve(pw[:3, :3], newpos[n] - pw[:3, 3])
    told[j] = np.array(GN[j].get('translation', [0, 0, 0]), float); GN[j]['translation'] = t.tolist()
    newW[n] = pw @ local(j)
skg['inverseBindMatrices'] = g.add(np.array([np.linalg.inv(newW[n]) for n in ng]).transpose(0, 2, 1).reshape(-1, 16).astype(np.float32))
for an in g.J['animations']:   # the moves set every bone's offset: move those offsets with the joints
    for ch in an['channels']:
        j = ch['target']['node']
        if ch['target']['path'] != 'translation' or j not in told: continue
        smp = an['samplers'][ch['sampler']]; V = g.get(smp['output']).astype(np.float64)
        smp['output'] = g.add((V + (np.array(GN[j]['translation']) - told[j])).astype(np.float32))
print('joints moved onto the body (%d)' % len(newpos))

# welded graph (texture seams split points that sit together)
key = np.round(P / 1e-6).astype(np.int64); _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
Fw = inv[F]; nw = inv.max() + 1
e = np.vstack([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]
Aw = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nw, nw)).tocsr(); Aw.data[:] = 1
dw = np.maximum(np.asarray(Aw.sum(1)).ravel(), 1)
def lap(X): return ((Aw @ X) / dw[:, None] - X) * (np.asarray(Aw.sum(1)).ravel() > 0)[:, None]   # a point with no edges stays put

# 3. skin weights smoothed over the surface (the tank tore away at the armpits in Cheer, Wave, Climb)
Wd = np.zeros((len(P), len(nb)))
for c in range(4): np.add.at(Wd, (np.arange(len(P)), JT[:, c]), WT[:, c])
Ww = np.zeros((nw, len(nb))); np.add.at(Ww, inv, Wd); Ww /= np.maximum(Ww.sum(1, keepdims=True), 1e-9)
Pw0 = P[wid]
# the arms of the photo build touch the torso and hips: every point goes to the nearest limb (arm / the rest) by its
# distance to the bones; points of the torso lose their arm weights and the skin joining an arm to the hips is cut
def segd(X, a, b_):
    d = b_ - a; t = np.clip(((X - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(X - (a + t[:, None] * d), axis=1)
def chain(names, ext=0.0):
    pts = [pb[n] for n in names]
    if ext: pts.append(pts[-1] + (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2]) * ext)
    return np.min([segd(Pw0, pts[i], pts[i + 1]) for i in range(len(pts) - 1)], 0)
d_rest = np.min([chain(['hips', 'spine', 'chest', 'neck']), chain(['thigh.L', 'shin.L', 'foot.L']), chain(['thigh.R', 'shin.R', 'foot.R'])], 0)
cls = np.zeros(nw, int)
for si, side in ((1, 'L'), (2, 'R')):
    da = chain(['upperarm.' + side, 'forearm.' + side, 'hand.' + side], 0.15 * k)
    cls[(da < d_rest * float(env('ARM_CLASS', '1.0'))) & (da < float(env('ARM_R', '0.048')) * k) & ((Pw0[:, 1] < pb['upperarm.' + side][1] - 0.03) | (da < 0.05))] = si   # only points within an arm's thickness of its bone
for si, side in ((1, 'L'), (2, 'R')):
    o = cls != si
    for n in ('upperarm.', 'forearm.', 'hand.'):
        j = nb.index(n + side); moved = Ww[:, j] * o; Ww[:, j] -= moved
        tgt = np.where(Pw0[:, 1] > pb['chest'][1], nb.index('chest'), np.where(Pw0[:, 1] > pb['spine'][1], nb.index('spine'), nb.index('hips')))
        np.add.at(Ww, (np.arange(nw), tgt), moved)
    a = cls == si; arm_j = [nb.index(n + side) for n in ('upperarm.', 'forearm.', 'hand.')]
    lo = a & (Pw0[:, 1] < pb['upperarm.' + side][1] - 0.08)   # below the armpit an arm point follows only its arm
    tot = Ww[lo][:, arm_j].sum(1, keepdims=True)
    Wa = np.zeros_like(Ww[lo]); Wa[:, arm_j] = Ww[lo][:, arm_j] / np.maximum(tot, 1e-9)
    Wa[(tot[:, 0] < 1e-6), nb.index('forearm.' + side)] = 1; Ww[lo] = Wa
# arm weights rebuilt along the arm's own bones (the build's hand weight ran half way up the forearm, so the forearm
# bent in its middle): upper arm, then forearm from the elbow, then hand from the wrist, short blends at both joints
for si, side in ((1, 'L'), (2, 'R')):
    A_, E_, H_w = pb['upperarm.' + side], pb['forearm.' + side], pb['hand.' + side]
    L1 = np.linalg.norm(E_ - A_); L2 = np.linalg.norm(H_w - E_)
    def proj(a, b_):
        d = b_ - a; t = np.clip(((Pw0 - a) @ d) / (d @ d), 0, 1); return t, np.linalg.norm(Pw0 - (a + t[:, None] * d), axis=1)
    t1, d1 = proj(A_, E_); t2, d2 = proj(E_, H_w + (H_w - E_) / L2 * 0.12)
    u = np.where(d1 < d2, t1 * L1, L1 + t2 * (L2 + 0.12))
    m_ = (cls == si) & (u > float(env('ARM_W_FROM', '0.05')))
    be = float(env('ELBOW_BLEND', '0.025')); bw = float(env('WRIST_BLEND', '0.012'))
    wf = sst(L1 - be, L1 + be, u); wh = sst(L1 + L2 - bw, L1 + L2 + bw, u)
    Wn = np.zeros((nw, len(nb)))
    Wn[:, nb.index('upperarm.' + side)] = 1 - wf; Wn[:, nb.index('forearm.' + side)] = wf * (1 - wh); Wn[:, nb.index('hand.' + side)] = wh
    Ww[m_] = Wn[m_]
# the shoulder cap: points round the shoulder joint go from chest to upper arm along the arm (the tank's strap and
# armhole lifted away as a flap when only some of them followed the arm)
for side in ('L', 'R'):
    A_ = pb['upperarm.' + side]; du = pb['forearm.' + side] - A_; du /= np.linalg.norm(du)
    R_ = (np.linalg.norm(Pw0 - A_, axis=1) < float(env('SHOULDER_R', '0.11'))) & ((cls == (1 if side == 'L' else 2)) | (Pw0[:, 1] > A_[1])) & (np.sign(Pw0[:, 0] - off[0]) == np.sign(A_[0] - off[0]))
    u = (Pw0 - A_) @ du; wua = sst(-0.015, 0.07, u)
    Ww[R_] = 0; Ww[R_, nb.index('upperarm.' + side)] = wua[R_]; Ww[R_, nb.index('chest')] = 1 - wua[R_]
# above the elbow the arm and the side of the chest stay joined: the chest points next to the arm take a share of the
# upper arm that fades with distance, so the armpit stretches like skin when the arm lifts instead of opening up
from scipy.spatial import cKDTree as _K3
for si, side in ((1, 'L'), (2, 'R')):
    ap_ = np.where(cls == si)[0]
    if not len(ap_): continue
    tz = np.where((cls == 0) & (Pw0[:, 1] > pb['forearm.' + side][1]) & (np.sign(Pw0[:, 0] - off[0]) == (1 if side == 'L' else -1)))[0]
    dd_, _ = _K3(Pw0[ap_]).query(Pw0[tz]); wa_ = float(env('PIT_SHARE', '0.6')) * (1 - sst(0.0, float(env('PIT_R', '0.05')) * k, dd_))
    ju = nb.index('upperarm.' + side); Ww[tz] *= (1 - wa_)[:, None]; Ww[tz, ju] += wa_
armpit = min(pb['forearm.L'][1], pb['forearm.R'][1]) - float(env('ARMPIT_DN', '0.0'))   # arm and side split only below the elbow
cf = cls[Fw]; bridge = (cf.min(1) != cf.max(1)) & (Pw0[Fw][:, :, 1].max(1) < armpit)
FB = F[bridge]; FBside = cf[bridge].max(1); F = F[~bridge]; Fw = Fw[~bridge]; print('arm/torso bridge triangles split', int(bridge.sum()))
e = np.vstack([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]
Aw = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nw, nw)).tocsr(); Aw.data[:] = 1
dw = np.maximum(np.asarray(Aw.sum(1)).ravel(), 1)
for _ in range(int(env('WEIGHT_SMOOTH', '3'))):
    Ww = Ww + 0.5 * lap(Ww)

# 4. a boy's build: arms, legs and torso slimmed round their bones (blended by the weights: no steps)
child = {'upperarm.L': 'forearm.L', 'forearm.L': 'hand.L', 'upperarm.R': 'forearm.R', 'forearm.R': 'hand.R',
         'thigh.L': 'shin.L', 'shin.L': 'foot.L', 'thigh.R': 'shin.R', 'shin.R': 'foot.R'}
slim = {'upperarm': float(env('SLIM_ARM', '0.84')), 'forearm': float(env('SLIM_ARM', '0.84')) + 0.05, 'thigh': float(env('SLIM_LEG', '0.9')),
        'shin': float(env('SLIM_LEG', '0.9')) + 0.04, 'spine': float(env('SLIM_TORSO', '0.9')), 'chest': float(env('SLIM_TORSO', '0.9')), 'hips': float(env('SLIM_HIPS', '0.95'))}
Pw = P[wid].copy(); D = np.zeros_like(Pw)
for j, n in enumerate(nb):
    f = slim.get(n.split('.')[0])
    if f is None: continue
    a = pb[n]; d = (pb[child[n]] - a) if n in child else np.array([0, 1.0, 0])
    d = d / np.linalg.norm(d); r = Pw - a; r = r - np.outer(r @ d, d)
    if n in ('spine', 'chest', 'hips'): r[:, 2] *= 0.6
    D += Ww[:, j:j + 1] * (-(1 - f) * r)
Pw = Pw + D

# 5. smooth (Taubin: no shrink): lumps and ripples go
for _ in range(int(env('BODY_SMOOTH', '12'))):
    Pw = Pw + 0.5 * lap(Pw); Pw = Pw - 0.53 * lap(Pw)
P = Pw[inv]; Wd = Ww[inv]

# 6. texture: speckles out (median; stronger on the dark cloth), skin matched to his neck
mat = b.J['materials'][pr['material']]; I0 = b.J['images'][b.J['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
v_ = b.J['bufferViews'][I0['bufferView']]; o_ = v_.get('byteOffset', 0)
im0 = Image.open(io.BytesIO(b.bufs[v_['buffer']][o_:o_ + v_['byteLength']])).convert('RGB')
# the atlas gaps between pieces hold other pieces' colours (skin next to the shorts): at a piece's edge they showed as
# white and pale specks. Every pixel no triangle uses takes the colour of the nearest used pixel
from PIL import ImageDraw
from scipy import ndimage
cov = Image.new('L', im0.size, 0); dr = ImageDraw.Draw(cov); Wt, Ht = im0.size
UVp = np.c_[(UV[:, 0] % 1) * Wt, (UV[:, 1] % 1) * Ht]
for f_ in F: dr.polygon([tuple(UVp[i]) for i in f_], fill=255)
cm = ndimage.binary_erosion(np.asarray(cov) > 0, iterations=int(env('TEX_INSET', '2')))
_, (iy, ix) = ndimage.distance_transform_edt(~cm, return_indices=True)
im0 = Image.fromarray(np.asarray(im0)[iy, ix])
T = np.asarray(im0.filter(ImageFilter.MedianFilter(int(env('TEX_MEDIAN', '5'))))).astype(np.float64) / 255
TD = np.asarray(im0.filter(ImageFilter.MedianFilter(int(env('CLOTH_MEDIAN', '9'))))).astype(np.float64) / 255
H_, W_ = T.shape[:2]
def skinlike(c): return (c[..., 0] > c[..., 2] * 1.18 + 0.01) & (c[..., 0] > 0.1) & (c[..., 0] >= c[..., 1])   # by hue: shaded skin counts too
dark = (TD.mean(-1) < 0.38) & ~skinlike(TD); T[dark] = TD[dark]
def sample(uv):
    x = np.clip((uv[:, 0] % 1) * (W_ - 1), 0, W_ - 1).astype(int); y = np.clip((uv[:, 1] % 1) * (H_ - 1), 0, H_ - 1).astype(int); return T[y, x]
Cv = sample(UV); sk_v = skinlike(Cv)
kn = (KP[:, 1] > YF - 0.01) & (KP[:, 1] < YJ) & (np.abs(KP[:, 0] - cg[0]) < 0.06)   # his neck, which already matches his face
ref = np.median(KC[kn], 0)
mine = sk_v & (P[:, 1] > 0.75) & (P[:, 1] < YF - 0.06)   # the body's own skin (arms, chest, shoulders)
gain = ref * np.array([float(v) for v in env('SKIN_MATCH', '1,1,1').split(',')]) / np.maximum(lin(np.median(Cv[mine], 0)), 1e-4); print('skin gain', gain.round(3))
skin_px = skinlike(T); T2 = T.copy(); T2[skin_px] = srgb(lin(T[skin_px]) * gain)
buf = io.BytesIO(); Image.fromarray((np.clip(T2, 0, 1) * 255).astype(np.uint8)).save(buf, 'PNG'); png = buf.getvalue()

# 7. the join: the body's neck is drawn onto his neck surface (rays out from his neck's axis), then the body above the
# join line goes and his neck below it goes; the line runs lower at the front, under the jaw
def yc_of(X): return YJ - 0.006 + (YF - YJ + 0.006) * sst(-0.03, 0.02, X[:, 2])
KF = g.get(kq['indices']).reshape(-1, 3)
kt = KF[(np.abs(KP[KF][:, :, 0] - cg[0]) < 0.13).all(1) & (KP[KF][:, :, 1] > YF - 0.05).all(1) & (KP[KF][:, :, 1] < YJ + 0.03).all(1)]
T0, T1, T2_ = KP[kt[:, 0]], KP[kt[:, 1]], KP[kt[:, 2]]
Pw = P[wid].copy()
band = (Pw[:, 1] > YF - 0.05) & (np.abs(Pw[:, 0] - cg[0]) < 0.1)
idx = np.where(band)[0]; hit = np.full(len(idx), np.inf)
O = Pw[idx].copy(); O[:, 0] = cg[0]; O[:, 2] = cg[2]; Dv = Pw[idx] - O; Dv[:, 1] = 0
Dv /= np.maximum(np.linalg.norm(Dv, axis=1, keepdims=True), 1e-9)
e1 = T1 - T0; e2 = T2_ - T0
for c0 in range(0, len(idx), 256):
    o = O[c0:c0 + 256, None]; d = Dv[c0:c0 + 256, None]
    pv = np.cross(d, e2[None]); det = (e1[None] * pv).sum(-1); inv_ = 1 / np.where(np.abs(det) < 1e-12, 1e-12, det)
    tv = o - T0[None]; u = (tv * pv).sum(-1) * inv_; qv = np.cross(tv, e1[None]); v = (d * qv).sum(-1) * inv_
    t = (e2[None] * qv).sum(-1) * inv_
    ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.005) & (np.abs(det) > 1e-12)
    hit[c0:c0 + 256] = np.where(ok, t, np.inf).min(1)
rb = np.linalg.norm((Pw[idx] - O)[:, [0, 2]], axis=1)
good = np.isfinite(hit) & (np.abs(hit - rb) < float(env('JOIN_REACH', '0.03')))
Dd = np.zeros_like(Pw); Dd[idx[good]] = (O + Dv * np.where(good, hit, 0)[:, None] - Dv * float(env('JOIN_TUCK', '0.0015')))[good] - Pw[idx[good]]
fixed = np.zeros(nw, bool); fixed[idx[good]] = True
for _ in range(20):   # points the rays missed take their neighbours' move (no spikes)
    Dd = np.where(fixed[:, None], Dd, (Aw @ Dd) / dw[:, None])
wj = sst(YF - float(env('JOIN_BLEND', '0.05')), YF - 0.006, Pw[:, 1]) * (np.abs(Pw[:, 0] - cg[0]) < 0.1)
Pw = Pw + Dd * wj[:, None]
nb_ = wj > 0
for _ in range(6): Pw[nb_] = Pw[nb_] + 0.5 * lap(Pw)[nb_]
P = Pw[inv]; print('body neck drawn onto his neck: %d points' % int(good.sum()))
if env('DBG', ''): gi = idx[good]; dd = Dd[gi]; print('neck move by side: front %s back %s left %s right %s' % tuple(dd[mk].mean(0).round(3) for mk in (Pw0[gi, 2] - cg[2] > 0.02, Pw0[gi, 2] - cg[2] < -0.02, Pw0[gi, 0] - cg[0] > 0.02, Pw0[gi, 0] - cg[0] < -0.02)))
yc = yc_of(P); cut = (P[:, 1] > yc + float(env('JOIN_OVER', '0.004'))) & (np.abs(P[:, 0] - cg[0]) < 0.1)
F = F[~cut[F].any(1)]; FB = FB[~cut[FB].any(1)] if len(FB) else FB
kk = KP[:, 1] > yc_of(KP) - float(env('JOIN_UNDER', '0.004'))
kq['indices'] = g.add(KF[kk[KF].all(1)].reshape(-1).astype(np.uint32))
# colour at the join: the body's neck shades into his neck colour (vertex colour over the texture, fading out below)
from scipy.spatial import cKDTree
kz = kk & (KP[:, 1] < YJ + 0.02) & (np.abs(KP[:, 0] - cg[0]) < 0.1)
_, ni = cKDTree(KP[kz]).query(P)
Cb = lin(Cv); Cb[sk_v] *= gain
Cw = np.zeros((nw, 4)); np.add.at(Cw, inv, np.c_[Cb * sk_v[:, None], sk_v])
for _ in range(int(env('JOIN_CSMOOTH', '25'))): Cw = Cw + 0.5 * lap(Cw)   # the shading of the neck skin, without its detail
Cw = Cw[:, :3] / np.maximum(Cw[:, 3:], 1e-6)
Kw = KC[kz][ni][wid]
Rw = np.clip(Kw / np.maximum(Cw, 1e-3), 0.5, 2.5)
wc = sst(YF - float(env('JOIN_COLOUR', '0.07')), YF - 0.012, P[:, 1]) * (np.abs(P[:, 0] - cg[0]) < 0.1) * sk_v
COL = 1 + (Rw[inv] - 1) * wc[:, None]

# paint: the texture is baked onto the points (as his head is painted), each point from its own spot of the picture.
# Whole triangles that sampled a gap of the atlas came out as white and pale specks; points are then checked against
# their neighbours and a point far off its neighbours' colour takes theirs
T2s = T2[np.clip((UV[:, 1] % 1) * (H_ - 1), 0, H_ - 1).astype(int), np.clip((UV[:, 0] % 1) * (W_ - 1), 0, W_ - 1).astype(int)]
VCw = np.zeros((nw, 3)); cnt = np.zeros(nw); np.add.at(VCw, inv, lin(T2s) * COL); np.add.at(cnt, inv, 1); VCw /= np.maximum(cnt, 1)[:, None]
hasn = np.asarray(Aw.sum(1)).ravel() > 0
for _ in range(int(env('SPECK_PASSES', '4'))):
    mn = (Aw @ VCw) / dw[:, None]; sq = (Aw @ (VCw ** 2)) / dw[:, None]; sd_ = np.sqrt(np.maximum(sq - mn ** 2, 0)).mean(1)
    off_ = np.abs(VCw - mn).mean(1) > np.maximum(2.0 * sd_, 0.03)
    VCw = np.where((off_ & hasn)[:, None], mn, VCw)
# each point is skin, tank, shorts or shoe by its colour; a point whose kind differs from most of its surroundings
# (a speck of skin on the shorts, of tank on the skin) takes the colour of the neighbours of the right kind
sR = srgb(VCw); r_, g_, b_ = sR[:, 0], sR[:, 1], sR[:, 2]; lum = sR.mean(1)
lab = np.where((r_ > b_ * 1.12) & (r_ >= g_), 0, np.where(lum > 0.62, 3, np.where((b_ > r_ + 0.03), 1, 2)))
L = np.eye(4)[lab]
for _ in range(int(env('LABEL_PASSES', '12'))): L = 0.5 * L + 0.5 * (Aw @ L) / dw[:, None]
L[:, 3] *= np.where(Pw0[:, 1] > float(env('SHOE_TOP', '0.3')) * k, 0, 1)
lab2 = L.argmax(1); bad = ((lab != lab2) | ((lab2 == 3) & (Pw0[:, 1] > float(env('SHOE_TOP', '0.3')) * k))) & hasn   # white patches above the shoes are atlas faults; print('speck points repainted', int(bad.sum()))
# pale (pink-white) and dark flecks: a point much lighter or darker than the median of its own kind is a fault too
if env('FLECK', '1') == '1':
    lum2 = srgb(VCw).mean(1); nfl = 0
    for c_ in (0, 1, 2):
        mk = (lab2 == c_) & hasn
        if mk.sum() < 50: continue
        md = np.median(lum2[mk]); mad = np.median(np.abs(lum2[mk] - md))
        fl = mk & (np.abs(lum2 - md) > max(float(env('FLECK_MIN', '0.10' if c_ == 0 else '0.05')), float(env('FLECK_K', '4')) * mad))
        bad = bad | fl; nfl += int(fl.sum())
    print('flecks repainted', nfl)
known = ~bad; V2 = np.where(known[:, None], VCw, 0)
for _ in range(60):
    if known.all(): break
    s1 = Aw @ (V2 * known[:, None]); c1 = Aw @ known.astype(float)
    nw_ = (~known) & (c1 > 0); V2[nw_] = s1[nw_] / c1[nw_, None]; known = known | nw_
VCw = V2
for _ in range(int(env('PAINT_SOFT', '1'))): VCw = VCw + 0.3 * lap(VCw)
COL = VCw[inv]
if env('DBG_CLS', ''): COL = np.array([[0.1, 0.1, 0.8], [0.8, 0.1, 0.1], [0.1, 0.8, 0.1]])[cls[inv]] * (0.4 + 0.6 * Wd[:, nb.index('upperarm.L')][:, None])

# 8. the new body in his file, on his skeleton. The arms touched the torso in the build: the skin where they touch is
# kept twice, once on the torso and once on the arm, so nothing opens up when an arm moves
gmap = np.array([ng.index(n) for n in nb])
armj = {1: [nb.index(n + 'L') for n in ('upperarm.', 'forearm.', 'hand.')], 2: [nb.index(n + 'R') for n in ('upperarm.', 'forearm.', 'hand.')]}
allarm = armj[1] + armj[2]
def torso_only(Wx, Px):
    W2 = Wx.copy(); W2[:, allarm] = 0; z = W2.sum(1) < 1e-6
    W2[z, nb.index('spine')] = 1; return W2 / W2.sum(1, keepdims=True)
def arm_only(Wx, sd):
    W2 = np.zeros_like(Wx); W2[:, armj[sd]] = Wx[:, armj[sd]]; z = W2.sum(1) < 1e-6
    W2[z, armj[sd][1]] = 1; return W2 / W2.sum(1, keepdims=True)
Pall = [P]; UVall = [UV]; Wall = [Wd]; Call = [COL]; Fall = [F]; nv = len(P)
if len(FB):
    vb = FB.reshape(-1); sd = np.repeat(np.maximum(FBside, 1), 3)
    Pall.append(P[vb]); UVall.append(UV[vb]); Call.append(COL[vb]); Wall.append(torso_only(Wd[vb], P[vb]))
    Fall.append(nv + np.arange(len(vb)).reshape(-1, 3)); nv += len(vb)
    # and a second copy that follows the arm: each point takes the weights of the nearest point of the arm itself,
    # so the arm's inner side stays closed when it lifts (no gap under the arm)
    if env('ARM_COPY', '1') == '1':
        from scipy.spatial import cKDTree as _K2
        clsv0 = cls[inv]; Wa = np.zeros_like(Wd[vb])
        for s_ in (1, 2):
            m_ = sd == s_; ap = np.where((clsv0 == s_))[0]
            if m_.any() and len(ap): _, nn_ = _K2(P[ap]).query(P[vb[m_]]); Wa[m_] = Wd[ap[nn_]]
        Pall.append(P[vb]); UVall.append(UV[vb]); Call.append(COL[vb]); Wall.append(Wa)
        Fall.append(nv + np.arange(len(vb)).reshape(-1, 3)); nv += len(vb)
# his hands: moved onto the wrists; the body's own mitten hands go (cut inside his hands' cuffs)
clsv = cls[inv]; HPn = HP0.copy()
for si, side in ((1, 'L'), (2, 'R')):
    o, nh, R, sh, dn, cl, hs = HAND[side]
    HPn[hs] = nh + sh * (HP0[hs] - o) @ R.T
    # his hand's cuff centred in the arm's end and a touch narrower, so its top sits inside the arm
    Lv = -(cl * sh - float(env('HAND_TRIM', '0.02')) - 0.006)
    ah = (HPn - nh) @ dn; rh_m = hs & (np.abs(ah - Lv) < 0.004)
    ab = (P - nh) @ dn; rb_m = (clsv == si) & (np.abs(ab - Lv) < 0.004)
    if rh_m.sum() > 10 and rb_m.sum() > 10:
        ch = HPn[rh_m].mean(0); cb_ = P[rb_m].mean(0)
        rhh = np.linalg.norm((HPn[rh_m] - ch) - np.outer((HPn[rh_m] - ch) @ dn, dn), axis=1).mean()
        rbb = np.linalg.norm((P[rb_m] - cb_) - np.outer((P[rb_m] - cb_) @ dn, dn), axis=1).mean()
        f = float(np.clip(float(env('HAND_FIT', '0.94')) * rbb / rhh, 0.8, float(env('HAND_GROW', '1.0')))); sv = cb_ - ch; sv -= (sv @ dn) * dn
        HPn[hs] = ch + (HPn[hs] - ch) * f + sv; print('hand', side, 'fit: size x%.2f, moved %.1f mm' % (f, 1000 * np.linalg.norm(sv)))
        q = f * rhh / (float(env('HAND_FIT', '0.94')) * rbb)   # the arm narrows into his (boy-sized) wrist
        if q < 1:
            arm = clsv == si; a_ = (P[arm] - nh) @ dn; c_ = cb_ + np.outer(a_ - ((cb_ - nh) @ dn), dn)
            sc = 1 - (1 - q) * sst(Lv - float(env('WRIST_TAPER', '0.08')), Lv + 0.005, a_)
            P[arm] = c_ + (P[arm] - c_) * sc[:, None]; print('arm', side, 'narrowed to x%.2f at the wrist' % q)
    beyond = (((P - nh) @ dn) > -(cl * sh - float(env('HAND_OVER', '0.045')))) & ((clsv == si) | ((np.linalg.norm((P - nh) - np.outer((P - nh) @ dn, dn), axis=1) < float(env('HAND_CUT_R', '0.11')) * k) & (lab2[inv] == 0)))   # the build's own mitten hand (skin), not the shorts beside it
    Fall[0] = Fall[0][~beyond[Fall[0]].any(1)]
    if len(Fall) > 1:
        bm_ = ~beyond[FB].any(1); Fall[1:] = [f_[bm_] for f_ in Fall[1:]]; FB = FB[bm_]
hq['attributes']['POSITION'] = g.add(HPn.astype(np.float32))
HF = g.get(hq['indices']).reshape(-1, 3); keep_h = np.ones(len(HP0), bool)
for side in ('L', 'R'):   # the top of his hands' cuff (left white, ragged) goes: the arm runs down over the cut
    o, nh, R, sh, dn, cl, hs = HAND[side]; keep_h &= ~(hs & (((HPn - nh) @ dn) < -(cl * sh - float(env('HAND_TRIM', '0.02')))))
hq['indices'] = g.add(HF[keep_h[HF].all(1)].reshape(-1).astype(np.uint32))
if 'NORMAL' in hq['attributes']: hq.pop('NORMAL', None); hq['attributes'].pop('NORMAL', None)
# the arm's last few cm take his hands' weights (nearest point of his hand): wrist and hand turn as one
from scipy.spatial import cKDTree as _KD
HJ = g.raw(hq['attributes']['JOINTS_0']).astype(int); HW = g.get(hq['attributes']['WEIGHTS_0']).astype(np.float64)
for si, side in ((1, 'L'), (2, 'R')):
    o, nh, R, sh, dn, cl, hs = HAND[side]
    hv = np.where(hs & keep_h)[0]; ah = (HPn[hv] - nh) @ dn; hv = hv[ah < -(cl * sh - 0.05)]
    a_b = (P - nh) @ dn; zone = (clsv == si) & (a_b > -(cl * sh + 0.01))
    if not zone.any() or not len(hv): continue
    _, nn = _KD(HPn[hv]).query(P[zone]); Wn = np.zeros((zone.sum(), len(nb)))
    for c in range(HJ.shape[1]):
        nm_ = [ng[j] for j in HJ[hv[nn], c]]
        ji = np.array([nb.index(x) if x in nb else nb.index('hand.' + side) for x in nm_])
        np.add.at(Wn, (np.arange(len(ji)), ji), HW[hv[nn], c])
    Wn /= np.maximum(Wn.sum(1, keepdims=True), 1e-9)
    bl = sst(-(cl * sh + 0.01), -(cl * sh - 0.02), a_b[zone])[:, None]
    Wd[zone] = Wd[zone] * (1 - bl) + Wn * bl
# his hands' colour to the body's arm skin at the wrist
HC = g.get(hq['attributes']['COLOR_0']).astype(np.float64); HT = tex_of(g, hq)
HD = HC[:, :3].copy()
if HT is not None and 'TEXCOORD_0' in hq['attributes']:
    HU = g.get(hq['attributes']['TEXCOORD_0']); hh, hw = HT.shape[:2]
    HD = lin(HT[np.clip((HU[:, 1] % 1) * (hh - 1), 0, hh - 1).astype(int), np.clip((HU[:, 0] % 1) * (hw - 1), 0, hw - 1).astype(int)]) * HD
near_c = np.zeros(len(HP0), bool); near_b = np.zeros(len(P), bool)
for si, side in ((1, 'L'), (2, 'R')):
    o, nh, R, sh, dn, cl, hs = HAND[side]
    a_h = (HPn - nh) @ dn; near_c |= hs & (a_h < -(cl * sh - 0.02))
    a_b = (P - nh) @ dn; near_b |= (clsv == si) & (a_b > -(cl * sh + 0.03)) & (a_b < -(cl * sh - 0.012))
hg = np.median(COL[near_b], 0) / np.maximum(np.median(HD[near_c], 0), 1e-4); print('hand colour gain', hg.round(3))
HC[:, :3] *= hg
# the top of his hands' cuff was left white (his old sweatbands sat over it): painted the arm's skin colour, fading in
HTx = HD / np.maximum(HC[:, :3] / hg, 1e-4); tgt_c = np.median(COL[near_b], 0)
for si, side in ((1, 'L'), (2, 'R')):
    o, nh, R, sh, dn, cl, hs = HAND[side]; a_h = (HPn - nh) @ dn
    wq = hs * sst(-(cl * sh - 0.035), -(cl * sh - 0.05), -a_h)
    HC[:, :3] = HC[:, :3] * (1 - wq[:, None]) + (tgt_c / np.maximum(HTx, 0.05)) * wq[:, None]
hq['attributes']['COLOR_0'] = g.add(HC.astype(np.float32))
# fewer triangles (the whole avatar stays under 500k): the body is welded (no picture seams now) and simplified,
# keeping its colours and every open edge (neck, wrists) in place
if float(env('BODY_KEEP', '0.76')) < 1:
    import struct, tempfile
    Fw0 = inv[Fall[0]]; Fw0 = Fw0[(Fw0[:, 0] != Fw0[:, 1]) & (Fw0[:, 1] != Fw0[:, 2]) & (Fw0[:, 0] != Fw0[:, 2])]
    Pq = P[wid].astype(np.float32); Aq = (COL[wid] * float(env('BODY_KEEP_COL', '0.5'))).astype(np.float32)
    with tempfile.TemporaryDirectory() as td:
        fi, fo = os.path.join(td, 'i.bin'), os.path.join(td, 'o.bin'); lk = np.zeros(nw, np.uint8).tobytes(); lk += b'\0' * ((-len(lk)) % 4)
        open(fi, 'wb').write(struct.pack('<IIff', nw, Fw0.size, float(env('BODY_KEEP', '0.76')), 0.01) + Pq.tobytes() + lk
                             + Fw0.astype(np.uint32).tobytes() + struct.pack('<I', 3) + Aq.tobytes())
        subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'simplify_locked.mjs'), fi, fo], check=True)
        Fall[0] = wid[np.frombuffer(open(fo, 'rb').read(), np.uint32).astype(np.int64).reshape(-1, 3)]
P = np.vstack(Pall); UV = np.vstack(UVall); Wd = np.vstack(Wall); COL = np.vstack(Call); F = np.vstack(Fall)
top4 = np.argsort(-Wd, 1)[:, :4]; w4 = np.take_along_axis(Wd, top4, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-9)
used = np.unique(F); rm = -np.ones(len(P), int); rm[used] = np.arange(len(used)); Pn = P[used]; Fn = rm[F]
N = np.zeros_like(Pn); fn = np.cross(Pn[Fn[:, 1]] - Pn[Fn[:, 0]], Pn[Fn[:, 2]] - Pn[Fn[:, 0]])
for c in range(3): np.add.at(N, Fn[:, c], fn)
N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
# last pass on the finished points: a point darker or lighter than all its neighbours (a fleck on the tank or the
# arm skin) takes their median; edges between skin and cloth are left alone (their neighbours differ among themselves)
Cn = np.clip(COL[used], 0, 1).copy()
if int(env('FLECK_FINAL', '3')) > 0:
    from scipy.sparse import coo_matrix as _coo
    ea = np.r_[Fn[:, 0], Fn[:, 1], Fn[:, 2]]; eb = np.r_[Fn[:, 1], Fn[:, 2], Fn[:, 0]]
    An = _coo((np.ones(2 * len(ea)), (np.r_[ea, eb], np.r_[eb, ea])), shape=(len(Pn), len(Pn))).tocsr(); An.data[:] = 1
    dn_ = np.maximum(np.asarray(An.sum(1)).ravel(), 1)
    for _ in range(int(env('FLECK_FINAL', '3'))):
        lm = Cn.mean(1); mu = (An @ lm) / dn_; sd = np.sqrt(np.maximum((An @ lm ** 2) / dn_ - mu ** 2, 0))
        fl = (np.abs(lm - mu) > np.maximum(float(env('FLECK_D', '0.015')), 2.5 * sd))
        Cn[fl] = ((An @ Cn) / dn_[:, None])[fl]; print('final flecks', int(fl.sum()))
    # the texture's own streaks (dark dashes a few points long on the tank and arms): colours softened, each kind only
    # with its own kind, so the tank, skin and shorts edges stay sharp
    sR_ = Cn ** (1 / 2.2); kind = np.where((sR_[:, 0] > sR_[:, 2] * 1.12) & (sR_[:, 0] >= sR_[:, 1]), 0, np.where(sR_[:, 2] > sR_[:, 0] + 0.03, 1, 2))
    r_, c_ = An.nonzero(); m_ = kind[r_] == kind[c_]
    As = _coo((np.ones(m_.sum()), (r_[m_], c_[m_])), shape=An.shape).tocsr(); ds = np.asarray(As.sum(1)).ravel()
    for _ in range(int(env('CLOTH_SOFT', '12'))):
        Cn = np.where((ds > 0)[:, None], 0.5 * Cn + 0.5 * (As @ Cn) / np.maximum(ds, 1)[:, None], Cn)
COL = np.zeros((len(P), 3)); COL[used] = Cn
g.J['materials'].append({'name': 'kid_body_painted', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 1.0},
                         'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_as_painted': True}})   # painted points, like his head
prim = {'attributes': {'POSITION': g.add(Pn.astype(np.float32)), 'NORMAL': g.add(N.astype(np.float32)), 'COLOR_0': g.add(np.clip(COL[used], 0, 1).astype(np.float32)),
                       'JOINTS_0': g.add(gmap[top4[used]].astype(np.uint16)), 'WEIGHTS_0': g.add(w4[used].astype(np.float32))},
        'indices': g.add(Fn.reshape(-1).astype(np.uint32)), 'material': len(g.J['materials']) - 1}
g.J['meshes'].append({'name': 'body__photo', 'primitives': [prim]})
GN.append({'name': 'body__photo', 'mesh': len(g.J['meshes']) - 1, 'skin': 0}); g.J['scenes'][0]['nodes'].append(len(GN) - 1)
for nm in env('DROP', 'top__tank,bottoms__shorts,shoes__photo_1,shoes__photo_2,shoes__sneakers,shoes__socks,top__wristbands').split(','):
    for n in GN:
        if n.get('name') == nm: n.pop('mesh', None); n.pop('skin', None)
g.write(out)
if env('MESHOPT', '1') == '1':
    subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'meshopt_views.mjs'), out, out], check=True)
print('wrote', out, os.path.getsize(out) // 1024, 'KB,', len(Fn), 'body triangles')
