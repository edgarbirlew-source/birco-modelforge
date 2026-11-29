# Groovy Van v3 (library ccc_groovy_van, game slot 61_groovy_van). v3 (2026-11-28): closed door outlines (cab door over the front wheel, curb-side cargo door, twin rear doors), door handles and rear hinges as their own parts, marker lamps with a chrome reflector inside the lens, tinted (not black) privacy glass, spare tyre seated on the rack. References: recon/novelty/SPECS.md. v2 notes follow.
# Identity kept from the game file (car-game assets/vehicles/groovy_van.glb, catalog build 2026-11-12): late-60s one-box van with
# a short nose, teal lower body, green upper, orange belt stripe, six-petal flowers on the sides and the rear, chrome bumpers,
# round headlamps, slatted grille, dish hubcaps on white walls, roof rack with a spare, rear barn doors with a ladder.
# Same size and stance: 4.9 m body (5.1 m over the bumpers), wheel centres +-0.83 / y 1.38 and -1.52 / z 0.36, tyre r 0.36.
# No lettering, logos or badges (the game notes the van's look as REVIEW / not cleared; this build keeps it generic).
# Crisp lines: tight roof and end radii, a sharp belt crease where the teal meets the green, flat slab sides.
# usage: python3 groovy_van_g1.py out.glb [--q=1] [--noao]
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nvkit import *

OUT, Q, AO, ARGS = args()
G.reset(); SC = G.SC

S = dict(name='groovy_van', YF=2.45, YR=-2.45, FA=1.38, RA=-1.52, WX=0.83, WR=0.36, TW=0.25, RIM=0.22,
         belt=1.36, paint=(166, 204, 46), upper=(38, 160, 200))   # v4 (sheet 11_mystery_machine): lime lower body, blue upper and roof
