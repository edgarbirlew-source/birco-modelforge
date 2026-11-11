"""G6 assembly: the G5 structure (body solid with openings, seals, glass, running gear, cabin, underbody) plus the
G6 parts library (recon.g6.blib), in two versions built from the same placements:

  hi    bake + still-render source: the body skin at LOD 'hi' (~0.5-2M triangles, fine opening lips, no simplify),
        library parts at hi tessellation, raised riveted frame bands round the windows and headlamp covers (real
        rivet heads), hood pins with clips and lanyards, tyre lettering. Not a game asset.
  game  the game model (< 100k triangles): G5 LOD0 body and structure, library parts at game tessellation as closed
        solids, every one seated clear of the body (>= 1 mm) and attached (<= 0.1 in). Frames, rivets and the hi
        surface detail arrive as baked textures (recon.g6.bake).

Placement: each library unit is put in the G5 opening it replaces (headlamps, tail lamps, exhaust panel, rear deck
vents) using the opening's axis, rim plane and floor, then scaled by bisection until its clearance to the body is
0.05-0.09 in (clear of the 1 mm overlap gate, inside the 0.1 in attachment gate). Mirrors and hood pins are seated
on the surface along its normal the same way. Units are in inches, model frame (x forward, y left, z up).
"""
import numpy as np, trimesh
import manifold3d as mf
from . import blib as BL
from ..gt40_body import build5 as B5

CLEAR_LO, CLEAR_HI = 0.05, 0.09
# G5 parts the library replaces (prefix match), and why
REPLACED = ('headlamp_lens_', 'headlamp_reflector_', 'headlamp_bulb_',      # -> headlamp_unit (bucket, trim, fluted lens)
            'taillight_turn_', 'taillight_red_', 'taillight_reflector_', 'taillight_bulb_', 'taillight_seal_',   # -> taillight_unit
            'exhaust_tips',                                                  # -> exhaust_tip_L / _R
            'wheel_',                                                        # -> wheel units (+ tyre lettering)
            'slats_louvre_')                                                 # -> rear deck honeycomb vents
# Each library material -> the G5 export material it is written as (so the viewer's lamp circuits keep working)
MAT_TO_G5 = {'chrome': 'chrome', 'chrome_dark': 'lamp_bucket', 'polished_alu': 'wheel_chrome', 'satin_steel': 'exhaust',
             'wheel_paint': 'wheel_spokes', 'rubber': 'tyre', 'tyre_letter': 'tyre', 'lamp_glass': 'lamp_head_lens',
             'lens_amber': 'lamp_turn_lens', 'lens_red': 'lamp_tail_lens', 'mirror_glass': 'mirror_glass', 'black_mesh': 'mesh',
             'black_satin': 'slats', 'bulb': 'lamp_head_bulb', 'bulb_tail': 'lamp_tail_bulb'}
HOOD_PINS = [(66.0, 5.6), (66.0, -5.6), (-74.0, 5.6), (-74.0, -5.6)]      # (x, y) inches; z found on the surface
MIRROR_AT = (24.6, 27.2)                                                   # base (x, |y|) on the front fender top


# ------------------------------------------------------------------ helpers
def man(V, F):
    V, F = BL.orient(*BL.clean(V, F))
    m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))
    if m.is_empty() or m.volume() < 0:
        m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(np.asarray(F)[:, ::-1], np.uint32)))
    return m


def unit(pieces, R=None, t=None):
    """Labelled union of library pieces [(name, V, F, mat)] (optionally moved by R, t) -> dict(man, mats, ...).
    Overlapping pieces fuse into one closed solid; each face keeps its piece's material (manifold face ids)."""
    mats = []; ms = []
    for nm, V, F, mat in pieces:
        V = BL.xform(V, R, t)
        if mat not in mats: mats.append(mat)
        V, F = BL.orient(*BL.clean(V, F)); lid = mats.index(mat)
        m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32),
                                face_id=np.full(len(F), lid, np.uint32)))
        if m.is_empty() or m.volume() < 0:
            m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F[:, ::-1], np.uint32),
                                    face_id=np.full(len(F), lid, np.uint32)))
        ms.append(m)
    return dict(man=mf.Manifold.batch_boolean(ms, mf.OpType.Add), mats=mats)


def to_mesh(u):
    o = u['man'].to_mesh(); V = np.asarray(o.vert_properties)[:, :3].astype(float); T = np.asarray(o.tri_verts).astype(int)
    fid = np.asarray(o.face_id).astype(int) if len(T) else np.zeros(0, int)
    return V, T, fid


