"""Candidate C6: owner-marked geometry corrections applied to a Candidate C5 build (C5 itself is not changed).
usage: python f350_c6.py C5.glb C6.glb [REPORT.json]
Record frame: x+ passenger, y up (0 = front hub), z+ rear (0 = front axle), metres. Evidence tags as in f350_c.py:
M = two photos, M1 = one photo on a known surface, P = published, I = inferred.

1. Windshield. The C5 glass top corners sat at (+-0.834, 1.448, 1.27). The G3 marks windshield_top_corner
   (+-0.678, 1.4475, 1.148) and windshield_base_corner (+-0.823, 1.017, 0.696) are two-view (M) and match the seal
   line in both photos; the roof lights (M) sat 10-11 cm behind theirs. So the whole upper cab front (pillars, header,
   roof front, glass, door-glass front edges) is moved forward by a smooth field that is zero at the cowl and fades
   out over the roof before the B-pillar (front_window_rear_top, M, is unchanged). On top of that the windshield,
   header and cowl get horizontal (plan) curvature: the centre sits SAG ahead of the A-pillars. The photos fit a
   2 cm header crown well; the plan sag fits 0-10 cm equally well, so SAG = 5 cm is inferred (I).
   The glass is rebuilt on the moved body: rounded-corner outline through the measured corners, a black urethane
   seal around it that laps the pillars, roof edge and cowl, and two parked wipers placed from photo A (M1).
2. Front flares: kept as traced; the fender's missing lower rear corner is restored under the flare's rear leg,
   so the leg terminates on body skin instead of hanging free with a see-through gap.
3. Roof lights: moved onto their three two-view marks and seated on the moved roof.
4. Cab/shell: the full-width black frame that filled the gap between cab and shell is removed; the cab keeps a small
   third brake light on its back panel (I). The shell is not moved (C5 seat kept).
5. Mirrors: rebuilt from points triangulated in both photos (mirror arms meet a door-mounted foot).
6. Headlight surroundings (lamp_area): old fascia corner pulled behind the bumper, bumper deck upstand under each lamp,
   fender closing panel between lamp wrap and flare, hidden lamp housing lowered out of the fender top.
"""
import sys, os, json
import numpy as np, trimesh, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import parts as P
from f350_c import MAT, paint, finish, clean, mat

ROOT = os.path.join(HERE, '..', '..')
REC = json.load(open(os.path.join(ROOT, 'evidence/whole_truck_g3/f350_object_g3.json')))
TR6 = json.load(open(os.path.join(ROOT, 'evidence/f350_correction/c6/trace_c6.json')))['points']
CAM = REC['cameras']
RP = lambda k: np.array(REC['points'][k]['xyz_m'], float)
TP = lambda k: np.array(TR6[k]['xyz_m'], float)

RAKE = float(os.environ.get('C6_RAKE', '0.122'))   # M: model top corner z 1.270 -> marked 1.148
SAG = float(os.environ.get('C6_SAG', '0.05'))      # I: plan curvature at the centre (photos fit 0-0.10)
CROWN = 0.02                                       # M (fit to the seal line in both photos, 2-3 px)
# deformation profile (defaults reproduce C6 byte for byte; C8 passes gentler values, see docs/F350_DEFECTS.md)
SAG_Y0 = float(os.environ.get('C6_SAG_Y0', '0.99'))       # height where the plan curvature starts
SAG_BAND = float(os.environ.get('C6_SAG_BAND', '0.06'))   # height over which the plan curvature ramps in above the cowl
FADE_Z = float(os.environ.get('C6_FADE_Z', '0.10'))       # length over which the move fades in behind the hood
REF_X = float(os.environ.get('C6_REFINE_X', '0.97'))      # refine out to this |x| before deforming
REF_L = float(os.environ.get('C6_REFINE_L', '0.12'))      # longest edge allowed in the refined region
FOLD_SAFE = os.environ.get('C6_FOLD_SAFE') == '1'          # remove folds the move creates (engine/hardsurface/deform.py)
TOPC, BASEC = RP('windshield_top_corner'), RP('windshield_base_corner')
MAT['seal'] = mat('trim_black_satin', (0.03, 0.03, 0.032), 0.0, 0.55)
MAT['glass'] = mat('glass_tinted', (0.10, 0.12, 0.14), 0.0, 0.05, alpha=0.55)
REPORT = {}


