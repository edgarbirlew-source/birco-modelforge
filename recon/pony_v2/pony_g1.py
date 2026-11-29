# Pony and muscle cars for Cross Country Chaos (the game's '70 Fastback, '69 Restomod, Widebody Pony and Track Pony GT), built the
# muscle coupe / hot rod / police way: clean analytic surfaces sampled densely, one continuous body skin with the fastback greenhouse
# rising out of the shoulder, and real separate parts laid on the skin by ray casts (lamps and grille from recon/kit/lampkit.py,
# see-through lenses, glass in black surrounds, shut lines, interior). Ambient occlusion baked to vertex colour; no textures and no
# photo pixels. Machinery forked from recon/coupe/coupe_g1.py (the '70 Muscle Coupe v2).
#
# Size, stance and identity: each car's current game file (car-game assets/vehicles/<car>.glb, MF-PONY2 sculpted models,
# 2026-11-21): length, body width, roof, wheel centres, tyre size, windshield base, roof and backlight positions measured from it
# (recon/pony_v2/README.md). Pony-car look-alikes, no maker names, emblems or badges. Default paint = the game car's paint.
#
# Style (Edgar 2026-11-26, recipes/vehicles/types.json): crisp hood and fender edges, a hard horizontal body crease along the side,
# tight end radii, a distinct character per car, not soft rounded corners.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), same frame as the game file.
# usage: python3 pony_g1.py out.glb --car=fastback70 [--q=1] [--qbody=1] [--noao]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, rbox, merge, mirror_x, obj, mat, patch
import lampkit as LK


def tube(path, r, seg=12, cap=True):
    """mfgeom.tube with long straight runs split under 1 m (keeps stretched slivers out of the PFX-M01 share)"""
    P_ = np.asarray(path, float); out = [P_[0]]; rr = [r[0]] if np.ndim(r) else None
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / 1.0)))
        for j in range(1, k + 1):
            out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
            if rr is not None: rr.append(r[i - 1] + (r[i] - r[i - 1]) * j / k)
    return G.tube(np.array(out), rr if rr is not None else r, seg, cap)


ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
GAME = '--game' in ARGS          # a game file: fine shut lines at any detail level (Perceptifx PFX-M11, as coupe_g1)
_qa = [a for a in ARGS if a.startswith('--q=')]
Q = float(_qa[0][4:]) if _qa else 1.5          # full-detail master (Edgar 2026-11-27: more polygons for the curves and cuts)
_qb = [a for a in ARGS if a.startswith('--qbody=')]
QB = float(_qb[0][8:]) if _qb else (1.7 if not _qa else Q)

# ------------------------------------------------------------------ SPEC (metres), measured from each game car
_ca = [a for a in ARGS if a.startswith('--car=')]
CAR = _ca[0][6:] if _ca else 'fastback70'
SPECS = {}
SPECS['fastback70'] = dict(
    name='fastback_70', title="'70 Fastback",
    nose=2.370, tail=-2.378,                     # 3 cm end turn-overs put the faces at +2.40 / -2.408 (game body)
    wheel_front=(0.750, 1.450, 0.335), wheel_rear=(0.750, -1.290, 0.335), tyre_r=0.335, tyre_w=0.235, rim_r=0.19,
    arch_r=0.358, arch_up=0.02,
    # centre top of the lower body: long flat hood to a crisp front edge, cowl, belt rising to the high fastback deck
    ZT=[(2.370, 0.832), (2.30, 0.840), (2.20, 0.846), (2.00, 0.853), (1.60, 0.862), (1.20, 0.871), (0.90, 0.882), (0.64, 0.900),
        (0.40, 0.910), (0.00, 0.924), (-0.50, 0.940), (-1.00, 0.958), (-1.50, 0.978), (-1.90, 0.998), (-2.05, 1.002),
        (-2.20, 0.996), (-2.32, 0.988), (-2.378, 0.982)],
    ZB=[(2.370, 0.330), (2.30, 0.300), (2.20, 0.272), (2.05, 0.252), (1.90, 0.242), (1.20, 0.236), (-1.00, 0.236), (-1.90, 0.246),
        (-2.05, 0.264), (-2.20, 0.296), (-2.32, 0.345), (-2.378, 0.38)],
    # half width at the widest line: slab sides, a hip over the rear wheel, ends pulled in a little in plan
    HW=[(2.370, 0.846), (2.30, 0.860), (2.20, 0.872), (2.05, 0.880), (1.80, 0.886), (1.40, 0.888), (1.00, 0.890), (0.60, 0.887),
        (0.20, 0.884), (-0.30, 0.885), (-0.60, 0.892), (-0.90, 0.901), (-1.20, 0.907), (-1.55, 0.911), (-1.85, 0.908),
        (-2.05, 0.902), (-2.22, 0.892), (-2.32, 0.880), (-2.378, 0.868)],
    # greenhouse height above the shoulder: raked windshield, short roof, the long fastback down onto the deck lid
    # SportsRoof (Edgar's reference 2026-11-28, Mach 1 Twister Special): short roof, the fastback sweeping straight down to a short deck
    HC=[(1.20, 0.0), (0.915, 0.0), (0.895, 0.003), (0.865, 0.020), (0.82, 0.062), (0.77, 0.112), (0.70, 0.168), (0.62, 0.232),
        (0.53, 0.284), (0.44, 0.316), (0.34, 0.334), (0.22, 0.342), (0.05, 0.343), (-0.10, 0.335), (-0.28, 0.316),
        (-0.50, 0.287), (-0.75, 0.248), (-1.00, 0.206), (-1.25, 0.163), (-1.50, 0.118), (-1.72, 0.075), (-1.90, 0.038),
        (-2.02, 0.014), (-2.08, 0.004), (-2.10, 0.001), (-2.12, 0.0), (-2.30, 0.0)],
    gh_inset=0.125, tumble=0.34, roof_full=0.343,
    NT=14.0, NB=5.6, ZC=0.56, wtop=0.040, wbot=0.105,
    crease_z=0.770, crease_h=0.010, crease_w=0.045, crease_tuck=14.0, crease_d=0.034,
    end_r=0.03, end_r_back=0.03, roof_edge=0.012, shoulder_a=0.032,
    door_y=(0.86, -0.30), zsill=0.27,
    hood_x=0.76, hood_y=(0.97, 2.370), hood_front_z=0.818,
    deck_x=0.74, deck_y0=-2.13, deck_rear_z=0.935, nose_lean=0.32, lean_z=0.80,
    bumper_y=(2.468, -2.418),
    paint=(238, 130, 18),      # the game car's orange (paintHue main 0xee8212)
    rim_mat='chrome', caliper=(40, 40, 42), wheel_style='spoke5', spoke_w=(0.074, 0.050),   # Magnum-style chrome five-spoke
    qtr_end=-0.72,
    drop=0.032,      # 2026-11-28 stance pass: lower belt and roof, tighter arches, tucked lower body
    # 2026-11-28 research pass (docs: /mnt/project-files/pony_v2/research/fastback70_spec_sheet.md): published 1970 SportsRoof
    # 187.4 in long, 50.4 in tall, 108 in wheelbase -> 12 cm off the front overhang, 3 cm off the rear, roof 3 cm taller
    trim_front=0.12, trim_rear=0.03, hc_add=0.030,
    bl_inset=0.19, bl_bottom_h=0.085,   # SportsRoof backlight between wide sail panels, ending above the deck lid
)
SPECS['restomod69'] = dict(
    name='restomod_69', title="'69 Restomod",
    nose=2.400, tail=-2.408,
    wheel_front=(0.840, 1.480, 0.350), wheel_rear=(0.840, -1.260, 0.350), tyre_r=0.350, tyre_w=0.300, rim_r=0.240,
    arch_r=0.378, arch_up=0.02,
    ZT=[(2.400, 0.806), (2.30, 0.816), (2.20, 0.838), (2.10, 0.856), (1.90, 0.866), (1.50, 0.874), (1.00, 0.882), (0.75, 0.888),
        (0.40, 0.900), (0.00, 0.912), (-0.50, 0.926), (-1.00, 0.942), (-1.50, 0.958), (-1.95, 0.973), (-2.15, 0.971),
        (-2.32, 0.966), (-2.408, 0.962)],
    ZB=[(2.400, 0.236), (2.30, 0.218), (2.10, 0.207), (1.90, 0.200), (-1.90, 0.200), (-2.05, 0.228), (-2.15, 0.252),
        (-2.25, 0.282), (-2.35, 0.320), (-2.408, 0.36)],
    HW=[(2.400, 0.846), (2.30, 0.866), (2.18, 0.876), (2.00, 0.880), (1.00, 0.880), (0.00, 0.879), (-0.50, 0.884),
        (-1.00, 0.890), (-1.50, 0.894), (-1.95, 0.896), (-2.15, 0.890), (-2.30, 0.880), (-2.408, 0.866)],   # narrower body, wider flares (Scorched)
    # SportsRoof (Edgar's reference 2026-11-28, the "Scorched" '69 fastback): the fastback sweeping straight down to a short ducktail deck
    HC=[(1.20, 0.000), (0.935, 0.000), (0.915, 0.003), (0.88, 0.023), (0.835, 0.061), (0.78, 0.109), (0.71, 0.164), (0.63, 0.223),
        (0.54, 0.273), (0.45, 0.305), (0.35, 0.324), (0.22, 0.332), (0.05, 0.332), (-0.10, 0.324), (-0.28, 0.305),
        (-0.50, 0.278), (-0.75, 0.240), (-1.00, 0.200), (-1.25, 0.158), (-1.50, 0.115), (-1.72, 0.073), (-1.90, 0.037),
        (-2.02, 0.013), (-2.08, 0.004), (-2.10, 0.001), (-2.12, 0.000), (-2.30, 0.000)],
    gh_inset=0.150, tumble=0.34, roof_full=0.332,
    NT=14.0, NB=5.0, ZC=0.56, wtop=0.040, wbot=0.105,
    crease_z=0.770, crease_h=0.010, crease_w=0.045, crease_tuck=14.0, crease_d=0.034,
    end_r=0.03, end_r_back=0.03, roof_edge=0.012, shoulder_a=0.032,
    door_y=(0.88, -0.32), zsill=0.26, handle_z=0.80, handle_mat='trim_surround_black',
    hood_x=0.78, hood_y=(1.00, 2.400), hood_front_z=0.770,
    deck_x=0.76, deck_y0=-2.13, deck_rear_z=0.915, nose_lean=0.30, lean_z=0.78,
    bumper_y=(2.474, -2.448),
    paint=(24, 24, 28), paint_metal=0.6, paint_rough=0.16,   # blacked out (game paint main 0x0a0a0c, metallic 0.55), raised a little off crushed black
    rim_mat='wheel_argent', caliper=(190, 24, 20), wheel_style='spoke5', qtr_end=-0.74,
    drop=0.020, hc_add=0.014,
)
SPECS['widebody'] = dict(
    name='widebody_pony', title='Widebody Pony',
    nose=2.373, tail=-2.383,                     # 3 cm turn-overs put the faces at +2.403 / -2.413 (game body)
    wheel_front=(0.850, 1.475, 0.360), wheel_rear=(0.870, -1.245, 0.360), tyre_r=0.360, tyre_w=0.296, tyre_w_rear=0.330, rim_r=0.252,
    arch_r=0.415, arch_up=0.02,
    # modern pony: short nose dropping to a tall flat face, high belt, high short deck
    ZT=[(2.373, 0.735), (2.30, 0.766), (2.20, 0.800), (2.10, 0.830), (2.00, 0.858), (1.90, 0.884), (1.75, 0.910), (1.50, 0.938),
        (1.25, 0.962), (1.05, 0.975), (0.85, 0.984), (0.40, 0.990), (0.00, 1.000), (-0.50, 1.014), (-1.00, 1.032), (-1.50, 1.052),
        (-1.80, 1.064), (-2.05, 1.066), (-2.25, 1.064), (-2.383, 1.058)],
    ZB=[(2.373, 0.262), (2.25, 0.226), (2.05, 0.204), (1.90, 0.195), (-1.90, 0.195), (-2.05, 0.212), (-2.20, 0.232), (-2.383, 0.290)],
    HW=[(2.373, 0.610), (2.30, 0.712), (2.20, 0.795), (2.10, 0.852), (1.95, 0.895), (1.60, 0.914), (1.00, 0.918), (0.40, 0.917),
        (0.00, 0.918), (-0.50, 0.928), (-1.00, 0.936), (-1.50, 0.942), (-1.90, 0.944), (-2.10, 0.940), (-2.25, 0.928), (-2.383, 0.902)],
    HC=[(1.20, 0.000), (0.905, 0.000), (0.885, 0.003), (0.84, 0.019), (0.74, 0.063), (0.58, 0.133), (0.42, 0.203), (0.28, 0.262),
        (0.16, 0.308), (0.04, 0.342), (-0.10, 0.364), (-0.25, 0.368), (-0.42, 0.360), (-0.60, 0.338), (-0.80, 0.302), (-1.00, 0.262),
        (-1.20, 0.217), (-1.40, 0.169), (-1.55, 0.126), (-1.68, 0.077), (-1.76, 0.035), (-1.80, 0.012), (-1.83, 0.003), (-1.85, 0.000),
        (-2.20, 0.000)],
    gh_inset=0.080, tumble=0.30, roof_full=0.368,
    NT=14.0, NB=6.0, ZC=0.56, wtop=0.040, wbot=0.100,
    crease_z=0.830, crease_h=0.010, crease_w=0.040, crease_tuck=14.0, crease_d=0.034,
    end_r=0.03, end_r_back=0.03, roof_edge=0.012, shoulder_a=0.032,
    door_y=(0.60, -0.70), zsill=0.25, handle_z=0.875, handle_mat='trim_surround_black',
    hood_x=0.74, hood_y=(0.86, 2.373), hood_front_z=0.800,
    deck_x=0.72, deck_y0=-1.86, deck_rear_z=1.058, nose_lean=0.22, lean_z=0.55,     # shark brow over the grille (game car)
    brow=dict(D=0.070, zc=0.47, su=0.17, sd=0.11, xin=0.16, xout=0.01),
    bumper_y=(2.45, -2.45),
    paint=(140, 5, 5), paint_metal=0.45, paint_rough=0.18,      # the game car's red (paint main 0x8c0505)
    reveal_mat='trim_surround_black', rim_mat='wheel_dark', caliper=(190, 24, 20), wheel_style='spoke5', spokes=10, spoke_w=(0.036, 0.022),
)
SPECS['trackgt'] = None

def _boss429():
    """1969 Boss 429 SportsRoof (Edgar's photos, 2026-11-28): published size (length 4.76 m, wheelbase 2.743 m, track 1.49 m,
    width 1.81 m); the top line, windshield, roof, fastback, deck, hood and overhangs measured from the near-orthographic side
    photos (photo 2 stock car, photo 4) with perspective scaled out (recon/boss429/frame.py). Body width and underside follow the
    '69 Restomod body (same SportsRoof shell) moved onto the Boss wheel positions."""
    R0 = SPECS['restomod69']
    kr, kb = [-2.408, -1.26, 1.48, 2.40], [-2.44, -1.373, 1.37, 2.17]
    ym = lambda y: float(np.interp(y, kr, kb, left=kb[0] + (y - kr[0]), right=kb[-1] + (y - kr[-1])))
    hwk = 0.905 / 0.896
    _hw0 = P([(ym(y), w * hwk) for y, w in R0['HW']])
    return dict(
        name='boss_429', title='Boss 429 Mustang',
        nose=2.170, tail=-2.440,
        wheel_front=(0.745, 1.370, 0.320), wheel_rear=(0.745, -1.373, 0.320), tyre_r=0.320, tyre_w=0.220, rim_r=0.190,
        arch_r=0.362, arch_up=0.015,
        ZT=[(2.170, 0.775), (2.12, 0.818), (2.05, 0.850), (1.95, 0.878), (1.70, 0.894), (1.37, 0.904), (1.00, 0.911), (0.60, 0.917),
            (0.40, 0.921), (0.10, 0.926), (-0.30, 0.934), (-0.80, 0.944), (-1.30, 0.953), (-1.80, 0.960), (-2.15, 0.964),
            (-2.30, 0.961), (-2.440, 0.955)],
        ZB=[(ym(y), z - 0.010) for y, z in R0['ZB']],
        # plan: ends pulled in (outline check run 2, photos 3 and 5: nose and tail corners 10-14 % narrower than the middle)
        HW=[(y, float(_hw0(y)) * (1 - (0.17 if y > 0 else 0.14) * min(max((abs(y) - 1.0) / 1.4, 0.0), 1.0) ** 1.5))
            for y in np.unique(np.r_[np.linspace(-2.44, 2.17, 47), [-2.44, 2.17]])],
        # windshield base 0.90 m behind the front axle, roof front 1.27 m, roof to 1.85 m, the fastback down to the deck 3.61 m back
        # windshield header 5 cm further forward (outline check run 3, photos 1 and 5): a more upright screen on the same base
        HC=[(1.00, 0.000), (0.470, 0.000), (0.447, 0.008), (0.41, 0.045), (0.36, 0.112), (0.30, 0.196), (0.24, 0.272), (0.20, 0.311),
            (0.16, 0.339), (0.12, 0.355), (0.07, 0.365), (0.00, 0.370), (-0.10, 0.3715), (-0.30, 0.372), (-0.48, 0.366), (-0.65, 0.350), (-0.85, 0.322),
            (-1.03, 0.296), (-1.30, 0.236), (-1.63, 0.156), (-1.90, 0.090), (-2.08, 0.040), (-2.18, 0.012), (-2.22, 0.002),
            (-2.24, 0.000), (-2.50, 0.000)],
        gh_inset=0.150, tumble=0.34, roof_full=0.372,
        NT=14.0, NB=5.0, ZC=0.56, wtop=0.040, wbot=0.105,
        crease_z=0.770, crease_h=0.010, crease_w=0.045, crease_tuck=14.0, crease_d=0.034,
        end_r=0.03, end_r_back=0.03, roof_edge=0.012, shoulder_a=0.032,
        door_y=(0.51, -0.80), zsill=0.255, handle_z=0.820,
        hood_x=0.74, hood_y=(0.54, 2.170), hood_front_z=0.765,
        deck_x=0.74, deck_y0=-2.27, deck_rear_z=0.908, nose_lean=0.30, lean_z=0.76,
        drop=0.030, hc_add=0.030,             # outline check run 1 (2026-11-28): hood and deck 3 cm high, roof 2-3 cm low against the photos
        bumper_y=(2.255, -2.503),
        paint=(24, 24, 28), paint_metal=0.55, paint_rough=0.14,     # gloss black like all five photos (raised off crushed black)
        rim_mat='chrome', caliper=(40, 40, 42), wheel_style='spoke5', spoke_w=(0.060, 0.040),   # Magnum 500 style chrome five-spoke
        qtr_end=-0.78, panels=True, mirror_driver_only=True, chin_z=(0.300, 0.235),
    )
