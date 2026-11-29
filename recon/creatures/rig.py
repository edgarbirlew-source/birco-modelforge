"""Rig and animate a creature GLB (2026-11-28, Edgar: "show them walking, running, sitting and laying so they can be live in the games").

Reads a part-structured creature GLB (one node per part: body, neck, head, jaw, tail1.., legFL/FR/RL/RR or wingL/R, as the
creature kit writes them), and writes it back as ONE skinned model:

  * joints keep the part names and pivots (so the game's joint layout for the T-rex and long-neck is unchanged), plus
    <leg>_knee and <leg>_ankle joints found from the leg's own shape;
  * every vertex is weighted to its part's bone, blended with the neighbouring bone near each joint (no cracks when a
    knee or the neck bends); hard pieces (teeth, claws, eyes, horns) ride rigidly on the nearest bone;
  * looping clips baked in: Idle, Walk, Run, Sit, Lay for walkers (four-legged and two-legged), Idle, Flap, Glide for flyers.

    python recon/creatures/rig.py in.glb [out.glb]            (default: rewrite in place)
    python recon/creatures/rig.py in.glb --pose=Sit --t=0.3 --preview=out.glb   (static posed copy, for renders/checks)

The rig type is detected: wings -> flyer; front "legs" that stop well above the ground -> two-legged; else four-legged.
Works on any GLB with that node layout, so animals built with mammal.py get the same clips.
"""
import json, math, struct, sys
import numpy as np

FPS = 30


# ------------------------------------------------------------------ GLB io
def read_glb(p):
    d = open(p, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]
    J = json.loads(d[20:20 + n]); o = 20 + n; bl = struct.unpack('<I', d[o:o + 4])[0]
    return J, bytearray(d[o + 8:o + 8 + bl])


CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def acc_get(J, B, i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); n = a['count'] * NC[a['type']]
    x = np.frombuffer(bytes(B[off:off + n * np.dtype(CT[a['componentType']]).itemsize]), CT[a['componentType']])
    return x.reshape(a['count'], NC[a['type']]) if NC[a['type']] > 1 else x


class Writer:
    def __init__(self, J, B): self.J, self.B = J, B

    def acc(self, a, typ, comp=5126, target=None, mm=False):
        a = np.ascontiguousarray(a)
        while len(self.B) % 4: self.B.append(0)
        o = len(self.B); self.B.extend(a.tobytes())
        bv = dict(buffer=0, byteOffset=o, byteLength=a.nbytes)
        if target: bv['target'] = target
        self.J['bufferViews'].append(bv)
        r = dict(bufferView=len(self.J['bufferViews']) - 1, componentType=comp, count=int(a.shape[0]), type=typ)
        if mm: r['min'] = np.atleast_1d(a.min(0)).tolist(); r['max'] = np.atleast_1d(a.max(0)).tolist()
        self.J['accessors'].append(r); return len(self.J['accessors']) - 1

    def save(self, p):
        while len(self.B) % 4: self.B.append(0)
        self.J['buffers'] = [dict(byteLength=len(self.B))]
        js = json.dumps(self.J, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        open(p, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(self.B)) + struct.pack('<II', len(js), 0x4E4F534A) + js
                           + struct.pack('<II', len(self.B), 0x004E4942) + bytes(self.B))


# ------------------------------------------------------------------ maths
def quat(x=0., y=0., z=0.):
    """Euler degrees, applied X then Y then Z (intrinsic), as glTF [x, y, z, w]."""
    x, y, z = (math.radians(a) / 2 for a in (x, y, z))
    qx = np.array([math.sin(x), 0, 0, math.cos(x)]); qy = np.array([0, math.sin(y), 0, math.cos(y)]); qz = np.array([0, 0, math.sin(z), math.cos(z)])
    return qmul(qz, qmul(qy, qx))


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


