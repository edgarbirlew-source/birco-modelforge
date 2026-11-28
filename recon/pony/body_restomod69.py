"""'69 restomod look-alike (Edgar's photo of a black widebody 1969 fastback build, upload e5f59156). Sculpted volume body,
same family field as the '70 fastback: quad lamps (inner pair in the grille, outer pair in fender pods), blended
flares, lowered on big wheels, big scoops ahead of the rear wheels, raised hood centre. No names, emblems or lettering."""
import numpy as np
from .field import tab, sstep
from .ponybody import Body
from . import body_fastback70 as base

SPEC = dict(L=4.86, W=2.04, H=1.26, FA=0.95, RA=3.69, AZ=0.35, TYRE_R=0.35, ARCH_R=(0.405, 0.415), TRACK=1.68, tris=72000)
GR = dict(hw=0.54, z0=0.52, z1=0.77, back=0.15, r=0.03)
TR = dict(hw=0.78, z0=0.60, z1=0.85, back=4.765, r=0.02)
DZ = -0.025     # sits lower than the stock car


def sh(tb, dz=DZ, du=0.0):
    p = np.array(tb, float); p[:, 1] += dz; p[:, 0] += du; return p.tolist()


def keys():
    K0 = base.keys(); K = dict(K0); K.update(SPEC=SPEC, GR=GR, TR=TR)
    K['ZB'] = tab([[0.0, 0.36], [0.08, 0.26], [0.25, 0.19], [0.6, 0.175], [4.2, 0.175], [4.55, 0.24], [4.86, 0.37]])
    K['ZC'] = tab(sh([[0.0, 0.70], [0.6, 0.68], [1.5, 0.665], [2.6, 0.675], [3.05, 0.69], [3.35, 0.74], [3.7, 0.77], [4.3, 0.775], [4.86, 0.77]]))
    K['ZS'] = tab(sh([[0.0, 0.835], [0.5, 0.85], [1.0, 0.862], [1.7, 0.878], [2.5, 0.88], [3.1, 0.895], [3.6, 0.93], [4.1, 0.95], [4.6, 0.965], [4.86, 0.975]]))
    K['ZD'] = tab(sh([[0.0, 0.82], [0.4, 0.835], [1.0, 0.855], [1.7, 0.88], [2.5, 0.89], [3.5, 0.92], [4.1, 0.95], [4.6, 0.965], [4.86, 0.975]]))
    K['ZR'] = tab(sh([[1.66, 0.81], [1.80, 0.905], [2.05, 1.08], [2.38, 1.245], [2.65, 1.27], [2.95, 1.258], [3.3, 1.195], [3.7, 1.12], [4.1, 1.055], [4.45, 1.0], [4.64, 0.99], [4.84, 0.975]]))
    K['HW'] = tab([[0.0, 0.83], [0.12, 0.89], [0.5, 0.915], [1.2, 0.92], [2.0, 0.905], [2.8, 0.91], [3.4, 0.935], [3.9, 0.94], [4.5, 0.93], [4.86, 0.9]])
    K['WC'] = tab([[1.55, 0.79], [1.9, 0.775], [2.4, 0.76], [3.0, 0.77], [3.6, 0.81], [4.2, 0.85], [4.84, 0.86]])
    K['TUCK'] = tab([[0.0, 0.05], [1.0, 0.08], [2.0, 0.09], [3.0, 0.09], [4.8, 0.07]])
    K['flare'] = (0.06, 0.075); K['zsill'] = 0.18
    K['BULGE'] = dict(u=(0.15, 1.55), hw=0.32, h=0.045)
    K['cab_u'] = (1.55, 4.86)
    K['nose_u'] = lambda ay, z: 0.05 * sstep((0.50 - z) / 0.2) + 0.07 * sstep((ay - 0.74) / 0.2) ** 1.6 + 0.02 * sstep((z - 0.77) / 0.03)
    K['tail_u'] = lambda ay, z: 4.86 - 0.05 * sstep((0.58 - z) / 0.22) - 0.12 * sstep((ay - 0.78) / 0.18) ** 1.8
    K['recess'] = [
        ((GR['back'] / 2 - 0.05, 0, (GR['z0'] + GR['z1']) / 2), (GR['back'] / 2 + 0.05, GR['hw'], (GR['z1'] - GR['z0']) / 2), GR['r'], 0.012),
        ((0.0, 0.735, 0.645), (0.10, 0.095, 0.085), 0.05, 0.01),                                                              # outer lamp pods
        (((TR['back'] + 4.95) / 2, 0, (TR['z0'] + TR['z1']) / 2), ((4.95 - TR['back']) / 2, TR['hw'], (TR['z1'] - TR['z0']) / 2), TR['r'], 0.008),
        ((3.13, 1.02, 0.63), (0.13, 0.14, 0.095), 0.035, 0.015),                                                             # side scoops
    ]
    K['glass'] = dict(ws_u=(1.81, 2.40), ws_z=0.90, ws_in=0.075, rw_u=(3.0, 4.38), rw_hw=(0.51, 0.57), rw_z=0.97,
                      side=[[[2.0, 0.89], [2.40, 1.19], [2.93, 1.205], [2.98, 0.895]], [[3.05, 0.90], [3.05, 1.182], [3.3, 1.15], [3.62, 0.925]]])
    HW = K['HW']
    K['paint_rules'] = []
    K['late_rules'] = [
        ('grille_mesh', lambda u, ay, z, nu, ny, nz: (u > 0.07) & (u < GR['back'] + 0.02) & (ay < GR['hw'] - 0.004) & (z > GR['z0'] + 0.004) & (z < GR['z1'] - 0.004) & (nu < 0.2)),
        ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u > TR['back'] - 0.01) & (ay < TR['hw'] - 0.003) & (z > TR['z0'] + 0.003) & (z < TR['z1'] - 0.003)),
        ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u < 0.11) & (ay > 0.645) & (ay < 0.825) & (z > 0.565) & (z < 0.725) & (nu < 0.0)),
        ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u > 3.0) & (u < 3.26) & (z > 0.54) & (z < 0.72) & (ay > 0.86) & (ay < HW(u) + 0.04) & (np.abs(ny) < 0.85)),
    ]
    return K


B = Body(keys())
field, classify, K = B.field, B.classify, B.K
for _k, _v in K.items():
    if _k.isupper(): globals()[_k] = _v
SIDE_GLASS, QTR_GLASS = K['glass']['side']
