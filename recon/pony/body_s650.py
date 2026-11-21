"""Modern pony-car body (shared by the widebody and the track GT look-alikes; Edgar's photos c263cdb5 and 3078c5a0).
Shark-nose front that leans forward at the top, trapezoid grille, slim lamps tucked under the hood edge, high hip
shoulder over the rear wheel, fastback roof into a short ducktail deck, black tail band with three vertical bars a
side. Real car size used for proportions only: L 4.81, W 1.92 (stock), H 1.39, wheelbase 2.72. No names or emblems."""
import numpy as np
from .field import tab, sstep
from .ponybody import Body


def keys(gt=False):
    wide = not gt
    SPEC = dict(L=4.81, W=2.10 if wide else 2.04, H=1.40, FA=0.93, RA=3.65, AZ=0.36, TYRE_R=0.36, ARCH_R=(0.415, 0.425),
                TRACK=(1.70, 1.74) if wide else (1.68, 1.70), tris=49000)
    GR = dict(hw=0.47, z0=0.37, z1=0.625, back=0.17, r=0.05)
    TR = dict(hw=0.83, z0=0.74, z1=0.89, back=4.77, r=0.02)
    K = dict(SPEC=SPEC, GR=GR, TR=TR, gt=gt)
    K['ZB'] = tab([[0.0, 0.30], [0.06, 0.22], [0.2, 0.175], [0.5, 0.165], [4.2, 0.165], [4.55, 0.24], [4.81, 0.36]])
    K['ZC'] = tab([[0.0, 0.66], [0.5, 0.77], [1.5, 0.82], [2.6, 0.845], [3.2, 0.875], [3.7, 0.905], [4.3, 0.915], [4.81, 0.905]])
    K['HW'] = tab([[0.0, 0.70], [0.1, 0.85], [0.4, 0.925], [0.9, 0.945], [1.4, 0.935], [2.2, 0.915], [3.0, 0.935], [3.5, 0.965], [4.0, 0.968], [4.5, 0.95], [4.81, 0.89]])
    K['ZS'] = tab([[0.0, 0.68], [0.25, 0.77], [0.7, 0.87], [1.0, 0.91], [1.5, 0.95], [2.5, 0.98], [3.3, 1.0], [3.8, 1.03], [4.4, 1.04], [4.81, 1.045]])
    K['ZD'] = tab([[0.0, 0.745], [0.3, 0.825], [0.9, 0.895], [1.4, 0.935], [2.5, 0.96], [3.5, 1.0], [4.3, 1.03], [4.6, 1.045], [4.81, 1.05]])
    K['LEAN_UP'] = tab([[0.0, 0.05], [1.5, 0.07], [3.6, 0.085], [4.81, 0.07]])
    K['TUCK'] = tab([[0.0, 0.06], [1.0, 0.09], [2.2, 0.11], [3.2, 0.1], [4.81, 0.08]])
    K['ZR'] = tab([[1.38, 0.92], [1.55, 0.985], [1.85, 1.17], [2.25, 1.34], [2.55, 1.385], [2.85, 1.378], [3.2, 1.32], [3.6, 1.22], [4.0, 1.125], [4.25, 1.07], [4.45, 1.05], [4.62, 1.055], [4.74, 1.07], [4.81, 1.04]])
    K['WC'] = tab([[1.38, 0.82], [2.5, 0.80], [3.2, 0.83], [3.7, 0.88], [4.3, 0.9], [4.81, 0.9]])
    K['WR'] = tab([[1.38, 0.62], [2.4, 0.62], [3.2, 0.66], [3.8, 0.76], [4.4, 0.84], [4.81, 0.86]])
    K['cab_u'] = (1.38, 4.81); K['peak_y'] = 0.5; K['k_shoulder'] = 0.03; K['zsill'] = 0.2
    K['flare'] = (0.065, 0.085) if wide else (0.025, 0.045)
    K['BULGE'] = dict(u=(0.35, 1.45), hw=0.36, h=0.03)
    # shark nose: the top leads, the face below leans back, the lower bumper comes forward again
    K['nose_u'] = lambda ay, z: (0.07 * sstep((0.76 - z) / 0.25) - 0.045 * sstep((0.40 - z) / 0.12) + 0.03 * sstep((z - 0.78) / 0.04)
                                 + 0.40 * sstep((ay - 0.22) / 0.72) ** 1.6)
    K['tail_u'] = lambda ay, z: 4.81 - 0.07 * sstep((0.62 - z) / 0.25) - 0.16 * sstep((ay - 0.7) / 0.25) ** 1.7
    rec = [((GR['back'] / 2 - 0.05, 0, 0.555), (GR['back'] / 2 + 0.05, 0.53, 0.07), GR['r'], 0.015),     # grille: wide upper band
           ((GR['back'] / 2 - 0.05, 0, 0.44), (GR['back'] / 2 + 0.05, 0.43, 0.07), GR['r'], 0.015),     # narrower lower band (trapezoid)
           ((0.0, 0.0, 0.275), (0.12, 0.40, 0.04), 0.02, 0.01),                       # lower intake
           ((0.0, 0.72, 0.37), (0.14, 0.11, 0.07), 0.04, 0.01),                       # corner intakes
           (((TR['back'] + 4.95) / 2, 0, (TR['z0'] + TR['z1']) / 2), ((4.95 - TR['back']) / 2, TR['hw'], (TR['z1'] - TR['z0']) / 2), TR['r'], 0.008),  # tail band
           ((4.85, 0.0, 0.33), (0.14, 0.62, 0.09), 0.03, 0.01),                       # diffuser cut
           ((1.46, 1.06, 0.66), (0.05, 0.16, 0.12), 0.02, 0.01)]                      # side vent behind the front wheel
    LAMP = [(0.46 + 0.048 * k, 0.665 + 0.011 * k) for k in range(9)]
    K['LAMP'] = LAMP
    for y, z in LAMP:
        rec.append(((0.0, y, z), (0.30, 0.03, 0.036), 0.012, 0.006))
    if gt:
        rec += [((0.80, 0.28, 0.92), (0.2, 0.11, 0.035), 0.03, 0.01),                 # twin hood vents
                ((1.36, 1.05, 0.68), (0.15, 0.16, 0.15), 0.03, 0.01)]                 # fender louvre bay
    K['recess'] = rec
    K['glass'] = dict(ws_u=(1.56, 2.26), ws_z=0.99, ws_in=0.07, rw_u=(2.88, 4.2), rw_hw=(0.56, 0.64), rw_z=1.06,
                      side=[[[1.82, 0.995], [2.28, 1.305], [3.0, 1.335], [3.6, 1.065]]])
    ZC, HW = K['ZC'], K['HW']
    K['paint_rules'] = []
    if gt:   # dark carbon lower doors and sills
        K['paint_rules'].append(('carbon_charcoal', lambda u, ay, z, nu, ny, nz: (np.abs(ny) > 0.3) & (u > 1.62) & (u < 3.3) & (z < ZC(u) - 0.10 + 0.03 * np.clip((u - 1.62) / 1.6, 0, 1))))
    K['late_rules'] = [
        ('grille_mesh', lambda u, ay, z, nu, ny, nz: (u > 0.04) & (u < GR['back'] + 0.03) & (z > GR['z0'] + 0.004) & (z < GR['z1'] - 0.004) & (ay < np.where(z > 0.485, 0.525, 0.425)) & (nu < 0.3)),
        ('grille_mesh', lambda u, ay, z, nu, ny, nz: (u < 0.2) & (z > 0.235) & (z < 0.315) & (ay < 0.395)),
        ('trim_black_gloss', lambda u, ay, z, nu, ny, nz: (u < 0.45) & (ay > 0.40) & (ay < 0.88) & (np.abs(z - (0.665 + 0.23 * (ay - 0.46))) < 0.034) & (nu < 0.5)),
        ('grille_mesh', lambda u, ay, z, nu, ny, nz: (u < 0.25) & (z > 0.30) & (z < 0.44) & (ay > 0.61) & (ay < 0.83) & (nu < 0.3)),
        ('trim_black_gloss', lambda u, ay, z, nu, ny, nz: (u > TR['back'] - 0.01) & (ay < TR['hw'] - 0.003) & (z > TR['z0'] + 0.003) & (z < TR['z1'] - 0.003)),
        ('carbon_gloss', lambda u, ay, z, nu, ny, nz: (u > 4.69) & (z < 0.43) & (ay < 0.63)),
        ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u > 1.4) & (u < 1.52) & (z > 0.53) & (z < 0.79) & (ay > HW(u) - 0.07) & (np.abs(ny) < 0.9)),
    ]
    if gt:
        K['late_rules'] += [('grille_mesh', lambda u, ay, z, nu, ny, nz: (u > 0.59) & (u < 0.97) & (ay > 0.18) & (ay < 0.38) & (z > 0.86) & (z < 0.95)),
                            ('trim_black_satin', lambda u, ay, z, nu, ny, nz: (u > 1.21) & (u < 1.52) & (z > 0.53) & (z < 0.83) & (ay > HW(u) - 0.09) & (np.abs(ny) < 0.95))]
    return K
