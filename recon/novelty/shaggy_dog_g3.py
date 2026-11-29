# Shaggy Dog Van v3 (2026-11-28): chrome door handles kept clear of the coat (cab doors, curb-side cargo doors, like the E-150 the film van
# was built on), tinted privacy glass, nostrils lifted off pure black, laid-on fur shaded evenly. References: recon/novelty/SPECS.md.
# v2 notes: Shaggy Dog Van v2 (library ccc_shaggy_dog, game slot 65_shaggy_dog_van): the game's dog-suit van rebuilt the ModelForge way.
# Identity kept from the game file (car-game assets/vehicles/shaggy_dog.glb, catalog build 2026-11-12): a one-box van wearing a
# shaggy coat in three tones of tan, a big black nose on the front, a pink tongue hanging over the front bumper, floppy dark ears
# hanging from the roof's front corners, a tail up on the back, round headlamps, chrome bumpers, chrome wheels.
# Same size and stance: 5.0 m van body (5.64 m nose to tail), wheel centres +-0.84 / y 1.45 and -1.55 / z 0.37, tyre r 0.37.
# No lettering, logos or badges (the game notes this look as REVIEW / not cleared).
# Fur: about two thousand faceted locks scattered by dart throwing (no rows to read), each hanging under its own weight, every one
# kept clear of the glass, lamps, plate, bumpers and wheel arches. The coat colour (paint_body) is what the paint shop recolours.
# usage: python3 shaggy_dog_g1.py out.glb [--q=1] [--noao]
import os, sys, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nvkit import *

OUT, Q, AO, ARGS = args()
G.reset(); SC = G.SC
RNG = random.Random(65)

