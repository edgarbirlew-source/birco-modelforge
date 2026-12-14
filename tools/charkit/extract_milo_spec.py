#!/usr/bin/env python3
"""One-off: turn the silhouette-fitted Milo rings (reference-to-character fit) into the parts spec specs/milo.charkit.json.
After this step the kit needs no images except the face decal source. usage: extract_milo_spec.py VIEWS_DIR OUT.json"""
import sys, json, numpy as np
sys.path.insert(0, '/home/user/workspace/rc')
from r2c import load, Env
import milo_geom
V = load(sys.argv[1]); E = Env(V); old = {p.name: p for p in milo_geom.build_parts(E)}
sm = lambda t: float(np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)))
def rg(y, cx, cz, a, b, **k): d = dict(y=round(float(y), 3), cx=round(float(cx), 3), cz=round(float(cz), 3), a=round(float(a), 3), b=round(float(b), 3)); d.update({kk: (round(float(v), 4) if not isinstance(v, (list, tuple)) else [round(float(x), 4) for x in v]) for kk, v in k.items()}); return d
def rows(p): return [dict(r) for r in old[p].rings]
def tab(rs, y, key):
    ys = [r['y'] for r in rs][::-1] if rs[0]['y'] > rs[-1]['y'] else [r['y'] for r in rs]
    vs = [r[key] for r in rs][::-1] if rs[0]['y'] > rs[-1]['y'] else [r[key] for r in rs]
    return float(np.interp(y, ys, vs))
parts = []
# ring counts tuned to stay inside the hero budget (16.5k since 2026-12-14; this script still targets 12k)
NCAP = dict(head=36, torso_body=28, hoodie=34, shorts_pelvis=28, leg_l=16, leg_r=16, shorts_leg_l=16, shorts_leg_r=16, sock_l=16, sock_r=16, sleeve_l=18, sleeve_r=18, shoe_l=24, shoe_r=24)
def add(name, layer, skin_as, rings, N, e=2.0, density=9.0, paint=None, **kw):
    N = NCAP.get(name, N)
    parts.append(dict(name=name, layer=layer, skin_as=skin_as, N=N, e=e, density=density, paint=paint or name, rings=rings, **kw))
H = rows('head'); nose = old['head'].nose
# ---------------- body layer ----------------
skull = []
for r in H:
    y = r['y']
    if y <= 93.5: zf = r['cz'] + r['b']; zb = r['cz'] - r['b']; skull.append(rg(y, 0, r['cz'], r['a'], r['b'], nose=[(1.85 if abs(y - 100.0) < 0.01 else float(nose(y)[0]) * 0.85), float(nose(y)[1])]))
    elif y <= 99.01:
        zf = r['cz'] + r['b']; zb = -11.4; skull.append(rg(y, 0, (zf + zb) / 2, r['a'], (zf - zb) / 2, nose=[(1.85 if abs(y - 100.0) < 0.01 else float(nose(y)[0]) * 0.85), float(nose(y)[1])]))
for y in [100.0, 101.5, 103, 104.5, 106, 107.5, 109, 110.5, 112, 113.5, 115, 116.5, 118, 119.5, 120.8, 121.9, 122.7]:
    k = np.sqrt(max(0.0, 1 - ((y - 107.5) / 15.4) ** 2)); a0, b0 = 12.4 * k, 11.8 * k
    a = max(a0, 0.0); zf = 12.45 - 0.00 * (y - 100); zb = -11.4
    zf = 12.3 * k + (1 - k) * 0.5 + 0.0; zb = -11.4 * k
    skull.append(rg(y, 0, (zf + zb) / 2, a, (zf - zb) / 2 if k > 0 else 0.0, nose=[(1.85 if abs(y - 100.0) < 0.01 else float(nose(y)[0]) * 0.85), float(nose(y)[1])]))
