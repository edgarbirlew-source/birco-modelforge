# '32 three-window hot rod, built the GT40 G6 way: clean analytic surfaces sampled densely (no scan noise),
# every part modelled as its own solid, shading baked (ambient occlusion -> COLOR_0), PBR materials named for the game's classes.
# Shape authority: the approved Rodin hot rod (profiles measured from assets/vehicles/hotrod.glb, 2026-11-24).
# Blender axes: +Y = nose, +Z = up, X = right. 1 unit = 1 m. Exported Y-up (nose -Z), same frame as the old hotrod.glb.
# usage: python3 hr_g7.py out.glb [--lo] [--q=0.8] [--noao]
import bpy, bmesh, math, sys, json
import numpy as np
from mathutils import Vector, Matrix
from scipy.interpolate import PchipInterpolator

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
LO = '--lo' in ARGS; AO = '--noao' not in ARGS
Q = 0.55 if LO else 1.0            # sampling density factor
_qa = [a for a in ARGS if a.startswith('--q=')]
if _qa: Q = float(_qa[0][4:])       # game LOD0 (2026-11-26): same surfaces sampled less densely, e.g. --q=0.8 keeps it under 100k triangles
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene; COLL = SC.collection
TRIS = {}

# ------------------------------------------------------------------ materials
def s2l(c): c = c / 255.0; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
MATS = {}
def mat(name, rgb, metal=0.0, rough=0.5, emit=None, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[s2l(c) for c in rgb], 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    if emit: b.inputs['Emission Color'].default_value = (*[s2l(c) for c in emit], 1); b.inputs['Emission Strength'].default_value = 1.0
    MATS[name] = m; return m
mat('paint_body', (194, 21, 27), 0.35, 0.22, coat=1.0)
mat('glass', (40, 46, 52), 0.0, 0.05)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('polished_alu', (205, 208, 212), 1.0, 0.22)
mat('gunmetal', (70, 72, 76), 0.8, 0.45)
mat('satin_black', (24, 24, 26), 0.0, 0.6)
mat('satin_frame', (30, 30, 32), 0.2, 0.55)
mat('rubber_tyre', (22, 22, 23), 0.0, 0.85)
# exposed engine / chassis / wheel wells are not body panels: named so the game and ModelForge both know
mat('mech_gunmetal', (70, 72, 76), 0.8, 0.45)
mat('mech_satin_black', (24, 24, 26), 0.0, 0.6)
mat('mech_satin_frame', (30, 30, 32), 0.2, 0.55)
mat('wheel_well_satin', (24, 24, 26), 0.0, 0.6)
mat('wheel_hub_gunmetal', (70, 72, 76), 0.8, 0.45)
mat('lamp_head_lens', (232, 236, 240), 0.0, 0.05)
mat('lamp_tail_lens', (200, 16, 20), 0.0, 0.2, emit=(150, 8, 10))
mat('interior', (38, 30, 28), 0.0, 0.7)
mat('plate_number', (225, 210, 120), 0.0, 0.5)

# ------------------------------------------------------------------ mesh helpers
def obj(name, V, F, matnames, mi=None, smooth=True, parent=None, sharp=None):
    """V (n,3), F list of index tuples, matnames list, mi per-face material index"""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    for n in matnames: me.materials.append(MATS[n])
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, dtype=np.int32))
    me.validate(clean_customdata=False); me.update()
    o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    if smooth:
        me.shade_smooth()
        if sharp:  # auto smooth by angle: split normals at hard creases
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                bpy.ops.object.shade_auto_smooth(angle=math.radians(sharp))
    if parent: o.parent = parent
    TRIS[name] = TRIS.get(name, 0) + sum(len(f) - 2 for f in F)
    return o

def grid_faces(nr, nc, closed_c=True, closed_r=False, off=0):
    F = []
    for r in range(nr - 1 + (1 if closed_r else 0)):
        r1 = (r + 1) % nr
        for c in range(nc if closed_c else nc - 1):
            c1 = (c + 1) % nc
            F.append((off + r * nc + c, off + r * nc + c1, off + r1 * nc + c1, off + r1 * nc + c))
    return F

def loft(rings, cap0=False, cap1=False, closed_c=True):
    """rings: list of (N,3); returns V,F (quads), optional fan caps"""
    R = np.asarray(rings, float); nr, nc = R.shape[:2]; V = R.reshape(-1, 3); F = grid_faces(nr, nc, closed_c)
    V = list(V)
    if cap0: c = len(V); V.append(R[0].mean(0)); F += [(c, (i + 1) % nc, i) for i in range(nc)]
    if cap1: c = len(V); V.append(R[-1].mean(0)); o = (nr - 1) * nc; F += [(c, o + i, o + (i + 1) % nc) for i in range(nc)]
    return np.array(V), F

def lathe(prof, seg, axis='y'):
    """prof: list of (r, a) along axis; closed around; returns V,F (rings of seg)"""
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False); rings = []
    for r, a in prof:
        if axis == 'y': rings.append(np.c_[r * np.cos(t), np.full(seg, a), r * np.sin(t)])
        else: rings.append(np.c_[np.full(seg, a), r * np.cos(t), r * np.sin(t)])
    return loft(rings)

def xf(V, R=None, t=(0, 0, 0)):
    V = np.asarray(V, float)
    if R is not None: V = V @ np.asarray(R).T
    return V + np.asarray(t)

def rotm(axis, ang):
    return np.array(Matrix.Rotation(ang, 3, axis))

def tube(path, r, seg=12, cap=True):
    P = np.asarray(path, float); n = len(P); rings = []
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    up = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.cross(T[0], up); N /= np.linalg.norm(N)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    for i in range(n):
        if i: N = N - T[i] * (N @ T[i]); N /= np.linalg.norm(N)       # parallel transport
        B = np.cross(T[i], N); rr = r[i] if np.ndim(r) else r
        rings.append(P[i] + rr * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B))
    return loft(rings, cap, cap)

