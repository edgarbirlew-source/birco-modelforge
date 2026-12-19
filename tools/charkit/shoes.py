"""Laced sneaker built from separate modelled pieces on the measured shoe footprint (rings of the charkit spec).

Pieces, all in one shoe mesh: upper shell, midsole slab, toe cap, tongue with a flap, four lace bars, padded collar.
Left is built from the spec rings, right is its exact mirror (x -> -x, winding flipped), so the pair always matches.
Colours come from flat gradient swatches (no painted texture, so nothing blurs): one 8 px column per piece in a small block of the atlas.
Units: cm in, metres out (like the other parts)."""
import numpy as np

E = 2.15
SWATCH_W, SWATCH_H = 8, 64
# piece -> (colour at the bottom of the piece, colour at the top); palette names are those of the spec
PIECES = ['upper', 'sole', 'toe', 'lace', 'tongue', 'collar', 'eyelet', 'tread']


def swatch_colours(pal):
    g = lambda k: np.array(pal[k], float)
    return {
        'upper': (g('green_dk') * 1.05, g('green_hi') * 0.97),
        'sole': (g('cream_dk') * 0.98, g('sole')),
        'toe': (g('sole') * 0.99, g('cream')),
        'lace': (g('lace') * 0.96, g('lace')),
        'tongue': (g('green') * 1.02, g('green_hi')),
        'collar': (g('green_dk'), g('green') * 0.97),
        'eyelet': (g('stitch'), g('stitch') * 1.1),
        'tread': (g('cream_dk') * 0.78, g('cream_dk') * 0.92),
    }


def paint_swatch(pal):
    """(SWATCH_H, SWATCH_W * len(PIECES), 3) uint8 image, column k holds the gradient of piece k (v = 0 bottom of the piece, 1 top)"""
    img = np.zeros((SWATCH_H, SWATCH_W * len(PIECES), 3), np.float32); cols = swatch_colours(pal)
    for k, nm in enumerate(PIECES):
        c0, c1 = cols[nm]; t = np.linspace(0, 1, SWATCH_H)[:, None]; img[:, k * SWATCH_W:(k + 1) * SWATCH_W] = (c0 * (1 - t) + c1 * t)[:, None, :]
    return np.clip(img, 0, 255).astype(np.uint8)


class Foot:
    def __init__(s, rings, n=20):
        R = [r for r in rings if r['a'] > 0]; s.R = R; s.n = n
        s.y = np.array([r['y'] for r in R]); s.p = {k: np.array([r.get(k, 0.0) for r in R], float) for k in ('cx', 'cz', 'a', 'b', 'rot')}
        s.ymin, s.ymax = s.y[0], s.y[-1]

    def at(s, y, k):
        return np.interp(y, s.y, s.p[k])

    def pt(s, y, t, out=0.0, up=0.0):
        """point on the ring at height y, angle t (t = pi/2 is the toe), pushed out along the ring by out and raised by up"""
        cx, cz, a, b, rot = (s.at(y, k) for k in ('cx', 'cz', 'a', 'b', 'rot')); a = a + out; b = b + out; ex = 2.0 / E
        ct = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex; st = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex; cr, sr = np.cos(rot), np.sin(rot)
        x = cx + a * ct * cr + b * st * sr; z = cz - a * ct * sr + b * st * cr
        return np.stack([x, np.broadcast_to(np.asarray(y, float) + up, np.shape(x)), z], -1)

    def axis(s, y):
        return np.array([s.at(y, 'cx'), y, s.at(y, 'cz')])


def grid_faces(R, C, wrap=False):
    f = []
    for i in range(R - 1):
        for j in range(C if wrap else C - 1):
            j2 = (j + 1) % C
            a, b, c, d = i * C + j, i * C + j2, (i + 1) * C + j, (i + 1) * C + j2
            f += [(a, c, b), (b, c, d)]
    return np.array(f, int)