SPECS['boss429'] = _boss429()
S = SPECS[CAR]
S.setdefault('nose_hw', 0.0); S.setdefault('ZB0', 0.0)
if '--spec' in ARGS: S.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))
_ds = [a for a in ARGS if a.startswith('--dumpspec=')]
if _ds:          # the car's spec as JSON (before drop/hc_add), to be edited and passed back with --spec
    json.dump({k: (np.asarray(v).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in S.items()
               if isinstance(v, (int, float, str, bool, list, tuple, np.ndarray)) or v is None}, open(_ds[0][11:], 'w'), indent=0)
    sys.exit(0)

G.reset(); SC = G.SC
mat('paint_body', S['paint'], S.get('paint_metal', 0.35), S.get('paint_rough', 0.22), coat=1.0)            # clear coat over the paint (VG21)
mat('glass', (52, 60, 68), 0.0, 0.05)
mat('trim_surround_black', (42, 42, 44), 0.0, 0.45)            # not 'window_*': car-game treats glass/window names as glass
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.88)
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('mech_grille_recess', (44, 44, 46), 0.0, 0.7)              # walls of the recessed grille opening (an opening: never paint)
mat('mech_louvre_black', (46, 46, 48), 0.0, 0.6)              # bolt-on sport slats over the backlight (an accessory, not a body panel)
mat('mech_shaker_black', (46, 46, 48), 0.0, 0.62)             # shaker scoop: the air cleaner on the engine, through the hood
mat('wheel_argent', (168, 172, 178), 0.6, 0.35)                # wheel face: argent silver paint
mat('wheel_dark', (58, 60, 64), 0.5, 0.4)                     # dark gunmetal wheel face (the game's black five-slot wheels)
mat('brake_disc', (120, 120, 124), 0.9, 0.4)
mat('brake_caliper', S.get('caliper', (40, 40, 42)), 0.2, 0.4)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('mech_scoop_black', (40, 40, 42), 0.0, 0.7)                # scoop mouths and plate pocket: openings, never paint
mat('interior_black', (34, 32, 32), 0.0, 0.75)                 # cabin tub, dash
mat('interior_seat', (46, 40, 38), 0.0, 0.55)                  # vinyl buckets and bench

def _squeeze(y, y0, end, d):
    """pull the overhang beyond y0 in by d at the end (linear in between): shorter overhang, same wheel and cabin positions"""
    return y - d * (y - y0) / (end - y0) if (y - y0) * (end - y0) > 0 else y
for k_, (y0_, end_, d_) in (('trim_front', (S.get('trim_front_y0', 1.95), S['nose'], S.get('trim_front', 0.0))),
                            ('trim_rear', (S.get('trim_rear_y0', -1.95), S['tail'], -S.get('trim_rear', 0.0)))):
    if not d_: continue                 # 2026-11-28 research pass: overall length to the published 187.4 in
    for t_ in ('ZT', 'ZB', 'HW', 'HC'):
        S[t_] = [(_squeeze(y, y0_, end_, d_), z) for y, z in S[t_]]
    yb_ = list(S['bumper_y']); i_ = 0 if k_ == 'trim_front' else 1; yb_[i_] -= d_; S['bumper_y'] = tuple(yb_)
    if k_ == 'trim_front':
        S['nose'] -= d_
        if S.get('hood_y'): S['hood_y'] = (S['hood_y'][0], S['hood_y'][1] - d_)
    else:
        S['tail'] -= d_
        if S.get('deck_y0') and S['deck_y0'] < y0_: S['deck_y0'] = _squeeze(S['deck_y0'], y0_, end_ + d_, d_)

if S.get('drop'):          # lower the whole upper body (belt, hood, deck, shoulder) by 'drop' m; wheels, sills and arches stay put
    d_ = S['drop']; S['ZT'] = [(y, z - d_) for y, z in S['ZT']]
    for k_ in ('hood_front_z', 'deck_rear_z', 'lean_z', 'crease_z', 'handle_z'):
        if S.get(k_): S[k_] -= d_
if S.get('hc_add'):        # taller greenhouse by hc_add m at the roof, scaled down the screen and the fastback
    f_ = 1 + S['hc_add'] / S['roof_full']; S['HC'] = [(y, z * f_) for y, z in S['HC']]; S['roof_full'] += S['hc_add']
ZT, ZB, HW, HCp = P(S['ZT']), P(S['ZB']), P(S['HW']), P(S['HC'])
S['nose_hw'] = S['nose_hw'] or float(HW(S['nose'])) - 0.06; S['ZB0'] = S['ZB0'] or float(ZB(S['nose']))
NT, NB = S['NT'], S['NB']
Y_WS0 = min(y for y, h in S['HC'] if h == 0 and y > 0)
Y_BL0 = max(y for y, h in S['HC'] if h == 0 and y < 0)


def hc(y):
    h = float(np.clip(HCp(y), 0.0, S['roof_full'] + 0.02)) if Y_BL0 < y < Y_WS0 else 0.0
    return h if h > 0.002 else 0.0


def _ss5(t):
    t = float(np.clip(t, 0, 1)); return t * t * t * (10 - 15 * t + 6 * t * t)     # C2 smoothstep (no curvature step in the zebra)


def hop(y):
    """v6 rear-quarter hop-up ('69 SportsRoof: the side line rises over the rear wheel and the quarter shoulder fills out):
    0 at the door, 1 over the rear quarter"""
    H = S.get('hopup')
    return _ss5((H['y0'] - y) / (H['y0'] - H['y1'])) if H else 0.0


def cz(y):
    """crease height at station y (v6: rises by hopup dz over the rear quarter)"""
    z = S['crease_z'] + (S['hopup']['dz'] * hop(y) if S.get('hopup') else 0.0)
    CF = S.get('crease_front')     # v7 '69: the body line starts high at the fender tip and runs back slightly downward to the door
    if CF: z += CF['dz'] * _ss5((y - CF['y0']) / (S['nose'] - CF['y0']))
    return z


def ghi(y):
    """greenhouse inset from the body side at station y (v6: the fastback narrows towards the tail, gh_rear)"""
    G = S.get('gh_rear')
    if not G: return S['gh_inset']
    return S['gh_inset'] + (G['g'] - S['gh_inset']) * _ss5((G['y0'] - y) / (G['y0'] - G['y1']))


def wtop_y(y):
    H = S.get('hopup')
    return S['wtop'] + ((H['wtop'] - S['wtop']) * hop(y) if H and 'wtop' in H else 0.0)


def crease(z, y=None):
    """the body crease: above it the side leans in crease_h over crease_w; below it the lower panel tucks under the line"""
    z = np.asarray(z, float); zr, h, w = (S['crease_z'] if y is None else cz(y)), S['crease_h'], S['crease_w']
    up = h * np.clip(1 - (z - zr) / w, 0, 1)
    if S.get('crease_c1'): up = h * np.clip(1 - (z - zr) / w, 0, 1) ** 2      # v6: no slope step where the lean-in ends (a zebra line)
    tk = math.tan(math.radians(S['crease_tuck'])); d = S['crease_d']
    dn = h - d * (1 - np.exp(-np.clip(zr - z, 0, None) * tk / d))
    return np.where(z >= zr, up, dn)


def crease_fade(y):
    L_ = S.get('crease_fade_len', 0.12)          # v5: 0.40 m with a smoothstep; over 12 cm the tuck under the crease made a lump
    f = float(min(np.clip((S['nose'] - 0.06 - y) / L_, 0, 1), np.clip((y - S['tail'] - 0.06) / L_, 0, 1)))
    return f * f * (3 - 2 * f) if S.get('crease_fade_len') else f


def low(y, t):
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    zc = zb + (zt - zb) * S['ZC']
    s, c = np.sin(t), np.cos(t)
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / NT), zc - (zc - zb) * np.abs(s) ** (2 / NB))
    ww = np.where(s >= 0, w - wtop_y(y) * np.abs(s) ** 3, w - S['wbot'] * np.abs(s) ** 4)
    ww = ww + crease(zs, y) * crease_fade(y)
    n = np.where(s >= 0, NT, NB)
    x = ww * np.sign(c) * np.abs(c) ** (2 / n)
    return x, zs + fender_peak(x, y) * (s >= 0)


def fender_peak(x, y):
    """v7 '69 front: 'peaked front fender lines' (a raised ridge along each fender top, just outboard of the hood shut line)
    and a 'vee'd' hood (a soft centre crown), from the cowl forward to the nose. C2 in y and smooth in x."""
    FP = S.get('fender_peak')
    if not FP: return 0.0
    r = _ss5((y - (Y_WS0 + FP.get('y0', 0.05))) / FP.get('ramp', 0.40))
    if r <= 0: return 0.0
    ax = np.abs(np.asarray(x, float))
    return r * (FP['h'] * np.exp(-((ax - FP['xp']) / FP['sx']) ** 2) + FP.get('vee', 0.0) * np.exp(-(ax / FP.get('vx', 0.18)) ** 2))


def cut_t(y):
    xg = float(HW(y)) - ghi(y)
    t = np.linspace(0, math.pi / 2, 2000); x, _ = low(y, t)
    return float(np.interp(-xg, -x, t))


def upper(y, n_wall, n_cap):
    tc = cut_t(y); H = hc(y)
    td = np.linspace(tc, math.pi - tc, n_cap); xd, zd = low(y, td)
    x0, z0 = xd[0], zd[0]
    run = x0 * S['tumble'] * H / S['roof_full'] + 2.0 * H * max(0.0, 1 - H / 0.12) ** 2
    k = (x0 - run) / x0
    p0 = np.array([x0, z0]); p3 = np.array([x0 * k, z0 + H])
    d0 = np.array([xd[1] - xd[0], zd[1] - zd[0]]); d0 /= max(np.linalg.norm(d0), 1e-9)
    d3 = np.array([(xd[1] - xd[0]) * k, zd[1] - zd[0]]); d3 /= max(np.linalg.norm(d3), 1e-9)
    a = min(S['shoulder_a'], 0.45 * math.hypot(H, run))
    f = float(np.clip((H - 0.12) / 0.15, 0, 1)); a3 = a * (1 - f) + min(S['roof_edge'], a) * f
    p1 = p0 + d0 * a; p2 = p3 - d3 * a3
    s = np.linspace(0, 1, n_wall)[:, None]
    wr = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
    xc = xd * k; cam = 0.018 * (H / S['roof_full']) * (1 - (xc / max(abs(xc[0]), 1e-6)) ** 2)    # roof crown
    cap = np.c_[xc, zd + H + cam]
    return dict(wall=wr, cap=cap, H=H, k=k, tc=tc)


def resample(poly, n, w=0.12, ends=True):
    keep = np.r_[True, np.linalg.norm(np.diff(poly, axis=0), axis=1) > 1e-7]; poly = poly[keep]
    seg = np.diff(poly, axis=0); sl = np.linalg.norm(seg, axis=1)
    cr = seg[:-1, 0] * seg[1:, 1] - seg[:-1, 1] * seg[1:, 0]
    ang = np.r_[0, np.abs(np.arctan2(cr, np.sum(seg[:-1] * seg[1:], axis=1)))]
    L = np.r_[0, np.cumsum(sl + w * ang)]
    q = np.linspace(0, L[-1], n) if ends else np.linspace(0, L[-1], n + 2)[1:-1]
    return np.c_[np.interp(q, L, poly[:, 0]), np.interp(q, L, poly[:, 1])]


_CL = {}
_CY = [0.0]


def crease_locked(lowp, nl, f=1.0):
    """resample the lower section (left belt, under the floor, right belt) so that one fixed ring index lands exactly on the
    crease on each side, with the same split counts on every station: the fold is one clean line along the car (v4's
    snapped-or-skipped crease point left a saw-tooth in the zebra). Where the crease fades out at the nose and tail (f -> 0)
    the points slide back to the plain spacing along the same curve, so the end caps get the usual even ring."""
    zr = cz(_CY[0]); z = lowp[:, 1]; x = lowp[:, 0]
    side = np.abs(x) > 0.8 * np.abs(x).max()                  # v7: only the body side can hold the crease (not the top near the cut)
    iL = int(np.argmin(np.where((x < 0) & side, np.abs(z - zr), 9.0))); iR = int(np.argmin(np.where((x > 0) & side, np.abs(z - zr), 9.0)))
    if iL > iR: iL, iR = iR, iL
    iL = min(max(iL, 2), len(lowp) // 2 - 2); iR = max(min(iR, len(lowp) - 3), len(lowp) // 2 + 2)
    sg = np.diff(lowp, axis=0); sl = np.linalg.norm(sg, axis=1)
    cr = sg[:-1, 0] * sg[1:, 1] - sg[:-1, 1] * sg[1:, 0]
    ang = np.r_[0, np.abs(np.arctan2(cr, np.sum(sg[:-1] * sg[1:], axis=1)))]
    L = np.r_[0, np.cumsum(sl + S.get('cl_angw', 0.30) * ang)]   # v7: 0.12 keeps more points on the flat side below the crease
    if 'n' not in _CL:
        n_ = nl - 1; a = max(3, int(round(n_ * L[iL] / L[-1]))); c = max(3, int(round(n_ * (L[-1] - L[iR]) / L[-1])))
        _CL['n'] = (a, n_ - a - c, c)
    a, b, c = _CL['n']
    ql = np.r_[np.linspace(0, L[iL], a + 1), np.linspace(L[iL], L[iR], b + 1)[1:], np.linspace(L[iR], L[-1], c + 1)[1:]]
    q = (1 - f) * np.linspace(0, L[-1], nl) + f * ql
    return np.c_[np.interp(q, L, lowp[:, 0]), np.interp(q, L, lowp[:, 1])]


def body_section(y, nc):
    tc = cut_t(y); M = nc // 2; nl = nc - M
    tl = np.linspace(math.pi - tc, 2 * math.pi + tc, 2400)
    zt, zb = float(ZT(y)), float(ZB(y)); zc = zb + (zt - zb) * S['ZC']
    zz = np.unique(np.r_[np.linspace(zb + 0.002, zt - 0.002, 400), np.linspace(cz(y) - 0.06, cz(y) + 0.06, 121)])
    zz = zz[(zz > zb) & (zz < zt)]
    sv = np.where(zz >= zc, ((zz - zc) / (zt - zc)) ** (NT / 2), -((zc - zz) / (zc - zb)) ** (NB / 2))
    asn = np.arcsin(np.clip(sv, -1, 1))
    tx = np.r_[2 * math.pi + asn, math.pi - asn]
    tl = np.unique(np.r_[tl, tx[(tx >= math.pi - tc) & (tx <= 2 * math.pi + tc)]])
    lx, lz = low(y, tl); lowp = np.c_[lx, lz]
    u = upper(y, 60, 400); wr = u['wall']; wl = wr[::-1] * [-1, 1]
    poly = np.r_[wr, u['cap'][1:-1], wl]
    up = resample(poly, M, 0.35 * min(1.0, u["H"] / 0.12), ends=False)
    _CY[0] = y
    if S.get('crease_lock'):                   # v5: the crease is a fixed ring index on every station (no snapped / skipped points)
        lo = crease_locked(lowp, nl, crease_fade(y))
    else:
        lo = resample(lowp, nl, 0.30, ends=True)
    if crease_fade(y) > 0 and not S.get('crease_lock'):   # a ring point exactly on the crease on each side: the fold is one sharp line
        zr = cz(y)
        for sd in (1, -1):
            near = np.where((np.sign(lowp[:, 0]) == sd) & (np.abs(lowp[:, 1] - zr) < 0.004))[0]
            if not len(near): continue
            pk = lowp[near[np.argmax(np.abs(lowp[near, 0]))]]
            cand = np.where(np.sign(lo[:, 0]) == sd)[0]
            i = cand[np.argmin(np.abs(lo[cand, 1] - zr))]
            if 0 < i < len(lo) - 1 and (lo[i - 1, 1] - pk[1]) * (lo[i + 1, 1] - pk[1]) >= 0:
                continue                       # snapping here would fold the ring back on itself (a flipped face)
            lo[i] = pk
    R = np.r_[up, lo]
    return np.c_[R[:, 0], np.full(nc, y), R[:, 1]]


def brow_g(z):
    """v6 brow depth profile over height: a flat-bottomed band (the lamps sit wholly in it) that rises to the brow over ru
    above and eases out over rd below, C2 both ways"""
    B = S['brow']; z = np.atleast_1d(np.asarray(z, float)); dz = z - B['zc']
    if 'su' in B: g = np.exp(-(dz / np.where(dz > 0, B['su'], B['sd'])) ** 2)      # gaussian band (no flat bottom)
    else:
        t = np.where(dz > 0, (dz - B['h0']) / B['ru'], (-dz - B['h0']) / B['rd'])
        g = np.array([1.0 - _ss5(v) for v in t])
    return g if g.size > 1 else float(g[0])


def lean(y, z, x=None):
    """shark nose: over the last 0.30 m the face leans forward, the upper edge ahead of the lower valance (nose_lean m per m)"""
    k = S.get('nose_lean', 0.0)
    if not k: return np.zeros_like(np.asarray(z, float))
    w = float(np.clip((y - (S["nose"] - 0.60)) / 0.60, 0, 1)) ** 2       # over 0.6 m so the stations never fold back on each other
    z = np.asarray(z, float); d = k * w * (z - S.get('lean_z', 0.72))
    B = S.get('brow')
    if B:      # v6 '69 face: the grille and lamps sit back in a recess under the peaked hood / fender-tip brow ("sugar scoops")
        xw = 1.0
        if x is not None:      # the fender sides stay put: the brow fades out over the last xin m to the side (the scoop wall)
            xi = float(HW(min(y, S['nose']))) - abs(float(x))
            xw = _ss5((xi - B.get('xout', 0.01)) / (B.get('xin', 0.13) - B.get('xout', 0.01)))
        d = d - B['D'] * w * xw * brow_g(z)
    return d


def stations():
    n0, n1 = S['nose'], S['tail']
    parts = [np.linspace(n1, n1 + 0.16, max(6, int(12 * QB))), np.linspace(n1 + 0.16, Y_BL0 - 0.05, int(16 * QB)),
             np.linspace(Y_BL0 - 0.05, Y_BL0 + 0.32, 26), np.linspace(Y_BL0 + 0.32, -0.40, int(34 * QB)),
             np.linspace(-0.40, 0.25, int(12 * QB)), np.linspace(0.25, Y_WS0 - 0.26, int(14 * QB)),
             np.linspace(Y_WS0 - 0.26, Y_WS0 - 0.004, 26), np.linspace(Y_WS0 + 0.02, n0 - 0.16, int(30 * QB)),
             np.linspace(n0 - 0.16, n0, max(6, int(12 * QB)))]
    if S.get('panels'):       # Boss 429: the windshield sits 0.45 m further back than the stations above assume; dense rings over the header
        parts.append(np.linspace(-0.30, Y_WS0 - 0.004, int(40 * QB)))
    return np.unique(np.round(np.concatenate(parts), 5))


FEATURES = []


def feature_lines():
    """deliberate crisp lines for recon/sedan/gates.py smooth check: roof edge, shoulder and sill corners, the body crease"""
    ys = np.linspace(Y_BL0 + 0.01, Y_WS0 - 0.01, 160)
    for sd in (1, -1):
        FEATURES.append(np.array([[sd * upper(y, 60, 60)['wall'][-1, 0], y, upper(y, 60, 60)['wall'][-1, 1]] for y in ys]))
        yy = np.linspace(S['tail'], S['nose'], 220)
        for t in (math.pi / 4, -math.pi / 4):
            P_ = [low(y, np.array([t])) for y in yy]
            FEATURES.append(np.array([[sd * float(px[0]), y + float(lean(y, pz[0], px[0])), float(pz[0])] for (px, pz), y in zip(P_, yy)]))
        tt = np.linspace(-1.2, 1.2, 4000); cl = []
        for y in yy:
            x, z = low(y, tt); i = int(np.argmin(np.abs(z - cz(y)))); cl.append([sd * x[i], y + float(lean(y, z[i], x[i])), z[i]])
        FEATURES.append(np.array(cl))
    for (x_, y_, z_) in (S['wheel_front'], S['wheel_rear']):      # wheel-arch rims: the skin is cut there, a deliberate crisp edge
        for sd in (1, -1):
            rim = []
            for py, pz in arch_profile(y_, z_, S['arch_r'] + 0.004, 90)[1:-1]:
                q, n = hit((3.0 * sd, py, pz), (-sd, 0, 0))
                if q is not None: rim.append(q)
            if len(rim) > 2: FEATURES.append(np.array(rim))
    for front in (True, False):         # windshield and backlight feet: the glass leaves the hood / deck on a crisp line under the cowl / reveal
        for h in (0.0025, 0.006):
            y = y_where_h(h, front); c = upper(y, 40, 200)['cap']
            FEATURES.append(np.c_[c[:, 0], np.full(len(c), y), c[:, 1]])


def close_round(r, rp, rr=0.035, n=8, plate=(0.9, 0.78, 0.64, 0.5, 0.36, 0.22, 0.08)):
    """square end: each point turns over on a circle of radius rr towards the ring's own edge normal, then a flat end plate"""
    c = r.mean(0); t = r - rp; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    T = np.roll(r, -1, 0) - np.roll(r, 1, 0); m = np.c_[T[:, 2], np.zeros(len(r)), -T[:, 0]]
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    d = c - r; d[:, 1] = 0; m *= np.sign(np.sum(m * d, axis=1))[:, None]; d = m
    nn = d - t * np.sum(d * t, axis=1, keepdims=True); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    Th = np.arccos(np.clip(np.sum(d * t, axis=1), -1, 1))[:, None]
    out = [r + rr * (np.sin(Th * k / n) * t + (1 - np.cos(Th * k / n)) * nn) for k in range(1, n + 1)]
    sg = np.sign(t[:, 1].mean())
    ye = out[-1][:, 1].max() if sg > 0 else out[-1][:, 1].min()
    dy = ye - out[-1][:, 1]
    out = [o + np.c_[np.zeros(len(o)), dy * (k + 1) / n, np.zeros(len(o))] for k, o in enumerate(out)]
    e = out[-1]; ce = e.mean(0)
    out += [ce + (e - ce) * kk for kk in plate]
    return out


def build_body():
    nc = int(176 * QB) // 4 * 4
    if S.get('crease_lock'): body_section(0.0, nc)        # fix the crease-locked point counts on the mid-car section
    ys = stations(); rings = [body_section(y, nc) for y in ys]
    FEATURES.append(rings[0]); FEATURES.append(rings[-1])
    cb = close_round(rings[0], rings[1], S['end_r_back'], 11); cf = close_round(rings[-1], rings[-2], S['end_r'], 11, *(() if not S.get('brow') else (tuple(np.linspace(0.96, 0.04, 24)),)))
    for c_ in (cb, cf): FEATURES.extend([c_[5], c_[10]])           # the crisp end turn-overs (tail and nose edges)
    rings = cb[::-1] + rings + cf
    if S.get('nose_lean'):                       # lean the nose after the end turn-over is built, so the face stays one clean plate
        rings = [np.c_[r[:, 0], r[:, 1] + np.array([lean(min(yy, S['nose']), zz, xx) for xx, yy, zz in zip(r[:, 0], r[:, 1], r[:, 2])]), r[:, 2]] for r in rings]
        for k in range(len(FEATURES)):
            f_ = FEATURES[k]
            if f_.ndim == 2 and f_[:, 1].max() > S['nose'] - 0.61 and f_[:, 1].min() > S['nose'] - 0.61:
                FEATURES[k] = np.c_[f_[:, 0], f_[:, 1] + np.array([lean(min(yy, S['nose']), zz, xx) for xx, yy, zz in zip(f_[:, 0], f_[:, 1], f_[:, 2])]), f_[:, 2]]
    if S.get('brow'):       # v6: the brow edge and the lamp-pocket walls are deliberate crisp lines
        B = S['brow']; xr = float(HW(S['nose'])); zt_ = B['zc'] + (B['h0'] + 0.5 * B['ru'] if 'h0' in B else B['su'])
        xs_ = np.linspace(-xr + 0.02, xr - 0.02, 120)
        FEATURES.append(np.array([[x, S['nose'] + float(lean(S['nose'], zt_, x)), zt_] for x in xs_]))
        for sd in (1, -1):
            for xx in [xr - B.get('xin', 0.13) * f_ for f_ in (0.2, 0.4, 0.55, 0.7, 0.85)]:
                zs_ = np.linspace(B['zc'] - B.get('h0', 0) - B.get('rd', B.get('sd')), B['zc'] + B.get('h0', 0) + B.get('ru', B.get('su')), 60)
                FEATURES.append(np.array([[sd * xx, S['nose'] + float(lean(S['nose'], z, sd * xx)), z] for z in zs_]))
    V, F = loft(rings, cap0=True, cap1=True)
    return np.asarray(V), F


# ------------------------------------------------------------------ grids on the skin (glass, trim)
def surf_normals(Gr):
    du = np.gradient(Gr, axis=1); dv = np.gradient(Gr, axis=0)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    return n


def orient(n, Gr, out):
    o = out(Gr); s = np.sign(np.sum(n * o, axis=2, keepdims=True)); s[s == 0] = 1
    return n * s


def _arc(poly):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))]