def rbox(c, size, rad, n=6):
    """rounded box: superellipsoid-ish via cube sphere projection; c centre, size full (x,y,z)"""
    m = max(4, n); u = np.linspace(-1, 1, m + 1); V = []; F = []
    hx, hy, hz = np.asarray(size) / 2; r = min(rad, hx, hy, hz)
    for ax in range(3):
        for s in (-1, 1):
            off = len(V)
            for i in u:
                for j in u:
                    p = [0, 0, 0]; p[ax] = s; p[(ax + 1) % 3] = i; p[(ax + 2) % 3] = j
                    V.append(p)
            for i in range(m):
                for j in range(m):
                    a, b, cc, d = off + i * (m + 1) + j, off + (i + 1) * (m + 1) + j, off + (i + 1) * (m + 1) + j + 1, off + i * (m + 1) + j + 1
                    F.append((a, b, cc, d) if s > 0 else (a, d, cc, b))
    V = np.array(V, float); h = np.array([hx, hy, hz]); inner = h - r
    P = V * h                                   # point on box
    q = np.clip(P, -inner, inner)               # nearest point of inner box
    d = P - q; L = np.linalg.norm(d, axis=1); L[L < 1e-9] = 1
    P = q + d / L[:, None] * r
    V2, F2 = weld(P + np.asarray(c), F)
    return V2, F2

def weld(V, F, tol=1e-7):
    V = np.asarray(V); key = np.round(V / max(tol, 1e-9)).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    F2 = []
    for f in F:
        g = [int(inv[i]) for i in f]
        g2 = [x for k, x in enumerate(g) if x != g[k - 1]]
        if len(set(g2)) >= 3: F2.append(tuple(g2))
    return V[idx], F2

def merge(*parts):
    V = []; F = []; MI = []; o = 0
    for k, (v, f) in enumerate(parts):
        V.append(np.asarray(v)); F += [tuple(i + o for i in ff) for ff in f]; o += len(v)
    return np.concatenate(V), F

def mirror_x(V, F):
    V2 = np.asarray(V) * [-1, 1, 1]; F2 = [tuple(reversed(f)) for f in F]
    return V2, F2

def both(V, F):
    return merge((V, F), mirror_x(V, F))

def P(keys):
    k = np.array(keys, float); return PchipInterpolator(k[:, 0], k[:, 1], extrapolate=True)

# ------------------------------------------------------------------ lower body (deck, cab sides, cowl): stations along Y
# measured from the approved model: top (deck/belt), bottom, half width
ZT = P([(-2.00, 0.64), (-1.94, 0.74), (-1.85, 0.86), (-1.75, 0.98), (-1.6, 1.09), (-1.45, 1.18), (-1.3, 1.235), (-1.15, 1.265), (-1.0, 1.28), (-0.5, 1.29), (0.5, 1.29), (0.86, 1.275)])
ZB = P([(-2.00, 0.56), (-1.95, 0.47), (-1.88, 0.44), (-1.5, 0.43), (0.86, 0.45)])
HW = P([(-2.00, 0.36), (-1.97, 0.47), (-1.92, 0.53), (-1.85, 0.57), (-1.7, 0.60), (-1.5, 0.635), (-1.25, 0.66), (-0.95, 0.672), (-0.5, 0.682), (-0.2, 0.68), (0.2, 0.665), (0.5, 0.645), (0.65, 0.615), (0.78, 0.575), (0.86, 0.545)])

def _orig_section(y, t):
    """the accepted G6 section at parameters t (unchanged formula): returns x, z"""
    zt, zb, w = float(ZT(y)), float(ZB(y)), float(HW(y))
    h = zt - zb; zc = zb + h * 0.42
    s, c = np.sin(t), np.cos(t)
    nt = 5.0 if y > -1.3 else 5.0 - (-1.3 - y) * 3.0     # rounder towards the tail
    nb = 7.0
    zs = np.where(s >= 0, zc + (zt - zc) * np.abs(s) ** (2 / nt), zc - (zc - zb) * np.abs(s) ** (2 / nb))
    wtop = w - 0.035; wbot = w - 0.03
    ww = np.where(s >= 0, w + (wtop - w) * np.abs(s) ** 3, w + (wbot - w) * np.abs(s) ** 4)
    n = np.where(s >= 0, nt, nb)
    xs = ww * np.sign(c) * np.abs(c) ** (2 / n)
    return xs, zs, nt

# ------------------------------------------------------------------ G7 cab: one continuous skin with the body (Edgar 2026-11-25:
# the G6 cab read as a camper shell set on the body). The cab is the body's own shoulder lifted by HC(y) on straight
# tumblehome walls, so it rises out of the body sides with no ledge, the windshield is the front of the lift and the back of
# the roof rolls down into the turtle deck and rear quarters. Everything below the cut line is the G6 surface, unchanged.
CUT = 0.75            # cut on the shoulder where the G6 side is still ~vertical (x = 0.97 w): below it nothing changes
HC_ROOF = 0.42        # roof crown 1.71 m: about 2 in lower than the G6 shell, the mild chop a '32 hot rod carries
HC = P([(-1.30, 0.0), (-1.04, 0.0), (-0.96, 0.05), (-0.86, 0.17), (-0.74, 0.30), (-0.62, 0.385), (-0.52, 0.415), (-0.44, 0.42),
        (0.40, 0.42), (0.43, 0.415), (0.452, 0.39), (0.50, 0.26), (0.553, 0.10), (0.576, 0.03), (0.590, 0.0), (0.90, 0.0)])
TUMBLE = 0.135        # roof half width = 0.865 x shoulder width at full height (G6 roof 0.572 m)
def hc(y): return float(np.clip(HC(y), 0.0, HC_ROOF)) if -1.04 < y < 0.590 else 0.0

def body_section(y, nc):
    """closed section CCW seen from the nose. Lower part = G6 formula; cap above the cut = G6 shoulder lifted by hc(y)."""
    zt = float(ZT(y)); _, _, nt = _orig_section(y, np.array([0.0]))
    sc = CUT ** (nt / 2); tc = math.asin(sc)                          # t where the G6 upper fraction = CUT
    M = nc // 2                                                        # cap points (between the two cut points, exclusive)
    nl = nc - M                                                        # lower points: t in [pi - tc, 2 pi + tc), uniform like G6
    tl = np.linspace(math.pi - tc, 2 * math.pi + tc, nl + 1)[:-1] if False else np.linspace(math.pi - tc, 2 * math.pi + tc, nl, endpoint=False)
    xl, zl, _ = _orig_section(y, tl)
    H = hc(y); k = 1 - TUMBLE * H / HC_ROOF
    td = np.linspace(tc, math.pi - tc, 400); xd, zd, _ = _orig_section(y, td)
    xc0, zc0 = xd[0], zd[0]; xc1, zc1 = xd[-1], zd[-1]
    wall_n = 60
    wr = np.c_[np.linspace(xc0, xc0 * k, wall_n), np.linspace(zc0, zc0 + H, wall_n)]
    cap = np.c_[xd * k, zd + H]
    wl = np.c_[np.linspace(xc1 * k, xc1, wall_n), np.linspace(zc1 + H, zc1, wall_n)]
    poly = np.r_[wr, cap[1:-1], wl]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))]
    u = np.linspace(0, L[-1], M + 2)[1:-1]
    xu = np.interp(u, L, poly[:, 0]); zu = np.interp(u, L, poly[:, 1])
    # ring order: start at the right cut going up over the top to the left cut, then down the left side, bottom, right side
    xs = np.r_[xu, xl]; zs = np.r_[zu, zl]
    return np.c_[xs, np.full(len(xs), y), zs]