def gap(a, b, lim=1.0):
    return float(a.min_gap(b, lim))


def bisect(make, body, lo, hi, it=18, want=(CLEAR_LO, CLEAR_HI), increasing=True):
    """Find s in [lo, hi] whose unit sits want[0]..want[1] from the body. make(s) -> unit; gap shrinks as s grows
    (increasing=True) or grows with s (increasing=False). Returns (s, unit, gap)."""
    best = None
    for _ in range(it):
        s = 0.5 * (lo + hi); u = make(s); g = gap(u['man'], body, 1.0)
        inter = (u['man'] ^ body).volume() > 1e-6
        if not inter and want[0] <= g <= want[1]: return s, u, g
        too_close = inter or g < want[0]
        if too_close == increasing: hi = s
        else: lo = s
        if not too_close: best = (s, u, g)
    if best is None: raise RuntimeError('no clear placement found')
    return best


# ------------------------------------------------------------------ placements
def pocket_frame(inf, up=(0, 0, 1)):
    ax = np.asarray(inf['axis'], float); R = BL.frame_from_z(ax, up)
    P = np.asarray(inf['loop']['P']); c = P.mean(0)
    loc = (P - c) @ R                       # loop in the frame (x, y across, z along the axis)
    return R, c, ax, loc


LAMP_DIR = np.array([1.0, 0.10, 0.22])        # headlamp beam axis: forward, slightly out and up (as in the photos)


def headlamp(inf, body, hi, fixed=None):
    """Lamp unit under the headlamp cover, facing forward (LAMP_DIR). Searched over positions from the cover's centre
    toward its front edge and depths below the cover; the largest lamp that sits clear (0.05-0.09 in) wins."""
    P = np.asarray(inf['loop']['P']); c = P.mean(0); zl = LAMP_DIR / np.linalg.norm(LAMP_DIR); R = BL.frame_from_z(zl)
    front = P[np.argmax(P @ zl)]
    def make_at(f, back, s, hi_):
        pos = c + f * (front - c) - back * zl
        pcs = BL.headlamp_unit(7.2 * s, 5.6 * s, 3.4 * s, hi=hi_)
        d = 3.4 * s
        Vs, Fs = BL.lathe(np.array([(0.0, -d * 0.55 - 0.3), (0.12, -d * 0.55 - 0.3), (0.12, -d + 0.2), (0.0, -d + 0.2)])[::-1], 12 if hi_ else 6)
        pcs.append(('stem', Vs, Fs, 'chrome'))
        return unit(pcs, R, pos)
    if fixed is not None:
        return make_at(fixed['f'], fixed['back'], fixed['scale'], hi), fixed
    best = None
    for f in (0.2, 0.35, 0.5, 0.65):
        for back in (0.6, 1.2, 2.0):
            try:
                s, u, g = bisect(lambda s: make_at(f, back, s, hi), body, 0.3, 1.25)
            except RuntimeError:
                continue
            if best is None or s > best[0]: best = (s, u, g, f, back)
    s, u, g, f, back = best
    return u, dict(scale=s, gap=g, f=f, back=back, width_in=round(7.2 * s, 2), height_in=round(5.6 * s, 2))


TAIL_R_WANT = None   # G7: lamp radius read off the photos; the lamp is then moved out of the pocket until it clears
                     # (the refitted panel still curves 20 deg at the lamps, so the bezel stands a little proud)


def taillight(inf, body, hi, fixed=None):
    R, c, ax, loc = pocket_frame(inf)
    r0 = 0.5 * max(np.ptp(loc[:, 0]), np.ptp(loc[:, 1])); rim = float(inf['rim'])
    ctr = c - (c @ ax - rim) * ax
    depth = float(inf['rim'] - inf['floor'])
    def make(r, out=0.0):
        pcs = BL.taillight_unit(r, depth=min(1.6, depth - 0.7), hi=hi)
        return unit(pcs, R, ctr + (out - 0.35) * ax)
    if fixed is not None: return make(fixed['r'], fixed.get('out', 0.0)), fixed
    if TAIL_R_WANT:      # photo size first: slide the lamp outward (bezel proud of the panel) until it clears the body
        r = float(TAIL_R_WANT)
        try:
            s, u, g = bisect(lambda o: make(r, o), body, 0.0, 2.5, increasing=False)
            return u, dict(r=r, out=s, gap=g)
        except RuntimeError:
            print(f'  taillight: r {r:.2f} does not clear within 2.5 in proud; fitting the radius instead', flush=True)
    try:
        s, u, g = bisect(make, body, r0 * 0.6, r0 * 1.02)
    except RuntimeError:                     # a shallower or tighter pocket (refitted tail): search smaller lamps
        print(f'  taillight: r0 {r0:.2f} depth {depth:.2f} rim {rim:.2f}; retrying smaller', flush=True)
        s, u, g = bisect(make, body, r0 * 0.25, r0 * 0.6)
    return u, dict(r=s, gap=g)