mat('paint_body', S['paint'], 0.3, 0.24, coat=1.0)                # paint shop / Workbench picker recolour this (v4: lime lower body)
mat('paint_livery_green', S['upper'], 0.3, 0.26, coat=1.0)        # v4: blue upper body, roof and the waves (sheet)
mat('paint_livery_orange', (242, 97, 5), 0.1, 0.32, coat=1.0)           # belt stripe, petals
mat('paint_livery_yellow', (242, 204, 13), 0.1, 0.32, coat=1.0)         # flower centres
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('tmp_ws', (0, 0, 0)); mat('tmp_side', (0, 0, 0)); mat('tmp_priv', (0, 0, 0))
mat('glass', (60, 70, 76), 0.0, 0.05)
mat('glass_privacy', (34, 38, 43), 0.3, 0.06)                   # v3: tinted, not black (VG05 luma >= 0.1)
mat('rubber_gasket_black', (40, 40, 42), 0.0, 0.5)
mat('chrome', (235, 237, 240), 1.0, 0.1)
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('rubber_trim_black', (40, 40, 42), 0.0, 0.55)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('tyre_whitewall', (232, 230, 222), 0.0, 0.6)
mat('rim_painted', (240, 118, 22), 0.2, 0.35)                    # v4: orange wheels (sheet)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mech_plate_pocket', (42, 42, 44), 0.0, 0.7)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('interior_trim', (52, 52, 54), 0.0, 0.6)
mat('interior_seat', (196, 120, 40), 0.0, 0.55)                  # tan vinyl
mat('interior_dash', (31, 90, 30), 0.1, 0.5)
mat('interior_wheel', (30, 30, 32), 0.1, 0.4)
G.MATS['glass'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.5
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
LK.materials(master=False)

YF, YR, BELT = S['YF'], S['YR'], S['belt']
KEYS = dict(
    w=[(2.45, 0.93), (2.36, 0.96), (2.2, 0.97), (-2.3, 0.97), (-2.45, 0.965)],
    zb=[(2.45, 0.40), (2.3, 0.34), (2.0, 0.33), (-2.2, 0.33), (-2.45, 0.36)],
    zt=[(2.45, 1.16), (2.35, 1.22), (2.2, 1.26), (2.05, 1.285), (1.96, 1.30), (1.90, 1.40), (1.80, 1.57), (1.70, 1.74),
        (1.62, 1.865), (1.56, 1.925), (1.48, 1.95), (1.2, 1.96), (-2.3, 1.96), (-2.45, 1.95)],
    zbelt=[(2.45, 1.02), (2.2, 1.06), (1.96, 1.14), (1.80, 1.30), (1.62, 1.36), (-2.45, 1.36)],
    tum=[(2.45, 0.0), (2.1, 0.0), (1.9, 0.035), (1.62, 0.085), (-2.45, 0.085)],
    rt=[(2.45, 0.03), (2.0, 0.04), (1.62, 0.07), (-2.45, 0.07)],
    rb=[(2.45, 0.05), (-2.45, 0.05)],
)
nq = lambda k: max(3, int(round(k * min(1.0, 0.55 + 0.45 * Q))))
BB = BoxBody(KEYS, YF, YR, re_front=0.10, re_rear=0.06, n=(nq(5), nq(5), nq(9), 9, nq(6), 8), crease_out=0.007)
WIN_CAB = (0.76, 1.50); WIN_REAR = (-2.22, -1.28); WS = (1.645, 1.935)


def cell(y0, y1, ta, tb, va, vb):
    yl, yh = min(y0, y1), max(y0, y1); ym = (yl + yh) / 2
    tags = {ta[0], tb[0]}
    zl, zh = min(va[2], vb[2]), max(va[2], vb[2]); xm = max(abs(va[0]), abs(vb[0]))
    g = BB.par(ym)
    if tags <= {'top'} and WS[0] - 1e-6 <= yl and yh <= WS[1] + 1e-6 and xm < g['w'] - g['tum'] - g['rt'] - 0.05: return 2
    if tags <= {'up'} and zl > g['zbelt'] + 0.03 and zh < g['zt'] - g['rt'] - 0.03:
        if WIN_CAB[0] - 1e-6 <= yl and yh <= WIN_CAB[1] + 1e-6: return 3
        if WIN_REAR[0] - 1e-6 <= yl and yh <= WIN_REAR[1] + 1e-6: return 4
    if zl >= BELT - 1e-3: return 1
    return 0


def stations(y0, y1, step):
    return list(np.linspace(y0, y1, max(2, int(abs(y1 - y0) / step) + 1)))


st = (stations(YF, YF - 0.12, 0.012) + stations(YF - 0.12, 1.96, 0.04 / Q) + stations(1.96, 1.50, 0.018) + stations(1.50, -2.33, 0.06 / Q)
      + stations(-2.33, YR, 0.012) + list(WIN_CAB) + list(WIN_REAR) + list(WS) + [S['FA'] + 0.5, S['FA'] - 0.5, S['RA'] + 0.5, S['RA'] - 0.5])
V, F, mi = BB.build(st, cell)
root = empty(S['name'], None); body = empty('body', root)
shell = obj('body_shell', V, F, ['paint_body', 'paint_livery_green', 'tmp_ws', 'tmp_side', 'tmp_priv'], mi=mi, parent=body, sharp=35)
belt_split(shell, BELT, 'paint_body', 'paint_livery_green')   # clean belt edge round the front corners (release review)
HT = Hits(V, F)
arch_cut(shell, [(S['FA'], S['WR']), (S['RA'], S['WR'])], 0.46, 0.60, 1.10)
gl = open_tagged(shell, ['tmp_ws', 'tmp_side'], inset=0.010, gasket_r=0.016, parent=body)
# privacy glass on the cargo windows: dark pane laid just proud of the skin, skin painted green behind it
pv = open_tagged(shell, ['tmp_priv'], inset=-0.004, gasket_r=0.016, glass_mats={'tmp_priv': 'glass_privacy'}, parent=body)
FEAT = []
for s in (1, -1):
    FEAT.append([(s * (0.97 + 0.007), y, BELT) for y in np.linspace(1.5, -2.35, 30)])


# ------------------------------------------------------------------ cab interior (seen through the windshield and door glass)
LK_ = dict(w=[(k, v - 0.035) for k, v in KEYS['w']], zb=[(k, v + 0.06) for k, v in KEYS['zb']], zt=[(k, v - 0.03) for k, v in KEYS['zt']],
           zbelt=KEYS['zbelt'], tum=KEYS['tum'], rt=KEYS['rt'], rb=KEYS['rb'])
IB = BoxBody(LK_, 2.05, 0.56, re_front=0.02, re_rear=0.02, n=(3, 3, 4, 9, 4, 8), crease_out=0.0)


def icell(y0, y1, ta, tb, va, vb):
    yl, yh = min(y0, y1), max(y0, y1); g = IB.par((yl + yh) / 2); tags = {ta[0], tb[0]}
    zl, zh = min(va[2], vb[2]), max(va[2], vb[2])
    if tags <= {'top'} and WS[0] - 0.02 <= yl and yh <= WS[1] + 0.03: return 1
    if tags <= {'up'} and zl > g['zbelt'] + 0.02 and WIN_CAB[0] - 1e-6 <= yl and yh <= WIN_CAB[1] + 1e-6: return 1
    return 0


Vi, Fi, mii = IB.build(stations(2.05, 0.56, 0.05) + list(WIN_CAB) + list(WS), icell)
Fi = [tuple(reversed(f)) for f, m in zip(Fi, mii) if m == 0]
cab = empty('interior', body)
add('interior_liner', (Vi, Fi), 'interior_trim', cab)
seat = []
for s in (1, -1):
    seat.append(rbox((s * 0.45, 0.95, 0.80), (0.52, 0.50, 0.14), 0.05, 4))                 # cushion
    seat.append(rbox((s * 0.45, 0.70, 1.13), (0.52, 0.12, 0.60), 0.05, 4))                 # back
    seat.append(rbox((s * 0.45, 0.66, 1.50), (0.34, 0.10, 0.16), 0.04, 3))                 # head rest
add('interior_seats', merge(*seat), 'interior_seat', cab)
dash = merge(rbox((0, 1.80, 1.12), (1.76, 0.34, 0.16), 0.05, 4), rbox((0, 1.66, 1.02), (1.70, 0.10, 0.12), 0.03, 3))
add('interior_dash', dash, 'interior_dash', cab)
a = np.linspace(0, 2 * np.pi, 25)
sw = tube(np.c_[-0.45 + 0.19 * np.cos(a), 1.50 + 0.06 * np.sin(a), 1.20 + 0.19 * np.sin(a) * 0.95], 0.014, 8, cap=False)
col = tube([(-0.45, 1.50, 1.20), (-0.45, 1.72, 1.05)], 0.025, 10)
add('interior_steering', merge(sw, col, rbox((-0.45, 1.50, 1.20), (0.09, 0.03, 0.09), 0.02, 2)), 'interior_wheel', cab)


# ------------------------------------------------------------------ livery: belt stripe and flowers (raised enamel, not decals)
def band_side(z0, z1, ya, yb, off=0.002, step=0.05):
    out = []
    for s in (1, -1):
        rows = []
        for y in np.linspace(ya, yb, max(2, int(abs(yb - ya) / step))):
            p0, n0 = HT.on((s * 2.0, y, z0), (-s, 0, 0), off)
            p1, n1 = HT.on((s * 2.0, y, z1), (-s, 0, 0), off)
            rows.append((p0, p1, (n0 + n1) / 2))
        A = np.array([r[0] for r in rows]); B = np.array([r[1] for r in rows]); N = np.array([r[2] for r in rows])
        Gr = np.stack([A, B], 1); Nn = np.stack([N, N], 1)
        out.append(patch(Gr if s > 0 else Gr[:, ::-1], 0.002, Nn if s > 0 else Nn[:, ::-1]))
    return out


def band_end(z0, z1, y_from, d, half, off=0.002, step=0.05):
    rows = []
    for x in np.linspace(-half, half, max(2, int(2 * half / step))):
        p0, n0 = HT.on((x, y_from, z0), (0, d, 0), off); p1, n1 = HT.on((x, y_from, z1), (0, d, 0), off)
        rows.append((p0, p1, (n0 + n1) / 2))
    A = np.array([r[0] for r in rows]); B = np.array([r[1] for r in rows]); N = np.array([r[2] for r in rows])
    Gr = np.stack([A, B], 1); Nn = np.stack([N, N], 1)
    return patch(Gr if d > 0 else Gr[:, ::-1], 0.002, Nn if d > 0 else Nn[:, ::-1])


def wave_side(ya, yb, z0, step=0.02, off=0.003):
    # v4: blue splash waves rising out of the rocker into the lime band (sheet 11_mystery_machine), raised enamel like the flowers
    out = []
    for s in (1, -1):
        rows = []
        for y in np.linspace(ya, yb, max(2, int(abs(yb - ya) / step))):
            ph = (y - ya) / 0.62 * 2 * math.pi
            z1 = z0 + 0.10 + 0.24 * (0.5 + 0.5 * math.sin(ph)) ** 1.6
            p0, n0 = HT.on((s * 2.0, y, z0), (-s, 0, 0), off); p1, n1 = HT.on((s * 2.0, y, z1), (-s, 0, 0), off)
            rows.append((p0, p1, (n0 + n1) / 2))
        A = np.array([r[0] for r in rows]); B = np.array([r[1] for r in rows]); N = np.array([r[2] for r in rows])
        Gr = np.stack([A, B], 1); Nn = np.stack([N, N], 1)
        out.append(patch(Gr if s > 0 else Gr[:, ::-1], 0.002, Nn if s > 0 else Nn[:, ::-1]))
    return out


WZ0 = 0.47
waves = wave_side(S['RA'] + 0.60, S['FA'] - 0.60, WZ0)   # v4.1: only between the arches; the short pieces at the corners read as stuck-on tabs (release review)
add('livery_waves', merge(*waves), 'paint_livery_green', body)


def flower(c, n, r, up=(0, 0, 1)):
    pet = []; ctr = []
    for p in range(6):
        a = 2 * math.pi * p / 6
        V_, F_ = lathe([(0.0, 0.0), (r * 0.36, 0.0), (r * 0.34, 0.006), (r * 0.26, 0.012), (r * 0.12, 0.016), (0.0, 0.017)], 12 if Q >= 0.8 else 8, 'y')
        V_ = np.asarray(V_) * [1.0, 1.0, 0.62]                                          # oval petal, along local z
        V_ = xf(V_, rotm('Y', a + math.pi / 2), (r * 0.52 * math.cos(a), 0.0, r * 0.52 * math.sin(a)))
        pet.append(LK.place((V_, F_), c, n, up))
    V_, F_ = lathe([(0.0, 0.0), (r * 0.30, 0.0), (r * 0.28, 0.010), (r * 0.18, 0.020), (0.0, 0.024)], 18 if Q >= 0.8 else 12, 'y')
    ctr.append(LK.place((V_, F_), c, n, up))
    return pet, ctr


PET, CTR = [], []
for s in (1, -1):
    for (y, z, r) in ((-0.95, 1.00, 0.24), (0.62, 1.02, 0.17), (-1.95, 1.08, 0.12)):   # v4: fewer, bigger flowers (sheet)
        p, nn = HT.on((s * 2.0, y, z), (-s, 0, 0), 0.001)
        a_, b_ = flower(p, nn, r); PET += a_; CTR += b_
for x_, r_ in ((-0.45, 0.14), (0.40, 0.12)):
    p, nn = HT.on((x_, -4.0, 1.02), (0, 1, 0), 0.001); a_, b_ = flower(p, nn, r_); PET += a_; CTR += b_
p, nn = HT.on((0.0, 4.0, 1.06), (0, -1, 0), 0.001); a_, b_ = flower(p, nn, 0.19); PET += a_; CTR += b_   # v4: flower on the nose (sheet)
add('livery_flower_petals', merge(*PET), 'paint_livery_orange', body); add('livery_flower_centres', merge(*CTR), 'paint_livery_yellow', body)


# ------------------------------------------------------------------ front end
FR = {}
LKH = {'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
       'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'}
for s in (1, -1):
    p, nn = HT.on((s * 0.62, 4.0, 0.82), (0, -1, 0))
    add_kit(FR, LK.round_lamp(0.088, depth=0.09, rim=0.012, q=Q), p + nn * 0.012, nn, rename=LKH)
    a2 = np.linspace(0, 2 * np.pi, 33 if Q >= 0.8 else 21)[:-1]; rings = []
    for rr, dy in ((0.096, -0.004), (0.122, -0.004), (0.122, 0.010), (0.112, 0.020), (0.100, 0.016)):
        rings.append(np.array([(s * 0.62 + rr * math.cos(t), p[1] + dy, 0.82 + rr * math.sin(t)) for t in a2]))
    FR.setdefault('lamp_head_bezel', []).append(loft(rings))
    p, nn = HT.on((s * 0.30, 4.0, 0.555), (0, -1, 0)); add_kit(FR, LK.turn_lamp(0.16, 0.055, r=0.012, stand=0.042, q=Q), p, nn)
p, nn = HT.on((0.0, 4.0, 0.76), (0, -1, 0))
add_kit(FR, LK.egg_crate_grille(0.80, 0.22, 0.03, 0.022, rows=4, cols=1, depth=0.06, bar=0.026, recess=0.012, q=Q), p, nn)
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright',
           'lamp_turn_reflector': 'lamp_reflector', 'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber',
           'grille_surround': 'chrome_bright', 'grille': 'mech_grille_back', 'grille_bars': 'mech_grille_argent',
           'grille_centre_bar': 'chrome_bright', 'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector',
           'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail', 'lamp_reverse_reflector': 'lamp_reflector',
           'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse'}
