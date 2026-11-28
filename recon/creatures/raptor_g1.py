"""Sickle-claw raptor v1 for ModelForge (2026-11-27). New pack hunter for the jungle maps; original design (scaly with a quill crest).

Biped rig named like the game's T-rex (body, neck, head, jaw, tail1-3, legRL/RR legs, legFL/FR arms). Built in metres
(about 4.5 m long, hips 1.1 m), Y up, nose -Z, origin on the ground under the hips.

    python recon/creatures/raptor_g1.py
"""
import os, sys, time, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Creature, Ell, Cone, tube, catmull, interp, fbm, cells, s2l, nrm, spine, save, leaf_plate

LEN = 4.5


def build():
    C = Creature('raptor', voxel=.008)
    C.join_k = .035
    C.ao_s = .3
    C.part('body', None, [0, 1.1, 0])
    C.part('neck', 'body', [0, 1.25, -.75])
    C.part('head', 'neck', [0, 1.6, -1.17])
    C.part('jaw', 'head', [0, 1.55, -1.22], loose=True)
    C.part('tail1', 'body', [0, 1.15, .4])
    C.part('tail2', 'tail1', [0, 1.19, 1.2])
    C.part('tail3', 'tail2', [0, 1.2, 1.95])
    for s, n in ((1, 'L'), (-1, 'R')):
        C.part('legR' + n, 'body', [.15 * s, 1.06, .05])
        C.part('legF' + n, 'body', [.17 * s, 1.05, -.6])
    sp = np.array([  # y, z, w, up, down
        [1.26, 2.95, .01, .01, .01],
        [1.22, 2.3, .04, .04, .04],
        [1.2, 1.6, .075, .07, .075],
        [1.18, .95, .13, .12, .13],
        [1.15, .4, .19, .17, .2],
        [1.13, -.05, .23, .2, .26],
        [1.13, -.45, .24, .21, .31],
        [1.2, -.78, .18, .16, .2],
        [1.38, -1.0, .13, .11, .13],
        [1.56, -1.14, .1, .095, .1],
    ])
    pts = np.c_[np.zeros(len(sp)), sp[:, 0], sp[:, 1]]

    def assign(c):
        z = c[2]
        if z > 1.95: return 'tail3'
        if z > 1.2: return 'tail2'
        if z > .42: return 'tail1'
        if z > -.75: return 'body'
        return 'neck'
    spine(C, pts, sp[:, 2], sp[:, 3], sp[:, 4], assign, k=.015, n=8)
    hs = np.array([[1.64, -1.14, .115, .11, .09], [1.635, -1.3, .105, .105, .085], [1.6, -1.45, .088, .09, .07], [1.57, -1.57, .068, .072, .056], [1.555, -1.65, .048, .052, .042]])  # Edgar 2026-11-28: less pointy
    hp = np.c_[np.zeros(len(hs)), hs[:, 0], hs[:, 1]]
    for e in tube(hp, hs[:, 2], hs[:, 3], hs[:, 4], n=6): C.add('head', e, .02)
    for s in (1, -1):
        C.add('head', Ell([.075 * s, 1.705, -1.3], [.035, .022, .06]), .012)               # brow
        C.add('head', Ell([.085 * s, 1.685, -1.29], [.026, .022, .028]), .008, sub=True)   # eye socket
        C.add('head', Ell([.032 * s, 1.6, -1.62], [.012, .01, .018]), .006, sub=True)      # nostril
        C.add('head', Ell([.07 * s, 1.6, -1.2], [.02, .035, .045]), .02)                    # jaw muscle
    js = np.array([[1.55, -1.2, .075, .04, .07], [1.53, -1.4, .066, .035, .06], [1.51, -1.55, .05, .03, .045], [1.5, -1.62, .034, .02, .03]])
    jp = np.c_[np.zeros(len(js)), js[:, 0], js[:, 1]]
    for e in tube(jp, js[:, 2], js[:, 3], js[:, 4], n=6): C.add('jaw', e, .01)
    for s, n in ((1, 'L'), (-1, 'R')):
        L = 'legR' + n; x = .15 * s
        kn = [x + .03 * s, .66, -.12]; an = [x + .03 * s, .28, .14]; ft = [x + .03 * s, .05, -.02]
        C.add(L, Ell([x + .03 * s, .9, .02], [.13, .26, .19]), .04)              # thigh
        C.add(L, Cone([x, 1.06, .05], kn, .14, .08), .04)
        C.add(L, Ell([x + .03 * s, .5, .06], [.07, .14, .07]), .03)               # calf
        C.add(L, Cone(kn, an, .075, .04), .02); C.add(L, Cone(an, ft, .042, .035), .015)
        for dx, tz in ((-.06, -.22), (.05, -.2)):
            C.add(L, Cone([x + .03 * s, .04, -.03], [x + (.03 + dx) * s, .025, tz], .035, .022), .012)
        C.add(L, Cone([x + .03 * s, .05, -.02], [x + .0 * s, .09, -.08], .03, .024), .01)   # raised sickle toe
        A = 'legF' + n; ax = .17 * s
        el = [ax + .07 * s, .86, -.45]; wr = [ax + .08 * s, .9, -.75]
        C.add(A, Cone([ax, 1.05, -.6], el, .07, .045), .02); C.add(A, Cone(el, wr, .042, .03), .012)
        for k, (dy, dz) in enumerate(((-.03, -.12), (-.07, -.1), (-.1, -.06))):
            C.add(A, Cone(wr, [wr[0] + (k - 1) * .02 * s, wr[1] + dy, wr[2] + dz], .02, .012), .006)

    def disp(P):
        return (fbm(P * 12, 3, 5) - .5) * .006 + (fbm(P * 45, 2, 11) - .5) * .0015
    C.disp = disp
    back, belly, stripe, face = s2l(0x8a6a3e), s2l(0xd7c6a0), s2l(0x2e2418), s2l(0x6b3a28)
    mouth = s2l(0x7a3030)

    def paint(V, N, part):
        h = np.clip((N[:, 1] + .05) * 2, 0, 1) ** .8
        if part.startswith('leg'): h = np.clip(h * .6 + .3, 0, 1)
        col = belly[None] * (1 - h[:, None]) + back[None] * h[:, None]
        col = col * (.84 + .32 * fbm(V * 6, 3, 3)[:, None])
        st = np.clip((np.sin(V[:, 2] * 18 + fbm(V * 5, 2, 8) * 3) - .2) * 3, 0, 1) * np.clip(h - .25, 0, 1) * 1.5 * (V[:, 2] > -.95)
        col = col * (1 - st[:, None] * .75) + stripe[None] * st[:, None] * .75
        d1, d2, cid = cells(V * 55, 4)
        col = col * (.8 + .2 * np.clip((d2 - d1) * 3, 0, 1)[:, None]) * (.94 + .12 * cid[:, None])
        if part == 'head':
            m = np.exp(-((np.abs(V[:, 0]) - .08) / .04) ** 2 - ((V[:, 1] - 1.64) / .05) ** 2) * (V[:, 2] < -1.22)
            col = col * (1 - m[:, None] * .6) + face[None] * m[:, None] * .6
        if part in ('head', 'jaw'):
            inner = ((N[:, 1] < -.4) if part == 'head' else (N[:, 1] > .4)) & (np.abs(V[:, 0]) < np.interp(V[:, 2], [-1.65, -1.2], [.03, .065]))
            col[inner] = mouth
        return col
    C.paint = paint
    ivory, claw = s2l(0xd8cba4), s2l(0x1e1a16)
    quill = lambda Vq: np.where((Vq[:, 1] > Vq[:, 1].min() + .6 * np.ptp(Vq[:, 1]))[:, None], s2l(0x2a3e6a)[None], s2l(0x16161c)[None]) * np.ones((len(Vq), 3))
    for s in (1, -1):
        for i, z in enumerate(np.linspace(-1.27, -1.6, 10)):
            w = np.interp(z, hs[::-1, 1], hs[::-1, 2]) * .82; yb = np.interp(z, hs[::-1, 1], hs[::-1, 0] - hs[::-1, 4]) + .015
            C.cone_spike('head', [w * s, yb, z], [w * s, yb - .035, z - .008], .008, ivory, seg=6, rings=3, curve=[0, 0, .3])
        C.eye('head', [.088 * s, 1.685, -1.295], .019, [.85 * s, .15, -.5], iris=0xd9a21a)
        x = .18 * s
        C.cone_spike('legR' + ('L' if s > 0 else 'R'), [x - .0 * s, .1, -.08], [x, .17, -.16], .018, claw, seg=8, curve=[0, -.6, 0], rings=6)  # sickle claw
        for dx, tz in ((-.06, -.22), (.05, -.2)):
            b = np.array([x + dx * s, .02, tz]); C.cone_spike('legR' + ('L' if s > 0 else 'R'), b, b + [0, -.015, -.045], .014, claw, seg=6, curve=[0, -.4, 0])
        wr = np.array([.25 * s, .9, -.75])
        for k, (dy, dz) in enumerate(((-.03, -.12), (-.07, -.1), (-.1, -.06))):
            b = wr + [(k - 1) * .02 * s, dy, dz]
            C.cone_spike('legF' + ('L' if s > 0 else 'R'), b, b + nrm([0, -1, -.3 + .2 * k]) * .06, .012, claw, seg=6, curve=[0, 0, .5])
        # quills fringe along the forearm
        for k in range(6):
            t = k / 5; p = np.array([.24 * s, .86 + .04 * t, -.47 - .26 * t])
            leaf_plate(C, 'legF' + ('L' if s > 0 else 'R'), p, .1 + .04 * t, .035, .006, quill, lean=2.4, splay=s * .2, nu=4, nv=5)
    # quill crest: head, neck and down the back
    crest = [(-1.25, .06), (-1.15, .08), (-1.03, .09), (-.9, .09), (-.75, .08), (-.55, .07), (-.3, .06), (-.05, .05), (.25, .045), (.6, .04)]
    for z, hgt in crest:
        t = np.interp(-z, -sp[:, 1], np.arange(len(sp))); y = interp(sp[:, 0], t); up = interp(sp[:, 3], t)
        if z < -1.1: y, up = 1.63, .1
        part = 'head' if z < -1.15 else assign(np.array([0, y, z]))
        leaf_plate(C, part, [0, y + up - .02, z], hgt * 2.3, .07, .01, quill, lean=.85, nu=4, nv=6)
    return C


def main():
    t0 = time.time(); C = build()
    lods = C.build(targets=(120000, 9000)); C.finish(lods)
    save(C, lods, 'cr_raptor_v1', LEN)
    print(round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
