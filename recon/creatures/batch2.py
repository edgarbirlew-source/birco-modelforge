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


def run(name):
    S = SPECS[name]; t0 = time.time()
    C = build_mammal(S)
    lods = C.build(targets=(S.get('tris', 120000), S.get('game', 10000))); C.finish(lods)
    save(C, lods, f'cr_{name}_v1', S['total'])
    print(name, round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(SPECS)): run(n)
