"""F-350 Candidate C7 from the C6 file (owner brief 2026-11-04 21:42Z). Every change is a general operation from
engine/apprentice applied to a region the Apprentice located on C6; nothing is rebuilt from scratch and no part outside
the change set is touched (checked by MF-R013 against C6).
usage: python engine/hardsurface/f350_c7.py C6.glb C7.glb changes.json"""
import sys, os, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from engine.apprentice import geom
from engine.apprentice.geom import refine, with_material, first_hits, scene_mesh


def snap_to_ceiling(parts, name, region, maxgap=0.08, clear=0.0015, fade=0.04):
    """close a slot above a lower panel: raise the panel's top vertices in `region` (xz box) to just under the nearest
    surface above them (another part), so the two share one interface line instead of leaving a see-through gap.
    Where no surface is directly above, the ceiling of the nearest vertex that has one is used. Refined first so the
    panel can follow; changes fade out over `fade` outside the region."""
    P = parts[name]; others = {k: v for k, v in parts.items() if geom.group_of(k) != geom.group_of(name)}   # not its own assembly (lens over housing)
    M, _, _ = scene_mesh(others)
    (x0, x1), (z0, z1) = region
    inreg = lambda c: (c[:, 0] > x0 - fade) & (c[:, 0] < x1 + fade) & (c[:, 2] > z0 - fade) & (c[:, 2] < z1 + fade)
    m = refine(P.welded, inreg, 0.012)
    v = m.vertices.copy(); top = m.vertex_normals[:, 1] > 0.3          # upward-facing skin only: the panel keeps its thickness
    cand = np.where(inreg(v) & top)[0]
    if not len(cand): return dict(part=name, moved=0)
    # the ceiling as a smooth line along x: for each 1 cm column, the lowest surface above the panel over the region's
    # depth, median- then mean-filtered. Snapping each vertex to whatever is straight above it (the first try) made a
    # comb of spikes under louvres and lip edges.
    xs = np.arange(x0 - fade, x1 + fade + 0.005, 0.01); zs = np.linspace(z0 + 0.01, z1 - 0.01, 9)
    X, Z = np.meshgrid(xs, zs, indexing='ij'); n = X.size
    # the panel's own top in each column, then the first other surface above it
    tp, hp = first_hits(m, np.c_[X.ravel(), np.full(n, 5.0), Z.ravel()], np.tile([0, -1.0, 0], (n, 1)))
    yp = np.where(tp >= 0, hp[:, 1], np.nan)
    o = np.c_[X.ravel(), np.nan_to_num(yp, nan=-9) + 0.001, Z.ravel()]
    tri, hit = first_hits(M, o, np.tile([0, 1.0, 0], (n, 1)))
    gapc = np.where((tri >= 0) & (tp >= 0), hit[:, 1] - yp, np.nan)
    h = np.where((gapc > 0) & (gapc < maxgap), hit[:, 1], np.nan).reshape(X.shape)
    c = np.nanmin(np.where(np.isnan(h), np.inf, h), 1); c[~np.isfinite(c)] = np.nan
    good = ~np.isnan(c)
    if good.sum() < 3: return dict(part=name, moved=0)
    c = np.interp(xs, xs[good], c[good])
    from scipy.ndimage import median_filter, uniform_filter1d
    c = uniform_filter1d(median_filter(c, 5, mode='nearest'), 5, mode='nearest')
    ceil = np.interp(v[cand, 0], xs, c)
    tgt = ceil - clear
    dx = np.maximum.reduce([x0 - v[cand, 0], v[cand, 0] - x1, z0 - v[cand, 2], v[cand, 2] - z1, np.zeros(len(cand))])
    t = np.clip(1 - dx / fade, 0, 1); w = t * t * (3 - 2 * t)
    lift = np.clip(tgt - v[cand, 1], 0, maxgap) * w
    v[cand, 1] += lift
    P.set_mesh(with_material(trimesh.Trimesh(v, m.faces, process=False), P.mesh))
    return dict(part=name, op='snap_to_ceiling', region=region, moved=int((lift > 1e-4).sum()), max_lift_mm=round(float(lift.max()) * 1000, 1))


