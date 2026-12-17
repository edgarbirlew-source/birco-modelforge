# Automatic checks a Lifeucate character must pass before it is rendered for the three-AI review or shown to the owner.
# usage: pose_check.py CHARACTER.glb SHEET_HEIGHT_M [--json OUT.json]
# Exit 1 if any check fails. Each check comes from a mistake on Milo (see tools/lifeucate/LESSONS.md):
#   height        the model is the sheet's height (Milo was 1.70 m for a 1.28 m sheet) and stands on y = 0 (was centred on its hips)
#   shoulders     shoulder (collarbone) bones exist, so a lifted arm raises the shoulder instead of pinching the skin
#   elbows        Wave and Cheer bend the elbows (stick arms were rejected): at least 20 degrees somewhere in each clip
#   palms         with the arms up in Cheer and the hand up in Wave the palms face forward or in, never down or out ("who cheers
#                 with their palms down?")
#   arm lift      no upper arm lifts more than 140 degrees from hanging relative to its shoulder bone (more webs the armpit)
#   arm twist     no upper arm spins more than 80 degrees around itself, no forearm more than 30 (a candy-wrapper shoulder or elbow;
#                 Cheer had 91). Do not fix twist by clamping it: Milo's 20-degree clamp is what turned his palms down.
#   eye anchors   eye.L / eye.R nodes sit on the head bone at the painted eyes, so glasses sit on the eyes, not the forehead
#   face controls the face has morph targets (look, jaw, smile, frown, brows) and every one moves something
#   real eyes     (after eyeballs.py) eyeball and lid nodes sit in socket nodes on the head bone, and blink (if on) turns the upper lids
#                 far enough to close the opening
#   forehead      no hair hangs on the forehead below the brows' top (Milo's stray lock)
import sys, os, json, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial.transform import Rotation as R

src = sys.argv[1]; SHEET = float(sys.argv[2]); jout = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); BIN = b[28 + n:]
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; k = K[a['type']]; ct = CT[a['componentType']]
    if 'bufferView' not in a: return np.zeros((a['count'], k), ct)
    v = g['bufferViews'][a['bufferView']]; off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(BIN, ct, count=a['count'] * k, offset=off).reshape(a['count'], k)
N = g['nodes']; idx = {nd.get('name'): i for i, nd in enumerate(N)}; par = {c: i for i, nd in enumerate(N) for c in nd.get('children', [])}
res = []
def check(name, ok, detail): res.append({'check': name, 'pass': bool(ok), 'detail': detail}); print(('ok  ' if ok else 'FAIL'), name + ':', detail)

# world rest matrices
def local(i, rot=None):
    nd = N[i]; M = np.eye(4)
    sc = np.array(nd.get('scale', [1, 1, 1])); M[:3, :3] = (rot if rot is not None else R.from_quat(nd.get('rotation', [0, 0, 0, 1]))).as_matrix() * sc
    M[:3, 3] = nd.get('translation', [0, 0, 0]); return M
def world(i, rots=None):
    M = local(i, (rots or {}).get(i))
    while i in par: i = par[i]; M = local(i, (rots or {}).get(i)) @ M
    return M
meshes = [(i, nd) for i, nd in enumerate(N) if 'mesh' in nd]
body = next((i for i, nd in meshes if nd.get('name', '').startswith('body')), meshes[0][0])
def mesh_pts(i):
    pr = g['meshes'][N[i]['mesh']]['primitives'][0]; P = acc(pr['attributes']['POSITION']).astype(float)
    return (world(i)[:3, :3] @ P.T).T + world(i)[:3, 3] if 'skin' not in N[i] else P   # skinned meshes: positions are bind pose
