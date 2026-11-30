"""First-run vehicle gates: every mistake Edgar or Tom has caught on a vehicle becomes an automatic check here.

Each gate cites the lesson it came from (apprentice/defects/vehicle_review_lessons.json). They run on any vehicle GLB
plus its recipe (recipes/vehicles/<id>.json, which inherits its type from recipes/vehicles/types.json), so a new vehicle
is judged by the same rules as the ones the rules were written from.

  python -m engine.vehicle.gates MODEL.glb --recipe recipes/vehicles/ccc_police.json [--lod LOD.glb] [--out gates.json]

Gate ids (VG = vehicle gate):
  VG01 size         body length / width / height and wheel centres against the recipe spec
  VG02 one_skin_cab painted cab / greenhouse is part of the body skin, not a box set on top, no shoulder overhang (camper shell)
  VG03 windshield   windshield present, left-right symmetric, top and bottom edges level; flat types also square
  VG04 attached     every piece of every part touches something (no floating mirrors, arms or slivers)
  VG05 glass_shade  glass not darkened by baked shading; windshield as bright as the side glass; glass colour not black
  VG06 interior     looking in through the glass you see an interior (seats / dash / cabin), not an empty shell
  VG07 clean_skin   no textures, no photo pixels, no scan wrinkles on the paint
  VG08 palette      paint and livery colours are the recipe's default (e.g. black and white, not navy)
  VG09 legible      livery text and badges big enough to read on a phone
  VG10 seated       mounted parts and accessories sit on the body: no gap, not sunk into it
  VG11 details      the parts a real vehicle of this type has are present
  VG12 proportions  looks like the type: height, width, wheelbase and wheel size ratios inside real-vehicle ranges
  VG13 game_lod     game file under 100k triangles
  VG14 symmetry     left and right pairs (mirrors, lamps, wheels) match
  VG15 laid_on_shade  glass and livery laid on the paint are not darkened by the shade bake
  VG18 crisp_lines  types whose style asks for it show a real horizontal body crease (not soft rounded slabs)
  VG19 lamp_build   every lamp is a real assembly: see-through lens, reflector or bulb behind it, housing depth
  VG20 front_depth  the grille is recessed into the nose (not a flat black slab)
  VG21 finish       real-car finish, not moulded toy plastic: clear-coated paint, no crushed pure-black plastics
  VG22 line_ends    shut lines and seams end on something (no black stub ending in open paint)
  VG23 badge_layer  badges, emblems, logos, brand script, grille badges and plate text are on a badge__ layer
Library / version gates (VG15 served, VG16 master) are in engine/vehicle/library_gates.py.
A game export must then contain none of that layer (engine/vehicle/badges.py --game). That check is not VG23:
VG23 passes a workbench file that still shows the layer, and passes a game file that had it removed.
"""
import argparse, fnmatch, json, math, os, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
from engine.vehicle.glb import Model  # noqa: E402


# ------------------------------------------------------------------ recipe
def deep_merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_recipe(path):
    r = json.load(open(path))
    types = json.load(open(os.path.join(ROOT, 'recipes', 'vehicles', 'types.json')))
    t = types['types'][r['type']]
    merged = deep_merge(deep_merge(types['defaults'], t), r)
    merged['_path'] = os.path.relpath(path, ROOT)
    return merged


# ------------------------------------------------------------------ classification helpers
def match(name, pats):
    # a badge-layer node keeps its old name after the prefix, so kit_livery_star* still hits badge__emblem__kit_livery_star
    from engine.vehicle.badges import bare_name
    names = {name, bare_name(name)}
    return any(fnmatch.fnmatch(n.lower(), p.lower()) for n in names for p in pats)


def is_glass(mn): mn = mn.lower(); return 'glass' in mn and 'mirror' not in mn
def is_paint(mn): return mn.lower().startswith('paint')
def is_livery(mn): return 'livery' in mn.lower()
def is_wheel(pn): return 'wheel' in pn.lower() or 'tyre' in pn.lower() or 'tire' in pn.lower()


INTERIOR_PATS = ['interior*', 'seat*', 'dash*', 'cabin*', 'steering*', 'console*', 'headliner*', 'cockpit*', 'roll*cage*']
MOUNTED_PATS = ['mirror*', 'kit_*', 'acc_*', 'accessory*', 'lightbar*', 'light_bar*', 'pushbar*', 'push_bar*', 'antenna*',
                'spotlight*', 'scoop*', 'spoiler*', 'wing*', 'roof_*', 'rack*', 'rollbar*', 'roll_bar*', 'bumper_guard*', 'snorkel*']


def srgb(c):
    c = np.clip(np.asarray(c[:3], float), 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def lab(rgb255):
    c = np.asarray(rgb255, float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    X, Y, Z = M @ c / np.array([0.95047, 1.0, 1.08883])
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return np.array([116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))])


def weld(V, F, tol=1e-4):
    q = np.round(V / tol).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.ravel()
    return inv, inv[F]


def components(V, F):
    if len(F) == 0: return 0, np.zeros(0, int)
    inv, WF = weld(V, F); n = inv.max() + 1
    r = np.r_[WF[:, 0], WF[:, 1], WF[:, 2]]; c = np.r_[WF[:, 1], WF[:, 2], WF[:, 0]]
    k, lab_ = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)
    return k, lab_[WF[:, 0]]


def surface_samples(V, F, per_m2=40000, cap=4000, rng=None):
    """Vertices plus area-weighted random points, so large flat triangles are represented (spacing ~5 mm)."""
    rng = rng or np.random.default_rng(0)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    A = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = int(min(cap, max(0, A.sum() * per_m2)))
    pts = [V[np.unique(F)]]
    if n > 0 and A.sum() > 0:
        idx = rng.choice(len(F), n, p=A / A.sum())
        u, v = rng.random(n), rng.random(n); s = u + v > 1; u[s], v[s] = 1 - u[s], 1 - v[s]
        pts.append(a[idx] + (b[idx] - a[idx]) * u[:, None] + (c[idx] - a[idx]) * v[:, None])
    return np.vstack(pts)


class Ctx:
    """Everything the gates share: the model, its recipe, part groups and vehicle frame."""

    def __init__(self, glb, recipe):
        self.m = Model(glb); self.r = recipe; self.glb = glb
        m = self.m
        self.body_parts = [p for p in m.parts if not match(p.name, MOUNTED_PATS)]       # body + wheels, no mirrors or kit
        A = np.vstack([p.V for p in self.body_parts]) if self.body_parts else m.all_vertices()
        self.b0, self.b1 = A.min(0), A.max(0)
        self.W, self.L, self.H = (self.b1 - self.b0)       # x = width, y = length, z = height
        O = m.all_vertices(); self.overall = O.max(0) - O.min(0)
        self.wheels = {}
        for p in m.parts:
            if is_wheel(p.name):
                k = p.name.replace('q_', '').split('.')[0]
                self.wheels.setdefault(k, []).append(p.V)
        self.wheel_info = {}
        for k, Vs in self.wheels.items():
            V = np.vstack(Vs); c = (V.min(0) + V.max(0)) / 2
            self.wheel_info[k] = dict(centre=c, d=float(V[:, 2].max() - V[:, 2].min()))
        T, M, C, P = m.triangles()
        self.T, self.TM, self.TC, self.TP = T, M, C, P
        self.mname = np.array([m.mat_name(i) for i in range(len(m.materials))] + [''])
        self.tri_mat = self.mname[np.where(M < 0, len(m.materials), M)]
        self.glass = np.array([is_glass(n) for n in self.tri_mat])
        self.paint = np.array([is_paint(n) and not is_livery(n) for n in self.tri_mat])
        cen = T.mean(1)
        self.cen = cen
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ln = np.linalg.norm(n, axis=1)
        self.area = 0.5 * ln
        n = n / np.maximum(ln, 1e-12)[:, None]
        mid = (self.b0 + self.b1) / 2
        out = cen - np.array([mid[0], mid[1], cen[:, 2].mean() * 0 + mid[2]])
        flip = (n * out).sum(1) < 0
        self.n_out = np.where(flip[:, None], -n, n)      # normals turned to face away from the vehicle centre
        self.mid = mid


