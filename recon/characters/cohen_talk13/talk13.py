# Cohen talking full body (Edgar 2026-11-30 01:10Z "how did we go from having a rigged face to not having a rigged face?",
# 01:07Z "how do I get him to talk though?").
# Head = approved v7 face + ears13 (the face in the review sheet Edgar picked), NOT the v8 face: the v8 rig only lends
# its MOVES. Each face shape is the v8 rig's change (pose7.posed(w) - posed({})) added onto the v7 head:
#   baseline verts take the change directly, refined ear-zone verts by barycentric weights on the baseline triangles,
#   and every ear-zone vert is locked (weight 0), so the ears never move.
# Mouth inside (pouch and teeth) comes from the v8 rig with its own changes. Eyes stay the v7 eyes.
# Morphs: 8 picker shapes (jaw open, smile, blink, pucker, funnel, brows up, frown, lips apart) plus a compact basis
# (PCA of every tracked frame of his three clips) that plays his spoken line, his smile and his blink exactly as the
# v8 rig posed them, frame by frame; no head turn (the head stays on the neck).
# Output: one GLB = body/clothes (assemble.py NO_HEAD=1 output) + this head; photo paint marked as painted (unlit).
# Usage: NO_BALD=1 OLD_EAR=1 HAIR_STYLE=none python talk13.py ears13.npz body.glb body.glb.head.npz out.glb
import os, sys, json, struct, pickle, numpy as np, open3d as o3d, trimesh
sys.path.insert(0, '/tmp/claude-0/cohen/src')
import pose7 as P
E = np.load(sys.argv[1], allow_pickle=True); BODY = sys.argv[2]; HN = np.load(sys.argv[3]); OUT = sys.argv[4]
G = P.G; V0 = G['V']; F0 = G['F']; nA = len(V0); NB = int(E['n_base']); assert NB == nA
VE, FE, CE, EAR, VB = E['V'], E['F'], E['col'], E['ear'], E['V_refined_base']; NR = len(VE)
nVm = len(P.Vm); R = P.posed({})

# ---- head change -> refined head (baseline verts direct, refined verts barycentric), ears locked --------------------
sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(o3d.core.Tensor(V0.astype(np.float32)), o3d.core.Tensor(F0.astype(np.uint32)))
q = sc.compute_closest_points(o3d.core.Tensor(VB[nA:].astype(np.float32)))
tid = q['primitive_ids'].numpy(); uv = q['primitive_uvs'].numpy(); tri = F0[tid]
bw = np.c_[1 - uv.sum(1), uv[:, 0], uv[:, 1]]
LOCK = (EAR <= 0).astype(np.float32)
def head_delta(dH):                         # dH (nA,3) -> (NR,3)
    out = np.zeros((NR, 3), np.float32); out[:nA] = dH
    out[nA:] = (dH[tri] * bw[..., None]).sum(1)
    return out * LOCK[:, None]

# ---- trimmed head (hood strip removed in assemble.py) + mouth inside -----------------------------------------------
keep = HN['keepv']; remap = -np.ones(NR, int); remap[keep] = np.arange(len(keep))
colH = HN['col'].copy(); earK = EAR[keep] > 0; colH[earK] = CE[keep][earK]        # neck retone from assemble, ears13 paint
FH = remap[FE]; FH = FH[(FH >= 0).all(1)]
# the scan's inner lip surface (behind the lip line) was painted skin: when he opens his mouth it showed as pale ragged
# plates under the upper lip. It takes the mouth lining's colour instead (pink just inside, darker deeper in).
lpv = np.asarray(P.lp); lpv = lpv[lpv < nA]; lc = V0[lpv].mean(0)
VK = VE[keep]; rel_ = VK - lc; dep = -(rel_ @ G['fwd'])
hw = np.abs((V0[lpv] - lc) @ G['xa']).max() * 0.92
NK = trimesh.Trimesh(VE, FE, process=False).vertex_normals[keep]
inl = ((rel_ @ G['xa']) / hw) ** 2 + ((rel_ @ G['ya']) / 0.009) ** 2 < 1
inl &= (dep > 0.0015) & ((NK @ G['fwd']) < 0.35)
inl &= (keep >= int(G['nS'])) & (keep < nA)
t_ = np.clip((dep[inl] - 0.0015) / 0.008, 0, 1)[:, None]
colH[inl] = np.array([0.42, 0.20, 0.20])[None] * (1 - t_) + np.array([0.10, 0.03, 0.03])[None] * t_
print('inner lip verts recoloured', int(inl.sum()))
MF = G['F'][:0]; M = P.M; mf = M['F'].copy()
inner = np.arange(nA, nVm); nI = len(inner)
mi = np.where(mf >= nA, mf - nA + len(keep), remap[np.minimum(mf, NR - 1)])
mi = mi[(mi >= 0).all(1)]
VI = R[nA:nVm]; CI = P.COL[nA:nVm]
VH = np.r_[VE[keep], VI].astype(np.float32); FHall = np.r_[FH, mi].astype(np.uint32); CH = np.r_[colH, CI]
print('head verts', len(VH), 'faces', len(FHall), '(mouth inside', nI, 'verts,', len(mi), 'faces)')

