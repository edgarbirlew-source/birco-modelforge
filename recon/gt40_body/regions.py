"""Part regions on the curve body: glass, lamps, grille, louvres, vents (level sets, phi < 0 inside).

Each region is a smooth function of the surface point (x, y, z, inches) and its outward normal n. Every region uses
|y|, so the regions are mirror-symmetric. Positions were read from the photos with a projected inch grid
(03b left side at y = 34, 01 front at x = 84, 05 rear at x = -80; scripts in the evidence folder). They are
photo-read estimates on AI stand-in photos, not measurements.

PANEL_LINES are drawn into the paint texture (dark 0.12 in seams), not cut into the geometry.
"""
import numpy as np


def smax(*a, k=0.6):
    """Smooth maximum (rounded intersection corners, k in inches)."""
    a = np.stack(a); m = a.max(0); return m + k * np.log(np.exp((a - m) / k).sum(0))


def se(a, b, ca, cb, ra, rb, p=4.0):
    """Superellipse distance-like field in a 2D projection, scaled to inches (approx.)."""
    q = (np.abs(a - ca) / ra) ** p + (np.abs(b - cb) / rb) ** p
    return (q ** (1 / p) - 1) * min(ra, rb)


def facing(n, axis, sign, thr):
    """< 0 where the normal points along sign*axis by more than thr (scaled to inches)."""
    return (thr - sign * n[..., axis]) * 20.0


def build(b):
    """Return {name: phi(P, N)} for body b (uses its profile curves for the beltline and roof)."""
    zf = b.f['zf']; zc = b.f['zc']; g2 = getattr(b, 'kind', 'G1') == 'G2'; g3 = getattr(b, 'g3', False)
    g6 = getattr(b, 'g6', False)    # G6: deck vents as photos 04 / 05 and the reference sheet: the inner pair sits on the stripe
    stripe_w = getattr(b, 'stripe_half_width', 7.5)

    def windshield(P, N):
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
        xb = 31.5 - 0.010 * y ** 2                       # cowl line (plan view), corners swept back
        xt = 8.5 - 0.006 * y ** 2                        # roof header
        yw = 17.0 + (x - 8.5) / 23.0 * 6.0               # A-pillar inner edge
        if g2: xb, xt, yw = 32.0 - 0.012 * y ** 2, 9.0 - 0.006 * y ** 2, 16.5 + (x - 9.0) / 23.0 * 7.5
        return smax(x - xb, xt - x, y - yw, (zf(x) + 0.8) - z, facing(N, 2, 1, 0.15), k=0.8)

    def side_glass(P, N):
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
        belt = zf(x) + 1.6; top = zc(x) - 2.2
        if g2: belt, top = zf(x) + 0.9, zc(x) - 1.3
        if g3: top = zc(x) - 2.6                         # closed door-cut roof: the roof panel stays painted (|y| < ~16 in)
        xa = 21.0 - (z - 30.5) * 1.45                   # rear edge of the A-pillar (slanted)
        if g2: xa = 25.0 - (z - 30.5) * 1.7
        return smax(belt - z, z - top, x - xa, -12.5 - x, facing(np.abs(N), 1, 1, 0.12), k=0.7)

    def rear_glass(P, N):
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
        if g3:   # two panes either side of the centre stripe, so the stripe runs unbroken over the roof to the tail
            return smax(se(x, y, -24.5, 0, 8.0, 15.5, 6), 33.5 - z, facing(N, 2, 1, 0.2), (stripe_w + 0.8) - y, k=0.6)
        return smax(se(x, y, -24.5, 0, 8.0, 15.5, 6), 33.5 - z, facing(N, 2, 1, 0.2), k=0.6)

    def louvre(cx, cy, rx, ry):
        def f(P, N):
            x, y = P[..., 0], np.abs(P[..., 1])
            return smax(se(x, y, cx, cy, rx, ry, 6), facing(N, 2, 1, 0.4), k=0.3)
        return f

    def front_view(cy, cz, ry, rz, p, xmin, thr=0.15):
        def f(P, N):
            x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
            return smax(se(y, z, cy, cz, ry, rz, p), facing(N, 0, 1, thr), xmin - x, k=0.3)
        return f

    def rear_view(cy, cz, ry, rz, p, thr=0.3):
        def f(P, N):
            x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
            return smax(se(y, z, cy, cz, ry, rz, p), facing(N, 0, -1, thr), x + 70, k=0.3)
        return f

    def side_view(cx, cz, rx, rz, p, thr=0.3):
        def f(P, N):
            x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
            return smax(se(x, z, cx, cz, rx, rz, p), facing(np.abs(N), 1, 1, thr), k=0.3)
        return f

    def side_poly(pts, thr=0.15):
        """Convex polygon in the side view (x, z), on side-facing skin (G7 sail-panel vent)."""
        Q = np.asarray(pts, float); c = Q.mean(0)
        def f(P, N):
            x, z = P[..., 0], P[..., 2]; d = None
            for a, b_ in zip(Q, np.roll(Q, -1, 0)):
                e = b_ - a; n = np.array([e[1], -e[0]]) / np.hypot(*e)
                if n @ (c - a) > 0: n = -n                      # outward normal
                di = (x - a[0]) * n[0] + (z - a[1]) * n[1]
                d = di if d is None else np.maximum(d, di)
            return smax(d, facing(np.abs(N), 1, 1, thr), k=0.3)
        return f

    def hood_vent(P, N):
        x, y = P[..., 0], np.abs(P[..., 1])
        return smax(se(x, y, 36.5, 19.0, 3.2, 0.9, 4), facing(N, 2, 1, 0.3), k=0.2)

    T = dict(taillight=(26.0, 23.0, 2.9, 2.9, 2.0), rear_grille=(15.0, 19.8, 6.4, 4.7, 8.0), exhaust_panel=(0.0, 19.8, 7.0, 5.2, 8.0),
             side_intake=(-18.8, 23.0, 0.85, 4.2, 4.0), roof_scoop=(-27.0, 34.6, 5.2, 1.3, 4.0, 0.15))
    if g2:   # G2 body: Kamm tail panel with a 3 in rounded edge, intake slot inside the side scoop
        T.update(taillight=(24.6, 22.4, 2.9, 2.9, 2.0), rear_grille=(14.2, 18.6, 6.0, 4.4, 8.0), exhaust_panel=(0.0, 18.6, 6.8, 5.0, 8.0),
                 side_intake=(-21.5, 26.0, 1.0, 3.0, 4.0), roof_scoop=(-31.0, 33.2, 4.6, 1.1, 4.0, 0.15))
    tm = getattr(b, 'tail_map', None)
    if tm is not None:   # G7: tail panel refitted to the photos; rear-view features keep their place on the panel
        z0, h0, z1, h1 = tm; k = h1 / h0
        for nm_ in ('taillight', 'rear_grille', 'exhaust_panel'):
            cy, cz, ry, rz, p_ = T[nm_]; T[nm_] = (cy, z1 + (cz - z0) * k, ry, rz * k, p_)
    v7 = getattr(b, 'vents7', None)
    if v7:               # G7: side vents read off photos 03/07 (slot at the front of the scoop, sail-panel wedge)
        T.update(side_intake=v7['slot'])
    tf = getattr(b, 'tail_features', None)
    if tf:               # G7: rear-view features placed and sized from the photos (recon/g7/landmarks.json)
        T.update(tf)
    R = {
        'windshield': windshield,
        'side_glass': side_glass,
        'rear_glass': rear_glass,
        'louvre_outer': louvre(-38.5, 10.4, 3.0, 3.1) if not g3 else louvre(-39.5, 11.6, 3.0, 3.4) if g6 else louvre(-39.5, stripe_w + 8.6, 3.0, 2.4),
        'louvre_inner': louvre(-38.5, 2.7, 3.0, 2.1) if not g3 else louvre(-39.5, 2.85, 3.0, 2.25) if g6 else louvre(-39.5, stripe_w + 3.3, 3.0, 1.9),
        'headlamp': front_view(25.0, 23.4, 6.2, 4.4, 4.0, 64.0, 0.30),
        'driving_lamp': front_view(27.0, 12.2, 2.6, 2.6, 2.0, 66.0, 0.25),
        'grille': front_view(0.0, 9.3, 16.5, 3.3, 8.0, 70.0, 0.25),
        'nose_slot': front_view(20.6, 9.5, 1.15, 3.0, 4.0, 70.0, 0.25),
        'hood_vent': hood_vent,
        'taillight': rear_view(*T['taillight']),
        'rear_grille': rear_view(*T['rear_grille']),
        'exhaust_panel': rear_view(*T['exhaust_panel']),
        'side_intake': side_view(*T['side_intake']),
        'roof_scoop': side_poly(v7['sail']) if v7 else side_view(*T['roof_scoop']),
    }
    return R