def side_glass_grid(y0, y1, d_bot, d_top, nr, nc, side=1, point=None):
    """glass (or its surround) on the greenhouse wall from y0 back to y1, d_bot above the belt and d_top below the roof edge.
    point=(ys, ye): the SportsRoof quarter window, whose lower edge rises from ys to meet the top edge at ye (a pointed tail)"""
    rows = []
    for y in np.linspace(y0, y1, nr):
        w = upper(y, 400, 40)['wall']; L = _arc(w); a_, b_ = d_bot, max(d_bot + 1e-4, L[-1] - d_top)
        if point is not None and y < point[0]:
            t = float(np.clip((point[0] - y) / (point[0] - point[1]), 0, 1)) ** 1.15
            a_ = d_bot + (b_ - 0.004 - d_bot) * t
        ss = np.linspace(a_, b_, nc)
        rows.append(np.c_[np.interp(ss, L, w[:, 0]) * side, np.full(nc, y), np.interp(ss, L, w[:, 1])])
    return np.array(rows)


def wall_len(y): return float(_arc(upper(y, 400, 40)['wall'])[-1])


def cap_grid(y0, y1, d_in, nr, nc):
    rows = []
    for y in np.linspace(y0, y1, nr):
        c = upper(y, 40, 600)['cap']; L = _arc(c); ss = np.linspace(d_in, L[-1] - d_in, nc)
        rows.append(np.c_[np.interp(ss, L, c[:, 0]), np.full(nc, y), np.interp(ss, L, c[:, 1])])
    return np.array(rows)


def laid(Gr, off, out, thick=0.0):
    n = orient(surf_normals(Gr), Gr, out)
    return patch(Gr + n * off, thick, n)


OUT_SIDE = lambda Gr: np.dstack([np.sign(Gr[..., 0]), np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2])])
OUT_UP = lambda Gr: np.dstack([np.zeros(Gr.shape[:2]), np.zeros(Gr.shape[:2]), np.ones(Gr.shape[:2])])


def y_where_h(h, front=True):
    ys = np.linspace(0.0, Y_WS0, 3000) if front else np.linspace(Y_BL0, -0.30, 3000)
    hs = np.maximum.accumulate(np.array([hc(y) for y in ys])) if not front else np.array([hc(y) for y in ys])
    return float(np.interp(h, hs[::-1], ys[::-1])) if front else float(np.interp(h, hs, ys))


def y_where_wall(L, front=True):
    ys = np.linspace(0.0, Y_WS0, 600) if front else np.linspace(Y_BL0 + 0.01, -0.3, 600)
    Ls = np.array([wall_len(y) for y in ys])
    return float(np.interp(-L, -Ls, ys)) if front else float(np.interp(L, Ls, ys))


def grid_loop(Gr, out):
    n = orient(surf_normals(Gr), Gr, out)
    pick = lambda A: np.r_[A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]]
    return pick(Gr), pick(n)


def bead_loop(P_, N_, r, seg, lift):
    P_ = np.asarray(P_, float); N_ = np.asarray(N_, float)
    if Q < 0.8: P_, N_ = P_[::2], N_[::2]
    T = np.roll(P_, -1, 0) - np.roll(P_, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); rings = []
    for p, n, t in zip(P_, N_, T):
        n = n - t * (n @ t); n /= max(np.linalg.norm(n), 1e-9); b_ = np.cross(t, n)
        c = p + n * lift; rings.append(c + r * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * b_))
    rings.append(rings[0])
    return loft(rings)


PIL, REV = 0.045, 0.022


def build_glass():
    """pillarless hardtop: door glass and quarter glass meet on a thin bright divider with no B-pillar, both inside one black
    surround from the A-pillar back along the fastback sail; windshield and the long fastback backlight on the cap, every
    opening with a bright reveal moulding"""
    trim, glass, bright = [], [], []
    RB, SB = 0.0075, max(6, int(8 * Q))
    yA = y_where_wall(PIL + 0.03 + 0.06, True)               # door glass starts where the wall is tall enough
    yC = S.get('qtr_end') or y_where_wall(0.17, False)      # quarter glass end: the SportsRoof has a short quarter window and a wide sail panel
    yD = S['door_y'][1] + 0.06                               # door glass / quarter glass split (no pillar, a thin divider)
    nr = max(10, int(40 * Q)); nc = max(6, int(12 * Q))
    QP = S.get('qtr_point')                                  # v5: quarter window lower edge rises to a point (photos 1 and 3)
    for side in (1, -1):
        tg = side_glass_grid(yA - 0.012, yC + 0.012, 0.03 - 0.012, PIL - REV, nr, nc, side,
                             point=(QP[0], yC + 0.012) if QP else None)
        trim.append(laid(tg, 0.0025, OUT_SIDE))
        glass.append(laid(side_glass_grid(yA, yD + 0.008, 0.03, PIL, nr, nc, side), 0.0045, OUT_SIDE))
        glass.append(laid(side_glass_grid(yD - 0.008, yC + (0.03 if QP else 0.0), 0.03, PIL, max(6, nr // 2) * (2 if QP else 1), nc, side,
                                          point=(QP[0], yC + 0.03) if QP else None), 0.0045, OUT_SIDE))
        bright.append(bead_loop(*grid_loop(tg, OUT_SIDE), RB, SB, 0.0025))
        dv = side_glass_grid(yD, yD - 0.0001, 0.03, PIL, 2, 12, side)[0]          # the bright divider between the two glasses
        nv = np.array([side, 0, 0.0]); bright.append(tube(dv + nv * 0.007, 0.0045, 6))
    yt = y_where_h(S['roof_full'] - 0.03, True); yb = y_where_h(0.012, True)
    wg = cap_grid(yt + 0.022, yb - 0.005, PIL - REV, int(40 * Q), int(36 * Q))
    trim.append(laid(wg, 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt, yb + 0.02, PIL, int(40 * Q), int(36 * Q)), 0.0045, OUT_UP))
    bright.append(bead_loop(*grid_loop(wg, OUT_UP), RB, SB, 0.0025))
    BLI = 0.10                                                 # fastback backlight sits inside wide sail pillars
    yt2 = y_where_h(S['roof_full'] - 0.035, False); yb2 = y_where_h(S.get('bl_bottom_h', 0.035), False)
    BLI = S.get('bl_inset', BLI)
    bg = cap_grid(yt2 - 0.022, yb2 + 0.005, BLI - REV, int(40 * Q), int(30 * Q))
    trim.append(laid(bg, 0.0025, OUT_UP))
    glass.append(laid(cap_grid(yt2, yb2 + 0.025, BLI, int(40 * Q), int(30 * Q)), 0.0045, OUT_UP))
    bright.append(bead_loop(*grid_loop(bg, OUT_UP), RB, SB, 0.0025))
    return merge(*trim), merge(*glass), merge(*bright)


def build_drip_rails():
    yt = y_where_h(S['roof_full'] - 0.03, True); ye = y_where_h(S['roof_full'] - 0.06, False)
    out = []
    for side in (1, -1):
        path = []
        for y in np.linspace(yt - 0.02, ye, max(12, int(40 * Q))):
            w = upper(y, 200, 40)['wall']; p = w[-4]
            path.append((side * (p[0] + 0.006), y, p[1]))
        out.append(tube(np.array(path), 0.005, max(6, int(8 * Q)), cap=True))
    return merge(*out)


# ------------------------------------------------------------------ ray helpers
BVH = None
def hit(p, d):
    loc, nrm, _, _ = BVH.ray_cast(Vector(tuple(map(float, p))), Vector(tuple(map(float, d))))
    if loc is None: return None, None
    n = np.array(nrm); n = n if np.dot(n, d) < 0 else -n
    return np.array(loc), n


def ray_grid(us, vs, f, d, off):
    Gr = np.zeros((len(vs), len(us), 3)); Nn = np.zeros_like(Gr)
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            p, n = hit(f(u, v), d)
            if p is None: p, n = np.array(f(u, v)), -np.asarray(d, float)
            Gr[i, j] = p + n * off; Nn[i, j] = n
    return Gr, Nn


def face_grid(x0, x1, z0, z1, off, nx=16, nz=8, rear=False, rc=0.0):
    yy = 4.0 if not rear else -4.0; d = (0, -1, 0) if not rear else (0, 1, 0)
    us = np.linspace(x0, x1, nx); vs = np.linspace(z0, z1, nz)
    def f(u, v):
        if rc:
            cx = min(max(u, x0 + rc), x1 - rc); cz = min(max(v, z0 + rc), z1 - rc); dx, dz = u - cx, v - cz; L = math.hypot(dx, dz)
            if L > rc: u, v = cx + dx * rc / L, cz + dz * rc / L
        return (u, yy, v)
    Gr, Nn = ray_grid(us, vs, f, d, off)
    if rear: Gr = Gr[:, ::-1]; Nn = Nn[:, ::-1]
    return Gr, Nn


def build_cowl():
    """black cowl / wiper panel across the base of the windshield: covers the pillar feet and gives the hood a crisp back edge"""
    xe = float(HW(Y_WS0)) - ghi(Y_WS0) + 0.008
    us = np.r_[np.linspace(-xe, -xe + 0.24, 13), np.linspace(-xe + 0.30, xe - 0.30, 9), np.linspace(xe - 0.24, xe, 13)]
    y0, y1 = Y_WS0 - 0.075, Y_WS0 + 0.075; vs = np.linspace(y0, y1, 9)
    ky = lambda u: 1.0 + 0.25 * (lambda t: t * t * (3 - 2 * t))(float(np.clip((abs(u) - (xe - 0.28)) / 0.24, 0, 1)))
    Gr, Nn = ray_grid(us, vs, lambda u, v: (u, y1 - (y1 - v) * ky(u), 3.0), (0, 0, -1), 0.0)
    off = np.interp(vs, [y0, y0 + 0.05, y1 - 0.035, y1], [0.011, 0.011, 0.003, 0.003])[:, None, None]
    return patch(Gr + Nn * off, 0.004, Nn)


def surf_line(pts, d, off, r, every=2, smooth=5):
    path = []
    pts = list(pts)
    if every > 1: pts = pts[::every] + ([pts[-1]] if (len(pts) - 1) % every else [])
    for p in pts:
        q, n = hit(p, d)
        if q is not None: path.append(q + n * off)
    path = np.array(path)
    if smooth > 1 and len(path) > smooth:
        k = np.ones(smooth) / smooth; h = smooth // 2
        for c in range(3): path[h:-h, c] = np.convolve(path[:, c], k, 'valid')
    return tube(path, r, 4, cap=False)