HIP_TOP = (.05, .95)                                              # leg share: 0 at pivot + .05 upper leg, 1 at pivot - .95 upper leg
HIP_SOFT = 2.6                                                    # leg-to-body blend width, in units of Rig.blend


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ rig
class Rig:
    def __init__(self, J, B):
        self.J, self.B = J, B
        N = J['nodes']; self.names = [n['name'] for n in N]
        self.parent = {}
        for i, n in enumerate(N):
            for c in n.get('children', []): self.parent[N[c]['name']] = n['name']
        self.local = {n['name']: np.array(n.get('translation', [0, 0, 0]), float) for n in N}
        self.world = {}
        for nm in self.names: self.world[nm] = self._w(nm)
        # part geometry in model space
        self.geo = {}
        for i, n in enumerate(N):
            if 'mesh' not in n: continue
            prims = []
            for p in J['meshes'][n['mesh']]['primitives']:
                V = acc_get(J, B, p['attributes']['POSITION']).astype(float) + self.world[n['name']]
                prims.append((p, V, J['materials'][p['material']]['name']))
            self.geo[n['name']] = prims
        allv = np.concatenate([V for pr in self.geo.values() for (_, V, _) in pr])
        self.lo, self.hi = allv.min(0), allv.max(0); self.ground = self.lo[1]
        legs = [n for n in self.names if n.startswith('leg')]
        self.kind = 'flyer' if 'wingL' in self.names else ('biped' if self._is_biped(legs) else 'quad')
        self.legs = {}                                        # name -> (knee, ankle) world positions, for legs that reach the ground
        self.arms = []
        for n in legs:
            if self.kind == 'biped' and n.startswith('legF'): self.arms.append(n); continue
            if self.kind == 'flyer': continue
            self.legs[n] = self._leg_joints(n)
        rear = [n for n in self.legs if n.startswith('legR')] or list(self.legs)
        self.H = float(np.mean([self.world[n][1] for n in rear]) - self.ground) if rear else float(self.hi[1] - self.lo[1]) * .5
        bodyV = np.concatenate([V for (_, V, m) in self.geo['body'] if m == 'skin'])
        self.belly = float(np.percentile(bodyV[:, 1], 1) - self.ground)   # clearance under the body
        self.span = float(self.hi[0] - self.lo[0])
        tv = [self._skinV(n) for n in self.names if n.startswith('tail')]
        tv = np.concatenate(tv) if tv else np.zeros((0, 3))
        self.tail_len = float(tv[:, 2].max() - self.world['tail1'][2]) if len(tv) and 'tail1' in self.world else 0.0
        self.tail_tip_h = float(tv[np.argmax(tv[:, 2]), 1] - self.ground) if len(tv) else 0.0
        self.blend = .07 * float(self.hi[1] - self.lo[1])        # width of the soft band across each joint
        teeth = (J['scenes'][0].get('extras', {}).get('mouth') or {}).get('teeth', 'canine')
        self.jaw_open = 34 if teeth == 'canine' else 22             # Roar: wide for meat-eaters, a bugle/bellow for the rest

    def _w(self, n):
        p = self.parent.get(n); return self.local[n] + (self.world[p] if p else 0) if p else self.local[n].copy()

    def _skinV(self, n):
        return np.concatenate([V for (_, V, m) in self.geo.get(n, []) if m in ('skin', 'membrane')] or [np.zeros((0, 3))])

    def _ext(self, n):
        V = self._skinV(n)
        if not len(V): V = np.concatenate([V2 for (_, V2, _) in self.geo.get(n, [])] or [self.world[n][None] + .05])
        return float(np.percentile(np.linalg.norm(V - self.world[n], axis=1), 90)) + 1e-6

    def _is_biped(self, legs):
        f = [n for n in legs if n.startswith('legF')]
        if not f: return True
        lowF = min(self._skinV(n)[:, 1].min() for n in f); lowR = min(self._skinV(n)[:, 1].min() for n in legs if n.startswith('legR'))
        return lowF - lowR > .25 * (self.world[f[0]][1] - lowR)

    def _leg_joints(self, n):
        V = self._skinV(n); p = self.world[n]; y0 = V[:, 1].min(); h = p[1] - y0
        def at(f):
            y = y0 + f * h; m = np.abs(V[:, 1] - y) < .06 * h
            c = V[m].mean(0) if m.sum() > 8 else p.copy(); c[1] = y; c[0] = p[0] + (c[0] - p[0]) * .5; return c
        return at(.52), at(.2)

    # joints: parts + knees/ankles
    def joints(self):
        js = list(self.names)
        for n in self.legs: js += [n + '_knee', n + '_ankle']
        return js

    def jworld(self, j):
        if j.endswith('_knee'): return self.legs[j[:-5]][0]
        if j.endswith('_ankle'): return self.legs[j[:-6]][1]
        return self.world[j]

    def jparent(self, j):
        if j.endswith('_knee'): return j[:-5]
        if j.endswith('_ankle'): return j[:-6] + '_knee'
        return self.parent.get(j)

    def _hard(self, n, V, mat):
        """Hard (unsmoothed) bone weights for part n: its bone, or hip/knee/ankle down a leg."""
        js = self.joints(); ji = {j: i for i, j in enumerate(js)}
        W = np.zeros((len(V), len(js)))
        if n in self.legs:
            k, a = self.legs[n]; p = self.world[n]; b = .05 * (p[1] - self.ground)
            if mat in ('skin', 'membrane'):
                s1 = smooth(k[1] + b, k[1] - b, V[:, 1]); s2 = smooth(a[1] + b, a[1] - b, V[:, 1])
            else:                                                 # hard piece: rigid to one bone, by its centre height
                cy = V[:, 1].mean(); s1 = np.full(len(V), float(cy < k[1])); s2 = np.full(len(V), float(cy < a[1]))
            W[:, ji[n]] = 1 - s1; W[:, ji[n + '_knee']] = s1 - s2; W[:, ji[n + '_ankle']] = s2
        else:
            W[:, ji[n]] = 1
        return W

    def _tree(self):
        if getattr(self, '_kd', None) is None:
            from scipy.spatial import cKDTree
            P, L = [], []
            for n, prims in self.geo.items():
                if n == 'jaw': continue
                for (_, V, mat) in prims:
                    if mat not in ('skin', 'membrane'): continue
                    P.append(V); L.append(self._hard(n, V, mat))
            P = np.concatenate(P); L = np.concatenate(L)
            rng = np.random.default_rng(1); keep = rng.choice(len(P), min(len(P), 40000), replace=False)
            self._kd = (cKDTree(P[keep]), L[keep])
        return self._kd

    def weights(self, n, V, mat):
        """(idx[N,4], w[N,4]) for the vertices V (model space) of part n. Skin weights depend only on position (a smoothed
        field over the whole skin), so vertices that touch across a part border always move together: no cracks."""
        if mat in ('skin', 'membrane') and n != 'jaw':
            T, L = self._tree(); r = self.blend
            d, k = T.query(V, k=32); g = np.exp(-(d / r) ** 2)
            W = np.einsum('nk,nkj->nj', g, L[k]) + 1e-9
            own = self._hard(n, V, mat); W = W / W.sum(1, keepdims=True)
            far = (d[:, 0] > r)[:, None]; W = np.where(far, own, W)
            if self.legs and self.kind == 'quad': W = self._soft_hips(V, W)
        else:
            W = self._hard(n, V, mat)
        idx = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, idx, 1); w /= w.sum(1, keepdims=True)
        return idx.astype(np.uint16), w.astype(np.float32)

    def _soft_hips(self, V, W):
        """Four-legged animals: the leg-to-body share is blurred over a much wider band than the other joints, like a shoulder
        blade and haunch sliding under the skin, so a swinging leg rolls the skin over the shoulder instead of folding a crease
        into it. The knee/ankle split inside each leg is then redone by height, so knees stay crisp."""
        js = self.joints(); ji = {j: i for i, j in enumerate(js)}
        T, L = self._tree()
        lc = L.copy()
        for n in self.legs:                                            # collapse each leg's hip/knee/ankle into its hip column
            lc[:, ji[n]] += lc[:, ji[n + '_knee']] + lc[:, ji[n + '_ankle']]; lc[:, ji[n + '_knee']] = 0; lc[:, ji[n + '_ankle']] = 0
        rb = self.blend * HIP_SOFT
        d, k = T.query(V, k=96); g = np.exp(-(d / rb) ** 2) + 1e-12
        Wb = np.einsum('nk,nkj->nj', g, lc[k]); Wb /= Wb.sum(1, keepdims=True)
        out = W.copy(); legsum = np.zeros(len(V))
        for n, (kn, an) in self.legs.items():
            p = self.world[n]; b = .05 * (p[1] - self.ground)
            s1 = smooth(kn[1] + b, kn[1] - b, V[:, 1]); s2 = smooth(an[1] + b, an[1] - b, V[:, 1])
            # leg share: the wide blend above the knee, the sharp one below it (feet never drift to the body)
            sharp = W[:, ji[n]] + W[:, ji[n + '_knee']] + W[:, ji[n + '_ankle']]
            share = Wb[:, ji[n]] + s1 * np.clip(sharp - Wb[:, ji[n]], 0, None)
            # skin above the hip/shoulder pivot stays with the body: turning it with the leg swings it the other way, into the
            # body skin, which is the crease seen over the shoulders in Run
            up = p[1] - kn[1]; share = share * smooth(p[1] + HIP_TOP[0] * up, p[1] - HIP_TOP[1] * up, V[:, 1])
            out[:, ji[n]] = share * (1 - s1); out[:, ji[n + '_knee']] = share * (s1 - s2); out[:, ji[n + '_ankle']] = share * s2
            legsum += share
        rest = [ji[j] for j in js if not any(j == n or j.startswith(n + '_') for n in self.legs)]
        # what the legs give up goes to the non-leg bones in the wide field's proportions (mostly body): the sharp field's tiny
        # tail/neck leftovers inside a haunch or shoulder must not be blown up to fill it
        rs = W[:, rest].sum(1, keepdims=True)
        mix = W[:, rest] + Wb[:, rest] * (1 - rs)
        mix[:, rest.index(ji['body'])] += 1e-4                         # where neither field has a non-leg bone: the body
        out[:, rest] = mix / mix.sum(1, keepdims=True) * np.clip(1 - legsum, 0, 1)[:, None]
        out = np.clip(out, 0, None); return out / (out.sum(1, keepdims=True) + 1e-12)

    # ------------------------------------------------------------- clips
    def clips(self):
        if self.kind == 'flyer':
            return dict(Idle=(3.0, self.fly_glide(idle=True)), Flap=(.8, self.fly_flap), Glide=(3.0, self.fly_glide()))
        c = dict(Idle=(3.0, self.idle), Walk=(1.2 if self.kind == 'quad' else 1.4, self.walk), Run=(.6 if self.kind == 'quad' else .7, self.run),
                 Sit=(3.0, self.sit), Lay=(3.0, self.lay))
        if 'jaw' in self.names and 'neck' in self.names:                # mouth clips, as host/rig.mjs gives the photo-built animals
            c.update(Eat=(4.0, self.eat), Browse=(4.0, self.browse), Roar=(3.0, self.roar))
        return c

    # ----- mouth: negative x opens the jaw (its tip points forward, -z)
    def _reach_ground(self):
        """Neck/head bend (degrees, negative = down) and body pitch that bring the mouth to the ground, found numerically."""
        if getattr(self, '_reach', None) is not None: return self._reach
        pts = np.concatenate([self._skinV('head'), self._skinV('jaw')])
        hard = [V for (_, V, m) in self.geo.get('head', []) if m == 'horn']          # antlers / horns / beak on the head
        hard = np.concatenate(hard) if hard else np.zeros((0, 3))
        hard = hard[hard[:, 1] > self.world['head'][1] + .5 * (self._skinV('head')[:, 1].max() - self.world['head'][1])]  # not the nose pad
        n0, h0 = self.world['neck'], self.world['head']; b0 = self.world['body']
        def pose(P0, a, hb, bp):
            R1 = qmat(quat(a)); R2 = qmat(quat(a + hb)); Rb = qmat(quat(bp))
            hp = n0 + R1 @ (h0 - n0); P = hp + (P0 - h0) @ R2.T; return b0 + (P - b0) @ Rb.T
        best = None
        for hb in (-20, -5, 10, 25, 40):                               # antlered heads tip back so the antlers clear the ground
            for bp in (0, -4, -8, -12):
                for a in range(0, -64, -2):                            # past ~60 degrees the head tucks under the chest
                    if pose(pts, a, hb, bp)[:, 1].min() - self.ground < .03 * self.H:
                        clear = pose(hard, a, hb, bp)[:, 1].min() - self.ground if len(hard) else 1.0
                        if best is None or clear > best[0] + 1e-6: best = (clear, (a, hb, bp))
                        break
                else: continue
                break
            if best and best[0] > .1 * self.H: break
        self._reach = best[1] if best else (-62, 10, -10); return self._reach

    def eat(self, t):
        a, hb, bp = self._reach_ground()
        # 0-.2 lower the head, .2-.8 bite and chew at the ground, .8-1 lift it back up
        d = smooth(0, .2, t) * (1 - smooth(.8, 1, t))
        chew = d * max(0., math.sin(2 * math.pi * 6 * t)) if .25 < t < .78 else 0.
        P = {'body': (bp * d, 0, 0), 'neck': (a * d, 4 * d * math.sin(2 * math.pi * 2 * t), 0), 'head': (hb * d + 4 * chew, 0, 0), 'jaw': (-14 * chew, 0, 0)}
        for n in self.legs:
            if n.startswith('legF'): P[n] = (-bp * d, 0, 0)               # front feet stay planted while the shoulders dip
        self._tail(P, 4 * math.sin(2 * math.pi * t))
        return P, (0, 0, 0)

    def browse(self, t):
        # reach forward and up (leaves, a high branch), nibble, pull back
        d = smooth(0, .25, t) * (1 - smooth(.75, 1, t))
        nib = d * max(0., math.sin(2 * math.pi * 5 * t)) if .3 < t < .72 else 0.
        P = {'neck': (24 * d, 6 * d * math.sin(2 * math.pi * t), 0), 'head': (-8 * d - 5 * nib, 0, 0), 'jaw': (-12 * nib, 0, 0)}
        self._tail(P, 4 * math.sin(2 * math.pi * t))
        return P, (0, 0, 0)

    def roar(self, t):
        # draw back, then head forward-up with the jaw wide and a shake, then close
        d = smooth(.1, .3, t) * (1 - smooth(.75, .95, t))
        shake = d * math.sin(2 * math.pi * 7 * t)
        P = {'body': (-3 * smooth(0, .15, t) * (1 - smooth(.25, .4, t)) + 2 * d, 0, 0), 'neck': (8 * d, 4 * shake, 0),
             'head': (6 * d, 3 * shake, 2 * shake), 'jaw': (-self.jaw_open * d, 0, 0)}
        self._tail(P, 3 * shake, ang_x=-6 * d)
        return P, (0, 0, 0)

    def _tail(self, P, ang_y, ang_x=0.):
        for i, t in enumerate([n for n in self.names if n.startswith('tail')]):
            P[t] = (ang_x if i == 0 else 0, ang_y * (1 + .5 * i), 0)

    def fk(self, P):
        """World joint positions for pose P (no body offset)."""
        G = {}
        for j in self.joints():
            par = self.jparent(j); L = np.eye(4); L[:3, :3] = qmat(quat(*P.get(j, (0, 0, 0))))
            L[:3, 3] = self.jworld(j) - (self.jworld(par) if par else 0)
            G[j] = (G[par] if par else np.eye(4)) @ L
        return {j: G[j][:3, 3] for j in G}

    def feet_drop(self, P):
        """Body offset that puts the lowest posed ankle back at its resting height above the ground (feet planted)."""
        W = self.fk(P); d = []
        for n, (k, a) in self.legs.items():
            d.append((W[n + '_ankle'][1]) - a[1])
        return -max(d) if d else 0.0

    def tail_to_ground(self, drop):
        """Tail angle (degrees, + = down) that sets the tail tip just on the ground after the body moves down by -drop."""
        if not self.tail_len: return 0.0
        dh = self.tail_tip_h + drop - .04 * self.H
        return math.degrees(math.atan2(dh, self.tail_len))

    def idle(self, t):
        s = math.sin(2 * math.pi * t)
        P = {'neck': (2 * s, 6 * math.sin(2 * math.pi * t + 1), 0), 'head': (-2 * s, 8 * math.sin(2 * math.pi * t + 1.5), 0), 'jaw': (-max(0, 4 * math.sin(4 * math.pi * t)), 0, 0)}
        self._tail(P, 6 * math.sin(2 * math.pi * t))
        for a in self.arms: P[a] = (6 * s, 0, 0)
        return P, (0, .006 * self.H * s, 0)

    def _gait(self, t, phases, hip, knee, ankle, front_knee=None, fwd=1.0):
        """fwd scales the forward half of each leg swing: a big forward swing folds the skin in front of the shoulder/haunch."""
        P = {}
        for n, ph in phases.items():
            if n not in self.legs: continue
            u = 2 * math.pi * (t + ph); s = math.sin(u); lift = max(0., math.cos(u)) ** 1.4
            kn = (front_knee if (front_knee and n.startswith('legF')) else knee)
            if s > 0: s *= fwd
            P[n] = (hip * s, 0, 0); P[n + '_knee'] = (-kn * lift, 0, 0); P[n + '_ankle'] = (ankle * lift + .3 * hip * s, 0, 0)
        return P

    def walk(self, t):
        if self.kind == 'quad':
            P = self._gait(t, {'legRL': 0, 'legFL': .25, 'legRR': .5, 'legFR': .75}, 18, 40, 30, front_knee=50)
            bob = -.015 * self.H * math.cos(4 * math.pi * t); P['body'] = (0, 0, 2.5 * math.sin(2 * math.pi * t))
        else:
            P = self._gait(t, {'legRL': 0, 'legRR': .5}, 24, 45, 35)
            bob = -.03 * self.H * math.cos(4 * math.pi * t); P['body'] = (1.5 * math.cos(4 * math.pi * t), 4 * math.sin(2 * math.pi * t), 2 * math.sin(2 * math.pi * t))
            for a, ph in zip(self.arms, (0, .5)): P[a] = (10 * math.sin(2 * math.pi * (t + ph)), 0, 0)
        P['neck'] = (3 * math.sin(4 * math.pi * t), -2 * math.sin(2 * math.pi * t), 0); P['head'] = (-3 * math.sin(4 * math.pi * t), 0, 0)
        self._tail(P, 7 * math.sin(2 * math.pi * t + 1))
        return P, (0, bob, 0)

    def run(self, t):
        if self.kind == 'quad':
            P = self._gait(t, {'legRL': 0, 'legRR': .08, 'legFL': .5, 'legFR': .58}, 32, 75, 50, front_knee=85, fwd=.5)
            P['body'] = (7 * math.sin(2 * math.pi * t), 0, 0); bob = .05 * self.H * math.sin(2 * math.pi * t + 1)
            P['neck'] = (-8 * math.sin(2 * math.pi * t), 0, 0); P['head'] = (5 * math.sin(2 * math.pi * t), 0, 0)
        else:
            P = self._gait(t, {'legRL': 0, 'legRR': .5}, 38, 85, 60)
            P['body'] = (-6 + 2 * math.cos(4 * math.pi * t), 5 * math.sin(2 * math.pi * t), 0); bob = .05 * self.H * math.sin(4 * math.pi * t)
            P['neck'] = (6 + 3 * math.sin(4 * math.pi * t), 0, 0); P['head'] = (4, 0, 0)
            for a in self.arms: P[a] = (-25, 0, 0)
        self._tail(P, 5 * math.sin(2 * math.pi * t), ang_x=-4)
        return P, (0, bob, 0)

    def sit(self, t):
        br = math.sin(2 * math.pi * t)
        if self.kind == 'quad' and 'tail2' in self.names:          # long-tailed four-legged dinosaurs rest belly-down, head up
            P, off = self.lay(t); P['neck'] = (8 + br, 10 * math.sin(2 * math.pi * t + 1), 0); P['head'] = (-6, 0, 0)
            return P, off
        if self.kind == 'quad':
            P = {'body': (36, 0, 0), 'neck': (-22 + br, 8 * math.sin(2 * math.pi * t + 1), 0), 'head': (-10, 0, 0)}
            for n in self.legs:
                P[n] = ((-38, 0, 0) if n.startswith('legF') else (48, 0, 0))
                if n.startswith('legR'): P[n + '_knee'] = (-145, 0, 0); P[n + '_ankle'] = (120, 0, 0)
            self._tail(P, 0, ang_x=30)
            return P, (0, -.66 * self.H + .004 * self.H * br, .05 * self.H)
        P = {'body': (0, 0, 0), 'neck': (-4 + br, 10 * math.sin(2 * math.pi * t + 1), 0), 'head': (-4, 0, 0)}
        for n in self.legs: P[n] = (62, 0, 0); P[n + '_knee'] = (-122, 0, 0); P[n + '_ankle'] = (72, 0, 0)
        for a in self.arms: P[a] = (10, 0, 0)
        drop = self.feet_drop(P) - .02 * self.H
        self._tail(P, 3 * br, ang_x=self.tail_to_ground(drop))
        return P, (0, drop + .004 * self.H * br, 0)

    def lay(self, t):
        br = math.sin(2 * math.pi * t); drop = -(self.belly * 1.05)
        lift = self.tail_to_ground(drop)
        dino = 'tail2' in self.names
        if self.kind == 'quad':
            P = {'neck': (-16 + br, 6 * math.sin(2 * math.pi * t + 1), 0), 'head': (6, 0, 0)}
            for n in self.legs:
                if n.startswith('legF') and not dino:                  # sphinx: upper arm down to the ground, forearm flat forward
                    k, a = self.legs[n]; sh = self.world[n]; ua = np.linalg.norm(sh - k)
                    hs = max(.05, sh[1] - self.ground + drop - .03 * self.H)
                    hip = 90 - math.degrees(math.asin(min(1., hs / ua)))
                    P[n] = (hip, 0, 0); P[n + '_knee'] = (90 - hip, 0, 0); P[n + '_ankle'] = (-80, 0, 0)
                else: P[n] = (80, 0, 0); P[n + '_knee'] = (-150, 0, 0); P[n + '_ankle'] = (120, 0, 0)
            self._tail(P, 8 * br, ang_x=lift if dino else 12)
            return P, (0, drop + .006 * self.H * br, 0)
        P = {'neck': (-18 + br, 0, 0), 'head': (8, 0, 0)}
        for n in self.legs: P[n] = (70, 0, 0); P[n + '_knee'] = (-145, 0, 0); P[n + '_ankle'] = (95, 0, 0)
        for a in self.arms: P[a] = (20, 0, 0)
        self._tail(P, 6 * br, ang_x=lift)
        return P, (0, drop + .006 * self.H * br, 0)

    def fly_flap(self, t):
        s = math.sin(2 * math.pi * t)
        P = {'wingL': (0, 0, 34 * s), 'wingR': (0, 0, -34 * s), 'neck': (-3 * s, 0, 0), 'head': (2 * s, 0, 0)}
        for n in self.names:
            if n.startswith('legR'): P[n] = (-6 * s, 0, 0)
        return P, (0, -.035 * self.span * math.sin(2 * math.pi * t + 1.2), 0)

    def fly_glide(self, idle=False):
        def f(t):
            s = math.sin(2 * math.pi * t)
            P = {'body': (0, 0, 5 * s), 'wingL': (0, 0, 3 + 3 * s), 'wingR': (0, 0, -3 + 3 * s), 'neck': (0, (14 if idle else 4) * math.sin(2 * math.pi * t + 1), 0)}
            if idle: P['jaw'] = (-max(0, 6 * math.sin(4 * math.pi * t)), 0, 0)
            return P, (0, .01 * self.span * s, 0)
        return f