def full_delta(w):
    Pp = P.posed(w); d = head_delta(Pp[:nA] - R[:nA])[keep]
    return np.r_[d, (Pp[nA:nVm] - R[nA:nVm])].astype(np.float32)

PICK = [('jawOpen', {'jawOpen': 1.0}), ('smile', {'mouthSmileLeft': 1.0, 'mouthSmileRight': 1.0}),
        ('blink', {'eyeBlinkLeft': 1.0, 'eyeBlinkRight': 1.0}), ('pucker', {'mouthPucker': 1.0}), ('funnel', {'mouthFunnel': 1.0}),
        ('browsUp', {'browInnerUp': 1.0, 'browOuterUpLeft': 1.0, 'browOuterUpRight': 1.0}),
        ('frown', {'mouthFrownLeft': 1.0, 'mouthFrownRight': 1.0}), ('lipsApart', {'mouthLowerDownLeft': 0.6, 'mouthLowerDownRight': 0.6, 'mouthUpperUpLeft': 0.4, 'mouthUpperUpRight': 0.4})]
DP = [full_delta(w) for _, w in PICK]
# whatever head skin sits inside the open mouth (inside the loop the lining hangs from, jaw open) is inner lip: lining colour
from matplotlib.path import Path as _Path
rimv = np.unique(mi[mi < len(keep)]); Pj = VH[:len(keep)] + DP[0][:len(keep)]
p2 = np.c_[Pj @ G['xa'], Pj @ G['ya']]; cen = p2[rimv].mean(0)
from scipy.spatial import ConvexHull
hl = p2[rimv][ConvexHull(p2[rimv]).vertices]; hl = cen + (hl - cen) * 0.97
ins = _Path(hl).contains_points(p2); ins[rimv] = False
ins &= ((Pj - Pj[rimv].mean(0)) @ G['fwd']) < 0.004
ins &= (keep >= int(G['nS'])) & (keep < nA)
dz = np.clip(((Pj[rimv].mean(0) - Pj[ins]) @ G['fwd'] + 0.010) / 0.012, 0, 1)[:, None]      # front edge pink, deeper darker
lining = np.array([0.40, 0.17, 0.17])[None] * (1 - dz) + np.array([0.16, 0.05, 0.05])[None] * dz
colH[ins] = lining; CH[:len(keep)][ins] = lining
print('head verts inside the open mouth recoloured', int(ins.sum()))

# ---- his clips, frame by frame, then a compact basis ---------------------------------------------------------------
WD = pickle.load(open('/tmp/claude-0/cohen/v8/clip/out/weights_dump.pkl', 'rb'))
SEG = json.load(open('/tmp/claude-0/cohen/v8/clip/segments.json'))['segments_s']; FPS = 30.0
clips = []
for name, t0, t1 in SEG:
    fr = [f for f in range(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1) if f in WD]
    clips.append((name, fr))
allf = sorted({f for _, fr in clips for f in fr}); print('frames', len(allf))
DF = {f: full_delta(dict(WD[f][0])) for f in allf}
X = np.stack([DF[f].ravel() for f in allf])                               # frames x (N*3)
sup = np.where(np.abs(np.r_[X, np.stack([d.ravel() for d in DP])]).reshape(-1, len(VH), 3).max((0, 2)) > 2e-5)[0]
Xs = X.reshape(len(allf), len(VH), 3)[:, sup].reshape(len(allf), -1)
U, S_, Vt = np.linalg.svd(Xs, full_matrices=False)
K = int(os.environ.get('PCA_K', '20')); ev = (S_[:K] ** 2).sum() / (S_ ** 2).sum()
B = Vt[:K]; Wt = Xs @ B.T                                                 # frame weights
err = np.abs(Wt @ B - Xs).reshape(len(allf), -1, 3); print('basis', K, 'energy', round(float(ev), 5), 'max frame error mm', round(float(np.linalg.norm(err, axis=2).max() * 1000), 3))
sc_ = np.abs(B).max(1) * 1.0001; Bn = B / sc_[:, None]; Wt = Wt * sc_[None]   # basis shapes scaled to 1 m peak; weights carry the scale
fidx = {f: i for i, f in enumerate(allf)}