def orient_open(V, F, axis_of):
    """flip every face whose normal points toward the shoe axis"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); cen = (a + b + c) / 3
    ax = np.array([axis_of(y) for y in cen[:, 1]]); sgn = np.sign(((cen - ax) * n).sum(1) + 1e-12)
    F = F.copy(); flip = sgn < 0
    if flip.mean() > 0.5: F = F[:, [0, 2, 1]]
    return F


def fix_closed(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = (np.cross(a, b) * c).sum() / 6
    return F if vol > 0 else F[:, [0, 2, 1]]


def cap(V, F, ring_idx, up):
    """close a ring of vertex indices with a fan to its centre"""
    c = V[ring_idx].mean(0); V = np.vstack([V, c]); ci = len(V) - 1; F = list(F)
    for j in range(len(ring_idx)):
        F.append((ci, ring_idx[(j + 1) % len(ring_idx)], ring_idx[j]) if up else (ci, ring_idx[j], ring_idx[(j + 1) % len(ring_idx)]))
    return V, np.array(F, int)


def piece_upper(ft):
    ys = ft.y; n = ft.n; ts = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.array([ft.pt(y, ts) for y in ys]).reshape(-1, 3); F = grid_faces(len(ys), n, wrap=True)
    F = orient_open(V, F, ft.axis)
    ring0 = np.arange(n); V, F = cap(V, F, ring0, up=False)
    return V, F


def piece_sole(ft):
    n = ft.n; ts = np.linspace(0, 2 * np.pi, n, endpoint=False)
    prof = [(0.0, -0.25), (0.35, 0.2), (1.9, 0.38), (2.5, 0.12)]   # (height, outset): a rounded cream midsole, bevelled in at the bottom edge and at the top
    rows = [ft.pt(np.clip(y, ft.ymin, None) if y > 0.6 else ft.ymin, ts, out=o) for y, o in prof]
    for r, (y, o) in zip(rows, prof): r[:, 1] = y
    V = np.array(rows).reshape(-1, 3); F = grid_faces(len(prof), n, wrap=True)
    V, F = cap(V, F, np.arange(n), up=False); V, F = cap(V, F, np.arange((len(prof) - 1) * n, len(prof) * n), up=True)
    return V, fix_closed(V, F)


def patch(ft, ys, ts, off_fn, lift=0.07):
    """surface patch on the upper at rows ys and angles ts, pushed out by off_fn(i, j) (zero on the rim, so the rim sits on the upper)"""
    V = np.array([[ft.pt(y, t, out=off_fn(i, j) + lift) for j, t in enumerate(ts)] for i, y in enumerate(ys)]).reshape(-1, 3)
    F = grid_faces(len(ys), len(ts)); return V, orient_open(V, F, ft.axis)


def piece_toe(ft):
    ys = np.linspace(2.65, 6.2, 6); ts = np.linspace(np.pi / 2 - 0.85, np.pi / 2 + 0.85, 11)
    def off(i, j):
        wy = np.sin(np.pi * (i / (len(ys) - 1))) ** 0.6 if 0 < i < len(ys) - 1 else 0.0; wt = np.sin(np.pi * j / (len(ts) - 1)) ** 0.6 if 0 < j < len(ts) - 1 else 0.0
        return 0.38 * wy * wt
    return patch(ft, ys, ts, off)


def piece_tongue(ft):
    ys = np.linspace(6.9, 11.85, 8); ts = np.linspace(np.pi / 2 - 0.42, np.pi / 2 + 0.42, 7)
    def off(i, j):
        wt = np.sin(np.pi * j / (len(ts) - 1)) ** 0.5 if 0 < j < len(ts) - 1 else 0.0; flap = 0.85 * np.clip((ys[i] - 10.2) / 1.65, 0, 1) ** 1.5
        return 0.16 * wt * (1 if i > 0 else 0) + flap * (0.35 + 0.65 * wt)
    return patch(ft, ys, ts, off)


def prism(path, up, side, w, h):
    """closed box tube along path (K,3): cross-section w wide along 'side', h tall along 'up' (both (K,3))"""
    K = len(path); V = []
    for k in range(K):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append(path[k] + side[k] * sx * w / 2 + up[k] * sy * h / 2)
    V = np.array(V); F = []
    for k in range(K - 1):
        for j in range(4):
            j2 = (j + 1) % 4; a, b, c, d = k * 4 + j, k * 4 + j2, (k + 1) * 4 + j, (k + 1) * 4 + j2; F += [(a, c, b), (b, c, d)]
    F += [(0, 1, 2), (0, 2, 3)]; e = (K - 1) * 4; F += [(e, e + 2, e + 1), (e, e + 3, e + 2)]
    F = np.array(F, int); return V, fix_closed(V, F)


def piece_laces(ft):
    out = []
    for y in (7.5, 8.4, 9.3, 10.2):
        ts = np.linspace(np.pi / 2 - 0.5, np.pi / 2 + 0.5, 6); path = np.array([ft.pt(y, t, out=0.40) for t in ts]); side = np.gradient(path, axis=0); side /= np.linalg.norm(side, axis=1, keepdims=True)
        upv = np.tile([0, 1.0, 0], (len(ts), 1)); out.append(prism(path, upv, side, 0.7, 0.6))
    return merge(out)


def piece_collar(ft):
    n = ft.n; ts = np.linspace(0, 2 * np.pi, n, endpoint=False); m = 4; y0 = ft.ymax - 0.1; r = 0.62
    V = []
    for t in ts:
        c = ft.pt(y0, t, out=0.0); cen = ft.axis(y0); radial = c - cen; radial[1] = 0; radial /= np.linalg.norm(radial)
        for q in np.linspace(0, 2 * np.pi, m, endpoint=False): V.append(c + radial * np.cos(q) * r * 1.1 + np.array([0, 1, 0]) * np.sin(q) * r * 0.9)
    V = np.array(V); F = []
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(m):
            j2 = (j + 1) % m; a, b, c, d = i * m + j, i * m + j2, i2 * m + j, i2 * m + j2; F += [(a, c, b), (b, c, d)]
    F = np.array(F, int); return V, fix_closed(V, F)


def merge(parts):
    V = []; F = []; o = 0
    for v, f in parts: V.append(v); F.append(f + o); o += len(v)
    return np.vstack(V), np.vstack(F)


def vertex_normals(V, F):
    from scipy.spatial import cKDTree
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; fn = np.cross(b - a, c - a)
    # weld coincident vertices (UV-free, same piece) so grid seams shade smoothly
    tr = cKDTree(V); _, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True); inv = inv.ravel()
    acc = np.zeros((inv.max() + 1, 3)); 
    for k in range(3): np.add.at(acc, inv[F[:, k]], fn)
    N = acc[inv]; return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def vamp_warp(V, y0=2.5, z0=4.5, z1=12.5, drop=0.42):
    """lower the toe box: above the sole, heights are squashed more and more towards the toe, so the loft's vertical toe wall becomes a rounded, sloping vamp"""
    V = V.copy(); t = np.clip((V[:, 2] - z0) / (z1 - z0), 0, 1); f = 1 - drop * (t * t * (3 - 2 * t)); up = V[:, 1] > y0
    V[up, 1] = y0 + (V[up, 1] - y0) * f[up]; return V