GAME_STAGE = {'VG13'}       # only block a game release; a Workbench review can go ahead without the game LOD


def result(gid, name, status, lesson, **kw):
    d = dict(id=gid, name=name, status=status, lessons=lesson, stage='game' if gid in GAME_STAGE else 'review'); d.update(kw); return d


# ------------------------------------------------------------------ VG01 size
def g_size(x):
    s = x.r.get('spec', {}); tol = x.r['tolerances']
    have = dict(length=float(x.overall[1]), width=float(x.overall[0]), height=float(x.overall[2]))
    rows = {}; ok = True
    for k in ('length', 'width', 'height'):
        if k in s:
            d = have[k] - s[k]; lim = max(tol['size_abs_m'], tol['size_rel'] * s[k])
            rows[k] = dict(spec=s[k], model=round(have[k], 3), diff=round(d, 3), limit=round(lim, 3), ok=abs(d) <= lim); ok &= abs(d) <= lim
    wc = s.get('wheel_centres')
    if wc:
        worst = 0.0; miss = []
        for k, c in wc.items():
            if k not in x.wheel_info: miss.append(k); continue
            worst = max(worst, float(np.abs(x.wheel_info[k]['centre'] - np.array(c)).max()))
        rows['wheel_centre_max_diff_m'] = round(worst, 4); rows['missing_wheels'] = miss
        ok &= worst <= tol['wheel_centre_m'] and not miss
    if not rows:
        return result('VG01', 'size', 'SKIP', ['L-R1'], why='recipe has no spec sizes')
    return result('VG01', 'size', 'PASS' if ok else 'FAIL', ['L-R1'], rows=rows,
                  rule=f"overall length, width and height within {tol['size_rel'] * 100:.0f}% or {tol['size_abs_m'] * 100:.0f} cm of the recipe spec; wheel centres within {tol['wheel_centre_m'] * 1000:.0f} mm")


# ------------------------------------------------------------------ belt line (where side glass starts)
def belt_z(x):
    side = x.glass & (np.abs(x.n_out[:, 0]) > 0.5)
    if side.sum() < 3:
        g = x.glass
        if g.sum() < 3: return None
        return float(np.percentile(x.cen[g, 2], 5))
    return float(np.percentile(x.T[side][:, :, 2].min(1), 3))


# ------------------------------------------------------------------ VG02 one-skin cab
def g_cab(x):
    zb = belt_z(x)
    if zb is None:
        return result('VG02', 'one_skin_cab', 'SKIP', ['L-HR1'], why='no glass, no cab to judge')
    ok_sep = x.r['upper_separate_ok']
    above = x.paint & (x.cen[:, 2] > zb + 0.03); below = x.paint & (x.cen[:, 2] < zb - 0.03)
    bad = []
    for k, p in enumerate(x.m.parts):
        sel = x.TP == k
        a_up = float(x.area[sel & above].sum()); a_dn = float(x.area[sel & below].sum())
        if a_up < 0.05 or match(p.name, ok_sep): continue
        if a_dn < 0.3 * a_up:
            bad.append(dict(part=p.name, painted_above_belt_m2=round(a_up, 3), painted_below_belt_m2=round(a_dn, 3)))
    # shoulder overhang: painted cab sides above the belt must not stick out past the body sides just below it
    def half_w(sel):
        if sel.sum() == 0: return 0.0
        return float(np.percentile(np.abs(x.T[sel][:, :, 0]).max(1), 99.5))
    mounted = np.array([match(x.m.parts[k].name, MOUNTED_PATS + ok_sep) for k in range(len(x.m.parts))])[x.TP]
    pp = x.paint & ~mounted
    up = pp & (x.cen[:, 2] > zb + 0.02) & (x.cen[:, 2] < zb + 0.15)
    dn = pp & (x.cen[:, 2] < zb - 0.02) & (x.cen[:, 2] > zb - 0.15)
    hu, hd = half_w(up), half_w(dn)
    over = hu - hd
    st = 'PASS' if not bad and over <= 0.01 else 'FAIL'
    return result('VG02', 'one_skin_cab', st, ['L-HR1'], belt_z=round(zb, 3), separate_upper_shells=bad,
                  cab_half_width_above_belt=round(hu, 3), body_half_width_below_belt=round(hd, 3), overhang_m=round(over, 3),
                  rule='paint above the belt line belongs to a part that continues below it (one skin), and the cab is not wider than the body under it (<= 1 cm)')


# ------------------------------------------------------------------ VG03 windshield
def raster(T2, x0, x1, y0, y1, px=400):
    from PIL import Image, ImageDraw
    S = px / max(1e-6, (x1 - x0)); W, H = px + 1, int((y1 - y0) * S) + 1
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for t in T2: d.polygon([((u - x0) * S, (y1 - v) * S) for u, v in t], fill=255)
    return np.array(im) > 0, S