# ------------------------------------------------------------------ write
def rig_glb(src, dst, pose=None, pose_t=0.0):
    J, B = read_glb(src)
    if J.get('skins'): return 'already rigged', None
    R = Rig(J, B); W = Writer(J, B)
    js = R.joints(); ji = {j: i for i, j in enumerate(js)}
    scale = 1.0
    # new joint nodes for knees / ankles
    for j in js:
        if j in R.names: continue
        J['nodes'].append(dict(name=j, translation=(R.jworld(j) - R.jworld(R.jparent(j))).tolist()))
        pi = [i for i, n in enumerate(J['nodes']) if n['name'] == R.jparent(j)][0]
        J['nodes'][pi].setdefault('children', []).append(len(J['nodes']) - 1)
    node_of = {n['name']: i for i, n in enumerate(J['nodes'])}
    # knees/ankles take over the leg meshes below them: keep mesh on part nodes but skin it instead
    skinned = []
    for n, prims in R.geo.items():
        nd = J['nodes'][node_of[n]]; mesh = J['meshes'][nd.pop('mesh')]
        for (p, V, mat) in prims:
            idx, w = R.weights(n, V, mat)
            p['attributes']['POSITION'] = W.acc(V.astype(np.float32), 'VEC3', mm=True, target=34962)
            p['attributes']['JOINTS_0'] = W.acc(idx, 'VEC4', 5123, 34962)
            p['attributes']['WEIGHTS_0'] = W.acc(w, 'VEC4', target=34962)
        J['nodes'].append(dict(name=n + '_mesh', mesh=J['meshes'].index(mesh), skin=0)); skinned.append(len(J['nodes']) - 1)
    ibm = np.zeros((len(js), 16), np.float32)
    for i, j in enumerate(js):
        m = np.eye(4); m[:3, 3] = -R.jworld(j); ibm[i] = m.T.ravel()          # column-major
    root = [i for i, n in enumerate(J['nodes']) if n['name'] == 'body'][0]
    J['skins'] = [dict(name='rig', joints=[node_of[j] for j in js], skeleton=root, inverseBindMatrices=W.acc(ibm, 'MAT4'))]
    J['scenes'][0]['nodes'] = list(J['scenes'][0]['nodes']) + skinned
    clips = R.clips()
    rest_t = {j: (R.jworld(j) - (R.jworld(R.jparent(j)) if R.jparent(j) else 0)) for j in js}
    if pose:                                                                  # static preview: bake one frame into the mesh
        return preview(R, js, rest_t, clips[pose][1](pose_t), dst)
    anims = []
    for name, (dur, fn) in clips.items():
        nf = int(round(dur * FPS)); T = np.arange(nf + 1) / FPS
        frames = [fn((k % nf) / nf) for k in range(nf + 1)]                  # last frame = first: clean loop
        used = list(js)                       # every joint keyed in every clip: switching clips never leaves a jaw open or a leg bent
        ch, sm = [], []
        ta = W.acc(T.astype(np.float32), 'SCALAR', mm=True)
        for j in used:
            Q = np.array([quat(*P.get(j, (0, 0, 0))) for P, _ in frames], np.float32)
            sm.append(dict(input=ta, output=W.acc(Q, 'VEC4'), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=node_of[j], path='rotation')))
        Tr = np.array([rest_t['body'] + np.array(off) for _, off in frames], np.float32)
        sm.append(dict(input=ta, output=W.acc(Tr, 'VEC3'), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=node_of['body'], path='translation')))
        anims.append(dict(name=name, samplers=sm, channels=ch))
    J['animations'] = anims
    ex = J['scenes'][0].setdefault('extras', {}); ex['rig'] = dict(kind=R.kind, clips=list(clips), joints=js)
    W.save(dst)
    return R.kind, list(clips)


