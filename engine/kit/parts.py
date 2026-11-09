"""Parametric kit parts, all BIRCO-made geometry (no third-party mesh): tyres, dually rims, roof light bar, lift
hardware. Every function returns triangle meshes as {material: (V float32 (n,3), F uint32 (m,3))} in the part's local
frame. Units metres, +Y up, nose -Z, wheel axis along X."""
import math
import numpy as np


def _merge(dst, mat, v, f):
    if mat in dst:
        v0, f0 = dst[mat]; dst[mat] = (np.vstack([v0, v]), np.vstack([f0, f + len(v0)]))
    else:
        dst[mat] = (np.asarray(v, np.float32), np.asarray(f, np.uint32))
    return dst


def lathe(profile, seg=64, radfn=None, x0=0.0):
    """surface of revolution about the X axis. profile = [(x, r), ...] open polyline. radfn(i_profile, theta) -> dr"""
    P = len(profile); th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = np.zeros((P * seg, 3), np.float32)
    for i, (x, r) in enumerate(profile):
        rr = r + (radfn(i, th) if radfn else 0.0)
        V[i * seg:(i + 1) * seg] = np.stack([np.full(seg, x + x0), rr * np.cos(th), rr * np.sin(th)], 1)
    F = []
    for i in range(P - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg; c, d = a + seg, b + seg
            F += [(a, c, b), (b, c, d)]
    return V, np.array(F, np.uint32)


def tyre(radius, width, rim_radius, seg=72, lugs=30, lug_depth=0.012, x0=0.0):
    """all-terrain style tyre: rounded shoulders, lug blocks staggered on the two tread halves"""
    w2 = width / 2; sh = min(0.035, 0.18 * width)     # shoulder radius
    prof = [(-w2 * 0.92, rim_radius), (-w2, rim_radius + 0.25 * (radius - rim_radius)), (-w2, radius - sh * 1.4),
            (-w2 + sh * 0.3, radius - sh * 0.4), (-w2 + sh, radius), (-w2 * 0.35, radius), (0.0, radius),
            (w2 * 0.35, radius), (w2 - sh, radius), (w2 - sh * 0.3, radius - sh * 0.4), (w2, radius - sh * 1.4),
            (w2, rim_radius + 0.25 * (radius - rim_radius)), (w2 * 0.92, rim_radius)]
    tread_l = {4, 5}; tread_r = {7, 8}

    def rf(i, th):
        ph = (th * lugs / (2 * np.pi)) % 1.0
        if i in tread_l: return np.where(ph < 0.55, 0.0, -lug_depth)
        if i in tread_r: return np.where((ph + 0.5) % 1.0 < 0.55, 0.0, -lug_depth)
        if i == 6: return np.full_like(th, -lug_depth * 0.6)   # centre groove
        return 0.0
    return {'tire': lathe(prof, seg, rf, x0)}


def dually_rim(rim_radius, width, kind, seg=48, x0=0.0, lugs=8):
    """kind: 'front' (hub pilot sticks out), 'rear_outer' (dish faces out), 'rear_inner' (dish faces in).
    Outward is +x in the part frame; the caller mirrors the left side."""
    w2 = width / 2; r = rim_radius; hub = 0.085
    if kind == 'rear_inner':
        dish = -w2 * 0.6
    else:
        dish = w2 * 0.55
    prof = [(-w2, r + 0.012), (-w2 + 0.01, r), (w2 - 0.01, r), (w2, r + 0.012)]          # barrel with bead flanges
    out = {}
    _merge(out, 'rim', *lathe(prof, seg, None, x0))
    face = [(dish, r * 0.98), (dish + 0.01, r * 0.8), (dish + 0.02, r * 0.55), (dish + 0.02, hub + 0.03),
            (dish + (0.07 if kind == 'front' else 0.03), hub), (dish + (0.09 if kind == 'front' else 0.035), 0.02), (dish + (0.095 if kind == 'front' else 0.04), 0.0005)]
    if kind == 'rear_inner':
        face = [(2 * dish - x, rr) for x, rr in face]   # mirror about the dish plane: faces inboard
    _merge(out, 'rim', *lathe(face, seg, None, x0))
    # lug nuts on the bolt circle (hex prisms)
    bc = hub + 0.035; nx = dish + 0.022 if kind != 'rear_inner' else dish - 0.022
    for k in range(lugs):
        a = 2 * np.pi * k / lugs; cy, cz = bc * math.cos(a), bc * math.sin(a)
        hx = lathe([(0.0, 0.0001), (0.0, 0.011), (0.022 if kind != 'rear_inner' else -0.022, 0.011), (0.024 if kind != 'rear_inner' else -0.024, 0.0001)], 6)
        v, f = hx; v = v.copy(); v[:, 0] += nx + x0; v[:, 1] += cy; v[:, 2] += cz
        _merge(out, 'lug', v, f)
    return out


def wheel_assembly(tyre_radius, tyre_width, rim_radius, duals_x, side, front):
    """one wheel node: tyres + rims at duals_x offsets (local x). side -1 = left (outward is -x)."""
    out = {}
    kinds = ['front'] if front else (['rear_inner', 'rear_outer'] if len(duals_x) == 2 else ['rear_outer'])
    order = sorted(duals_x, key=lambda x: abs(x)) if len(duals_x) == 2 else duals_x
    for x, kind in zip(order, kinds):
        t = tyre(tyre_radius, tyre_width, rim_radius, x0=0.0)
        rr = dually_rim(rim_radius, tyre_width * 0.78, kind, x0=0.0)
        for m, (v, f) in list(t.items()) + list(rr.items()):
            v = v.copy()
            if side < 0: v[:, 0] = -v[:, 0]; f = f[:, ::-1]
            v[:, 0] += x
            _merge(out, m, v, f)
    return out


def box(a, b):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    V = np.array([[a[0], a[1], a[2]], [b[0], a[1], a[2]], [b[0], b[1], a[2]], [a[0], b[1], a[2]],
                  [a[0], a[1], b[2]], [b[0], a[1], b[2]], [b[0], b[1], b[2]], [a[0], b[1], b[2]]], np.float32)
    F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [3, 7, 6], [3, 6, 2],
                  [0, 4, 7], [0, 7, 3], [1, 2, 6], [1, 6, 5]], np.uint32)
    return V, F


