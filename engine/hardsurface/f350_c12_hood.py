"""C12 item 4: the hood rebuilt as one smooth curve-based surface, scoop and louvres as clean modelled inserts.

Positions only come from the C11 hood (hand-built, no AI): its plan outline (side edge x_e(z), front z -0.70, rear at the
cowl) and its top heights, sampled by rays and fitted with a low-order polynomial surface (even in x: exactly symmetric). The
surface is a parametric patch f(u, v) on those edge curves; the front edge rolls over (12 mm radius) into a nose that
stops 4.5 mm above the grille shroud (where the shroud's raised outer ends reached into the nose, the top 15 mm of the
shroud is squeezed down under it). The side edge is placed 4.5 mm from the fender as measured on the finished slab; behind
the fender's widest point (z 0.326, where the C11 fender top turns in and drops to the cowl) the corner is kept square
and level.

The scoop is a loft of rounded sections rising from flush (rear) to 35 mm (front) with a black mesh in its mouth; each
louvre is a rounded slot bezel with a black mesh floor, laid on the surface along its normal; left built, right
mirrored. Old hood parts (hood_0, hood_scoop*, hood_vent_*) are replaced.
"""
import numpy as np, trimesh
import curves as K
from engine.apprentice import geom

Z_FRONT, Z_REAR = -0.700, 0.416          # C11 hood front edge and rear edge (cowl panel starts 6 mm behind 0.422)
NOSE_R = 0.012
BAND0 = 0.70                             # the edge lift is blended in over the outer 30 % of the half width
SEAM_GAP = 0.0045
INSIDE = np.array([0.0, 0.5, 0.0])


def sample_heights(hood):
    R = trimesh.ray.ray_triangle.RayMeshIntersector(hood)
    xs = np.arange(0.0, 0.95, 0.01); zs = np.arange(-0.69, 0.42, 0.01)
    X, Z = np.meshgrid(xs, zs); o = np.c_[-X.ravel(), np.full(X.size, 3.0), Z.ravel()]
    loc, ri, _ = R.intersects_location(o, np.tile([0, -1.0, 0], (len(o), 1)), multiple_hits=False)
    Y = np.full(X.size, np.nan); Y[ri] = loc[:, 1]
    o2 = o.copy(); o2[:, 0] *= -1                                   # right side too: the fit is made symmetric
    loc2, ri2, _ = R.intersects_location(o2, np.tile([0, -1.0, 0], (len(o2), 1)), multiple_hits=False)
    Y2 = np.full(X.size, np.nan); Y2[ri2] = loc2[:, 1]
    return X.ravel(), Z.ravel(), Y, Y2


def edge_curve(X, Z, Y):
    zs = np.unique(Z); xe = []
    for z in zs:
        k = (Z == z) & ~np.isnan(Y)
        if k.any(): xe.append((z, X[k].max()))
    xe = np.array(xe); k = xe[:, 0] >= -0.60
    c = np.polyfit(xe[k, 0], xe[k, 1], 3)
    return (lambda z: np.polyval(c, np.clip(z, -0.60, Z_REAR))), float(np.abs(np.polyval(c, xe[k, 0]) - xe[k, 1]).max())


class PolyHeight:
    """y = sum a_ij s^(2i) t^j: even in s (exactly symmetric, no kink at the centre line), low order, so the surface
    is fair (no ripples) - the zebra stripes bend smoothly. s = |x| / x_e(z), t = z scaled to [-1, 1]."""
    def __init__(self, s, z, h, ns=4, nz=5):
        self.ns, self.nz = ns, nz
        A = self._A(s, z); self.c = np.linalg.lstsq(A, h, rcond=None)[0]
    def _A(self, s, z):
        t = (np.asarray(z) - (Z_FRONT + Z_REAR) / 2) / ((Z_REAR - Z_FRONT) / 2)
        s = np.asarray(s)
        return np.stack([s ** (2 * i) * t ** j for i in range(self.ns) for j in range(self.nz)], -1)
    def ev(self, s, z):
        return self._A(s, z) @ self.c


def fit_height(X, Z, Y, Y2, xe, smooth=None):
    S, Zs, H = [], [], []
    for y in (Y, Y2):
        k = ~np.isnan(y); s = X[k] / xe(Z[k]); m = s < 0.985
        S.append(s[m]); Zs.append(Z[k][m]); H.append(y[k][m])
    s = np.concatenate(S); z = np.concatenate(Zs); h = np.concatenate(H)
    sp = PolyHeight(s, z, h)
    res = np.abs(sp.ev(s, z) - h)
    return sp, float(np.sqrt((res ** 2).mean())), float(res.max())


