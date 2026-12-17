#!/usr/bin/env python3
"""Mustache Man (Lifeucate chef master profile, 175 cm) as a charkit parts spec.
usage: make_spec.py OUT.json
Every table below was measured from lifeucate/modelsheets/chef/masks (cm; x = his left, y up, z forward; z centre = the gate's side-view centre).
Silhouette tables are the clothed outline; the body under a garment is the outline minus the garment's offset, so clothes sit on the body and can be taken off."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from loft import interp_rows, _ring_pt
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
        [zr(121, 18.4, 6.6, -17.6), zr(123.5, 16.4, 3.8, -16.2), zr(125.5, 14.2, 2.8, -15.4), zr(127, 12.0, 2.8, -15.0), zr(128.3, 10.6, 3.0, -15.0), R(129.0, 0, -6.0, 0, 0)]
# short, thick neck that flares into the trapezius (the sheet's neck is barely visible between chin and shoulders)
neck = [R(124.0, 0, -6.0, 10.4, 9.6), R(127.5, 0, -6.0, 10.2, 9.4), R(131.0, 0, -5.6, 9.6, 8.9), R(134.0, 0, -4.6, 8.4, 7.8), R(135.2, 0, -4.0, 6.0, 5.6)]
# ---------------- head (skin under the hair), ears, nose
HEAD = [(131.8, 7.5, 6.0, -9.5), (133, 10.3, 10.8, -11.5), (135, 13.0, 12.2, -13.5), (137, 15.2, 12.4, -15.5), (139, 16.6, 12.6, -17.5), (141, 17.4, 12.8, -19.5),
        (144, 17.9, 12.9, -21.5), (147, 18.2, 12.6, -23.0), (150, 18.4, 12.2, -24.0), (153, 18.4, 11.8, -24.8), (156, 18.2, 11.4, -25.2), (159, 17.8, 11.0, -25.2),
        (161.5, 16.8, 10.0, -24.2), (163.5, 15.2, 8.8, -23.0), (165.3, 12.8, 7.0, -20.8), (166.7, 9.4, 4.8, -17.8), (167.6, 5.0, 2.0, -14.0)]
head = [R(131.2, 0, -2.0, 0, 0)] + [zr(*h) for h in HEAD] + [R(168.0, 0, -6.0, 0, 0)]
HEAD_E = 2.35
def face_z(x, y):
    cx, cz, a, b = interp_rows(head, y); return cz + b * max(1 - abs(x / a) ** HEAD_E, 0) ** (1 / HEAD_E)
ear_l = [R(140.6, 18.4, -4.5, 0, 0), R(141.6, 18.9, -4.5, 2.0, 3.3), R(144.5, 19.6, -4.5, 3.0, 4.6), R(148, 20.2, -4.5, 3.1, 5.0), R(151, 20.6, -4.5, 2.8, 4.5), R(152.9, 20.5, -4.5, 1.8, 3.0), R(153.8, 20.1, -4.5, 0, 0)]
EAR_DENT = [0, 1, 147.6, -4.2, 3.4, 2.6, 1.5]     # the bowl of the ear (concha), pressed into its outer face
nose = [R(143.0, 0, 13.0, 0, 0), R(143.3, 0, 13.1, 2.4, 2.0), R(144.4, 0, 13.3, 4.3, 3.4), R(145.9, 0, 13.5, 5.2, 3.95), R(147.4, 0, 13.4, 5.0, 3.8), R(148.6, 0, 13.1, 4.1, 3.2), R(149.6, 0, 12.7, 2.7, 2.2), R(150.2, 0, 12.3, 1.2, 1.0), R(150.5, 0, 12.1, 0, 0)]   # round on top too: a ball, not a cone   # a soft round bulb close to the face
# ---------------- hair: outer outline, hairline around the head (psi 0 = front)
# a full, round mass of curls: the skull stops at 168 and the hair carries the last 7 cm, rounded on top, full at the back and over the temples
HAIR = [(135, 13.5, 12.0, -20.5), (140, 17.5, 12.5, -26.0), (145, 19.2, 13.0, -28.3), (150, 20.5, 13.0, -29.7), (153, 22.5, 13.0, -30.0), (156, 23.6, 12.6, -30.2), (160, 23.6, 12.4, -29.8),
        (164, 22.4, 12.0, -28.4), (167, 20.5, 11.6, -27.0), (169, 18.4, 11.0, -24.0), (171, 15.0, 9.5, -21.0), (173, 11.0, 6.0, -17.7), (174.4, 6.0, 2.5, -12.5)]   # the sheet's own outline (silhouette gate)
hair_outer = [zr(y, a - 0.7 * (139 < y < 170), zf, zb + 0.5 * (139 < y < 170)) for y, a, zf, zb in HAIR] + [R(175.0, 0, -5.0, 0, 0)]   # the curl lumps stand ~0.7 cm proud, so the shell sits that much inside the sheet outline
HAIRLINE = [[0, 164.6], [25, 164.3], [50, 161.6], [70, 155.0], [85, 152.0], [100, 147.0], [120, 140.5], [150, 137.0], [180, 136.0]]
# ---------------- mustache: a swept tube across the upper lip, its ends curling up
# fuller and bushier than v1 (reviewers: thin crescent in profile): taller lobes, thicker, ends reaching the cheeks
MX = [(0.0, 144.1, 2.1), (1.8, 143.8, 2.6), (4.0, 143.5, 3.0), (6.6, 143.5, 3.05), (9.2, 143.9, 2.85), (11.3, 144.7, 2.45), (12.8, 145.9, 1.95), (13.8, 147.3, 1.4), (14.2, 148.6, 0.75), (14.1, 149.4, 0.0)]
mpath = []
for x, y, hh in [(-x, y, h) for x, y, h in MX[::-1]] + MX[1:]:
    t = 0.4 + 1.75 * hh / 3.05 if hh > 0 else 0.0; mpath.append([round(x, 3), y, round(face_z(x, y) + 0.5 * t, 3), hh, round(t, 3)])
# ---------------- arms, hands, thumbs (left; right is the mirror)
ARM = [(81, 41.75, -1.0, 4.6, 3.8), (84, 39.9, -1.3, 5.1, 4.2), (87, 37.1, -1.6, 6.3, 4.8), (90, 35.2, -2.0, 7.0, 5.2), (93, 33.6, -2.2, 7.7, 5.9), (97, 31.8, -2.4, 8.0, 6.3),
       (101, 28.6, -2.6, 8.4, 7.2), (105, 25.8, -2.8, 8.0, 7.5), (109, 24.0, -3.0, 7.6, 7.5), (113, 22.0, -3.2, 7.0, 7.0), (117, 20.5, -3.4, 6.4, 6.4), (120, 19.2, -3.5, 4.9, 4.9), (122, 18.0, -3.5, 2.6, 2.6)]
arm_l = [R(*a[:3], a[3], a[4]) for a in ARM] + [R(122.8, 17.5, -3.5, 0, 0)]
HAND = [(81.5, 41.7, -1.0, 4.2, 3.5), (79, 41.75, -0.8, 5.2, 4.3), (77, 42.4, -0.6, 5.0, 4.6), (75, 43.8, -0.5, 4.0, 4.6), (73, 45.15, -0.5, 3.3, 4.4), (71, 45.6, -0.5, 2.85, 4.1),
        (69.6, 45.5, -0.5, 2.5, 3.9), (68.6, 45.4, -0.5, 1.9, 3.1)]
hand_l = [R(81.6, 41.7, -1.0, 4.7, 3.9)] + [R(*h[:3], h[3], h[4]) for h in HAND[1:]] + [R(67.9, 45.3, -0.5, 0, 0)]   # the palm (top ring matches the wrist), ending at the knuckles
# four sculpted fingers fanned along z (index at the front, next to the thumb), each a short tube that curls slightly in towards the leg
FINGERS = [(3.15, 63.9, 1.12), (1.05, 63.1, 1.18), (-1.05, 63.5, 1.12), (-3.1, 64.7, 0.98)]     # z offset from the palm centre, tip height, radius
def finger(dz, tip, r, cz=-0.5):
    ys = [70.4, 69.0, 67.4, 65.9, tip + 0.9, tip + 0.3]; out = []
    for k, y in enumerate(ys):
        cx = 45.5 - 0.11 * max(0.0, 69.0 - y) ** 1.35; rr = r * [0.95, 1.0, 0.98, 0.93, 0.85, 0.55][k]
        out.append(R(y, cx, cz + dz * (1 + 0.012 * (70.4 - y)), rr * 1.12, rr))
    out.append(R(tip, out[-1]['cx'] - 0.05, out[-1]['cz'], 0, 0)); return out
fingers_l = [finger(*f) for f in FINGERS]
thumb_l = [R(78, 39.0, 0.6, 1.7, 1.7), R(76, 38.2, 1.1, 1.8, 1.8), R(73.5, 37.8, 1.6, 1.6, 1.6), R(71.5, 37.6, 1.9, 1.35, 1.35), R(70.2, 37.7, 2.0, 0.8, 0.8), R(69.6, 37.7, 2.0, 0, 0)]
# ---------------- legs and bare feet (left)
LEG = [(67, 11.0, -2.5, 9.2, 10.0), (63, 11.3, -2.5, 9.4, 10.8), (59, 11.7, -2.4, 9.4, 10.8), (56, 11.95, -2.6, 9.4, 10.7), (53, 12.25, -2.95, 8.95, 10.25), (50, 12.4, -3.4, 8.1, 9.4),
       (47, 12.85, -3.85, 7.35, 9.2), (44, 13.25, -4.6, 6.85, 9.25), (41, 14.15, -6.0, 6.65, 9.3), (38, 14.65, -6.8, 7.05, 9.0), (35, 14.95, -7.3, 7.45, 8.9), (32, 15.1, -7.5, 7.5, 8.65),
       (29, 15.35, -7.4, 7.25, 8.2), (26, 15.75, -7.25, 6.35, 7.65), (23, 16.25, -7.2, 5.75, 7.2), (20, 16.6, -7.15, 5.2, 6.8), (17, 17.05, -7.0, 4.75, 6.7), (14, 17.35, -6.3, 4.9, 6.6),
       (11, 18.2, -5.6, 5.2, 6.4), (9.8, 18.4, -5.5, 5.2, 6.3)]
# the leg starts just inside the shorts (the skin under the boxers is not built: hidden surfaces show through as specks in point renders)
LEG_TOP = 59.3
leg_l = [R(LEG_TOP + 0.5, *interp_rows([R(y, cx, cz, a, b) for y, cx, cz, a, b in LEG], LEG_TOP)[:2], 0, 0)] + \
        [R(LEG_TOP, *interp_rows([R(y, cx, cz, a, b) for y, cx, cz, a, b in LEG], LEG_TOP))] + [R(y, cx, cz, a, b) for y, cx, cz, a, b in LEG if y < LEG_TOP - 0.5]
ROT = 0.42
def toe(lx, lz, hx, hz, ht):
    """one toe in the foot's own frame (lx across, lz forward, rotated by ROT about the foot centre): a little rounded lump at the front of the foot"""
    c, s_ = np.cos(ROT), np.sin(ROT); dx = lx * c + lz * s_; dz = lz * c - lx * s_; cx, cz = 23.0 + dx, 3.6 + dz; out = []
    for y, k in ((0.15, 0.0), (0.45, 0.75), (1.2, 1.0), (ht * 0.62, 0.96), (ht * 0.88, 0.72)):
        out.append(R(y, cx, cz, hx * k, hz * k, rot=ROT))
    out[0] = R(0.15, cx, cz, 0, 0, rot=ROT); out.append(R(ht, cx, cz - 0.15, 0, 0, rot=ROT)); return out
