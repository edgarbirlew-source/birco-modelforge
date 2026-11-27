# Cross Country Chaos motorcycles and trike, rebuilt the ModelForge way (hot rod / police / muscle coupe v2 method): clean analytic
# panels with crisp feature lines, real separate parts (see-through lamps from the lamp kit, laced or cast wheels, brake discs,
# forks, finned engines), baked ambient occlusion, no textures, no photo pixels, no badges or logos.
#
# Same vehicles as the game's catalog builds (car-game tools/vehicles/catalog v_*.py, 2026-11-12) - nothing redesigned:
#   dirt     50_dirt_bike   Trail Dirt Bike   red tank/shrouds, white plastics, gold forks, knobbly laced wheels, rider in black/red, white lid
#   sport    51_sport_bike  Street Rocket     blue full fairing with white flashes, twin-spar frame, gold USD forks, cast wheels, tucked rider
#   cruiser  52_cruiser_bike V-Twin Cruiser   gloss black, chrome V-twin, shotgun pipes, teardrop tank, valanced fenders, saddlebags
#   trike    53_trike       Trike             candy red, cruiser front end, wide rear tub with wings over two dish wheels, sissy bar
# Wheel centres, tyre radii, overall length and colours are the game's (src/vehicles.js axles, L, paint); rider poses are the game's.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up, so the nose points -Z in the file (game frame).
# usage: python3 bike_g1.py out.glb --bike=dirt|sport|cruiser|trike [--q=1.0] [--noao]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan')); sys.path.insert(0, os.path.join(HERE, '..', 'kit')); sys.path.insert(0, HERE)
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import loft, lathe, merge, obj, mat, patch
import lampkit as LK
import bikekit as K
import riderkit as RK
from bikekit import tube, cyl, cbox, prism, crisp_loft, arc_shell, ellip, n_

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
opt = lambda k, d: next((a.split('=', 1)[1] for a in ARGS if a.startswith('--' + k + '=')), d)
BIKE = opt('bike', 'dirt'); Q = float(opt('q', '1.0')); K.set_q(Q)

G.reset(); SC = G.SC
PARTS = {}


def put(name, VF, m, parent='body', sharp=None):
    if VF is None: return
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)


def both(fn):
    """call fn(s) for s = +1 (right), -1 (left)"""
    for s in (1, -1): fn(s)


def sheet(stations, n_across=None, thick=0.005, curve=0.0):
    """thin curved sheet (wind screen): stations [(y, z, half_width)], the cross-section bows down by curve*half_width at the edges"""
    S_ = np.asarray(stations, float); ys = np.linspace(S_[0, 0], S_[-1, 0], n_(10, 5))
    fz, fw = G.P(list(zip(S_[:, 0], S_[:, 1]))), G.P(list(zip(S_[:, 0], S_[:, 2])))
    us = np.linspace(-1, 1, n_across or n_(13, 7)); Gd = np.zeros((len(ys), len(us), 3))
    for i, y in enumerate(ys):
        for j, u in enumerate(us): Gd[i, j] = (u * fw(y), y, fz(y) - curve * fw(y) * u * u)
    gu = np.gradient(Gd, axis=1); gy = np.gradient(Gd, axis=0); nr = np.cross(gu, gy); nr /= np.linalg.norm(nr, axis=2, keepdims=True)
    nr *= np.sign(nr[..., 2:3] + 1e-9)
    return patch(Gd, thick, nr)


ROLE_MAT = {'bezel': 'chrome_bright', 'rim': 'chrome_bright', 'bucket': 'lamp_bucket_black', 'housing': 'lamp_bucket_black', 'reflector': 'lamp_reflector',
            'bulb': 'lamp_bulb'}


def lamp(kit_parts, name, at, normal, lens_mat, parent='body', housing_mat=None, up=(0, 0, 1)):
    """place a lamp-kit lamp: each layer becomes part '<name>_<role>' with the matching material; the lens part is '<name>'"""
    for k, vfs in kit_parts.items():
        role = next((r for r in ROLE_MAT if k.endswith(r)), None)
        pn = f'{name}_{role}' if role else name
        m = (housing_mat if (housing_mat and role in ('bucket', 'housing')) else ROLE_MAT[role]) if role else lens_mat
        for VF in vfs: put(pn, LK.place(VF, at, normal, up), m, parent)


def chain(sx, front, rear, r_f, r_r):
    """drive chain loop (left side) round two sprockets + the sprockets"""
    f, r = np.array([sx, *front]), np.array([sx, *rear])
    top = [f + [0, 0, r_f], r + [0, 0, r_r]]; bot = [f - [0, 0, r_f], r - [0, 0, r_r]]
    ch = merge(tube(top, 0.008, 5), tube(bot, 0.008, 5))
    sp = merge(cyl(f - [0.006, 0, 0], f + [0.006, 0, 0], r_f, n_(18, 10)), cyl(r - [0.005, 0, 0], r + [0.005, 0, 0], r_r, n_(30, 14)))
    return ch, sp


def helix(a, b, R, turns, r_wire):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); R3 = K.frame_axes(d / L)
    t = np.linspace(0, 1, n_(int(turns * 10), int(turns * 6)))
    pts = np.c_[R * np.cos(2 * math.pi * turns * t), R * np.sin(2 * math.pi * turns * t), L * t] @ R3.T + a
    return G.tube(pts, r_wire, n_(6, 4), True)


def shock(lo, hi, R=0.032, spring='mech_spring_red', body='mech_shock_body'):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); d = (hi - lo) / np.linalg.norm(hi - lo)
    put('shock_bodies', cyl(lo + (hi - lo) * 0.35, hi, R * 0.7, n_(12, 8)), body, 'chassis')
    put('shock_shafts', cyl(lo, lo + (hi - lo) * 0.4, R * 0.3, n_(8, 6)), 'chrome', 'chassis')
    put('shock_eyes', merge(cyl(lo - [0.02, 0, 0], lo + [0.02, 0, 0], 0.016, 8), cyl(hi - [0.02, 0, 0], hi + [0.02, 0, 0], 0.016, 8)), 'mech_gunmetal', 'chassis')
    put('shock_springs', helix(lo + (hi - lo) * 0.12, lo + (hi - lo) * 0.82, R, 7, 0.0065), spring, 'chassis')


# ------------------------------------------------------------------ common materials (no clear coat: the game rejects KHR_materials_clearcoat)
def common_materials(paint_rgb, metal=0.0, rough=0.28):
    mat('paint_body', paint_rgb, metal, rough)                  # the paint shop / colour picker recolour this only
    mat('chrome', (236, 238, 242), 1.0, 0.1)
    mat('polished_alu', (206, 209, 214), 1.0, 0.22)
    mat('mech_alu_satin', (168, 171, 176), 0.9, 0.38)
    mat('mech_gunmetal', (70, 72, 77), 0.8, 0.42)
    mat('mech_frame_black', (32, 32, 35), 0.3, 0.45)
    mat('mech_engine_black', (36, 36, 39), 0.5, 0.45)
    mat('mech_engine_alu', (150, 153, 158), 0.9, 0.35)
    mat('mech_plastic_black', (38, 38, 40), 0.0, 0.55)
    mat('mech_seat_vinyl', (34, 34, 37), 0.0, 0.62)
    mat('mech_chain', (56, 56, 60), 0.8, 0.45)
    mat('mech_shock_body', (205, 208, 214), 1.0, 0.24)
    mat('mech_spring_red', (190, 26, 24), 0.3, 0.38)
    mat('brake_disc', (150, 150, 155), 0.9, 0.35)
    mat('rubber_tyre', (40, 40, 41), 0.0, 0.88)
    mat('rubber_grip', (36, 36, 38), 0.0, 0.85)
    mat('mech_exhaust_steel', (176, 168, 158), 1.0, 0.3)
    mat('mirror_glass', (150, 160, 170), 1.0, 0.04)
    mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
    LK.materials(master=False)       # see-through lenses by blended alpha (library + game files)


def rider_materials(suit, accent, helmet, helmet_metal=0.3, graphic=(235, 236, 238), pants=None):
    mat('rider_suit', suit, 0.0, 0.55); mat('rider_armour', accent, 0.0, 0.48); mat('rider_pants', pants or suit, 0.0, 0.62)
    mat('rider_boots', (24, 24, 26), 0.0, 0.5); mat('rider_glove', (20, 20, 22), 0.0, 0.58); mat('rider_trim', (30, 30, 32), 0.0, 0.6)
    mat('rider_liner', (8, 8, 9), 0.0, 0.7)
    mat('helmet_gloss', helmet, helmet_metal, 0.14); mat('helmet_graphic', graphic, 0.1, 0.2)
    mat('glass_visor', (40, 44, 52), 0.6, 0.04)
    b = G.MATS['glass_visor'].node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = 0.82
    try: G.MATS['glass_visor'].surface_render_method = 'BLENDED'
    except Exception: pass


