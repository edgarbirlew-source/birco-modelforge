"""Cabin furniture sized from the cabin's own stations: two bucket seats, a dash with a gauge cluster (gauge faces
are their own part so they can glow at night), a steering wheel on its column, a gear shifter on the sill, and a roll
bar behind the seats. Every piece is clipped to the cabin's free space (the cabin cavity shrunk by a clearance), so
it stands on the floor / meets the walls a set clearance away: attached, never through the body.

cab = dict(floor_z, seat_x, seat_y (abs), dash_x, dash_z, wheel_y (signed: driver side), roof_z, rear_x, half_w)
"""
import numpy as np, trimesh
import manifold3d as mf


def _box(lo, hi):
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())


def seat(cx, cy, fz, seg=12):
    """Bucket seat: shell of a rounded cushion + reclined back with side bolsters, on two runners."""
    cush = mf.Manifold.hull(mf.Manifold.sphere(1.0, seg).scale([6.5, 7.6, 1.8]).translate([cx + 1.0, cy, fz + 2.6])
                            + mf.Manifold.sphere(1.0, seg).scale([6.0, 8.0, 1.0]).translate([cx + 1.0, cy, fz + 1.6]))
    back = mf.Manifold.hull(mf.Manifold.sphere(1.0, seg).scale([1.8, 8.0, 1.0]).translate([cx - 6.0, cy, fz + 3.5])
                            + mf.Manifold.sphere(1.0, seg).scale([1.6, 7.0, 1.0]).translate([cx - 9.8, cy, fz + 19.0]))
    bol = mf.Manifold.hull(mf.Manifold.sphere(1.0, seg).scale([4.0, 1.5, 2.5]).translate([cx - 4.0, cy + 7.0, fz + 6.0])
                           + mf.Manifold.sphere(1.0, seg).scale([2.0, 1.4, 2.0]).translate([cx - 8.0, cy + 6.5, fz + 15.0]))
    s = cush + back + bol + bol.mirror([0, 1, 0]).translate([0, 2 * cy, 0])
    hollow = mf.Manifold.hull(mf.Manifold.sphere(1.0, seg).scale([5.0, 5.8, 1.0]).translate([cx + 1.5, cy, fz + 4.4])
                              + mf.Manifold.sphere(1.0, seg).scale([1.0, 5.4, 1.0]).translate([cx - 7.6, cy, fz + 19.5]))
    s = s - hollow
    for dy in (-4.0, 4.0):
        s = s + _box([cx - 7.0, cy + dy - 0.6, fz - 2.0], [cx + 6.0, cy + dy + 0.6, fz + 1.7])
    return s


def dash(cab):
    x0 = cab['dash_x']; hw = cab['half_w']; z = cab['dash_z']
    top = _box([x0, -hw, z - 3.0], [x0 + 9.0, hw, z + 2.2])
    lip = mf.Manifold.hull(mf.Manifold.cylinder(height=2 * hw, radius_low=1.6, circular_segments=12).rotate([90, 0, 0]).translate([x0 + 0.5, hw, z + 1.0])
                           + mf.Manifold.cylinder(height=2 * hw, radius_low=1.6, circular_segments=12).rotate([90, 0, 0]).translate([x0 + 3.0, hw, z + 1.2]))
    console = _box([x0 - 1.0, -4.0, cab['floor_z'] - 1.0], [x0 + 6.0, 4.0, z - 2.5])
    d = top + lip + console
    # gauge pods: five round recesses facing the driver (the faces are their own part)
    pods = []; yw = cab['wheel_y']
    for k, (dy, dz, r) in enumerate(((0.0, 0.6, 2.0), (-4.2, 0.4, 1.6), (4.2, 0.4, 1.6), (-7.6, 0.2, 1.2), (7.6, 0.2, 1.2))):
        c = np.array([x0 - 0.6, yw + dy, z + dz])
        cup = mf.Manifold.cylinder(height=2.4, radius_low=r, circular_segments=16).rotate([0, 90, 0]).translate((c - [0.2, 0, 0]).tolist())
        d = d - cup
        pods.append((c, r))
    return d, pods


