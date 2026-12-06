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
# review 2026-11-30 round 3 (Claude: "grey streaky patches run down the throat into the collar"; Gemini: "jagged edges and
# torn polygons where the neck meets the collar"): smoothing only the collar's edge left the scan's thin flaps next to it
# standing up into the throat. Relax the cloth within ~5 rings of the neck openings (the edge itself stays where it is) and,
# at the front, keep it from rising more than 3 mm above the edge at the same place round the neck
def _collar_relax(name='top__photo', rings=5, iters=15, rise=0.003):
    nd = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == name); p = J['meshes'][nd['mesh']]['primitives'][0]
    P = acc(J, B, p['attributes']['POSITION']).astype(np.float64); I = acc(J, B, p['indices']).reshape(-1, 3).astype(np.int64)
    g, ng, e = welded(P, I); G = np.zeros((ng, 3)); np.add.at(G, g, P); G /= np.bincount(g, minlength=ng)[:, None]
    W = g[I]; ed = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); ed = ed[ed[:, 0] != ed[:, 1]]
    k2, c2 = np.unique(np.sort(ed, 1), axis=0, return_counts=True); bnd = np.zeros(ng, bool); bnd[k2[c2 == 1].ravel()] = True
    ax = np.array([-0.0047, -0.01]); r = np.hypot(G[:, 0] - ax[0], G[:, 2] - ax[1])
    seed = bnd & (G[:, 1] > 1.18) & (r < 0.13); reg = seed.copy()
    for _ in range(rings):
        nb = np.zeros(ng, bool); nb[e[reg[e[:, 0]], 1]] = True; nb[e[reg[e[:, 1]], 0]] = True; reg |= nb
    mv = reg & ~bnd; G0 = G.copy()
    for _ in range(iters):
        for lam in (0.6, -0.62):
            M = nb_mean(G, e, ng); G[mv] += lam * (M[mv] - G[mv])
    # the edge height round the neck (front half), by angle
    sa = np.arctan2(G[seed, 0] - ax[0], G[seed, 2] - ax[1]); sy = G[seed, 1]; o = np.argsort(sa); sa, sy = sa[o], sy[o]
    a = np.arctan2(G[:, 0] - ax[0], G[:, 2] - ax[1]); h = np.interp(a, sa, sy, period=2 * np.pi)
    front = mv & (G[:, 2] > ax[1] + 0.01) & (G[:, 1] > h + rise); G[front, 1] = h[front] + rise
    G = G0 + np.clip(G - G0, -0.012, 0.012)
    p['attributes']['POSITION'] = add(G[g].astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    print('collar relaxed:', int(mv.sum()), 'points near the neck openings,', int(front.sum()), 'flaps at the front brought down to the edge')
_collar_relax()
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
    # point outward: away from the body under the hoodie. (Round 3 used "away from his middle", which is wrong on the arms:
    # the inner side of each sleeve faces his middle, so the lining came out through the sleeves and showed in the Cheer.)
    from scipy.spatial import cKDTree as _KDl
    _bp = np.concatenate([acc(J, B, prim_of(n)[1]['attributes']['POSITION']) for n in ('body__base_1', 'hands__base')]).astype(np.float64)
    _d, _ix = _KDl(_bp).query(G); _o = G - _bp[_ix]; _o /= np.maximum(np.linalg.norm(_o, axis=1, keepdims=True), 1e-9)
    ctr = np.array([-0.0047, 0, -0.01]); _rad = (G - ctr) * [1, 0, 1]; _rad /= np.maximum(np.linalg.norm(_rad, axis=1, keepdims=True), 1e-9)
    _o = np.where((_d < 0.06)[:, None], _o, _rad)   # far from the body (the hood) keep "away from his middle"
    N[(N * _o).sum(1) < 0] *= -1
    with _tf.TemporaryDirectory() as td:
        fi = os.path.join(td, 'i.bin'); fo = os.path.join(td, 'o.bin'); wi = W.reshape(-1).astype(np.uint32)
        lock = np.zeros(ng, np.uint8); pad = b'\0' * ((4 - ng % 4) % 4)
        open(fi, 'wb').write(struct.pack('<IIff', ng, len(wi), ratio, 0.02) + G.tobytes() + lock.tobytes() + pad + wi.tobytes())
        _sp.run(['node', os.path.join(os.path.dirname(__file__), 'simplify_locked.mjs'), fi, fo], check=True)
        LI = np.frombuffer(open(fo, 'rb').read(), np.uint32).reshape(-1, 3).astype(np.int64)
    # no lining within 2.5 cm of the neck openings: there the cloth turns over and the lining showed above the collar edge
    _ed = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); _k2, _c2 = np.unique(np.sort(_ed, 1), axis=0, return_counts=True)
    _bv = np.unique(_k2[_c2 == 1].ravel()); _bv = _bv[(G[_bv, 1] > 1.18) & (np.hypot(G[_bv, 0] + 0.0047, G[_bv, 2] + 0.01) < 0.13)]
    if len(_bv):
        _near = _KDl(G[_bv]).query(G[LI].mean(1))[0] < 0.025; print('lining: left out near the neck', int(_near.sum()), 'triangles'); LI = LI[~_near]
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
for k, (dy, sc) in enumerate([(0, 1.0), (-0.015, 0.95), (-0.035, 0.87), (-0.06, 0.81), (-0.085, 0.77)]):
    r = q.copy(); r[:, [0, 2]] = c[[0, 2]] + (q[:, [0, 2]] - c[[0, 2]]) * sc; r[:, 1] += dy
    # review round 3 ("the neck is not smooth, the head layer's edge is plainly visible"): the rings below the head's own
    # ragged edge are smoothed round the neck, more the deeper they go, so the neck below the jaw is a smooth column
    for _it in range(10 * k): r = 0.5 * r + 0.25 * (np.roll(r, 1, 0) + np.roll(r, -1, 0))
    if k: r[:, 1] = q[:, 1].mean() + dy + (r[:, 1] - q[:, 1].mean() - dy) * max(0.0, 1 - 0.3 * k)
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
    _ix = _TK.query_ball_point([math.cos(_na[_i]) * 0.05, math.sin(_na[_i]) * 0.05, NP[_i, 1]], 0.022)   # wide enough to bridge the slit at the back of the collar
    if not _ix: continue
    _lim = _tr[_ix].min() - 0.004
    if _nr[_i] > _lim:
        _f = max(_lim, 0.01) / _nr[_i]; NP[_i, [0, 2]] = _ax + (NP[_i, [0, 2]] - _ax) * _f; _moved += 1