def g_windshield(x):
    style = x.r.get('windshield', 'curved')
    zb = belt_z(x)
    sel = x.glass & (x.n_out[:, 1] > 0.3) & (x.cen[:, 1] > x.mid[1] - 0.25 * x.L)
    if zb is not None: sel &= x.cen[:, 2] > zb - 0.05
    if sel.sum() < 2:
        return result('VG03', 'windshield', 'FAIL', ['L-HR2'], why='no forward-facing glass found (windshield missing)')
    T = x.T[sel]
    # keep the largest connected sheet in front view (drops stray side-glass slivers)
    P = T.reshape(-1, 3)
    x0, x1, z0, z1 = P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max()
    a, S = raster(T[:, :, [0, 2]], x0, x1, z0, z1)
    from scipy import ndimage
    lab_, n = ndimage.label(a)
    if n > 1:
        sizes = ndimage.sum(a, lab_, range(1, n + 1)); a = lab_ == (1 + int(np.argmax(sizes)))
    ys, xs = np.nonzero(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H, W = a.shape
    cx = (xs.min() + xs.max()) / 2.0
    sym = float((a & a[:, ::-1]).sum() / max(1, (a | a[:, ::-1]).sum()))
    cols = np.nonzero(a.any(0))[0]
    def top_bot(c):
        r = np.nonzero(a[:, c])[0]; return r.min(), r.max()
    ql, qr = int(W * 0.15), int(W * 0.85)
    tl, bl = top_bot(ql); tr, br = top_bot(qr)
    top_tilt = abs(tl - tr) / S; bot_tilt = abs(bl - br) / S
    rect = float(a.mean())
    wt = a[int(H * 0.1)].sum() / W; wb = a[int(H * 0.9)].sum() / W
    ok = sym >= 0.95 and top_tilt <= 0.01 and bot_tilt <= 0.01
    rows = dict(style=style, width_m=round(W / S, 3), height_m=round(H / S, 3), symmetry_iou=round(sym, 3),
                top_edge_tilt_m=round(top_tilt, 4), bottom_edge_tilt_m=round(bot_tilt, 4), fill_of_box=round(rect, 3),
                width_top_over_bottom=round(wt / max(wb, 1e-6), 3))
    if style == 'flat':
        ok &= rect >= 0.90 and 0.9 <= wt / max(wb, 1e-6) <= 1.1
        rule = 'flat windshield: symmetric (IoU >= 0.95), top and bottom level (<= 1 cm), square (fills >= 90% of its box, top width = bottom width within 10%)'
    else:
        rule = 'curved windshield: symmetric (IoU >= 0.95), top and bottom level (<= 1 cm)'
    return result('VG03', 'windshield', 'PASS' if ok else 'FAIL', ['L-HR2'], rows=rows, rule=rule)


# ------------------------------------------------------------------ VG04 attached
def piece_table(x):
    """Every connected piece of every part with its sample points."""
    if hasattr(x, '_pieces'): return x._pieces
    pieces = []
    for k, p in enumerate(x.m.parts):
        n, lab_ = components(p.V, p.F)
        A = p.tri_area()
        for c in range(n):
            s = lab_ == c
            pieces.append(dict(part=p.name, k=k, area=float(A[s].sum()), F=p.F[s], V=p.V))
    x._pieces = pieces
    return pieces


HIDDEN_PATS = INTERIOR_PATS + ['chassis*', 'frame*', 'engine*', 'underbody*', 'exhaust*', 'axle*', 'susp*', 'radiator*', 'shock*', 'q_*']


def g_attached(x):
    """Pieces that touch (gap <= tol) are joined; every group of pieces must reach the main body group.
    A mirror head welded to its arm but not to the door is one floating group (hot rod v2)."""
    t = x.r['attach']; tol = t['group_gap_m']; free = x.r['free_float_ok']
    pieces = piece_table(x)
    pts, lab_ = [], []
    for i, pc in enumerate(pieces):
        s = surface_samples(pc['V'], pc['F'], per_m2=20000, cap=3000)
        pc['S'] = s; pts.append(s); lab_.append(np.full(len(s), i))
    P = np.vstack(pts); Lb = np.concatenate(lab_)
    tree = cKDTree(P)
    pairs = tree.query_pairs(tol, output_type='ndarray')
    a_, b_ = Lb[pairs[:, 0]], Lb[pairs[:, 1]]; d = a_ != b_
    n = len(pieces)
    G = coo_matrix((np.ones(int(d.sum())), (a_[d], b_[d])), shape=(n, n))
    k, grp = connected_components(G, directed=False)
    # main group = the one holding the largest painted body piece
    body_i = max(range(n), key=lambda i: pieces[i]['area'] if not is_wheel(pieces[i]['part']) and not match(pieces[i]['part'], HIDDEN_PATS) else -1)
    main = grp[body_i]
    # parts may mount to the frame or chassis as well as to the body: those groups count as structure
    struct = {main} | {grp[i] for i in range(n) if match(pieces[i]['part'], ['frame*', 'chassis*'])}
    in_main = np.isin(grp, list(struct))
    # exact point-to-triangle distances (sample points alone miss long flat triangles on a door or roof)
    import trimesh
    def tri_mesh(idx):
        Fs = [pieces[i]['V'][pieces[i]['F']] for i in idx]
        T = np.concatenate(Fs) if Fs else np.zeros((0, 3, 3))
        return trimesh.Trimesh(vertices=T.reshape(-1, 3), faces=np.arange(len(T) * 3).reshape(-1, 3), process=False)
    attached = {g for g in struct}
    groups = {g: [i for i in range(n) if grp[i] == g] for g in range(k)}
    gaps = {}
    changed = True
    while changed:                    # join any group whose exact gap to the attached set is within tolerance
        changed = False
        idx = [i for g in attached for i in groups[g]]
        mesh = tri_mesh(idx)
        for g in range(k):
            if g in attached: continue
            S = np.vstack([pieces[i]['S'] for i in groups[g]])
            if len(S) > 1500: S = S[np.random.default_rng(3).choice(len(S), 1500, replace=False)]
            gap = float(trimesh.proximity.closest_point(mesh, S)[1].min())
            gaps[g] = gap
            if gap <= tol: attached.add(g); changed = True
    floating, hidden = [], []
    for g in range(k):
        if g in attached: continue
        mem = groups[g]
        area = sum(pieces[i]['area'] for i in mem)
        names = sorted({pieces[i]['part'] for i in mem})
        if area < t['min_piece_area_m2'] and all(len(pieces[i]['F']) < 4 for i in mem): continue
        if all(match(nm, free) for nm in names): continue
        row = dict(parts=names, pieces=len(mem), area_cm2=round(area * 1e4, 1), gap_to_body_mm=round(gaps[g] * 1000, 1))
        (hidden if all(match(nm, HIDDEN_PATS) for nm in names) else floating).append(row)
    floating.sort(key=lambda f: -f['area_cm2']); hidden.sort(key=lambda f: -f['area_cm2'])
    big = [f for f in floating if f['area_cm2'] >= 1.0]
    return result('VG04', 'attached', 'PASS' if not big else 'FAIL', ['L-HR3', 'L-PR5', 'F350-D026'],
                  pieces=n, groups=int(k), floating=big[:20], floating_count=len(big), tiny_loose_under_1cm2=len(floating) - len(big),
                  hidden_floating=hidden[:10], warnings=[f"{len(hidden)} hidden group(s) (interior, chassis, engine) do not touch the body: " + ', '.join('/'.join(h['parts']) + f" {h['gap_to_body_mm']} mm" for h in hidden[:5])] if hidden else [],
                  rule=f'every visible piece joins the body through touching pieces (gap <= {tol * 1000:.0f} mm); wheels free; interior/chassis/engine gaps are warnings')


# ------------------------------------------------------------------ VG05 glass shade
def g_glass(x):
    g = x.r['glass']
    if x.glass.sum() == 0:
        return result('VG05', 'glass_shade', 'FAIL', ['L-HR4'], why='no glass material on the model')
    regions = {}
    sel = x.glass
    nx, ny = x.n_out[:, 0], x.n_out[:, 1]
    reg = np.where(ny > 0.3, 'windshield', np.where(ny < -0.3, 'rear', 'side'))
    for r in ('windshield', 'side', 'rear'):
        s = sel & (reg == r)
        if s.sum() == 0: continue
        w = x.area[s]
        regions[r] = dict(shade=round(float((x.TC[s].mean(1) * w).sum() / w.sum()), 3), area_m2=round(float(w.sum()), 3))
    # per glass part too (a windshield laid on paint is its own part)
    for k, p in enumerate(x.m.parts):
        s = sel & (x.TP == k)
        if s.sum() and p.name not in ('body_shell',):
            w = x.area[s]; regions['part:' + p.name] = dict(shade=round(float((x.TC[s].mean(1) * w).sum() / w.sum()), 3), area_m2=round(float(w.sum()), 3))
    shades = [v['shade'] for v in regions.values()]
    mats = sorted({n for n in x.tri_mat[sel]})
    albedo = {}
    for mn in mats:
        mi = [m for m in x.m.materials if m['name'] == mn][0]
        c = srgb(mi['color']); albedo[mn] = round(float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]), 3)
    worst = min(shades); spread = max(shades) - min(shades)
    ok = worst >= g['min_vertex_shade'] and spread <= g['max_shade_spread'] and min(albedo.values()) >= g['min_albedo_luma']
    see_through = [dict(material=m['name'], alpha=round(m['color'][3], 2), mode=m['alpha_mode'], transmission=m['transmission'])
                   for m in x.m.materials if is_glass(m['name'])]
    opaque = all(s['alpha'] >= 0.95 and s['mode'] == 'OPAQUE' and not s['transmission'] for s in see_through)
    return result('VG05', 'glass_shade', 'PASS' if ok else 'FAIL', ['L-HR4'], regions=regions, worst_shade=worst, spread=round(spread, 3),
                  albedo_luma=albedo, glass_materials=see_through,
                  warnings=(['glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show'] if opaque else []),
                  rule=f"baked shade on every glass region >= {g['min_vertex_shade']}, regions within {g['max_shade_spread']} of each other, glass colour not black (luma >= {g['min_albedo_luma']})")