S = dict(name='shaggy_dog', YF=2.50, YR=-2.50, FA=1.45, RA=-1.55, WX=0.84, WR=0.37, TW=0.26, RIM=0.22)
mat('paint_body', (156, 128, 94), 0.0, 0.78)   # v4.1: less saturated tan (game lit v4 as orange)                       # coat: paint shop / Workbench picker recolour this
mat('paint_livery_fur_dark', (116, 92, 66), 0.0, 0.88)   # v4: tones closer to the coat (sheet: one even tan)
mat('paint_livery_fur_mid', (138, 112, 82), 0.0, 0.86)
mat('paint_livery_nose', (24, 24, 26), 0.2, 0.12, coat=1.0)
mat('mech_nostril', (40, 38, 38), 0.0, 0.8)
mat('paint_livery_tongue', (196, 48, 58), 0.0, 0.28, coat=0.6)   # v4: red tongue as on the sheet
mat('mech_mouth', (40, 18, 20), 0.0, 0.7)
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('tmp_ws', (0, 0, 0)); mat('tmp_side', (0, 0, 0)); mat('tmp_priv', (0, 0, 0))
mat('glass', (60, 70, 76), 0.0, 0.05)
mat('glass_privacy', (34, 38, 43), 0.3, 0.06)
mat('rubber_gasket_black', (40, 40, 42), 0.0, 0.5)
mat('chrome', (235, 237, 240), 1.0, 0.1)
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mech_plate_pocket', (42, 42, 44), 0.0, 0.7)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('interior_trim', (60, 48, 36), 0.0, 0.7)
mat('interior_seat', (110, 70, 40), 0.0, 0.55)
mat('interior_dash', (44, 44, 46), 0.1, 0.5)
mat('interior_wheel', (30, 30, 32), 0.1, 0.4)
G.MATS['glass'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.5
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
LK.materials(master=False)

YF, YR = S['YF'], S['YR']
KEYS = dict(
    w=[(2.50, 0.92), (2.40, 0.965), (2.2, 0.98), (-2.3, 0.98), (-2.50, 0.95)],
    zb=[(2.50, 0.42), (2.35, 0.35), (2.0, 0.34), (-2.2, 0.34), (-2.50, 0.38)],
    zt=[(2.50, 1.16), (2.38, 1.24), (2.2, 1.30), (2.05, 1.33), (1.97, 1.36), (1.90, 1.49), (1.80, 1.67), (1.70, 1.84),
        (1.62, 1.96), (1.56, 2.02), (1.48, 2.05), (1.2, 2.06), (-2.3, 2.07), (-2.50, 2.04)],
    zbelt=[(2.50, 1.02), (2.2, 1.08), (1.97, 1.18), (1.80, 1.32), (1.62, 1.38), (-2.50, 1.38)],
    tum=[(2.50, 0.0), (2.1, 0.0), (1.9, 0.03), (1.62, 0.07), (-2.50, 0.07)],
    rt=[(2.50, 0.04), (2.0, 0.05), (1.62, 0.09), (-2.50, 0.09)],
    rb=[(2.50, 0.06), (-2.50, 0.06)],
)
nq = lambda k: max(3, int(round(k * min(1.0, 0.55 + 0.45 * Q))))
BB = BoxBody(KEYS, YF, YR, re_front=0.12, re_rear=0.08, n=(nq(5), nq(5), nq(8), 9, nq(6), 8), crease_out=0.0)
WIN_CAB = (0.76, 1.48); WIN_REAR = (-2.18, -1.42); WS = (1.645, 1.945)


def cell(y0, y1, ta, tb, va, vb):
    yl, yh = min(y0, y1), max(y0, y1); ym = (yl + yh) / 2; tags = {ta[0], tb[0]}
    zl, zh = min(va[2], vb[2]), max(va[2], vb[2]); xm = max(abs(va[0]), abs(vb[0])); g = BB.par(ym)
    if tags <= {'top'} and WS[0] - 1e-6 <= yl and yh <= WS[1] + 1e-6 and xm < g['w'] - g['tum'] - g['rt'] - 0.05: return 1
    if tags <= {'up'} and zl > g['zbelt'] + 0.03 and zh < g['zt'] - g['rt'] - 0.06:
        if WIN_CAB[0] - 1e-6 <= yl and yh <= WIN_CAB[1] + 1e-6: return 2
        if WIN_REAR[0] - 1e-6 <= yl and yh <= WIN_REAR[1] + 1e-6: return 3
    return 0


def stations(y0, y1, step):
    return list(np.linspace(y0, y1, max(2, int(abs(y1 - y0) / step) + 1)))


st = (stations(YF, YF - 0.14, 0.014) + stations(YF - 0.14, 1.97, 0.05 / Q) + stations(1.97, 1.50, 0.02) + stations(1.50, -2.40, 0.10 / Q)
      + stations(-2.40, YR, 0.014) + list(WIN_CAB) + list(WIN_REAR) + list(WS) + [S['FA'] + 0.5, S['FA'] - 0.5, S['RA'] + 0.5, S['RA'] - 0.5])
V, F, mi = BB.build(st, cell)
root = empty(S['name'], None); body = empty('body', root)
shell = obj('body_shell', V, F, ['paint_body', 'tmp_ws', 'tmp_side', 'tmp_priv'], mi=mi, parent=body, sharp=35)
HT = Hits(V, F)
arch_cut(shell, [(S['FA'], S['WR']), (S['RA'], S['WR'])], 0.47, 0.60, 1.10)
open_tagged(shell, ['tmp_ws', 'tmp_side'], inset=0.010, gasket_r=0.016, parent=body)
open_tagged(shell, ['tmp_priv'], inset=-0.004, gasket_r=0.016, glass_mats={'tmp_priv': 'glass_privacy'}, parent=body)
cab_interior(KEYS, 2.08, 0.58, WS, WIN_CAB, body, seat_z=0.82, dash_z=1.16, steer_z=1.24)

# ------------------------------------------------------------------ front: headlamps, nose, mouth, tongue
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector',
           'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail', 'lamp_reverse_reflector': 'lamp_reflector',
           'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse'}
LKH = {'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
       'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'}
FR = {}
HL = []
for s in (1, -1):
    p, nn = HT.on((s * 0.60, 4.0, 0.80), (0, -1, 0)); HL.append(p)
    add_kit(FR, LK.round_lamp(0.095, depth=0.09, rim=0.013, q=Q), p + nn * 0.03, nn, rename=LKH)
    a2 = np.linspace(0, 2 * np.pi, 33 if Q >= 0.8 else 21)[:-1]; rings = []
    for rr, dy in ((0.104, -0.01), (0.130, -0.01), (0.130, 0.035), (0.120, 0.045), (0.108, 0.040)):
        rings.append(np.array([(s * 0.60 + rr * math.cos(t), p[1] + dy, 0.80 + rr * math.sin(t)) for t in a2]))
    FR.setdefault('lamp_head_bezel', []).append(loft(rings))
