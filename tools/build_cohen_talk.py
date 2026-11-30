"""Cohen talking, in layers (item 4, Edgar 2026-11-30): the approved talking full body (cohen_full13_talking.glb, v7 face,
ears13, blink/smile/spoken-line morph clips) put on cohen_layers_v1's 47-bone rig with its 8 moves, plus a Flip clip.
Skin weights are copied from the nearest point of cohen_layers_v1 (body, hands and its photo clothes); the head, eyes and
inside of the mouth follow the head bone only, so talking and the ears are untouched. Layers are tagged for the Workbench
closet. Run: python3 tools/build_cohen_talk.py  (writes host/public/models/data/cohen_talk_v1.glb)"""
import json, struct, math, copy, os
import numpy as np
ROOT = os.path.join(os.path.dirname(__file__), '..', 'host', 'public')
def load(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    bs = 20 + n + 8; return j, bytearray(b[bs:bs + struct.unpack('<I', b[20 + n:24 + n])[0]])
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
DIM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(j, b, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); d = DIM[a['type']]
    st = v.get('byteStride', dt.itemsize * d); off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(bytes(b[off:off + st * (a['count'] - 1) + dt.itemsize * d]), dtype=np.uint8)
    out = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], d * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], d)
    if a.get('normalized'): out = out.astype(np.float32) / np.iinfo(dt).max
    return out
HAND_TONE = float(os.environ.get('HAND_TONE', '1.0'))
A, Ab = load(os.path.join(ROOT, 'models/data/cohen_layers_v1.glb'))
F, Fb = load(os.path.join(ROOT, 'owner-review/cohen-ears9/cohen_full13_talking.glb'))
J = copy.deepcopy(F); B = bytearray(Fb)
def view(data, target=None):
    while len(B) % 4: B.append(0)
    J['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': len(data), **({'target': target} if target else {})}); B.extend(data); return len(J['bufferViews']) - 1
def add(arr, typ, comp, normalized=False, minmax=False, target=None):
    arr = np.ascontiguousarray(arr.astype(CT[comp])); a = {'bufferView': view(arr.tobytes(), target), 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
    if normalized: a['normalized'] = True
    if minmax: a['min'] = [float(x) for x in arr.reshape(arr.shape[0], -1).min(0)]; a['max'] = [float(x) for x in arr.reshape(arr.shape[0], -1).max(0)]
    J['accessors'].append(a); return len(J['accessors']) - 1
# --- skeleton: copy A's joints and rig root ---
skin = A['skins'][0]; jn = skin['joints']; names = [A['nodes'][i]['name'] for i in jn]
rigroot = next(i for i, n in enumerate(A['nodes']) if n.get('name') == 'cohen_avatar_rig')
keep = set(jn); nm = {}
for i in sorted(keep):
    n = {k: v for k, v in A['nodes'][i].items() if k in ('name', 'translation', 'rotation', 'scale', 'children')}; nm[i] = len(J['nodes']); J['nodes'].append(n)
for i in keep:
    n = J['nodes'][nm[i]]
    if 'children' in n: n['children'] = [nm[c] for c in n['children'] if c in nm]
hips = nm[next(i for i in jn if A['nodes'][i]['name'] == 'hips')]
J['nodes'].append({'name': 'cohen_avatar_rig', 'children': [hips]}); rig_new = len(J['nodes']) - 1
J['skins'] = [{'name': 'cohen_rig', 'skeleton': rig_new, 'joints': [nm[i] for i in jn], 'inverseBindMatrices': add(acc(A, Ab, skin['inverseBindMatrices']), 'MAT4', 5126)}]
ji = {n: k for k, n in enumerate(names)}
# --- reference points with weights: cohen_layers_v1 body + hands, and its photo clothes from the closet ---
RP, RJ, RW = [], [], []
def ref(j, b, jointnames):
    for nd in j['nodes']:
        if 'mesh' not in nd or nd.get('skin') is None: continue
        sk = j['skins'][nd['skin']]; loc = [ji.get(j['nodes'][x]['name'], ji['hips']) for x in sk['joints']]
        for p in j['meshes'][nd['mesh']]['primitives']:
            at = p['attributes']; RP.append(acc(j, b, at['POSITION'])); RJ.append(np.array(loc)[acc(j, b, at['JOINTS_0']).astype(int)]); RW.append(acc(j, b, at['WEIGHTS_0']).astype(np.float32))
ref(A, Ab, names)
for f in ['top__photo', 'bottoms__photo', 'shoes__photo']:
    cj, cb = load(os.path.join(ROOT, 'models/closet/cohen_layers_v1', f + '.glb')); ref(cj, cb, names)
RP = np.concatenate(RP); RJ = np.concatenate(RJ); RW = np.concatenate(RW)
cell = 0.02; keys = np.floor(RP / cell).astype(np.int64); grid = {}
for i, k in enumerate(map(tuple, keys)): grid.setdefault(k, []).append(i)
grid = {k: np.array(v) for k, v in grid.items()}
def nearest(P):
    out = np.zeros(len(P), dtype=np.int64); K = np.floor(P / cell).astype(np.int64)
    for q in range(len(P)):
        r = 1
        while True:
            c = [grid[(K[q, 0] + dx, K[q, 1] + dy, K[q, 2] + dz)] for dx in range(-r, r + 1) for dy in range(-r, r + 1) for dz in range(-r, r + 1) if (K[q, 0] + dx, K[q, 1] + dy, K[q, 2] + dz) in grid]
            if c or r > 12: break
            r += 2
        c = np.concatenate(c); out[q] = c[np.argmin(((RP[c] - P[q]) ** 2).sum(1))]
    return out
# hands colour from cohen_layers_v1 (same space), nearest point
_hn = next(x for x in A['nodes'] if x.get('name') == 'hands__base'); _hp = A['meshes'][_hn['mesh']]['primitives']
HP = np.concatenate([acc(A, Ab, q['attributes']['POSITION']) for q in _hp]); HC = np.concatenate([acc(A, Ab, q['attributes']['COLOR_0']).astype(np.float32) for q in _hp])
if HC.max() > 1.5: HC = HC / (255. if HC.max() < 256 else 65535.)
def nn_grid(R, Q, cell=0.01):
    g = {}
    for i, k in enumerate(map(tuple, np.floor(R / cell).astype(np.int64))): g.setdefault(k, []).append(i)
    g = {k: np.array(v) for k, v in g.items()}; out = np.zeros(len(Q), np.int64); dist = np.zeros(len(Q)); K = np.floor(Q / cell).astype(np.int64)
    for q in range(len(Q)):
        r = 1
        while True:
            c = [g[(K[q, 0] + dx, K[q, 1] + dy, K[q, 2] + dz)] for dx in range(-r, r + 1) for dy in range(-r, r + 1) for dz in range(-r, r + 1) if (K[q, 0] + dx, K[q, 1] + dy, K[q, 2] + dz) in g]
            if c or r > 8: break
            r += 1
        if not c: out[q] = 0; dist[q] = 1; continue
        c = np.concatenate(c); d = ((R[c] - Q[q]) ** 2).sum(1); out[q] = c[np.argmin(d)]; dist[q] = math.sqrt(d.min())
    return out, dist
def handcol(P): return HC[nn_grid(HP, P)[0]]
def hairmask(P):   # tuned on screenshots of the v7 head (wb-shots/ctm6): crown, sides above the ears, back down to the nape
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    lo = np.interp(z, [-0.12, -0.07, -0.03, 0.02, 0.06, 0.13], [1.27, 1.29, 1.35, 1.395, 1.42, 1.43]) - 0.012 * np.clip((np.abs(x) - 0.04) / 0.04, 0, 1) * (z > 0)
    ear = (np.abs(x) > 0.072) & (z > -0.06) & (z < 0.045) & (y < 1.398)
    return (y > lo) & ~ear
def baldcap(P):
    m = hairmask(P); out = np.zeros((len(P), 4), np.float32); idx = np.where(m)[0]
    _, d = nn_grid(P[~m], P[idx], 0.006)                     # distance to the hairline: fade the push and the paint in over 1.5 cm
    f = np.clip(d / 0.015, 0, 1); f = f * f * (3 - 2 * f)
    c = np.array([-0.004, 1.385, -0.005]); v = P[idx] - c; v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    out[idx, :3] = -v * (0.010 * f)[:, None]; out[idx, 3] = np.maximum(f, 0.35)
    print('bald cap', len(idx), 'points')
    return out
HEAD = {'head__v7_ears13_talk', 'eyes__v7', 'mouth__inside'}
def pack(j4, w4):
    w = np.clip(w4, 0, None); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); wq = np.round(w * 255).astype(np.int32)
    wq[:, 0] += 255 - wq.sum(1); return j4.astype(np.uint8), np.clip(wq, 0, 255).astype(np.uint8)
