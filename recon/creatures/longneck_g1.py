"""Long-neck (sauropod) v1 for ModelForge (2026-11-27), replaces the game's code-sculpted stand-in (car-game src/dinobody.js).

Same rig as the game (car-game src/dinos.js SPECIES.longneck): body, neck, head, jaw, tail1-3, legFL/FR/RL/RR with the same
pivots; straight column legs with the knee (y -1.6/-1.7) and ankle (y -3.55/-3.6) where the game's walk bends them, sole at
-4.5 in leg space. Built in rig units (the game scales it to 40 m by its length); the Workbench copy is in metres.
Colours keep the game's identity (back 0x47535a, belly 0xa89c80, mottle 0x76823a). Original design, no film or brand look.

    python recon/creatures/longneck_g1.py
"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Creature, Ell, Cone, tube, catmull, interp, fbm, cells, s2l, nrm, spine, save

LEN = 40.0


def build():
    C = Creature('longneck', voxel=.04)
    C.join_k = .16
    C.part('body', None, [0, 4.6, 0])
    C.part('neck', 'body', [0, 5.15, -3.5])
    C.part('head', 'neck', [0, 13.55, -6.6])
    C.part('jaw', 'head', [0, 13.35, -6.7], loose=True)
    C.part('tail1', 'body', [0, 4.7, 2.2])
    C.part('tail2', 'tail1', [0, 3.9, 5.6])
    C.part('tail3', 'tail2', [0, 3.1, 9.2])
    LEGS = {'legFL': (1.15, -2.7), 'legFR': (-1.15, -2.7), 'legRL': (1.2, 1.3), 'legRR': (-1.2, 1.3)}
    for n, (x, z) in LEGS.items(): C.part(n, 'body', [x, 4.5, z])

    # spine: tail tip -> hips -> barrel -> shoulders -> up the neck to the back of the head
    sp = np.array([  # x(=0), y, z, half width, up, down
        [3.25, 13.15, .03, .03, .03],
        [3.0, 11.6, .14, .13, .13],
        [3.2, 9.3, .32, .3, .3],
        [3.65, 7.4, .52, .48, .5],
        [4.1, 5.6, .78, .72, .74],
        [4.6, 3.9, 1.12, 1.0, 1.05],
        [4.95, 2.3, 1.55, 1.25, 1.35],
        [5.3, .7, 1.98, 1.35, 1.75],
        [5.45, -1.0, 2.1, 1.4, 1.95],
        [5.45, -2.6, 1.85, 1.35, 1.7],
        [5.6, -3.7, 1.45, 1.15, 1.25],
        [6.6, -4.75, 1.05, .9, .95],
        [8.1, -5.55, .8, .72, .75],
        [9.9, -6.15, .62, .58, .6],
        [11.7, -6.45, .5, .48, .5],
        [13.1, -6.55, .42, .42, .44],
        [13.65, -6.55, .4, .4, .42],
    ])
    pts = np.c_[np.zeros(len(sp)), sp[:, 0], sp[:, 1]]

    def assign(c):
        z, y = c[2], c[1]
        if z > 9.2: return 'tail3'
        if z > 5.6: return 'tail2'
        if z > 2.25: return 'tail1'
        if z > -3.55 and y < 6.0: return 'body'
        return 'neck'
    spine(C, pts, sp[:, 2], sp[:, 3], sp[:, 4], assign, k=.08, n=8)
    # shoulder and hip masses, belly
    for s in (1, -1):
        C.add('body', Ell([1.1 * s, 5.2, -2.6], [.85, 1.2, 1.1]), .5)
        C.add('body', Ell([1.15 * s, 5.0, 1.35], [.9, 1.25, 1.2]), .5)
    C.add('body', Ell([0, 3.85, -.6], [1.55, .9, 2.0]), .6)
    # throat: a soft dewlap under the neck and low crest bumps along the top of the neck and back
    zz, _ = catmull(pts, 12)
    for i, p in enumerate(zz):
        if i % 3: continue
        t = np.interp(-p[2], -sp[:, 1], np.arange(len(sp)))
        up = interp(sp[:, 3], t)
        if p[2] < 12 and p[2] > -6.4:
            C.add(assign(p), Ell([0, p[1] + up * .95, p[2]], [.12 + up * .08, .08 + up * .05, .25]), .1)
    # head: small, long snout with a raised nasal arch over the eyes
    hs = np.array([  # y, z, w, up, down
        [13.5, -6.35, .46, .44, .42],
        [13.62, -6.85, .44, .5, .36],
        [13.55, -7.35, .38, .4, .3],
        [13.42, -7.85, .29, .29, .24],
        [13.36, -8.1, .2, .2, .17],
    ])
    hp = np.c_[np.zeros(len(hs)), hs[:, 0], hs[:, 1]]
    for e in tube(hp, hs[:, 2], hs[:, 3], hs[:, 4], n=6): C.add('head', e, .05)
    C.add('head', Ell([0, 13.96, -7.0], [.27, .2, .58]), .22)               # nasal arch: low ridge sloping into the snout
    for s in (1, -1):
        C.add('head', Ell([.36 * s, 13.82, -6.6], [.075, .06, .1]), .04, sub=True)   # eye socket
        C.add('head', Ell([.38 * s, 13.95, -6.55], [.11, .07, .16]), .06)         # brow
        C.add('head', Ell([.13 * s, 14.13, -7.05], [.07, .05, .1]), .03, sub=True)   # nostril on top of the arch
    js = np.array([[13.32, -6.45, .4, .14, .24], [13.28, -7.1, .36, .12, .2], [13.2, -7.7, .28, .1, .15], [13.2, -8.02, .2, .08, .1]])
    jp = np.c_[np.zeros(len(js)), js[:, 0], js[:, 1]]
    for e in tube(jp, js[:, 2], js[:, 3], js[:, 4], n=6): C.add('jaw', e, .04)
    # legs: thick columns, slightly bent wrist/ankle, elephant feet with toenails
    for n, (x, z) in LEGS.items():
        front = n.startswith('legF'); s = 1 if x > 0 else -1
        kn = 2.8 if front else 2.9; an = .95 if front else .9
        C.add(n, Ell([x + .05 * s, 4.3, z], [.8, 1.3, .95 if not front else .85]), .35)         # upper leg muscle
        C.add(n, Cone([x, 4.6, z], [x, kn, z + (0 if front else .05)], .78, .56), .25)
        C.add(n, Cone([x, kn, z], [x, an, z], .55, .44), .15)
        C.add(n, Cone([x, an, z], [x, .5, z - .06], .5, .5), .1)
        C.add(n, Ell([x, .4, z - .1], [.6, .4, .62]), .1)                                       # foot
    def disp(P):
        a = fbm(P * np.array([1.4, 1.4, 1.0]), 3, 5) - .5
        b = fbm(P * 6.0, 2, 11) - .5
        return a * .05 + b * .012
    C.disp = disp

    back, belly, mott = s2l(0x47535a), s2l(0xa89c80), s2l(0x76823a)
    band = s2l(0x2f383d)

    def paint(V, N, part):
        h = np.clip((N[:, 1] + .1) * 1.8, 0, 1) ** .8
        if part.startswith('leg'): h = np.clip(h * .5 + .45, 0, 1)
        col = belly[None] * (1 - h[:, None]) + back[None] * h[:, None]
        col = col * (.84 + .32 * fbm(V * .9, 3, 3)[:, None])
        mot = np.clip((fbm(V * 1.6, 3, 21) - .55) * 3.5, 0, 1) * h
        col = col * (1 - mot[:, None] * .45) + mott[None] * mot[:, None] * .45
        bd = np.clip((np.sin(V[:, 2] * 1.3 + V[:, 1] * .9 + fbm(V * .8, 2, 8) * 3) - .45) * 3, 0, 1) * np.clip(h - .3, 0, 1) * 1.3
        col = col * (1 - bd[:, None] * .6) + band[None] * bd[:, None] * .6
        d1, d2, cid = cells(V * (7 if part != 'head' else 12), 4)
        col = col * (.8 + .2 * np.clip((d2 - d1) * 3, 0, 1)[:, None]) * (.94 + .12 * cid[:, None])
        if part.startswith('leg'):  # wrinkled, darker lower legs
            col = col * (1 - .25 * np.clip((1.6 - V[:, 1]) / 1.4, 0, 1))[:, None]
        return col
    C.paint = paint

    nail = s2l(0x3a3328); tooth = s2l(0xd7caa6)
    for n, (x, z) in LEGS.items():
        s = 1 if x > 0 else -1
        for a in np.linspace(-.9, .9, 4 if n.startswith('legF') else 3):
            b = np.array([x + np.sin(a) * .55, .22, z - .12 - np.cos(a) * .6])
            d = nrm([np.sin(a) * .5, -.2, -np.cos(a)])
            C.cone_spike(n, b - d * .05, b + d * .18, .14, nail, seg=8, flat=1.3, rings=3)
    for s in (1, -1):
        for z in np.linspace(-7.3, -8.0, 6):
            w = np.interp(z, hs[::-1, 1], hs[::-1, 2]) * .82
            yb = np.interp(z, hs[::-1, 1], hs[::-1, 0] - hs[::-1, 4]) + .1
            C.cone_spike('head', [w * s, yb, z], [w * s, yb - .13, z - .01], .03, tooth, seg=6, rings=3)
        C.eye('head', [.38 * s, 13.82, -6.62], .055, [.85 * s, .1, -.5], iris=0x6b4a1c, pupil='round')
    return C


def main():
    t0 = time.time(); C = build()
    lods = C.build(targets=(180000, 14000)); C.finish(lods)
    save(C, lods, 'cr_longneck_v1', LEN)
    print(round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