LK.materials(master=False)
for s in (1, -1):
    p, nn = HT.on((s * 0.72, -4.0, 0.82), (0, 1, 0))
    add_kit(FR, LK.tail_lamp(0.24, 0.32, r=0.025, cells=2, rev_h=0.08, stand=0.03, q=Q), p, nn)
for k, vfs in FR.items(): add(k, merge(*vfs), KIT_MAT[k], body)

pn, nn = HT.on((0.0, 4.0, 1.02), (0, -1, 0))
seg = 40 if Q >= 0.8 else 24
nose = []
for i, t in enumerate(np.linspace(-1, 1, 15)):                   # the dog nose: a wide rounded wedge, flatter on top, nostrils below
    zz = 0.17 * t
    k = math.sqrt(max(0.0, 1 - t * t)) ** 0.75
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rx = 0.27 * k; ry = 0.17 * k * (1.0 if t < 0.3 else 0.9)
    nose.append(np.c_[rx * np.cos(a), pn[1] - 0.02 + ry * (1 + np.sin(a)) * 0.9, np.full(seg, pn[2] + zz) - 0.03 * np.cos(a) ** 2 * (t > 0)])
Vn, Fn = loft(nose, cap0=True, cap1=True)
add('face_nose', (Vn, Fn), 'paint_livery_nose', body)
NS = []
for s in (1, -1):
    V_, F_ = lathe([(0.0, -0.03), (0.045, -0.03), (0.050, 0.0), (0.040, 0.012), (0.0, 0.014)], 16, 'y')
    V_ = np.asarray(V_) * [1.0, 1.0, 0.6]
    NS.append((V_ + [s * 0.10, pn[1] + 0.27, pn[2] - 0.07], F_))
add('face_nostrils', merge(*NS), 'mech_nostril', body)
pm, nm_ = HT.on((0.0, 4.0, 0.56), (0, -1, 0))
mouth = rbox(pm + [0, 0.004, 0], (0.60, 0.02, 0.07), 0.03, 4)
add('face_mouth', mouth, 'mech_mouth', body)
tg = []
path = [(pm[1] - 0.02, 0.56), (pm[1] + 0.10, 0.54), (pm[1] + 0.20, 0.47), (pm[1] + 0.24, 0.36), (pm[1] + 0.25, 0.26), (pm[1] + 0.22, 0.18)]
path.append((pm[1] + 0.19, 0.15))
ws_ = [0.24, 0.27, 0.29, 0.29, 0.27, 0.20, 0.08]
for (yy, zz), wv in zip(path, ws_):
    sec = LK.rrect(wv, 0.06, 0.028, 5)
    tg.append(np.c_[sec[:, 0], np.full(len(sec), yy) + sec[:, 1] * 0.25, zz + sec[:, 1]])
Vt, Ft = loft(tg, cap0=True, cap1=True)
add('face_tongue', (Vt, Ft), 'paint_livery_tongue', body)
add('face_tongue_groove', tube([(0, y - 0.0, z + 0.024) for y, z in path[:5]], 0.006, 6), 'mech_mouth', body)

# ------------------------------------------------------------------ ears and tail
EAR = []
# v4 (2026-11-29, game reference sheet 10_mutt_cutts): long floppy ears hang flat down each side just behind the cab door,
# from the roof edge to below the belt line (v3 hung short ears beside the windshield pillar)
EY = 0.42
for s in (1, -1):
    rings = []
    # v4.1 (release review: flat plaques): twice as thick and rounded, set closer in so the outer face stays where it was
    for z, wv, off in ((2.06, 0.20, -0.03), (1.98, 0.38, 0.01), (1.80, 0.54, 0.055), (1.50, 0.62, 0.065), (1.20, 0.64, 0.065),
                       (0.98, 0.56, 0.06), (0.84, 0.40, 0.055), (0.76, 0.18, 0.05)):
        p_, n_ = BB.side(EY, min(z, 1.96), 1, off=off)
        x = p_[0] + (0.04 * (z - 1.96) / 0.10 if z > 1.96 else 0.0)
        sec = LK.rrect(wv, 0.14 if z < 2.0 else 0.07, 0.06 if z < 2.0 else 0.03, 4)
        rings.append(np.c_[(np.full(len(sec), x) + sec[:, 1] * 0.8) * s, EY + sec[:, 0] - 0.04 * (1.96 - min(z, 1.96)), np.full(len(sec), z)])
    EAR.append(loft(rings, cap0=True, cap1=True))
