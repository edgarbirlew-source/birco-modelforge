"""Batch 2 animals (2026-11-28): arctic and forest. Built with mammal.build_mammal; one spec per animal.

    python recon/creatures/batch2.py [name ...]
"""
import os, sys, time, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ckit import Ell, Cone, s2l, nrm, save
from mammal import build_mammal, antler_branch

SPECS = {
    'polar_bear': dict(name='polar_bear', len=1.3, hip=1.3, shoulder=1.26, width=.46, depth=.54, belly=.25, neck_len=.55, neck_angle=8, neck_w=.6,
                       head_len=.36, head_w=.4, muzzle_w=.55, head_drop=14, ear=.32, ear_shape='round', ear_out=.8, cheek=1, tail=.07, tail_w=.25, leg='bear', leg_w=.44, leg_x=.55,
                       shag=.7, fur_scale=9, voxel=.011, total=2.5,
                       colors=dict(back=0xece6d4, belly=0xd9cfb8, legs=0xd8cdb2, snout=0xe2dac6, nose=0x111111, hoof=0x22201c, iris=0x1a1008)),
}


def _antlers(beam, tines, A, r0, r1, col):
    """Antlers from points in a head frame (x out to the side, y up, z back), A = metres per unit."""
    def f(C, g):
        hd = g['hdir'].copy(); hd[1] = 0; back = -nrm(hd); upv = np.array([0, 1., 0])
        for s in (1, -1):
            sd = np.array([s * 1., 0, 0])
            base = g['skull'] + g['up'] * g['hw'] * .75 + sd * g['hw'] * .32 - g['hdir'] * g['hw'] * .15
            P = lambda q: base + (sd * q[0] + upv * q[1] + back * q[2]) * A
            antler_branch(C, 'head', [P(q) for q in beam], r0 * A, r1 * A, col)
            for i, d, rr in tines:
                q0 = np.array(beam[i], float); antler_branch(C, 'head', [P(q0), P(q0 + np.array(d) * .5 + [0, np.linalg.norm(d) * .08, 0]), P(q0 + d)], rr * A, r1 * A * .6, col, n=3)
    return f


ANT = s2l(0xb8a27e)
SPECS['arctic_wolf'] = dict(name='arctic_wolf', len=1.0, hip=.78, shoulder=.8, width=.17, depth=.46, belly=0, neck_len=.42, neck_angle=32, neck_w=.75,
                            head_len=.3, head_w=.62, muzzle_w=.42, head_drop=22, ear=.5, ear_out=.35, cheek=1, tail=.45, tail_w=.55, tail_droop=1.8,
                            leg='paw', leg_w=.42, leg_x=.6, shag=1.0, fur_scale=10, voxel=.007, total=1.75,
                            colors=dict(back=0xe8e4da, belly=0xf4f1ea, legs=0xe2dccd, snout=0xf2eee6, nose=0x161414, hoof=0x2a2622, iris=0xb08a2a))
SPECS['elk'] = dict(name='elk', len=1.7, hip=1.45, shoulder=1.5, width=.34, depth=.5, belly=.3, neck_len=.42, neck_angle=42, neck_w=.62,
                    head_len=.32, head_w=.48, muzzle_w=.5, head_drop=55, ear=.45, ear_out=.7, tail=.05, tail_w=.4,
                    leg='hoof', leg_w=.26, leg_x=.6, shag=.4, fur_scale=9, voxel=.012, total=2.6,
                    colors=dict(back=0xb48c5a, belly=0x5a3e26, legs=0x3e2a1c, cape=0x4e3420, rump=0xe6d2a6, head=0x5a3c24, nose=0x1e1814, hoof=0x1e1a16, iris=0x2a1a0c),
                    antlers=_antlers([(0, 0, 0), (.12, .24, .2), (.24, .48, .5), (.28, .7, .82), (.24, .86, 1.1), (.18, .94, 1.3)],
                                     [(0, (.1, .14, -.42), .032), (1, (.08, .14, -.38), .028), (2, (.06, .34, -.2), .026), (3, (.02, .34, -.08), .024), (4, (.0, .26, -.04), .02)],
                                     1.0, .05, .018, ANT))
SPECS['whitetail_deer'] = dict(name='whitetail_deer', len=1.0, hip=1.02, shoulder=1.0, width=.2, depth=.46, belly=0, countershade=(.45, 2.6), neck_len=.48, neck_angle=45, neck_w=.62,
                               head_len=.3, head_w=.5, muzzle_w=.45, head_drop=50, ear=.7, ear_out=.8, tail=.14, tail_w=.6, tail_droop=.4,
                               leg='hoof', leg_w=.24, leg_x=.6, shag=.25, fur_scale=10, voxel=.008, total=1.9,
                               colors=dict(back=0x9c6c42, belly=0xf2eadc, legs=0x8a5e3a, snout=0xf0e8da, nose=0x141210, hoof=0x1c1814, iris=0x1e140a),
                               antlers=_antlers([(0, 0, 0), (.16, .12, .1), (.32, .24, .02), (.38, .3, -.14), (.32, .34, -.3), (.2, .36, -.38)],
                                                [(1, (.0, .26, -.02), .022), (2, (-.02, .3, .0), .02), (3, (-.02, .24, .0), .018)],
                                                .55, .05, .018, ANT))


def run(name):
    S = SPECS[name]; t0 = time.time()
    C = build_mammal(S)
    lods = C.build(targets=(S.get('tris', 120000), S.get('game', 10000))); C.finish(lods)
    save(C, lods, f'cr_{name}_v1', S['total'])
    print(name, round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(SPECS)): run(n)
