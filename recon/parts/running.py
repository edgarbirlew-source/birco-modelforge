"""Running gear for one corner, sized from the wheel spec (tyre OD, width, rim diameter, centre, outward side) and the
wheel-well wall: a hollow alloy wheel (barrel, 5 spokes, hub, knock-off spinner) carrying a vented brake disc, a
caliper straddling the disc, an upright with its stub axle, upper and lower wishbones to the wheel-well wall, a
coil-over spring and shock up to the wheel-well roof, and (driven axle) a half shaft.

Clearances: every part is at least CLEAR from every other part, and parts that bolt together are within ATTACH of
each other, so they are attached without intersecting. Coordinates are built in a wheel frame (x forward, y outboard,
z up, origin at the hub centre) and mirrored for the right side.
"""
import numpy as np, trimesh
import manifold3d as mf

CLEAR = 0.06
WHEEL_LABELS = ['alloy', 'chrome', 'tyre', 'tread', 'tyre', 'alloy_back', 'spokes', 'chrome', 'disc']   # 0..8
TUB_EXTRA = 4.0          # the wheel-well wall sits this far inboard of the tyre's inner face (room for the coil-over)


def _M(mesh, labels):
    return mf.Manifold(mf.Mesh(vert_properties=mesh.vertices.astype(np.float32), tri_verts=mesh.faces.astype(np.uint32),
                               face_id=np.asarray(labels).astype(np.uint32)))


def _L(man, l):
    o = man.to_mesh(); tm = trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=False)
    return _M(tm, np.full(len(tm.faces), l))


def dims(sp):
    hw = sp['width'] / 2; R = sp['od'] / 2; rr = sp['rim_d'] / 2 + 0.6; rb = sp['rim_d'] / 2 - 0.1
    y_sp = hw - 3.0                     # back face of the spokes
    y_dc = y_sp - CLEAR - 0.7 - 0.55    # disc centre (the caliper's outer pad fits between disc and spokes)
    return dict(hw=hw, R=R, rr=rr, rb=rb, y_sp=y_sp, y_dc=y_dc, r_disc=rb - 1.7, t_disc=1.1,
                y_up=(y_dc - 0.55 - 0.7 - CLEAR - 1.6, y_dc - 0.55 - 0.7 - CLEAR - CLEAR),   # upright y range
                y_wall=-hw - TUB_EXTRA)


def ring_profile(sp, n_side=8, grooves=4):
    """Closed (r, y) ring: alloy barrel inside, chrome lip, tyre sidewalls and grooved tread, rim back flange."""
    d = dims(sp); R, hw, rr, rb = d['R'], d['hw'], d['rr'], d['rb']; pts = []; lab = []
    def add(P, l):
        for p in P: pts.append(p); lab.append(l)
    add([(rb, -hw + 0.7), (rb, hw - 1.3)], 0)                                             # barrel inside
    add([(rb + 0.25, hw - 1.05), (rr - 0.45, hw - 1.0), (rr - 0.15, hw - 0.35), (rr + 0.25, hw - 0.25)], 1)   # polished lip
    t = np.linspace(0, 1, n_side)[1:]
    add(list(zip(rr + 0.25 + t * (R - 1.0 - rr - 0.25), hw - 0.25 + 0.5 * np.sin(np.pi * t))), 2)
    a = np.linspace(0, np.pi / 2, 4)[1:]; add([(R - 1.0 + np.sin(q), hw - 1.0 + np.cos(q)) for q in a], 3)
    gw = 0.35; gc = np.linspace(-hw + 1.0, hw - 1.0, grooves + 2)[1:-1][::-1]
    for c in gc:
        add([(R, c + gw / 2 + 0.6), (R, c + gw / 2), (R - 0.3, c + gw / 2), (R - 0.3, c - gw / 2), (R, c - gw / 2)], 3)
    a = np.linspace(np.pi / 2, np.pi, 4); add([(R - 1.0 + np.sin(q), -hw + 1.0 + np.cos(q)) for q in a], 3)
    add(list(zip(R - 1.0 - t * (R - 1.0 - rr), -hw + 0.25 - 0.5 * np.sin(np.pi * t))), 4)
    add([(rr - 0.1, -hw + 0.5), (rb + 0.2, -hw + 0.55)], 5)
    return np.array(pts), np.array(lab)


def _revolve(P, lab, nseg):
    n = len(P); ang = np.linspace(0, 2 * np.pi, nseg, endpoint=False)
    V = np.stack([np.outer(np.cos(ang), P[:, 0]), np.broadcast_to(P[:, 1], (nseg, n)), np.outer(np.sin(ang), P[:, 0])], -1).reshape(-1, 3)
    idx = np.arange(nseg * n).reshape(nseg, n); F = []; FL = []
    for i in range(nseg):
        j = (i + 1) % nseg
        for k in range(n):
            k2 = (k + 1) % n
            a, b, c, d = idx[i, k], idx[i, k2], idx[j, k2], idx[j, k]
            F += [[a, b, c], [a, c, d]]; FL += [lab[k], lab[k]]
    m = trimesh.Trimesh(V, np.array(F), process=False)
    if m.volume < 0: m.invert()
    return m, np.array(FL)