# ---- GLB merge --------------------------------------------------------------------------------------------------
b = open(BODY, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
bin_ = bytearray(b[20 + n + 8:]);
def add(data, target=None):
    while len(bin_) % 4: bin_.append(0)
    off = len(bin_); bin_.extend(data); bv = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
    if target: bv['target'] = target
    j['bufferViews'].append(bv); return len(j['bufferViews']) - 1
def acc(arr, ctype, typ, target=None, minmax=False, normalized=False):
    a = {'bufferView': add(arr.tobytes(), target), 'componentType': ctype, 'count': int(len(arr)), 'type': typ}
    if normalized: a['normalized'] = True
    if minmax: a['min'] = arr.min(0).tolist() if arr.ndim > 1 else [float(arr.min())]; a['max'] = arr.max(0).tolist() if arr.ndim > 1 else [float(arr.max())]
    j['accessors'].append(a); return len(j['accessors']) - 1
supi = sup.astype(np.uint32); ibv = add(supi.tobytes())
def sparse_target(D):                                   # float32 sparse (three.js GLTFLoader mis-scales normalized sparse values)
    v = np.ascontiguousarray(D, np.float32)
    a = {'componentType': 5126, 'count': len(VH), 'type': 'VEC3',
         'sparse': {'count': int(len(sup)), 'indices': {'bufferView': ibv, 'componentType': 5125}, 'values': {'bufferView': add(v.tobytes())}},
         'min': v.min(0).tolist(), 'max': v.max(0).tolist()}
    j['accessors'].append(a); return len(j['accessors']) - 1
targets = [{'POSITION': sparse_target(d[sup])} for d in DP] + [{'POSITION': sparse_target(Bn[k].reshape(-1, 3))} for k in range(K)]
tnames = [p for p, _ in PICK] + ['clip_basis_%02d' % k for k in range(K)]
lin = lambda C: (np.clip(np.nan_to_num(C, nan=0.5), 0, 1) ** 2.2).astype(np.float32)
mat = {'name': 'as_painted_vertex', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 1.0},
       'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_as_painted': True}}   # single-sided: the inner side of the lips must not show through the open mouth
