"""Panel features built from the host surface they sit on (general: no vehicle names, coordinates or sizes).

Owner directive 2026-11-05 (C7 rejection, items B, D, E): scoops, vents and mounting feet must be real
three-dimensional geometry that shares its boundary with the panel it sits on. Each feature here takes its base from
the host surface itself (ray-cast samples), so it can neither float above the host nor leave a pocket under it.

raise_panel   a raised section of a closed panel (a cowl bulge): the panel's own top-skin vertices move up by a
              smooth height field, through the fold-safe move (deform.displace). Nothing is added; the outline stays.
tunnel        a hooded opening (scoop, gill vent): a closed shell with a rounded n-shaped section whose two wall feet
              are sampled from the host surface, open at one end and closed at the other, plus a mesh plate inside.
foot          a mounting foot: its contact face is sampled from the host surface (door skin) over a footprint, its
              outer face is that surface offset by the foot's thickness, so foot and host share one contact surface.
"""
import os, sys
import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deform import displace
import parts as P


def _down(ray, x, z, y0=3.0, ymin=-1e9):
    """height of the host's top surface under (x, z), or None"""
    loc, _, _ = ray.intersects_location([[x, y0, z]], [[0, -1, 0]])
    loc = loc[loc[:, 1] > ymin] if len(loc) else loc
    return float(loc[:, 1].max()) if len(loc) else None


def raise_panel(panel, height, up_dot=0.3, rings=3):
    """panel: welded closed trimesh. height(V) -> (n,) lift in metres for each vertex position. Only vertices of the
    top skin (vertex normal . up > up_dot) move. Returns (new panel, log)."""
    V = np.asarray(panel.vertices, float)
    vn = np.asarray(trimesh.Trimesh(V, panel.faces, process=False).vertex_normals)
    top = vn[:, 1] > up_dot
    D = np.zeros_like(V); D[top, 1] = height(V[top])
    out, lg = displace(panel, D, rings=rings)
    lg.update(top_vertices=int(top.sum()), largest_lift_m=round(float(D[:, 1].max()), 4))
    return out, lg


def tunnel(host, origin, axis, length, half_width, height, wall=0.008, sink=0.003, n_len=14, n_sec=24, power=6,
           plate_at=None, plate_t=0.003, plate_lift=0.001):
    """host: trimesh the feature sits on (its top surface is sampled straight down).
    origin: (x, z) of the opening's centre on the host; axis: (dx, dz) from the opening into the tunnel (horizontal).
    height(s) -> outer height above the host at s in [0, 1] (0 = opening). wall: shell thickness.
    plate_lift: the mesh plate stands this far above the host (it touches the shell walls, not the host).
    The two wall feet follow the host surface, sunk by `sink` so no gap shows. Returns (shell, plate or None)."""
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(host)
    a = np.array([axis[0], 0.0, axis[1]], float); a /= np.linalg.norm(a)
    b = np.cross([0, 1, 0], a); b /= np.linalg.norm(b)                    # lateral
    o = np.array([origin[0], 0.0, origin[1]], float)
    S = np.linspace(0, 1, n_len); T = np.linspace(0, np.pi, n_sec)
    c, s_ = np.cos(T), np.sin(T)
    ex = np.sign(c) * np.abs(c) ** (2 / power); ey = np.abs(s_) ** (2 / power)   # superellipse: near-vertical walls, rounded top
    def ring(si, w, h):
        pts = []
        for u, v in zip(ex * w, ey * h):
            p = o + a * (si * length) + b * u
            y0 = _down(ray, p[0], p[2]); y0 = y0 if y0 is not None else 0.0
            pts.append([p[0], y0 + v - (sink if v < 1e-9 else 0.0), p[2]])   # wall feet sunk into the host
        return pts
    top = np.array([ring(si, half_width, height(si)) for si in S])
    bot = np.array([ring(si, half_width - wall, max(height(si) - wall, 0.002)) for si in S])
    shell = P.slab(top, bot); shell.fix_normals()
    plate = None
    if plate_at is not None:
        # a filled n-shaped plate as a grid (columns across, rows from the host up to the shell's inner profile), front
        # and back sheets plate_t apart: it follows the host across its width without folding on a sloped flank
        si = plate_at; hh = max(height(si) - wall, 0.004); w = half_width - wall
        p0 = o + a * (si * length); U = np.linspace(-1, 1, 21); Tt = np.linspace(0, 1, 5)
        prof = (1 - np.abs(U) ** power) ** (1 / power)
        front = np.zeros((len(Tt), len(U), 3))
        for j, (u, pr) in enumerate(zip(U, prof)):
            c = p0 + b * (u * w); y0 = _down(ray, c[0], c[2]); y0 = (y0 if y0 is not None else 0.0) + plate_lift
            for i, t in enumerate(Tt):
                front[i, j] = [c[0], y0 + t * max(hh * pr - plate_lift, 0.0005), c[2]]
        back = front + a * plate_t
        plate = P.slab(front, back); plate.fix_normals()
    return shell, plate


def foot(host, centre, outward, up, half_w, half_h, thick, n=10, gap=0.0005, crown=0.3, taper=0.0):
    """mounting foot on a side surface. centre: point near the host; outward: unit vector away from the host;
    up: unit vector along the footprint's height. The contact face is the host surface (ray-cast inward along
    -outward from outside), minus `gap`; the outer face is offset by thick * (1 - crown * r^2), r = distance from the
    footprint centre (a slightly domed pad). taper narrows the footprint toward its top (a sail-shaped pad: 0.5 = half
    as wide at the top). Returns (foot mesh, log)."""
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(host)
    w = np.asarray(outward, float); w /= np.linalg.norm(w); u = np.asarray(up, float); u -= w * (u @ w); u /= np.linalg.norm(u)
    l = np.cross(u, w)
    A = np.linspace(-1, 1, n); inner = np.zeros((n, n, 3)); outer = np.zeros((n, n, 3)); miss = 0; depth = []
    for i, p in enumerate(A):
        for j, q in enumerate(A):
            c = np.asarray(centre, float) + l * p * half_w * (1 - taper * (q + 1) / 2) + u * q * half_h
            loc, _, _ = ray.intersects_location([c + w * 0.3], [-w])
            if len(loc):
                k = np.argmax(loc @ w); hit = loc[k]                       # the outermost surface along the ray
            else:
                hit = c; miss += 1
            depth.append(float((hit - c) @ w))
            inner[i, j] = c                                                # footprint point; depth set below
    # a pad is one smooth part: where the samples land on different surfaces (door skin, frame, recessed glass) the
    # contact face follows their smoothed upper envelope, so it rests on the outermost surface and never zig-zags
    from scipy.ndimage import maximum_filter, gaussian_filter
    Dg = np.array(depth).reshape(n, n)
    Dg = gaussian_filter(maximum_filter(Dg, size=3, mode='nearest'), 1.0, mode='nearest')
    for i, p in enumerate(A):
        for j, q in enumerate(A):
            r2 = min(1.0, p * p + q * q); c = inner[i, j].copy()
            inner[i, j] = c + w * (Dg[i, j] - gap)
            outer[i, j] = c + w * (Dg[i, j] + thick * (1 - crown * r2))
    m = P.slab(outer, inner); m.fix_normals()
    return m, dict(samples=n * n, missed=miss, contact_spread_mm=round(1000 * (max(depth) - min(depth)), 1))
