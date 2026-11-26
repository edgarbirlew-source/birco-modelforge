# Find the four wheels of a one-piece vehicle model (raw image-to-3D GLB), so the game finish (car_fit.py) needs no
# axle positions or wheel size read off renders by hand. Step 2 of docs/WORK_IN_MODELFORGE.md ("Finish for game" button).
#
# Works in Blender's frame after glTF import (X right, Y long axis, Z up; glTF (x, y, z) -> (x, -z, y)), which is the
# frame car_fit.py takes its numbers in. Pure numpy + trimesh, no Blender, so the app's build can call it first.
#
# Method: the tyres are the only part of a vehicle that reaches the ground. In each half of the length the ground
# contact gives the wheel's fore-aft position; the radius is the circle through the contact that the tread follows and
# that has air just outside its lower half (no body under the wheel centre line).
#
# usage: python3 find_wheels.py model.glb [out.json]   -> {"y_front", "y_rear", "z_axle", "r", "x_in", "ok", "notes"}
#   y_front is the axle at -Y (car_fit.py turns raw -Y into the nose). If the model's nose is the other way,
#   swap y_front and y_rear ("--nose +y").
import sys, json
import numpy as np
import trimesh


def load_points(path):
    s = trimesh.load(path, force='scene')
    pts = []
    for name in s.graph.nodes_geometry:
        T, g = s.graph[name]
        geom = s.geometry[g]
        if not hasattr(geom, 'vertices') or len(geom.vertices) == 0: continue
        v = trimesh.transform_points(np.asarray(geom.vertices, float), T)
        if hasattr(geom, 'faces') and len(geom.faces):  # sample the surface too, so big flat triangles still count
            n = int(min(200000, max(2000, len(geom.faces) * 2)))
            sp, _ = trimesh.sample.sample_surface_even(geom, n, seed=1) if len(geom.faces) < 400000 else (geom.vertices[:0], None)
            v = np.vstack([v, trimesh.transform_points(np.asarray(sp, float), T)]) if len(sp) else v
        pts.append(v)
    g = np.vstack(pts)
    return np.c_[g[:, 0], -g[:, 2], g[:, 1]]  # glTF -> Blender


def axle(P, L, zmin, H):
    """Wheel centre y and radius for one wheel. P = outer points of one corner of the car.
    Side view: the lowest point in each thin fore-aft column traces the tyre's lower half, a circle sitting on the
    ground, from the contact outwards until the body (sill, bumper, mud flap) takes over. At height h above the ground
    at distance d from the contact, r = (d^2 + h^2) / (2 h)."""
    low = P[P[:, 2] < zmin + 0.015 * H]
    if len(low) < 5: return None
    yc = float(np.median(low[:, 1]))
    step = L / 500.0
    near = P[np.abs(P[:, 1] - yc) < 0.25 * L]
    col = np.floor((near[:, 1] - yc) / step).astype(int)
    bottom = {}
    for c, z in zip(col, near[:, 2]):
        if c not in bottom or z < bottom[c]: bottom[c] = z
    rs = []
    for sgn in (1, -1):
        prof = []; k = 1; miss = 0
        while k < 0.25 * L / step:
            c = sgn * k
            if c in bottom: prof.append(((k + 0.5) * step, bottom[c] - zmin)); miss = 0
            else:
                miss += 1
                if miss > 2: break
            k += 1
        if len(prof) < 12: continue
        d, h = np.array(prof).T
        h = np.maximum.accumulate(h)                     # a dip under the tyre (bad sample) cannot lower the profile
        # the tyre profile keeps getting steeper; where it flattens or jumps, the body (sill, bumper) has taken over
        w = max(3, len(d) // 40); cut = len(d)
        for i in range(2 * w, len(d) - w):
            before, after = h[i] - h[i - w], h[i + w] - h[i]
            if before > 0.002 * H and (after < 0.5 * before or after > 6 * before + 0.01 * H): cut = i; break
        rs += [(d[i], h[i]) for i in range(cut) if h[i] > 0.01 * H]
    if len(rs) < 4: return None
    d, h = np.array(rs).T
    keep = h > 0.3 * h.max()                         # the flat contact patch says little about the radius
    d, h = d[keep], h[keep]
    r = float(np.sum((d * d + h * h) * h) / np.sum(2 * h * h))   # least squares for d^2 + h^2 = 2 r h
    return yc, r


def find(path, nose='-y'):
    P = load_points(path)
    mn, mx = P.min(0), P.max(0); ext = mx - mn; notes = []
    if ext[0] > ext[1]:
        notes.append('long axis is X, not Y: turn the model 90 degrees about Z before car_fit.py')
    L, H, zmin, cy = ext[1], ext[2], mn[2], (mn[1] + mx[1]) / 2
    hw = max(abs(mn[0]), abs(mx[0]))
    res = {}
    for key, sel in (('neg', P[:, 1] < cy), ('pos', P[:, 1] >= cy)):
        Q = P[sel]; rr = []
        for side in (Q[Q[:, 0] > 0.45 * hw], Q[Q[:, 0] < -0.45 * hw]):  # one wheel at a time, outer part only
            w = axle(side, L, zmin, H)
            if w: rr.append(w)
        a = (float(np.mean([x[0] for x in rr])), float(np.mean([x[1] for x in rr]))) if rr else None
        if a is None or a[1] is None: notes.append(f'no ground contact found in the {key} half'); continue
        res[key] = a
    ok = len(res) == 2
    out = {'ok': ok, 'notes': notes, 'length': float(L), 'height': float(H), 'z_ground': float(zmin)}
    if ok:
        (yn, rn), (yp, rp) = res['neg'], res['pos']
        r = (rn + rp) / 2
        if abs(rn - rp) > 0.25 * r: notes.append(f'front and rear wheel sizes differ ({rn:.3f} vs {rp:.3f}); using each axle\'s own centre height is safer')
        yf, yr = (yn, yp) if nose == '-y' else (yp, yn)
        # x_in: faces nearer the centre line than this are never wheel (car_fit default 0.24 raw units for a ~2 m wide car)
        out.update(y_front=round(yf, 4), y_rear=round(yr, 4), z_axle=round(float(zmin + r), 4), r=round(r, 4),
                   r_front=round(rn if nose == '-y' else rp, 4), r_rear=round(rp if nose == '-y' else rn, 4),
                   x_in=round(0.3 * hw, 4))
    return out


if __name__ == '__main__':
    av = sys.argv[1:]
    if '--nose' in av: i = av.index('--nose'); av = av[:i] + av[i + 2:]
    a = [x for x in av if not x.startswith('--')]
    nose = sys.argv[sys.argv.index('--nose') + 1] if '--nose' in sys.argv else '-y'
    o = find(a[0], nose)
    js = json.dumps(o, indent=1); print(js)
    if len(a) > 1: open(a[1], 'w').write(js)
    sys.exit(0 if o['ok'] else 2)