# which regions belong to which delivered part / material
PART_OF = {'windshield': 'glass_windshield', 'side_glass': 'glass_side', 'rear_glass': 'glass_rear',
           'louvre_outer': 'rear_louvres', 'louvre_inner': 'rear_louvres', 'headlamp': 'headlamp_covers',
           'driving_lamp': 'driving_lamps', 'grille': 'grille', 'nose_slot': 'grille', 'hood_vent': 'vents',
           'taillight': 'taillights', 'rear_grille': 'rear_grilles', 'exhaust_panel': 'rear_grilles',
           'side_intake': 'vents', 'roof_scoop': 'vents'}


def panel_lines(b):
    """Signed fields whose zero sets are panel seams (drawn into the paint texture)."""
    zf = b.f['zf']

    def door(P, N):
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
        return smax(x - 26.5, -13.2 - x, 9.5 - z, 8.5 - y, k=0.8)

    def front_clam(P, N):      # front body section joins at the door front and across the cowl
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
        return np.where(z < zf(x) + 0.3, x - 27.6, x - (33.0 - 0.010 * y ** 2))

    def rear_clam(P, N):
        x = P[..., 0]; return x + 14.3

    def front_lid(P, N):       # raised centre panel on the front lid
        x, y = P[..., 0], np.abs(P[..., 1])
        return smax(se(x, y, 50.0, 0.0, 15.5, 11.5, 5), facing(N, 2, 1, 0.35), k=0.3)

    return {'door': door, 'front_clam': front_clam, 'rear_clam': rear_clam, 'front_lid': front_lid}