def section_line(y, side, z_from, off, r, step=None):
    """door shut line at station y: up the side over the crease and the shoulder to under the window surround"""
    step = step or (0.006 if Q >= 0.8 else 0.012)
    tc = cut_t(y); t = np.linspace(-math.pi / 2 + 1e-3, tc, 8000)
    x, z = low(y, t); keep = z >= z_from; x, z = x[keep], z[keep]
    w = upper(y, 200, 40)['wall']; Lw = _arc(w); k_ = Lw <= 0.026
    if k_.sum() > 1: x, z = np.r_[x, w[k_][1:, 0]], np.r_[z, w[k_][1:, 1]]
    poly = np.c_[x, z]; seg = np.linalg.norm(np.diff(poly, axis=0), axis=1); L = np.r_[0, np.cumsum(seg)]
    q = np.unique(np.r_[np.arange(0, L[-1], step), L[-1], np.interp(cz(y), z, L) if z[0] < cz(y) < z[-1] else L[-1]])
    P2 = np.c_[np.interp(q, L, x), np.interp(q, L, z)]
    T = np.gradient(P2, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    N = np.c_[T[:, 1], -T[:, 0]]
    zc = float(ZB(y)) + (float(ZT(y)) - float(ZB(y))) * S['ZC']
    N *= np.sign(np.sum(N * (P2 - [0, zc]), axis=1))[:, None]
    runs, cur = [], []
    for (px, pz), (nx, nz) in zip(P2, N):
        p3 = np.array([side * px, y, pz]); n3 = np.array([side * nx, 0, nz])
        qh, nh = hit(p3 + n3 * 0.03, -n3)
        if qh is None or np.linalg.norm(qh - p3) > 0.012:
            if len(cur) > 3: runs.append(cur)
            cur = []; continue
        cur.append(qh + nh * off)
    if len(cur) > 3: runs.append(cur)
    out = []
    for rn in runs:
        rn = np.array(rn); rn[1:-1] = (rn[:-2] + rn[1:-1] + rn[2:]) / 3; out.append(tube(rn, r, 4, cap=False))
    return out


def zbelt(y): return upper(y, 60, 60)['wall'][0, 1]


def lid_lines(hx, y_in, y_edge, z_face, sgn, ev, off, r):
    """hood (sgn +1) or deck lid (sgn -1): a line across at y_in, side lines along the top to the end edge, each swinging round
    the crisp end turn-over down onto the end face, and the line across the end face at z_face"""
    lines = [surf_line([(x, y_in, 3.0) for x in np.linspace(-hx, hx, 80)], (0, 0, -1), off, r, every=ev)]
    yE, zE = y_edge - sgn * 0.03, z_face + 0.03
    for s in (1, -1):
        pts, dirs = [], []
        for y in np.linspace(y_in, yE, 70 if Q >= 0.8 else 36): pts.append((s * hx, y, 3.0)); dirs.append((0, 0, -1))
        for ph in np.radians(np.linspace(5, 85, 12 if Q >= 0.8 else 8)):
            u = np.array([0, sgn * math.sin(ph), math.cos(ph)]); pts.append(tuple(np.array([s * hx, yE, zE]) + u)); dirs.append(tuple(-u))
        path = []
        for p_, d_ in zip(pts, dirs):
            q, n = hit(p_, d_)
            if q is not None: path.append(q + n * off)
        q, n = hit((s * hx, sgn * 4.0, z_face), (0, -sgn, 0)); path.append(q + n * off)
        lines.append(tube(np.array(path), r, 4, cap=False))
    lines.append(surf_line([(x, sgn * 4.0, z_face) for x in np.linspace(-hx, hx, 80)], (0, -sgn, 0), off, r, every=ev))
    return lines


def build_shut_lines():
    lines = []; r, off = (0.0015, 0.0004) if GAME else (0.0028, 0.0016)   # game files: finer, flatter lines (thick tubes read as white tear lines)
    ev = 2 if Q >= 0.8 else 4
    yf, yr = S['door_y']; zs = S['zsill']
    for s in (1, -1):
        X = 3.0 * s; d = (-s, 0, 0)
        for y in (yf, yr):
            lines += section_line(y, s, zs, off, r, None if Q >= 0.8 else 0.016)
        lines.append(surf_line([(X, y, zs) for y in np.linspace(yf, yr, 90)], d, off, r, every=ev))
    lines += lid_lines(S['hood_x'], S['hood_y'][0], S['nose'] + S['end_r'], S['hood_front_z'], 1, ev, off, r)
    lines += lid_lines(S['deck_x'], S['deck_y0'], S['tail'] - S['end_r_back'], S['deck_rear_z'], -1, ev, off, r)
    return merge(*lines)


def build_handles():
    """chrome pull handles in the door skin under the belt, near the rear of the door"""
    out = []; yr = S['door_y'][1]
    for s in (1, -1):
        p, n = hit((3.0 * s, yr + 0.15, S.get('handle_z', 0.86)), (-s, 0, 0))
        V, F = rbox((0, 0, 0), (0.022, 0.16, 0.03), 0.010, 4); out.append((V + p + n * 0.006, F))
    return merge(*out)


def P_rr(w, h, y, r=0.45, n=24):
    """a rounded rectangle (half width w, half height h) in the x-z plane at y: superellipse, exponent 4"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s_ = np.cos(a), np.sin(a)
    return np.c_[w * np.sign(c) * np.abs(c) ** 0.5, np.full(n, y), h * np.sign(s_) * np.abs(s_) ** 0.5]


def build_mirrors():
    """body-colour racing mirrors: a foot on the door skin under the front corner of the glass (7 mm into it), a short stem,
    a bullet head pointing forward, mirror glass on its back"""
    parts = []; y_m = S['door_y'][0] - 0.12
    for s in ((-1,) if S.get('mirror_driver_only') else (1, -1)):     # '69 Boss: driver's mirror only (photos 1, 3, 5; none in photo 2)
        z = zbelt(y_m) - 0.035
        p, n = hit((3.0 * s, y_m, z), (-s, 0, 0))
        foot = rbox((0, 0, 0), (0.03, 0.10, 0.05), 0.012, 4); foot = (foot[0] + p + n * 0.008, foot[1])
        hc_ = p + n * 0.006 + [0, -0.01, 0.085]
        stem = tube([p + n * 0.012, p + n * 0.024 + [0, 0, 0.035], hc_ - n * 0.004 + [0, 0, -0.03]], 0.010, 10)
        if S.get('mirror_style') == 'racing':
            # '69-70 racing mirror (recon/boss429/v4/SPECS.md): 4.25 in pad, a squared-off housing that tapers to a rounded
            # nose pointing forward, flat glass on its back; head about 5 x 3 in, body colour
            hw_, hh_ = 0.064, 0.038; prof = []
            for t_ in np.linspace(0, 1, 9):
                ys_ = -0.012 + 0.085 * t_; k_ = 1 - 0.62 * t_ ** 1.6
                prof.append((ys_, hw_ * k_, hh_ * (1 - 0.35 * t_ ** 1.6)))
            rings_ = [P_rr(w_, h_, ys_) for ys_, w_, h_ in prof]
            head = loft(rings_, cap0=True, cap1=True); head = (np.asarray(head[0]) + hc_ + [s * 0.02, 0, 0], head[1])
            g0 = np.array([[x_, -0.0135, z_] for x_, z_ in P_rr(hw_ - 0.006, hh_ - 0.006, 0)[:, [0, 2]]])
            gl = (np.vstack([g0, [[0, -0.0135, 0]]]) + hc_ + [s * 0.02, 0, 0], [(len(g0), (i_ + 1) % len(g0), i_) for i_ in range(len(g0))])
            foot = rbox((0, 0, 0), (0.03, 0.108, 0.05), 0.012, 4); foot = (foot[0] + p + n * 0.008, foot[1])
            parts.append((s, [foot, stem, head], gl)); continue
        R = 0.040
        prof = [(0.0, 0.072), (0.015, 0.066), (0.026, 0.050), (0.035, 0.025), (R, 0.0), (R, -0.012), (0.0, -0.012)]   # bullet nose forward
        head = lathe(prof, 20, 'y'); head = (np.asarray(head[0]) + hc_, head[1])
        gl = lathe([(0.0, -0.0135), (R - 0.006, -0.0135)], 20, 'y'); gl = (np.asarray(gl[0]) + hc_, [tuple(reversed(f)) for f in gl[1]])
        parts.append((s, [foot, stem, head], gl))
    return parts


def kit_on_face(P, x, z, out, sink=0.0, rear=False, rename=None):
    yy, d = (-4.0, (0, 1, 0)) if rear else (4.0, (0, -1, 0))
    q, n = hit((x, yy, z), d); n = np.array([0.0, -1.0 if rear else 1.0, 0.0]) if n is None else n
    n = np.array([0.0, n[1], 0.0]); n /= np.linalg.norm(n)            # lamps and grille stand square to the car's axis
    for k, vfs in P.items():
        k2 = (rename or {}).get(k, k)
        for vf in vfs: out.setdefault(k2, []).append(LK.place(vf, q - n * sink, n))


HEAD = {'lamp_head_bucket': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
        'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head', 'lamp_head_reflector_satin': 'lamp_head_reflector_satin',
        'lamp_projector': 'lamp_projector', 'lamp_projector_ring': 'lamp_projector_ring', 'lamp_drl': 'lamp_drl'}

def grille_box(w, h, t, rows, cols, bar=0.010, frame=0.022, frame_mat='grille_surround'):
    """recessed grille opening: a surround standing t proud of the face, black back, a crate of thin bars t deep"""
    P = {frame_mat: [LK.frame_ring(w, h, 0.02, [(frame, -0.003), (frame, t), (frame - 0.006, t + 0.008), (0.006, t + 0.008),
                                                 (0.0, t + 0.002), (0.0, 0.002)], 5 if Q >= 0.8 else 4)],
         'grille': [LK.lens_grid(w + 0.004, h + 0.004, 0.02, 0.005, 8, 4, dome=0)]}
    bars = []
    for i in range(1, rows): bars.append(LK.box((0, t * 0.45, -h / 2 + h * i / rows), (w, t * 0.7, bar)))
    for j in range(1, cols): bars.append(LK.box((-w / 2 + w * j / cols, t * 0.45, 0), (bar, t * 0.7, h)))
    P['grille_bars'] = [merge(*bars)]
    return P


def pony_headlamp(R, depth=0.060, projector=False, halo_r=0.0):
    """round headlamp in a chrome bucket: a wide stepped chrome bucket lip, a satin (not mirror-white) reflector bowl, and either a
    sealed-beam bulb and shield ('70) or a dark projector lens in a chrome ring with an LED halo ring round it (restomod); thin clear
    lens in front so the insides read instead of a flat white disc"""
    seg = 32 if Q >= 0.8 else 18; P = {}
    LK.add_to(P, 'lamp_head_bucket', lathe([(0.0, -depth), (R * 0.6, -depth + 0.004), (R * 0.92, -depth * 0.6), (R * 1.02, -depth * 0.2),
                                            (R * 1.04, -0.006)], seg, 'y'))
    LK.add_to(P, 'lamp_drive_rim', lathe([(R * 1.00, -0.012), (R * 1.10, -0.006), (R * 1.17, 0.004), (R * 1.17, 0.010), (R * 1.12, 0.016),
                                          (R * 1.03, 0.017), (R * 0.97, 0.011), (R * 0.955, 0.002)], seg, 'y'))
    LK.add_to(P, 'lamp_head_reflector_satin', lathe([(R * 0.96, 0.001), (R * 0.80, -0.012), (R * 0.58, -0.026), (R * 0.40, -0.033),
                                                     (R * 0.20, -0.036), (0.0, -0.037)], seg, 'y'))
    if projector:
        LK.add_to(P, 'lamp_projector_ring', lathe([(R * 0.46, -0.020), (R * 0.47, -0.004), (R * 0.45, 0.000), (R * 0.37, 0.000),
                                                   (R * 0.36, -0.004)], seg, 'y'))
        LK.add_to(P, 'lamp_projector', LK.ball(R * 0.36, (0, -0.012, 0), seg, 8))
        if halo_r:
            a = np.linspace(0, 2 * math.pi, 48)
            LK.add_to(P, 'lamp_drl', tube(np.c_[R * halo_r * np.cos(a), np.full(48, -0.004), R * halo_r * np.sin(a)], 0.0042, 6, cap=False))
    else:
        LK.add_to(P, 'lamp_drive_bulb', LK.ball(R * 0.14, (0, -0.020, 0), 12, 6))
        LK.add_to(P, 'lamp_projector_ring', lathe([(0.0, -0.002), (R * 0.20, -0.004), (R * 0.22, -0.012)], 16, 'y'))   # chrome shield cap
    nr = 9 if Q >= 0.8 else 6; prof = []
    for i in range(nr + 1):
        rr = R * 0.955 * (1 - i / nr); dome = 0.006 * (1 - (rr / R) ** 2)
        prof.append((rr, 0.004 + dome + (0.0010 if (i % 2 and i < nr) else 0.0)))
    LK.add_to(P, 'lamp_drive', lathe(prof, seg, 'y'))
    return P


def front_fastback70():
    """'70 fastback face: a wide recessed black grille between the fenders with the two round headlamps in its outer ends and the
    two rectangular sport lamps inboard of them; a thin chrome blade bumper under it and a black chin spoiler"""
    out = {}; GZ, GW, GH, t = 0.655, 1.40, 0.232, 0.030
    gb = grille_box(GW, GH, t, 6, 28, 0.007); gb.pop('grille_surround')
    kit_on_face(gb, 0.0, GZ, out)                                   # black crate at the back of the recess (rays stop there)
    q, n = hit((0.76, 4.0, GZ), (0, -1, 0))                         # the nose face just outside the opening: the chrome lip ring
    ring = LK.frame_ring(1.44 + 0.012, 0.250 + 0.012, 0.035, [(0.016, -0.030), (0.016, 0.004), (0.010, 0.010), (0.002, 0.008), (0.0, -0.030)], 5 if Q >= 0.8 else 4)
    out.setdefault('grille_surround', []).append(LK.place(ring, np.array([0.0, q[1], GZ]), np.array([0, 1.0, 0])))
    for x in (-0.585, 0.585):
        kit_on_face(pony_headlamp(0.090), x, GZ, out, sink=-0.022, rename=HEAD)
    for x in (-0.36, 0.36):
        kit_on_face(LK.turn_lamp(0.13, 0.055, stand=0.044, q=Q), x, GZ, out, sink=-0.004)
    for sd in (1, -1):                                              # '70 fender-tip vents outboard of the grille: black slots, three bars
        bars = [LK.box((0, 0.012, -0.045 + 0.045 * k), (0.056, 0.020, 0.010)) for k in range(3)]
        kit_on_face({'grille': [LK.lens_grid(0.060, 0.140, 0.012, 0.004, 3, 4, dome=0)], 'grille_bars': [merge(*bars)]}, sd * 0.780, 0.640, out)
    return out


def bumpers_fastback70():
    yF, yR = S['bumper_y']
    fb = LK.channel_bumper(0.905, 0.085, wrap=0.30, wrap_r=0.10, depth=0.06, q=Q)['bumper_front'][0]
    fb = (np.asarray(fb[0]) + [0, yF - 0.006, 0.497], fb[1])
    V, F = LK.channel_bumper(0.850, 0.072, wrap=0.10, wrap_r=0.07, depth=0.06, q=Q)['bumper_front'][0]
    rb = (np.asarray(V) * [-1, -1, 1] + [0, yR + 0.006, 0.560], [tuple(reversed(f)) for f in F])
    br = []
    for x in (-0.48, 0.48):
        br.append(rbox((x, (S['nose'] + yF - 0.06) / 2 - 0.03, 0.49), (0.06, yF - 0.06 - S['nose'] + 0.06, 0.05), 0.01, 3))
        br.append(rbox((x, (S['tail'] + yR + 0.06) / 2 + 0.03, 0.55), (0.06, S['tail'] - yR - 0.06 + 0.06, 0.05), 0.01, 3))
    return fb, rb, merge(*br)


def chin_spoiler():
    """black chin spoiler under the front valance: a blade following the nose in plan, its top edge 1 cm into the skin"""
    xw = min(0.80, float(HW(S['nose'])) - 0.07)          # stays on the nose face (a narrow nose must not reach the wheels)
    us = np.linspace(-xw, xw, 33); rows = []
    z0_, z1_ = S.get('chin_z', (0.335, 0.290))
    for z in (z0_, z1_):
        row = []
        for x in us:
            p, n = hit((x, 4.0, z + 0.03), (0, -1, 0))
            yy = p[1] if p is not None else S['nose']
            row.append((x, yy + 0.012 + (z0_ - z) * 0.5, z))
        rows.append(row)
    Gr = np.array(rows); Nn = np.zeros_like(Gr); Nn[..., 1] = 1.0
    return patch(Gr, 0.016, Nn)


def rear_fastback70():
    """'70 fastback tail: a recessed black panel across the tail with three tall rectangular lamps a side (the inner one with a
    reverse lamp in its foot) and the pop-open fuel cap in the middle; plate in a pocket under the bumper; two exhaust tips"""
    out = {}; tz = 0.745
    kit_on_face({'lamp_tail_bezel': [LK.frame_ring(1.50, 0.215, 0.02, [(0.016, -0.003), (0.016, 0.026), (0.010, 0.032),
                                                                       (0.004, 0.030), (0.0, 0.022)], 4)],
                 'tail_panel': [LK.lens_grid(1.504, 0.219, 0.02, 0.004, 8, 3, dome=0)]}, 0.0, tz, out, rear=True)
    for s in (1, -1):
        for k, x in enumerate((0.325, 0.445, 0.565)):
            P = LK.tail_lamp(0.090, 0.165, 0.010, cells=1, rev_h=0.045 if k == 0 else 0.0, stand=0.020, q=Q)
            kit_on_face(P, s * x, tz, out, rear=True)
    cap = lathe([(0.0, 0.0), (0.058, 0.0), (0.058, 0.007), (0.052, 0.014), (0.036, 0.019), (0.0, 0.020)], 28, 'y')
    q, n = hit((0.0, -4.0, tz), (0, 1, 0))
    out['fuel_cap'] = [(np.asarray(cap[0]) * [1, -1, 1] + q + [0, -0.012, 0], [tuple(reversed(f)) for f in cap[1]])]
    kit_on_face({'plate_pocket': [LK.frame_ring(0.33, 0.150, 0.012, [(0.010, -0.004), (0.010, 0.008), (0.006, 0.011), (0.0, 0.009), (0.0, 0.002)], 4),
                                  LK.lens_grid(0.332, 0.152, 0.012, 0.0015, 4, 2, dome=0)],
                 'plate': [rbox((0, 0.006, 0), (0.30, 0.006, 0.14), 0.006, 3)]}, 0.0, 0.432, out, rear=True)
    ex = []
    for s in (1, -1):
        V, F = lathe([(0.0, 0.0), (0.032, 0.0), (0.032, 0.20), (0.028, 0.205), (0.024, 0.20), (0.024, 0.01), (0.0, 0.01)], 20)
        ex.append((xf(V, rotm('Z', math.pi), (s * 0.58, S['tail'] + 0.16, 0.300)), F))
    out['exhaust'] = [merge(*ex)]
    return out


def hood_z(x, y):
    p, n = hit((x, y, 3.0), (0, 0, -1)); return p


def scoop(sx, y0, y1, w, h0, h1, r=0.014, lip=0.0):
    """forward-facing scoop: crisp-edged ramp rising from the hood to an open mouth at y1 (the mouth set 2 cm back inside the lip)"""
    rings = []
    for y in np.linspace(y0, y1, max(8, int(16 * Q))):
        tt = (y - y0) / (y1 - y0); h = h0 + (h1 - h0) * tt ** 1.4; ww = w * (0.86 + 0.14 * tt)
        zb = hood_z(sx, y)[2] - 0.008
        pr = LK.rrect(ww, h + 0.008, min(r, (h + 0.008) / 2 - 1e-3), 4)
        rings.append(np.c_[sx + pr[:, 0], np.full(len(pr), y), zb + (h + 0.008) / 2 + pr[:, 1]])
    V, F = loft(rings, cap0=True, cap1=True)
    top = rings[-1]; zc = top[:, 2].mean(); hh = top[:, 2].max() - top[:, 2].min()
    m = LK.rrect(w - 0.04, hh - 0.026, 0.008, 4)
    Vm = np.c_[sx + m[:, 0], np.full(len(m), y1 - 0.02), zc + 0.004 + m[:, 1]]
    mouth = [(np.r_[Vm, [[sx, y1 - 0.02, zc + 0.004]]], [(len(m), i, (i + 1) % len(m)) for i in range(len(m))])]
    rim = LK.rrect(w - 0.012, hh - 0.010, 0.010, 4)
    ring_o = np.c_[sx + rim[:, 0], np.full(len(rim), y1 + 0.0005), zc + rim[:, 1]]
    ring_i = np.c_[sx + m[:, 0], np.full(len(m), y1 + 0.0005), zc + 0.004 + m[:, 1]]
    ring_b = ring_i.copy(); ring_b[:, 1] = y1 - 0.02
    mouth.append(loft([ring_o, ring_i, ring_b]))
    return (V, F), merge(*mouth)


def hood_pins(x, y):
    pins = []
    for s in (1, -1):
        p = hood_z(s * x, y)
        V, F = lathe([(0.0, -0.003), (0.024, -0.003), (0.024, 0.004), (0.020, 0.008), (0.0, 0.009)], 16, 'z'); pins.append((V + p, F))
        pins.append(tube([p + [0, 0, 0.004], p + [0, -0.06, 0.007], p + [0, -0.10, 0.004]], 0.0028, 6))
    return merge(*pins)


def hood_fastback70():
    """the shaker: a satin black scoop standing on the engine through a hole in the hood (black flange ring round its foot),
    its open mouth facing forward; two chrome hood pins at the front edge"""
    sc, mo = scoop(0.0, 1.24, 1.63, 0.36, 0.050, 0.098, r=0.020)
    ring = []
    for y in np.linspace(0.97, 1.42, 20):
        ring.append(y)
    us = np.linspace(-0.215, 0.215, max(12, int(23 * Q))); vs = np.linspace(1.205, 1.665, max(12, int(24 * Q)))
    Gr, Nn = ray_grid(us, vs, lambda u, v: (u, v, 3.0), (0, 0, -1), 0.003)
    flange = patch(Gr, 0.004, Nn)
    return {'hood_shaker': (sc, 'mech_shaker_black'), 'hood_scoop_mouths': (mo, 'mech_scoop_black'),
            'hood_shaker_flange': (flange, 'trim_surround_black'), 'hood_pins': (hood_pins(0.50, S['nose'] - 0.15), 'chrome_bright'),
            'rocker_moulding': (rocker_moulding(), 'chrome_bright')}


def decal(us, vs, f, d, off=0.0018, thick=0.0012):
    Gr, Nn = ray_grid(us, vs, f, d, off)
    return patch(Gr, thick, Nn)


def stripes_fastback70():
    """matte black hood centre panel (round the shaker) and a black side stripe riding just under the body crease"""
    out = []
    y1_ = S['nose'] - 0.11
    us = np.linspace(-0.40, 0.40, max(11, int(33 * Q))); vs = np.linspace(1.04, y1_, max(24, int(60 * Q)))
    def f(u, v):
        r = 0.04; cu = min(max(u, -0.40 + r), 0.40 - r); cv = min(max(v, 1.04 + r), y1_ - r); du, dv = u - cu, v - cv; L = math.hypot(du, dv)
        if L > r: u, v = cu + du * r / L, cv + dv * r / L
        return (u, v, 3.0)
    out.append(decal(us, vs, f, (0, 0, -1)))
    zr = S['crease_z']
    for s in (1, -1):
        ys = np.linspace(S['nose'] - 0.32, S['tail'] + 0.40, max(50, int(120 * Q))); zs = np.linspace(zr - 0.016, zr - 0.052, 5 if Q >= 0.8 else 3)
        def g(u, v, s=s):
            taper = float(np.clip((2.05 - u) / 0.25, 0, 1))
            return (3.0 * s, u, zr - 0.016 - (zr - 0.016 - v) * taper)
        Gr, Nn = ray_grid(ys, zs, g, (-s, 0, 0), 0.0018)
        if s < 0: Gr = Gr[:, ::-1]; Nn = Nn[:, ::-1]
        out.append(patch(Gr, 0.0012, Nn))
    for s in (1, -1):                                               # Mach 1 rocker: black lower band from arch to arch, bright moulding on top
        ys = np.linspace(S['wheel_front'][1] - S['arch_r'] - 0.02, S['wheel_rear'][1] + S['arch_r'] + 0.02, max(30, int(80 * Q)))
        zs = np.linspace(S['zsill'] + 0.012, 0.395, 4)
        Gr, Nn = ray_grid(ys, zs, lambda u, v, s=s: (3.0 * s, u, v), (-s, 0, 0), 0.0018)
        if s < 0: Gr = Gr[:, ::-1]; Nn = Nn[:, ::-1]
        out.append(patch(Gr, 0.0012, Nn))
    return merge(*out)


def rocker_moulding():
    out = []
    for s in (1, -1):
        pts = []
        for y in np.linspace(S['wheel_front'][1] - S['arch_r'] - 0.02, S['wheel_rear'][1] + S['arch_r'] + 0.02, max(30, int(80 * Q))):
            q, n = hit((3.0 * s, y, 0.400), (-s, 0, 0)); pts.append(q + [s * 0.004, 0, 0])
        out.append(tube(np.array(pts), 0.0055, 6))
    return merge(*out)


def slats_fastback70():
    """sport slats: a satin black louvre frame lying over the fastback backlight, 2 cm off the glass, two side rails and
    eleven slats, each tipped up at the back so the glass shows between them"""
    yt2 = y_where_h(S['roof_full'] - 0.05, False); yb2 = y_where_h(0.05, False)
    BLI = 0.12; rows = []
    G_ = cap_grid(yt2, yb2, BLI, max(24, int(60 * Q)), max(12, int(24 * Q)))
    n = orient(surf_normals(G_), G_, OUT_UP)
    out = []
    for s in (0, -1):
        rail = G_[:, s] + n[:, s] * 0.016
        out.append(tube(rail, 0.009, 6 if Q >= 0.8 else 5))
    for k in range(11):
        i = int(round(3 + k * (len(G_) - 7) / 10)); a = G_[i] + n[i] * 0.020
        dy = np.array([0, -0.046, 0.013])
        out.append(loft([a, a + dy * 0.5 + [0, 0, 0.004], a + dy], closed_c=False))
        out.append(loft([a + dy, a + dy * 0.5 - [0, 0, 0.004], a][::1], closed_c=False))
    return merge(*out)


def side_markers():
    """small side marker lamps on the front fenders (amber) and rear quarters (red): bezel, reflector, bulb, see-through lens"""
    out = {}
    for sd in (1, -1):
        for y, lens in ((2.13, 'lamp_side_amber'), (-2.22, 'lamp_side_red')):
            p, n = hit((3.0 * sd, y, 0.56), (-sd, 0, 0)); n = np.array([n[0], 0.0, 0.0]); n /= np.linalg.norm(n)
            P = LK.turn_lamp(0.080, 0.028, r=0.006, bezel=0.004, stand=0.014, q=Q)
            for k, vfs in P.items():
                k2 = {'lamp_turn': lens, 'lamp_turn_bezel': 'lamp_side_bezel', 'lamp_turn_reflector': 'lamp_side_reflector',
                      'lamp_turn_bulb': 'lamp_side_bulb'}[k]
                for vf in vfs: out.setdefault(k2, []).append(LK.place(vf, p - n * 0.003, n))
    return out


# ------------------------------------------------------------------ shared pony parts: flares, splitter, skirts, ducktail, dome, halo lamps
def flare(yc, zc, R, out, band, side, lip=0.012, full=1.2):
    """bolt-on body-colour fender flare round one arch: a band from the arch edge out to R+band, standing 'out' proud of the skin at
    the arch edge and blending into it at the outer rim, with a lip turning in under the edge"""
    zc = zc + S['arch_up']
    a0 = math.asin(np.clip((S['zsill'] + 0.01 - zc) / (R + band), -1, 1))
    angs = np.linspace(math.pi - a0, a0, max(24, int(60 * Q)))
    ts = np.linspace(0, 1, max(6, int(10 * Q)))
    Gr = np.zeros((len(angs), len(ts) + 1, 3))
    for i, a in enumerate(angs):
        for j, t in enumerate(ts):
            r = R + 0.004 + band * t; y, z = yc + r * math.cos(a), zc + r * math.sin(a)
            q, n = hit((3.0 * side, y, z), (-side, 0, 0))
            bx = q[0] if q is not None else side * float(HW(y))
            b = out * (1 - t * t * (3 - 2 * t)) ** full      # full < 1.2: a fuller, more muscular hip
            Gr[i, j + 1] = (bx + side * (b + 0.0015), y, z)
        y, z = yc + (R + 0.004) * math.cos(a), zc + (R + 0.004) * math.sin(a)
        Gr[i, 0] = (Gr[i, 1, 0] - side * lip, y - (R + 0.004) * math.cos(a) * 0.0, z)
        Gr[i, 0, 1:] = Gr[i, 1, 1:] - np.array([math.cos(a), math.sin(a)]) * 0.012
    if side < 0: Gr = Gr[:, ::-1]
    n = orient(surf_normals(Gr), Gr, OUT_SIDE)
    return patch(Gr, 0.004, n)


def flares(fo, ro, fb=0.12, rb=0.13, rfull=1.2):
    out = []
    for s_ in (1, -1):
        out.append(flare(S['wheel_front'][1], S['wheel_front'][2], S['arch_r'], fo, fb, s_))
        out.append(flare(S['wheel_rear'][1], S['wheel_rear'][2], S['arch_r'], ro, rb, s_, full=rfull))
    return merge(*out)


def splitter(depth=0.06, z=0.19, th=0.016, skirts=True):
    """carbon front splitter following the nose in plan, sticking out depth past it; side skirts along the sills"""
    out = []; us = np.linspace(-S['nose_hw'], S['nose_hw'], 41); row0, row1 = [], []
    for x in us:
        p, n = hit((x, 4.0, S['ZB0'] + 0.03), (0, -1, 0)); yy = p[1] if p is not None else S['nose'] - 0.1
        row0.append((x, yy - 0.05, z)); row1.append((x, yy + depth * (1 - (abs(x) / S['nose_hw']) ** 6) + 0.004, z))
    Gr = np.array([row0, row1]); Nn = np.zeros_like(Gr); Nn[..., 2] = 1
    out.append(patch(Gr, th, Nn))
    if skirts:
        y0, y1 = S['wheel_front'][1] - S['arch_r'] - 0.02, S['wheel_rear'][1] + S['arch_r'] + 0.02
        for s_ in (1, -1):
            rows = []
            for zz in (S['zsill'] - 0.005, z):
                row = []
                for y in np.linspace(y1, y0, 30):
                    q, nn = hit((3.0 * s_, y, S['zsill'] + 0.01), (-s_, 0, 0)); bx = q[0] if q is not None else s_ * 0.9
                    row.append((bx + s_ * (0.020 if zz < S['zsill'] - 0.001 else 0.030), y, zz))
                rows.append(row)
            Gr = np.array(rows)
            if s_ < 0: Gr = Gr[:, ::-1]
            out.append(patch(Gr, 0.03, orient(surf_normals(Gr), Gr, OUT_SIDE)))
    return merge(*out)


def ducktail(h=0.035, y0=None, nx=41):
    """body-colour ducktail spoiler moulded on the deck lid's back edge"""
    y0 = y0 or S['tail'] + 0.12; rings = []
    xe = S['deck_x'] + 0.04
    for x in np.linspace(-xe, xe, nx):
        q0 = hit((x, y0, 3.0), (0, 0, -1))[0]; q1 = hit((x, S['tail'] + 0.01, 3.0), (0, 0, -1))[0]
        k = 1 - (abs(x) / xe) ** 8
        z0, z1 = q0[2], q1[2]
        prof = [(y0 + 0.02, z0 - 0.004), (y0, z0 + 0.002), (S['tail'] + 0.03, z1 + h * k), (S['tail'] - 0.004, z1 + h * k - 0.004),
                (S['tail'] - 0.004, z1 - 0.012), (y0 + 0.02, z0 - 0.012)]
        rings.append(np.array([(x, py, pz) for py, pz in prof]))
    return loft(rings, cap0=True, cap1=True)


def hood_dome(x0, y0, y1, h, vent=None):
    """power-dome bulge laid on the hood: rises h in the middle with crisp-ish sides; optional black vent at its front"""
    us = np.linspace(-x0 - 0.06, x0 + 0.06, max(17, int(33 * Q))); vs = np.linspace(y0, y1, max(16, int(36 * Q)))
    Gr = np.zeros((len(vs), len(us), 3))
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            q = hit((u, v, 3.0), (0, 0, -1))[0]
            sx = float(np.clip((x0 + 0.06 - abs(u)) / 0.06, 0, 1)); sy = float(min(np.clip((v - y0) / 0.25, 0, 1), np.clip((y1 - v) / 0.10, 0, 1)))
            e = (sx * sx * (3 - 2 * sx)) * (sy * sy * (3 - 2 * sy))
            Gr[i, j] = q + [0, 0, 0.0015 + h * e]
    n = orient(surf_normals(Gr), Gr, OUT_UP)
    return patch(Gr, 0.004, n)


def halo(x, z, R, out):
    """LED halo ring round a round lamp (daytime running light), standing at the lamp's rim"""
    q, n = hit((x, 4.0, z), (0, -1, 0))
    a = np.linspace(0, 2 * math.pi, 40)
    ring = np.c_[x + R * np.cos(a), np.full(len(a), q[1] + 0.012 + out), z + R * np.sin(a)]
    return tube(ring, 0.0045, 6, cap=False)


def front_restomod69():
    """'69 restomod face: one blacked-out recess across the nose holding four round lamps with LED halo rings, a black mesh grille
    between the inner pair"""
    out = {}; GZ, t = 0.640, 0.030
    gb = grille_box(0.80, 0.180, 0.075, 5, 16, 0.008); gb.pop('grille_surround')
    kit_on_face(gb, 0.0, GZ, out)
    for x in (-0.765, -0.505, 0.505, 0.765):                     # '69 quad lamps: inner pair at the grille ends, outer pair in the fender tips
        kit_on_face(pony_headlamp(0.070, projector=True, halo_r=0.72), x, GZ, out, sink=-0.030, rename=HEAD)
    return out


def bumpers_black(fz, rz, fw=0.92, rw=0.92, fh=0.052, rh=0.052):
    yF, yR = S['bumper_y']
    fb = LK.channel_bumper(fw, fh, wrap=0.26, wrap_r=0.10, depth=0.05, q=Q)['bumper_front'][0]
    fb = (np.asarray(fb[0]) + [0, yF - 0.006, fz], fb[1])
    V, F = LK.channel_bumper(rw, rh, wrap=0.26, wrap_r=0.10, depth=0.05, q=Q)['bumper_front'][0]
    rb = (np.asarray(V) * [-1, -1, 1] + [0, yR + 0.006, rz], [tuple(reversed(f)) for f in F])
    br = []
    for x in (-0.48, 0.48):
        br.append(rbox((x, (S['nose'] + yF) / 2 - 0.03, fz), (0.06, yF - S['nose'] + 0.02, 0.04), 0.01, 3))
        br.append(rbox((x, (S['tail'] + yR) / 2 + 0.03, rz), (0.06, S['tail'] - yR + 0.02, 0.04), 0.01, 3))
    return fb, rb, merge(*br)


def tail_trio(xs, tz, w, h, panel_w, panel_h, bezel_black=True, rev=True, plate_z=0.43, exhausts=(), ex_z=0.25, ex_y=0.14):
    out = {}
    kit_on_face({'lamp_tail_bezel_black' if bezel_black else 'lamp_tail_bezel':
                     [LK.frame_ring(panel_w, panel_h, 0.02, [(0.012, -0.003), (0.012, 0.022), (0.006, 0.028), (0.0, 0.020)], 4)],
                 'tail_panel': [LK.lens_grid(panel_w + 0.004, panel_h + 0.004, 0.02, 0.004, 8, 3, dome=0)]}, 0.0, tz, out, rear=True)
    for sd in (1, -1):
        for k, x in enumerate(xs):
            P = LK.tail_lamp(w, h, 0.010, cells=1, rev_h=0.040 if (k == 0 and rev) else 0.0, stand=0.020, q=Q)
            if bezel_black: P['lamp_tail_bezel_black'] = P.pop('lamp_tail_bezel')
            kit_on_face(P, sd * x, tz, out, rear=True)
    kit_on_face({'plate_pocket': [LK.frame_ring(0.33, 0.150, 0.012, [(0.010, -0.004), (0.010, 0.008), (0.006, 0.011), (0.0, 0.009), (0.0, 0.002)], 4),
                                  LK.lens_grid(0.332, 0.152, 0.012, 0.0015, 4, 2, dome=0)],
                 'plate': [rbox((0, 0.006, 0), (0.30, 0.006, 0.14), 0.006, 3)]}, 0.0, plate_z, out, rear=True)
    ex = []
    for x in exhausts:
        V, F = lathe([(0.0, 0.0), (0.040, 0.0), (0.040, 0.18), (0.036, 0.185), (0.032, 0.18), (0.032, 0.01), (0.0, 0.01)], 24)
        ex.append((xf(V, rotm('Z', math.pi), (x, S['tail'] + ex_y, ex_z)), F))
    if ex: out['exhaust'] = [merge(*ex)]
    return out


def rear_restomod69():
    return tail_trio((0.375, 0.483, 0.591), 0.725, 0.098, 0.168, 1.42, 0.214, plate_z=0.420, exhausts=(-0.66, -0.56, 0.56, 0.66), ex_z=0.255)


def quarter_scoops(y=-0.80, z=0.700, L=0.26, H=0.09, out_=0.045):
    """small body-colour scoops on the rear quarters ahead of the rear arch, open mouths facing forward"""
    sc, mo = [], []
    for sd in (1, -1):
        q, n = hit((3.0 * sd, y, z), (-sd, 0, 0)); rings = []
        for t in np.linspace(0, 1, 8):
            yy = y + L / 2 - L * t; o = 0.004 + out_ * t ** 1.3
            qq, _ = hit((3.0 * sd, yy, z), (-sd, 0, 0)); bx = qq[0]
            pr = LK.rrect(o + 0.008, H * (0.7 + 0.3 * t), 0.008, 3)
            rings.append(np.c_[bx + sd * (pr[:, 0] + (o + 0.008) / 2 - 0.006), np.full(len(pr), yy), z + pr[:, 1]])
        sc.append(loft(rings[::-1], cap0=True, cap1=True))
        e = rings[-1]; c = e.mean(0); m = c + (e - c) * 0.78; m[:, 1] += 0.012
        mo.append((np.r_[m, [c + [0, 0.012, 0]]], [(len(m), i, (i + 1) % len(m)) for i in range(len(m))]))
    return merge(*sc), merge(*mo)


def canards():
    """two carbon dive planes on each front corner, standing off the nose face"""
    out = []
    for sd in (1, -1):
        for k, z in enumerate((0.36, 0.43)):
            q, n = hit((sd * 0.80, 4.0, z), (0, -1, 0)); y0 = q[1] - 0.01 if q is not None else S['nose'] - 0.05
            L = 0.16 - 0.03 * k
            V = [(sd * 0.70, y0 - 0.03, z - 0.006), (sd * 0.70, y0 + 0.035, z - 0.020), (sd * (0.70 + L), y0 + 0.02, z + 0.030), (sd * (0.70 + L), y0 - 0.06, z + 0.045)]
            G_ = np.array([V[:2], V[3:1:-1]])
            Nn = np.zeros_like(G_); Nn[..., 2] = 1
            out.append(patch(G_, 0.008, Nn))
    return merge(*out)


def hood_restomod69():
    sc, mo = quarter_scoops(y=-0.585, z=0.640, L=0.32, H=0.290, out_=0.088)  # the Scorched car's big rear-quarter scoops
    hs, hm = scoop(0.0, 1.70, 2.12, 0.52, 0.020, 0.062, r=0.018)    # big hood scoop at the front of the dome
    vent = []
    for k in range(5):
        y = 1.17 + k * 0.05
        q = hit((0.0, y, 3.0), (0, 0, -1))[0]
        vent.append(rbox((0, y, q[2] + 0.024), (0.30, 0.022, 0.012), 0.004, 3))
    return {'hood_dome': (hood_dome(0.34, 1.06, 1.66, 0.024), 'paint_body'), 'side_scoops': (sc, 'paint_body'),
            'hood_scoop': (hs, 'paint_body'), 'hood_scoop_mouths': (hm, 'mech_scoop_black'), 'canards': (canards(), 'carbon_gloss'),
            'side_scoop_mouths': (mo, 'mech_scoop_black'), 'vents_hood': (merge(*vent), 'mech_grille_back'),
            'flares': (flares(0.092, 0.124, 0.110, 0.235, rfull=0.85), 'paint_body'), 'splitter': (splitter(0.09, 0.222), 'carbon_gloss'),
            'spoiler_ducktail': (ducktail(0.038), 'paint_body')}


def arch_profile(y, z, R, n):
    """round arch in the side view: a circle a little above the axle, feet running straight down past the sill"""
    zc = z + S['arch_up']
    a0 = math.asin(np.clip((S['zsill'] - 0.06 - zc) / R, -1, 1))
    ang = np.linspace(math.pi - a0, a0, n)
    pts = np.c_[y + R * np.cos(ang), zc + R * np.sin(ang)]
    feet0 = [y + R * math.cos(math.pi - a0), zc - 0.75]; feet1 = [y + R * math.cos(a0), zc - 0.75]
    return np.r_[[feet0], pts, [feet1]]


# ------------------------------------------------------------------ Widebody Pony (modern pony car, game slot 72_widebody_pony)
def hex_mesh(w, h, a=0.022, t=0.045, bar=0.006):
    """honeycomb grille insert in the kit's local frame (x across, y out of the face, z up): flat-top hex cells of side a, each cell
    drawing its top and two right-hand edges so the cells tile; bars t deep standing on a black back"""
    bars = []; dx, dz = 1.5 * a, math.sqrt(3) * a
    for i in range(-int(w / dx) - 2, int(w / dx) + 3):
        for j in range(-int(h / dz) - 2, int(h / dz) + 3):
            cx, cz = i * dx, j * dz + (dz / 2 if i % 2 else 0.0)
            for ang in (0.0, 60.0, -60.0):
                ar = math.radians(ang)
                mx = cx + (0.0 if ang == 0 else 0.75 * a); mz = cz + (dz / 2 if ang == 0 else (dz / 4 if ang > 0 else -dz / 4))
                if abs(mx) > w / 2 - 0.012 or abs(mz) > h / 2 - 0.010: continue
                V, F = LK.box((0, 0, 0), (a + bar, t, bar))
                bars.append((xf(V, rotm('Y', -ar) if ang else None, (mx, t / 2 + 0.002, mz)), F))
    return {'grille': [LK.lens_grid(w + 0.004, h + 0.004, 0.02, 0.004, 8, 4, dome=0)], 'grille_bars': [merge(*bars)]}


def led_headlamp(w, h, slant, sd):
    """modern slim LED headlamp: smoked black housing tilted up to the outer corner, three projector cells in chrome rings, an
    L-shaped LED daytime strip along the top and down the outer end, clear lens over it all (local frame, back at y=0)"""
    P = {}; t = 0.030; seg = 20 if Q >= 0.8 else 12
    LK.add_to(P, 'lamp_drl_bezel', LK.lens_grid(w + 0.004, h + 0.004, 0.010, 0.006, 6, 3, dome=0))   # smoked black back
    LK.add_to(P, 'lamp_drl_bezel', LK.frame_ring(w, h, 0.010, [(0.008, -0.003), (0.008, t - 0.004), (0.004, t + 0.002), (0.0, t - 0.002)], 4))
    for k in range(3):
        x = -w / 2 + w * (0.30 + 0.20 * k) * (1 if sd > 0 else 1)
        x = x if sd > 0 else -x
        LK.add_to(P, 'lamp_projector_ring', (lathe([(h * 0.30, 0.004), (h * 0.31, 0.016), (h * 0.26, 0.018), (h * 0.24, 0.012)], seg, 'y')[0] + [x, 0, -h * 0.08], lathe([(h * 0.30, 0.004), (h * 0.31, 0.016), (h * 0.26, 0.018), (h * 0.24, 0.012)], seg, 'y')[1]))
        V_, F_ = LK.ball(h * 0.24, (x, 0.012, -h * 0.08), seg, 7); LK.add_to(P, 'lamp_projector', (V_, F_))
    xo = sd * (w / 2 - 0.010); zt = h / 2 - 0.008
    LK.add_to(P, 'lamp_drl', tube([(-xo * 0.85, 0.020, zt), (xo, 0.020, zt), (xo, 0.020, -h / 2 + 0.010)], 0.0040, 6))
    LK.add_to(P, 'lamp_drive', LK.lens_grid(w + 0.002, h + 0.002, 0.010, t, 6, 3, dome=0.003))
    rot = rotm('Y', sd * math.radians(slant))
    return {k: [(xf(np.asarray(V), rot, (0, 0, 0)), F) for V, F in v] for k, v in P.items()}


def front_widebody():
    """modern pony face: a tall flat nose with an upper honeycomb grille, a body-colour bar, a lower honeycomb grille, finned corner
    intakes, and slim LED headlamps across the top corners with a light bar under each"""
    out = {}
    kit_on_face(hex_mesh(1.02, 0.180, 0.022, 0.050), 0.0, 0.545, out)
    kit_on_face(hex_mesh(0.86, 0.084, 0.020, 0.045), 0.0, 0.335, out)
    for sd in (1, -1):
        fins = [LK.box((-0.060 + 0.030 * k, 0.026, 0.0), (0.007, 0.048, 0.15)) for k in range(5)]
        kit_on_face({'grille': [LK.lens_grid(0.150, 0.170, 0.02, 0.004, 4, 4, dome=0)], 'grille_bars': [merge(*fins)]}, sd * 0.540, 0.370, out)
        kit_on_face(led_headlamp(0.28, 0.062, -7.0, sd), sd * 0.470, 0.690, out, sink=-0.004, rename=HEAD)
    return out


def rear_widebody():
    """tail: a black band across the tail with three upright LED bars a side (the inner one with a reverse lamp in its foot), plate
    pocket under it, a carbon diffuser with fins between the two pairs of exhaust tips"""
    out = tail_trio((0.585, 0.650, 0.715), 0.818, 0.044, 0.112, 1.58, 0.134, rev=False, plate_z=0.585,
                    exhausts=(-0.705, -0.612, 0.612, 0.705), ex_z=0.385, ex_y=0.165)
    fins = [LK.box((-0.48 + 0.12 * k, 0.034, -0.01), (0.008, 0.050, 0.15)) for k in range(9)]
    kit_on_face({'diffuser': [rbox((0, 0.005, 0), (1.10, 0.010, 0.165), 0.006, 3)], 'diffuser_fins': [merge(*fins)]}, 0.0, 0.405, out, rear=True)
    return out


def fender_vents():
    """black vent behind each front arch: a dark slot laid on the fender with three thin fins across it"""
    out = []
    for sd in (1, -1):
        ys = np.linspace(0.86, 0.74, 8); zs = np.linspace(0.62, 0.79, 8)
        def f(u, v, sd=sd):
            return (3.0 * sd, u - 0.25 * (v - 0.62), v)
        Gr, Nn = ray_grid(ys, zs, f, (-sd, 0, 0), 0.0018)
        if sd < 0: Gr = Gr[:, ::-1]; Nn = Nn[:, ::-1]
        out.append(patch(Gr, 0.0012, Nn))
        for k in range(3):
            v = 0.655 + 0.05 * k; row = []
            for u in np.linspace(0.85, 0.75, 6):
                q, n = hit((3.0 * sd, u - 0.25 * (v - 0.62), v), (-sd, 0, 0)); row.append(q)
            row = np.array(row)
            out.append(tube(row + [sd * 0.006, 0, 0], 0.005, 6))
    return merge(*out)


def hood_widebody():
    sc, mo = scoop(0.0, 1.56, 1.98, 0.34, 0.020, 0.050, r=0.016)
    vent = []
    for sd in (1, -1):
        for k in range(5):
            y = 1.30 + k * 0.055; q = hit((sd * 0.38, y, 3.0), (0, 0, -1))[0]
            vent.append(rbox((sd * 0.38, y, q[2] + 0.002), (0.20, 0.024, 0.010), 0.004, 3))
    return {'hood_scoop': (sc, 'paint_body'), 'hood_scoop_mouths': (mo, 'mech_scoop_black'),
            'vents_hood': (merge(*vent), 'mech_grille_back'), 'vents_fender': (fender_vents(), 'mech_grille_back'),
            'flares': (flares(0.086, 0.098, 0.110, 0.120), 'paint_body'), 'splitter': (splitter(0.0, 0.245), 'carbon_gloss'),
            'spoiler_ducktail': (ducktail(0.072), 'paint_body')}


# ------------------------------------------------------------------ Boss 429 ('69 SportsRoof, Edgar's photos 2026-11-28)
def front_boss429():
    """'69 face: chrome-ringed recess across the nose, black egg-crate grille, four round sealed-beam lamps in chrome bezels
    (inner pair at the grille ends, outer pair in the fender tips), no badge"""
    out = {}; G5 = S.get('grille_v5')
    GZ, RW, RH = (G5[2], G5[0], G5[1]) if G5 else (0.640, 1.10, 0.190)
    gb = grille_box(0.74 if not G5 else RW - 0.34, 0.180 if not G5 else RH - 0.020, 0.070, 5, 16, 0.008); gb.pop('grille_surround')
    kit_on_face(gb, 0.0, GZ, out)
    q, n = hit((0.0, 4.0, GZ + 0.13), (0, -1, 0))
    ring = LK.frame_ring(RW + 0.02 + 0.012, RH + 0.01 + 0.012, 0.035, [(0.012, -0.030), (0.012, 0.004), (0.008, 0.009), (0.002, 0.007), (0.0, -0.030)], 5 if Q >= 0.8 else 4)
    rv, rf = LK.place(ring, np.array([0.0, q[1] - 0.004, GZ]), np.array([0, 1.0, 0]))
    if S.get('brow'):           # v6: the chrome ring follows the face set back under the brow
        rv = np.asarray(rv, float).copy(); rv[:, 1] += [float(lean(S['nose'], v[2], v[0])) - float(lean(S['nose'], GZ + 0.13, v[0])) for v in rv]
    out.setdefault('grille_surround', []).append((rv, rf))
    xs_ = G5[3] if G5 else (0.455, 0.690)
    for x in (-xs_[1], -xs_[0], xs_[0], xs_[1]):
        kit_on_face(pony_headlamp(0.068), x, GZ, out, sink=-0.030 if not G5 else -0.048, rename=HEAD)
    return out


def bumpers_boss429():
    yF, yR = S['bumper_y']
    fb = LK.channel_bumper(0.835, 0.080, wrap=0.30, wrap_r=0.10, depth=0.06, q=Q)['bumper_front'][0]
    zf_, zr_ = S.get('bumper_z', (0.490, 0.535))
    fb = (np.asarray(fb[0]) + [0, yF - 0.006, zf_], fb[1])
    V, F = LK.channel_bumper(0.800, 0.078, wrap=0.24, wrap_r=0.09, depth=0.06, q=Q)['bumper_front'][0]
    rb = (np.asarray(V) * [-1, -1, 1] + [0, yR + 0.006, zr_], [tuple(reversed(f)) for f in F])
    br = []
    for x in (-0.48, 0.48):
        br.append(rbox((x, (S['nose'] + yF - 0.06) / 2 - 0.03, zf_), (0.06, yF - 0.06 - S['nose'] + 0.06, 0.05), 0.01, 3))
        br.append(rbox((x, (S['tail'] + yR + 0.06) / 2 + 0.03, zr_), (0.06, S['tail'] - yR - 0.06 + 0.06, 0.05), 0.01, 3))
    return fb, rb, merge(*br)


def rear_boss429():
    """'69 tail: three tall lamps a side in chrome bezels on a black panel, pop-open fuel cap in the middle, plate under the
    bumper, two exhaust tips"""
    T5 = S.get('tail_v5')       # v5 (rear photo): tall narrow lenses near the panel ends, a black panel almost the full tail width
    if T5: out = tail_trio(tuple(T5['xs']), T5['z'], T5['w'], T5['h'], T5['panel'][0], T5['panel'][1], bezel_black=False,
                           plate_z=T5.get('plate_z', 0.370), exhausts=(-0.54, 0.54), ex_z=0.27)
    else: out = tail_trio((0.345, 0.443, 0.541), 0.735, 0.084, 0.160, 1.26, 0.205, bezel_black=False, plate_z=0.370,
                    exhausts=(-0.54, 0.54), ex_z=0.27)
    cap = lathe([(0.0, 0.0), (0.055, 0.0), (0.055, 0.007), (0.049, 0.014), (0.034, 0.019), (0.0, 0.020)], 28, 'y')
    q, n = hit((0.0, -4.0, T5['z'] if T5 else 0.735), (0, 1, 0))
    out['fuel_cap'] = [(np.asarray(cap[0]) * [1, -1, 1] + q + [0, -0.012, 0], [tuple(reversed(f)) for f in cap[1]])]
    return out


def scoop_flow(y0, y1, w, h, nx=56, ny=44):
    """v5 Boss 429 scoop (reference photos + the reproduction part's size): a low flat-topped scoop whose sides roll down and
    fade into the hood (no box edges), narrowing and sinking into the hood towards the rear; at the front a body-colour lip
    over a wide dark mouth. Returns (scoop skin, mouth)."""
    nx = max(24, int(nx * Q)); ny = max(20, int(ny * Q))
    def hy(u):
        s_ = np.clip(u / 0.62, 0, 1); return h * (3 * s_ ** 2 - 2 * s_ ** 3)
    def half(u): return w / 2 * (0.78 + 0.22 * u)
    def g(xr):                                   # xr = |x| / half width
        core = 0.70; edge = 1.16
        crown = 1 - 0.06 * np.minimum(xr, core) ** 2
        f = np.where(xr <= core, 1.0, np.where(xr >= edge, 0.0, 0.5 * (1 + np.cos(np.pi * (xr - core) / (edge - core)))))
        return crown * f
    us = np.linspace(0, 1, ny); rows = []
    for u in us:
        y = y0 + (y1 - y0) * u; hw = half(u) * 1.16
        xs = hw * np.sin(np.linspace(-np.pi / 2, np.pi / 2, nx))
        zz = np.array([hood_z(x, y)[2] for x in xs]) + hy(u) * g(np.abs(xs) / half(u)) + 0.0012
        rows.append(np.c_[xs, np.full(nx, y), zz])
    top = np.array(rows)
    # front lip: the last row rolls down 18 mm and tucks 6 mm back
    last = top[-1]; hz = np.array([hood_z(x, y1)[2] for x in last[:, 0]]) + 0.0012
    lip = []
    for k, t in enumerate(np.linspace(0, 1, 7)[1:]):
        dz = np.minimum(0.018 * np.sin(t * np.pi / 2), last[:, 2] - hz)
        lip.append(np.c_[last[:, 0], np.full(nx, y1 + 0.004 * np.sin(t * np.pi) - 0.006 * t), last[:, 2] - dz])
    skin = np.r_[top, np.array(lip)]
    V, F = G.patch(skin)
    # dark mouth: from under the lip down to the hood, set back 5 mm, over the flat middle of the scoop
    ml = lip[-1]; keep = np.abs(ml[:, 0]) < half(1.0) * 0.92
    a = ml[keep]; b = np.c_[a[:, 0], a[:, 1] - 0.004, np.array([hood_z(x, y1 - 0.01)[2] for x in a[:, 0]]) + 0.002]
    a = a + [0, -0.004, 0]
    Vm, Fm = G.patch(np.array([a, (a + b) / 2, b]))
    return (V, F), (Vm, Fm)


def decal_text(text='BOSS\n429', y=0.86, z=0.58, size=0.075, off=0.0012):
    """v7: the 'BOSS 429' decals on both front fenders (the car's only outside identification, per the published
    descriptions); a flat text mesh laid on the fender skin, reading left to right from each side"""
    cu = bpy.data.curves.new('decal_txt', 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.space_line = 0.95; cu.extrude = 0.0004; cu.resolution_u = 6
    ob = bpy.data.objects.new('decal_txt', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    import bmesh as _b
    bm = _b.new(); bm.from_mesh(me); _b.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    TV = np.array([v.co[:] for v in me.vertices]); TF = [tuple(p.vertices) for p in me.polygons]
    ob.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    out = []
    for sd in (1, -1):
        V = []
        for u, v, w in TV:
            q, n = hit((3.0 * sd, y + sd * u, z + v), (-sd, 0, 0))
            V.append(q + n * (off + w + 0.0004))
        F = TF if sd > 0 else [tuple(reversed(f)) for f in TF]
        out.append((np.array(V), F))
    return merge(*out)


def hood_boss429():
    """the Boss 429 hood scoop: a big low flat scoop on the front half of the hood, open mouth facing forward; the '69
    SportsRoof dummy scoops on the rear quarters behind the doors; black chin spoiler"""
    # size from the researched part (recon/boss429/v4/SPECS.md): 26-27.75 in long, 21.25-23 in wide, 3.5-4.5 in tall at the mouth
    y1 = S.get('scoop_y1', 1.70); L_, W_, H_ = S.get('scoop_lwh', (0.75, 0.66, 0.085))
    if S.get('scoop_style') == 'flow': hs, hm = scoop_flow(y1 - L_, y1, W_, H_)
    else: hs, hm = scoop(0.0, y1 - L_, y1, W_, 0.018, H_, r=0.016)
    sc, mo = quarter_scoops(y=-1.02, z=0.815, L=0.20, H=0.070, out_=0.028)
    out = {'hood_scoop': (hs, 'paint_body'), 'hood_scoop_mouths': (hm, 'mech_scoop_black'),
           'side_scoops': (sc, 'paint_body'), 'side_scoop_mouths': (mo, 'mech_scoop_black')}
    if S.get('decal_boss'): out['decal_boss429'] = (decal_text(**S['decal_boss']), 'paint_livery_white')
    if S.get('ducktail_h'): out['spoiler_ducktail'] = (ducktail(S['ducktail_h'], S['tail'] + S.get('ducktail_len', 0.14)), 'paint_body')
    return out


RECESS = {'boss429': [(1.10, 0.190, 0.03, 0.640, 2.090, 3.0, 'mech_grille_recess')],
          'fastback70': [(1.44, 0.250, 0.03, 0.655, 2.300, 3.0, 'mech_grille_recess'),
                         (0.062, 0.142, 0.012, 0.640, 2.330, 3.0, 'mech_grille_recess', 0.780), (0.062, 0.142, 0.012, 0.640, 2.330, 3.0, 'mech_grille_recess', -0.780)],
          'restomod69': [(1.24, 0.196, 0.03, 0.640, 2.320, 3.0, 'mech_grille_recess'),
                         (0.176, 0.176, 0.086, 0.640, 2.330, 3.0, 'mech_grille_recess', 0.765), (0.176, 0.176, 0.086, 0.640, 2.330, 3.0, 'mech_grille_recess', -0.765)],
          'widebody': [(1.06, 0.200, 0.03, 0.545, 2.310, 3.0, 'mech_grille_recess'), (0.90, 0.100, 0.03, 0.335, 2.320, 3.0, 'mech_grille_recess'),
                       (0.155, 0.175, 0.02, 0.370, 2.270, 3.0, 'mech_grille_recess', 0.540), (0.155, 0.175, 0.02, 0.370, 2.270, 3.0, 'mech_grille_recess', -0.540),
                       (0.295, 0.066, 0.012, 0.690, 2.330, 3.0, 'mech_grille_recess', 0.470), (0.295, 0.066, 0.012, 0.690, 2.330, 3.0, 'mech_grille_recess', -0.470),
                       (1.60, 0.130, 0.02, 0.818, -3.0, -2.388, 'mech_grille_recess'), (0.90, 0.150, 0.02, 0.405, -3.0, -2.372, 'mech_grille_recess')]}


CARS = {'boss429': dict(front=front_boss429, bumpers=bumpers_boss429, rear=rear_boss429, hood=hood_boss429, chin=chin_spoiler),
        'fastback70': dict(front=front_fastback70, bumpers=bumpers_fastback70, rear=rear_fastback70, hood=hood_fastback70,
                           stripes=stripes_fastback70),
        'restomod69': dict(front=front_restomod69, bumpers=None,          # the Scorched car runs no bumper bars: splitter and lip only
                           rear=rear_restomod69, hood=hood_restomod69, bumper_mat='paint_body'),
        'widebody': dict(front=front_widebody, bumpers=None, rear=rear_widebody, hood=hood_widebody)}


# ------------------------------------------------------------------ interior (seen through the glass)
def build_interior():
    """cabin seen through the glass, sized to the car: tub (floor, firewall, door and quarter trim, bulkhead), two high-back
    buckets, a rear bench, console, dash and wheel. The dash sits under the windshield, clear of the cowl"""
    hw = float(HW(0.0)); xd = hw - 0.12; yw = Y_WS0; yr = S['wheel_rear'][1]
    tub = [rbox((0, -0.05, 0.33), (2 * xd, 1.60, 0.06), 0.02, 3),
           rbox((0, yr + 0.16, 0.43), (2 * xd - 0.46, 0.56, 0.06), 0.02, 3),
           rbox((0, yw - 0.03, 0.58), (2 * xd, 0.05, 0.46), 0.02, 3)]
    for s in (1, -1):
        tub.append(rbox((s * xd, -0.05, 0.62), (0.05, 1.50, 0.52), 0.02, 3))
        tub.append(rbox((s * (xd - 0.20), yr + 0.19, 0.68), (0.05, 0.50, 0.46), 0.02, 3))
    tub.append(rbox((0, yr - 0.13, 0.72), (2 * xd - 0.44, 0.08, 0.52), 0.02, 3))
    if S.get('drop'):                                               # tub walls follow a lowered belt down
        tub = [(np.where(np.asarray(V_)[:, 2:3] > 0.6, np.asarray(V_) - [0, 0, S['drop']], np.asarray(V_)), F_) for V_, F_ in tub]
    seats = []
    for s in (1, -1):
        ys_ = yw - 0.85                                             # front buckets sit a fixed reach behind the windshield foot
        seats.append(rbox((s * 0.37, ys_, 0.42), (0.50, 0.52, 0.12), 0.05, 4))
        V_, F_ = rbox((0, 0, 0), (0.48, 0.11, 0.60), 0.05, 4); seats.append((xf(V_, rotm('X', math.radians(-14)), (s * 0.37, ys_ - 0.28, 0.77)), F_))
    seats.append(rbox((0, yr + 0.24, 0.52), (2 * xd - 0.52, 0.46, 0.12), 0.05, 4))
    V_, F_ = rbox((0, 0, 0), (2 * xd - 0.52, 0.11, 0.36), 0.05, 4); seats.append((xf(V_, rotm('X', math.radians(-24)), (0, yr - 0.03, 0.74)), F_))
    seats.append(rbox((0, yw - 0.625, 0.48), (0.22, 0.62, 0.18), 0.03, 3))
    dash = [rbox((0, yw - 0.20, 0.80), (2 * xd, 0.26, 0.14), 0.05, 4)]
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False); R_ = 0.185
    c = np.array([-0.37, yw - 0.42, 0.84]); tilt = math.radians(25)
    ring = np.c_[R_ * np.cos(a), R_ * np.sin(a) * math.sin(tilt), R_ * np.sin(a) * math.cos(tilt)] + c
    wheel_ = [tube(np.r_[ring, ring[:1]], 0.014, 8), tube([c, c + [0, 0.18, -0.06]], 0.022, 8)]
    return merge(*tub), merge(*seats), merge(*dash), merge(*wheel_)


def build_under():
    parts = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        parts.append(tube([(-x + 0.08, y, z), (x - 0.08, y, z)], 0.035, 12))
    return merge(*parts)


# ------------------------------------------------------------------ wheels: Rallye-style steel wheel, trim ring, cap, tyre
def wheel(side, rear=False):
    R, W, rr = S['tyre_r'], S.get('tyre_w_rear', S['tyre_w']) if rear else S['tyre_w'], S['rim_r']
    seg = int(56 * Q) // 2 * 2
    prof = []
    for t in np.linspace(0, 1, 9):
        prof.append((rr + 0.012 + (R - 0.03 - rr - 0.012) * t, -W / 2 * (0.84 + 0.14 * math.sin(t * math.pi * 0.85))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.03 + 0.03 * math.sin(a), -(W / 2 - 0.03) - 0.03 * math.cos(a)))
    gro = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(-(W / 2 - 0.03), W / 2 - 0.03, 14):
        prof.append((R - (0.007 if min(abs(x / W - g) for g in gro) < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.03 + 0.03 * math.cos(a), (W / 2 - 0.03) + 0.03 * math.sin(a)))
    for t in np.linspace(0, 1, 9)[1:]:
        prof.append((R - 0.03 - (R - 0.03 - rr - 0.012) * t, W / 2 * (0.84 + 0.14 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x')
    f = W / 2 * 0.50
    rim = lathe([(rr - 0.03, -W / 2 * 0.9), (rr + 0.008, -W / 2 * 0.86), (rr + 0.012, -W / 2 * 0.78), (rr - 0.008, -W / 2 * 0.7),
                 (rr - 0.008, W / 2 * 0.70), (rr - 0.02, f + 0.006), (rr * 0.70, f), (rr * 0.52, f + 0.016), (rr * 0.36, f + 0.020),
                 (0.0, f + 0.020)], seg, 'x')
    trim = lathe([(rr - 0.024, f + 0.008), (rr - 0.004, W / 2 * 0.80), (rr + 0.014, W / 2 * 0.86), (rr + 0.014, W / 2 * 0.80),
                  (rr - 0.004, W / 2 * 0.70), (rr - 0.024, f + 0.004)], seg, 'x')      # chrome trim ring
    slots = []
    for k in range(5):                                       # five Rallye slots (dark recesses through the wheel face)
        a = (k + 0.5) * 2 * math.pi / 5
        V, F = rbox((0, 0, 0), (0.010, 0.030, 0.062), 0.012, 3)
        slots.append((xf(V, rotm('X', a), (f + 0.004, rr * 0.62 * math.cos(a), rr * 0.62 * math.sin(a))), F))
    cap = lathe([(0.0, f + 0.058), (0.035, f + 0.055), (0.058, f + 0.040), (0.066, f + 0.022), (0.066, f + 0.016), (0.0, f + 0.016)], 28, 'x')
    nuts = []
    for k in range(5):
        a = k * 2 * math.pi / 5
        V, F = lathe([(0.0, 0), (0.010, 0), (0.010, 0.022), (0.0, 0.026)], 8, 'x')
        nuts.append((xf(V, None, (f + 0.016, 0.086 * math.cos(a), 0.086 * math.sin(a))), F))
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.26), (0.0, -W / 2 * 0.26)], seg, 'x')
    disc = lathe([(0.05, -W / 2 * 0.05), (rr - 0.045, -W / 2 * 0.05), (rr - 0.045, W / 2 * 0.10), (0.05, W / 2 * 0.10)], seg, 'x')
    V, F = rbox((0, 0, 0), (0.05, 0.09, 0.06), 0.012, 3)
    cal = (xf(V, rotm('X', math.radians(-35)), (W / 2 * 0.03, (rr - 0.05) * math.sin(math.radians(35)), (rr - 0.05) * math.cos(math.radians(35)))), F)
    parts = [tyre, rim, merge(*slots), merge(cap, trim, *nuts), back, disc, cal]
    if S.get('wheel_style') == 'spoke5':                     # big five-spoke: open barrel, dark dish set back, five tapered spokes
        rim = lathe([(rr - 0.03, -W / 2 * 0.9), (rr + 0.008, -W / 2 * 0.86), (rr + 0.012, -W / 2 * 0.78), (rr - 0.008, -W / 2 * 0.7),
                     (rr - 0.008, W / 2 * 0.70), (rr + 0.006, W / 2 * 0.80), (rr + 0.012, W / 2 * 0.86), (rr + 0.002, W / 2 * 0.90),
                     (rr - 0.012, W / 2 * 0.86), (rr - 0.016, f + 0.004)], seg, 'x')
        dish = lathe([(rr - 0.016, f + 0.004), (rr - 0.02, f - 0.045), (0.08, f - 0.05), (0.0, f - 0.05)], seg, 'x')
        sp = []
        for k in range(S.get('spokes', 5)):
            a = k * 2 * math.pi / S.get('spokes', 5); ca, sa = math.cos(a), math.sin(a)
            for (r0, r1, w0, w1) in ((0.07, rr - 0.012) + tuple(S.get('spoke_w', (0.062, 0.040))),):
                pts = []
                for t in np.linspace(0, 1, 6):
                    r_ = r0 + (r1 - r0) * t; w_ = w0 + (w1 - w0) * t; xo = f + 0.010 - 0.030 * t * t
                    pts.append([(xo, r_ * ca - w_ / 2 * sa, r_ * sa + w_ / 2 * ca), (xo, r_ * ca + w_ / 2 * sa, r_ * sa - w_ / 2 * ca),
                                (xo - 0.03, r_ * ca + w_ / 2 * sa, r_ * sa - w_ / 2 * ca), (xo - 0.03, r_ * ca - w_ / 2 * sa, r_ * sa + w_ / 2 * ca)])
                sp.append(loft([np.array(q) for q in pts], cap0=True, cap1=True))
        hub = lathe([(0.0, f + 0.016), (0.075, f + 0.012), (0.085, f - 0.02), (0.0, f - 0.02)], 28, 'x')
        cap = lathe([(0.0, f + 0.032), (0.030, f + 0.030), (0.040, f + 0.018), (0.0, f + 0.016)], 20, 'x')
        nuts = []
        for k in range(5):
            a = (k + 0.5) * 2 * math.pi / 5
            V, F = lathe([(0.0, 0), (0.009, 0), (0.009, 0.018), (0.0, 0.022)], 8, 'x')
            nuts.append((xf(V, None, (f + 0.008, 0.058 * math.cos(a), 0.058 * math.sin(a))), F))
        parts = [tyre, merge(rim, hub, *sp), dish, merge(cap, *nuts), back, disc, cal]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


# ------------------------------------------------------------------ assemble
def add(name, VF, m, parent, sharp=None):
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp)


def boolean(o, cutter, op='DIFFERENCE'):
    keep = o.data.copy()
    for k, jit in enumerate((0.0, 0.0007, -0.0011, 0.0017)):     # the exact solver can return nothing on a near-coincident
        if k:                                                  # cut: restore the skin and nudge the cutter a fraction of a mm
            o.data = keep.copy(); cutter.location = (jit * 0.3, jit * 0.7, jit)
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = cutter; m.material_mode = 'TRANSFER'
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
        if len(o.data.vertices): break
    bpy.data.meshes.remove(keep)


def arch_cut(o):
    import bmesh as _b
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        for s_ in (-1, 1):
            Pp = arch_profile(y, z, S['arch_r'], int(120 * max(Q, 0.6)))
            x0, x1 = s_ * 0.98 - 0.36, s_ * 0.98 + 0.36; n_ = len(Pp)
            Vc = [(x0, py, pz) for py, pz in Pp] + [(x1, py, pz) for py, pz in Pp]
            Fc = [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]
            c = obj('arch_cutter', Vc, Fc, ['wheel_well_satin'], smooth=False)
            _m = _b.new(); _m.from_mesh(c.data); _b.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
            boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('arch_cutter', None)
    rec = RECESS.get(CAR, [])
    if S.get('grille_v5'): g5 = S['grille_v5']; rec = [(g5[0], g5[1], 0.03, g5[2], 2.090, 3.0, 'mech_grille_recess')]
    for (w, h, r, zc, y0, y1, mname, *xo) in rec:     # recessed grille / tail openings: walls take the cutter's black
        if y1 > 0: y0 -= S.get('trim_front', 0.0)       # the recess depth plane follows a shortened overhang
        else: y1 += S.get('trim_rear', 0.0)
        lp = LK.rrect(w, h, r, 6); n_ = len(lp); lp = lp + [xo[0] if xo else 0.0, 0.0]
        Vc = [(px, y0, zc + pz) for px, pz in lp] + [(px, y1, zc + pz) for px, pz in lp]
        Fc = [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]
        c = obj('recess_cutter', Vc, Fc, [mname], smooth=False)
        _m = _b.new(); _m.from_mesh(c.data); _b.ops.recalc_face_normals(_m, faces=_m.faces[:]); _m.to_mesh(c.data); _m.free()
        boolean(o, c); bpy.data.objects.remove(c); G.TRIS.pop('recess_cutter', None)
        yf = y1 if y1 > 0 else y0
        yl = np.full(n_, S['nose'] + 0.03 if y1 > 0 else S['tail'] - 0.03)
        if y1 > 0 and S.get('brow'): yl = yl - 0.03 + np.array([float(lean(S['nose'], zc + pz, px)) for px, pz in lp])
        FEATURES.append(np.c_[lp[:, 0], yl, zc + lp[:, 1]])
    _m = _b.new(); _m.from_mesh(o.data)
    _b.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    for _ in range(3): _b.ops.dissolve_degenerate(_m, dist=1e-4, edges=[e for e in _m.edges if min(v.co.z for v in e.verts) < 0.80])
    _b.ops.triangulate(_m, faces=_m.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    _b.ops.delete(_m, geom=[f for f in _m.faces if f.calc_area() < 1e-7 or all(len(e.link_faces) == 1 for e in f.edges)],
                  context='FACES')                 # zero-area slivers and lone faces left by the cuts
    for f in _m.faces:                            # a lone face given the cutter's material inside the paint (or the reverse) takes its neighbours'
        nb = {g.material_index for e in f.edges for g in e.link_faces if g is not f}
        if len(nb) == 1 and f.material_index not in nb: f.material_index = nb.pop()
    _m.to_mesh(o.data); _m.free(); o.data.update()
    G.drop_loose(o)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))


root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

_fa = [a for a in ARGS if a.startswith('--frame=')]
if _fa:       # the shape guide (wire frame) the skin is built on: section rings, long lines along them, the design curves
    _ys = np.unique(np.r_[np.arange(S['tail'] + 0.02, S['nose'] - 0.01, 0.10), [Y_WS0 - 0.005, Y_BL0 + 0.005]])
    _R = [body_section(float(y), 64) for y in _ys]
    if S.get('nose_lean'):
        _R = [np.c_[r[:, 0], r[:, 1] + np.array([lean(min(yy, S['nose']), zz, xx) for xx, yy, zz in zip(r[:, 0], r[:, 1], r[:, 2])]), r[:, 2]] for r in _R]
    _long = [np.array([r[i] for r in _R]) for i in range(64)]
    _crv = {'top_centre': [[0.0, y, float(ZT(y) + hc(y))] for y in np.linspace(S['tail'], S['nose'], 300)],
            'bottom_centre': [[0.0, y, float(ZB(y))] for y in np.linspace(S['tail'], S['nose'], 200)]}
    for sd in (1, -1):
        _crv['plan_%d' % sd] = [[sd * float(HW(y)), y, cz(y)] for y in np.linspace(S['tail'], S['nose'], 200)]
    json.dump({'rings': [r.round(4).tolist() for r in _R], 'long': [l.round(4).tolist() for l in _long], 'curves': _crv,
               'wheels': [list(S['wheel_front']), list(S['wheel_rear'])], 'tyre_r': S['tyre_r']}, open(_fa[0][8:], 'w'))

V, F = build_body()
shell = obj('body_shell', V, F, ['paint_body'], parent=body)
import bmesh
_bm = bmesh.new(); _bm.from_mesh(shell.data)
bmesh.ops.triangulate(_bm, faces=_bm.faces[:], quad_method='BEAUTY')
_bm.to_mesh(shell.data); _bm.free(); shell.data.update()
arch_cut(shell)
G.TRIS['body_shell'] = len(shell.data.polygons)


# ------------------------------------------------------------------ skin panels (Edgar 2026-11-28: the skin made piece by piece)
PANELS = {}


def split_panels(o):
    """cut the one continuous paint skin into its real body panels along the shut lines (hood, cowl, roof with its pillars and
    sails, deck lid, nose and tail panels, front fenders, doors, rear quarters, floor pan). The skin is cut exactly on the
    door, hood and deck planes first, so neighbouring panels share the very same edge (no gap, no step, no crossing); each
    panel keeps the whole skin's shading normals, so the light runs across a seam without a break."""
    import bmesh as _b
    yf, yr = S['door_y']; hx, hy0 = S['hood_x'], S['hood_y'][0]; dx, dy0 = S['deck_x'], S['deck_y0']
    bm = _b.new(); bm.from_mesh(o.data)
    for co, no in (((0, yf, 0), (0, 1, 0)), ((0, yr, 0), (0, 1, 0)), ((0, hy0, 0), (0, 1, 0)), ((0, dy0, 0), (0, 1, 0)),
                   ((hx, 0, 0), (1, 0, 0)), ((-hx, 0, 0), (1, 0, 0)), ((dx, 0, 0), (1, 0, 0)), ((-dx, 0, 0), (1, 0, 0))):
        _b.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    _b.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    me = o.data
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    if S.get('crease_lock'):                       # v5: the body crease shades as one crisp line (smoothed across, the triangulated
        from scipy.spatial import cKDTree           # fold showed a row of little triangles in the reflections)
        pts = []; yy = np.linspace(S['tail'], S['nose'], 600); tt = np.linspace(-1.2, 1.2, 4000); CL_ = []
        for sd in (1, -1):
            cl = []
            for y in yy:
                x, z = low(y, tt); i = int(np.argmin(np.abs(z - cz(y)))); cl.append([sd * x[i], y + float(lean(y, z[i], x[i])), z[i]])
            CL_.append(np.array(cl))
        for l in CL_:
            for i in range(len(l) - 1):
                for t in np.linspace(0, 1, max(2, int(np.linalg.norm(l[i + 1] - l[i]) / 0.003) + 1)): pts.append(l[i] * (1 - t) + l[i + 1] * t)
        ct = cKDTree(np.array(pts)); VV = np.array([v.co[:] for v in me.vertices]); near = ct.query(VV)[0] < 0.004
        nsh = 0
        for e in me.edges:
            a_, b_ = e.vertices
            if near[a_] and near[b_] and abs(VV[a_][1] - VV[b_][1]) > 1e-4: e.use_edge_sharp = True; nsh += 1
        print('crease edges marked sharp', nsh)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).data
    CN = np.array([n.vector[:] for n in ev.corner_normals])            # the whole skin's shading normals, per face corner
    lab = []
    for f in me.polygons:
        c = np.array(f.center[:]); n = np.array(f.normal[:]); x, y, z = c; sd = 'r' if x > 0 else 'l'
        mname = me.materials[f.material_index].name if me.materials else ''
        if mname.startswith('mech_grille_recess'): L = 'nose_panel'          # walls of the grille opening belong to the nose
        elif mname.startswith('wheel_well'): L = ('fender_front_' if y > 0 else 'quarter_') + sd   # each wheel-well liner stays whole
        elif Y_BL0 - 0.02 < y < Y_WS0 + 0.02 and z > float(ZT(min(y, S['nose']))) + 0.004 and hc(y) > 0.003: L = 'roof'
        elif (n[2] < -0.5 and z < S['zsill'] + 0.06) or (z < S['zsill'] + 0.02 and abs(x) < float(HW(y)) - 0.12): L = 'floor_pan'
        elif y > S['nose'] - 0.004 or (n[1] > 0.55 and y > S['nose'] - 0.30): L = 'nose_panel'
        elif S.get('fender_peak') and y > S['nose'] - 0.16 and y > S['nose'] + float(lean(S['nose'], z, x)) - 0.006:
            L = 'nose_panel'                       # v7: the face set back under the brow (its pocket walls lean sideways)
        elif y < S['tail'] + 0.004 or (n[1] < -0.55 and y < S['tail'] + 0.30): L = 'tail_panel'
        elif abs(x) < hx - 1e-4 and y > hy0 + 1e-4 and n[2] > 0.3: L = 'hood'
        elif abs(x) < hx - 1e-4 and y > Y_WS0 - 0.03 and n[2] > 0.3: L = 'cowl'
        elif abs(x) < dx - 1e-4 and y < dy0 - 1e-4 and n[2] > 0.3: L = 'deck_lid'
        elif abs(x) < dx - 1e-4 and y < Y_BL0 + 0.03 and n[2] > 0.3: L = 'roof'      # the strip between the backlight foot and the deck lid
        elif y > yf: L = 'fender_front_' + sd
        elif y > yr: L = 'door_' + sd
        else: L = 'quarter_' + sd
        lab.append(L)
    lab = np.array(lab)
    for _ in range(2):                                 # a lone face given another panel's name inside a panel takes its neighbours'
        vf = {}
        for f in me.polygons:
            for v in f.vertices: vf.setdefault(v, []).append(f.index)
        for f in me.polygons:
            nb = [lab[g] for v in f.vertices for g in vf[v] if g != f.index]
            if nb and lab[f.index] not in nb:
                lab[f.index] = max(set(nb), key=nb.count)
    import networkx as _nx                             # no stray bits: a small island of one panel joins the panel round it
    for _ in range(3):
        Gp = _nx.Graph(); Gp.add_nodes_from(range(len(me.polygons)))
        ev_ = {}
        for f in me.polygons:
            for k_ in range(len(f.vertices)):
                e_ = tuple(sorted((f.vertices[k_], f.vertices[(k_ + 1) % len(f.vertices)]))); ev_.setdefault(e_, []).append(f.index)
        for fs in ev_.values():
            for a_ in fs:
                for b_ in fs:
                    if a_ < b_ and lab[a_] == lab[b_]: Gp.add_edge(a_, b_)
        moved = 0
        for comp in _nx.connected_components(Gp):
            if len(comp) >= 40: continue
            nb = [lab[g] for fs in ev_.values() if any(x_ in comp for x_ in fs) for g in fs if g not in comp]
            if nb: 
                L2 = max(set(nb), key=nb.count)
                for c_ in comp: lab[c_] = L2
                moved += 1
        if not moved: break
    V = np.array([v.co[:] for v in me.vertices])
    for L in sorted(set(lab)):
        idx = np.nonzero(lab == L)[0]
        # slivers the cuts leave that touch no other face of their panel (a few faces, under 1 cm2): dropped, not orphans
        e2f = {}
        for i in idx:
            vs_ = me.polygons[i].vertices
            for k_ in range(len(vs_)): e2f.setdefault(tuple(sorted((vs_[k_], vs_[(k_ + 1) % len(vs_)]))), []).append(i)
        Gs = _nx.Graph(); Gs.add_nodes_from(idx.tolist())
        for fs in e2f.values():
            for a_ in fs[1:]:
                if me.polygons[a_].material_index == me.polygons[fs[0]].material_index: Gs.add_edge(fs[0], a_)
        drop = set()
        for comp in _nx.connected_components(Gs):
            if len(comp) < 12 and sum(me.polygons[i].area for i in comp) < 1e-4: drop |= comp
        if drop: idx = np.array([i for i in idx if i not in drop])
        used = np.unique(np.concatenate([list(me.polygons[i].vertices) for i in idx])); remap = {int(v): k for k, v in enumerate(used)}
        Fp = [tuple(remap[v] for v in me.polygons[i].vertices) for i in idx]
        mi = [me.polygons[i].material_index for i in idx]
        po = obj('body_shell_' + L, V[used], Fp, [m.name for m in me.materials], mi=mi, parent=o.parent)
        ln = np.concatenate([CN[me.polygons[i].loop_start: me.polygons[i].loop_start + me.polygons[i].loop_total] for i in idx])
        po.data.normals_split_custom_set([tuple(map(float, n)) for n in ln])
        PANELS[L] = po
    G.TRIS.pop('body_shell', None)
    bpy.data.objects.remove(o)