def gauges(pods, clear=0.06):
    """Gauge faces: thin discs at the bottom of each pod (their own part: dial texture, they glow at night)."""
    out = None
    for c, r in pods:
        g = mf.Manifold.cylinder(height=0.12, radius_low=r - clear, circular_segments=16).rotate([0, 90, 0]).translate([c[0] + 2.2 - 0.12 - clear, c[1], c[2]])
        out = g if out is None else out + g
    return out


def steering(cab, seg=16):
    yw = cab['wheel_y']; c = np.array([cab['dash_x'] - 6.0, yw, cab['dash_z'] - 1.0])
    ring = mf.Manifold.revolve(mf.CrossSection.circle(0.45, 8).translate([7.0, 0.0]), circular_segments=seg)
    hub = mf.Manifold.cylinder(height=1.0, radius_low=1.3, circular_segments=12).translate([0, 0, -0.5])
    sp = None
    for k in range(3):
        a = np.pi / 2 + 2 * np.pi * k / 3
        b = mf.Manifold.cube([6.6, 0.9, 0.35], True).translate([3.6, 0, 0]).rotate([0, 0, np.degrees(a)])
        sp = b if sp is None else sp + b
    L = (6.0 - 0.25) / np.sin(np.radians(75)); col = mf.Manifold.cylinder(height=L, radius_low=0.7, circular_segments=10).translate([0, 0, -L])   # ends at the dash face
    w = (ring + hub + sp + col).rotate([0, -75, 0]).translate(c.tolist())     # wheel plane leans back towards the driver
    return w


def shifter(cab):
    """Gate box on the right sill with a chrome lever and knob (GT40: shifter on the right-hand sill)."""
    y = np.sign(cab['wheel_y']) * cab['sill_y']; x = cab['seat_x'] + 3.0; z0 = cab['floor_z']     # outboard sill, driver's side
    box = _box([x - 3.0, y - 2.0, z0 - 1.0], [x + 3.0, y + 2.0, z0 + 7.0])
    lever = mf.Manifold.cylinder(height=7.0, radius_low=0.3, circular_segments=8).rotate([-12, 0, 0]).translate([x, y, z0 + 7.0 + 0.15])   # stands on the gate, clear of it (the tilt drops one edge 0.06 in)
    knob = mf.Manifold.sphere(0.9, 12).translate([x, y + 1.46, z0 + 14.0])
    return box, lever + knob


def rollbar(cab, seg=10):
    xh = cab['rear_x'] + 1.2; yh = cab['seat_y'] + 5.5; zt = cab['roof_z'] - 3.0; r = 0.7; zf = cab['floor_z'] - 2.0
    p = None
    for sy in (-1, 1):
        q = mf.Manifold.cylinder(height=zt - zf, radius_low=r, circular_segments=seg).translate([xh, sy * yh, zf]) + mf.Manifold.sphere(r, seg).translate([xh, sy * yh, zt])
        p = q if p is None else p + q
    p = p + mf.Manifold.cylinder(height=2 * yh, radius_low=r, circular_segments=seg).rotate([-90, 0, 0]).translate([xh, -yh, zt])
    brace = _capsule((xh, yh, zt), (xh, -yh, zf + 6.0), r * 0.8, seg)
    return p + brace


def _capsule(a, b, r, seg=8):
    return mf.Manifold.hull(mf.Manifold.sphere(r, seg).translate(list(map(float, a))) + mf.Manifold.sphere(r, seg).translate(list(map(float, b))))


def build(cab, core):
    """All cabin parts clipped to the cabin core. Returns {name: manifold}."""
    out = {}
    seats = seat(cab['seat_x'], cab['seat_y'], cab['floor_z']) + seat(cab['seat_x'], -cab['seat_y'], cab['floor_z'])
    out['seats'] = seats ^ core
    d, pods = dash(cab); out['dash'] = d ^ core
    out['gauges'] = gauges(pods) ^ core
    out['steering'] = steering(cab) ^ core
    box, lever = shifter(cab); out['shifter'] = box ^ core; out['shifter_lever'] = lever ^ core
    out['rollbar'] = rollbar(cab) ^ core
    return out
