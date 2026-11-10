"""Build the dress shoe GLB from the smooth fitted shoe (lastfit.py) + the solved cameras.

Parts (separate meshes, clean PBR materials, no photo pixels):
  upper (black leather), sole (outer sole), heel_stack, insole, lining, laces, toe_cap_seam, brogue (punched dots),
  seams (stitch lines).
Photo-derived geometry: the foot opening, eyelets, toe-cap seam and brogue lines are traced as points on one photo
each and ray-cast onto the hull through that photo's solved camera (the same method as the teacup's face paint).
Output: glTF metres, Y up, toe toward -Z (the Workbench 'front' preset looks at the toe).
"""
import json, os, sys, numpy as np, cv2, trimesh
from skimage import measure
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shoefit as sf

# traced in 1500x2000 photo coords (shoefit works at half size)
OPENING = ('s05_top_toe_left', [(800, 790), (900, 775), (1000, 775), (1100, 790), (1200, 815), (1270, 850), (1290, 900), (1270, 960),
                                (1200, 1000), (1100, 1010), (1000, 1010), (900, 1000), (840, 960), (810, 900), (800, 840)])
EYELETS = ('s05_top_toe_left', [(530, 785), (580, 772), (625, 762), (665, 754), (702, 746)],      # one facing, toe -> collar
                               [(545, 915), (590, 928), (632, 940), (672, 950), (712, 958)])      # other facing
CURVES = [  # (photo, kind, points)
    ('s05_top_toe_left', 'cap', [(372, 770), (360, 850), (358, 950), (368, 1050), (385, 1110)]),
    ('s02_top_toe_right', 'cap', [(940, 690), (950, 800), (955, 900), (960, 1000)]),
    ('s05_top_toe_left', 'brogue', [(550, 1100), (650, 1110), (750, 1125), (850, 1145)]),
    ('s04_side_toe_left', 'brogue', [(548, 935), (620, 928), (720, 925), (820, 930), (880, 948), (915, 975), (940, 1005), (960, 1035)]),
    ('s04_side_toe_left', 'brogue', [(1295, 705), (1260, 770), (1210, 840), (1150, 905), (1100, 960), (1070, 1010)]),
    ('s02_top_toe_right', 'brogue', [(560, 680), (640, 684), (720, 690), (800, 700)]),
]
MAT = dict(upper=((0.012, 0.012, 0.014), 0.32, 0.0), heel_lift=((0.03, 0.03, 0.03), 0.85, 0.0), eyelets=((0.02, 0.02, 0.022), 0.4, 0.0), sole=((0.10, 0.10, 0.10), 0.8, 0.0), sole_edge=((0.035, 0.026, 0.02), 0.5, 0.0),
           heel_stack=((0.045, 0.034, 0.026), 0.55, 0.0), insole=((0.55, 0.55, 0.56), 0.35, 0.4), lining=((0.014, 0.014, 0.016), 0.6, 0.0),
           laces=((0.035, 0.035, 0.045), 0.85, 0.0), seams=((0.10, 0.10, 0.10), 0.6, 0.0), brogue=((0.004, 0.004, 0.004), 0.95, 0.0))


def rays(cam, centre, pts):
    R, C = sf.cam_RC(cam, centre); out = []
    for x, y in pts:
        u, v = x / 2.0, y / 2.0
        d = R.T @ np.array([(u - sf.W / 2) / cam['f'], (v - sf.H / 2) / cam['f'], 1.0]); out.append(d / np.linalg.norm(d))
    return C, np.array(out)


def hit(mesh, cam, centre, pts):
    C, D = rays(cam, centre, pts)
    loc, ir, it = mesh.ray.intersects_location(np.repeat(C[None], len(D), 0), D, multiple_hits=False)
    P = np.full((len(D), 3), np.nan); N = np.full((len(D), 3), np.nan)
    P[ir] = loc; N[ir] = mesh.face_normals[it]
    return P, N


def resample(P, step):
    P = P[~np.isnan(P).any(1)]
    if len(P) < 2: return P
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, s[-1], step)
    return np.stack([np.interp(t, s, P[:, i]) for i in range(3)], -1)


def tube(P, r, k=8):
    parts = []
    for a, b in zip(P[:-1], P[1:]):
        if np.linalg.norm(b - a) < 1e-6: continue
        parts.append(trimesh.creation.cylinder(radius=r, segment=[a, b], sections=k))
    return trimesh.util.concatenate(parts) if parts else None