EXHAUST_AXIS = None


def exhaust(inf, body, hi, centres=((2.4, 17.8), (-2.4, 17.8)), d=3.3, fixed=None, proud=5.0):
    """Two tips in the exhaust panel pocket, open ends `proud` in out past the rim plane (the reference sheet's tips stand
    well clear of the tail), back ends just off the pocket floor."""
    ax = np.asarray(inf['axis'], float); rim = float(inf['rim']); floor = float(inf['floor'])
    if EXHAUST_AXIS is not None:   # G7: tips point straight back whatever the pocket's mean normal (rim / floor re-measured)
        ax0 = ax; ax = np.asarray(EXHAUST_AXIS, float); ax /= np.linalg.norm(ax)
        Pl = np.asarray(inf['loop']['P']); rim = float((Pl @ ax).max()); floor = rim - float(inf['rim'] - inf['floor'])
        print(f'  exhaust: pocket axis {np.round(ax0, 3)} -> {np.round(ax, 3)}', flush=True)
    out = {}
    for side, (y, z) in zip('LR', centres):
        R = BL.frame_from_z(ax)
        def make(back):
            L = (rim + proud) - (floor + back)
            V, F = BL.exhaust_tip(d, L, hi=hi)[0][1:3]
            p0 = np.array([0.0, y, z]); p0 = p0 - (p0 @ ax - (rim + proud)) * ax
            return unit([('tip', V, F, 'satin_steel')], R, p0)
        if fixed is not None: out[side] = (make(fixed[f'exhaust_{side}']['back']), fixed[f'exhaust_{side}']); continue
        s, u, g = bisect(make, body, -2.5 if EXHAUST_AXIS is not None else 0.0, 1.0, increasing=False)
        out[side] = (u, dict(back=s, gap=g))
    return out


def vent(inf, body, hi, fixed=None):
    """Honeycomb panel set back 0.8 in inside a rear deck vent pocket, clipped to the pocket (stays clear of the walls)."""
    R, c, ax, loc = pocket_frame(inf, up=(1, 0, 0)); rim = float(inf['rim'])
    w0, h0 = np.ptp(loc[:, 0]), np.ptp(loc[:, 1])
    def make(s):
        pcs = BL.mesh_panel(w0 * s, h0 * s, cell=0.42, rim=0.3, hi=hi)
        return unit(pcs, R, c - (c @ ax - rim) * ax - 0.8 * ax)
    if fixed is not None: return make(fixed['scale']), fixed
    s, u, g = bisect(make, body, 0.5, 1.05)
    return u, dict(scale=s, gap=g)


def surface_point(body_tm, x, y, zguess=60.0):
    """Highest body point above (x, y) and its outward normal (ray straight down)."""
    loc, _, idx = body_tm.ray.intersects_location([[x, y, zguess]], [[0, 0, -1.0]])
    k = np.argmax(loc[:, 2]); n = body_tm.face_normals[idx[k]]
    return loc[k], n / np.linalg.norm(n)


def seat(pieces, body, body_tm, x, y, yaw=0.0, fixed=None):
    """Stand a part on the surface at (x, y): +z along the normal, then lift until 0.05-0.09 in clear."""
    p, n = surface_point(body_tm, x, y)
    R = BL.frame_from_z(n, up=(1, 0, 0)) if False else _frame_n_fwd(n)
    if yaw: R = R @ BL.rot([0, 0, 1], yaw)
    def make(lift): return unit(pieces, R, p + lift * n)
    if fixed is not None: return make(fixed['lift']), fixed
    s, u, g = bisect(make, body, -0.2, 0.6, increasing=False)
    return u, dict(at=p.round(3).tolist(), normal=n.round(4).tolist(), lift=s, gap=g)


