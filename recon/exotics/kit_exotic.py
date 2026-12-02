# ------------------------------------------------------------------ Exotic kit: every opening, lamp, vent, wing and wheel is data
# in the car's spec (recon/exotics/cars.py), so one builder makes all the Corvette / Ferrari look-alikes and the concept cars.
# Quads are given for the RIGHT side (+x) as [p00, p10, p11, p01] in (x, z) for the front and rear faces, (y, z) for the sides
# and (x, y) for the top; the left side is mirrored. This file is exec'd inside exotic_g1.py (it shares that script's globals).

def quad_map(c, plane):
    c = np.asarray(c, float)
    def f(u, v):
        q = (1 - u) * (1 - v) * c[0] + u * (1 - v) * c[1] + u * v * c[2] + (1 - u) * v * c[3]
        return plane(q[0], q[1])
    return f


def quad_recess(name, lip, c, plane, d, depth, fd, out, nu=14, nv=8, lipw=0.005, min_dot=0.12, along=None):
    f = quad_map(c, plane)
    return recess(name, lip, f, np.linspace(0, 1, max(4, int(nu * Q) + 4)), np.linspace(0, 1, max(4, int(nv * Q) + 4)), d, depth, fd, out,
                  min_dot=min_dot, lip=lipw, along=along)


def led_oval_lamp(rx, rz, q=1.0):
    """modern LED headlamp (local x across, y out, z up): dark bucket, thin dark bezel, clear domed cover flush with the skin,
    a thin LED ring near the rim, and a rounded-rect projector in the middle (chrome surround, lit outline, dark lens) with small
    light modules above and below"""
    seg = 40 if q >= 0.8 else 18; P = {}; lo_ = q < 0.8
    def ov(VF):                                     # unit lathe -> oval
        V = np.asarray(VF[0], float).copy(); V[:, 0] *= rx; V[:, 2] *= rz; return V, VF[1]
    LK.add_to(P, 'lamp_head_bucket', ov(lathe([(0.0, -0.046), (0.55, -0.045), (0.90, -0.032), (0.99, -0.012), (1.0, -0.002)], seg, 'y')))
    ring_prof = [(0.80 + 0.020 * math.cos(a), -0.016 + 0.004 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 6 if lo_ else 9)]
    V, F = lathe(ring_prof, seg, 'y'); V = np.asarray(V, float); V[:, 0] *= rx; V[:, 2] *= rz
    LK.add_to(P, 'lamp_head_bulb', (V, F))
    pw, ph, pr = rx * 0.78, rz * 0.62, min(rx, rz) * 0.18      # projector, wider than tall, soft-cornered
    LK.add_to(P, 'lamp_head_reflector', LK.frame_ring(pw, ph, pr, [(0.000, -0.040), (0.010, -0.022), (0.004, -0.019)] if lo_ else [(0.000, -0.040), (0.010, -0.034), (0.010, -0.022), (0.004, -0.019)], 3 if lo_ else 6))
    LK.add_to(P, 'lamp_head_bulb', LK.frame_ring(pw, ph, pr, [(0.000, -0.019), (0.004, -0.019), (0.004, -0.016), (0.000, -0.016)], 3 if lo_ else 6))
    LK.add_to(P, 'lamp_head_proj', LK.lens_grid(pw - 0.002, ph - 0.002, pr, -0.024, 5 if lo_ else 7, 4 if lo_ else 5, dome=0.008))
    LK.add_to(P, 'lamp_head_proj', LK.ball(min(pw, ph) * 0.28, (0, -0.030, 0), 10 if lo_ else 16, 4 if lo_ else 6))
    for zc in (rz * 0.50, -rz * 0.50):           # small LED modules above and below the projector
        LK.add_to(P, 'lamp_head_reflector', LK.bowl(rx * 0.52, rz * 0.18, rz * 0.05, -0.020, 0.012, nc=3 if lo_ else 6, n=3 if lo_ else 6))
        V, F = P['lamp_head_reflector'][-1]; V = np.asarray(V, float).copy(); V[:, 2] += zc; P['lamp_head_reflector'][-1] = (V, F)
    for sx in (1, -1):                            # thin vertical LED bars either side of the projector
        LK.add_to(P, 'lamp_head_bulb', LK.box((sx * rx * 0.58, -0.022, 0), (0.006, 0.004, rz * 0.42)))
    return P


def strip_on(f, pts_uv, d, off, r, out, key):
    path = []
    for u, v in pts_uv:
        p, n = hit(f(u, v), d)
        if p is None or float(np.dot(n, -np.asarray(d, float))) < 0.15: continue     # only on the face the ray looks at, never down the fender
        if path and np.linalg.norm(p - path[-1]) > 0.25: continue
        path.append(p + n * off)
    if len(path) >= 2: out.setdefault(key, []).append(tube(np.array(path), r, 6))


def mq(c, s):
    """mirror a right-side quad to side s (keeps the winding the recess expects)"""
    if s > 0: return [tuple(p) for p in c]
    m = [(-p[0], p[1]) for p in c]
    return [m[1], m[0], m[3], m[2]]


def mq_side(c, s):
    return [tuple(p) for p in c]


