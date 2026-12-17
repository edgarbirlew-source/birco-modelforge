# Speech mouth shapes for a character that already has face controls (tools/lifeucate/milo/facerig.py: jawOpen, smile, frown,
# brows, and the separate 'mouth' piece that slides out with jawOpen). Works on any Lifeucate character from the shared runner:
# everything is measured from the file itself (the jawOpen shape and the mouth piece), nothing is Milo-specific.
#
# Adds ARKit-named shapes to the body mesh (and the mouth piece where it shows):
#   mouthFunnel          lips round and push forward (oh, ch, sh)
#   mouthPucker          lips gather small and forward (oo, w)
#   mouthStretchLeft/Right  corners pull out wide (ee, s, teeth)
#   mouthPressLeft/Right lips press together and thin (m, b, p)
#   mouthRollLower       lower lip tucks up and in (f, v)
# then bakes the 15 speech mouth shapes (visemes, visemes.json: viseme_sil .. viseme_U) as ready-mixed shapes too, so game
# engines that drive viseme_* shapes directly (Unity / Meta lip-sync style) can use the file without the ARKit mix.
# The mix table also goes into the body's faceRig extras ('visemes'), which the Workbench Say a line player reads.
#
# usage: visemes.py IN.glb OUT.glb        (VISEME_BAKE=0 skips the baked viseme_* shapes)
import sys, os, json, struct
import numpy as np

src, dst = sys.argv[1:3]
TABLE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visemes.json')))['visemes']
raw = open(src, 'rb').read(); jl = struct.unpack_from('<I', raw, 12)[0]
g = json.loads(raw[20:20 + jl]); BIN = bytearray(raw[28 + jl:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def _view(bv, t, cnt, k, off=0):
    v = g['bufferViews'][bv]; st = v.get('byteStride', 0); it = np.dtype(t).itemsize; o = v.get('byteOffset', 0) + off
    if st and st != k * it:
        r = np.frombuffer(bytes(BIN), np.uint8, count=st * cnt, offset=o).reshape(-1, st)[:, :k * it].copy(); return r.view(t).reshape(cnt, k)
    return np.frombuffer(bytes(BIN), t, count=cnt * k, offset=o).reshape(cnt, k).copy()

def acc(i):
    """accessor as an array, sparse accessors included (facerig.py writes its shapes sparse)"""
    a = g['accessors'][i]; k = NC[a['type']]; t = CT[a['componentType']]
    out = _view(a['bufferView'], t, a['count'], k, a.get('byteOffset', 0)) if 'bufferView' in a else np.zeros((a['count'], k), t)
    sp = a.get('sparse')
    if sp:
        idx = _view(sp['indices']['bufferView'], CT[sp['indices']['componentType']], sp['count'], 1, sp['indices'].get('byteOffset', 0)).ravel()
        out[idx] = _view(sp['values']['bufferView'], t, sp['count'], k, sp['values'].get('byteOffset', 0))
    return out

def _bv(arr):
    global BIN
    BIN += b'\0' * ((-len(BIN)) % 4); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}); BIN += arr.tobytes()
    return len(g['bufferViews']) - 1

def add_dense(arr):
    arr = np.ascontiguousarray(arr.astype(np.float32)); bv = _bv(arr); g['bufferViews'][bv]['target'] = 34962
    g['accessors'].append({'bufferView': bv, 'componentType': 5126, 'count': len(arr), 'type': 'VEC3', 'min': arr.min(0).tolist(), 'max': arr.max(0).tolist()})
    return len(g['accessors']) - 1

def sparse_target(dlt):
    """a morph target stored sparse: only moved vertices (same as facerig.py)"""
    idx = np.where(np.abs(dlt).max(1) > 1e-7)[0].astype(np.uint32)
    if not len(idx): idx = np.array([0], np.uint32)
    val = np.ascontiguousarray(dlt[idx].astype(np.float32))
    iv, vv = _bv(np.ascontiguousarray(idx)), _bv(val)
    g['accessors'].append({'componentType': 5126, 'count': len(dlt), 'type': 'VEC3', 'min': np.minimum(val.min(0), 0).tolist(), 'max': np.maximum(val.max(0), 0).tolist(),
                           'sparse': {'count': int(len(idx)), 'indices': {'bufferView': iv, 'componentType': 5125}, 'values': {'bufferView': vv}}})
    return len(g['accessors']) - 1