def ss(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def field(V):
    """forward (-z) displacement of the upper cab front: rake correction + plan curvature"""
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    t = np.clip((y - BASEC[1]) / (TOPC[1] - BASEC[1]), 0, 1)
    zm = 0.696 + 0.574 * t                                      # C5 pillar line (glass edge) at that height
    w = 1 - ss((z - zm - 0.03) / np.maximum(1.74 - zm - 0.03, 1e-3))   # full in front of the pillar line, 0 by z 1.74
    w = w * ss((z - 0.45) / FADE_Z)                               # nothing at or ahead of the hood's rear edge moves
    sag = SAG * np.clip(1 - (x / 0.95) ** 2, 0, 1) * ss((y - SAG_Y0) / SAG_BAND)
    return -(RAKE * t + sag) * w


def refine(m, region, L):
    """conforming longest-edge bisection inside a region (both faces of a split edge are split: no cracks)"""
    V = [tuple(v) for v in np.asarray(m.vertices)]; F = [list(f) for f in np.asarray(m.faces)]
    for _ in range(12):
        Va = np.array(V); Fa = np.array(F); c = Va[Fa].mean(1)
        e = np.stack([Fa[:, [0, 1]], Fa[:, [1, 2]], Fa[:, [2, 0]]], 1)
        ln = np.linalg.norm(Va[e[:, :, 0]] - Va[e[:, :, 1]], axis=2)
        todo = np.where(region(c) & (ln.max(1) > L))[0]
        if not len(todo): break
        emap = {}
        for fi, f in enumerate(F):
            for k in range(3):
                emap.setdefault(tuple(sorted((f[k], f[(k + 1) % 3]))), []).append(fi)
        used = set(); newF = {}
        for fi in todo:
            if fi in used: continue
            k = int(np.argmax(ln[fi])); a, b = F[fi][k], F[fi][(k + 1) % 3]
            fs = emap[tuple(sorted((a, b)))]
            if any(g in used for g in fs): continue
            V.append(tuple((np.array(V[a]) + V[b]) / 2)); mid = len(V) - 1
            for g in fs:
                f = F[g]; i = f.index(a); j = f.index(b); o = 3 - i - j; c3 = f[o]
                if (i + 1) % 3 == j:   # face order ... a, b, c ...
                    newF[g] = [[a, mid, c3], [mid, b, c3]]
                else:
                    newF[g] = [[b, mid, c3], [mid, a, c3]]
                used.add(g)
        F2 = []
        for fi, f in enumerate(F):
            F2 += newF.get(fi, [f])
        F = F2
    out = trimesh.Trimesh(np.array(V), np.array(F), process=False)
    if hasattr(m.visual, 'material'): out.visual = trimesh.visual.TextureVisuals(material=m.visual.material)
    return out


def corner_pins(V, r=float(os.environ.get('C6_PIN_R', '0.08'))):
    """skin vertices around the four two-view windshield corners (in x, y, before the move): they keep the full move,
    so relaxing folds never pulls the glass corners off the photo marks"""
    pin = np.zeros(len(V), bool)
    for c in (TOPC, BASEC):
        for s in (1, -1):
            pin |= np.hypot(V[:, 0] - s * c[0], V[:, 1] - c[1]) < r
    return pin & (V[:, 2] < 1.45)


def glass_footprint(V):
    """vertices under the windshield glass and seal (front skin inside the outline + 3 cm): they keep the full move,
    so the glass, which is draped on this skin, stays on the photo marks while folds are relaxed elsewhere"""
    from shapely import contains_xy
    poly = outline().buffer(0.03)
    t = np.clip((V[:, 1] - BASEC[1]) / (TOPC[1] - BASEC[1]), 0, 1); zm = 0.696 + 0.574 * t
    return contains_xy(poly, V[:, 0], V[:, 1]) & (V[:, 2] < zm + 0.06 - RAKE * t)


def cab_region(c):
    return (c[:, 1] > 0.98) & (c[:, 2] > 0.50) & (c[:, 2] < 1.45) & (np.abs(c[:, 0]) < REF_X)   # where the plan curvature must show


def ray(cid, px):
    c = CAM[cid]; K = np.array([[c['f_px'], 0, c['cx']], [0, c['f_px'], c['cy']], [0, 0, 1.]])
    Rm, _ = cv2.Rodrigues(np.array(c['r'])); t = np.array(c['t'])
    o = -Rm.T @ t; d = Rm.T @ np.linalg.solve(K, [px[0], px[1], 1.]); return o, d / np.linalg.norm(d)


# ---------------------------------------------------------------- windshield
def outline():
    from shapely.geometry import Polygon
    xb, yb = BASEC[0], BASEC[1] + 0.008   # glass base just above the cowl skin
    xt, yt = TOPC[0], TOPC[1]
    top = [(x, yt + CROWN * (1 - (x / xt) ** 2)) for x in np.linspace(xt, -xt, 41)]
    poly = Polygon([(xb, yb)] + top + [(-xb, yb)])
    return poly.buffer(-0.06, join_style=1).buffer(0.06, join_style=1)   # rounded corners r 6 cm (I)


def drape(poly, body, off, L=0.04):
    """mesh an (x, y) outline (boundary every L/2, interior grid every L, Delaunay, faces kept inside) and lay it on
    the body skin, `off` in front of it (along -z)"""
    from scipy.spatial import Delaunay
    from shapely.geometry import Point
    from shapely import contains_xy
    rings = [poly.exterior] + list(poly.interiors)
    pts = []
    for r in rings:
        n = max(8, int(r.length / (L / 2)))
        pts += [r.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n, endpoint=False)]
    x0, y0, x1, y1 = poly.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1, L), np.arange(y0, y1, L * 0.866)); gx[1::2] += L / 2
    g = np.c_[gx.ravel(), gy.ravel()]
    inner = poly.buffer(-L * 0.35)
    g = g[contains_xy(inner, g[:, 0], g[:, 1])] if not inner.is_empty else g[:0]
    v = np.r_[np.array(pts), g]
    tri = Delaunay(v).simplices
    c = v[tri].mean(1); f = tri[contains_xy(poly, c[:, 0], c[:, 1])]
    v3 = np.c_[v, np.zeros(len(v))]
    I = trimesh.ray.ray_triangle.RayMeshIntersector(body)
    o = np.c_[v3[:, 0], v3[:, 1], np.full(len(v3), -2.0)]
    loc, ir, _ = I.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=True)
    z = np.full(len(v3), np.nan)
    for p, k in zip(loc, ir):
        if p[2] > 0.45 and (np.isnan(z[k]) or p[2] < z[k]): z[k] = p[2]
    assert not np.isnan(z).any(), 'glass outline leaves the body skin'
    v3[:, 2] = z - off
    return trimesh.Trimesh(v3, f, process=False)