RIDER_MATS = {'suit': ('rider', 'rider_suit'), 'pants': ('rider_pants', 'rider_pants'), 'accent': ('rider_armour', 'rider_armour'),
              'glove': ('rider_gloves', 'rider_glove'), 'boots': ('rider_boots', 'rider_boots'), 'trim': ('rider_trim', 'rider_trim'),
              'chrome': ('rider_buckles', 'chrome'), 'helmet': ('rider_helmet', 'helmet_gloss'), 'graphic': ('rider_helmet_graphic', 'helmet_graphic'),
              'liner': ('rider_helmet_liner', 'rider_liner'), 'visor': ('rider_visor', 'glass_visor')}


def put_rider(pose, outfit, helmet, grip):
    """rider v2 (recon/bikes/riderkit.py): shaped body, gloves round the grips, real boots, helmet with visor or goggles"""
    R = RK.rider(pose, outfit, helmet, grip)
    for k, (node, m) in RIDER_MATS.items():
        for VF in R[k]: put(node, VF, m, 'rider', sharp=None if k == 'visor' else 50)


# ------------------------------------------------------------------ wheels as game nodes
WHEELS = []          # (node name, centre, list of (VF, material))


def moto_wheel(name, c, R, w, rim_r, kind, style, disc_r=None, disc_x=(), cal_ang=2.4, rim_mat='rim_black', hub_mat='mech_alu_satin',
               spoke_mat='polished_alu', cal_mat='mech_caliper'):
    L = [(K.tyre(R, w, rim_r, kind), 'rubber_tyre')]
    if style == 'wire': W = K.wire_wheel(rim_r, w * 0.8, max(0.1, w * 0.9), 36)
    elif style == 'cast': W = K.cast_wheel(rim_r, w * 0.85, 5, True, max(0.1, w * 0.8))
    else: W = K.dish_wheel(rim_r, w, style)
    for k, m in (('rim', rim_mat), ('hub', hub_mat), ('spokes', spoke_mat)):
        for VF in W.get(k, []): L.append((VF, m))
    for x in disc_x:
        d, carrier = K.disc(disc_r, x); L += [(d, 'brake_disc'), (carrier, 'mech_gunmetal')]
    WHEELS.append((name, c, L))
    for x in disc_x:      # the caliper does not turn with the wheel: it is a chassis part
        V, F = K.caliper(disc_r, x + np.sign(x or 1) * 0.0, cal_ang); put('brake_calipers', (np.asarray(V) + c, F), cal_mat, 'chassis', sharp=40)


EMPTIES = []


def empty(name, loc, about):
    EMPTIES.append((name, loc, about))