TOES = [(-3.4, 15.4, 1.85, 2.5, 4.3), (-1.0, 15.7, 1.3, 2.2, 3.7), (1.05, 15.2, 1.2, 2.05, 3.4), (2.75, 14.5, 1.05, 1.9, 3.1), (4.1, 13.5, 0.95, 1.7, 2.7)]   # chubby toes in front of the ball of the foot, as on the sheet   # toes stand in front of the ball of the foot
toes_l = [toe(*t) for t in TOES]
foot_l = [R(0.0, 23.0, 3.0, 0, 0, rot=ROT), R(0.0, 23.0, 3.0, 4.8, 13.6, rot=ROT), R(0.7, 23.0, 3.0, 5.3, 14.3, rot=ROT), R(2.0, 23.0, 3.0, 5.4, 14.3, rot=ROT), R(3.5, 22.8, 2.6, 5.3, 14.1, rot=ROT),
          R(5.0, 22.4, 2.2, 5.0, 14.0, rot=ROT), R(6.5, 21.8, 0.8, 4.9, 12.5, rot=ROT), R(8.0, 20.6, -1.6, 4.9, 10.0, rot=ROT), R(9.5, 19.0, -4.3, 5.2, 7.3, rot=0.2), R(11.0, 18.4, -5.5, 5.35, 6.5, rot=0.0)]   # the top ring matches the leg (no ankle cut line)