def bvh_of(objs):
    VV, FF, o_ = [], [], 0
    for ob_ in objs:
        me = ob_.data; me.calc_loop_triangles()
        VV.append(np.array([v.co[:] for v in me.vertices])); FF += [tuple(i + o_ for i in t.vertices) for t in me.loop_triangles]; o_ += len(me.vertices)
    VV = np.vstack(VV)
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in VV], FF)


if S.get('panels') and '--onepiece' not in ARGS:
    _sh = shell; BVH = bvh_of([shell]); split_panels(_sh); shell = None
    BVH = bvh_of(list(PANELS.values()))
else:
    BVH = bvh_of([shell])
LK.materials(master=False)       # see-through lenses by blended alpha (the game does not load transmission)
trim, glass, bright = build_glass()
add('window_trim', trim, 'trim_surround_black', body, sharp=60); add('glass', glass, 'glass', body)
add('window_reveal', bright, S.get('reveal_mat', 'chrome_bright'), body); add('drip_rails', build_drip_rails(), S.get('reveal_mat', 'chrome_bright'), body)
add('front_black_cowl', build_cowl(), 'satin_black', body, sharp=60)
add('shut_lines', build_shut_lines(), 'satin_black', body)
add('door_handles', build_handles(), S.get('handle_mat', 'chrome_bright'), body)
for s, mparts, mg in build_mirrors():
    nm = 'mirror_r' if s > 0 else 'mirror_l'
    add(nm, merge(*mparts), 'paint_body', body)
    add(nm + '_glass', mg, 'mirror_glass', body)