# ====================================================================================================== DIRT BIKE
def build_dirt():
    S = dict(name='dirt_bike', title='Trail Dirt Bike', L=2.21)
    FA, RA, RF, RR = 0.74, -0.72, 0.36, 0.35
    HEAD = np.array([0, 0.50, 0.98]); PIV = np.array([0, -0.14, 0.44])
    common_materials((158, 8, 5), 0.0, 0.26)
    mat('plastic_white', (205, 207, 210), 0.0, 0.32); mat('fork_gold', (192, 128, 31), 0.8, 0.25); mat('rim_black', (22, 22, 24), 0.7, 0.3)
    mat('mech_caliper', (60, 62, 66), 0.6, 0.4); mat('mech_number_black', (24, 24, 26), 0.0, 0.5); mat('mech_radiator', (44, 46, 50), 0.6, 0.5)
    rider_materials((10, 10, 11), (115, 10, 8), (217, 219, 224), 0.2, graphic=(150, 12, 10))
    ax = np.array([0, FA, RF]) - HEAD; axn = ax / np.linalg.norm(ax)
    # ---- frame: alloy twin spars + cradle, subframe
    def frame(s):
        put('frame', tube([HEAD + [s * 0.03, -0.03, -0.02], [s * 0.10, 0.22, 0.86], [s * 0.125, -0.06, 0.74], [s * 0.11, -0.15, 0.52], PIV + [s * 0.09, 0, -0.06]],
                          0.024, bend=0.08), 'mech_alu_satin', 'chassis')
        put('frame', tube([HEAD + [s * 0.02, 0.0, -0.13], [s * 0.04, 0.36, 0.42], [s * 0.05, 0.14, 0.22], [s * 0.07, -0.10, 0.24], PIV + [s * 0.08, 0, -0.04]],
                          0.018, bend=0.06), 'mech_frame_black', 'chassis')
        put('subframe', tube([[s * 0.115, -0.04, 0.76], [s * 0.10, -0.42, 0.86], [s * 0.08, -0.82, 0.92]], 0.013, bend=0.05), 'mech_alu_satin', 'chassis')
        put('subframe', tube([[s * 0.105, -0.12, 0.50], [s * 0.085, -0.56, 0.82]], 0.011), 'mech_alu_satin', 'chassis')
        # swingarm: tapered alloy box arm (crisp plate)
        put('swingarm', prism([(PIV[1] + 0.03, PIV[2] + 0.04), (-0.45, 0.43), (RA - 0.03, RR + 0.03), (RA - 0.03, RR - 0.025), (-0.45, 0.37), (PIV[1] + 0.03, PIV[2] - 0.045)],
                              s * 0.085, s * 0.11, 0.004), 'mech_alu_satin', 'chassis', sharp=35)
        put('footpegs', cbox([s * 0.19, -0.04, 0.405], (0.11, 0.06, 0.022), 0.004), 'mech_gunmetal', 'chassis')
    both(frame)
    put('frame', cyl(HEAD + axn * 0.09 * -1, HEAD + axn * 0.18, 0.034, n_(14, 8)), 'mech_alu_satin', 'chassis')        # steering head
    put('swingarm', cyl([-0.13, PIV[1], PIV[2]], [0.13, PIV[1], PIV[2]], 0.02, n_(10, 6)), 'mech_gunmetal', 'chassis')
    put('swingarm', cyl([-0.12, RA, RR], [0.12, RA, RR], 0.012, 8), 'mech_gunmetal', 'chassis')                          # axle
    shock([0, -0.30, 0.41], [0, -0.11, 0.86], 0.034)
    put('shock_reservoir', cyl([0.05, -0.16, 0.82], [0.05, -0.30, 0.78], 0.022, n_(10, 6)), 'mech_shock_body', 'chassis')
    # ---- forks (gold uppers, black lowers with guards), triple clamps
    def forks(s):
        top = HEAD + [s * 0.085, 0, 0] - axn * 0.13; bot = np.array([s * 0.085, FA, RF])
        up, lo = K.fork_leg(top, bot, 0.027, 0.035, 0.48)
        put('fork_tubes', up, 'fork_gold', 'chassis'); put('fork_lowers', lo, 'mech_frame_black', 'chassis')
        g0 = bot - axn * 0.05 + [s * 0.012, 0.03, 0]
        put('fork_guards', tube([g0, g0 - axn * 0.12, g0 - axn * 0.25], [0.03, 0.036, 0.028], n_(10, 6)), 'plastic_white')
    both(forks)
    for d in (-0.10, 0.06):
        c = HEAD + axn * d; put('triple_clamps', cbox(c, (0.24, 0.07, 0.04), 0.008), 'mech_gunmetal', 'chassis', sharp=35)
    # ---- engine: big single (water-cooled), crankcase plate, cylinder + head, covers
    put('engine_cases', prism([(0.28, 0.40), (0.24, 0.52), (0.10, 0.56), (-0.10, 0.52), (-0.14, 0.40), (-0.08, 0.25), (0.10, 0.22), (0.24, 0.27)], -0.11, 0.11, 0.01),
        'mech_engine_black', 'chassis', sharp=35)
    put('engine_cylinder', cbox([0, 0.17, 0.64], (0.15, 0.13, 0.16), 0.012), 'mech_engine_alu', 'chassis', sharp=35)
    put('engine_head', cbox([0, 0.19, 0.75], (0.17, 0.16, 0.07), 0.014), 'mech_engine_black', 'chassis', sharp=35)
    put('engine_covers', merge(lathe([(0.0, 0.135), (0.08, 0.13), (0.095, 0.115), (0.095, 0.10)], n_(20, 10), 'x'),), 'mech_gunmetal', 'chassis')
    PARTS['engine_covers'][0][-1] = (np.asarray(PARTS['engine_covers'][0][-1][0]) + [0, 0.06, 0.38], PARTS['engine_covers'][0][-1][1])
    put('engine_covers', (np.asarray(lathe([(0.0, -0.13), (0.07, -0.125), (0.08, -0.11), (0.08, -0.10)], n_(18, 10), 'x')[0]) + [0, 0.12, 0.37],
                          lathe([(0.0, -0.13), (0.07, -0.125), (0.08, -0.11), (0.08, -0.10)], n_(18, 10), 'x')[1]), 'mech_gunmetal', 'chassis')
    put('skid_plate', prism([(0.36, 0.30), (0.30, 0.22), (-0.10, 0.20), (-0.14, 0.26)], -0.12, 0.12, 0.006), 'mech_alu_satin', 'chassis', sharp=35)
    both(lambda s: put('radiators', cbox([s * 0.10, 0.31, 0.74], (0.035, 0.15, 0.22), 0.006), 'mech_radiator', 'chassis', sharp=35))
    # ---- exhaust: header loops round the right, silencer under the right side panel
    put('exhaust_header', tube([[0.02, 0.26, 0.66], [0.07, 0.34, 0.56], [0.12, 0.33, 0.38], [0.15, 0.12, 0.32], [0.16, -0.16, 0.52], [0.165, -0.34, 0.70]],
                               0.022, bend=0.07), 'mech_exhaust_steel', 'chassis')
    put('exhaust_silencer', crisp_loft([(-0.32, 0.705, 0.045, 0.045, 0.045), (-0.55, 0.78, 0.05, 0.05, 0.05), (-0.80, 0.86, 0.045, 0.045, 0.045)],
                                       'fairing', dx=0.165), 'mech_alu_satin', 'chassis', sharp=35)
    put('exhaust_tip', cyl([0.165, -0.79, 0.857], [0.165, -0.84, 0.874], 0.022, 10), 'mech_gunmetal', 'chassis')
    # ---- plastics: tank + shrouds in paint, white fenders / side panels / plate
    put('tank', crisp_loft([(0.44, 0.92, 0.05, 0.04, 0.04), (0.38, 0.93, 0.115, 0.07, 0.07), (0.20, 0.93, 0.135, 0.09, 0.09), (0.02, 0.92, 0.12, 0.08, 0.075),
                            (-0.07, 0.92, 0.08, 0.06, 0.05)], 'tank'), 'paint_body', sharp=26)
    both(lambda s: put('radiator_shrouds', prism([(0.50, 0.96), (0.47, 0.76), (0.36, 0.64), (0.22, 0.62), (0.06, 0.70), (0.02, 0.86), (0.10, 0.98), (0.32, 1.0)],
                                                 s * 0.125, s * 0.145, 0.004), 'paint_body', sharp=26))
    both(lambda s: put('shroud_graphics', prism([(0.47, 0.90), (0.45, 0.86), (0.10, 0.70), (0.06, 0.74)], s * 0.145, s * 0.149, 0.0015),
                       'plastic_white', sharp=26))
    put('front_fender', crisp_loft([(0.48, 0.79, 0.05, 0.01, 0.012), (0.58, 0.81, 0.075, 0.012, 0.022), (0.76, 0.815, 0.09, 0.012, 0.03),
                                    (0.94, 0.795, 0.08, 0.01, 0.022), (1.07, 0.75, 0.045, 0.008, 0.01)], 'fairing'), 'plastic_white', sharp=26)
    put('rear_fender', crisp_loft([(-0.30, 0.88, 0.12, 0.02, 0.03), (-0.60, 0.92, 0.12, 0.018, 0.03), (-0.92, 0.975, 0.085, 0.015, 0.025),
                                   (-1.10, 1.01, 0.045, 0.012, 0.015)], 'fairing'), 'plastic_white', sharp=26)
    both(lambda s: put('side_panels', prism([(-0.18, 0.92), (-0.22, 0.70), (-0.42, 0.66), (-0.74, 0.84), (-0.74, 0.92)], s * 0.12, s * 0.138, 0.004),
                       'plastic_white', sharp=26))
    both(lambda s: put('number_boards', prism([(-0.26, 0.89), (-0.29, 0.74), (-0.46, 0.73), (-0.64, 0.86), (-0.64, 0.89)], s * 0.138, s * 0.143, 0.002),
                       'mech_number_black', sharp=26))
    put('front_plate', crisp_loft([(0.585, 0.97, 0.11, 0.13, 0.11), (0.605, 0.975, 0.11, 0.13, 0.11)], 'fairing'), 'plastic_white', sharp=26)
    lamp(LK.rect_headlamp(0.10, 0.05, r=0.012, cells=1, bezel=0.006, stand=0.014, q=min(Q, 0.6)), 'lamp_head', (0, 0.607, 0.93), (0, 1, 0.08), 'lamp_head_lens')
    lamp(LK.tail_lamp(0.07, 0.03, r=0.008, cells=1, bezel=0.004, stand=0.01, q=Q), 'lamp_tail', (0, -1.105, 0.99), (0, -1, 0.25), 'light_tail')
    put('seat', crisp_loft([(0.30, 0.98, 0.06, 0.03, 0.03), (0.16, 0.99, 0.11, 0.04, 0.04), (-0.30, 0.965, 0.125, 0.045, 0.04), (-0.78, 0.985, 0.10, 0.04, 0.035),
                            (-0.88, 0.995, 0.06, 0.03, 0.025)], 'seat'), 'mech_seat_vinyl', sharp=40)
    # ---- cockpit: fat bar, bar pad, grips, hand guards, levers
    hb = HEAD - axn * 0.20 + [0, -0.02, 0.0]
    bar = [[-0.41, hb[1] - 0.07, hb[2] + 0.05], [-0.20, hb[1] - 0.01, hb[2] + 0.02], [0.20, hb[1] - 0.01, hb[2] + 0.02], [0.41, hb[1] - 0.07, hb[2] + 0.05]]
    put('handlebar', tube(bar, 0.014, bend=0.05), 'mech_alu_satin')
    put('bar_pad', cyl([-0.1, hb[1] - 0.01, hb[2] + 0.02], [0.1, hb[1] - 0.01, hb[2] + 0.02], 0.026, n_(10, 6)), 'mech_plastic_black')
    put('bar_clamps', merge(*[cbox([x, hb[1] - 0.01, hb[2] - 0.0], (0.04, 0.05, 0.05), 0.006) for x in (-0.06, 0.06)]), 'mech_gunmetal', sharp=35)
    for s in (1, -1):
        put('grips', K.grip([s * 0.30, hb[1] - 0.05, hb[2] + 0.04], [s * 0.42, hb[1] - 0.075, hb[2] + 0.053]), 'rubber_grip')
        put('hand_guards', crisp_loft([(hb[1] + 0.06, hb[2] + 0.07, 0.05, 0.03, 0.03), (hb[1] - 0.0, hb[2] + 0.06, 0.06, 0.04, 0.035),
                                       (hb[1] - 0.06, hb[2] + 0.05, 0.035, 0.02, 0.02)], 'fairing', dx=s * 0.36), 'plastic_white', sharp=26)
        put('levers', tube([[s * 0.26, hb[1] - 0.02, hb[2] + 0.04], [s * 0.34, hb[1] + 0.03, hb[2] + 0.035], [s * 0.40, hb[1] + 0.02, hb[2] + 0.03]], 0.006, 6),
            'mech_alu_satin')
    # ---- drive: chain + sprockets (left), brake + gear levers
    ch, sp = chain(-0.115, (0.06, 0.37), (RA, RR), 0.04, 0.10)
    put('drive_chain', ch, 'mech_chain', 'chassis'); put('sprockets', sp, 'mech_gunmetal', 'chassis')
    # ---- wheels: 21-inch front, 18-inch rear, knobblies on black rims, gold hubs, petal-free plain discs
    moto_wheel('wheel_F', np.array([0, FA, RF]), RF, 0.09, 0.27, 'knobby', 'wire', 0.13, (0.05,), 2.6, hub_mat='fork_gold')
    moto_wheel('wheel_R', np.array([0, RA, RR]), RR, 0.12, 0.24, 'knobby', 'wire', 0.11, (0.06,), 3.6, hub_mat='fork_gold')
    put_rider(dict(hip=(0.14, -0.14, 1.07), knee=(0.19, 0.20, 0.98), foot=(0.17, -0.04, 0.42), shoulder=(0.18, 0.18, 1.46), hand=(0.36, 0.44, 1.20), head=(0, 0.28, 1.66)), 'mx', 'mx', (0.12, -0.025, 0.013))
    empty('rider_seat', (0, -0.14, 1.01), 'rider hip point on the seat top'); hand = lambda s: (s * 0.36, hb[1] - 0.065, hb[2] + 0.05)
    empty('rider_hand_l', hand(-1), 'left grip'); empty('rider_hand_r', hand(1), 'right grip')
    empty('rider_foot_l', (-0.19, -0.04, 0.42), 'left footpeg'); empty('rider_foot_r', (0.19, -0.04, 0.42), 'right footpeg')
    empty('mount_gun_front', (0, 0.61, 1.09), 'top of the front number plate: gun accessory')
    empty('mount_missiles_rear', (0, -0.90, 1.0), 'rear fender: missile accessory')
    return S


