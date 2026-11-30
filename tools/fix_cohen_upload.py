"""Cohen's own upload, fixed (Edgar 2026-11-30: "Where is it fixed at because this is the same old file").
The fixes for the white hands, the see-through eye corners and the torn chin and neck went into the layered Cohen
(tools/build_cohen_talk.py). This applies the same three fixes to the one-piece file Edgar uploaded
(cohen_full13_talk.glb, a lighter copy of owner-review/cohen-ears9/cohen_full13_talking.glb) and writes a NEW file,
host/public/models/data/cohen_full13_talk_fixed.glb. The upload itself is never changed: it stays the original.
  1) hands: the hand material had no colour at all (plain white); it gets his face skin tone
  2) eyes: each eye opening in the head is closed with a recessed socket, a second piece of the head that carries
     the same face shapes, so blink, smile and talk still move it
  3) chin and neck: the three torn neck patches are left out and a smooth neck runs down from the head's lower edge
The texture is the same picture as in the approved talking file, so it is read from there (a second buffer) instead of
being copied, which keeps this file small.
Run: MESHOPT_FROM=<folder with node_modules/meshoptimizer> python3 tools/fix_cohen_upload.py <the upload .glb>"""
import json, struct, copy, os, sys, hashlib, subprocess
import numpy as np
ROOT = os.path.join(os.path.dirname(__file__), '..', 'host', 'public')
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
DIM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    bs = 20 + n + 8; return j, bytes(b[bs:bs + struct.unpack('<I', b[20 + n:24 + n])[0]]), b, bs
def acc(j, b, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); d = DIM[a['type']]
    st = v.get('byteStride', dt.itemsize * d); off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(b[off:off + st * (a['count'] - 1) + dt.itemsize * d], dtype=np.uint8)
    out = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], d * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], d)
    if a.get('normalized'): out = out.astype(np.float32) / np.iinfo(dt).max
    return out
def accs(j, b, i):   # an accessor that may be sparse (the face shapes are)
    a = j['accessors'][i]; out = acc(j, b, i).astype(np.float32) if 'bufferView' in a else np.zeros((a['count'], DIM[a['type']]), np.float32); sp = a.get('sparse')
    if sp:
        def rd(r, dt, cnt): v = j['bufferViews'][r['bufferView']]; o = v.get('byteOffset', 0) + r.get('byteOffset', 0); return np.frombuffer(b[o:o + cnt * np.dtype(dt).itemsize], dtype=dt)
        ix = rd(sp['indices'], CT[sp['indices']['componentType']], sp['count']).astype(np.int64); out = out.copy(); out[ix] = rd(sp['values'], CT[a['componentType']], sp['count'] * DIM[a['type']]).reshape(sp['count'], -1)
    return out
def ordered_loops(I):   # boundary loops of a triangle list, each as an ordered vertex ring
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); key = np.sort(e, 1)
    u, inv, c = np.unique(key, axis=0, return_inverse=True, return_counts=True); bd = e[c[inv.ravel()] == 1]
    nxt = {int(a): int(z) for a, z in bd}; seen = set(); out = []
    for s0 in nxt:
        if s0 in seen: continue
        L = [s0]; seen.add(s0); x = nxt[s0]
        while x != s0 and x not in seen: L.append(x); seen.add(x); x = nxt.get(x, s0)
        out.append(np.array(L))
    return out

UP = sys.argv[1]
U, Ub, Uraw, _ = load(UP)
SRC_URI = '../../owner-review/cohen-ears9/cohen_full13_talking.glb'
F, Fb, Fraw, Fbin0 = load(os.path.join(ROOT, 'models', 'data', SRC_URI))
J = copy.deepcopy(U)
# copy the upload's buffer views, except the picture, which is read from the approved file
img_bv = {im['bufferView'] for im in U.get('images', [])}
B = bytearray()
def view(data, target=None):
    while len(B) % 4: B.append(0)
    J['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': len(data), **({'target': target} if target else {})}); B.extend(data); return len(J['bufferViews']) - 1