def wheel(sp, nseg=32, spokes=5):
    """Hollow wheel + tyre + brake disc (the disc turns with the wheel, so it is part of the wheel solid).
    Returns (trimesh in world inches, face labels into WHEEL_LABELS)."""
    d = dims(sp); hw, rb = d['hw'], d['rb']
    P, lab = ring_profile(sp); keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]; P, lab = P[keep], lab[keep]
    m, FL = _revolve(P, lab, nseg); W = _M(m, FL)
    y0, y1 = d['y_sp'], hw - 1.3
    for kk in range(spokes):
        a0 = 2 * np.pi * kk / spokes + np.pi / 2; ca, sa = np.cos(a0), np.sin(a0); tx, tz = -sa, ca; pts = []
        for rad, half in ((1.8, 1.7), (rb + 0.2, 1.15)):
            for sgn in (-1, 1):
                px, pz = rad * ca + sgn * half * tx, rad * sa + sgn * half * tz
                for yy in (y0, y1 - (0.5 if rad > 2 else 0.0)):
                    pts.append((px, yy, pz))
        W = W + _L(mf.Manifold.hull_points(np.array(pts, np.float32)), 6)
    hub = mf.Manifold.cylinder(height=y1 + 0.2 - (y0 - 0.4), radius_low=2.5, radius_high=2.0, circular_segments=20).rotate([-90, 0, 0]).translate([0, y0 - 0.4, 0])
    nut = mf.Manifold.cylinder(height=1.3, radius_low=1.35, radius_high=1.1, circular_segments=16).rotate([-90, 0, 0]).translate([0, y1 + 0.1, 0])
    for kk in range(3):
        a0 = 2 * np.pi * kk / 3 + np.pi / 6; ca, sa = np.cos(a0), np.sin(a0)
        pts = [(r_ * ca + w_ * -sa, yy, r_ * sa + w_ * ca) for r_, w_ in ((0.8, 0.32), (0.8, -0.32), (3.1, 0.2), (3.1, -0.2))
               for yy in (y1 + 0.2, y1 + 0.75 if r_ > 1 else y1 + 1.2)]
        nut = nut + mf.Manifold.hull_points(np.array(pts, np.float32))
    yd = d['y_dc']; td = d['t_disc']
    disc = mf.Manifold.cylinder(height=td, radius_low=d['r_disc'], circular_segments=nseg).rotate([-90, 0, 0]).translate([0, yd - td / 2, 0])
    vent = mf.Manifold.cylinder(height=0.3, radius_low=d['r_disc'] + 0.1, circular_segments=nseg) - mf.Manifold.cylinder(height=0.3, radius_low=2.6, circular_segments=nseg)
    disc = disc - vent.rotate([-90, 0, 0]).translate([0, yd - 0.15, 0])                  # vented: a slot round the middle
    hat = mf.Manifold.cylinder(height=(y0 - 0.4) - (yd + td / 2) + 0.05, radius_low=2.4, circular_segments=20).rotate([-90, 0, 0]).translate([0, yd + td / 2 - 0.05, 0])
    W = W + _L(hub, 6) + _L(nut, 7) + _L(disc, 8) + _L(hat, 8)
    return _world(W, sp)


def _world(man, sp, labelled=True):
    if sp['outward'] < 0: man = man.mirror([0, 1, 0])
    man = man.translate(list(map(float, sp['center'])))
    o = man.to_mesh(); V = np.asarray(o.vert_properties)[:, :3]; T = np.asarray(o.tri_verts).astype(np.int64)
    fl = np.asarray(o.face_id).astype(int) if labelled else np.zeros(len(T), int)
    return trimesh.Trimesh(V, T, process=False), fl


def _capsule(a, b, r, seg=8):
    return mf.Manifold.hull(mf.Manifold.sphere(r, seg).translate(list(map(float, a))) + mf.Manifold.sphere(r, seg).translate(list(map(float, b))))