# ------------------------------------------------------------------ VG06 interior behind the glass
def g_interior(x):
    g = x.r['glass']
    if x.glass.sum() == 0:
        return result('VG06', 'interior', 'SKIP', ['L-HR5'], why='no glass')
    import trimesh
    keep = ~x.glass
    tm = trimesh.Trimesh(vertices=x.T[keep].reshape(-1, 3), faces=np.arange(keep.sum() * 3).reshape(-1, 3), process=False)
    owner = np.nonzero(keep)[0]
    rng = np.random.default_rng(2)
    gi = np.nonzero(x.glass & (np.abs(x.n_out[:, 2]) < 0.8))[0]
    if len(gi) == 0:
        return result('VG06', 'interior', 'SKIP', ['L-HR5'], why='no upright glass')
    pick = rng.choice(gi, min(300, len(gi)), p=x.area[gi] / x.area[gi].sum())
    o = x.cen[pick] - x.n_out[pick] * 0.01
    d = -x.n_out[pick]
    try:
        loc, ray, tri = tm.ray.intersects_location(o, d, multiple_hits=False)
    except Exception as e:  # pragma: no cover
        return result('VG06', 'interior', 'ERROR', ['L-HR5'], why=f'ray test could not run (pip install rtree): {e}')
    hits = {'interior': 0, 'body (empty shell)': 0, 'nothing': len(pick) - len(set(ray.tolist())), 'other part': 0}
    names = {}
    for r_, t_, l_ in zip(ray, tri, loc):
        ti = owner[t_]; pn = x.m.parts[x.TP[ti]].name; mn = x.tri_mat[ti]
        dist = float(np.linalg.norm(l_ - o[r_]))
        if match(pn, INTERIOR_PATS) or 'interior' in mn.lower() or 'seat' in mn.lower():
            hits['interior'] += 1; names[pn] = names.get(pn, 0) + 1
        elif x.paint[ti] or mn.lower().startswith(('wheel_well', 'body')):
            hits['body (empty shell)'] += 1
        else:
            hits['other part'] += 1; names[pn] = names.get(pn, 0) + 1
    frac = hits['interior'] / len(pick)
    has_interior = any(match(p.name, INTERIOR_PATS) for p in x.m.parts) or any('interior' in n.lower() for n in x.mname)
    ok = frac >= g['interior_hit_min'] or (not g['need_interior'])
    return result('VG06', 'interior', 'PASS' if ok else 'FAIL', ['L-HR5'], rays=len(pick), hits=hits, interior_fraction=round(frac, 3),
                  interior_parts_found=has_interior, seen_through_glass=dict(sorted(names.items(), key=lambda t: -t[1])[:6]),
                  rule=f"at least {int(g['interior_hit_min'] * 100)}% of looks in through the glass land on an interior part (seats, dash, cabin, steering)")


# ------------------------------------------------------------------ VG07 clean skin (no scan, no photo pixels, no wrinkles)
def g_clean(x):
    s = x.r['surface']
    tex = [m['name'] for m in x.m.materials if m['textured']]
    wr = 0; edges = 0; worst = []
    for k, p in enumerate(x.m.parts):
        pm = np.array([is_paint(x.m.mat_name(i)) and not is_livery(x.m.mat_name(i)) for i in p.mat]) if len(p.mat) else np.zeros(0, bool)
        if pm.sum() < 10: continue
        F = p.F[pm]; V = p.V
        inv, WF = weld(V, F)
        N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        e = np.vstack([WF[:, [0, 1]], WF[:, [1, 2]], WF[:, [2, 0]]]); fi = np.tile(np.arange(len(F)), 3)
        e.sort(1)
        key = e[:, 0] * (inv.max() + 1) + e[:, 1]
        o = np.argsort(key); key, fi = key[o], fi[o]
        same = key[1:] == key[:-1]
        a, b = fi[:-1][same], fi[1:][same]
        ang = np.degrees(np.arccos(np.clip((N[a] * N[b]).sum(1), -1, 1)))
        edges += len(ang); w = (ang > s['wrinkle_deg']) & (ang < 120)
        wr += int(w.sum())
    frac = wr / max(1, edges)
    ok = not tex and x.m.images == 0 and frac <= s['max_wrinkle_frac']
    return result('VG07', 'clean_skin', 'PASS' if ok else 'FAIL', ['L-PR1', 'R2', 'L-G7-F4'], textures=x.m.images, textured_materials=tex,
                  paint_edges=edges, wrinkle_edges=wr, wrinkle_fraction=round(frac, 4),
                  rule=f"no textures or photo pixels; at most {s['max_wrinkle_frac'] * 100:.0f}% of paint edges fold more than {s['wrinkle_deg']} deg (scan wrinkles)")


# ------------------------------------------------------------------ VG08 palette
def g_palette(x):
    lv = x.r.get('livery')
    if not lv:
        return result('VG08', 'palette', 'SKIP', ['L-PR2'], why='recipe sets no default livery')
    rows = {}; ok = True
    def mat_rgb(name):
        for m in x.m.materials:
            if m['name'] == name: return (srgb(m['color']) * 255).round().tolist()
        return None
    for mn, want in lv.get('materials', {}).items():
        have = mat_rgb(mn)
        if have is None:
            rows[mn] = dict(want=want, have=None, ok=False); ok = False; continue
        dE = float(np.linalg.norm(lab(have) - lab(want)))
        rows[mn] = dict(want=want, have=have, delta_e=round(dE, 1), ok=dE <= lv.get('max_delta_e', 10)); ok &= dE <= lv.get('max_delta_e', 10)
    for pat in lv.get('required_parts', []):
        hit = [p.name for p in x.m.parts if match(p.name, [pat])]
        rows['part:' + pat] = dict(found=hit[:4], ok=bool(hit)); ok &= bool(hit)
    return result('VG08', 'palette', 'PASS' if ok else 'FAIL', ['L-PR2', 'COLOUR-RULE'], scheme=lv.get('scheme'), rows=rows,
                  rule='each livery material within delta-E 10 of the recipe colour; livery parts present')