def windshield(body):
    poly = outline()
    glass = drape(poly, body, 0.007)
    glass.fix_normals()
    if glass.face_normals[:, 2].mean() > 0: glass.invert()          # face forward/up
    glass = paint(P.solidify(glass, 0.005), 'glass')
    ring = poly.buffer(0.022, join_style=1).difference(poly.buffer(-0.006, join_style=1))
    seal = drape(ring, body, 0.011, L=0.024); seal.fix_normals()
    if seal.face_normals[:, 2].mean() > 0: seal.invert()
    seal = paint(P.solidify(seal, 0.004), 'seal')
    REPORT['windshield'] = dict(top_corner=TOPC.tolist(), base_corner=BASEC.tolist(), crown=CROWN, sag=SAG, rake=RAKE,
                                glass_area_m2=round(float(poly.area), 3))
    return glass, seal


def wipers(glass, body):
    """parked blades on the glass, from photo A pixels (M1 on the rebuilt glass); arms to pivots on the cowl (I)"""
    I = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.util.concatenate([glass, body]))
    def on_glass(px):
        o, d = ray('A', px); loc, _, _ = I.intersects_location([o], [d])
        assert len(loc), f'wiper pixel {px} misses the cab'
        return loc[np.argmin(np.linalg.norm(loc - o, axis=1))]
    out = []; rec = {}
    for name, (a, b) in {'passenger': ((1375, 357), (1525, 352)), 'driver': ((1548, 347), (1704, 366))}.items():
        A, B = on_glass(a), on_glass(b)
        B = A + (B - A) / np.linalg.norm(B - A) * 0.56          # P: 22 in blades; photo A shows the outboard part of each
        n = np.array([0, 0.70, -0.71]); n /= np.linalg.norm(n)
        A, B = A + n * 0.016, B + n * 0.016                     # blade spine 16 mm off the glass
        u = (B - A) / np.linalg.norm(B - A); s = np.cross(n, u)
        corners = [A + s * 0.011, A - s * 0.011, B + s * 0.011, B - s * 0.011]
        blade = P.hull(np.r_[corners, [c - n * 0.013 for c in corners]])
        mid = (A + B) / 2; piv = np.array([A[0] if name == 'passenger' else B[0] * 0.25, 1.005, 0.0])
        piv[2] = float(np.interp(piv[0], [-1, 1], [0.62, 0.62]))   # cowl pivot line z (I)
        arm = P.tube([piv + [0, 0.03, 0], (piv + mid) / 2 + n * 0.02, mid + n * 0.012], 0.008, sections=10, smooth=2)
        cap = trimesh.creation.cylinder(0.018, 0.03, sections=16); cap.apply_translation(piv + [0, 0.015, 0])
        out += [paint(blade, 'trim'), paint(arm, 'trim'), paint(cap, 'trim')]
        rec[name] = dict(blade=[A.round(3).tolist(), B.round(3).tolist()], length_m=round(float(np.linalg.norm(B - A)), 3), pivot=piv.round(3).tolist())
    REPORT['wipers'] = rec
    return out