def _stations():
    """denser stations through the windshield and the back of the cab, where the lift changes fast"""
    a = np.linspace(-2.0, -1.7, int(24 * Q))
    b = np.linspace(-1.7, -1.1, int(18 * Q))
    c = np.linspace(-1.1, -0.36, int(50 * Q))       # roll-down into the deck
    d = np.linspace(-0.36, 0.40, int(26 * Q))       # roof
    e = np.linspace(0.40, 0.60, int(44 * Q))        # windshield
    f = np.linspace(0.60, 0.86, int(10 * Q))        # cowl
    return np.unique(np.round(np.r_[a, b, c, d, e, f], 6))

WS_Z = (1.32, 1.585); SIDE_Z = (1.325, 1.545); REAR_Z = (1.40, 1.56)
def y_ws(z):
    """windshield surface y at height z (front of the lift)"""
    ys = np.linspace(0.40, 0.590, 400); zz = np.array([float(ZT(v)) + hc(v) for v in ys])
    return float(np.interp(z, zz[::-1], ys[::-1]))

def build_lower_body():
    """G7: one skin, body + cab. Returns V, F, per-face material index (0 paint, 1 glass)."""
    nc = int(192 * Q) // 4 * 4
    ys = _stations()
    rings = [body_section(y, nc) for y in ys]
    r0 = rings[0]; ctr = r0.mean(0)
    tail = [ctr + (r0 - ctr) * k + [0, -0.012 * (1 - k) * 2.2, 0] for k in (0.78, 0.45, 0.12)]
    rings = tail[::-1] + rings
    V, F = loft(rings, cap0=True, cap1=True)
    V = np.asarray(V); nr = len(rings)
    # face normals (outward: loft winding gives inward/outward consistently; fix the sign with the centroid test)
    mi = []
    yw0 = {z: y_ws(z) for z in np.round(np.linspace(1.2, 1.8, 121), 3)}
    def ywin(z): return y_ws(z)
    fn = []
    for f in F:
        p = V[list(f)]; n = np.cross(p[2] - p[0], p[1] - p[0]) if len(f) >= 3 else np.zeros(3)
        fn.append(n)
    fn = np.array(fn); ln = np.linalg.norm(fn, axis=1); ln[ln == 0] = 1; fn /= ln[:, None]
    cent = np.array([V[list(f)].mean(0) for f in F])
    # outward check on the side: a face on the right side (x>0.5) should have n_x > 0
    side = cent[:, 0] > 0.55
    if np.mean(fn[side, 0]) < 0: fn = -fn
    # glass by grid index, so every window edge runs along a ring or a column (no staircase edges)
    nt_ = 3; M = nc // 2
    roof = body_section(0.0, nc)                       # reference ring under the full roof
    cols_ws = {c for c in range(M) if abs(roof[c, 0]) < 0.43}
    cols_rear = {c for c in range(M) if abs(roof[c, 0]) < 0.29}
    cols_side = {c for c in range(M) if SIDE_Z[0] <= roof[c, 2] <= SIDE_Z[1] and abs(roof[c, 0]) > 0.5}
    yr_ = np.linspace(-1.04, -0.40, 600); zr_ = np.array([float(ZT(v)) + hc(v) for v in yr_])
    def y_rear(z): return float(np.interp(z, zr_, yr_))
    ws_y = (y_ws(WS_Z[1]), y_ws(WS_Z[0])); rear_y = (y_rear(REAR_Z[0]), y_rear(REAR_Z[1]))
    ring_y = np.r_[[r[0, 1] for r in rings]]
    for fi, f in enumerate(F):
        g = 0
        if fi < (nr - 1) * nc:
            r, c = divmod(fi, nc); y0, y1 = ring_y[r], ring_y[r + 1]
            if c in cols_rear and rear_y[0] <= y0 and y1 <= rear_y[1]: g = 1
            elif c in cols_side and -0.40 <= y0 and SIDE_Z[0] <= cent[fi, 2] <= SIDE_Z[1] and y1 <= 0.345: g = 1     # door glass: upright front edge along a ring (no staircase), inside the door line
        mi.append(g)
    mi = np.array(mi)
    gv = set(); pv = set()
    for f, g in zip(F, mi): (gv if g else pv).update(f)
    inner = np.array(sorted(gv - pv))
    if len(inner):                                     # glass set back 12 mm inside its frame (vertex normal inward)
        vn = np.zeros_like(V)
        for f, n in zip(F, fn):
            for i in f: vn[i] += n
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
        V[inner] = V[inner] - vn[inner] * 0.012
    return V, F, list(mi)

def build_greenhouse():
    raise RuntimeError('G7: the cab is part of the body skin (build_lower_body)')

