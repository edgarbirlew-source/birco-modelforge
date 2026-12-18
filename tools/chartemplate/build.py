"""Build a ModelForge character from the rigged template.

    MH_DIR=<makehuman/data> python3 tools/chartemplate/build.py characters/milo.json out.glb

One skeleton (19 bones), every part a separate closed mesh, all weighted:
body skin (with lids, inner mouth and nostrils as one closed surface), eyeballs,
teeth, tongue, brows, hair, and clothing shells. Moves are made in code.
"""
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body as Bm, fit as Fm, parts as Pm, clips as Cm, glbio, mh
from scipy.spatial import cKDTree

BI = {b: i for i, b in enumerate(Bm.BONES)}
MORPHS = {  # template morph name -> MakeHuman expression units (weights)
    'jawOpen': [('expression/units/caucasian/mouth-open.target', 0.75)],
    'mouthSmileLeft': [('expression/units/caucasian/mouth-corner-puller.target', 0.5)],
    'mouthSmileRight': [],
    'mouthFunnel': [('expression/units/caucasian/mouth-pursing.target', 0.6)],
    'eyeBlinkLeft': [('expression/units/caucasian/eye-left-closure.target', 1.0)],
    'eyeBlinkRight': [('expression/units/caucasian/eye-right-closure.target', 1.0)],
    'browInnerUp': [('expression/units/caucasian/eyebrows-left-inner-up.target', 0.8),
                    ('expression/units/caucasian/eyebrows-right-inner-up.target', 0.8)],
}


def smin(a, b, k=0.01):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


