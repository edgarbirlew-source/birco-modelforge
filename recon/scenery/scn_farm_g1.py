"""Farm and ranch scenery kit v1 (2026-11-28) for the Cross Country Chaos maps (today drawn in code by car-game src/heartland.js).

Every variant and every LOD is ONE closed solid: the pieces (closed boxes, prisms and lathed shapes) are joined with a real
boolean union (manifold3d), so nothing pokes through anything and there are no open edges, inside-out or floating pieces
(Edgar's rule for the cacti, 2026-11-28: "closed up and fix intersections"). Crisp flat-shaded edges; each face takes the
colour of the piece it lies on (painted trim, doors, roofs ...). Metres, Y up, fronts face -Z.

    pip install manifold3d trimesh scipy
    python recon/scenery/scn_farm_g1.py            -> host/public/models/data/scn_farm_v1.glb  (+ check report)
"""
import math, os, sys
import numpy as np
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scnlib import Kit, Part, s2l, fbm

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')

C = dict(barn=0xa8302a, barnDk=0x7a2420, trim=0xf0ece0, roof=0x4a4a50, tin=0x8a9098, rust=0x8a5a3a, wood=0x8a6a48, woodDk=0x5a4430,
         grey=0x8a8478, greyDk=0x6a645a, conc=0xc8c0b0, concDk=0x9a9284, steel=0xa8b0b8, steelDk=0x5a6068, hay=0xd8b060, hayDk=0xb08a40,
         glass=0x2a3440, white=0xf4f4f0, blue=0x2e4e80, blueLt=0x3a6aa8, water=0x3a5a6a)


def rot(yaw=0., pitch=0., roll=0.):
    """yaw about Y, pitch about X, roll about Z (radians), applied roll, pitch, then yaw"""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def align(d):
    """rotation taking +Y to direction d"""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); y = np.array([0, 1., 0])
    v = np.cross(y, d); c = float(y @ d)
    if np.linalg.norm(v) < 1e-9: return np.eye(3) if c > 0 else np.diag([1., -1, -1])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def lathe(profile, sec):
    """surface of revolution about Y. profile [(r, y), ...]: from the axis to the axis (solid), or a closed loop (ring)"""
    P = []
    for r, y in profile:
        if not P or (abs(P[-1][0] - r) > 1e-9 or abs(P[-1][1] - y) > 1e-9): P.append((float(r), float(y)))
    solid = P[0][0] == 0 and P[-1][0] == 0
    V, F = [], []
    ang = [2 * math.pi * k / sec for k in range(sec)]
    idx = []
    for r, y in P:
        if r == 0: V.append((0, y, 0)); idx.append([len(V) - 1] * sec)
        else:
            row = []
            for a in ang: V.append((r * math.cos(a), y, r * math.sin(a))); row.append(len(V) - 1)
            idx.append(row)
    rows = list(range(len(P))) + ([] if solid else [0])
    for i in range(len(rows) - 1):
        A, B = idx[rows[i]], idx[rows[i + 1]]
        for k in range(sec):
            a0, a1, b0, b1 = A[k], A[(k + 1) % sec], B[k], B[(k + 1) % sec]
            if a0 != a1: F.append((a0, b0, a1))
            if b0 != b1: F.append((a1, b0, b1))
    m = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    m.merge_vertices(); m.remove_unreferenced_vertices()
    if m.volume < 0: m.invert()
    return m


def sweep(secs):
    """closed tube through cross-sections (each an (m, 3) ring in the same order; the last may be a single tip point).
    Built directly as one closed surface (no union of overlapping hulls, which leaves pinched edges where they graze)."""
    V = np.vstack(secs); m = len(secs[0]); F = []; off = 0
    for i in range(len(secs) - 1):
        n1 = len(secs[i + 1])
        for k in range(m):
            a, b = off + k, off + (k + 1) % m
            if n1 == 1: F.append((a, b, off + m))
            else: c, d = off + m + k, off + m + (k + 1) % m; F += [(a, b, d), (a, d, c)]
        off += m
    for k in range(1, m - 1): F.append((0, k + 1, k))                                   # base cap
    if len(secs[-1]) > 1:
        for k in range(1, m - 1): F.append((off, off + k, off + k + 1))                 # end cap
    M = trimesh.Trimesh(V, np.array(F), process=False)
    M.fix_normals()
    if M.volume < 0: M.invert()
    return M