add('face_ears', merge(*EAR), 'paint_livery_fur_mid', body)
# release review 2026-11-29: the v3 tail rooted on the rear window glass; now it grows from the rear roof edge above the window
tail_path = np.array([(0, YR + 0.07, 1.98), (0, YR - 0.07, 2.07), (0, YR - 0.17, 2.21), (0.02, YR - 0.21, 2.36), (0.05, YR - 0.17, 2.46)])
add('face_tail', tube(tail_path, [0.13, 0.13, 0.12, 0.10, 0.05], 10), 'paint_livery_fur_mid', body)   # v4: fuller tail (sheet)

# ------------------------------------------------------------------ bumpers, plate, mirrors, wipers, under body
for nm, y, rear in (('bumper_front', YF + 0.02, False), ('bumper_rear', YR - 0.02, True)):
    Vb, Fb = LK.channel_bumper(1.0, 0.14, wrap=0.16, wrap_r=0.06, depth=0.08, q=Q)['bumper_front'][0]
    Vb = np.asarray(Vb) + [0, 0.065, 0.42]
    if rear: Vb = Vb * [1, -1, 1]; Fb = [tuple(reversed(f)) for f in Fb]
    add(nm, (Vb + [0, y, 0], Fb), 'chrome_bright', body, sharp=35)
p, nn = HT.on((0.0, -4.0, 0.60), (0, 1, 0))
add('mech_plate_pocket', LK.place(rbox((0, 0.004, 0), (0.56, 0.012, 0.18), 0.015, 3), p, nn), 'mech_plate_pocket', body)
add('plate', LK.place(rbox((0, 0.012, 0), (0.50, 0.006, 0.13), 0.01, 3), p, nn), 'plate_number', body)
p, nn = HT.on((0.0, -4.0, 1.56), (0, 1, 0))
add('glass_rear', LK.place(rbox((0, 0.004, 0), (1.10, 0.008, 0.38), 0.05, 3), p, nn), 'glass_privacy', body)
loop = LK.rrect(1.12, 0.40, 0.06, 6); loop = np.vstack([loop, loop[:1]])
add('trim_gasket_rear', LK.place(G.tube(np.c_[loop[:, 0], np.full(len(loop), 0.006), loop[:, 1]], 0.015, 6, cap=False), p, nn), 'rubber_gasket_black', body)
for s in (1, -1):
    p, nn = BB.side(1.66, 1.46, s)
    arm = tube([p, p + [s * 0.07, 0.02, 0.02], p + [s * 0.12, 0.03, 0.10]], 0.012, 8)
    add('mirror_' + ('r' if s > 0 else 'l'), merge(arm, rbox(p + [s * 0.13, 0.03, 0.20], (0.04, 0.12, 0.20), 0.015, 3)), 'chrome', body)
    mg = rbox(p + [s * 0.13, 0.0, 0.20], (0.034, 0.012, 0.18), 0.008, 2)
    add('mirror_' + ('r' if s > 0 else 'l') + '_glass', (np.asarray(mg[0]) + [0, -0.033, 0], mg[1]), 'mirror_glass', body)
DH = []
for s in (1, -1):
    for hy, hz in [(0.86, 1.22), (0.00, 1.16)][:2 if s > 0 else 1]:
        p, nn = BB.side(hy, hz, s)
        DH.append(LK.place(rbox((0, 0.012, 0), (0.13, 0.024, 0.028), 0.01, 3), p, nn))       # pull handle
        DH.append(LK.place(rbox((0, 0.003, 0), (0.18, 0.006, 0.06), 0.014, 3), p, nn))       # escutcheon plate the carpet is trimmed round
add('door_handles', merge(*DH), 'chrome', body)
WP = []
for s in (1, -1):
    p0, n0 = HT.on((s * 0.10, 4.0, 1.40), (0, -1, 0)); p1, n1 = HT.on((s * 0.70, 4.0, 1.42), (0, -1, 0))
    WP.append(tube([p0 + n0 * 0.014, p1 + n1 * 0.014], 0.008, 6))
add('trim_wipers', merge(*WP), 'satin_black', body)
UB = [sbox((s * 0.50, -0.05, 0.30), (0.08, 4.4, 0.10)) for s in (1, -1)] + [sbox((0, -0.05, 0.37), (1.0, 4.6, 0.02))]
add('underbody', merge(*UB), 'chassis_mech', body)