# ------------------------------------------------------------------ grille shell ('32 shape: arched top, straight sides, V at the bottom)
def grille_outline(n, inset=0.0):
    # half outline (x>=0) from top centre down to bottom point, then mirrored
    pts = []
    zt, zb, w = 1.245, 0.40, 0.385
    for a in np.linspace(math.pi / 2, 0.15, 18):         # top arch
        pts.append((0.0 + w * 0.92 * math.cos(a) ** 0.8 * (1 if a < math.pi / 2 else 0) + 0.0, zt - 0.14 + 0.14 * math.sin(a)))
    for z in np.linspace(zt - 0.16, 0.66, 14): pts.append((w * (1 - 0.06 * (zt - 0.16 - z)), z))
    for t in np.linspace(0, 1, 16)[1:]:                     # taper to the V
        x = w * 0.955 * (1 - t) ** 1.25; z = 0.66 - (0.66 - zb) * (t ** 0.9)
        pts.append((x, z))
    half = np.array(pts)
    full = np.r_[half, (half[::-1] * [-1, 1])[1:-1]]
    # resample to n by arc length
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[full, full[:1]], axis=0), axis=1))]
    L = seg[-1]; s = np.linspace(0, L, n, endpoint=False)
    ext = np.r_[full, full[:1]]
    x = np.interp(s, seg, ext[:, 0]); z = np.interp(s, seg, ext[:, 1])
    out = np.c_[x, z]
    if inset:
        c = np.array([0, 0.83]); d = out - c; out = c + d * (1 - inset / np.linalg.norm(d, axis=1))[:, None]
    return out

def build_grille():
    n = int(120 * Q)
    o = grille_outline(n); i_ = grille_outline(n, 0.045)
    yb, yf = 1.70, 1.865
    def ring(xz, y, grow=0.0):
        c = np.array([0, 0.83]); d = xz - c; L = np.linalg.norm(d, axis=1)[:, None]
        p = c + d * (1 + grow / L)
        return np.c_[p[:, 0], np.full(len(p), y), p[:, 1]]
    # shell cross-section: back outer -> front outer (rounded) -> front inner -> back inner
    rings = [ring(o, yb), ring(o, yf - 0.03), ring(o, yf - 0.008, -0.006), ring(o, yf, -0.02),
             ring(i_, yf, 0.012), ring(i_, yf - 0.012), ring(i_, yb + 0.02)]
    R = np.asarray(rings); nr = len(R); V = R.reshape(-1, 3)
    F = grid_faces(nr, n, closed_c=True, closed_r=True)
    shell = (V, F)
    # insert: vertical chrome bars behind the opening, black core behind them
    bars = []
    inner = grille_outline(n, 0.05)
    for x in np.linspace(-0.30, 0.30, 15):
        zs = inner[np.abs(inner[:, 0] - x) < 0.02][:, 1]
        if len(zs) < 2: continue
        z0, z1 = zs.min() + 0.01, zs.max() - 0.01
        if z1 - z0 < 0.05: continue
        bars.append(rbox((x, yf - 0.04, (z0 + z1) / 2), (0.009, 0.03, z1 - z0), 0.004, 2))
    core = rbox((0, yb - 0.01, 0.83), (0.72, 0.03, 0.82), 0.01, 2)
    cap = lathe([(0.0, 0), (0.035, 0), (0.035, 0.03), (0.028, 0.045), (0.0, 0.05)], 16, "y")
    cap = (xf(cap[0], rotm('X', -math.pi / 2), (0, 1.80, 1.235)), cap[1])
    return shell, merge(*bars), core, cap

# ------------------------------------------------------------------ engine: blown small-block V8
def build_engine():
    chrome, gun, black = [], [], []
    yc = 1.22
    gun.append(rbox((0, yc, 0.66), (0.40, 0.58, 0.22), 0.03, 4))                       # block bottom / pan
    for s in (-1, 1):
        R = rotm('Y', s * math.radians(38))
        V, F = rbox((0, 0, 0), (0.17, 0.56, 0.24), 0.025, 4); gun.append((xf(V, R, (s * 0.15, yc, 0.86)), F))     # cylinder banks
        V, F = rbox((0, 0, 0), (0.15, 0.58, 0.07), 0.03, 5); chrome.append((xf(V, R, (s * 0.235, yc, 0.985)), F))  # valve covers
        for k in range(4):                                                              # exhaust ports -> headers
            y0 = yc - 0.21 + k * 0.14
            p0 = np.array([s * 0.30, y0, 0.86]); p1 = np.array([s * 0.44, y0, 0.80]); p2 = np.array([s * 0.53, y0 - 0.06, 0.62])
            p3 = np.array([s * 0.585, 0.86 + k * 0.012, 0.36]); p4 = np.array([s * 0.585, 0.70, 0.31])
            t = np.linspace(0, 1, int(26 * Q))[:, None]
            path = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
            path = np.r_[path, [p4]]
            chrome.append(tube(path, 0.022, int(12 * Q) + 2))
    gun.append(rbox((0, yc, 1.01), (0.24, 0.52, 0.10), 0.02, 4))                        # intake manifold
    chrome.append(rbox((0, yc - 0.02, 1.13), (0.27, 0.42, 0.17), 0.035, 5))            # 6-71 blower case
    for k in range(9): chrome.append(rbox((0, yc - 0.19 + k * 0.045, 1.13), (0.285, 0.012, 0.16), 0.005, 2))   # case ribs
    gun.append(rbox((0, yc, 1.245), (0.20, 0.30, 0.05), 0.012, 3))                       # carb plate
    V, F = lathe([(0.0, 0), (0.15, 0), (0.17, 0.01), (0.17, 0.07), (0.15, 0.085), (0.04, 0.09), (0.0, 0.092)], int(40 * Q))
    chrome.append((xf(V, rotm('X', -math.pi / 2), (0, yc, 1.27)), F))                     # round air cleaner
    V, F = lathe([(0.0, 0), (0.09, 0), (0.09, 0.03), (0.0, 0.03)], 32)
    chrome.append((xf(V, None, (0, yc + 0.34, 1.13)), F))                                  # blower pulley
    V, F = lathe([(0.0, 0), (0.07, 0), (0.07, 0.03), (0.0, 0.03)], 28)
    gun.append((xf(V, None, (0, yc + 0.31, 0.72)), F))                                     # crank pulley
    black.append(tube([(0, yc + 0.345, 1.13 + 0.09), (0, yc + 0.345, 0.72 + 0.07)], 0.012, 6))   # belt (simple)
    gun.append(rbox((0, yc - 0.36, 0.72), (0.34, 0.12, 0.28), 0.03, 3))                  # bellhousing
    # radiator core + hoses
    black.append(rbox((0, 1.655, 0.82), (0.62, 0.06, 0.70), 0.015, 3))
    black.append(tube([(0.08, 1.62, 1.05), (0.07, 1.55, 1.07), (0.04, 1.46, 1.05)], 0.025, 10))
    black.append(tube([(-0.12, 1.62, 0.62), (-0.14, 1.52, 0.62), (-0.12, 1.46, 0.66)], 0.025, 10))
    # hood hinge rod from cowl to grille (centre)
    chrome.append(tube([(0, 0.86, 1.268), (0, 1.73, 1.245)], 0.013, 10))
    return merge(*chrome), merge(*gun), merge(*black)

