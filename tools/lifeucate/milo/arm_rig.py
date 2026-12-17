# Arms that move like a person's: shoulder (clavicle) bones, and Wave and Cheer re-authored from aims.
# usage: arm_rig.py IN.glb OUT.glb
#
# Why (owner, Dec 17, Milo round 9): "who cheers with their palms down?"; elbows barely bent in Wave and Cheer (stick arms);
# raising an arm pinched the deltoid and pulled the back skin, seen from the side and the back.
#
# 1. shoulder.L / shoulder.R: a bone from the base of the neck (the collarbone's inner end) to the upper-arm joint, parent of the
#    upper arm. Skin on the top of the shoulder and the trapezius moves part-way from chest to shoulder. In every clip, an arm
#    lifted past 50 degrees hands part of the lift (up to 30 degrees) to the shoulder bone, the way a collarbone rises: the shoulder
#    joint rides up instead of the skin folding into it (linear-blend skinning pinches worst where one blend spans a big angle).
# 2. Wave and Cheer are rebuilt from where each bone should point, not from the rig's stock curves:
#    Cheer: both arms up in a V (126-134 degrees), palms facing forward, elbows bent 20-42 degrees inward towards the head and
#    pumping twice a loop, wrists following a beat late. Wave: right upper arm out to the side and a little forward, forearm up,
#    palm forward; the elbow opens and closes (63-107 degrees) three times a loop so the hand sweeps side to side, the wrist following a beat late;
#    the left arm hangs relaxed with a soft elbow.
# The palm faces along the elbow's hinge axis, so palm direction and elbow bend are set together (no twist added on top).
import sys, os, json, struct, numpy as np
from scipy.spatial.transform import Rotation as R

