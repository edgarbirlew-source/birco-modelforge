# Hot Dog Car v3 (2026-11-28): door handles as their own part, chrome side mirrors on arms at the windshield corners (the real
# 27 ft Wienermobile carries big ones), deeper turn lamps, sausage and ties shaded evenly. References: recon/novelty/SPECS.md.
# v2 notes: Hot Dog Car v2 (library ccc_hot_dog, game slot 64_hot_dog_car): the game's giant-sausage car rebuilt the ModelForge way.
# Identity kept from the game file (car-game assets/vehicles/hot_dog.glb, catalog build 2026-11-12 / 2026-11-22): a plump glazed
# sausage that bows up at the tail and dips at the nose, riding in a golden bun body with rolled lips and a toasted lower crust,
# cabin built into the sausage (wrap-round windshield, two side windows a side, a door across the seam), mustard squiggle on top,
# chrome wrap-round bumpers with rubber inserts, round headlamps in the bun's nose, stacked tail lamps, dish wheels in bun arches.
# Same size and stance: 6.45 m long, wheel centres +-0.90 / y 2.25 and -2.15 / z 0.42, tyre r 0.42. The game's 4.5 % width
# narrowing is built in (X = 0.955). No lettering, logos or badges (the game notes this look as REVIEW / not cleared).
# New over the game file: you can see into the cabin (seats, dash, wheel behind real glass), lamps built like real lamps, a crisp
# chrome waist crease on the bun, tied sausage ends.
# usage: python3 hot_dog_g1.py out.glb [--q=1] [--noao]
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nvkit import *