# ------------------------------------------------------------------ chassis
def build_chassis():
    frame, chrome, black = [], [], []
    # '32 frame rails: outer face shows below the body side (styling reveal), then narrow towards the grille
    for s in (-1, 1):
        path = [(s * 0.60, y, 0.40) for y in np.linspace(-1.86, 0.70, 30)]
        path += [(s * (0.60 - (0.17 * (y - 0.70) / 0.45)), y, 0.40 - 0.02 * (y - 0.7)) for y in np.linspace(0.73, 1.15, 10)]
        path += [(s * 0.43, y, 0.39) for y in np.linspace(1.18, 1.76, 12)]
        Pth = np.array(path)
        rings = []
        for k, p in enumerate(Pth):
            # rail section: tall rounded rect 0.07 wide x 0.15 tall; along the body it shows its outer face just below the sill
            hw, hh = (0.045, 0.075) if p[1] < 0.72 else (0.035, 0.065)
            a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
            e = 2 / 6.0
            x = p[0] + hw * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e
            z = p[2] + hh * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
            rings.append(np.c_[x, np.full(16, p[1]), z])
        frame.append(loft(rings, True, True))
    frame.append(rbox((0, 1.75, 0.36), (0.92, 0.06, 0.07), 0.02, 3))                       # front crossmember
    frame.append(rbox((0, -1.85, 0.42), (1.18, 0.06, 0.08), 0.02, 3))                      # rear crossmember
    frame.append(rbox((0, -0.35, 0.44), (1.22, 1.9, 0.02), 0.01, 2))                       # floor pan
    frame.append(rbox((0, 0.35, 0.37), (0.12, 0.9, 0.10), 0.02, 3))                       # transmission tunnel / trans
    # front: dropped I-beam axle (chrome), transverse leaf, hairpins, shocks
    ax = []
    for x in np.linspace(-0.80, 0.80, 33):
        z = 0.42 - 0.10 * (1 - min(1, abs(x) / 0.55)) ** 2 * (abs(x) < 0.55)
        ax.append((x, 1.57, z))
    chrome.append(tube(ax, 0.028, 12))
    for s in (-1, 1):
        chrome.append(tube([(s * 0.80, 1.57, 0.36), (s * 0.80, 1.57, 0.50)], 0.022, 10))   # kingpin boss
        chrome.append(tube([(s * 0.74, 1.57, 0.42), (s * 0.50, 1.20, 0.40), (s * 0.42, 0.95, 0.39)], 0.016, 10))  # hairpin upper
        chrome.append(tube([(s * 0.74, 1.57, 0.40), (s * 0.48, 1.25, 0.34), (s * 0.42, 0.98, 0.35)], 0.016, 10))  # hairpin lower
        chrome.append(tube([(s * 0.70, 1.60, 0.44), (s * 0.55, 1.66, 0.70)], 0.022, 10))   # shock
    black.append(rbox((0, 1.60, 0.50), (1.10, 0.06, 0.035), 0.012, 3))                     # transverse leaf
    black.append(rbox((0, 1.60, 0.535), (0.80, 0.05, 0.03), 0.012, 3))
    # rear axle housing + pumpkin + ladder bars
    black.append(tube([(-0.62, -1.37, 0.465), (0.62, -1.37, 0.465)], 0.045, 16))
    V, F = rbox((0, -1.37, 0.465), (0.26, 0.24, 0.26), 0.11, 6); black.append((V, F))
    for s in (-1, 1):
        chrome.append(tube([(s * 0.50, -1.37, 0.43), (s * 0.48, -0.75, 0.40)], 0.018, 10))
        chrome.append(tube([(s * 0.50, -1.37, 0.51), (s * 0.48, -0.75, 0.40)], 0.018, 10))
        chrome.append(tube([(s * 0.50, -1.33, 0.48), (s * 0.58, -1.55, 0.76)], 0.024, 10))  # rear coilover
    # side pipes (from the header collectors along the frame, chrome tips behind the door)
    for s in (-1, 1):
        chrome.append(tube([(s * 0.585, 0.70, 0.31), (s * 0.60, 0.40, 0.285), (s * 0.60, -0.80, 0.285)], 0.045, 16))
        V, F = lathe([(0.0, 0), (0.05, 0), (0.05, 0.12), (0.042, 0.13), (0.035, 0.125), (0.035, 0.0)], 18)
        chrome.append((xf(V, rotm('Z', math.pi), (s * 0.60, -0.80, 0.285)), F))
    return merge(*frame), merge(*chrome), merge(*black)

# ------------------------------------------------------------------ lamps, plate, handles, mirror
def build_lamps():
    chrome, lens, tail = [], [], []
    for s in (-1, 1):
        # headlamp: chrome bucket (lathe along +Y), lens at the front, on a stalk from the headlamp bar
        V, F = lathe([(0.0, -0.13), (0.06, -0.125), (0.10, -0.09), (0.118, -0.03), (0.122, 0.0), (0.126, 0.012), (0.112, 0.016)], int(40 * Q))
        chrome.append((xf(V, None, (s * 0.53, 1.68, 0.95)), F))
        V, F = lathe([(0.112, 0.0), (0.09, 0.022), (0.05, 0.032), (0.0, 0.035)], int(40 * Q))
        lens.append((xf(V, None, (s * 0.53, 1.68, 0.95)), F))
        chrome.append(tube([(s * 0.53, 1.60, 0.84), (s * 0.53, 1.62, 0.70)], 0.016, 10))
        # tail lamp: teardrop '37 style on the rear corner
        V, F = lathe([(0.0, 0.0), (0.04, 0.0), (0.045, 0.02), (0.04, 0.05), (0.025, 0.07), (0.0, 0.08)], 24)
        chrome.append((xf(V, rotm('X', math.pi / 2), (s * 0.42, -2.00, 0.70)), F))
        chrome.append(tube([(s * 0.42, -1.995, 0.66), (s * 0.40, -1.93, 0.60)], 0.008, 6))
        V, F = lathe([(0.0, 0.0), (0.036, 0.0), (0.03, -0.012), (0.0, -0.016)], 24)
        tail.append((xf(V, rotm('X', math.pi / 2), (s * 0.42, -2.00, 0.70)), F))
    chrome.append(tube([(-0.53, 1.60, 0.75), (0.53, 1.60, 0.75)], 0.018, 12))            # headlamp bar
    # door handles + mirror
    for s in (-1, 1):
        chrome.append(rbox((s * 0.688, -0.40, 1.18), (0.02, 0.10, 0.018), 0.008, 2))
    m = []
    # G7b: the mirror is built on the body surface after the body exists (mirror_mount)
    plate = rbox((0, -2.045, 0.52), (0.30, 0.008, 0.15), 0.006, 2)
    chrome.append(rbox((0, -2.04, 0.52), (0.33, 0.01, 0.18), 0.012, 2)); chrome.append(tube([(0, -2.04, 0.60), (0, -1.99, 0.62)], 0.01, 6))
    return merge(*chrome), merge(*lens), merge(*tail), plate