def tube(path, w, h, ref=(0.0, 1.0, 0.6)):
    """4-sided tube along a path (K,3) with a rounded-by-shading rectangular section; frames follow the path"""
    path = np.asarray(path, float); tg = np.gradient(path, axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
    r = np.tile(np.asarray(ref, float) / np.linalg.norm(ref), (len(path), 1)); side = np.cross(tg, r); side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    up = np.cross(side, tg); up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9); return prism(path, up, side, w, h)


def piece_midsole(ft):
    n = ft.n; ts = np.linspace(0, 2 * np.pi, n, endpoint=False)
    prof = [(0.75, 0.22), (1.6, 0.40), (2.5, 0.12)]   # cream midsole wall, bulging a little, then turned in under the upper
    rows = []
    for y, o in prof: r = ft.pt(max(y, ft.ymin), ts, out=o); r[:, 1] = y; rows.append(r)
    V = np.array(rows).reshape(-1, 3); F = grid_faces(len(prof), n, wrap=True)
    V, F = cap(V, F, np.arange(n), up=False); V, F = cap(V, F, np.arange((len(prof) - 1) * n, len(prof) * n), up=True); return V, fix_closed(V, F)


def piece_tread(ft, n=36):
    """outsole band with a lugged edge: every second segment stands out, so the tread reads from every side"""
    ts = np.linspace(0, 2 * np.pi, n, endpoint=False); lug = np.where(np.arange(n) % 2 == 0, 0.0, 0.2)
    prof = [(0.0, -0.18), (0.14, 0.04), (0.78, 0.06)]; rows = []
    for y, o in prof:
        r = np.array([ft.pt(max(y, ft.ymin), t, out=o + (lug[j] if y > 0.1 else 0.0)) for j, t in enumerate(ts)]); r[:, 1] = y; rows.append(r)
    V = np.array(rows).reshape(-1, 3); F = grid_faces(len(prof), n, wrap=True)
    V, F = cap(V, F, np.arange(n), up=False); V, F = cap(V, F, np.arange((len(prof) - 1) * n, len(prof) * n), up=True); return V, fix_closed(V, F)


