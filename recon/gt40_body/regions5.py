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

PILLAR_W = 2.6           # A-pillar width between the windshield and side glass openings (inches; Edgar: 2.5-3).
                         # The photo fit asks for the thinnest allowed pillar (it sat on the 2.5 in bound);
                         # 2.6 set so the built pillar (measured on the mesh) stays >= 2.5.

# Greenhouse outline fitted to the photos (fit_greenhouse.py): the windshield and side-glass regions are projected through
# the solved cameras of photos 01, 02, 03, 07 and 08, after a per-photo 2D alignment of the body silhouette around the
# greenhouse (the photos' car is not the spec car's size), and scored against the photos' windshield and side glass
# separately (the body-coloured A-pillar splits the photo's dark glass into the two pieces), so the fit places the
# pillar, not only the glass area. (On the 40.5 in cabin two searches from different starts agreed; the raised cabin
# was refitted from the first G5 outline.) G4 / first G5 values in the comments;
# scores in evidence/gt40_g5/greenhouse_fit.json.
GH = dict(                             # fitted on the raised G5 cabin (body2.CAB5, roof 44.5 in)
    cowl=34.17, cowl_sweep=0.0078,     # windshield base line x = cowl - sweep * y^2   (G4: 32.0, 0.012)
    header=10.88, header_sweep=0.0097, # windshield top line x = header - sweep * y^2  (G4: 9.0, 0.006)
    ws_belt=1.30,                      # windshield's side edge stays this far above the beltline (G4: 0.8)
    sg_belt=0.3, sg_top=3.95,          # side glass from beltline + 0.3 to the roof line - 3.95 (G4: +1.6, -2.6; fit:
                                       # 0.0, raised so the seal clears the body where the door turns under)
    sg_front=18.59, sg_rake=1.44,      # side glass front edge x = front - rake * (z - 30.5)  (G4: 21.0, 1.45)
    sg_xmax=22.6,                      # lowest front corner trimmed here so the seal clears the cowl crease
    sg_rear=-12.2,                     # side glass rear edge (the fit runs it back to -16.5, past the door's rear shut
                                       # line at -13.2; held inside the door)
)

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
    s = np.linspace(0.1, 0.85, 1100); u = np.linspace(0.0, 0.6, 800)
    S, U = np.meshgrid(s, u, indexing='ij'); S, U = S.ravel(), U.ravel()
    P = b.eval(S, U); N = build.surface_normals(b, S, U)
    sel = R['side_glass'](P, N) < 0
    return P[sel]


def side_glass(b):
    zf, zc = b.f['zf'], b.f['zc']; g = GH

    def f(P, N):
        x, z = P[..., 0], P[..., 2]
        return RG.smax(zf(x) + g['sg_belt'] - z, z - (zc(x) - g['sg_top']), x - (g['sg_front'] - (z - 30.5) * g['sg_rake']),
                       g['sg_rear'] - x, x - g['sg_xmax'], RG.facing(np.abs(N), 1, 1, 0.12), k=1.2)
    return f


def build(b):
    R = dict(RG.build(b)); g = GH
    R['side_glass'] = side_glass(b)
    sg = side_glass_samples(b, R); sg = np.r_[sg, sg * [1, -1, 1]]; kd = cKDTree(sg)
    ws0 = R['windshield']

    def windshield(P, N):
        x, y = P[..., 0], np.abs(P[..., 1])
        d, _ = kd.query(P.reshape(-1, 3)); d = d.reshape(x.shape)
        # photo-fitted outline (cowl, header, beltline, facing up) and a pillar of constant width beside the side glass;
        # the plan-view lateral limit is relaxed so the pillar distance decides the edge
        base = RG.smax(x - (g['cowl'] - g['cowl_sweep'] * y ** 2), (g['header'] - g['header_sweep'] * y ** 2) - x,
                       (b.f['zf'](x) + g['ws_belt']) - P[..., 2],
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
