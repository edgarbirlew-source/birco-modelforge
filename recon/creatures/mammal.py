"""Four-legged mammal builder for the creature kit (2026-11-28): bears, wolves, deer, elk, moose, bison ...

One parametric body (meters, Y up, nose -Z, origin on the ground under the hips) driven by a spec dict, so a whole batch
of animals shares the same clean construction and the same rig parts as the dinosaurs:
  body, neck, head, jaw (loose), tail1, legFL/FR/RL/RR (+ antlers / horns ride on the head).
Leg types: 'hoof' (deer family, bison), 'paw' (wolf: walks on its toes), 'bear' (flat-footed, heavy).
Fur is shaped into the skin (clumpy noise in the shape, longer where `shag` says) and painted with strand streaks.
"""
import math
import numpy as np
from ckit import Creature, Ell, Cone, tube, catmull, interp, fbm, cells, s2l, nrm, spine, leaf_plate


def lerp(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def build_mammal(S):
    L, H, SH = S['len'], S['hip'], S['shoulder']           # body length (rump to chest), hip height, shoulder (withers) height
    W = S['width']; D = S.get('depth', .5)                  # half width of the barrel, body depth as a fraction of shoulder height
    C = Creature(S['name'], voxel=S.get('voxel', .012)); C.join_k = S.get('join', .05) * L; C.ao_s = S.get('ao', .5)
    zh, zs = .3 * L, -.3 * L                                 # hip and shoulder joint z
    body_h = D * SH
    C.part('body', None, [0, H, zh])
    # spine stations: rump, hip, mid, chest, withers
    hump = S.get('hump', 0.0)
    # back line (top of the back) and barrel depth at rump, hip, mid, chest, withers; the barrel hangs below the back line
    back = [(zh + .22 * L, H - .03 * L, .72 * W, .8), (zh, H, .95 * W, .92), (0, (H + SH) / 2 + .01 * L, W, 1.0),
            (zs, SH + hump * .5, .98 * W, 1.0 + hump), (zs - .14 * L, SH - .04 * L + hump * .3, .8 * W, .85 + hump * .6)]
    ws = [b[2] for b in back]; hh = np.array([b[3] * body_h / 2 for b in back])
    pts = np.array([[0, y - h, z] for (z, y, *_), h in zip(back, hh)])
    hu = list(hh * .95); hd = list(hh * 1.05)
    for e in tube(pts, ws, np.array(hu), np.array(hd), n=8): C.add('body', e, .04 * L)
    if S.get('rump_round', 0): C.add('body', Ell(pts[0] + [0, hh[0] * .1, .02 * L], [ws[0] * 1.1, hh[0] * 1.15, .16 * L * S['rump_round']]), .06 * L)
    if S.get('belly', 0): C.add('body', Ell([0, pts[2, 1] - hd[2] * .4, 0], [W * .8, body_h * .35 * S['belly'], L * .3]), .1 * L)
    # neck: from the chest up and forward to the back of the skull
    na = math.radians(S.get('neck_angle', 35)); nl = S.get('neck_len', .45) * L
    n0 = np.array([0, pts[4, 1] + hu[4] * .2, zs - .14 * L]); hb = n0 + np.array([0, math.sin(na), -math.cos(na)]) * nl
    C.part('neck', 'body', n0.tolist())
    nw = S.get('neck_w', .55) * W
    for e in tube([n0 - [0, 0, -.05 * L], (n0 + hb) / 2, hb], [nw, nw * .85, nw * .7], [nw * 1.15, nw, nw * .85], [nw * 1.2, nw * 1.0, nw * .8], n=6):
        C.add('neck', e, .05 * L)
    # head: skull + muzzle
    hl = S.get('head_len', .38) * L; hw = S.get('head_w', .5) * W; hdrop = math.radians(S.get('head_drop', 30))
    hdir = np.array([0, -math.sin(hdrop), -math.cos(hdrop)])
    hc = hb + hdir * hl * .1 + np.array([0, hw * .2, 0])
    side = np.array([1., 0, 0])
    up = nrm(np.cross(hdir, side)) * -1 if np.cross(hdir, side)[1] < 0 else nrm(np.cross(hdir, side))
    C.part('head', 'neck', hc.tolist())
    skull = hc + hdir * hl * .18
    C.add('head', Ell(skull, [hw, hw * .95, hw * 1.05]), .02 * L)
    mz0 = hc + hdir * hl * .45; mz1 = hc + hdir * hl * .98
    mw = S.get('muzzle_w', .45) * hw
    C.add('head', Cone(mz0 + [0, hw * .05, 0], mz1, hw * .72, mw * .8), S.get('muzzle_k', .03) * L)
    if S.get('muzzle_bulb'):                                                                   # moose-style overhanging nose
        C.add('head', Ell(mz1 - hdir * mw * .7 + up * mw * .05, [mw * .92, mw * .85, mw * 1.1]), .03 * L)
    nose = mz1 + hdir * mw * .1 + [0, mw * .15, 0]
    C.add('head', Ell(nose - hdir * mw * .3, [mw * .5, mw * .4, mw * .35]), .012 * L)
    eyeP = []
    for s in (1, -1):
        e = skull + hdir * hw * .55 + up * hw * .35 + side * s * hw * .72
        C.add('head', Ell(e - side * s * hw * .05, [hw * .16, hw * .12, hw * .16]), .01 * L, sub=True)
        eyeP.append((s, e - side * s * hw * .08))
        C.add('head', Ell(nose + side * s * mw * .35 + hdir * mw * .25, [mw * .14, mw * .1, mw * .12]), .006 * L, sub=True)   # nostril
        if S.get('cheek', 0):
            C.add('head', Ell(skull + side * s * hw * .55 - up * hw * .3, [hw * .45, hw * .5, hw * .6]), .05 * L)
    # jaw (loose)
    jb = hc + hdir * hl * .3 - up * hw * .55
    C.part('jaw', 'head', jb.tolist(), loose=True)
    C.add('jaw', Cone(jb, mz1 - up * mw * .55 - hdir * mw * .2, hw * .5, mw * .55), .02 * L)
    # ears
    ear = S.get('ear', .35) * hw
    for s in (1, -1):
        eb = skull + up * hw * .75 + side * s * hw * .6 - hdir * hw * .25
        et = eb + nrm(up * 1.0 + side * s * S.get('ear_out', .5) - hdir * .25) * ear * 2.2
        if S.get('ear_shape') == 'round':
            ec = eb + (et - eb) * .3
            C.add('head', Ell(ec, [ear * .75, ear * .7, ear * .45]), .02 * L)
            C.add('head', Ell(ec - hdir * ear * .32 + up * ear * .12, [ear * .42, ear * .38, ear * .16]), .006 * L, sub=True)
        else:
            C.add('head', Cone(eb, et, ear * .6, ear * .15), .01 * L)
            C.add('head', Cone(eb + (et - eb) * .25 - hdir * ear * .25, et - hdir * ear * .2, ear * .35, ear * .05), .004 * L, sub=True)
    # tail
    tl = S.get('tail', .25) * L; tw = S.get('tail_w', .12) * W
    t0 = np.array([0, pts[0, 1] + hu[0] * .6, zh + .22 * L]); C.part('tail1', 'body', t0.tolist())
    tdir = nrm([0, -S.get('tail_droop', 1.2), 1])
    tp = [t0, t0 + tdir * tl * .5 + [0, tl * .05, 0], t0 + tdir * tl]
    for e in tube(tp, [tw, tw * .9, tw * .5], [tw, tw * .9, tw * .5], n=5): C.add('tail1', e, .02 * L)
    # legs
    lt = S.get('leg', 'hoof'); lw = S.get('leg_w', .3) * W
    LEGS = {}
    for n, z, front in (('legFL', zs, True), ('legFR', zs, True), ('legRL', zh, False), ('legRR', zh, False)):
        s = 1 if n.endswith('L') else -1; x = s * W * S.get('leg_x', .62)
        top = np.array([x, (SH - body_h * .55) if front else (H - body_h * .5), z])
        C.part(n, 'body', top.tolist()); LEGS[n] = (s, x, z, front, top)
        hgt = top[1]
        if lt == 'bear':
            if front:
                j = [top, [x, hgt * .5, z - .02 * L], [x, hgt * .14, z - .01 * L]]; r = [lw * 1.25, lw * .95, lw * .8]
            else:
                j = [top, [x, hgt * .55, z - .06 * L], [x, hgt * .2, z + .04 * L], [x, hgt * .1, z + .02 * L]]; r = [lw * 1.5, lw * 1.0, lw * .72, lw * .74]
            paw = np.array([x, lw * .45, j[-1][2] - lw * .55])
        else:
            if front:
                j = [top, [x, hgt * .62, z + .04 * L], [x, hgt * .3, z + .02 * L], [x, hgt * .09, z - .015 * L]]
                r = [lw * 1.2, lw * .75, lw * .5, lw * .45]
            else:
                j = [top, [x, hgt * .68, z - .1 * L], [x, hgt * .4, z + .08 * L], [x, hgt * .09, z + .04 * L]]
                r = [lw * 1.6, lw * .85, lw * .5, lw * .45]
            paw = np.array([x, lw * .4, j[-1][2] - lw * .25])
        for a, b, ra, rb in zip(j[:-1], j[1:], r[:-1], r[1:]):
            C.add(n, Cone(a, b, ra, rb), .03 * L)
        if not front: C.add(n, Ell(top + [s * lw * .1, -hgt * .12, .01 * L], [lw * 1.6, hgt * .3, lw * 2.2]), .06 * L)   # haunch
        else: C.add(n, Ell(top + [s * lw * .1, -hgt * .1, 0], [lw * 1.3, hgt * .25, lw * 1.6]), .05 * L)                    # shoulder
        if lt == 'hoof':
            C.add(n, Cone(j[-1], [x, lw * .35, j[-1][2] - lw * .3], lw * .42, lw * .48), .01 * L)
        elif lt == 'paw':
            C.add(n, Ell(paw, [lw * .75, lw * .45, lw * .95]), .015 * L)
        else:
            C.add(n, Ell(paw, [lw * S.get('paw_w', 1.05), lw * S.get('paw_h', .5), lw * 1.35]), .02 * L)
        LEGS[n] = (s, x, z, front, top, j, paw)
    # extra shapes from the spec (manes, dewlaps, humps ...)
    for part, shape, k in S.get('extra', lambda C, geo: [])(C, dict(hc=hc, hdir=hdir, up=up, skull=skull, hw=hw, n0=n0, hb=hb, pts=pts, hu=hu, hd=hd, L=L, W=W)):
        C.add(part, shape, k)

    shag = S.get('shag', .4); furscale = S.get('fur_scale', 10.0) / max(L, .5) * 2
    def disp(P):
        a = fbm(P * np.array([furscale * .5, furscale * .5, furscale * .35]), 3, 5) - .5
        b = fbm(P * np.array([furscale * 2.2, furscale * .7, furscale * 2.2]), 2, 11) - .5   # strand clumps run downwards
        return (a * .006 + b * .003 * (1 + shag * 1.5)) * L
    C.disp = disp
    cols = S['colors']
    def paint(V, N, part):
        c0, ck = S.get('countershade', (.2, 1.4)); h = np.clip((N[:, 1] + c0) * ck, 0, 1)
        top_c, under_c = s2l(cols['back']), s2l(cols['belly'])
        col = under_c[None] * (1 - h[:, None]) + top_c[None] * h[:, None]
        if 'legs' in cols and part.startswith('leg'):
            lo = np.clip((V[:, 1] / (H * .6)), 0, 1)
            col = col * lo[:, None] + s2l(cols['legs'])[None] * (1 - lo[:, None])
        if 'head' in cols and part in ('head', 'jaw'):
            col = col * .3 + s2l(cols['head'])[None] * .7
        if 'rump' in cols and part in ('body', 'tail1'):
            r = np.clip((V[:, 2] - (zh + .05 * L)) / (.18 * L), 0, 1) * np.clip(1 - h + .3, 0, 1)
            col = col * (1 - r[:, None]) + s2l(cols['rump'])[None] * r[:, None]
        if 'cape' in cols and part in ('body', 'neck', 'head'):
            cp = np.clip((-V[:, 2] - (-zs - .05 * L)) / (.25 * L), 0, 1) if part == 'body' else np.ones(len(V))
            col = col * (1 - cp[:, None]) + s2l(cols['cape'])[None] * cp[:, None]
        streak = fbm(V * np.array([furscale * 3, furscale * .8, furscale * 3]), 3, 17)
        col = col * (.8 + .38 * streak[:, None]) * (.92 + .16 * fbm(V * furscale * .4, 2, 4)[:, None])
        if 'snout' in cols and part in ('head', 'jaw'):
            d = np.linalg.norm(V - nose, axis=1); m = np.clip(1 - d / (mw * 1.1), 0, 1)
            col = col * (1 - m[:, None]) + s2l(cols['snout'])[None] * m[:, None]
        return col
    C.paint = paint
    # hard pieces: eyes, nose leather, hooves or claws
    for s, e in eyeP:
        C.eye('head', e + side * s * hw * .04, hw * S.get('eye_r', .13), side * s * .8 + hdir * .6, iris=cols.get('iris', 0x3a2410), pupil=S.get('pupil', 'round'), iris_d=S.get('iris_d', .72))
    dark = s2l(cols.get('hoof', 0x1e1a16))
    for n, (s, x, z, front, top, j, paw) in LEGS.items():
        if lt == 'hoof':
            f = np.array([x, 0, j[-1][2] - lw * .3])
            for dx in (-1, 1):
                b = f + [dx * lw * .2, lw * .2, 0]
                C.cone_spike(n, b, b + [dx * lw * .05, -lw * .2, -lw * .55], lw * .28, dark, seg=10, flat=.8, rings=4)
        else:
            nclaw = 5 if lt == 'bear' else 4
            for k in range(nclaw):
                a = (k - (nclaw - 1) / 2) * (.28 if lt == 'bear' else .3)
                b = paw + [math.sin(a) * lw * (.9 if lt == 'bear' else .6), -lw * .15, -math.cos(a) * lw * (1.1 if lt == 'bear' else .8)]
                ln = lw * (.55 if lt == 'bear' else .25)
                C.cone_spike(n, b, b + nrm([math.sin(a) * .3, -.5, -1]) * ln, lw * (.12 if lt == 'bear' else .1), dark, seg=6, curve=[0, -.5, 0], rings=4)
    def place_nose(C, p=nose.copy()):
        for _ in range(80):                                   # walk forward until just outside the skin, then sink the pad half in
            if C.field(p[None])[0] > 0: break
            p = p + hdir * mw * .03
        C.add_hard('head', 'horn', *_nose_pad(p - hdir * mw * .38 - hdir * mw * .12, mw, hdir, up, s2l(cols.get('nose', 0x141210))))
    C.late = getattr(C, 'late', []) + [place_nose]
    if 'antlers' in S: S['antlers'](C, dict(hc=hc, hdir=hdir, up=up, skull=skull, hw=hw, L=L))
    C.geo = dict(hc=hc, hdir=hdir, up=up, skull=skull, hw=hw, nose=nose, mw=mw, LEGS=LEGS)
    return C


def _nose_pad(nose, mw, hdir, up, col):
    import trimesh
    sp = trimesh.creation.uv_sphere(1.0, count=[12, 12]); V = sp.vertices.copy()
    side = nrm(np.cross(up, hdir))
    V = (V[:, 0:1] * side * mw * .62 + V[:, 1:2] * up * mw * .42 + V[:, 2:3] * hdir * mw * .32) + nose + hdir * mw * .38 + up * mw * .05
    return V, sp.faces, col


def antler_branch(C, part, pts, r0, r1, col, n=4):
    """Antler beam or tine as one smooth swept tube (hard, horn material) with a rounded tip."""
    import trimesh
    P, _ = catmull(np.asarray(pts, float), max(n, 3) * 3)
    m = len(P); seg = 10
    T = np.gradient(P, axis=0); T = T / np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([0, 1., 0]) if abs(T[0][1]) < .9 else np.array([1., 0, 0])
    V = []; x = nrm(np.cross(T[0], ref))
    for k in range(m):
        x = nrm(x - T[k] * (x @ T[k])); y = np.cross(T[k], x)
        r = (r0 + (r1 - r0) * k / (m - 1)) * (1 + .06 * math.sin(k * 1.7))       # slight burr / knobbly variation
        for a in np.linspace(0, 2 * math.pi, seg, endpoint=False):
            V.append(P[k] + (x * math.cos(a) + y * math.sin(a)) * r)
    V.append(P[0] - T[0] * r0 * .3); V.append(P[-1] + T[-1] * r1 * 1.6)
    F = []
    for k in range(m - 1):
        for a in range(seg):
            b = (a + 1) % seg; i0 = k * seg
            F += [[i0 + a, i0 + seg + a, i0 + b], [i0 + b, i0 + seg + a, i0 + seg + b]]
    c0, c1 = len(V) - 2, len(V) - 1; last = (m - 1) * seg
    for a in range(seg):
        b = (a + 1) % seg; F += [[c0, a, b], [c1, last + b, last + a]]
    C.add_hard(part, 'horn', np.array(V), np.array(F), col)


def _seg(C, part, a, b, ra, rb, col, seg=8):
    import trimesh
    d = b - a; Lh = np.linalg.norm(d)
    cyl = trimesh.creation.cylinder(radius=1.0, height=1.0, sections=seg)
    V = cyl.vertices.copy(); t = V[:, 2] + .5
    rr = ra * (1 - t) + rb * t
    V[:, 0] *= rr; V[:, 1] *= rr; V[:, 2] = t * Lh * 1.08
    z = nrm(d); x = nrm(np.cross(z, [0, 1, 0]) if abs(z[1]) < .95 else np.cross(z, [1, 0, 0])); y = np.cross(z, x)
    V = V[:, 0:1] * x + V[:, 1:2] * y + V[:, 2:3] * z + a
    C.add_hard(part, 'horn', V, cyl.faces, col)
