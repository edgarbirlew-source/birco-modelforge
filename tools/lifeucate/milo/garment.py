# Clean tank top: plain shirt colour, simplified, lifted off the skin, a rolled binding on every edge, a skin liner inside, and the
# shirt print taken off the skin around it.
# usage: garment.py IN.glb OUT.glb       (run.sh step 11b, after armpit_paint.py; needs pyfqmr)
# Why: the image-to-3D build was one fused mesh. The split into body and top followed texel colour, so the top's armholes were jagged,
# the body around them carried shirt-white, and raising the arms showed white fringe and skin smears in the armpits (Edgar 2026-12-17
# 11:45Z with Workbench screenshots; reviews r10-r14; repainting alone could not fix it). Steps:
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
shirt = None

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
        Wq[bq] -= NBq[bq] * float(os.environ.get('BODY_EDGE_SINK', '0.01')) * S
        Dq = np.zeros((nq, len(J))); np.add.at(Dq, (np.repeat(np.arange(nq), 4), JB[wq].ravel().astype(int)), WB[wq].ravel())
        nw = nr.copy()
        for _ in range(3): nw |= (Aq @ nw.astype(float)) > 0
        wvq = np.where(nw)[0]
        for _ in range(25): Dq[wvq] = 0.5 * Dq[wvq] + 0.5 * (Aq[wvq] @ Dq) / dq[wvq, None]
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
zb &= cKDTree(Pt[used_t]).query(Pb, distance_upper_bound=float(os.environ.get('SKIN_NEAR', '0.06')) * S)[0] < np.inf   # only skin next to the shirt (not elbows)
Mb = tri_mask(mesh['body'], zb, int(os.environ.get('SKIN_GROW', '9'))); Mt = tri_mask(top0, (P0[:, 1] > ua[1] - 0.75 * S) & U0, 1)
sat = lambda c: (c.max(-1) - c.min(-1)) / np.maximum(c.max(-1), 1); St = sat(tex); L = lum(tex)
skin_ref = np.median(tex[Mb & ~Mt & (St > 0.3) & (L > 120)], axis=0); shirt_ref = np.median(tex[Mt & (St < 0.2) & (L > 170)], axis=0)
# the top no longer reads the texture (plain colour below), so body texels it shared can be repainted too
wrong = Mb & ((np.linalg.norm(tex - shirt_ref, axis=-1) < np.linalg.norm(tex - skin_ref, axis=-1)) | (St < float(os.environ.get('GREY_SAT', '0.2'))))   # shirt-white and its grey shadow print
shade = np.clip(L / lum(shirt_ref), 0.85, 1.05)[..., None]; out = tex.copy(); out[wrong] = (skin_ref * shade)[wrong]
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
tA = np.clip(1 - (dA - float(os.environ.get('LINER_ARM', '0.35')) * S) / (0.05 * S), 0, 1)[:, None]
lcol = (1 - tA) * ((shirt_ref / 255.0) ** 2.2) * float(os.environ.get('LINER_SHADE', '0.8')) + tA * sk
NWv = NWs[inv]; Pl = Pt - NWv * float(os.environ.get('LINER_IN', '0.012')) * S
lat = dict(at); lat.pop('TEXCOORD_0', None); lat['COLOR_0'] = add(np.c_[lcol, np.ones(len(lcol))].astype(np.float32), 5126, 'VEC4', 34962); lat['POSITION'] = add(Pl.astype(np.float32), 5126, 'VEC3', 34962, True); lat['NORMAL'] = add((-NWv).astype(np.float32), 5126, 'VEC3', 34962)
for k_ in [k_ for k_ in lat if k_.startswith('TEXCOORD') or k_ == 'TANGENT']: lat.pop(k_)
# the liner covers the whole (simplified) top: in a pose the body's skin slides, so its hole can open anywhere under the shirt.
Tl = Tt
mesh['top']['primitives'].append({'attributes': lat, 'indices': add(Tl[:, ::-1].ravel().astype(np.uint32), 5125, 'SCALAR', 34963), 'material': len(g['materials']) - 1})
print('liner', len(Tl), 'triangles')
jt = np.array(bj); mesh['top']['primitives'].append({'attributes': {'POSITION': add(bp, 5126, 'VEC3', 34962, True), 'NORMAL': add(bn, 5126, 'VEC3', 34962),
    'JOINTS_0': add(jt, 5121 if jt.max() < 256 else 5123, 'VEC4', 34962), 'WEIGHTS_0': add(np.array(bw, np.float32), 5126, 'VEC4', 34962)},
    'indices': add(bi, 5125, 'SCALAR', 34963), 'material': [m['name'] for m in g['materials']].index('top_hem')})
BIN = repack(g, BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('binding:', len(chains), 'edges,', len(bi) // 3, 'triangles | skin', skin_ref.round().tolist(), 'shirt', shirt_ref.round().tolist(),
      '| body texels to skin', int(wrong.sum()), '| wrote', dst)