allP = np.vstack([mesh_pts(i) for i, nd in meshes if nd.get('name') not in ('mouth', 'eyelids')])
h = allP[:, 1].max() - allP[:, 1].min()
check('height', abs(h - SHEET) / SHEET < 0.02 and abs(allP[:, 1].min()) < 0.01 * SHEET, f'{h:.3f} m tall (sheet {SHEET} m), feet at y = {allP[:, 1].min():.3f}')
check('shoulders', 'shoulder.L' in idx and 'shoulder.R' in idx and par.get(idx.get('upperarm.L')) == idx.get('shoulder.L'),
      'shoulder.L / shoulder.R bones are the upper arms\' parents' if 'shoulder.L' in idx else 'no shoulder (collarbone) bones')

# clips: sample every key, forward kinematics for the arm chain
skin = g['skins'][N[body]['skin']]; J = skin['joints']; IB = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4)
jn = [N[j]['name'] for j in J]; jw = {jn[k]: np.linalg.inv(IB[k].T)[:3, 3] for k in range(len(J))}
prb = g['meshes'][N[body]['mesh']]['primitives'][0]; Pb = acc(prb['attributes']['POSITION']).astype(float)
Jt = acc(prb['attributes']['JOINTS_0']).astype(int); Wt = acc(prb['attributes']['WEIGHTS_0']).astype(float)
palm0 = {}
for side, s in (('L', 1), ('R', -1)):
    kh = jn.index('hand.' + side); hv = Pb[(Wt * (Jt == kh)).sum(1) > 0.6]
    c = hv.mean(0); _, _, vt = np.linalg.svd(hv - c); nrm = vt[2]
    palm0[side] = nrm if s * nrm[0] < 0 else -nrm   # at rest (arms down) the palm faces the body
def sample(an, t):
    rots = {}
    for ch in an['channels']:
        if ch['target']['path'] != 'rotation': continue
        sm = an['samplers'][ch['sampler']]; ti = acc(sm['input'])[:, 0]; q = acc(sm['output'])
        k = int(np.clip(np.searchsorted(ti, t), 0, len(ti) - 1)); rots[ch['target']['node']] = R.from_quat(q[k])
    return rots
fwd = np.array([0, 0, 1.0])
for an in g.get('animations', []):
    times = sorted({float(x) for ch in an['channels'] for x in acc(an['samplers'][ch['sampler']]['input'])[:, 0]})
    elbow = {'L': 0, 'R': 0}; worst_palm = {'L': None, 'R': None}; lift = 0; twist = {'upperarm': 0, 'forearm': 0}
    for t in times:
        rots = sample(an, t)
        for side, s in (('L', 1), ('R', -1)):
            ui, fi, hi = idx['upperarm.' + side], idx['forearm.' + side], idx['hand.' + side]
            Wu, Wf, Wh = world(ui, rots), world(fi, rots), world(hi, rots)
            a = Wf[:3, 3] - Wu[:3, 3]; c = Wh[:3, 3] - Wf[:3, 3]
            e = np.degrees(np.arccos(np.clip(np.dot(a, c) / np.linalg.norm(a) / np.linalg.norm(c), -1, 1)))
            rest_e = np.degrees(np.arccos(np.clip(np.dot(jw['forearm.' + side] - jw['upperarm.' + side], jw['hand.' + side] - jw['forearm.' + side]) /
                     np.linalg.norm(jw['forearm.' + side] - jw['upperarm.' + side]) / np.linalg.norm(jw['hand.' + side] - jw['forearm.' + side]), -1, 1)))
            elbow[side] = max(elbow[side], e - rest_e)
            Rw0 = world(hi)[:3, :3]; Rw1 = Wh[:3, :3]; pn = Rw1 @ np.linalg.inv(Rw0) @ palm0[side]   # palm normal now
            up_arm = a / np.linalg.norm(a)
            if up_arm[1] > 0.3 or (c / np.linalg.norm(c))[1] > 0.6:   # arm or forearm raised: judge the palm
                score = np.dot(pn, fwd) + np.dot(pn, np.array([-s, 0, 0])) * 0.8 - max(0, -pn[1] - 0.55) * 1.5   # a cupped hand reads a little down
                if worst_palm[side] is None or score < worst_palm[side][0]: worst_palm[side] = (score, pn.round(2).tolist(), t)
            # lift and twist relative to the parent
            for nm in ('upperarm.' + side, 'forearm.' + side):
                i = idx[nm]; q = rots.get(i, R.identity()); kid = N[i]['children'][0]
                ax = np.array(N[kid]['translation']); ax /= np.linalg.norm(ax)
                x, y, z, w = q.as_quat(); tw = 2 * np.degrees(np.arctan2(np.dot([x, y, z], ax), w)); tw = abs((tw + 180) % 360 - 180)
                twist[nm[:-2]] = max(twist[nm[:-2]], tw)
                if nm.startswith('upperarm'): lift = max(lift, np.degrees(np.arccos(np.clip(np.dot(q.apply(ax), ax), -1, 1))))
    nm = an['name']
    if nm in ('Wave', 'Cheer'):
        sides = 'LR' if nm == 'Cheer' else [s_ for s_ in 'LR' if worst_palm[s_] is not None]
        check(f'elbows ({nm})', all(elbow[s_] >= 20 for s_ in sides), ', '.join(f'{s_} bends up to {elbow[s_]:.0f} deg' for s_ in sides))
        bad = [(s_, worst_palm[s_]) for s_ in sides if worst_palm[s_] is not None and worst_palm[s_][0] < 0.35]
        check(f'palms ({nm})', not bad and any(worst_palm[s_] for s_ in sides),
              'palms face forward or in while raised' if not bad else '; '.join(f'{s_} palm points {p[1]} at {p[2]:.2f}s' for s_, p in bad))
    check(f'arm lift ({nm})', lift <= 140, f'upper arm lifts up to {lift:.0f} deg from its shoulder')
    check(f'arm twist ({nm})', twist['upperarm'] <= 80 and twist['forearm'] <= 30,
          f"upper arm spins up to {twist['upperarm']:.0f} deg around itself (limit 80), forearm {twist['forearm']:.0f} (limit 30)")

