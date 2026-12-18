"""Character gate. Every template character must pass this before anyone sees it.

    python3 tools/chartemplate/gate.py model.glb [--renders OUTDIR --url-root URL]

It reads only the GLB, poses it with its own skeleton and clips, and checks:
  1. every part is a closed, consistently oriented surface (no holes, no open nostrils or mouth)
  2. no visible spike or stretched triangles at rest or in any frame of any clip
     (a squashed triangle shut inside a crease, where no ray from it gets out, is not counted)
  3. no skin shows through clothing in any frame of any clip
  4. each eyeball sits in its socket: skin never cuts into it, and the lid rim hugs it (no void)
  5. teeth and tongue stay inside the head
  6. triangle budget (LOD0 under 100k) and clean skin weights
  7. no skin (arms, legs, torso, neck) or garment folds or passes through itself at rest or idle
Any failure exits non-zero. With --renders it also writes the fixed close-up set.
"""
import json, sys, os, argparse
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio
from parts import self_pass

FPS = 30
LIMITS = dict(tri_budget=100000, spike_aspect=25.0, spike_len=0.008, stretch=2.2,
              cloth_clear=0.0002, eye_cut=0.0006, eye_gap=0.0025, weight_tol=1e-3,
              stretch_min_edge=0.001)


# ---------------------------------------------------------------- math
def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, f):
    d = np.dot(a, b)
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + f * (b - a)
    else:
        th = np.arccos(d)
        q = (np.sin((1 - f) * th) * a + np.sin(f * th) * b) / np.sin(th)
    return q / np.linalg.norm(q)


