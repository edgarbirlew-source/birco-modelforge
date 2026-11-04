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


def build(src, dst, log_path):
    parts, scene = geom.load(src); log = []
    # P1: slot between the grille surround top and the hood front lip (MF-R011 see-through at x ±0.43..0.52, y 0.84)
    log.append(snap_to_ceiling(parts, 'grille_shroud_0', ((-0.66, 0.66), (-0.70, -0.60))))
    # P1: hole at the lamp / fender / body corner (x ±0.88..0.95, y 0.82..0.85): raising the hidden housing behind the
    # lens did not close it and in front of the lens it showed as a new step, so it is left for a fender-corner rebuild.
    geom.save(parts, scene, dst)
    json.dump(log, open(log_path, 'w'), indent=1)
    return log


if __name__ == '__main__':
    print(json.dumps(build(*sys.argv[1:4]), indent=1))