# eye anchors and face controls
eyes = [idx.get('eye.L'), idx.get('eye.R')]
if None in eyes: check('eye anchors', False, 'no eye.L / eye.R nodes (glasses fall back to the head bone and sit on the hair or forehead)')
else:
    E = [world(e)[:3, 3] for e in eyes]; hd = jw['head']; top = allP[:, 1].max()
    ok = all(par.get(e) == idx['head'] for e in eyes) and all(hd[1] < p[1] < top - 0.12 * (top - hd[1]) for p in E) and E[0][0] > 0 > E[1][0]
    check('eye anchors', ok, f'eyes at y {E[0][1]:.3f} / {E[1][1]:.3f}, {np.linalg.norm(E[0] - E[1]):.3f} m apart, on the head bone')
tn = g['meshes'][N[body]['mesh']].get('extras', {}).get('targetNames', [])
frig = N[body].get('extras', {}).get('faceRig', {})
need = ['jawOpen', 'mouthSmileLeft', 'browInnerUp'] + ([] if frig.get('lookNodes') else ['eyeLookUpLeft'])   # real eyeballs look by turning
check('face controls', all(k in tn for k in need) and len(prb.get('targets', [])) == len(tn), f'{len(tn)} face shapes' + ('' if all(k in tn for k in need) else f', missing {[k for k in need if k not in tn]}'))
if frig.get('lookNodes'):
    # real eyes (eyeballs.py): eyeball and lid nodes under a socket on the head bone; blink closes the lid across the opening (bigger balls need fewer degrees)
    socks = [idx.get('eyeSocket.L'), idx.get('eyeSocket.R')]
    ok = None not in socks and all(par.get(s_) == idx.get('head') for s_ in socks) and all(par.get(idx.get(n_)) in socks for n_ in frig['lookNodes'])
    ctl = frig.get('nodeControls', {}); bl = [c['deg'] for k in ('eyeBlinkLeft', 'eyeBlinkRight') for c in ctl.get(k, []) if c['node'].startswith('lidUpper')]
    ok = ok and (len(bl) == 0 or (len(bl) == 2 and min(bl) > 20)) and all(idx.get(c['node']) is not None for v in ctl.values() for c in v)
    check('real eyes', ok, f'eyeballs {frig["lookNodes"]}, ' + (f'blink turns the upper lids {bl} degrees' if bl else 'no blink (EYE_BLINK=1 adds it)'))
