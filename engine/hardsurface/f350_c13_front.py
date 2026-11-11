"""C13 items 1 and 2: the hood rebuilt to the 2013 Super Duty shape and the front fender tops rebuilt to meet it.

Hood (one curve surface, left half built, right half its exact mirror):
  - plan outline and edge heights: the C12 hood's side edge (positions only), front edge straight at z -0.700, rear edge
    at z 0.416 (cowl panel starts 12 mm behind)
  - across each station, from the centre out: a raised power dome (45 mm high, half width 0.26 m at the front widening
    to 0.36 m at the rear, 90 mm smooth flank), a mostly flat main panel (20 mm crown), a sharp shoulder crease 45 mm
    inside the side edge, and a short steep band from the crease down to the hood edge
  - front edge rolled over a 12 mm radius into a nose whose bottom follows the grille top line 4.5 mm above it
  - the scoop and the four louvres per side are modelled inserts set into cut-outs in the hood (the hood faces under
    them are removed, the cut edges closed by walls), left built, right mirrored
Fender tops (left built, right mirrored): one smooth surface per side. Its inner edge runs 4.5 mm off the hood edge
(the seam) along the whole hood, then beside the cowl panel to the door gap; its profile rolls from there over the
shoulder down to the body side at y 0.80, where the old body faces above are cut off exactly along that line.
"""
import numpy as np, trimesh
import curves as K
import f350_c12_hood as H
from engine.apprentice import geom

Z_FRONT, Z_REAR = -0.700, 0.416
NOSE_R = 0.012
GAP = 0.0045                 # hood to fender, nose to grille, lamp under panels
F_OFF = 0.006                # fender inner edge off the hood edge, along the edge band (about 44 deg): measures about 4.3 mm square
T = 0.003                    # panel thickness
CREASE_IN = 0.045            # shoulder crease inside the hood edge
CREASE_UP = 0.030            # crease height above the C12 edge height
EDGE_DROP = 0.035            # crease to hood edge
PANEL_RISE = 0.020           # main panel crown, crease to dome foot
DOME_H, DOME_FLANK = 0.045, 0.090
Y_CUT = 0.800                # fender top meets the body side here
FRONT_LIFT, FRONT_LIFT_LEN = 0.025, 0.35   # the front of the hood raised so its nose clears the level grille top line
Z_FENDER = (-0.703, 0.647)   # front end; rear end 4 mm ahead of the body cut at the door gap (0.651)
Z_BODY_CUT = 0.651
SHADE_CREASE = 20.0          # degrees: the shoulder crease (about 24 deg) and the cut-out walls shade hard, the rest smooth
INSIDE = np.array([0.0, 0.5, 0.0])


def smoother(t):
    t = np.clip(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10)


class Shape:
    """the hood top y(a, z) for a = |x|, and the plan lines it is built on"""
    def __init__(self, hood_old):
        V = np.asarray(hood_old.vertices); V = V[V[:, 0] < 0]
        st, xe, ye = [], [], []
        for z in np.linspace(-0.66, 0.40, 23):                          # C12 side edge: outermost corner per station
            k = np.abs(V[:, 2] - z) < 0.006
            if not k.any(): continue
            a = -V[k, 0]; top = a >= a.max() - 0.001
            st.append(z); xe.append(a.max()); ye.append(V[k][top, 1].max())
        st, xe, ye = map(np.array, (st, xe, ye))
        self.cx = np.polyfit(st, xe, 3); self.cy = np.polyfit(st, ye, 3)
        self.fit_res_mm = (round(1000 * float(np.abs(np.polyval(self.cx, st) - xe).max()), 1),
                           round(1000 * float(np.abs(np.polyval(self.cy, st) - ye).max()), 1))
        self.stations = st

    def xe(self, z): return np.polyval(self.cx, np.clip(z, Z_FRONT, Z_REAR))
    def ycr(self, z):
        z = np.clip(z, Z_FRONT, Z_REAR)
        return np.polyval(self.cy, z) + CREASE_UP + FRONT_LIFT * (1 - smoother((z - Z_FRONT) / FRONT_LIFT_LEN))
    def xc(self, z): return self.xe(z) - CREASE_IN
    def yedge(self, z): return self.ycr(z) - EDGE_DROP
    def wd(self, z): return 0.26 + 0.10 * (np.asarray(z) - Z_FRONT) / (Z_REAR - Z_FRONT)
    def a0(self, z): return self.wd(z) + DOME_FLANK

    def y(self, a, z):
        a = np.abs(a); xe, xc, a0, wd = self.xe(z), self.xc(z), self.a0(z), self.wd(z)
        ycr = self.ycr(z); yP = ycr + PANEL_RISE
        q = np.clip((a - a0) / (xc - a0), 0, None)
        y = np.where(a <= xc, yP - PANEL_RISE * q ** 2, 0.0)
        t = np.clip((a - xc) / (xe - xc), 0, 1)
        y = np.where(a > xc, ycr - EDGE_DROP * (0.75 * t + 0.25 * t * t), y)
        y = y + DOME_H * smoother((a0 - a) / DOME_FLANK) - 0.008 * np.minimum(a / wd, 1) ** 2
        return y

    def columns(self, z):
        """|x| of the left half columns, from the edge (index 0) to the centre: the crease and the dome flank ends lie
        exactly on columns"""
        xe, xc, a0, wd = self.xe(z), self.xc(z), self.a0(z), self.wd(z)
        segs = [np.linspace(xe, xc, 9)[:-1], np.linspace(xc, a0, 29)[:-1], np.linspace(a0, wd, 19)[:-1], np.linspace(wd, 0, 31)]
        return np.concatenate(segs)                                     # 85 values


