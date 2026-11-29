# Chevrolet Corvette C8 Stingray 3LT coupe (2022) clean parts from Edgar's photos: refs/c8/front.jpg (668x455), rear.jpg (768x456).
# usage: python3 stage3_c8.py in.glb out.glb
import sys, os, math, bpy, bmesh, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3 import Car, Photo, mat
from mathutils import Vector, Matrix
car = Car(sys.argv[1]); W = 1.933
BLACK = mat('trim_black', (0.015, 0.015, 0.015), 0.45); MESH = mat('mech_mesh', (0.012, 0.012, 0.012), 0.85)
GLOSS = mat('trim_gloss_black', (0.01, 0.01, 0.01), 0.15)
HOUSE = mat('lamp_housing_black', (0.01, 0.01, 0.01), 0.85); COVER = mat('glass_lamp_cover', (0.01, 0.01, 0.012), 0.55, alpha=0.12)
CHROME = mat('chrome', (0.8, 0.8, 0.8), 0.12, 1.0); LED = mat('light_drl', (0.75, 0.75, 0.75), 0.2, emit=(0.2, 0.2, 0.2))
RED = mat('light_tail', (0.55, 0.02, 0.02), 0.15, emit=(0.4, 0.0, 0.0))
print('nose', round(car.YN, 3), 'tail', round(car.YT, 3))
# ---------------- front
kf = min(1.05, (car.half_w(car.YN - 0.5, 0.45) or W / 2) / (W / 2)); F = Photo(62, 628, 395, W, kf); print('front x factor', round(kf, 3))
LAMP = [(85, 175), (205, 243), (185, 250), (95, 228)]
INTAKE = [(75, 275), (185, 290), (190, 355), (75, 350)]
CENTRE = [(190, 288), (500, 288), (470, 360), (220, 360)]
bm_cov = bmesh.new()
for mir in (False, True): car.conform(bm_cov, 1, F.poly(LAMP, mir), 0.002)
for mir in (False, True):
    print('recess lamp', car.recess(1, F.poly(LAMP, mir), 0.03)); print('recess intake', car.recess(1, F.poly(INTAKE, mir), 0.05))
print('recess centre', car.recess(1, F.poly(CENTRE), 0.05)); car.rebuild()
bm_h = bmesh.new(); bm_led = bmesh.new(); bm_m = bmesh.new()
for mir in (False, True):
    car.conform(bm_h, 1, F.poly(LAMP, mir), 0.001)
    car.conform(bm_led, 1, F.poly([(85, 175), (205, 241), (203, 246), (86, 181)], mir), 0.004, 4)
    car.conform(bm_m, 1, F.poly(INTAKE, mir), 0.003, 6)
car.conform(bm_m, 1, F.poly(CENTRE), 0.003, 12)
car.add('lamp_front_housing', bm_h, HOUSE); car.add('lamp_drl', bm_led, LED); car.add('lamp_front_cover', bm_cov, COVER)
car.add('grille_front_lower', bm_m, MESH)
# ---------------- rear
kr = min(1.05, (car.half_w(car.YT + 0.3, 0.55) or W / 2) / (W / 2)); R = Photo(25, 745, 412, W, kr); print('rear x factor', round(kr, 3))
TL = [(35, 100), (225, 108), (230, 158), (38, 148)]
VENT = [(40, 170), (125, 180), (125, 230), (40, 232)]
FASCIA = [(30, 250), (740, 250), (735, 372), (35, 372)]
for mir in (False, True):
    print('recess tail lamp', car.recess(-1, R.poly(TL, mir), 0.02)); print('recess vent', car.recess(-1, R.poly(VENT, mir), 0.03))
# the base build has lumpy exhaust blobs and soft red patches at the tail: flatten the lower fascia to one plane, repaint stray red
fp = R.poly(FASCIA); xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
# the real lower fascia sits nearly flush with the body above it; the base build had it set ~0.24 m in, so pull its rear skin out to one plane
up = [car.face_y(-1, x, z) for x in np.linspace(-0.5, 0.5, 15) for z in np.linspace(0.46, 0.60, 5)]
yF = float(np.percentile([h for h in up if h is not None], 50)) + 0.03; n = 0
for o in car.body:
    mw = o.matrix_world; inv = mw.inverted()
    for v in o.data.vertices:
        w = mw @ v.co
        if min(xs) < w.x < max(xs) and min(zs) - 0.03 < w.z < max(zs) and w.y < -1.5:
            fy = car.face_y(-1, w.x, w.z)
            if w.y < yF or (fy is not None and abs(w.y - fy) < 0.05): w.y = yF; v.co = inv @ w; n += 1
