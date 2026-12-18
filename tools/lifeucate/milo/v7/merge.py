# Milo v7: v6 body, arms, tank top and shoulder rig + v5_speech head, face shapes, visemes and painted eyes.
# numpy/scipy/PIL only. Usage: merge.py SPEECH.glb V6.glb OUT.glb
import sys, io, json, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from gl import G
from PIL import Image, ImageDraw, ImageFilter
S, V = G(sys.argv[1]), G(sys.argv[2]); out = sys.argv[3]
g = V.g
HEADJ = [3, 4]  # neck, head (skin joint slots, same in both files)
def part(X):
    p = X.g['meshes'][0]['primitives'][0]; a = p['attributes']
    d = {k: X.acc(v) for k, v in a.items()}; d['T'] = X.acc(p['indices']).astype(np.int64).reshape(-1, 3)
    d['tg'] = [X.acc(t['POSITION']) for t in p.get('targets', [])]; d['names'] = X.g['meshes'][0].get('extras', {}).get('targetNames', [])
    J = d['JOINTS_0'].astype(int); W = d['WEIGHTS_0']; d['hs'] = sum(np.where(np.isin(J[:, k], HEADJ), W[:, k], 0) for k in range(4)); return d
s, v = part(S), part(V)
hs_ts = s['hs'][s['T']].mean(1); hs_tv = v['hs'][v['T']].mean(1)
import os
CUT = float(os.environ.get('CUT', '0.9'))
Ts = s['T'][hs_ts >= CUT]
from scipy.spatial import cKDTree as _K
_d, _ = _K(np.round(s['POSITION'][np.unique(Ts)], 5)).query(np.round(v['POSITION'], 5))
_cov = (_d < 1e-4)[v['T']].all(1)           # v6 triangle already covered by the head piece
Tv = v['T'][(hs_tv < CUT) | ((hs_tv < 0.99) & ~_cov)]
us, Ts2 = np.unique(Ts, return_inverse=True); Ts2 = Ts2.reshape(-1, 3)
uv_, Tv2 = np.unique(Tv, return_inverse=True); Tv2 = Tv2.reshape(-1, 3) + len(us)
n = len(us) + len(uv_)
P = np.vstack([s['POSITION'][us], v['POSITION'][uv_]]).astype(np.float32)
N = np.vstack([s['NORMAL'][us], v['NORMAL'][uv_]]).astype(np.float32)
UV = np.vstack([s['TEXCOORD_0'][us], v['TEXCOORD_0'][uv_]]).astype(np.float32)
J = np.vstack([s['JOINTS_0'][us], v['JOINTS_0'][uv_]]).astype(np.uint16)
W = np.vstack([s['WEIGHTS_0'][us], v['WEIGHTS_0'][uv_]]).astype(np.float32)
C = v['COLOR_0']; C = C if C.shape[1] == 4 else np.c_[C, np.ones(len(C))]
COL = np.vstack([np.ones((len(us), 4)), C[uv_]]).astype(np.float32)
T = np.vstack([Ts2, Tv2]).astype(np.uint32)
# close seam gaps: add original triangles whose corners already exist in the merged mesh and that sit on open edges
from scipy.spatial import cKDTree as _K2
for _it in range(3):
    _, wid = np.unique(np.round(P, 5), axis=0, return_inverse=True); wid = wid.ravel()
    WT = wid[T.astype(np.int64)]
    e = np.sort(np.vstack([WT[:, [0, 1]], WT[:, [1, 2]], WT[:, [2, 0]]]), 1); ue, ce = np.unique(e, axis=0, return_counts=True)
    openE = set(map(tuple, ue[ce == 1])); have = set(map(tuple, np.sort(WT, 1)))
    tree = _K2(P); add = []
    for src, off_P in ((s, None), (v, None)):
        d, ix = tree.query(src['POSITION']); ok = d < 1e-5
        for t in src['T']:
            if not ok[t].all(): continue
            mt = ix[t]; wt = wid[mt]; key = tuple(sorted(wt))
            if key in have or len(set(wt)) < 3: continue
            ed = [tuple(sorted((wt[a], wt[b]))) for a, b in ((0, 1), (1, 2), (2, 0))]
            if sum(x in openE for x in ed) >= 2: add.append(mt); have.add(key)
    if not add: break
    T = np.vstack([T, np.array(add, dtype=np.uint32)])
    print('seam fill pass', _it, len(add))
names = s['names']; vmap = {nm: i for i, nm in enumerate(v['names'])}
tg = []
for i, nm in enumerate(names):
    a = s['tg'][i][us]; b = v['tg'][vmap[nm]][uv_] if nm in vmap else np.zeros((len(uv_), 3))
    tg.append(np.vstack([a, b]).astype(np.float32))