for k, v in enumerate(U['bufferViews']):
    data = Ub[v.get('byteOffset', 0): v.get('byteOffset', 0) + v['byteLength']]
    if k in img_bv:
        fi = next(im for im in F['images'])['bufferView']; fv = F['bufferViews'][fi]
        assert Fb[fv.get('byteOffset', 0): fv.get('byteOffset', 0) + fv['byteLength']] == data, 'the picture is not the approved one'
        J['bufferViews'][k] = {'buffer': 1, 'byteOffset': Fbin0 + fv.get('byteOffset', 0), 'byteLength': fv['byteLength']}; continue
    while len(B) % 4: B.append(0)
    nv = dict(v); nv['buffer'] = 0; nv['byteOffset'] = len(B); J['bufferViews'][k] = nv; B.extend(data)
def add(arr, typ, comp, minmax=False, target=None):
    arr = np.ascontiguousarray(arr.astype(CT[comp])); a = {'bufferView': view(arr.tobytes(), target), 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    J['accessors'].append(a); return len(J['accessors']) - 1
def prim_of(name):
    nd = next(n for n in J['nodes'] if n.get('name') == name); return nd, J['meshes'][nd['mesh']]['primitives'][0]

_hnd, _hpr = prim_of('head__v7_ears13_talk')
HPOS = acc(U, Ub, _hpr['attributes']['POSITION']); HCOL = acc(U, Ub, _hpr['attributes']['COLOR_0']).astype(np.float32)[:, :3]
HIDX = acc(U, Ub, _hpr['indices']).reshape(-1, 3).astype(np.int64)
_cheek = (HPOS[:, 1] > 1.33) & (HPOS[:, 1] < 1.37) & (np.abs(HPOS[:, 0]) > 0.03) & (np.abs(HPOS[:, 0]) < 0.06) & (HPOS[:, 2] > 0.06)
SKIN = HCOL[_cheek].mean(0); print('face skin', np.round(SKIN, 3), int(_cheek.sum()), 'points')
# 1) hands
HAND_TONE = float(os.environ.get('HAND_TONE', '1.0'))
_, _hdp = prim_of('hands__base'); _hm = J['materials'][_hdp['material']]
_hm.setdefault('pbrMetallicRoughness', {})['baseColorFactor'] = [*np.clip(SKIN * HAND_TONE, 0, 1).round(4).tolist(), 1.0]
_hm['name'] = 'hand_skin_matched'; _hm['extras'] = {**_hm.get('extras', {}), 'mf_touchup': 'hands given his face skin tone (Edgar 2026-11-30)'}
# 2) eye sockets
_eye = acc(U, Ub, prim_of('eyes__v7')[1]['attributes']['POSITION'])
TP, TI, TC, TL = [], [], [], []
for L in ordered_loops(HIDX):
    q = HPOS[L]; c = q.mean(0)
    if not (1.37 < c[1] < 1.41 and c[2] > 0.06 and len(L) > 12): continue
    side = _eye[np.sign(_eye[:, 0] - (-0.006)) == np.sign(c[0] - (-0.006))]; ec = (side.min(0) + side.max(0)) / 2
    d = c - ec; d[1] = 0; d /= np.linalg.norm(d)
    rings = [(1.0, 0.0), (0.8, 0.004), (0.45, 0.008), (0.0, 0.011)]
    base = sum(len(x) for x in TP); n = len(L); TL.append((base, L)); print('eye opening', len(L), 'edge points at', np.round(c, 3))
    for k, (sc, dep) in enumerate(rings):
        r = c + (q - c) * sc - d * dep if sc > 0 else (c - d * dep)[None]
        TP.append(r); TC.append(np.tile(np.array([0.10, 0.045, 0.04]) * (1 - 0.6 * k / 3), (len(r), 1)))
    off = [base + n * k for k in range(3)] + [base + 3 * n]
    for k in range(2):
        for a in range(n):
            b2 = (a + 1) % n; TI += [[off[k] + a, off[k] + b2, off[k + 1] + a], [off[k] + b2, off[k + 1] + b2, off[k + 1] + a]]
    for a in range(n): TI.append([off[2] + a, off[2] + (a + 1) % n, off[3]])
assert len(TL) == 2, f'expected two eye openings, found {len(TL)}'
TP = np.concatenate(TP).astype(np.float32); TI = np.array(TI, np.int64); TC = np.concatenate(TC).astype(np.float32)
_tg = []
for t in _hpr.get('targets', []):
    D = accs(U, Ub, t['POSITION']); DT = np.zeros_like(TP)
    for base, L in TL:
        n = len(L)
        for k, f in enumerate([1.0, 0.6, 0.25]): DT[base + k * n: base + (k + 1) * n] = D[L] * f
    _tg.append({'POSITION': add(DT, 'VEC3', 5126, minmax=True, target=34962)})
J['meshes'][_hnd['mesh']]['primitives'].append({'attributes': {'POSITION': add(TP, 'VEC3', 5126, minmax=True, target=34962), 'COLOR_0': add(TC, 'VEC3', 5126, target=34962)},
    'indices': add(np.concatenate([TI, TI[:, ::-1]]).reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': _hpr['material'], 'targets': _tg,
    'extras': {'mf_touchup': 'eye sockets closed (Edgar 2026-11-30)'}})
print('eye sockets', len(TP), 'points', 2 * len(TI), 'triangles, with', len(_tg), 'face shapes')
# 3) chin and neck
NECK_PATCHES = {'top__neckskin', 'body__base__neck', 'body__base_1__neck'}
L = max(ordered_loops(HIDX), key=len); q = HPOS[L]; c = q.mean(0); n = len(L); col = HCOL[L]; RS = []; RC = []
print('head lower edge', n, 'points at height', round(float(q[:, 1].mean()), 3))
for k, (dy, sc) in enumerate([(0, 1.0), (-0.015, 0.97), (-0.035, 0.93), (-0.06, 0.88), (-0.085, 0.85)]):
    r = q.copy(); r[:, [0, 2]] = c[[0, 2]] + (q[:, [0, 2]] - c[[0, 2]]) * sc; r[:, 1] += dy; RS.append(r); RC.append(col * (1 - 0.04 * k))
NP = np.concatenate(RS).astype(np.float32); NC = np.concatenate(RC).astype(np.float32); NI = []
for k in range(4):
    for a in range(n):
        b2 = (a + 1) % n; NI += [[k * n + a, k * n + b2, (k + 1) * n + a], [k * n + b2, (k + 1) * n + b2, (k + 1) * n + a]]
NI = np.array(NI, np.int64); NI = np.concatenate([NI, NI[:, ::-1]])
J['meshes'].append({'name': 'body__neck_smooth', 'primitives': [{'attributes': {'POSITION': add(NP, 'VEC3', 5126, minmax=True, target=34962), 'COLOR_0': add(NC, 'VEC3', 5126, target=34962)},
    'indices': add(NI.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963), 'material': _hpr['material']}]})
J['nodes'].append({'name': 'body__neck_smooth', 'mesh': len(J['meshes']) - 1})
dropped = [i for i, nd in enumerate(J['nodes']) if nd.get('name') in NECK_PATCHES]
J['scenes'][0]['nodes'] = [i for i in J['scenes'][0]['nodes'] if i not in dropped] + [len(J['nodes']) - 1]
print('neck patches left out', [J['nodes'][i]['name'] for i in dropped])
tris = 0
for i in J['scenes'][0]['nodes']:
    nd = J['nodes'][i]
    if 'mesh' in nd: tris += sum(J['accessors'][p['indices']]['count'] // 3 for p in J['meshes'][nd['mesh']]['primitives'])
print('triangles in the scene', tris)
J['scenes'][0]['extras'] = {**J['scenes'][0].get('extras', {}), 'mf_fixed_from': {'upload': os.path.basename(UP), 'sha256': hashlib.sha256(Uraw).hexdigest(), 'made': 'tools/fix_cohen_upload.py', 'fixes': ['hands', 'eye sockets', 'chin and neck']}}
while len(B) % 4: B.append(0)
J['buffers'] = [{'byteLength': len(B)}, {'uri': SRC_URI, 'byteLength': len(Fraw), 'extras': {'sha256': hashlib.sha256(Fraw).hexdigest(), 'note': 'the approved talking Cohen file (owner-review): the picture is read from it'}}]
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = os.path.join(ROOT, 'models/data/cohen_full13_talk_fixed.glb')
with open(out, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B))); f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js); f.write(struct.pack('<I4s', len(B), b'BIN\x00')); f.write(B)
print('wrote', out, os.path.getsize(out) // 1024, 'KB')
subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'meshopt_views.mjs'), out, out], check=True, env={**os.environ, 'MESHOPT_MORE': '1'})   # index lists and morph deltas packed too, so the file stays small
print('packed', os.path.getsize(out) // 1024, 'KB')