def close_behind(parts, name, xs, z, mat_from, lamp_prefix, depth=0.008, clear=0.003):
    """closing panel across an opening seen past the top of a lamp: a wall at depth z whose top follows the panel
    surface above it (sampled straight down, minus `clear`) and whose bottom tucks under the lamp top. It sits behind
    the opening, not over any existing surface (C6 used the same kind of panel under the flare)."""
    M, _, names = scene_mesh(parts)
    tops = []
    for zz in (z - 0.004, z + depth / 2, z + depth + 0.004):   # lowest skin over the panel's whole depth
        o = np.c_[xs, np.full(len(xs), 3.0), np.full(len(xs), zz)]
        t, h = first_hits(M, o, np.tile([0, -1.0, 0], (len(xs), 1))); tops.append(h[:, 1])
    top = np.min(tops, 0) - clear
    # bottom: the lamp under the body skin (the skin is a sheet with nothing below it, which is the defect)
    lamp = {k: v for k, v in parts.items() if k.startswith(lamp_prefix)}
    L, _, _ = scene_mesh(lamp)
    o2 = np.c_[xs, np.full(len(xs), 3.0), np.full(len(xs), z - 0.02)]
    t2, h2 = first_hits(L, o2, np.tile([0, -1.0, 0], (len(xs), 1)))
    bot = np.where(t2 >= 0, h2[:, 1] + 0.001, top - 0.06)     # sits on the lamp top, shares its line
    bot = np.minimum(bot, top - 0.01)
    n = len(xs); V = []
    for zz in (z, z + depth):
        V += [[x, b, zz] for x, b in zip(xs, bot)] + [[x, tp, zz] for x, tp in zip(xs, top)]
    V = np.array(V); F = []
    def q(a, b, c, d): F.extend([[a, b, c], [a, c, d]])
    for k in range(n - 1):
        f0, f1 = 0, 2 * n
        q(f0 + k, f0 + k + 1, f0 + n + k + 1, f0 + n + k)                 # front face
        q(f1 + k, f1 + n + k, f1 + n + k + 1, f1 + k + 1)                 # back face
        q(f0 + n + k, f0 + n + k + 1, f1 + n + k + 1, f1 + n + k)         # top
        q(f0 + k, f1 + k, f1 + k + 1, f0 + k + 1)                         # bottom
    q(0, n, 3 * n, 2 * n); q(n - 1, 2 * n + n - 1, 3 * n + n - 1, 2 * n - 1)   # ends
    m = trimesh.Trimesh(V, np.array(F), process=False); trimesh.repair.fix_normals(m)
    parts[name] = geom.Part(name, with_material(m, parts[mat_from].mesh))
    return dict(part=name, op='close_behind', z=z, x=[float(xs[0]), float(xs[-1])], top_y=[round(float(top.min()), 3), round(float(top.max()), 3)],
                bottom_y=[round(float(bot.min()), 3), round(float(bot.max()), 3)])


def build(src, dst, log_path):
    parts, scene = geom.load(src); log = []
    # P1: slot between the grille surround top and the hood front lip (MF-R011 see-through at x ±0.43..0.52, y 0.84)
    log.append(snap_to_ceiling(parts, 'grille_shroud_0', ((-0.66, 0.66), (-0.70, -0.60))))
    # P1: hole at the lamp / fender / body corner (MF-R011 see-through at x ±0.88..0.95, y 0.82..0.85). The body's
    # skin above the lamp wrap has no front face, so the view runs past the lamp top into the body. A closing panel
    # behind the lamp's rear edge (z -0.37) joins the lamp top to the body skin. (Raising the hidden housing instead
    # left the hole or showed a step in front of the lens.)
    for s_ in (1, -1):
        xs = s_ * np.arange(0.87, 0.966, 0.01)
        log.append(close_behind(parts, f'body_lamp_close_{"R" if s_ > 0 else "L"}', xs, -0.375, f'body_fender_close_{"R" if s_ > 0 else "L"}', f'light_head_{"R" if s_ > 0 else "L"}_'))
    geom.save(parts, scene, dst)
    json.dump(log, open(log_path, 'w'), indent=1)
    return log


if __name__ == '__main__':
    print(json.dumps(build(*sys.argv[1:4]), indent=1))