def grille_line(shroud):
    """the grille top line: shroud top height per |x| just behind the hood front (rays down)"""
    R = trimesh.ray.ray_triangle.RayMeshIntersector(shroud)
    xs = np.arange(0.0, 0.70, 0.005); o = np.c_[-xs, np.full(len(xs), 2.0), np.full(len(xs), Z_FRONT + 0.008)]
    loc, ri, _ = R.intersects_location(o, np.tile([0, -1.0, 0], (len(o), 1)), multiple_hits=False)
    y = np.full(len(xs), np.nan); y[ri] = np.asarray(loc).reshape(-1, 3)[:, 1]
    ok = ~np.isnan(y); y = np.interp(xs, xs[ok], y[ok])
    return lambda a: np.interp(np.abs(a), xs, y)


def hood_sheet(S, gline):
    """open top sheet of the whole hood (both halves, exact mirror) with the nose"""
    vs_nose = np.linspace(0, 1, 17); vs_top = np.linspace(Z_FRONT + NOSE_R, Z_REAR, 101)
    rows = []
    def nose_row(t):                                                    # t 0 = nose bottom, 1 = top front edge
        z0 = Z_FRONT + NOSE_R; A = S.columns(z0); out = []
        for a in A:
            yt = float(S.y(a, z0)); yb = min(float(gline(a)) + GAP, yt - NOSE_R - 0.001)
            if t <= 0.4:
                out.append([a, yb + (t / 0.4) * (yt - NOSE_R - yb), Z_FRONT])
            else:
                th = (t - 0.4) / 0.6 * np.pi / 2
                out.append([a, yt - NOSE_R + NOSE_R * np.sin(th), Z_FRONT + NOSE_R - NOSE_R * np.cos(th)])
        return np.array(out)
    for t in vs_nose[:-1]: rows.append(nose_row(t))
    for z in vs_top:
        A = S.columns(z); rows.append(np.c_[A, S.y(A, z), np.full(len(A), z)])
    half = np.array(rows)                                               # (nv, 85, 3): a, y, z, edge -> centre
    left = half.copy(); left[..., 0] *= -1
    right = half[:, ::-1][:, 1:].copy()                                 # centre excluded (shared)
    G = np.concatenate([left, right], 1)                                # (nv, 169, 3) from x = -xe to +xe
    nv, nu, _ = G.shape
    F = np.array(K.grid_faces(nu, nv))
    V = G.reshape(-1, 3)
    m = trimesh.Trimesh(V, F, process=False)
    if m.face_normals[:, 1].mean() < 0: F = F[:, ::-1]
    return V, F


def rr_field(c, ax, L, W, r):
    bx = np.array([-ax[1], ax[0]])
    def f(V):
        P = V[:, [0, 2]] - c; q = np.abs(np.c_[P @ ax, P @ bx]) - np.array([L / 2 - r, W / 2 - r])
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def poly_field(poly):
    import shapely
    def f(V):
        x, z = V[:, 0], V[:, 2]; d = shapely.distance(shapely.points(x, z), poly.boundary)
        return np.where(shapely.contains_xy(poly, x, z), -d, d)
    return f


SCOOP = dict(W=0.40, z0=-0.585, z1=-0.285, h=0.035)
LOUVRE_L, LOUVRE_W = 0.150, 0.065
LOUVRES = [(-0.524, -0.085), (-0.580, -0.002), (-0.636, 0.082), (-0.692, 0.165)]   # left, plan centres (C12 line, 1 cm inboard)
LOUVRE_AX = np.array([-0.9, -0.435]) / np.linalg.norm([-0.9, -0.435])


