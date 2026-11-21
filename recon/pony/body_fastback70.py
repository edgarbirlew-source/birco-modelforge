"""'70 fastback look-alike (Edgar's favourite; his 1970 Mach 1 Twister photo, upload 26353939). Sculpted volume body.

Published size of the real car (used for proportions only): L 4.80, W 1.82, H 1.28, wheelbase 2.74, track 1.49.
Look-alike only: no names, emblems, badges or lettering anywhere.
"""
import numpy as np
from .field import tab, sstep
from .ponybody import Body

SPEC = dict(L=4.80, W=1.84, H=1.30, FA=0.95, RA=3.69, AZ=0.335, TYRE_R=0.335, ARCH_R=(0.385, 0.39), TRACK=1.50, tris=72000)
GR = dict(hw=0.70, z0=0.53, z1=0.80, back=0.15, r=0.035)        # grille opening under the hood brow
TR = dict(hw=0.775, z0=0.62, z1=0.875, back=4.735, r=0.02)        # recessed tail panel


def keys():
    K = dict(SPEC=SPEC, GR=GR, TR=TR)
    K['ZB'] = tab([[0.0, 0.40], [0.08, 0.31], [0.25, 0.25], [0.6, 0.22], [4.2, 0.22], [4.55, 0.28], [4.8, 0.40]])
    K['ZC'] = tab([[0.0, 0.70], [0.6, 0.68], [1.5, 0.665], [2.6, 0.675], [3.05, 0.69], [3.35, 0.74], [3.7, 0.77], [4.3, 0.775], [4.8, 0.77]])
    K['HW'] = tab([[0.0, 0.80], [0.12, 0.86], [0.5, 0.885], [1.2, 0.893], [2.0, 0.885], [2.8, 0.888], [3.4, 0.905], [3.9, 0.912], [4.5, 0.902], [4.8, 0.875]])
    K['ZS'] = tab([[0.0, 0.835], [0.5, 0.85], [1.0, 0.862], [1.7, 0.878], [2.5, 0.88], [3.1, 0.895], [3.6, 0.93], [4.1, 0.95], [4.6, 0.965], [4.8, 0.97]])
    K['LEAN_UP'] = tab([[0.0, 0.035], [1.5, 0.045], [2.5, 0.05], [3.6, 0.06], [4.8, 0.05]])
    K['TUCK'] = tab([[0.0, 0.05], [1.0, 0.085], [2.0, 0.10], [3.0, 0.095], [4.8, 0.07]])
    K['ZD'] = tab([[0.0, 0.82], [0.4, 0.835], [1.0, 0.855], [1.7, 0.88], [2.5, 0.89], [3.5, 0.92], [4.1, 0.95], [4.6, 0.965], [4.8, 0.97]])
    K['ZR'] = tab([[1.66, 0.81], [1.80, 0.905], [2.05, 1.08], [2.38, 1.258], [2.65, 1.285], [2.95, 1.272], [3.3, 1.205], [3.7, 1.125], [4.1, 1.055], [4.45, 1.0], [4.62, 0.985], [4.78, 0.97]])
    K['WC'] = tab([[1.55, 0.78], [1.9, 0.765], [2.4, 0.75], [3.0, 0.76], [3.6, 0.80], [4.2, 0.84], [4.78, 0.85]])
    K['WR'] = tab([[1.55, 0.60], [2.4, 0.60], [3.0, 0.61], [3.6, 0.66], [4.2, 0.74], [4.78, 0.79]])
    K['cab_u'] = (1.55, 4.80)
    K['nose_u'] = lambda ay, z: 0.055 * sstep((0.52 - z) / 0.2) + 0.09 * sstep((ay - 0.70) / 0.22) ** 1.6 + 0.02 * sstep((z - 0.79) / 0.03)
    K['tail_u'] = lambda ay, z: 4.80 - 0.05 * sstep((0.6 - z) / 0.22) - 0.12 * sstep((ay - 0.74) / 0.18) ** 1.8
    K['recess'] = [
        ((GR['back'] / 2 - 0.05, 0, (GR['z0'] + GR['z1']) / 2), (GR['back'] / 2 + 0.05, GR['hw'], (GR['z1'] - GR['z0']) / 2), GR['r'], 0.012),   # grille
        ((0.0, 0.81, 0.665), (0.06, 0.04, 0.065), 0.012, 0.006),                                                                                  # fender-tip vents
        (((TR['back'] + 4.9) / 2, 0, (TR['z0'] + TR['z1']) / 2), ((4.9 - TR['back']) / 2, TR['hw'], (TR['z1'] - TR['z0']) / 2), TR['r'], 0.008),  # tail panel
    ]
    K['glass'] = dict(ws_u=(1.81, 2.40), ws_z=0.92, ws_in=0.075, rw_u=(3.0, 4.36), rw_hw=(0.50, 0.56), rw_z=0.99,
                      side=[[[2.0, 0.915], [2.40, 1.212], [2.93, 1.228], [2.98, 0.92]], [[3.05, 0.925], [3.05, 1.205], [3.3, 1.17], [3.62, 0.95]]])
    ZC = K['ZC']
    K['paint_rules'] = [
        ('livery_stripe', lambda u, ay, z, nu, ny, nz: (u < 1.70) & (nz > 0.55) & (ay < 0.36) & (z > 0.75)),                                   # matte hood centre
        ('livery_stripe', lambda u, ay, z, nu, ny, nz: (np.abs(ny) > 0.35) & (u > 0.18) & (u < 4.62) & (z < ZC(u) - 0.012) & (z > ZC(u) - 0.075)),  # side stripe
    ]
    K['late_rules'] = [
        ('grille_mesh', lambda u, ay, z, nu, ny, nz: (u > 0.075) & (u < GR['back'] + 0.02) & (ay < GR['hw'] - 0.004) & (z > GR['z0'] + 0.004) & (z < GR['z1'] - 0.004) & (nu < 0.2)),
        ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u > TR['back'] - 0.01) & (ay < TR['hw'] - 0.003) & (z > TR['z0'] + 0.003) & (z < TR['z1'] - 0.003)),
        ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u < 0.09) & (ay > 0.775) & (ay < 0.845) & (z > 0.605) & (z < 0.725)),
    ]
    return K


B = Body(keys())
field, classify, K = B.field, B.classify, B.K
for _k, _v in K.items():
    if _k.isupper(): globals()[_k] = _v
SIDE_GLASS, QTR_GLASS = K['glass']['side']