def hood_surface(sp, xe, lift, ybot=None, xref=None):
    """f(u, v): u across (0 left edge, 1 right edge), v from the bottom of the nose (0) over the rounded front edge to
    the rear edge (1). lift(z): extra height at the side edges (to set the fender gap), blended in over the outer 15 %."""
    VN = 0.10                                                           # share of v used by the nose
    def top(s, z):
        w = np.clip((abs(s) - BAND0) / (1 - BAND0), 0, 1); w = w * w * (3 - 2 * w)
        sh = s if xref is None else s * xe(z) / xref(z)                 # heights on the true x (fit is in x / C11 edge)
        return float(sp.ev(sh, z)) + w * lift(z)
    def f(u, v):
        s = 2 * u - 1
        if v >= VN:
            t = (v - VN) / (1 - VN); z = Z_FRONT + NOSE_R + t * (Z_REAR - Z_FRONT - NOSE_R)
            return np.array([s * xe(z), top(s, z), z])
        z0 = Z_FRONT + NOSE_R; x = s * xe(z0); yt = top(s, z0)
        t = v / VN                                                       # 0 = nose bottom, 1 = top front edge
        y_bot = min(NOSE_BOTTOM if ybot is None else ybot(x), yt - NOSE_R)
        straight = max(yt - NOSE_R - y_bot, 0.0)
        L = straight + 0.5 * np.pi * NOSE_R; d = t * L
        if d <= straight:
            return np.array([x, y_bot + d, Z_FRONT])
        th = (d - straight) / NOSE_R                                    # 0 .. pi/2 round the front edge
        return np.array([x, yt - NOSE_R + NOSE_R * np.sin(th), Z_FRONT + NOSE_R - NOSE_R * np.cos(th)])
    return f


NOSE_BOTTOM = 0.8385                     # grille shroud top 0.834 (probe, centre) + 4.5 mm


def on_surface(f_xz, normal_xz, c, ax, pts2):
    """map 2D points (a along the axis, b across) around plan centre c onto the hood surface"""
    bx = np.array([-ax[1], ax[0]])
    out = []
    for a, b, off in pts2:
        x, z = c + a * ax + b * bx
        p = f_xz(x, z); n = normal_xz(x, z); out.append(p + off * n)
    return np.array(out)


def rr_ring(L, W, r, k=10):
    return K.rounded_rect_profile(L, W, r, k_corner=k)


def louvre(f_xz, normal_xz, c, ax, L=0.170, W=0.065):
    outer = rr_ring(L, W, 0.012); inner = rr_ring(L - 0.022, W - 0.022, 0.006)
    rings = [on_surface(f_xz, normal_xz, c, ax, [(a, b, -0.003) for a, b in outer]),
             on_surface(f_xz, normal_xz, c, ax, [(a, b, 0.004) for a, b in outer]),
             on_surface(f_xz, normal_xz, c, ax, [(a, b, 0.004) for a, b in inner]),
             on_surface(f_xz, normal_xz, c, ax, [(a, b, -0.008) for a, b in inner])]
    bezel = K.loft_rings(rings)
    mesh = K.loft_rings([on_surface(f_xz, normal_xz, c, ax, [(a, b, -0.0065) for a, b in inner * 0.98]),
                         on_surface(f_xz, normal_xz, c, ax, [(a, b, -0.0060) for a, b in inner * 0.98])])
    return bezel, mesh


def scoop(f_xz, normal_xz, W=0.52, z0=-0.585, z1=-0.285, h=0.035, n=24):
    """raised scoop: rounded sections from 35 mm high at the mouth (z0) to flush at the rear (z1)"""
    rings = []
    for t in np.linspace(0, 1, n):
        z = z0 + t * (z1 - z0); hh = h * (1 - t) ** 1.5 + 0.0015; ww = W * (1 - 0.25 * t)
        sec = []
        for a in np.linspace(0, np.pi, 28):                          # dome section across
            x = -0.5 * ww * np.cos(a); s = np.sin(a) ** 0.6
            p = f_xz(x, z); sec.append(p + np.array([0, -0.004 + (hh + 0.004) * s, 0]))
        rings.append(np.array(sec))
    body = K.loft_rings(rings)
    mouth = []
    for a in np.linspace(0, np.pi, 28):
        x = -0.5 * (W - 0.03) * np.cos(a); p = f_xz(x, z0 + 0.004); mouth.append(p + [0, 0.002 + (h - 0.008) * np.sin(a) ** 0.6, 0])
    mouth = np.array(mouth)
    mesh = K.loft_rings([mouth, mouth + [0, 0, 0.003]])
    return body, mesh