def scoop_poly():
    from shapely.geometry import Polygon
    W, z0, z1 = SCOOP['W'], SCOOP['z0'], SCOOP['z1']
    ts = np.linspace(0, 1, 24); half = 0.5 * W * (1 - 0.25 * ts); zz = z0 + ts * (z1 - z0)
    return Polygon(list(zip(-half, zz)) + list(zip(half[::-1], zz[::-1])))


def build_hood(S, gline, log):
    V, F = hood_sheet(S, gline)
    holes = [('scoop', poly_field(scoop_poly()))]
    for i, (cx, cz) in enumerate(LOUVRES, 1):
        holes.append((f'louvre L{i}', rr_field(np.array([cx, cz]), LOUVRE_AX, LOUVRE_L, LOUVRE_W, 0.012)))
        holes.append((f'louvre R{i}', rr_field(np.array([-cx, cz]), LOUVRE_AX * [-1, 1], LOUVRE_L, LOUVRE_W, 0.012)))
    cut = {}
    for name, fld in holes:
        V, F, g, _ = K.split_by_field(V, F, fld(V))
        inside = g[F].mean(1) < 0
        cut[name] = int(inside.sum()); F = F[~inside]
    log['cut_outs_faces_removed'] = cut
    m = trimesh.Trimesh(V, F, process=False); F = F[m.area_faces > 1e-9]; m = trimesh.Trimesh(V, F, process=False)
    lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(F)); ar = np.bincount(lab, weights=m.area_faces)
    small = np.isin(lab, np.where(ar < 0.005)[0]); log['cut_out_slivers_removed'] = int(small.sum()); F = F[~small]
    # exact L/R symmetry: the grid diagonals all lean one way, so a cut-out edge splits the two halves' triangles at
    # slightly different points; the left half (faces left of the centre column x = 0) is kept and mirrored
    FL = F[V[F].mean(1)[:, 0] < 0]
    m = trimesh.Trimesh(np.vstack([V, V * [-1, 1, 1]]), np.vstack([FL, FL[:, ::-1] + len(V)]), process=False)
    m.merge_vertices(digits_vertex=9); m.remove_unreferenced_vertices(); V, F = np.asarray(m.vertices), np.asarray(m.faces)
    log['mirrored_from_left_half'] = True
    used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used)); V = V[used]; F = remap[F]
    Vs, Fs = K.thicken(V, F, T)
    raw = trimesh.Trimesh(Vs, Fs, process=True); pieces = raw.split(only_watertight=False)
    log['hood_pieces'] = [round(float(p.area) * 1e4, 2) for p in pieces]
    big = max(pieces, key=lambda p: p.area)
    # weld as the checks do (6 digits) and drop faces that weld collapses to zero area, so no sliver survives as a piece
    w = trimesh.Trimesh(big.vertices.copy(), big.faces.copy(), process=False); w.merge_vertices(digits_vertex=6)
    Fw = np.asarray(w.faces); Fw = Fw[(w.area_faces > 1e-10) & (Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])]
    w = trimesh.Trimesh(w.vertices, Fw, process=True); big = max(w.split(only_watertight=False), key=lambda p: p.area)
    log['weld_slivers_removed'] = int(len(Fs) - len(big.faces))
    hood = K.finish(big.vertices, big.faces, crease_deg=SHADE_CREASE)
    return hood


def f_xz_of(S):
    def f_xz(x, z): return np.array([x, float(S.y(x, z)), z])
    def normal_xz(x, z, h=1e-3):
        a = f_xz(x + h, z) - f_xz(x - h, z); b = f_xz(x, z + h) - f_xz(x, z - h)
        n = np.cross(b, a); n /= np.linalg.norm(n); return n if n[1] > 0 else -n
    return f_xz, normal_xz


def inserts(S):
    f_xz, normal_xz = f_xz_of(S)
    sb, sm = H.scoop(f_xz, normal_xz, W=SCOOP['W'], z0=SCOOP['z0'], z1=SCOOP['z1'], h=SCOOP['h'])
    # the mesh sits on the scoop's front face (the mouth), not inside the closed body
    mouth = []
    for a in np.linspace(0, np.pi, 28):
        x = -0.5 * (SCOOP['W'] - 0.03) * np.cos(a); p = f_xz(x, SCOOP['z0'])
        mouth.append(p + [0, 0.003 + (SCOOP['h'] - 0.009) * np.sin(a) ** 0.6, 0])
    mouth = np.array(mouth)
    sm = K.loft_rings([mouth + [0, 0, -0.003], mouth + [0, 0, 0.0002]])
    vents = []
    for i, (cx, cz) in enumerate(LOUVRES, 1):
        b, m = H.louvre(f_xz, normal_xz, np.array([cx, cz]), LOUVRE_AX, L=LOUVRE_L, W=LOUVRE_W)
        vents.append((i, b, m))
    return sb, sm, vents