# ------------------------------------------------------------------ the coat
DMIN = 0.0635 / math.sqrt(max(Q, 0.5))   # v3.1: denser coat (release review: bare paint between the locks)
FUR = {0: [], 1: [], 2: []}
_lock = lock


def lock(p, n, d, L, w, rng):
    # v3.2 (release review 3: locks read as sharp shards with bare paint between): broader, flatter locks, shaded smooth
    n = np.asarray(n, float); n = n / np.linalg.norm(n)
    return _lock(np.asarray(p, float) - n * 0.18 * w, n, d, L, w * 1.35, rng)   # sunk so the broader lock stands no further off


def tone():
    r = RNG.random(); return 0 if r < 0.58 else (1 if r < 0.80 else 2)


HANDLES = {1: [(0.86, 1.22), (0.00, 1.16)], -1: [(0.86, 1.22)]}      # door handles: cab door each side, cargo door curb side


def clear_side(y, z, L, s=1):
    """the lock (root at y, z, hanging L) must stay off the glass, the ears' roots, the wheel arches and the door handles"""
    lo = z - L - 0.03
    for hy, hz in HANDLES[s]:
        if abs(y - hy) < 0.15 and lo < hz + 0.07 and z > hz - 0.09: return False
    for (a, b) in (WIN_CAB, WIN_REAR):
        if a - 0.06 < y < b + 0.06 and lo < 1.84 and z > 1.36: return False
    if y > 1.93 and z > 1.20: return False                                       # v4.1: only the windshield corner itself (the pillar gets fur)
    if abs(y - (EY - 0.04)) < 0.36 and z > 0.72: return False                    # under the ear
    for ya in (S['FA'], S['RA']):
        dy = abs(y - ya); r = 0.47 + 0.04   # v4.1: closer to the arch lips (release review: bald arches)
        if dy < r and lo < S['WR'] + 0.02 + math.sqrt(max(r * r - dy * dy, 0)): return False
    return lo > 0.36


for s in (1, -1):
    pts = poisson(-2.44, 2.20, 0.58, 2.0, DMIN, RNG, tries=int(16000 * max(Q, 0.5)), kv=1.25)
    for (y, z) in pts:
        L = 0.18 + 0.16 * RNG.random() ** 1.5
        g = BB.par(y)
        if z > g['zt'] - g['rt'] - 0.02: continue
        while L > 0.07 and not clear_side(y, z, L, s): L *= 0.75     # v3.2: shorter locks by the arches and sills, not none
        if not clear_side(y, z, L, s): continue
        p, nn = BB.side(y, z, s)
        FUR[tone()].append(lock(p, nn, (RNG.uniform(-0.15, 0.15), RNG.uniform(-0.25, 0.1), -1.0), L, 0.07 + 0.035 * RNG.random(), RNG))
# roof: locks lying back, a fringe falling over the windshield top
for (x, y) in poisson(-0.86, 0.86, -2.42, 1.50, DMIN * 1.05, RNG, tries=int(12000 * max(Q, 0.5))):
    g = BB.par(y); z = g['zt']
    if abs(x) > g['w'] - g['tum'] - g['rt'] * 0.5: continue
    L = 0.18 + 0.12 * RNG.random()
    FUR[tone()].append(lock((x, y, z), (0, 0, 1), (RNG.uniform(-0.3, 0.3), -1.0, -0.15), L, 0.08 + 0.035 * RNG.random(), RNG))
for x in np.linspace(-0.82, 0.82, 13):
    x += RNG.uniform(-0.03, 0.03); g = BB.par(1.47)
    FUR[tone()].append(lock((x, 1.47, g['zt'] - 0.01), (0, 0.6, 0.8), (0, 0.55, -1.0), 0.16 + 0.06 * RNG.random(), 0.11, RNG))
# roof edge: locks rooted on the turn-over, hanging down the sides so the coat runs unbroken from roof to sides
for s in (1, -1):
    for y in np.arange(-2.42, 1.95, DMIN * 0.9):   # v4.1: on along the windshield pillars (release review: bald A-pillars)
        y += RNG.uniform(-0.02, 0.02); g = BB.par(y)
        p = np.array([s * (g['w'] - g['tum'] - g['rt'] * 0.3), y, g['zt'] - g['rt'] * 0.3]); nn = np.array([s * 0.7, 0, 0.7])
        FUR[tone()].append(lock(p, nn, (s * 0.25, RNG.uniform(-0.2, 0.1), -1.0), 0.13 + 0.06 * RNG.random(), 0.11, RNG))