# ------------------------------------------------------------------ VG09 legible text and badges
def g_legible(x):
    lg = x.r['legibility']; lv = x.r.get('livery') or {}
    items = lv.get('text', []) + lv.get('badges', [])
    if not items:
        return result('VG09', 'legible', 'SKIP', ['L-PR3'], why='recipe lists no livery text or badges')
    px_per_m = lg['phone_px_across_length'] / max(x.L, 1e-6)
    rows = []; ok = True
    for it in items:
        parts = [p for p in x.m.parts if match(p.name, [it['part']])]
        kind = 'badge' if it in lv.get('badges', []) else 'text'
        if not parts:
            rows.append(dict(part=it['part'], kind=kind, ok=False, why='missing')); ok = False; continue
        hs = []
        for p in parts:
            n, lb = components(p.V, p.F)
            for c in range(n):
                s = p.F[lb == c]; V = p.V[np.unique(s)]
                ext = V.max(0) - V.min(0)
                hs.append(float(ext[2]) if kind == 'text' else float(max(ext[2], np.sort(ext)[1])))
        hs = np.array(hs)
        if kind == 'text':
            big = hs[hs >= 0.5 * hs.max()]       # letters, not dots or punctuation
            size = float(np.median(big)); need = lg['min_text_cap_px']
        else:
            size = float(hs.max()); need = lg['min_badge_px']
        px = size * px_per_m
        rows.append(dict(part=it['part'], kind=kind, size_m=round(size, 3), phone_px=round(px, 1), need_px=need, ok=px >= need)); ok &= px >= need
    return result('VG09', 'legible', 'PASS' if ok else 'FAIL', ['L-PR3'], rows=rows, px_per_m=round(px_per_m, 1),
                  rule=f"on a phone (vehicle length = {lg['phone_px_across_length']} px) letters at least {lg['min_text_cap_px']} px tall and badges at least {lg['min_badge_px']} px")


# ------------------------------------------------------------------ VG10 seated
def g_seated(x):
    t = x.r['attach']
    mounted = [k for k, p in enumerate(x.m.parts) if match(p.name, MOUNTED_PATS) and not match(p.name, x.r['free_float_ok'])]
    if not mounted:
        return result('VG10', 'seated', 'SKIP', ['L-HR3', 'L-ACC1'], why='no mounted parts')
    host = [k for k, p in enumerate(x.m.parts) if k not in mounted and not is_wheel(p.name)]
    HV = np.vstack([surface_samples(x.m.parts[k].V, x.m.parts[k].F, per_m2=15000, cap=20000) for k in host])
    htree = cKDTree(HV)
    # outward normals of the host near each sample: use the triangle normals of host parts
    hostT = np.isin(x.TP, host)
    ctree = cKDTree(x.cen[hostT]); cn = x.n_out[hostT]
    rows = []; ok = True
    samp = {k: surface_samples(x.m.parts[k].V, x.m.parts[k].F, per_m2=20000, cap=3000) for k in mounted}
    host_gap = {k: float(htree.query(S)[0].min()) for k, S in samp.items()}
    seated = {k for k in mounted if host_gap[k] <= t['max_gap_m']}
    via = {}
    grew = True
    while grew:                       # a lens in its housing, a mirror glass in its mirror: seated through the part it sits in
        grew = False
        for k in mounted:
            if k in seated: continue
            for j in list(seated):
                if cKDTree(samp[j]).query(samp[k])[0].min() <= t['max_gap_m']:
                    seated.add(k); via[k] = x.m.parts[j].name; grew = True; break
    for k in mounted:
        S = samp[k]; d, _ = htree.query(S)
        _, j = ctree.query(S)
        q = x.cen[hostT][j]
        signed = ((S - q) * cn[j]).sum(1)
        sink = float(((signed < -t['max_sink_m']) & (d < 0.05)).sum() / max(1, len(S)))
        s_ok = sink <= t['max_sink_frac']; g_ok = k in seated
        rows.append(dict(part=x.m.parts[k].name, gap_mm=round(host_gap[k] * 1000, 1), seated_via=via.get(k), sunk_fraction=round(sink, 3), ok=bool(g_ok and s_ok)))
        ok &= g_ok and s_ok
    # parts that touch only another mounted part (e.g. a lens in its housing) are fine if their group touches the host
    return result('VG10', 'seated', 'PASS' if ok else 'FAIL', ['L-HR3', 'L-ACC1', 'F350-D005'], rows=rows,
                  rule=f"each mounted part or accessory reaches the body within {t['max_gap_m'] * 1000:.0f} mm and no more than {t['max_sink_frac'] * 100:.0f}% of it is sunk over {t['max_sink_m'] * 1000:.0f} mm into the body")


# ------------------------------------------------------------------ VG11 details
def g_details(x):
    req = dict(x.r.get('required', {})); req.update(x.r.get('required_extra', {}))
    names = [p.name for p in x.m.parts]; mats = list(x.mname)
    rows = {}; ok = True
    for what, alts in req.items():
        found = []
        for a in alts:
            pat, _, cnt = a.partition(':') if not a.startswith('mat:') else (a, '', '')
            if a.startswith('mat:'):
                found += [m for m in mats if fnmatch.fnmatch(m.lower(), a[4:].lower())]
            else:
                hit = [n for n in names if fnmatch.fnmatch(n.lower(), pat.lower()) and not n.startswith('q_')]
                if cnt and len(set(hit)) < int(cnt): continue
                found += hit
        rows[what] = sorted(set(found))[:5]; ok &= bool(found)
    missing = [k for k, v in rows.items() if not v]
    return result('VG11', 'details', 'PASS' if ok else 'FAIL', ['L-PR4', 'L-HR5'], missing=missing, found=rows,
                  rule='every detail a real vehicle of this type has is present as a part or material')


# ------------------------------------------------------------------ VG12 proportions
def g_props(x):
    env = x.r.get('proportions', {})
    wb = None
    fr = [v['centre'][1] for k, v in x.wheel_info.items() if 'front' in k]
    rr = [v['centre'][1] for k, v in x.wheel_info.items() if 'rear' in k]
    if fr and rr: wb = float(np.mean(fr) - np.mean(rr))
    wd = max([v['d'] for v in x.wheel_info.values()], default=None)
    have = dict(h_over_l=x.H / x.L, w_over_l=x.W / x.L, wb_over_l=(wb / x.L) if wb else None, wheel_d_over_h=(wd / x.H) if wd else None)
    rows = {}; ok = True
    for k, (lo, hi) in env.items():
        v = have.get(k)
        if v is None: rows[k] = dict(range=[lo, hi], model=None, ok=False); ok = False; continue
        rows[k] = dict(range=[lo, hi], model=round(float(v), 3), ok=lo <= v <= hi); ok &= lo <= v <= hi
    return result('VG12', 'proportions', 'PASS' if ok else 'FAIL', ['L-PR4', 'L-HR1'], type=x.r['type'], rows=rows,
                  rule='height, width, wheelbase and wheel size ratios inside the range of real vehicles of this type')


# ------------------------------------------------------------------ VG13 game LOD
def g_lod(x, lod=None):
    lim = x.r['game_lod']['max_tris']
    master = x.m.tri_count()
    if lod:
        n = Model(lod).tri_count()
        return result('VG13', 'game_lod', 'PASS' if n < lim else 'FAIL', ['R8'], master_tris=master, game_tris=n, game_file=os.path.relpath(lod, ROOT),
                      rule=f'game file under {lim} triangles')
    st = 'PASS' if master < lim else 'FAIL'
    return result('VG13', 'game_lod', st, ['R8'], master_tris=master, game_tris=None,
                  why=None if st == 'PASS' else f"master is {master} triangles and no game LOD was given (build it with {x.r['game_lod']['builder_flag']})",
                  rule=f'game file under {lim} triangles (the master may be larger if a game LOD exists)')


