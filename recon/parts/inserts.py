"""Parts that sit inside a pocket (clipped to its free space) and underbody parts (kept a clearance off the skin).

  mesh_panel   black wire-mesh panel set back inside an intake / grille (the wire pattern is an alpha-masked texture
               on a thin plate, so the dark pocket behind shows through the holes)
  slats        louvre / vent slats across a pocket
  tips         exhaust tips standing on the pocket floor, out past the body
  transaxle, under_pipes, mufflers: under the floor, trimmed to sit a clearance off the skin
"""
import numpy as np
import manifold3d as mf


def _slab(ax, lo, hi, big=200.0):
    """Region lo <= ax . X <= hi."""
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax)
    return mf.Manifold.cube([big, big, big], True).trim_by_plane(ax.tolist(), lo).trim_by_plane((-ax).tolist(), -hi)


def mesh_panel(core, ax, rim, setback=1.5, th=0.12):
    return core ^ _slab(ax, rim - setback - th, rim - setback)


def slats(core, ax, rim, along, pitch=0.7, th=0.12, depth=2.2, tilt=35.0, top=0.35, min_area=3.0):
    """Thin plates across the pocket, normal ~ `along` (tilted), from `top` to `depth` below the rim."""
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax); along = np.asarray(along, float); along -= ax * (along @ ax); along /= np.linalg.norm(along)
    n = np.cos(np.radians(tilt)) * along + np.sin(np.radians(tilt)) * ax; n /= np.linalg.norm(n)
    region = core ^ _slab(ax, rim - depth, rim - top)
    bb = np.array(region.bounding_box()).reshape(2, 3); c = bb.mean(0); span = np.linalg.norm(bb[1] - bb[0])
    out = None
    for k in np.arange(-span, span, pitch):
        o = float(c @ n + k)
        p = _slab(n, o, o + th) ^ region
        if p.is_empty(): continue
        p = mf.Manifold.batch_boolean([q for q in p.decompose() if q.surface_area() >= min_area], mf.OpType.Add) if p.surface_area() >= min_area else None
        if p is None or p.is_empty(): continue        # slivers at the pocket's ends are dropped, not left floating
        out = p if out is None else out + p
    return out


def tips(core, ax, rim, centres, r=1.0, wall=0.12, out_len=2.0, seg=24):
    """Exhaust tips: tubes on the pocket floor, along the pocket axis, out past the rim; hollow ends."""
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax); res = None
    bb = np.array(core.bounding_box()).reshape(2, 3)
    for c in centres:
        c = np.asarray(c, float); c = c - ax * (c @ ax)          # in the plane through the origin
        e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        M = np.c_[e1, e2, ax, c]
        lo = float(min(bb[0] @ ax, bb[1] @ ax)) - 1.0
        tube = mf.Manifold.cylinder(height=rim + out_len - lo, radius_low=r, circular_segments=seg).translate([0, 0, lo])
        bore = mf.Manifold.cylinder(height=3.0, radius_low=r - wall, circular_segments=seg).translate([0, 0, rim + out_len - 2.9])
        t = (tube - bore).transform(M)
        res = t if res is None else res + t
    # the part inside the pocket is clipped to the pocket's free space; the part outside stays (it sticks out)
    inside = res ^ _slab(ax, -500.0, rim - 0.4)
    outside = res - _slab(ax, -500.0, rim - 0.4)
    return (inside ^ core) + outside


def _box(lo, hi):
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())


def underbody(shell, rear_axle_x, tail_x, floor_at, track_r, clear=0.06):
    """Transaxle (between the rear wheels), two exhaust pipes and a muffler per side under the rear floor.
    shell: the body grown by `clear` (parts are trimmed by it, so they hang a clearance below the skin)."""
    parts = {}
    xa = rear_axle_x; zf = float(floor_at(xa))
    tx = _box([xa - 10.0, -7.5, zf - 2.1], [xa + 14.0, 7.5, zf + 6.0]) + mf.Manifold.cylinder(height=10.0, radius_low=5.0, circular_segments=20).rotate([0, 90, 0]).translate([xa + 13.0, 0, zf + 2.0])
    parts['transaxle'] = tx - shell
    pipes = None
    for sy in (-1, 1):
        y = sy * 9.0
        pts = [(xa + 30.0, y, float(floor_at(xa + 30.0)) - 0.95), (xa + 10.0, y, float(floor_at(xa + 10.0)) - 0.95),
               (xa - 14.0, sy * 12.0, float(floor_at(xa - 14.0)) - 0.95)]
        for a, b in zip(pts[:-1], pts[1:]):
            p = mf.Manifold.hull(mf.Manifold.sphere(1.0, 12).translate(list(a)) + mf.Manifold.sphere(1.0, 12).translate(list(b)))
            pipes = p if pipes is None else pipes + p
        muff = mf.Manifold.hull(mf.Manifold.sphere(1.0, 16).scale([5.0, 2.6, 1.9]).translate([xa - 18.0, sy * 12.5, float(floor_at(xa - 18.0)) - 1.6]))
        pipes = pipes + muff
    parts['exhaust_under'] = pipes - shell - parts['transaxle']
    return parts
