# Climb: a new move, climbing a ladder or a wall in place.
# usage: climb.py IN.glb OUT.glb      (after arm_rig.py: needs the shoulder bones)
# Owner, Dec 17 2026 11:45Z: "he also needs a rig movement for climbing".
# One loop (CLIMB_T seconds): each hand reaches high (upper arm ~150 degrees, elbow almost straight, palm to the wall) and then pulls
# down to shoulder height (elbow bends to ~95 degrees); the knee on the other side comes up at the same time (thigh ~60 degrees,
# knee ~95), so it reads as a climber's cross pattern. The body leans a little into the wall, the head looks up, and the hips rise a
# little on every pull. Everything else (spine, neck, feet) starts from Idle. Arm aims use arm_rig.py's method, so the shoulder bones
# take their share of the lift and the upper arm does not spin around itself (pose_check twist limit).
import sys, os, json, struct, numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from load import repack

src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); BIN = bytearray(b[28 + n:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; k = K[a['type']]; ct = CT[a['componentType']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(BIN), ct, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()
def add(arr, ct, typ, minmax=False):
    global BIN
    BIN += b'\0' * ((-len(BIN)) % 4); raw = np.ascontiguousarray(arr.astype(CT[ct])).tobytes()
    g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(raw)}); BIN += raw
    a = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ct, 'count': int(len(arr)), 'type': typ}
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    g['accessors'].append(a); return len(g['accessors']) - 1

N = g['nodes']; idx = {nd.get('name'): i for i, nd in enumerate(N)}
if 'shoulder.L' not in idx: sys.exit('run arm_rig.py first (no shoulder bones)')
anims = {a['name']: a for a in g.get('animations', [])}
if 'Climb' in anims: sys.exit('already has Climb')
skin = g['skins'][0]; J = skin['joints']; IB = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4)
jw = {N[j]['name']: np.linalg.inv(IB[k].T)[:3, 3] for k, j in enumerate(J)}
X, Y, Z = np.eye(3)
def unit(v): return v / np.linalg.norm(v)
def frame(a, b_): a = unit(a); b_ = unit(b_ - np.dot(b_, a) * a); return np.c_[a, b_, np.cross(a, b_)]
u0 = {sd: unit(jw['forearm.' + sd] - jw['upperarm.' + sd]) for sd in 'LR'}
HX = {}
for sd in 'LR': f0 = unit(np.array(N[idx['hand.' + sd]]['translation'], float)); HX[sd] = unit(X - np.dot(X, f0) * f0)
def aim(side, s, U, Pn):
    H = -s * unit(Pn - np.dot(Pn, U) * U); return R.from_matrix(frame(U, H) @ frame(u0[side], X).T)
def split(side, Rw):
    U = Rw.apply(u0[side]); th = np.degrees(np.arccos(np.clip(np.dot(U, u0[side]), -1, 1)))
    a = np.clip(0.3 * (th - 50), 0, 30); ax = np.cross(u0[side], U); ax = ax / np.linalg.norm(ax) if np.linalg.norm(ax) > 1e-6 else Z
    Rs = R.from_rotvec(np.radians(a) * ax); return Rs, Rs.inv() * Rw
def dirn(el, fwd, s): el, fwd = np.radians(el), np.radians(fwd); return np.array([s * np.sin(el) * np.cos(fwd), -np.cos(el), np.sin(el) * np.sin(fwd)])
ease = lambda x: 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))

T = float(os.environ.get('CLIMB_T', '1.6')); NS = 49; TT = np.linspace(0, T, NS)
EL_HI, EL_LO = float(os.environ.get('CLIMB_EL_HI', '150')), float(os.environ.get('CLIMB_EL_LO', '100'))
TH_HI, KN_HI = float(os.environ.get('CLIMB_THIGH', '60')), float(os.environ.get('CLIMB_KNEE', '95'))
def arm_cycle(q):
    """q in [0,1): 0-0.5 pull down, 0.5-1 reach up. Returns (elevation, elbow bend) with 1 = up/straight"""
    up = 1 - ease(q / 0.5) if q < 0.5 else ease((q - 0.5) / 0.5); return up