def _frame_n_fwd(n):
    """Frame with +z = n and +x as close to the car's forward axis as possible."""
    z = n / np.linalg.norm(n); x = np.array([1.0, 0, 0]) - z[0] * z; x /= np.linalg.norm(x); y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def wheel_unit(sp, hi, lettering=None, dish=2.6):
    rim_w = sp['width'] - 1.0
    pcs = BL.wheel(sp['rim_d'], rim_w, sp['od'], sp['width'], hi=hi, lettering=lettering, dish=dish)
    s = sp['outward']; z = np.array([0.0, s, 0.0]); x = np.array([1.0, 0, 0]); y = np.cross(z, x)
    R = np.stack([x, y, z], 1)
    return unit(pcs, R, np.asarray(sp['center'], float) + z * rim_w / 2)


# ------------------------------------------------------------------ hi-only detail: riveted frames on the body
def frame_band(loop_P, loop_N, body_tm, width=0.8, inset=0.06, lift=0.035, rows=4):
    """A thin black band lying on the body round an opening (from its rim loop outward), with its rivet line.
    Returns (band V, F) and the rivet centre line (P, N)."""
    P = BL.resample_closed(np.asarray(loop_P), max(60, int(np.sum(np.linalg.norm(np.diff(np.vstack([loop_P, loop_P[:1]]), axis=0), axis=1)) / 0.25)))
    c = P.mean(0); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    _, _, tri = trimesh.proximity.closest_point(body_tm, P); N = body_tm.face_normals[tri]
    B = np.cross(N, T); B /= np.linalg.norm(B, axis=1, keepdims=True)
    B *= np.sign(np.sum(B * (P - c), axis=1, keepdims=True) + 1e-9)        # pointing away from the opening
    rings = []
    for k, f in enumerate(np.linspace(inset, width, rows)):
        Q = P + B * f; Qs, _, tq = trimesh.proximity.closest_point(body_tm, Q); Nq = body_tm.face_normals[tq]
        rings.append((Qs, Nq))
    top = [Q + lift * Nq for Q, Nq in rings]; bot = [Q - 0.04 * Nq for Q, Nq in rings]
    m = len(P); V = np.vstack(top + bot[::-1]); F = []
    k = len(top) + len(bot)
    for j in range(k):
        if j == len(top) - 1 or j == k - 1:          # side walls at the band edges handled by wrap below
            pass
        j2 = (j + 1) % k
        for i in range(m):
            a = j * m + i; b = j * m + (i + 1) % m; c2 = j2 * m + (i + 1) % m; d = j2 * m + i
            F += [(a, b, c2), (a, c2, d)]
    mid = rings[len(rings) // 2]
    return (V, np.array(F)), (mid[0] + lift * mid[1], mid[1])


# ------------------------------------------------------------------ assembly
def build(A, lod, log=print, lettering=None, fixed=None):
    """lod 0 -> game parts (placements searched); lod 'hi' -> hi parts at the game placements (fixed = the game
    build's report). Returns (parts dict, placements report)."""
    hi = lod == 'hi'; fx = fixed or {}
    if lod == 0: lod = 'g6'
    P = A.build(lod); info = A.info
    for k in [k for k in P if k.startswith(REPLACED)]: del P[k]
    body_only = P['body']['man']; V, T, _ = B5._mesh(body_only); body_tm = trimesh.Trimesh(V[:, :3], T, process=False)
    # obstacles: the body and every G5 part that stays (seals, covers, glass, running gear, cabin, underbody)
    from ..gt40_body import gates5 as G5
    body = mf.Manifold.batch_boolean([G5.man_of(v) for v in P.values()], mf.OpType.Add)
    rep = {}; MY = np.array([1.0, -1.0, 1.0])

    def add(name, u, kind='g6unit'):
        V_, T_, fid = to_mesh(u)
        P[name] = dict(mesh=trimesh.Trimesh(V_, T_, process=False), labels=fid, kind=kind, mats=u['mats'], man=u['man'])

    def mirrored(u):
        return dict(man=u['man'].mirror([0, 1, 0]), mats=u['mats'])

    u, r = headlamp(info[('headlamp', 'L')], body, hi, fx.get('headlamp')); add('headlamp_unit_L', u); add('headlamp_unit_R', mirrored(u)); rep['headlamp'] = r
    u, r = taillight(info[('taillight', 'L')], body, hi, fx.get('taillight')); add('taillight_unit_L', u); add('taillight_unit_R', mirrored(u)); rep['taillight'] = r
    ex = exhaust(info[('exhaust_panel', 'C')], body, hi, fixed=fx or None, **({'centres': A.b.exhaust_centres} if getattr(A.b, 'exhaust_centres', None) else {}))
    for side, (u, r) in ex.items(): add(f'exhaust_tip_{side}', u); rep[f'exhaust_{side}'] = r
    for nm in ('louvre_outer', 'louvre_inner'):
        u, r = vent(info[(nm, 'L')], body, hi, fx.get(f'vent_{nm}')); add(f'vent_{nm}_L', u); add(f'vent_{nm}_R', mirrored(u)); rep[f'vent_{nm}'] = r
    for k, sp in A.b.wheel_specs.items():
        if k.endswith('R'): continue
        if 'wheel_dish' in fx: dish = fx['wheel_dish'][k]
        else:
            # deepest dish (centre furthest in) that still clears the brake disc, caliper and upright by >= 0.05 in
            # and then mounts on the hub: the dish is refined until the centre sits CLEAR_LO..CLEAR_HI off the hub face
            def clear(d):
                u = wheel_unit(sp, False, None, d); return (u['man'] ^ body).volume() <= 1e-6, gap(u['man'], body)
            prev = None
            for dish in (2.6, 2.3, 2.0, 1.8, 1.6, 1.4, 1.2, 1.0, 0.8):
                okk, g_ = clear(dish)
                if okk and g_ >= CLEAR_LO: break
                prev = dish
            if prev is not None and g_ > CLEAR_HI:
                lo_, hi_ = dish, prev                       # lo_: clear but loose, hi_: touching
                for _ in range(14):
                    mid = 0.5 * (lo_ + hi_); okk, gm = clear(mid)
                    if okk and gm >= CLEAR_LO:
                        lo_ = mid; g_ = gm
                        if gm <= CLEAR_HI: break
                    else: hi_ = mid
                dish = lo_
            log(f'  wheel {k}: dish {dish:.3f} in, {g_:.3f} in off the hub / brake')
            dish = float(dish)
            rep.setdefault('wheel_dish', {})[k] = dish
        u = wheel_unit(sp, hi, lettering(sp) if (hi and lettering) else None, dish); add(f'wheel_{k}', u)
        add(f'wheel_{k[0]}R', mirrored(u))
        P[f'wheel_{k}']['spec'] = sp; P[f'wheel_{k[0]}R']['spec'] = A.b.wheel_specs[k[0] + 'R']
    mx, my = MIRROR_AT
    u, r = seat(BL.bullet_mirror(3.9, hi=hi), body, body_tm, mx, my, yaw=0.0, fixed=fx.get('mirror')); add('mirror_L', u); add('mirror_R', mirrored(u)); rep['mirror'] = r
    for i, (x, y) in enumerate(HOOD_PINS):
        if y < 0: continue
        u, r = seat(BL.hood_pin(1.0, hi=hi), body, body_tm, x, y, fixed=fx.get(f'hood_pin_{i}'))
        add(f'hood_pin_{i}_L', u); add(f'hood_pin_{i}_R', mirrored(u)); rep[f'hood_pin_{i}'] = r
    if hi:
        bands = []; rivets = []
        for key in (('windshield', 'C'), ('side_glass', 'L'), ('side_glass', 'R'), ('rear_glass', 'L'), ('rear_glass', 'R'),
                    ('headlamp', 'L'), ('headlamp', 'R')):
            if key not in info: continue
            lp = info[key]['loop']; w = 0.75 if key[0] != 'headlamp' else 0.7
            (Vb, Fb), (Pm, Nm) = frame_band(lp['P'], lp['N'], body_tm, width=w)
            bands.append((Vb, Fb)); rivets.append(BL.rivet_strip(Pm, Nm, pitch=1.0 if key[0] != 'headlamp' else 0.85, r=0.085, hi=True))
        Vb, Fb = BL.merge(*bands); P['frame_bands'] = dict(mesh=trimesh.Trimesh(Vb, Fb, process=False), kind='frame', mats=['frame_black'],
                                                          labels=np.zeros(len(Fb), int))
        Vr, Fr = BL.merge(*rivets); P['frame_rivets'] = dict(mesh=trimesh.Trimesh(Vr, Fr, process=False), kind='rivets', mats=['rivet'],
                                                            labels=np.zeros(len(Fr), int))
    log(f'  G6 {lod}: {len(P)} parts, {sum(len(v["mesh"].faces) for v in P.values())} triangles')
    return P, rep