# ---- the face: body mesh with faceRig + jawOpen, and the mouth piece ----
bodyN = next((i for i, n in enumerate(g['nodes']) if 'mesh' in n and n.get('extras', {}).get('faceRig')), None)
if bodyN is None: sys.exit('no faceRig on any mesh node: run facerig.py first')
bmesh = g['meshes'][g['nodes'][bodyN]['mesh']]; bprim = bmesh['primitives'][0]
bnames = list(bmesh.get('extras', {}).get('targetNames', []))
if 'jawOpen' not in bnames: sys.exit('the face has no jawOpen shape: run facerig.py first')
have = [k for k in ('mouthFunnel', 'mouthPucker', 'mouthPressLeft', 'viseme_aa') if k in bnames]
if have: sys.exit('speech shapes already present: ' + ', '.join(have))
P = acc(bprim['attributes']['POSITION']).astype(np.float64); Nn = acc(bprim['attributes']['NORMAL']).astype(np.float64)
BD = {k: acc(t['POSITION']).astype(np.float64) for k, t in zip(bnames, bprim['targets'])}
mouthN = next((i for i, n in enumerate(g['nodes']) if 'mesh' in n and n.get('extras', {}).get('mf_face_part') == 'mouth'), None)
H = P[:, 1].max() - P[:, 1].min(); S = H / 1.28   # facerig.py's size unit (1 for a 1.28 m character)
x, y, z = P.T

# mouth line and width: from the mouth piece (its top row lies on the painted lip line) or, without one, from the top of jawOpen
jaw = BD['jawOpen']; jm = np.abs(jaw).max(1) > 1e-6
if mouthN is not None:
    mmesh = g['meshes'][g['nodes'][mouthN]['mesh']]; mprim = mmesh['primitives'][0]; mnames = list(mmesh.get('extras', {}).get('targetNames', []))
    MP = acc(mprim['attributes']['POSITION']).astype(np.float64); MD = {k: acc(t['POSITION']).astype(np.float64) for k, t in zip(mnames, mprim['targets'])}
    order = np.argsort(MP[:, 0]); top = {}
    for px, py in MP[order][:, :2]:
        k = round(px, 5); top[k] = max(top.get(k, -1e9), py)
    LX = np.array(sorted(top)); LY = np.array([top[k] for k in LX])
else:
    MP = None; q = P[jm]; bins = np.linspace(q[:, 0].min(), q[:, 0].max(), 41); LX, LY = [], []
    for a, b in zip(bins[:-1], bins[1:]):
        s = q[(q[:, 0] >= a) & (q[:, 0] < b)]
        if len(s): LX.append((a + b) / 2); LY.append(s[:, 1].max())
    LX, LY = np.array(LX), np.array(LY)
mw = float(min(-LX.min(), LX.max())) * (1.0 if MP is not None else 0.6)
def yline(xq): return np.interp(np.clip(xq, LX.min(), LX.max()), LX, LY)
yc = float(yline(0.0)); near = jm & (np.abs(x) < 0.3 * mw); zc = float(P[near][:, 2].max()) if near.any() else float(P[jm][:, 2].max())
print('mouth half width', round(mw, 4), 'centre', [0, round(yc, 4), round(zc, 4)], 'size unit', round(S, 4))

headish = (np.abs(BD['jawOpen']).max(1) > 0) | (np.abs(y - yc) < 3 * mw)   # face rows only
front = headish & (Nn[:, 2] > 0.15) & (z > zc - 0.05 * S) & (np.abs(y - yc) < 2.5 * mw) & (np.abs(x) < 2.5 * mw)

def tdz(Nn, dx, dy, cap=0.004):
    nz = np.maximum(Nn[:, 2], 0.35); return np.clip(-(Nn[:, 0] * dx + Nn[:, 1] * dy) / nz, -cap * S, cap * S)

def fields(x, y, z, front):
    """weights around the mouth for points (x, y, z): w (whole mouth area, soft), lb (lip band), dyl (height over the lip line)"""
    yl = yline(x); dyl = y - yl
    ry = np.where(dyl > 0, 0.55 * mw, 0.95 * mw)   # upper lip up to the nose, lower lip and the top of the chin
    r2 = (x / (1.65 * mw)) ** 2 + (dyl / ry) ** 2
    w = np.where(front, np.clip(1 - r2, 0, 1) ** 2, 0)
    lb = np.exp(-(dyl / np.where(dyl > 0, 0.2 * mw, 0.32 * mw)) ** 2) * np.clip(1 - (x / (1.35 * mw)) ** 2, 0, 1)
    return w, np.where(front, lb, 0), dyl