LK.materials(master=False)
for s in (1, -1):
    p, nn = HT.on((s * 0.72, -4.0, 0.80), (0, 1, 0))
    add_kit(FR, LK.tail_lamp(0.15, 0.30, r=0.02, cells=2, rev_h=0.07, stand=0.024, q=Q), p, nn)
for k, vfs in FR.items(): add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille') else None)

# chrome bumpers: pressed channel, wrapping the corners
for nm, y, rear in (('bumper_front', YF + 0.02, False), ('bumper_rear', YR - 0.02, True)):
    Vb, Fb = LK.channel_bumper(1.0, 0.15, wrap=0.16, wrap_r=0.06, depth=0.08, q=Q)['bumper_front'][0]
    Vb = np.asarray(Vb) + [0, 0.065, 0.43]
    if rear: Vb = Vb * [1, -1, 1]; Fb = [tuple(reversed(f)) for f in Fb]
    Vb = Vb + [0, y, 0]
    add(nm, (Vb, Fb), 'chrome_bright', body, sharp=35)
brk = []
for s in (1, -1):
    for y in (YF - 0.06, YR + 0.06): brk.append(sbox((s * 0.55, y + (0.06 if y > 0 else -0.06), 0.42), (0.06, 0.16, 0.06)))
add('bumper_brackets', merge(*brk), 'chassis_mech', body)
add('bumper_step_pad', sbox((0, YR - 0.075, 0.51), (1.2, 0.06, 0.012)), 'rubber_trim_black', body)

