"""ModelForge parts library, Blender edition (G6). Built once at high quality, sized from a few parameters, so the same
builders fit any vehicle. Every builder works in INCHES in a local part frame and returns closed, manifold meshes as
(name, V, F, material) tuples (numpy); `to_blender` turns them into objects. Each builder has a `hi` switch: hi=True is
the bake / still-render source (fine tessellation, real rivets, fluting, lettering), hi=False is the game version (few
hundred to a few thousand triangles) that receives the baked detail.

Local frames: lamps, tips, covers: +z = outward along the part's axis (the opening's normal); wheel: +z = outboard
(axle axis), x forward, y up; mirror: +z up, -x looking back; hood pin: +z = surface normal.

Builders
  lathe(profile)                  solid of revolution about z from a closed (r, z) profile
  wheel(rim_d, rim_w, od, tw)     deep 5-spoke wheel: polished lip and barrel, painted centre, knock-off spinner, tyre
                                  with tread grooves and raised sidewall lettering (hi)
  headlamp_unit(w, h, depth)      chrome bucket, fluted glass lens, chrome trim ring, paraboloid reflector, bulb
  taillight_unit(r)               chrome bezel, fresnel lens split amber (top) / red (bottom), reflector
  bullet_mirror(d)                chrome bullet head with glass, curved stalk, base plate
  hood_pin(s)                     teardrop base plate, pin, wire R-clip and lanyard
  exhaust_tip(d, length)          tube with wall thickness and rolled lip
  rivet_strip(loop, normals, ...) dome-head rivets along a loop (hi); the frame band itself is built on the body
  mesh_panel(w, h)                expanded-metal / honeycomb vent panel with a raised rim
"""
import numpy as np

TAU = 2 * np.pi


# ------------------------------------------------------------------ mesh helpers (numpy)
def clean(V, F, tol=1e-6):
    """Merge coincident vertices and drop degenerate triangles (keeps a lathe / loft watertight at the axis)."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    key = np.round(V / tol).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel(); F2 = inv[F]
    ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
    return V[first], F2[ok]


def orient(V, F):
    """Consistent outward winding for a closed mesh (trimesh winding repair + inversion check)."""
    import trimesh
    m = trimesh.Trimesh(np.asarray(V, float), np.asarray(F, int), process=False)
    trimesh.repair.fix_winding(m); trimesh.repair.fix_inversion(m)
    return np.asarray(m.vertices), np.asarray(m.faces)


def lathe(prof, seg, closed_profile=True, a0=0.0):
    """Solid of revolution about z. prof: (n, 2) closed loop of (r, z), r >= 0 (points on the axis collapse)."""
    P = np.asarray(prof, float); n = len(P)
    ang = a0 + np.linspace(0, TAU, seg, endpoint=False)
    V = np.stack([np.outer(np.cos(ang), P[:, 0]), np.outer(np.sin(ang), P[:, 0]), np.broadcast_to(P[:, 1], (seg, n))], -1).reshape(-1, 3)
    idx = np.arange(seg * n).reshape(seg, n); F = []
    m = n if closed_profile else n - 1
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(m):
            j2 = (j + 1) % n
            a, b, c, d = idx[i, j], idx[i2, j], idx[i2, j2], idx[i, j2]
            F += [(a, b, c), (a, c, d)]
    return clean(V, np.array(F))


def lathe_arc(prof, a0, a1, seg):
    """Closed solid: the profile swept from angle a0 to a1 about z, capped by the profile polygon at both ends."""
    import triangle as tr_
    P = np.asarray(prof, float); n = len(P)
    ang = np.linspace(a0, a1, seg + 1)
    V = np.stack([np.outer(np.cos(ang), P[:, 0]), np.outer(np.sin(ang), P[:, 0]), np.broadcast_to(P[:, 1], (seg + 1, n))], -1).reshape(-1, 3)
    idx = np.arange((seg + 1) * n).reshape(seg + 1, n); F = []
    for i in range(seg):
        for j in range(n):
            j2 = (j + 1) % n; a, b, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j2], idx[i, j2]
            F += [(a, b, c), (a, c, d)]
    g = tr_.triangulate({'vertices': P, 'segments': np.c_[np.arange(n), (np.arange(n) + 1) % n]}, 'p')
    T = g['triangles']
    if len(g['vertices']) != n: raise RuntimeError('profile cap added vertices')
    F += [tuple(t[::-1] + idx[0, 0]) for t in T] + [tuple(t + idx[seg, 0]) for t in T]
    return clean(V, np.array(F))


def union(*meshes):
    """Boolean union (manifold3d) of closed meshes -> one closed solid."""
    import manifold3d as mf
    ms = []
    for V, F in meshes:
        V, F = clean(V, F)
        m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))
        if m.volume() < 0 or m.is_empty():
            m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F[:, ::-1], np.uint32)))
        ms.append(m)
    u = mf.Manifold.batch_boolean(ms, mf.OpType.Add).to_mesh()
    return np.asarray(u.vert_properties)[:, :3].astype(float), np.asarray(u.tri_verts).astype(int)


def loft_closed(rings, cap=True):
    """rings: list of (m, 3) arrays with the same m, each a closed loop; side surface + flat-fan caps at both ends."""
    R = [np.asarray(r, float) for r in rings]; m = len(R[0]); k = len(R)
    V = np.concatenate(R); F = []
    for j in range(k - 1):
        for i in range(m):
            a = j * m + i; b = j * m + (i + 1) % m; c = (j + 1) * m + (i + 1) % m; d = (j + 1) * m + i
            F += [(a, b, c), (a, c, d)]
    if cap:
        c0 = len(V); V = np.vstack([V, R[0].mean(0), R[-1].mean(0)])
        for i in range(m):
            F.append((c0, (i + 1) % m, i))
            F.append((c0 + 1, (k - 1) * m + i, (k - 1) * m + (i + 1) % m))
    return clean(V, np.array(F))


def loft_ring(rings):
    """Closed solid from a cyclic sequence of rings (last ring joins the first, no caps). A ring scaled to a point
    collapses (clean) and closes that end."""
    R = [np.asarray(r, float) for r in rings]; m = len(R[0]); k = len(R)
    V = np.concatenate(R); F = []
    for j in range(k):
        j2 = (j + 1) % k
        for i in range(m):
            a = j * m + i; b = j * m + (i + 1) % m; c = j2 * m + (i + 1) % m; d = j2 * m + i
            F += [(a, b, c), (a, c, d)]
    return clean(V, np.array(F))


def rrect(w, h, r, n=12, squircle=None):
    """Rounded rectangle (closed, CCW) centred at 0: w x h, corner radius r, n points per corner."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, np.pi / 2), (-w / 2 + r, -h / 2 + r, np.pi), (w / 2 - r, -h / 2 + r, 1.5 * np.pi)):
        for t in np.linspace(0, np.pi / 2, n):
            pts.append((cx + r * np.cos(a0 + t), cy + r * np.sin(a0 + t)))
    return np.array(pts)