def prism(pts, z0, z1):
    """closed extrusion along Z of a star-shaped polygon pts [(x, y), ...] (counter-clockwise)"""
    pts = np.asarray(pts, float); n = len(pts); c = pts.mean(0)
    V = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts] + [(c[0], c[1], z0), (c[0], c[1], z1)]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i), (2 * n, j, i), (2 * n + 1, n + i, n + j)]
    m = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    if m.volume < 0: m.invert()
    return m


class Build:
    """pieces of one variant at one LOD -> one closed coloured solid"""
    def __init__(self, lod):
        self.lod, self.pieces = lod, []
        self.sec = (24, 14, 8)[lod]

    def put(self, m, col, R=None, at=(0, 0, 0)):
        m = m.copy()
        if R is not None: m.vertices = m.vertices @ np.asarray(R).T
        m.vertices = m.vertices + np.asarray(at, float)
        self.pieces.append((m, col)); return m

    def box(self, c, size, col, R=None):
        return self.put(trimesh.creation.box(extents=size), col, R, c)

    def rod(self, a, b, r, col, sec=None, r2=None):
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2
        m = lathe([(0, 0), (r, 0), (r2, L), (0, L)], sec or max(6, self.sec // 2))
        return self.put(m, col, align(b - a), a)

    def lathe(self, profile, col, at=(0, 0, 0), R=None, sec=None):
        return self.put(lathe(profile, sec or self.sec), col, R, at)

    def solid(self):
        ms = [m for m, _ in self.pieces]
        # boolean union in manifold3d, then simplify: collapses the hair-thin slivers a union leaves where surfaces graze,
        # so no two separate vertices sit within 0.1 mm (welding by position, as check_closed.py does, stays manifold)
        import manifold3d as mf
        # nudge each piece by a fraction of a millimetre (fixed seed): pieces placed exactly on each other's faces or edges
        # otherwise meet edge-on, and the union keeps a pinched edge there
        jr = np.random.default_rng(7); ms = [m.copy() for m in ms]
        for m in ms: m.vertices = m.vertices + jr.normal(size=3) * 3e-4
        M = [mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))) for m in ms]
        R = (M[0] if len(M) == 1 else mf.Manifold.batch_boolean(M, mf.OpType.Add)).simplify(1e-4).to_mesh()
        U = trimesh.Trimesh(np.asarray(R.vert_properties)[:, :3].astype(float), np.asarray(R.tri_verts), process=False)
        # touching coplanar faces can leave flat zero-volume slivers (two back-to-back triangles): drop them
        bs = U.split(only_watertight=False)
        if len(bs) > 1:
            keep = [b for b in bs if abs(b.volume) > 1e-6]
            U = trimesh.util.concatenate(keep); U = trimesh.Trimesh(U.vertices, U.faces, process=False); U.remove_unreferenced_vertices()
        if U.volume < 0: U.invert()
        # colour: each face takes the piece it lies on (later, smaller detail pieces win ties)
        cen = U.triangles_center; best = np.full(len(cen), np.inf); who = np.zeros(len(cen), int)
        for i, m in enumerate(ms):
            lo, hi = m.bounds[0] - 2e-3, m.bounds[1] + 2e-3
            sel = np.where(np.all((cen >= lo) & (cen <= hi), axis=1))[0]
            if not len(sel): continue
            _, d, _ = trimesh.proximity.closest_point(m, cen[sel])
            win = d <= best[sel] + 1e-4
            best[sel[win]] = np.minimum(best[sel[win]], d[win]); who[sel[win]] = i
        col = np.zeros((len(cen), 3))
        for i, (_, c) in enumerate(self.pieces):
            s = who == i
            if not s.any(): continue
            col[s] = c(cen[s]) if callable(c) else np.array(s2l(c))
        weather = .86 + .22 * fbm(cen * .35, 3, 7)[:, None]
        ground = (.72 + .28 * np.clip(cen[:, 1] / 1.6, 0, 1))[:, None]
        col = np.clip(col * weather * ground, 0, 1)
        return U, col

    def part(self):
        U, col = self.solid()
        p = Part('solid', 'farm')
        N = U.face_normals
        for f, (a, b, c) in enumerate(U.faces):
            i = p.v(U.vertices[a], N[f], col[f]); p.v(U.vertices[b], N[f], col[f]); p.v(U.vertices[c], N[f], col[f]); p.tri(i, i + 1, i + 2)
        return [p], U


def lin(c, k):
    return [v * k for v in s2l(c)]


