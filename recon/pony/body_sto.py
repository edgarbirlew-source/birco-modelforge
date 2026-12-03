"""Stock 2022 mid-engine track supercar in Viola Pasifae (Edgar's eight reference photos, 2026-11-29; sheet in
/mnt/project-files/style_refs/sto/). Wedge nose with slim slanted lamps, two black vents in the front hood near the
cowl and louvres on the front fender tops, a very raked windshield and short roof with a central roof scoop that runs
back as a fin over the louvred engine cover, a big triangular side intake ahead of the rear wheel and a louvred intake
behind the side glass, a black tail band with Y lamps, a hex rear grille with two high round exhausts, a large
diffuser and a raised wing on two posts. Real size: L 4.549, W 1.945, H 1.220, wheelbase 2.620. No names or emblems.
Proportions come from the factory specs and the photo-traced side and plan (recon/exotics/sto_photo, shape guide only)."""
import numpy as np
from .field import tab, sstep
from .ponybody import Body

L = 4.549


def keys():
    SPEC = dict(L=L, W=1.945, H=1.22, FA=1.03, RA=3.65, AZ=0.34, TYRE_R=0.34, ARCH_R=(0.385, 0.40), TRACK=(1.668, 1.62), tris=64000,
                region_w={'grille_mesh': 0.26, 'glass_tinted': 1.0, 'underbody': 0.03, 'trim_black_satin': 0.2})
    K = dict(SPEC=SPEC)
    K['ZB'] = tab([[0.0, 0.20], [0.12, 0.14], [0.35, 0.12], [4.15, 0.12], [4.4, 0.14], [L, 0.16]])
    K['ZC'] = tab([[0.0, 0.30], [0.45, 0.50], [1.0, 0.58], [2.0, 0.60], [3.0, 0.66], [3.6, 0.70], [L, 0.70]])
    # shoulder (fender crown) height along the car: low wedge nose, door belt, high rear hips
    # shoulder height (photo-traced side silhouette, recon/exotics/cars.py _sto_side): low wedge nose, belt dipping at the
    # door and sweeping up to the rear hips
    K['ZS'] = tab([[0.0, 0.33], [0.08, 0.44], [0.21, 0.53], [0.43, 0.65], [0.65, 0.73], [0.87, 0.79], [1.09, 0.83], [1.3, 0.845],
                   [1.7, 0.84], [2.3, 0.87], [2.74, 0.915], [3.1, 0.965], [3.5, 0.995], [3.9, 0.99], [4.3, 0.955], [L, 0.92]])
    # centre of the hood / tail deck (the hood is crowned, nearly level with the fender crowns)
    # hood centre sits a little below the fender crowns, with a raised centre spine (BULGE) running to the nose
    K['ZD'] = tab([[0.0, 0.33], [0.08, 0.43], [0.21, 0.51], [0.43, 0.62], [0.65, 0.705], [0.87, 0.765], [1.09, 0.81], [1.25, 0.85],
                   [1.6, 0.88], [2.5, 0.90], [3.5, 0.95], [4.3, 0.95], [L, 0.93]])
    K['crown'] = 0.015; K['peak_y'] = 0.60
    K['BULGE'] = dict(u=(0.02, 1.05), hw=(0.015, 0.26), h=0.03, e=0.04, ramp=0.15)   # V spine, narrow at the nose
    K['HW'] = tab([[0.0, 0.86], [0.3, 0.92], [0.7, 0.952], [1.2, 0.958], [1.6, 0.968], [2.0, 0.962], [2.5, 0.94], [2.85, 0.93],
                   [3.15, 0.95], [3.45, 0.968], [4.0, 0.966], [4.3, 0.93], [L, 0.86]])
    K['LEAN_UP'] = tab([[0.0, 0.05], [1.0, 0.07], [2.6, 0.10], [3.6, 0.085], [L, 0.06]])
    K['TUCK'] = tab([[0.0, 0.05], [1.0, 0.08], [2.4, 0.13], [3.4, 0.10], [L, 0.06]])
    # cabin: very raked windshield, short roof, the sail/engine cover running down to the tail
    K['ZR'] = tab([[1.17, 0.86], [1.29, 0.941], [1.49, 1.015], [1.7, 1.076], [1.9, 1.127], [2.1, 1.156], [2.3, 1.178], [2.5, 1.191],
                   [2.7, 1.186], [2.9, 1.169], [3.03, 1.147], [3.19, 1.125], [3.51, 1.094], [3.73, 1.059], [4.0, 1.02], [4.27, 0.985], [4.47, 0.967]])
    K['WC'] = tab([[1.17, 0.82], [1.7, 0.83], [2.4, 0.83], [3.0, 0.81], [3.6, 0.77], [4.47, 0.72]])
    K['WR'] = tab([[1.17, 0.58], [2.3, 0.54], [2.9, 0.55], [3.3, 0.58], [4.47, 0.62]])
    K['cab_u'] = (1.17, 4.50); K['zsill'] = 0.2; K['k_shoulder'] = 0.016
    K.update(k_cab=0.035, k_join=0.016, k_nose=0.02, k_arch=0.014, k_tail=0.04)
    K['flare'] = (0.0, 0.0)
    # wedge nose: the face under the lip leans back to the splitter; plan rounds off hard at the corners
    K['nose_u'] = lambda ay, z: (0.09 * sstep((0.33 - z) / 0.20) + 0.03 * (np.clip(ay, 0, 0.5) / 0.5) ** 2
                                 + 0.45 * sstep((ay - 0.45) / 0.55) ** 1.6)
    # near-vertical tail, top edge slightly back, corners rounding into the hips
    K['tail_u'] = lambda ay, z: (L - 0.06 * sstep((z - 0.86) / 0.14) - 0.03 * sstep((0.33 - z) / 0.2) - 0.28 * sstep((ay - 0.58) / 0.40) ** 1.5)
    K['pockets'] = [
        # big lower intake, narrower at the bottom: the body-colour blades either side run down and in to the splitter
        # one black lower face across the nose, rising at the corners under the lamps; the body-colour blades (parts) run
        # diagonally across it from the outer top corners down and in to the splitter
        dict(name='intake', at='nose', poly=[(-0.90, 0.15), (0.90, 0.15), (0.93, 0.43), (0.84, 0.44), (0.62, 0.33), (-0.62, 0.33), (-0.84, 0.44), (-0.93, 0.43)],
             depth=0.10, r=0.012, k=0.010, mat='grille_mesh'),
        # tail: black band with the Y lamps across the top (c8: band ends 4 cm further in, clear of the tight corner
        # roll where its rim wrinkled), hex grille below with the exhausts, big diffuser
        dict(name='tail_band', at='tail', poly=[(-0.80, 0.80), (-0.70, 0.745), (0.70, 0.745), (0.80, 0.80), (0.785, 0.86), (-0.785, 0.86)],
             depth=0.035, r=0.008, k=0.01, mat='trim_black_gloss'),
        dict(name='grille', at='tail', poly=[(-0.56, 0.40), (0.56, 0.40), (0.70, 0.70), (-0.70, 0.70)], depth=0.12, r=0.012, k=0.012, mat='grille_mesh'),
        # c9: corner vents kept on the rear face (out at ay 0.92 the cut ran along the side wall and left a torn edge behind the rear arch)
        dict(name='corner_vent', at='tail', poly=[(0.60, 0.18), (0.85, 0.18), (0.85, 0.58)], depth=0.08, r=0.01, k=0.012, mat='grille_mesh'),
        dict(name='diffuser', at='tail', poly=[(-0.60, 0.10), (0.60, 0.10), (0.62, 0.37), (-0.62, 0.37)], depth=0.22, r=0.015, k=0.012, mat='carbon_gloss'),
        # big triangular side intake ahead of the rear wheel, and the louvred intake behind the side glass
        dict(name='side_intake', at='side', poly=[(2.70, 0.36), (3.22, 0.27), (3.25, 0.70), (3.00, 0.62)], hw=1.0, depth=0.26, r=0.03, k=0.02, mat='grille_mesh', out=0.010),
        dict(name='quarter_intake', at='side', poly=[(3.06, 0.97), (3.36, 0.975), (3.34, 1.06), (3.10, 1.10)], hw=1.0, depth=0.30, r=0.01, k=0.01, mat='grille_mesh', out=0.010),
    ]
    K['recess'] = []
    # hood vents near the cowl, louvres on the front fender tops, louvre slots each side of the engine-cover fin
    # slim slanted head lamp on the nose corner, pressed in a little (outline as seen from the front)
    K['insets'] = [dict(name='lamp', mat='trim_black_gloss', poly=[(0.48, 0.47), (0.56, 0.455), (0.845, 0.595), (0.855, 0.655), (0.78, 0.66), (0.50, 0.52)],
                        r=0.004, depth=0.0, wall=0.010, u=(0.0, 0.7))]
    # c9 (Edgar's close-up of c8's hood vent: light-grey hole, purple floor, short blades): the vent was 8 cm deep and
    # broke through into the front wheel well (the ground showed through), and its floor sat under zmin so it was painted
    # purple. Now 4.5 cm deep (2 cm of skin left over the well) and black down to the floor
    K['top_cuts'] = [dict(name='hood_vent', mat='grille_mesh', poly=[(0.93, 0.30), (1.15, 0.30), (1.15, 0.55), (0.93, 0.55)], r=0.015, depth=0.045, zmin=0.6),
                     dict(name='fender_louvre', mat='grille_mesh', c=(1.00, 0.69), h=(0.15, 0.055), r=0.012, depth=0.05, zmin=0.6),
                     dict(name='deck_louvre', mat='grille_mesh', c=(3.62, 0.27), h=(0.30, 0.16), r=0.02, depth=0.05, zmin=0.9, ref='cab')]
    # c8 (Edgar 2026-12-03: "you didn't touch the A pillars"): the side glass front edge now runs parallel to the
    # windshield's side edge, 4.5 cm below it, from the belt to the roof, so the A pillar is one even band of paint (c7 had
    # a paint wedge at its foot and a glass spike at its top where the two outlines crossed)
    K['glass'] = dict(ws_u=(1.25, 2.05), ws_z=0.89, ws_in=0.12, rw_u=(9.0, 9.1), rw_hw=(0.3, 0.3), rw_z=9.0,
                      side=[[[1.42, 0.866], [1.55, 0.912], [1.70, 0.947], [1.85, 0.980], [2.0, 1.007], [2.2, 1.045], [2.45, 1.088], [2.70, 1.105], [2.95, 1.06], [3.04, 0.99], [2.74, 0.935], [2.3, 0.895], [1.7, 0.868], [1.5, 0.864]]])
    K['side_glass_ay'] = 0.60
    K['pillar_keep'] = False; K['exact_openings'] = True; K['open_out'] = 0.006; K['cab_to_tail'] = True; K['arch_exact'] = True
    K['paint_rules'] = []; K['late_rules'] = []; K['side_cuts'] = []
    return K


B = Body(keys())
field, classify, K = B.field, B.classify, B.K
for _k, _v in K.items():
    if _k.isupper(): globals()[_k] = _v
SIDE_GLASS = K['glass']['side'][0]
