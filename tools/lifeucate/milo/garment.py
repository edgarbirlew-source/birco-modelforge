# Clean tank top: plain shirt colour, simplified, lifted off the skin, a rolled binding on every edge, a skin liner inside, and the
# shirt print taken off the skin around it.
# usage: garment.py IN.glb OUT.glb       (run.sh step 11b, after armpit_paint.py; needs pyfqmr)
# Why: the image-to-3D build was one fused mesh. The split into body and top followed texel colour, so the top's armholes were jagged,
# the body around them carried shirt-white, and raising the arms showed white fringe and skin smears in the armpits (Edgar 2026-12-17
# 11:45Z with Workbench screenshots; reviews r10-r14; repainting alone could not fix it). Steps:
#  -1. (TANK_SHELL=1, default; tank_shell.py) the top is cut fresh over the torso: rays from inside the chest wrap the old top and
#      torso skin, and the cut is a level hem, a smooth U armhole per side and a scoop neck (the build's own armhole had a deep wavy
#      notch, r16). Weights come from the body skin under it, with no arm weight below the straps (so a raised arm cannot drag the
#      armhole). The same wrap with no armholes, kept only in the armpit and sunk under the skin, is the armpit web: the skin seen
#      inside the armhole with an arm up (the build has almost no torso under the shirt, so you could see through), weighted from
#      chest at the bottom to upper arm at the top so it stretches like skin. Armpit skin weights are smoothed and its painted
#      shadow folds evened out (they streaked once stretched);
#   0. the top gets a plain material, so it is welded and simplified with its edges kept (pyfqmr), which pays for the rest under
#      the 100k LOD0 limit (R8); skin weights come from the nearest original point;
#   1. its open edges are smoothed along themselves, the rings inside them relaxed (no folded slivers), and it is lifted off the skin;
#   2. skin weights near the edges are smoothed (neighbouring edge points on different bones made a saw-tooth with the arm up);
#   3. a round tube (the binding) runs along each edge: armholes, neckline, waist hem;
#   4. body texels next to the shirt that carry shirt-white or its grey shadow print become skin (shade kept);
#   5. a skin-coloured liner faces inward under the whole top: the body under the shirt has a ragged hole, and with the arms up the
#      shirt's inside showed through it as white spikes; through the liner it reads as skin.
import sys, os, json, struct, io, numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from load import repack