def preview(R, js, rest_t, frame, dst):
    """Pose the mesh on the CPU (same maths as the GPU skinning) and write a static GLB for renders."""
    import trimesh
    P, off = frame; G = {}
    for j in js:                                                              # world matrices, parents first
        par = R.jparent(j); L = np.eye(4); L[:3, :3] = qmat(quat(*P.get(j, (0, 0, 0)))); L[:3, 3] = rest_t[j] + (np.array(off) if j == 'body' else 0)
        G[j] = (G[par] if par else np.eye(4)) @ L
    S = {j: G[j] @ np.block([[np.eye(3), -R.jworld(j)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) for j in js}
    Sm = np.array([S[j] for j in js])
    scene = trimesh.Scene()
    for n, prims in R.geo.items():
        for (p, V, mat) in prims:
            idx, w = R.weights(n, V, mat)
            Vh = np.c_[V, np.ones(len(V))]
            out = np.zeros((len(V), 3))
            for k in range(4): out += w[:, k:k + 1] * np.einsum('nij,nj->ni', Sm[idx[:, k]], Vh)[:, :3]
            F = acc_get(R.J, R.B, p['indices']).reshape(-1, 3)
            col = acc_get(R.J, R.B, p['attributes']['COLOR_0']) if 'COLOR_0' in p['attributes'] else None
            m = trimesh.Trimesh(out, F, process=False)
            if col is not None: m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=(np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
            scene.add_geometry(m)
    scene.export(dst)
    return R.kind, None


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; o = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--'))
    if 'pose' in o: print(rig_glb(a[0], o['preview'], o['pose'], float(o.get('t', 0))))
    else: print(rig_glb(a[0], a[1] if len(a) > 1 else a[0]))
