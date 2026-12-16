#!/usr/bin/env python3
"""Mustache Man (Lifeucate chef master profile, 175 cm) as a charkit parts spec.
usage: make_spec.py OUT.json
Every table below was measured from lifeucate/modelsheets/chef/masks (cm; x = his left, y up, z forward; z centre = the gate's side-view centre).
Silhouette tables are the clothed outline; the body under a garment is the outline minus the garment's offset, so clothes sit on the body and can be taken off."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from loft import interp_rows
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'specs', 'mustache_man.charkit.json')
TANK, SHORTS, WAIST = 0.9, 0.6, 84.0
def R(y, cx, cz, a, b, **k): d = dict(y=round(y, 3), cx=round(cx, 3), cz=round(cz, 3), a=round(max(a, 0), 3), b=round(max(b, 0), 3)); d.update(k); return d
def zr(y, a, zf, zb, cx=0.0, off=0.0): return R(y, cx, (zf + zb) / 2, a - off, (zf - zb) / 2 - off)
def mirror(rings): return [dict(r, cx=-r['cx'], **({'rot': -r['rot']} if 'rot' in r else {})) for r in rings]
def part(name, layer, rings, N, density, paint, skin_as=None, e=2.0, **k):
    d = dict(name=name, layer=layer, skin_as=skin_as or name, N=N, e=e, density=density, paint=paint, rings=rings); d.update(k); return d

# ---------------- torso: clothed outline (front half width, side front z, side back z)
TORSO_SIL = [(63, 21.0, 9.8, -14.4), (64, 21.0, 10.2, -14.8), (66, 20.8, 11.2, -15.6), (70, 19.9, 11.9, -16.4), (74, 19.0, 12.2, -17.0), (78, 18.3, 12.4, -16.6), (82, 17.7, 12.7, -15.0),
             (86, 17.9, 13.2, -14.0), (90, 17.9, 13.8, -14.3), (94, 17.9, 14.2, -15.4), (98, 18.4, 13.9, -16.1), (102, 18.9, 13.2, -17.4), (106, 19.8, 12.5, -18.2),
             (110, 20.4, 12.2, -19.0), (114, 20.8, 11.4, -19.1), (118, 20.3, 9.6, -18.9)]
def toff(y): return SHORTS if y < WAIST - 0.5 else TANK
torso = [R(62.4, 0, -2.8, 0, 0), R(63.0, 0, -2.8, 17.0, 9.6)] + [zr(y, a, zf, zb, off=toff(y)) for y, a, zf, zb in TORSO_SIL if y > 63.5] + \
        [zr(121, 18.0, 6.6, -17.6), zr(123.5, 15.0, 3.6, -15.8), zr(125.5, 12.0, 2.2, -14.6), zr(127, 9.4, 2.0, -14.2), R(127.8, 0, -6.2, 0, 0)]
neck = [R(y, 0, -6.2, 9.0, 8.4) for y in (122.5, 125.5, 128.5, 131.5, 134.5)]
# ---------------- head (skin under the hair), ears, nose
HEAD = [(131.8, 7.5, 6.0, -9.5), (133, 10.3, 10.8, -11.5), (135, 13.0, 12.2, -13.5), (137, 15.2, 12.4, -15.5), (139, 16.6, 12.6, -17.5), (141, 17.4, 12.8, -19.5),
        (144, 17.9, 12.9, -21.5), (147, 18.2, 12.6, -23.0), (150, 18.4, 12.2, -24.0), (153, 18.4, 11.8, -24.8), (156, 18.2, 11.4, -25.2), (159, 17.8, 11.0, -25.2),
        (162, 17.0, 10.3, -24.6), (165, 15.6, 9.2, -23.2), (167.5, 13.8, 7.8, -21.2), (169.5, 11.4, 6.0, -19.0), (171, 8.4, 4.2, -16.5), (172, 4.5, 2.0, -13.5)]
head = [R(131.2, 0, -2.0, 0, 0)] + [zr(*h) for h in HEAD] + [R(172.4, 0, -6.0, 0, 0)]
HEAD_E = 2.35
def face_z(x, y):
    cx, cz, a, b = interp_rows(head, y); return cz + b * max(1 - abs(x / a) ** HEAD_E, 0) ** (1 / HEAD_E)
ear_l = [R(140.8, 18.4, -4.5, 0, 0), R(141.8, 18.8, -4.5, 1.9, 3.2), R(144.5, 19.4, -4.5, 2.6, 4.4), R(148, 20.0, -4.5, 2.7, 4.7), R(151, 20.4, -4.5, 2.4, 4.2), R(152.8, 20.3, -4.5, 1.6, 2.8), R(153.6, 20.0, -4.5, 0, 0)]
nose = [R(143.6, 0, 12.8, 0, 0), R(144.2, 0, 13.4, 3.2, 2.6), R(145.4, 0, 14.0, 5.2, 3.7), R(147.3, 0, 14.3, 5.8, 4.1), R(149.4, 0, 14.0, 4.8, 3.6), R(151.2, 0, 12.6, 2.4, 2.4), R(152.6, 0, 11.4, 1.5, 1.7), R(153.4, 0, 11.0, 0, 0)]
# ---------------- hair: outer outline, hairline around the head (psi 0 = front)
HAIR = [(135, 13.5, 12.0, -20.5), (140, 17.5, 12.5, -26.0), (145, 19.2, 13.0, -28.3), (150, 20.5, 13.0, -29.7), (153, 22.5, 13.0, -30.0), (156, 23.6, 12.6, -30.2), (160, 23.6, 12.4, -29.8),
        (164, 22.4, 12.0, -28.4), (167, 20.5, 11.6, -27.0), (169, 18.4, 11.0, -24.0), (171, 15.0, 9.5, -21.0), (173, 11.0, 6.0, -17.7), (174.4, 6.0, 2.5, -12.5)]
hair_outer = [zr(*h) for h in HAIR] + [R(175.0, 0, -5.0, 0, 0)]
HAIRLINE = [[0, 167.0], [25, 166.0], [50, 162.0], [70, 156.0], [85, 153.0], [100, 147.5], [120, 140.5], [150, 137.0], [180, 136.0]]
# ---------------- mustache: a swept tube across the upper lip, its ends curling up
MX = [(0.0, 144.0, 1.7), (1.8, 143.8, 2.1), (4.0, 143.6, 2.4), (6.4, 143.6, 2.45), (8.8, 143.9, 2.3), (10.7, 144.6, 2.0), (12.1, 145.7, 1.6), (13.0, 147.0, 1.15), (13.3, 148.2, 0.6), (13.2, 148.9, 0.0)]
mpath = []
for x, y, hh in [(-x, y, h) for x, y, h in MX[::-1]] + MX[1:]:
    t = 0.3 + 1.3 * hh / 2.35 if hh > 0 else 0.0; mpath.append([round(x, 3), y, round(face_z(x, y) + 0.55 * t, 3), hh, round(t, 3)])
# ---------------- arms, hands, thumbs (left; right is the mirror)
ARM = [(81, 41.75, -1.0, 4.6, 3.8), (84, 39.9, -1.3, 5.1, 4.2), (87, 37.1, -1.6, 6.3, 4.8), (90, 35.2, -2.0, 7.0, 5.2), (93, 33.6, -2.2, 7.4, 5.6), (97, 31.8, -2.4, 7.6, 5.8),
       (101, 28.6, -2.6, 8.0, 6.6), (105, 25.8, -2.8, 7.4, 6.8), (109, 24.0, -3.0, 7.0, 6.8), (113, 22.0, -3.2, 6.4, 6.4), (117, 20.5, -3.4, 6.0, 6.0), (120, 19.2, -3.5, 4.6, 4.6), (122, 18.0, -3.5, 2.5, 2.5)]
arm_l = [R(*a[:3], a[3], a[4]) for a in ARM] + [R(122.8, 17.5, -3.5, 0, 0)]
HAND = [(81.5, 41.7, -1.0, 4.2, 3.5), (79, 41.75, -0.8, 5.2, 4.3), (77, 42.4, -0.6, 5.0, 4.6), (75, 43.8, -0.5, 4.0, 4.6), (73, 45.15, -0.5, 3.3, 4.4), (71, 45.6, -0.5, 2.85, 4.1),
        (69, 45.4, -0.5, 2.5, 3.9), (67, 45.0, -0.5, 2.6, 3.6), (65, 44.2, -0.5, 2.6, 3.0), (63.5, 43.8, -0.5, 1.8, 2.0)]
hand_l = [R(*h[:3], h[3], h[4]) for h in HAND] + [R(62.4, 43.6, -0.5, 0, 0)]
thumb_l = [R(78, 39.0, 0.6, 1.7, 1.7), R(76, 38.2, 1.1, 1.8, 1.8), R(73.5, 37.8, 1.6, 1.6, 1.6), R(71.5, 37.6, 1.9, 1.35, 1.35), R(70.2, 37.7, 2.0, 0.8, 0.8), R(69.6, 37.7, 2.0, 0, 0)]
# ---------------- legs and bare feet (left)
LEG = [(67, 11.0, -2.5, 9.2, 10.0), (63, 11.3, -2.5, 9.4, 10.8), (59, 11.7, -2.4, 9.4, 10.8), (56, 11.95, -2.6, 9.4, 10.7), (53, 12.25, -2.95, 8.95, 10.25), (50, 12.4, -3.4, 8.1, 9.4),
       (47, 12.85, -3.85, 7.35, 9.2), (44, 13.25, -4.6, 6.85, 9.25), (41, 14.15, -6.0, 6.65, 9.3), (38, 14.65, -6.8, 7.05, 9.0), (35, 14.95, -7.3, 7.45, 8.9), (32, 15.1, -7.5, 7.5, 8.65),
       (29, 15.35, -7.4, 7.25, 8.2), (26, 15.75, -7.25, 6.35, 7.65), (23, 16.25, -7.2, 5.75, 7.2), (20, 16.6, -7.15, 5.2, 6.8), (17, 17.05, -7.0, 4.75, 6.7), (14, 17.35, -6.3, 4.9, 6.6),
       (11, 18.2, -5.6, 5.2, 6.4), (9.8, 18.4, -5.5, 5.2, 6.3)]
leg_l = [R(y, cx, cz, a, b) for y, cx, cz, a, b in LEG]
ROT = 0.42
foot_l = [R(0.0, 23.0, 3.6, 0, 0, rot=ROT), R(0.0, 23.0, 3.6, 4.8, 14.8, rot=ROT), R(0.7, 23.0, 3.6, 5.3, 15.5, rot=ROT), R(2.0, 23.0, 3.6, 5.4, 15.5, rot=ROT), R(3.5, 22.8, 3.0, 5.3, 15.0, rot=ROT),
          R(5.0, 22.4, 2.2, 5.0, 14.0, rot=ROT), R(6.5, 21.8, 0.8, 4.9, 12.5, rot=ROT), R(8.0, 20.6, -1.6, 4.9, 10.0, rot=ROT), R(9.5, 19.2, -4.0, 5.1, 7.5, rot=ROT), R(11.0, 18.4, -5.4, 5.2, 6.4, rot=ROT)]
# ---------------- clothes
pelvis = [R(61.3, 0, -2.8, 0, 0), R(62.0, 0, -2.8, 18.4, 10.8)] + [zr(y, a, zf, zb, off=0) for y, a, zf, zb in TORSO_SIL if y < WAIST] + \
         [zr(WAIST - 0.4, 17.7, 12.8, -14.6), zr(WAIST, 17.7 - SHORTS + 0.1, 12.8 - SHORTS + 0.1, -14.6 + SHORTS - 0.1)]
sleg_l = [R(67.5, 11.0, -2.5, 9.9, 10.8), R(66, 11.15, -2.5, 10.0, 11.2), R(64, 11.3, -2.5, 10.0, 11.4), R(62, 11.4, -2.5, 10.05, 11.45), R(60.2, 11.6, -2.4, 10.15, 11.5), R(59.4, 11.65, -2.4, 10.15, 11.5), R(59.1, 11.7, -2.4, 9.85, 11.2)]
TANK_TOP = [[0, 115.0], [30, 115.3], [46, 117.0], [60, 112.5], [75, 108.8], [90, 107.8], [105, 109.6], [120, 114.0], [135, 119.0], [150, 122.5], [180, 123.6]]
# shoulder straps: follow the top of the shoulder at x = 14.8 (section through the body outline + the tank offset)
def strap(x=14.8, w=1.5, t=0.35, gap=0.12):
    ys = np.arange(112.0, 128.0, 0.05); fr, bk = [], []
    for y in ys:
        cx, cz, a, b = interp_rows(torso, y); a += TANK; b += TANK
        if a <= x: break
        dz = b * (1 - (x / a) ** 2.3) ** (1 / 2.3); fr.append((y, cz + dz)); bk.append((y, cz - dz))
    top = ys[len(fr)]; c = np.array([p for p in fr if p[0] >= 115.6] + [(top, (fr[-1][1] + bk[-1][1]) / 2)] + [p for p in bk[::-1] if p[0] >= 116.8])
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; s = np.linspace(0, seg[-1], 18); yz = np.stack([np.interp(s, seg, c[:, 0]), np.interp(s, seg, c[:, 1])], 1)
    tg = np.gradient(yz, axis=0); nrm = np.stack([tg[:, 1], -tg[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); cen = yz.mean(axis=0)
    nrm *= np.sign(((yz - cen) * nrm).sum(1))[:, None]; yz = yz + nrm * (t + gap)
    e0 = yz[0] - 0.5 * (yz[1] - yz[0]) / np.linalg.norm(yz[1] - yz[0]); e1 = yz[-1] + 0.5 * (yz[-1] - yz[-2]) / np.linalg.norm(yz[-1] - yz[-2])   # caps: a short cone, not a flat disc
    pts = [[x, *e0, 0, 0]] + [[x, float(p[0]), float(p[1]), w, t] for p in yz] + [[x, *e1, 0, 0]]
    return [[round(v, 3) for v in p] for p in pts]
st = strap()
P = [part('head', 'body', head, 36, 11.0, 'face_front', e=HEAD_E), part('ear_l', 'body', ear_l, 14, 8.0, 'ear_any', skin_as='head'), part('ear_r', 'body', mirror(ear_l), 14, 8.0, 'ear_any', skin_as='head'),
     part('nose', 'body', nose, 16, 10.0, 'nose', skin_as='head'), part('neck', 'body', neck, 20, 6.0, 'skin'), part('torso_body', 'body', torso, 28, 5.0, 'skin', skin_as='torso', e=2.3),
     part('arm_l', 'body', arm_l, 16, 5.5, 'skin'), part('arm_r', 'body', mirror(arm_l), 16, 5.5, 'skin'),
     part('hand_l', 'body', hand_l, 18, 7.5, 'hand_any', skin_as='arm_l'), part('hand_r', 'body', mirror(hand_l), 18, 7.5, 'hand_any', skin_as='arm_r'),
     part('thumb_l', 'body', thumb_l, 8, 7.5, 'hand_any', skin_as='arm_l'), part('thumb_r', 'body', mirror(thumb_l), 8, 7.5, 'hand_any', skin_as='arm_r'),
     part('leg_l', 'body', leg_l, 16, 5.0, 'skin', e=2.1), part('leg_r', 'body', mirror(leg_l), 16, 5.0, 'skin', e=2.1),
     part('foot_l', 'body', foot_l, 22, 6.0, 'foot', e=2.15), part('foot_r', 'body', mirror(foot_l), 22, 6.0, 'foot', e=2.15),
     dict(name='hair', layer='hair', skin_as='head', kind='hair_cap', N=56, rows=20, density=7.5, curl_bump=[5.0, 1.9], paint='curls', skull_part='head', e=2.35, outer=hair_outer, hairline=HAIRLINE, fringe_left_y=166.4),
     dict(name='mustache', layer='mustache', skin_as='head', kind='sweep', N=12, density=10.0, paint='mustache', up=[0, 1, 0], path=mpath),
     dict(name='tank_top', layer='top', skin_as='torso', kind='shell', base_part='torso_body', N=34, rows=12, offset=TANK, y0=82.6, top=TANK_TOP, density=5.5, paint='tank'),
     dict(name='strap_l', layer='top', skin_as='torso', kind='sweep', N=8, density=7.0, paint='strap', up=[1, 0, 0], path=st),
     dict(name='strap_r', layer='top', skin_as='torso', kind='sweep', N=8, density=7.0, paint='strap', up=[1, 0, 0], path=[[-p[0]] + p[1:] for p in st]),
     part('shorts_pelvis', 'bottoms', pelvis, 28, 5.5, 'boxers_pelvis', skin_as='torso', e=2.3),
     part('shorts_leg_l', 'bottoms', sleg_l, 16, 5.5, 'boxers', skin_as='leg_l', e=2.1), part('shorts_leg_r', 'bottoms', mirror(sleg_l), 16, 5.5, 'boxers', skin_as='leg_r', e=2.1)]
spec = dict(schema='charkit/1', id='mustache_man_v1', title='Mustache Man (chef)', height_cm=175.0, rig='lifeucate-rig-v1', tolerance_pct=5.0,
    source=dict(sheet='Lifeucate > Master Character Reference Sheets > chef_master_profile.png (Drive 1QjWYUVMKD1zGy4KeTw9QqJXSLjSiyVvx)', masks='lifeucate/modelsheets/chef/masks'),
    palette=dict(skin=[232, 160, 118], skin_shade=[204, 128, 92], blush=[236, 128, 104], nose=[222, 98, 62], outline=[110, 62, 44], hair=[72, 46, 33], hair_hi=[112, 76, 56], hair_lo=[46, 29, 21],
                 cream=[236, 226, 212], cream_dk=[206, 192, 176], olive=[78, 74, 52], olive_dk=[52, 50, 34], olive_hi=[100, 96, 70]),
    face=dict(image='lifeucate/modelsheets/chef/face_front.png', y_min=133.5, y_max=164.0, x_half=13.8, dx_cm=1.7, skin_box=[8.5, 13.0, 147.0, 151.0], blush=[10.5, 148.5, 3.6, 2.6],
              drop_boxes=[[-14.0, 14.0, 140.8, 148.6], [-6.2, 6.2, 143.4, 153.0]]),
    paint_cfg=dict(curl_cm=3.4, crown_y=174.3, rib_cm=0.8, hand=dict(grooves=[-2.2, 0.0, 2.2], groove_top=71.0, tip=62.4, nails=[-3.3, -1.1, 1.1, 3.3]),
                   foot=dict(toe_start=10.0, toe_top=4.0, toes=[-2.4, -0.6, 1.0, 2.4], nails=[[-3.6, 1.1], [-1.5, 0.75], [0.2, 0.65], [1.7, 0.6], [3.2, 0.55]], nail_z=13.4),
                   shorts=dict(waist=WAIST, fly_bottom=63.5, hem=59.1)),
    rig_joints=dict(joints=dict(hips=[0, 68.0, -3.0], spine=[0, 84.0, -2.0], chest=[0, 102.0, -2.5], neck=[0, 126.0, -6.0], head=[0, 133.0, -5.0], shoulder=[21.5, 114.5, -3.0],
                                elbow=[32.5, 97.0, -2.6], hand=[41.6, 81.0, -1.2], thigh=[12.0, 66.0, -2.8], knee=[14.0, 43.0, -5.0], foot=[18.4, 10.5, -5.6]),
                    sockets=dict(sock_head_top=[0, 175.0, -6.0], sock_back=[0, 104.0, -20.0], sock_hip_l=[23.0, 70.0, -3.0], sock_hip_r=[-23.0, 70.0, -3.0], sock_ear_l=[22.0, 147.0, -4.5],
                                 sock_ear_r=[-22.0, 147.0, -4.5], sock_seat=[0, 62.0, -14.0]),
                    ymap=[[0, 0], [10.5, 10.0], [43, 23.75], [62, 33.75], [68, 41.25], [84, 52.0], [102, 68.0], [114.5, 78.1], [127, 87.5], [133, 90.9], [175, 125.0]]),
    gate_closeups=[['face', 0.0, 1.52, 2.1, 1.52, 600, 500], ['face three-quarter', 0.7, 1.52, 2.1, 1.52, 600, 500], ['hands', 0.0, 0.74, 1.9, 0.74, 600, 500],
                   ['back', 3.1416, 1.12, 2.7, 1.12, 600, 500], ['feet', 0.5, 0.14, 1.7, 0.14, 600, 500], ['neck seam', 3.1416, 1.32, 2.1, 1.30, 600, 500]],
    parts=P)
json.dump(spec, open(OUT, 'w'), indent=1); print('wrote', OUT, len(P), 'parts')