# ------------------------------------------------------------------ side trim
TR = []; BK = []; CH = []; DH = []
for s in (1, -1):
    for ya, yb in ((S['FA'] - 0.52, S['RA'] + 0.52), (S['RA'] - 0.52, -2.34)):          # black rub strip, between the arches
        pts = []; nrm = []
        for y in np.linspace(ya, yb, max(3, int(abs(ya - yb) / 0.08))):
            p, nn = BB.side(y, 0.61, s); pts.append(p); nrm.append(nn)
        pts = np.array(pts); nrm = np.array(nrm)
        Gr = np.stack([pts + nrm * 0.001 + [0, 0, -0.03], pts + nrm * 0.001 + [0, 0, 0.03]], 1); Nn = np.stack([nrm, nrm], 1)
        BK.append(patch(Gr if s > 0 else Gr[:, ::-1], 0.012, Nn if s > 0 else Nn[:, ::-1]))
    # chrome drip rail along the roof edge
    rail = []
    for y in np.linspace(1.50, -2.36, 30):
        g = BB.par(y); rail.append((s * (g['w'] - g['tum'] + 0.004), y, g['zt'] - g['rt'] - 0.004))
    CH.append(tube(rail, 0.011, 8))
    # door handles: cab door both sides, cargo door on the right (curb) side only, like the 60s Sportvan / Econoline
    for y, z in ((0.80, 1.16),) + (((-0.10, 1.12),) if s > 0 else ()):
        p, nn = HT.on((s * 2.0, y, z), (-s, 0, 0))
        DH.append(LK.place(rbox((0, 0.012, 0), (0.13, 0.024, 0.028), 0.01, 3), p, nn))
        DH.append(LK.place(rbox((0, 0.002, 0), (0.17, 0.004, 0.05), 0.012, 3), p, nn))           # recessed pull cup ring
    # mirror: arm from the A-pillar foot, square head (60s van)
    p, nn = HT.on((s * 2.0, 1.66, 1.40), (-s, 0, 0))
    arm = tube([p, p + [s * 0.07, 0.02, 0.02], p + [s * 0.12, 0.03, 0.10]], 0.012, 8)
    head = rbox(p + [s * 0.13, 0.03, 0.20], (0.04, 0.12, 0.20), 0.015, 3)
    add('mirror_' + ('r' if s > 0 else 'l'), merge(arm, head), 'chrome', body)
    mg = rbox(p + [s * 0.13, 0.0, 0.20], (0.034, 0.012, 0.18), 0.008, 2)
    add('mirror_' + ('r' if s > 0 else 'l') + '_glass', (np.asarray(mg[0]) + [0, -0.033, 0], mg[1]), 'mirror_glass', body)
    # side marker lamps
    for yk, kind in ((2.04, 'lamp_turn'), (-2.31, 'lamp_tail_marker')):
        p, nn = HT.on((s * 2.0, yk, 0.70), (-s, 0, 0))
        TR.append((kind, LK.place(rbox((0, 0.012, 0), (0.10, 0.024, 0.05), 0.010, 3), p, nn)))          # domed lens
        TR.append(('marker_reflector', LK.place(rbox((0, 0.004, 0), (0.085, 0.006, 0.038), 0.006, 2), p, nn)))  # chrome bowl seen through it
        TR.append(('marker_bezel', LK.place(G.tube(np.c_[LK.rrect(0.11, 0.06, 0.012, 4)[:, 0], np.full(len(LK.rrect(0.11, 0.06, 0.012, 4)), 0.003), LK.rrect(0.11, 0.06, 0.012, 4)[:, 1]], 0.004, 6, cap=False), p, nn)))
    # rubber arch flares
    for ya in (S['FA'], S['RA']):
        r = 0.485; arc = []
        for t in np.linspace(math.radians(0), math.radians(180), 26):
            yy, zz = ya + r * math.cos(t), S['WR'] + 0.02 + r * math.sin(t)
            q_, nn = BB.side(yy, zz, s); arc.append(q_ + nn * 0.004)
        BK.append(tube(arc, 0.026, 8))