skull[-1].update(a=0.0, b=0.0); skull.append(rg(123.0, 0, skull[-1]['cz'], 0, 0))
add('head', 'body', 'head', skull, 40, 2.35, 14.0, 'head')
for s in ('l', 'r'): add('ear_' + s, 'body', 'ear_' + s, rows('ear_' + s), 14, 2.0, 12.0, 'ear')
add('neck', 'body', 'neck', [dict(r) for r in rows('neck')], 20, 2.0, 6.0, 'skin')
# body torso
T = rows('torso'); bt = []
for r in T:
    y = r['y']
    if y > 70: continue
    t = 0.5 + 0.4 * sm((y - 50) / 6)
    bt.append(rg(y, 0, r['cz'], max(r['a'] - t, 0) if r['a'] > 0 else 0, max(r['b'] - t, 0) if r['a'] > 0 else 0))
def zfo(y): return tab(T, y, 'cz') + tab(T, y, 'b')
for y, a, zb in [(71, 10.15, -9.3), (74, 10.0, -8.9), (77, 10.0, -8.4), (80, 10.0, -7.8), (83, 9.2, -6.8), (85.5, 7.4, -5.6), (87.2, 5.0, -4.9), (88.4, 3.4, -4.0)]:
    zf = min(zfo(y) - 1.0, zb + 17.0); zf = min(zf, 7.6 if y > 79 else 99); bt.append(rg(y, 0, (zf + zb) / 2, a, (zf - zb) / 2))
bt.append(rg(88.9, 0, bt[-1]['cz'], 0, 0))
add('torso_body', 'body', 'torso', bt, 36, 2.3, 4.0, 'skin')
A = rows('arm_l')
def arm_rows(sg, kind):
    out = []
    for r in A:
        y = r['y']
        if kind == 'sleeve' and 55.4 <= y <= 83.1: out.append(dict(r))
        if kind == 'skin' and y >= 52.0 and y <= 83.1:
            t = 0.8 if y > 62 else 0.8 * sm((y - 56) / 5)
            ra = r['a'] - t if y > 56 else r['a']; rb = r['b'] - t if y > 56 else r['b']
            if y <= 62: aw = 2.45 + (r['a'] - 0.8 - 2.45) * sm((y - 57) / 5); bw = 2.8 + (r['b'] - 0.8 - 2.8) * sm((y - 57) / 5); ra, rb = (aw, bw) if y > 55 else (min(r['a'], 2.45), min(r['b'], 2.8))
            cx = r['cx']; out.append(dict(y=y, cx=cx, cz=r['cz'], a=max(ra, 0) if r['a'] > 0 else 0, b=max(rb, 0) if r['a'] > 0 else 0))
    return out
arm = arm_rows(1, 'skin'); sleeve = arm_rows(1, 'sleeve')
for rr in arm:
    if rr['y'] > 82.5: rr.update(a=0.0, b=0.0)
sleeve[0].update(a=0.0, b=0.0) if sleeve[0]['y'] > 82.5 else None
last = [r for r in A if abs(r['y'] - 56) < 0.1][0]; wr = [r for r in A if abs(r['y'] - 53) < 0.1][0]
sleeve.insert(0 if sleeve[0]['y'] < sleeve[-1]['y'] else len(sleeve), dict(y=55.1, cx=wr['cx'] + (last['cx'] - wr['cx']) * 0.35, cz=wr['cz'], a=2.85, b=3.1))
for sg, s in ((1, 'l'), (-1, 's')):
    pass
def mirror(rs, sg): return [dict(r, cx=sg * r['cx']) for r in rs]
# A rows were built with sign +; for the right arm x is mirrored
hand_y = [52.9, 51.0, 49.0, 47.0, 45.0, 43.0, 41.0, 39.4, 38.3]
hand_a = [2.45, 2.2, 1.95, 1.85, 1.8, 1.7, 1.5, 1.05, 0.0]      # half thickness (x, across the palm)
hand_b = [2.8, 3.1, 3.2, 3.1, 3.0, 2.8, 2.3, 1.5, 0.0]          # half width (z, front to back)
def hand(sg):
    xo = lambda y: tab(A, y, 'cx') if True else 0
    out = []
    for y, a, b in zip(hand_y, hand_a, hand_b):
        cx = np.interp(y, [37.8, 53], [A[0]['cx'], [r for r in A if abs(r['y'] - 53) < 0.1][0]['cx']])
        out.append(rg(y, sg * cx, -0.9 + (53 - y) * 0.02 - 0.5 * 0, a, b))
    return out