src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); BIN = bytearray(b[28 + n:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; k = K[a['type']]; ct = CT[a['componentType']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(BIN), ct, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()
def add(arr, ct, typ, target=None, minmax=False):
    global BIN
    BIN += b'\0' * ((-len(BIN)) % 4); raw = np.ascontiguousarray(arr.astype(CT[ct])).tobytes()
    bv = {'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(raw)}
    if target: bv['target'] = target
    g['bufferViews'].append(bv); BIN += raw
    a = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ct, 'count': int(len(arr)), 'type': typ}
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    g['accessors'].append(a); return len(g['accessors']) - 1
N = g['nodes']; skin = g['skins'][0]; J = skin['joints']; IB = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4)
jn = [N[j]['name'] for j in J]; jw = {jn[k]: np.linalg.inv(IB[k].T)[:3, 3] for k in range(len(J))}
S = jw['upperarm.L'][1] - jw['hips'][1]; ua = jw['upperarm.L']; neck = jw['neck']
mesh = {g['meshes'][nd['mesh']]['name']: g['meshes'][nd['mesh']] for nd in N if 'mesh' in nd}
if 'top' not in mesh or 'body' not in mesh: sys.exit('needs body and top meshes')
if len(mesh['top']['primitives']) > 1: sys.exit('top already has a binding')
lum = lambda c: c @ np.array([0.299, 0.587, 0.114])

# ---- 1. smooth the top's open edges (welded by position, so UV seams are not taken for edges; the layers share one vertex list)
pr = mesh['top']['primitives'][0]; at = pr['attributes']
Pt = acc(at['POSITION']).astype(np.float64); Nt = acc(at['NORMAL']).astype(np.float64); Tt = acc(pr['indices']).reshape(-1, 3)
Jt = acc(at['JOINTS_0']); Wt_ = acc(at['WEIGHTS_0'])
top0 = {'primitives': [{'attributes': dict(at), 'indices': pr['indices']}]}; P0 = Pt.copy(); U0 = np.zeros(len(Pt), bool); U0[np.unique(Tt)] = True   # the top as built, for its colour
web = None
if os.environ.get('TANK_SHELL', '1') == '1':   # a fresh tank top shape (tank_shell.py): clean U armholes, not the scan's wavy notch
    import tank_shell
    pbs = mesh['body']['primitives'][0]; Pbs = acc(pbs['attributes']['POSITION']).astype(np.float64); Tbs = acc(pbs['indices']).reshape(-1, 3)
    Jbs = acc(pbs['attributes']['JOINTS_0']); Wbs = acc(pbs['attributes']['WEIGHTS_0'])
    armj = [k for k, nm in enumerate(jn) if nm.split('.')[0] in ('upperarm', 'forearm', 'hand')]
    on_arm = np.zeros(len(Pbs)); 
    for k in armj: on_arm += (Wbs * (Jbs == k)).sum(1)
    yb = Pbs[:, 1]; torso_v = (on_arm < 0.3) & (yb > jw['hips'][1]) & (yb < neck[1] + float(os.environ.get("TANK_SRC_TOP", "-0.02")) * S)
    Tbt = Tbs[torso_v[Tbs].all(1)]; Ttu = Tt[U0[Tt].all(1)]
    SP = np.r_[Pt, Pbs]; ST = np.r_[Ttu, Tbt + len(Pt)]; SJ = np.r_[Jt.astype(np.int64), Jbs.astype(np.int64)]; SW = np.r_[Wt_, Wbs]
    Pt, Tt, Jt, Wt_ = tank_shell.build(SP, ST.astype(np.int64), SJ, SW, jw, S)
    # weights from the body skin right under the shirt (not the old top's, nor smoothed): the shirt then moves exactly with the skin
    # under it, so the shoulders don't push through the back neckline in Cheer
    def body_w(Pq):
        bsel = np.where((yb > jw['hips'][1]) & (yb < neck[1] + 0.3 * S))[0]
        dq, iq_ = cKDTree(Pbs[bsel]).query(Pq, k=4); wq_ = 1 / np.maximum(dq, 1e-6)
        Dn = np.zeros((len(Pq), len(jn)))
        for q in range(4):
            sv = bsel[iq_[:, q]]
            np.add.at(Dn, (np.repeat(np.arange(len(Pq)), 4), Jbs[sv].ravel().astype(int)), (Wbs[sv] * wq_[:, q][:, None]).ravel())
        fd = float(os.environ.get('TANK_ARM_FADE', '0.12')) * S; chest_j = jn.index('chest')
        keep_a = np.clip((Pq[:, 1] - (jw['upperarm.L'][1] - fd)) / fd, 0, 1)
        rm = Dn[:, armj].sum(1) * (1 - keep_a); Dn[:, armj] *= keep_a[:, None]; Dn[:, chest_j] += rm
        o4 = np.argsort(-Dn, 1)[:, :4]; W4 = np.take_along_axis(Dn, o4, 1).astype(np.float32); W4 /= W4.sum(1, keepdims=True)
        return o4, W4
    # armpit web: the same wrap with much smaller armholes, kept only where the shirt's armholes open below the shoulder and sunk under
    # the skin. At rest it is hidden; with an arm up it is the smooth skin you see inside the armhole, where the scan's armpit crease
    # left only shards and a see-through gap (r16). ARMPIT_WEB = how big its armholes are against the shirt's (0 = off).
    webs = float(os.environ.get('ARMPIT_WEB', '1')); web = None
    if webs > 0:
        envw = dict(os.environ); envw['TANK_FILL'] = '1'; envw['TANK_ARM_R'] = '0.01,0.01,0.01'   # the wrap with no armholes
        Pw, Tw, _, _ = tank_shell.build(SP, ST.astype(np.int64), SJ, SW, jw, S, envw)
        AR_ = np.array([float(x) for x in os.environ.get('TANK_ARM_R', '0.20,0.34,0.27').split(',')]) * S
        cw = Pw[Tw].mean(1); inA = np.zeros(len(Tw), bool)
        for s_ in 'LR':
            A_ = jw['upperarm.' + s_] + np.array([0, -float(os.environ.get('TANK_ARM_DOWN', '0.12')) * S, 0])
            inA |= np.sqrt((((cw - A_) / (AR_ * webs * 1.1)) ** 2).sum(1)) < 1
        Tw = Tw[inA & (cw[:, 1] < jw['upperarm.L'][1] - float(os.environ.get('ARMPIT_WEB_TOP', '0.1')) * S)]
        kw = np.unique(Tw); rmw = -np.ones(len(Pw), int); rmw[kw] = np.arange(len(kw)); Pw = Pw[kw]; Tw = rmw[Tw]
        wk = float(os.environ.get('ARMPIT_WEB_KEEP', '0.4'))   # plain skin colour: few triangles needed (100k LOD0 limit, R8)
        if wk < 1:
            import pyfqmr
            sw_ = pyfqmr.Simplify(); sw_.setMesh(Pw.astype(np.float64), Tw.astype(np.int32))
            sw_.simplify_mesh(target_count=int(len(Tw) * wk), aggressiveness=5, preserve_border=True, verbose=False)
            Pw, Tw, _ = sw_.getMesh(); Pw = Pw.astype(np.float64); Tw = Tw.astype(np.int64)
        Nw = np.zeros_like(Pw); fw = np.cross(Pw[Tw[:, 1]] - Pw[Tw[:, 0]], Pw[Tw[:, 2]] - Pw[Tw[:, 0]])
        for c_ in range(3): np.add.at(Nw, Tw[:, c_], fw)
        Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-12)
        Pw = Pw - Nw * float(os.environ.get('ARMPIT_WEB_IN', '0.035')) * S
        # weights: chest at the bottom, more and more of the upper arm towards the shoulder, so a raised arm stretches it like skin
        lo_, hi_ = jw['upperarm.L'][1] - float(os.environ.get('ARMPIT_WEB_LO', '0.3')) * S, jw['upperarm.L'][1]
        aw = np.clip((Pw[:, 1] - lo_) / (hi_ - lo_), 0, 1) ** 1.5 * float(os.environ.get('ARMPIT_WEB_ARM', '0.7'))
        Jw = np.zeros((len(Pw), 4), int); Ww = np.zeros((len(Pw), 4), np.float32)
        Jw[:, 0] = jn.index('chest'); Jw[:, 1] = np.where(Pw[:, 0] > neck[0], jn.index('upperarm.L'), jn.index('upperarm.R'))
        Jw[:, 2] = jn.index('chest'); Jw[:, 3] = jn.index('chest'); Ww[:, 0] = 1 - aw; Ww[:, 1] = aw
        web = (Pw, Nw, Tw, Jw, Ww)
        print('armpit web:', len(Tw), 'triangles')
    if os.environ.get('TANK_BODY_W', '1') == '1':
        bsel = np.where((yb > jw['hips'][1]) & (yb < neck[1] + 0.3 * S))[0]
        dq, iq_ = cKDTree(Pbs[bsel]).query(Pt, k=4); wq_ = 1 / np.maximum(dq, 1e-6)
        Dn = np.zeros((len(Pt), len(jn)))
        for q in range(4):
            sv = bsel[iq_[:, q]]
            np.add.at(Dn, (np.repeat(np.arange(len(Pt)), 4), Jbs[sv].ravel().astype(int)), (Wbs[sv] * wq_[:, q][:, None]).ravel())
        o4 = np.argsort(-Dn, 1)[:, :4]; Wt_ = np.take_along_axis(Dn, o4, 1).astype(np.float32); Wt_ /= Wt_.sum(1, keepdims=True); Jt = o4
    # arm weight only on the strap over the shoulder: below it the armhole stays on the chest, so raising an arm no longer drags the
    # armhole into a notch (round 16). TANK_ARM_FADE: from upperarm height minus this (S) up to the upperarm height the weight fades in.
    fd = float(os.environ.get('TANK_ARM_FADE', '0.12')) * S; chest_j = jn.index('chest')
    Dn = np.zeros((len(Pt), len(jn))); np.add.at(Dn, (np.repeat(np.arange(len(Pt)), 4), Jt.ravel().astype(int)), Wt_.ravel())
    keep_a = np.clip((Pt[:, 1] - (jw['upperarm.L'][1] - fd)) / fd, 0, 1)
    rm = Dn[:, armj].sum(1) * (1 - keep_a); Dn[:, armj] *= keep_a[:, None]; Dn[:, chest_j] += rm
    o4 = np.argsort(-Dn, 1)[:, :4]; Wt_ = np.take_along_axis(Dn, o4, 1).astype(np.float32); Wt_ /= Wt_.sum(1, keepdims=True); Jt = o4
    print('tank top: arm weight taken off', int((rm > 1e-3).sum()), 'points below the straps')
    Jt = Jt.astype(acc(at['JOINTS_0']).dtype)
    Nt = np.zeros_like(Pt); fn_ = np.cross(Pt[Tt[:, 1]] - Pt[Tt[:, 0]], Pt[Tt[:, 2]] - Pt[Tt[:, 0]])
    for c_ in range(3): np.add.at(Nt, Tt[:, c_], fn_)
    Nt /= np.maximum(np.linalg.norm(Nt, axis=1, keepdims=True), 1e-12)
    print('tank top made fresh:', len(Tt), 'triangles')
# 0. the top is plain colour now (no texture), so it needs far fewer triangles: welded and simplified with its edges kept (pyfqmr, CPU),
# which pays for the binding and liner under the 100k LOD0 limit (rule R8). Weights come from the nearest original point.
TOP_KEEP = float(os.environ.get('TOP_KEEP', '0.2'))
if TOP_KEEP < 1:
    import pyfqmr
    k0 = np.round(Pt / 1e-5).astype(np.int64); _, w0, i0 = np.unique(k0, axis=0, return_index=True, return_inverse=True); i0 = i0.ravel()
    T0 = i0[Tt]; T0 = T0[(T0[:, 0] != T0[:, 1]) & (T0[:, 1] != T0[:, 2]) & (T0[:, 0] != T0[:, 2])]
    sim = pyfqmr.Simplify(); sim.setMesh(Pt[w0].astype(np.float64), T0.astype(np.int32))
    sim.simplify_mesh(target_count=int(len(T0) * TOP_KEEP), aggressiveness=5, preserve_border=True, verbose=False)
    P2, T2, _ = sim.getMesh()
    near0 = cKDTree(Pt[w0]).query(P2)[1]; J2 = Jt[w0][near0]; W2_ = Wt_[w0][near0]
    N2 = np.zeros_like(P2, dtype=np.float64); fn = np.cross(P2[T2[:, 1]] - P2[T2[:, 0]], P2[T2[:, 2]] - P2[T2[:, 0]])
    for c in range(3): np.add.at(N2, T2[:, c], fn)
    N2 /= np.maximum(np.linalg.norm(N2, axis=1, keepdims=True), 1e-12)
    Pt, Nt, Tt, Jt, Wt_ = P2.astype(np.float64), N2, T2.astype(np.uint32), J2, W2_
    at = pr['attributes'] = {'POSITION': 0, 'NORMAL': add(Nt.astype(np.float32), 5126, 'VEC3', 34962),
                             'JOINTS_0': add(Jt, g['accessors'][at['JOINTS_0']]['componentType'], 'VEC4', 34962), 'WEIGHTS_0': add(Wt_.astype(np.float32), 5126, 'VEC4', 34962)}
    pr['indices'] = add(Tt.ravel(), 5125, 'SCALAR', 34963)
    print('top simplified to', len(Tt), 'triangles')
key = np.round(Pt / 1e-5).astype(np.int64); _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
Tw = inv[Tt]; E = np.sort(np.r_[Tw[:, [0, 1]], Tw[:, [1, 2]], Tw[:, [2, 0]]], 1); ue, cnt = np.unique(E, axis=0, return_counts=True)
be = ue[cnt == 1]; W = Pt[wid].copy(); nbr = {}
for a_, b2 in be: nbr.setdefault(a_, []).append(b2); nbr.setdefault(b2, []).append(a_)
waist = jw['hips'][1] + float(os.environ.get('HEM_WAIST', '-9')) * S   # edges above this get smoothed and bound (default: all, the waist hem too)
bv_ = np.array([v for v, l in nbr.items() if len(l) == 2 and W[v, 1] > waist]); nb_ = np.array([nbr[v] for v in bv_])
for _ in range(int(os.environ.get('HEM_SMOOTH', '12'))): W[bv_] = 0.5 * W[bv_] + 0.25 * (W[nb_[:, 0]] + W[nb_[:, 1]])
# the rings just inside the edge follow (else smoothed edge points pass their neighbours and fold slivers over the cloth)
import scipy.sparse as sp
ne = len(W); A = sp.coo_matrix((np.ones(len(ue) * 2), (np.r_[ue[:, 0], ue[:, 1]], np.r_[ue[:, 1], ue[:, 0]])), (ne, ne)).tocsr()
ring = np.zeros(ne, bool); ring[bv_] = True; near = ring.copy()
for _ in range(int(os.environ.get('HEM_RINGS', '4'))): near |= (A @ near.astype(float)) > 0
inner = np.where(near & ~ring & (W[:, 1] > waist))[0]; deg = np.asarray(A.sum(1)).ravel()
for _ in range(int(os.environ.get('HEM_RELAX', '15'))): W[inner] = 0.5 * W[inner] + 0.5 * (A[inner] @ W) / deg[inner, None]
LIFT = float(os.environ.get('TOP_LIFT', '0.012')) * S   # off the skin, so skin under the shirt can never show through it
NWs = np.zeros_like(W); np.add.at(NWs, inv, Nt); NWs /= np.maximum(np.linalg.norm(NWs, axis=1, keepdims=True), 1e-9)
W = W + NWs * LIFT
Pt = W[inv]
at['POSITION'] = add(Pt.astype(np.float32), 5126, 'VEC3', 34962, True)

# ---- 2. ordered edge chains (above the waist), then the band
centre = {}   # an inward direction for each edge point: towards the middle of the top's triangles next to it
for t in Tw:
    c = W[t].mean(0)
    for v in t:
        if v in nbr: centre.setdefault(v, []).append(c)
seen = set(); chains = []
def nxt(prev, cur):
    """the next edge point: through a pinch point (4 edge neighbours) take the straightest way on, so a loop is not cut in pieces"""
    c = [x for x in nbr[cur] if x != prev and W[x, 1] > waist and (x not in seen or (x == chain[0] and len(chain) > 2))]
    if len(c) > 1 and prev is not None:
        d0 = W[cur] - W[prev]; c.sort(key=lambda x: -np.dot(unit_(W[x] - W[cur]), unit_(d0)))
    return c[0] if c else None
unit_ = lambda v: v / max(np.linalg.norm(v), 1e-12)
for s0 in bv_:
    if s0 in seen: continue
    chain = [s0]; seen.add(s0); prev, cur = None, s0
    while True:
        x = nxt(prev, cur)
        if x is None or x == chain[0]: break
        prev, cur = cur, x; chain.append(cur); seen.add(cur)
    closed = len(chain) > 2 and chain[0] in nbr[chain[-1]]
    lat_ = np.abs(W[chain, 0] - neck[0]).mean()
    if len(chain) >= 6 and lat_ > float(os.environ.get('HEM_LAT', '0.0')) * S: chains.append((chain, closed))   # armholes; the neckline is left as built
NW = np.zeros_like(W); np.add.at(NW, inv, Nt); NW /= np.maximum(np.linalg.norm(NW, axis=1, keepdims=True), 1e-9)
JW = Jt[wid]; WW = Wt_[wid]
# smooth the skin weights near the edges: neighbouring edge points weighted to different bones (upper arm vs chest) pull apart into a
# saw-tooth when the arm goes up
nJ = len(J); Dw = np.zeros((ne, nJ)); np.add.at(Dw, (np.repeat(np.arange(ne), 4), JW.ravel().astype(int)), WW.ravel())
nearw = near.copy()
for _ in range(int(os.environ.get('HEM_WRINGS', '3'))): nearw |= (A @ nearw.astype(float)) > 0
wv = np.where(nearw & (W[:, 1] > waist))[0]
for _ in range(int(os.environ.get('HEM_WSMOOTH', '25'))): Dw[wv] = 0.5 * Dw[wv] + 0.5 * (A[wv] @ Dw) / deg[wv, None]
o4 = np.argsort(-Dw, 1)[:, :4]; w4 = np.take_along_axis(Dw, o4, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-9)
JW = o4.astype(Jt.dtype); WW = w4.astype(np.float32)
at['JOINTS_0'] = add(JW[inv], 5121 if nJ < 256 else 5123, 'VEC4', 34962); at['WEIGHTS_0'] = add(WW[inv], 5126, 'VEC4', 34962)
RT = float(os.environ.get('HEM_R', '0.014')) * S; HO = float(os.environ.get('HEM_O', '0.006')) * S   # binding = a round tube on the edge
NA = int(os.environ.get('HEM_SIDES', '5')); ang = np.linspace(0, 2 * np.pi, NA, endpoint=False)
bp, bn, bj, bw, bi = [], [], [], [], []
for chain, closed in chains:
    st_ = int(os.environ.get('HEM_STEP', '3')); chain = chain[::st_] if len(chain) >= 6 * st_ else chain   # the smoothed edge needs fewer rings
    base = len(bp); m_ = len(chain); C = W[chain]; Nn = NW[chain].copy()
    for _ in range(6): Nn = 0.5 * Nn + 0.25 * (np.roll(Nn, 1, 0) + np.roll(Nn, -1, 0)) if closed else Nn   # no frame flips along the edge
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    for k, v in enumerate(chain):
        tan = C[(k + 1) % m_] - C[k - 1] if (closed or 0 < k < m_ - 1) else (C[min(k + 1, m_ - 1)] - C[max(k - 1, 0)])
        tan /= max(np.linalg.norm(tan), 1e-9); nrm = Nn[k] - np.dot(Nn[k], tan) * tan; nrm /= max(np.linalg.norm(nrm), 1e-9)
        bi_ = np.cross(tan, nrm); c0 = C[k] + nrm * HO
        for t_ in ang:
            d = np.cos(t_) * nrm + np.sin(t_) * bi_; bp.append(c0 + d * RT); bn.append(d); bj.append(JW[v]); bw.append(WW[v])
    segs = m_ if closed else m_ - 1
    for k in range(segs):
        a0, a1 = base + k * NA, base + ((k + 1) % m_) * NA
        for r in range(NA):
            r1 = (r + 1) % NA; bi += [a0 + r, a1 + r, a0 + r1, a0 + r1, a1 + r, a1 + r1]
bp = np.array(bp, np.float32); bn = np.array(bn, np.float32); bi = np.array(bi, np.uint32)
Bt = bi.reshape(-1, 3); fnb = np.cross(bp[Bt[:, 1]] - bp[Bt[:, 0]], bp[Bt[:, 2]] - bp[Bt[:, 0]])
flb = (fnb * bn[Bt].sum(1)).sum(1) < 0; Bt[flb] = Bt[flb][:, ::-1]; bi = Bt.ravel()   # wind each face to match its normals (else a two-sided
# material shades the outside as its back: the binding read dark grey to black in the Workbench)
shirt = None

# ---- 2a. body skin well under the new shirt is never seen: take it out, so the body's ragged hole edge sits deep under the cloth
# instead of showing through the wider armholes when an arm goes up (r16 armpit shards). BODY_TRIM (S) = how far from any shirt
# edge the skin must be to go; 0 = keep it all.
BT = float(os.environ.get('BODY_TRIM', '0.1')) * S
if BT > 0:
    pb_ = mesh['body']['primitives'][0]; PB = acc(pb_['attributes']['POSITION']).astype(np.float64); TB = acc(pb_['indices']).reshape(-1, 3)
    kt = np.round(Pt / 1e-5).astype(np.int64); _, wt_, it_ = np.unique(kt, axis=0, return_index=True, return_inverse=True); it_ = it_.ravel()
    Et = np.sort(np.r_[it_[Tt][:, [0, 1]], it_[Tt][:, [1, 2]], it_[Tt][:, [2, 0]]], 1); ue, ce = np.unique(Et, axis=0, return_counts=True)
    bnd = Pt[wt_[np.unique(ue[ce == 1])]]
    under = (cKDTree(Pt[np.unique(Tt)]).query(PB)[0] < 0.08 * S) & (cKDTree(bnd).query(PB)[0] > BT)
    under &= (PB[:, 1] > jw['hips'][1] + 0.2 * S) & (PB[:, 1] < neck[1])
    keepT = ~under[TB].all(1); ict = g['accessors'][pb_['indices']]['componentType']
    pb_['indices'] = add(TB[keepT].ravel().astype({5125: np.uint32, 5123: np.uint16}[ict]), ict, 'SCALAR', 34963)
    print('body under the shirt taken out:', int((~keepT).sum()), 'triangles')

# ---- 2a'. the body's ragged fringe round the armpit (where the scan split skin from shirt): with an arm up it hung off the arm as torn
# flaps (r16). The rings nearest the hole edge that the arm carries are pulled into the arm (cutting them opened holes: the arm's own
# surface is thin there); the armpit web (tank_shell) is the skin you see instead. ARMPIT_FRINGE = rings, 0 = off.
FR = int(os.environ.get('ARMPIT_FRINGE', '0'))   # off by default: it barely changed the look (r17 test)
if FR > 0 and web is not None:
    pb_ = mesh['body']['primitives'][0]; PB = acc(pb_['attributes']['POSITION']).astype(np.float64); TB = acc(pb_['indices']).reshape(-1, 3)
    kq = np.round(PB / 1e-5).astype(np.int64); _, wq, iq = np.unique(kq, axis=0, return_index=True, return_inverse=True); iq = iq.ravel()
    Tq = iq[TB]; Eq = np.sort(np.r_[Tq[:, [0, 1]], Tq[:, [1, 2]], Tq[:, [2, 0]]], 1); uq, cq = np.unique(Eq, axis=0, return_counts=True)
    nq = len(wq); Pq = PB[wq]
    za = np.zeros(nq, bool)
    for s_, sg in (('L', 1), ('R', -1)):
        za |= np.linalg.norm(Pq - (jw['upperarm.' + s_] + np.array([-0.04 * sg, -0.1, 0]) * S), axis=1) < float(os.environ.get('ARMPIT_W', '0.3')) * S
    za &= Pq[:, 1] < ua[1]
    Aq = sp.coo_matrix((np.ones(len(uq) * 2), (np.r_[uq[:, 0], uq[:, 1]], np.r_[uq[:, 1], uq[:, 0]])), (nq, nq)).tocsr()
    ring = np.zeros(nq, bool); ring[np.unique(uq[cq == 1])] = True; ring &= za
    for _ in range(FR - 1): ring |= ((Aq @ ring.astype(float)) > 0) & za
    # pull the fringe into the arm (towards the upper-arm bone) where the arm carries it: hidden in the arm, the web is the skin
    JBf = acc(pb_['attributes']['JOINTS_0']); WBf = acc(pb_['attributes']['WEIGHTS_0']); PBn = PB.copy(); nmv = 0
    for s_ in 'LR':
        ja = [jn.index(n_) for n_ in ('upperarm.' + s_, 'forearm.' + s_)]; a0 = jw['upperarm.' + s_]; a1 = jw['forearm.' + s_]
        wa = sum((WBf * (JBf == k)).sum(1) for k in ja)
        sel = ring[iq] & (wa > 0.5)
        dv = a1 - a0; tt = np.clip(((PB[sel] - a0) @ dv) / (dv @ dv), 0, 1); ax = a0 + tt[:, None] * dv
        PBn[sel] = PB[sel] + (ax - PB[sel]) * float(os.environ.get('ARMPIT_FRINGE_PULL', '0.6')); nmv += int(sel.sum())
    pb_['attributes']['POSITION'] = add(PBn.astype(np.float32), 5126, 'VEC3', 34962, True)
    print('armpit fringe pulled into the arm:', nmv, 'points')

# ---- 2b. the body's own hole under the shirt has a ragged, saw-toothed edge too; in raised-arm poses its teeth push out past the
# binding (spikes at the back neckline and armholes, r15). Same treatment: smooth along the edge, relax the rings inside, smooth the
# skin weights there, and sink the edge a little under the skin surface.
if os.environ.get('BODY_EDGE', '1') == '1':
    pb_ = mesh['body']['primitives'][0]; ab_ = pb_['attributes']
    PB = acc(ab_['POSITION']).astype(np.float64); NB = acc(ab_['NORMAL']).astype(np.float64); TB = acc(pb_['indices']).reshape(-1, 3)
    JB = acc(ab_['JOINTS_0']); WB = acc(ab_['WEIGHTS_0'])
    kq = np.round(PB / 1e-5).astype(np.int64); _, wq, iq = np.unique(kq, axis=0, return_index=True, return_inverse=True); iq = iq.ravel()
    Tq = iq[TB]; Eq = np.sort(np.r_[Tq[:, [0, 1]], Tq[:, [1, 2]], Tq[:, [2, 0]]], 1); uq, cq = np.unique(Eq, axis=0, return_counts=True)
    nq = len(wq); Wq = PB[wq].copy(); nbq = {}
    for a_, b2 in uq[cq == 1]: nbq.setdefault(a_, []).append(b2); nbq.setdefault(b2, []).append(a_)
    lo, hi = jw['hips'][1] + 0.2 * S, neck[1] + 0.25 * S   # the torso only (not the mouth piece edge, fingers or feet)
    bq = np.array([v for v, l in nbq.items() if len(l) == 2 and lo < Wq[v, 1] < hi])
    if len(bq):
        nbq_ = np.array([nbq[v] for v in bq])
        for _ in range(int(os.environ.get('BODY_EDGE_SMOOTH', '12'))): Wq[bq] = 0.5 * Wq[bq] + 0.25 * (Wq[nbq_[:, 0]] + Wq[nbq_[:, 1]])
        Aq = sp.coo_matrix((np.ones(len(uq) * 2), (np.r_[uq[:, 0], uq[:, 1]], np.r_[uq[:, 1], uq[:, 0]])), (nq, nq)).tocsr(); dq = np.asarray(Aq.sum(1)).ravel()
        rq = np.zeros(nq, bool); rq[bq] = True; nr = rq.copy()
        for _ in range(4): nr |= (Aq @ nr.astype(float)) > 0
        inq = np.where(nr & ~rq)[0]
        for _ in range(15): Wq[inq] = 0.5 * Wq[inq] + 0.5 * (Aq[inq] @ Wq) / dq[inq, None]
        NBq = np.zeros_like(Wq); np.add.at(NBq, iq, NB); NBq /= np.maximum(np.linalg.norm(NBq, axis=1, keepdims=True), 1e-9)
        Wq[bq] -= NBq[bq] * float(os.environ.get('BODY_EDGE_SINK', '0.03')) * S
        Dq = np.zeros((nq, len(J))); np.add.at(Dq, (np.repeat(np.arange(nq), 4), JB[wq].ravel().astype(int)), WB[wq].ravel())
        nw = nr.copy()
        for _ in range(3): nw |= (Aq @ nw.astype(float)) > 0
        wvq = np.where(nw)[0]
        for _ in range(25): Dq[wvq] = 0.5 * Dq[wvq] + 0.5 * (Aq[wvq] @ Dq) / dq[wvq, None]
        # the armpit crease itself: the scan folded it with the arm down, so raising the arm crumples it into shards (r16). Spread the
        # stretch evenly: smooth skin weights (and relax the shape a little) over the whole armpit. ARMPIT_W (S) = radius, 0 = off.
        apw = float(os.environ.get('ARMPIT_W', '0.3')) * S
        if apw > 0:
            za = np.zeros(nq, bool)
            for s_, sg in (('L', 1), ('R', -1)):
                za |= np.linalg.norm(Wq - (jw['upperarm.' + s_] + np.array([-0.04 * sg, -0.1, 0]) * S), axis=1) < apw
            zi = np.where(za)[0]
            for _ in range(int(os.environ.get('ARMPIT_WSMOOTH', '60'))): Dq[zi] = 0.5 * Dq[zi] + 0.5 * (Aq[zi] @ Dq) / np.maximum(dq[zi, None], 1)
            for _ in range(int(os.environ.get('ARMPIT_RELAX', '6'))): Wq[zi] = 0.6 * Wq[zi] + 0.4 * (Aq[zi] @ Wq) / np.maximum(dq[zi, None], 1)
            nw |= za
        o4q = np.argsort(-Dq, 1)[:, :4]; w4q = np.take_along_axis(Dq, o4q, 1); w4q /= np.maximum(w4q.sum(1, keepdims=True), 1e-9)
        PBn = Wq[iq]; mv = np.linalg.norm(PBn - PB, axis=1) > 0
        JBn = JB.copy(); WBn = WB.copy(); ch = nw[iq]; JBn[ch] = o4q[iq][ch]; WBn[ch] = w4q[iq][ch]
        ab_['POSITION'] = add(PBn.astype(np.float32), 5126, 'VEC3', 34962, True)
        ab_['JOINTS_0'] = add(JBn.astype(JB.dtype), g['accessors'][ab_['JOINTS_0']]['componentType'], 'VEC4', 34962); ab_['WEIGHTS_0'] = add(WBn.astype(np.float32), 5126, 'VEC4', 34962)
        print('body hole edge:', len(bq), 'edge points smoothed,', int(mv.sum()), 'points moved')

# ---- 3. body skin around the shoulders (shared texture; body triangles only)
mat0 = g['materials'][0]; ti = mat0['pbrMetallicRoughness']['baseColorTexture']['index']; im_i = g['textures'][ti]['source']
bvw = g['bufferViews'][g['images'][im_i]['bufferView']]; o = bvw.get('byteOffset', 0)
tex = np.asarray(Image.open(io.BytesIO(bytes(BIN[o:o + bvw['byteLength']]))).convert('RGB')).astype(np.float32); Ht, Wd = tex.shape[:2]
def tri_mask(m, keep_v, grow):
    p2 = m['primitives'][0]; UV = acc(p2['attributes']['TEXCOORD_0']); T2 = acc(p2['indices']).reshape(-1, 3)
    mk = Image.new('L', (Wd, Ht), 0); dr = ImageDraw.Draw(mk); px = np.c_[UV[:, 0] * Wd, UV[:, 1] * Ht]
    for t in T2[keep_v[T2].all(1)]: dr.polygon([tuple(px[i]) for i in t], fill=255)
    return np.asarray(mk.filter(ImageFilter.MaxFilter(grow))) > 0 if grow > 1 else np.asarray(mk) > 0
Pb = acc(mesh['body']['primitives'][0]['attributes']['POSITION']); used_t = np.zeros(len(Pt), bool); used_t[np.unique(Tt)] = True
zb = (Pb[:, 1] > jw['hips'][1] + 0.15 * S) & (Pb[:, 1] < neck[1] + 0.2 * S)
_sn = float(os.environ.get('SKIN_NEAR', '0.06')) * S   # only skin next to the shirt (not elbows): the new top, and the old one whose print the body still carries
zb &= (cKDTree(Pt[used_t]).query(Pb, distance_upper_bound=_sn)[0] < np.inf) | (cKDTree(P0[U0]).query(Pb, distance_upper_bound=_sn)[0] < np.inf)
for s_, sg in (('L', 1), ('R', -1)):   # and the whole armpit: the torn fringe there carries shirt-white edges (r16)
    zb |= np.linalg.norm(Pb - (jw['upperarm.' + s_] + np.array([-0.04 * sg, -0.1, 0]) * S), axis=1) < float(os.environ.get('ARMPIT_R', '0.24')) * S
Mb = tri_mask(mesh['body'], zb, int(os.environ.get('SKIN_GROW', '9'))); Mt = tri_mask(top0, (P0[:, 1] > ua[1] - 0.75 * S) & U0, 1)
sat = lambda c: (c.max(-1) - c.min(-1)) / np.maximum(c.max(-1), 1); St = sat(tex); L = lum(tex)
skin_ref = np.median(tex[Mb & ~Mt & (St > 0.3) & (L > 120)], axis=0); shirt_ref = np.median(tex[Mt & (St < 0.2) & (L > 170)], axis=0)
# the top no longer reads the texture (plain colour below), so body texels it shared can be repainted too
wrong = Mb & ((np.linalg.norm(tex - shirt_ref, axis=-1) < np.linalg.norm(tex - skin_ref, axis=-1)) | (St < float(os.environ.get('GREY_SAT', '0.2'))))   # shirt-white and its grey shadow print
shade = np.clip(L / lum(shirt_ref), 0.85, 1.05)[..., None]; out = tex.copy(); out[wrong] = (skin_ref * shade)[wrong]
# the scan painted shadow folds into the armpit (arm resting at the side); stretched over a raised arm they read as streaks (round 16).
# Even them out: a blur that only mixes armpit texels, faded in at the zone's edge. ARMPIT_R (S) = zone radius, 0 = off.
APR = float(os.environ.get('ARMPIT_R', '0.24')) * S
if APR > 0:
    zone = np.zeros(len(Pb), bool)
    for s_, sg in (('L', 1), ('R', -1)):
        zone |= np.linalg.norm(Pb - (jw['upperarm.' + s_] + np.array([-0.04 * sg, -0.1, 0]) * S), axis=1) < APR
    Ma = tri_mask(mesh['body'], zone, 5).astype(np.float32)
    rad = float(os.environ.get('ARMPIT_BLUR', '14'))
    from scipy.ndimage import gaussian_filter, minimum_filter
    bl = lambda a: gaussian_filter(a.astype(np.float32), rad)
    mb_ = bl(Ma)
    sm = np.stack([bl((out[..., c] * Ma).astype(np.float32)) for c in range(3)], -1) / np.maximum(mb_, 1e-3)[..., None]
    fe = gaussian_filter(minimum_filter(Ma, 9), 4)[..., None]
    out = out * (1 - fe) + sm * fe
    print('armpit skin evened:', int((fe[..., 0] > 0.5).sum()), 'texels')
buf = io.BytesIO(); Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(buf, 'PNG'); raw = buf.getvalue()
BIN += b'\0' * ((-len(BIN)) % 4); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(raw)}); BIN += raw
g['images'][im_i]['bufferView'] = len(g['bufferViews']) - 1