# ====================================================================================================== SPORT BIKE
def build_sport():
    S = dict(name='sport_bike', title='Street Rocket', L=2.02)
    FA, RA, RF, RR = 0.70, -0.70, 0.30, 0.31
    HEAD = np.array([0, 0.47, 0.90]); PIV = np.array([0, -0.18, 0.46])
    common_materials((5, 31, 158), 0.3, 0.22)
    mat('livery_white', (209, 210, 214), 0.1, 0.3); mat('fork_gold', (192, 128, 31), 0.8, 0.25); mat('rim_black', (52, 53, 56), 0.7, 0.28)
    mat('mech_caliper', (216, 158, 13), 0.3, 0.3); mat('mech_carbon', (30, 30, 33), 0.4, 0.25); mat('mech_titanium', (150, 140, 132), 1.0, 0.3)
    mat('glass_screen', (70, 78, 92), 0.0, 0.03)
    b = G.MATS['glass_screen'].node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = 0.4
    try: G.MATS['glass_screen'].surface_render_method = 'BLENDED'
    except Exception: pass
    mat('led_drl', (240, 246, 255), 0.0, 0.2, emit=(220, 235, 255), estr=1.0)
    rider_materials((8, 8, 9), (8, 26, 115), (5, 26, 140), 0.3, graphic=(232, 234, 238))
    ax = np.array([0, FA, RF]) - HEAD; axn = ax / np.linalg.norm(ax)
    # ---- frame: twin alloy spars (crisp plates) and banana swingarm
    def frame(s):
        put('frame_spars', prism([(0.50, 0.97), (0.40, 0.99), (0.05, 0.86), (-0.16, 0.66), (-0.25, 0.58), (-0.25, 0.38), (-0.12, 0.38), (-0.10, 0.54), (0.02, 0.72),
                                  (0.38, 0.86), (0.50, 0.86)], s * 0.115, s * 0.15, 0.006), 'mech_alu_satin', 'chassis', sharp=35)
        put('swingarm', prism([(PIV[1] + 0.02, PIV[2] + 0.05), (-0.40, 0.47), (RA - 0.02, RR + 0.03), (RA - 0.02, RR - 0.03), (-0.42, 0.37), (PIV[1] + 0.02, PIV[2] - 0.06)],
                              s * 0.115, s * 0.145, 0.006), 'mech_alu_satin', 'chassis', sharp=35)
        put('rearsets', merge(cbox([s * 0.15, -0.32, 0.50], (0.02, 0.10, 0.12), 0.004), cyl([s * 0.15, -0.30, 0.44], [s * 0.22, -0.30, 0.44], 0.011, 8)),
            'mech_gunmetal', 'chassis', sharp=35)
    both(frame)
    put('frame_spars', cyl(HEAD - axn * 0.12, HEAD + axn * 0.12, 0.036, n_(14, 8)), 'mech_alu_satin', 'chassis')
    put('swingarm', cyl([-0.15, PIV[1], PIV[2]], [0.15, PIV[1], PIV[2]], 0.02, 10), 'mech_gunmetal', 'chassis')
    shock([0, -0.30, 0.40], [0, -0.14, 0.70], 0.03, spring='mech_spring_gold')
    mat('mech_spring_gold', (205, 150, 20), 0.6, 0.3)
    # ---- forks: upside-down, gold outer tubes on top, black inner tubes with axle clamps
    def forks(s):
        top = HEAD + [s * 0.09, 0, 0] - axn * 0.14; bot = np.array([s * 0.09, FA, RF])
        up = cyl(top, top + (bot - top) * 0.58, 0.036, n_(14, 8)); lo = cyl(top + (bot - top) * 0.5, bot + axn * 0.03, 0.024, n_(12, 8))
        put('fork_tubes', up, 'fork_gold', 'chassis'); put('fork_lowers', lo, 'mech_frame_black', 'chassis')
        put('fork_lowers', cbox(bot + [s * 0.0, 0.0, 0.0], (0.05, 0.06, 0.07), 0.008), 'mech_frame_black', 'chassis', sharp=35)
    both(forks)
    for d in (-0.10, 0.10):
        put('triple_clamps', cbox(HEAD + axn * d, (0.25, 0.08, 0.035), 0.008), 'mech_alu_satin', 'chassis', sharp=35)
    # ---- engine: inline four, slanted block, four headers into one under-tail-side can
    put('engine_cases', prism([(0.34, 0.40), (0.28, 0.56), (0.0, 0.60), (-0.20, 0.54), (-0.22, 0.38), (-0.12, 0.26), (0.18, 0.24), (0.32, 0.30)], -0.17, 0.17, 0.012),
        'mech_engine_black', 'chassis', sharp=35)
    Rb = K.frame_axes([0, 0.35, 1.0])
    def blk(c, sz, ch):
        V, F = cbox((0, 0, 0), sz, ch); return np.asarray(V) @ Rb.T + c, F
    put('engine_block', blk([0, 0.24, 0.66], (0.36, 0.15, 0.14), 0.01), 'mech_engine_alu', 'chassis', sharp=35)
    put('engine_head', blk([0, 0.27, 0.75], (0.38, 0.17, 0.07), 0.012), 'mech_engine_black', 'chassis', sharp=35)
    put('engine_covers', (np.asarray(lathe([(0.0, 0.185), (0.08, 0.18), (0.09, 0.17), (0.09, 0.165)], n_(18, 10), 'x')[0]) + [0, 0.10, 0.38],
                          lathe([(0.0, 0.185), (0.08, 0.18), (0.09, 0.17), (0.09, 0.165)], n_(18, 10), 'x')[1]), 'mech_gunmetal', 'chassis')
    put('radiator', cbox([0, 0.46, 0.58], (0.30, 0.04, 0.22), 0.008), 'mech_frame_black', 'chassis', sharp=35)
    for k, x in enumerate((-0.105, -0.035, 0.035, 0.105)):
        put('exhaust_headers', tube([[x, 0.33, 0.66], [x * 1.05, 0.42, 0.50], [x * 0.7, 0.36, 0.30], [x * 0.3, 0.20, 0.24], [0.02, 0.0, 0.25]], 0.017, bend=0.05),
            'mech_exhaust_steel', 'chassis')
    put('exhaust_headers', tube([[0.02, 0.0, 0.25], [0.10, -0.18, 0.30], [0.14, -0.30, 0.40]], 0.03, bend=0.06), 'mech_exhaust_steel', 'chassis')
    put('exhaust_can', crisp_loft([(-0.28, 0.41, 0.055, 0.05, 0.055), (-0.50, 0.50, 0.06, 0.055, 0.06), (-0.66, 0.56, 0.05, 0.045, 0.05)], 'fairing', dx=0.165),
        'mech_titanium', 'chassis', sharp=35)
    put('exhaust_can', cyl([0.165, -0.655, 0.556], [0.165, -0.70, 0.575], 0.03, 10), 'mech_carbon', 'chassis')
    # ---- bodywork: nose cone, side panels, belly pan, tank, tail - paint blue; white flashes; tinted screen
    put('fairing_nose', crisp_loft([(1.01, 0.72, 0.035, 0.03, 0.03), (0.96, 0.738, 0.11, 0.07, 0.055), (0.85, 0.77, 0.17, 0.10, 0.09), (0.70, 0.81, 0.20, 0.115, 0.12),
                                    (0.54, 0.84, 0.19, 0.11, 0.12), (0.44, 0.85, 0.16, 0.09, 0.10)], 'fairing'), 'paint_body', sharp=26)
    both(lambda s: put('fairing_sides', crisp_loft([(0.76, 0.74, 0.02, 0.05, 0.05), (0.62, 0.67, 0.03, 0.13, 0.12), (0.42, 0.58, 0.035, 0.22, 0.20), (0.18, 0.55, 0.035, 0.23, 0.17),
                                                     (-0.02, 0.58, 0.03, 0.16, 0.13), (-0.12, 0.62, 0.02, 0.08, 0.08)], 'fairing', dx=s * 0.185), 'paint_body', sharp=26))
    put('belly_pan', crisp_loft([(0.36, 0.31, 0.13, 0.04, 0.05), (0.10, 0.27, 0.17, 0.05, 0.06), (-0.12, 0.30, 0.13, 0.04, 0.05)], 'fairing'), 'paint_body', sharp=26)
    put('tank', crisp_loft([(0.42, 0.90, 0.08, 0.05, 0.05), (0.34, 0.91, 0.15, 0.08, 0.08), (0.12, 0.92, 0.165, 0.09, 0.10), (-0.08, 0.90, 0.14, 0.08, 0.07),
                            (-0.14, 0.88, 0.09, 0.05, 0.04)], 'tank'), 'paint_body', sharp=26)
    put('tail', crisp_loft([(-0.16, 0.85, 0.12, 0.06, 0.05), (-0.48, 0.91, 0.115, 0.07, 0.06), (-0.80, 0.98, 0.085, 0.055, 0.045), (-0.99, 1.02, 0.04, 0.03, 0.02)],
                           'fairing'), 'paint_body', sharp=26)
    put('seat', crisp_loft([(-0.10, 0.94, 0.10, 0.02, 0.025), (-0.30, 0.955, 0.12, 0.02, 0.03), (-0.50, 0.975, 0.10, 0.02, 0.025)], 'seat'), 'mech_seat_vinyl', sharp=40)
    put('pillion_cowl', crisp_loft([(-0.54, 0.99, 0.09, 0.02, 0.03), (-0.70, 1.01, 0.08, 0.02, 0.035), (-0.80, 1.03, 0.06, 0.02, 0.02)], 'fairing'), 'livery_white', sharp=26)
    def flashes(s):    # white flash down each side panel and on the nose
        put('livery_flashes', prism([(0.44, 0.555), (0.36, 0.515), (0.04, 0.47), (0.04, 0.495), (0.34, 0.54), (0.42, 0.58)], s * 0.2195, s * 0.2235, 0.0015), 'livery_white', sharp=26)
        put('livery_flashes', prism([(-0.30, 0.875), (-0.75, 0.94), (-0.75, 0.965), (-0.30, 0.905)], s * 0.118, s * 0.122, 0.0015), 'livery_white', sharp=26)
        put('fairing_vents', merge(*[cbox([s * 0.215, 0.27 - 0.06 * k, 0.60], (0.008, 0.035, 0.11), 0.003) for k in range(3)]), 'mech_plastic_black', sharp=35)
    both(flashes)
    put('screen', sheet([(0.76, 0.935, 0.13), (0.62, 0.995, 0.12), (0.50, 1.035, 0.085)], curve=0.25, thick=0.004), 'glass_screen')
    both(lambda s: lamp(LK.rect_headlamp(0.085, 0.036, r=0.012, cells=1, bezel=0.005, stand=0.012, q=min(Q, 0.6)), 'lamp_head', (s * 0.06, 0.985, 0.77),
                        (s * 0.35, 1, 0.12), 'lamp_head_lens'))
    both(lambda s: put('led_drl', tube([[s * 0.03, 1.005, 0.795], [s * 0.08, 0.975, 0.815], [s * 0.125, 0.92, 0.835]], 0.006, 6), 'led_drl'))
    lamp(LK.tail_lamp(0.075, 0.028, r=0.01, cells=1, bezel=0.004, stand=0.01, q=Q), 'lamp_tail', (0, -0.995, 1.02), (0, -1, 0.1), 'light_tail')
    put('hugger', K.arc_shell(RA, RR, RR + 0.03, 40, 110, 0.07, 0.012, 0.03, 0.004), 'mech_carbon', 'chassis', sharp=30)
    put('front_fender', K.arc_shell(FA, RF, RF + 0.025, 10, 120, 0.065, 0.014, 0.025, 0.004), 'paint_body', sharp=26)
    put('plate_hanger', prism([(-0.93, 0.94), (-0.99, 0.86), (-0.99, 0.80), (-0.965, 0.80), (-0.91, 0.92)], -0.07, 0.07, 0.004), 'mech_plastic_black', sharp=35)
    # ---- cockpit: clip-ons, mirrors on the fairing, top clamp
    for s in (1, -1):
        c0 = HEAD + [s * 0.09, 0, 0] - axn * 0.10
        put('clip_ons', tube([c0, c0 + [s * 0.10, -0.06, -0.02]], 0.012, 8), 'mech_alu_satin')
        put('grips', K.grip(c0 + [s * 0.10, -0.06, -0.02], c0 + [s * 0.22, -0.11, -0.04]), 'rubber_grip')
        put('levers', tube([c0 + [s * 0.08, -0.03, -0.02], c0 + [s * 0.15, 0.01, -0.03], c0 + [s * 0.21, -0.01, -0.04]], 0.006, 6), 'mech_alu_satin')
        st, bk, gl = K.mirror([s * 0.17, 0.62, 0.92], [s * 0.25, 0.60, 0.97], 0.10, 0.05)
        put('mirror_stems', st, 'mech_plastic_black'); put('mirror_heads', bk, 'paint_body', sharp=40); put('mirror_faces', gl, 'mirror_glass')
    # ---- drive
    ch, sp = chain(-0.125, (0.0, 0.40), (RA, RR), 0.045, 0.09)
    put('drive_chain', ch, 'mech_chain', 'chassis'); put('sprockets', sp, 'mech_gunmetal', 'chassis')
    moto_wheel('wheel_F', np.array([0, FA, RF]), RF, 0.12, 0.216, 'street', 'cast', 0.155, (0.07, -0.07), 2.5)
    moto_wheel('wheel_R', np.array([0, RA, RR]), RR, 0.19, 0.216, 'street', 'cast', 0.11, (-0.06,), 3.7)
    put_rider(dict(hip=(0.13, -0.30, 1.02), knee=(0.20, 0.02, 0.78), foot=(0.17, -0.30, 0.47), shoulder=(0.17, 0.12, 1.28), hand=(0.24, 0.32, 0.92), head=(0, 0.30, 1.36)), 'leathers', 'race', (0.12, -0.05, -0.02))
    empty('rider_seat', (0, -0.30, 0.975), 'rider hip point on the seat'); hand = lambda s: (s * 0.24, 0.32, 0.92)
    empty('rider_hand_l', hand(-1), 'left grip'); empty('rider_hand_r', hand(1), 'right grip')
    empty('rider_foot_l', (-0.20, -0.30, 0.44), 'left footpeg'); empty('rider_foot_r', (0.20, -0.30, 0.44), 'right footpeg')
    empty('mount_gun_front', (0, 0.80, 0.97), 'top of the nose fairing: gun accessory')
    empty('mount_missiles_rear', (0, -0.70, 1.04), 'tail cowl: missile accessory')
    return S