def rebuild(parts, log):
    hood_old = parts['hood_0'].welded
    X, Z, Y, Y2 = sample_heights(hood_old)
    xe, xe_res = edge_curve(X, Z, Y)
    sp, rms, mx = fit_height(X, Z, Y, Y2, xe)
    paint = parts['hood_0'].mesh.visual.material
    mesh_mat = parts['hood_scoop_mesh'].mesh.visual.material
    fender = {sd: parts[f'fender_top_{sd}_0'].welded for sd in 'LR'}
    shroud = parts['grille_shroud_0'].welded

    # the side edge is placed from the C11 fender: 4.5 mm inboard of the fender inner top edge and 3 mm above it
    # (about 4.5 mm clear), the outer 15 % of the hood blended to meet it
    zk = np.linspace(-0.60, Z_REAR - 0.004, 48)
    F = parts['fender_top_L_0'].welded; body = parts[[n for n in parts if n.startswith('body_')][0]].welded
    NB = trimesh.util.concatenate([F, body])                       # beside the hood: fender top, and at the rear the body
    RF = trimesh.ray.ray_triangle.RayMeshIntersector(F)
    xf, yf = [], []
    for z in zk:
        xs = np.arange(0.55, 0.95, 0.0025); o = np.c_[-xs, np.full_like(xs, 3.0), np.full_like(xs, z)]
        loc, ri, _ = RF.intersects_location(o, np.tile([0, -1.0, 0], (len(o), 1)), multiple_hits=False)
        if len(ri): i = np.argmin(xs[ri]); xf.append(xs[ri][i]); yf.append(loc[i, 1])
        else: xf.append(np.nan); yf.append(np.nan)
    xf, yf = np.array(xf), np.array(yf); ok = ~np.isnan(xf)
    xf = np.interp(zk, zk[ok], xf[ok]); yf = np.interp(zk, zk[ok], yf[ok])
    turn = int(np.argmax(xf)); xf[turn + 1:] = xf[turn]                # square rear corner: the edge runs straight on past
    ybot = lambda x: NOSE_BOTTOM                                  # a straight nose line; the shroud ends are pressed under it
    off = np.full_like(zk, -SEAM_GAP); lk = np.zeros_like(zk)
    def edge_pts(f):
        return np.array([f(0.0, 0.10 + 0.9 * (z - Z_FRONT - NOSE_R) / (Z_REAR - Z_FRONT - NOSE_R)) for z in zk])
    def make(off, lk):
        xe = (lambda z, o=off.copy(): float(np.interp(z, zk, xf + o)) if z >= zk[0] else xe0(z) + (float(xf[0] + o[0]) - xe0(zk[0])))
        lift = (lambda z, l=lk.copy(): float(np.interp(z, zk, l)))
        return xe, hood_surface(sp, xe, lift, ybot, xref=xe0)
    xe0 = xe
    def edge_gaps(h):                                              # as the test measures it: the edge corner vertices per station
        V = np.asarray(h.vertices); V = V[V[:, 0] < 0]; out = []
        for z in zk:
            k = np.abs(V[:, 2] - z) < 0.006
            E = V[k][-V[k, 0] >= (-V[k, 0]).max() - 0.001]
            out.append(trimesh.proximity.closest_point(NB, E)[1].min())
        return np.array(out)
    for _ in range(3):                                             # height: edge 3 mm above the fender inner edge
        xe, f = make(off, lk); lk = lk + (yf + 0.003 - edge_pts(f)[:, 1])
        lk[turn + 1:] = lk[turn]                                        # behind the fender's widest point its top turns in and
        lk = np.convolve(np.pad(lk, 2, mode='edge'), np.array([1, 4, 6, 4, 1]) / 16, mode='valid')   # down to the cowl: edge line held
    for _ in range(9):                                             # side: nearest gap (top and underside corner) to 4.5 mm
        xe, f = make(off, lk); d = edge_gaps(K.slab(f, 0.003, nu=160, nv=110, inward=INSIDE))
        off = np.clip(off + 0.6 * (d - SEAM_GAP), -0.012, 0.0); off[turn + 1:] = off[turn]
    xe, f = make(off, lk)
    dx = lk
    hood = K.slab(f, 0.003, nu=160, nv=110, inward=INSIDE)
    gaps_after = edge_gaps(hood)

    # plan-space helpers on the top surface (for inserts)
    def f_xz(x, z):
        u = 0.5 * (x / xe(z) + 1); v = 0.10 + 0.9 * (z - Z_FRONT - NOSE_R) / (Z_REAR - Z_FRONT - NOSE_R)
        return f(u, v)
    def normal_xz(x, z, h=1e-3):
        a = f_xz(x + h, z) - f_xz(x - h, z); b = f_xz(x, z + h) - f_xz(x, z - h)
        n = np.cross(b, a); n /= np.linalg.norm(n); return n if n[1] > 0 else -n

    for n in [n for n in parts if n.startswith(('hood_0', 'hood_scoop', 'hood_vent_'))]: del parts[n]
    _add(parts, 'hood_0', hood, paint)
    sh = parts['grille_shroud_0']; sh_m, sh_log = press_shroud(sh.mesh, hood)
    sh_m.metadata.update(sh.mesh.metadata); parts['grille_shroud_0'] = geom.Part('grille_shroud_0', sh_m)
    sb, sm = scoop(f_xz, normal_xz)
    _add(parts, 'hood_scoop', sb, paint); _add(parts, 'hood_scoop_mesh', sm, mesh_mat)
    ax = np.array([-0.9, -0.435]); ax /= np.linalg.norm(ax)
    centres = [(-0.534, -0.085), (-0.590, -0.002), (-0.646, 0.082), (-0.702, 0.165)]   # C11 louvre centres (left)
    for i, (cx, cz) in enumerate(centres, 1):
        b, m = louvre(f_xz, normal_xz, np.array([cx, cz]), ax)
        _add(parts, f'hood_vent_L{i}', b, paint); _add(parts, f'hood_vent_L{i}_mesh', m, mesh_mat)
        _add(parts, f'hood_vent_R{i}', K.mirror_x(b), paint); _add(parts, f'hood_vent_R{i}_mesh', K.mirror_x(m), mesh_mat)
    return dict(height_fit_rms_mm=round(1000 * rms, 2), height_fit_max_mm=round(1000 * mx, 1), edge_fit_max_mm=round(1000 * xe_res, 1),
                shroud_pressed=sh_log, faces=int(len(hood.faces)), nose_bottom_y_range=[round(ybot(0.0), 4), round(max(ybot(x) for x in np.linspace(-0.66, 0.66, 133)), 4)], edge_offset_mm=[round(1000 * v, 1) for v in off], edge_band_lift_mm=[round(1000 * v, 1) for v in dx], z_fender_turn=round(float(zk[turn]), 3), fender_gap_after_mm=[round(1000 * v, 1) for v in gaps_after])


