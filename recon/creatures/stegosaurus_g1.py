"""Plate-back (stegosaur-type) v1 for ModelForge (2026-11-27). New animal for the jungle maps; original design.

Parts named like the game's other dinosaurs (body, neck, head, jaw, tail1-3, legFL/FR/RL/RR); the back plates and tail spikes
ride on the body and tail parts. Built in metres (about 8.5 m long), Y up, nose -Z, origin on the ground under the hips.

    python recon/creatures/stegosaurus_g1.py
"""
import os, sys, time, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Creature, Ell, Cone, tube, catmull, interp, fbm, cells, s2l, nrm, spine, save, leaf_plate

LEN = 8.5


def build():
    C = Creature('stegosaurus', voxel=.022)
    C.join_k = .1
    C.part('body', None, [0, 2.2, .3])
    C.part('neck', 'body', [0, 1.5, -1.95])
    C.part('head', 'neck', [0, 1.04, -2.88])
    C.part('jaw', 'head', [0, .94, -3.0], loose=True)
    C.part('tail1', 'body', [0, 2.15, 1.7])
    C.part('tail2', 'tail1', [0, 1.85, 2.8])
    C.part('tail3', 'tail2', [0, 1.5, 3.7])
    LEG = {'legFL': (.55, 1.45, -1.45), 'legFR': (-.55, 1.45, -1.45), 'legRL': (.6, 2.1, .5), 'legRR': (-.6, 2.1, .5)}
    for n, p in LEG.items(): C.part(n, 'body', p)
    sp = np.array([  # y, z, w, up, down
        [1.3, 4.75, .03, .03, .03],
        [1.42, 4.2, .08, .08, .08],
        [1.62, 3.5, .17, .16, .17],
        [1.9, 2.7, .3, .28, .3],
        [2.2, 1.7, .52, .44, .5],
        [2.4, .6, .82, .55, .9],
        [2.25, -.5, .88, .52, .95],
        [1.85, -1.4, .72, .45, .74],
        [1.45, -2.05, .48, .36, .45],
        [1.22, -2.4, .34, .29, .31],
        [1.08, -2.78, .26, .24, .24],
    ])
    pts = np.c_[np.zeros(len(sp)), sp[:, 0], sp[:, 1]]

    def assign(c):
        z = c[2]
        if z > 3.7: return 'tail3'
        if z > 2.8: return 'tail2'
        if z > 1.7: return 'tail1'
        if z > -1.95: return 'body'
        return 'neck'
    spine(C, pts, sp[:, 2], sp[:, 3], sp[:, 4], assign, k=.05, n=8)
    C.add('body', Ell([0, 1.62, -.2], [.72, .5, 1.1]), .3)
    hs = np.array([[1.04, -2.78, .24, .24, .22], [1.02, -3.13, .22, .22, .18], [.94, -3.48, .16, .17, .14], [.86, -3.73, .09, .1, .1]])
    hp = np.c_[np.zeros(len(hs)), hs[:, 0], hs[:, 1]]
    for e in tube(hp, hs[:, 2], hs[:, 3], hs[:, 4], n=6): C.add('head', e, .03)
    for s in (1, -1):
        C.add('head', Ell([.17 * s, 1.15, -3.03], [.07, .05, .1]), .03)                # brow
        C.add('head', Ell([.2 * s, 1.1, -3.05], [.045, .04, .05]), .02, sub=True)     # eye socket
        C.add('head', Ell([.06 * s, .95, -3.65], [.03, .03, .05]), .02, sub=True)     # nostril
    js = np.array([[.9, -2.93, .2, .1, .15], [.86, -3.33, .15, .08, .1], [.82, -3.68, .07, .05, .06]])
    jp = np.c_[np.zeros(len(js)), js[:, 0], js[:, 1]]
    for e in tube(jp, js[:, 2], js[:, 3], js[:, 4], n=6): C.add('jaw', e, .02)
    for n, (x, y, z) in LEG.items():
        s = 1 if x > 0 else -1
        if n.startswith('legF'):
            el = [x + .08 * s, .85, z + .05]; wr = [x + .06 * s, .28, z - .08]
            C.add(n, Ell([x + .04 * s, 1.15, z], [.26, .42, .3]), .1)
            C.add(n, Cone([x, y, z], el, .25, .17), .1); C.add(n, Cone(el, wr, .16, .12), .05)
            C.add(n, Ell([wr[0], .13, wr[2] - .05], [.17, .13, .19]), .04)
        else:
            kn = [x + .05 * s, 1.25, z - .22]; an = [x + .05 * s, .45, z + .12]
            C.add(n, Ell([x + .06 * s, 1.65, z + .05], [.38, .65, .55]), .14)
            C.add(n, Cone([x, y, z], kn, .36, .22), .12); C.add(n, Cone(kn, an, .22, .15), .05)
            C.add(n, Cone(an, [an[0], .14, an[2] - .2], .15, .16), .04)
            C.add(n, Ell([an[0], .13, an[2] - .26], [.2, .14, .25]), .04)
    # rows of bony knobs along the flanks (character)
    zz, _ = catmull(pts, 10)
    for i, p in enumerate(zz):
        if i % 3 or p[2] > 3.8 or p[2] < -2.4: continue
        t = np.interp(-p[2], -sp[:, 1], np.arange(len(sp))); w = interp(sp[:, 2], t); up = interp(sp[:, 3], t)
        for s in (1, -1):
            C.add(assign(p), Ell([s * w * .62, p[1] + up * .45, p[2]], [.05, .04, .06]), .03)

    def disp(P):
        a = fbm(P * 3.5, 3, 5) - .5; b = fbm(P * 13, 2, 11) - .5
        return a * .018 + b * .005
    C.disp = disp
    back, belly, band = s2l(0x5d6a3c), s2l(0xc2c1a0), s2l(0x3b4526)

    def paint(V, N, part):
        h = np.clip((N[:, 1] + .1) * 1.8, 0, 1) ** .8
        if part.startswith('leg'): h = np.clip(h * .5 + .45, 0, 1)
        col = belly[None] * (1 - h[:, None]) + back[None] * h[:, None]
        col = col * (.84 + .32 * fbm(V * 2, 3, 3)[:, None])
        sp_ = np.clip((fbm(V * np.array([3, 1.2, 1.2]), 3, 14) - .5) * 4, 0, 1) * np.clip(h - .2, 0, 1)
        col = col * (1 - sp_[:, None] * .55) + band[None] * sp_[:, None] * .55
        d1, d2, cid = cells(V * 18, 4)
        return col * (.78 + .22 * np.clip((d2 - d1) * 3, 0, 1)[:, None]) * (.94 + .12 * cid[:, None])
    C.paint = paint

    def plate_col(Vp):
        t = np.clip((Vp[:, 1] - Vp[:, 1].min()) / max(1e-6, np.ptp(Vp[:, 1])), 0, 1)
        base = s2l(0x4a4a2c); mid = s2l(0xb04a22); tip = s2l(0xe0a040)
        c = np.where((t < .35)[:, None], base * (1 - t[:, None] / .35) + mid * (t[:, None] / .35), mid * (1 - (t[:, None] - .35) / .65) + tip * ((t[:, None] - .35) / .65))
        veins = .85 + .15 * np.sin(Vp[:, 2] * 40 + Vp[:, 1] * 25)
        return c * veins[:, None]
    # two staggered rows of plates, tallest over the hips
    zs = np.linspace(-2.45, 3.55, 17)
    for i, z in enumerate(zs):
        t = np.interp(-z, -sp[:, 1], np.arange(len(sp))); y = interp(sp[:, 0], t); up = interp(sp[:, 3], t)
        size = np.exp(-((z - .45) / 1.9) ** 2)
        hgt = .2 + .72 * size; wid = .22 + .62 * size
        s = 1 if i % 2 else -1
        part = assign(np.array([0, y, z]))
        leaf_plate(C, part, [s * .07, y + up - .1, z], hgt, wid, .07 + .04 * size, plate_col, lean=.1, splay=s * .14)
    bone = s2l(0xd7c7a0)
    for z, dx in ((4.05, .5), (4.4, .45)):
        t = np.interp(-z, -sp[:, 1], np.arange(len(sp))); y = interp(sp[:, 0], t)
        for s in (1, -1):
            C.cone_spike('tail3', [s * .05, y + .02, z], [s * .62, y + .32, z + dx * .7], .07, bone, seg=10, curve=[0, .2, .2], rings=6)
    hornd = s2l(0x44392a)
    for n, (x, y, z) in LEG.items():
        s = 1 if x > 0 else -1; front = n.startswith('legF')
        fx = x + (.06 if front else .05) * s; fz = (z - .1) if front else (z + .12 - .27)
        for a in np.linspace(-.6, .6, 5 if front else 3):
            b = np.array([fx + math.sin(a) * .14, .08, fz - math.cos(a) * .17])
            C.cone_spike(n, b, b + nrm([math.sin(a) * .5, -.25, -math.cos(a)]) * .09, .045, hornd, seg=7, flat=1.3, rings=3)
    for s in (1, -1):
        C.eye('head', [.205 * s, 1.1, -3.06], .036, [.9 * s, .1, -.4], iris=0x6a5a1a, pupil='round')
    return C


def main():
    t0 = time.time(); C = build()
    lods = C.build(targets=(140000, 12000)); C.finish(lods)
    save(C, lods, 'cr_stegosaurus_v1', LEN)
    print(round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