# ------------------------------------------------------------------ VG14 symmetry
def g_symmetry(x):
    rows = []; ok = True
    names = {p.name: p for p in x.m.parts}
    for n, p in names.items():
        for a, b in (('_l', '_r'), ('_L', '_R'), ('left', 'right')):
            if n.endswith(a) or (a in ('left',) and a in n):
                o = n[:-len(a)] + b if n.endswith(a) else n.replace(a, b)
                if o in names:
                    c1 = (p.V.min(0) + p.V.max(0)) / 2; c2 = (names[o].V.min(0) + names[o].V.max(0)) / 2
                    d = float(np.abs(c1 * [-1, 1, 1] - c2).max())
                    rows.append(dict(pair=[n, o], mirror_diff_m=round(d, 4), ok=d <= 0.01)); ok &= d <= 0.01
    return result('VG14', 'symmetry', 'PASS' if ok else 'FAIL', ['L-G7-F2'], pairs=rows, rule='left and right parts mirror each other within 1 cm')


# ------------------------------------------------------------------ VG15 laid-on parts not speckled by the shade bake
def g_laid_on(x):
    """Glass, livery panels, lettering and badges laid a few mm over the paint must be excluded from the ambient-occlusion
    bake, or the paint under them darkens them (hot rod v3 black windshield; police v3/v4 speckled white doors)."""
    rows = []; ok = True
    for k, p in enumerate(x.m.parts):
        names = {x.m.mat_name(i) for i in np.unique(p.mat)}
        if not (match(p.name, ['*livery*', '*decal*', '*lettering*', '*badge*', '*glass*']) or all(is_glass(n) or is_livery(n) for n in names if n)):
            continue
        sh = p.col.mean(1)
        dark = float((sh < 0.6).mean())
        rows.append(dict(part=p.name, dark_vertex_fraction=round(dark, 3), mean_shade=round(float(sh.mean()), 3), ok=dark <= 0.03)); ok &= dark <= 0.03
    if not rows:
        return result('VG15', 'laid_on_shade', 'SKIP', ['L-HR4'], why='no glass or livery parts of their own')
    return result('VG15', 'laid_on_shade', 'PASS' if ok else 'FAIL', ['L-HR4', 'L-PR7'], rows=[r for r in rows if not r['ok']] or rows[:6],
                  rule='parts laid on the paint (glass, livery panels, lettering, badges): at most 3% of their vertices darker than 0.6 from the shade bake (no speckle, no blacked-out glass)')


# ------------------------------------------------------------------ VG18 crisp lines (a real body crease, not soft rounded slabs)
def g_crisp(x):
    """Edgar 2026-11-26 on the monster truck v2: "needs crisper lines. All of these vehicles are going to start looking the
    same with those smooth rounded corners." A type whose style asks for crisp lines must show a long horizontal crease on
    each side: paint edges along the length of the vehicle, on side-facing paint, folding at least crease_deg (a soft
    superellipse side spreads its turn over many small folds and has none). Types without that style item are measured only."""
    st = (x.r.get('style') or {}); want = st.get('crisp_lines')
    deg = (want or {}).get('crease_deg', 8.0); need = (want or {}).get('min_crease_m', 1.5)
    bins = {}
    for p in x.m.parts:
        pm = np.array([is_paint(x.m.mat_name(i)) and not is_livery(x.m.mat_name(i)) for i in p.mat]) if len(p.mat) else np.zeros(0, bool)
        if pm.sum() < 10: continue
        F = p.F[pm]; V = p.V
        inv, WF = weld(V, F); Vw = np.zeros((inv.max() + 1, 3)); Vw[inv] = V
        N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        e = np.vstack([WF[:, [0, 1]], WF[:, [1, 2]], WF[:, [2, 0]]]); fi = np.tile(np.arange(len(F)), 3)
        e.sort(1)
        key = e[:, 0] * (inv.max() + 1) + e[:, 1]
        o = np.argsort(key); key, fi, e = key[o], fi[o], e[o]
        same = key[1:] == key[:-1]
        a, b, ee = fi[:-1][same], fi[1:][same], e[:-1][same]
        ang = np.degrees(np.arccos(np.clip((N[a] * N[b]).sum(1), -1, 1)))
        d = Vw[ee[:, 1]] - Vw[ee[:, 0]]; L = np.linalg.norm(d, axis=1); mid = (Vw[ee[:, 1]] + Vw[ee[:, 0]]) / 2
        side = (np.abs(N[a][:, 2]) < 0.3) & (np.abs(N[b][:, 2]) < 0.3) & (np.abs(mid[:, 0] - x.mid[0]) > 0.25 * x.W / 2)
        k = (ang >= deg) & (ang < 45) & side & (np.abs(d[:, 1]) > 0.9 * np.maximum(L, 1e-9))
        for m_, l_ in zip(mid[k], L[k]):
            key2 = (int(np.sign(m_[0] - x.mid[0])), int(round(m_[2] / 0.02)))
            bins[key2] = bins.get(key2, 0.0) + float(l_)
    best = {}
    for (sd, zb), _ in bins.items():                 # a crease within 2 cm of one height (the fold may land on either side of a ring)
        l_ = sum(bins.get((sd, zb + k), 0.0) for k in (-1, 0, 1))
        if l_ > best.get(sd, (0, 0))[0]: best[sd] = (l_, zb * 0.02)
    left, right = best.get(-1, (0.0, None)), best.get(1, (0.0, None))
    worst = min(left[0], right[0])
    info = dict(crease_left_m=round(left[0], 2), crease_right_m=round(right[0], 2),
                crease_height_m=[None if left[1] is None else round(left[1], 2), None if right[1] is None else round(right[1], 2)],
                character=st.get('character'))
    if not want:
        return result('VG18', 'crisp_lines', 'SKIP', ['L-MT1'], why='this type does not ask for crisp lines yet (recipe style.crisp_lines)', **info)
    return result('VG18', 'crisp_lines', 'PASS' if worst >= need else 'FAIL', ['L-MT1'], **info,
                  rule=f'a horizontal body crease at least {need} m long on each side (paint folding {deg:g} degrees or more along the body)')

# ------------------------------------------------------------------ realism gates (Edgar 2026-11-26 on monster truck v3:
# "front of truck and lighting detail is a 4 ... I don't want the cars to look like plastic mold toys from china", L-MT2..L-MT5)
LAMP_PATS = ['lamp*', 'light_*', 'light', 'headl*', 'fog*', 'turn*', 'indicator*', '*lens*', 'marker*', 'drl*', '*_lamp*', '*_light',
             'tail_light*', 'taillight*', 'reflector*', 'bulb*', 'projector*']
LAMP_SKIP = ['lightbar*', 'light_bar*', '*lightbar*']


def is_lamp(n):
    return match(n, LAMP_PATS) and not match(n, LAMP_SKIP)


def see_through(mt):
    a = mt['color'][3] if len(mt['color']) > 3 else 1.0
    return (mt.get('transmission', 0) or 0) >= 0.5 or (mt.get('alpha_mode') == 'BLEND' and a <= 0.8)