# ---------------------------------------------------------------- mirrors
def mirror(side):
    """tow mirror from photo marks: head (G3 rear marks M, inner face TP M), arms (M), door foot (M + I)"""
    tr, br = RP('mirror_head_top_rear'), RP('mirror_head_bottom_rear')
    hi_u, hi_b = TP('mirror_head_inner_upper'), TP('mirror_head_inner_bottom')
    au, al = TP('mirror_arm_door_upper'), TP('mirror_arm_door_lower')
    xi = (hi_u[0] + hi_b[0]) / 2; zr = (tr[2] + br[2]) / 2; zf = zr - 0.16      # head depth 16 cm (inner marks z 0.845-0.864)
    yt, yb = tr[1], min(br[1], hi_b[1])
    xo_t, xo_b = tr[0], br[0]
    head_pts = [[xi, yt, zf + 0.03], [xi, yt, zr], [xo_t, yt, zf + 0.03], [xo_t, yt, zr],
                [xi, yb, zf], [xi, yb, zr], [xo_b, yb, zf], [xo_b, yb, zr]]
    head = paint(P.round_hull(head_pts, 0.02), 'trim')
    out = [head]
    gy = [(yt - 0.025, yb + 0.14), (yb + 0.13, yb + 0.03)]       # upper flat glass, lower convex glass (photo A)
    for y0, y1 in gy:
        g = [[xi + 0.015, y0, zr + 0.001], [xo_t - 0.012, y0, zr + 0.001], [xi + 0.015, y1, zr + 0.001], [xo_b - 0.012, y1, zr + 0.001]]
        out.append(paint(P.hull(np.r_[g, [p + np.array([0, 0, 0.004]) for p in g]]), 'chrome'))
    for y in (yb + 0.05, yb + 0.09):                             # two clearance-lamp strips on the head's outer front (photo B)
        s = [[xo_b - 0.04, y, zf + 0.012], [xo_b - 0.004, y, zf + 0.03], [xo_b - 0.04, y + 0.012, zf + 0.012], [xo_b - 0.004, y + 0.012, zf + 0.03]]
        out.append(paint(P.hull(np.r_[s, [p + np.array([0.0, 0, -0.004]) for p in s]]), 'amber'))
    for a, yh in ((au, hi_u[1]), (al, al[1] - 0.02)):
        out.append(paint(P.tube([a, [(a[0] + xi) / 2, (a[1] + yh) / 2, a[2] + 0.04], [xi + 0.01, yh, zf + 0.06]], 0.017, sections=14, smooth=2), 'trim'))
    foot = [[1.0, al[1] - 0.05, au[2] - 0.07], [1.0, au[1] + 0.03, au[2] - 0.07], [1.0, al[1] - 0.05, au[2] + 0.07], [1.0, au[1] + 0.02, au[2] + 0.05],
            [au[0] + 0.01, au[1] + 0.012, au[2] - 0.02], [au[0] + 0.01, au[1] + 0.012, au[2] + 0.025], [al[0] + 0.01, al[1] - 0.02, al[2] - 0.02], [al[0] + 0.01, al[1] - 0.02, al[2] + 0.025]]
    out.append(paint(P.round_hull(foot, 0.012), 'trim'))
    if side < 0:
        for p in out: p.apply_transform(np.diag([-1, 1, 1, 1]))
    return out