# ------------------------------------------------------------------ variants
def barn_red(lod):
    B = Build(lod); W, L, Hw = 12., 20., 5.
    a1, l1, a2 = .95, 4.2, .38
    k = (W / 2 - math.cos(a1) * l1, Hw + math.sin(a1) * l1); top = k[1] + math.tan(a2) * k[0]
    prof = [(-W / 2, Hw), (-k[0], k[1]), (0, top), (k[0], k[1]), (W / 2, Hw)]
    B.box((0, .25, 0), (W + .3, .5, L + .3), C['conc'])                                           # foundation
    B.box((0, Hw / 2 + .2, 0), (W, Hw - .4 + .01, L), C['barn'])                                    # walls
    B.put(prism(prof, -L / 2, L / 2), C['barn'])   # gambrel gable mass
    for sx in (-1, 1):                                                                             # roof slabs with overhang
        for (x0, y0), (x1, y1) in (((sx * (W / 2 + .45), Hw - .3), (sx * k[0], k[1])), ((sx * k[0], k[1]), (0, top))):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2; ln = math.hypot(x1 - x0, y1 - y0) + .25; ang = math.atan2(y1 - y0, x1 - x0)
            nx, ny = -math.sin(ang), math.cos(ang)
            if nx * sx < 0 and ny < 0: nx, ny = -nx, -ny
            B.box((mx + nx * .12 * (1 if ny > 0 else -1), my + abs(ny) * .12, 0), (ln, .22, L + 1.0), C['roof'], rot(roll=ang))
    B.box((0, top + .1, 0), (.5, .18, L + 1.0), C['tin'])                                           # ridge cap
    for f in (-1, 1):                                                                              # big doors, X braces, loft door
        z = f * L / 2
        if lod < 2:
            B.box((0, 2.0, z + f * .06), (W * .42, 3.9, .14), C['barnDk'])
            tw = .26
            for e in (-1, 1): B.box((e * W * .21, 2.0, z + f * .14), (tw, 4.1, .1), C['trim'])
            B.box((0, 4.05, z + f * .14), (W * .42 + tw, tw, .1), C['trim'])
            if lod == 0:
                B.box((0, 2.0, z + f * .14), (tw, 3.9, .1), C['trim'])
                for d in (-1, 1):
                    for e in (-1, 1):
                        cx = e * W * .105; ang = math.atan2(3.9, W * .21) * d * e
                        B.box((cx, 2.0, z + f * .14), (math.hypot(W * .21, 3.9) - .3, .2, .08), C['trim'], rot(roll=ang))
            B.box((0, Hw + 1.4, z + f * .05), (2.2, 2.4, .12), C['barnDk'])
            B.box((0, Hw + 1.4, z + f * .02), (2.6, 2.8, .1), C['trim'])
        if lod == 0:                                                                               # hay hood over the loft door
            hp = [(-1.0, 0), (0, .9), (1.0, 0)]
            B.put(prism([(x * 1.15, y * 1.1 + top - 1.25) for x, y in hp], min(z - f * .3, z + f * 1.3), max(z - f * .3, z + f * 1.3)), C['roof'])
            B.rod((0, top - 1.15, z + f * 1.25), (0, top - 1.45 - .9, z + f * 1.25), .05, C['steelDk'], sec=6)
    for sx in (-1, 1):
        for f in (-1, 1): B.box((sx * (W / 2 + .04), Hw / 2 + .2, f * (L / 2 + .04)), (.3, Hw - .2, .3), C['trim'])   # corner boards
        if lod < 2:
            for zz in np.linspace(-L / 2 + 2.6, L / 2 - 2.6, 4):                                    # windows
                B.box((sx * (W / 2 + .03), 3.1, zz), (.12, 1.35, 1.25), C['trim'])
                B.box((sx * (W / 2 + .08), 3.1, zz), (.08, 1.05, .95), C['glass'])
                if lod == 0:
                    B.box((sx * (W / 2 + .11), 3.1, zz), (.05, 1.05, .08), C['trim']); B.box((sx * (W / 2 + .11), 3.1, zz), (.05, .08, .95), C['trim'])
        if lod == 0:                                                                               # vertical board battens
            for zz in np.arange(-L / 2 + .45, L / 2 - .3, .5):
                B.box((sx * (W / 2 + .02), Hw / 2 + .2, zz), (.05, Hw - .45, .07), (lambda P: np.tile(lin(C['barn'], .8), (len(P), 1))))
    if lod < 2:                                                                                    # cupola with a pyramid roof and weather vane
        B.box((0, top + .7, 0), (1.5, 1.4, 1.5), C['trim'])
        if lod == 0:
            for e in (-1, 1): B.box((0, top + .75, e * .76), (1.1, .9, .06), C['steelDk']); B.box((e * .76, top + .75, 0), (.06, .9, 1.1), C['steelDk'])
        B.lathe([(0, 0), (1.25, 0), (0, 1.0)], C['roof'], at=(0, top + 1.35, 0), R=rot(yaw=math.pi / 4), sec=4)
        if lod == 0:
            B.rod((0, top + 2.3, 0), (0, top + 3.3, 0), .03, C['steelDk'], sec=6)
            B.box((0, top + 3.0, 0), (.04, .06, .9), C['steelDk']); B.box((0, top + 3.0, .42), (.04, .3, .18), C['steelDk'])
    return B