def resample_closed(P, n):
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(t, s, Q[:, i]) for i in range(P.shape[1])], 1)


def merge(*parts):
    V = []; F = []; o = 0
    for v, f in parts:
        V.append(v); F.append(np.asarray(f) + o); o += len(v)
    return np.vstack(V), np.vstack(F)


def xform(V, R=None, t=None, s=None):
    V = np.asarray(V, float)
    if s is not None: V = V * s
    if R is not None: V = V @ np.asarray(R).T
    if t is not None: V = V + np.asarray(t)
    return V


def rot(axis, ang):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis); x, y, z = axis; c, s = np.cos(ang), np.sin(ang); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def frame_from_z(z, up=(0, 0, 1)):
    """Rotation whose third column is z (the part's +z axis in the world)."""
    z = np.asarray(z, float); z = z / np.linalg.norm(z); u = np.asarray(up, float)
    if abs(z @ u) > 0.95: u = np.array([1.0, 0, 0])
    x = np.cross(u, z); x /= np.linalg.norm(x); y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def sphere(r, seg=16, rings=8, c=(0, 0, 0), squash=1.0):
    a = np.linspace(0, np.pi, rings + 1)
    prof = np.stack([r * np.sin(a), -r * np.cos(a) * squash], 1)
    V, F = lathe(prof, seg, closed_profile=False)
    return V + np.asarray(c), F


def tube(path, r, seg=8, closed=False, cap=True):
    """Sweep a circle of radius r along a 3D polyline (parallel transport frames)."""
    P = np.asarray(path, float); n = len(P)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.cross(T[0], [0, 0, 1.0]);
    if np.linalg.norm(u) < 1e-3: u = np.cross(T[0], [1.0, 0, 0])
    u /= np.linalg.norm(u); rings = []
    for i in range(n):
        u = u - (u @ T[i]) * T[i]; u /= np.linalg.norm(u); v = np.cross(T[i], u)
        a = np.linspace(0, TAU, seg, endpoint=False)
        rings.append(P[i] + r * (np.outer(np.cos(a), u) + np.outer(np.sin(a), v)))
    return loft_closed(rings, cap=cap)


