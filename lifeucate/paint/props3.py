"""Third pass on the park bench after Edgar's review of v2 (Dec 17): "Bench needs better connection and a little more detail."

v2 drew each cast-iron end as a flat 6 cm plate with a cut-out texture. Viewers that ignore the cut-out showed solid
black slabs, and the slats stopped short of the iron, so nothing looked joined. v3 builds the ends as real solid bars:
- each end frame is a set of cast-iron bars swept along centre lines measured from the approved side drawing
  (refs/props-views.png, bench row): front leg, rear leg rising into the back upright with a top scroll, seat rail,
  armrest ending in a front scroll, and the arched brace between the legs, with flared feet;
- the seat slats rest on the seat rail and the back slats rest against the upright; every slat runs past the iron and
  is held by a bolt head over each frame, so the joins read clearly;
- slats are boards with small rounded edges and a gentle grain shade, no dark edge bands; no alpha anywhere.

Same world as props.py: Y up, +Z front, 1 unit = 1 m, origin on the ground at the footprint centre.
Run: python3 props3.py bench <out dir>
"""
import json
import os
import sys

import numpy as np

from forge import write_glb_nodes
from props import BENCH_SLATS, rot_x
from props2 import Fit, Swatches, FlatPainter, swatch_atlas, sample, shade

# Centre lines of one end frame in the side view, as (z, y) in metres, measured on the side drawing
# (z = (791.5 - u) / 99.31, y = (400 - v) / 99.31 on the props sheet).
SLAT_GAP = 0.045                       # slat centre to bar centre: half a slat plus half a bar


def _back_line(t):
    """A point on the back upright, t = 0 at the lowest back slat, 1 at the highest (just behind the slats)."""
    back = BENCH_SLATS['back']
    a = np.array([back[0][0], back[0][1]])
    b = np.array([back[-1][0], back[-1][1]])
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]])
    if n[0] > 0:
        n = -n                          # point backwards (towards -z)
    return a + (b - a) * t + n * SLAT_GAP


def _rail_y(z):
    """Centre height of the seat rail under the seat slats at depth z, so its top meets the slat undersides."""
    seat = BENCH_SLATS['seat']
    zs = np.array([s[0] for s in seat])[::-1]
    ys = np.array([s[1] for s in seat])[::-1]
    k, c = np.polyfit(zs, ys, 1)                     # the seat slats lie on a gentle slope; extend it to the rail ends
    return float(k * z + c) - BENCH_SLATS['thick'] / 2 - 0.026


def frame_paths():
    up0, up1 = _back_line(-0.1), _back_line(1.05)
    rail = [(z, _rail_y(z)) for z in (0.39, 0.25, 0.05, -0.12, -0.19)]
    return {
        'front_leg': [(0.372, 0.03), (0.338, 0.13), (0.318, 0.25), (0.322, 0.38), (0.334, 0.47)],
        'arm_post': [(0.334, 0.44), (0.337, 0.58), (0.340, 0.735)],
        'rear_leg': [(-0.292, 0.03), (-0.262, 0.16), (-0.228, 0.30), (-0.205, 0.40), tuple(up0)],
        'upright': [tuple(up0), tuple(_back_line(0.5)), tuple(up1),
                    (up1[0] - 0.008, up1[1] + 0.04), (up1[0] - 0.035, up1[1] + 0.062), (up1[0] - 0.062, up1[1] + 0.048),
                    (up1[0] - 0.066, up1[1] + 0.022), (up1[0] - 0.048, up1[1] + 0.010)],
        'rail': rail,
        'arm': [(tuple(_back_line(0.42))[0] + 0.01, 0.735), (0.05, 0.748), (0.22, 0.752), (0.31, 0.742), (0.355, 0.722),
                (0.374, 0.694), (0.366, 0.666), (0.346, 0.652)],
        'brace': [(0.318, 0.215), (0.24, 0.262), (0.10, 0.284), (-0.05, 0.278), (-0.17, 0.250), (-0.245, 0.200)],
    }


def catmull(pts, per=3):
    """A smooth curve through pts: per segments between each pair of points (Catmull-Rom)."""
    P = np.asarray(pts, float)
    if len(P) < 3:
        return P
    ext = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        for s in range(per):
            t = s / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return np.array(out)


