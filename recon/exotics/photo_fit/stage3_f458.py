# Ferrari 458 Italia (2011) clean parts from Edgar's photos: refs/f458/front.jpg (767x534) and rear.jpg (784x504), pixel boxes below.
# usage: python3 stage3_f458.py in.glb out.glb
import sys, os, math, bpy, bmesh, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3 import Car, Photo, mat
from mathutils import Vector
car = Car(sys.argv[1]); W = 1.937
BLACK = mat('trim_black', (0.015, 0.015, 0.015), 0.45); MESH = mat('mech_mesh', (0.012, 0.012, 0.012), 0.85)
HOUSE = mat('lamp_housing_black', (0.01, 0.01, 0.01), 0.85); COVER = mat('glass_lamp_cover', (0.01, 0.01, 0.012), 0.55, alpha=0.12)
CHROME = mat('chrome', (0.8, 0.8, 0.8), 0.12, 1.0); PROJ = mat('lamp_head_lens', (0.35, 0.42, 0.6), 0.05, 0.8)
LED = mat('light_drl', (0.75, 0.75, 0.75), 0.2, emit=(0.2, 0.2, 0.2)); RED = mat('light_tail', (0.55, 0.02, 0.02), 0.15, emit=(0.4, 0.0, 0.0))
WHITE = mat('light_reverse', (0.85, 0.85, 0.85), 0.1); FOG = mat('light_fog_rear', (0.5, 0.02, 0.02), 0.2)
import bpy
print('nose', round(car.YN, 3), 'tail', round(car.YT, 3))
# the photo build labelled the bright grille texture as headlamp: grille-height faces of that part become black mesh
lh = bpy.data.objects['lamp_head']; lh.data.materials.append(MESH); k = len(lh.data.materials) - 1; n = 0
for p in lh.data.polygons:
    if (lh.matrix_world @ p.center).z < 0.45: p.material_index = k; n += 1
print('grille faces relabelled', n)
# ---------------- front
kf = min(1.05, (car.half_w(car.YN - 0.5, 0.45) or 0.9685) / 0.9685)
F = Photo(98, 652, 455, W, kf); print('front x factor', round(kf, 3))
LAMP = [(132, 232), (200, 296), (188, 312), (140, 298)]
GRILLE = [(170, 355), (590, 355), (585, 405), (175, 405)]
lamps = [F.poly(LAMP), F.poly(LAMP, True)]
bm_cov = bmesh.new()
for p in lamps: car.conform(bm_cov, 1, p, 0.002)
for p in lamps: print('recess lamp', car.recess(1, p, 0.03))
g = F.poly(GRILLE); print('recess grille', car.recess(1, g, 0.05))
car.rebuild()
bm_h = bmesh.new(); bm_led = bmesh.new(); bm_pr = bmesh.new(); bm_pc = bmesh.new()
for mir in (False, True):
    car.conform(bm_h, 1, F.poly(LAMP, mir), 0.001)
    car.conform(bm_led, 1, F.poly([(132, 232), (200, 294), (197, 300), (130, 239)], mir), 0.004, 4)
    x, z = F.X(178) * (-1 if mir else 1), F.Z(290)
    car.disc(bm_pc, 1, x, z, 0.052, 0.003); car.disc(bm_pr, 1, x, z, 0.038, 0.006)
car.add('lamp_front_housing', bm_h, HOUSE); car.add('lamp_drl', bm_led, LED); car.add('lamp_head_reflector', bm_pc, CHROME)
car.add('lamp_head', bm_pr, PROJ); car.add('lamp_front_cover', bm_cov, COVER)
bm = bmesh.new(); car.conform(bm, 1, g, 0.003, 12); car.add('grille_front_lower', bm, MESH)
bm = bmesh.new()   # the two curved chrome "whisker" blades across the grille
WH = [(180, 376), (220, 384), (260, 390), (295, 390), (325, 378)]
for mir in (False, True):
    for (a, b) in zip(WH[:-1], WH[1:]):
        car.conform(bm, 1, F.poly([a, b, (b[0], b[1] + 5), (a[0], a[1] + 5)], mir), 0.012, 2)
car.add('grille_front_blades', bm, CHROME)
# ---------------- rear
kr = min(1.05, (car.half_w(car.YT + 0.3, 0.58) or 0.9685) / 0.9685)
R = Photo(152, 650, 398, W, kr); print('rear x factor', round(kr, 3))
PANEL = [(215, 185), (305, 192), (300, 216), (225, 222)]
DIFF = [(220, 300), (585, 300), (585, 368), (220, 368)]
for mir in (False, True): print('recess panel', car.recess(-1, R.poly(PANEL, mir), 0.02))
d = R.poly(DIFF); print('recess diffuser', car.recess(-1, d, 0.06))
car.rebuild()
bm = bmesh.new()
for mir in (False, True): car.conform(bm, -1, R.poly(PANEL, mir), 0.002, 6)
car.add('tail_panel_mesh', bm, MESH)
bm = bmesh.new(); car.conform(bm, -1, d, 0.002, 12); car.add('diffuser_rear', bm, BLACK)
bm = bmesh.new()   # diffuser fins
for px in (262, 300, 338, 466, 504, 542):
    x = R.X(px); z0, z1 = R.Z(358), R.Z(318); y = car.face_y(-1, x, (z0 + z1) / 2) or car.YT
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co = Vector((x + v.co.x * 0.008, y - 0.03 + v.co.y * 0.08, (z0 + z1) / 2 + v.co.z * (z1 - z0)))
car.add('diffuser_fins', bm, BLACK)
# round tail lamps: bezel, red ring, clear centre (one per side, photo centre 197,192 r 22 px)
bm_b = bmesh.new(); bm_r = bmesh.new(); bm_w = bmesh.new()
for px in (197, 607):
    x, z = R.X(px), R.Z(192)
    zt = next((zz for zz in np.arange(1.0, 0.4, -0.01) if (car.face_y(-1, x, zz) or 0) < car.YT + 0.45 and car.face_y(-1, x, zz) is not None), z + 0.09)
    z = min(z, zt - 0.09); print('tail lamp centre', round(x, 3), round(z, 3), 'top of tail', round(zt, 3))
    car.disc(bm_b, -1, x, z, 0.086, 0.004); car.disc(bm_r, -1, x, z, 0.074, 0.008); car.disc(bm_w, -1, x, z, 0.036, 0.011)
car.add('lamp_tail_bezel', bm_b, CHROME); car.add('lamp_tail', bm_r, RED); car.add('lamp_reverse', bm_w, WHITE)
# triple exhaust (photo 373/404/435 px, y 318, r ~12 px)
bm_t = bmesh.new(); bm_i = bmesh.new()
for px in (373, 404, 435):
    x, z = R.X(px), R.Z(318)
    car.disc(bm_t, -1, x, z, 0.046, -0.02, 28, depth=0.1); car.disc(bm_i, -1, x, z, 0.038, 0.025, 28)
car.add('exhaust_tips', bm_t, CHROME); car.add('exhaust_inner', bm_i, BLACK)
bm = bmesh.new()   # rear fog / reflector lamps beside the diffuser
for mir in (False, True): car.conform(bm, -1, R.poly([(230, 300), (248, 300), (248, 314), (230, 314)], mir), 0.004, 2)
car.add('lamp_fog_rear', bm, FOG)
car.export(sys.argv[2])