# ---------------- clothes
# boxers: the pelvis keeps the sheet's outline down to the hips, then draws in inside the two leg tubes (no lump at the seat or crotch);
# its top tucks under the tank top's hem (no two surfaces in the same place)
TANK_Y0 = 82.6
pelvis = [R(61.9, 0, -2.6, 0, 0), R(62.4, 0, -2.5, 7.0, 6.2), R(63.0, 0, -2.4, 13.0, 8.4), R(64.0, 0, -2.4, 19.0, 10.4), zr(65.0, 20.6, 9.9, -14.3)] + \
         [zr(y, a, zf, zb, off=0) for y, a, zf, zb in TORSO_SIL if 66 <= y < TANK_Y0 - 0.5] + \
         [zr(TANK_Y0 - 0.3, 17.7, 12.7, -14.9), zr(TANK_Y0 + 0.5, 17.7 - 0.45, 12.7 - 0.45, -14.9 + 0.45), zr(WAIST, 17.7 - SHORTS - 0.3, 12.8 - SHORTS - 0.3, -14.6 + SHORTS + 0.3)]
sleg_l = [R(66.6, 11.0, -2.5, 9.0, 10.6), R(65.3, 11.2, -2.5, 10.0, 11.6), R(64, 11.3, -2.5, 10.3, 11.9), R(62, 11.4, -2.5, 10.25, 11.85), R(60.2, 11.6, -2.4, 10.2, 11.8), R(59.4, 11.65, -2.4, 10.2, 11.8), R(59.1, 11.7, -2.4, 9.9, 11.5)]
# A-shirt: scooped neckline front and back, deep armholes, the top edge rising into two broad straps
STRAP_X, STRAP_W = 12.0, 2.5     # strap centre and half width (cm)
def _psi_at(y, x, front):
    t = np.linspace(-np.pi, np.pi, 4001); px, pz = _ring_pt(torso, y, t, 2.3, TANK); cz = interp_rows(torso, y)[1]
    k = np.argmin(np.abs(px - x) + 100 * ((pz > cz) != front)); return float(np.degrees(np.abs(((t[k] - np.pi / 2 + np.pi) % (2 * np.pi)) - np.pi)))
