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
        jq, wq = pack(j4, w4)
        if nd['name'] == 'hands__base' and 'COLOR_0' not in p['attributes']:   # the talking file's hands have no colour: take cohen_layers_v1's
            p['attributes']['COLOR_0'] = add(handcol(P), 'VEC4' if HC.shape[1] == 4 else 'VEC3', 5126, target=34962)
        if nd['name'] == 'head__v7_ears13_talk':   # Bald: hair cap pushed onto the skull and painted skin (Workbench closet, attribute _BALD)
            bc = baldcap(P); nzi = np.where(bc[:, 3] > 0)[0].astype(np.uint32)   # sparse: only the hair cap points are stored
            J['accessors'].append({'componentType': 5126, 'count': n, 'type': 'VEC4', 'sparse': {'count': int(len(nzi)), 'indices': {'bufferView': view(nzi.tobytes()), 'componentType': 5125}, 'values': {'bufferView': view(np.ascontiguousarray(bc[nzi]).tobytes())}}})
            p['attributes']['_BALD'] = len(J['accessors']) - 1
        p['attributes']['JOINTS_0'] = add(jq, 'VEC4', 5121, target=34962); p['attributes']['WEIGHTS_0'] = add(wq, 'VEC4', 5121, normalized=True, target=34962)
    nd['skin'] = 0
    print('skinned', nd['name'])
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
# Talk: the body's talk move also moves his mouth (the spoken-line face clip joined in); Idle blinks
def join(dst, src):
    D = next(a for a in J['animations'] if a['name'] == dst); S = next(a for a in J['animations'] if a['name'] == src); k = len(D['samplers'])
    D['samplers'] += S['samplers']; D['channels'] += [{'sampler': c['sampler'] + k, 'target': c['target']} for c in S['channels']]
join('talk', 'talk_spoken_line'); join('idle', 'blink')
# --- layers for the Workbench closet ---
LAY = {'top': ('top', 'photo', 'Grey hoodie'), 'bottoms': ('bottoms', 'photo', 'Black shorts'), 'shoes': ('shoes', 'photo', 'Black sneakers'), 'hands': ('hands', 'base', 'Hands'), 'body': ('body', 'base', 'Body')}
groups = {}; roots = []
for i in J['scenes'][0]['nodes']:
    nmn = J['nodes'][i].get('name', ''); k = nmn.split('__')[0]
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