print('neck kept inside the hoodie collar:', _moved, 'points moved in')
# at the back, below 3.5 cm under the head's edge, the neck is inside the hood: the hoodie's own collar band (below) is
# what shows there through the slit in the collar, so those deep rings are left out at the back
# round 5 (all three reviewers: "brown skin patches poke through the hoodie at the upper back under the hood"): the back of
# the collar has a gap between the hood and shoulder sheets, and the neck below the head's edge showed through it. At the
# back and sides (where the head's edge is already inside the hood) that part of the neck becomes the hoodie's own inside
# collar: the same surface, moving with his neck, but cloth (the hoodie's texture and paint)
_bkn = (NP[NI][:, :, 2].mean(1) - c[2]) < 0.02
_BKI = NI[_bkn]; NI = NI[~_bkn]; print('neck: back and sides become the inside of the collar,', int(_bkn.sum()), 'triangles')
# one-sided, facing out: from inside the hood (through the slit at the back of the collar) one saw the inside of the neck
# at the front; now that side is not drawn, and the inside of the hoodie shows there instead
_fnn = np.cross(NP[NI[:, 1]] - NP[NI[:, 0]], NP[NI[:, 2]] - NP[NI[:, 0]]); _cen = NP[NI].mean(1) - c
if (np.einsum('ij,ij->i', _fnn[:, [0, 2]], _cen[:, [0, 2]]) > 0).mean() < 0.5: NI = NI[:, ::-1]
_nm = copy.deepcopy(J['materials'][_hpr['material']]); _nm['name'] = 'neck_skin'; _nm['doubleSided'] = False; J['materials'].append(_nm)
NECK = new_node('body__neck_smooth', NP, NI, NC, _j, _w, len(J['materials']) - 1)
# review round 3 (Claude: "a pale grey patch shows at the top of the hood and collar on the red back view"): the back of the
# collar has a slit down into the hood, and through it one saw the neck below the collar (his skin, not painted). Give the
# hoodie the inside of its collar at the back: a band of cloth 4 mm outside the neck, from 2 cm below the head's edge down
# into the hood, part of the hoodie (its cloth, texture and paint, moving with it)
_bk = (q[:, 2] - c[2]) < 0.035; _ba = np.where(_bk)[0]
if len(_ba) > 8:
    _bb = np.r_[0, np.where(np.diff(_ba) > 1)[0] + 1]; _runs = np.split(_ba, _bb[1:]) if len(_bb) > 1 else [_ba]
    if len(_runs) > 1 and _bk[0] and _bk[-1]: _runs = [np.r_[_runs[-1], _runs[0]]] + _runs[1:-1]
    _run = max(_runs, key=len); _CP, _CI = [], []
    for k, (dy, sc) in enumerate([(-0.004, 1.0), (-0.03, 0.93), (-0.06, 0.86), (-0.09, 0.80)]):
        r = q[_run].copy(); r[:, [0, 2]] = c[[0, 2]] + (q[_run][:, [0, 2]] - c[[0, 2]]) * sc
        for _it in range(30): r[1:-1] = 0.5 * r[1:-1] + 0.25 * (r[:-2] + r[2:])
        rr = np.hypot(r[:, 0] - c[0], r[:, 2] - c[2]); r[:, [0, 2]] = c[[0, 2]] + (r[:, [0, 2]] - c[[0, 2]]) * ((rr + 0.004) / rr)[:, None]
        _yy = q[_run][:, 1].copy()
        for _it in range(20): _yy[1:-1] = 0.5 * _yy[1:-1] + 0.25 * (_yy[:-2] + _yy[2:])
        r[:, 1] = _yy + dy; _CP.append(r)   # round 5: follows the head's edge round the neck (it sat at one height)
    m_ = len(_run); _CP = np.concatenate(_CP)
    # round 5: always outside the neck it covers (smoothing had pulled it inside where the neck bulges at the side-back)
    _na2 = np.arctan2(NP[:, 0] - c[0], NP[:, 2] - c[2]); _nr2 = np.hypot(NP[:, 0] - c[0], NP[:, 2] - c[2])
    _NK = _KD(np.c_[np.cos(_na2) * 0.05, np.sin(_na2) * 0.05, NP[:, 1]]); _pushed = 0
    for _i in range(len(_CP)):
        _a = math.atan2(_CP[_i, 0] - c[0], _CP[_i, 2] - c[2]); _r0 = math.hypot(_CP[_i, 0] - c[0], _CP[_i, 2] - c[2])
        _ix = _NK.query_ball_point([math.cos(_a) * 0.05, math.sin(_a) * 0.05, _CP[_i, 1]], 0.02)
        if _ix:
            _need = _nr2[_ix].max() + 0.004
            if _need > _r0: _CP[_i, [0, 2]] = c[[0, 2]] + (_CP[_i, [0, 2]] - c[[0, 2]]) * (_need / _r0); _pushed += 1
    print('collar band: pushed out past the neck at', _pushed, 'points'); _CP = _CP.astype(np.float32)
    for k in range(3):
        for a in range(m_ - 1): _CI += [[k * m_ + a, k * m_ + a + 1, (k + 1) * m_ + a], [k * m_ + a + 1, (k + 1) * m_ + a + 1, (k + 1) * m_ + a]]
    _CI = np.array(_CI, np.int64); _CI = np.concatenate([_CI, _CI[:, ::-1]])
    _tnd, _tpr = prim_of('top__photo'); _TPp = acc(J, B, _tpr['attributes']['POSITION'])
    _ci2 = _KD(_TPp).query(_CP)[1]
    _cq = {'POSITION': add(_CP, 'VEC3', 5126, minmax=True, target=34962)}
    for _a in ('TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'):
        _v = acc(J, B, _tpr['attributes'][_a])[_ci2]; _src = J['accessors'][_tpr['attributes'][_a]]
        _cq[_a] = add(_v, _src['type'], _src['componentType'], normalized=bool(_src.get('normalized')), target=34962)
    J['meshes'][_tnd['mesh']]['primitives'].append({'attributes': _cq, 'indices': add(_CI.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': _tpr['material']})
    print('hoodie: inside of the collar at the back,', len(_CP), 'points', len(_CI), 'triangles')
_tnd, _tpr = prim_of('top__photo'); _TPp = acc(J, B, _tpr['attributes']['POSITION'])
_bu = np.unique(_BKI); _rb = -np.ones(len(NP), np.int64); _rb[_bu] = np.arange(len(_bu)); _bp2 = NP[_bu].astype(np.float32)
_buv = acc(J, B, _tpr['attributes']['TEXCOORD_0'])[_KD(_TPp).query(_bp2)[1]].astype(np.float32); _bjq, _bwq = pack(_j[_bu], _w[_bu])
J['meshes'][_tnd['mesh']]['primitives'].append({'attributes': {'POSITION': add(_bp2, 'VEC3', 5126, minmax=True, target=34962), 'TEXCOORD_0': add(_buv, 'VEC2', 5126, target=34962),
    'JOINTS_0': add(_bjq, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(_bwq, 'VEC4', 5121, normalized=True, target=34962)},
    'indices': add(np.concatenate([_rb[_BKI], _rb[_BKI][:, ::-1]]).reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': _tpr['material']})
print('hoodie: inside collar on the neck at the back,', len(_bu), 'points', 2 * len(_BKI), 'triangles')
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
# review round 3 (Claude: "in every back view a jagged, darker brown irregular patch shows where the head meets the neck";
# Gemini: "the back of the neck is lumpy, covered in blotchy, uncleaned scan artifacts"): below the hair at the back and
# sides the scan kept the shadow under his hair (luminance 0.02-0.09 against 0.17 for his skin). With no hair, or a hat,
# that showed as a dark ragged band. Lift it to his skin (a touch darker lower down, as a neck is in the shade of the
# jaw and the hood) and blend it, the ears and the face left as they are
_ear = (np.abs(_PB[:, 0] + 0.0047) > 0.052) & (_PB[:, 1] > 1.30)
_nape = (_PB[:, 2] < 0.035) & (_PB[:, 1] < 1.425) & ~_ear & ~_hairv
_wn = np.clip((1.425 - _PB[:, 1]) / 0.025, 0, 1) * np.clip((0.035 - _PB[:, 2]) / 0.03, 0, 1) * _nape
_shade = (0.90 + 0.08 * np.clip((_PB[:, 1] - 1.24) / 0.12, 0, 1))[:, None]
_tgt = _ref3[None] * _shade; _lc = _lumf(_CB); _lt = _lumf(_tgt)
_dk = np.clip((_lt * 0.98 - _lc) / (0.3 * _lt), 0, 1) * _wn
_CB = _CB + (_tgt - _CB) * _dk[:, None]
_iw = np.where(_wn > 0.05)[0]
for _ in range(4):
    _nb = _kt.query_ball_point(_PB[_iw], 0.007); _CB2 = _CB.copy()
    for _j, _ix in zip(_iw, _nb): _CB2[_j] = _CB[_ix].mean(0)
    _CB = _CB + (_CB2 - _CB) * (0.8 * _wn)[:, None]
_CB = np.clip(_CB, 0, 1).astype(np.float32)
print('nape: shadow under the old hair lifted on', int((_dk > 0.1).sum()), 'of', int((_wn > 0.05).sum()), 'points')
# the smooth neck under the head takes its colour from the head's (now even) lower edge; deeper rings only a little darker,
# so what shows inside the open hood reads as his neck, not a grey or brown patch
_col = _CB[L].copy(); _md = np.median(_col, 0); _far = np.linalg.norm(_col - _md, axis=1) > 0.08; _col[_far] = _md
for _ in range(8): _col = 0.5 * _col + 0.25 * (np.roll(_col, 1, 0) + np.roll(_col, -1, 0))
_NC = np.concatenate([_col * f for f in (1.0, 0.96, 0.90, 0.84, 0.78)]).astype(np.float32)
J['meshes'][J['nodes'][NECK]['mesh']]['primitives'][0]['attributes']['COLOR_0'] = add(_NC, 'VEC3', 5126, target=34962)
print('neck colours from the head edge,', int(_far.sum()), 'odd ones replaced')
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
# review round 3 (Claude: "the hair is a thick helmet-like shell with a sharp lower edge over the ears and nape"): the hair
# stands where the scan had it, the bald scalp under it was moved in onto the skull, so at the hair's lower edge there was a
# step. Over the last ~1 cm the hair now comes down onto the scalp, so it ends flush with the skin
_hb = np.zeros(len(HPOS), bool); _eb = np.concatenate([_ht[:, [0, 1]], _ht[:, [1, 2]], _ht[:, [2, 0]]]); _kb, _cb = np.unique(np.sort(_eb, 1), axis=0, return_counts=True)
_hloops = [L for L in ordered_loops(_ht) if len(L) > 300]; print('hair: outer edge loops', [len(L) for L in _hloops])
_hb[np.concatenate(_hloops) if _hloops else []] = True; _bi = np.where(_hb[_hv])[0]
if len(_bi):
    _de = _KDh(HPOS[_hv][_bi]).query(HPOS[_hv])[0]; _fw = np.clip(1 - _de / 0.010, 0, 1) ** 1.5 * np.clip((0.04 - HPOS[_hv][:, 2]) / 0.03, 0, 1)   # sides and back, not the fringe
    _HP = (_HP + (_PB[_hv] + _q * 0.0006 - _HP) * _fw[:, None]).astype(np.float32)
    print('hair: lower edge brought down onto the scalp on', int((_fw > 0.05).sum()), 'points')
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
    loc = blur(L, 10); dev = L - loc; knit = np.clip(dev, -0.10, 0.10) * 0.8 + 0.2 * np.clip(dev, -0.04, 0.04)   # keep the knit
    # review round 3 (Claude: "painted red it shows dark blotches and smears across the chest, sleeves and back"): the
    # blotches are the photo's light and stains at 1-6 cm. Keep the broad shading (folds, under the arms), halve the middle
    # band and the knit stays, so a paint colour comes out even
    big = blur(L, 60); m = float(np.median(L[ok > 0])); L = m + (big - m) * 0.75 + (loc - big) * 0.45 + knit * 0.8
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
# review round 3 (Claude: "in the Cheer from below the black shorts flare out like a skirt with jagged dark shapes in them",
# "the hoodie hem lifts to show a pale band"; Gemini: "the shorts tear and clip round the crotch"): the photo shorts stand off
# his thighs by up to 6 cm at the hem, so from below one looks up into them. Bring the lower 9 cm in towards the thighs
# (half the gap, never closer than 1 cm), and give the under-body's waist, which shows when the hem lifts, the dark of the
# shorts' waistband (a shirt tucked in) instead of pale skin
def _shorts(top=0.56, span=0.09, keep=0.010, frac=0.5):
    from scipy.spatial import cKDTree as _KDb
    _, bp = prim_of('body__base_1'); BPp = acc(J, B, bp['attributes']['POSITION']).astype(np.float64); BIi = acc(J, B, bp['indices']).reshape(-1, 3).astype(np.int64)
    th = BPp[:, 1] < 0.70; kd = _KDb(BPp[th]); Bth = BPp[th]
    bn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo'); moved = 0; mx = 0
    for q in J['meshes'][bn['mesh']]['primitives']:
        P = acc(J, B, q['attributes']['POSITION']).astype(np.float64)
        w = np.clip((top - P[:, 1]) / span, 0, 1); sel = w > 0
        d, ix = kd.query(P[sel]); v = P[sel] - Bth[ix]; v /= np.maximum(d, 1e-9)[:, None]
        nd_ = np.where(d > keep, keep + (d - keep) * frac, d); nd_ = d + (nd_ - d) * w[sel]
        Q = P.copy(); Q[sel] = Bth[ix] + v * nd_[:, None]; mx = max(mx, float(np.abs(Q - P).max())); moved += int((np.abs(Q - P).max(1) > 1e-4).sum())
        q['attributes']['POSITION'] = add(Q.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    # the waist under the hoodie: its own piece, dark like the waistband
    cy = BPp[BIi].mean(1); waist = (cy[:, 1] > 0.80) & (cy[:, 1] < 1.12) & (np.abs(cy[:, 0] + 0.0047) < 0.15)
    bm = next(k for k, m in enumerate(J['materials']) if m.get('name') == 'shorts_band')
    J['meshes'][prim_of('body__base_1')[0]['mesh']]['primitives'].insert(1, {'attributes': {k: v for k, v in bp['attributes'].items()}, 'indices': add(BIi[waist].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': bm})
    bp['indices'] = add(BIi[~waist].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
    print('shorts: hem brought in on', moved, 'points, largest move %.1f mm;' % (mx * 1000), 'waist under the hoodie dark:', int(waist.sum()), 'triangles')
_shorts()
# review round 4 (Claude: "the shorts hem is ragged and frayed with jagged torn edges"; Gemini: "the knee joints ... pinched,
# faceted creasing"; OpenAI: "the hem of the shorts is visibly jagged"): the shorts share the scan's atlas, and at the hem
# their texture reaches pale leg and floor texels, which read as a torn, frayed edge. The shorts get their own copy with
# every texel kept within the black cloth's own range, and the hem edge is smoothed. The legs' knees (a pinched crease in
# the scan) are smoothed over 14 cm round the knee, the edges kept
def _shorts_clean(S=1024):
    from PIL import Image as _Im; import io as _io
    from scipy.ndimage import gaussian_filter as _gf
    bn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo'); q = J['meshes'][bn['mesh']]['primitives'][0]
    m0 = J['materials'][q['material']]; ti = m0['pbrMetallicRoughness']['baseColorTexture']['index']
    bv = F['bufferViews'][F['images'][F['textures'][ti]['source']]['bufferView']]
    img = np.asarray(_Im.open(_io.BytesIO(bytes(Fb[bv.get('byteOffset', 0): bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGB').resize((S, S), _Im.LANCZOS), np.float32) / 255
    uv = (acc(J, B, q['attributes']['TEXCOORD_0']) * (S - 1)).astype(int).clip(0, S - 1); c = img[uv[:, 1], uv[:, 0]]; lum = c @ [0.2126, 0.7152, 0.0722]
    lo, hi = np.percentile(lum, [10, 70]); base = np.median(c[(lum >= lo) & (lum <= hi)], 0)
    L = img @ np.array([0.2126, 0.7152, 0.0722], np.float32); bl = float(base @ [0.2126, 0.7152, 0.0722])
    Lc = np.minimum(L, bl * 1.8 + 0.015); Lc = _gf(Lc, 1.0)   # no pale texels; the weave kept
    out = np.clip((Lc / max(bl, 1e-3))[..., None] * base[None, None, :], 0, 1)
    buf = _io.BytesIO(); _Im.fromarray((out * 255).astype(np.uint8)).save(buf, 'JPEG', quality=88)
    J['images'].append({'bufferView': view(buf.getvalue()), 'mimeType': 'image/jpeg', 'name': 'shorts_clean'})
    J['textures'].append({'source': len(J['images']) - 1, **({'sampler': J['textures'][ti]['sampler']} if 'sampler' in J['textures'][ti] else {})})
    m = copy.deepcopy(m0); m['name'] = 'shorts_cloth'; m['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(J['textures']) - 1}; J['materials'].append(m); q['material'] = len(J['materials']) - 1
    # hem: Taubin over the lower 5 cm (no shrinking), capped at 4 mm
    P = acc(J, B, q['attributes']['POSITION']).astype(np.float64); I = acc(J, B, q['indices']).reshape(-1, 3).astype(np.int64)
    g, ng, e = welded(P, I); G = np.zeros((ng, 3)); np.add.at(G, g, P); G /= np.bincount(g, minlength=ng)[:, None]; G0 = G.copy()
    mv = G[:, 1] < G[:, 1].min() + 0.05
    for _ in range(12):
        for lam in (0.6, -0.62):
            M = nb_mean(G, e, ng); G[mv] += lam * (M[mv] - G[mv])
    G = G0 + np.clip(G - G0, -0.004, 0.004); q['attributes']['POSITION'] = add(G[g].astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    # knees
    _, bp = prim_of('body__base_1'); BP_ = acc(J, B, bp['attributes']['POSITION']).astype(np.float64); BI_ = acc(J, B, bp['indices']).reshape(-1, 3).astype(np.int64)
    allI = np.concatenate([acc(J, B, x['indices']).reshape(-1, 3).astype(np.int64) for x in J['meshes'][prim_of('body__base_1')[0]['mesh']]['primitives']])
    g2, ng2, e2 = welded(BP_, allI); H = np.zeros((ng2, 3)); np.add.at(H, g2, BP_); H /= np.maximum(np.bincount(g2, minlength=ng2), 1)[:, None]; H0 = H.copy()
    W2 = g2[allI]; ed = np.concatenate([W2[:, [0, 1]], W2[:, [1, 2]], W2[:, [2, 0]]]); ed = ed[ed[:, 0] != ed[:, 1]]
    k2, c2 = np.unique(np.sort(ed, 1), axis=0, return_counts=True); edge = np.zeros(ng2, bool); edge[k2[c2 == 1].ravel()] = True
    kn = (H[:, 1] > 0.33) & (H[:, 1] < 0.47) & ~edge
    for _ in range(10):
        for lam in (0.55, -0.58):
            M = nb_mean(H, e2, ng2); H[kn] += lam * (M[kn] - H[kn])
    H = H0 + np.clip(H - H0, -0.004, 0.004); acc_new = add(H[g2].astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    for x in J['meshes'][prim_of('body__base_1')[0]['mesh']]['primitives']: x['attributes']['POSITION'] = acc_new
    print('shorts: own clean texture (base', np.round(base, 3).tolist(), '), hem smoothed on', int(mv.sum()), 'points; knees smoothed on', int(kn.sum()), 'points, largest move %.1f mm' % (np.abs(H - H0).max() * 1000))
_shorts_clean()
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
# --- round 8 (review 2026-12-01, base body): knees, shorts hem, socks, shoes ---
def _r8_prims(node_prefix):
    for x in J['nodes'][:len(F['nodes'])]:
        if x.get('name', '').startswith(node_prefix) and x.get('mesh') is not None:
            for q in J['meshes'][x['mesh']]['primitives']: yield x, q
def _sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# Gemini: "seam cuts, pinching and disconnect lines across the knee joints"; Claude: "knobby knees": the scan's crease
# below each knee was only smoothed 4 mm, and the legs' baked light came from unwelded normals (a line wherever the scan
# split its points). Smooth the knee band much further (fading in and out over 6 cm, open edges kept) and bake the legs'
# light again from welded normals.
def _r8_knees(lo=0.28, hi=0.56, iters=30, cap=0.012):
    nd = prim_of('body__base_1')[0]; prims = J['meshes'][nd['mesh']]['primitives']
    P = acc(J, B, prims[0]['attributes']['POSITION']).astype(np.float64)
    allI = np.concatenate([acc(J, B, x['indices']).reshape(-1, 3).astype(np.int64) for x in prims])
    g, ng, e = welded(P, allI); H = np.zeros((ng, 3)); np.add.at(H, g, P); H /= np.maximum(np.bincount(g, minlength=ng), 1)[:, None]; H0 = H.copy()
    W = g[allI]; ed = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); ed = ed[ed[:, 0] != ed[:, 1]]
    k2, c2 = np.unique(np.sort(ed, 1), axis=0, return_counts=True); edge = np.zeros(ng, bool); edge[k2[c2 == 1].ravel()] = True
    w = (_sstep(lo, lo + 0.06, H0[:, 1]) * (1 - _sstep(hi - 0.06, hi, H0[:, 1])) * ~edge)[:, None]
    for _ in range(iters):
        for lam in (0.6, -0.63):
            M = nb_mean(H, e, ng); H += lam * w * (M - H)
    H = H0 + np.clip(H - H0, -cap, cap); newP = H[g].astype(np.float32)
    pa = add(newP, 'VEC3', 5126, minmax=True, target=34962)
    for x in prims: x['attributes']['POSITION'] = pa
    # welded normals, then the legs' light baked as before (unlit leg skin)
    Wt = g[allI]; fn = np.cross(H[Wt[:, 1]] - H[Wt[:, 0]], H[Wt[:, 2]] - H[Wt[:, 0]]); N = np.zeros((ng, 3))
    for k in range(3): np.add.at(N, Wt[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); N = N[g]
    Lt = np.array([0.2, 0.55, 0.8]); Lt /= np.linalg.norm(Lt)
    sh = 0.80 + 0.26 * np.clip(N @ Lt, 0, 1) + 0.06 * np.clip(N[:, 1], -1, 1)
    leg = prims[-1]; assert J['materials'][leg['material']]['name'] == 'leg_skin_smooth'
    C0 = acc(J, B, leg['attributes']['COLOR_0']).astype(np.float64)
    C1 = SKIN[None, :] * 1.02 * sh[:, None]; legy = (newP[:, 1] < 0.72)[:, None]
    leg['attributes']['COLOR_0'] = add(np.where(legy, C1, C0).astype(np.float32), 'VEC3', 5126, target=34962)
    print('r8 knees: smoothed on', int((w[:, 0] > 0.01).sum()), 'points, largest move %.1f mm; leg light re-baked from welded normals' % (np.abs(H - H0).max() * 1000))
_r8_knees()
# Claude: "the bottom edge of the shorts is ragged and torn-looking": the hem's lowest 1-3 cm hangs in small teeth. Round
# each leg opening, the hem line is the lowest point at each angle, smoothed round the leg and raised 14 mm; the bottom 3 cm
# is squeezed up onto it, so the shorts end in one clean line
def _r8_hem(band=0.03, lift=0.014, bins=200):
    bn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo')
    for q in J['meshes'][bn['mesh']]['primitives']:
        if J['materials'][q['material']].get('name') != 'shorts_cloth': continue
        P = acc(J, B, q['attributes']['POSITION']).astype(np.float64); moved = 0
        for side in (-1, 1):
            m = (np.sign(P[:, 0]) == side) & (P[:, 1] < P[:, 1].min() + 0.06)
            c = P[m][:, [0, 2]].mean(0); a = np.arctan2(P[:, 2] - c[1], P[:, 0] - c[0]); b = ((a + np.pi) / (2 * np.pi) * bins).astype(int) % bins
            mins = np.array([P[m & (b == k), 1].min() if (m & (b == k)).any() else np.nan for k in range(bins)])
            ok = ~np.isnan(mins); mins = np.interp(np.arange(bins), np.arange(bins)[ok], mins[ok], period=bins)
            Ls = mins.copy()
            for _ in range(60): Ls = 0.5 * Ls + 0.25 * (np.roll(Ls, 1) + np.roll(Ls, -1))
            L = Ls + lift; y = P[:, 1]; mb = mins[b]; t = (y - mb) / band
            sel = m & (t < 1)
            P[sel, 1] = L[b[sel]] + np.clip(t[sel], 0, 1) * (mb[sel] + band - L[b[sel]])
            moved += int(sel.sum())
        q['attributes']['POSITION'] = add(P.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
        print('r8 shorts hem: bottom band levelled on', moved, 'points')
_r8_hem()
# Claude: "socks are thick, bulky black tubes that flare out like boot cuffs"; "grey moon boots" (his photos: black crew
# socks, black sneakers). Above the shoe the sock is brought in to 5 mm outside his ankle (measured at each height and
# direction from the leg itself; it stays as it was over the shoe's own top), and the shoes are the black of his photos instead of a lit mid grey
def _r8_socks(gap=0.005, y0=0.128, y1=0.16):
    _, bp = prim_of('body__base_1'); LP = acc(J, B, bp['attributes']['POSITION']).astype(np.float64)
    for x, q in _r8_prims('shoes__photo'):
        mn = J['materials'][q['material']].get('name', '')
        if mn == 'shoe_upper':
            J['materials'][q['material']]['pbrMetallicRoughness'].update({'baseColorFactor': [0.016, 0.016, 0.018, 1], 'roughnessFactor': 0.75, 'metallicFactor': 0.0})
        if mn == 'shoe_sole':
            J['materials'][q['material']]['pbrMetallicRoughness'].update({'baseColorFactor': [0.03, 0.03, 0.032, 1], 'roughnessFactor': 0.85, 'metallicFactor': 0.0})
        if 'sock' not in mn: continue
        # the scan's own piece round the top of each shoe (photo texture: grey, skin and floor) showed as a pale patch
        # through the slimmer sock; it is the sock's black there
        for _x, _q in _r8_prims('shoes__photo'):
            if J['materials'][_q['material']].get('name') == 'cohen_skin': _q['material'] = q['material']
        P = acc(J, B, q['attributes']['POSITION']).astype(np.float64); P0 = P.copy(); n = 0
        K = np.ones(len(P)); Cx = np.zeros((len(P), 2))
        for side in (-1, 1):
            sc = P0[np.sign(P0[:, 0]) == side][:, [0, 2]].mean(0); Cx[np.sign(P0[:, 0]) == side] = sc
            for yc in np.arange(y0, P[:, 1].max() + 0.01, 0.01):
                s = (np.sign(P0[:, 0]) == side) & (np.abs(P0[:, 1] - yc) <= 0.005)
                Lg = LP[(np.sign(LP[:, 0]) == side) & (np.abs(LP[:, 1] - yc) <= 0.008)]
                if s.sum() < 5 or len(Lg) < 8: continue
                c = Lg[:, [0, 2]].mean(0); d = P0[s][:, [0, 2]] - c; r = np.linalg.norm(d, axis=1); a = np.arctan2(d[:, 1], d[:, 0])
                dl = Lg[:, [0, 2]] - c; rl = np.linalg.norm(dl, axis=1); al = np.arctan2(dl[:, 1], dl[:, 0])
                da = np.abs((a[:, None] - al[None, :] + np.pi) % (2 * np.pi) - np.pi); near = da < 0.45
                rleg = np.where(near.any(1), np.where(near, rl[None, :], 0).max(1), np.median(rl))
                want = np.minimum(r, rleg + gap); f = _sstep(y0, y1, P0[s][:, 1])
                rn = r + f * (want - r); idx = np.where(s)[0]; K[idx] = rn / np.maximum(r, 1e-9); Cx[idx] = c
                n += int((np.abs(rn - r) > 1e-4).sum())
        # the squeeze is smoothed over the sock's surface (neighbouring points squeezed alike, so no face folds over)
        I = acc(J, B, q['indices']).reshape(-1, 3).astype(np.int64); g, ng, e = welded(P0, I)
        Kg = np.ones(ng); np.minimum.at(Kg, g, K); Cg = np.zeros((ng, 2)); np.add.at(Cg, g, Cx); Cg /= np.bincount(g, minlength=ng)[:, None]
        for _ in range(25): Kg = 0.5 * Kg + 0.5 * nb_mean(Kg, e, ng)
        Kv = np.minimum(Kg[g], 1.0); Cv = Cg[g]
        P[:, 0] = Cv[:, 0] + (P0[:, 0] - Cv[:, 0]) * Kv; P[:, 2] = Cv[:, 1] + (P0[:, 2] - Cv[:, 1]) * Kv
        q['attributes']['POSITION'] = add(P.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
        print('r8 socks: brought in on', n, 'points, largest move %.1f mm' % (np.linalg.norm(P - P0, axis=1).max() * 1000))
_r8_socks()
# the slimmer sock is only 5 mm outside his ankle, so the leg inside it (never seen) is made 12% slimmer below the sock
# top, fading out over the last 3 cm, so the ankle bone never pokes through the sock
def _r8_ankles(f=0.12, y_full=0.20, y_none=0.228):
    nd = prim_of('body__base_1')[0]; prims = J['meshes'][nd['mesh']]['primitives']
    P = acc(J, B, prims[0]['attributes']['POSITION']).astype(np.float64); P0 = P.copy()
    k = f * (1 - _sstep(y_full, y_none, P[:, 1]))
    for side in (-1, 1):
        for yc in np.arange(0.0, y_none + 0.01, 0.01):
            s_ = (np.sign(P0[:, 0]) == side) & (np.abs(P0[:, 1] - yc) <= 0.005) & (k > 0)
            if s_.sum() < 3: continue
            c = P0[(np.sign(P0[:, 0]) == side) & (np.abs(P0[:, 1] - yc) <= 0.008)][:, [0, 2]].mean(0)
            P[s_, 0] = c[0] + (P0[s_, 0] - c[0]) * (1 - k[s_]); P[s_, 2] = c[1] + (P0[s_, 2] - c[1]) * (1 - k[s_])
    pa = add(P.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    for x in prims: x['attributes']['POSITION'] = pa
    print('r8 ankles inside the socks: slimmer on', int((k > 0).sum()), 'points')
_r8_ankles()
# the jagged line round the top of each leg at the hem was the thigh cutting through the inside of the shorts (seen up the
# leg opening). Inside the shorts, from 5 mm under the hem up, the thighs are made 10% slimmer (fading out above the
# crotch), so that line goes up out of sight and the dark inside of the shorts shows instead
def _r8_thighs(f=0.10, y_hem=None):
    bn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo')
    SP = acc(J, B, J['meshes'][bn['mesh']]['primitives'][0]['attributes']['POSITION']); hem = float(np.percentile(SP[:, 1], 0.5)) if y_hem is None else y_hem
    nd = prim_of('body__base_1')[0]; prims = J['meshes'][nd['mesh']]['primitives']
    P = acc(J, B, prims[0]['attributes']['POSITION']).astype(np.float64); P0 = P.copy()
    k = f * _sstep(hem - 0.005, hem + 0.025, P[:, 1]) * (1 - _sstep(0.60, 0.66, P[:, 1]))
    for side in (-1, 1):
        for yc in np.arange(hem - 0.01, 0.67, 0.01):
            band = (np.sign(P0[:, 0]) == side) & (np.abs(P0[:, 1] - yc) <= 0.008); s_ = band & (np.abs(P0[:, 1] - yc) <= 0.005) & (k > 0)
            if s_.sum() < 3: continue
            c = P0[band][:, [0, 2]].mean(0)
            P[s_, 0] = c[0] + (P0[s_, 0] - c[0]) * (1 - k[s_]); P[s_, 2] = c[1] + (P0[s_, 2] - c[1]) * (1 - k[s_])
    pa = add(P.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962)
    for x in prims: x['attributes']['POSITION'] = pa
    print('r8 thighs inside the shorts: slimmer on', int((k > 0).sum()), 'points (hem at %.3f m)' % hem)
_r8_thighs()
# --- round 9 (review 2026-12-01 body-r8: "socks read as thick, lumpy, fur-like boot cuffs", "the shoes are chunky,
# rounded boot or clog shapes ... not low black sneakers"): the scanned shoes and socks are replaced by clean modelled
# ones from his photos: low black sneakers (a sole with a toe spring and a dark grey midsole line, an upper that is low at
# the heel collar and lower at the toe) and thin black crew socks 3.5 mm outside (6 mm at the top) his ankle with a small rolled cuff. Both
# take their weights from the nearest point of his own foot and ankle, so they move with him in every move. The scan's own
# shoe pieces keep their nodes (the closet's "photo" shoes) but now hold the new shapes.
def _r9_grid(R, closed_u=True):   # R: (nv, nu, 3) rings -> indexed triangles (rings along v, u round each ring)
    nv, nu, _ = R.shape; I = []
    for v in range(nv - 1):
        for u in range(nu if closed_u else nu - 1):
            a = v * nu + u; b = v * nu + (u + 1) % nu; c = (v + 1) * nu + u; d = (v + 1) * nu + (u + 1) % nu
            I += [[a, c, b], [b, c, d]]
    return R.reshape(-1, 3), np.array(I, np.int64)
def _r9_cap(P, I, ring_idx, centre):   # close a ring with a fan to a new centre point
    k = len(P); P = np.vstack([P, centre[None, :]]); n = len(ring_idx)
    F_ = [[ring_idx[i], ring_idx[(i + 1) % n], k] for i in range(n)]
    return P, np.vstack([I, np.array(F_, np.int64)])
def _r9_feet():
    from scipy.spatial import cKDTree as _KD9
    nd = prim_of('body__base_1')[0]; prims = J['meshes'][nd['mesh']]['primitives']; bp = prims[0]
    BPp = acc(J, B, bp['attributes']['POSITION']).astype(np.float64)
    BJ = acc(J, B, bp['attributes']['JOINTS_0']).astype(np.int64); BW = acc(J, B, bp['attributes']['WEIGHTS_0']).astype(np.float64)
    low = BPp[:, 1] < 0.24; kd = _KD9(BPp[low]); LJ = BJ[low]; LW = BW[low]
    def skin_of(P):
        d, ix = kd.query(P, k=4); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True)
        nb = len(J['skins'][0]['joints']); D = np.zeros((len(P), nb))
        for k in range(4):
            for c in range(4): np.add.at(D, (np.arange(len(P)), LJ[ix[:, k], c]), w[:, k] * LW[ix[:, k], c])
        top = np.argsort(-D, 1)[:, :4]; tw = np.take_along_axis(D, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
        return top.astype(np.uint8), tw.astype(np.float32)
    pieces = {'sock': [], 'upper': [], 'sole': [], 'cuff': []}
    ST = 0.140   # sock top: a low crew sock just over the ankle bone, as in his photos
    for side in (-1, 1):
        S = BPp[(np.sign(BPp[:, 0]) == side) & (BPp[:, 1] < 0.065)]
        cx = float(np.median(S[:, 0])); z0, z1 = float(S[:, 2].min()) - 0.010, float(S[:, 2].max()) + 0.016
        # half width of his foot along it (plus the shoe's wall)
        zs = np.linspace(z0, z1, 40); hw = []
        for z in zs:
            Q = S[np.abs(S[:, 2] - z) < 0.012]; hw.append((np.percentile(np.abs(Q[:, 0] - cx), 95) if len(Q) > 4 else 0.02) + 0.009)
        hw = np.array(hw)
        for _ in range(6): hw[1:-1] = 0.5 * hw[1:-1] + 0.25 * (hw[:-2] + hw[2:])
        t = (zs - z0) / (z1 - z0)
        endf = np.sqrt(np.clip(np.minimum(t / 0.14, (1 - t) / 0.24), 0, 1))   # rounded heel and toe
        hw = np.maximum(hw * (0.12 + 0.88 * endf), 0.003); vsq = 0.22 + 0.78 * endf   # the ends round off in height too
        # sole: a slab 0..2.4 cm with a toe spring, its outline 3 mm outside the upper
        spring = 0.012 * np.clip((t - 0.80) / 0.20, 0, 1) ** 2
        nu = 40; a = np.linspace(0, 2 * np.pi, nu, endpoint=False)
        def section(w, ybot, ytop, z, sq=4.0):   # rounded-rectangle ring (superellipse) in x-y at depth z
            c_, s_ = np.cos(a), np.sin(a); x = w * np.sign(c_) * np.abs(c_) ** (2 / sq); yy = 0.5 * (ytop - ybot) * np.sign(s_) * np.abs(s_) ** (2 / sq)
            return np.stack([cx + x, 0.5 * (ytop + ybot) + yy, np.full(nu, z)], 1)
        sole = np.stack([section(hw[i] + 0.003 * endf[i], spring[i] + 0.006 * (1 - vsq[i]), spring[i] + 0.006 * (1 - vsq[i]) + 0.020 * vsq[i], zs[i], 6.0) for i in range(len(zs))])
        P, I = _r9_grid(sole); n = len(zs)
        P, I = _r9_cap(P, I, np.arange(nu)[::-1], sole[0].mean(0)); P, I = _r9_cap(P, I, (n - 1) * nu + np.arange(nu), sole[-1].mean(0))
        pieces['sole'].append((P, I))
        # upper: from the sole up to a height that is ~7.5 cm at the heel collar, 6.5 cm over the instep, 3.6 cm at the toe
        htop = np.interp(t, [0, 0.12, 0.35, 0.62, 0.85, 1.0], [0.070, 0.078, 0.074, 0.060, 0.042, 0.030]) + spring
        up = np.stack([section(hw[i], 0.015 + spring[i], 0.015 + spring[i] + (htop[i] - 0.015 - spring[i]) * vsq[i], zs[i], 3.2) for i in range(n)])
        P, I = _r9_grid(up); P, I = _r9_cap(P, I, np.arange(nu)[::-1], up[0].mean(0)); P, I = _r9_cap(P, I, (n - 1) * nu + np.arange(nu), up[-1].mean(0))
        pieces['upper'].append((P, I))
        # sock: 48 directions round the ankle, every 5 mm from inside the shoe (5 cm) to 19 cm, 2.5 mm outside his leg
        A = BPp[(np.sign(BPp[:, 0]) == side) & (BPp[:, 1] > 0.03) & (BPp[:, 1] < 0.23)]
        ys = np.arange(0.050, ST - 0.0099, 0.005); nu2 = 48; a2 = np.linspace(-np.pi, np.pi, nu2, endpoint=False); rings = []
        for y in ys:
            Q = A[np.abs(A[:, 1] - y) < 0.006]; c = Q[:, [0, 2]].mean(0); d = Q[:, [0, 2]] - c; r = np.linalg.norm(d, axis=1); aa = np.arctan2(d[:, 1], d[:, 0])
            rr = np.array([r[np.abs((aa - x + np.pi) % (2 * np.pi) - np.pi) < 0.3].max() if (np.abs((aa - x + np.pi) % (2 * np.pi) - np.pi) < 0.3).any() else np.median(r) for x in a2])
            for _ in range(3): rr = 0.5 * rr + 0.25 * (np.roll(rr, 1) + np.roll(rr, -1))
            rings.append((c, rr + 0.0035 + 0.0025 * _sstep(ST - 0.03, ST - 0.005, y)))
        C = np.array([c for c, _ in rings]); Rr = np.array([r for _, r in rings])
        for _ in range(4):   # smooth up the leg too
            C[1:-1] = 0.5 * C[1:-1] + 0.25 * (C[:-2] + C[2:]); Rr[1:-1] = 0.5 * Rr[1:-1] + 0.25 * (Rr[:-2] + Rr[2:])
        R3 = np.stack([np.stack([C[i, 0] + Rr[i] * np.cos(a2), np.full(nu2, ys[i]), C[i, 1] + Rr[i] * np.sin(a2)], 1) for i in range(len(ys))])
        P, I = _r9_grid(R3); pieces['sock'].append((P, I))
        # rolled cuff: a soft 1 cm band 1.5 mm proud at the top of the sock
        cu = []
        for k, (yy, dr) in enumerate([(ST - 0.010, 0.0), (ST - 0.007, 0.0012), (ST - 0.003, 0.0016), (ST + 0.0005, 0.0010), (ST + 0.0015, -0.0006)]):
            i = len(ys) - 1; cu.append(np.stack([C[i, 0] + (Rr[i] + dr) * np.cos(a2), np.full(nu2, yy), C[i, 1] + (Rr[i] + dr) * np.sin(a2)], 1))
        P, I = _r9_grid(np.stack(cu)); pieces['cuff'].append((P, I))
    J['materials'].append({'name': 'sneaker_upper', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [0.032, 0.032, 0.036, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.55}, 'extras': {'mf_touchup': 'modelled low sneaker (review 2026-12-01)'}})
    m_up = len(J['materials']) - 1
    J['materials'].append({'name': 'sneaker_sole', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [0.06, 0.06, 0.064, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.85}})
    m_so = len(J['materials']) - 1
    J['materials'].append({'name': 'crew_sock', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [0.012, 0.012, 0.013, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.95}})
    m_so2 = len(J['materials']) - 1
    target = {'shoes__photo': ('sock', m_so2), 'shoes__photo_1': ('upper', m_up), 'shoes__photo_2': ('sole', m_so), 'shoes__photo_3': ('cuff', m_so2)}
    tot = 0
    for x in J['nodes'][:len(F['nodes'])]:
        if x.get('name') not in target or x.get('mesh') is None: continue
        key, mat = target[x['name']]; Ps, Is = [], []; off = 0
        for P, I in pieces[key]:
            fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); out_ = ((P[I].mean(1) - P.mean(0)) * fn).sum()
            if key in ('sock', 'cuff'):   # tubes: outward is away from the leg's axis, not from the centre of the piece
                ax = P.mean(0); out_ = (((P[I].mean(1) - ax) * [1, 0, 1]) * fn).sum()
            if out_ < 0: I = I[:, [0, 2, 1]]   # faces outwards
            Ps.append(P); Is.append(I + off); off += len(P)
        P = np.vstack(Ps).astype(np.float32); I = np.vstack(Is).astype(np.uint32); jj, ww = skin_of(P.astype(np.float64))
        # normals: smooth (area-weighted), each turned to face away from its own piece (both feet are separate pieces)
        Pd = P.astype(np.float64); Ii = I.astype(np.int64); fn = np.cross(Pd[Ii[:, 1]] - Pd[Ii[:, 0]], Pd[Ii[:, 2]] - Pd[Ii[:, 0]]); Nn = np.zeros_like(Pd)
        for k in range(3): np.add.at(Nn, Ii[:, k], fn)
        Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-12)
        ctr = np.where((Pd[:, 0] < 0)[:, None], Pd[Pd[:, 0] < 0].mean(0), Pd[Pd[:, 0] >= 0].mean(0))
        dv = Pd - ctr
        if key in ('sock', 'cuff'): dv[:, 1] = 0
        Nn *= np.sign((Nn * dv).sum(1, keepdims=True) + 1e-12)
        J['meshes'][x['mesh']]['primitives'] = [{'attributes': {'POSITION': add(P, 'VEC3', 5126, minmax=True, target=34962),
            'NORMAL': add(Nn.astype(np.float32), 'VEC3', 5126, target=34962), 'TEXCOORD_0': add(np.zeros((len(P), 2), np.float32), 'VEC2', 5126, target=34962),
            'JOINTS_0': add(jj, 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(ww, 'VEC4', 5126, target=34962)},
            'indices': add(I.reshape(-1, 1), 'SCALAR', 5125, target=34963), 'material': mat}]
        tot += len(I)
    # his feet and ankles inside the new shoes and socks are never seen: below 17.8 cm (the sock reaches 19 cm) they are left out,
    # so nothing pokes through the sneaker or the thin sock
    keep_all = 0
    for q in prims:
        Iq = acc(J, B, q['indices']).reshape(-1, 3); drop = (BPp[Iq][:, :, 1].max(1) < ST - 0.012)
        q['indices'] = add(Iq[~drop].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963); keep_all += int(drop.sum())
    print('r9 feet: modelled sneakers and crew socks,', tot, 'triangles; feet left out inside the shoes:', keep_all, 'triangles')
_r9_feet()

# review round 9 (Claude/Gemini/OpenAI: "the waistband reads as a flat black slab with voids in the Cheer"): the scan's band
# (an unlit 8.7 cm strip with holes at its top) is replaced by a modelled elastic waistband, a closed ring traced 3 mm outside
# the shorts' top and his waist, with a seam and rolled edges, lit and with its own normals, skinned to the shorts and his waist
def _r9_band(y0=0.634, y1=0.722):
    from scipy.spatial import cKDTree as _KD9
    sn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo'); sq = J['meshes'][sn['mesh']]['primitives'][0]
    SP = acc(J, B, sq['attributes']['POSITION']).astype(np.float64); SJ = acc(J, B, sq['attributes']['JOINTS_0']).astype(np.int64); SW = acc(J, B, sq['attributes']['WEIGHTS_0']).astype(np.float64)
    nd = prim_of('body__base_1')[0]; bp = J['meshes'][nd['mesh']]['primitives'][0]
    BPp = acc(J, B, bp['attributes']['POSITION']).astype(np.float64); BJ = acc(J, B, bp['attributes']['JOINTS_0']).astype(np.int64); BW = acc(J, B, bp['attributes']['WEIGHTS_0']).astype(np.float64)
    # weights only from the trunk and thighs (the hanging hands are near the waist in the standing pose: taking theirs made
    # the band flare out with the arms in the Cheer)
    jn = [J['nodes'][j].get('name', '') for j in J['skins'][0]['joints']]
    ok = np.array([n.replace('.', '').lower().rstrip('lr') in ('hips', 'spine', 'chest', 'thigh', 'pelvis', 'root') for n in jn])
    s1 = (SP[:, 1] > 0.60) & ok[SJ[np.arange(len(SP)), SW.argmax(1)]]
    b1 = (BPp[:, 1] > 0.62) & (BPp[:, 1] < 0.78) & (np.abs(BPp[:, 0]) < 0.17) & ok[BJ[np.arange(len(BPp)), BW.argmax(1)]]
    print('r9 waistband: weights from', int(s1.sum()), 'shorts and', int(b1.sum()), 'waist points; trunk joints', [n for n, o in zip(jn, ok) if o])
    UP = np.vstack([SP[s1], BPp[b1]]); UJ = np.vstack([SJ[s1], BJ[b1]]); UW = np.vstack([SW[s1], BW[b1]])
    top = SP[(SP[:, 1] > 0.62) & (SP[:, 1] < 0.655)]; c = np.array([0.5 * (top[:, 0].min() + top[:, 0].max()), 0.5 * (top[:, 2].min() + top[:, 2].max())])
    nu = 96; a = np.linspace(-np.pi, np.pi, nu, endpoint=False); ys = np.linspace(y0, y1, 24); R = []
    for y in ys:
        Q = UP[np.abs(UP[:, 1] - y) < 0.008]; d = Q[:, [0, 2]] - c; r = np.linalg.norm(d, axis=1); aa = np.arctan2(d[:, 1], d[:, 0])
        rr = np.array([np.percentile(r[m], 97) if (m := np.abs((aa - x + np.pi) % (2 * np.pi) - np.pi) < 0.12).sum() > 2 else np.nan for x in a])
        if np.isnan(rr).any(): rr[np.isnan(rr)] = np.interp(np.flatnonzero(np.isnan(rr)), np.flatnonzero(~np.isnan(rr)), rr[~np.isnan(rr)], period=nu)
        R.append(rr)
    R = np.array(R)
    for _ in range(6): R = 0.5 * R + 0.25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1))
    for _ in range(4): R[1:-1] = 0.5 * R[1:-1] + 0.25 * (R[:-2] + R[2:])
    t = (ys - y0) / (y1 - y0)
    prof = 0.003 + 0.0015 * np.sin(np.pi * np.clip(t / 0.08, 0, 1)) * (t < 0.08) + 0.0015 * np.sin(np.pi * np.clip((1 - t) / 0.08, 0, 1)) * (t > 0.92) - 0.0012 * np.exp(-((t - 0.52) / 0.03) ** 2)
    prof = prof - 0.004 * np.clip((t - 0.78) / 0.22, 0, 1) ** 1.5
    rings = np.stack([np.stack([c[0] + (R[i] + prof[i]) * np.cos(a), np.full(nu, ys[i]), c[1] + (R[i] + prof[i]) * np.sin(a)], 1) for i in range(len(ys))])
    # rolled-in lips top and bottom, so no edge is seen end-on
    lip_b = np.stack([c[0] + (R[0] - 0.004) * np.cos(a), np.full(nu, y0 + 0.002), c[1] + (R[0] - 0.004) * np.sin(a)], 1)
    lip_t = np.stack([c[0] + (R[-1] - 0.004) * np.cos(a), np.full(nu, y1 - 0.002), c[1] + (R[-1] - 0.004) * np.sin(a)], 1)
    P, I = _r9_grid(np.concatenate([lip_b[None], rings, lip_t[None]]))
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); cc = np.array([c[0], 0, c[1]])
    if ((((P[I].mean(1) - cc) * [1, 0, 1]) * fn).sum()) < 0: I = I[:, [0, 2, 1]]
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); Nn = np.zeros_like(P)
    for k in range(3): np.add.at(Nn, I[:, k], fn)
    Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-12)
    kd = _KD9(UP); d, ix = kd.query(P, k=6); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True)
    D = np.zeros((len(P), len(J['skins'][0]['joints'])))
    for k in range(6):
        for q_ in range(4): np.add.at(D, (np.arange(len(P)), UJ[ix[:, k], q_]), w[:, k] * UW[ix[:, k], q_])
    tp = np.argsort(-D, 1)[:, :4]; tw = np.take_along_axis(D, tp, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    # unlit like the photo shorts it sits on (their black is baked), its shape given by soft baked shading: lighter where it
    # faces up and out to the light, the seam and the rolled lips a little darker
    lt = np.array([0.25, 0.80, 0.55]); lt /= np.linalg.norm(lt); sh = np.clip(Nn @ lt, 0, 1)
    ty = np.clip((P[:, 1] - y0) / (y1 - y0), 0, 1); seam = np.exp(-((ty - 0.52) / 0.035) ** 2)
    VC = (0.0060 + 0.0300 * sh ** 1.5) * (1 - 0.45 * seam); VC = np.repeat(VC[:, None], 3, 1) * [1.0, 1.0, 1.25]
    J['materials'].append({'name': 'waistband', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.9}, 'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_touchup': 'modelled elastic waistband (review 2026-12-01)'}})
    bn = next(x for x in J['nodes'][:len(F['nodes'])] if x.get('name') == 'bottoms__photo_1')
    J['meshes'][bn['mesh']]['primitives'] = [{'attributes': {'POSITION': add(P.astype(np.float32), 'VEC3', 5126, minmax=True, target=34962),
        'NORMAL': add(Nn.astype(np.float32), 'VEC3', 5126, target=34962), 'TEXCOORD_0': add(np.zeros((len(P), 2), np.float32), 'VEC2', 5126, target=34962), 'COLOR_0': add(VC.astype(np.float32), 'VEC3', 5126, target=34962),
        'JOINTS_0': add(tp.astype(np.uint8), 'VEC4', 5121, target=34962), 'WEIGHTS_0': add(tw.astype(np.float32), 'VEC4', 5126, target=34962)},
        'indices': add(I.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': len(J['materials']) - 1}]
    # his hips under the band never show (the ring is closed, the hoodie over it): left out, so they cannot poke through it in the Cheer
    nd_ = 0
    for q in J['meshes'][nd['mesh']]['primitives']:
        Iq = acc(J, B, q['indices']).reshape(-1, 3); cy = BPp[Iq][:, :, 1]; drop = (cy.min(1) > y0 + 0.008) & (cy.max(1) < y1 - 0.010)
        q['indices'] = add(Iq[~drop].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963); nd_ += int(drop.sum())
    print('r9 waistband: modelled ring', len(I), 'triangles, radius %.3f..%.3f;' % (R.min(), R.max()), 'hips under it left out:', nd_)
_r9_band()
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
# --- Cohen v2 (Edgar 2026-12-01 6:52 AM "Yes, rebuild Cohen's body below the head"): COHEN_V2=1 swaps everything below his
# scanned head for a clean kid base body with a fitted tank top and shorts (tools/cohen_body_v2.py) and writes cohen_talk_v2.glb;
# cohen_talk_v1 is built exactly as before without it
OUT_ID = 'cohen_talk_v1'
if os.environ.get('V2_STATE'):
    import pickle; pickle.dump({'J': J, 'B': bytes(B), 'nF': len(F['nodes']), 'NECK': NECK, 'HAIR_NODE': HAIR_NODE, 'HEAD_NODE': HEAD_NODE, 'ji': ji, 'rig_new': rig_new, 'nFbv': len(F['bufferViews']), 'lenFb': len(Fb)}, open(os.environ['V2_STATE'], 'wb'))
if os.environ.get('COHEN_V2'):
    import sys; sys.path.insert(0, os.path.dirname(__file__)); import cohen_body_v2 as _V2
    _r = _V2.run(J=J, B=B, acc=acc, add=add, nF=len(F['nodes']), NECK=NECK, HAIR_NODE=HAIR_NODE, HEAD_NODE=HEAD_NODE, ji=ji, accs=accs, view=view)
    NECK = _r['NECK']; OUT_ID = 'cohen_talk_v2'
elif os.environ.get('COHEN_V3'):   # v3 (Edgar 2026-12-04): the whole base person, his head surface laid over its fitted head
    import sys; sys.path.insert(0, os.path.dirname(__file__)); import cohen_body_v3 as _V3
    _r = _V3.run(J=J, B=B, acc=acc, add=add, nF=len(F['nodes']), NECK=NECK, HAIR_NODE=HAIR_NODE, HEAD_NODE=HEAD_NODE, ji=ji, accs=accs, view=view)
    NECK = _r['NECK']; OUT_ID = 'cohen_talk_v3'
# --- layers for the Workbench closet ---
LAY = {'hair': ('hair', 'own', 'His own hair'), 'top': ('top', 'photo', 'Grey hoodie'), 'bottoms': ('bottoms', 'photo', 'Black shorts'), 'shoes': ('shoes', 'photo', 'Black sneakers'), 'hands': ('hands', 'base', 'Hands'), 'body': ('body', 'base', 'Body')}
if OUT_ID in ('cohen_talk_v2', 'cohen_talk_v3'): LAY.update({'top': ('top', 'tank', 'Tank top'), 'bottoms': ('bottoms', 'shorts', 'Shorts'), 'shoes': ('shoes', 'sneakers', 'Black sneakers')})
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
out = os.path.join(ROOT, 'models/data/' + OUT_ID + '.glb')
with open(out, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B))); f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js); f.write(struct.pack('<I4s', len(B), b'BIN\x00')); f.write(B)
print('wrote', out, os.path.getsize(out) // 1024, 'KB')
# pack the rig, weights and moves with meshopt (needs `npm i meshoptimizer`; MESHOPT_FROM=<folder with node_modules>)
import subprocess
if os.environ.get('MESHOPT', '1') == '1':   # MESHOPT=0: leave it unpacked for a later step (tools/cohen_player_v3.py)
    subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'meshopt_views.mjs'), out, out], check=True)
print('packed', os.path.getsize(out) // 1024, 'KB')