def piece_tongue2(ft):
    """padded tongue: a thick strip over the instep that rises above the collar and leans back"""
    ys = np.linspace(7.0, 11.9, 6); pts = [ft.pt(y, np.pi / 2, out=0.42) for y in ys]
    top = pts[-1]
    for k, dy in enumerate((0.9, 1.7), 1): pts.append(top + np.array([0.0, dy, -0.35 * dy * 1.2 - 0.1 * k]))
    path = np.array(pts); K = len(path); tg = np.gradient(path, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    side = np.tile([1.0, 0, 0], (K, 1)); up = np.cross(side, tg); up /= np.linalg.norm(up, axis=1, keepdims=True)
    return prism(path, up, side, 3.4, 0.72)


def piece_laces2(ft):
    """criss-cross laces with thickness between four eyelet rows, a knot, two loops and two tails"""
    ys = (7.6, 8.55, 9.5, 10.4); dt = 0.5; out = []
    L = lambda y: ft.pt(y, np.pi / 2 + dt, out=0.95); Rr = lambda y: ft.pt(y, np.pi / 2 - dt, out=0.95)
    for a, b in zip(ys[:-1], ys[1:]):
        for p, q in ((L(a), Rr(b)), (Rr(a), L(b))):
            m = (p + q) / 2 + np.array([0, 0.05, 0.0]); out.append(tube(np.array([p, m, q]), 0.5, 0.42))
    kn = ft.pt(11.0, np.pi / 2, out=1.0)
    out.append(tube(np.array([L(ys[-1]), (L(ys[-1]) + kn) / 2, kn]), 0.5, 0.42)); out.append(tube(np.array([Rr(ys[-1]), (Rr(ys[-1]) + kn) / 2, kn]), 0.5, 0.42))
    for sg in (1, -1):   # loops: an ellipse standing in the plane of the instep, to each side of the knot
        ph = np.linspace(0, 2 * np.pi, 8, endpoint=False); lp = np.array([kn + np.array([sg * (0.9 + 0.9 * np.cos(a)), 0.9 * np.sin(a) * 0.9 + 0.35, -0.15 * (1 + np.cos(a))]) for a in ph])
        lp = np.vstack([lp, lp[:1]]); out.append(tube(lp, 0.42, 0.4, ref=(0, 0, 1)))
        out.append(tube(np.array([kn, kn + np.array([sg * 0.9, -0.9, 0.2]), kn + np.array([sg * 1.3, -2.0, 0.35])]), 0.42, 0.34))
    return merge(out)


def piece_stitches(ft):
    """raised stitch lines: along the toe cap edge and along each side seam"""
    out = []; ts = np.linspace(np.pi / 2 - 0.85, np.pi / 2 + 0.85, 9); out.append(tube(np.array([ft.pt(6.2, t, out=0.42) for t in ts]), 0.2, 0.14, ref=(0, 1, 0.3)))
    ts2 = np.linspace(np.pi / 2 + 1.05, 3 * np.pi / 2 - 0.15, 9); out.append(tube(np.array([ft.pt(5.0 + 0.0 * t, t, out=0.1) for t in ts2]), 0.2, 0.14, ref=(0, 1, 0)))
    ts3 = np.linspace(np.pi / 2 - 1.05, -np.pi / 2 + 0.15, 9); out.append(tube(np.array([ft.pt(5.0 + 0.0 * t, t, out=0.1) for t in ts3]), 0.2, 0.14, ref=(0, 1, 0)))
    return merge(out)


def build_left(rings, pal, swatch_xy, atlas_size=2048, n=20):
    """returns dict(pos, nrm, uv, idx, wj, name, layer) for shoe_l, plus the upper shell (cm) for the tucking test"""
    ft = Foot(rings, n=n); built = [('upper',) + piece_upper(ft), ('sole',) + piece_midsole(ft), ('tread',) + piece_tread(ft), ('toe',) + piece_toe(ft), ('tongue',) + piece_tongue2(ft),
                                   ('lace',) + piece_laces2(ft), ('eyelet',) + piece_stitches(ft), ('collar',) + piece_collar(ft)]
    built = [(nm, vamp_warp(v) if nm not in ('sole', 'tread') else v, f) for nm, v, f in built]
    V = []; F = []; N = []; UV = []; o = 0; sx, sy = swatch_xy
    for nm, v, f in built:
        k = PIECES.index(nm); nn = vertex_normals(v, f); lo, hi = v[:, 1].min(), v[:, 1].max(); vv = np.clip((v[:, 1] - lo) / max(hi - lo, 1e-6), 0.04, 0.96)
        u = (sx + k * SWATCH_W + SWATCH_W / 2) / atlas_size; w = (sy + vv * (SWATCH_H - 1) + 0.5) / atlas_size
        V.append(v); F.append(f + o); N.append(nn); UV.append(np.stack([np.full(len(v), u), w], 1)); o += len(v)
    V = np.vstack(V); F = np.vstack(F); N = np.vstack(N); UV = np.vstack(UV)
    up_v, up_f = built[0][1], built[0][2]
    return V, F, N, UV, (up_v, up_f)


def to_part(name, V, F, N, UV, bone):
    return dict(name=name, layer='shoes', pos=(V / 100.0).ravel().round(6).tolist(), nrm=N.ravel().round(4).tolist(), uv=UV.ravel().round(6).tolist(), idx=F.ravel().tolist(), wj=[[[bone, 1.0]] for _ in range(len(V))])


def build_pair(spec, swatch_xy, atlas_size=2048):
    """(part_l, part_r, tuck_shells) with the right shoe the exact mirror of the left"""
    sp = [p for p in spec['parts'] if p['name'] == 'shoe_l'][0]
    V, F, N, UV, (uv_, uf_) = build_left(sp['rings'], spec['palette'], swatch_xy, atlas_size)
    pl = to_part('shoe_l', V, F, N, UV, 'foot_l')
    M = np.array([-1, 1, 1.0]); pr = to_part('shoe_r', V * M, F[:, [0, 2, 1]], N * M, UV, 'foot_r')
    nu = vertex_normals(uv_, uf_)
    shells = [(uv_, uf_, nu), (uv_ * M, uf_[:, [0, 2, 1]], nu * M)]
    return pl, pr, shells


# ---------------------------------------------------------------- sleeve cuffs
CUFF_ROWS = [(53.0, 2.15, 2.45), (53.2, 2.42, 2.72), (53.6, 2.35, 2.65), (53.9, 2.47, 2.77), (54.3, 2.38, 2.68), (54.6, 2.5, 2.8), (55.0, 2.6, 2.9), (55.5, 2.5, 2.78)]
CUFF_INNER = [(55.5, 2.1, 2.35), (53.0, 2.1, 2.35)]


def cuff_axis(y):
    k = float(np.clip((55.5 - y) / 2.5, 0, 1))   # the wrist runs a little inboard of the sleeve axis; the cuff follows it and meets the sleeve opening on the sleeve axis
    return 19.05 - 0.37 * (y - 54.0) + 0.35 * k, -1.0 - 0.65 * (y - 54.0) + 0.2 * k


def build_cuff_left(n=16):
    """ribbed knit cuff at the end of the sleeve: a closed ring with three ridges, snug on the wrist, its top tucked inside the sleeve opening"""
    ts = np.linspace(0, 2 * np.pi, n, endpoint=False); rows = CUFF_ROWS + CUFF_INNER; V = []
    for y, a, b in rows:
        cx, cz = cuff_axis(y)
        for t in ts: V.append([cx + a * np.cos(t), y, cz + b * np.sin(t)])
    V = np.array(V); F = grid_faces(len(rows), n, wrap=True); R = len(rows); lip = []
    for j in range(n):   # bottom lip joins the last (inner) ring to the first (outer) ring
        j2 = (j + 1) % n; a, b, c, d = (R - 1) * n + j, (R - 1) * n + j2, j, j2; lip += [(a, c, b), (b, c, d)]
    F = np.vstack([F, np.array(lip, int)]); no = len(CUFF_ROWS) - 1
    F = fix_closed(V, F)
    # outer faces are the bands between the first len(CUFF_ROWS) rows (the first 2 * n * no faces)
    return V, F, 2 * n * no


def build_cuffs(spec, swatch_xy, atlas_size=2048):
    """(part_l, part_r, tuck_shells) for the two cuffs, mirrored like the shoes"""
    V, F, nout = build_cuff_left(); N = vertex_normals(V, F)
    lo, hi = V[:, 1].min(), V[:, 1].max(); vv = np.clip((V[:, 1] - lo) / (hi - lo), 0.04, 0.96); k = PIECES.index('collar'); sx, sy = swatch_xy
    UV = np.stack([np.full(len(V), (sx + k * SWATCH_W + SWATCH_W / 2) / atlas_size), (sy + vv * (SWATCH_H - 1) + 0.5) / atlas_size], 1)
    M = np.array([-1, 1, 1.0]); pl = to_part('cuff_l', V, F, N, UV, 'elbow_l'); pl['layer'] = 'top'
    pr = to_part('cuff_r', V * M, F[:, [0, 2, 1]], N * M, UV, 'elbow_r'); pr['layer'] = 'top'
    # the outer surface for the body tuck: faces of the outer bands; outward = away from the axis, so check the winding
    Fo = F[:nout]; M3 = np.array([-1, 1, 1.0])
    shells = [(V, Fo, N), (V * M3, Fo[:, [0, 2, 1]], N * M3)]
    return pl, pr, shells