OUT, Q, AO, ARGS = args()
G.reset(); SC = G.SC
XS = 0.93                     # v3 game fit: 2.24 m over the waist trim (game catalog 2.23 m; 0.955 gave 2.30 m, 12 % over the 2.25 m collision width at L 7.1)
S = dict(name='hot_dog', FA=2.25, RA=-2.15, WX=0.90, WR=0.42, TW=0.26, RIM=0.25, waist=0.74)
mat('paint_body', (242, 190, 28), 0.15, 0.40, coat=0.5)              # v4 (sheet 09_wienermobile): yellow bun: paint shop / Workbench picker recolour this
mat('paint_livery_toast', (110, 52, 16), 0.0, 0.55)
mat('paint_livery_sausage', (226, 92, 22), 0.25, 0.22, coat=1.0)   # v4: orange sausage (sheet)
mat('paint_livery_sausage_tie', (150, 40, 14), 0.1, 0.4)
mat('paint_livery_mustard', (242, 184, 5), 0.05, 0.25, coat=0.6)
mat('wheel_well_satin', (42, 42, 43), 0.0, 0.75)
mat('tmp_ws', (0, 0, 0)); mat('tmp_side', (0, 0, 0))
mat('glass', (60, 70, 76), 0.0, 0.05)
mat('rubber_gasket_black', (40, 40, 42), 0.0, 0.5)
mat('chrome', (235, 237, 240), 1.0, 0.1)
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('rubber_trim_black', (40, 40, 42), 0.0, 0.55)
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('rim_painted', (226, 224, 216), 0.2, 0.35)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_reverse', (225, 228, 232), 0.0, 0.1)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('mech_plate_pocket', (42, 42, 44), 0.0, 0.7)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('interior_trim', (70, 30, 20), 0.0, 0.6)
mat('interior_seat', (232, 200, 120), 0.0, 0.55)                     # mustard-cream vinyl
mat('interior_dash', (44, 44, 46), 0.1, 0.5)
mat('interior_wheel', (30, 30, 32), 0.1, 0.4)
G.MATS['glass'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.5
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
LK.materials(master=False)


# ------------------------------------------------------------------ bun (BoxBody with soft bun corners and a crisp waist)
def bun_e(y): return math.sqrt(max(0.0, 1 - (y / 3.12) ** 2))


ys = np.linspace(3.0, -3.0, 61)
KEYS = dict(w=[(y, XS * (0.45 + 0.70 * bun_e(y) ** 0.55)) for y in ys],
            zb=[(y, 0.36 + 0.30 * (1 - bun_e(y)) ** 1.5) for y in ys],
            zt=[(y, 0.85 + 0.55 * bun_e(y) ** 0.6) for y in ys],
            zbelt=[(y, S['waist']) for y in ys],
            tum=[(y, 0.07 * bun_e(y)) for y in ys],
            rt=[(y, min(0.30, 0.10 + 0.20 * bun_e(y))) for y in ys],
            rb=[(y, 0.10) for y in ys])
nq = lambda k: max(3, int(round(k * min(1.0, 0.55 + 0.45 * Q))))
BB = BoxBody(KEYS, 3.0, -3.0, re_front=0.10, re_rear=0.10, n=(nq(5), nq(5), 9, nq(8), nq(10), nq(6)), crease_out=0.008)


def bcell(y0, y1, ta, tb, va, vb):
    g = BB.par((y0 + y1) / 2); zr = g['zb'] + g['rb']
    ts = [(v[2] - zr) / max(g['zbelt'] - zr, 1e-3) for v in (va, vb)]
    if {ta[0], tb[0]} <= {'bot', 'barc'} or ({ta[0], tb[0]} <= {'barc', 'low'} and max(ts) < 0.40): return 1
    return 0


bst = list(np.linspace(3.0, 2.88, 7)) + list(np.linspace(2.88, -2.88, int(5.76 / (0.06 / Q)))) + list(np.linspace(-2.88, -3.0, 7)) \
      + [S['FA'] + 0.55, S['FA'] - 0.55, S['RA'] + 0.55, S['RA'] - 0.55]
V, F, mi = BB.build(bst, bcell)
root = empty(S['name'], None); body = empty('body', root)
bun = obj('body_bun', V, F, ['paint_body', 'paint_livery_toast'], mi=mi, parent=body, sharp=30)
HT = Hits(V, F)
arch_cut(bun, [(S['FA'], S['WR']), (S['RA'], S['WR'])], 0.53, 0.55, 1.25)
FEAT = [[(s * (BB.par(y)['w'] + 0.008), y, S['waist']) for y in np.linspace(1.6, -1.5, 24)] for s in (1, -1)]

# rolled lips cradling the sausage
LIP = []
for s in (1, -1):
    yy = np.linspace(-2.70, 2.58, 44)
    pts = []; rad = []
    for y in yy:
        g = BB.par(y); pts.append((s * (g['w'] - g['tum'] - g['rt'] * 0.55), y, g['zt'] - 0.03))
        rad.append(0.13 * min(1.0, (y + 2.70) / 0.6, (2.58 - y) / 0.6) ** 0.5 + 0.03)
    LIP.append(tube(pts, rad, int(16 * max(Q, 0.6))))
add('body_bun_lips', merge(*LIP), 'paint_body', body)

# ------------------------------------------------------------------ sausage with the cabin in it
SY0, SY1, SR = -3.22, 3.06, 0.86
def s_z(y): return 1.74 + 0.95 * max(0.0, (-y - 0.4) / 3.2) ** 2.2 - 0.20 * max(0.0, (y - 0.9) / 2.3) ** 2
def s_r(y):
    u = (y - (SY0 + SY1) / 2) / ((SY1 - SY0) / 2); return max(0.03, SR * (1 - min(1.0, abs(u)) ** 3.2) ** 0.42)
def s_pt(y, a, off=0.0):
    z = s_z(y) + math.sin(a) * (s_r(y) + off)
    if y > 1.5: z = max(z, 0.85 + 0.55 * bun_e(y) ** 0.6 - 0.04 + off)   # v4.1: the nose rests flat on the bun deck, no ball below the glass
    return np.array([XS * math.cos(a) * (s_r(y) + off), y, z])


WSY, WSA = (2.12, SY1), (-0.45, math.pi + 0.45)   # v4.1: windshield wraps the whole sausage nose (release review: orange ball below the glass; sheet 09_wienermobile)
SWY, SWA = ((0.55, 1.15), (1.35, 2.05)), ((0.20, 0.78), (math.pi - 0.78, math.pi - 0.20))
na = int(64 * max(Q, 0.6))
angs = sorted(set(np.round(list(np.linspace(-math.pi / 2, 3 * math.pi / 2, na, endpoint=False)) + list(WSA) + [a for p in SWA for a in p], 6)))
angs = np.array(angs)
sy = sorted(set(np.round(list(SY0 + (SY1 - SY0) * (0.5 - 0.5 * np.cos(np.linspace(0, math.pi, int(90 * max(Q, 0.6)))))) + list(WSY)
                         + [y for p in SWY for y in p] + list(np.linspace(WSY[0], WSY[1], 9)), 5)), reverse=True)
rings = [np.array([s_pt(y, a) for a in angs]) for y in sy]
Vs, Fs = loft(rings, cap0=True, cap1=True)
nc = len(angs); msk = []
for f in Fs:
    if len(f) == 3: msk.append(0); continue
    r0 = f[0] // nc; c0, c1 = f[0] % nc, f[1] % nc
    yl, yh = sorted((sy[r0], sy[r0 + 1])); al, ah = sorted((angs[c0], angs[c1]))
    if ah - al > math.pi: msk.append(0); continue
    m = 0
    if WSY[0] - 1e-6 <= yl and yh <= WSY[1] + 1e-6 and WSA[0] - 1e-6 <= al and ah <= WSA[1] + 1e-6: m = 1
    for (ya, yb) in SWY:
        for (aa, ab) in SWA:
            if ya - 1e-6 <= yl and yh <= yb + 1e-6 and aa - 1e-6 <= al and ah <= ab + 1e-6: m = 2
    msk.append(m)
saus = obj('body_sausage', Vs, Fs, ['paint_livery_sausage', 'tmp_ws', 'tmp_side'], mi=msk, parent=body)
open_tagged(saus, ['tmp_ws', 'tmp_side'], inset=0.008, gasket_r=0.016, parent=body)

# cabin liner inside the sausage, seats, dash, wheel
lr = [np.array([s_pt(y, a, -0.035) for a in angs]) for y in sy if 0.40 <= y <= 3.0]
ly = [y for y in sy if 0.40 <= y <= 3.0]
Vl, Fl = loft(lr, cap0=True, cap1=True)
keep = []
for f in Fl:
    if len(f) == 3: keep.append(tuple(reversed(f))); continue
    r0 = f[0] // nc; c0, c1 = f[0] % nc, f[1] % nc
    yl, yh = sorted((ly[r0], ly[r0 + 1])); al, ah = sorted((angs[c0], angs[c1]))
    hole = ah - al < math.pi and ((WSY[0] - 0.03 <= yl and yh <= WSY[1] + 0.03 and WSA[0] - 1e-6 <= al and ah <= WSA[1] + 1e-6) or
                                  any(ya - 1e-6 <= yl and yh <= yb + 1e-6 and aa - 1e-6 <= al and ah <= ab + 1e-6 for ya, yb in SWY for aa, ab in SWA))
    if not hole: keep.append(tuple(reversed(f)))
cab = empty('interior', body)
add('interior_liner', (Vl, keep), 'interior_trim', cab)
fz = s_z(1.3) - 0.55
seat = []
for x, y in ((0.32, 1.45), (-0.32, 1.45), (0.32, 0.70), (-0.32, 0.70)):
    seat.append(rbox((x, y, fz + 0.18), (0.46, 0.46, 0.13), 0.05, 4)); seat.append(rbox((x, y - 0.24, fz + 0.48), (0.46, 0.11, 0.52), 0.05, 4))
add('interior_seats', merge(*seat), 'interior_seat', cab)
add('interior_floor', sbox((0, 1.28, fz + 0.06), (1.2, 2.16, 0.06)), 'interior_dash', cab)   # v4: ends at y 2.36, it poked out of the narrowing sausage nose (release review: dark slab under the nose)
add('interior_dash', merge(rbox((0, 2.30, s_z(2.3) - 0.10), (1.10, 0.30, 0.14), 0.05, 4)), 'interior_dash', cab)
a = np.linspace(0, 2 * np.pi, 25); sc_ = (-0.32, 2.02, s_z(2.0) - 0.06)
add('interior_steering', merge(tube(np.c_[sc_[0] + 0.17 * np.cos(a), sc_[1] + 0.05 * np.sin(a), sc_[2] + 0.17 * np.sin(a)], 0.013, 8, cap=False),
                              tube([sc_, (sc_[0], 2.25, sc_[2] - 0.12)], 0.022, 10)), 'interior_wheel', cab)

# tied ends and the mustard squiggle
TIE = []
for y0, d in ():   # v4.1: no ties (release review: red nub on the tail tip; sheet 09_wienermobile has none)
    c = np.array([0, y0, s_z(y0)])
    V_, F_ = lathe([(0.0, 0.0), (0.035, 0.0), (0.05, 0.02), (0.035, 0.045), (0.045, 0.07), (0.03, 0.09), (0.0, 0.095)], 14, 'y')
    V_ = np.asarray(V_) * [1, d, 1] + c - [0, d * 0.02, 0]
    TIE.append((V_, F_ if d > 0 else [tuple(reversed(f)) for f in F_]))
if TIE: add('body_sausage_ties', merge(*TIE), 'paint_livery_sausage_tie', body)
pts = []
for k in range(int(80 * max(Q, 0.6))):
    t = k / (int(80 * max(Q, 0.6)) - 1); y = 2.0 + (-2.9 - 2.0) * t
    a = math.pi / 2 + 0.38 * math.sin(t * 32 * 1.35 * math.pi / math.pi)
    pts.append(s_pt(y, a, 0.02))
# v4: no mustard squiggle (the game reference sheet 09_wienermobile has a plain sausage)

# door across the seam: shut lines, handle; chrome step
SH = []; CH = []; DH = []
for s in (1, -1):
    for y in (-0.35, 0.35):
        line = [np.array([s * XS * (s_r(y) + 0.003) * math.cos(a), y, s_z(y) + (s_r(y) + 0.003) * math.sin(a)]) for a in np.linspace(0.42, 0.12, 6)]
        p0 = line[-1]; g = BB.par(y)
        for z in np.linspace(p0[2] - 0.05, S['waist'] + 0.04, 8):
            q_, nn = BB.side(y, z, s); line.append(q_ + nn * 0.002)
        SH.append(tube(line, 0.005, 6))
    SH.append(tube([np.array([s * XS * (s_r(y) + 0.003) * math.cos(0.42), y, s_z(y) + (s_r(y) + 0.003) * math.sin(0.42)]) for y in np.linspace(-0.35, 0.35, 8)], 0.005, 6))
    q_, nn = BB.side(0.18, 1.00, s); DH.append(LK.place(rbox((0, 0.012, 0), (0.15, 0.024, 0.03), 0.01, 3), q_, nn))
    DH.append(LK.place(rbox((0, 0.003, 0), (0.20, 0.006, 0.065), 0.015, 3), q_, nn))                  # escutcheon plate
    q_, nn = BB.side(0.0, 0.42, s); CH.append(sbox(q_ + [s * 0.03, 0, -0.01], (0.06, 0.80, 0.03)))
add('shut_lines', merge(*SH), 'satin_black', body)
add('door_handles', merge(*DH), 'chrome', body)
# side mirrors: arm from the bun lip at the windshield's lower corner, tall rectangular head (motorhome style)
for s in (1, -1):
    g = BB.par(2.06); p = np.array([s * (g['w'] - g['tum'] - g['rt'] * 0.55), 2.06, g['zt'] - 0.03 + 0.10])
    arm = tube([p, p + [s * 0.10, 0.02, 0.06], p + [s * 0.20, 0.04, 0.18]], 0.016, 8)
    head = rbox(p + [s * 0.22, 0.04, 0.33], (0.05, 0.14, 0.30), 0.02, 3)
    add('mirror_' + ('r' if s > 0 else 'l'), merge(arm, head), 'chrome', body)
    mg = rbox(p + [s * 0.22, 0.0, 0.33], (0.042, 0.012, 0.27), 0.01, 2)
    add('mirror_' + ('r' if s > 0 else 'l') + '_glass', (np.asarray(mg[0]) + [0, -0.035, 0], mg[1]), 'mirror_glass', body)

# waist: black rub strip with a chrome cap line, rubber arch trims
BK = []
for s in (1, -1):
    for ya, yb in ((2.75, S['FA'] + 0.60), (S['FA'] - 0.60, S['RA'] + 0.60), (S['RA'] - 0.60, -2.75)):
        yy = np.linspace(ya, yb, max(3, int(abs(ya - yb) / 0.08)))
        P0 = [BB.side(y, S['waist'] - 0.035, s) for y in yy]
        BK.append(tube([p + n * 0.012 for p, n in P0], 0.026, 8))
        CH.append(tube([BB.side(y, S['waist'] + 0.004, s)[0] + BB.side(y, S['waist'] + 0.004, s)[1] * 0.006 for y in yy], 0.009, 6))
    for ya in (S['FA'], S['RA']):
        arc = [BB.side(ya + 0.56 * math.cos(t), S['WR'] + 0.02 + 0.56 * math.sin(t), s) for t in np.linspace(0, math.pi, 24)]
        BK.append(tube([p + n * 0.01 for p, n in arc], 0.03, 8))
add('trim_rub_strip', merge(*BK), 'rubber_trim_black', body)
add('trim_chrome', merge(*CH), 'chrome', body)

# ------------------------------------------------------------------ lamps, bumpers, rear
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright', 'lamp_turn_reflector': 'lamp_reflector',
           'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber', 'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector',
           'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail', 'lamp_reverse_reflector': 'lamp_reflector',
           'lamp_reverse_bulb': 'lamp_bulb', 'lamp_reverse': 'lamp_reverse'}