def shapes(x, y, z, Nn, front, piece=False, jaw=None):
    """x, y, z: where each vertex sits at rest (the mouth piece's rest is folded at the lip line, so it moves like the lips)
    jaw: this mesh's jawOpen delta; funnel and pucker open the mouth a little in the middle with it, so the mouth piece shows
    (moving the lips apart without it would only stretch the painted lip line)"""
    w, lb, dyl = fields(x, y, z, front); D = {}
    def put(name, dx, dy, dz, extra=0):
        d = np.zeros((len(x), 3)); d[:, 0] = dx; d[:, 1] = dy; d[:, 2] = dz + tdz(Nn, dx, dy); d = d + extra; D[name] = np.where(front[:, None], d, 0)
    # narrowing: full inside the mouth width, fading over the cheeks; lips and the skin just above / below follow
    ax = np.abs(x); lat = np.where(ax <= mw, 1.0, np.clip(1 - (ax - mw) / (0.9 * mw), 0, 1) ** 2)
    wn = np.where(front, lat * np.exp(-(dyl / np.where(dyl > 0, 0.3 * mw, 0.75 * mw)) ** 2), 0)   # stops short of the nose
    cw = np.clip(1 - (x / (0.9 * mw)) ** 2, 0, 1) ** 1.5     # the middle of the mouth (the opening rounds there)
    J = np.zeros((len(x), 3)) if jaw is None else jaw
    flat = -(yline(x) - yc) * wn   # pulls the smile's raised corners level, so a gathered mouth reads round (not a W)
    # funnel: corners in a third, lips forward, a round opening in the middle
    put('mouthFunnel', -0.33 * x * wn, 0.5 * flat, 0.007 * S * lb + 0.002 * S * w, 0.38 * J * cw[:, None])
    # pucker: corners in by half, lips forward further, only a small opening
    put('mouthPucker', -0.5 * x * wn, 0.75 * flat, 0.011 * S * lb + 0.003 * S * w, 0.14 * J * cw[:, None])
    for side, s in (('Left', 1), ('Right', -1)):
        cx0, cy0 = s * mw, float(yline(s * mw)); dist = np.hypot(x - cx0, (y - cy0) * 1.2); R0 = 0.75 * mw
        wc = np.where(front & (dist < R0), (1 - dist / R0) ** 2, 0)
        put('mouthStretch' + side, 0.16 * mw * s * wc, -0.05 * mw * wc, -0.002 * S * wc)
        if not piece:
            sw = np.clip((s * x + 0.25 * mw) / (0.5 * mw), 0, 1); sw = sw * sw * (3 - 2 * sw)   # this side, fading over the middle
            band = np.exp(-(dyl / (0.35 * mw)) ** 2) * np.clip(1 - (x / (1.3 * mw)) ** 2, 0, 1) * sw
            # lips squeeze onto the line (the painted lip thins), corners in a little, the pressed lips bulge forward a touch
            put('mouthPress' + side, -0.06 * x * band, -0.6 * dyl * band, 0.0015 * S * band)
    if not piece:
        lo = np.where(dyl < 0, np.clip(1 + dyl / (0.55 * mw), 0, 1) ** 2, 0) * np.clip(1 - (x / (1.25 * mw)) ** 2, 0, 1)
        put('mouthRollLower', 0, 0.11 * mw * lo, -0.0045 * S * lo)
    return D

# ---- jawOpen from facerig.py creased one cheek beside the mouth corner (review speech-r1). Smooth its delta over the mesh
# (neighbour averaging on the welded surface), keeping the lip opening itself exactly as it was ----
T = acc(bprim['indices']).reshape(-1, 3).astype(np.int64)
key = np.round(P * 1e5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); nw = wid.max() + 1
WT = wid[T]; import scipy.sparse as sp
r = np.r_[WT[:, 0], WT[:, 1], WT[:, 2], WT[:, 1], WT[:, 2], WT[:, 0]]; c = np.r_[WT[:, 1], WT[:, 2], WT[:, 0], WT[:, 0], WT[:, 1], WT[:, 2]]
A = sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(nw, nw)); A.data[:] = 1; A = sp.diags(1 / np.maximum(A.sum(1).A1, 1)) @ A
dyl0 = y - yline(x); pin = (np.abs(dyl0) < 0.28 * mw) & (np.abs(x) < 1.08 * mw)   # the lips and the opening edge stay sharp
jw = np.zeros((nw, 3)); np.add.at(jw, wid, BD['jawOpen']); cnt = np.bincount(wid, minlength=nw)[:, None]; jw /= np.maximum(cnt, 1)
pinw = np.zeros(nw, bool); pinw[wid[pin]] = True; fixed = jw.copy()
for _ in range(int(os.environ.get('JAW_SMOOTH', '30'))): jw = A @ jw; jw[pinw] = fixed[pinw]
newjaw = jw[wid]; moved = np.abs(newjaw - BD['jawOpen']).max()
print('jawOpen smoothed, largest change', round(float(moved), 5))
BD['jawOpen'] = newjaw
ND = shapes(x, y, z, Nn, front, jaw=BD['jawOpen'])
for k, d in ND.items(): print('body', k, int((np.abs(d).max(1) > 1e-7).sum()), 'vertices, most', round(float(np.abs(d).max()), 5))