mat('bumper_chrome', (228, 231, 236), 1.0, 0.26)
mat('bumper_black', (50, 50, 53), 0.3, 0.25)                  # black gloss bumper blades (restomod, modern cars)
mat('carbon_gloss', (48, 48, 52), 0.4, 0.22)
mat('mech_diffuser_carbon', (46, 46, 50), 0.4, 0.3)          # rear diffuser: aero hardware under the tail, not a body panel                  # carbon splitter, skirts, wings
mat('lamp_drl', (240, 246, 255), 0.0, 0.2, emit=(235, 242, 255), estr=1.2)
mat('paint_livery_black', (46, 46, 48), 0.0, 0.78)                # matte black hood panel and side stripe
mat('paint_livery_white', (232, 232, 228), 0.0, 0.45)                # v7: the white 'BOSS 429' fender decals
mat('lamp_reflector_satin', (150, 154, 160), 1.0, 0.24)     # headlamp bowls: satin, so they read as metal and not a white disc
mat('lamp_projector_lens', (44, 46, 52), 0.1, 0.04)
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'chrome_bright', 'lamp_head_reflector_satin': 'lamp_reflector_satin',
           'lamp_projector': 'lamp_projector_lens', 'lamp_projector_ring': 'chrome_bright', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright',
           'lamp_turn_reflector': 'lamp_reflector', 'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber',
           'grille_surround': 'chrome_bright', 'grille_frame_black': 'trim_surround_black', 'grille': 'mech_grille_back',
           'grille_bars': 'mech_grille_back', 'grille_bars_argent': 'mech_grille_argent', 'grille_centre_bar': 'chrome_bright',
           'lamp_tail_bezel': 'chrome_bright', 'tail_panel': 'mech_grille_back', 'lamp_tail_reflector': 'lamp_reflector',
           'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail', 'lamp_reverse_bezel': 'chrome_bright',
           'lamp_reverse_reflector': 'lamp_reflector', 'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse',
           'plate_pocket': 'mech_scoop_black', 'plate': 'plate_number', 'exhaust': 'chrome', 'fuel_cap': 'chrome_bright',
           'lamp_drl': 'lamp_drl', 'lamp_drl_bezel': 'trim_surround_black', 'diffuser': 'mech_diffuser_carbon',
           'diffuser_fins': 'mech_diffuser_carbon', 'lamp_tail_bezel_black': 'trim_surround_black'}