def is_inner(mt):
    n = mt['name'].lower()
    return (mt.get('metallic', 0) or 0) >= 0.7 or any(k in n for k in ('reflector', 'bulb', 'led', 'projector', 'chrome', 'bowl'))


def lamp_units(x):
    """Front and rear lamp units: connected pieces of lamp-named parts or lamp-named materials, merged when their boxes touch
    (1 cm), so a bucket, its reflector, lens and rim are one unit."""
    pcs = []
    for p in x.m.parts:
        mn = [x.m.mat_name(i) for i in p.mat]
        sel = np.array([is_lamp(p.name) or is_lamp(k) for k in mn], bool) if len(p.mat) else np.zeros(0, bool)
        if not sel.any(): continue
        F = p.F[sel]; Mt = p.mat[sel]
        k, lab_ = components(p.V, F)
        for g in range(k):
            s_ = lab_ == g
            if not s_.any(): continue
            T = p.V[F[s_]]
            A = float((0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)).sum())
            Q = T.reshape(-1, 3); pcs.append(dict(lo=Q.min(0), hi=Q.max(0), area=A, mats=set(int(i) for i in Mt[s_] if i >= 0), n=len(Q), c=Q.mean(0)))
    if not pcs: return []
    n = len(pcs); par = list(range(n))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            if np.all(pcs[i]['lo'] - 0.01 <= pcs[j]['hi']) and np.all(pcs[j]['lo'] - 0.01 <= pcs[i]['hi']): par[f(i)] = f(j)
    groups = {}
    for i in range(n): groups.setdefault(f(i), []).append(pcs[i])
    y0, L = x.b0[1], x.L; units = []
    for g in groups.values():
        lo = np.min([q['lo'] for q in g], 0); hi = np.max([q['hi'] for q in g], 0); area = sum(q['area'] for q in g)
        c = sum(q['c'] * q['n'] for q in g) / sum(q['n'] for q in g)
        end = 'front' if c[1] > y0 + 0.8 * L else 'rear' if c[1] < y0 + 0.2 * L else None
        if end is None or area < 0.0025: continue          # side markers and slivers under 25 cm2 are not judged
        mats = [x.m.materials[i] for i in sorted(set().union(*[q['mats'] for q in g]))]
        units.append(dict(end=end, at_m=[round(float(v), 2) for v in c], face_cm2=round(area * 1e4), depth_cm=round(float(hi[1] - lo[1]) * 100, 1),
                          materials=[m_['name'] for m_ in mats], lens_see_through=any(see_through(m_) for m_ in mats),
                          inner=any(is_inner(m_) for m_ in mats)))
    return units


def g_lamps(x):
    """L-MT2: every vehicle's lamps had opaque, flat lenses (hot rod, police, monster): on a phone they read as white plastic slabs and
    orange stickers. A real lamp is a clear or tinted lens you can see into, a chrome reflector or bulb behind it, and a housing with depth."""
    cfg = x.r.get('realism', {}).get('lamps', {})
    need_front, need_rear = cfg.get('min_depth_front_cm', 4.0), cfg.get('min_depth_rear_cm', 2.0)
    units = lamp_units(x); rows = []; ok = bool(units)
    for u in units:
        why = []
        if not u['lens_see_through']: why.append('lens is opaque (no transmission / not see-through)')
        if not u['inner']: why.append('nothing behind the lens (no reflector, bulb or chrome bowl)')
        need = need_front if u['end'] == 'front' else need_rear
        if u['depth_cm'] < need: why.append(f"flat: {u['depth_cm']} cm deep, need {need} cm")
        u['ok'] = not why; u['why'] = why; rows.append(u); ok &= u['ok']
    if not units:
        return result('VG19', 'lamp_build', 'FAIL', ['L-MT2'], why='no front or rear lamps found', rows=[])
    bad = [u for u in rows if not u['ok']]
    return result('VG19', 'lamp_build', 'PASS' if ok else 'FAIL', ['L-MT2'], rows=rows, failing=len(bad), units=len(rows),
                  rule=f'each front/rear lamp: see-through lens (transmission >= 0.5 or blended alpha <= 0.8), a reflector/bulb/chrome bowl behind it, '
                       f'assembly depth >= {need_front} cm front / {need_rear} cm rear')


def g_front_depth(x):
    """L-MT3: the monster truck grille was 2.9 cm deep from surround to backing, a flat black slab. A real grille sits in an opening
    with a recess behind its bars (police 6.5 cm, hot rod 16.5 cm)."""
    need = x.r.get('realism', {}).get('grille_min_depth_cm', 5.0)
    G = [p for p in x.m.parts if 'grill' in p.name.lower()]
    if not G:
        if x.r.get('realism', {}).get('grille', True) is False:
            return result('VG20', 'front_depth', 'SKIP', ['L-MT3'], why='recipe says this vehicle has no grille')
        return result('VG20', 'front_depth', 'FAIL', ['L-MT3'], why='no grille part (name it grille*)')
    V = np.vstack([p.V for p in G]); d = float(np.ptp(V[:, 1])) * 100
    return result('VG20', 'front_depth', 'PASS' if d >= need else 'FAIL', ['L-MT3'], grille_depth_cm=round(d, 1), grille_parts=[p.name for p in G],
                  rule=f'grille assembly (surround, bars, mesh, backing) at least {need} cm deep front to back')


def g_finish(x):
    """L-MT4: plastic-toy finish. Body paint with no clear coat looks like moulded plastic; non-metal parts with a base colour under 0.02
    (darker than charcoal, 'black hole' plastic) lose all form on a phone. Real-car PBR: clear-coated paint, black plastics 0.02-0.05."""
    cfg = x.r.get('realism', {}).get('finish', {})
    floor = cfg.get('min_albedo', 0.02); cc_need = cfg.get('paint_clearcoat', 0.5)
    used = set(int(i) for p in x.m.parts if not match(p.name, HIDDEN_PATS) for i in np.unique(p.mat) if i >= 0)
    paints = [x.m.materials[i] for i in used if is_paint(x.m.materials[i]['name']) and not is_livery(x.m.materials[i]['name'])]
    no_cc = [m_['name'] for m_ in paints if (m_.get('clearcoat') or 0) < cc_need]
    crushed = []
    for i in used:
        m_ = x.m.materials[i]; n = m_['name']
        if is_glass(n) or 'mirror' in n.lower() or (m_.get('metallic') or 0) >= 0.7 or m_.get('textured'): continue
        a = max(m_['color'][:3]); lim = 0.008 if is_paint(n) and (m_.get('clearcoat') or 0) >= cc_need else floor
        if a < lim: crushed.append(dict(material=n, albedo=round(a, 3), need=lim))
    ok = not no_cc and not crushed and bool(paints)
    return result('VG21', 'finish', 'PASS' if ok else 'FAIL', ['L-MT4'], paint_without_clearcoat=no_cc, crushed_black=crushed,
                  paints=[m_['name'] for m_ in paints],
                  rule=f'body paint has a clear coat (KHR_materials_clearcoat >= {cc_need}); no non-metal visible material darker than {floor} (black clear-coated paint 0.008)')