# seam check: open edges of the head piece should sit on open edges of the body piece
def open_pos(TT, PP):
    e = np.sort(np.vstack([TT[:, [0, 1]], TT[:, [1, 2]], TT[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True)
    return np.round(PP[np.unique(u[c == 1])], 4)
from scipy.spatial import cKDTree
a = open_pos(Ts2, P); b = open_pos(Tv2, P); d, _ = cKDTree(b).query(a)
seam = dict(head_open=len(a), body_open=len(b), head_open_on_body_mm50=float(np.median(d) * 1000), head_open_matched=float((d < 1e-3).mean()))
# body primitive
pr = g['meshes'][0]['primitives'][0]
pr['attributes'] = dict(POSITION=V.add(P, 5126, 'VEC3', 34962, True), NORMAL=V.add(N, 5126, 'VEC3', 34962), TEXCOORD_0=V.add(UV, 5126, 'VEC2', 34962),
                        JOINTS_0=V.add(J, 5123, 'VEC4', 34962), WEIGHTS_0=V.add(W, 5126, 'VEC4', 34962), COLOR_0=V.add(COL, 5126, 'VEC4', 34962))
pr['indices'] = V.add(T.ravel(), 5125, 'SCALAR', 34963)
def sparse(t):
    nz = np.where(np.abs(t).max(1) > 1e-7)[0].astype(np.uint32)
    if len(nz) == 0: nz = np.array([0], np.uint32)
    ii = V.add(nz, 5125, 'SCALAR'); vi = V.add(t[nz].astype(np.float32), 5126, 'VEC3')
    ai, av = g['accessors'].pop(), g['accessors'].pop()   # keep only their buffer views
    acc = {'componentType': 5126, 'count': len(t), 'type': 'VEC3', 'min': t.min(0).tolist(), 'max': t.max(0).tolist(),
           'sparse': {'count': int(len(nz)), 'indices': {'bufferView': av['bufferView'], 'componentType': 5125}, 'values': {'bufferView': ai['bufferView']}}}
    g['accessors'].append(acc); return len(g['accessors']) - 1
pr['targets'] = [{'POSITION': sparse(t)} for t in tg]
g['meshes'][0].setdefault('extras', {})['targetNames'] = names
g['meshes'][0]['weights'] = [0.0] * len(names)
for nd in g['nodes']:
    if nd.get('mesh') == 0 and 'weights' in nd: nd['weights'] = [0.0] * len(names)
# texture: v6 atlas, head islands repainted from the v5_speech atlas
def img(X, ti):
    im = X.g['images'][X.g['textures'][ti]['source']]; bv = X.g['bufferViews'][im['bufferView']]
    return Image.open(io.BytesIO(bytes(X.B[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGBA')
bi = g['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']
A6 = img(V, bi); A5 = img(S, S.g['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']).resize(A6.size)
w, h = A6.size; M = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(M)
for t in Ts: dr.polygon([(float(s['TEXCOORD_0'][k, 0] * w), float(s['TEXCOORD_0'][k, 1] * h)) for k in t], fill=255)
M = M.filter(ImageFilter.MaxFilter(5))
A = Image.composite(A5, A6, M)
def put(imgobj, mode='RGBA'):
    b = io.BytesIO(); imgobj.convert(mode).save(b, 'PNG', optimize=True); data = b.getvalue()
    V.B += b'\0' * ((-len(V.B)) % 4); off = len(V.B); V.B += data
    g['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
    g['images'].append({'bufferView': len(g['bufferViews']) - 1, 'mimeType': 'image/png'}); g['textures'].append({'sampler': 0, 'source': len(g['images']) - 1})
    return len(g['textures']) - 1
g['materials'][0]['pbrMetallicRoughness']['baseColorTexture'] = {'index': put(A, 'RGB')}
# hair: own material (grey texture x colour factor, linear space) so games can recolour it;
# hair triangles painted skin-colour at the hairline stay on the normal material so the default look is unchanged
hp = g['meshes'][3]['primitives'][0]; HU = V.acc(hp['attributes']['TEXCOORD_0']); HT = V.acc(hp['indices']).astype(np.int64).reshape(-1, 3)
srgb = np.asarray(A.convert('RGB')).astype(np.float32) / 255
lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
def samp(uv): x = np.clip((uv[:, 0] * w).astype(int), 0, w - 1); y = np.clip((uv[:, 1] * h).astype(int), 0, h - 1); return lin[y, x]
tc = (samp(HU[HT[:, 0]]) + samp(HU[HT[:, 1]]) + samp(HU[HT[:, 2]]) + samp(HU[HT].mean(1))) / 4
skin = np.median(samp(s['TEXCOORD_0'][Ts].mean(1)), 0); hairc = np.median(tc, 0)
is_hair = np.linalg.norm(tc - hairc, axis=1) < np.linalg.norm(tc - skin, axis=1)
HM = Image.new('L', (w, h), 0); dh = ImageDraw.Draw(HM)
for t in HT[is_hair]: dh.polygon([(float(HU[k, 0] * w), float(HU[k, 1] * h)) for k in t], fill=255)
m = np.asarray(HM.filter(ImageFilter.MaxFilter(3))) > 0
lum = lin @ np.array([0.2126, 0.7152, 0.0722]); c = lin[np.asarray(HM) > 0].mean(0); lm = lum[np.asarray(HM) > 0].mean()
k = float((c / lm).max()); gl_ = np.clip(lum * k, 0, 1); fac = (c / (lm * k)).tolist()
gs = np.where(gl_ <= 0.0031308, gl_ * 12.92, 1.055 * gl_ ** (1 / 2.4) - 0.055)
gs = np.where(m, gs, 0.5)
hair_mat = json.loads(json.dumps(g['materials'][0])); hair_mat['name'] = 'hair'
hair_mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': put(Image.fromarray((gs * 255).round().astype(np.uint8), 'L'), 'L')}
hair_mat['pbrMetallicRoughness']['baseColorFactor'] = fac + [1.0]
g['materials'].append(hair_mat)
fringe = json.loads(json.dumps(hp)); fringe['indices'] = V.add(HT[~is_hair].ravel().astype(np.uint32), 5125, 'SCALAR', 34963); fringe['material'] = 0
hp['indices'] = V.add(HT[is_hair].ravel().astype(np.uint32), 5125, 'SCALAR', 34963); hp['material'] = len(g['materials']) - 1
g['meshes'][3]['primitives'].append(fringe)
# drop the v6 eyeball/lid/socket meshes (nodes 28+, meshes 5+, their materials and textures)
g['nodes'][6]['children'] = [c for c in g['nodes'][6]['children'] if c < 28]
g['nodes'] = g['nodes'][:28]; g['meshes'] = g['meshes'][:5]
eye_tex = {g['materials'][i]['pbrMetallicRoughness'].get('baseColorTexture', {}).get('index') for i in range(6, 12)} - {None}
keep = [i for i in range(len(g['materials'])) if not 6 <= i < 12]; remap = {o: i for i, o in enumerate(keep)}
g['materials'] = [g['materials'][i] for i in keep]
for m in g['meshes']:
    for q in m['primitives']:
        if 'material' in q: q['material'] = remap[q['material']]
# textures: drop eye textures, unused images
used_t = set()
for m in g['materials']:
    for kk in ('normalTexture', 'occlusionTexture', 'emissiveTexture'):
        if kk in m: used_t.add(m[kk]['index'])
    for kk in ('baseColorTexture', 'metallicRoughnessTexture'):
        if kk in m.get('pbrMetallicRoughness', {}): used_t.add(m['pbrMetallicRoughness'][kk]['index'])
tk = sorted(used_t); tr = {o: i for i, o in enumerate(tk)}; texs = [g['textures'][i] for i in tk]
ik = sorted({t['source'] for t in texs}); ir = {o: i for i, o in enumerate(ik)}
for t in texs: t['source'] = ir[t['source']]
g['images'] = [g['images'][i] for i in ik]; g['textures'] = texs
sk = sorted({t['sampler'] for t in texs}); sr = {o: i for i, o in enumerate(sk)}
for t in texs: t['sampler'] = sr[t['sampler']]
g['samplers'] = [g['samplers'][i] for i in sk]
for m in g['materials']:
    for kk in ('normalTexture', 'occlusionTexture', 'emissiveTexture'):
        if kk in m: m[kk]['index'] = tr[m[kk]['index']]
    for kk in ('baseColorTexture', 'metallicRoughnessTexture'):
        if kk in m.get('pbrMetallicRoughness', {}): m['pbrMetallicRoughness'][kk]['index'] = tr[m['pbrMetallicRoughness'][kk]['index']]
rig = g['scenes'][0].setdefault('extras', {}); rig['hair_material'] = 'hair'
V.save(out)
tris = sum(V.g['accessors'][q['indices']]['count'] // 3 for m in g['meshes'] for q in m['primitives'])
print(json.dumps(dict(hair_tris=int(is_hair.sum()), fringe_tris=int((~is_hair).sum()), head_tris=len(Ts), body_tris=len(Tv), verts=n, targets=len(names), tris=tris, seam=seam, hair_factor=[round(x, 3) for x in fac])))
assert tris < 100000