pf, pb = _psi_at(116.5, STRAP_X, True), _psi_at(117.5, STRAP_X, False); dw = 13.0
sw = 6.5    # the strap's own width in degrees around the body: the edge is level under the strap, then falls away smoothly (no horns beside it)
TANK_TOP = sorted([[0, 110.8], [pf - sw - 12, 112.2], [pf - sw - 6, 115.2], [pf - sw - 2, 117.1], [pf - sw, 117.6], [pf + sw, 117.6], [pf + sw + 2, 117.0], [pf + sw + 7, 114.2], [pf + sw + 15, 109.2], [90, 105.0],
                   [pb - sw - 15, 110.0], [pb - sw - 7, 115.2], [pb - sw - 2, 117.8], [pb - sw, 118.4], [pb + sw, 118.4], [pb + sw + 2, 117.8], [pb + sw + 7, 115.6], [pb + sw + 13, 114.4], [180, 114.2]])
TANK_TOP = [[round(a, 2), b] for a, b in TANK_TOP]
def body_pt(x, phi, C=(113.0, -4.0)):
    """the torso surface hit by the ray from (y, z) = C at angle phi (0 = forward, 90 = up) in the plane at x"""
    dy, dz = np.sin(np.radians(phi)), np.cos(np.radians(phi)); lo, hi = 0.0, 40.0
    for _ in range(50):
        r = (lo + hi) / 2; y, z = C[0] + r * dy, C[1] + r * dz; cx, cz, a, b = interp_rows(torso, y)
        inside = a > 0 and (abs(x - cx) / a) ** 2.3 + (abs(z - cz) / max(b, 1e-6)) ** 2.3 < 1
        lo, hi = (r, hi) if inside else (lo, r)
    return np.array([x, C[0] + lo * dy, C[1] + lo * dz])