# ---- fender tops -------------------------------------------------------------------------------------------------
def side_outline(parts, zs, y=Y_CUT, names=('body_3cd43a', 'light_head_L_', 'lamp_surround_L_', 'body_lamp_close_L', 'grille_shroud_0')):
    M = trimesh.util.concatenate([p.welded for n, p in parts.items() if n.startswith(names)])
    R = trimesh.ray.ray_triangle.RayMeshIntersector(M)
    o = np.c_[np.full(len(zs), -1.6), np.full(len(zs), y), zs]
    loc, ri, _ = R.intersects_location(o, np.tile([1.0, 0, 0], (len(o), 1)), multiple_hits=False)
    x = np.full(len(zs), np.nan); x[ri] = -np.asarray(loc).reshape(-1, 3)[:, 0]
    return x


def cowl_edge(parts):
    """the cowl panel's side edge (|x|, y) per z, behind the hood: widest vertex in a 5 cm window (the panel's vertices
    are 2-3 cm apart), then a straight-line fit so the fender edge that follows it stays smooth"""
    V = np.asarray(parts['cowl_panel'].welded.vertices); zs = np.linspace(Z_REAR, Z_FENDER[1], 40); xs, ys, zk = [], [], []
    for z in zs:
        k = np.abs(V[:, 2] - z) < 0.025
        if not k.any(): continue
        a = np.abs(V[k, 0]); i = np.argmax(a); xs.append(a[i]); ys.append(V[k][i, 1]); zk.append(z)
    zk = np.array(zk); px = np.polyfit(zk, xs, 1); py = np.polyfit(zk, ys, 1)
    return zs, np.polyval(px, zs), np.polyval(py, zs)


class Fender:
    """left fender top: inner edge (xi, yi)(z), outer edge (xo, Y_CUT)(z), cubic profile between"""
    def __init__(self, S, parts):
        self.S = S
        zs = np.linspace(Z_FENDER[0], Z_FENDER[1], 271)
        xo = side_outline(parts, zs); ok = ~np.isnan(xo); xo = np.interp(zs, zs[ok], xo[ok])
        from scipy.ndimage import maximum_filter1d, uniform_filter1d
        xs = uniform_filter1d(maximum_filter1d(xo, 3, mode='nearest'), 5, mode='nearest')
        self.zo, self.xo = zs, xs
        self.outline_res_mm = round(1000 * float(np.abs(xs - xo).max()), 1)
        self.cz, self.cx, self.cy = cowl_edge(parts)
        dirn = np.array([0.72, -0.69])                                  # down the hood's edge band (about 44 deg)
        self.dirn = dirn / np.linalg.norm(dirn)

    def inner(self, z):
        S = self.S; zc = min(z, Z_REAR); e = z - zc; h = 1e-3
        # behind the hood the edge line runs on along its own tangent (no kink across the panel at the hood's rear end)
        xh = float(S.xe(zc)) + e * float(S.xe(Z_REAR) - S.xe(Z_REAR - h)) / h + F_OFF * self.dirn[0]
        yh = float(S.yedge(zc)) + e * float(S.yedge(Z_REAR) - S.yedge(Z_REAR - h)) / h + F_OFF * self.dirn[1]
        if z <= Z_REAR: return xh, yh
        # behind the hood the inner edge moves onto the cowl panel's side edge: GAP outboard of it, level with it
        xcw = float(np.interp(z, self.cz, self.cx)) + GAP; ycw = float(np.interp(z, self.cz, self.cy))
        w = smoother((z - Z_REAR) / 0.16)
        return (1 - w) * xh + w * min(xcw, xh), (1 - w) * yh + w * ycw

    def outer(self, z):
        xi, _ = self.inner(z)
        return max(float(np.interp(z, self.zo, self.xo)), xi + 0.04), Y_CUT

    def point(self, u, z):
        xi, yi = self.inner(z); xo, yo = self.outer(z)
        t0 = np.array([1.0, -0.10]); t0 /= np.linalg.norm(t0)
        t3 = np.array([0.2, -1.0]); t3 /= np.linalg.norm(t3)
        P0 = np.array([xi, yi]); P3 = np.array([xo, yo])
        P1 = P0 + 0.55 * (xo - xi) * t0; P2 = P3 - 0.55 * max(yi - yo, 0.004) * t3
        b = (1 - u) ** 3 * P0 + 3 * (1 - u) ** 2 * u * P1 + 3 * (1 - u) * u * u * P2 + u ** 3 * P3
        return np.array([-b[0], b[1], z])