def barn_old(lod):
    B = Build(lod); W, L, Hw = 10., 16., 4.5; ridge = Hw + 5 * math.tan(math.radians(38))
    grey = lambda P: np.array(s2l(C['grey']))[None] * (.85 + .25 * fbm(P * np.array([2.5, .2, 2.5]), 2, 3))[:, None]
    B.box((0, .15, 0), (W + .2, .3, L + .2), C['greyDk'])
    B.box((0, Hw / 2 + .15, 0), (W, Hw - .3 + .01, L), grey)
    B.put(prism([(-W / 2, Hw - .02), (W / 2, Hw - .02), (0, ridge)], -L / 2, L / 2), grey)
    ang = math.atan2(ridge - Hw, W / 2)
    rustc = lambda P: np.array(s2l(C['rust']))[None] * (.7 + .5 * fbm(P * .6, 3, 5))[:, None]
    for sx in (-1, 1):
        ln = math.hypot(W / 2, ridge - Hw) + .6
        B.box((sx * W / 4 + sx * .02, (Hw + ridge) / 2 + .05, 0), (ln, .12, L + .8), rustc, rot(roll=-sx * ang))
        if lod == 0:
            for zz in np.arange(-L / 2, L / 2 + .3, .6):                                          # tin ribs
                B.box((sx * W / 4 + sx * .09, (Hw + ridge) / 2 + .22, zz), (ln, .05, .05), rustc, rot(roll=-sx * ang))
    # lean-to shed on the right
    x0 = W / 2; B.box((x0 + 2.0, 1.6, 2.0), (4.0, 3.2, 10.), grey)
    a2 = math.atan2(1.4, 4.4); B.box((x0 + 2.0, 3.9 - .15, 2.0), (4.7, .12, 10.6), rustc, rot(roll=-a2))
    for f in (-1,):
        B.box((0, 1.8, f * (L / 2 + .04)), (3.6, 3.4, .1), C['woodDk'])                             # dark door opening
        if lod < 2:
            B.box((0, 3.6, f * (L / 2 + .08)), (4.0, .2, .1), C['greyDk'])
            for e in (-1, 1): B.box((e * 1.9, 1.8, f * (L / 2 + .08)), (.2, 3.6, .1), C['greyDk'])
        B.box((0, Hw + 1.3, f * (L / 2 + .04)), (1.4, 1.5, .1), C['woodDk'])
    if lod == 0:
        for sx in (-1, 1):
            for zz in np.arange(-L / 2 + .4, L / 2 - .2, .55): B.box((sx * (W / 2 + .02), Hw / 2 + .15, zz), (.05, Hw - .35, .08), grey)
    return B


def silo_concrete(lod):
    B = Build(lod); r, h = 2.8, 17.
    stave = lambda P: np.array(s2l(C['conc']))[None] * (.9 + .12 * np.sin(np.floor(P[:, 1] / .76) * 2.4)[:, None] * .5 + .08 * fbm(P * .8, 2, 2)[:, None])
    ys = list(np.arange(0, h, .76)) + [h]
    B.lathe([(0, 0)] + [(r, y) for y in ys] + [(r * .96, h + .55), (r * .72, h + 1.4), (r * .38, h + 1.95), (0, h + 2.1)], stave)
    B.lathe([(0, h + .02), (r + .08, h + .02), (r * .96 + .08, h + .6), (r * .72 + .06, h + 1.45), (r * .38 + .04, h + 2.0), (0, h + 2.18)], C['tin'])
    if lod < 2:
        for y in np.arange(1.0, h, 1.52 if lod == 0 else 3.04): B.lathe([(r - .05, y), (r + .06, y), (r + .06, y + .1), (r - .05, y + .1)], C['steelDk'])
        B.box((r + .35, h / 2 + .6, 0), (.9, h + 1.2, .9), C['concDk'])                                 # chute
        B.box((r + .35, h + 1.5, 0), (1.0, .8, 1.0), C['tin'])
    if lod == 0:
        for e in (-1, 1): B.rod((r + .81, .3, e * .25), (r + .81, h, e * .25), .03, C['steelDk'], sec=6)
        for y in np.arange(.6, h, .45): B.rod((r + .81, y, -.25), (r + .81, y, .25), .02, C['steelDk'], sec=4)
    return B