print('fascia flattened to y', round(yF, 3), n)
pm = bpy.data.materials['paint_body']; lt = bpy.data.objects.get('lamp_tail')
if lt:
    lt.data.materials.append(pm); k = len(lt.data.materials) - 1
    for p in lt.data.polygons: p.material_index = k     # stage2's red patches: my lamp blades below replace them
tb = bpy.data.objects.get('trim_black')   # dark texture speckle on the painted tail above the fascia becomes paint
if tb:
    if 'paint_body' not in [m.name for m in tb.data.materials]: tb.data.materials.append(pm)
    k = [m.name for m in tb.data.materials].index('paint_body'); mw = tb.matrix_world; tl = [R.poly(TL), R.poly(TL, True), R.poly(VENT), R.poly(VENT, True)]
    def inq(px, pz, poly):
        c = False
        for i in range(len(poly)):
            (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % len(poly)]
            if (z1 > pz) != (z2 > pz) and px < x1 + (pz - z1) * (x2 - x1) / (z2 - z1): c = not c
        return c
    for p in tb.data.polygons:
        c = mw @ p.center
        if c.y < -1.85 and 0.44 < c.z < 0.95 and not any(inq(c.x, c.z, q) for q in tl): p.material_index = k
car.rebuild()
print('recess fascia', car.recess(-1, R.poly(FASCIA), 0.015)); car.rebuild()
bm_h = bmesh.new(); bm_r = bmesh.new(); bm_v = bmesh.new(); bm_f = bmesh.new()
for mir in (False, True):
    car.conform(bm_h, -1, R.poly(TL, mir), 0.002)
    car.conform(bm_r, -1, R.poly([(40, 104), (135, 110), (135, 118), (42, 114)], mir), 0.006, 3)   # upper red light blade
    car.conform(bm_r, -1, R.poly([(40, 125), (225, 140), (225, 152), (45, 140)], mir), 0.006, 4)   # lower red light blade
    car.conform(bm_r, -1, R.poly([(130, 110), (150, 112), (150, 140), (130, 132)], mir), 0.006, 2)  # the vertical link of the C
    car.conform(bm_v, -1, R.poly(VENT, mir), 0.003, 5)
car.conform(bm_f, -1, R.poly(FASCIA), 0.003, 16, flat_y=yF + 0.015)
car.add('lamp_tail_housing', bm_h, HOUSE); car.add('lamp_tail', bm_r, RED); car.add('vent_rear_corner', bm_v, MESH)
car.add('fascia_rear_lower', bm_f, GLOSS)
bm = bmesh.new(); car.conform(bm, -1, R.poly([(160, 292), (610, 292), (600, 345), (170, 345)]), 0.008, 12, flat_y=yF + 0.015); car.add('grille_rear_lower', bm, MESH)
# quad exhaust: two rounded-rectangle tips at each outer corner (photo centres 70/115 px and 655/700 px, y 322; ~40x30 px each)
bm_t = bmesh.new(); bm_i = bmesh.new()
for px in (70, 115, 655, 700):
    x, z = R.X(px), R.Z(322); y = yF
    for bmx, r, d, dy in ((bm_t, 1.0, 0.12, -0.03), (bm_i, 0.85, 0.0, 0.02)):
        res = bmesh.ops.create_cone(bmx, cap_ends=(d == 0), segments=32, radius1=1, radius2=1, depth=d or 0.001)
        for v in res['verts']:
            a = math.atan2(v.co.y, v.co.x); c, s = math.cos(a), math.sin(a)
            sq = lambda t: math.copysign(abs(t) ** 0.6, t)   # squircle: rounded rectangle tip
            v.co = Vector((x + sq(c) * 0.052 * r, y + dy + v.co.z, z + sq(s) * 0.038 * r))
car.add('exhaust_tips', bm_t, CHROME); car.add('exhaust_inner', bm_i, BLACK)
car.export(sys.argv[2])
