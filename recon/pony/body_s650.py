"""Modern pony-car body (shared by the widebody and the track GT look-alikes; Edgar's photos c263cdb5 and 3078c5a0).
Shark-nose front that leans forward at the top, trapezoid grille, slim lamps tucked under the hood edge, high hip
shoulder over the rear wheel, fastback roof into a short ducktail deck, black tail band with three vertical bars a
side. Real car size used for proportions only: L 4.81, W 1.92 (stock), H 1.39, wheelbase 2.72. No names or emblems."""
import numpy as np
from .field import tab, sstep
from .ponybody import Body


def _bow(t):
    t = np.clip(t, 0.0, 1.0); return t * t * (6 - 8 * t + 3 * t * t)     # 0 -> 1, parabolic at 0, flat with no curvature at 1


def keys(gt=False):
    wide = not gt
    SPEC = dict(L=4.81, W=2.10 if wide else 2.04, H=1.40, FA=0.93, RA=3.65, AZ=0.36, TYRE_R=0.36, ARCH_R=(0.415, 0.425),
                TRACK=(1.70, 1.74) if wide else (1.68, 1.70), tris=72000)
    GR = dict(hw=0.47, z0=0.37, z1=0.625, back=0.17, r=0.05)
    TR = dict(hw=0.83, z0=0.74, z1=0.89, back=4.77, r=0.02)
    K = dict(SPEC=SPEC, GR=GR, TR=TR, gt=gt)
    K['ZB'] = tab([[0.0, 0.30], [0.06, 0.22], [0.2, 0.175], [0.5, 0.165], [4.2, 0.165], [4.55, 0.21], [4.81, 0.29]])
    K['ZC'] = tab([[0.0, 0.66], [0.5, 0.77], [1.5, 0.82], [2.6, 0.845], [3.2, 0.875], [3.7, 0.905], [4.3, 0.915], [4.81, 0.905]])
    K['HW'] = tab([[0.0, 0.70], [0.1, 0.85], [0.4, 0.925], [0.9, 0.945], [1.4, 0.935], [2.2, 0.915], [3.0, 0.935], [3.5, 0.965], [4.0, 0.968], [4.5, 0.95], [4.81, 0.89]])
    K['ZS'] = tab([[0.0, 0.68], [0.25, 0.77], [0.7, 0.87], [1.0, 0.91], [1.5, 0.95], [2.5, 0.98], [3.3, 1.0], [3.8, 1.03], [4.4, 1.04], [4.81, 1.045]])
    K['ZD'] = tab([[0.0, 0.745], [0.3, 0.825], [0.9, 0.895], [1.4, 0.935], [2.5, 0.96], [3.5, 1.0], [4.3, 1.03], [4.6, 1.045], [4.81, 1.05]])
    K['LEAN_UP'] = tab([[0.0, 0.05], [1.5, 0.07], [3.6, 0.085], [4.81, 0.07]])
    K['TUCK'] = tab([[0.0, 0.06], [1.0, 0.09], [2.2, 0.11], [3.2, 0.1], [4.81, 0.08]])
    K['ZR'] = tab([[1.38, 0.92], [1.55, 0.985], [1.85, 1.17], [2.25, 1.34], [2.55, 1.385], [2.85, 1.378], [3.2, 1.32], [3.6, 1.22], [4.0, 1.125], [4.25, 1.07], [4.45, 1.03], [4.62, 1.0], [4.81, 0.98]])
    K['WC'] = tab([[1.38, 0.82], [2.5, 0.80], [3.2, 0.83], [3.7, 0.88], [4.3, 0.9], [4.81, 0.9]])
    K['WR'] = tab([[1.38, 0.62], [2.4, 0.62], [3.2, 0.66], [3.8, 0.76], [4.4, 0.84], [4.81, 0.86]])
    K['cab_u'] = (1.38, 4.81); K['peak_y'] = 0.5; K['k_shoulder'] = 0.014; K['zsill'] = 0.2
    K.update(k_cab=0.03, k_join=0.016, k_nose=0.02, k_arch=0.006)      # crisper edges (Edgar 2026-11-28: "edges aren't crisp")
    K['flare'] = (0.065, 0.085) if wide else (0.025, 0.045)
    K['BULGE'] = dict(u=(0.35, 1.45), hw=0.36, h=0.03)
    # shark nose: the top leads, the face below leans back, the lower bumper comes forward again
    K['nose_u'] = lambda ay, z: (0.07 * sstep((0.76 - z) / 0.25) - 0.045 * sstep((0.40 - z) / 0.12) + 0.03 * sstep((z - 0.78) / 0.04)
                                 + 0.40 * sstep((ay - 0.22) / 0.72) ** 1.6)
    # 2026-11-29 (Edgar's rear screenshots: boxy, stuck-on tail): gentler lower tuck so the deck no longer overhangs the bumper,
    # and a wider, rounder corner so the tail panel wraps into the hips
    # mf11 (Edgar: Widebody tail panel flat and squared off): the tail is bowed in plan, the centre leads the corners
    K['tail_u'] = lambda ay, z: (4.81 - 0.035 * sstep((0.62 - z) / 0.35) - 0.32 * sstep((ay - 0.55) / 0.42) ** 1.5
                                 - 0.07 * _bow(ay / 0.85))
    # mf18 (release review: rippled tail panel, lumpy lower corners): the plan bow was a parabola clipped at |y| 0.62, a slope
    # break there that showed as eye-shaped reflections either side of the plate; _bow is a C2 parabola that levels off smoothly
    rec = [] if gt else [((1.46, 1.06, 0.66), (0.05, 0.16, 0.12), 0.02, 0.01)]        # side vent behind the front wheel (the GT has the louvre bay there)
    # front face openings (outline in |y|, z; cut straight back from the nose surface, crisp edges)
    K['pockets'] = [
        # mf12 (GTD sheet): the GT's upper grille is a slim band between the lamps and its lower intake is the big opening
        dict(name='grille', at='nose', poly=([(-0.53, 0.525), (0.53, 0.525), (0.605, 0.605), (0.555, 0.645), (-0.555, 0.645), (-0.605, 0.605)] if gt else
                                             [(-0.50, 0.445), (0.50, 0.445), (0.605, 0.605), (0.555, 0.645), (-0.555, 0.645), (-0.605, 0.605)]), depth=0.10, r=0.012, k=0.012, mat='grille_mesh'),
        dict(name='lamp', at='nose', poly=([(0.52, 0.615), (0.825, 0.636), (0.872, 0.734), (0.848, 0.760), (0.55, 0.708)] if gt else [(0.52, 0.615), (0.86, 0.638), (0.915, 0.742), (0.89, 0.768), (0.55, 0.708)]), depth=0.06, r=0.006, k=0.012, mat='trim_black_gloss'),   # mf12: taller swept unit (sheets)
        dict(name='intake', at='nose', poly=([(-0.46, 0.255), (0.46, 0.255), (0.53, 0.455), (-0.53, 0.455)] if gt else
                                              [(-0.44, 0.255), (0.44, 0.255), (0.50, 0.372), (-0.50, 0.372)]), depth=0.09, r=0.012, k=0.012, mat='grille_mesh'),
        # mf12 (red sheet): the widebody's panel between the lamps is body colour; only the lamp housings are black
        dict(name='tail_band', at='tail', poly=([(-0.74, 0.752), (0.74, 0.752), (0.78, 0.80), (0.76, 0.884), (-0.76, 0.884), (-0.78, 0.80)] if gt else
                                                [(0.47, 0.752), (0.74, 0.752), (0.78, 0.80), (0.76, 0.884), (0.45, 0.884)]), depth=0.035, r=0.008, k=0.012,
             mat='grille_mesh' if gt else 'trim_black_gloss'),          # mf11: GTD's tail panel between the lamps is mesh
        dict(name='diffuser', at='tail', poly=[(-0.50, 0.30), (0.50, 0.30), (0.54, 0.48), (-0.54, 0.48)], depth=0.12, r=0.015, k=0.012, mat='carbon_gloss'),
        dict(name='pipes', at='tail', poly=([(0.565, 0.325), (0.74, 0.325), (0.74, 0.44), (0.565, 0.44)] if gt else [(0.54, 0.33), (0.71, 0.33), (0.71, 0.435), (0.54, 0.435)]), depth=0.09, r=0.02, k=0.012, mat='carbon_gloss'),   # mf15: WB tips pulled inboard of the tucked corner
        # mf14 (Edgar: rear needs more detail): plate recess in the tail, body colour (no plate text or emblems)
        dict(name='plate', at='tail', poly=[(-0.215, 0.525), (0.215, 0.525), (0.215, 0.665), (-0.215, 0.665)], depth=0.018, r=0.01, k=0.01, mat=None),
        dict(name='side_intake', at='nose', poly=[(0.585, 0.272), (0.745, 0.296), (0.775, 0.452), (0.645, 0.44)], depth=0.05, r=0.012, k=0.012, mat='grille_mesh'),   # mf22: 0.08 cut through the corner into the wheel well (see-through in side view)
    ]
    LAMP = [(0.565 + 0.039 * k, 0.698 + 0.0068 * k) for k in range(9)]      # mf12: DRL runs along the lamp's top edge
    if gt:     # mf19 (release review: lumpy fender corners over the lamps): the GT lamp ends inboard of the rounded nose corner
        LAMP = [(0.565 + 0.035 * k, 0.698 + 0.0061 * k) for k in range(9)]
    K['LAMP'] = LAMP
    if gt:
        rec += [((0.80, 0.28, 0.92), (0.2, 0.11, 0.035), 0.03, 0.01),                 # twin hood vents
                ((1.42, 1.05, 0.725), (0.13, 0.16, 0.105), 0.03, 0.01)]                # fender louvre bay (clear of the wheel arch)
    K['recess'] = rec
    K['glass'] = dict(ws_u=(1.56, 2.26), ws_z=0.99, ws_in=0.07, rw_u=(2.88, 4.2), rw_hw=(0.56, 0.64), rw_z=1.06,
                      side=[[[1.84, 0.995], [2.30, 1.268], [2.55, 1.300], [2.82, 1.302], [3.02, 1.280], [3.52, 1.07]]])   # top follows the roof line
    K['pillar_keep'] = False; K['exact_openings'] = True; K['open_out'] = 0.006; K['flare_to_tail'] = True; K['cab_to_tail'] = True; K['k_tail'] = 0.05       # 2026-11-29: pillars from the outline, exact opening edges
    ZC, HW = K['ZC'], K['HW']
    K['paint_rules'] = []
    # 2026-11-29: GT lower doors are body colour (the face-classified carbon patch had a jaggy edge and read as a flat grey patch to the reviewers)
    # side vent / louvre bay: exact cut outlines (opening_levels) instead of face-classified satin patches (ragged rims, Edgar 2026-11-29)
    # mf11 (GTD sheet): the GT also has a tall slot in the rear quarter ahead of the rear wheel
    K['side_cuts'] = [dict(mat='trim_black_satin', c=(1.42, 0.725), h=(0.13, 0.105), r=0.03),
                      dict(mat='trim_black_satin', c=(3.16, 0.66), h=(0.022, 0.12), r=0.018)] if gt else [dict(mat='trim_black_satin', c=(1.46, 0.66), h=(0.05, 0.12), r=0.02)]
    K['late_rules'] = []
    if gt:
        K['late_rules'] += [('grille_mesh', lambda u, ay, z, nu, ny, nz: (u > 0.59) & (u < 0.97) & (ay > 0.18) & (ay < 0.38) & (z > 0.86) & (z < 0.95))]
    return K