def silo_blue(lod):
    B = Build(lod); r, h = 3.2, 19.
    B.box((0, .2, 0), (2 * r + .8, .4, 2 * r + .8), C['conc'])
    B.lathe([(0, .4)] + [(r, y) for y in np.linspace(.4, h, 12)] + [(r * .9, h + 1.0), (r * .6, h + 1.9), (r * .25, h + 2.35), (0, h + 2.45)], C['blue'])
    if lod < 2:
        B.lathe([(r - .1, h - 2.6), (r + .04, h - 2.6), (r + .04, h - 1.4), (r - .1, h - 1.4)], C['white'])           # painted band
        B.box((0, 1.5, -r - .3), (1.6, 2.2, .8), C['steelDk'])                                       # unloader
        B.lathe([(0, h + 2.4), (.35, h + 2.4), (.35, h + 2.8), (0, h + 3.0)], C['steel'], sec=8)
    if lod == 0:
        for e in (-1, 1): B.rod((r + .3, .4, e * .25 + .5), (r + .3, h + .8, e * .25 + .5), .03, C['steel'], sec=6)
        for y in np.arange(1.0, h + .6, .45): B.rod((r + .3, y, .25), (r + .3, y, .75), .02, C['steel'], sec=4)
        for y in np.arange(3.0, h + .6, 1.2): B.lathe([(.55, 0), (.6, 0), (.6, .06), (.55, .06)], C['steel'], at=(r + .35, y, .5), sec=10)
    return B


def grain_bin(lod):
    B = Build(lod); r, h = 4.5, 6.2
    n = (120, 60, 24)[lod]
    pts = [((r + (.06 if k % 2 else 0) * (lod < 2)) * math.cos(2 * math.pi * k / n), (r + (.06 if k % 2 else 0) * (lod < 2)) * math.sin(2 * math.pi * k / n)) for k in range(n)]
    corr = lambda P: np.array(s2l(C['steel']))[None] * (.9 + .15 * fbm(P * .5, 2, 4))[:, None]
    B.box((0, .15, 0), (2 * r + 1, .3, 2 * r + 1), C['conc'])
    B.put(prism(pts, -h - .08, -.3), corr, rot(pitch=math.pi / 2))
    B.lathe([(0, h), (r + .3, h), (r + .25, h + .15), (.6, h + 3.1), (0, h + 3.15)], C['tin'])
    if lod < 2:
        B.lathe([(0, h + 3.0), (.7, h + 3.0), (.7, h + 3.4), (.5, h + 3.6), (0, h + 3.7)], C['steel'], sec=10)   # vent cap
        B.box((0, 1.3, -r - .06), (1.4, 2.0, .14), C['steelDk'])                                     # door
    if lod == 0:
        for k in range(12):
            a = 2 * math.pi * k / 12; B.box(((r + .05) * math.cos(a), h / 2, (r + .05) * math.sin(a)), (.12, h - .6, .12), C['steel'], rot(yaw=-a))
        for e in (-1, 1): B.rod((r + .35, .3, 1.5 + e * .22), (r + .35, h + .2, 1.5 + e * .22), .025, C['steelDk'], sec=6)
        for y in np.arange(.6, h, .4): B.rod((r + .35, y, 1.28), (r + .35, y, 1.72), .018, C['steelDk'], sec=4)
    return B