# old scan skin left inside the new head: the body's neck piece reached up behind the lips, and showed as pale ragged
# plates inside his open mouth. Neck-piece faces up at lip height and forward of the throat go.
DTp = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}
def _acc(i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
    return np.frombuffer(bytes(bin_), DTp[a['componentType']], a['count'] * c, bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
lipc = V0[int(G['nS']) + 13]
for nd in list(j['nodes']):
    if 'mesh' not in nd or not nd.get('name', '').endswith('__neck'): continue
    for p in j['meshes'][nd['mesh']]['primitives']:
        Vb = _acc(p['attributes']['POSITION']); Fb = _acc(p['indices']).reshape(-1, 3)
        inside = (Vb[:, 1] > lipc[1] - 0.037) & (Vb[:, 2] > lipc[2] - 0.040)
        keepf = ~inside[Fb].any(1)
        if (~keepf).any():
            p['indices'] = acc(np.ascontiguousarray(Fb[keepf].astype(np.uint32).ravel()), 5125, 'SCALAR', 34963)
            print(nd['name'], 'faces removed inside the head', int((~keepf).sum()), 'of', len(Fb))
for m in j['materials']:
    if m.get('name') == 'cohen_skin': m.setdefault('extensions', {})['KHR_materials_unlit'] = {}; m.setdefault('extras', {})['mf_as_painted'] = True
j['materials'].append(mat); im = len(j['materials']) - 1
for me in j['meshes']:
    for p in me['primitives']:
        if p.get('material') is None and 'COLOR_0' in p['attributes']: p['material'] = im
head_prim = {'attributes': {'POSITION': acc(VH, 5126, 'VEC3', 34962, True), 'COLOR_0': acc(lin(CH), 5126, 'VEC3', 34962)},
             'indices': acc(FH.astype(np.uint32).ravel(), 5125, 'SCALAR', 34963), 'material': im, 'targets': targets}
j['meshes'].append({'name': 'head__v7_ears13_talk', 'primitives': [head_prim], 'weights': [0.0] * len(targets), 'extras': {'targetNames': tnames}})
j['nodes'].append({'name': 'head__v7_ears13_talk', 'mesh': len(j['meshes']) - 1, 'extras': {'mf_face_rig': {'picker': [p for p, _ in PICK], 'clips': [c for c, _ in clips]}}})
headnode = len(j['nodes']) - 1
col0 = np.nan_to_num(np.load('/tmp/claude-0/cohen/v8/head_col.npy'), nan=0.5)
eV = E['eyeV'].astype(np.float32); eF = E['eyeF'].astype(np.uint32); eC = col0[NB:NB + len(eV)]
j['meshes'].append({'name': 'eyes__v7', 'primitives': [{'attributes': {'POSITION': acc(eV, 5126, 'VEC3', 34962, True), 'COLOR_0': acc(lin(eC), 5126, 'VEC3', 34962)},
                                                      'indices': acc(eF.ravel(), 5125, 'SCALAR', 34963), 'material': im}]})
j['nodes'].append({'name': 'eyes__v7', 'mesh': len(j['meshes']) - 1})
eyenode = len(j['nodes']) - 1
# mouth inside (pouch, teeth, tongue): not photo paint, so it is LIT (the teeth read as teeth, not flat beige plates);
# its own mesh with the same shapes, driven by the same clip channels; it shares the lip-edge verts it hangs from
U = np.unique(mi); um = -np.ones(len(VH), int); um[U] = np.arange(len(U)); VU = VH[U]
import trimesh
NU = trimesh.Trimesh(VU, um[mi], process=False).vertex_normals.astype(np.float32)
CU = CH[U].copy(); CU[U < len(keep)] = [0.42, 0.20, 0.20]          # the lip-edge strip the lining hangs from: lining pink, not skin paint
full = lambda D: (lambda Z: (Z.__setitem__(sup, D.reshape(-1, 3)), Z)[1])(np.zeros((len(VH), 3), np.float32))
mt = [{'POSITION': acc(np.ascontiguousarray(d[U], np.float32), 5126, 'VEC3', None, True)} for d in DP] + \
     [{'POSITION': acc(np.ascontiguousarray(full(Bn[k])[U], np.float32), 5126, 'VEC3', None, True)} for k in range(K)]
j['materials'].append({'name': 'mouth_inside', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.45}, 'doubleSided': True})
j['meshes'].append({'name': 'mouth__inside', 'primitives': [{'attributes': {'POSITION': acc(VU, 5126, 'VEC3', 34962, True), 'NORMAL': acc(NU, 5126, 'VEC3', 34962),
    'COLOR_0': acc(lin(CU), 5126, 'VEC3', 34962)}, 'indices': acc(um[mi].astype(np.uint32).ravel(), 5125, 'SCALAR', 34963),
    'material': len(j['materials']) - 1, 'targets': mt}], 'weights': [0.0] * len(mt), 'extras': {'targetNames': tnames}})
j['nodes'].append({'name': 'mouth__inside', 'mesh': len(j['meshes']) - 1}); mouthnode = len(j['nodes']) - 1
j['scenes'][0]['nodes'] += [headnode, eyenode, mouthnode]
NT = len(targets); j['animations'] = []
NICE = {'Spoken line': 'talk_spoken_line', 'Smile': 'smile', 'Blink': 'blink'}
for name, fr in clips:
    t = (np.arange(len(fr)) / FPS).astype(np.float32)
    w = np.zeros((len(fr), NT), np.float32); w[:, len(PICK):] = Wt[[fidx[f] for f in fr]]
    w = np.r_[w, np.zeros((1, NT), np.float32)]; t = np.r_[t, t[-1] + 0.2].astype(np.float32)   # settle back to rest
    ai = acc(t, 5126, 'SCALAR', None, True); ao = acc(w.ravel(), 5126, 'SCALAR')
    j['animations'].append({'name': NICE.get(name, name), 'samplers': [{'input': ai, 'output': ao, 'interpolation': 'LINEAR'}],
                            'channels': [{'sampler': 0, 'target': {'node': headnode, 'path': 'weights'}}, {'sampler': 0, 'target': {'node': mouthnode, 'path': 'weights'}}]})
for e in ('KHR_materials_unlit',):
    j.setdefault('extensionsUsed', []).append(e) if e not in j.get('extensionsUsed', []) else None
while len(bin_) % 4: bin_.append(0)
j['buffers'] = [{'byteLength': len(bin_)}]
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
out = b'glTF' + struct.pack('<II', 2, 28 + len(js) + len(bin_)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(bin_)) + b'BIN\x00' + bytes(bin_)
open(OUT, 'wb').write(out)
print('wrote', OUT, round(len(out) / 1e6, 2), 'MB;', NT, 'morphs on', len(sup), 'verts; clips', [(NICE.get(c, c), len(f)) for c, f in clips])
print('ear verts moved by any morph:', bool(np.abs(np.stack([d for d in DP])[:, :len(keep)][:, earK]).max() > 0))
