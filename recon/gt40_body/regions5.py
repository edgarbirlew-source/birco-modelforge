"""G5 regions: G4's regions with a real greenhouse structure (A-pillars) and the lamp layout of the photos.

A-pillars: G4's windshield and side glass met at a corner (no pillar). In G5 the side glass keeps its photo-read
outline (front edge slanted with the windshield rake, top at the roof cut, rear at the door shut line) and the
windshield's lateral edge is held PILLAR_W inches away from it everywhere along its length, so a body-coloured pillar
of constant width runs from the cowl to the roof header on both sides. The roof joins the pillars above the
windshield header and the side glass top.

Each opening has a kind (OPENINGS): a window into the cabin cavity, or a pocket of a given depth (lamp bucket,
intake, vent, grille) with what sits in it.
"""
import numpy as np
from scipy.spatial import cKDTree
from . import regions as RG

PILLAR_W = 2.75          # A-pillar width between the windshield and side glass openings (inches; Edgar: 2.5-3)

#  name: (kind, depth in, insert)   kind window = through the skin into the cabin, pocket = blind hole with a floor
OPENINGS = {
    'windshield':    ('window', 1.4, 'glass'),
    'side_glass':    ('window', 1.4, 'glass'),
    'rear_glass':    ('pocket', 3.0, 'glass'),
    'headlamp':      ('pocket', 6.0, 'headlamp'),
    'driving_lamp':  ('pocket', 4.0, 'driving_lamp'),
    'taillight':     ('pocket', 3.5, 'taillight'),
    'grille':        ('pocket', 6.0, 'mesh'),
    'nose_slot':     ('pocket', 6.0, 'mesh'),
    'rear_grille':   ('pocket', 6.0, 'mesh'),
    'exhaust_panel': ('pocket', 6.0, 'exhaust'),
    'hood_vent':     ('pocket', 6.0, 'slats'),
    'side_intake':   ('pocket', 6.0, 'mesh'),
    'roof_scoop':    ('pocket', 6.0, 'mesh'),
    'louvre_outer':  ('pocket', 6.0, 'slats'),
    'louvre_inner':  ('pocket', 6.0, 'slats'),
}


def side_glass_samples(b, R, step=0.25):
    """Dense points of the (left) side glass region on the surface (for the pillar distance)."""
    from . import build
    s = np.linspace(0.2, 0.75, 900); u = np.linspace(0.05, 0.5, 700)
    S, U = np.meshgrid(s, u, indexing='ij'); S, U = S.ravel(), U.ravel()
    P = b.eval(S, U); N = build.surface_normals(b, S, U)
    sel = R['side_glass'](P, N) < 0
    return P[sel]


def build(b):
    R = dict(RG.build(b))
    sg = side_glass_samples(b, R); sg = np.r_[sg, sg * [1, -1, 1]]; kd = cKDTree(sg)
    ws0 = R['windshield']

    def windshield(P, N):
        x, y = P[..., 0], np.abs(P[..., 1])
        d, _ = kd.query(P.reshape(-1, 3)); d = d.reshape(x.shape)
        # G4 outline (cowl, header, beltline, facing up) and a pillar of constant width beside the side glass;
        # the plan-view lateral limit is relaxed so the pillar distance decides the edge
        base = RG.smax(x - (32.0 - 0.012 * y ** 2), (9.0 - 0.006 * y ** 2) - x, (b.f['zf'](x) + 0.8) - P[..., 2],
                       RG.facing(N, 2, 1, 0.05), k=0.8)
        return RG.smax(base, PILLAR_W - d, k=0.5)

    R['windshield'] = windshield
    # grille and nose slots sit on the flat nose panel: bounded by the panel (x), not by the surface normal
    for name, (cy, cz, ry, rz, p) in {'grille': (0.0, 9.3, 16.5, 3.3, 8.0), 'nose_slot': (20.6, 9.5, 1.15, 3.0, 4.0)}.items():
        R[name] = (lambda cy, cz, ry, rz, p: lambda P, N: RG.smax(RG.se(np.abs(P[..., 1]), P[..., 2], cy, cz, ry, rz, p),
                                                                   (b.x_nose - 0.6) - P[..., 0], k=0.3))(cy, cz, ry, rz, p)
    return R


def taillight_split(P):
    """The round tail lamp is split across its middle: amber turn signal above, red tail / brake lamp below."""
    return P[..., 2] > 22.4