def thumb(sg):
    out = []
    for y, dz, dx, rr in [(50.0, 2.2, 1.0, 0.95), (48.4, 2.9, 1.1, 1.05), (46.6, 3.5, 1.2, 1.05), (45.0, 3.9, 1.25, 0.9), (43.8, 4.1, 1.3, 0.55), (43.1, 4.2, 1.3, 0.0)]:
        cx = np.interp(y, [37.8, 53], [A[0]['cx'], [r for r in A if abs(r['y'] - 53) < 0.1][0]['cx']])
        out.append(rg(y, sg * (cx - dx), -0.9 + dz, rr, rr))
    return out
for sg, s in ((1, 'l'), (-1, 'r')):
    add('arm_' + s, 'body', 'arm_' + s, mirror(arm, sg), 18, 2.0, 7.0, 'skin')
    add('hand_' + s, 'body', 'arm_' + s, hand(sg), 20, 2.0, 12.0, 'hand')
    add('thumb_' + s, 'body', 'arm_' + s, thumb(sg), 8, 2.0, 12.0, 'hand')
    add('sleeve_' + s, 'top', 'arm_' + s, mirror(sleeve, sg), 20, 2.0, 9.0, 'sleeve')
# legs
Lg = rows('leg_l'); body_leg = []
for r in Lg:
    y = r['y']; t = 0.55 if y >= 31 else (0.35 if y < 22 else 0.1)
    body_leg.append(dict(y=y, cx=r['cx'], cz=r['cz'], a=max(r['a'] - t, 1.0), b=max(r['b'] - t, 1.0)))
body_leg[-1].update(a=body_leg[-1]['a'] * 0.9, b=body_leg[-1]['b'] * 0.9)
shorts_leg = [dict(r) for r in Lg if r['y'] >= 30.0]
shorts_leg = [dict(r) for r in shorts_leg if r['y'] >= 31]
shorts_leg.append(dict(y=30.4, cx=Lg[6]['cx'] * 0.98 + 0.1, cz=Lg[6]['cz'], a=shorts_leg[-1]['a'] * 0.98, b=shorts_leg[-1]['b'] * 0.98))
shorts_leg.append(dict(y=30.1, cx=shorts_leg[-1]['cx'], cz=shorts_leg[-1]['cz'], a=shorts_leg[-1]['a'] - 0.5, b=shorts_leg[-1]['b'] - 0.5))
sock = [dict(r) for r in Lg if r['y'] <= 21.5]
sock = [dict(y=21.6, cx=7.55, cz=-3.0, a=Lg[10]['a'] + 0.05, b=Lg[10]['b'] + 0.05)] + [dict(r) for r in Lg if r['y'] <= 20.01]
sock[-1].update(a=sock[-1]['a'] * 1.0)
for sg, s in ((1, 'l'), (-1, 'r')):
    add('leg_' + s, 'body', 'leg_' + s, mirror(body_leg, sg), 20, 2.1, 7.0, 'skin')
    add('shorts_leg_' + s, 'bottoms', 'leg_' + s, mirror(shorts_leg, sg), 20, 2.1, 8.0, 'shorts')
    add('sock_' + s, 'shoes', 'leg_' + s, mirror(sock, sg), 20, 2.1, 8.0, 'sock')
for s in ('l', 'r'): add('shoe_' + s, 'shoes', 'shoe_' + s, [dict(r) for r in rows('shoe_' + s)], 28, 2.15, 10.0, 'shoe')
# ---------------- outfit layers ----------------
pel = [dict(r) for r in T if r['y'] <= 53.01]
for r in pel:
    if r['y'] > 49 and r['a'] > 0: t = 0.55 * sm((r['y'] - 49) / 4); r['a'] -= t; r['b'] -= t