src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); BIN = bytearray(b[28 + n:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; k = K[a['type']]; ct = CT[a['componentType']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0); it = np.dtype(ct).itemsize
    if st and st != k * it:
        return np.frombuffer(bytes(BIN), np.uint8, count=st * a['count'], offset=off).reshape(-1, st)[:, :k * it].copy().view(ct).reshape(a['count'], k)
    return np.frombuffer(bytes(BIN), ct, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()
def add(arr, ct, typ, target=None, minmax=False):
    global BIN
    BIN += b'\0' * ((-len(BIN)) % 4); raw = np.ascontiguousarray(arr.astype(CT[ct])).tobytes()
    bv = {'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(raw)}
    if target: bv['target'] = target
    g['bufferViews'].append(bv); BIN += raw
    a = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ct, 'count': int(len(arr)), 'type': typ}
    if minmax: a['min'] = np.asarray(arr).reshape(len(arr), -1).min(0).tolist(); a['max'] = np.asarray(arr).reshape(len(arr), -1).max(0).tolist()
    g['accessors'].append(a); return len(g['accessors']) - 1

N = g['nodes']; idx = {nd.get('name'): i for i, nd in enumerate(N)}
skin = g['skins'][0]; J = skin['joints']; IB = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4)
jw = {N[j]['name']: np.linalg.inv(IB[k].T)[:3, 3] for k, j in enumerate(J)}   # bind-pose joint positions (model space)
if 'shoulder.L' in idx: sys.exit('already has shoulder bones')
for nm in ('chest', 'upperarm.L', 'upperarm.R'): assert np.allclose(N[idx[nm]].get('rotation', [0, 0, 0, 1]), [0, 0, 0, 1])
chest = idx['chest']

# ---- 1. shoulder bones -------------------------------------------------------------------------------------------------
S = jw['upperarm.L'][1] - jw['hips'][1]   # torso size: hips to shoulder height (Milo 0.34 m)
piv = {}
for side, s in (('L', 1), ('R', -1)):
    ua = jw['upperarm.' + side]; ne = jw['neck']
    p = np.array([ne[0] + s * 0.07 * S, ua[1] - 0.05 * S, ne[2] + 0.02 * S]); piv[side] = p   # inner end of the collarbone
    nu = idx['upperarm.' + side]
    g['nodes'].append({'name': 'shoulder.' + side, 'translation': (p - jw['chest']).tolist(), 'children': [nu]})
    si = len(g['nodes']) - 1; idx['shoulder.' + side] = si
    N[chest]['children'] = [c if c != nu else si for c in N[chest]['children']]
    N[nu]['translation'] = (ua - p).tolist()
    J.append(si); IB = np.concatenate([IB, np.eye(4)[None]]); IB[-1][3, :3] = -p   # column-major: translation in the last row
skin['inverseBindMatrices'] = add(IB.reshape(-1, 16), 5126, 'MAT4')
jn = [N[j]['name'] for j in J]; kc = jn.index('chest')
def smooth(v, a, b_): t = np.clip((v - a) / (b_ - a), 0, 1); return t * t * (3 - 2 * t)
moved = 0
TORSO_IN, TORSO_OUT = float(os.environ.get('TORSO_IN', '0.24')), float(os.environ.get('TORSO_OUT', '0.0'))
TORSO_Y0, TORSO_Y1 = float(os.environ.get('TORSO_Y0', '0.32')), float(os.environ.get('TORSO_Y1', '0.02'))
TOP_SLEEVELESS = os.environ.get('TOP_SLEEVELESS', '0') == '1'
CHEER_EL = float(os.environ.get('CHEER_EL', '118'))
  # torso side: fully chest at |x| < upper-arm joint - 0.14 S, untouched past - 0.05 S
for mi, nd in enumerate(N):
    if 'mesh' not in nd or nd.get('skin') != 0: continue
    for pr in g['meshes'][nd['mesh']]['primitives']:
        at = pr['attributes']; P = acc(at['POSITION']); Jt = acc(at['JOINTS_0']).astype(np.int32); W = acc(at['WEIGHTS_0']).astype(np.float64)
        for side, s in (('L', 1), ('R', -1)):
            ks = jn.index('shoulder.' + side); ua = jw['upperarm.' + side]
            lat = s * (P[:, 0] - jw['neck'][0])
            f = smooth(lat, 0.16 * S, 0.34 * S) * smooth(P[:, 1], ua[1] - 0.16 * S, ua[1] - 0.04 * S) * (lat > 0)   # top of the shoulder only, not the torso side under the armpit
            wc = (W * (Jt == kc)).sum(1); give = wc * f; sel = give > 1e-4; moved += sel.sum()
            for v in np.where(sel)[0]:
                c = np.where(Jt[v] == kc)[0][0]; W[v, c] -= give[v]
                free = np.where(W[v] <= 1e-6)[0]
                if len(free): slot = free[0]
                else: slot = np.argmin(np.where(np.arange(4) == c, 9, W[v])); W[v, slot] = 0
                Jt[v, slot] = ks; W[v, slot] += give[v]
        # the torso side under each arm (shirt and skin alike, by position, so layers stay together) keeps to the chest: when it followed
        # the arm, raising the arm dragged the shirt's armhole and the side of the chest up into the armpit as a white smear
        for side, s in (('L', 1), ('R', -1)):
            ku = jn.index('upperarm.' + side); ua = jw['upperarm.' + side]; lat = s * P[:, 0]
            ft = (1 - smooth(lat, abs(ua[0]) - TORSO_IN * S, abs(ua[0]) - TORSO_OUT * S)) * (1 - smooth(P[:, 1], ua[1] - TORSO_Y0 * S, ua[1] - TORSO_Y1 * S))
            if g['meshes'][nd['mesh']].get('name', '').startswith('top') and TOP_SLEEVELESS:
                # a sleeveless top has nothing on the arm: its armhole edge keeps to the chest, or it flies up into the armpit as a white tuft
                ft = np.maximum(ft, 1 - smooth(lat, abs(ua[0]) + 0.02 * S, abs(ua[0]) + 0.10 * S))
            for v in np.where((Jt == ku).any(1) & (ft > 1e-3))[0]:
                c = np.where(Jt[v] == ku)[0][0]; extra = W[v, c] * ft[v]; W[v, c] -= extra
                sl = np.where(Jt[v] == kc)[0]
                if len(sl): W[v, sl[0]] += extra
                else:
                    free = np.where(W[v] <= 1e-6)[0]; slot = free[0] if len(free) else np.argmin(np.where(np.arange(4) == c, 9, W[v]))
                    if not len(free): W[v, slot] = 0
                    Jt[v, slot] = kc; W[v, slot] += extra
        W /= W.sum(1, keepdims=True)
        at['JOINTS_0'] = add(Jt, 5121 if Jt.max() < 256 else 5123, 'VEC4', 34962); at['WEIGHTS_0'] = add(W, 5126, 'VEC4', 34962)
# skin under the top takes the top's own weights (nearest top vertex), so the two layers move as one and the skin cannot push out
# through the shirt's side as a skin-coloured smear when the arm is up (review r12). Only near the arms; off with SKIN_FOLLOWS_TOP=0.
if os.environ.get('SKIN_FOLLOWS_TOP', '1') == '1':
    from scipy.spatial import cKDTree
    prims = {g['meshes'][nd['mesh']].get('name', ''): g['meshes'][nd['mesh']]['primitives'][0] for nd in N if 'mesh' in nd and nd.get('skin') == 0}
    if 'top' in prims and 'body' in prims:
        tp = prims['top']['attributes']; bp = prims['body']['attributes']
        Pt = acc(tp['POSITION']); Jtt = acc(tp['JOINTS_0']); Wtt = acc(tp['WEIGHTS_0'])
        Pb = acc(bp['POSITION']); Jb = acc(bp['JOINTS_0']).astype(np.int32); Wb = acc(bp['WEIGHTS_0']).astype(np.float64)
        d, k = cKDTree(Pt).query(Pb)
        near = (np.abs(Pb[:, 0]) > abs(jw['upperarm.L'][0]) - 0.45 * S) & (Pb[:, 1] > jw['upperarm.L'][1] - 0.6 * S)
        cov = near & (d < 0.04 * S)
        Jb[cov] = Jtt[k[cov]]; Wb[cov] = Wtt[k[cov]]
        bp['JOINTS_0'] = add(Jb, 5121 if Jb.max() < 256 else 5123, 'VEC4', 34962); bp['WEIGHTS_0'] = add(Wb, 5126, 'VEC4', 34962)
        print('skin under the top follows the top on', int(cov.sum()), 'vertices')
print('shoulder bones added; skin weight moved on', moved, 'vertices')

# ---- 2. clips -------------------------------------------------------------------------------------------------------------
u0 = {sd: (jw['forearm.' + sd] - jw['upperarm.' + sd]) / np.linalg.norm(jw['forearm.' + sd] - jw['upperarm.' + sd]) for sd in 'LR'}
X, Y, Z = np.eye(3)
def unit(v): return v / np.linalg.norm(v)
def frame(a, b_):
    a = unit(a); b_ = unit(b_ - np.dot(b_, a) * a); return np.c_[a, b_, np.cross(a, b_)]
def aim(side, s, U, Pn):
    """upper-arm rotation (relative to the chest) pointing the arm along U with the elbow hinge (local x) set so the palm faces Pn"""
    H = -s * unit(Pn - np.dot(Pn, U) * U)
    return R.from_matrix(frame(U, H) @ frame(u0[side], X).T)
def split(side, Rw):
    """hand part of a big lift to the shoulder bone: returns (shoulder, upper arm local)"""
    U = Rw.apply(u0[side]); th = np.degrees(np.arccos(np.clip(np.dot(U, u0[side]), -1, 1)))
    a = np.clip(0.3 * (th - 50), 0, 30)
    ax = np.cross(u0[side], U); ax = ax / np.linalg.norm(ax) if np.linalg.norm(ax) > 1e-6 else Z
    Rs = R.from_rotvec(np.radians(a) * ax); return Rs, Rs.inv() * Rw
def dirn(el, fwd, s): el, fwd = np.radians(el), np.radians(fwd); return np.array([s * np.sin(el) * np.cos(fwd), -np.cos(el), np.sin(el) * np.sin(fwd)])

PALM_OUT = float(os.environ.get('PALM_OUT', '0.3'))
CHEER_FWD = float(os.environ.get('CHEER_FWD', '12')); CHEER_E0 = float(os.environ.get('CHEER_E0', '38')); CHEER_E1 = float(os.environ.get('CHEER_E1', '22'))   # palms face forward and a little out: less spin of the upper arm around itself
def cheer(t, T):
    p = t / T; pump = 0.5 - 0.5 * np.cos(4 * np.pi * p)              # two pumps a loop
    out = {}
    for side, s in (('L', 1), ('R', -1)):
        U = dirn(CHEER_EL + 8 * (1 - pump), CHEER_FWD, s); Ru = aim(side, s, U, unit(Z + PALM_OUT * s * X))
        e = CHEER_E0 + CHEER_E1 * pump; w = -(10 + 10 * (0.5 - 0.5 * np.cos(4 * np.pi * p - 1.0)))   # wrist bends back a little, a beat late
        out[side] = (Ru, R.from_rotvec(np.radians(-e) * HX[side]), R.from_rotvec(np.radians(w) * X))
    return out
def wave(t, T):
    p = t / T; ph = 2 * np.pi * 3 * p
    U = dirn(85 + 4 * np.sin(ph), 25, -1); Ru = aim('R', -1, U, unit(Z + 0.35 * X))   # forward and a little in: less spin than forward
    e = 85 + 22 * np.sin(ph); w = 18 * np.sin(ph - 1.1)   # 63-107: a deeper bend flattens the inner arm (linear skinning)
    Ul = dirn(8, 6, 1); Rl = R.from_matrix(frame(Ul, X) @ frame(u0['L'], X).T)
    return {'R': (Ru, R.from_rotvec(np.radians(-e) * HX['R']), R.from_rotvec(np.radians(w) * X)),
            'L': (Rl, R.from_rotvec(np.radians(-12) * HX['L']), R.from_rotvec(np.radians(-6) * X))}
AUTHOR = {'Cheer': cheer, 'Wave': wave}
# the elbow's hinge: local x made square to the forearm, so bending the elbow does not also spin the forearm around itself
HX = {}
for sd in 'LR':
    f0 = unit(np.array(N[idx['hand.' + sd]]['translation'], float)); HX[sd] = unit(X - np.dot(X, f0) * f0)

report = []
for an in g.get('animations', []):
    chans = {(N[c['target']['node']].get('name'), c['target']['path']): c for c in an['channels']}
    tin = an['samplers'][chans[('upperarm.L', 'rotation')]['sampler']]['input']; T_ = acc(tin)[:, 0]
    def setq(bone, Q):
        an['samplers'].append({'input': tin, 'output': add(np.array(Q), 5126, 'VEC4'), 'interpolation': 'LINEAR'}); si_ = len(an['samplers']) - 1
        c = chans.get((bone, 'rotation'))
        if c: c['sampler'] = si_
        else: an['channels'].append({'sampler': si_, 'target': {'node': idx[bone], 'path': 'rotation'}})
    def sample(bone, t):
        c = chans.get((bone, 'rotation'))
        if not c: return R.identity()
        sm = an['samplers'][c['sampler']]; ti = acc(sm['input'])[:, 0]; q = acc(sm['output'])
        k = int(np.clip(np.searchsorted(ti, t), 0, len(ti) - 1)); return R.from_quat(q[k])
    arms = {}
    for side in 'LR':
        if an['name'] in AUTHOR: seq = [AUTHOR[an['name']](t, T_[-1] if T_[-1] > 0 else 1)[side] for t in T_]
        else: seq = [(sample('upperarm.' + side, t), None, None) for t in T_]
        sh, up = zip(*[split(side, a[0]) for a in seq])
        setq('shoulder.' + side, [q.as_quat() for q in sh]); setq('upperarm.' + side, [q.as_quat() for q in up])
        if an['name'] in AUTHOR:
            setq('forearm.' + side, [a[1].as_quat() for a in seq]); setq('hand.' + side, [a[2].as_quat() for a in seq])
        arms[side] = max(np.degrees(np.linalg.norm(q.as_rotvec())) for q in sh)
    report.append(f"{an['name']}: shoulder lift up to L {arms['L']:.0f} / R {arms['R']:.0f} deg" + (' (re-authored)' if an['name'] in AUTHOR else ''))
used = set()
for an in g.get('animations', []):
    keep = sorted({c['sampler'] for c in an['channels']}); remap = {o: i for i, o in enumerate(keep)}
    an['samplers'] = [an['samplers'][o] for o in keep]
    for c in an['channels']: c['sampler'] = remap[c['sampler']]
sc = g['scenes'][g.get('scene', 0)].get('extras', {}).get('rig')
if sc and 'shoulder.L' not in sc['bones']: sc['bones'] = sc['bones'][:5] + ['shoulder.L'] + sc['bones'][5:8] + ['shoulder.R'] + sc['bones'][8:]
print('\n'.join(report))
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from load import repack
BIN = repack(g, BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('wrote', dst)