def ok_front(x, z):
    if z > 1.34: return False
    for hx in (0.60, -0.60):
        if math.hypot(x - hx, z - 0.80) < 0.20: return False
    if abs(x) < 0.36 and 0.78 < z < 1.24: return False                          # nose
    if abs(x) < 0.38 and z < 0.66: return False                                 # mouth and tongue
    return z > 0.56


for (x, z) in poisson(-0.95, 0.95, 0.56, 1.34, DMIN * 0.9, RNG, tries=int(8000 * max(Q, 0.5)), ok=ok_front, kv=1.25):
    for L in (0.12 + 0.10 * RNG.random(), 0.09, 0.06):
        if ok_front(x, z - L) or z - L < 0.56 and abs(x) > 0.38: break
    else: continue
    p, nn = HT.on((x, 4.0, z), (0, -1, 0))
    if nn[1] < 0.15 or p[1] > YF + 0.2: continue
    FUR[tone()].append(lock(p, nn, (0, 0.1, -1.0), L, 0.07 + 0.03 * RNG.random(), RNG))
# the short hood / cowl between the nose and the windshield: locks lying forward and down over the nose
for (x, y) in poisson(-0.90, 0.90, 1.99, 2.42, DMIN, RNG, tries=int(3000 * max(Q, 0.5))):
    p, nn = HT.on((x, y, 4.0), (0, 0, -1))
    if p[2] > 3.0 or nn[2] < 0.3: continue
    FUR[tone()].append(lock(p, nn, (0, 1.0, -0.6), 0.14 + 0.08 * RNG.random(), 0.08 + 0.03 * RNG.random(), RNG))


def ok_rear(x, z):
    if abs(x) < 0.70 and 1.28 < z < 1.84: return False                          # rear window
    if 0.50 < abs(x) < 0.94 and 0.58 < z < 1.06: return False                   # tail lamps
    if abs(x) < 0.36 and 0.44 < z < 0.76: return False                          # plate
    if abs(x) < 0.16 and z > 1.88: return False                                 # tail root
    return z > 0.56


for (x, z) in poisson(-0.92, 0.92, 0.56, 2.0, DMIN, RNG, tries=int(8000 * max(Q, 0.5)), ok=ok_rear, kv=1.25):
    L = 0.12 + 0.10 * RNG.random()
    if not ok_rear(x, z - L): continue
    p, nn = HT.on((x, -4.0, z), (0, 1, 0))
    if nn[1] > -0.3 or p[1] < YR - 0.2: continue
    FUR[tone()].append(lock(p, nn, (0, -0.1, -1.0), L, 0.09 + 0.03 * RNG.random(), RNG))
# tufts on the ears and the tail
for s in (1, -1):
    for k in range(int(70 * max(Q, 0.5))):
        # v4: tufts rooted on the outer face of the long side ear (outer face = ear centre line + half its thickness)
        z = 0.86 + 1.06 * RNG.random()
        off = 0.03 + 0.065 * min(1.0, (1.96 - z) / 0.16)
        p_, n_ = BB.side(EY, z, 1, off=off)
        w = 0.56 if 0.95 < z < 1.85 else 0.32
        y = EY - 0.04 * (1.96 - z) + RNG.uniform(-0.4, 0.4) * w
        FUR[1].append(lock((s * (p_[0] + 0.028), y, z), (s, 0, 0), (0, RNG.uniform(-0.15, 0.15), -1), 0.12 + 0.07 * RNG.random(), 0.08, RNG))