# Edgar 2026-11-30 ("he has a weird right shoulder"): weights copied from the nearest reference point were all-or-nothing
# and different left and right (his right shoulder top went with the neck, the left with the arm), so the shoulder bulged
# when the arms came down. Make them the same on both sides and blend them smoothly over the surface.
SWAP = [ji.get(n[:-2] + ('.R' if n.endswith('.L') else '.L'), k) if n[-2:] in ('.L', '.R') else k for k, n in enumerate(names)]
def welded(P, I):
    key = np.round(P * 1e4).astype(np.int64); _, g = np.unique(key, axis=0, return_inverse=True); g = g.ravel()
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); e = g[e]; e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.sort(e, 1), axis=0)
    return g, int(g.max()) + 1, e
def nb_mean(X, e, ng):   # average of each welded point's neighbours
    S = np.zeros((ng,) + X.shape[1:], np.float64); c = np.zeros(ng); np.add.at(S, e[:, 0], X[e[:, 1]]); np.add.at(S, e[:, 1], X[e[:, 0]]); np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1)
    has = c > 0; S[has] /= c[has].reshape((-1,) + (1,) * (X.ndim - 1)); S[~has] = X[~has]; return S
def tidy_weights(name, P, I, j4, w4):
    n = len(P); nb = len(names); D = np.zeros((n, nb), np.float64); np.add.at(D, (np.repeat(np.arange(n), 4), j4.ravel()), w4.ravel())
    Pm = P.copy(); Pm[:, 0] = 2 * -0.0047 - P[:, 0]          # mirror about his middle (chest bone, x = -0.0047)
    mi, md = nn_grid(P, Pm, 0.01); ok = md < 0.012
    D[ok] = 0.5 * (D[ok] + D[mi[ok]][:, SWAP])
    g, ng, e = welded(P, I); G = np.zeros((ng, nb)); np.add.at(G, g, D); G /= np.maximum(np.bincount(g, minlength=ng), 1)[:, None]
    gy = np.zeros(ng); np.add.at(gy, g, P[:, 1]); gy /= np.maximum(np.bincount(g, minlength=ng), 1)
    upper = (gy > 0.95)[:, None]   # shoulders, chest, arms: more blending; elsewhere a light touch
    for it in range(8):
        M = nb_mean(G, e, ng); G = np.where(upper | (it < 3), 0.5 * G + 0.5 * M, G)
    D = G[g]; top = np.argsort(-D, 1)[:, :4]; w = np.take_along_axis(D, top, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    print('weights tidied', name, int(ok.sum()), 'of', n, 'points mirrored')
    return top.astype(np.int64), w.astype(np.float32)
for i, nd in enumerate(J['nodes'][:len(F['nodes'])]):
    if 'mesh' not in nd: continue
    for p in J['meshes'][nd['mesh']]['primitives']:
        P = acc(F, Fb, p['attributes']['POSITION']); n = len(P)
        if nd['name'] in HEAD:
            j4 = np.zeros((n, 4), np.int64); j4[:, 0] = ji['head']; w4 = np.zeros((n, 4), np.float32); w4[:, 0] = 1
            if nd['name'].startswith('head'):   # the neck end of the head blends like the body it meets
                low = np.where(P[:, 1] < 1.30)[0]
                if len(low): nn = nearest(P[low]); j4[low] = RJ[nn]; w4[low] = RW[nn]
        else:
            nn = nearest(P); j4 = RJ[nn]; w4 = RW[nn]
            if nd['name'] != 'hands__base': j4, w4 = tidy_weights(nd['name'], P, acc(F, Fb, p['indices']).reshape(-1, 3).astype(np.int64), j4, w4)
        jq, wq = pack(j4, w4)
        if nd['name'] == 'hands__base' and 'COLOR_0' not in p['attributes']:   # the talking file's hands have no colour: take cohen_layers_v1's
            p['attributes']['COLOR_0'] = add(handcol(P), 'VEC4' if HC.shape[1] == 4 else 'VEC3', 5126, target=34962)
        p['attributes']['JOINTS_0'] = add(jq, 'VEC4', 5121, target=34962); p['attributes']['WEIGHTS_0'] = add(wq, 'VEC4', 5121, normalized=True, target=34962)
    nd['skin'] = 0
    print('skinned', nd['name'])
def accs(j, b, i):   # an accessor that may be sparse (the face shapes are)
    a = j['accessors'][i]; out = acc(j, b, i) if 'bufferView' in a else np.zeros((a['count'], DIM[a['type']]), np.float32); sp = a.get('sparse')
    if sp:
        def rd(r, dt, cnt): v = j['bufferViews'][r['bufferView']]; o = v.get('byteOffset', 0) + r.get('byteOffset', 0); return np.frombuffer(bytes(b[o:o + cnt * np.dtype(dt).itemsize]), dtype=dt)
        ix = rd(sp['indices'], CT[sp['indices']['componentType']], sp['count']).astype(np.int64); out = out.copy(); out[ix] = rd(sp['values'], CT[a['componentType']], sp['count'] * DIM[a['type']]).reshape(sp['count'], -1)
    return out
# --- touch-ups (Edgar 2026-11-30: "his white hands? His holes in his eyes? His chin?") ---
# hoodie (Edgar 2026-11-30 12:29: "a lot of holes in his hoodie when I color it ... and when he lifts his arms to cheer"):
# the photo hoodie had ~70 small holes and slits round the shoulders and hood; recoloured, they showed whatever was behind.
# Close every hole except the neck openings, and show the clothes from both sides so a fold that opens when he lifts his
# arms shows the inside of the hoodie (same colour) instead of a gap.
def _fill_holes(name, keep_open):
    nd = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == name); p = J['meshes'][nd['mesh']]['primitives'][0]
    P = acc(J, B, p['attributes']['POSITION']); UV = acc(J, B, p['attributes']['TEXCOORD_0']); I = acc(J, B, p['indices']).reshape(-1, 3).astype(np.int64)
    Jt = acc(J, B, p['attributes']['JOINTS_0']).astype(np.int64); Wt = acc(J, B, p['attributes']['WEIGHTS_0']).astype(np.float32)
    g, ng, _e = welded(P, I); rep = np.full(ng, -1); rep[g[::-1]] = np.arange(len(P))[::-1]
    W = g[I]; ok = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])
    NPs, NU, NJ, NW, NI = [P], [UV], [Jt], [Wt], [I]; nv = len(P); filled = 0
    for L in ordered_loops(W[ok]):
        q = P[rep[L]]
        if len(L) >= 3 and keep_open(q):   # an opening that stays (the neck): smooth its ragged edge along the loop
            Q = P[rep[L]].astype(np.float64)
            for _it in range(12): Q = 0.5 * Q + 0.25 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0))
            for k, gi in enumerate(L): P[g == gi] = Q[k]
            continue
        if len(L) < 3: continue
        cc = q.mean(0); r = rep[L]
        NPs.append(cc[None]); NU.append(UV[r].mean(0)[None]); NJ.append(Jt[r[:1]]); NW.append(Wt[r[:1]])
        NI.append(np.array([[nv, r[(k + 1) % len(r)], r[k]] for k in range(len(r))], np.int64)); nv += 1; filled += 1
    P2 = np.concatenate(NPs).astype(np.float32); U2 = np.concatenate(NU).astype(np.float32); I2 = np.concatenate(NI)
    jq, wq = pack(np.concatenate(NJ), np.concatenate(NW))
    p['attributes'] = {'POSITION': add(P2, 'VEC3', 5126, minmax=True, target=34962), 'TEXCOORD_0': add(U2, 'VEC2', 5126, target=34962),
                       'JOINTS_0': add(jq, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(wq, 'VEC4', 5121, normalized=True, target=34962)}
    p['indices'] = add(I2.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
    print('holes closed', name, filled)

def ordered_loops(I):   # boundary loops of a triangle list, each as an ordered vertex ring
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); key = np.sort(e, 1)
    u, inv, c = np.unique(key, axis=0, return_inverse=True, return_counts=True); b = e[c[inv] == 1]
    nxt = {int(a): int(z) for a, z in b}; seen = set(); out = []
    for s0 in nxt:
        if s0 in seen: continue
        L = [s0]; seen.add(s0); x = nxt[s0]
        while x != s0 and x not in seen: L.append(x); seen.add(x); x = nxt.get(x, s0)
        out.append(np.array(L))
    return out
def prim_of(name):
    nd = next(n for n in J['nodes'][:len(F['nodes'])] if n.get('name') == name); return nd, J['meshes'][nd['mesh']]['primitives'][0]
def new_node(name, P, I, C, j4, w4, material):
    jq, wq = pack(j4, w4)
    at = {'POSITION': add(P, 'VEC3', 5126, minmax=True, target=34962), 'COLOR_0': add(C, 'VEC3', 5126, target=34962), 'JOINTS_0': add(jq, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(wq, 'VEC4', 5121, normalized=True, target=34962)}
    J['meshes'].append({'name': name, 'primitives': [{'attributes': at, 'indices': add(I.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': material}]})
    J['nodes'].append({'name': name, 'mesh': len(J['meshes']) - 1, 'skin': 0}); print('touch-up', name, len(P), 'points', len(I), 'triangles'); return len(J['nodes']) - 1
_fill_holes('top__photo', lambda q: len(q) > 60 and abs(q[:, 0].mean()) < 0.03)   # the neck openings stay open
for _m in J['materials']:
    if _m.get('name') == 'cohen_skin': _m['doubleSided'] = True
# a lining 3.5 mm inside the hoodie (shoulders, hood, chest and sleeves): where the hood and the shoulders were scanned as
# separate sheets there is a slit between them, and lifting the arms opens the folds; the lining (painted with the hoodie)
# fills what shows through. Coarse (few triangles), same material and texture as the hoodie.
def _lining(name, depth=0.0035, ratio=0.10):
    nd = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == name); p = J['meshes'][nd['mesh']]['primitives'][0]
    P = acc(J, B, p['attributes']['POSITION']); I = acc(J, B, p['indices']).reshape(-1, 3).astype(np.int64)
    Jt = acc(J, B, p['attributes']['JOINTS_0']).astype(np.int64); Wt = acc(J, B, p['attributes']['WEIGHTS_0']).astype(np.float32)
    g, ng, _e = welded(P, I); rep = np.full(ng, -1); rep[g[::-1]] = np.arange(len(P))[::-1]
    W = g[I]; W = W[(W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])]
    G = P[rep].astype(np.float32); fn = np.cross(G[W[:, 1]] - G[W[:, 0]], G[W[:, 2]] - G[W[:, 0]]); N = np.zeros_like(G)
    for k in range(3): np.add.at(N, W[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    ctr = np.array([-0.0047, 0, -0.01]); out_ = ((G - ctr) * [1, 0, 1] * N).sum(1) < 0; N[out_] *= -1   # point outward (away from his middle)
    with _tf.TemporaryDirectory() as td:
        fi = os.path.join(td, 'i.bin'); fo = os.path.join(td, 'o.bin'); wi = W.reshape(-1).astype(np.uint32)
        lock = np.zeros(ng, np.uint8); pad = b'\0' * ((4 - ng % 4) % 4)
        open(fi, 'wb').write(struct.pack('<IIff', ng, len(wi), ratio, 0.02) + G.tobytes() + lock.tobytes() + pad + wi.tobytes())
        _sp.run(['node', os.path.join(os.path.dirname(__file__), 'simplify_locked.mjs'), fi, fo], check=True)
        LI = np.frombuffer(open(fo, 'rb').read(), np.uint32).reshape(-1, 3).astype(np.int64)
    used = np.unique(LI); rm = -np.ones(ng, np.int64); rm[used] = np.arange(len(used)); LI = rm[LI]
    LP = (G[used] - N[used] * depth).astype(np.float32)
    jq, wq = pack(Jt[rep[used]], Wt[rep[used]])
    # same material and texture coordinates as the hoodie, so Paint colours it exactly like the hoodie
    LUV = acc(J, B, p['attributes']['TEXCOORD_0'])[rep[used]].astype(np.float32)
    J['meshes'][nd['mesh']]['primitives'].append({'attributes': {'POSITION': add(LP, 'VEC3', 5126, minmax=True, target=34962), 'TEXCOORD_0': add(LUV, 'VEC2', 5126, target=34962), 'JOINTS_0': add(jq, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(wq, 'VEC4', 5121, normalized=True, target=34962)},
        'indices': add(LI.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': p['material']})
    print('lining', name, len(LP), 'points', len(LI), 'triangles')
_hnd, _hpr = prim_of('head__v7_ears13_talk')
HPOS = acc(F, Fb, _hpr['attributes']['POSITION']); HCOL = acc(F, Fb, _hpr['attributes']['COLOR_0']).astype(np.float32)
HIDX = acc(F, Fb, _hpr['indices']).reshape(-1, 3).astype(np.int64)
_cheek = (HPOS[:, 1] > 1.33) & (HPOS[:, 1] < 1.37) & (np.abs(HPOS[:, 0]) > 0.03) & (np.abs(HPOS[:, 0]) < 0.06) & (HPOS[:, 2] > 0.06)
SKIN = HCOL[_cheek].mean(0)   # his face skin tone (the approved talking head, unlit vertex colour)
# 1) hands: the hand colours came out pale next to his face; match their average to his face skin, keep the shading
_, _hdp = prim_of('hands__base')
_hc = acc(J, B, _hdp['attributes']['COLOR_0']).astype(np.float32)
_rgb = _hc[:, :3]; _m = _rgb.mean(0); _rgb = np.clip(_rgb * (SKIN * HAND_TONE / _m), 0, 1)
# review 2026-11-30 (Claude: "one raised hand renders as a washed-out white blob"): the palms and finger sides were scanned
# almost white; pull every colour much lighter than his hand's median back towards it (soft limit, the shading kept)
_lu = _rgb @ np.array([0.2126, 0.7152, 0.0722]); _md = np.median(_lu); _cap = _md * 1.18
_sc = np.where(_lu > _cap, (_cap + 0.35 * (_lu - _cap)) / np.maximum(_lu, 1e-6), 1.0); _rgb = _rgb * _sc[:, None]
_rgb = 0.6 * _rgb + 0.4 * np.median(_rgb, 0)   # and less patchy
print('hands: pale points toned down', int((_lu > _cap).sum()), 'of', len(_lu))
_hc[:, :3] = _rgb; _hdp['attributes']['COLOR_0'] = add(_hc, 'VEC4' if _hc.shape[1] == 4 else 'VEC3', 5126, target=34962)
_hm = J['materials'][_hdp['material']]; _hm['extensions'] = {'KHR_materials_unlit': {}}; J.setdefault('extensionsUsed', []); 'KHR_materials_unlit' in J['extensionsUsed'] or J['extensionsUsed'].append('KHR_materials_unlit')
_hm['name'] = 'hand_skin_matched'; print('hands matched to face skin', np.round(SKIN, 3))
# 2) eyes: the eye openings in the head showed the background at the corners; close each with a recessed socket
_eye = acc(F, Fb, prim_of('eyes__v7')[1]['attributes']['POSITION'])
TP, TI, TC, TL = [], [], [], []
for L in ordered_loops(HIDX):
    q = HPOS[L]; c = q.mean(0)
    if not (1.37 < c[1] < 1.41 and c[2] > 0.06 and len(L) > 40): continue
    side = _eye[np.sign(_eye[:, 0] - (-0.006)) == np.sign(c[0] - (-0.006))]; ec = (side.min(0) + side.max(0)) / 2
    d = c - ec; d[1] = 0; d /= np.linalg.norm(d)
    rings = [(1.0, 0.0), (0.8, 0.004), (0.45, 0.008), (0.0, 0.011)]   # (size from the opening, depth behind it); the rim is the opening itself
    base = sum(len(x) for x in TP); n = len(L); TL.append((base, L))
    for k, (sc, dep) in enumerate(rings):
        r = c + (q - c) * sc - d * dep if sc > 0 else (c - d * dep)[None]
        TP.append(r); TC.append(np.tile(np.array([0.10, 0.045, 0.04]) * (1 - 0.6 * k / 3), (len(r), 1)))
    off = [base + n * k for k in range(3)] + [base + 3 * n]
    for k in range(2):
        for a in range(n):
            b2 = (a + 1) % n; TI += [[off[k] + a, off[k] + b2, off[k + 1] + a], [off[k] + b2, off[k + 1] + b2, off[k + 1] + a]]
    for a in range(n): TI.append([off[2] + a, off[2] + (a + 1) % n, off[3]])
TP = np.concatenate(TP).astype(np.float32); TI = np.array(TI, np.int64); TC = np.concatenate(TC).astype(np.float32)
# the socket is a second piece of the head itself: same head bone, and it follows every face shape (blink, smile, talk)
# because its rim is the opening's edge and carries the same shape keys, fading to nothing at the back of the socket
_j = np.zeros((len(TP), 4), np.int64); _j[:, 0] = ji['head']; _w = np.zeros((len(TP), 4), np.float32); _w[:, 0] = 1
_jq, _wq = pack(_j, _w); _tg = []
for t in _hpr['targets']:
    D = accs(F, Fb, t['POSITION']); DT = np.zeros_like(TP)
    for base, L in TL:
        n = len(L)
        for k, f in enumerate([1.0, 0.6, 0.25]): DT[base + k * n: base + (k + 1) * n] = D[L] * f
    _tg.append({'POSITION': add(DT, 'VEC3', 5126, minmax=True, target=34962)})
_sock = {'attributes': {'POSITION': add(TP, 'VEC3', 5126, minmax=True, target=34962), 'COLOR_0': add(TC, 'VEC3', 5126, target=34962),
         'JOINTS_0': add(_jq, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(_wq, 'VEC4', 5121, normalized=True, target=34962)},
         'indices': add(np.concatenate([TI, TI[:, ::-1]]).reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': _hpr['material'], 'targets': _tg,
         'extras': {'mf_touchup': 'eye sockets closed (Edgar 2026-11-30)'}}
J['meshes'][_hnd['mesh']]['primitives'].append(_sock); print('touch-up eye sockets', len(TP), 'points', 2 * len(TI), 'triangles, in the head with its', len(_tg), 'face shapes')
EYE_SOCKETS = None
# 3) chin and neck: the loose neck patches under his jaw were torn (110 holes) and blotchy; drop them and run a smooth
#    neck down from the head's own lower edge into the hoodie, in his neck colour
NECK_PATCHES = {'top__neckskin', 'body__base__neck', 'body__base_1__neck'}
L = max(ordered_loops(HIDX), key=len); q = HPOS[L]; c = q.mean(0); n = len(L)
col = HCOL[L].copy(); RS = []; RC = []
# the head's bottom edge picked up grey hoodie colours at the back; those showed inside the hood. Replace colours far from
# his median skin with the median, then smooth round the ring
_med = np.median(col[:, :3], 0); _far = np.linalg.norm(col[:, :3] - _med, axis=1) > 0.10; col[_far, :3] = _med
for _ in range(6): col[:, :3] = 0.5 * col[:, :3] + 0.25 * (np.roll(col[:, :3], 1, 0) + np.roll(col[:, :3], -1, 0))
print('neck ring colours replaced:', int(_far.sum()), 'of', len(col))
for k, (dy, sc) in enumerate([(0, 1.0), (-0.015, 0.97), (-0.035, 0.93), (-0.06, 0.88), (-0.085, 0.85)]):
    r = q.copy(); r[:, [0, 2]] = c[[0, 2]] + (q[:, [0, 2]] - c[[0, 2]]) * sc; r[:, 1] += dy
    RS.append(r); RC.append(col * (1.0, 0.92, 0.62, 0.42, 0.32)[k])   # review 2026-11-30: deeper inside the collar and hood it is in shadow, not a pale patch
NP = np.concatenate(RS).astype(np.float32); NC = np.concatenate(RC).astype(np.float32); NI = []
for k in range(4):
    for a in range(n):
        b2 = (a + 1) % n; NI += [[k * n + a, k * n + b2, (k + 1) * n + a], [k * n + b2, (k + 1) * n + b2, (k + 1) * n + a]]
NI = np.array(NI, np.int64); nn = nearest(NP); _j = RJ[nn].copy(); _w = RW[nn].copy()
_j[:n] = 0; _w[:n] = 0; _j[:n, 0] = ji['head']; _w[:n, 0] = 1   # the top ring is the head's edge: it moves with the head
_low = np.where(HPOS[:, 1] < 1.30)[0]
if len(_low):
    _r, _ = nn_grid(HPOS[_low], q, 0.01); _nn2 = nearest(HPOS[_low][_r]); _j[:n] = RJ[_nn2]; _w[:n] = RW[_nn2]   # same weights as those edge points
# Edgar 2026-11-30 12:29 ("holes ... where his neck connects to the hoodie"): the neck ran out through the collar in spikes;
# keep every neck point below the collar top at least 4 mm inside the hoodie (measured round the neck at its own height)
_tn, _tp = prim_of('top__photo'); _TP = acc(J, B, _tp['attributes']['POSITION'])
_ax = c[[0, 2]]; _tsel = (_TP[:, 1] > 1.12) & (_TP[:, 1] < 1.32) & (np.hypot(_TP[:, 0] - _ax[0], _TP[:, 2] - _ax[1]) < 0.11)
_Tq = _TP[_tsel]; _ta = np.arctan2(_Tq[:, 0] - _ax[0], _Tq[:, 2] - _ax[1]); _tr = np.hypot(_Tq[:, 0] - _ax[0], _Tq[:, 2] - _ax[1])
from scipy.spatial import cKDTree as _KD
_TK = _KD(np.c_[np.cos(_ta) * 0.05, np.sin(_ta) * 0.05, _Tq[:, 1]])
_na = np.arctan2(NP[:, 0] - _ax[0], NP[:, 2] - _ax[1]); _nr = np.hypot(NP[:, 0] - _ax[0], NP[:, 2] - _ax[1]); _moved = 0
for _i in range(n, len(NP)):
    _ix = _TK.query_ball_point([math.cos(_na[_i]) * 0.05, math.sin(_na[_i]) * 0.05, NP[_i, 1]], 0.008)
    if not _ix: continue
    _lim = _tr[_ix].min() - 0.004
    if _nr[_i] > _lim:
        _f = max(_lim, 0.01) / _nr[_i]; NP[_i, [0, 2]] = _ax + (NP[_i, [0, 2]] - _ax) * _f; _moved += 1
print('neck kept inside the hoodie collar:', _moved, 'points moved in')
NECK = new_node('body__neck_smooth', NP, np.concatenate([NI, NI[:, ::-1]]), NC, _j, _w, _hpr['material'])
# 4) legs (Edgar 2026-11-30: "the smoothness of the skin on his legs"): the leg skin came from photo patches with grey and
#    pale bits of shorts and socks baked in, and a rough surface. Give the legs smooth point colours (skin only, the stray
#    patches filled from the skin around them, then blended), smooth the surface a little, and show the skin from both sides (parts of
#    the leg skin face inward and were hidden, so the flat under-body showed through as pale patches).
from PIL import Image
import io
_iv = F['bufferViews'][F['images'][0]['bufferView']]; _io = _iv.get('byteOffset', 0)
ATLAS = np.asarray(Image.open(io.BytesIO(bytes(Fb[_io:_io + _iv['byteLength']]))).convert('RGB')).astype(np.float32) / 255
def tex(uv, r=2):
    H, W = ATLAS.shape[:2]; x = np.clip((uv[:, 0] * W).astype(int), r, W - 1 - r); y = np.clip((uv[:, 1] * H).astype(int), r, H - 1 - r)
    S = np.stack([ATLAS[y + dy, x + dx] for dy in range(-r, r + 1) for dx in range(-r, r + 1)]); return np.median(S, 0)
_lnd, _lpr = prim_of('body__base')
LP = acc(F, Fb, _lpr['attributes']['POSITION']).astype(np.float64); LI = acc(F, Fb, _lpr['indices']).reshape(-1, 3).astype(np.int64); LUV = acc(F, Fb, _lpr['attributes']['TEXCOORD_0'])
lg, lng, le = welded(LP, LI); cnt = np.maximum(np.bincount(lg, minlength=lng), 1)
C = np.zeros((lng, 3)); np.add.at(C, lg, tex(LUV)); C /= cnt[:, None]
sat = C.max(1) - C.min(1); skin = (C[:, 0] > C[:, 1] + 0.03) & (C[:, 1] >= C[:, 2] - 0.02) & (sat > 0.09) & (C.mean(1) > 0.16) & (C.mean(1) < 0.62)
ref = np.median(C[skin], 0); lum = C.mean(1); lo, hi = np.percentile(lum[skin], [8, 92]); skin &= (lum > lo) & (lum < hi)
print('legs: skin colour', np.round(ref, 3), int((~skin).sum()), 'of', lng, 'points were not skin')
known = skin.copy(); C[~known] = ref
for it in range(60):   # fill the stray patches from the skin around them
    M = nb_mean(C, le, lng); C[~known] = M[~known]
for it in range(10): C = 0.5 * C + 0.5 * nb_mean(C, le, lng)   # then blend out the blotches, keeping the broad shading
C = ref + (C - ref) * 0.7
lin = np.where(C <= 0.04045, C / 12.92, ((C + 0.055) / 1.055) ** 2.4).astype(np.float32)   # point colours are linear
# surface: Taubin smoothing (no shrinking), the open edges under the shorts and in the socks stay put
eb = np.concatenate([LI[:, [0, 1]], LI[:, [1, 2]], LI[:, [2, 0]]]); eb = lg[eb]; eb = eb[eb[:, 0] != eb[:, 1]]
k2, c2 = np.unique(np.sort(eb, 1), axis=0, return_counts=True); edge = np.zeros(lng, bool); edge[k2[c2 == 1].ravel()] = True
G = np.zeros((lng, 3)); np.add.at(G, lg, LP); G /= cnt[:, None]; G0 = G.copy()
for it in range(8):
    for lam in (0.5, -0.53):
        M = nb_mean(G, le, lng); G[~edge] += lam * (M[~edge] - G[~edge])
G = G0 + np.clip(G - G0, -0.004, 0.004)
print('legs: surface smoothed, largest move %.1f mm' % (np.abs(G - G0).max() * 1000))
_lpr['attributes']['POSITION'] = add(G[lg].astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
_lpr['attributes']['COLOR_0'] = add(lin[lg], 'VEC3', 5126, target=34962); _lpr['attributes'].pop('TEXCOORD_0', None)
J['materials'].append({'name': 'leg_skin_smooth', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}, 'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_touchup': 'legs: smooth skin colour (Edgar 2026-11-30)'}})
_lpr['material'] = len(J['materials']) - 1
# the under-body's thighs show through the ragged hem of the shorts: give them the same smooth leg skin
_bnd, _bpr = prim_of('body__base_1')
BP = acc(F, Fb, _bpr['attributes']['POSITION']); BI = acc(F, Fb, _bpr['indices']).reshape(-1, 3)
_th = BP[BI][:, :, 1].max(1) < 0.72
# Edgar 2026-11-30 12:10 ("His legs still need to be fixed"): the photo leg shell (body__base) ends in a torn edge just above
# the knees and was lighter than the under-body below the shorts, so it is left out: the legs are the under-body's own
# smooth legs, all in one even skin tone (his face skin), with a soft light baked in like the unlit face photo
_bn = np.zeros((len(BP), 3)); _fn = np.cross(BP[BI[:, 1]] - BP[BI[:, 0]], BP[BI[:, 2]] - BP[BI[:, 0]])
for _k in range(3): np.add.at(_bn, BI[:, _k], _fn)
_bn /= np.maximum(np.linalg.norm(_bn, axis=1, keepdims=True), 1e-12)
_Lt = np.array([0.2, 0.55, 0.8]); _Lt /= np.linalg.norm(_Lt)
_sh = 0.80 + 0.26 * np.clip(_bn @ _Lt, 0, 1) + 0.06 * np.clip(_bn[:, 1], -1, 1)
_bc = (SKIN[None, :] * 1.02 * _sh[:, None]).astype(np.float32)
_thigh = {'attributes': {**_bpr['attributes'], 'COLOR_0': add(_bc, 'VEC3', 5126, target=34962)}, 'indices': add(BI[_th].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': _lpr['material']}
_thigh['attributes'].pop('TEXCOORD_0', None)
_bpr['indices'] = add(BI[~_th].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
J['meshes'][_bnd['mesh']]['primitives'].append(_thigh); print('under-body thighs in leg skin:', int(_th.sum()), 'triangles')
# --- bald Cohen and his hair on its own layer (Edgar 2026-11-30 12:07 "His hair is supposed to be on a layer also so that
# you can change the characters hairdos", 12:10 "the base should be a bald Cohen, and then the hairdos should go on top of the
# bald scalp"). No bald Cohen file was ever made, so it is built here from the talking head: the hair is found by its colour
# (yellow-brown against his red-brown skin) and place, a skull is fitted under it (an egg-shaped ellipsoid through the skin
# round the hair, inside the hair by its thickness), the hair points go down onto it with a smooth hairline, and the scalp is
# painted his own skin. His own hair (the same points, colours and face shapes as before) becomes the node hair__own, so the
# head is bald with nothing worn, and his hair, the buzz cut, the beanie or the cap go on top. tools/cohen_hair_split.py
import sys as _sys
_sys.path.insert(0, os.path.dirname(__file__))
import cohen_hair_split as CHS, subprocess as _sp, tempfile as _tf
HAIR_KEEP = float(os.environ.get('HAIR_KEEP', '0.66'))
_R = CHS.split(HPOS, HCOL, HIDX); _ref, _GCB, _Z = CHS.bald_colours(_R, HIDX)
_g = _R['g']; _hairv = _R['hair'][_g]; _H = (_R['hair'] | _R['ringc'] | _Z)[_g]
_PB = _R['GB'][_g].astype(np.float32); _CB = np.clip(_GCB[_g], 0, 1).astype(np.float32)
# review 2026-11-30 ("the forehead and temples show blotchy, darker scan patches where the hair used to be", "a hard seam
# where the scalp meets the face"): over the scalp and the skin round the old hairline (not the brows and eyes), lift colours
# darker than his forehead skin towards it and blend them over ~1 cm, so the bald head is one even skin from face to crown
from scipy.spatial import cKDTree as _KDs
_lumf = lambda c: c @ np.array([0.2126, 0.7152, 0.0722], np.float32)
_ref3 = np.asarray(_ref[:3], np.float32); _dh = _KDs(_PB[_hairv]).query(_PB)[0] if _hairv.any() else np.full(len(_PB), 1.0)
_reg = ((_dh < 0.035) | _hairv) & (_PB[:, 1] > 1.402) & ~((_PB[:, 2] > 0.03) & (_PB[:, 1] < 1.418) & (np.abs(_PB[:, 0] + 0.005) < 0.06))
_w = np.where(_hairv, 1.0, np.clip(1.4 - _dh / 0.025, 0, 1)) * _reg
_lc, _lr = _lumf(_CB), float(_lumf(_ref3[None])[0])
_dark = np.clip((_lr * 0.97 - _lc) / (0.25 * _lr), 0, 1) * _w
_CB = _CB + (_ref3[None] * (_lc / max(_lr, 1e-3)).clip(0.9, 1.1)[:, None] - _CB) * (0.85 * _dark)[:, None]
_kt = _KDs(_PB); _iw = np.where(_w > 0.05)[0]
for _ in range(3):
    _nb = _kt.query_ball_point(_PB[_iw], 0.006); _CB2 = _CB.copy()
    for _j, _ix in zip(_iw, _nb): _CB2[_j] = _CB[_ix].mean(0)
    _CB = _CB + (_CB2 - _CB) * (0.7 * _w)[:, None]
_CB = np.clip(_CB, 0, 1).astype(np.float32)
print('bald scalp tone evened on', int((_w > 0.05).sum()), 'points,', int((_dark > 0.1).sum()), 'dark ones lifted')
# thin the scalp under the hair (smooth skin needs far fewer triangles than hair); its edge with the face stays locked
_dist = _R['dist'][_g]; _cand = (_hairv[HIDX].all(1)) & (_dist[HIDX].min(1) > 0.004)
_lock = np.ones(len(HPOS), np.uint8); _lock[np.unique(HIDX[_cand])] = 0; _lock[np.unique(HIDX[~_cand])] = 1
_ci = HIDX[_cand].reshape(-1).astype(np.uint32)
with _tf.TemporaryDirectory() as _td:
    _fi = os.path.join(_td, 'in.bin'); _fo = os.path.join(_td, 'out.bin')
    _hdr = struct.pack('<IIff', len(_PB), len(_ci), 0.18, 0.01); _pad = b'\0' * ((4 - (len(_PB)) % 4) % 4)
    open(_fi, 'wb').write(_hdr + _PB.tobytes() + _lock.tobytes() + _pad + _ci.tobytes())
    _sp.run(['node', os.path.join(os.path.dirname(__file__), 'simplify_locked.mjs'), _fi, _fo], check=True)
    _si = np.frombuffer(open(_fo, 'rb').read(), np.uint32).reshape(-1, 3).astype(np.int64)
_HIDX2 = np.concatenate([HIDX[~_cand], _si])
_hpr['attributes']['POSITION'] = add(_PB, 'VEC3', 5126, minmax=True, target=34962)
_hpr['attributes']['COLOR_0'] = add(_CB, 'VEC3', 5126, target=34962)
_hpr['indices'] = add(_HIDX2.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
print('bald head:', int(_R['hair'].sum()), 'hair points onto the skull,', len(HIDX), '->', len(_HIDX2), 'head triangles (scalp thinned)')
# his own hair: the head triangles that carry hair colour, at their own places (a hair's breadth out, so they sit on the scalp)
_ht = HIDX[_H[HIDX].any(1)]; _hv = np.unique(_ht); _rm = -np.ones(len(HPOS), np.int64); _rm[_hv] = np.arange(len(_hv))
_c0 = _R['skull'][0]; _q = HPOS[_hv] - _c0; _q /= np.linalg.norm(_q, axis=1, keepdims=True)
_HP = (HPOS[_hv] + _q * 0.0012).astype(np.float32)
# review 2026-11-30 (Claude: "a pointed horn-like tuft sticks up and out at the back of the crown"): a scan spike. Points
# that stand out of the hair around them (median over ~4 cm of directions) are pulled back to that surface
from scipy.spatial import cKDTree as _KDh
_r = np.linalg.norm(HPOS[_hv] - _c0, axis=1); _kh = _KDh(_q); _sub = np.random.default_rng(3).choice(len(_q), min(2500, len(_q)), replace=False)
_ms = np.array([np.median(_r[ix]) for ix in _kh.query_ball_point(_q[_sub], 0.30)]); _w8, _n8 = _KDh(_q[_sub]).query(_q, 8)
_w8 = 1 / np.maximum(_w8, 1e-4); _med = (_ms[_n8] * _w8).sum(1) / _w8.sum(1)
_over = _r - _med; _lim = 0.007
_tuft = _over > _lim
_newr = np.where(_tuft, _med + _lim * np.tanh(_over / _lim) * 0.6 + 0.0, _r)
_HP = (_c0 + _q * (_newr + 0.0012)[:, None]).astype(np.float32)
print('hair tuft points pulled in:', int(_tuft.sum()), 'max stood out', round(float(_over.max()), 4))
_jj = np.zeros((len(_hv), 4), np.int64); _jj[:, 0] = ji['head']; _ww = np.zeros((len(_hv), 4), np.float32); _ww[:, 0] = 1; _jq2, _wq2 = pack(_jj, _ww)
_htg = []
for t in _hpr['targets']:
    D = accs(F, Fb, t['POSITION'])[_hv].astype(np.float32); nz = np.where(np.abs(D).max(1) > 1e-7)[0].astype(np.uint32)
    if not len(nz): nz = np.array([0], np.uint32)
    J['accessors'].append({'componentType': 5126, 'count': len(_hv), 'type': 'VEC3', 'min': [float(v) for v in D.min(0)], 'max': [float(v) for v in D.max(0)],
                           'sparse': {'count': int(len(nz)), 'indices': {'bufferView': view(nz.tobytes()), 'componentType': 5125}, 'values': {'bufferView': view(np.ascontiguousarray(D[nz]).tobytes())}}})
    _htg.append({'POSITION': len(J['accessors']) - 1})
# thinned a third (colour-aware, the open edge kept) so Cohen stays under his 500,000-triangle full-detail limit
_hc3 = np.ascontiguousarray(HCOL[_hv, :3].astype(np.float32)) ** (1 / 2.2); _hl = _rm[_ht].reshape(-1).astype(np.uint32)
with _tf.TemporaryDirectory() as _td:
    _fi = os.path.join(_td, 'in.bin'); _fo = os.path.join(_td, 'out.bin'); _pad = b'\0' * ((4 - len(_HP) % 4) % 4)
    open(_fi, 'wb').write(struct.pack('<IIff', len(_HP), len(_hl), HAIR_KEEP, 0.004) + _HP.tobytes() + np.zeros(len(_HP), np.uint8).tobytes() + _pad + _hl.tobytes() + struct.pack('<I', 3) + _hc3.tobytes())
    _sp.run(['node', os.path.join(os.path.dirname(__file__), 'simplify_locked.mjs'), _fi, _fo], check=True)
    _ht = _hv[np.frombuffer(open(_fo, 'rb').read(), np.uint32).reshape(-1, 3).astype(np.int64)]
_hmat = copy.deepcopy(J['materials'][_hpr['material']]); _hmat['name'] = 'hair_own'; _hmat.setdefault('extras', {})['mf_touchup'] = 'his own hair on its own layer (Edgar 2026-11-30)'
J['materials'].append(_hmat)
J['meshes'].append({'name': 'hair__own', 'primitives': [{'attributes': {'POSITION': add(_HP, 'VEC3', 5126, minmax=True, target=34962), 'COLOR_0': add(HCOL[_hv, :3].astype(np.float32), 'VEC3', 5126, target=34962),
    'JOINTS_0': add(_jq2, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(_wq2, 'VEC4', 5121, normalized=True, target=34962)}, 'indices': add(_rm[_ht].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963),
    'material': len(J['materials']) - 1, 'targets': _htg}], 'extras': copy.deepcopy(J['meshes'][_hnd['mesh']].get('extras', {}))}
)
J['nodes'].append({'name': 'hair__own', 'mesh': len(J['meshes']) - 1, 'skin': 0, 'extras': {'mf_vc_tint': True}})
HAIR_NODE = len(J['nodes']) - 1; HEAD_NODE = J['nodes'].index(_hnd)
print('hair__own:', len(_hv), 'points', len(_ht), 'triangles, with the', len(_htg), 'face shapes')
_lining('top__photo', ratio=float(os.environ.get('LINING_KEEP', '0.08')))
# review 2026-11-30 (Claude: "in the unpainted close-ups the collar and shoulders carry beige and skin-coloured photo
# blotches"): the hoodie shares the scan's texture atlas with his skin, and its UVs reach skin and hair patches and the black
# padding between them. The hoodie gets its own copy (2048 px JPEG): black padding filled from the cloth around it, colour
# taken out (it is a grey hoodie) and lightness that strays far from the cloth around it pulled back
def _hoodie_texture(name='top__photo', S=2048):
    from PIL import Image as _Im, ImageFilter as _IF; import io as _io
    nd = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == name); prims = J['meshes'][nd['mesh']]['primitives']
    m0 = J['materials'][prims[0]['material']]; ti = m0['pbrMetallicRoughness']['baseColorTexture']['index']
    bv = F['bufferViews'][F['images'][F['textures'][ti]['source']]['bufferView']]
    img = np.asarray(_Im.open(_io.BytesIO(bytes(Fb[bv.get('byteOffset', 0): bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGB').resize((S, S), _Im.LANCZOS), np.float32) / 255
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    ok = (lum > 0.10).astype(np.float32)
    from scipy.ndimage import gaussian_filter as _gf
    def blur(a, r): return _gf(a.astype(np.float32), r)
    fill = blur(lum * ok, 18) / np.maximum(blur(ok, 18), 1e-3)
    L = np.where(ok > 0, lum, fill)
    loc = blur(L, 10); dev = L - loc; L = loc + np.clip(dev, -0.10, 0.10) * 0.8 + 0.2 * np.clip(dev, -0.04, 0.04)   # keep the knit, lose the blotches
    sel = (acc(J, B, prims[0]['attributes']['TEXCOORD_0']) * (S - 1)).astype(int).clip(0, S - 1)
    tint = img[sel[:, 1], sel[:, 0]]; tint = tint[(tint.max(1) - tint.min(1)) < 0.06].mean(0); tint = tint / max(tint @ [0.2126, 0.7152, 0.0722], 1e-3)   # the cloth's own grey-blue
    out = np.clip(L[..., None] * tint[None, None, :], 0, 1)
    buf = _io.BytesIO(); _Im.fromarray((out * 255).astype(np.uint8)).save(buf, 'JPEG', quality=88)
    J['images'].append({'bufferView': view(buf.getvalue()), 'mimeType': 'image/jpeg', 'name': 'hoodie_clean'})
    J['textures'].append({'source': len(J['images']) - 1, **({'sampler': J['textures'][ti]['sampler']} if 'sampler' in J['textures'][ti] else {})})
    m = copy.deepcopy(m0); m['name'] = 'hoodie_cloth'; m['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(J['textures']) - 1}
    J['materials'].append(m)
    for q in prims: q['material'] = len(J['materials']) - 1
    print('hoodie texture: own copy', S, 'px,', len(buf.getvalue()) // 1024, 'KB, tint', np.round(tint, 3).tolist())
_hoodie_texture()
# review 2026-11-30 ("a dark grey band stays between the hoodie hem and the shorts"): the shorts' waistband is its own
# near-black material, shown lit, so it read grey against the photo shorts. Give it the shorts' own colour, unlit like them
def _band():
    from PIL import Image as _Im; import io as _io
    bn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo'); q = J['meshes'][bn['mesh']]['primitives'][0]
    ti = J['materials'][q['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; bv = F['bufferViews'][F['images'][F['textures'][ti]['source']]['bufferView']]
    img = np.asarray(_Im.open(_io.BytesIO(bytes(Fb[bv.get('byteOffset', 0): bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGB').resize((512, 512)), np.float32) / 255
    uv = (acc(J, B, q['attributes']['TEXCOORD_0']) * 511).astype(int).clip(0, 511); c = img[uv[:, 1], uv[:, 0]]
    c = np.median(c[(c @ [0.2126, 0.7152, 0.0722]) > 0.02], 0); lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    for m in J['materials']:
        if m.get('name') == 'shorts_band':
            m['pbrMetallicRoughness']['baseColorFactor'] = [float(v) for v in lin] + [1.0]; m['extensions'] = {'KHR_materials_unlit': {}}
    print('shorts waistband in the shorts colour', np.round(c, 3).tolist())
_band()
# review 2026-11-30 ("the shoes are ... visibly faceted, with banding on the sides", "the sock cuff tops are ragged and
# jagged"): Taubin-smooth the shoe uppers, soles and socks (no shrinking; the edges where the pieces meet stay put), and give
# each sock top a clean, level edge
def _smooth_shoes(iters=10, cap=0.003):
    for q in [q for x in J['nodes'][:len(F['nodes'])] if x.get('name', '').startswith('shoes__photo') and x.get('mesh') is not None for q in J['meshes'][x['mesh']]['primitives']]:
        mn = J['materials'][q['material']].get('name', '')
        P = acc(J, B, q['attributes']['POSITION']).astype(np.float64); I = acc(J, B, q['indices']).reshape(-1, 3).astype(np.int64)
        g, ng, e = welded(P, I); G = np.zeros((ng, 3)); cnt = np.bincount(g, minlength=ng).astype(float); np.add.at(G, g, P); G /= cnt[:, None]; G0 = G.copy()
        W = g[I]; ed = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); ed = ed[ed[:, 0] != ed[:, 1]]
        k2, c2 = np.unique(np.sort(ed, 1), axis=0, return_counts=True); edge = np.zeros(ng, bool); edge[k2[c2 == 1].ravel()] = True
        tops = 0
        if 'sock' in mn:
            Wv = W[(W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])]
            loops = sorted([L for L in ordered_loops(Wv) if len(L) > 20], key=lambda L: -G[L, 1].mean())[:2]
            for L in loops:
                Q = G[L].copy(); ym = np.percentile(Q[:, 1], 30)
                for _ in range(20): Q = 0.5 * Q + 0.25 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0))
                Q[:, 1] = np.minimum(Q[:, 1], ym) * 0.8 + Q[:, 1] * 0.2   # trim the ragged tops down to one level
                G[L] = Q; edge[L] = True; tops += 1
        for _ in range(iters):
            for lam in (0.5, -0.53):
                M = nb_mean(G, e, ng); G[~edge] += lam * (M[~edge] - G[~edge])
        G = G0 + np.clip(G - G0, -cap, cap)
        q['attributes']['POSITION'] = add(G[g].astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
        print('shoes:', mn, 'smoothed, largest move %.1f mm' % (np.abs(G - G0).max() * 1000), ('sock tops levelled: %d' % tops) if tops else '')
_smooth_shoes()
# --- moves: A's eight clips, and a Flip ---
for an in A['animations']:
    sm = []; ch = []
    for s in an['samplers']: sm.append({'input': add(acc(A, Ab, s['input']), 'SCALAR', 5126, minmax=True), 'output': add(acc(A, Ab, s['output']), A['accessors'][s['output']]['type'], 5126), 'interpolation': s.get('interpolation', 'LINEAR')})
    for c in an['channels']:
        if c['target']['node'] in nm: ch.append({'sampler': c['sampler'], 'target': {'node': nm[c['target']['node']], 'path': c['target']['path']}})
    J['animations'].append({'name': an['name'], 'samplers': sm, 'channels': ch})
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz])
qinv = lambda q: np.array([-q[0], -q[1], -q[2], q[3]])
def qx(deg): h = math.radians(deg) / 2; return np.array([math.sin(h), 0, 0, math.cos(h)])
par = {}
for i in keep:
    for c in A['nodes'][i].get('children', []): par[c] = i
def rest(i): return np.array(A['nodes'][i].get('rotation', [0, 0, 0, 1]), float)
def world(i): return qmul(world(par[i]), rest(i)) if i in par and par[i] in keep else rest(i)
byname = {A['nodes'][i]['name']: i for i in jn}
def local(name, D):   # a turn D about the model's own axes, applied at this bone in its rest frame
    i = byname[name]; W = world(i); return qmul(rest(i), qmul(qinv(W), qmul(D, W)))
def make_clip(clip, T, K):   # keyframed move on the rig: K holds degrees per key time T (hips turn about X, y lift in metres)
    def at(k, t):
        v = K.get(k, [0] * len(T))
        for s in range(len(T) - 1):
            if t <= T[s + 1]: u = (t - T[s]) / (T[s + 1] - T[s]); u = u * u * (3 - 2 * u); return v[s] + (v[s + 1] - v[s]) * u
        return v[-1]
    fps = 30; ts = np.arange(0, int(T[-1] * fps) + 1) / fps; sm = []; ch = []
    inp = add(ts.astype(np.float32).reshape(-1, 1), 'SCALAR', 5126, minmax=True)
    for name in names:
        Q = []
        for t in ts:
            if name == 'hips': q = local('hips', qx(at('flip', t)))
            elif name.startswith('thigh'): q = local(name, qx(at('thigh', t)))
            elif name.startswith('shin'): q = local(name, qx(at('shin', t)))
            elif name.startswith('upperarm'): q = local(name, qx(at('arm', t)))
            elif name in ('spine', 'chest'): q = local(name, qx(at('spine', t) / 2))
            elif name.startswith('foot'): q = local(name, qx(at('foot', t)))
            else: q = rest(byname[name])
            if Q and np.dot(Q[-1], q) < 0: q = -q
            Q.append(q / np.linalg.norm(q))
        sm.append({'input': inp, 'output': add(np.array(Q, np.float32), 'VEC4', 5126), 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sm) - 1, 'target': {'node': nm[byname[name]], 'path': 'rotation'}})
    h0 = np.array(A['nodes'][byname['hips']]['translation'], float)
    tr = np.array([h0 + [0, at('y', t), 0] for t in ts], np.float32)
    sm.append({'input': inp, 'output': add(tr, 'VEC3', 5126), 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sm) - 1, 'target': {'node': hips, 'path': 'translation'}})
    J['animations'].append({'name': clip, 'samplers': sm, 'channels': ch})
make_clip('flip', [0, .25, .42, .58, .78, .98, 1.15, 1.35],
          {'flip': [0, 0, -25, -130, -270, -345, -360, -360], 'y': [0, -.12, .28, .5, .45, .15, -.08, 0], 'thigh': [0, -70, -10, -110, -120, -60, -55, 0],
           'shin': [0, 100, 10, 125, 130, 60, 70, 0], 'arm': [0, 40, -160, -70, -50, -100, -30, 0], 'spine': [0, 15, -10, 30, 35, 15, 10, 0], 'foot': [0, -20, 30, 20, 20, 0, -10, 0]})
# Jump (Edgar 2026-11-30: walking, jumping, running, sitting): crouch, spring up with the arms, land soft
make_clip('jump', [0, .28, .45, .62, .8, .98, 1.2],
          {'y': [0, -.13, .02, .3, .12, -.1, 0], 'thigh': [0, -65, -5, -25, -15, -55, 0], 'shin': [0, 95, 5, 40, 20, 80, 0],
           'arm': [0, 35, -150, -120, -60, 25, 0], 'spine': [0, 20, -6, 0, 0, 18, 0], 'foot': [0, -15, 35, 10, 5, -10, 0]})
# Cheer (review 2026-11-30, Claude: "the raised hand passes into or right against the side of the head"): the clip came from
# another body with a narrower head. Each frame, if a hand comes within 21 cm of the middle of his head, the whole arm is
# turned away from the head about the shoulder (in the world, then put back into the arm's own frame); the elbow keeps its bend
def _fix_cheer(clip='cheer', min_d=0.21):
    an = next(a for a in J['animations'] if a['name'] == clip)
    par_ = {}
    for i, nd in enumerate(J['nodes']):
        for c in nd.get('children', []): par_[c] = i
    nid = {J['nodes'][i]['name']: i for i in range(len(J['nodes']))}
    ch = {(c['target']['node'], c['target']['path']): an['samplers'][c['sampler']] for c in an['channels']}
    def samp(sp, t):
        T = acc(J, B, sp['input']).reshape(-1); V = acc(J, B, sp['output']); V = V.reshape(len(T), -1)
        k = np.searchsorted(T, t); k = min(max(k, 1), len(T) - 1); u = np.clip((t - T[k - 1]) / max(T[k] - T[k - 1], 1e-6), 0, 1)
        a_, b_ = V[k - 1].astype(float), V[k].astype(float)
        if len(a_) == 4 and np.dot(a_, b_) < 0: b_ = -b_
        v = a_ + (b_ - a_) * u; return v / np.linalg.norm(v) if len(v) == 4 else v
    def qm(q):
        x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    def mq(M):
        w = math.sqrt(max(1e-12, 1 + M[0, 0] + M[1, 1] + M[2, 2])) / 2
        return np.array([(M[2, 1] - M[1, 2]) / (4 * w), (M[0, 2] - M[2, 0]) / (4 * w), (M[1, 0] - M[0, 1]) / (4 * w), w])
    def trs(i, t, over=None):
        nd = J['nodes'][i]
        T_ = samp(ch[(i, 'translation')], t) if (i, 'translation') in ch else np.array(nd.get('translation', [0, 0, 0]), float)
        q = over if over is not None else (samp(ch[(i, 'rotation')], t) if (i, 'rotation') in ch else np.array(nd.get('rotation', [0, 0, 0, 1]), float))
        S_ = samp(ch[(i, 'scale')], t) if (i, 'scale') in ch else np.array(nd.get('scale', [1, 1, 1]), float)
        M = np.eye(4); M[:3, :3] = qm(q) * S_; M[:3, 3] = T_; return M
    def W(i, t, over={}):
        M = trs(i, t, over.get(i)); return W(par_[i], t, over) @ M if i in par_ else M
    moved = 0
    for side in ('L', 'R'):
        ua = nid['upperarm.' + side]; sp = ch.get((ua, 'rotation'))
        if sp is None: continue
        Ts = acc(J, B, sp['input']).reshape(-1); Q = acc(J, B, sp['output']).reshape(len(Ts), 4).astype(float).copy()
        hd = nid['head']; hand = nid['hand.' + side]
        for k, t in enumerate(Ts):
            for _ in range(6):
                over = {ua: Q[k]}
                C = (W(hd, t) @ np.array([0, 0.10, 0.015, 1]))[:3]
                H = (W(hand, t, over) @ np.array([0, 0.07, 0, 1]))[:3]
                Sh = W(ua, t, over)[:3, 3]; d = np.linalg.norm(H - C)
                if d >= min_d: break
                a_ = H - Sh; b_ = C - Sh; ax = np.cross(b_, a_); n_ = np.linalg.norm(ax)
                if n_ < 1e-6: break
                ax /= n_; ang = min(0.25, (min_d - d) / max(np.linalg.norm(a_), 0.1) * 1.2)
                D = qm(np.r_[ax * math.sin(ang / 2), math.cos(ang / 2)])   # turns the arm away from the head
                Pw = W(par_[ua], t)[:3, :3]; Pw = Pw / np.linalg.norm(Pw, axis=0)
                Lm = qm(Q[k]); Q[k] = mq(Pw.T @ D @ Pw @ Lm); Q[k] /= np.linalg.norm(Q[k]); moved += 1
        for k in range(1, len(Q)):
            if np.dot(Q[k - 1], Q[k]) < 0: Q[k] = -Q[k]
        sp['output'] = add(Q.astype(np.float32), 'VEC4', 5126)
    print('cheer: arm turned away from the head on', moved, 'steps')
_fix_cheer()
# Talk: the body's talk move also moves his mouth (the spoken-line face clip joined in); Idle blinks
def join(dst, src):
    D = next(a for a in J['animations'] if a['name'] == dst); S = next(a for a in J['animations'] if a['name'] == src); k = len(D['samplers'])
    D['samplers'] += S['samplers']; D['channels'] += [{'sampler': c['sampler'] + k, 'target': c['target']} for c in S['channels']]
join('talk', 'talk_spoken_line'); join('idle', 'blink')
for _an in J['animations']:   # the hair follows every face shape the head makes (brows, talking)
    _an['channels'] += [{'sampler': c['sampler'], 'target': {'node': HAIR_NODE, 'path': 'weights'}} for c in list(_an['channels']) if c['target']['node'] == HEAD_NODE and c['target']['path'] == 'weights']
# --- layers for the Workbench closet ---
LAY = {'hair': ('hair', 'own', 'His own hair'), 'top': ('top', 'photo', 'Grey hoodie'), 'bottoms': ('bottoms', 'photo', 'Black shorts'), 'shoes': ('shoes', 'photo', 'Black sneakers'), 'hands': ('hands', 'base', 'Hands'), 'body': ('body', 'base', 'Body')}
groups = {}; roots = []
for i in [x for x in J['scenes'][0]['nodes'] if J['nodes'][x].get('name') != 'body__base'] + [NECK, HAIR_NODE]:
    nmn = J['nodes'][i].get('name', ''); k = nmn.split('__')[0]
    if nmn in NECK_PATCHES: continue
    if nmn == 'top__neckskin': k = 'body'
    if k in LAY:
        if k not in groups:
            L, o, lab = LAY[k]; J['nodes'].append({'name': k + '__' + o, 'children': [], 'extras': {'mf_layer': L, 'mf_option': o, 'mf_label': lab, 'mf_default': True}}); groups[k] = len(J['nodes']) - 1; roots.append(groups[k])
        J['nodes'][groups[k]]['children'].append(i)
    else: roots.append(i)
J['scenes'][0]['nodes'] = [rig_new] + roots
J['scenes'][0]['extras'] = {**J['scenes'][0].get('extras', {}), 'rig': {'made': 'tools/build_cohen_talk.py', 'type': 'humanoid', 'from': 'cohen_layers_v1 rig + cohen_full13_talking body'}}
# The talking file stays where it is (owner-review, PR #535): its meshes, face shapes and texture are read from it as a
# second buffer, so this GLB only holds the rig, the weights, the moves and the bald cap (a few MB instead of 40).
# relative to models/data/: node tools read it beside the file; pages one folder deep (/workbench/, /models/) reach /owner-review/...
SRC_URI = '../../owner-review/cohen-ears9/cohen_full13_talking.glb'
_raw = open(os.path.join(ROOT, 'models', 'data', SRC_URI), 'rb').read(); _bin0 = 20 + struct.unpack('<I', _raw[12:16])[0] + 8
nF = len(F['bufferViews']); assert len(Fb) % 4 == 0
for k, v in enumerate(J['bufferViews']):
    if k < nF: v['buffer'] = 1; v['byteOffset'] = v.get('byteOffset', 0) + _bin0
    else: v['byteOffset'] -= len(Fb)
B = B[len(Fb):]
while len(B) % 4: B.append(0)
import hashlib
J['buffers'] = [{'byteLength': len(B)}, {'uri': SRC_URI, 'byteLength': len(_raw), 'extras': {'sha256': hashlib.sha256(_raw).hexdigest(), 'note': 'the approved talking Cohen file (owner-review); do not change it without rebuilding cohen_talk_v1'}}]
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = os.path.join(ROOT, 'models/data/cohen_talk_v1.glb')
with open(out, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B))); f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js); f.write(struct.pack('<I4s', len(B), b'BIN\x00')); f.write(B)
print('wrote', out, os.path.getsize(out) // 1024, 'KB')
# pack the rig, weights and moves with meshopt (needs `npm i meshoptimizer`; MESHOPT_FROM=<folder with node_modules>)
import subprocess
subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'meshopt_views.mjs'), out, out], check=True)
print('packed', os.path.getsize(out) // 1024, 'KB')