def strap_grid(sx=1.0, n=26, phi0=14.0, phi1=166.0):
    """a broad flat strap laid on the shoulder: each row is a closed flat loop across the strap (outer face 0.8 cm off the skin, inner face 0.35),
    the two ends dive under the tank top's edge"""
    xs = np.linspace(STRAP_X - STRAP_W, STRAP_X + STRAP_W, 7); phis = np.linspace(phi0, phi1, n); G, C = [], []
    for j, ph in enumerate(phis):
        S = np.array([body_pt(x, ph) for x in xs]); S2 = np.array([body_pt(x, ph + 0.5) for x in xs]); S3 = np.array([body_pt(x + 0.05, ph) for x in xs])
        nn = np.cross(S3 - S, S2 - S); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn *= np.sign((nn * (S - np.array([0, 112.0, -4.0]))).sum(1))[:, None]
        end = min(j, n - 1 - j); dive = min(end / 3.0, 1.0)       # last three rows sink under the tank (which sits 0.9 cm out)
        o_out, o_in = 0.8 + 0.18 * dive, 0.4      # the outer face sits flush with the tank top's own surface (0.9 cm out), so strap and vest read as one piece
        outer = S + nn * o_out; inner = S + nn * o_in; ring = list(outer) + [S[-1] + nn[-1] * (o_out + o_in) / 2 + np.array([0.25, 0, 0])] + list(inner[::-1]) + [S[0] + nn[0] * (o_out + o_in) / 2 - np.array([0.25, 0, 0])]
        ring = np.array(ring)
        if end == 0: ring = np.repeat(((outer + inner) / 2).mean(0, keepdims=True), len(ring), 0)
        ring[:, 0] *= sx; G.append(ring[::int(sx)] if sx > 0 else ring[::-1]); C.append(ring.mean(0))
    return [[[round(float(v), 3) for v in p] for p in r] for r in G], [[round(float(v), 3) for v in c] for c in C]