def build_fender_left(Fd):
    us = np.linspace(0, 1, 41); zs = np.linspace(Z_FENDER[0], Z_FENDER[1], 141)
    V = np.array([[Fd.point(u, z) for u in us] for z in zs]).reshape(-1, 3)
    F = np.array(K.grid_faces(len(us), len(zs)))
    m = trimesh.Trimesh(V, F, process=False)
    if m.face_normals[:, 1].mean() < 0: F = F[:, ::-1]
    Vs, Fs = K.thicken(V, F, T)
    return K.finish(Vs, Fs)


def add(parts, name, m, material, src='curve'):
    out = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), vertex_normals=np.asarray(m.vertex_normals), process=False)
    out.visual = trimesh.visual.TextureVisuals(material=material); out.metadata['source'] = src
    parts[name] = geom.Part(name, out)


# ---- hood hinges: the hood is held only by its hinges (the gaps all round are 3-6 mm), so each rear corner gets a
# hinge arm under the panels, from the hood's underside to the fender top's underside; its ends stop 1.5 mm short of
# both (closer than the 2 mm contact rule, clear of the 1 mm overlap rule)
HINGE_Z = 0.36
HINGE_R = 0.006
HINGE_CLEAR = 0.0015


def _underside(m, x, z):
    R = trimesh.ray.ray_triangle.RayMeshIntersector(m)
    loc, _, _ = R.intersects_location(np.array([[x, 3.0, z]]), np.array([[0, -1.0, 0]]), multiple_hits=True)
    loc = np.asarray(loc).reshape(-1, 3)
    if not len(loc): raise ValueError("no hit")
    return float(loc[:, 1].min())


def hinge_left(hood, fender, S):
    xe = -float(S.xe(HINGE_Z))
    xa = xe + 0.030; xb = xe - 0.025                                    # 30 mm inboard of the hood edge, 25 mm out on the fender
    A = np.array([xa, _underside(hood, xa, HINGE_Z), HINGE_Z]); B = np.array([xb, _underside(fender, xb, HINGE_Z), HINGE_Z])
    ys = []                                                             # lowest skin underside between the two ends
    for x in np.linspace(xa, xb, 25):
        for m in (hood, fender):
            try: ys.append(_underside(m, x, HINGE_Z))
            except ValueError: pass
    A[1] = B[1] = min(ys) - 0.012                                       # the arm runs 12 mm under the lowest of them
    def clear(c, m):
        pts = np.vstack([c.vertices, trimesh.sample.sample_surface_even(c, 400, seed=1)[0]])
        return trimesh.proximity.closest_point(m, pts)[1].min()
    def grow(make, own, other):
        """longest piece (0..8 cm) that stays HINGE_CLEAR off its own skin and 1.2 mm off the other"""
        lo, hi = 0.0, 0.08
        for _ in range(30):
            h = 0.5 * (lo + hi); c = make(h)
            if clear(c, own) > HINGE_CLEAR and clear(c, other) > 0.0012: lo = h
            else: hi = h
        return lo
    # each end: a post straight up toward its skin, or where the skin is beside the arm end, the arm reaches on to it
    parts = []; ends = []
    for P0, Q0, own, other in ((A, B, hood, fender), (B, A, fender, hood)):
        up = lambda h, P0=P0: trimesh.creation.cylinder(radius=HINGE_R * 0.999, segment=np.array([P0 - [0, 0.002, 0], P0 + [0, h, 0]]), sections=15)
        out = (P0 - Q0) / np.linalg.norm(P0 - Q0)
        on = lambda h, P0=P0, out=out: trimesh.creation.cylinder(radius=HINGE_R, segment=np.array([P0, P0 + out * h]), sections=16)
        hu = grow(up, own, other)
        if hu > 0.002: parts.append(up(hu)); ends.append(P0)
        else: ends.append(P0 + out * grow(on, own, other))
    parts.insert(0, trimesh.creation.cylinder(radius=HINGE_R, segment=np.array(ends), sections=16))
    u = K.union(parts)
    return K.finish(u.vertices, u.faces, crease_deg=40.0)