# ---- 4. the band as a second primitive of the top, in the shirt colour
col = (shirt_ref / 255.0) ** 2.2   # sRGB texel -> linear factor
g['materials'].append({'name': 'top_hem', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*col.round(4).tolist(), 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.85}})
g['materials'].append({'name': 'top_plain', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*col.round(4).tolist(), 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.85}})
g['materials'][-1]['doubleSided'] = False   # outside only; the inside is the skin liner below
mesh['top']['primitives'][0]['material'] = len(g['materials']) - 1
# skin liner: the top's inside, facing in, in the skin colour. The body under the shirt has a ragged hole (the split followed texels);
# with arms up, that hole shows the shirt's inside through it as white spikes. Through the liner it reads as skin.
sk = (skin_ref / 255.0) ** 2.2
g['materials'].append({'name': 'top_liner', 'doubleSided': False, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.7}})
# liner colour per point: skin under the arms (near the armholes, where the body's hole opens in a pose), shirt colour elsewhere, so
# renderers that let a hidden surface speckle through the shirt show nothing (reviewers flagged skin specks over the shirt, r15)
arm_ch = [c for c, cl in chains if abs(W[c, 0].mean() - neck[0]) > 0.2 * S]
dA = cKDTree(W[np.concatenate(arm_ch)]).query(Pt)[0] if arm_ch else np.full(len(Pt), 9.0)
tA = np.clip(1 - (dA - float(os.environ.get('LINER_ARM', '0.6')) * S) / (0.05 * S), 0, 1)[:, None]
lcol = (1 - tA) * ((shirt_ref / 255.0) ** 2.2) * float(os.environ.get('LINER_SHADE', '0.8')) + tA * sk
NWv = NWs[inv]; Pl = Pt - NWv * float(os.environ.get('LINER_IN', '0.012')) * S
lat = dict(at); lat.pop('TEXCOORD_0', None); lat['COLOR_0'] = add(np.c_[lcol, np.ones(len(lcol))].astype(np.float32), 5126, 'VEC4', 34962); lat['POSITION'] = add(Pl.astype(np.float32), 5126, 'VEC3', 34962, True); lat['NORMAL'] = add((-NWv).astype(np.float32), 5126, 'VEC3', 34962)
for k_ in [k_ for k_ in lat if k_.startswith('TEXCOORD') or k_ == 'TANGENT']: lat.pop(k_)
# the liner covers the whole (simplified) top: in a pose the body's skin slides, so its hole can open anywhere under the shirt.
Tl = Tt
mesh['top']['primitives'].append({'attributes': lat, 'indices': add(Tl[:, ::-1].ravel().astype(np.uint32), 5125, 'SCALAR', 34963), 'material': len(g['materials']) - 1})
if os.environ.get('TANK_SHELL', '1') == '1' and web is not None:
    g['materials'].append({'name': 'armpit_skin', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*sk.round(4).tolist(), 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.7}})
    Pw, Nw, Tw, Jw, Ww = web
    mesh['top']['primitives'].append({'attributes': {'POSITION': add(Pw.astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': add(Nw.astype(np.float32), 5126, 'VEC3', 34962),
        'JOINTS_0': add(Jw.astype(np.uint16), 5123, 'VEC4', 34962), 'WEIGHTS_0': add(Ww.astype(np.float32), 5126, 'VEC4', 34962)},
        'indices': add(Tw.ravel().astype(np.uint32), 5125, 'SCALAR', 34963), 'material': len(g['materials']) - 1})
print('liner', len(Tl), 'triangles')
jt = np.array(bj); mesh['top']['primitives'].append({'attributes': {'POSITION': add(bp, 5126, 'VEC3', 34962, True), 'NORMAL': add(bn, 5126, 'VEC3', 34962),
    'JOINTS_0': add(jt, 5121 if jt.max() < 256 else 5123, 'VEC4', 34962), 'WEIGHTS_0': add(np.array(bw, np.float32), 5126, 'VEC4', 34962)},
    'indices': add(bi, 5125, 'SCALAR', 34963), 'material': [m['name'] for m in g['materials']].index('top_hem')})
BIN = repack(g, BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('binding:', len(chains), 'edges,', len(bi) // 3, 'triangles | skin', skin_ref.round().tolist(), 'shirt', shirt_ref.round().tolist(),
      '| body texels to skin', int(wrong.sum()), '| wrote', dst)