def g_line_ends(x):
    """L-MT5: Edgar circled black ticks at the front and back of the monster truck's door, by the belt and the window frame: the door
    shut lines stop in open paint a few cm short of the window trim instead of running into it. A shut line, seam or reveal must end
    on something: another line, a part (trim, glass, bumper, flare) or the edge of the panel. Closed outlines have no ends."""
    lim = x.r.get('realism', {}).get('line_end_gap_cm', 2.5) / 100
    Ls = [p for p in x.m.parts if match(p.name, ['shut*', '*_lines', 'panel_lines', '*shut_line*', 'seam*', 'reveal*', 'panel_gap*', 'door_line*'])]
    if not Ls: return result('VG22', 'line_ends', 'SKIP', ['L-MT5'], why='no shut-line parts (lines cut into the paint itself are fine)')
    paint = [p for p in x.m.parts if p not in Ls and len(p.mat) and np.mean([is_paint(x.m.mat_name(i)) for i in p.mat]) > 0.3]
    other = [p for p in x.m.parts if p not in Ls and p not in paint and not p.name.startswith('q_') and not match(p.name, HIDDEN_PATS)]
    bv = []
    for p in paint:
        inv, WF = weld(p.V, p.F); e = np.sort(np.vstack([WF[:, [0, 1]], WF[:, [1, 2]], WF[:, [2, 0]]]), 1)
        u, c = np.unique(e, axis=0, return_counts=True); b_ = np.unique(u[c == 1])
        Vw = np.zeros((inv.max() + 1, 3)); Vw[inv] = p.V; bv.append(Vw[b_])
    far = np.full((1, 3), 1e6)
    tb = cKDTree(np.vstack(bv + [far])); to = cKDTree(np.vstack([p.V for p in other] + [far]))
    rows = []; ends = 0
    for L in Ls:
        k, lab_ = components(L.V, L.F)
        pieces = [L.V[np.unique(L.F[lab_ == g])] for g in range(k)]
        for g, P in enumerate(pieces):
            if len(P) < 6: continue
            c = P.mean(0); _, sv, vt = np.linalg.svd(P - c, full_matrices=False); t = (P - c) @ vt[0]
            if np.ptp(t) < 0.05 or sv[1] / max(sv[0], 1e-9) > 0.3: continue      # short dabs and closed outlines have no free ends
            tl = cKDTree(np.vstack([q for h, q in enumerate(pieces) if h != g] + [far]))
            for sg in (1, -1):
                e = P[(t * sg) >= (t * sg).max() - 0.005].mean(0); ends += 1
                d = dict(line=tl.query(e)[0], part=to.query(e)[0], panel_edge=tb.query(e)[0])
                if min(d.values()) > lim:
                    rows.append(dict(part=L.name, end_m=[round(float(v), 2) for v in e], **{f'to_{k_}_cm': round(float(v) * 100, 1) for k_, v in d.items()}))
    return result('VG22', 'line_ends', 'PASS' if not rows else 'FAIL', ['L-MT5'], free_ends=ends, dead_ends=rows[:12], dead_count=len(rows),
                  rule=f'every shut line / seam / reveal end meets another line, a part or a panel edge within {lim * 100:g} cm (no stub ending in open paint)')


# ------------------------------------------------------------------ VG23 badge layer
def g_badge_layer(x):
    """Badges, emblems, logos, brand script, grille badges and plate text sit on nodes named badge__.
    A file with none of those passes. A file that still has them under the old names fails."""
    from engine.vehicle.badges import badge_kind, f350_grille_script, PREFIX
    names = [p.name for p in x.m.parts]
    extra = f350_grille_script(names)
    rows = []
    ok = True
    for n in names:
        kind = badge_kind(n, extra)
        if not kind:
            continue
        layered = n.lower().startswith(PREFIX)
        rows.append(dict(part=n, kind=kind, layered=layered))
        ok = ok and layered
    if not rows:
        return result('VG23', 'badge_layer', 'PASS', ['BADGE-LAYER'], why='no badge, emblem, logo, brand script, grille badge or plate text', rows=[])
    return result('VG23', 'badge_layer', 'PASS' if ok else 'FAIL', ['BADGE-LAYER'], rows=rows, untagged=[r['part'] for r in rows if not r['layered']],
                  rule='badges, emblems, logos, brand script, grille badges and license-plate text are nodes named badge__ so a game export can remove them')


GATES = [g_size, g_cab, g_windshield, g_attached, g_glass, g_interior, g_clean, g_palette, g_legible, g_seated, g_details, g_props, g_lod, g_symmetry, g_laid_on, g_crisp, g_lamps, g_front_depth, g_finish, g_line_ends, g_badge_layer]

GATE_IDS = dict(g_size='VG01', g_cab='VG02', g_windshield='VG03', g_attached='VG04', g_glass='VG05', g_interior='VG06', g_clean='VG07',
                g_palette='VG08', g_legible='VG09', g_seated='VG10', g_details='VG11', g_props='VG12', g_lod='VG13', g_symmetry='VG14',
                g_laid_on='VG15', g_crisp='VG18', g_lamps='VG19', g_front_depth='VG20', g_finish='VG21', g_line_ends='VG22',
                g_badge_layer='VG23')


def run(glb, recipe, lod=None, only=None, stage='review'):
    r = load_recipe(recipe) if isinstance(recipe, str) else recipe
    x = Ctx(glb, r)
    out = []
    na = r.get('not_applicable', {})   # {gate id: why}; for vehicles with no such part at all (open stone-age cart: no glass, no lamps)
    for g in GATES:
        if only and g.__name__[2:] not in only: continue
        gid = GATE_IDS.get(g.__name__)
        if gid in na:
            out.append(result(gid, g.__name__[2:], 'SKIP', [], why='recipe: not applicable, ' + na[gid])); continue
        try:
            res = g(x, lod) if g is g_lod else g(x)
        except Exception as e:
            res = result('VG??', g.__name__[2:], 'ERROR', [], why=f'{type(e).__name__}: {e}')
        out.append(res)
    blocking = [g for g in out if g['status'] in ('FAIL', 'ERROR') and (stage == 'game' or g['stage'] == 'review')]
    return dict(model=os.path.relpath(glb, ROOT), recipe=r['_path'], vehicle=r.get('id'), type=r['type'],
                size_m=[round(float(x.L), 3), round(float(x.W), 3), round(float(x.H), 3)], gates=out,
                passed=sum(g['status'] == 'PASS' for g in out), failed=[g['id'] + ' ' + g['name'] for g in blocking],
                skipped=[g['id'] + ' ' + g['name'] for g in out if g['status'] == 'SKIP'],
                stage=stage, warnings=[f"{g['id']} {g['name']}: {w}" for g in out for w in g.get('warnings', [])] +
                [f"{g['id']} {g['name']}: FAIL (blocks the game release only)" for g in out if g['status'] == 'FAIL' and g['stage'] == 'game' and stage != 'game'],
                all='PASS' if not blocking else 'FAIL')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb'); ap.add_argument('--recipe', required=True); ap.add_argument('--lod'); ap.add_argument('--out')
    ap.add_argument('--only', nargs='*'); ap.add_argument('--stage', default='review', choices=['review', 'game'])
    a = ap.parse_args()
    res = run(a.glb, a.recipe, a.lod, a.only, a.stage)
    for g in res['gates']:
        print(f"{g['id']} {g['name']:14s} {g['status']:5s}", json.dumps({k: v for k, v in g.items() if k not in ('id', 'name', 'status', 'lessons', 'rule')}, default=str)[:300])
    print('ALL', res['all'], res['failed'], 'warnings:', res['warnings'])
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(res, open(a.out, 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