def _bale(B, c, r=.78, w=1.25, yaw=0.):
    rings = lambda P: np.array(s2l(C['hay']))[None] * (.82 + .2 * fbm(P * 3, 2, 8))[:, None]
    prof = [(0, -w / 2)] + [(rr, -w / 2) for rr in np.linspace(.18, r - .1, 4 if B.lod == 0 else 2)] + [(r, -w / 2 + .08), (r, w / 2 - .08)] + \
           [(rr, w / 2) for rr in np.linspace(r - .1, .18, 4 if B.lod == 0 else 2)] + [(0, w / 2)]
    m = B.lathe(prof, rings, at=(c[0], c[1] + r, c[2]), R=rot(yaw=yaw) @ rot(roll=math.pi / 2), sec=(20, 12, 8)[B.lod])
    if B.lod == 0:
        for t in np.linspace(-w / 2 + .2, w / 2 - .2, 3):
            B.lathe([(r - .01, -.03), (r + .015, -.03), (r + .015, .03), (r - .01, .03)], C['white'],
                    at=np.array([c[0], c[1] + r, c[2]]) + rot(yaw=yaw) @ np.array([t, 0, 0]), R=rot(yaw=yaw) @ rot(roll=math.pi / 2), sec=20)
    return m


def bale_round(lod):
    B = Build(lod); _bale(B, (0, 0, 0)); return B


def bales_stack(lod):
    B = Build(lod)
    Y = math.pi / 2; _bale(B, (-.76, 0, 0), yaw=Y); _bale(B, (.76, 0, 0), yaw=Y); _bale(B, (0, 1.2, 0), yaw=Y + .08)
    return B


def bales_square(lod):
    B = Build(lod); bw, bh, bl = 1.0, .45, .36
    hay = lambda P: np.array(s2l(C['hay']))[None] * (.85 + .2 * fbm(P * np.array([6, 2, 6]), 2, 9))[:, None]
    for layer, (n, off) in enumerate(((4, 0), (3, .5), (2, 1.0))):
        for i in range(n):
            x = (i - (n - 1) / 2) * (bw - .04); y = bh / 2 + layer * (bh - .03)
            for row in (-1, 1):
                z = row * (bl / 2 - .03)
                B.box((x, y, z), (bw, bh, bl), hay, rot(yaw=(.03 * ((i + layer + row) % 3 - 1))))
                if lod == 0:
                    for t in (-.25, .25): B.box((x + t, y, z), (.025, bh + .03, bl + .03), C['hayDk'])
    return B


def windpump(lod):
    B = Build(lod); H = 9.; base, tip = 1.5, .28
    legs = [((sx * base, 0, sz * base), (sx * tip, H, sz * tip)) for sx in (-1, 1) for sz in (-1, 1)]
    for a, b in legs:
        B.rod(a, b, .075, C['steel'], sec=6)
        B.box((a[0], .15, a[2]), (.5, .3, .5), C['conc'])
    lv = (2.2, 4.6, 7.0) if lod == 0 else (4.6,) if lod == 1 else ()
    for y in lv:
        t = y / H; s = base + (tip - base) * t
        for (x0, z0), (x1, z1) in (((-s, -s), (s, -s)), ((s, -s), (s, s)), ((s, s), (-s, s)), ((-s, s), (-s, -s))): B.rod((x0, y, z0), (x1, y, z1), .04, C['steel'], sec=5)
    if lod == 0:                                                                                   # X bracing on each face
        ys = (0.2, 2.2, 4.6, 7.0)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            s0 = base + (tip - base) * y0 / H; s1 = base + (tip - base) * y1 / H
            for f in range(4):
                c, sn = [(1, 0), (0, 1), (-1, 0), (0, -1)][f]
                p = lambda s, y, e: (c * s - sn * s * e, y, sn * s + c * s * e)
                B.rod(p(s0, y0, -1), p(s1, y1, 1), .025, C['steel'], sec=4); B.rod(p(s0, y0, 1), p(s1, y1, -1), .025, C['steel'], sec=4)
    B.box((0, H + .05, 0), (1.0, .14, 1.0), C['woodDk'])
    B.box((0, H + .5, 0), (.5, .8, .7), C['steelDk'])                                               # gearbox
    hub = np.array([0, H + .9, -.55])
    B.rod(hub + [0, 0, .5], hub, .14, C['steelDk'], sec=8)
    if lod < 2:
        R0 = rot(pitch=math.pi / 2)
        for rr in ((.55, .6), (1.55, 1.62)):
            B.lathe([(rr[0], -.03), (rr[1], -.03), (rr[1], .03), (rr[0], .03)], C['steel'], at=hub, R=R0, sec=(32, 18)[lod])
        nb = 18 if lod == 0 else 12
        for k in range(nb):
            a = 2 * math.pi * k / nb
            B.box(hub + np.array([math.cos(a), math.sin(a), 0]) * 1.08, (1.15, .34, .035), C['steel'], rot(roll=a) @ rot(yaw=0.0) @ np.array([[1, 0, 0], [0, math.cos(.45), -math.sin(.45)], [0, math.sin(.45), math.cos(.45)]]))
    else:
        B.lathe([(0, -.04), (1.6, -.04), (1.6, .04), (0, .04)], C['steel'], at=hub, R=rot(pitch=math.pi / 2), sec=10)
    B.rod((0, H + .55, .3), (0, H + .55, 2.6), .045, C['steel'], sec=5)                              # tail boom and vane
    B.box((0, H + .75, 2.7), (.05, 1.2, 1.6), C['barn'])
    if lod < 2:                                                                                    # stock tank
        B.lathe([(0, 0), (1.5, 0), (1.5, .75), (1.42, .75), (1.42, .12), (0, .12)], C['steel'], at=(2.6, 0, -1.2))   # open-topped tank
        B.lathe([(0, .1), (1.45, .1), (1.45, .62), (0, .62)], C['water'], at=(2.6, 0, -1.2))
        B.rod((tip * .2, H, 0), (2.0, .7, -1.2), .03, C['steelDk'], sec=4) if lod == 0 else None
    return B