def pose(t):
    p = t / T; out = {}
    for side, s, ph in (('L', 1, 0.0), ('R', -1, 0.5)):
        up = arm_cycle((p + ph) % 1)
        U = dirn(EL_LO + (EL_HI - EL_LO) * up, 22 + 16 * (1 - up), s)   # hands stay in front (on the wall), more so when pulled in
        Ru = aim(side, s, U, unit(Z + 0.3 * s * X))                        # palm to the wall and a little out (as Cheer: less spin)
        e = 15 + 80 * (1 - up)                                              # elbow 15 (reaching) .. 95 (pulled in)
        out['arm' + side] = (Ru, R.from_rotvec(np.radians(-e) * HX[side]), R.from_rotvec(np.radians(-10 * up) * X))
        # the leg on the other side lifts while this hand reaches
        lift = up
        out['leg' + ('R' if side == 'L' else 'L')] = (R.from_rotvec(np.radians(-(10 + (TH_HI - 10) * lift)) * X),
                                                      R.from_rotvec(np.radians(15 + (KN_HI - 15) * lift) * X),
                                                      R.from_rotvec(np.radians(-15 * lift) * X))   # toes point down a little on the step
    out['bob'] = 0.5 - 0.5 * np.cos(4 * np.pi * p)                          # up on each pull (two a loop)
    return out

idle = anims['Idle']
ich = {(N[c['target']['node']].get('name'), c['target']['path']): c for c in idle['channels']}
def idle_at(bone, path, t):
    c = ich.get((bone, path))
    if not c: return None
    sm = idle['samplers'][c['sampler']]; ti = acc(sm['input'])[:, 0]; v = acc(sm['output'])
    return v[int(np.clip(np.searchsorted(ti, t % max(ti[-1], 1e-6)), 0, len(ti) - 1))]
an = {'name': 'Climb', 'channels': [], 'samplers': []}; tin = add(TT.reshape(-1, 1).astype(np.float32), 5126, 'SCALAR', True)
def put(bone, path, vals):
    an['samplers'].append({'input': tin, 'output': add(np.array(vals, np.float32), 5126, 'VEC4' if path == 'rotation' else 'VEC3'), 'interpolation': 'LINEAR'})
    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': idx[bone], 'path': path}})
P = [pose(t) for t in TT]
S = jw['upperarm.L'][1] - jw['hips'][1]
for side in 'LR':
    sh, up = zip(*[split(side, p_['arm' + side][0]) for p_ in P])
    put('shoulder.' + side, 'rotation', [q.as_quat() for q in sh]); put('upperarm.' + side, 'rotation', [q.as_quat() for q in up])
    put('forearm.' + side, 'rotation', [p_['arm' + side][1].as_quat() for p_ in P]); put('hand.' + side, 'rotation', [p_['arm' + side][2].as_quat() for p_ in P])
    put('thigh.' + side, 'rotation', [p_['leg' + side][0].as_quat() for p_ in P]); put('shin.' + side, 'rotation', [p_['leg' + side][1].as_quat() for p_ in P])
    put('foot.' + side, 'rotation', [p_['leg' + side][2].as_quat() for p_ in P])
put('chest', 'rotation', [R.from_rotvec(np.radians(6) * X).as_quat() for _ in P])    # lean into the wall
put('head', 'rotation', [R.from_rotvec(np.radians(-12) * X).as_quat() for _ in P])   # look up the climb
h0 = np.array(N[idx['hips']].get('translation', [0, 0, 0]), float)
put('hips', 'translation', [h0 + np.array([0, 0.04 * S * p_['bob'], 0]) for p_ in P])
for bone in ('spine', 'neck', 'hips'):
    q = idle_at(bone, 'rotation', 0.0)
    put(bone, 'rotation', [q if q is not None else [0, 0, 0, 1] for _ in P])
g['animations'].append(an)
rig = g['scenes'][g.get('scene', 0)].get('extras', {}).get('rig')
if rig and 'Climb' not in rig.get('clips', []): rig['clips'].append('Climb')
BIN = repack(g, BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print(f'Climb added: {T:.1f} s loop, hands {EL_LO:.0f}-{EL_HI:.0f} deg, knee up to thigh {TH_HI:.0f} / knee {KN_HI:.0f} | wrote {dst}')