# ====================================================================================================== V-TWIN (cruiser and trike front)
def vtwin(y0, z0=0.42, xs=1.0):
    """45-degree V-twin: crankcase, two finned cylinders with chrome rocker boxes, pushrod tubes, timing + primary covers, air cleaner"""
    put('engine_cases', prism([(y0 + 0.24, 0.36), (y0 + 0.18, 0.46), (y0 - 0.14, 0.46), (y0 - 0.22, 0.36), (y0 - 0.16, 0.22), (y0 + 0.16, 0.22)], -0.11, 0.11, 0.012),
        'mech_alu_satin', 'chassis', sharp=35)
    for a, sg in ((math.radians(22.5), 1), (math.radians(-22.5), -1)):
        d = np.array([0, math.sin(a), math.cos(a)]); base = np.array([0, y0 + sg * 0.045, z0])
        bar, fins = K.finned_cylinder(base, d, 0.25, 0.062, 0.058, n_(9, 6), 0.011, 0.028)
        put('engine_barrels', bar, 'mech_engine_black', 'chassis'); put('engine_fins', fins, 'mech_engine_black', 'chassis', sharp=40)
        top = base + d * 0.25
        put('rocker_boxes', ellip(top + d * 0.035, (0.10, 0.085, 0.045), axes=K.frame_axes(d, (1, 0, 0))[:, [0, 1, 2]], n=2.6), 'chrome', 'chassis')
        put('pushrod_tubes', cyl(base + [0.04, -sg * 0.0, -0.02] + d * 0.0, top + [0.04, 0, 0], 0.011, 8), 'chrome', 'chassis')
    put('engine_covers', (np.asarray(lathe([(0.0, 0.125), (0.07, 0.12), (0.082, 0.11), (0.082, 0.10)], n_(20, 10), 'x')[0]) + [0, y0 + 0.08, 0.31],
                          lathe([(0.0, 0.125), (0.07, 0.12), (0.082, 0.11), (0.082, 0.10)], n_(20, 10), 'x')[1]), 'chrome', 'chassis')
    put('primary_cover', prism([(y0 + 0.04, 0.42), (y0 + 0.08, 0.30), (y0 + 0.0, 0.22), (y0 - 0.42, 0.24), (y0 - 0.48, 0.33), (y0 - 0.40, 0.42)], -0.115, -0.165, 0.012),
        'chrome', 'chassis', sharp=30)
    ac = np.array([0.15, y0 + 0.0, 0.66])
    put('air_cleaner', lathe([(0.0, 0.0), (0.10, 0.0), (0.115, 0.012), (0.115, 0.045), (0.10, 0.06), (0.0, 0.06)], n_(24, 12), 'x'), 'chrome', 'chassis')
    PARTS['air_cleaner'][0][-1] = (np.asarray(PARTS['air_cleaner'][0][-1][0]) + ac, PARTS['air_cleaner'][0][-1][1])