def press_shroud(shroud, hood, gap=SEAM_GAP):
    """the grille shroud's raised outer ends (hand-built C5-C10 geometry) poke into the hood nose: every shroud vertex
    near the hood front that is closer than `gap` to the hood is moved straight down until it is `gap` clear (a few
    passes, as moving down can bring a vertex nearer the nose face)"""
    V = np.asarray(shroud.vertices).copy(); k = np.where(V[:, 2] < Z_FRONT + 0.12)[0]
    start = V.copy(); H = np.asarray(hood.vertices)
    fr = H[H[:, 2] < Z_FRONT + 0.0005]                                  # the nose's outer face: its bottom edge per x
    key = np.round(fr[:, 0], 5); xs = np.unique(key)
    nb = np.array([fr[key == x, 1].min() for x in xs])
    lim = np.interp(V[k, 0], xs, nb) - gap                                # under the nose: 4.5 mm below its bottom
    R = trimesh.ray.ray_triangle.RayMeshIntersector(hood)                  # further back: 4.5 mm below the hood above
    o = V[k].copy(); o[:, 1] = 0.5
    loc, ri, _ = R.intersects_location(o, np.tile([0, 1.0, 0], (len(o), 1)), multiple_hits=True)
    for l, i in zip(loc, ri):
        if l[1] > V[k[i], 1] - 0.05: lim[i] = min(lim[i], l[1] - gap)
    # squeeze, not clamp: the top `band` below the old local top is compressed into the band below the limit, so stacked
    # vertices keep their order (a flat clamp would fold the shroud's top and inner faces onto each other)
    band = 0.015; Vk = V[k]
    top = np.array([Vk[(np.abs(Vk[:, 0] - x) < 0.002) & (np.abs(Vk[:, 2] - z) < 0.004), 1].max() for x, z in Vk[:, [0, 2]]])
    y0 = lim - band; sq = (top > lim) & (Vk[:, 1] > y0)
    t = (Vk[sq, 1] - y0[sq]) / np.maximum(top[sq] - y0[sq], 1e-6)
    V[k[sq], 1] = y0[sq] + t * band
    hi = sq & (start[k, 1] - V[k, 1] > 1e-7); moved = np.zeros(len(V), bool); moved[k[hi]] = True
    drop = start[:, 1] - V[:, 1]
    out = shroud.copy(); out.vertices = V
    return out, dict(vertices_moved=int(moved.sum()), max_drop_mm=round(1000 * float(drop.max()), 1))


def _add(parts, name, m, material):
    out = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), vertex_normals=np.asarray(m.vertex_normals), process=False)
    out.visual = trimesh.visual.TextureVisuals(material=material); out.metadata['source'] = 'curve'
    parts[name] = geom.Part(name, out)