def wind_turbine(lod):
    B = Build(lod); H = 78.
    B.lathe([(0, 0), (6.5, 0), (6.5, .8), (2.3, .8)] + [(2.3 - .9 * t, .8 + (H - .8) * t) for t in np.linspace(0, 1, 6)] + [(0, H)], C['white'], sec=(28, 16, 10)[lod])
    B.lathe([(0, 0), (6.5, 0), (6.5, .8), (0, .8)], C['conc'], sec=(28, 16, 10)[lod])
    if lod == 0:
        for y in (26, 52): B.lathe([(2.3 - .9 * y / H, y), (2.3 - .9 * y / H + .08, y), (2.3 - .9 * y / H + .08, y + .3), (2.3 - .9 * y / H, y + .3)], C['steel'], sec=28)
    B.box((0, H + 1.5, 1.2), (3.4, 3.2, 10.), C['white'])
    if lod < 2: B.box((0, H + 3.2, 3.5), (2.4, .3, 3.4), C['steel'])
    hubc = np.array([0, H + 1.7, -3.6])
    B.lathe([(0, 0), (1.6, 0), (1.5, 1.2), (.9, 2.4), (0, 3.0)], C['white'], at=hubc, R=rot(pitch=-math.pi / 2), sec=(20, 12, 8)[lod])
    for kb in range(3):
        a = 2 * math.pi * kb / 3 + .4
        span = np.linspace(0, 1, (7, 4, 2)[lod])
        secs = []
        for t in span:
            rr = 1.2 + 37 * t; chord = (2.6 if t < .2 else 2.6 - 2.0 * (t - .2) / .8) * (1 if t > .05 else .7); th = .55 if t < .1 else .32 * (1 - t) + .08
            tw = math.radians(18 * (1 - t))
            ell = [(chord * .5 * math.cos(q), th * .5 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
            pts = [np.array([x * math.cos(tw) - y * math.sin(tw), rr, x * math.sin(tw) + y * math.cos(tw)]) for x, y in ell]
            secs.append(np.array(pts))
        Rk = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        B.put(sweep(secs), C['white'], Rk, hubc + np.array([0, 0, -1.0]))
    return B


def water_tower(lod):
    B = Build(lod); H, r = 20., 5.5; legR = r * .8
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        B.rod((math.cos(a) * legR * 1.15, 0, math.sin(a) * legR * 1.15), (math.cos(a) * legR, H + .5, math.sin(a) * legR), .3, C['steel'], sec=8)
        B.box((math.cos(a) * legR * 1.15, .3, math.sin(a) * legR * 1.15), (1.2, .6, 1.2), C['conc'])
    if lod < 2:
        for y in ((6.5, 13.0) if lod == 0 else (10.0,)):
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2; b = a + math.pi / 2; rr = legR * (1.15 - .15 * y / (H + .5))
                B.rod((math.cos(a) * rr, y, math.sin(a) * rr), (math.cos(b) * rr, y, math.sin(b) * rr), .12, C['steel'], sec=6)
    if lod == 0:
        for y0, y1 in ((.6, 6.5), (6.5, 13.0), (13.0, H)):
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2; b = a + math.pi / 2
                ra = legR * (1.15 - .15 * y0 / (H + .5)); rb = legR * (1.15 - .15 * y1 / (H + .5))
                B.rod((math.cos(a) * ra, y0, math.sin(a) * ra), (math.cos(b) * rb, y1, math.sin(b) * rb), .045, C['steelDk'], sec=4)
                B.rod((math.cos(b) * ra, y0, math.sin(b) * ra), (math.cos(a) * rb, y1, math.sin(a) * rb), .045, C['steelDk'], sec=4)
    B.lathe([(0, H - 2.2), (r * .5, H - 1.6), (r * .85, H - .6), (r, H)] + [(r, H + y) for y in np.linspace(0, 8, 5)] + [(r * .85, H + 9.2), (r * .45, H + 10.4), (0, H + 10.9)], C['white'], sec=(32, 18, 10)[lod])
    if lod < 2:
        B.lathe([(r - .1, H + 3.0), (r + .05, H + 3.0), (r + .05, H + 5.0), (r - .1, H + 5.0)], C['blueLt'], sec=(32, 18)[lod])
        B.lathe([(r - .1, H - .15), (r + 1.0, H - .15), (r + 1.0, H + .05), (r - .1, H + .05)], C['steel'], sec=(32, 18)[lod])   # balcony
        B.lathe([(0, H + 10.8), (.25, H + 10.8), (.06, H + 11.8), (0, H + 11.9)], C['steelDk'], sec=8)
    if lod == 0:
        for k in range(24):
            a = 2 * math.pi * k / 24; B.rod(((r + .95) * math.cos(a), H, (r + .95) * math.sin(a)), ((r + .95) * math.cos(a), H + 1.1, (r + .95) * math.sin(a)), .03, C['steel'], sec=4)
        B.lathe([(r + .92, H + 1.05), (r + .98, H + 1.05), (r + .98, H + 1.12), (r + .92, H + 1.12)], C['steel'], sec=32)
        for e in (-1, 1): B.rod((legR + .45, .2, e * .25), (r + .7, H, e * .25), .035, C['steelDk'], sec=6)
        for t in np.linspace(.03, .97, 40):
            p = np.array([legR + .45, .2, 0]) * (1 - t) + np.array([r + .7, H, 0]) * t; B.rod(p + [0, 0, -.25], p + [0, 0, .25], .02, C['steelDk'], sec=4)
    return B


VARIANTS = [('barn_red', barn_red, 26), ('barn_old', barn_old, 20), ('silo_concrete', silo_concrete, 10), ('silo_blue', silo_blue, 11),
            ('grain_bin', grain_bin, 13), ('bale_round', bale_round, 4), ('bales_stack', bales_stack, 5), ('bales_square', bales_square, 6),
            ('windpump', windpump, 9), ('water_tower', water_tower, 18), ('wind_turbine', wind_turbine, 0)]


def check(U):
    bodies = U.split(only_watertight=False)
    return dict(watertight=bool(U.is_watertight), winding=bool(U.is_winding_consistent), volume_positive=bool(U.volume > 0), bodies=len(bodies), tris=len(U.faces))


def main(only=None):
    K = Kit('scn_farm'); K.mat('farm', .82)
    x = 0.; report = {}; bad = 0
    for vid, fn, gap in VARIANTS:
        if only and vid not in only: continue
        lods = []
        for lod in (0, 1, 2):
            parts, U = fn(lod).part(); lods.append(parts); r = check(U); report[f'{vid}__lod{lod}'] = r
            ok = r['watertight'] and r['winding'] and r['volume_positive'] and r['bodies'] == 1
            bad += not ok
            print(f"{vid:14s} lod{lod}  tris {r['tris']:6d}  closed {r['watertight']}  outward {r['volume_positive']}  pieces {r['bodies']}  {'OK' if ok else 'PROBLEM'}", flush=True)
        ext = max(abs(np.array(lods[0][0].P)[:, 0]).max(), 1)
        x += ext; K.variant(vid, (x, 0, 0), lods, dict(lod_note='LOD1 and LOD2 stand behind LOD0'), lod_dz=max(8, ext * 3)); x += ext + gap * .3 + 3
    n = K.write(os.path.join(OUT, 'scn_farm_v1.glb'), dict(kit='scn_farm', version=1))
    tot = sum(v['tris'] for v in report.values())
    print('file', n, 'bytes; triangles in file', tot, '; ', 'ALL CLOSED, ONE PIECE EACH' if not bad else f'{bad} problems')
    return report, bad, tot


if __name__ == '__main__':
    main(sys.argv[1:] or None)