def slats(f, d, n, back, r=0.005, diag=0.0, horiz=False, key=None, out=None, lo=0.06, hi=0.94):
    bars = []
    for k in np.linspace(lo, hi, n):
        if horiz: a_, _ = hit(f(0.03, k), d); b_, _ = hit(f(0.97, k), d)
        else: a_, _ = hit(f(k, 0.05), d); b_, _ = hit(f(k - diag, 0.95), d)
        if a_ is not None and b_ is not None:
            bk = np.asarray(d, float) * back
            bars.append(tube(np.array([a_ + bk, b_ + bk]), r, 4))
    return bars


def x_front():
    out = {}; F_ = S['front']
    FRONT = lambda a, b: (a, 6.0, b)
    d = (0, -1, 0); fd = np.array([0, 1.0, 0])
    for L in F_.get('lamps', []):
        for s in (1, -1):
            c = mq(L['q'], s)
            CUTTERS.append(quad_recess('lamp_head_reflector', 'lamp_head_bezel', c, FRONT, d, L.get('depth', 0.045), fd, out,
                                       nu=L.get('nu', 16), nv=L.get('nv', 6), lipw=0.004))
            f = quad_map(c, FRONT)
            out.setdefault('lamp_head', []).append(masked_patch(f, np.linspace(0, 1, int(L.get('nu', 16) * Q) + 4),
                                                                np.linspace(0, 1, int(L.get('nv', 6) * Q) + 4), d, -0.004, fd, 0.12))
            for st in L.get('strips', []):
                pts = st if s > 0 else [(1 - u, v) for u, v in st]
                strip_on(f, pts, d, -0.022, L.get('strip_r', 0.006), out, 'lamp_head_bulb')
            for (u, v, R) in L.get('projectors', []):          # round projector lenses in the lamp floor
                uu = u if s > 0 else 1 - u
                p, n = hit(f(uu, v), d)
                if p is not None:
                    V_, F2 = lathe([(0.0, -0.004), (R * 0.8, -0.003), (R, 0.0), (R, -0.02), (0.0, -0.02)], 20, 'y')
                    out.setdefault('lamp_head_reflector', []).append((V_ * [1, -1, 1] + p + n * -0.012, F2))
                    V_, F2 = lathe([(0.0, -0.001), (R * 0.45, -0.002), (R * 0.5, -0.006), (0.0, -0.006)], 16, 'y')
                    out.setdefault('lamp_head_bulb', []).append((V_ * [1, -1, 1] + p + n * -0.012, F2))
    for I in F_.get('intakes', []):
        for s in (1, -1):
            c = mq(I['q'], s)
            nm = I.get('name', 'grille_side')
            lipn = {'grille_side': 'grille_surround_side', 'grille': 'grille_surround'}.get(nm, 'intake_lips')
            CUTTERS.append(quad_recess(nm, lipn,
                                       c, FRONT, d, I.get('depth', 0.09), fd, out, nu=I.get('nu', 18), nv=I.get('nv', 10), lipw=0.006,
                                       along=d if I.get('straight') else None))
            f = quad_map(c, FRONT); bars = []
            if I.get('slats'): bars += slats(f, d, I['slats'], 0.06, diag=I.get('diag', 0.0))
            if I.get('hbars'): bars += slats(f, d, I['hbars'], 0.05, r=0.006, horiz=True)
            if I.get('fin'):
                a_, _ = hit(f(0.5, 0.03), d); b_, _ = hit(f(0.5, 0.97), d)
                if a_ is not None and b_ is not None:
                    m_ = (a_ + b_) / 2
                    bars.append(rbox((m_[0], m_[1] - 0.035, m_[2]), (0.012, 0.07, abs(b_[2] - a_[2]) - 0.01), 0.003, 2))
            if bars: out.setdefault('grille_bars_side' if nm == 'grille_side' else 'grille_bars', []).append(merge(*bars))
    for C in F_.get('centre', []):
        c = [tuple(p) for p in C['q']]
        CUTTERS.append(quad_recess('grille', 'grille_surround', c, FRONT, d, C.get('depth', 0.085), fd, out, nu=24, nv=8, lipw=0.006))
        fc = quad_map(c, FRONT); bars = []
        hb, vb = C.get('hbars'), C.get('vbars')
        if not vb: vb = max(6, int(14 * abs(c[1][0] - c[0][0])))     # egg-crate mesh so the opening reads as a grille, not a flat panel
        if hb: bars += slats(fc, d, hb, 0.045, r=0.006, horiz=True, lo=0.2, hi=0.8)
        bars += slats(fc, d, vb, 0.045, r=0.004)
        if bars: out.setdefault('grille_bars', []).append(merge(*bars))
    for HO in F_.get('head_ovals', []):                  # 911-style upright oval headlamps on the fender noses, four-point light inside
        for s in (1, -1):
            cx, cz, rx, rz = s * HO['x'], HO['z'], HO['rx'], HO['rz']
            def fo(u, v, cx=cx, cz=cz, rx=rx, rz=rz):
                du, dv = (u - cx) / rx, (v - cz) / rz; k_ = math.hypot(du, dv)
                if k_ > 1: u, v = cx + (u - cx) / k_, cz + (v - cz) / k_
                return (u, 6.0, v)
            led = HO.get('style') == 'led992'; kq = 9 if led else 12
            us = np.linspace(cx - rx, cx + rx, int(kq * Q) + 7); vs = np.linspace(cz - rz, cz + rz, int(kq * 10 / 12 * Q) + 7)
            if s < 0: us = us[::-1]
            CUTTERS.append(recess('lamp_head_pocket', 'lamp_head_bezel', fo, us, vs, d, 0.05, fd, out, min_dot=0.05, shape='oval',
                                  lip=0.0065 if led else 0.0045))
            p, n = hit((cx, 6.0, cz), d)
            if p is None: continue
            if led:                                   # lamp fills the opening: the pocket is cut along the car, the lamp sits on the sloped
                sink = HO.get('sink', 0.010)              # fender, so every lamp point is laid onto the skin along the same rays
                for k, vfs in led_oval_lamp(rx * 0.97, rz * 0.97, Q).items():
                    for V, F in vfs:
                        V = np.asarray(V, float); W = np.empty_like(V)
                        for i_, (x_, y_, z_) in enumerate(V):
                            u_, v_ = cx + (x_ if s > 0 else -x_), cz + z_
                            q_, _ = hit((u_, 6.0, v_), d)
                            if q_ is None: q_ = p + (u_ - cx) * np.array([1.0, 0, 0]) + (v_ - cz) * np.array([0, 0, 1.0])
                            W[i_] = q_ + n * (y_ - sink)
                        if s < 0: F = [tuple(f_[::-1]) for f_ in F]
                        out.setdefault(k, []).append((W, F))
                out.setdefault('lamp_head_cover', []).append(masked_patch(fo, us, vs, d, 0.0025, fd, 0.05))   # clear cover, flush
                continue
            kit_at(LK.round_lamp(rx * 0.92, depth=0.05, q=Q), p, n, out, sink=0.024,
                   rename={'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
                           'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'})
            e1 = np.array([1.0, 0, 0]) - n * n[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
            r0 = HO.get('drl', 0.05)
            for a in (0.25, 0.75, 1.25, 1.75):
                t = np.cos(a * math.pi) * e1 + np.sin(a * math.pi) * e2
                c0 = p - n * 0.014 + t * r0 * 0.55; c1 = p - n * 0.014 + t * r0
                out.setdefault('lamp_head_bulb', []).append(tube(np.array([c0, c1]), 0.0055, 6))
    for (x, z, R) in F_.get('round_lamps', []):          # small round lamps (fog / park) in their own pockets
        for s in (1, -1): lamp_pocket(s * x, z, R, False, 'turn', out, lens_name='lamp_turn')
    for V in F_.get('hood_vents', []):
        for s in ((1, -1) if V.get('mirror', True) else (1,)):
            c = mq(V['q'], s)
            CUTTERS.append(quad_recess('intakes', 'intake_lips', c, lambda a, b: (a, b, 3.0), (0, 0, -1), V.get('depth', 0.035),
                                       np.array([0, 0, 1.0]), out, nu=10, nv=6, lipw=0.003, min_dot=0.2))
            if V.get('slats'):
                f = quad_map(c, lambda a, b: (a, b, 3.0))
                out.setdefault('intake_fins', []).append(merge(*slats(f, (0, 0, -1), V['slats'], 0.012, r=0.004, horiz=True)))
    sp = F_.get('splitter')
    if sp:
        zr = sp.get('z', 0.14); zb_ = sp.get('zb', 0.098); xs_ = np.linspace(-sp['w'] / 2, sp['w'] / 2, int(40 * Q) + 9)
        fr = []
        for x in xs_:
            q_, _ = hit((x, 6.0, zr), d)
            fr.append(None if q_ is None else q_[1])
        rows = [(x, yf) for x, yf in zip(xs_, fr) if yf is not None]
        if rows:                                  # only rows that hit the nose face: a miss that lands far back made a plate under the whole front
            ym = max(r_[1] for r_ in rows); rows = [r_ for r_ in rows if r_[1] > ym - sp.get('keep', 0.12)]
        if len(rows) > 3:
            G1 = np.array([[(x, yf + sp.get('lip', 0.02), zb_), (x, yf - 0.16, zb_)] for x, yf in rows]).transpose(1, 0, 2)
            n_ = np.zeros_like(G1); n_[..., 2] = 1.0
            out.setdefault('splitter', []).append(patch(G1, 0.016, n_))
    return out


def x_side():
    out = {}
    for s in (1, -1):
        SIDE = lambda a, b, s=s: (3.0 * s, a, b)
        for SC_ in S.get('side', {}).get('scoops', []):
            cs = mq_side(SC_['q'], s)
            CUTTERS.append(quad_recess('intakes', 'intake_lips', cs, SIDE, (-s, 0, 0), SC_.get('depth', 0.10), np.array([s, 0, 0.0]), out,
                                       nu=16, nv=10, lipw=0.005, min_dot=SC_.get('min_dot', 0.15)))
            f = quad_map(cs, SIDE); fins = []
            for u in np.linspace(0.2, 0.8, SC_.get('fins', 0)) if SC_.get('fins') else []:
                a_, _ = hit(f(u, 0.05), (-s, 0, 0)); b_, _ = hit(f(u - SC_.get('lean', 0.08), 0.95), (-s, 0, 0))
                if a_ is not None and b_ is not None:
                    fins.append(tube(np.array([a_ - [s * 0.03, 0, 0], b_ - [s * 0.03, 0, 0]]), SC_.get('fin_r', 0.010), 4))
            if fins: out.setdefault('intake_fins', []).append(merge(*fins))
        if S.get('side', {}).get('skirt', True):
            y0 = S['wheel_front'][1] - S['arch_front'] - 0.02; y1 = S['wheel_rear'][1] + S['arch_rear'] + 0.02
            zs = S.get('side', {}).get('skirt_z', (0.15, 0.18, 0.21))
            Gr = []
            for y in np.linspace(y0, y1, int(30 * Q) + 6):
                row = []
                for z in zs:
                    p, n = hit((3.0 * s, y, z), (-s, 0, 0))
                    if p is None or abs(n[0]) < 0.5: row = None; break        # only where the sill faces sideways: no slab
                    row.append(p + n * 0.003)
                if row: Gr.append(row)
            if len(Gr) < 4: continue
            Gr = np.array(Gr); n_ = np.zeros_like(Gr); n_[..., 0] = s
            V, F = patch(Gr, 0.008, n_)
            if s < 0: F = [tuple(reversed(f_)) for f_ in F]
            out.setdefault('side_skirt', []).append((V, F))
    return out


def x_rear():
    out = {}; R_ = S['rear']
    REAR = lambda a, b: (a, -6.0, b)
    d = (0, 1, 0); fd = np.array([0, -1.0, 0])
    for L in R_.get('lamps', []):
        for s in ((1, -1) if L.get('mirror', True) else (1,)):     # mirror=False: one piece across the car (q spans both sides)
            c = [(s * p[0], p[1]) for p in L['q']]          # rays look forward from behind: swap the winding on +x
            if s > 0: c = [c[1], c[0], c[3], c[2]]
            CUTTERS.append(quad_recess('lamp_tail_reflector', L.get('bezel', 'lamp_tail_bezel'), c, REAR, d, L.get('depth', 0.032), fd, out,
                                       nu=L.get('nu', 16), nv=L.get('nv', 5), lipw=0.004))
            f = quad_map(c, REAR)
            out.setdefault('lamp_tail', []).append(masked_patch(f, np.linspace(0, 1, int(L.get('nu', 16) * Q) + 4),
                                                                np.linspace(0, 1, int(L.get('nv', 5) * Q) + 4), d, -0.003, fd, 0.30))
            for st in L.get('strips', [[(0.04, 0.5), (0.96, 0.5)]]):
                strip_on(f, st, d, L.get('strip_off', -0.016), L.get('strip_w', 0.006), out, 'lamp_tail_bulb')
    for (x, z, R) in R_.get('round_lamps', []):
        for s in (1, -1): lamp_pocket(s * x, z, R, True, 'tail', out, lens_name='lamp_tail')
    for G_ in ([R_['grille']] if R_.get('grille') else []) + R_.get('corner_vents', []):
        for s in ((1, -1) if G_.get('mirror') else (1,)):
            cg = [(s * p[0], p[1]) for p in G_['q']]
            if s < 0: cg = [cg[1], cg[0], cg[3], cg[2]]
            CUTTERS.append(quad_recess('tail_grille', 'tail_grille_surround', cg, REAR, d, G_.get('depth', 0.10), fd, out, nu=30, nv=10, lipw=0.006))
            fg = quad_map(cg, REAR)
            if G_.get('bars', 7):
                out.setdefault('tail_grille_bars', []).append(merge(*slats(fg, d, G_.get('bars', 7), 0.07, r=0.004, horiz=True, lo=0.1, hi=0.9)))
            if G_.get('vbars'):
                out.setdefault('tail_grille_bars', []).append(merge(*slats(fg, d, G_['vbars'], 0.07, r=0.004, horiz=False, lo=0.08, hi=0.92)))
    ex = []; yT = S['tail']
    for E in R_.get('exhausts', []):
        x, z, r = E['x'], E['z'], E['r']
        q_, _ = hit((x, -6.0, z), (0, 1, 0))
        yS = q_[1] if q_ is not None else yT + E.get('dy', 0.13)
        dy = (yS - 0.02) - yT + 0.16                      # the tip stands 2 cm proud of the body, the rest is inside
        for s in ((1, -1) if E.get('mirror', True) and x != 0 else (1,)):
            if E.get('shape', 'round') == 'round':
                V, F = lathe([(0.0, 0.0), (r, 0.0), (r, 0.16), (r - 0.005, 0.165), (r - 0.010, 0.16), (r - 0.010, 0.01), (0.0, 0.01)], 24)
                ex.append((xf(V, rotm('Z', math.pi), (s * x, yT + dy, z)), F))
            else:
                w, h = E['w'], E['h']
                ex.append(rbox((s * x, yS + 0.05, z), (w, 0.14, h), 0.012, 3))
    if ex: out['exhaust'] = [merge(*ex)]
    D_ = R_.get('diffuser')
    if D_:
        Dw = D_['w'] * (1.0 if D_.get('big') else 0.82)   # a modest diffuser unless the car has a race one (STO)
        fh = D_.get('fin_h', 0.07); fl = D_.get('fin_l', 0.22)
        fins = [rbox((0, yT + 0.24, D_.get('z', 0.13)), (Dw, 0.30, 0.014), 0.005, 2)]          # tucked under the tail, nothing behind it
        for x in np.linspace(-Dw / 2 + 0.12, Dw / 2 - 0.12, D_.get('fins', 6)):
            if abs(x) < D_.get('gap', 0.25): continue
            fins.append(rbox((x, yT + 0.24 - fl / 2 + 0.11, D_.get('z', 0.13) + (-fh / 2 if D_.get('fins_down') else fh / 2)), (0.010, fl, fh), 0.003, 2))
        out['diffuser'] = [merge(*fins)]
    LV = R_.get('louvres')
    if LV:
        lv = []
        for y in np.linspace(LV['y0'], LV['y1'], LV.get('n', 7)):
            lv.append(laid(cap_grid(y, y - LV.get('w', 0.035), LV['xin'], 3, int(10 * Q) + 4), 0.006, OUT_UP, 0.008))
        out['engine_louvres'] = [merge(*lv)]
        CUTTERS.append(recess('engine_vent', None, lambda a, b: (a, b, 3.0), np.linspace(-LV['hx'], LV['hx'], int(16 * Q) + 6),
                              np.linspace(LV['y0'] + 0.04, LV['y1'] - 0.04, int(14 * Q) + 6), (0, 0, -1), LV.get('depth', 0.05), np.array([0, 0, 1.0]), out, min_dot=0.3))
    for V in R_.get('deck_vents', []):
        for s in ((1, -1) if V.get('mirror', True) else (1,)):
            c = mq(V['q'], s)
            CUTTERS.append(quad_recess('intakes', 'intake_lips', c, lambda a, b: (a, b, 3.0), (0, 0, -1), V.get('depth', 0.035),
                                       np.array([0, 0, 1.0]), out, nu=10, nv=6, lipw=0.003, min_dot=0.2))
            if V.get('slats'):
                f = quad_map(c, lambda a, b: (a, b, 3.0))
                out.setdefault('intake_fins', []).append(merge(*slats(f, (0, 0, -1), V['slats'], 0.012, r=0.004, horiz=True)))
    return out


def x_wing():
    W_ = S.get('wing')
    if not W_: return None
    parts = []; yw = W_['y']; zt = W_['z']
    chord, span, th = W_['chord'], W_['span'], W_.get('th', 0.035)
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    prof = np.c_[chord / 2 * np.cos(a), th / 2 * np.sin(a) * (1 + 0.6 * np.cos(a))]
    aoa = W_.get('aoa', 0.12)
    prof = prof @ np.array([[math.cos(aoa), -math.sin(aoa)], [math.sin(aoa), math.cos(aoa)]]).T
    rings = [np.c_[np.full(len(prof), x), yw + prof[:, 0], zt + prof[:, 1]] for x in np.linspace(-span / 2, span / 2, 8)]
    parts.append(loft(rings, cap0=True, cap1=True))
    kind = W_.get('kind', 'posts')
    if kind == 'swan':               # upper flap element (the drag-reduction flap) over the trailing edge
        fc = chord * 0.45; pr2 = np.c_[fc / 2 * np.cos(a), th * 0.8 / 2 * np.sin(a) * (1 + 0.6 * np.cos(a))]
        a2 = aoa + 0.35
        pr2 = pr2 @ np.array([[math.cos(a2), -math.sin(a2)], [math.sin(a2), math.cos(a2)]]).T
        y2, z2 = yw - chord * 0.55, zt + 0.045
        rings2 = [np.c_[np.full(len(pr2), x), y2 + pr2[:, 0], z2 + pr2[:, 1]] for x in np.linspace(-span / 2 + 0.01, span / 2 - 0.01, 8)]
        parts.append(loft(rings2, cap0=True, cap1=True))
    for s in (1, -1):
        if kind == 'plates':            # F40 style: tall end plates that run down into the rear fenders
            p, n = hit((s * (span / 2 - 0.01), yw, 3.0), (0, 0, -1))
            zb = p[2] - 0.02 if p is not None else zt - 0.2
            h = zt + 0.04 - zb
            parts.append(rbox((s * span / 2, yw - 0.01, zb + h / 2), (0.016, chord + 0.08, h), 0.005, 2))
        elif kind == 'swan':            # 911 GT3 RS style: swan-neck uprights rise from the deck and hang the wing from its top
            parts.append(rbox((s * span / 2, yw - 0.03, zt - 0.035), (0.010, chord + 0.06, 0.15), 0.004, 2))       # end plates
            px = s * W_.get('post_x', 0.30)
            p, n = hit((px, yw + 0.30, 3.0), (0, 0, -1))
            if p is None: continue
            top = zt + 0.07
            path = [p - [0, 0, 0.01], p + [0, -0.02, 0.10], (px, yw + 0.20, top - 0.06), (px, yw + 0.08, top), (px, yw - 0.02, top - 0.01),
                    (px, yw - 0.06, zt + th * 0.3)]
            for k_ in range(len(path) - 1):
                a_, b_ = np.asarray(path[k_], float), np.asarray(path[k_ + 1], float)
                c_ = (a_ + b_) / 2; L_ = float(np.linalg.norm(b_ - a_))
                parts.append(tube(np.array([a_, b_]), W_.get('post_r', 0.021), 8))
        else:
            parts.append(rbox((s * span / 2, yw, zt - 0.03), (0.012, chord + 0.06, 0.16), 0.004, 2))
            p, n = hit((s * W_.get('post_x', 0.42), yw + 0.10, 3.0), (0, 0, -1))
            parts.append(tube([p - [0, 0, 0.01], p + [0, -0.06, (zt - p[2]) * 0.5], (s * W_.get('post_x', 0.42), yw, zt - th / 2)], 0.018, 8))
    return merge(*parts)


def x_ducktail():
    """a small body-colour lip on the tail edge (458 / C8 / GT90 style spoiler), laid on the deck"""
    Dk = S.get('ducktail')
    if not Dk: return None
    y0, y1, hx, h = Dk['y0'], Dk['y1'], Dk['hx'], Dk['h']
    rows = []
    for t in np.linspace(0, 1, int(8 * Q) + 4):
        y = y0 + (y1 - y0) * t; row = []
        for x in np.linspace(-hx, hx, int(30 * Q) + 6):
            p, n = hit((x, y, 3.0), (0, 0, -1))
            if p is None: p = np.array([x, y, 0.9])
            row.append(p + np.array([0, 0, h * t ** 1.5]))
        rows.append(row)
    Gr = np.array(rows); nn = np.zeros_like(Gr); nn[..., 2] = 1
    return patch(Gr, 0.012, nn)


def x_mirrors():
    parts = []; M = S.get('mirror', {})
    if M is False: return parts
    y_m = S['door'][0] - M.get('back', 0.10)
    for s in (1, -1):
        z = upper(y_m, 60, 60)['wall'][0, 1] - M.get('drop', 0.03)
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        hc_ = p + n * M.get('reach', 0.10) + [0, -0.06, 0.035]
        arm = tube([p - n * 0.004, p + n * 0.05 + [0, -0.03, 0.03], hc_ - n * 0.05], 0.013, 8)
        w, dpt, h = M.get('size', (0.15, 0.07, 0.085))
        head = rbox(hc_, (w, dpt, h), 0.018, 5)
        gl = rbox(hc_ + [0, -dpt / 2 - 0.001, 0], (w - 0.02, 0.004, h - 0.017), 0.014, 3)
        parts.append((s, [arm, head], gl))
    return parts


def x_shut_lines():
    lines = []; r, off = 0.0026, 0.0012
    d0, d1 = S['door']; zsill = S.get('zsill', 0.24)
    yA = y_where_h(0.12, True)
    for s in ((1, -1) if S.get('doors', True) else ()):
        X = 3.0 * s; d = (-s, 0, 0)
        zt = upper(d1, 60, 60)['wall'][0, 1] + 0.012
        lines.append(surf_line([(X, d1, z) for z in np.linspace(zt, zsill, 50)], d, off, r))
        za = upper(yA + 0.07, 60, 60)['wall'][0, 1] + 0.028; zb = upper(d0, 60, 60)['wall'][0, 1] - 0.06
        q0 = section_pt(yA + 0.02, 0.04, s)
        ps, _ = hit((X, d0, zb), d)
        dg = np.array([0.7 * s, 0.0, 0.7]); path = []
        for t in np.linspace(0, 1, 18):
            m_ = q0 + (ps - q0) * t; hp, hn = hit(m_ + dg * 0.3, -dg)
            if hp is not None: path.append(hp + hn * off)
        for z in np.linspace(zb, zsill, 40)[1:]:
            hp, hn = hit((X, d0, z), d)
            if hp is not None: path.append(hp + hn * off)
        lines.append(tube(np.array(path), r, 4, cap=False))
        lines.append(surf_line([(X, y, zsill) for y in np.linspace(d0, d1, 90)], d, off, r))
    FL = S.get('front_lid')
    if FL:
        yc = FL.get('yc', Y_WS0 + 0.04); yn = FL['yn']; hx = FL['hx']
        lines.append(surf_line([(x, yc, 3.0) for x in np.linspace(-hx, hx, 90)], (0, 0, -1), off, r))
        for s in (1, -1): lines.append(surf_line([(s * hx, y, 3.0) for y in np.linspace(yc, yn, 80)], (0, 0, -1), off, r))
        lines.append(surf_line([(x, yn, 3.0) for x in np.linspace(-hx, hx, 90)], (0, 0, -1), off, r))
    for q in S.get('lamp_doors', []):      # hidden headlamps ('63 style): the rotating pod's outline cut into the nose
        for sd in (1, -1):
            c = np.array(mq(q, sd), float); loop = []
            for k in range(4):
                a_, b_ = c[k], c[(k + 1) % 4]
                loop += [(a_ + (b_ - a_) * t) for t in np.linspace(0, 1, 24)[:-1]]
            loop.append(loop[0])
            lines.append(surf_line([(x, y, 3.0) for x, y in loop], (0, 0, -1), off, r))
    EC = S.get('engine_lid')
    if EC:
        for y in (EC['y0'], EC['y1']): lines.append(surf_line([(x, y, 3.0) for x in np.linspace(-EC['hx'], EC['hx'], 60)], (0, 0, -1), off, r))
        for s in (1, -1): lines.append(surf_line([(s * EC['hx'], y, 3.0) for y in np.linspace(EC['y0'], EC['y1'], 70)], (0, 0, -1), off, r))
    return merge(*lines)


def x_engine_glass():
    """glass engine cover (C8 style): glass over a pocket so the engine shows through, black frame round it"""
    EG = S.get('engine_glass')
    if not EG: return None, None
    gr = cap_grid(EG['y0'], EG['y1'], EG['xin'], int(14 * Q) + 4, int(20 * Q) + 4)
    tr = cap_grid(EG['y0'] + 0.025, EG['y1'] - 0.025, EG['xin'] - 0.025, int(14 * Q) + 4, int(20 * Q) + 4)
    return laid(tr, 0.0025, OUT_UP), laid(gr, 0.0045, OUT_UP)


def x_engine():
    """a simple engine seen through the glass cover: two cam covers, a plenum and red-crackle caps"""
    EG = S.get('engine_glass')
    if not EG: return None
    yc = (EG['y0'] + EG['y1']) / 2; L = abs(EG['y0'] - EG['y1']) * 0.8
    p, n = hit((0, yc, 3.0), (0, 0, -1)); z = p[2] - 0.20
    parts = [rbox((0, yc, z), (0.30, L, 0.12), 0.03, 3)]
    for s in (1, -1): parts.append(rbox((s * 0.22, yc, z - 0.02), (0.14, L, 0.10), 0.02, 3))
    parts.append(rbox((0, yc, z - 0.12), (0.80, L + 0.1, 0.02), 0.005, 2))
    return merge(*parts)


def x_wheel(side, R, W):
    """forged wheel: tyre, barrel, N spokes (single, twin or Y), centre cap"""
    rr = S['rim_d'] / 2; Wh = S.get('wheel', {})
    seg = max(24, int(60 * Q) // 2 * 2)
    prof = []
    for t in np.linspace(0, 1, 5):
        prof.append((rr + 0.008 + (R - 0.025 - rr - 0.008) * t, W / 2 * (0.90 + 0.08 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.025 + 0.025 * math.sin(a), W / 2 - 0.025 + 0.025 * math.cos(a)))
    gro = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(W / 2 - 0.025, -(W / 2 - 0.025), 14):
        prof.append((R - (0.005 if min(abs(x / W - g) for g in gro) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.025 + 0.025 * math.cos(a), -(W / 2 - 0.025) - 0.025 * math.sin(a)))
    for t in np.linspace(0, 1, 5)[1:]:
        prof.append((R - 0.025 - (R - 0.025 - rr - 0.008) * t, -W / 2 * (0.90 + 0.08 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.70
    barrel = lathe([(rr - 0.02, -W / 2 * 0.88), (rr + 0.008, -W / 2 * 0.88), (rr + 0.008, -W / 2 * 0.80), (rr - 0.004, -W / 2 * 0.72),
                    (rr - 0.004, W / 2 * 0.74), (rr + 0.010, W / 2 * 0.86), (rr + 0.006, W / 2 * 0.92), (rr - 0.012, W / 2 * 0.90),
                    (rr - 0.030, f - 0.01), (rr - 0.030, -W / 2 * 0.3), (0.0, -W / 2 * 0.3)], seg, 'x')
    spokes = []; n = Wh.get('spokes', 10); style = Wh.get('style', 'single'); tw = Wh.get('twist', 0.036)
    for k in range(n):
        a = k * 2 * math.pi / n
        if style == 'twin':
            offs = (-0.12, 0.12)
        elif style == 'y':
            offs = (0.0,)
        else:
            offs = (0.0,)
        for o in offs:
            path = [(f + 0.012, 0.0, 0.07), (f + 0.010, tw * 0.5 + o * 0.07, (rr - 0.03) * 0.55), (f - 0.004, tw + o * (rr - 0.03), rr - 0.03)]
            rad = np.array([0.016, 0.013, 0.011]) * (0.75 if style == 'twin' else 1.0) * Wh.get('thick', 1.0)
            V, F = tube(path, rad, 6)
            spokes.append((xf(V, rotm('X', a)), F))
            if style == 'y':
                for o2 in (-1, 1):
                    path2 = [(f + 0.010, tw * 0.5, (rr - 0.03) * 0.55), (f - 0.004, tw + o2 * 0.06, rr - 0.03)]
                    V, F = tube(path2, np.array([0.010, 0.009]), 6)
                    spokes.append((xf(V, rotm('X', a)), F))
    hub = lathe([(0.0, f + 0.030), (0.045, f + 0.028), (0.080, f + 0.012), (0.085, f - 0.004), (0.0, f - 0.004)], 24, 'x')
    nut = lathe([(0.0, f + 0.060), (0.028, f + 0.058), (0.034, f + 0.030), (0.0, f + 0.030)], Wh.get('nut_sides', 6), 'x') if Wh.get('centre_lock', True) else \
        lathe([(0.0, f + 0.036), (0.030, f + 0.034), (0.034, f + 0.030), (0.0, f + 0.030)], 24, 'x')
    disc_ = lathe([(rr - 0.06, -0.02), (0.10, -0.02), (0.10, 0.0), (rr - 0.06, 0.0)], seg, 'x')
    parts = [tyre, barrel, merge(*spokes), hub, nut, disc_]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


def x_calipers():
    out = []
    rr = S['rim_d'] / 2
    for (x, y, z), (R, W) in ((S['wheel_front'], S['tyre_front']), (S['wheel_rear'], S['tyre_rear'])):
        for s in (1, -1):
            a = np.linspace(math.radians(100), math.radians(170), 8)
            ring = np.c_[np.full(len(a), s * (x + W / 2 * 0.70 - 0.055)), y + (rr - 0.085) * np.cos(a), z + (rr - 0.085) * np.sin(a)]
            out.append(tube(ring, 0.034, 8))
            out.append(tube([(s * (x - 0.10), y, z), (s * (x + W / 2 * 0.70 - 0.06), y, z), ring[len(ring) // 2]], 0.02, 6))
    return merge(*out)


def x_stripe():
    """Gulf-style livery: orange centre stripe nose to tail with navy pinstripes, skipping glass and openings (segments per car)"""
    LV = S.get('livery')
    if not LV: return None, None
    orange, navy = [], []
    hw = LV.get('hw', 0.14)
    for y0, y1 in LV['segs']:
        ny = max(8, int(abs(y0 - y1) * 60 * Q))
        ys = np.linspace(y0, y1, ny)
        orange.append(masked_patch(lambda u, v: (u, v, 3.0), np.linspace(-hw, hw, int(10 * Q) + 4), ys, (0, 0, -1), LIV, np.array([0, 0, 1.0]), 0.12))
        for s in (1, -1):
            navy.append(masked_patch(lambda u, v: (u, v, 3.0), np.linspace(s * hw, s * (hw + 0.012), 2), ys, (0, 0, -1), LIV + 0.0004,
                                     np.array([0, 0, 1.0]), 0.12))
    return merge(*orange), merge(*navy)


def x_blades():
    """chrome blade bumpers / trim strips laid on the front or rear face (C2 style), mirrored"""
    out = []
    for B in S.get('blades', []):
        fy, d = (6.0, (0, -1, 0)) if B['face'] == 'front' else (-6.0, (0, 1, 0))
        for s in (1, -1):
            path = []
            for x, z in B['pts']:
                p, n = hit((s * x, fy, z), d)
                if p is not None: path.append(p + n * B.get('off', 0.012))
            if len(path) >= 2: out.append(tube(np.array(path), B.get('r', 0.014), 8))
    return merge(*out) if out else None


def x_split_bar():
    """body-colour centre bar splitting the rear window ('63 split-window style)"""
    SP = S.get('split_rear')
    if not SP: return None
    path = []
    for y in np.linspace(SP['y0'], SP['y1'], 30):
        p, n = hit((0.0, y, 3.0), (0, 0, -1))
        if p is not None: path.append(p + n * 0.006)
    return rbox_path(path, SP.get('w', 0.05))


def rbox_path(path, w):
    path = np.array(path); L = []
    for k in range(len(path)):
        L.append([path[k] + [-w / 2, 0, 0], path[k] + [w / 2, 0, 0], path[k] + [w / 2, 0, -0.012], path[k] + [-w / 2, 0, -0.012]])
    return loft([np.array(r) for r in L], cap0=True, cap1=True)


def _rr_ring(xc, zb, w, h, r, n=6):
    """closed rounded-rectangle section in the x-z plane: bottom edge at zb (sunk into the skin), top at zb + h"""
    r = max(1e-4, min(r, w / 2 - 1e-4, h / 2 - 1e-4)); pts = []
    for cx, cz, a0 in ((xc + w / 2 - r, zb + h - r, 0.0), (xc - w / 2 + r, zb + h - r, 90.0),
                       (xc - w / 2 + r, zb + r, 180.0), (xc + w / 2 - r, zb + r, 270.0)):
        for a in np.linspace(math.radians(a0), math.radians(a0 + 90), n):
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def x_roof_scoop():
    """Huracan STO roof scoop: a raised body-colour snorkel on the roof centre, mouth facing forward, tapering back into the fin"""
    RS = S.get('roof_scoop')
    if not RS: return None, None
    y0, y1, w, h = RS['y0'], RS['y1'], RS['w'], RS['h']
    rings = []; nn = int(16 * Q) + 8
    for t in np.linspace(0, 1, nn):
        y = y0 + (y1 - y0) * t
        p, _ = hit((0.0, y, 3.0), (0, 0, -1)); zs = p[2] if p is not None else 1.1
        hh = h * (1.0 - 0.55 * t ** 1.6)                    # tall at the mouth, eases down toward the fin
        ww = w * (1.0 - 0.75 * t ** 1.3)
        rings.append([(x, y, z) for x, z in _rr_ring(0.0, zs - 0.03, ww, hh + 0.03, 0.035 * (1 - 0.6 * t))])
    shell = loft(rings, cap0=False, cap1=True)
    # the mouth: a dark recessed opening inside the front edge
    p, _ = hit((0.0, y0, 3.0), (0, 0, -1)); zs = p[2] if p is not None else 1.1
    m_ring = [(x, y0 - 0.002, z) for x, z in _rr_ring(0.0, zs + 0.006, w - 0.03, h - 0.018, 0.025)]
    back = [(x, y0 - 0.08, z) for x, y_, z in m_ring]
    mouth = loft([m_ring, back], cap0=False, cap1=True)
    return shell, mouth


def x_fin():
    """the STO shark fin: a thin body-colour blade along the engine cover centre, from the roof scoop back to the wing"""
    FN = S.get('fin')
    if not FN: return None
    y0, y1, h, t = FN['y0'], FN['y1'], FN['h'], FN['t']
    RS = S.get('roof_scoop'); h0 = RS['h'] * 0.45 if RS else h
    rings = []
    for k in np.linspace(0, 1, int(20 * Q) + 10):
        y = y0 + (y1 - y0) * k
        p, _ = hit((0.0, y, 3.0), (0, 0, -1)); zs = p[2] if p is not None else 1.0
        hh = h0 + (h - h0) * min(1.0, k * 3)
        rings.append([(x, y, z) for x, z in _rr_ring(0.0, zs - 0.02, t, hh + 0.02, t * 0.49, 4)])
    return loft(rings, cap0=True, cap1=True)