LKH = {'lamp_drive_housing': 'lamp_head_bucket', 'lamp_drive_rim': 'lamp_head_bezel', 'lamp_drive_reflector': 'lamp_head_reflector',
       'lamp_drive_bulb': 'lamp_head_bulb', 'lamp_drive': 'lamp_head'}
FR = {}
for s in (1, -1):
    p, nn = HT.on((s * 0.50, 4.0, 0.84), (0, -1, 0))
    add_kit(FR, LK.round_lamp(0.10, depth=0.09, rim=0.013, q=Q), p + nn * 0.035, nn, rename=LKH)
    a2 = np.linspace(0, 2 * np.pi, 33 if Q >= 0.8 else 21)[:-1]; rr_ = []
    for rr, dy in ((0.11, -0.03), (0.135, -0.03), (0.135, 0.04), (0.125, 0.05), (0.112, 0.045)):
        rr_.append(np.array([p + nn * dy + np.array([s * 0, 0, 0]) + rr * (math.cos(t) * np.array([1, 0, 0]) + math.sin(t) * np.array([0, 0, 1])) for t in a2]))
    FR.setdefault('lamp_head_bezel', []).append(loft(rr_))
    p, nn = HT.on((s * 0.62, 4.0, 0.64), (0, -1, 0)); add_kit(FR, LK.turn_lamp(0.12, 0.05, r=0.012, stand=0.042, q=Q), p, nn)
