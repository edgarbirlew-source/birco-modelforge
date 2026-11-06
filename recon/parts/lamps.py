"""Lamp assemblies built inside a lamp bucket (a pocket in the body): reflector, bulb(s), lens, cover.

The frame of a lamp is its bucket: axis `ax` (unit, pointing out of the body), the rim height `rim` (axis . X of the
shallowest rim point), the bucket floor and the free space `core` (the bucket shrunk by a clearance). Every part is
clipped to the core, so each sits a set clearance from the bucket walls: attached, never intersecting.

    headlamp(ctr, ax, rim, floor, core, R)      round reflector of radius R under a clear cover in the opening
    round_lamp(...)                             reflector + bulb(s) behind a lens that fills the opening
All dimensions in inches; the same builders size themselves from the bucket of any vehicle.
"""
import numpy as np
import manifold3d as mf


def _frame(ax):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax)
    e1 = np.cross(ax, [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    return e1, e2, ax


def _place(m, ctr, ax):
    """Map a manifold built along +Z (local) to world: local Z -> ax, origin -> ctr."""
    e1, e2, a = _frame(ax)
    M = np.c_[e1, e2, a, np.asarray(ctr, float)]          # 3x4
    return m.transform(M)


def paraboloid_cavity(R, w_vertex, w_rim, seg=24, n=8):
    """Solid of revolution about +Z: the inside of a paraboloid mirror (vertex at w_vertex, radius R at w_rim),
    extended 1 in above the rim so it cuts cleanly. Returns (manifold, focal w)."""
    f = R ** 2 / (4 * (w_rim - w_vertex)); r = np.linspace(0, R, n)
    prof = [(0.0, w_vertex)] + [(float(q), float(w_vertex + q * q / (4 * f))) for q in r[1:]] + [(R, w_rim + 1.0), (0.0, w_rim + 1.0)]
    cav = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=seg)     # profile (r, w) revolved: w -> z
    return cav, w_vertex + f


def _cyl(r, w0, w1, seg=24):
    return mf.Manifold.cylinder(height=w1 - w0, radius_low=r, circular_segments=seg).translate([0, 0, w0])


def reflector_bulb(ctr, ax, R, w_back, w_rim, core, seg=18, bulb_r=0.4, clear=0.08):
    """Chrome reflector (a dish of radius R, back at w_back, rim at w_rim; local w along ax from ctr) and a bulb on
    its stem near the focus, held at least `clear` off the mirror. Returns (reflector, bulb) manifolds in world space,
    clipped to the core."""
    wv = w_back + 0.25
    cav, wf = paraboloid_cavity(R, wv, w_rim, seg)
    f = wf - wv
    shell = _cyl(R + 0.3, w_back, w_rim, seg) - cav
    refl = _place(shell, ctr, ax) ^ core
    # bulb radius fits under the rim; the bulb centre rises off the focus until it is `clear` off the dish
    bulb_r = float(min(bulb_r, 0.3 * (w_rim - wv), 0.45 * R))
    # the mirror as built: the 8-point profile's chords (they sit a little above the true paraboloid)
    rp = np.linspace(0, R, 8); q = np.linspace(0, R, 400); wq = np.interp(q, rp, wv + rp * rp / (4 * f))
    def gap(h): return float(np.min(np.hypot(q, wq - h))) - bulb_r
    wb = wf
    while gap(wb) < clear: wb += 0.02
    stem_top = wb - bulb_r * 0.7
    bulb = mf.Manifold.sphere(bulb_r, 12).translate([0, 0, wb])
    w_stem = float(np.interp(0.15, q, wq)) + clear                 # stem foot clear of the mirror at the stem's radius
    if stem_top > w_stem + 0.02: bulb = bulb + _cyl(0.14, w_stem, stem_top, 8)        # always on a stem unless it already sits by the mirror
    # the stem meets the mirror at its vertex (`clear` off it): bulb and reflector are separate parts, attached
    return refl, _place(bulb, ctr, ax) ^ core


def lens_disc(ctr, ax, R, w0, w1, core, seg=32):
    return _place(_cyl(R, w0, w1, seg), ctr, ax) ^ core


def halves(m, ctr, along, gap=0.1):
    """Split a lens across a plane through ctr normal to `along` (e.g. z: amber turn signal above, red below)."""
    along = np.asarray(along, float); along = along / np.linalg.norm(along); c = float(np.dot(ctr, along))
    big = 200.0
    up = m.trim_by_plane(along.tolist(), c + gap / 2)
    dn = m.trim_by_plane((-along).tolist(), -(c - gap / 2))
    return up, dn