# ------------------------------------------------------------------ parts
def exhaust_tip(d=3.4, length=7.0, wall=0.09, lip=0.12, hi=True):
    """Tube with wall thickness and a rolled outer lip; +z = outward, open end at z = 0, runs back to z = -length."""
    R = d / 2; ri = R - wall; n = 10 if hi else 3
    a = np.linspace(-np.pi / 2, np.pi / 2, n)
    roll = [(R - lip + lip * np.cos(t) + 0.0, lip * np.sin(t) - 0.0) for t in a]          # outer -> rolled over -> inner
    prof = [(R, -length)] + [(R, -lip)] + [(ri + (wall + lip) * 0.5 + (wall + lip) * 0.5 * np.cos(t), (lip) * np.sin(t)) for t in np.linspace(0, np.pi, n)] + [(ri, -lip), (ri, -length)]
    V, F = lathe(np.array(prof), 96 if hi else 20)
    return [('exhaust_tip', V, F, 'satin_steel')]


def taillight_unit(r=2.9, depth=1.6, hi=True):
    """Round tail lamp: chrome bezel ring, fresnel lens (domed, concentric ridges) split into an amber turn half on top and
    a red tail / brake half below (a 0.04 in split line between them), a chrome reflector behind. +z outward."""
    seg = 128 if hi else 24
    bez = [(r + 0.25, -0.15), (r + 0.25, 0.05), (r + 0.18, 0.22), (r - 0.05, 0.25), (r - 0.18, 0.12), (r - 0.18, -0.15)]
    if hi:   # rounded bezel
        t = np.linspace(0, np.pi, 9); bez = [(r + 0.25, -0.15)] + [(r + 0.035 + 0.215 * np.cos(q), 0.05 + 0.2 * np.sin(q)) for q in t] + [(r - 0.18, -0.15)]
    Vb, Fb = lathe(np.array(bez), seg)
    # lens profile: dome with fresnel ridges on its face (hi), front face from rim to centre, then flat back
    rl = r - 0.2; nr = 14 if hi else 4
    rr = np.linspace(rl, 0.0, nr * 4 + 1 if hi else nr + 1)
    zf = 0.05 + 0.35 * (1 - (rr / rl) ** 2)
    if hi: zf = zf + 0.035 * (np.abs(((rr / rl) * nr) % 1 - 0.5) * 2)                 # saw-tooth fresnel rings
    prof = [(rl, -0.35)] + list(zip(rr, zf)) + [(0.0, -0.35)]
    Vl, Fl = lathe(np.array(prof), seg)
    out = [('taillight_bezel', Vb, Fb, 'chrome')]
    # the lens is split across its middle: amber turn half on top (+y), red tail / brake half below, 0.04 in apart
    gap = 0.02 / max(rl, 1e-3)
    profc = np.array(prof)
    for nm, (b0, b1), mat in (('taillight_turn', (gap, np.pi - gap), 'lens_amber'), ('taillight_red', (np.pi + gap, TAU - gap), 'lens_red')):
        pr = profc.copy(); pr[pr[:, 0] < 1e-6, 0] = 0.0
        pr = pr[pr[:, 0] > 0] if False else pr
        V, F = lathe_arc(np.r_[pr[:1], pr[1:-1], [[0.0, -0.35]]][[*range(len(pr) - 1)]] if False else pr, b0, b1, seg // 2)
        out.append((nm, V, F, mat))
    tt = np.linspace(0, 1, 12 if hi else 4)
    inner = [((rl - 0.08) * (1 - q), -0.45 - (depth - 0.45) * q ** 0.5) for q in tt]        # rim -> back (on axis)
    outer = [(x + 0.07 * (1 - q), z - 0.07) for (x, z), q in zip(inner, tt)]
    Vr, Fr = lathe(np.array(inner[::-1] + [(rl - 0.01, -0.45)] + outer), seg)
    out.append(('taillight_reflector', Vr, Fr, 'chrome'))
    return out


def headlamp_unit(w=7.2, h=5.6, depth=5.0, hi=True):
    """Rounded-rectangle sealed-beam lamp (as on the reference sheet): chrome trim ring, glass lens with vertical
    flutes, paraboloid chrome reflector, bulb; set in a chrome bucket. +z outward, lens face at z = 0."""
    nc = 14 if hi else 4
    rr = rrect(w, h, min(w, h) * 0.32, nc); m = len(rr)
    def ring(sc, z): return np.c_[rr * sc, np.full(m, z)]
    out = []
    # trim ring (chrome): a rounded band round the lens edge
    a = np.linspace(0, np.pi, 9 if hi else 3)
    rings = [ring(1.0 + 0.10 * (1 - np.cos(t)) / 2 * 1.0 + 0.02, -0.15 + 0.22 * np.sin(t)) for t in a]
    inner = [ring(0.96, -0.15)]
    out.append(('headlamp_trim', *loft_closed(rings + inner), 'chrome'))
    # lens: domed rounded-rect slab with vertical flutes (hi)
    nz = 18 if hi else 4; L = []
    for i, s in enumerate(np.linspace(0.97, 0.0, nz + 1)[:-1]):
        z = 0.30 * (1 - s ** 2) - 0.05
        P = np.c_[rr * s, np.full(m, z)]
        if hi: P[:, 2] += 0.03 * np.cos(P[:, 0] / (w / 14) * np.pi) * min(1.0, (0.97 - s) * 8)   # vertical flutes
        L.append(P)
    Vf, Ff = loft_closed([ring(0.97, -0.6)] + L, cap=True)
    out.append(('headlamp_lens', Vf, Ff, 'lamp_glass'))
    # reflector bowl (chrome, open, 0.06 in wall) behind the lens, and the deep chrome bucket the lamp sits in
    tq = np.linspace(0, 1, 10 if hi else 3)
    inner = [ring(0.93 * (1 - q ** 1.5) + 1e-9 * 0, -0.7 - (depth - 1.6) * q ** 0.6) for q in tq]
    inner[-1] = np.tile(inner[-1].mean(0), (m, 1))
    outer = [r_ * [1, 1, 1] + [0, 0, -0.06] for r_ in inner[::-1]]
    outer = [np.c_[(o_[:, :2] * (1 + 0.06 / max(np.abs(o_[:, :2]).max(), 0.06))), o_[:, 2]] for o_ in outer]
    out.append(('headlamp_reflector', *loft_ring(inner + outer), 'chrome'))
    cup = [ring(1.04, -0.25), ring(1.04, -depth + 0.3), ring(0.75, -depth + 0.05), ring(0.0, -depth + 0.05)]
    cupo = [ring(0.0, -depth - 0.03), ring(0.77, -depth - 0.03), ring(1.08, -depth + 0.3), ring(1.08, -0.25)]
    out.append(('headlamp_bucket', *loft_ring(cup + cupo), 'chrome_dark'))
    Vb, Fb = sphere(0.45, 20 if hi else 8, 10 if hi else 4, c=(0, 0, -depth * 0.55))
    out.append(('headlamp_bulb', Vb, Fb, 'bulb'))
    return out


def bullet_mirror(d=3.9, hi=True):
    """Chrome bullet mirror on a curved stalk. Frame: base plate centred at origin on the surface (+z up, surface
    normal), the head looks back along -x. Head: cone back + round glass face; stalk: curved tube; base: oval plate."""
    seg = 96 if hi else 18; R = d / 2; Lc = d * 0.95
    # head: lathe about its own axis (local z = forward), glass face at z = 0 looking backward
    t = np.linspace(0, 1, 16 if hi else 5)
    back = [(R * (1 - t_ ** 1.6) + 0.0, Lc * t_) for t_ in t]                           # cone/bullet back to the nose
    face = [(0.0, -0.06), (R - 0.12, -0.06), (R + 0.02, -0.02), (R + 0.04, 0.05)]
    prof = face + back[1:] + [(0.0, Lc)]
    prof = [(R, 0.0)] + [p for p in back[1:]]
    prof = [(0.0, -0.10), (R - 0.10, -0.10), (R + 0.05, -0.04), (R + 0.06, 0.06)] + [(max(R * (1 - q ** 1.8), 0.0), 0.06 + Lc * q) for q in t[1:]]
    Vh, Fh = lathe(np.array(prof), seg)
    Vg, Fg = lathe(np.array([(0.0, -0.105), (R - 0.14, -0.105), (R - 0.14, -0.125), (0.0, -0.125)])[::-1], seg)
    # place: head axis along +x (nose forward), glass facing -x, head centre at height H above base, offset outboard
    H = 4.6; R0 = rot([0, 1, 0], np.pi / 2)          # local z -> world +x
    c = np.array([0.6, 0.0, H])
    Vh = xform(Vh, R0, c); Vg = xform(Vg, R0, c)
    # stalk: curved tube from the base up and back into the underside of the head
    s = np.linspace(0, 1, 24 if hi else 6)
    path = np.stack([0.4 + 0.9 * s ** 1.5, 0.0 * s, 0.1 + (H - R * 0.55 - 0.1) * np.sin(s * np.pi / 2)], 1)
    Vs, Fs = tube(path, 0.30, 20 if hi else 6)
    # base: oval plate with rounded edge
    Vp, Fp = lathe(np.array([(0.0, 0.0), (0.9, 0.0), (1.0, 0.06), (0.9, 0.18), (0.55, 0.26), (0.0, 0.28)])[::-1], seg)
    Vp[:, 0] *= 1.5; Vp[:, 0] += 0.45
    head = union((Vh, Fh), (Vs, Fs), (Vp, Fp))
    return [('mirror_body', *head, 'chrome'), ('mirror_glass', Vg, Fg, 'mirror_glass')]


def hood_pin(s=1.0, hi=True):
    """Bonnet pin: teardrop base plate on the surface, pin through it, wire R-clip through the pin, lanyard loop.
    +z = surface normal, the clip lies along +x."""
    seg = 48 if hi else 10
    # base plate (teardrop) as a lathe-like loft of shrinking teardrop outlines
    a = np.linspace(0, TAU, seg, endpoint=False)
    def drop(sc): r = 0.75 * (1 + 0.35 * np.cos(a)); return np.c_[sc * r * np.cos(a) * s, sc * r * np.sin(a) * 0.75 * s]
    rings = [np.c_[drop(1.0), np.zeros(seg)], np.c_[drop(1.0), np.full(seg, 0.05 * s)], np.c_[drop(0.85), np.full(seg, 0.09 * s)]]
    Vp, Fp = loft_closed(rings)
    Vpin, Fpin = lathe(np.array([(0.0, 0.0), (0.16, 0.0), (0.16, 0.85), (0.13, 0.92), (0.0, 0.95)])[::-1] * s, 24 if hi else 6)
    Vpin[:, 2] += 0.05 * s
    out = [('hood_pin_body', *union((Vp, Fp), (Vpin, Fpin)), 'chrome')]
    # R-clip: wire through the pin near its top, loops round in a wide ellipse lying on the plate
    t = np.linspace(0, TAU * 0.92, 60 if hi else 12)
    clip = np.stack([0.15 * s + 0.9 * s * (1 - np.cos(t)) * 0.6, 0.55 * s * np.sin(t), (0.70 - 0.55 * (1 - np.cos(t)) / 2) * s + 0.09 * s], 1)
    Vc, Fc = tube(clip, 0.05 * s, 10 if hi else 4)
    out.append(('hood_pin_clip', Vc, Fc, 'chrome'))
    if hi:
        t = np.linspace(0, 1, 40); lan = np.stack([-0.2 * s - 1.6 * s * t, 0.4 * s * np.sin(t * np.pi * 1.3), 0.12 * s + 0.03 * np.sin(t * np.pi) * s], 1)
        Vl, Fl = tube(lan, 0.025 * s, 6); out.append(('hood_pin_lanyard', Vl, Fl, 'chrome'))
    return out


def rivet(r=0.09, hi=True):
    a = np.linspace(0, np.pi / 2, 6 if hi else 2)
    prof = [(0.0, -0.04)] + [(r * np.cos(q), 0.035 + 0.045 * np.sin(q)) for q in a[::-1]][::-1]
    prof = [(0.0, -0.04), (r, -0.04)] + [(r * np.cos(q), 0.045 * np.sin(q)) for q in a] + [(0.0, 0.045)]
    return lathe(np.array(prof)[::-1], 16 if hi else 6)


def rivet_strip(P, N, pitch=1.05, r=0.09, hi=True, closed=True):
    """Dome-head rivets along a 3D loop P with surface normals N (inches); rivet bases sit 0.005 in into the band."""
    P = np.asarray(P, float); N = np.asarray(N, float)
    Q = np.vstack([P, P[:1]]) if closed else P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(3, int(round(L[-1] / pitch))); s = np.linspace(0, L[-1], n, endpoint=not closed)
    Nq = np.vstack([N, N[:1]]) if closed else N
    Vr, Fr = rivet(r, hi); parts = []
    for t in s:
        p = np.array([np.interp(t, L, Q[:, i]) for i in range(3)]); nn = np.array([np.interp(t, L, Nq[:, i]) for i in range(3)])
        nn /= np.linalg.norm(nn); parts.append((xform(Vr, frame_from_z(nn), p), Fr))
    return merge(*parts)


def mesh_panel(w=11.0, h=8.0, cell=0.55, rim=0.35, hi=True):
    """Honeycomb vent panel lying in the xy plane, +z outward: raised rim frame and hex mesh (hi: real cells as
    geometry; low: a flat plate that gets the baked mesh as an alpha-masked texture)."""
    out = []
    outer = rrect(w, h, 0.6, 6); inner = rrect(w - 2 * rim, h - 2 * rim, 0.35, 6)
    rings = [np.c_[outer, np.zeros(len(outer))], np.c_[outer * 1.0, np.full(len(outer), 0.18)]]
    # rim frame: loft outer up, across, inner down (closed via a bottom cap between outer/inner rings)
    m = len(outer); oi = resample_closed(inner, m)
    R1 = np.c_[outer, np.zeros(m)]; R2 = np.c_[outer, np.full(m, 0.18)]; R3 = np.c_[oi, np.full(m, 0.18)]; R4 = np.c_[oi, np.zeros(m)]
    V = np.vstack([R1, R2, R3, R4]); F = []
    for j in range(4):
        for i in range(m):
            a = j * m + i; b = j * m + (i + 1) % m; c = ((j + 1) % 4) * m + (i + 1) % m; d = ((j + 1) % 4) * m + i
            F += [(a, b, c), (a, c, d)]
    out.append(('vent_rim', V, np.array(F)[:, ::-1], 'black_satin'))
    if hi:
        # honeycomb: one plate with hexagonal holes (strands 0.09 in wide, 0.08 in thick) clipped to the inner rim
        import triangle as tr_
        dx = cell * 1.5; dy = cell * np.sqrt(3); iw, ih = w / 2 - rim + 0.05, h / 2 - rim + 0.05
        ob = rrect(2 * iw, 2 * ih, 0.3, 4); n0 = len(ob); verts = [ob]; segs = [np.c_[np.arange(n0), (np.arange(n0) + 1) % n0]]; holes = []; o = n0
        a6 = np.linspace(0, TAU, 7)[:-1]; rh = cell - 0.09 / np.cos(np.pi / 6) / 1.0
        for i in range(-int(iw / dx) - 1, int(iw / dx) + 2):
            for j in range(-int(ih / dy) - 1, int(ih / dy) + 2):
                cx = i * dx; cy = j * dy + (dy / 2 if i % 2 else 0)
                if abs(cx) > iw - cell - 0.08 or abs(cy) > ih - cell * 0.9 - 0.08: continue
                hx = np.c_[cx + rh * np.cos(a6), cy + rh * np.sin(a6)]
                verts.append(hx); segs.append(np.c_[np.arange(6), (np.arange(6) + 1) % 6] + o); holes.append((cx, cy)); o += 6
        g = tr_.triangulate({'vertices': np.vstack(verts), 'segments': np.vstack(segs), 'holes': np.array(holes)}, 'pY')
        V2 = g['vertices']; T2 = g['triangles']; n2 = len(V2)
        V = np.vstack([np.c_[V2, np.full(n2, 0.12)], np.c_[V2, np.full(n2, 0.04)]]); F = list(T2) + list(T2[:, ::-1] + n2)
        for a_, b_ in g['segments']: F += [(a_, b_ + n2, b_), (a_, a_ + n2, b_ + n2)]
        out.append(('vent_mesh', *clean(V, np.array(F)), 'black_mesh'))
    else:
        Vq = np.array([[-w / 2 + rim, -h / 2 + rim, 0.02], [w / 2 - rim, -h / 2 + rim, 0.02], [w / 2 - rim, h / 2 - rim, 0.02], [-w / 2 + rim, h / 2 - rim, 0.02]])
        Vq = np.vstack([Vq, Vq - [0, 0, 0.04]]); Fq = np.array([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)])
        out.append(('vent_mesh', Vq, Fq, 'black_mesh'))
    return out