LK.materials(master=False)
for s in (1, -1):
    p, nn = HT.on((s * 0.52, -4.0, 0.82), (0, 1, 0))
    add_kit(FR, LK.tail_lamp(0.22, 0.34, r=0.025, cells=2, rev_h=0.08, stand=0.03, q=Q), p, nn)
for k, vfs in FR.items(): add(k, merge(*vfs), KIT_MAT[k], body)

for nm, front in (('bumper_front', True), ('bumper_rear', False)):
    sg = 1 if front else -1
    yy = [sg * y for y in np.linspace(2.80, 2.98, 5)]
    path = [((BB.par(y)['w'] + 0.06), y) for y in yy] + [(0.45, sg * 3.10), (0.0, sg * 3.13), (-0.45, sg * 3.10)] + [(-(BB.par(y)['w'] + 0.06), y) for y in reversed(yy)]
    path = chaikin(np.array(path), 2, closed=False)
    add(nm, tube([(x, y, 0.56) for x, y in path], 0.072, 14), 'chrome_bright', body)
    add(nm.replace('bumper', 'bumper_insert'), tube([(x * 1.02, y + sg * 0.03, 0.56) for x, y in path[6:-6]], 0.032, 10), 'rubber_trim_black', body)
p, nn = HT.on((0.0, -4.0, 0.64), (0, 1, 0))
add('mech_plate_pocket', LK.place(rbox((0, 0.004, 0), (0.56, 0.012, 0.18), 0.015, 3), p, nn), 'mech_plate_pocket', body)
add('plate', LK.place(rbox((0, 0.012, 0), (0.50, 0.006, 0.13), 0.01, 3), p, nn), 'plate_number', body)
EX = []
for s in (1, -1): EX.append(tube([(s * 0.30, -2.80, 0.40), (s * 0.30, -3.14, 0.40)], 0.045, 16))
EX.append(sbox((0, -3.10, 0.43), (0.10, 0.28, 0.06))); EX.append(tube([(0, -3.20, 0.46), (0, -3.20, 0.53)], 0.035, 12))
add('exhaust_hitch', merge(*EX), 'chrome', body)
UB = [sbox((s * 0.45, 0.05, 0.36), (0.08, 5.2, 0.10)) for s in (1, -1)] + [sbox((0, 0.05, 0.42), (0.9, 5.6, 0.02))]
add('underbody', merge(*UB), 'chassis_mech', body)