def cruiser_front(HEAD, FA, RF, fender_skirt=0.07, buckhorn=True):
    """raked chrome forks with shrouds, valanced front fender, chrome headlamp bucket, buckhorn bars, mirrors, turn signals"""
    ax = np.array([0, FA, RF]) - HEAD; axn = ax / np.linalg.norm(ax)
    def forks(s):
        top = HEAD + [s * 0.10, 0, 0] - axn * 0.12; bot = np.array([s * 0.10, FA, RF])
        up, lo = K.fork_leg(top, bot, 0.03, 0.04, 0.55)
        put('fork_tubes', up, 'chrome', 'chassis'); put('fork_lowers', lo, 'polished_alu', 'chassis')
        put('fork_shrouds', cyl(top, top + (bot - top) * 0.25, 0.042, n_(16, 8)), 'chrome', 'chassis')
    both(forks)
    for d in (-0.12, 0.05):
        put('triple_clamps', cbox(HEAD + axn * d, (0.28, 0.08, 0.04), 0.01), 'chrome', 'chassis', sharp=35)
    put('front_fender', arc_shell(FA, RF, RF + 0.04, -12, 140, 0.075, 0.03, fender_skirt, 0.005), 'paint_body', sharp=26)
    put('fender_trim', arc_shell(FA, RF, RF + 0.072, 20, 120, 0.006, 0.004, 0.0, 0.006), 'chrome')
    hl = HEAD - axn * 0.02 + [0, 0.17, -0.05]
    lamp(LK.round_lamp(0.085, 0.11, 0.012, Q, housing='lamp_bucket'), 'lamp_head', hl, (0, 1, 0.04), 'lamp_head_lens', housing_mat='chrome')
    put('lamp_mount', tube([hl + [0, -0.11, 0.0], HEAD - axn * 0.02 + [0, 0.02, -0.03]], 0.012, 8), 'chrome', 'chassis')
    for s in (1, -1):
        lamp(LK.round_lamp(0.026, 0.04, 0.006, min(Q, 0.6), housing='lamp_turn_bucket'), 'lamp_turn', hl + [s * 0.17, -0.06, -0.04], (0, 1, 0), 'lamp_amber',
             housing_mat='chrome')
        put('lamp_turn_stems', cyl(hl + [s * 0.05, -0.08, -0.04], hl + [s * 0.17, -0.10, -0.04], 0.008, 6), 'chrome')
    hb = HEAD - axn * 0.16
    if buckhorn:
        bar = lambda s: [[s * 0.04, hb[1], hb[2]], [s * 0.10, hb[1] + 0.02, hb[2] + 0.12], [s * 0.26, hb[1] - 0.06, hb[2] + 0.20], [s * 0.36, hb[1] - 0.20, hb[2] + 0.17]]
    for s in (1, -1):
        put('handlebar', tube(bar(s), 0.013, bend=0.06), 'chrome')
        e = np.array(bar(s)[-1]); put('grips', K.grip(e - [s * 0.10, -0.03, 0.01], e + [s * 0.02, -0.01, 0.0]), 'rubber_grip')
        put('levers', tube([e - [s * 0.10, -0.02, 0.0], e - [s * 0.04, -0.07, 0.01], e + [s * 0.0, -0.06, -0.01]], 0.006, 6), 'chrome')
        st, bk, gl = K.mirror([s * 0.11, hb[1] + 0.015, hb[2] + 0.135], [s * 0.21, hb[1] - 0.05, hb[2] + 0.33], 0.08, 0.08)
        put('mirror_stems', st, 'chrome'); put('mirror_heads', bk, 'chrome', sharp=40); put('mirror_faces', gl, 'mirror_glass')
    put('handlebar', cyl([-0.04, hb[1], hb[2]], [0.04, hb[1], hb[2]], 0.013, 8), 'chrome')
    put('risers', merge(*[cbox([x, hb[1], hb[2] - 0.03], (0.03, 0.03, 0.08), 0.005) for x in (-0.04, 0.04)]), 'chrome', sharp=35)
    return hb, bar