add('trim_rub_strip', merge(*BK), 'rubber_trim_black', body)
add('trim_chrome', merge(*CH), 'chrome', body)
add('door_handles', merge(*DH), 'chrome', body)
add('lamp_side_amber', merge(*[v for k, v in TR if k == 'lamp_turn']), 'lamp_amber', body)
add('lamp_side_red', merge(*[v for k, v in TR if k == 'lamp_tail_marker']), 'light_tail', body)
add('lamp_side_reflector', merge(*[v for k, v in TR if k == 'marker_reflector']), 'lamp_reflector', body)
add('lamp_side_bezel', merge(*[v for k, v in TR if k == 'marker_bezel']), 'chrome', body)

# shut lines v3: every door is a closed outline (VG22: no line may stop in open paint).
# Cab door sits over the front wheel (forward-control van): front edge, round the top of the arch, sill, rear edge, roof drip.
SH = []
AR = 0.53; AZ = S['WR'] + 0.02
def side_line(pts_yz, s, off=0.001):
    out = []
    for y, z in pts_yz:
        q_, nn = BB.side(y, z, s); out.append(q_ + nn * off)
    return out
def arch_z(y): return AZ + math.sqrt(max(AR * AR - (y - S['FA']) ** 2, 0.0))
y_back = S['FA'] - math.sqrt(AR * AR - (0.64 - AZ) ** 2)          # where the arch comes down to the sill line
for s in (1, -1):
    yz = [(1.62, z) for z in np.linspace(1.84, arch_z(1.62), 10)]
    yz += [(y, arch_z(y)) for y in np.linspace(1.62, y_back, 14)[1:]]
    yz += [(y, 0.64) for y in np.linspace(y_back, 0.70, 4)[1:]]
    yz += [(0.70, z) for z in np.linspace(0.64, 1.84, 10)[1:]]
    yz += [(y, 1.84) for y in np.linspace(0.70, 1.62, 8)[1:]]
    SH.append(tube(side_line(yz, s), 0.004, 6))
    if s > 0:                                                       # cargo door, curb side, to the bottom of the body
        yz = [(0.62, z) for z in np.linspace(1.84, 0.40, 12)]
        yz += [(y, 0.40) for y in np.linspace(0.62, -0.22, 8)[1:]]
        yz += [(-0.22, z) for z in np.linspace(0.40, 1.84, 12)[1:]]
        yz += [(y, 1.84) for y in np.linspace(-0.22, 0.62, 8)[1:]]
        SH.append(tube(side_line(yz, s), 0.004, 6))