for nm, y, side in (('wheel_front_l', S['FA'], -1), ('wheel_front_r', S['FA'], 1), ('wheel_rear_l', S['RA'], -1), ('wheel_rear_r', S['RA'], 1)):
    Vw, Fw, mw = wheel(S['WR'], S['TW'], S['RIM'], side, seg=int(52 * max(Q, 0.6)) // 2 * 2, cap='dish', whitewall=False)
    w = obj(nm, Vw, Fw, ['rubber_tyre', 'rubber_tyre', 'rim_painted', 'chrome', 'wheel_well_satin'], mi=mw, parent=root)
    xm = (np.asarray(Vw)[:, 0].min() + np.asarray(Vw)[:, 0].max()) / 2
    w.location = (side * S['WX'] - xm, y, S['WR'])

finish(OUT, {'vehicle': S['name']}, AO,
       fixed={'bumper_': 0.95, 'glass': 0.98, 'trim_': 0.92, 'lamp_': 1.0, 'plate': 1.0, 'mech_plate': 0.8, 'shut_lines': 0.8,
              'body_mustard': 1.0, 'exhaust': 0.95, 'door_': 1.0, 'mirror_': 1.0,
              'body_sausage_ties': 0.9, 'body_sausage': 0.92},
       features=FEAT, blueprint='hot_dog_g1')