# ------------------------------------------------------------------ panel lines (shut lines) as thin dark ribbons just above the paint
def panel_lines():
    lines = []
    for s in (-1, 1):
        # door: rear edge at the B pillar, front edge at the cowl, bottom above the sill
        # G7: the '32 door runs up to the drip line: rear edge at the B pillar, front edge up the A pillar parallel to the glass
        yb, yf, zb, zd = -0.48, 0.47, 0.50, 1.575
        loop = [(yb, zd), (yb, zb + 0.04), (yb + 0.04, zb), (yf - 0.04, zb), (yf, zb + 0.04), (yf, 1.275)]
        loop += [(y_ws(z) - 0.118, z) for z in np.linspace(1.30, zd, 14)]
        loop += [(y_ws(zd) - 0.16, zd), (yb, zd)]
        pts = []
        for (y0, z0), (y1, z1) in zip(loop[:-1], loop[1:]):
            m = max(2, int(math.hypot(y1 - y0, z1 - z0) / 0.02))
            for t in np.linspace(0, 1, m, endpoint=False): pts.append((y0 + (y1 - y0) * t, z0 + (z1 - z0) * t))
        pts.append(loop[-1])
        path = []
        for y, z in pts:
            # x on the body surface at (y, z)
            sec = body_section(y, 240); sel = sec[sec[:, 0] * s > 0.3]
            j = np.argmin(np.abs(sel[:, 2] - z)); x = sel[j, 0]
            path.append((x + s * 0.0035, y, z))
        lines.append(tube(path, 0.0045, 6, cap=False))
    # deck lid outline on the tail
    pts = []
    for a in np.linspace(0, 2 * np.pi, 96):
        ca, sa = math.cos(a), math.sin(a); e = 2 / 5.0
        y = -1.52 + 0.24 * math.copysign(abs(ca) ** e, ca); x = 0.40 * math.copysign(abs(sa) ** e, sa)
        sec = body_section(y, 240); sel = sec[sec[:, 2] > float(ZB(y)) + (float(ZT(y)) - float(ZB(y))) * 0.5]
        j = np.argmin(np.abs(sel[:, 0] - x)); pts.append((x, y, sel[j, 2] + 0.0035))
    lines.append(tube(pts, 0.0045, 6, cap=False))
    return merge(*lines)

WS_X = 0.395                               # G7b: windshield half width, the same at top and bottom (square frame)
def build_windshield(V, F):
    """G7b (Edgar 2026-11-26: 'windshield is not square'): a flat-cornered rectangular glass in a chrome frame, laid on the
    body's windshield surface. Rectangle in the front view: x in +-WS_X, z in WS_Z; small corner radius only."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])
    def hit(x, z, off):
        loc, nrm, _, _ = bvh.ray_cast(Vector((x, 2.5, z)), Vector((0, -1, 0)))
        return np.array(loc) + np.array([0.0, 1.0, 0.0]) * off     # toward the ray origin (outside), whatever the face winding
    z0, z1 = WS_Z; rc = 0.018
    nx, nz = 40, 18
    xs = np.linspace(-WS_X, WS_X, nx); zs = np.linspace(z0, z1, nz)
    G = np.array([[hit(x, z, 0.004) for x in xs] for z in zs])
    # round the four corners a little (pull corner grid points onto a small radius)
    for i, z in enumerate(zs):
        for j, x in enumerate(xs):
            dx = abs(x) - (WS_X - rc); dz = max(z0 + rc - z, z - (z1 - rc))
            if dx > 0 and dz > 0:
                k = rc / math.hypot(dx, dz)
                if k < 1:
                    x2 = math.copysign(WS_X - rc + dx * k, x); z2 = (z0 + rc - dz * k) if z < (z0 + z1) / 2 else (z1 - rc + dz * k)
                    G[i, j] = hit(x2, z2, 0.004)
    Vg = G.reshape(-1, 3); Fg = grid_faces(nz, nx, closed_c=False)
    # frame: a loop just outside the glass edge, on the surface
    loop = []
    e = 0.006
    for x in np.linspace(-WS_X - e, WS_X + e, 50): loop.append((x, z0 - e))
    for z in np.linspace(z0 - e, z1 + e, 30)[1:]: loop.append((WS_X + e, z))
    for x in np.linspace(WS_X + e, -WS_X - e, 50)[1:]: loop.append((x, z1 + e))
    for z in np.linspace(z1 + e, z0 - e, 30)[1:]: loop.append((-WS_X - e, z))
    path = np.array([hit(x, z, 0.006) for x, z in loop])
    frame = tube(path, 0.0095, 10, cap=True)
    return (Vg, Fg), frame

def mirror_mount(V, F):
    """G7b (Edgar: 'side mirror is not attached'): driver mirror on a foot bolted to the A-pillar base, arm out and up, round head facing back"""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(int(i) for i in f) for f in F])
    y0, z0 = 0.52, 1.40               # on the A-pillar base, clear of the belt bead and the door line
    loc, nrm, _, _ = bvh.ray_cast(Vector((-1.5, y0, z0)), Vector((1, 0, 0)))
    p = np.array(loc); n = np.array([-1.0, 0.0, 0.0])              # outward on the driver (-X) side
    parts = []
    foot = rbox((0, 0, 0), (0.014, 0.05, 0.03), 0.006, 3)                        # foot pad, 2 mm into the paint
    parts.append((foot[0] + p + n * 0.005, foot[1]))
    a0 = p + n * 0.008; a1 = a0 + np.array([-0.045, 0.0, 0.035]); a2 = a1 + np.array([-0.02, 0.0, 0.03])
    head_c = a2 + np.array([0, 0, 0.055])
    parts.append(tube([a0, (a0 + a1) / 2 + [0, 0, 0.004], a1, a2, head_c - [0, 0, 0.046]], 0.0075, 8))     # arm into the head
    Vh, Fh = lathe([(0.0, -0.012), (0.048, -0.012), (0.052, 0.0), (0.048, 0.012), (0.0, 0.016)], 24)  # disc, axis along Y
    parts.append((xf(Vh, None, head_c), Fh))
    return parts

def belt_molding():
    """G7: the '32 belt reveal, a slim painted bead at the door top from the cowl back to the rear quarter"""
    out = []
    for s in (-1, 1):
        for y0, y1 in ((0.84, 0.488), (0.452, -0.462), (-0.498, -0.95)):     # cut at the door shut lines like the real bead
            n = max(12, int(abs(y0 - y1) / 0.015)); path = []
            for y in np.linspace(y0, y1, n):
                sec = body_section(y, 240); sel = sec[sec[:, 0] * s > 0.3]
                j = np.argmin(np.abs(sel[:, 2] - 1.272)); path.append((sel[j, 0] + s * 0.004, y, 1.272))
            P_ = np.array(path); P_[:, 0] = np.convolve(np.r_[P_[:3, 0], P_[:, 0], P_[-3:, 0]], np.ones(7) / 7, 'valid')
            r = 0.0065 * np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 4.0, 0.3, 1.0)
            out.append(tube(P_, r, 8, cap=True))
    return merge(*out)

