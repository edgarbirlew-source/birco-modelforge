"""Crested pterosaur v1 for ModelForge (2026-11-27). Flying reptile for the skies over the jungle maps; original design.

Gliding pose, wings spread. Parts: body (root, origin at the body's centre, not the ground: it flies), neck, head, jaw,
tail1, wingL / wingR (arm bones, wing finger and the membrane, pivot at the shoulder so the game can flap them),
legRL / legRR (trailing). Built in metres (about 7.5 m wingspan), Y up, nose -Z.

    python recon/creatures/pterosaur_g1.py
"""
import os, sys, time, math
import numpy as np
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Creature, Ell, Cone, tube, catmull, interp, fbm, cells, s2l, nrm, spine, save, leaf_plate

SPAN = 7.5


def resample(P, n):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1)


def build():
    C = Creature('pterosaur', voxel=.008)
    C.join_k = .03; C.ao_s = .3
    C.part('body', None, [0, 0, 0])
    C.part('neck', 'body', [0, .03, -.4])
    C.part('head', 'neck', [0, .12, -.74])
    C.part('jaw', 'head', [0, .08, -.8], loose=True)
    C.part('tail1', 'body', [0, 0, .3])
    for s, n in ((1, 'L'), (-1, 'R')):
        C.part('wing' + n, 'body', [.13 * s, .06, -.25])
        C.part('legR' + n, 'body', [.08 * s, -.05, .22])
    sp = np.array([[-.02, .6, .008, .008, .008], [0, .4, .04, .04, .04], [0, .2, .11, .1, .1], [.0, -.12, .16, .14, .16], [.03, -.3, .14, .13, .12],
                   [.06, -.45, .075, .07, .07], [.1, -.62, .06, .055, .055], [.12, -.74, .065, .06, .055]])
    pts = np.c_[np.zeros(len(sp)), sp[:, 0], sp[:, 1]]
    assign = lambda c: 'tail1' if c[2] > .32 else ('body' if c[2] > -.4 else 'neck')
    spine(C, pts, sp[:, 2], sp[:, 3], sp[:, 4], assign, k=.012, n=8)
    hs = np.array([[.13, -.72, .07, .08, .06], [.1, -.95, .05, .055, .04], [.065, -1.25, .03, .032, .025], [.045, -1.5, .012, .014, .01], [.04, -1.56, .004, .005, .004]])
    hp = np.c_[np.zeros(len(hs)), hs[:, 0], hs[:, 1]]
    for e in tube(hp, hs[:, 2], hs[:, 3], hs[:, 4], n=6): C.add('head', e, .008)
    for s in (1, -1):
        C.add('head', Ell([.055 * s, .175, -.79], [.022, .018, .03]), .006, sub=True)   # eye socket
        C.add('head', Ell([.05 * s, .18, -.77], [.025, .014, .035]), .01)              # brow
    js = np.array([[.08, -.8, .05, .025, .035], [.06, -1.05, .035, .018, .025], [.035, -1.35, .02, .01, .015], [.028, -1.52, .006, .005, .006]])
    jp = np.c_[np.zeros(len(js)), js[:, 0], js[:, 1]]
    for e in tube(jp, js[:, 2], js[:, 3], js[:, 4], n=6): C.add('jaw', e, .006)
    W = {}
    for s, n in ((1, 'L'), (-1, 'R')):
        P = lambda x, y, z: np.array([x * s, y, z])
        sh, el, wr = P(.13, .06, -.25), P(.62, .12, -.12), P(1.22, .12, -.34)
        f1, f2, tip = P(2.2, .08, -.18), P(3.15, .0, .1), P(3.75, -.05, .32)
        w = 'wing' + n
        C.add(w, Ell(P(.2, .05, -.22), [.1, .07, .1]), .03)                   # flight muscle
        C.add(w, Cone(sh, el, .055, .035), .02); C.add(w, Cone(el, wr, .035, .028), .012)
        C.add(w, Ell(wr, [.04, .035, .04]), .01)
        fp, _ = catmull([wr, f1, f2, tip], 6)
        for i in range(len(fp) - 1):
            r = .026 * (1 - i / len(fp)) + .006
            C.add(w, Cone(fp[i], fp[i + 1], r, r * .95), .006)
        C.add(w, Cone(wr, P(1.05, .11, -.5), .012, .006), .006)               # pteroid
        L = 'legR' + n; kn, an, ft = P(.14, -.1, .4), P(.2, -.12, .6), P(.22, -.12, .72)
        C.add(L, Ell(P(.1, -.06, .3), [.04, .04, .08]), .015)
        C.add(L, Cone(P(.08, -.05, .22), kn, .035, .022), .01); C.add(L, Cone(kn, an, .02, .014), .006); C.add(L, Cone(an, ft, .014, .01), .004)
        W[n] = dict(sh=sh, el=el, wr=wr, fp=fp, tip=tip, an=an)

    def disp(P):
        return (fbm(P * 20, 3, 5) - .5) * .003
    C.disp = disp
    back, belly, face = s2l(0x6a4a30), s2l(0xcdb896), s2l(0x3a2c22)

    def paint(V, N, part):
        h = np.clip((N[:, 1] + .1) * 1.8, 0, 1) ** .8
        col = belly[None] * (1 - h[:, None]) + back[None] * h[:, None]
        col = col * (.82 + .36 * fbm(V * 14, 3, 3)[:, None])        # fuzz: soft blotchy coat
        fz = fbm(V * 90, 2, 6); col = col * (.85 + .3 * fz[:, None])
        if part in ('head', 'jaw'):
            bk = V[:, 2] < -1.0
            col[bk] = col[bk] * .4 + s2l(0xc8a050) * .6                       # pale beak
        return col
    C.paint = paint
    # membranes: leading edge (body side -> arm -> wing finger -> tip), trailing edge (tip -> ankle), slight billow
    for s, n in ((1, 'L'), (-1, 'R')):
        Wn = W[n]; side = np.array([s, 1, 1.])
        LE = resample(np.vstack([np.array([.1 * s, .04, -.2]), Wn['el'], Wn['wr'], Wn['fp'][1:]]), 48)
        TEc = np.array([[3.75, -.05, .32], [3.1, -.04, .5], [2.2, -.03, .62], [1.3, -.04, .7], [.6, -.07, .62], [.22, -.12, .58], [.12, -.06, .3], [.1, .0, -.1]]) * side
        TEs, _ = catmull(TEc, 8); TE = resample(TEs, 48)[::-1]
        nv = 14; V = []; Cc = []
        for i in range(48):
            for j in range(nv + 1):
                v = j / nv; p = LE[i] * (1 - v) + TE[i] * v
                span = np.linalg.norm(LE[i] - TE[i]); p = p + np.array([0, -.06 * span * math.sin(math.pi * v), 0])
                V.append(p)
                vein = .82 + .18 * abs(math.sin(i * .9 + v * 2))
                rim = 1 - .35 * max(0, v - .8) / .2
                base = s2l(0x8a5a3a) * (1 - v) + s2l(0xb07a4a) * v
                Cc.append(base * vein * rim)
        F = []
        for i in range(47):
            for j in range(nv):
                a = i * (nv + 1) + j; b = a + 1; c = a + nv + 1; d = c + 1
                F += [[a, c, b], [b, c, d]] if s > 0 else [[a, b, c], [b, d, c]]
        m = trimesh.Trimesh(np.array(V), np.array(F), process=False)
        C.add_hard('wing' + n, 'membrane', m.vertices, m.faces, np.array(Cc), N=m.vertex_normals.copy())
    claw = s2l(0x241e18)
    crest = lambda Vq: (s2l(0xb8321e) * (1 - np.clip((Vq[:, 2] + .6) / .5, 0, 1))[:, None] + s2l(0xf0b030) * np.clip((Vq[:, 2] + .6) / .5, 0, 1)[:, None])
    leaf_plate(C, 'head', [0, .17, -.82], .62, .22, .012, crest, lean=1.3, nu=8, nv=12)
    for s, n in ((1, 'L'), (-1, 'R')):
        C.eye('head', [.058 * s, .175, -.792], .016, [.9 * s, .1, -.4], iris=0xe0a020)
        wr = W[n]['wr']
        for k in range(3):
            b = wr + np.array([.02 * s * k, -.02, -.04 - .015 * k])
            C.cone_spike('wing' + n, b, b + nrm([0, -.4, -1]) * .05, .008, claw, seg=6, curve=[0, -.6, 0])
        ft = np.array([.22 * s, -.12, .72])
        for k in range(4):
            b = ft + np.array([(k - 1.5) * .012 * s, 0, .02]); C.cone_spike('legR' + n, b, b + [0, -.02, .05], .006, claw, seg=5)
    return C


def main():
    t0 = time.time(); C = build()
    lods = C.build(targets=(100000, 8000)); C.finish(lods)
    save(C, lods, 'cr_pterosaur_v1', SPAN, axis=0)
    print(round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