# rear barn doors: two closed outlines split down the middle, bumper to roof turn-over
for x0, x1 in ((-0.88, -0.006), (0.006, 0.88)):
    path = [(x0, z) for z in np.linspace(0.52, 1.88, 12)] + [(x, 1.88) for x in np.linspace(x0, x1, 8)[1:]]
    path += [(x1, z) for z in np.linspace(1.88, 0.52, 12)[1:]] + [(x, 0.52) for x in np.linspace(x1, x0, 8)[1:]]
    line = []
    for x, z in path:
        q_, nn = HT.on((x, -4.0, z), (0, 1, 0)); line.append(q_ + nn * 0.001)
    SH.append(tube(line, 0.004, 6))
add('shut_lines', merge(*SH), 'satin_black', body)
trk = []
for y in np.linspace(0.62, -0.30, 12):
    q_, nn = HT.on((2.0, y, 1.0), (-1, 0, 0)); trk.append(q_ + nn * 0.006)
add('trim_door_track', tube(trk, 0.008, 6), 'satin_black', body)          # cargo door slide rail at the belt, ends on the door edge

# rear: hinges, handle, plate, ladder, window frames
RC = []; RB = []; DHG = []
for s in (1, -1):
    for z in (0.78, 1.55):
        p, nn = HT.on((s * 0.86, -4.0, z), (0, 1, 0))
        DHG.append(LK.place(rbox((0, 0.016, 0), (0.12, 0.032, 0.07), 0.01, 3), p, nn))
        DHG.append(tube([p + [s * 0.06, -0.03, -0.045], p + [s * 0.06, -0.03, 0.045]], 0.012, 8))
    p, nn = HT.on((s * 0.42, -4.0, 1.50), (0, 1, 0))                                   # rear door windows (privacy glass)
    RB.append(LK.place(rbox((0, 0.004, 0), (0.58, 0.008, 0.36), 0.04, 3), p, nn))