# ---------------------------------------------------------------- headlight surroundings
def strip(top, bot, t):
    """closed strip: columns of (top point, bottom point) in a plane of constant z per column, thickness t toward +z"""
    n = len(top); V = []
    for a, b in zip(top, bot):
        V += [a, b, a + [0, 0, t], b + [0, 0, t]]
    V = np.array(V); F = []
    for i in range(n - 1):
        o, q = 4 * i, 4 * i + 4
        for a, b in ((0, 1), (1, 3), (3, 2), (2, 0)):   # front, bottom, back, top faces of the segment
            F += [[o + a, o + b, q + b], [o + a, q + b, q + a]]
    F += [[0, 2, 3], [0, 3, 1]]; e = 4 * (n - 1); F += [[e, e + 1, e + 3], [e, e + 3, e + 2]]
    m = trimesh.Trimesh(V, F, process=True); m.fix_normals(); return m


def lamp_area(geo, world):
    """item 5: close the openings around each headlight with the parts that own them (no new trim pieces)
    a) old game-body bumper-top plates (y 0.335-0.383) left inside the new bumper poke 4-8 cm ahead of its face at the
       outer ends: those vertices are pulled back to z -0.70, behind the bumper face (nothing removed, no holes).
    b) the bumper's top deck stops 1-3 cm below the lamp and bezel bottom, leaving a slot through to the body 25 cm back:
       the deck is given a rear upstand up to the lamp bottom (bumper material; upstand height I, lamp bottom from C5 M).
    c) between the lamp's side wrap and the flare the fender had no skin (a pocket open down to y 0.35 and, at
       y 0.54-0.56, a see-through hole): a fender closing panel in body paint, set behind the lamp edge and under the
       flare (I: the photos show this area only as shadow)."""
    rep = REPORT.setdefault('headlight_area', {})
    for n in [k for k in geo if k.startswith('body')]:          # a2) old fascia corner ahead of the bumper face: pulled behind it
        m = geo[n][1] if np.allclose(geo[n][0], np.eye(4)) else world(n); v = m.vertices.copy()
        s = (v[:, 1] > 0.33) & (v[:, 1] < 0.40) & (np.abs(v[:, 0]) > 0.88) & (v[:, 2] < -0.70)
        if s.any():
            v[s, 2] = -0.70; m.vertices = v; geo[n] = (np.eye(4), m)
            rep.setdefault('old_fascia_vertices_pulled_back', 0); rep['old_fascia_vertices_pulled_back'] += int(s.sum())
    for sd in ('R', 'L'):                                       # a3) the hidden lamp housing box rose into the fender top's
        ft = world(f'fender_top_{sd}_0'); h = f'light_head_{sd}_1'   # underside by up to 2 cm: its top comes down under it
        m = world(h); vis = m.visual; m = trimesh.Trimesh(m.vertices, m.faces, process=False); m.merge_vertices(digits_vertex=6)
        m.visual = trimesh.visual.TextureVisuals(material=vis.material)
        m = refine(m, lambda c: c[:, 1] > 0.72, 0.03)              # finer only on the top, where it meets the fender
        v = m.vertices.copy(); n0 = 0
        for i in np.where(v[:, 1] > 0.76)[0]:
            hit, _, _ = ft.ray.intersects_location([[v[i, 0], 2.0, v[i, 2]]], [[0, -1, 0]], multiple_hits=True)
            if len(hit) and v[i, 1] > hit[:, 1].min() - 0.003:
                v[i, 1] = hit[:, 1].min() - 0.003; n0 += 1
        m.vertices = v; geo[h] = (np.eye(4), m); rep.setdefault('housing_top_vertices_lowered', {})[sd] = n0
    up = trimesh.util.concatenate([world(k) for k in geo if k.startswith(('light_head_R', 'lamp_surround_R'))])
    bf = trimesh.util.concatenate([world(k) for k in geo if k.startswith('bumper_F')])
    tops, bots = [], []
    for x in np.arange(0.575, 0.951, 0.0125):                    # b)
        ys = np.arange(0.36, 0.50, 0.0025)
        loc, ir, _ = up.ray.intersects_location([[x, y, -3] for y in ys], [[0, 0, 1]] * len(ys), multiple_hits=False)
        if not len(loc): continue
        k = np.argmin(loc[:, 1]); yt, zt = loc[k, 1], loc[k, 2]
        hb, _, _ = bf.ray.intersects_location([[x, yt - 0.002, zt + 0.012]], [[0, -1, 0]], multiple_hits=False)
        if not len(hb) or yt - hb[0][1] < 0.003: continue
        tops.append(np.array([x, yt + 0.001, zt + 0.010])); bots.append(np.array([x, hb[0][1] - 0.006, zt + 0.010]))
    up_R = strip(tops, bots, 0.006)
    rep['deck_upstand'] = dict(x=[round(tops[0][0], 3), round(tops[-1][0], 3)], gap_closed_m=[round(float(min(t[1] - b[1] for t, b in zip(tops, bots)) - 0.007), 3),
                                                                                   round(float(max(t[1] - b[1] for t, b in zip(tops, bots)) - 0.007), 3)])
    pts = [[0.935, 0.405, -0.55], [0.99, 0.405, -0.55], [0.935, 0.405, -0.34], [0.99, 0.405, -0.34],          # c)
           [0.945, 0.585, -0.41], [0.987, 0.57, -0.41], [0.945, 0.585, -0.34], [0.987, 0.57, -0.34]]
    fp_R = P.hull(np.array(pts))
    for sd, sgn in (('R', 1), ('L', -1)):
        M = np.diag([sgn, 1, 1, 1])
        a = up_R.copy().apply_transform(M); a.fix_normals(); geo[f'bumper_F_upstand_{sd}'] = (np.eye(4), paint(a, 'powder'))
        b = fp_R.copy().apply_transform(M); b.fix_normals(); geo[f'body_fender_close_{sd}'] = (np.eye(4), paint(b, 'paint'))
    rep['fender_closing_panel'] = dict(x=[0.935, 0.99], y=[0.405, 0.585], z=[-0.55, -0.34])