# v4.1: shaggy rim round each ear (release review: smooth bald ear edges), tufts lying in the ear's plane
ERING = [(1.98, 0.38, 0.01), (1.80, 0.54, 0.055), (1.50, 0.62, 0.065), (1.20, 0.64, 0.065), (0.98, 0.56, 0.06), (0.84, 0.40, 0.055)]
for s in (1, -1):
    for z in np.arange(0.80, 1.98, 0.05):
        wv = float(np.interp(z, [r[0] for r in ERING[::-1]], [r[1] for r in ERING[::-1]])); off = float(np.interp(z, [r[0] for r in ERING[::-1]], [r[2] for r in ERING[::-1]]))
        p_, n_ = BB.side(EY, z, 1, off=off)
        for e in (1, -1):
            y = EY - 0.04 * (1.96 - z) + e * (wv / 2 - 0.03)
            FUR[2].append(lock((s * p_[0], y, z + RNG.uniform(-0.02, 0.02)), (0, e, 0), (0, e * 0.35, -1.0), 0.10 + 0.05 * RNG.random(), 0.075, RNG))
    for k in range(9):                                                    # ragged bottom edge
        y = EY - 0.04 * (1.96 - 0.80) + (k / 8 - 0.5) * 0.36; p_, n_ = BB.side(EY, 0.80, 1, off=0.055)
        FUR[2].append(lock((s * p_[0], y, 0.82), (0, 0, -1), (0, RNG.uniform(-0.2, 0.2), -1.0), 0.08 + 0.05 * RNG.random(), 0.075, RNG))
# v4.1: windshield surround: locks on the pillar tops beside the glass (release review: bald windshield frame)
for s in (1, -1):
    for y in np.arange(1.50, 1.96, DMIN * 0.8):
        g = BB.par(y)
        for k in range(2):
            x = s * (g['w'] - g['tum'] - g['rt'] - 0.01 - 0.035 * k)
            p, nn = HT.on((x, y, 4.0), (0, 0, -1))
            if p[2] > 3.0 or nn[2] < 0.2: continue
            FUR[tone()].append(lock(p, nn, (s * 0.35, 0.3, -1.0), 0.11 + 0.05 * RNG.random(), 0.075, RNG))
for k in range(int(48 * max(Q, 0.5))):
    t = RNG.random() * 0.95; i = t * (len(tail_path) - 1); i0 = int(i); f = i - i0
    c = tail_path[i0] * (1 - f) + tail_path[min(i0 + 1, len(tail_path) - 1)] * f
    tdir = tail_path[min(i0 + 1, len(tail_path) - 1)] - tail_path[i0]; tdir = tdir / np.linalg.norm(tdir)
    a = RNG.random() * 2 * math.pi; n_ = np.array([math.cos(a), math.sin(a), 0.3 * math.cos(2 * a)])
    n_ = n_ - tdir * (n_ @ tdir); n_ = n_ / np.linalg.norm(n_)          # v4: square to the tail, so the tuft roots on its surface
    FUR[2].append(lock(c + n_ * 0.8 * float(np.interp(i, range(5), [0.13, 0.13, 0.12, 0.10, 0.05])), n_, (0, -0.3, -1.0), 0.10 + 0.05 * RNG.random(), 0.07, RNG))
for k, mname in ((0, 'paint_body'), (1, 'paint_livery_fur_dark'), (2, 'paint_livery_fur_mid')):
    if FUR[k]:
        o = recalc(add('fur_' + ('coat', 'dark', 'mid')[k], merge(*FUR[k]), mname, body, sharp=None))
NLOCK = sum(len(v) for v in FUR.values())

# ------------------------------------------------------------------ wheels
for nm, y, side in (('wheel_front_l', S['FA'], -1), ('wheel_front_r', S['FA'], 1), ('wheel_rear_l', S['RA'], -1), ('wheel_rear_r', S['RA'], 1)):
    Vw, Fw, mw = wheel(S['WR'], S['TW'], S['RIM'], side, seg=int(44 * max(Q, 0.6)) // 2 * 2, cap='chrome', whitewall=False)
    w = obj(nm, Vw, Fw, ['rubber_tyre', 'rubber_tyre', 'chrome', 'chrome', 'wheel_well_satin'], mi=mw, parent=root)
    xm = (np.asarray(Vw)[:, 0].min() + np.asarray(Vw)[:, 0].max()) / 2
    w.location = (side * S['WX'] - xm, y, S['WR'])

finish(OUT, {'vehicle': S['name'], 'locks': NLOCK}, AO,
       fixed={'bumper_': 0.95, 'glass': 0.98, 'trim_': 0.92, 'lamp_': 1.0, 'plate': 1.0, 'mech_plate': 0.8, 'mirror_': 1.0, 'face_nose': 1.0,
              'face_nostrils': 0.9, 'face_mouth': 0.9, 'face_tongue': 1.0,
              'door_': 1.0, 'fur_dark': 0.86, 'fur_mid': 0.86, 'face_ears': 0.86, 'face_tail': 0.86},
       blueprint='shaggy_dog_g1')