def build_cruiser():
    S = dict(name='cruiser', title='V-Twin Cruiser', L=2.5)
    FA, RA, RF, RR = 0.88, -0.80, 0.34, 0.33
    HEAD = np.array([0, 0.50, 0.98]); PIV = np.array([0, -0.22, 0.40])
    common_materials((17, 17, 20), 0.7, 0.18)
    mat('pinstripe_gold', (196, 150, 48), 0.9, 0.3); mat('rim_black', (230, 232, 236), 1.0, 0.12)      # chrome rims
    mat('mech_caliper', (60, 62, 66), 0.6, 0.4); mat('mech_belt', (26, 26, 28), 0.0, 0.7); mat('mech_leather_bag', (44, 30, 22), 0.0, 0.6)
    rider_materials((9, 8, 8), (16, 25, 52), (4, 4, 5), 0.3, graphic=(176, 138, 52), pants=(34, 48, 82))
    # ---- frame: gloss black tubes, chrome shocks
    def frame(s):
        put('frame', tube([HEAD + [s * 0.03, 0, -0.10], [s * 0.07, 0.40, 0.42], [s * 0.10, 0.25, 0.20], [s * 0.10, -0.16, 0.21], PIV + [s * 0.10, 0, -0.02]],
                          0.022, bend=0.07), 'mech_frame_black', 'chassis')
        put('swingarm', tube([PIV + [s * 0.10, 0, 0], [s * 0.115, -0.50, 0.37], [s * 0.115, RA, RR]], 0.022, bend=0.04), 'mech_frame_black', 'chassis')
        put('frame', tube([[s * 0.10, -0.16, 0.21], [s * 0.11, -0.34, 0.66], [s * 0.10, -0.70, 0.74]], 0.018, bend=0.06), 'mech_frame_black', 'chassis')
        shock([s * 0.13, -0.66, 0.37], [s * 0.13, -0.42, 0.68], 0.034, spring='chrome', body='chrome')
        put('floorboards', cbox([s * 0.24, 0.40, 0.29], (0.12, 0.26, 0.022), 0.006), 'mech_plastic_black', 'chassis', sharp=35)
        put('floorboards', cyl([s * 0.10, 0.40, 0.29], [s * 0.18, 0.40, 0.29], 0.01, 8), 'chrome', 'chassis')
    both(frame)
    put('frame', tube([HEAD, [0, 0.30, 0.86], [0, -0.05, 0.76], [0, -0.40, 0.72], [0, -0.70, 0.74]], 0.028, bend=0.08), 'mech_frame_black', 'chassis')
    put('frame', cyl(HEAD + [0, 0.02, 0.08], HEAD + [0, 0.06, -0.14], 0.04, n_(14, 8)), 'mech_frame_black', 'chassis')
    vtwin(0.06)
    # shotgun pipes on the right
    for k, (y0, z0, z1) in enumerate(((0.22, 0.62, 0.30), (-0.06, 0.62, 0.38))):
        put('exhaust_pipes', tube([[0.06, y0, z0], [0.17, y0 + 0.02, z0 - 0.12], [0.19, y0 - 0.12, z1 + 0.04], [0.19, -0.40, z1], [0.19, -1.02, z1 + 0.10]], 0.034, bend=0.08),
            'chrome', 'chassis')
        put('exhaust_tips', cyl([0.19, -1.0, z1 + 0.097], [0.19, -1.07, z1 + 0.113], 0.03, 12), 'mech_gunmetal', 'chassis')
    put('heat_shields', crisp_loft([(0.08, 0.40, 0.035, 0.03, 0.035), (-0.30, 0.38, 0.04, 0.035, 0.04), (-0.60, 0.40, 0.035, 0.03, 0.03)], 'fairing', dx=0.215),
        'chrome', 'chassis', sharp=35)
    # ---- tank, fenders, seat, bags
    put('tank', crisp_loft([(0.47, 0.93, 0.06, 0.05, 0.04), (0.40, 0.94, 0.135, 0.08, 0.08), (0.18, 0.93, 0.155, 0.10, 0.10), (-0.02, 0.89, 0.13, 0.09, 0.075),
                            (-0.10, 0.86, 0.07, 0.06, 0.04)], 'tank'), 'paint_body', sharp=26)
    put('tank_console', crisp_loft([(0.36, 1.03, 0.035, 0.008, 0.012), (0.16, 1.035, 0.04, 0.008, 0.014), (-0.02, 0.97, 0.03, 0.008, 0.01)], 'fairing'), 'chrome', sharp=30)
    put('gauge', cyl([0, 0.26, 1.04], [0, 0.265, 1.052], 0.04, n_(16, 8)), 'chrome')
    put('gauge_lens', cyl([0, 0.265, 1.05], [0, 0.268, 1.054], 0.034, n_(16, 8)), 'lamp_head_lens')
    both(lambda s: put('pinstripes', prism([(0.44, 0.95), (0.20, 0.93), (0.00, 0.89), (0.00, 0.895), (0.20, 0.938), (0.44, 0.957)], s * 0.153, s * 0.156, 0.0008),
                       'pinstripe_gold', sharp=40))
    hb, bar = cruiser_front(HEAD, FA, RF)
    put('rear_fender', arc_shell(RA, RR, RR + 0.045, 40, 205, 0.12, 0.035, 0.09, 0.005), 'paint_body', sharp=26)
    put('fender_trim', arc_shell(RA, RR, RR + 0.082, 70, 180, 0.006, 0.004, 0.0, 0.006), 'chrome')
    put('seat', crisp_loft([(0.02, 0.80, 0.08, 0.03, 0.04), (-0.12, 0.77, 0.17, 0.05, 0.05), (-0.34, 0.76, 0.175, 0.05, 0.05), (-0.48, 0.82, 0.13, 0.04, 0.06),
                            (-0.70, 0.86, 0.11, 0.04, 0.05), (-0.80, 0.87, 0.07, 0.03, 0.03)], 'seat'), 'mech_seat_vinyl', sharp=40)
    def bags(s):
        put('saddlebags', crisp_loft([(-0.52, 0.52, 0.075, 0.11, 0.12), (-0.58, 0.52, 0.085, 0.14, 0.14), (-0.92, 0.52, 0.085, 0.14, 0.14), (-0.99, 0.53, 0.075, 0.11, 0.12)],
                                     'slab', dx=s * 0.315), 'mech_leather_bag', 'body', sharp=30)
        put('saddlebag_lids', crisp_loft([(-0.53, 0.645, 0.09, 0.012, 0.03), (-0.98, 0.645, 0.09, 0.012, 0.03)], 'slab', dx=s * 0.315), 'mech_leather_bag', sharp=30)
        put('saddlebag_buckles', merge(*[cbox([s * 0.405, y, 0.60], (0.008, 0.035, 0.09), 0.003) for y in (-0.64, -0.86)]), 'chrome', sharp=35)
        put('saddlebag_rails', tube([[s * 0.23, -0.48, 0.70], [s * 0.235, -0.75, 0.70], [s * 0.235, -1.00, 0.66]], 0.009, 6), 'chrome', 'chassis')
    both(bags)
    lamp(LK.tail_lamp(0.10, 0.05, r=0.012, cells=1, bezel=0.006, stand=0.012, q=Q), 'lamp_tail', (0, -1.215, 0.66), (0, -1, 0.45), 'light_tail')
    both(lambda s: lamp(LK.round_lamp(0.024, 0.04, 0.006, min(Q, 0.6), housing='lamp_turn_bucket'), 'lamp_turn_rear', (s * 0.21, -1.10, 0.62), (0, -1, 0), 'lamp_amber',
                        housing_mat='chrome'))
    both(lambda s: put('lamp_turn_stems', cyl([s * 0.13, -1.05, 0.62], [s * 0.21, -1.08, 0.62], 0.008, 6), 'chrome'))
    put('plate_bracket', cbox([0, -1.17, 0.52], (0.17, 0.01, 0.09), 0.004), 'chrome', sharp=35)
    # ---- belt drive on the left
    f, r = np.array([-0.15, 0.0, 0.35]), np.array([-0.15, RA, RR])
    put('drive_belt', merge(tube([f + [0, 0, 0.05], r + [0, 0, 0.12]], [0.012, 0.012], 4), tube([f - [0, 0, 0.05], r - [0, 0, 0.12]], [0.012, 0.012], 4)), 'mech_belt', 'chassis')
    put('belt_guard', prism([(-0.30, 0.47), (-0.70, 0.47), (-0.78, 0.42), (-0.30, 0.42)], -0.155, -0.165, 0.003), 'chrome', 'chassis', sharp=35)
    put('belt_pulley', cyl(r - [0.005, 0, 0], r + [0.005, 0, 0], 0.125, n_(32, 14)), 'polished_alu', 'chassis')
    moto_wheel('wheel_F', np.array([0, FA, RF]), RF, 0.10, 0.24, 'street', 'wire', 0.15, (0.06, -0.06), 2.5, hub_mat='polished_alu', spoke_mat='chrome')
    moto_wheel('wheel_R', np.array([0, RA, RR]), RR, 0.20, 0.215, 'fat', 'wire', 0.13, (0.08,), 3.6, hub_mat='polished_alu', spoke_mat='chrome')
    e = np.array(bar(1)[-1])
    put_rider(dict(hip=(0.15, -0.26, 0.82), knee=(0.20, 0.20, 0.88), foot=(0.20, 0.40, 0.31), shoulder=(0.20, -0.20, 1.36), hand=tuple(e - [0.04, 0.0, 0.0]),
                   head=(0, -0.14, 1.58)), 'jeans', 'touring', (0.12, -0.02, 0.01))
    empty('rider_seat', (0, -0.26, 0.81), 'rider hip point on the seat')
    empty('rider_hand_l', tuple(e * [-1, 1, 1] + [0.04, 0, 0]), 'left grip'); empty('rider_hand_r', tuple(e - [0.04, 0, 0]), 'right grip')
    empty('rider_foot_l', (-0.24, 0.40, 0.30), 'left floorboard'); empty('rider_foot_r', (0.24, 0.40, 0.30), 'right floorboard')
    empty('mount_gun_front', (0, HEAD[1] + 0.12, HEAD[2] + 0.02), 'above the headlamp: gun accessory')
    empty('mount_missiles_rear', (0, -0.85, 0.80), 'rear fender behind the seat: missile accessory')
    return S