add('shorts_pelvis', 'bottoms', 'torso', [rg(r['y'], 0, r['cz'], r['a'], r['b']) for r in pel], 36, 2.3, 8.0, 'shorts_pelvis')
hood = [rg(51.8, 0, tab(T, 53, 'cz'), tab(T, 53, 'a') - 0.75, tab(T, 53, 'b') - 0.75), rg(52.7, 0, tab(T, 53, 'cz'), tab(T, 53, 'a') + 0.05, tab(T, 53, 'b') + 0.05), rg(54.0, 0, tab(T, 54, 'cz'), tab(T, 54, 'a') + 0.18, tab(T, 54, 'b') + 0.18)]
hood += [dict(r) for r in T if r['y'] >= 56]
for r in hood:
    if 79.5 <= r['y'] <= 87.1: r['b'] -= 0.45
    if abs(r['y'] - 74) < 0.1: r['b'] -= 0.6
add('hoodie', 'top', 'torso', hood, 40, 2.3, 9.0, 'hoodie')
def zfront(y, x):
    cz = tab(hood, y, 'cz'); b = tab(hood, y, 'b'); a = tab(hood, y, 'a')
    return cz + b * max(0.0, 1 - (abs(x) / a) ** 2.3) ** (1 / 2.3)
for sg, s_ in ((1, 'l'), (-1, 'r')):
    cr = []
    for y, rr in [(84.6, 0.0), (84.3, 0.25), (82.0, 0.27), (79.0, 0.28), (76.0, 0.28), (73.5, 0.28), (71.8, 0.30), (70.9, 0.42), (70.2, 0.42), (69.9, 0.0)]:
        x = 2.7 + 0.5 * (84.6 - y) / 14.6; cr.append(rg(y, sg * x, zfront(y, x) + 0.22, rr, rr))
    add('cord_' + s_, 'top', 'torso', cr, 8, 2.0, 8.0, 'cord')
# hair: outer = the fitted head silhouette above the jaw, lower edge follows the hairline
outer = [dict(r) for r in H if r['y'] >= 93.0]
for r in outer:      # crown: back of the hair follows the measured side profile (z -12.3 at y 118.75)
    tgt = {116.5: -14.9, 118: -13.3, 119.5: -11.6}.get(r['y'])
    if tgt is not None:
        zf = r['cz'] + r['b']; r['cz'] = round((zf + tgt) / 2, 3); r['b'] = round((zf - tgt) / 2, 3)
parts.append(dict(name='hair', layer='hair', skin_as='head', kind='hair_cap', N=40, rows=16, density=11.0, paint='hair', outer=outer, skull_part='head',
    hairline=[[0, 113.6], [15, 113.0], [30, 111.6], [45, 108.4], [60, 104.6], [75, 101.6], [90, 100.0], [105, 99.4], [120, 98.0], [140, 96.5], [160, 95.5], [180, 95.0]], e=2.35))
spec = dict(schema='charkit/1', id='milo', height_cm=125.0, rig='lifeucate-rig-v1', tolerance_pct=5.0,
    palette=dict(skin=[238, 156, 108], skin_shade=[214, 126, 88], blush=[240, 120, 100], hair=[76, 42, 33], hair_hi=[146, 90, 66], hair_lo=[44, 22, 18],
        green=[104, 122, 92], green_dk=[78, 96, 70], green_hi=[128, 146, 112], cream=[250, 226, 200], cream_dk=[222, 192, 164], khaki=[146, 114, 72], khaki_dk=[110, 84, 52], khaki_hi=[170, 140, 96],
        sole=[242, 226, 206], lace=[246, 238, 224], stitch=[84, 64, 40], iris=[70, 28, 14], outline=[96, 54, 40]),
    face=dict(source='front', views=sys.argv[1], height_cm=125.0, y_min=89.0, y_max=114.5),
    parts=parts)
json.dump(spec, open(sys.argv[2], 'w'), separators=(',', ':'))
print('parts', len(parts), [p['name'] for p in parts])
