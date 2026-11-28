"""T-rex v1 for ModelForge (2026-11-27), replaces the game's code-sculpted stand-in (car-game src/dinobody.js).

Same rig as the game (car-game src/dinos.js SPECIES.trex): parts body, neck, head, jaw, tail1-3, legRL/RR (legs),
legFL/FR (the small arms), pivots at the same points, knee and ankle where the game's walk cycle bends them
(JOINTS.trex: knee y -.95 z -.42, ankle y -2.45 z .28, sole -3.8 in leg space). Built in the rig's units (the game
scales the animal to 14 m by its length); the Workbench copy is scaled to metres. Nose -Z, Y up, origin on the ground
under the hips. Colours keep the game's identity (back 0x4b4a28, belly 0x9c8a5a, mottle 0x2a2c16).

    python recon/creatures/trex_g1.py
"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Creature, Ell, Cone, tube, catmull, interp, fbm, cells, s2l, nrm, smin

LEN = 14.0


from ckit import spine as spine_tube, save


def build():
    C = Creature('trex', voxel=.028)
    C.join_k = .10
    C.part('body', None, [0, 3.9, 0])
    C.part('neck', 'body', [0, 4.7, -3.0])
    C.part('head', 'neck', [0, 5.25, -4.3])
    C.part('jaw', 'head', [0, 4.95, -4.4], loose=True)
    C.part('tail1', 'body', [0, 4.0, 1.3])
    C.part('tail2', 'tail1', [0, 4.25, 3.7])
    C.part('tail3', 'tail2', [0, 4.12, 6.3])
    for s, n in ((1, 'L'), (-1, 'R')):
        C.part('leg' + 'R' + n, 'body', [.95 * s, 3.8, .3])
        C.part('leg' + 'F' + n, 'body', [.6 * s, 3.95, -2.85])

    # ---- spine: tail tip -> hips -> chest -> neck (one smooth tube, split into parts by position)
    sp = np.array([  # z, y, half width, up, down
        [8.85, 4.05, .03, .03, .03],
        [7.6, 4.22, .15, .14, .14],
        [6.3, 4.3, .28, .25, .25],
        [5.0, 4.3, .42, .36, .37],
        [3.7, 4.22, .58, .48, .52],
        [2.4, 4.17, .78, .62, .70],
        [1.2, 4.1, .98, .74, .86],
        [.2, 4.16, 1.12, .8, 1.0],
        [-1.1, 4.14, 1.22, .82, 1.06],
        [-2.1, 4.3, 1.1, .8, 1.12],
        [-2.95, 4.65, .95, .78, .95],
        [-3.6, 5.05, .88, .72, .85],
        [-4.15, 5.4, .82, .66, .7],
    ])
    pts = np.c_[np.zeros(len(sp)), sp[:, 1], sp[:, 0]]

    def assign(c):
        z = c[2]
        if z > 6.3: return 'tail3'
        if z > 3.7: return 'tail2'
        if z > 1.35: return 'tail1'
        if z > -2.95: return 'body'
        return 'neck'
    spine_tube(C, pts, sp[:, 2], sp[:, 3], sp[:, 4], assign, k=.05, n=7)
    # dorsal ridge: a row of low knobbly osteoderms along the back and tail (character, not smooth)
    zz, _ = catmull(pts, 14)
    for i, p in enumerate(zz):
        if p[2] > 8.2 or p[2] < -3.9 or i % 2: continue
        up = interp(sp[::-1, 3], np.interp(p[2], sp[::-1, 0], np.arange(len(sp))))
        r = .06 + .07 * min(1, up / .7)
        C.add(assign(p), Ell([0, p[1] + up * .96, p[2]], [r * .8, r * .7, r * 1.3]), .04)
    # belly / ribcage hint and hip muscle masses
    C.add('body', Ell([0, 3.55, -1.4], [.8, .55, 1.1]), .35)
    # ---- head: deep boxy skull, brow horns, cheek bosses, nasal crest
    # Edgar 2026-11-28: head "fatter and girthier and less pointed": deep, broad skull, blunt rounded snout, deep jaw
    hs = np.array([  # z, y, w, up, down
        [-4.05, 5.55, .9, .66, .5],
        [-4.6, 5.6, .86, .66, .48],
        [-5.2, 5.52, .74, .6, .44],
        [-5.75, 5.4, .6, .52, .4],
        [-6.15, 5.28, .48, .44, .36],
        [-6.38, 5.22, .36, .34, .3],
    ])
    hp = np.c_[np.zeros(len(hs)), hs[:, 1], hs[:, 0]]
    for e in tube(hp, hs[:, 2], hs[:, 3], hs[:, 4], n=6):
        C.add('head', e, .07)
    for s in (1, -1):
        C.add('head', Ell([.62 * s, 6.1, -4.75], [.18, .1, .34]), .08)                         # heavy brow ridge over the eye
        C.add('head', Ell([.78 * s, 5.3, -4.35], [.14, .25, .36]), .1)                         # cheek (jugal) boss
        C.add('head', Ell([.72 * s, 5.92, -4.8], [.09, .07, .11]), .04, sub=True)              # eye socket under the brow
        C.add('head', Ell([.25 * s, 5.42, -6.42], [.07, .06, .1]), .03, sub=True)              # nostril
        for z in np.linspace(-5.2, -6.1, 4):                                                    # rough nasal ridges
            y = np.interp(z, hs[::-1, 0], hs[::-1, 1] + hs[::-1, 3])
            C.add('head', Ell([.16 * s, y - .03, z], [.07, .04, .14]), .06)
    # ---- jaw (separate so the game can open it): deep, curved lower edge
    js = np.array([[-4.2, 4.98, .6, .2, .55], [-4.8, 4.98, .6, .2, .52], [-5.5, 4.98, .52, .18, .44], [-6.05, 5.0, .4, .16, .34], [-6.33, 5.02, .28, .14, .25]])
    jp = np.c_[np.zeros(len(js)), js[:, 1], js[:, 0]]
    for e in tube(jp, js[:, 2], js[:, 3], js[:, 4], n=6):
        C.add('jaw', e, .06)
    # ---- legs: drumstick thigh, calf, long shin, metatarsus, three toes
    for s, n in ((1, 'L'), (-1, 'R')):
        L = 'legR' + n; x = .95 * s
        C.add(L, Ell([x + .1 * s, 3.35, .25], [.62, 1.08, .88]), .16)            # thigh
        C.add(L, Cone([x, 3.9, .3], [x, 2.85, -.12], .85, .46), .2)
        C.add(L, Ell([x, 2.3, .4], [.38, .62, .38]), .12)                         # calf
        C.add(L, Cone([x, 2.85, -.12], [x, 1.35, .58], .45, .26), .1)             # shin
        C.add(L, Cone([x, 1.35, .58], [x, .3, -.22], .25, .19), .06)              # metatarsus
        C.add(L, Ell([x, .24, -.25], [.34, .22, .34]), .06)                       # foot pad
        for dx, tz in ((-.24, -1.0), (0, -1.12), (.24, -.98)):
            C.add(L, Cone([x, .2, -.3], [x + dx * s, .1, tz], .16, .09), .05)
            C.add(L, Ell([x + dx * s * .6, .1, -.3 + (tz + .3) * .6], [.09, .08, .1]), .03)  # knuckle pad
        C.add(L, Cone([x, .45, -.05], [x + .05 * s, .3, .35], .06, .04), .03)     # dew claw
        # arm: tiny but muscular
        A = 'legF' + n; ax = .6 * s
        C.add(A, Cone([ax, 3.95, -2.85], [ax + .18 * s, 3.5, -3.05], .22, .15), .08)
        C.add(A, Cone([ax + .18 * s, 3.5, -3.05], [ax + .14 * s, 3.33, -3.48], .14, .09), .05)
        for dx in (-.04, .05):
            C.add(A, Cone([ax + .14 * s, 3.33, -3.48], [ax + (.14 + dx) * s, 3.2, -3.66], .055, .035), .02)

    # skin: big folds and fine wrinkles (in the shape itself, so they catch light)
    def disp(P):
        a = fbm(P * np.array([2.2, 2.2, 1.4]), 3, 5) - .5
        b = fbm(P * 9.0, 2, 11) - .5
        neckfold = np.exp(-((P[:, 2] + 3.4) / .35) ** 2) * (P[:, 1] < 4.9) * np.sin(P[:, 1] * 22) * .012
        return a * .035 + b * .008 + neckfold
    C.disp = disp

    back, belly, mott = s2l(0x4b4a28), s2l(0x9c8a5a), s2l(0x2a2c16)
    stripe = s2l(0x33301a); brow = s2l(0x6a4a2a); mouth = s2l(0x6b2f2a)

    def paint(V, N, part):
        h = np.clip((N[:, 1] + .05) * 2.0, 0, 1) ** .8                                   # up-facing = back colour
        if part in ('legRL', 'legRR', 'legFL', 'legFR'): h = np.clip(h + .15 * np.clip((1.6 - V[:, 1]) / 1.2, 0, 1), 0, 1)
        col = belly[None] * (1 - h[:, None]) + back[None] * h[:, None]
        n1 = fbm(V * 1.3, 3, 3)
        col = col * (.82 + .36 * n1[:, None])
        mot = np.clip((fbm(V * 2.6, 3, 21) - .55) * 4, 0, 1) * h
        col = col * (1 - mot[:, None] * .65) + mott[None] * mot[:, None] * .65
        # transverse stripes over back and tail
        st = np.clip((np.sin(V[:, 2] * 2.4 + fbm(V * 1.7, 2, 8) * 3.0) - .35) * 3, 0, 1) * np.clip(h - .35, 0, 1) * 1.5
        st *= (V[:, 2] > -3.2)
        col = col * (1 - st[:, None] * .8) + stripe[None] * st[:, None] * .8
        # scales: cells with darker edges, bigger on the back
        d1, d2, cid = cells(V * (11 if part != 'head' else 15), 4)
        edge = np.clip((d2 - d1) * 3.2, 0, 1)
        col = col * (.78 + .22 * edge[:, None]) * (.94 + .12 * cid[:, None])
        if part == 'head':
            bz = np.exp(-(((np.abs(V[:, 0]) - .64) / .22) ** 2 + ((V[:, 1] - 6.08) / .18) ** 2 + ((V[:, 2] + 4.8) / .38) ** 2))
            col = col * (1 - bz[:, None] * .25) + brow[None] * bz[:, None] * .25
        if part in ('head', 'jaw'):
            lip = ((N[:, 1] < -.5) if part == 'head' else (N[:, 1] > .5)) & (V[:, 2] > -6.2)
            inner = lip & (np.abs(V[:, 0]) < np.interp(V[:, 2], [-6.5, -4.2], [.22, .62]))
            col[inner] = mouth * (.7 + .3 * fbm(V[inner] * 6, 2, 2))[:, None]
        return col
    C.paint = paint

    # ---- hard pieces: teeth, claws, eyes
    ivory = s2l(0xc9b688); claw = s2l(0x2b2620)
    for s in (1, -1):
        rng = np.random.default_rng(7 if s > 0 else 8)
        for i, z in enumerate(np.linspace(-4.65, -6.25, 12) + rng.uniform(-.04, .04, 12)):
            w = np.interp(z, hs[::-1, 0], hs[::-1, 2]) * .84
            yb = np.interp(z, hs[::-1, 0], hs[::-1, 1] - hs[::-1, 4]) + .16
            ln = (.22 + .08 * np.sin(np.pi * (i + 2.5) / 14)) * rng.uniform(.85, 1.12)
            C.cone_spike('head', [w * s, yb, z], [w * s * 1.02, yb - ln, z - .03], .05 + .02 * ln / .3, ivory, seg=8, curve=[0, 0, .25], flat=.65)
        for i, z in enumerate(np.linspace(-4.75, -6.15, 10)):
            w = np.interp(z, js[::-1, 0], js[::-1, 2]) * .78
            yb = np.interp(z, js[::-1, 0], js[::-1, 1] + js[::-1, 3]) - .08
            C.cone_spike('jaw', [w * s, yb, z], [w * s, yb + .16, z - .02], .04, ivory, seg=6, flat=.6)
        x = .95 * s
        for dx, tz in ((-.24, -1.0), (0, -1.12), (.24, -.98)):
            b = np.array([x + dx * s, .1, tz]); d = nrm(np.array([dx * s * .3, -.05, -1.0]))
            C.cone_spike('legR' + ('L' if s > 0 else 'R'), b + d * .02, b + d * .32 + [0, -.08, 0], .075, claw, seg=8, curve=[0, -.4, 0], flat=.75)
        ax = .6 * s
        for dx in (-.04, .05):
            b = np.array([ax + (.14 + dx) * s, 3.2, -3.66])
            C.cone_spike('legF' + ('L' if s > 0 else 'R'), b, b + [0, -.13, -.1], .035, claw, seg=6, curve=[0, -.3, .2])
        C.eye('head', [.72 * s, 5.92, -4.82], .07, [.55 * s, .12, -.83], iris=0xc98a18)
    return C


def main():
    t0 = time.time(); C = build()
    lods = C.build(targets=(160000, 14000)); C.finish(lods)
    save(C, lods, 'cr_trex_v1', LEN)
    print(round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