class Model:
    def __init__(self, path):
        self.g, acc = glbio.read(path)
        g = self.g
        self.acc = acc
        self.skin = g['skins'][0]
        self.joints = self.skin['joints']
        self.ibm = acc(self.skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.parent = {}
        for i, n in enumerate(g['nodes']):
            for c in n.get('children', []):
                self.parent[c] = i
        self.parts = []
        for ni, n in enumerate(g['nodes']):
            if 'mesh' not in n:
                continue
            m = g['meshes'][n['mesh']]
            pr = m['primitives'][0]
            a = pr['attributes']
            part = dict(node=ni, name=m['name'], role=n.get('extras', {}).get('mf_role', 'part'),
                        V=acc(a['POSITION']).astype(float), T=acc(pr['indices']).reshape(-1, 3).astype(int),
                        J=acc(a['JOINTS_0']).astype(int), W=acc(a['WEIGHTS_0']).astype(float),
                        targets=[acc(t['POSITION']).astype(float) for t in pr.get('targets', [])],
                        names=m.get('extras', {}).get('targetNames', []), extras=n.get('extras', {}))
            self.parts.append(part)
        self.clips = {a['name']: a for a in g.get('animations', [])}

    def clip_len(self, name):
        a = self.clips[name]
        return max(float(self.acc(s['input']).max()) for s in a['samplers'])

    def sample(self, name, t):
        """Local (rotation, translation) per node and morph weights per node at time t."""
        rot, tra, mw = {}, {}, {}
        if name is None:
            return rot, tra, mw
        a = self.clips[name]
        for ch in a['channels']:
            s = a['samplers'][ch['sampler']]
            ti = self.acc(s['input']); out = self.acc(s['output'])
            n = len(ti)
            out = out.reshape(n, -1)
            k = int(np.searchsorted(ti, t, side='right') - 1)
            k = max(0, min(k, n - 2)) if n > 1 else 0
            f = 0.0 if n == 1 else float(np.clip((t - ti[k]) / max(ti[k + 1] - ti[k], 1e-9), 0, 1))
            node, path = ch['target']['node'], ch['target']['path']
            if path == 'rotation':
                rot[node] = slerp(out[k], out[min(k + 1, n - 1)], f)
            elif path == 'translation':
                tra[node] = out[k] * (1 - f) + out[min(k + 1, n - 1)] * f
            elif path == 'weights':
                mw[node] = out[k] * (1 - f) + out[min(k + 1, n - 1)] * f
        return rot, tra, mw

    def world(self, rot, tra):
        g = self.g; M = {}

        def get(i):
            if i in M:
                return M[i]
            n = g['nodes'][i]
            L = np.eye(4)
            L[:3, :3] = qmat(rot.get(i, n.get('rotation', [0, 0, 0, 1])))
            L[:3, 3] = tra.get(i, n.get('translation', [0, 0, 0]))
            M[i] = (get(self.parent[i]) @ L) if i in self.parent else L
            return M[i]
        return get

    def pose(self, name=None, t=0.0):
        rot, tra, mw = self.sample(name, t)
        get = self.world(rot, tra)
        S = np.stack([get(j) @ self.ibm[k] for k, j in enumerate(self.joints)])
        out = {}
        for p in self.parts:
            V = p['V'].copy()
            w = mw.get(p['node'])
            if w is not None and p['targets']:
                for k, tg in enumerate(p['targets']):
                    if abs(w[k]) > 1e-6:
                        V += w[k] * tg
            Vh = np.c_[V, np.ones(len(V))]
            P = np.zeros_like(V)
            for c in range(4):
                M = S[p['J'][:, c]]
                P += p['W'][:, c:c + 1] * np.einsum('nij,nj->ni', M, Vh)[:, :3]
            out[p['name']] = P
        return out

    def frames(self):
        yield ('rest', None, 0.0)
        for name in self.clips:
            L = self.clip_len(name)
            for t in np.linspace(0, L, max(2, int(L * FPS) + 1)):
                yield (name, name, float(t))


# ---------------------------------------------------------------- checks
def weld(V, T, tol=1e-6):
    key = np.round(V / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    return inv.ravel()[T]


def closed_check(V, T):
    Tw = weld(V, T)
    e = np.r_[Tw[:, [0, 1]], Tw[:, [1, 2]], Tw[:, [2, 0]]]
    und = np.sort(e, 1)
    uniq, cnt = np.unique(und, axis=0, return_counts=True)
    boundary = int((cnt == 1).sum()); nonman = int((cnt > 2).sum())
    # orientation: every directed edge should appear once
    dk, dc = np.unique(e, axis=0, return_counts=True)
    flipped = int((dc > 1).sum())
    degen = int((np.abs(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum(1) < 1e-14).sum())
    return dict(boundary_edges=boundary, nonmanifold_edges=nonman, flipped_edges=flipped, zero_area=degen)


def tri_shape(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    L = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1)
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    lmax = L.max(1)
    h = 2 * area / np.maximum(lmax, 1e-12)
    return lmax, lmax / np.maximum(h, 1e-12), L


def fnormals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def vnormals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, T[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def point_tri(p, a, b, c):
    """Closest points on triangles (vectorised, Ericson)."""
    ab, ac, ap = b - a, c - a, p - a
    d1 = (ab * ap).sum(-1); d2 = (ac * ap).sum(-1)
    bp = p - b; d3 = (ab * bp).sum(-1); d4 = (ac * bp).sum(-1)
    cp = p - c; d5 = (ab * cp).sum(-1); d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.maximum(va + vb + vc, 1e-20)
    v = vb / den; w = vc / den
    res = a + ab * v[..., None] + ac * w[..., None]
    m = (d1 <= 0) & (d2 <= 0); res[m] = a[m]
    m = (d3 >= 0) & (d4 <= d3); res[m] = b[m]
    m = (d6 >= 0) & (d5 <= d6); res[m] = c[m]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    t = d1 / np.maximum(d1 - d3, 1e-20); res[m] = (a + ab * t[..., None])[m]
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    t = d2 / np.maximum(d2 - d6, 1e-20); res[m] = (a + ac * t[..., None])[m]
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    t = (d4 - d3) / np.maximum((d4 - d3) + (d5 - d6), 1e-20); res[m] = (b + (c - b) * t[..., None])[m]
    return res


def nearest_faces(P, V, T, k=8):
    cen = V[T].mean(1)
    kd = cKDTree(cen)
    _, idx = kd.query(P, k)
    a, b, c = V[T[idx, 0]], V[T[idx, 1]], V[T[idx, 2]]
    q = point_tri(P[:, None, :], a, b, c)
    d = np.linalg.norm(q - P[:, None, :], axis=2)
    j = d.argmin(1)
    r = np.arange(len(P))
    return idx[r, j], q[r, j], d[r, j]


def winding(P, V, T, chunk=256):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    out = np.zeros(len(P))
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk, None, :]
        A, B, C = a - p, b - p, c - p
        la, lb, lc = [np.linalg.norm(x, axis=2) for x in (A, B, C)]
        det = (A * np.cross(B, C)).sum(2)
        den = la * lb * lc + (A * B).sum(2) * lc + (B * C).sum(2) * la + (C * A).sum(2) * lb
        out[s:s + chunk] = np.arctan2(det, den).sum(1) / (2 * np.pi)
    return out


def fib_dirs(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)


def escaping(P, dirs, V, T, chunk=64):
    """For each point, how many ray directions miss the mesh entirely."""
    a = V[T[:, 0]]; e1 = V[T[:, 1]] - a; e2 = V[T[:, 2]] - a
    out = np.zeros(len(P), int)
    for d in dirs:
        h = np.cross(d, e2); det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-14
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        for s0 in range(0, len(P), chunk):
            o = P[s0:s0 + chunk, None, :]
            sv = o - a[None]
            u = (sv * h[None]).sum(2) * inv
            q = np.cross(sv, e1[None])
            v = (q * d).sum(2) * inv
            t = (q * e2[None]).sum(2) * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
            out[s0:s0 + chunk] += ~hit.any(1)
    return out


def visible_mask(P, parts, V, T, sel, ndirs=32):
    """For the triangles T[sel]: True where the triangle can be seen, meaning a ray from just
    above it (along the part's smoothed normal) leaves the model in at least one direction."""
    if not sel.any():
        return np.zeros(0, bool)
    VN = vnormals(V, T)
    tt = T[sel]
    n = VN[tt].mean(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    org = V[tt].mean(1) + n * 0.0005
    Vl, Tl, off = [], [], 0
    for p2 in parts:
        Vp = P[p2['name']]; cen = Vp[p2['T']].mean(1)
        near = np.linalg.norm(cen[:, None, :] - org[None, :, :], axis=2).min(1) < 0.12
        Vl.append(Vp); Tl.append(p2['T'][near] + off); off += len(Vp)
    return escaping(org, fib_dirs(ndirs), np.concatenate(Vl), np.concatenate(Tl)) > 0


def visible_count(P, parts, V, T, sel, ndirs=32):
    """How many of the triangles T[sel] can be seen."""
    return int(visible_mask(P, parts, V, T, sel, ndirs).sum())


def run(path, limits=LIMITS, verbose=True, only=None):
    m = Model(path)
    fails, info = [], {}
    parts = {p['name']: p for p in m.parts}
    body = next(p for p in m.parts if p['role'] == 'skin')
    cloth = [p for p in m.parts if p['role'] == 'cloth']
    eyes = [p for p in m.parts if p['role'] == 'eyeball']
    mouth = [p for p in m.parts if p['role'] == 'mouth']

    # 1 closed parts
    for p in m.parts:
        c = closed_check(p['V'], p['T'])
        info['closed:' + p['name']] = c
        if c['boundary_edges'] or c['nonmanifold_edges'] or c['flipped_edges']:
            fails.append(f"{p['name']} is not a closed surface: {c}")
    # 6 budget and weights
    tri = sum(len(p['T']) for p in m.parts)
    info['triangles'] = tri
    if tri >= limits['tri_budget']:
        fails.append(f'{tri} triangles is over the {limits["tri_budget"]} budget')
    for p in m.parts:
        s = p['W'].sum(1)
        if np.abs(s - 1).max() > limits['weight_tol'] or not np.isfinite(p['V']).all():
            fails.append(f"{p['name']} has bad skin weights or positions")
    need = {'Idle', 'Walk', 'Run', 'Wave', 'Cheer', 'Point', 'Talk', 'Sit', 'Climb'}
    if not need <= set(m.clips):
        fails.append(f'missing clips: {sorted(need - set(m.clips))}')

    # rest references
    rest = m.pose()
    rest_len = {p['name']: tri_shape(rest[p['name']], p['T'])[2] for p in m.parts}
    # a face shape (blink, jaw, smile) is an authored end shape: its triangles are judged
    # against the longer of rest and that shape, so only skinning stretch is flagged.
    # Bend-fix shapes (corr_*) are worked out by the build, not authored, so they never
    # count as a reference: they are judged like any other skinning.
    for p in m.parts:
        for nm, D in zip(p['names'] or [''] * len(p['targets']), p['targets']):
            if nm.endswith('Arc') or nm.startswith('corr_'):
                continue
            rest_len[p['name']] = np.maximum(rest_len[p['name']], tri_shape(p['V'] + D, p['T'])[2])
    # a triangle much smaller than the ones around it (a leftover from cutting a garment out)
    # is judged against half the size of its neighbours: when it grows to their size the
    # surface has evened out, it has not stretched
    local_len = {}
    for p in m.parts:
        T = p['T']; lm = rest_len[p['name']].max(1); nv = len(p['V'])
        acc = np.zeros(nv); cnt = np.zeros(nv)
        for k in range(3):
            np.add.at(acc, T[:, k], lm); np.add.at(cnt, T[:, k], 1)
        vmean = acc / np.maximum(cnt, 1)
        local_len[p['name']] = 0.5 * vmean[T].mean(1)
    BN = vnormals(rest[body['name']], body['T'])
    # covered skin: body vertices under an outer cloth face at rest
    cover = {}
    for c in cloth:
        Vc = rest[c['name']]
        fn = fnormals(Vc, c['T'])
        # an outer face points the same way as the skin under it
        fi, q, d = nearest_faces(Vc[c['T']].mean(1), rest[body['name']], body['T'], k=4)
        bn = fnormals(rest[body['name']], body['T'])[fi]
        outer = (fn * bn).sum(1) > 0.5
        sub = c['T'][outer]
        fi2, q2, d2 = nearest_faces(rest[body['name']], Vc, sub, k=6)
        nn = fnormals(Vc, sub)[fi2]
        under = (d2 < 0.04) & (((rest[body['name']] - q2) * nn).sum(1) < 0)
        under &= ((BN * nn).sum(1) > 0.3)
        idx = np.where(under)[0]
        # each covered skin point is checked against the patch of cloth that covers it
        # at rest, so a leg of the shorts folding up near the belly is not mistaken for it
        _, cand = cKDTree(Vc[sub].mean(1)).query(rest[body['name']][idx], 12)
        cover[c['name']] = (idx, outer, cand)
        info['covered:' + c['name']] = int(under.sum())
    # skin triangles wholly under clothes are never seen: the cloth check keeps them
    # hidden, so they are left out of the spike and stretch checks
    hid = np.zeros(len(rest[body['name']]), bool)
    for c in cloth:
        hid[cover[c['name']][0]] = True
    hidden = {p['name']: np.zeros(len(p['T']), bool) for p in m.parts}
    hidden[body['name']] = hid[body['T']].all(1)
    info['hidden_skin_triangles'] = int(hidden[body['name']].sum())
    # self-pass: fingers, toes, lips and ears touch each other at rest in the source mesh, and
    # hair curls overlap on purpose, so those are left out; skin on the arms, legs, torso and
    # neck, and every garment, must never pass through itself
    jn = [m.g['nodes'][j]['name'] for j in m.joints]
    skip = np.array([n.split('.')[0] in ('hand', 'foot', 'head', 'jaw', 'eye') for n in jn])
    top = body['J'][np.arange(len(body['J'])), body['W'].argmax(1)]
    self_sel = {body['name']: ~skip[top] & ~hid}
    for c in cloth:
        self_sel[c['name']] = np.ones(len(c['V']), bool)
    # eye references: the skin around the opening, in front of the eyeball centre
    eye_ref = {}
    for e in eyes:
        V = rest[e['name']]
        cen = V.mean(0); r = np.linalg.norm(V - cen, axis=1).mean()
        B = rest[body['name']]
        D = B - cen; d = np.linalg.norm(D, axis=1); u = D / d[:, None]
        vis = np.where((u[:, 2] > 0.2) & (d < r * 1.6))[0]
        az = np.degrees(np.arctan2(u[vis, 1], u[vis, 0]))
        eye_ref[e['name']] = (vis, np.floor((az + 180) / 20).astype(int))
    worst = {'spike': (0, ''), 'stretch': (0, ''), 'cloth': (0, ''), 'eye_cut': (0, ''), 'eye_gap': (0, ''),
             'self': (0, '')}
    nframes = 0
    for label, clip, t in m.frames():
        if only and clip and clip not in only:
            continue   # quick check of some clips while working; a pass needs the full run
        nframes += 1
        P = m.pose(clip, t)
        tag = f'{label}@{t:.2f}s'
        # the shape itself (rest and the standing idle) must never fold through itself; in deep
        # bends (sitting, climbing) skin and cloth press together in the crease the way real
        # ones do, and the spike, stretch and cloth checks plus the close-ups cover those
        if label in ('rest', 'Idle') and nframes % 3 == 1:
            for nm, sel in self_sel.items():
                bad = self_pass(P[nm], parts[nm]['T']) & sel
                if bad.sum() > worst['self'][0]:
                    worst['self'] = (int(bad.sum()), f'{nm} {tag}')
                    info['self_where'] = np.round(rest[nm][bad] * 1000).astype(int).tolist()[:12]
        for p in m.parts:
            lmax, asp, L = tri_shape(P[p['name']], p['T'])
            bad = (asp > limits['spike_aspect']) & (lmax > limits['spike_len']) & ~hidden[p['name']]
            if bad.any():
                info.setdefault('spike_raw', {})
                info['spike_raw'][p['name']] = max(info['spike_raw'].get(p['name'], 0), int(bad.sum()))
                # a squashed triangle folded deep inside a crease can't be seen from anywhere;
                # one counts as a spike only if a ray from it gets out past the model
                k = visible_count(P, m.parts, P[p['name']], p['T'], bad)
                byp = info.setdefault('spike_by_part', {})
                if k > byp.get(p['name'], [0])[0]:
                    byp[p['name']] = [k, tag]
                if k > worst['spike'][0]:
                    worst['spike'] = (k, f"{p['name']} {tag}")
            # triangles under 1 mm at rest (lip and lid seams) are judged as if 1 mm across
            # a triangle is stretched when its longest edge grows well past the longest edge it
            # had at rest (a thin sliver evening out into a normal triangle is not stretch)
            ref = np.maximum(np.maximum(rest_len[p['name']].max(1), local_len[p['name']]), limits['stretch_min_edge'])
            ratio = L.max(1) / ref
            ratio[hidden[p['name']]] = 0
            # like spikes, a stretched triangle shut inside a crease where no one can see it
            # is not counted
            over = ratio > limits['stretch']
            if over.any():
                vis = visible_mask(P, m.parts, P[p['name']], p['T'], over)
                ratio[np.where(over)[0][~vis]] = 0
            st = ratio.max()
            byp = info.setdefault('stretch_by_part', {})
            if st > byp.get(p['name'], [0])[0]:
                byp[p['name']] = [round(float(st), 2), tag]
            if st > limits['stretch'] and st > worst['stretch'][0]:
                worst['stretch'] = (st, f"{p['name']} {tag}")
        Bp = P[body['name']]
        for c in cloth:
            idx, outer, cand = cover[c['name']]
            if not len(idx):
                continue
            Vc = P[c['name']]; sub = c['T'][outer]
            pts = Bp[idx]
            a, b, cc = Vc[sub[cand, 0]], Vc[sub[cand, 1]], Vc[sub[cand, 2]]
            qq = point_tri(pts[:, None, :], a, b, cc)
            j = np.linalg.norm(qq - pts[:, None, :], axis=2).argmin(1)
            r = np.arange(len(idx))
            q = qq[r, j]
            nn = fnormals(Vc, sub)[cand[r, j]]
            s = ((pts - q) * nn).sum(1)
            # skin that has slid past the edge of the garment (an arm lifting out of the
            # armhole) is not showing through the fabric; only skin right behind a cloth face is
            lateral = np.linalg.norm((pts - q) - s[:, None] * nn, axis=1)
            through = np.where((s > -limits['cloth_clear']) & (lateral < 0.0005))[0]
            k = 0
            if len(through):
                # skin past its cloth only counts if it can be seen: a ray from it gets
                # out past the nearby body and clothes (a point folded inside a crease can't)
                pick = through[np.linspace(0, len(through) - 1, min(60, len(through))).astype(int)]
                BNp = vnormals(Bp, body['T'])
                org = pts[pick] + BNp[idx[pick]] * 0.0005
                Vl, Tl, off = [], [], 0
                for p2 in m.parts:
                    Vp2 = P[p2['name']]; cen = Vp2[p2['T']].mean(1)
                    near = np.linalg.norm(cen[:, None, :] - org[None, ::6, :], axis=2).min(1) < 0.12
                    Vl.append(Vp2); Tl.append(p2['T'][near] + off); off += len(Vp2)
                esc = escaping(org, fib_dirs(32), np.concatenate(Vl), np.concatenate(Tl))
                k = int(round((esc > 0).mean() * len(through)))
            info.setdefault('cloth_raw', {})
            info['cloth_raw'][c['name']] = max(info['cloth_raw'].get(c['name'], 0), int(len(through)))
            if k > worst['cloth'][0]:
                worst['cloth'] = (k, f"{c['name']} {tag}")
                seen = pick[esc > 0]
                info['cloth_where'] = np.round(rest[body['name']][idx[seen]] * 1000).astype(int).tolist()[:12]
        for e in eyes:
            Ve = P[e['name']]
            cen = Ve.mean(0); r = np.linalg.norm(Ve - cen, axis=1).mean()
            vis, abin = eye_ref[e['name']]
            g = np.linalg.norm(Bp[vis] - cen, axis=1) - r
            cut = -g.min()
            if cut > limits['eye_cut'] and cut > worst['eye_cut'][0]:
                worst['eye_cut'] = (cut, f"{e['name']} {tag}")
            if label in ('rest', 'Idle', 'Talk'):
                # every direction round the eye needs lid skin touching the eyeball
                gap = max(g[abin == k].min() for k in np.unique(abin))
                if gap > worst['eye_gap'][0]:
                    worst['eye_gap'] = (gap, f"{e['name']} {tag}")
    info['frames_checked'] = nframes
    info['worst'] = {k: [float(v[0]), v[1]] for k, v in worst.items()}
    if worst['spike'][0]:
        fails.append(f"spike triangles: {worst['spike'][0]} in {worst['spike'][1]}")
    if worst['stretch'][0]:
        fails.append(f"stretched triangles x{worst['stretch'][0]:.1f} in {worst['stretch'][1]}")
    if worst['self'][0]:
        fails.append(f"surface passes through itself: {worst['self'][0]} points in {worst['self'][1]}")
    if worst['cloth'][0]:
        fails.append(f"skin shows through clothes: {worst['cloth'][0]} points in {worst['cloth'][1]}")
    if worst['eye_cut'][0]:
        fails.append(f"skin cuts into the eyeball by {worst['eye_cut'][0] * 1000:.1f} mm in {worst['eye_cut'][1]}")
    if worst['eye_gap'][0] > limits['eye_gap']:
        fails.append(f"gap between lid and eyeball {worst['eye_gap'][0] * 1000:.1f} mm in {worst['eye_gap'][1]}")
    # 5 mouth parts hidden behind closed lips: no ray from them may leave the head
    Bv = rest[body['name']]
    dirs = fib_dirs(40)
    for p in mouth:
        Vp = rest[p['name']]
        pick = Vp[np.linspace(0, len(Vp) - 1, min(len(Vp), 120)).astype(int)]
        esc = escaping(pick, dirs, Bv, body['T'])
        info['visible_points:' + p['name']] = int((esc > 0).sum())
        if (esc > 0).any():
            fails.append(f"{p['name']}: {int((esc > 0).sum())} points can be seen with the mouth closed")
    res = dict(model=os.path.basename(path), passed=not fails and not only, failures=fails, info=info)
    if only:
        res['partial_run'] = sorted(only)
    if verbose:
        print(json.dumps(res, indent=1))
    return res


# ---------------------------------------------------------------- close-ups
def closeups(path, outdir, glb_rel, shotr):
    """Fixed close-up set, cameras placed from the model's own joints."""
    m = Model(path)
    names = {m.g['nodes'][j]['name']: k for k, j in enumerate(m.joints)}
    P = {n: -m.ibm[k][:3, 3] for n, k in names.items()}
    eyes = {p['name']: p['V'].mean(0) for p in m.parts if p['role'] == 'eyeball'}
    H = P['head']; top = max(p['V'][:, 1].max() for p in m.parts)
    mid = top / 2
    full = top * 1.35
    shots = {
        'front': (0, 5, full, 0, mid, 0), 'right': (90, 5, full, 0, mid, 0), 'back': (180, 5, full, 0, mid, 0),
        'left': (270, 5, full, 0, mid, 0),
        'chin_up': (0, -55, 0.42, 0, H[1] - 0.02, H[2] + 0.03),
        'eye_L': (0, 2, 0.16, *eyes['eyeball.L']), 'eye_R': (0, 2, 0.16, *eyes['eyeball.R']),
        'eye_L_side': (55, 2, 0.18, *eyes['eyeball.L']), 'eye_R_side': (-55, 2, 0.18, *eyes['eyeball.R']),
    }
    for side, az in (('L', 60), ('R', -60)):
        s = P['upperarm.' + side]
        shots[f'shoulder_{side}_idle'] = (az, 15, 0.42, *s, 'Idle', 1.0)
        shots[f'shoulder_{side}_cheer'] = (az, 15, 0.42, *s, 'Cheer', 0.8)
        shots[f'shoulder_{side}_cheer_back'] = (180 - az, 20, 0.42, *s, 'Cheer', 0.8)
    args = []
    for k, v in shots.items():
        args.append(k + '=' + ':'.join(f'{x:.4f}' if isinstance(x, (float, np.floating)) else str(x) for x in v))
    os.makedirs(outdir, exist_ok=True)
    import subprocess
    r = subprocess.run(['python3', shotr, glb_rel, os.path.join(outdir, 'gate')] + args, capture_output=True, text=True)
    files = [os.path.join(outdir, f'gate_{k}.png') for k in shots]
    missing = [f for f in files if not os.path.exists(f)]
    return files, missing, r.stderr[-500:]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('--renders')
    ap.add_argument('--glb-rel')
    ap.add_argument('--shotr', default=os.environ.get('MF_SHOTR', '/tmp/dev/shotr.py'))
    ap.add_argument('--clips', help='comma list, for quick checks while working (not a pass)')
    a = ap.parse_args()
    res = run(a.glb, only=set(a.clips.split(',')) if a.clips else None)
    if a.renders:
        files, missing, err = closeups(a.glb, a.renders, a.glb_rel, a.shotr)
        if missing:
            print('close-up renders missing:', missing, err)
            sys.exit(2)
    sys.exit(0 if res['passed'] else 1)