def snap(mesh, P, off):
    """Closest points on the surface, pushed `off` mm out along the normal."""
    cp, _, tri = trimesh.proximity.closest_point(mesh, P)
    return cp + mesh.face_normals[tri] * off, mesh.face_normals[tri]


def sdist(Q, poly):
    """Signed distance (mm) from 2D points to a closed polygon, positive inside."""
    a = poly; b = np.roll(poly, -1, 0); ab = b - a
    t = np.clip(((Q[:, None] - a[None]) * ab[None]).sum(-1) / (ab * ab).sum(-1)[None], 0, 1)
    d = np.linalg.norm(Q[:, None] - (a[None] + t[..., None] * ab[None]), axis=-1).min(1)
    return np.where(measure.points_in_poly(Q, poly), d, -d)


def ring_mesh(R, cap0=True, cap1=True):
    """Rings (n, m, 3) -> closed tube mesh with fan caps."""
    n, m, _ = R.shape; V = R.reshape(-1, 3); F = []
    for i in range(n - 1):
        for j in range(m):
            a = i * m + j; b = i * m + (j + 1) % m; F += [(a, b, b + m), (a, b + m, a + m)]
    V = np.vstack([V, R[0].mean(0), R[-1].mean(0)]); c0, c1 = len(V) - 2, len(V) - 1
    for j in range(m):
        if cap0: F.append((c0, (j + 1) % m, j))
        if cap1: F.append((c1, (n - 1) * m + j, (n - 1) * m + (j + 1) % m))
    return trimesh.Trimesh(V, np.array(F), process=False)


def sections(P, L, n_x=110, n_t=112):
    """Fine, smooth version of lastfit's loft in the shoe frame (mm): stations interpolated with a spline, ends domed."""
    import lastfit as lf
    from scipy.interpolate import CubicSpline
    u = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n_x))                  # denser at heel and toe
    Pf = CubicSpline(lf.XS, P, bc_type='natural')(u)
    Pf[:, :2] = np.maximum(Pf[:, :2], 3.0); Pf[:, 3] = np.maximum(Pf[:, 3], Pf[:, 2] + 8)
    th = np.linspace(0, 2 * np.pi, n_t, endpoint=False); c, s = np.cos(th), np.sin(th)
    rings = []
    for x, (wl, wm, zb, zt) in zip(u, Pf):
        # dome the two ends: shrink the section toward its centre over the last few % of the length
        k = np.sqrt(np.clip(min(x / 0.045, (1 - x) / 0.07), 0, 1)) * 0.75 + 0.25 if (x < 0.045 or x > 0.93) else 1.0
        y = np.where(c >= 0, wl, wm) * np.sign(c) * np.abs(c) ** (2 / np.where(s < 0, lf.NB, lf.NT))
        zc = zb + 0.35 * (zt - zb)
        z = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / lf.NT), zc - (zc - zb) * np.abs(s) ** (2 / lf.NB))
        yc = 0.5 * (wl - wm)
        rings.append(np.stack([np.full(n_t, x * L), yc + (y - yc) * k, zc + (z - zc) * k], -1))
    return u, Pf, np.array(rings), th


