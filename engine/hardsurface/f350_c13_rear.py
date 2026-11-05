"""C13 item 3: rear wheel wells (dually), left built, right mirrored.

  flare_RL / flare_RR   one curve surface per side swept round the arch: outer edge seated on the bed side (1.5 mm
                        off it, following the bed side's measured x), crowned out to |x| 1.218 at the lip, the lip the
                        arch opening; 6 mm thick, smooth shaded
  arch_liner_L / _R     black inner fender: a tunnel following the arch 7 mm inside the lip, from just behind the lip
                        to an inner wall 20 mm inboard of the inner tyre, so nothing behind the arch shows through
Arch geometry is the C12 flare's, measured (positions only): opening circle centre (z 4.375, y -0.077) radius 0.675,
outer edge circle centre (z 4.375, y -0.160) radius 0.990, both ending at y 0.25 (C13: the flare ends at y 0.33, where the bed side's bottom roll starts).
"""
import numpy as np, trimesh
import curves as K

ZC = 4.375
LIP = (-0.077, 0.675)
OUTER = (-0.160, 0.975)              # 0.990 in C12; 15 mm less so the flare clears the bed-side marker lenses
Y_BOT = 0.25                         # liner and arch cut end here
Y_FLARE = 0.33                       # the flare ends where the bed side starts its bottom roll (x 1.00 at y 0.38 -> 0.963 at 0.30; below is the underside)
X_LIP = 1.218
T_FLARE = 0.006
SEAT = 0.0015                        # outer edge off the bed side
R_LINER = (0.668, 0.676)             # liner inner / outer radius (around the lip centre)
X_LINER = (1.2105, 0.625)            # liner from just behind the flare lip (clipped to it, 1.5 mm) to the inner wall
WALL_T = 0.012
CUT_R = 0.730                        # old arch geometry inside this radius is deleted (54 mm clear of the liner)


def arch_pt(c, u, yb=Y_BOT):
    cy, r = c; t0 = np.arcsin((yb - cy) / r); th = t0 + u * (np.pi - 2 * t0)
    return ZC - r * np.cos(th), cy + r * np.sin(th)


def bed_side(body, us):
    """|x| of the bed side under the flare's outer edge (rays from outside, left side)"""
    zy = np.array([arch_pt(OUTER, u, Y_FLARE) for u in us])
    R = trimesh.ray.ray_triangle.RayMeshIntersector(body)
    o = np.c_[np.full(len(us), -1.6), zy[:, 1], zy[:, 0]]
    loc, ri, _ = R.intersects_location(o, np.tile([1.0, 0, 0], (len(o), 1)), multiple_hits=False)
    x = np.full(len(us), np.nan); loc = np.asarray(loc).reshape(-1, 3)
    for l, i in zip(loc, ri):
        if l[0] < -0.9: x[i] = -l[0]
    ok = ~np.isnan(x); x = np.interp(us, us[ok], x[ok])
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    xs = uniform_filter1d(maximum_filter1d(x, 3, mode='nearest'), 3, mode='nearest')     # never inside the bed side
    return xs, int((~ok).sum())


def flare_left(body):
    us = np.linspace(0, 1, 161)
    xb, filled = bed_side(body, us)
    s = np.linspace(0, 1, 19); w_b = 0.55 * (1 - (1 - s) ** (1 / 2.5))          # rows even in height over the bulge
    ws = np.concatenate([w_b, np.linspace(0.55, 1, 10)[1:]])
    def P(u, w, xbu):
        zo, yo = arch_pt(OUTER, u, Y_FLARE); zl, yl = arch_pt(LIP, u, Y_FLARE)
        g = 1 - (1 - min(w / 0.55, 1)) ** 2.5; xo = xbu + SEAT
        return np.array([-(xo + (X_LIP - xo) * g), yo + w * (yl - yo), zo + w * (zl - zo)])
    G = np.array([[P(u, w, xb[i]) for i, u in enumerate(us)] for w in ws])        # rows = w
    V = G.reshape(-1, 3); F = np.array(K.grid_faces(len(us), len(ws)))
    m = trimesh.Trimesh(V, F, process=False)
    if m.face_normals[:, 0].mean() > 0: F = F[:, ::-1]                               # face side outward (-x)
    W = np.repeat(ws, len(us))
    def back(Vv, N):
        # behind the face; near the seated edge the thickness runs along the bed side (towards the lip), never into it
        zl = np.array([arch_pt(LIP, u, Y_FLARE) for u in us]); zo = np.array([arch_pt(OUTER, u, Y_FLARE) for u in us])
        rin = np.tile(np.c_[np.zeros(len(us)), zl[:, 1] - zo[:, 1], zl[:, 0] - zo[:, 0]], (len(ws), 1))
        rin /= np.linalg.norm(rin, axis=1, keepdims=True)
        k = np.clip(1 - W / 0.15, 0, 1)[:, None]
        d = -N * (1 - k) + rin * k; return d / np.linalg.norm(d, axis=1, keepdims=True)
    Vs, Fs = K.thicken(V, F, T_FLARE, direction=back)
    return K.finish(Vs, Fs), dict(bed_side_x_range=[round(float(xb.min()), 3), round(float(xb.max()), 3)], bed_side_rays_filled=filled)


def liner_left():
    cy = LIP[0]; t0 = np.arcsin((Y_BOT - cy) / R_LINER[0]); ths = np.linspace(t0, np.pi - t0, 121)
    xs = np.linspace(-X_LINER[0], -X_LINER[1] + 0.0005, 30)
    r = R_LINER[0]
    G = np.array([[[x, cy + r * np.sin(th), ZC - r * np.cos(th)] for th in ths] for x in xs])
    V = G.reshape(-1, 3); F = np.array(K.grid_faces(len(ths), len(xs)))
    m = trimesh.Trimesh(V, F, process=False)
    c = V - np.c_[V[:, 0], np.full(len(V), cy), np.full(len(V), ZC)]
    if (m.face_normals * c[F].mean(1)).sum(1).mean() > 0: F = F[:, ::-1]           # face side towards the wheel axis
    def back(Vv, N):
        d = np.c_[np.zeros(len(Vv)), Vv[:, 1] - cy, Vv[:, 2] - ZC]; return d / np.linalg.norm(d, axis=1, keepdims=True)
    Vs, Fs = K.thicken(V, F, R_LINER[1] - R_LINER[0], direction=back)
    tunnel = trimesh.Trimesh(Vs, Fs, process=True)
    # inner wall: the arch section (r up to the liner's outer radius) closed at y 0.25, 12 mm thick, at the inboard end
    from shapely.geometry import Polygon
    rr = R_LINER[1] - 0.002; t1 = np.arcsin((Y_BOT - cy) / rr)
    arc = [(ZC - rr * np.cos(th), cy + rr * np.sin(th)) for th in np.linspace(t1, np.pi - t1, 121)]
    wall = trimesh.creation.extrude_polygon(Polygon(arc), WALL_T)                   # in (z, y), extruded along +w
    M = np.array([[0, 0, 1, -X_LINER[1] - WALL_T + 0.0005], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.0]])
    wall.apply_transform(M)                                                        # (z, y, w) -> (x = w - ..., y, z)
    if not wall.is_volume: wall.fix_normals()
    u = K.union([tunnel, wall])
    return K.finish(u.vertices, u.faces), dict(tunnel_watertight=bool(tunnel.is_watertight), wall_volume=bool(wall.is_volume))