# ====================================================================================================== TRIKE
def build_trike():
    S = dict(name='trike', title='Trike', L=2.95)
    FA, RA, RF, RR, TR = 1.05, -0.82, 0.34, 0.36, 1.24
    HEAD = np.array([0, 0.66, 1.0])
    common_materials((92, 4, 8), 0.7, 0.16)
    mat('pinstripe_gold', (196, 150, 48), 0.9, 0.3); mat('rim_black', (230, 232, 236), 1.0, 0.12)
    mat('mech_caliper', (60, 62, 66), 0.6, 0.4); mat('mech_tub_black', (30, 30, 32), 0.2, 0.5)
    rider_materials((9, 8, 8), (90, 6, 9), (92, 4, 8), 0.6, graphic=(14, 14, 16))
    def frame(s):
        put('frame', tube([HEAD + [s * 0.03, 0, -0.10], [s * 0.08, 0.52, 0.40], [s * 0.12, 0.30, 0.22], [s * 0.18, -0.30, 0.26]], 0.024, bend=0.07), 'mech_frame_black', 'chassis')
        put('floorboards', cbox([s * 0.20, 0.56, 0.27], (0.13, 0.27, 0.022), 0.006), 'mech_plastic_black', 'chassis', sharp=35)
        put('floorboards', cyl([s * 0.10, 0.56, 0.27], [s * 0.15, 0.56, 0.27], 0.01, 8), 'chrome', 'chassis')
    both(frame)
    put('frame', tube([HEAD, [0, 0.46, 0.88], [0, 0.10, 0.76], [0, -0.30, 0.72]], 0.03, bend=0.08), 'mech_frame_black', 'chassis')
    put('frame', cyl(HEAD + [0, 0.02, 0.08], HEAD + [0, 0.06, -0.14], 0.04, n_(14, 8)), 'mech_frame_black', 'chassis')
    put('rear_axle', cyl([-TR / 2 + 0.14, RA, RR], [TR / 2 - 0.14, RA, RR], 0.045, n_(14, 8)), 'mech_gunmetal', 'chassis')
    put('rear_axle', cbox([0, RA, RR], (0.30, 0.22, 0.22), 0.02), 'mech_gunmetal', 'chassis', sharp=35)        # differential housing
    vtwin(0.20)
    for s in (1, -1):
        put('exhaust_pipes', tube([[s * 0.06, 0.30 if s > 0 else 0.10, 0.62], [s * 0.18, 0.18, 0.42], [s * 0.26, -0.30, 0.31], [s * 0.30, -1.00, 0.31], [s * 0.30, -1.46, 0.29]],
                                  0.032, bend=0.08), 'chrome', 'chassis')
        put('exhaust_tips', cyl([s * 0.30, -1.44, 0.29], [s * 0.30, -1.50, 0.288], 0.028, 12), 'mech_gunmetal', 'chassis')
    put('tank', crisp_loft([(0.62, 0.95, 0.06, 0.05, 0.04), (0.54, 0.96, 0.14, 0.08, 0.08), (0.30, 0.94, 0.16, 0.10, 0.10), (0.08, 0.90, 0.135, 0.09, 0.075),
                            (0.00, 0.87, 0.07, 0.06, 0.04)], 'tank'), 'paint_body', sharp=26)
    put('tank_console', crisp_loft([(0.50, 1.04, 0.035, 0.008, 0.012), (0.28, 1.045, 0.04, 0.008, 0.014), (0.08, 0.98, 0.03, 0.008, 0.01)], 'fairing'), 'chrome', sharp=30)
    both(lambda s: put('pinstripes', prism([(0.56, 0.97), (0.30, 0.94), (0.08, 0.90), (0.08, 0.905), (0.30, 0.948), (0.56, 0.977)], s * 0.158, s * 0.161, 0.0008),
                       'pinstripe_gold', sharp=40))
    hb, bar = cruiser_front(HEAD, FA, RF, 0.06)
    # ---- rear tub: slab sides, crisp shoulder, boot lid; wings over each rear wheel
    put('rear_body', crisp_loft([(-0.18, 0.56, 0.26, 0.24, 0.14), (-0.36, 0.555, 0.42, 0.25, 0.19), (-0.60, 0.555, 0.455, 0.26, 0.22), (-1.05, 0.555, 0.455, 0.26, 0.22),
                                 (-1.28, 0.56, 0.44, 0.24, 0.19), (-1.40, 0.57, 0.40, 0.20, 0.13)], 'slab'), 'paint_body', sharp=26)
    def wing(s):
        put('rear_wings', arc_shell(RA, RR, RR + 0.06, 8, 172, 0.155, 0.03, 0.09, 0.006, flare=0.012, x0=s * TR / 2), 'paint_body', sharp=26)
        put('wing_trim', arc_shell(RA, RR, RR + 0.094, 30, 150, 0.008, 0.004, 0.0, 0.006, x0=s * (TR / 2 + 0.09)), 'chrome')
        lamp(LK.tail_lamp(0.17, 0.065, r=0.014, cells=1, bezel=0.006, stand=0.012, q=Q), 'lamp_tail', (s * 0.25, -1.405, 0.60), (0, -1, -0.15), 'light_tail',
             up=(0, 0, 1))
        put('reflectors', cbox([s * 0.786, -0.55, 0.62], (0.006, 0.06, 0.03), 0.002), 'lamp_amber', sharp=35)
        put('reflectors', cbox([s * 0.786, -1.12, 0.62], (0.006, 0.06, 0.03), 0.002), 'light_tail', sharp=35)
    both(wing)
    put('boot_seams', merge(cbox([0, -0.62, 0.79], (0.62, 0.008, 0.01), 0.002), cbox([0, -1.30, 0.766], (0.62, 0.008, 0.01), 0.002),
                            *[cbox([s * 0.31, -0.96, 0.785], (0.008, 0.68, 0.01), 0.002) for s in (1, -1)]), 'mech_tub_black', sharp=40)
    put('boot_handle', cbox([0, -1.33, 0.70], (0.16, 0.02, 0.025), 0.006), 'chrome', sharp=35)
    put('rear_bumper', tube([[-0.42, -1.33, 0.40], [-0.40, -1.44, 0.40], [0.40, -1.44, 0.40], [0.42, -1.33, 0.40]], 0.022, bend=0.06), 'chrome', 'chassis')
    put('plate_recess', cbox([0, -1.412, 0.50], (0.20, 0.012, 0.10), 0.004), 'mech_tub_black', sharp=35)
    put('luggage_rack', merge(tube([[-0.28, -0.98, 0.808], [-0.28, -1.26, 0.79], [0.28, -1.26, 0.79], [0.28, -0.98, 0.808], [-0.28, -0.98, 0.808]], 0.009, 6, cap=False),
                              *[tube([[x, -0.98, 0.808], [x, -1.26, 0.79]], 0.007, 6) for x in (-0.14, 0.0, 0.14)]), 'chrome')
    # ---- seats, backrest, sissy bar
    put('seat', crisp_loft([(0.06, 0.82, 0.08, 0.03, 0.035), (-0.06, 0.80, 0.17, 0.05, 0.05), (-0.30, 0.79, 0.18, 0.05, 0.05), (-0.46, 0.86, 0.17, 0.05, 0.06),
                            (-0.66, 0.89, 0.16, 0.05, 0.05), (-0.74, 0.89, 0.10, 0.04, 0.04)], 'seat'), 'mech_seat_vinyl', sharp=40)
    put('backrest', crisp_loft([(-0.68, 1.11, 0.15, 0.08, 0.08), (-0.74, 1.12, 0.15, 0.08, 0.08)], 'seat'), 'mech_seat_vinyl', sharp=40)
    put('sissy_bar', tube([[-0.13, -0.66, 0.84], [-0.13, -0.77, 1.24], [0.13, -0.77, 1.24], [0.13, -0.66, 0.84]], 0.014, bend=0.06), 'chrome', 'chassis')
    moto_wheel('wheel_F', np.array([0, FA, RF]), RF, 0.10, 0.24, 'street', 'wire', 0.15, (0.06, -0.06), 2.5, hub_mat='polished_alu', spoke_mat='chrome')
    for nm, s in (('wheel_RL', -1), ('wheel_RR', 1)):
        moto_wheel(nm, np.array([s * TR / 2, RA, RR]), RR, 0.26, 0.20, 'car', s, hub_mat='chrome', rim_mat='rim_black')
    e = np.array(bar(1)[-1])
    put_rider(dict(hip=(0.15, -0.20, 0.86), knee=(0.20, 0.30, 0.90), foot=(0.20, 0.56, 0.29), shoulder=(0.20, -0.14, 1.40), hand=tuple(e - [0.04, 0.0, 0.0]),
                   head=(0, -0.08, 1.62)), 'touring', 'touring', (0.12, -0.02, 0.01))
    empty('rider_seat', (0, -0.20, 0.84), 'rider hip point on the seat')
    empty('rider_hand_l', tuple(e * [-1, 1, 1] + [0.04, 0, 0]), 'left grip'); empty('rider_hand_r', tuple(e - [0.04, 0, 0]), 'right grip')
    empty('rider_foot_l', (-0.20, 0.56, 0.28), 'left floorboard'); empty('rider_foot_r', (0.20, 0.56, 0.28), 'right floorboard')
    empty('mount_gun_front', (0, HEAD[1] + 0.12, HEAD[2] + 0.02), 'above the headlamp: gun accessory')
    for s, nm in ((-1, 'mount_missiles_rear_l'), (1, 'mount_missiles_rear_r')):
        empty(nm, (s * TR / 2, RA, RR + 0.43), 'top of the rear wing: missile accessory')
    empty('mount_missiles_rear', (0, -1.12, 0.80), 'boot lid centre: missile accessory')
    return S


# ------------------------------------------------------------------ assemble + export
SPEC = {'dirt': build_dirt, 'sport': build_sport, 'cruiser': build_cruiser, 'trike': build_trike}[BIKE]()
root = bpy.data.objects.new(SPEC['name'], None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis', 'rider_group'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
NODES['rider'] = NODES['rider_group']
for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
for nm, c, L in WHEELS:
    mats = []; VFs = []; mi = []
    for VF, m in L:
        if m not in mats: mats.append(m)
        VFs.append(VF); mi += [mats.index(m)] * len(VF[1])
    V, F = merge(*VFs)
    o = obj(nm, V, F, mats, mi=mi, parent=root, sharp=40); o.location = tuple(map(float, c))
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
for nm, loc, about in EMPTIES:
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = tuple(map(float, loc))
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.08; e['about'] = about
for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'led_': 1.0, 'gauge': 1.0, 'mirror_faces': 1.0, 'screen': 1.0, 'rider_visor': 1.0, 'reflectors': 1.0, 'pinstripes': 0.95,
                     'livery_flashes': 0.95, 'shroud_graphics': 0.95, 'number_boards': 0.9}, samples=24)
SC['birco'] = json.dumps({'vehicle': SPEC['name'], 'title': SPEC['title'], 'blueprint': 'bike_g1', 'bike': BIKE,
                          'method': 'crisp lofted panels + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'bike': BIKE, 'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1])[:25])}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