class Character:
    def __init__(self, spec):
        self.spec = spec
        self.base = Bm.Base(spec.get('age_child', 0.7),
                            [tuple(x) for x in spec.get('face_targets', []) + spec.get('lid_targets', [])])
        self.p = Fm.fit_params(self.base, spec['fit'])
        self.Vall = Fm.apply(self.base, self.p)
        b = self.base
        self.vb = b.body_vid
        self.V = self.Vall[self.vb]
        self.T = Bm.tri_quads(b.body_quads)
        self.W = b.W[self.vb]
        # the source mesh folds through itself in a few spots (nipples, crotch); smooth those
        # out on the arms, legs and torso, where every garment is cut from this surface
        keep = np.array([nm.split('.')[0] not in ('hand', 'foot', 'head', 'jaw', 'eye') for nm in Bm.BONES])
        self.V = Pm.untangle(self.V, self.T, keep[self.W.argmax(1)])
        self.Vall[self.vb] = self.V
        self.N = Pm.vnormals(self.V, self.T)
        self.piv = b.pivots(self.Vall)
        self.morph = {}
        lid = [tuple(x) for x in spec.get('lid_targets', [])]
        V_nolid = mh.apply_targets(b.V_age * 10, [tuple(x) for x in spec.get('face_targets', [])]) * 0.1
        for name, items in MORPHS.items():
            if name == 'mouthSmileRight':
                continue
            # blinks close from the neutral lid shape, so lid-opening targets never leave a gap
            Vt = (V_nolid if name.startswith('eyeBlink') else b.V).copy()
            for rel, w in items:
                i, d = mh.load_target(rel)
                Vt[i] += w * d * 0.1
            self.morph[name] = (Fm.apply(b, self.p, Vt) - self.Vall)[self.vb]
        # split the symmetric smile into left/right halves
        sm = self.morph.pop('mouthSmileLeft')
        x = self.V[:, 0]
        wl = np.clip(0.5 + x / 0.02, 0, 1)[:, None]
        self.morph['mouthSmileLeft'] = sm * wl
        self.morph['mouthSmileRight'] = sm * (1 - wl)
        self.parts = {}

    # ---------- helpers
    def jp(self, mhbone, end='head'):
        return self.base.joint(self.base.skel['bones'][mhbone][end], self.Vall)

    def surface_attrs(self):
        a = {'P': self.V, 'N': self.N, 'W': self.W}
        for k, v in self.morph.items():
            a['m_' + k] = v
        return a

    def add(self, name, V, T, W, mat, color=None, uv=None, morph=None, role='part', extra=None):
        self.parts[name] = dict(V=V, T=T, W=W, mat=mat, color=color, uv=uv, morph=morph or {}, role=role,
                                extra=extra or {})

    # ---------- body
    def make_body(self):
        s = self.spec['colors']
        col = np.tile(np.array(s['skin'] + [1.0]), (len(self.V), 1))
        # inner mouth: the cavity behind the lips, found on the unfitted base around the teeth
        B = self.base.V[self.vb]
        tv = np.r_[self.base.V[self.base.group_verts('helper-upper-teeth')],
                   self.base.V[self.base.group_verts('helper-lower-teeth')]]
        lo, hi = tv.min(0), tv.max(0)
        inner = (np.abs(B[:, 0]) < hi[0] * 1.25) & (B[:, 1] > lo[1] - 0.012) & (B[:, 1] < hi[1] + 0.01) \
            & (B[:, 2] < hi[2] + 0.003) & (B[:, 2] > lo[2] - 0.05)
        # keep only points with skin in front of them (the cavity), never the outer cheek or chin
        kd = cKDTree(B[:, :2])
        for i in np.where(inner)[0]:
            nb = kd.query_ball_point(B[i, :2], 0.0035)
            if B[nb, 2].max() - B[i, 2] < 0.004:
                inner[i] = False
        col[inner, :3] = s['mouth']
        lips_c = np.array(s.get('lips', s['skin']))
        ly = (lo[1] + hi[1]) / 2
        lip = ~inner & (np.abs(B[:, 0]) < hi[0] * 0.9) & (np.abs(B[:, 1] - ly) < 0.012) & (B[:, 2] > hi[2])
        col[lip, :3] = col[lip, :3] * 0.6 + lips_c * 0.4
        self.inner_mouth = inner
        self.add('body', self.V, self.T, self.W, 'skin', color=col, morph=self.morph, role='skin')

    # ---------- eyes
    def make_eyes(self):
        b = self.base
        out = {}
        Vage = Fm.apply(b, self.p, b.V_age)
        for side, g in (('L', 'helper-l-eye'), ('R', 'helper-r-eye')):
            hv = b.group_verts(g)
            c0 = Vage[hv].mean(0); r0 = np.linalg.norm(Vage[hv] - c0, axis=1).mean()
            d = np.linalg.norm(Vage[self.vb] - c0, axis=1)
            ring = np.where(d < r0 * 1.45)[0]
            s_, R_, t_ = Fm.umeyama(Vage[self.vb][ring], self.V[ring])
            c = s_ * R_ @ c0 + t_
            r = r0 * s_ * self.spec.get('eye_radius_scale', 0.985)
            axis = np.array([0.06 if side == 'L' else -0.06, 0.0, 1.0])
            V, T, UV = Pm.uv_sphere(c, r, 28, 40, axis)
            W = np.zeros((len(V), 19)); W[:, BI['head']] = 1
            self.add('eyeball.' + side, V, T, W, 'eye', uv=UV, role='eyeball',
                     extra={'center': c.tolist(), 'radius': float(r)})
            out[side] = (c, r)
        self.eyes = out

    # ---------- teeth and tongue
    def make_mouth(self):
        b = self.base
        cols = self.spec['colors']
        for g, nm, jaw in (('helper-upper-teeth', 'teeth.upper', 0.0), ('helper-lower-teeth', 'teeth.lower', 1.0)):
            hv = self.Vall[b.group_verts(g)]
            xs = np.linspace(hv[:, 0].min() * 0.92, hv[:, 0].max() * 0.92, 11)
            pts = []
            for x in xs:
                sel = hv[np.abs(hv[:, 0] - x) < (xs[1] - xs[0])]
                pts.append([x, sel[:, 1].mean(), sel[:, 2].max() - 0.002])
            pts = np.array(pts)
            hgt = (hv[:, 1].max() - hv[:, 1].min()) * 0.42
            V, T = Pm.tube_arch(pts, [[0.0022, hgt]] * len(pts), segs=10)
            W = np.zeros((len(V), 19)); W[:, BI['head']] = 1
            self.add(nm, V, T, W, 'teeth', role='mouth', morph=self.idw_morph(V))
        hv = self.Vall[b.group_verts('helper-tongue')]
        c = hv.mean(0); c[1] -= 0.002
        V, T, _ = Pm.uv_sphere(np.zeros(3), 1.0, 10, 16)
        V = V * (np.ptp(hv, 0) * np.array([0.42, 0.35, 0.42])) + c
        W = np.zeros((len(V), 19)); W[:, BI['head']] = 1
        self.add('tongue', V, T, W, 'tongue', role='mouth', morph=self.idw_morph(V))

    def idw_morph(self, V, k=8):
        kd = cKDTree(self.V)
        d, i = kd.query(V, k)
        w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True)
        return {n: (m[i] * w[..., None]).sum(1) for n, m in self.morph.items()}

    # ---------- shells cut from the skin
    def region_shell(self, name, f, d_in, d_out, mat, subdiv=0, role='cloth', smooth=4, d_out_fn=None, color=None,
                     morphs=False, min_frac=0.05, fsmooth=0, push=0.0, wsmooth=8, arm_keep=1.0):
        f = smooth_field(f, self.T, fsmooth)
        if role == 'cloth':
            if not hasattr(self, 'covered'):
                self.covered = {}
            self.covered[name] = (f > 0, push)
        attrs = self.surface_attrs()
        if not morphs:
            attrs = {k: v for k, v in attrs.items() if not k.startswith('m_') or k.startswith('m_corr_')}
        A, T = Pm.clip(attrs, self.T, f)
        A, T = Pm.keep_largest(A, T, min_frac)
        for _ in range(subdiv):
            A, T = Pm.subdivide(A, T)
        loops = Pm.boundary_loops(T)
        A['P'] = Pm.smooth_loops(A['P'], loops, T, smooth)
        A, T = Pm.clean_slivers(A, T)
        loops = Pm.boundary_loops(T)
        P = A['P']
        N = A['N'] / np.linalg.norm(A['N'], axis=1, keepdims=True)
        gc = self.spec.get('clothes', {}).get(name.split('__')[-1], {}) if role == 'cloth' else {}
        rb = gc.get('rim_band', 0)
        if rb:
            # even out the few rows next to each garment edge (position and facing), so the
            # rolled edge reads as one clean line instead of a lumpy, crinkled hem
            import scipy.sparse as sp
            n = len(P)
            i = np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]
            j = np.r_[T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]
            Adj = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)); Adj.data[:] = 1
            deg = np.asarray(Adj.sum(1)).ravel()
            onb = np.zeros(n, bool)
            for lp in loops:
                onb[np.asarray(lp)] = True
            band = onb.copy()
            for _ in range(rb):
                band |= (Adj @ band.astype(float)) > 0
            inner = band & ~onb
            P = P.copy()
            for _ in range(gc.get('rim_band_iters', 10)):
                avg = (Adj @ P) / deg[:, None]
                d = avg - P
                d -= (d * N).sum(1, keepdims=True) * N * 0.5     # mostly along the surface
                P[inner] += 0.5 * d[inner]
                Nn = (Adj @ N) / deg[:, None]
                N[band] = Nn[band]
                N /= np.linalg.norm(N, axis=1, keepdims=True)
            P = Pm.smooth_loops(P, loops, T, 4)
            A['P'] = P
        ss = gc.get('surface_smooth', 0)
        if ss:
            # a loose garment skims small body detail (the chest of a tank top): smooth the
            # surface it is offset from, inside its edges only
            import scipy.sparse as sp
            n = len(P)
            i = np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]
            j = np.r_[T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]
            Adj = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)); Adj.data[:] = 1
            deg = np.asarray(Adj.sum(1)).ravel()
            onb = np.zeros(n, bool)
            for lp in loops:
                onb[np.asarray(lp)] = True
            far = ~onb
            for _ in range(gc.get('surface_smooth_keep', 3)):
                far &= ~((Adj @ (~far).astype(float)) > 0)
            P = P.copy()
            for k in range(2 * ss):      # Taubin steps: smooths bumps without shrinking
                d = (Adj @ P) / deg[:, None] - P
                P[far] += (0.5 if k % 2 == 0 else -0.53) * d[far]
            A['P'] = P
        ns = gc.get('normal_smooth', 0)
        if ns:
            # offset along softened normals: in a deep crease (the shorts crotch) the raw
            # normals cross each other, so the outer cloth surface bunches into thin slivers
            import scipy.sparse as sp
            n = len(P)
            i = np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]
            j = np.r_[T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]
            Adj = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)); Adj.data[:] = 1
            deg = np.asarray(Adj.sum(1)).ravel()
            N = N.copy()
            for _ in range(ns):
                N = 0.5 * N + 0.5 * (Adj @ N) / deg[:, None]
                N /= np.linalg.norm(N, axis=1, keepdims=True)
        dout = d_out if d_out_fn is None else d_out_fn(P, N, T, loops)
        hf = gc.get('hem_flare')
        if hf:
            # a leg hem stands off the thigh a little, like real shorts, so the thigh can
            # swell under it when the leg bends without cutting through the edge
            # (a top's hem lifts its inner side too, so it sits over the waistband)
            amt, reach = hf[:2]
            legs = [L for L in loops if P[np.asarray(L), 1].mean() < gc.get('hem_y', 0) + 0.06]
            if legs:
                t = np.clip(Pm.geodesic_from_boundary(P, T, legs) / reach, 0, 1)
                f_ = 1 - t * t * (3 - 2 * t)
                dout = np.asarray(dout, float) + amt * f_
                if len(hf) > 2:
                    d_in = np.asarray(d_in, float) + hf[2] * f_
        V, TT, src = Pm.shell(P, N, T, d_in, dout)
        if role == 'cloth':
            # where two sides of a garment meet (the shorts between the legs), the offsets can
            # cross and fold the cloth through itself: thin it there until the fold is gone
            dout = np.array(np.broadcast_to(np.asarray(dout, float), (len(P),)))
            din = np.array(np.broadcast_to(np.asarray(d_in, float), (len(P),)))
            for _ in range(25):
                bad = Pm.self_pass(V, TT)
                if not bad.any():
                    break
                fix = np.zeros(len(P), bool); fix[src[bad]] = True
                for _ in range(2):   # and the ring around it, so no step is left
                    fix |= np.bincount(T[fix[T].any(1)].ravel(), minlength=len(P)) > 0
                dout[fix] = din[fix] + (dout[fix] - din[fix]) * gc.get('fold_thin', 0.85)
                # the skin it was cut from can itself be folded there (a crease): even it out
                P = P.copy()
                for _ in range(gc.get('fold_smooth', 1)):
                    nb = np.zeros((len(P), 3)); cnt = np.zeros(len(P))
                    for a_, b_ in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
                        np.add.at(nb, T[:, a_], P[T[:, b_]]); np.add.at(cnt, T[:, a_], 1)
                    P[fix] += 0.5 * (nb[fix] / cnt[fix, None] - P[fix])
                N = Pm.vnormals(P, T) * 0.5 + N * 0.5
                N /= np.linalg.norm(N, axis=1, keepdims=True)
                V, TT, src = Pm.shell(P, N, T, din, dout)
            ev = gc.get('even_outer', 0)
            if ev:
                # offsetting out of a crease squeezes the outer rows into slivers (the front of
                # the shorts crotch), which then tear open when the legs split: even them out
                # along the surface, keeping the shape
                n = len(P)
                def tri_area(X):
                    return 0.5 * np.linalg.norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1)
                sq = tri_area(V[:n]) < 0.6 * tri_area(P)
                z = np.zeros(n); z[T[sq].ravel()] = 1
                for _ in range(3):
                    z = np.maximum(z, np.bincount(T[(z[T] > 0).any(1)].ravel(), minlength=n) > 0)
                sel = z > 0
                for L in Pm.boundary_loops(T):
                    sel[np.asarray(L)] = False
                Vo = V[:n].copy()
                for _ in range(ev):
                    No = Pm.vnormals(Vo, T)
                    c = Vo[T].mean(1); ar = tri_area(Vo)
                    acc = np.zeros_like(Vo); ws = np.zeros(n)
                    for k in range(3):
                        np.add.at(acc, T[:, k], c * ar[:, None]); np.add.at(ws, T[:, k], ar)
                    d = acc / np.maximum(ws, 1e-12)[:, None] - Vo
                    d -= (d * No).sum(1, keepdims=True) * No
                    Vo[sel] += 0.5 * d[sel]
                V2 = V.copy(); V2[:n] = Vo
                if not Pm.self_pass(V2, TT).any():
                    V = V2
        Wsurf = A['W']
        if role == 'cloth' and wsmooth:
            # cloth hangs off the body: soften its weights so arm and leg moves don't crush it
            Wsurf = smooth_field(Wsurf, T, wsmooth)
        if arm_keep < 1:
            # a sleeveless top follows the chest and shoulder, not the swinging arm
            Wsurf = Wsurf.copy()
            for s in ('L', 'R'):
                ua, sh = BI['upperarm.' + s], BI['shoulder.' + s]
                Wsurf[:, sh] += Wsurf[:, ua] * (1 - arm_keep)
                Wsurf[:, ua] *= arm_keep
        mo = {k[2:]: v for k, v in A.items() if k.startswith('m_')}
        if role == 'cloth' and gc.get('rim_smooth', 0):
            # along each garment edge, weights and bend shapes are evened out so the edge
            # stays a clean line when the arm or leg next to it moves (no zig-zag rim)
            Wsurf = Wsurf.copy()
            if rb:
                # and across the band next to the edge, so the rows beside it move as one
                for _ in range(gc['rim_smooth']):
                    Wsurf[band] = 0.5 * Wsurf[band] + 0.5 * ((Adj @ Wsurf) / deg[:, None])[band]
                    for k in mo:
                        mo[k][band] = 0.5 * mo[k][band] + 0.5 * ((Adj @ mo[k]) / deg[:, None])[band]
            for lp in loops:
                lp = np.asarray(lp)
                for _ in range(gc['rim_smooth']):
                    Wsurf[lp] = 0.5 * Wsurf[lp] + 0.25 * (np.roll(Wsurf[lp], 1, 0) + np.roll(Wsurf[lp], -1, 0))
                    for k in mo:
                        mo[k][lp] = 0.5 * mo[k][lp] + 0.25 * (np.roll(mo[k][lp], 1, 0) + np.roll(mo[k][lp], -1, 0))
        W = Wsurf[src]
        W = W / W.sum(1, keepdims=True)
        morph = {k: v[src] for k, v in mo.items()}
        col = None if color is None else color(V, src, P, N)
        self.add(name, V, TT, W, mat, morph=morph, role=role, color=col,
                 extra={'region_vertices': int(len(P))})
        return P, N, T

    def make_clothes(self):
        cs = self.spec['clothes']
        V, W = self.V, self.W
        arm = lambda s: W[:, BI['upperarm.' + s]] + W[:, BI['forearm.' + s]] + W[:, BI['hand.' + s]]
        head = W[:, BI['head']] + W[:, BI['neck']]
        if 'tank' in cs:
            c = cs['tank']
            neck = self.piv[BI['neck']]
            # neckline: scoop ellipsoid around the neck base, armholes from the arm weights
            # neckline: a U scoop, deeper at the front, straps run over the shoulders
            xx = np.clip(1 - (V[:, 0] / c['neck_w']) ** 2, 0, 1)
            depth = np.where(V[:, 2] > self.piv[BI['neck'], 2], c['front_depth'], c['back_depth'])
            f_neck = (c['neck_y'] - depth * xx - V[:, 1]) / 0.03
            # armholes: a ball under each shoulder joint, plus the arm itself
            f_arm = np.full(len(V), 1.0)
            for side, sg in (('L', 1), ('R', -1)):
                ps = self.piv[BI['upperarm.' + side]]
                cc = ps + np.array([sg * c.get('armhole_dx', 0.012), c.get('armhole_dy', -0.035), 0])
                ball = np.linalg.norm(V - cc, axis=1) / c.get('armhole_r', 0.055) - 1
                f_arm = np.minimum(f_arm, np.minimum(ball * 3, (0.6 - arm(side)) * 4))
            f_hem = (V[:, 1] - c['hem_y']) / 0.03
            f = np.minimum(np.minimum(f_neck, f_arm), f_hem)
            f = np.minimum(f, (0.5 - W[:, BI['head']]) * 4)
            self.region_shell('top__tank', f, c['inner'], c['outer'], 'tank', subdiv=1, role='cloth', smooth=12, fsmooth=6,
                              push=c.get('skin_push', 0.003), arm_keep=c.get('arm_keep', 1.0), wsmooth=c.get('wsmooth', 0))
        if 'shorts' in cs:
            c = cs['shorts']
            f = np.minimum(np.minimum(V[:, 1] - c['hem_y'], c['waist_y'] - V[:, 1]),
                           0.5 - np.maximum(arm('L'), arm('R')))
            gus = c.get('gusset')
            dfn = None
            if gus:
                # a gusset: the cloth bridges the crotch instead of following the deep crease
                # between the legs, so the centre seam does not pinch when the legs split
                cy = self.piv[BI['thigh.L'], 1] - gus.get('below', 0.06)

                def dfn(P, N, T, loops, c=c, gus=gus, cy=cy):
                    k = (np.exp(-(P[:, 0] / gus['width']) ** 2) * np.clip(-N[:, 1] * 1.5, 0, 1)
                         * np.clip((cy - P[:, 1]) / gus['height'], 0, 1))
                    return c['outer'] + gus['depth'] * k
            self.region_shell('bottoms__shorts', f, c['inner'], c['outer'], 'shorts', subdiv=c.get('subdiv', 0), role='cloth', smooth=12,
                              fsmooth=6, push=c.get('skin_push', 0.006), wsmooth=c.get('wsmooth', 0), d_out_fn=dfn)

    def make_brows(self):
        c = self.spec['brows']
        V = self.V
        for side, sg in (('L', 1), ('R', -1)):
            ec, er = self.eyes[side]
            cx = ec[0] + sg * c['dx']; cy = ec[1] + c['dy']
            x = (V[:, 0] - cx) * sg
            arch = c['arch'] * (1 - (x / c['half_len']) ** 2)
            yy = (V[:, 1] - cy - arch)
            thick = c['thick'] * (1 - 0.45 * np.clip((x / c['half_len'] + 1) / 2, 0, 1))
            f = 1 - (x / c['half_len']) ** 2 - (yy / thick) ** 2
            f = np.where(V[:, 2] > ec[2] - 0.005, f, -1)
            self.region_shell('brow.' + side, f, -0.0006, c['height'], 'brow', subdiv=2, role='brow', smooth=8,
                              morphs=True)

    def make_hair(self):
        h = self.spec['hair']
        V, W = self.V, self.W
        hc = self.piv[BI['head']].copy()
        eyey = self.eyes['L'][0][1]
        crown = V[W[:, BI['head']] > 0.5, 1].max()
        top = crown - eyey
        d = V - hc
        phi = np.degrees(np.arctan2(d[:, 0], d[:, 2]))      # 0 = front, +-180 back
        a = np.abs(phi)
        # hairline height (relative to eye line, in units of eye->crown) around the head
        kx = np.array([0, 30, 60, 85, 110, 140, 180])
        ky = np.array(h['hairline'])
        line = eyey + np.interp(a, kx, ky) * top
        fr = h.get('fringe')
        if fr:
            # lock tips hanging over the forehead: the hairline dips in a row of points
            u = np.clip(1 - a / fr['width'], 0, 1)
            tips = np.abs(np.cos(np.radians(phi) * fr['count'] * 90 / fr['width'])) ** 3
            line = line - fr['amp'] * top * tips * u
        f = V[:, 1] - line
        f = np.where(W[:, BI['head']] + W[:, BI['neck']] > 0.3, f, -1)
        vol = h['volume']   # front, top, sides, back (metres)
        cen = hc + [0, h.get('center_dy', 0.0), 0]
        rng = np.random.default_rng(h.get('seed', 7))

        def dout(P, N, T, loops):
            g = Pm.geodesic_from_boundary(P, T, loops)
            dd = P - cen; dd /= np.linalg.norm(dd, axis=1, keepdims=True)
            up = np.clip(dd[:, 1], 0, 1); fr = np.clip(dd[:, 2], 0, 1); bk = np.clip(-dd[:, 2], 0, 1)
            sd = np.clip(np.abs(dd[:, 0]), 0, 1)
            wsum = up + fr + bk + sd + 1e-6
            base_off = (vol[1] * up + vol[0] * fr + vol[3] * bk + vol[2] * sd) / wsum
            taper = np.clip(g / h['taper'], 0, 1); taper = taper * taper * (3 - 2 * taper)
            if 'envelope' in h:
                base_off = self.hair_envelope(P, N, T, h)
            off = h['min_thick'] + base_off * taper
            # curls: bumps scattered over the scalp
            n_c = h['curl_count']
            idx = rng.choice(len(P), n_c, replace=False)
            cp = P[idx]
            kd = cKDTree(P)
            bump = np.zeros(len(P))
            el = h.get('lock_length', 1.0)
            top = P[np.argmax(P[:, 1])]
            for j, p0 in enumerate(cp):
                rr = h['curl_size'] * rng.uniform(0.7, 1.3)
                nb = kd.query_ball_point(p0, rr * 1.6 * max(el, 1.0))
                dv = P[nb] - p0
                if el != 1.0:
                    # a lock runs from the crown down and out, so stretch the bump that way
                    n0 = N[idx[j]]
                    m = p0 - top; m -= (m @ n0) * n0
                    m /= np.linalg.norm(m) + 1e-9
                    a = dv @ m
                    dist = np.sqrt((a / el) ** 2 + np.maximum((dv * dv).sum(1) - a * a, 0))
                else:
                    dist = np.linalg.norm(dv, axis=1)
                bump[nb] = np.maximum(bump[nb], np.exp(-(dist / rr) ** 2 * 2.2) * rng.uniform(0.7, 1.0))
            self.hair_bump = bump
            edge = np.clip(g / 0.008, 0, 1)
            return off + bump * h['curl_height'] * (0.35 + 0.65 * edge)

        # Grey curl shading only: the hair colour lives on the 'hair' material
        # (baseColorFactor), so a game can recolour the hair at runtime.
        def color(Vs, src, P, N):
            bmp = self.hair_bump[src]
            k = np.clip(0.55 + 0.45 * bmp, 0, 1)
            return np.c_[k, k, k, np.ones(len(src))]
        self.region_shell('hair__curls', f, -0.0012, 0.0, 'hair', subdiv=h.get('subdiv', 2), role='hair', smooth=10,
                          d_out_fn=dout, color=color, morphs=True, min_frac=0.2)

    def hair_envelope(self, P, N, T, h):
        """How far the hair stands off the scalp: out along the scalp normal until it meets
        the hair mass measured from the sheet's front and side silhouettes. The envelope is a
        stack of ellipses, one per height: half-width from the front view, front and back
        from the side view (both relative to the nose tip)."""
        V = self.V
        eyey = self.eyes['L'][0][1]
        B = V
        c = B[(np.abs(B[:, 0]) < 0.003) & (B[:, 1] > eyey - 0.07) & (B[:, 1] < eyey - 0.01)]
        nz = c[:, 2].max()
        E = np.array(h['envelope'], float) / 100.0          # y, half-width, front, back (cm)
        sc = h.get('envelope_scale', 1.0)
        ey, ea = E[:, 0], E[:, 1] * sc
        ezc = nz + (E[:, 2] + E[:, 3]) / 2
        eb = (E[:, 2] - E[:, 3]) / 2 * sc
        out = np.zeros(len(P))
        alive = np.ones(len(P), bool)
        step = 0.002
        for i in range(1, int(h.get('envelope_max', 0.16) / step) + 1):
            Q = P + N * (i * step)
            a = np.interp(Q[:, 1], ey, ea); b = np.interp(Q[:, 1], ey, eb); zc = np.interp(Q[:, 1], ey, ezc)
            inside = ((Q[:, 0] / a) ** 2 + ((Q[:, 2] - zc) / b) ** 2 <= 1) & (Q[:, 1] <= ey[-1]) & (Q[:, 1] >= ey[0])
            alive &= inside
            out[alive] = i * step
        # even out the steps between neighbours
        import scipy.sparse as sp
        n = len(P)
        ii = np.r_[T[:, 0], T[:, 1], T[:, 2]]; jj = np.r_[T[:, 1], T[:, 2], T[:, 0]]
        A = sp.csr_matrix((np.ones(2 * len(ii)), (np.r_[ii, jj], np.r_[jj, ii])), shape=(n, n)); A.data[:] = 1
        deg = np.asarray(A.sum(1)).ravel()
        for _ in range(h.get('envelope_smooth', 30)):
            out = 0.5 * out + 0.5 * (A @ out) / np.maximum(deg, 1)
        return out

    def build(self):
        self.smooth_hip_weights()
        self.relax_body()
        self.make_eyes()
        self.clear_eyes()
        self.seal_lips()
        self.make_correctives()
        self.make_body()
        self.make_mouth()
        self.make_brows()
        self.make_hair()
        self.make_clothes()
        if self.spec.get('correctives', {}).get('cloth_own', False):
            self.cloth_correctives()
        self.push_under_clothes()
        for b in self.parts.values():
            b['T'] = Pm.flip_slivers(b['V'], b['T'])
        hr = self.spec.get('hair', {}).get('sliver_relax', 0)
        if hr and 'hair__curls' in self.parts:
            b = self.parts['hair__curls']
            b['V'] = Pm.relax_slivers(b['V'], b['T'], hr, self.spec['hair'].get('sliver_aspect', 12.0))
        return self

    # ---------- clean-up passes on the skin
    def adjacency(self):
        import scipy.sparse as sp
        T = self.T; n = len(self.V)
        i = np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]
        j = np.r_[T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]
        A = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)); A.data[:] = 1
        return A

    # ---------- pose-space correctives
    def pose_mats(self, rot, off=None):
        """World 4x4 skin matrices (posed from bind) for local bone rotations."""
        Wd = {}
        order = sorted(Bm.BONES, key=lambda b: (lambda f: f(f, b))(lambda f, x: 0 if not Bm.PARENT[x] else 1 + f(f, Bm.PARENT[x])))
        for b in order:
            i = BI[b]; p = Bm.PARENT[b]
            q = rot.get(b, np.array([0, 0, 0, 1.0]))
            R = np.eye(4); R[:3, :3] = np.stack([Cm.qrot(q, e) for e in np.eye(3)], 1)
            Tm = np.eye(4)
            Tm[:3, 3] = self.piv[i] - (self.piv[BI[p]] if p else 0) + (off if (off is not None and not p) else 0)
            Wd[b] = (Wd[p] if p else np.eye(4)) @ Tm @ R
        M = np.stack([Wd[b] for b in Bm.BONES])
        ib = np.stack([np.eye(4) for _ in Bm.BONES]); ib[:, :3, 3] = -self.piv
        return M @ ib

    def skin(self, V, W, mats):
        L = np.einsum('vb,bij->vij', W, mats[:, :3, :3])
        t = W @ mats[:, :3, 3]
        return np.einsum('vij,vj->vi', L, V) + t, L

    def make_correctives(self):
        """For each deep bend (hip, knee, elbow) pose the skin, slide the squashed skin
        round the joint back into even triangles, and store the change as a shape that
        the clips turn on with the bend. This is how hand-made rigs keep creases clean."""
        cfg = self.spec.get('correctives', {})
        drivers = []
        for s in ('L', 'R'):
            hd, hm = cfg.get('hip_deg', 95), cfg.get('hip_mid', 45)
            drivers.append(('hip.' + s, 'thigh.' + s, 'hips', Cm.qaxis([1, 0, 0], -Cm.deg(hd)), ('full', hm, hd)))
            drivers.append(('hipm.' + s, 'thigh.' + s, 'hips', Cm.qaxis([1, 0, 0], -Cm.deg(hm)), ('mid', hm, hd)))
            kd, km = cfg.get('knee_deg', 110), cfg.get('knee_mid', 0)
            if km:
                # an in-between knee shape, so a half bend (sitting, climbing) isn't a blend of
                # straight and fully bent
                drivers.append(('knee.' + s, 'shin.' + s, 'thigh.' + s, Cm.qaxis([1, 0, 0], Cm.deg(kd)), ('full', km, kd)))
                drivers.append(('kneem.' + s, 'shin.' + s, 'thigh.' + s, Cm.qaxis([1, 0, 0], Cm.deg(km)), ('mid', km, kd)))
            else:
                drivers.append(('knee.' + s, 'shin.' + s, 'thigh.' + s, Cm.qaxis([1, 0, 0], Cm.deg(kd)), kd))
            d0 = self.piv[BI['forearm.' + s]] - self.piv[BI['upperarm.' + s]]; d0 /= np.linalg.norm(d0)
            hinge = np.cross(d0, [0, 0, 1.0])
            ed, em = cfg.get('elbow_deg', 100), cfg.get('elbow_mid', 45)
            drivers.append(('elbow.' + s, 'forearm.' + s, 'upperarm.' + s, Cm.qaxis(hinge, Cm.deg(ed)), ('full', em, ed)))
            drivers.append(('elbowm.' + s, 'forearm.' + s, 'upperarm.' + s, Cm.qaxis(hinge, Cm.deg(em)), ('mid', em, ed)))
            ua0 = self.piv[BI['forearm.' + s]] - self.piv[BI['upperarm.' + s]]; ua0 /= np.linalg.norm(ua0)
            drivers.append(('raise.' + s, 'upperarm.' + s, 'chest', Cm.arc(ua0, [0, 1.0, 0]), ('raise', ua0)))
            dn = np.array([0.16 if s == 'L' else -0.16, -1, 0.03]); dn /= np.linalg.norm(dn)
            drivers.append(('lower.' + s, 'upperarm.' + s, 'chest', Cm.arc(ua0, dn), ('toward', ua0, dn)))
            drivers.append(('reach.' + s, 'upperarm.' + s, 'chest', Cm.arc(ua0, [0, 0.1, 1.0] / np.linalg.norm([0, 0.1, 1.0])), ('reach', ua0)))
        self.drivers = drivers
        self.corr = {}
        for name, D in self.corrective_shapes(self.V, self.T, self.W).items():
            self.morph[name] = D
        for name, bone, par, q, ref in drivers:
            self.corr['corr_' + name] = (bone, ref if isinstance(ref, tuple) else float(ref))
        hd_, hm_ = float(cfg.get('hip_deg', 95)), float(cfg.get('hip_mid', 45))
        if 'corr_hips2m' in self.morph:   # in-between and full sit shapes
            self.corr['corr_hips2m'] = ('thigh.L', ('bothmid', 'thigh.R', hm_, hd_))
            self.corr['corr_hips2'] = ('thigh.L', ('bothfull', 'thigh.R', hm_, hd_))
        elif 'corr_hips2' in self.morph:
            self.corr['corr_hips2'] = ('thigh.L', ('both', 'thigh.R', hd_))

    def corrective_shapes(self, V, T, W, iters_scale=1.0):
        """Bend shapes for one surface. Each is found by posing the joint, then letting the
        skin round the joint slide back toward its own rest layout (delta-mush style: every
        vertex wants its rest offset from its neighbours, turned with the bone), which undoes
        the pinching of plain skinning without evening out small detail triangles."""
        import scipy.sparse as sp
        cfg = self.spec.get('correctives', {})
        n = len(V)
        i = np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]
        j = np.r_[T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]
        A = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)); A.data[:] = 1
        deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
        rings = cfg.get('rings', 4)

        def falloff(core):
            z = core.astype(float)
            for _ in range(rings):
                z = np.maximum(z, 0.7 * (A @ z) / deg + 0.3 * z)
            return np.clip(z, 0, 1)

        def solve(Vr, mats, z, iters, bulge=0.0):
            P, L = self.skin(Vr, W, mats)
            delta = (A @ Vr) / deg[:, None] - Vr                    # rest offsets from neighbours
            target = np.einsum('nij,nj->ni', L, delta)              # turned with the bones
            if cfg.get('relax', 'uniform') == 'uniform':
                target = target * cfg.get('keep_detail', 0.0)
            Q = P.copy()
            m = z > 0.01
            for _ in range(iters):
                N = Pm.vnormals(Q, T)
                d = (A @ Q) / deg[:, None] - Q - target
                d -= (d * N).sum(1, keepdims=True) * N              # slide in the surface only
                Q[m] += (0.5 * z[m])[:, None] * d[m]
            if bulge:
                # where the bend crushes the skin into the crease, round it outward a
                # little, the way flesh bunches, so the crease isn't a line of slivers
                def varea(X):
                    ar = 0.5 * np.linalg.norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1)
                    return np.bincount(T.ravel(), np.repeat(ar, 3), minlength=n) / 3
                a0 = varea(Vr)
                sq = np.clip(1 - varea(Q) / np.maximum(a0, 1e-12), 0, 1)
                for _ in range(3):
                    sq = 0.5 * sq + 0.5 * (A @ sq) / deg
                Q[m] += (Pm.vnormals(Q, T) * (bulge * np.sqrt(a0) * sq * z)[:, None])[m]
            D = np.zeros_like(Vr)
            D[m] = np.linalg.solve(L[m], (Q[m] - P[m])[..., None])[..., 0]
            return D

        out = {}
        for name, bone, par, q, ref in self.drivers:
            pw = W[:, BI[par]] + (W[:, BI['shoulder.' + bone[-1]]] + W[:, BI['spine']] if par == 'chest' else 0)
            # only the blend band, where the bone and its parent both pull
            core = (W[:, BI[bone]] > 0.03) & (pw > 0.03)
            iters = cfg.get('hip_iters', 60) if name.startswith('hip') else cfg.get('iters', 40)
            iters = cfg.get(name.split('.')[0] + '_iters', iters)   # e.g. raise_iters
            iters = int(iters * iters_scale)
            bulge = cfg.get(name.split('.')[0] + '_bulge', 0.0)
            out['corr_' + name] = solve(V, self.pose_mats({bone: q}), falloff(core), iters, bulge)
        # both legs up together (sitting): the front of the crotch is bent by both hips at
        # once, so it gets one more shape on top of the two single-hip shapes
        hd = {d[0]: d for d in self.drivers}
        if 'hip.L' in hd and 'hip.R' in hd:
            Vb = V + out['corr_hip.L'] + out['corr_hip.R']
            mats = self.pose_mats({hd['hip.L'][1]: hd['hip.L'][3], hd['hip.R'][1]: hd['hip.R'][3]})
            core = ((W[:, BI['thigh.L']] > 0.03) | (W[:, BI['thigh.R']] > 0.03)) & (W[:, BI['hips']] + W[:, BI['spine']] > 0.03)
            out['corr_hips2'] = solve(Vb, mats, falloff(core), cfg.get('hip_iters', 60))
            if cfg.get('hips2_mid') and 'hipm.L' in hd:
                # an in-between sit shape too, so the half-way frames aren't a blend of
                # standing and fully seated
                Vm = V + out['corr_hipm.L'] + out['corr_hipm.R']
                mm = self.pose_mats({hd['hipm.L'][1]: hd['hipm.L'][3], hd['hipm.R'][1]: hd['hipm.R'][3]})
                out['corr_hips2m'] = solve(Vm, mm, falloff(core), cfg.get('hip_iters', 60))
        return out

    def cloth_correctives(self):
        """Clothes get their own bend shapes, worked out on the cloth itself, so a thick
        garment folds as cleanly as the skin under it."""
        cc = self.spec.get('correctives', {})
        own = cc.get('cloth_own', False)
        for name, pt in self.parts.items():
            if pt['role'] != 'cloth':
                continue
            # cloth_own may name garments and the bend shapes to work out on each, as
            # {"bottoms__shorts": ["corr_hips2", "corr_hip."]} (a name, or a prefix ending in a
            # dot); the rest keep the shapes taken from the skin. true works out all of them.
            keep = own.get(name, []) if isinstance(own, dict) else (None if own else [])
            if keep is None or keep:
                # cloth is looser than skin, so it may settle longer into its bent shape
                shapes = self.corrective_shapes(pt['V'], pt['T'], pt['W'], cc.get('cloth_iters_scale', 1.0))
                pt['morph'].update({k: v for k, v in shapes.items() if keep is None or
                                    any(k == x or (x.endswith('.') and k.startswith(x)) for x in keep)})

    def smooth_seam(self, a, b, excl=(), iters=25, spread=3, amin=0.05, bmin=0.02):
        """Soften the weight seam between bone group a and bone group b, so the skin
        bends over the joint smoothly instead of folding into a crease."""
        W = self.W
        g = lambda names: sum(W[:, BI[n]] for n in names)
        zone = (g(a) > amin) & (g(b) > bmin)
        if excl:
            zone &= g(excl) < 0.05
        A = self.adjacency(); deg = np.asarray(A.sum(1)).ravel()
        z = zone.astype(float)
        for _ in range(spread):
            z = np.maximum(z, (A @ z) / deg)
        zone = z > 0.2
        # only the seam's own bones trade weight; every other bone keeps its share
        cols = [BI[n] for n in tuple(a) + tuple(b)]
        S = W[:, cols].sum(1)
        X = W[:, cols].copy()
        for _ in range(iters):
            X[zone] = 0.5 * X[zone] + 0.5 * ((A @ X) / deg[:, None])[zone]
            X[zone] *= (S[zone] / np.maximum(X[zone].sum(1), 1e-9))[:, None]
        Wn = W.copy()
        Wn[:, cols] = X
        self.W = Wn

    def smooth_hip_weights(self, iters=25):
        """Soften the hip, shoulder, elbow and knee seams (sitting, climbing, arms up)."""
        self.smooth_seam(('hips', 'spine'), ('thigh.L', 'thigh.R'), ('shin.L', 'shin.R'), iters)
        sm = self.spec.get('weights', {})
        for s in ('L', 'R'):
            self.smooth_seam(('spine', 'chest', 'shoulder.' + s), ('upperarm.' + s,), ('forearm.' + s,), sm.get('shoulder_iters', 30),
                             sm.get('shoulder_spread', 4))
            self.smooth_seam(('upperarm.' + s,), ('forearm.' + s,), ('hand.' + s,), sm.get('elbow_iters', 15), 2,
                             0.05, 0.05)
            self.smooth_seam(('thigh.' + s,), ('shin.' + s,), ('foot.' + s,), sm.get('knee_iters', 15), 2,
                             0.05, 0.05)
        # the crotch: left and right thigh share the middle, so a running stride shears it gently
        self.smooth_seam(('thigh.L',), ('thigh.R',), ('shin.L', 'shin.R'), sm.get('crotch_iters', 40), 3, 0.05, 0.05)
        self.mirror_weights()

    def mirror_weights(self, tol=0.002):
        """Make left and right weights match, so the middle seam (crotch, spine) has no
        lopsided pull when one leg goes forward and the other back."""
        from scipy.spatial import cKDTree
        V, W = self.V, self.W
        d, m = cKDTree(V).query(V * [-1, 1, 1])
        swap = np.arange(W.shape[1])
        for n, i in BI.items():
            if n.endswith('.L'):
                j = BI[n[:-2] + '.R']
                swap[i], swap[j] = j, i
        Wm = W[m][:, swap]
        ok = d < tol
        Wn = W.copy()
        Wn[ok] = 0.5 * (W[ok] + Wm[ok])
        self.W = Wn / Wn.sum(1, keepdims=True)
        self.mirror_unmatched = int((~ok).sum())

    def relax_body(self, iters=12, lam=0.5):
        """Even out squashed rows of skin (from the leg and hip fit) by sliding vertices
        in the surface only. Face, hands and feet keep their exact layout."""
        W = self.W
        free = (W[:, BI['head']] + W[:, BI['neck']] < 0.02) & (W[:, BI['hand.L']] + W[:, BI['hand.R']] < 0.05)
        A = self.adjacency(); deg = np.asarray(A.sum(1)).ravel()
        V = self.V.copy()
        for _ in range(iters):
            N = Pm.vnormals(V, self.T)
            d = (A @ V) / deg[:, None] - V
            d -= (d * N).sum(1, keepdims=True) * N
            V[free] += lam * d[free]
        # the crotch rows are very uneven in the base mesh (1-2 mm strips beside 12 mm ones):
        # pull each vertex toward the area-weighted centre of its triangles so they even out
        crotch = (W[:, BI['thigh.L']] > 0.03) & (W[:, BI['thigh.R']] > 0.03)
        z = crotch.astype(float)
        for _ in range(2):
            z = np.maximum(z, (A @ z) / deg)
        crotch = z > 0.2
        # the top of the shoulder has long thin strips too, which turn into needles when the
        # arm goes up: even those out the same way
        sr = self.spec.get('weights', {}).get('shoulder_relax', 0)
        if sr:
            sh = (W[:, BI['shoulder.L']] + W[:, BI['shoulder.R']] > 0.05) & (W[:, BI['neck']] + W[:, BI['head']] < 0.05)
            z = sh.astype(float)
            for _ in range(2):
                z = np.maximum(z, (A @ z) / deg)
            crotch |= (z > 0.2) & (W[:, BI['neck']] + W[:, BI['head']] < 0.05)
        T = self.T
        for _ in range(max(self.spec.get('weights', {}).get('crotch_relax', 40), sr)):
            N = Pm.vnormals(V, T)
            c = V[T].mean(1)
            ar = 0.5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
            acc = np.zeros_like(V); wsum = np.zeros(len(V))
            for k in range(3):
                np.add.at(acc, T[:, k], c * ar[:, None]); np.add.at(wsum, T[:, k], ar)
            d = acc / np.maximum(wsum, 1e-12)[:, None] - V
            d -= (d * N).sum(1, keepdims=True) * N
            V[crotch] += 0.5 * d[crotch]
        self.V = V
        self.Vall[self.vb] = V
        self.N = Pm.vnormals(self.V, self.T)

    def _eye_project(self, V, clear):
        out = V.copy()
        for c, r in self.eyes.values():
            D = out - c; d = np.linalg.norm(D, axis=1)
            u = D / np.maximum(d, 1e-12)[:, None]
            front = u[:, 2] > 0.0
            inside = front & (d < r + clear)
            out[inside] = c + u[inside] * (r + clear)
        return out

    def clear_eyes(self, clear=0.0004):
        """Lids never cut into the eyeballs: at rest, fully closed, and half way
        (a hidden arc shape keeps the lid on the eyeball's curve mid-blink)."""
        A = self.adjacency(); deg = np.asarray(A.sum(1)).ravel()

        def fix(V):
            P = self._eye_project(V, clear)
            D = P - V
            # spread the push a little so the lid keeps a smooth shape
            for _ in range(4):
                D = 0.5 * D + 0.5 * (A @ D) / deg[:, None]
            return self._eye_project(V + D, clear)
        V0 = fix(self.V)
        dv = V0 - self.V
        self.V = V0; self.Vall[self.vb] = V0
        for side in ('Left', 'Right'):
            k = 'eyeBlink' + side
            D = self.morph[k]
            full = fix(self.V + D)
            self.morph[k] = full - self.V
            half = fix(self.V + 0.5 * self.morph[k])
            self.morph[k + 'Arc'] = half - (self.V + 0.5 * self.morph[k])
        self.N = Pm.vnormals(self.V, self.T)
        self.eye_push = float(np.linalg.norm(dv, axis=1).max())

    def seal_lips(self, overlap=0.00015, reach=0.0025):
        """Close the hairline slit between the lips at rest, so nothing inside the
        mouth can be seen until the jaw opens. Each lip moves half way across."""
        tv = np.r_[self.Vall[self.base.group_verts('helper-upper-teeth')],
                   self.Vall[self.base.group_verts('helper-lower-teeth')]]
        lo, hi = tv.min(0), tv.max(0)
        V = self.V; N = Pm.vnormals(V, self.T)
        zone = (np.abs(V[:, 0]) < hi[0] * 1.3) & (V[:, 1] > lo[1] - 0.006) & (V[:, 1] < hi[1] + 0.006) \
            & (V[:, 2] > hi[2] - 0.004)
        a = V[self.T[:, 0]]; e1 = V[self.T[:, 1]] - a; e2 = V[self.T[:, 2]] - a
        FN = Pm.vnormals(V, self.T)  # vertex normals; face normals below
        fnr = np.cross(e1, e2); fnr /= np.maximum(np.linalg.norm(fnr, axis=1, keepdims=True), 1e-20)
        D = np.zeros_like(V)
        for i in np.where(zone & (np.abs(N[:, 1]) > 0.3))[0]:
            d = np.array([0, -1.0 if N[i, 1] < 0 else 1.0, 0])
            h = np.cross(d, e2); det = (e1 * h).sum(1)
            ok = np.abs(det) > 1e-16
            inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            sv = V[i] - a; u = (sv * h).sum(1) * inv
            q = np.cross(sv, e1); v = (q @ d) * inv; t = (q * e2).sum(1) * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-7) & (t < reach) & ((fnr @ d) < -0.3)
            if hit.any():
                D[i] = d * (t[hit].min() / 2 + overlap)
        moved = np.linalg.norm(D, axis=1) > 0
        A = self.adjacency(); deg = np.asarray(A.sum(1)).ravel()
        Ds = D.copy()
        for _ in range(2):   # carry the neighbours along so the lip keeps its shape
            Ds = np.where(moved[:, None], D, 0.5 * (A @ Ds) / deg[:, None])
        Ds[~zone] = 0
        self.V = V + Ds; self.Vall[self.vb] = self.V
        self.N = Pm.vnormals(self.V, self.T)
        self.lip_seal = dict(verts=int(moved.sum()), max_gap=float(2 * np.linalg.norm(D, axis=1).max()))

    def push_under_clothes(self, ramp=0.02):
        """Sink the skin under each garment so no move can bring it through the cloth."""
        if not getattr(self, 'covered', None):
            return
        from scipy.sparse.csgraph import dijkstra
        import scipy.sparse as sp
        T = self.T; V = self.parts['body']['V'].copy()
        e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]
        w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
        G = sp.csr_matrix((w, (e[:, 0], e[:, 1])), shape=(len(V), len(V)))
        push = np.zeros(len(V))
        for name, (mask, depth) in self.covered.items():
            edge = mask & ~(np.asarray((sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=G.shape)
                                        @ (~mask).astype(float))).ravel() == 0)
            src = np.where(edge)[0]
            if not len(src):
                continue
            deep, ramp2 = self.spec.get('deep_push', (0.0, 0.04))
            dist = dijkstra(G, directed=False, indices=src, min_only=True, limit=(ramp + ramp2) * 1.5)
            dist = np.nan_to_num(dist, posinf=ramp + ramp2)
            t = np.clip(dist / ramp, 0, 1)
            amt = depth * t * t * (3 - 2 * t)
            # well inside the garment, where no edge can ever show it, the skin sinks further so
            # deep folds (sitting, climbing) can't push it through the fabric
            t2 = np.clip((dist - ramp) / ramp2, 0, 1)
            amt = amt + deep * t2 * t2 * (3 - 2 * t2)
            # right at the garment's edge the skin still sits a little under the cloth, so an
            # evened-out edge (rim_smooth) never shows skin pushing past it
            amt = np.maximum(amt, self.spec.get('rim_push', 0.0))
            push = np.maximum(push, np.where(mask, amt, 0))
        # sink along softened normals (raw ones point every way on a small bump such as a
        # nipple and fold it through itself), then even out any fold that is still left
        N = smooth_field(Pm.vnormals(V, T), T, 10)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        V = V - N * push[:, None]
        self.parts['body']['V'] = Pm.untangle(V, T, push > 0)
        self.skin_push = float(push.max())


