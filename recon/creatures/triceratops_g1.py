"""Three-horn (triceratops-type) v1 for ModelForge (2026-11-27). New animal for the jungle maps; original design.

Parts named like the game's other dinosaurs (body, neck, head, jaw, tail1-3, legFL/FR/RL/RR) so car-game src/dinos.js can
drive it with a new SPECIES entry. Built directly in metres (about 9 m long), Y up, nose -Z, origin on the ground under the hips.

    python recon/creatures/triceratops_g1.py
"""
import os, sys, time, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Creature, Ell, Cone, Box, tube, catmull, interp, fbm, cells, s2l, nrm, spine, save, frame_from

LEN = 9.0


def build():
    C = Creature('triceratops', voxel=.022)
    C.join_k = .1
    C.part('body', None, [0, 1.95, .1])
    C.part('neck', 'body', [0, 1.7, -1.95])
    C.part('head', 'neck', [0, 1.75, -2.45])
    C.part('jaw', 'head', [0, 1.45, -2.7], loose=True)
    C.part('tail1', 'body', [0, 1.85, 1.35])
    C.part('tail2', 'tail1', [0, 1.55, 2.55])
    C.part('tail3', 'tail2', [0, 1.15, 3.7])
    LEG = {'legFL': (.72, 1.5, -1.5), 'legFR': (-.72, 1.5, -1.5), 'legRL': (.7, 1.9, .5), 'legRR': (-.7, 1.9, .5)}
    for n, p in LEG.items(): C.part(n, 'body', p)

    sp = np.array([  # y, z, w, up, down
        [.82, 4.9, .03, .03, .03],
        [1.05, 4.2, .1, .1, .1],
        [1.35, 3.3, .22, .22, .22],
        [1.65, 2.4, .38, .36, .38],
        [1.9, 1.5, .6, .5, .55],
        [2.05, .5, .92, .58, .8],
        [2.0, -.5, 1.05, .62, .9],
        [1.88, -1.35, .95, .58, .84],
        [1.75, -1.95, .78, .5, .72],
        [1.75, -2.35, .6, .46, .52],
    ])
    pts = np.c_[np.zeros(len(sp)), sp[:, 0], sp[:, 1]]

    def assign(c):
        z = c[2]
        if z > 3.7: return 'tail3'
        if z > 2.55: return 'tail2'
        if z > 1.35: return 'tail1'
        if z > -1.95: return 'body'
        return 'neck'
    spine(C, pts, sp[:, 2], sp[:, 3], sp[:, 4], assign, k=.05, n=8)
    C.add('body', Ell([0, 1.42, -.4], [.85, .5, 1.2]), .3)  # belly
    # head: deep skull, cheek horns, parrot beak, nose horn base, brow horn bases
    hs = np.array([[1.85, -2.4, .62, .5, .48], [1.84, -2.95, .58, .52, .46], [1.72, -3.5, .44, .48, .4], [1.55, -4.0, .28, .38, .32], [1.38, -4.35, .12, .22, .22]])
    hp = np.c_[np.zeros(len(hs)), hs[:, 0], hs[:, 1]]
    for e in tube(hp, hs[:, 2], hs[:, 3], hs[:, 4], n=6): C.add('head', e, .03)
    for s in (1, -1):
        C.add('head', Cone([.52 * s, 1.58, -2.6], [.78 * s, 1.4, -2.55], .15, .04), .06)       # cheek horn (jugal)
        C.add('head', Ell([.33 * s, 2.22, -3.0], [.15, .15, .17]), .08)                       # brow horn base
        C.add('head', Ell([.45 * s, 2.0, -2.85], [.07, .06, .08]), .03, sub=True)            # eye socket
        C.add('head', Ell([.14 * s, 1.72, -3.95], [.06, .1, .12]), .03, sub=True)              # nostril
    C.add('head', Ell([0, 2.12, -3.8], [.12, .15, .16]), .07)                               # nose horn base
    # frill: a broad shield leaning back over the neck, thick rim, two shallow windows, scalloped edge bumps
    fc = np.array([0, 2.45, -1.95]); tilt = math.radians(56)
    A = np.array([[1, 0, 0], [0, math.cos(tilt), math.sin(tilt)], [0, -math.sin(tilt), math.cos(tilt)]]).T  # local y leans back
    C.add('head', Ell(fc, [1.28, 1.15, .1], A), .14)
    for s in (1, -1):
        C.add('head', Ell(fc + A @ [.42 * s, .18, .06], [.28, .3, .06], A), .06, sub=True)
    rim = []
    for i in range(17):
        a = -math.pi * .95 + i / 16 * math.pi * 1.9
        q = fc + A @ [math.sin(a) * 1.24, -math.cos(a) * 1.1 + .02, 0]
        rim.append((q, a))
        C.add('head', Ell(q, [.1, .1, .07], A), .05)
    C.add('head', Cone([0, 1.75, -2.4], fc + A @ [0, -.6, 0], .45, .35), .15)                 # skull into the frill
    js = np.array([[1.5, -2.6, .42, .2, .3], [1.44, -3.25, .34, .16, .24], [1.36, -3.85, .22, .13, .17], [1.3, -4.22, .09, .08, .09]])
    jp = np.c_[np.zeros(len(js)), js[:, 0], js[:, 1]]
    for e in tube(jp, js[:, 2], js[:, 3], js[:, 4], n=6): C.add('jaw', e, .03)
    # legs: pillar legs, rear longer; elbows out a little at the front
    for n, (x, y, z) in LEG.items():
        s = 1 if x > 0 else -1
        if n.startswith('legF'):
            el = [x + .14 * s, .95, z + .1]; wr = [x + .1 * s, .32, z - .02]
            C.add(n, Ell([x + .05 * s, 1.3, z], [.36, .5, .42]), .12)
            C.add(n, Cone([x, y, z], el, .32, .24), .12); C.add(n, Cone(el, wr, .23, .17), .06)
            C.add(n, Ell([wr[0], .16, wr[2] - .06], [.24, .17, .26]), .05)
        else:
            kn = [x + .05 * s, 1.05, z - .25]; an = [x + .05 * s, .42, z + .12]
            C.add(n, Ell([x + .08 * s, 1.45, z + .05], [.42, .7, .62]), .15)
            C.add(n, Cone([x, y, z], kn, .42, .26), .15); C.add(n, Cone(kn, an, .26, .18), .06)
            C.add(n, Cone(an, [an[0], .15, an[2] - .2], .18, .2), .05)
            C.add(n, Ell([an[0], .16, an[2] - .25], [.25, .17, .3]), .05)

    def disp(P):
        a = fbm(P * 3.5, 3, 5) - .5; b = fbm(P * 13, 2, 11) - .5
        return a * .02 + b * .005
    C.disp = disp

    back, belly, band, frillc, ring, cream, beak = (s2l(x) for x in (0x7a6142, 0xcdb894, 0x4a3828, 0xa8462a, 0x2e2118, 0xe0cfa0, 0x2b2622))

    def paint(V, N, part):
        h = np.clip((N[:, 1] + .1) * 1.8, 0, 1) ** .8
        if part.startswith('leg'): h = np.clip(h * .5 + .45, 0, 1)
        col = belly[None] * (1 - h[:, None]) + back[None] * h[:, None]
        col = col * (.84 + .32 * fbm(V * 2, 3, 3)[:, None])
        bd = np.clip((np.sin(V[:, 2] * 3.1 + fbm(V * 1.5, 2, 8) * 3) - .3) * 3, 0, 1) * np.clip(h - .3, 0, 1) * 1.4
        col = col * (1 - bd[:, None] * .6) + band[None] * bd[:, None] * .6
        d1, d2, cid = cells(V * 16, 4)
        col = col * (.78 + .22 * np.clip((d2 - d1) * 3, 0, 1)[:, None]) * (.94 + .12 * cid[:, None])
        if part == 'head':
            q = (V - fc) @ A; r = np.sqrt((q[:, 0] / 1.28) ** 2 + (q[:, 1] / 1.15) ** 2)
            on = (np.abs(q[:, 2]) < .2) & (r < 1.15) & (q[:, 1] > -.55)
            f = np.clip(1 - r * 1.1, 0, 1)
            fr = frillc[None] * (.7 + .5 * f[:, None])
            fr = np.where(((r > .62) & (r < .78))[:, None], ring[None], fr)
            fr = np.where((r > .9)[:, None], cream[None], fr)
            fr = fr * (.85 + .3 * fbm(V * 5, 2, 9)[:, None])
            col = np.where(on[:, None], fr, col)
            bk = V[:, 2] < -4.0
            col[bk] = beak * (.9 + .2 * fbm(V[bk] * 9, 2, 2))[:, None]
        if part == 'jaw':
            bk = V[:, 2] < -3.95
            col[bk] = beak
        return col
    C.paint = paint

    horn = s2l(0xd9c7a0)
    hornd = s2l(0x51432f)
    for s in (1, -1):
        C.cone_spike('head', [.33 * s, 2.24, -3.0], [.46 * s, 2.7, -4.1], .13, horn, seg=12, curve=[0, -.45, 0], rings=8)
        C.eye('head', [.46 * s, 2.0, -2.87], .05, [.85 * s, .2, -.5], iris=0x7a4a14, pupil='round')
        for q, a in rim:
            if q[0] * s < -.05: continue
            d = A @ [math.sin(a), -math.cos(a), 0]
            C.cone_spike('head', q, q + d * .2, .07, horn, seg=7, rings=3)
    C.cone_spike('head', [0, 2.12, -3.8], [0, 2.45, -4.12], .1, horn, seg=10, curve=[0, 0, .2], rings=6)
    # toenails
    for n, (x, y, z) in LEG.items():
        s = 1 if x > 0 else -1; front = n.startswith('legF')
        fx = x + (.1 if front else .05) * s; fz = (z - .08) if front else (z + .12 - .25)
        for a in np.linspace(-.7, .7, 5 if front else 4):
            b = np.array([fx + math.sin(a) * .2, .1, fz - math.cos(a) * .24])
            C.cone_spike(n, b, b + nrm([math.sin(a) * .5, -.25, -math.cos(a)]) * .12, .06, hornd, seg=7, flat=1.3, rings=3)
    return C


def main():
    t0 = time.time(); C = build()
    lods = C.build(targets=(150000, 12000)); C.finish(lods)
    save(C, lods, 'cr_triceratops_v1', LEN)
    print(round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