def lightbar(length, height, depth, cells, skin_y, clearance, station_x):
    """roof light bar in its mount frame: origin = mount point on the roof skin (x = 0), bar centred on x, lens facing -z.
    skin_y = roof-skin heights (relative to the mount point, from ray casts) under the two foot pads (the highest of
    the pad's corner samples, so the pad rests on the skin and nothing sinks into the roof).
    The bar bottom sits `clearance` above the mount point; each bracket runs from the bar down to the skin at its
    station, so the feet touch the roof exactly (no floating, no clipping)."""
    out = {}; L2 = length / 2
    y0 = clearance; y1 = clearance + height
    _merge(out, 'acc_housing', *box([-L2, y0, -depth / 2], [L2, y1, depth / 2]))
    _merge(out, 'acc_lens', *box([-L2 + 0.02, y0 + 0.012, -depth / 2 - 0.004], [L2 - 0.02, y1 - 0.012, -depth / 2]))
    cw = (length - 0.06) / cells
    for i in range(cells):
        x = -L2 + 0.03 + (i + 0.5) * cw
        _merge(out, 'acc_led', *box([x - cw * 0.32, y0 + 0.02, -depth / 2 - 0.009], [x + cw * 0.32, y1 - 0.02, -depth / 2 - 0.004]))
    feet = []
    for sx, fy in zip((-1, 1), skin_y):
        x = sx * station_x
        _merge(out, 'acc_bracket', *box([x - 0.012, fy, -0.03], [x + 0.012, y0, 0.03]))
        _merge(out, 'acc_bracket', *box([x - 0.035, fy, -0.045], [x + 0.035, fy + 0.008, 0.045]))
        feet.append([x, fy, 0.0])
    return out, feet


def lift_block(w, h, d):
    return {'chassis': box([-w / 2, 0, -d / 2], [w / 2, h, d / 2])}