LK.materials(master=False)       # again, now light_tail / lamp_reverse exist and get their see-through lenses
G.MATS['lamp_head_lens'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.14   # thin clear headlamp lens
CK = CARS[CAR]
for k, vfs in list(CK['front']().items()) + list(CK['rear']().items()):
    add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille_') else None)
if CK.get('bumpers'):
    fb, rb, brk = CK['bumpers']()
    bm_ = CK.get('bumper_mat', 'bumper_chrome')
    add('bumper_front', fb, bm_, body, sharp=35); add('bumper_rear', rb, bm_, body, sharp=35)
    add('bumper_brackets', brk, 'chassis_mech', body)
if CK.get('chin'): add('chin_spoiler', CK['chin'](), 'satin_black', body, sharp=40)
for k, (vf, m_) in CK['hood']().items(): add(k, vf, m_, body, sharp=45 if m_ not in ('chrome_bright', 'paint_body') else None)
if CK.get('stripes'): add('livery_stripes', CK['stripes'](), 'paint_livery_black', body)
if CK.get('slats'): add('louvre_slats', CK['slats'](), 'mech_louvre_black', body, sharp=50)
for k, vfs in side_markers().items():
    add(k, merge(*vfs), {'lamp_side_amber': 'lamp_amber', 'lamp_side_red': 'light_tail', 'lamp_side_bezel': 'chrome_bright',
                         'lamp_side_reflector': 'lamp_reflector', 'lamp_side_bulb': 'lamp_bulb'}[k], body)
add('underbody', build_under(), 'chassis_mech', body)
cab = bpy.data.objects.new('cabin', None); G.COLL.objects.link(cab); cab.parent = root
tub, seats, dash, sw = build_interior()
add('interior_tub', tub, 'interior_black', cab); add('seats', seats, 'interior_seat', cab)
add('dash', dash, 'interior_black', cab); add('steering', sw, 'interior_black', cab)

for nm, (x, y, z), side in (('wheel_front_l', S['wheel_front'], -1), ('wheel_front_r', S['wheel_front'], 1),
                             ('wheel_rear_l', S['wheel_rear'], -1), ('wheel_rear_r', S['wheel_rear'], 1)):
    V, F, mi = wheel(side, 'rear' in nm)
    w = obj(nm, V, F, ['rubber_tyre', S.get('rim_mat', 'wheel_argent'), 'wheel_well_satin', 'chrome', S.get('rim_mat', 'wheel_argent'),
                       'brake_disc', 'brake_caliper'], mi=mi, parent=root)
    w.location = (side * x, y, z)

# ------------------------------------------------------------------ photo warp (Edgar 2026-11-28: photo build is the shape authority)
_wp = [a for a in ARGS if a.startswith('--warp=')]
WARP = None
if _wp:
    _z = np.load(_wp[0][7:]); WARP = (_z['F'].astype(np.float64), np.asarray(_z['lo'], float), float(_z['h']))

def warp_pts(Q):
    """displacement of world points Q (n,3) from the smooth photo warp field (trilinear on a regular grid)"""
    F, lo, h = WARP; g = (np.asarray(Q, float) - lo) / h; sh = np.array(F.shape[1:]) - 1
    g = np.clip(g, 0, sh - 1e-6); i = np.floor(g).astype(int); t = g - i; out = np.zeros((len(g), 3))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                out += w[:, None] * F[:, i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz].T
    return out

def apply_warp():
    """move every part with the field: skin, glass, trim and bumpers bend with it; small parts (lamps, handles, badges) and the
    wheels move whole, so they keep their exact shape; the panels then get one shared set of smooth normals again"""
    for o in [o for o in SC.objects if o.type == 'MESH']:
        me = o.data; n = len(me.vertices)
        if not n: continue
        M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
        V = np.empty(n * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        Wd = V @ M[:3, :3].T + M[:3, 3]
        diag = np.linalg.norm(Wd.max(0) - Wd.min(0))
        if o.name.startswith('wheel_') or diag < 0.35: D = np.repeat(warp_pts(Wd.mean(0)[None]), n, 0)
        else: D = warp_pts(Wd)
        Wn = Wd + D; L = Wn @ Mi[:3, :3].T + Mi[:3, 3]
        me.vertices.foreach_set('co', L.ravel()); me.update()
    pan = [o for o in SC.objects if o.type == 'MESH' and o.name.startswith('body_shell_')]
    acc = {}
    for o in pan:
        me = o.data; M = np.array(o.matrix_world)
        for f in me.polygons:
            fn = np.array(f.normal[:]) * f.area
            for v in f.vertices:
                k = tuple(np.round(M[:3, :3] @ np.array(me.vertices[v].co[:]) + M[:3, 3], 5))
                acc[k] = acc.get(k, 0) + fn
    c40 = math.cos(math.radians(40))
    for o in pan:
        me = o.data; M = np.array(o.matrix_world); ln = []
        for f in me.polygons:
            fn = np.array(f.normal[:])
            for li in range(f.loop_start, f.loop_start + f.loop_total):
                v = me.loops[li].vertex_index
                a = acc[tuple(np.round(M[:3, :3] @ np.array(me.vertices[v].co[:]) + M[:3, 3], 5))]; a = a / (np.linalg.norm(a) + 1e-12)
                ln.append(tuple(map(float, a if a @ fn > c40 else fn)))
        me.normals_split_custom_set(ln)

if WARP is not None: apply_warp()
for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
for o in [o for o in SC.objects if o.type == 'MESH' and o.name in ('mirror_l', 'mirror_r')]: G.drop_loose(o)

if AO:
    G.bake_ao(fixed={'bumper_': 0.95, 'glass': 0.98, 'window_trim': 0.9, 'window_reveal': 0.95, 'mirror_r_glass': 1.0,
                     'mirror_l_glass': 1.0, 'lamp_': 1.0, 'grille': 0.85, 'tail_panel': 0.85, 'plate': 1.0, 'shut_lines': 0.8,
                     'hood_scoop_mouths': 0.7, 'hood_pins': 1.0, 'fuel_cap': 1.0, 'livery_stripes': 0.92, 'louvre_slats': 0.8,
                     'chin_spoiler': 0.8, 'hood_shaker_flange': 0.85}, samples=48)

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'pony_g1', 'car': CAR, 'base': 'coupe',
                          'method': 'analytic one-skin fastback coupe body + parts laid on the skin + baked AO; no textures'})
print('REPORT', json.dumps({'tris_total': int(sum(G.TRIS.values())), 'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
feature_lines()
if WARP is not None:
    for _i, _l in enumerate(FEATURES): FEATURES[_i] = np.asarray(_l, float) + warp_pts(np.asarray(_l, float))
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (pony_g1.py feature_lines); recon/sedan/gates.py MF_FEATURES',
               tol=0.03, max_deg=40.0, lines=[np.round(np.asarray(l), 4).tolist() for l in FEATURES]),
          open(OUT.replace('.glb', '.features.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