def _star(r_hub, r_out, spokes=5, w_root=1.6, w_tip=1.25, n=24):
    """2D outline of a 5-spoke centre: hub circle joined to spokes that widen slightly into the rim, all fillets
    approximated by smooth max. Returned as a closed polygon (CCW)."""
    ang = np.linspace(0, TAU, spokes * n, endpoint=False); R = np.zeros_like(ang)
    for k in range(spokes * n):
        a = ang[k]; best = r_hub
        for s in range(spokes):
            d = (a - s * TAU / spokes + np.pi) % TAU - np.pi
            # spoke half-angle at radius r: atan(w/2 / r) -> find the largest r where the spoke covers this angle
            for r in np.linspace(r_hub, r_out, 60):
                w = w_root + (w_tip - w_root) * (r - r_hub) / (r_out - r_hub)
                if abs(d) <= np.arctan2(w / 2, r): best = max(best, r)
        R[k] = best
    return np.stack([R * np.cos(ang), R * np.sin(ang)], 1)


def wheel(rim_d=15.0, rim_w=8.0, od=26.0, tw=9.0, hi=True, lettering=None, dish=2.6):
    """Deep 5-spoke wheel + tyre in the wheel frame (+z = outboard axis, rim face plane at z = 0 is the outer lip).
    Barrel and lip: polished aluminium; centre (spokes): painted (material 'wheel_paint'); knock-off: chrome;
    tyre: rubber with 4 circumferential grooves, rounded shoulders, raised lettering on the outer sidewall (hi)."""
    seg = 192 if hi else 32; Rr = rim_d / 2; Ro = od / 2; hw = tw / 2
    # --- rim barrel + polished lip (lathe). z from +lip (outer face) to -rim_w (inner flange)
    lip = [(Rr + 0.75, 0.0), (Rr + 0.85, -0.12), (Rr + 0.6, -0.35), (Rr + 0.05, -0.45)]
    if hi: a = np.linspace(0, np.pi, 8); lip = [(Rr + 0.4 + 0.42 * np.cos(q), -0.22 + 0.22 * np.sin(q)) for q in a] + [(Rr + 0.05, -0.5)]
    prof = lip + [(Rr + 0.05, -rim_w + 0.4), (Rr + 0.6, -rim_w + 0.2), (Rr + 0.6, -rim_w), (Rr - 0.25, -rim_w), (Rr - 0.25, -0.6), (Rr - 0.05, -0.15)]
    Vb, Fb = lathe(np.array(prof)[::-1], seg)
    out = [('wheel_barrel', Vb, Fb, 'polished_alu')]
    # --- painted centre: a dished disc with 5 rounded-triangle windows between the spokes (spokes widen to the rim)
    kc = rim_d / 15.0                                           # centre details scale with the rim (resized wheels)
    r_hub = 2.3 * kc; r_out = Rr - 0.15 * kc; th = 0.9 * kc
    import triangle as tr_
    nseg_o = 160 if hi else 40
    ao = np.linspace(0, TAU, nseg_o, endpoint=False); outer = np.c_[r_out * np.cos(ao), r_out * np.sin(ao)]
    holes = []; segs = [np.c_[np.arange(nseg_o), (np.arange(nseg_o) + 1) % nseg_o]]; verts = [outer]; o = nseg_o; hp = []
    nh = 40 if hi else 10
    for k in range(5):
        c = k * TAU / 5 + TAU / 10                              # window centre angle (spokes at k * 72 deg)
        r0, r1 = r_hub + 0.9 * kc, r_out - 0.75 * kc                      # window radial extent
        half = lambda r: (TAU / 10) - np.arctan2(kc * (1.05 + 0.55 * (r - r_hub) / (r_out - r_hub)), r)   # half-angle of window at r
        rr = np.r_[np.linspace(r0, r1, nh // 2), np.linspace(r1, r0, nh // 2)]
        sg = np.r_[np.ones(nh // 2), -np.ones(nh // 2)]
        ang = c + sg * np.array([half(r) for r in rr])
        P = np.c_[rr * np.cos(ang), rr * np.sin(ang)]
        # round the window corners: Chaikin smoothing
        for _ in range(3 if hi else 1):
            Q = np.vstack([P, P[:1]]); P = np.vstack([np.c_[0.75 * Q[:-1] + 0.25 * Q[1:]], np.c_[0.25 * Q[:-1] + 0.75 * Q[1:]]]).reshape(2, -1, 2).transpose(1, 0, 2).reshape(-1, 2)
        n = len(P); verts.append(P); segs.append(np.c_[np.arange(n), (np.arange(n) + 1) % n] + o); o += n
        hp.append([(r0 + r1) / 2 * np.cos(c), (r0 + r1) / 2 * np.sin(c)])
    g = tr_.triangulate({'vertices': np.vstack(verts), 'segments': np.vstack(segs), 'holes': np.array(hp)}, 'pq28Ya%g' % (0.08 if hi else 2.5))
    V2 = g['vertices']; T2 = g['triangles']; r2 = np.linalg.norm(V2, axis=1)
    def zf(r):
        u = np.clip((r - r_hub) / (r_out - r_hub), 0, 1)
        return -dish + dish * 0.78 * u ** 1.6 - 0.35
    top = np.c_[V2, zf(r2)]
    if hi:   # spoke faces crowned across their width; window edges rounded over
        a2 = np.arctan2(V2[:, 1], V2[:, 0]); d = np.cos(5 * a2)               # +1 at spoke centre, -1 mid-window
        top[:, 2] += 0.12 * kc * np.clip(d, 0, 1)
    bot = np.c_[V2, zf(r2) - th]
    E = g.get('segments'); n2 = len(V2)
    V = np.vstack([top, bot]); F = list(T2[:, ::-1]) + list(T2 + n2)
    # side walls along every boundary segment (outer circle + windows), as split by the triangulator
    for a_, b_ in g['segments']:
        F += [(a_, b_, b_ + n2), (a_, b_ + n2, a_ + n2)]
    out.append(('wheel_centre', V, np.array(F), 'wheel_paint'))
    # hub face behind the knock-off (painted disc closing the centre)
    # --- knock-off: chrome hex nut + domed cap + two ears, and 5 lug bolts round the hub
    hexr = 1.15 * kc; zc = zf(0.0) + 0.0
    Vn, Fn = lathe(np.array([(0.0, zc - 0.1), (hexr, zc - 0.1), (hexr, zc + 0.7 * kc), (hexr * 0.8, zc + 0.95 * kc), (0.55 * kc, zc + 1.25 * kc), (0.0, zc + 1.32 * kc)])[::-1], 6)
    parts = [(Vn, Fn)]
    for sgn in (1, -1):
        ear = np.array([[0, 0, zc + 0.35 * kc], [sgn * 2.1 * kc, 0.0, zc + 0.55 * kc]]); s_ = np.linspace(0, 1, 8 if hi else 3)
        path = ear[0] + np.outer(s_, ear[1] - ear[0]); path[:, 2] += 0.15 * kc * np.sin(s_ * np.pi)
        parts.append(tube(path, 0.28 * kc, 12 if hi else 5))
    for k in range(5):
        a = k * TAU / 5 + TAU / 10; c = np.array([1.75 * kc * np.cos(a), 1.75 * kc * np.sin(a), zf(1.75 * kc)])
        Vl_, Fl_ = lathe(np.array([(0.0, -0.1), (0.22, -0.1), (0.22, 0.28), (0.12, 0.36), (0.0, 0.37)])[::-1] * kc, 6)
        parts.append((Vl_ + c, Fl_))
    out.append(('wheel_knockoff', *union(*parts), 'chrome'))
    # --- tyre (lathe): sidewalls bulge, rounded shoulders, 4 grooves (hi)
    zt0 = -rim_w / 2 + 0.0; zo = zt0 + hw; zi = zt0 - hw
    t = np.linspace(0, 1, 14 if hi else 5)
    zb = min(zo - 0.55, -0.5)                                   # the bead seats behind the rim lip (no sliver where they meet)
    side_o = [(Rr + 0.75 + (Ro - 1.2 - Rr - 0.75) * q, zb + (zo - 0.55 - zb) * q + 0.55 * np.sin(np.pi * q)) for q in t]
    sh = np.linspace(0, np.pi / 2, 8 if hi else 3)
    shoulder_o = [(Ro - 1.2 + 1.2 * np.sin(q), zo - 1.2 + 1.2 * np.cos(q)) for q in sh]
    tread = []
    if hi:
        gc = np.linspace(zo - 1.6, zi + 1.6, 4); gw = 0.32
        zs = [zo - 1.2]
        for c in gc: tread += [(Ro, c + gw / 2), (Ro - 0.3, c + gw / 2 - 0.05), (Ro - 0.3, c - gw / 2 + 0.05), (Ro, c - gw / 2)]
    shoulder_i = [(Ro - 1.2 + 1.2 * np.sin(q), zi + 1.2 - 1.2 * np.cos(q)) for q in sh[::-1]]
    side_i = [(Ro - 1.2 - (Ro - 1.2 - Rr - 0.75) * q, zi + 0.55 - 0.55 * np.sin(np.pi * q)) for q in t]
    bead = [(Rr + 0.62, zi + 0.1), (Rr + 0.62, zo - 0.1)]
    prof = side_o + shoulder_o[1:] + tread + shoulder_i + side_i[1:] + bead
    Vt, Ft = lathe(np.array(prof)[::-1], seg if hi else 32)
    out.append(('tyre', Vt, Ft, 'rubber'))
    if hi and lettering is not None:
        Vx, Fx = lettering            # raised letters on the outer sidewall, from text_ring()
        out.append(('tyre_lettering', Vx, Fx, 'tyre_letter'))
    return out


def ring_text(glyphs, r_mid, height, z_side, raise_=0.06, start_ang=np.pi / 2):
    """Wrap 2D glyph meshes (list of (V2 (n,2), T)) round a circle: x -> arc length (clockwise from start_ang, reading
    outward), y -> radius about r_mid. Returns a closed raised mesh sitting on the sidewall plane z = z_side."""
    parts = []
    for V2, T, B in glyphs:
        ang = start_ang - V2[:, 0] / r_mid; rad = r_mid + (V2[:, 1] - 0.5) * height
        x = rad * np.cos(ang); y = rad * np.sin(ang)
        top = np.c_[x, y, np.full(len(x), z_side + raise_)]; bot = np.c_[x, y, np.full(len(x), z_side - 0.08)]
        n = len(x); V = np.vstack([top, bot]); F = list(T) + list(T[:, ::-1] + n)
        for a, b in B: F += [(a, b + n, b), (a, a + n, b + n)]
        parts.append((V, np.array(F)))
    return merge(*parts)