def smooth_field(f, T, iters):
    if iters <= 0:
        return f
    import scipy.sparse as sp
    n = len(f)
    i = np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]
    j = np.r_[T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]
    A = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n))
    A.data[:] = 1
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    if np.ndim(f) == 2:
        deg = deg[:, None]
    for _ in range(iters):
        f = 0.5 * f + 0.5 * (A @ f) / deg
    return f


# ---------------------------------------------------------------- export
MATS = {'skin': dict(rough=0.55), 'eye': dict(rough=0.12), 'teeth': dict(rough=0.3), 'tongue': dict(rough=0.4),
        'brow': dict(rough=0.8), 'hair': dict(rough=0.7), 'tank': dict(rough=0.85), 'shorts': dict(rough=0.8)}


def export(ch, path, clip_fps=30):
    g = glbio.GLB()
    cols = ch.spec['colors']
    matcol = {'skin': [1, 1, 1], 'eye': [1, 1, 1], 'teeth': cols['teeth'], 'tongue': cols['tongue'],
              'brow': cols['brows'], 'hair': cols['hair'], 'tank': cols['tank'], 'shorts': cols['shorts']}
    mid = {}
    eye_tex = g.image(Pm.eye_texture(iris=tuple(cols['iris']), iris_r=ch.spec.get('iris_r', 0.62), pupil_r=ch.spec.get('pupil_r', 0.27)))
    for m, kw in MATS.items():
        mid[m] = g.material(m, tuple(matcol[m]) + (1.0,), kw['rough'], tex=eye_tex if m == 'eye' else None)
    # skeleton nodes
    piv = ch.piv
    bones = Bm.BONES
    node_of = {}
    for i, bname in enumerate(bones):
        par = Bm.PARENT[bname]
        tr = piv[i] - (piv[BI[par]] if par else 0)
        g.g['nodes'].append({'name': bname, 'translation': [float(x) for x in tr], 'children': []})
        node_of[bname] = len(g.g['nodes']) - 1
    for bname in bones:
        par = Bm.PARENT[bname]
        if par:
            g.g['nodes'][node_of[par]]['children'].append(node_of[bname])
    for n in g.g['nodes']:
        if not n['children']:
            del n['children']
    root = node_of['hips']
    ibm = np.stack([np.eye(4) for _ in bones]).astype(np.float32)
    for i in range(len(bones)):
        ibm[i, 3, :3] = -piv[i]          # column-major translation
    skin = {'joints': [node_of[b] for b in bones], 'skeleton': root,
            'inverseBindMatrices': g.acc(ibm.reshape(-1, 16))}
    g.g['skins'] = [skin]
    morph_names = list(ch.morph.keys())
    mesh_nodes = []
    for name, pt in ch.parts.items():
        V = pt['V'].astype(np.float32); T = pt['T'].astype(np.uint32)
        N = Pm.vnormals(pt['V'], pt['T']).astype(np.float32)
        Wt = pt['W']
        top = np.argsort(-Wt, 1)[:, :4]
        ww = np.take_along_axis(Wt, top, 1); ww /= ww.sum(1, keepdims=True)
        attrs = {'POSITION': g.acc(V, 34962, True), 'NORMAL': g.acc(N, 34962),
                 'JOINTS_0': g.acc(top.astype(np.uint8), 34962), 'WEIGHTS_0': g.acc(ww.astype(np.float32), 34962)}
        if pt['color'] is not None:
            attrs['COLOR_0'] = g.acc(np.asarray(pt['color'], np.float32), 34962)
        if pt['uv'] is not None:
            attrs['TEXCOORD_0'] = g.acc(np.asarray(pt['uv'], np.float32), 34962)
        prim = {'attributes': attrs, 'indices': g.acc(T.ravel(), 34963), 'material': mid[pt['mat']]}
        mesh = {'name': name, 'primitives': [prim]}
        if pt['morph']:
            prim['targets'] = [{'POSITION': g.acc(np.asarray(pt['morph'].get(k, np.zeros_like(V)), np.float32), None, True)}
                               for k in morph_names]
            mesh['weights'] = [0.0] * len(morph_names)
            mesh['extras'] = {'targetNames': morph_names}
        g.g['meshes'].append(mesh)
        g.g['nodes'].append({'name': name, 'mesh': len(g.g['meshes']) - 1, 'skin': 0,
                             'extras': {'mf_role': pt['role'], **pt['extra']}})
        mesh_nodes.append(len(g.g['nodes']) - 1)
    g.g['scenes'][0]['nodes'] = [root] + mesh_nodes
    # animations
    rig = Cm.Rig(bones, piv, Bm.PARENT)
    g.g['animations'] = []
    for cname, dur in Cm.CLIPS.items():
        n = int(round(dur * clip_fps)) + 1
        ts = np.linspace(0, dur, n).astype(np.float32)
        rot = {b: [] for b in bones}; off = []; mw = {k: [] for k in morph_names}
        for t in ts:
            r, o, m = Cm.pose_frame(rig, cname, float(t))
            for b in bones:
                rot[b].append(r.get(b, np.array([0, 0, 0, 1.0])))
            off.append(piv[BI['hips']] + o)
            for k in morph_names:
                if k.startswith('corr_'):   # corrective: on with the bend of its bone
                    bone, ref = ch.corr[k]
                    q = r.get(bone, np.array([0, 0, 0, 1.0]))
                    ang = np.degrees(2 * np.arccos(min(1.0, abs(float(q[3])))))
                    if isinstance(ref, tuple) and ref[0] in ('mid', 'full'):   # in-between and full bend shapes
                        a1, a2 = ref[1], ref[2]
                        if ref[0] == 'mid':
                            w = ang / a1 if ang <= a1 else (a2 - ang) / (a2 - a1)
                        else:
                            w = (ang - a1) / (a2 - a1)
                        mw[k].append(float(np.clip(w, 0, 1)))
                    elif isinstance(ref, tuple) and ref[0] == 'toward':   # arm lowered toward the side
                        d0g = float(np.dot(ref[1], ref[2]))
                        dg = float(np.dot(Cm.qrot(q, ref[1]), ref[2]))
                        mw[k].append(float(np.clip((dg - d0g) / (1 - d0g), 0, 1)))
                    elif isinstance(ref, tuple) and ref[0] in ('bothmid', 'bothfull'):   # both hips, mid / full
                        a1, a2 = ref[2], ref[3]
                        ws, angs = [], []
                        for bb in (bone, ref[1]):
                            qq = r.get(bb, np.array([0, 0, 0, 1.0]))
                            aa = np.degrees(2 * np.arccos(min(1.0, abs(float(qq[3])))))
                            angs.append(aa)
                            if ref[0] == 'bothmid':
                                ws.append(aa / a1 if aa <= a1 else (a2 - aa) / (a2 - a1))
                            else:
                                ws.append((aa - a1) / (a2 - a1))
                        cc = ch.spec.get('correctives', {})
                        pw_ = cc.get('hips2m_pow' if ref[0] == 'bothmid' else 'hips2_pow', 1.0)
                        # the sit shapes are made with both legs bent alike, so they fade out
                        # when the legs are far apart (climbing, a big step)
                        sym = cc.get('hips2_sym', 0)
                        fade = float(np.clip(1 - abs(angs[0] - angs[1]) / sym, 0, 1)) if sym else 1.0
                        mw[k].append(float(np.clip(min(ws), 0, 1)) ** pw_ * fade)
                    elif isinstance(ref, tuple) and ref[0] == 'both':   # both hips bent: the smaller bend
                        ws = []
                        for bb in (bone, ref[1]):
                            qq = r.get(bb, np.array([0, 0, 0, 1.0]))
                            ws.append(np.clip(np.degrees(2 * np.arccos(min(1.0, abs(float(qq[3]))))) / ref[2], 0, 1))
                        # the shape is made at the full sit, so it may come in later than the bend
                        mw[k].append(float(min(ws)) ** ch.spec.get('correctives', {}).get('hips2_pow', 1.0))
                    elif isinstance(ref, tuple):   # arm raise / reach: on as the upper arm points up / forward
                        dy = Cm.qrot(q, ref[1])[1 if ref[0] == 'raise' else 2]
                        mw[k].append(float(np.clip((dy - 0.2) / 0.8, 0, 1)))
                    else:
                        ang = np.degrees(2 * np.arccos(min(1.0, abs(float(q[3])))))
                        mw[k].append(float(np.clip(ang / ref, 0, 1)))
                elif k.endswith('Arc'):   # hidden in-between shape: full at half blink
                    w = m.get(k[:-3], 0.0)
                    mw[k].append(4.0 * w * (1.0 - w))
                else:
                    mw[k].append(m.get(k, 0.0))
        tin = g.acc(ts, None, True)
        samplers, chans = [], []
        for b in bones:
            q = np.array(rot[b], np.float32)
            # keep quaternion signs continuous
            for i in range(1, len(q)):
                if np.dot(q[i], q[i - 1]) < 0:
                    q[i] = -q[i]
            samplers.append({'input': tin, 'output': g.acc(q), 'interpolation': 'LINEAR'})
            chans.append({'sampler': len(samplers) - 1, 'target': {'node': node_of[b], 'path': 'rotation'}})
        samplers.append({'input': tin, 'output': g.acc(np.array(off, np.float32)), 'interpolation': 'LINEAR'})
        chans.append({'sampler': len(samplers) - 1, 'target': {'node': node_of['hips'], 'path': 'translation'}})
        mwa = np.array([[mw[k][i] for k in morph_names] for i in range(n)], np.float32).ravel()
        out = g.acc(mwa)
        samplers.append({'input': tin, 'output': out, 'interpolation': 'LINEAR'})
        for ni, (name, pt) in zip(mesh_nodes, ch.parts.items()):
            if pt['morph']:
                chans.append({'sampler': len(samplers) - 1, 'target': {'node': ni, 'path': 'weights'}})
        g.g['animations'].append({'name': cname, 'samplers': samplers, 'channels': chans})
    g.g['asset']['extras'] = {'mf_template': {'version': 1, 'skeleton': bones, 'morphs': morph_names,
                                               'character': ch.spec.get('id'),
                                               'base_mesh': 'MakeHuman hm08 base mesh (CC0, Sept 2020)'}}
    g.save(path)


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    ch = Character(spec).build()
    export(ch, sys.argv[2])
    tri = sum(len(p['T']) for p in ch.parts.values())
    print(json.dumps({'out': sys.argv[2], 'parts': {k: len(v['T']) for k, v in ch.parts.items()}, 'triangles': tri}))