p, nn = HT.on((0.10, -4.0, 1.08), (0, 1, 0))
RC.append(LK.place(rbox((0, 0.02, 0), (0.12, 0.04, 0.035), 0.012, 3), p, nn))
p, nn = HT.on((0.0, -4.0, 0.615), (0, 1, 0))
add('mech_plate_pocket', LK.place(rbox((0, 0.004, 0), (0.56, 0.012, 0.18), 0.015, 3), p, nn), 'mech_plate_pocket', body)
add('plate', LK.place(rbox((0, 0.012, 0), (0.50, 0.006, 0.13), 0.01, 3), p, nn), 'plate_number', body)
for x in (-0.55, -0.30):
    p, nn = HT.on((x, -4.0, 1.0), (0, 1, 0)); yb = p[1]
    RC.append(tube([(x, yb - 0.02, 0.60), (x, yb - 0.06, 0.64), (x, yb - 0.06, 1.90), (x, yb + 0.06, 2.00), (x, yb + 0.30, 2.02)], 0.016, 8))
for z in (0.80, 1.00, 1.20, 1.40, 1.60, 1.80):
    p, nn = HT.on((-0.42, -4.0, z), (0, 1, 0)); RC.append(tube([(-0.56, p[1] - 0.06, z), (-0.29, p[1] - 0.06, z)], 0.012, 8))