# the mouth piece: the same moves, weighted where it rests (folded at the lip line, like the lip vertices that carry it open)
if MP is not None:
    # facerig.py folds the piece 2-4 mm behind the lips at rest, so part way open (speech lives there: jaw 0.1-0.5) it is still
    # behind the stretched lip skin and that skin shows as orange shards across the opening (review speech-r1, and the same in
    # milo_v5_face). Fold it just under the surface instead (hidden at rest, in front from the first few percent of jaw), with the
    # fully open position unchanged.
    if os.environ.get('PIECE_LEAD', '1') == '1':
        MO = MP + MD['jawOpen']; FI0 = np.where(front)[0]
        zs = np.array([P[FI0][np.hypot(P[FI0][:, 0] - px, P[FI0][:, 1] - py) < 0.0025 * S][:, 2].max(initial=pz) for px, py, pz in MP])
        newz = np.minimum(MP[:, 2], zs - 0.00015 * S)
        newz = np.maximum(newz, np.minimum(MP[:, 2] + 0.0015 * S, zs - 0.00015 * S))   # only ever closer to the surface
        MP = MP.copy(); MP[:, 2] = newz; MD['jawOpen'] = MO - MP
        mprim['attributes']['POSITION'] = add_dense(MP)
        mprim['targets'][mnames.index('jawOpen')] = {'POSITION': sparse_target(MD['jawOpen'])}
        print('mouth piece folded nearer the surface, mean depth change', round(float(np.mean(MP[:, 2] - (MO - MD['jawOpen'])[:, 2])), 5))
    mfront = np.ones(len(MP), bool)
    # the piece rides on the lips: each piece vertex takes the body's own move at that spot (inverse-distance mix of the 6 nearest
    # lip vertices), so the lips and the piece keep the same depth order as with jaw open alone (no z-fighting specks); funnel and
    # pucker then open it in the middle with the same share of its own jawOpen as the lips get
    NB = shapes(x, y, z, Nn, front)   # body moves without the jaw share
    FI = np.where(front)[0]; d2 = ((MP[:, None, :] - P[FI][None]) ** 2).sum(2); nb = np.argsort(d2, 1)[:, :6]
    wi = 1 / (np.sqrt(np.take_along_axis(d2, nb, 1)) + 1e-5); wi /= wi.sum(1, keepdims=True)
    mcw = np.clip(1 - (MP[:, 0] / (0.9 * mw)) ** 2, 0, 1) ** 1.5; MJ = MD.get('jawOpen', np.zeros_like(MP))
    share = {'mouthFunnel': 0.38, 'mouthPucker': 0.14}
    MND = {}
    for k in ('mouthFunnel', 'mouthPucker', 'mouthStretchLeft', 'mouthStretchRight'):
        MND[k] = (NB[k][FI][nb] * wi[..., None]).sum(1) + share.get(k, 0) * MJ * mcw[:, None]
    MND = {k: v for k, v in MND.items() if np.abs(v).max() > 1e-7}

# ---- baked visemes: each is the table's mix of the shapes above and facerig.py's ----
BAKE = os.environ.get('VISEME_BAKE', '1') != '0'
def bake(base, extra):
    allD = {**base, **extra}; out = {}
    for vname, mix in TABLE.items():
        d = None
        for k, wv in mix.items():
            if k in allD: d = (0 if d is None else d) + wv * allD[k]
        out['viseme_' + vname] = d if d is not None else np.zeros_like(next(iter(allD.values())))
    return out

def append(mesh, prim, new):
    names = list(mesh.get('extras', {}).get('targetNames', []))
    for k in new: prim.setdefault('targets', []).append({'POSITION': sparse_target(new[k])}); names.append(k)
    mesh['extras'] = {**mesh.get('extras', {}), 'targetNames': names}; mesh['weights'] = list(mesh.get('weights', [])) + [0.0] * len(new)
    return names

bprim['targets'][bnames.index('jawOpen')] = {'POSITION': sparse_target(BD['jawOpen'])}
bnew = dict(ND)
if BAKE: bnew.update(bake(BD, ND))
names = append(bmesh, bprim, bnew)
print('body shapes', len(names))
if MP is not None:
    mnew = dict(MND)
    if BAKE:
        mb = bake(MD, MND); mnew.update({k: v for k, v in mb.items()})
    mn = append(mmesh, mprim, mnew); print('mouth piece shapes', len(mn))

fr = g['nodes'][bodyN]['extras']['faceRig']
fr['visemes'] = TABLE; fr['speech'] = 'tools/lifeucate/speech/visemes.py'
g['buffers'][0]['byteLength'] = len(BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('wrote', dst, len(j) + len(BIN) + 28, 'bytes')