# ------------------------------------------------------------------ wheels
def wheel_mesh(rim_d, rim_w, od, tw, front):
    seg = int(60 * Q) // 2 * 2
    R, W = od / 2, tw
    rr = rim_d / 2
    # tyre (lathe about local X axis = axle): profile in (radius, x) from outer face to inner face
    prof = []
    for t in np.linspace(0, 1, 9):     # outer sidewall: bead -> shoulder
        r = rr + 0.012 + (R - 0.03 - rr - 0.012) * t; x = W / 2 * (0.82 + 0.16 * math.sin(t * math.pi * 0.85))
        prof.append((r, x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]:   # shoulder
        prof.append((R - 0.03 + 0.03 * math.sin(a), W / 2 - 0.03 + 0.03 * math.cos(a)))
    grooves = [-0.3, -0.1, 0.1, 0.3]
    for x in np.linspace(W / 2 - 0.03, -(W / 2 - 0.03), 26):
        d = min(abs(x / W - g) for g in grooves)
        prof.append((R - (0.008 if d < 0.03 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]:
        prof.append((R - 0.03 + 0.03 * math.cos(a), -(W / 2 - 0.03) - 0.03 * math.sin(a)))
    for t in np.linspace(0, 1, 9)[1:]:
        r = R - 0.03 - (R - 0.03 - rr - 0.012) * t; x = -W / 2 * (0.82 + 0.16 * math.sin((1 - t) * math.pi * 0.85))
        prof.append((r, x))
    tyre = lathe(prof, seg, 'x')
    # rim: barrel + polished lip
    rp = [(rr - 0.03, -W / 2 * 0.9), (rr + 0.006, -W / 2 * 0.88), (rr + 0.012, -W / 2 * 0.8), (rr - 0.006, -W / 2 * 0.75),
          (rr - 0.012, W / 2 * 0.70), (rr + 0.012, W / 2 * 0.80), (rr + 0.016, W / 2 * 0.86), (rr + 0.004, W / 2 * 0.90), (rr - 0.02, W / 2 * 0.86)]
    rim = lathe(rp, seg, 'x')
    # 5-spoke centre (chrome, recessed dish)
    spokes = []
    zface = W / 2 * 0.62
    for k in range(5):
        a = k * 2 * math.pi / 5
        d = np.array([0, math.cos(a), math.sin(a)]); n = np.array([0, -math.sin(a), math.cos(a)])
        rings = []
        for t in np.linspace(0, 1, 8):
            r = 0.07 + (rr - 0.03 - 0.07) * t; w = 0.034 + 0.034 * t; xface = zface - 0.05 * t * (1 - t) * 4 * 0.5
            c = d * r + np.array([xface, 0, 0])
            ring = [c + n * w + [0.0, 0, 0], c - n * w, c - n * w - [0.035, 0, 0], c + n * w - [0.035, 0, 0]]
            rings.append(ring)
        spokes.append(loft(rings, True, True))
    hub = lathe([(0.0, zface + 0.015), (0.045, zface + 0.012), (0.07, zface), (0.075, zface - 0.03), (0.0, zface - 0.03)], 32, 'x')
    nuts = []
    for k in range(5):
        a = (k + 0.5) * 2 * math.pi / 5
        V, F = lathe([(0.0, 0), (0.011, 0), (0.011, 0.018), (0.0, 0.022)], 8, 'x')
        nuts.append((xf(V, None, (zface, 0.085 * math.cos(a), 0.085 * math.sin(a))), F))
    back = lathe([(0.0, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.2), (rr - 0.02, -W / 2 * 0.25), (0.0, -W / 2 * 0.25)], seg, 'x')
    brake = lathe([(0.0, -W / 2 * 0.35), (rr * 0.7, -W / 2 * 0.35), (rr * 0.7, -W / 2 * 0.45), (0.0, -W / 2 * 0.45)], 32, 'x')
    return tyre, merge(rim, *spokes, *nuts, hub), merge(back, brake)

# ------------------------------------------------------------------ assemble
def add(name, VF, m, parent=None, sharp=None):
    V, F = VF
    return obj(name, V, F, [m], parent=parent, sharp=sharp)

root = bpy.data.objects.new('hotrod', None); COLL.objects.link(root)
body = bpy.data.objects.new('body', None); COLL.objects.link(body); body.parent = root

V, F, mi = build_lower_body(); shell_o = obj('body_shell', V, F, ['paint_body', 'glass'], mi=mi, parent=body)
ws_glass, ws_frame = build_windshield(V, F); add('windshield_glass', ws_glass, 'glass', body); add('windshield_frame', ws_frame, 'chrome', body)
_mp = [add('mirror_%d' % k, vf, 'chrome', body) for k, vf in enumerate(mirror_mount(V, F))]
for _o in _mp[1:]:                                   # one solid piece: foot, arm and head welded by exact boolean union
    _m = _mp[0].modifiers.new('u', 'BOOLEAN'); _m.operation = 'UNION'; _m.solver = 'EXACT'; _m.object = _o
    with bpy.context.temp_override(object=_mp[0], active_object=_mp[0]): bpy.ops.object.modifier_apply(modifier=_m.name)
    bpy.data.objects.remove(_o)
_mp[0].name = 'mirror'; _mp[0].data.name = 'mirror'
TRIS['mirror'] = len(_mp[0].data.polygons); [TRIS.pop('mirror_%d' % k, None) for k in range(len(_mp))]
def arch_cut(o):
    for s_ in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.525, depth=0.60, location=(s_ * 0.86, -1.37, 0.465), rotation=(0, math.pi / 2, 0))
        c = bpy.context.active_object; c.data.materials.append(MATS['wheel_well_satin'])
        m = o.modifiers.new('arch', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c; m.material_mode = 'TRANSFER'
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(c)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
arch_cut(shell_o)
shell, bars, core, cap = build_grille()
add('grille_shell', shell, 'paint_body', body, sharp=50); add('grille_bars', bars, 'chrome', body); add('radiator_core', core, 'mech_satin_black', body); add('radiator_cap', cap, 'chrome', body)
ch, gun, blk = build_engine(); add('engine_chrome', ch, 'chrome', body); add('engine_block', gun, 'mech_gunmetal', body); add('engine_black', blk, 'mech_satin_black', body)
fr, ch2, blk2 = build_chassis(); add('frame', fr, 'mech_satin_frame', body, sharp=60); add('chassis_chrome', ch2, 'chrome', body); add('chassis_black', blk2, 'mech_satin_black', body)
lch, lens, tail, plate = build_lamps(); add('lamp_chrome', lch, 'chrome', body); add('lamp_head', lens, 'lamp_head_lens', body); add('lamp_tail', tail, 'lamp_tail_lens', body); add('plate', plate, 'plate_number', body)
add('panel_lines', panel_lines(), 'satin_black', body)
add('belt_molding', belt_molding(), 'paint_body', body)
# firewall + interior hint (seen through the glass): dark cabin volume, seat back, steering wheel
add('cabin', merge(rbox((0, -0.45, 1.36), (1.10, 0.10, 0.36), 0.05, 4), rbox((0, 0.30, 1.30), (1.12, 0.12, 0.10), 0.03, 3)), 'interior', body)
sw = lathe([(0.17, -0.012), (0.185, 0.0), (0.17, 0.012), (0.155, 0.0)], 32, 'y')
add('steering', (xf(sw[0], rotm('X', math.radians(-35)), (-0.30, 0.20, 1.42)), sw[1]), 'mech_satin_black', body)

WHEELS = {  # name: (x, y, z, rim_d, rim_w, od, tw, front)
    'wheel_front_l': (-0.88, 1.57, 0.42, 0.42, 0.17, 0.84, 0.20, True),
    'wheel_front_r': (0.88, 1.57, 0.42, 0.42, 0.17, 0.84, 0.20, True),
    'wheel_rear_l': (-0.81, -1.37, 0.465, 0.45, 0.30, 0.93, 0.36, False),
    'wheel_rear_r': (0.81, -1.37, 0.465, 0.45, 0.30, 0.93, 0.36, False),
}
for nm, (x, y, z, rd, rw, od, tw, fr_) in WHEELS.items():
    # one node per wheel (the game spins nodes named 'wheel'; ModelForge wants exactly four)
    tyre, rim, back = wheel_mesh(rd, rw, od, tw, fr_)
    flip = (lambda VF: VF) if x > 0 else (lambda VF: mirror_x(*VF))
    parts = [flip(tyre), flip(rim), flip(back)]
    V, F = merge(*parts); mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    w = obj(nm, V, F, ['rubber_tyre', 'chrome', 'wheel_hub_gunmetal'], mi=mi, parent=root); w.location = (x, y, z)

# ------------------------------------------------------------------ cleanup: weld exact duplicates, drop zero-area faces
import bmesh
def clean_mesh(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bm.to_mesh(o.data); bm.free(); o.data.update()
for o in [o for o in SC.objects if o.type == 'MESH']: clean_mesh(o)

# ------------------------------------------------------------------ ambient occlusion -> COLOR_0 (Cycles vertex bake)
def bake_ao():
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 64 if not LO else 32
    meshes = [o for o in SC.objects if o.type == 'MESH']
    for o in meshes:
        o.data.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); o.data.color_attributes.active_color = o.data.color_attributes['Col']
    w = bpy.data.worlds.new('w'); SC.world = w
    for o in meshes:
        for s in SC.objects: s.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        SC.render.bake.target = 'VERTEX_COLORS'
        SC.cycles.bake_type = 'AO'
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        # remap: ao 0..1 -> 0.35..1 (keep it soft), store in sRGB byte colors as grey
        ca = o.data.color_attributes['Col']; n = len(ca.data); a = np.zeros(n * 4); ca.data.foreach_get('color', a); a = a.reshape(-1, 4)
        g = 0.38 + 0.62 * a[:, 0] ** 0.8; a[:, 0] = a[:, 1] = a[:, 2] = g; a[:, 3] = 1; ca.data.foreach_set('color', a.reshape(-1))
        if o.name == 'windshield_glass':
            # v4: the pane lies 4 mm over the painted cowl, so the bake sees it as fully shut in (0.38, near black).
            # Real glass is lit from outside; give it the same shade as the side and rear glass (median 0.98).
            a[:, 0] = a[:, 1] = a[:, 2] = 0.98; ca.data.foreach_set('color', a.reshape(-1))
if AO: bake_ao()

SC['birco'] = json.dumps({'vehicle': 'hotrod', 'blueprint': 'hr_g7c', 'method': 'GT40 G6 way: analytic surfaces + parts + baked AO; G7 one-skin cab'})
print('REPORT', json.dumps({'tris_total': int(sum(TRIS.values())), 'tris': {k: int(v) for k, v in sorted(TRIS.items(), key=lambda kv: -kv[1])}}))
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