add('rear_chrome', merge(*RC), 'chrome', body)
add('door_hinges_rear', merge(*DHG), 'chrome', body)
add('glass_rear', merge(*RB), 'glass_privacy', body)
gk = []
for s in (1, -1):
    p, nn = HT.on((s * 0.42, -4.0, 1.50), (0, 1, 0))
    loop = LK.rrect(0.60, 0.38, 0.05, 6); loop = np.vstack([loop, loop[:1]])
    gk.append(LK.place(G.tube(np.c_[loop[:, 0], np.full(len(loop), 0.006), loop[:, 1]], 0.014, 8, cap=False), p, nn))
add('trim_gasket_rear', merge(*gk), 'rubber_gasket_black', body)

# wipers, fuel filler
WP = []
for s in (1, -1):
    p0, n0 = HT.on((s * 0.10, 4.0, 1.34), (0, -1, 0)); p1, n1 = HT.on((s * 0.70, 4.0, 1.36), (0, -1, 0))
    WP.append(tube([p0 + n0 * 0.014, p1 + n1 * 0.014], 0.008, 6))
p, nn = HT.on((-2.0, -1.05, 0.98), (1, 0, 0)); WP.append(LK.place(lathe([(0.0, 0.012), (0.06, 0.012), (0.07, 0.004), (0.07, -0.002)], 20, 'y'), p, nn))
add('trim_wipers_filler', merge(*WP), 'satin_black', body)

# ------------------------------------------------------------------ roof rack and spare
RK = []
for s in (1, -1):
    RK.append(tube([(s * 0.85, 1.40, 1.94), (s * 0.85, 1.40, 2.02), (s * 0.85, -2.10, 2.02), (s * 0.85, -2.10, 1.94)], 0.018, 8))
for y in (1.30, 0.70, 0.10, -0.50, -1.10, -1.70): RK.append(tube([(-0.85, y, 2.02), (0.85, y, 2.02)], 0.014, 8))
for s in (1, -1):
    for y in (1.40, -0.35, -2.10): RK.append(rbox((s * 0.85, y, 1.955), (0.08, 0.10, 0.02), 0.006, 2))
add('roof_rack', merge(*RK), 'chrome', body)
# v4: no spare tyre on the roof (sheet 11_mystery_machine shows only the roof bars)

# under body: chassis rails and axle hints seen in the arches
UB = []
for s in (1, -1): UB.append(sbox((s * 0.50, -0.07, 0.30), (0.08, 4.4, 0.10)))
UB.append(sbox((0, -0.07, 0.36), (1.0, 4.6, 0.02)))
add('underbody', merge(*UB), 'chassis_mech', body)

# ------------------------------------------------------------------ wheels
for nm, y, side in (('wheel_front_l', S['FA'], -1), ('wheel_front_r', S['FA'], 1), ('wheel_rear_l', S['RA'], -1), ('wheel_rear_r', S['RA'], 1)):
    Vw, Fw, mw = wheel(S['WR'], S['TW'], S['RIM'], side, seg=int(56 * max(Q, 0.6)) // 2 * 2, cap='dish', whitewall=False)   # v4: orange wheels, black walls
    w = obj(nm, Vw, Fw, ['rubber_tyre', 'tyre_whitewall', 'rim_painted', 'chrome', 'wheel_well_satin'], mi=mw, parent=root)
    xm = (np.asarray(Vw)[:, 0].min() + np.asarray(Vw)[:, 0].max()) / 2
    w.location = (side * S['WX'] - xm, y, S['WR'])

finish(OUT, {'vehicle': S['name']}, AO,
       fixed={'bumper_': 0.95, 'glass': 0.98, 'trim_': 0.92, 'lamp_': 1.0, 'grille': 0.85, 'plate': 1.0, 'mech_plate': 0.8, 'shut_lines': 0.8,
              'livery_': 0.97, 'mirror_': 1.0, 'roof_rack': 1.0, 'rear_chrome': 1.0, 'spare_': 0.95, 'door_': 1.0},
       features=FEAT, blueprint='groovy_van_g1')