def bar_mesh(x, pts2d, wx, wd, per=3, sides=6, caps=True):
    """A cast bar at side position x along a (z, y) centre line, with a rounded section wx (across) by wd (in plane),
    faces wound outward and both ends capped."""
    C = catmull(pts2d, per)
    n = len(C)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0]], -1)
    ang = (np.arange(sides) + 0.5) * 2 * np.pi / sides
    ca, sa = np.cos(ang), np.sin(ang)
    P, centre = [], []
    for i in range(n):
        z = C[i, 0] + N[i, 0] * wd * sa
        y = C[i, 1] + N[i, 1] * wd * sa
        P.append(np.stack([x + wx * ca, y, z], -1))
        centre.append(np.repeat([[x, C[i, 1], C[i, 0]]], sides, 0))
    P = np.concatenate(P)
    centre = np.concatenate(centre)
    F = []
    for i in range(n - 1):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            F += [(a, b, b + sides), (a, b + sides, a + sides)]
    F = np.array(F)
    fc = P[F].mean(1)
    cc = centre[F].mean(1)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    bad = (fn * (fc - cc)).sum(-1) < 0
    F[bad] = F[bad][:, [0, 2, 1]]
    if not caps:
        return P, F
    # end caps, wound away from the bar
    caps = [np.array([x, C[0, 1], C[0, 0]]), np.array([x, C[-1, 1], C[-1, 0]])]
    t0 = np.array([0, T[0, 1], T[0, 0]])
    t1 = np.array([0, T[-1, 1], T[-1, 0]])
    base = len(P)
    P = np.concatenate([P, caps])
    CF = []
    for j in range(sides):
        CF.append((base, j, (j + 1) % sides))
        k = (n - 1) * sides
        CF.append((base + 1, k + j, k + (j + 1) % sides))
    CF = np.array(CF)
    out = np.where(np.arange(len(CF)) % 2 == 0, -1, 1)
    tt = np.where((np.arange(len(CF)) % 2 == 0)[:, None], t0, t1)
    fn = np.cross(P[CF[:, 1]] - P[CF[:, 0]], P[CF[:, 2]] - P[CF[:, 0]])
    bad = (fn * tt).sum(-1) * out < 0
    CF[bad] = CF[bad][:, [0, 2, 1]]
    return P, np.concatenate([F, CF])