# forehead: hair layer vertices hanging in front of the forehead below the top of the brows
hair = next((i for i, nd in meshes if nd.get('name', '').startswith('hair')), None)
if hair is not None and None not in eyes:
    rig = N[body].get('extras', {}).get('faceRig', {}); er = rig.get('eyeRadius', 0.03)
    E = [world(e)[:3, 3] for e in eyes]; ey = np.mean([p[1] for p in E]); sep = abs(E[0][0] - E[1][0]); ez = np.mean([p[2] for p in E])
    pr = g['meshes'][N[hair]['mesh']]['primitives'][0]; Ph = acc(pr['attributes']['POSITION']).astype(float)
    # the hair layer shares the body's vertex list on some builds: only faces that the hair primitive uses count
    used = np.unique(acc(pr['indices']).ravel()); Ph = Ph[used]
    hang = (np.abs(Ph[:, 0]) < 0.45 * sep) & (Ph[:, 2] > ez - 0.5 * er) & (Ph[:, 1] < ey + 2.4 * er) & (Ph[:, 1] > ey)
    check('forehead', hang.sum() < 20, f'{int(hang.sum())} hair points hang on the forehead below the brows')
# shoulders with the arms up (Edgar 2026-12-17 19:24Z: "his shoulders squeeze in or shrink up"): body skin round the shoulders must
# not tear into strips. Count skin triangles within 0.6 S of a shoulder joint stretched past 3x at the raised frame of each move.
# Milo before shoulders.py: Cheer 397, Climb 408, Wave 95; round 1 (armhole rode 70% with the arm): 101 / 115 / 27 but the armhole rolled
# into a sleeve and the shirt folded (owner Dec 17); round 3 (50%): ~195 / 210 / 61, the stretch is the armpit skin itself. Limit
# SHOULDER_TEAR (default 250): over that means torn strips, as before the fix.
if 'shoulder.L' in idx and any(a_['name'] in ('Cheer', 'Climb', 'Wave') for a_ in g.get('animations', [])):
    from fk import skinned
    Pb, _, _, _, gb, Ib, _ = skinned(src, 'Idle' if any(a_['name'] == 'Idle' for a_ in g['animations']) else g['animations'][0]['name'], 0.0)
    Tb = Ib.reshape(-1, 3); skj = [N[j]['name'] for j in g['skins'][0]['joints']]
    IBb = acc(g['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4); jwb = {skj[k]: np.linalg.inv(IBb[k].T)[:3, 3] for k in range(len(skj))}
    Sb = jwb['upperarm.L'][1] - jwb['hips'][1]; Cb = Pb[Tb].mean(1)
    nearb = np.zeros(len(Tb), bool)
    for sd_ in 'LR': nearb |= np.linalg.norm(Cb - jwb['upperarm.' + sd_], axis=1) < 0.6 * Sb
    def _el(X): return np.stack([np.linalg.norm(X[Tb[:, a]] - X[Tb[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1)
    lim = int(os.environ.get('SHOULDER_TEAR', '250')); L0 = np.maximum(_el(Pb), 1e-7)
    for clip, tf in (('Cheer', 0.3), ('Climb', 0.4), ('Wave', 0.3)):
        if not any(a_['name'] == clip for a_ in g['animations']): continue
        _, Qb, *_ = skinned(src, clip, tf); nt = int((((_el(Qb) / L0).max(1) > 3) & nearb).sum())
        check(f'shoulder skin ({clip})', nt <= lim, f'{nt} skin triangles round the shoulders stretched past 3x with the arms up (limit {lim}; torn strips over that)')
fails = [r for r in res if not r['pass']]
print(f'{len(res) - len(fails)} of {len(res)} checks pass')
if jout: json.dump({'file': src, 'checks': res}, open(jout, 'w'), indent=1)
sys.exit(1 if fails else 0)