sg_l, sc_l = strap_grid(1.0); sg_r, sc_r = strap_grid(-1.0)
BODY_BASE = dict(rings=torso, e=2.3)
P = [part('head', 'body', head, 36, 11.0, 'face_front', e=HEAD_E), part('ear_l', 'body', ear_l, 16, 8.0, 'ear_any', skin_as='head', dents=[EAR_DENT]),
     part('ear_r', 'body', mirror(ear_l), 16, 8.0, 'ear_any', skin_as='head', dents=[[0, -1] + EAR_DENT[2:]]),
     part('nose', 'body', nose, 26, 10.0, 'nose', skin_as='head'), part('neck', 'body', neck, 24, 6.0, 'skin'),
     # the torso skin is only the part that shows: from just under the tank top's edge to the neck
     dict(name='torso_body', layer='body', skin_as='torso', kind='shell', base=BODY_BASE, no_tuck=True, N=40, rows=20, spacing=0.8, offset=0.0,
          bottom=[[a, b - 2.2] for a, b in TANK_TOP], top=[[0, 129.0], [180, 129.0]], density=5.0, paint='skin'),
     part('arm_l', 'body', arm_l, 18, 5.5, 'skin'), part('arm_r', 'body', mirror(arm_l), 18, 5.5, 'skin'),
     part('hand_l', 'body', hand_l, 18, 7.5, 'hand_any', skin_as='arm_l'), part('hand_r', 'body', mirror(hand_l), 18, 7.5, 'hand_any', skin_as='arm_r'),
     part('thumb_l', 'body', thumb_l, 10, 7.5, 'hand_any', skin_as='arm_l'), part('thumb_r', 'body', mirror(thumb_l), 10, 7.5, 'hand_any', skin_as='arm_r'),
     *[part('finger_l%d' % (i + 1), 'body', f, 8, 7.5, 'finger', skin_as='arm_l') for i, f in enumerate(fingers_l)],
     *[part('finger_r%d' % (i + 1), 'body', mirror(f), 8, 7.5, 'finger', skin_as='arm_r') for i, f in enumerate(fingers_l)],
     part('leg_l', 'body', leg_l, 18, 5.0, 'skin', e=2.1), part('leg_r', 'body', mirror(leg_l), 18, 5.0, 'skin', e=2.1),
     part('foot_l', 'body', foot_l, 22, 6.0, 'foot', e=2.15), part('foot_r', 'body', mirror(foot_l), 22, 6.0, 'foot', e=2.15),
     *[part('toe_l%d' % (i + 1), 'body', t, 12, 8.0, 'toe', skin_as='foot_l', e=2.2) for i, t in enumerate(toes_l)],
     *[part('toe_r%d' % (i + 1), 'body', mirror(t), 12, 8.0, 'toe', skin_as='foot_r', e=2.2) for i, t in enumerate(toes_l)],
     dict(name='hair', layer='hair', skin_as='head', kind='hair_cap', N=88, rows=32, density=7.5, curl_bump=[4.2, 1.3], bump_after_uv=True, rim_ramp=0.24, front_floor=0.3, paint='curls', skull_part='head', e=2.35,
          outer=hair_outer, hairline=HAIRLINE, fringe_left_y=164.2),
     dict(name='mustache', layer='mustache', skin_as='head', kind='sweep', N=14, density=10.0, paint='mustache', up=[0, 1, 0], path=mpath),
     dict(name='tank_top', layer='top', skin_as='torso', kind='shell', base=BODY_BASE, N=64, rows=16, offset=TANK, y0=TANK_Y0, top=TANK_TOP, density=5.5, paint='tank'),
     dict(name='strap_l', layer='top', skin_as='torso', kind='grid', grid=sg_l, centre=sc_l, density=7.0, paint='strap'),
     dict(name='strap_r', layer='top', skin_as='torso', kind='grid', grid=sg_r, centre=sc_r, density=7.0, paint='strap'),
     part('shorts_pelvis', 'bottoms', pelvis, 48, 5.5, 'boxers_pelvis', skin_as='torso', e=2.3),
     part('shorts_leg_l', 'bottoms', sleg_l, 28, 5.5, 'boxers', skin_as='leg_l', e=2.1), part('shorts_leg_r', 'bottoms', mirror(sleg_l), 28, 5.5, 'boxers', skin_as='leg_r', e=2.1)]
spec = dict(schema='charkit/1', id='mustache_man_v3', gate_limits=dict(tri_budget=24000), title='Mustache Man (chef) v3', height_cm=175.0, rig='lifeucate-rig-v1', tolerance_pct=5.0,
    source=dict(sheet='Lifeucate > Master Character Reference Sheets > chef_master_profile.png (Drive 1QjWYUVMKD1zGy4KeTw9QqJXSLjSiyVvx)', masks='lifeucate/modelsheets/chef/masks'),
    palette=dict(skin=[232, 160, 118], skin_shade=[204, 128, 92], blush=[236, 128, 104], nose=[222, 98, 62], outline=[110, 62, 44], hair=[72, 46, 33], hair_hi=[112, 76, 56], hair_lo=[46, 29, 21],
                 cream=[236, 226, 212], cream_dk=[206, 192, 176], olive=[78, 74, 52], olive_dk=[52, 50, 34], olive_hi=[100, 96, 70]),
    face=dict(image='lifeucate/modelsheets/chef/face_front.png', y_min=133.5, y_max=163.0, top_fade=0.6, x_half=13.8, dx_cm=1.7, skin_box=[8.5, 13.0, 147.0, 151.0], blush=[10.5, 148.5, 3.6, 2.6],
              drop_boxes=[[-15.2, 15.2, 140.6, 150.0], [-6.9, 6.9, 143.0, 153.0]]),
    paint_cfg=dict(curl_cm=2.5, crown_y=None, rib_cm=0.8, hand=dict(grooves=[], groove_top=71.0, tip=62.4, nails=[]),
                   foot=dict(toe_start=10.0, toe_top=4.0, toes=[], nails=[], nail_z=13.4),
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