def foot_mesh(x, z, wx, length, h):
    """A flared cast foot: a low block, wider and longer at the ground than at the top."""
    b = np.array([[x - wx, 0, z - length / 2], [x + wx, 0, z - length / 2], [x + wx, 0, z + length / 2], [x - wx, 0, z + length / 2]])
    t = b.copy()
    t[:, 1] = h
    t[:, 0] = x + (t[:, 0] - x) * 0.8
    t[:, 2] = z + (t[:, 2] - z) * 0.45
    P = np.concatenate([b, t])
    F = np.array([(4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])
    c = np.array([x, h * 0.3, z])
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    bad = (fn * (P[F].mean(1) - c)).sum(-1) < 0
    F[bad] = F[bad][:, [0, 2, 1]]
    return P, F


def slat_mesh(half, zc, yc, ang, dep, thick):
    """A board from -half to +half along x: rounded long edges, flat ends."""
    t, d = thick / 2, dep / 2
    c = 0.3 * t
    sec = np.array([(-d + c, -t), (d - c, -t), (d, -t + c), (d, t - c), (d - c, t), (-d + c, t), (-d, t - c), (-d, -t + c)])
    R = rot_x(ang)
    ring = lambda x: (np.stack([np.full(8, x), sec[:, 1], sec[:, 0]], -1) @ R.T) + np.array([0, yc, zc])
    P = np.concatenate([ring(-half), ring(half)])
    F = []
    for j in range(8):
        k = (j + 1) % 8
        F += [(j, k, 8 + k), (j, 8 + k, 8 + j)]
    for j in range(1, 7):
        F += [(0, j + 1, j), (8, 8 + j, 8 + j + 1)]
    F = np.array(F)
    fc = P[F].mean(1)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    ref = np.stack([fc[:, 0] * 0.0, np.full(len(fc), yc), np.full(len(fc), zc)], -1)
    side = (fn * (fc - ref)).sum(-1)
    endcap = np.arange(len(F)) >= 16                  # the two flat ends: face out along x
    side[endcap] = fn[endcap, 0] * fc[endcap, 0]
    bad = side < 0
    F[bad] = F[bad][:, [0, 2, 1]]
    return P, F, R


def bolt_mesh(centre, normal, r=0.011, h=0.006, sides=4):
    """A domed bolt head sitting on a surface."""
    n = np.asarray(normal, float)
    n /= np.linalg.norm(n)
    a = np.cross(n, [1.0, 0, 0])
    if np.linalg.norm(a) < 1e-3:
        a = np.cross(n, [0, 1.0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    ang = np.arange(sides) * 2 * np.pi / sides
    ring0 = centre + (np.outer(np.cos(ang), a) + np.outer(np.sin(ang), b)) * r
    ring1 = centre + n * h * 0.6 + (np.outer(np.cos(ang), a) + np.outer(np.sin(ang), b)) * r * 0.75
    top = centre + n * h
    P = np.concatenate([ring0, ring1, [top]])
    F = []
    for j in range(sides):
        k = (j + 1) % sides
        F += [(j, k, sides + k), (j, sides + k, sides + j), (2 * sides, sides + j, sides + k)]
    F = np.array(F)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    bad = (fn * (P[F].mean(1) - centre)).sum(-1) < 0
    F[bad] = F[bad][:, [0, 2, 1]]
    return P, F


def build_bench(f):
    iron = tuple(int(v) for v in sample(f, 'side', 0.05, 0.35, core=3))
    wood = tuple(int(v) for v in sample(f, 'front', 0.44, 0.50, half=0.5))
    sw = Swatches()
    sw.add('iron', shade(iron, 0.92), shade(iron, 1.12))
    sw.add('wood', shade(wood, 0.92), shade(wood, 1.05))
    sw.add('wood_end', shade(wood, 0.8))
    sw.add('bolt', shade(iron, 0.8), shade(iron, 1.3))
    at = swatch_atlas(sw)
    p = FlatPainter(at, sw)
    frame = [q for q in f.d['parts'] if q['name'] == 'end frame'][0]['bounds']
    xc = (frame['x'][0] + frame['x'][1]) / 2               # frame centre line (left side, negative x)
    paths = frame_paths()
    widths = {'front_leg': (0.028, 0.034), 'rear_leg': (0.028, 0.034), 'upright': (0.024, 0.026),
              'rail': (0.030, 0.024), 'arm_post': (0.022, 0.025), 'arm': (0.028, 0.022), 'brace': (0.018, 0.016)}
    outboard = {'arm': 0.045, 'arm_post': 0.045}         # the arm stands just outside the slat ends
    capped = {'upright'}                                   # the scroll ends show; every other bar ends inside another

    for sx in (-1, 1):
        x = sx * abs(xc)
        for name, pts in paths.items():
            wx, wd = widths[name]
            P, F = bar_mesh(x + sx * outboard.get(name, 0.0), pts, wx, wd, 1, 6, caps=name in capped)
            tt = 0.5 + 0.35 * np.clip((P[:, 1] - 0.4) / 0.6, -1, 1)
            p.add('paint', P, F, 'iron', tt)
        for (zf, L) in ((0.375, 0.15), (-0.295, 0.14)):
            P, F = foot_mesh(x, zf, 0.034, L, 0.05)
            p.add('paint', P, F, 'iron', 0.4, smooth=False)
    # slats: run to the outer face of the iron so they visibly rest on it, held by a bolt over each frame
    sl = BENCH_SLATS
    half = abs(xc) + 0.022
    for i, (zc, yc, ang, dep) in enumerate(sl['seat'] + sl['back']):
        P, F, R = slat_mesh(half, zc, yc, ang, dep, sl['thick'])
        tt = 0.5 + 0.45 * np.sin(P[:, 0] * 2.1 + i * 1.7)
        side_f, end_f = F[:16], F[16:]
        p.add('paint', P, side_f, 'wood', tt, smooth=False)
        p.add('paint', P, end_f, 'wood_end', 0.5, smooth=False)
        up = R @ np.array([0, 1.0, 0])
        for sx in (-1, 1):
            c = np.array([sx * abs(xc), yc, zc]) + up * sl['thick'] / 2
            Pb, Fb = bolt_mesh(c, up)
            p.add('paint', Pb, Fb, 'bolt', 0.6)
    return p, at


BUILD = {'bench': build_bench}


def save(pid, out):
    f = Fit(pid)
    p, atlas = BUILD[pid](f)
    name = 'lifeucate_' + pid.replace('-', '') + '_v3'
    path = os.path.join(out, pid + '.glb')
    info = write_glb_nodes(path, [(pid.replace('-', '_'), p.mesh, (0, 0, 0))], atlas.render(), name,
                           {'source': 'lifeucate/paint/refs/props-views.png', 'method': 'lifeucate/paint/props3.py'})
    pos = np.concatenate([np.concatenate(g['pos']) for g in p.mesh.groups.values()])
    info['size'] = [round(float(v), 2) for v in pos.max(0) - pos.min(0)]
    return info


if __name__ == '__main__':
    pid = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    print(pid, json.dumps(save(pid, out)))