# ---------------------------------------------------------------- build
def main(src, dst, rep=None):
    s = trimesh.load(src); sc = trimesh.Scene()
    geo = {}
    for n in s.graph.nodes_geometry:
        T, g = s.graph[n]; geo[n] = (T, s.geometry[g].copy())
    world = lambda n: geo[n][1].copy().apply_transform(geo[n][0])
    changed = {}

    # 1. windshield region: refine, move, rebuild glass
    for n in list(geo):
        if n.startswith(('body', 'window_frames', 'cab_glass')):
            m = world(n); vis = m.visual
            if n.startswith('cab_glass'):   # old windshield + its glass-material frame strips go
                keep = [c for c in m.split(only_watertight=False)
                        if not (np.abs(c.centroid[0]) < 0.87 and c.bounds[0][2] > 0.6 and c.bounds[1][2] < 1.33 and c.bounds[0][1] > 1.05)]
                m = trimesh.util.concatenate(keep); m.visual = vis
            if not n.startswith('cab_glass'):   # weld first, so a split edge is shared by both its faces (no cracks)
                m = trimesh.Trimesh(m.vertices.copy(), m.faces.copy(), process=False); m.merge_vertices(digits_vertex=6)
                m.visual = trimesh.visual.TextureVisuals(material=vis.material); m = refine(m, cab_region, REF_L)
            D = np.c_[np.zeros((len(m.vertices), 2)), field(m.vertices)]
            if FOLD_SAFE and not n.startswith('cab_glass'):   # relax the move only where it would fold faces (deform.py)
                from deform import displace
                m, lg = displace(m, D, pinned=(glass_footprint(m.vertices) if os.environ.get('C6_PIN_GLASS') == '1' else corner_pins(m.vertices) | (m.vertices[:, 1] > float(os.environ.get('C6_PIN_ABOVE', '9')))), rings=int(os.environ.get('C6_FOLD_RINGS', '2')), sweeps=int(os.environ.get('C6_FOLD_SWEEPS', '6')), max_rounds=int(os.environ.get('C6_FOLD_ROUNDS', '40'))); REPORT.setdefault('fold_safe', {})[n] = lg
            else:
                m.vertices = m.vertices + D
            geo[n] = (np.eye(4), m)
    BODY = trimesh.util.concatenate([geo[n][1] for n in geo if n.startswith('body')])
    for n in list(geo):
        if n.startswith('antenna'):   # rigid part riding on the moved cowl
            m = world(n); b = m.vertices[np.argmin(m.vertices[:, 1])]      # one rigid move, taken at its base
            m.apply_translation([0, 0, float(field(b[None])[0])]); geo[n] = (np.eye(4), m)
        if n.startswith('light_cab'):   # roof lights: z from the three two-view marks (M), seated on the moved roof
            m = world(n); vis = m.visual; cs = m.split(only_watertight=False); moved = []
            mk = [RP('roof_light_centre'), RP('roof_light_inner'), RP('roof_light_outer')]
            for c in cs:
                cx, cz = c.centroid[0], c.centroid[2]
                tz = float(np.interp(abs(cx), [p[0] for p in mk], [p[2] for p in mk]))
                hit, _, _ = BODY.ray.intersects_location([[cx, 3.0, tz]], [[0, -1, 0]], multiple_hits=False)
                ty = (hit[0][1] - 0.003) if len(hit) else c.bounds[0][1]
                c.apply_translation([0, ty - c.bounds[0][1], tz - cz]); moved.append([round(cx, 3), round(tz, 3), round(ty, 3)])
            m = trimesh.util.concatenate(cs); m.visual = vis; geo[n] = (np.eye(4), m)
            REPORT['roof_lights'] = dict(x_z_seat_y=moved, marks={k: RP(k).round(4).tolist() for k in ('roof_light_centre', 'roof_light_inner', 'roof_light_outer')})
    glass, seal = windshield(BODY)
    geo['windshield_glass'] = (np.eye(4), glass); geo['windshield_seal'] = (np.eye(4), seal)
    for i, w in enumerate(wipers(glass, BODY)): geo[f'wiper_{i}'] = (np.eye(4), w)

    # 2. front flares: the C5 flare is kept as traced (its rear leg reaches y 0.20 in both photos, M). Behind the
    #    wheel the body skin stopped at y ~0.36 between z 0.48 and 0.62, so the leg hung in free air with a see-through
    #    gap to the door. The fender's lower rear corner is restored under it (body paint): the leg now lies on it and
    #    the panel runs back into the door/rocker line (shape behind the flare: I, hidden by the flare in both photos).
    pts = [[0.94, 0.20, 0.505], [0.982, 0.20, 0.505], [0.94, 0.40, 0.40], [0.995, 0.40, 0.40],
           [0.982, 0.20, 0.61], [0.995, 0.40, 0.61],
           [0.94, 0.20, 0.665], [0.955, 0.20, 0.665], [0.94, 0.40, 0.665], [0.99, 0.40, 0.665]]
    for sd, sgn in (('R', 1), ('L', -1)):
        m = P.hull(np.array(pts)).apply_transform(np.diag([sgn, 1, 1, 1])); m.fix_normals()
        geo[f'body_fender_rear_{sd}'] = (np.eye(4), paint(m, 'paint'))
        f = world('flare_F' + sd); vb = f.vertices
        hit, _, _ = trimesh.util.concatenate([world(k) for k in geo if k.startswith('body')]).ray.intersects_location(
            [[sgn * 2, y, 0.56] for y in (0.22, 0.28, 0.34)], [[-sgn, 0, 0]] * 3, multiple_hits=False)
        REPORT.setdefault('flares', {})[f'flare_F{sd}'] = dict(kept_from_C5=True, leg_bottom_y=round(float(vb[:, 1].min()), 3),
                                                              body_under_leg_x_at_z056=[round(float(abs(x)), 3) for x in hit[:, 0]])

    # 5a. headlight surroundings
    lamp_area(geo, world)

    # 4. cab / shell gap
    for n in list(geo):
        if n.startswith('light_brake3'):
            m = world(n)
            if m.bounds[1][0] - m.bounds[0][0] > 1.5 and m.bounds[0][2] < 2.9:   # full-width frame between cab and shell
                del geo[n]; REPORT['cab_shell_frame_removed'] = n
    chmsl = P.chamfer_box([-0.16, 1.415, 2.808], [0.16, 1.438, 2.822], 0.004)
    geo['light_brake3_cab'] = (np.eye(4), paint(chmsl, 'amber' if False else 'lamp'))
    red = mat('lens_red', (0.6, 0.02, 0.02), 0.0, 0.2, emit=[0.4, 0.0, 0.0])
    lens = P.chamfer_box([-0.15, 1.418, 2.8045], [0.15, 1.435, 2.809], 0.002); lens.visual = trimesh.visual.TextureVisuals(material=red)
    geo['light_brake3_cab_lens'] = (np.eye(4), lens)

    # 5. mirrors
    for n in list(geo):
        if n.startswith('mirror'): del geo[n]
    for sd, side in (('L', -1), ('R', 1)):
        for i, m in enumerate(mirror(side)): geo[f'mirror_{sd}_{i}'] = (np.eye(4), m)

    for n, (T, m) in geo.items():
        if n.startswith('wheel_'): continue
        mm = m.copy().apply_transform(T)
        sc.add_geometry(finish(mm) if not n.startswith('light_brake3_cab_lens') else mm, node_name=n, geom_name=n)
    for n, (T, m) in geo.items():   # wheels keep their hub frames (the game spins them)
        if not n.startswith('wheel_'): continue
        par = n.rsplit('_', 1)[0]
        if par not in sc.graph.nodes:
            Tp = s.graph[par][0] if par in s.graph.nodes else np.eye(4)
            sc.graph.update(frame_to=par, frame_from=sc.graph.base_frame, matrix=Tp)
        Tl = np.linalg.inv(s.graph[par][0]) @ T if par in s.graph.nodes else T
        sc.add_geometry(m, node_name=n, geom_name=n, parent_node_name=par, transform=Tl)
    sc.export(dst)
    REPORT.update(changed)
    if rep: json.dump(REPORT, open(rep, 'w'), indent=1)
    print('faces', sum(len(g.faces) for g in sc.geometry.values()))


if __name__ == '__main__':
    main(*sys.argv[1:4])