def main():
    rep = json.load(open(f'{HERE}/work/last/last.json')); cams = rep['cams']; centre = np.array(rep['centre'])
    import lastfit as lf
    P = np.array(rep['P']); L = rep['L']; Rf = np.array(rep['Rf']); org = np.array(rep['org'])
    to_f = lambda X: (np.asarray(X) - org) @ Rf.T                         # world (carve) -> shoe frame
    to_w = lambda X: org + np.asarray(X) @ Rf
    Vl, Fl = lf.loft(P, L, Rf, org); fitted = trimesh.Trimesh(Vl, Fl, process=True)   # the exact fitted surface, world
    u, Pf, R, th = sections(P, L)
    body = ring_mesh(R)
    # --- foot opening: traced on one photo, ray-cast onto the fitted surface, into the frame
    Po, _ = hit(fitted, cams[OPENING[0]], centre, OPENING[1]); Po = to_f(Po[~np.isnan(Po).any(1)])
    cen = Po[:, :2].mean(0); plan = cen + (Po[:, :2] - cen) * 0.97
    zb_x = lambda x: np.interp(x, u * L, Pf[:, 2]); zt_x = lambda x: np.interp(x, u * L, Pf[:, 3])
    heel_x = 0.255 * L
    z_ins = lambda x: zb_x(x) + 14.0                                     # insole sits in the upper, above the sole
    V = body.vertices.copy(); top = np.r_[np.tile(np.sin(th) > 0.15, len(u)), False, False]   # upper part of each section only
    capw = np.r_[np.tile(np.clip((np.sin(th) - 0.15) / 0.35, 0, 1), len(u)), 0, 0]
    sd = sdist(V[:, :2], plan)                                           # mm inside the opening's edge (+ inside)
    wgt = np.where(top, np.clip(sd / 5.0, 0, 1), 0.0)
    nb = body.vertex_neighbors                                           # smooth the cut over the mesh: no saw teeth
    for _ in range(6): wgt = np.where(top, 0.5 * wgt + 0.5 * np.array([wgt[n].mean() if len(n) else w for n, w in zip(nb, wgt)]), 0.0)
    wgt = np.clip((wgt - 0.15) / 0.7, 0, 1) * capw; wgt = wgt * wgt * (3 - 2 * wgt)   # rolled collar edge
    zi = z_ins(V[:, 0]); V[:, 2] = V[:, 2] - wgt * np.maximum(V[:, 2] - zi, 0)
    body.vertices = V
    fw = wgt[body.faces].mean(1)
    zone = np.full(len(body.faces), 'upper', object); zone[fw > 0.97] = 'insole'; zone[(fw > 0.25) & (fw <= 0.97)] = 'lining'
    parts = {z: body.submesh([np.nonzero(zone == z)[0]], append=True) for z in ('upper', 'lining', 'insole') if (zone == z).any()}
    trimesh.smoothing.filter_taubin(parts['upper'], iterations=4)
    # --- outsole: a slab just proud of the upper at the welt, following the bottom line
    sole_r = []
    for x, (wl, wm, zb, zt) in zip(u, Pf):
        k = np.sqrt(np.clip(min(x / 0.03, (1 - x) / 0.05), 0, 1)) * 0.8 + 0.2 if (x < 0.03 or x > 0.95) else 1.0
        e = 2.0 / 8; cc, ss = np.cos(th), np.sin(th)
        y = np.where(cc >= 0, wl + 3.0, wm + 3.0) * np.sign(cc) * np.abs(cc) ** e
        z = zb + 4.5 + 4.5 * np.sign(ss) * np.abs(ss) ** e
        yc = 0.5 * (wl - wm); sole_r.append(np.stack([np.full(len(th), x * L), yc + (y - yc) * k, z], -1))
    parts['sole_edge'] = ring_mesh(np.array(sole_r))
    # --- heel: the sole outline behind the heel breast, extruded from the floor up to the sole
    hs = u * L < heel_x; Rh = np.array(sole_r)[hs]
    mid = len(th) // 2
    lat = Rh[:, 0]; med = Rh[:, mid]                                     # widest points either side
    outline = np.vstack([lat, med[::-1]])[:, :2]
    z_floor = 0.0; z_top = float(np.max(Pf[hs, 2])) + 2.0                 # up into the sole: no gap under the seat
    if z_top - z_floor < 6: z_floor = z_top - 6
    lift = 5.0
    def prism(z0, z1):
        Rr = np.array([np.c_[outline, np.full(len(outline), z)] for z in (z0, z1)])
        return ring_mesh(Rr)
    parts['heel_lift'] = prism(z_floor, z_floor + lift)
    parts['heel_stack'] = prism(z_floor + lift, z_top)
    # --- laces, toe cap seam, brogue: traced points ray-cast onto the fitted surface, snapped to the built upper
    up_w = trimesh.Trimesh(to_w(parts['upper'].vertices), parts['upper'].faces, process=False)
    A, _ = hit(fitted, cams[EYELETS[0]], centre, EYELETS[1]); B, _ = hit(fitted, cams[EYELETS[0]], centre, EYELETS[2])
    ok = ~(np.isnan(A).any(1) | np.isnan(B).any(1)); A, B = A[ok], B[ok]
    A, _ = snap(up_w, A, 1.6); B, _ = snap(up_w, B, 1.6); A, B = to_f(A), to_f(B)
    lace, eyelet = [], []
    for i in range(len(A)):
        lace.append(tube(np.array([A[i], B[i]]), 1.3))
        if i + 1 < len(A): lace.append(tube(np.array([A[i], B[i + 1]]), 1.3))
        for p in (A[i], B[i]):
            t = trimesh.creation.annulus(r_min=1.4, r_max=2.6, height=0.8, sections=16); t.apply_translation(p); eyelet.append(t)
    if len(A):
        topp = (A[-1] + B[-1]) / 2 + np.array([0, 0, 3.0]); fwd = np.array([1.0, 0, 0.3]); fwd /= np.linalg.norm(fwd)
        side = (B[-1] - A[-1]); side /= np.linalg.norm(side) + 1e-9
        for sgn in (-1, 1):                                               # two bow loops lying forward over the vamp
            t = np.linspace(0, 2 * np.pi, 24)
            loop = topp + sgn * side[None] * (14 * (1 - np.cos(t))[:, None] / 2) + fwd[None] * (9 * np.sin(t))[:, None] + np.array([0, 0, 2.0])
            lace.append(tube(loop, 1.2))
            tail = np.array([topp, topp + sgn * side * 9 + fwd * 14 + np.array([0, 0, -3.0]), topp + sgn * side * 15 + fwd * 28 + np.array([0, 0, -9.0])])
            lace.append(tube(tail, 1.2))
    lace = [x for x in lace if x is not None]
    if lace: parts['laces'] = trimesh.util.concatenate(lace)
    if eyelet: parts['eyelets'] = trimesh.util.concatenate(eyelet)
    seams, dots = [], []
    for pn, kind, pts in CURVES:
        Q, _ = hit(fitted, cams[pn], centre, pts); Q = resample(Q, 1.5)
        if len(Q) < 3: continue
        S, Nn = snap(up_w, Q, 0.5); S, Nn = to_f(S), Nn @ Rf.T
        if kind == 'cap':
            seams.append(tube(S, 0.9))
        else:
            S2, N2 = snap(up_w, resample(Q, 4.0), 0.25); S2, N2 = to_f(S2), N2 @ Rf.T
            for p, q in zip(S2, N2):
                d = trimesh.creation.cylinder(radius=1.0, height=0.5, sections=10)
                d.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], q)); d.apply_translation(p); dots.append(d)
    seams = [x for x in seams if x is not None]
    if seams: parts['seams'] = trimesh.util.concatenate(seams)
    if dots: parts['brogue'] = trimesh.util.concatenate(dots)
    # --- export: frame mm (x heel->toe, z up) -> glTF m y-up, toe toward -Z; centred, floor on y = 0
    allv = np.vstack([g.vertices for g in parts.values()])
    off = np.array([-L / 2, -0.5 * (allv[:, 1].min() + allv[:, 1].max()), -allv[:, 2].min()])
    k = sf.L_ASSUMED / L           # fitted scale is arbitrary (no scale object): set the length to the assumed value
    def tog(v): v = (np.asarray(v) + off) * k / 1000.0; return np.stack([-v[:, 1], v[:, 2], -v[:, 0]], -1)
    scene = trimesh.Scene(); tris = 0
    for name, g in parts.items():
        col, rough, metal = MAT[name if name in MAT else 'upper']
        mat = trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=list(map(float, col)) + [1.0], roughnessFactor=float(rough),
                                                  metallicFactor=float(metal), doubleSided=True)
        gg = trimesh.Trimesh(tog(g.vertices), g.faces, process=False); gg.visual = trimesh.visual.TextureVisuals(material=mat)
        scene.add_geometry(gg, node_name=name, geom_name=name); tris += len(g.faces)
    os.makedirs(f'{HERE}/out', exist_ok=True); scene.export(f'{HERE}/out/dress_shoe.glb')
    ext = allv.max(0) - allv.min(0)
    info = dict(glb='dress_shoe.glb', triangles=int(tris), parts=list(parts), offset_mm=off.tolist(), scale_to_assumed=round(float(k), 4),
                frame_R=Rf.tolist(), frame_origin=org.tolist(),
                size_mm_ASSUMED=dict(length=round(float(ext[0] * k), 1), width=round(float(ext[1] * k), 1), height=round(float(ext[2] * k), 1)),
                ratios=dict(width_over_length=round(float(ext[1] / ext[0]), 3), height_over_length=round(float(ext[2] / ext[0]), 3)),
                heel_height_mm_ASSUMED=round(float((z_top - z_floor) * k), 1),
                size_status='NOT MEASURED: length set to an assumed %.0f mm' % sf.L_ASSUMED, opening_points=len(Po),
                eyelet_pairs=int(len(A)))
    json.dump(info, open(f'{HERE}/out/dress_shoe.json', 'w'), indent=1); print(info)


if __name__ == '__main__':
    main()