def corner(sp, tub_roof, driven=False, seg=10):
    """Static running gear of one corner. tub_roof(x_local) -> z_local of the wheel-well roof (inches, wheel frame).
    Returns {name: (trimesh, labels)} in world inches."""
    d = dims(sp); hw = d['hw']; yd, td = d['y_dc'], d['t_disc']; rd = d['r_disc']
    out = {}
    # caliper: U round the disc edge at the rear-top, pads either side of the disc, bridge outside its rim
    th = np.radians(130.0); half = 0.32
    def block(r0, r1, y0, y1):
        pts = []
        for r in (r0, r1):
            for a in (th - half, th + half):
                for yy in (y0, y1): pts.append((r * np.cos(a), yy, r * np.sin(a)))
        return mf.Manifold.hull_points(np.array(pts, np.float32))
    ytop = d['y_sp'] - CLEAR; ybot = yd - td / 2 - CLEAR - 0.7
    cal = block(rd - 1.3, rd + 0.9, yd + td / 2 + CLEAR, ytop) + block(rd - 1.3, rd + 0.9, ybot, yd - td / 2 - CLEAR) + \
          block((rd + CLEAR + 0.05) / np.cos(half), rd + 0.9 / np.cos(half), ybot, ytop)     # chord of the inner face clears the disc
    out['caliper'] = cal
    # upright with the stub axle up to the disc hat, and a lug up to the caliper
    yu0, yu1 = d['y_up']
    up = mf.Manifold.cube([3.0, yu1 - yu0, 10.0]).translate([-1.5, yu0, -5.0])
    stub = mf.Manifold.cylinder(height=(yd - td / 2 - CLEAR) - yu1 + 0.05, radius_low=1.2, circular_segments=16).rotate([-90, 0, 0]).translate([0, yu1 - 0.05, 0])
    lug = mf.Manifold.hull_points(np.array([(r * np.cos(a), yy, r * np.sin(a)) for r in (1.0, rd - 0.6) for a in (th - 0.25, th + 0.25)
                                            for yy in (yu1 - 0.3, ybot - CLEAR)], np.float32))
    out['upright'] = up + stub + lug
    # wishbones: ball joints just beyond the upright ends, inner pivots on the wheel-well wall
    yw = d['y_wall']; ra = 0.45; zb = 5.0 + CLEAR + 0.6; ybj = (yu0 + yu1) / 2
    yp = yw + ra + CLEAR
    upper = _capsule((0, ybj, zb), (5.5, yp, zb), ra, seg) + _capsule((0, ybj, zb), (-2.0, yp, zb), ra, seg) + mf.Manifold.sphere(0.6, seg).translate([0, ybj, zb])
    lower = _capsule((0, ybj, -zb), (5.5, yp, -zb), ra, seg) + _capsule((0, ybj, -zb), (-5.5, yp, -zb), ra, seg) + mf.Manifold.sphere(0.6, seg).translate([0, ybj, -zb])
    out['wishbones'] = upper + lower
    # coil-over: sits on the lower rear leg, up to the wheel-well roof
    yc = (yw + (-hw - 0.8)) / 2; fr = (yc - ybj) / (yp - ybj); xc = -5.5 * fr
    z0 = -zb + ra + CLEAR; rs = 1.15
    z1 = min(tub_roof(xc + s) for s in np.linspace(-rs - 0.3, rs + 0.3, 7)) - CLEAR
    L = z1 - z0
    shock = mf.Manifold.cylinder(height=L, radius_low=0.55, circular_segments=12)
    perch = mf.Manifold.cylinder(height=0.3, radius_low=rs + 0.15, circular_segments=16)
    spring = helix(rs - 0.18, 0.18, z=(0.3, L - 0.3), coils=max(int(L / 2.2), 4))
    co = _L(shock + perch.translate([0, 0, 0.0]) + perch.translate([0, 0, L - 0.3]), 0) + _L(spring, 1)
    out['coilover'] = co.translate([xc, yc, z0])
    if driven:
        out['halfshaft'] = mf.Manifold.cylinder(height=(yu0 - CLEAR) - (yw + CLEAR), radius_low=0.9, circular_segments=12).rotate([-90, 0, 0]).translate([0, yw + CLEAR, 0])
    res = {}
    for k, m in out.items():
        res[k] = _world(m, sp, labelled=(k == 'coilover'))
    return res


def helix(R, r, z=(0.0, 10.0), coils=6, seg_c=9, seg_t=5):
    """Closed coil-spring tube (radius r) on a helix of radius R between heights z[0] and z[1], ends capped."""
    n = coils * seg_c + 1; t = np.linspace(0, 1, n); a = 2 * np.pi * coils * t
    C = np.c_[R * np.cos(a), R * np.sin(a), z[0] + r + t * (z[1] - z[0] - 2 * r)]
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nn = np.c_[np.cos(a), np.sin(a), np.zeros(n)]; B = np.cross(T, Nn)
    ang = np.linspace(0, 2 * np.pi, seg_t, endpoint=False)
    V = (C[:, None, :] + r * (np.cos(ang)[None, :, None] * Nn[:, None, :] + np.sin(ang)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    F = []
    for i in range(n - 1):
        for j in range(seg_t):
            a_, b_ = i * seg_t + j, i * seg_t + (j + 1) % seg_t
            F += [[a_, b_, b_ + seg_t], [a_, b_ + seg_t, a_ + seg_t]]
    c0 = len(V); c1 = c0 + 1; V = np.r_[V, C[:1], C[-1:]]
    for j in range(seg_t):
        F += [[c0, (j + 1) % seg_t, j], [c1, (n - 1) * seg_t + j, (n - 1) * seg_t + (j + 1) % seg_t]]
    m = trimesh.Trimesh(V, np.array(F), process=False)
    trimesh.repair.fix_winding(m)
    if m.volume < 0: m.invert()
    return mf.Manifold(mf.Mesh(vert_properties=m.vertices.astype(np.float32), tri_verts=m.faces.astype(np.uint32)))
