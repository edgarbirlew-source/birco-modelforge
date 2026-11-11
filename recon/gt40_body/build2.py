"""G2 assembly: body (shared G1 machinery on the G2 cross-section body), cabin interior, geometric wheels, LODs.

Interior (so the tinted glass can be see-through): one closed dark solid made of
  * the cabin liner: the painted cabin surface (doors, roof, pillars, bulkheads; NOT the glass) offset 0.5 in inward
    and given a 0.3 in wall, so through a window you see a dark trimmed interior instead of the back of the paint;
  * floor tub, two bucket seats, dash and steering wheel (simple solids).
It sits 0.5 in or more inside the body everywhere (gap checked by the overlap gate).
"""
import numpy as np, trimesh
import manifold3d as mf
from . import build, regions as RG, wheels as WH

LOD_LEVELS = {0: dict(ns=170, nu=150, wheel_seg=36), 1: dict(ns=110, nu=96, wheel_seg=24), 2: dict(ns=64, nu=56, wheel_seg=16)}
CABIN = dict(x0=-14.5, x1=29.5, z0=0.0)        # cabin liner box (inches)


def _solid_from_patch(V, F, N, wall):
    """Thicken an open surface patch (V, F with outward normals N) inward by `wall` into a closed solid."""
    m = trimesh.Trimesh(V, F, process=False)
    E = m.edges_sorted; u, c = np.unique(E, axis=0, return_counts=True); bnd = u[c == 1]
    n = len(V); V2 = V - N * wall
    Fo = F[:, ::-1]                          # liner faces point INTO the cabin (towards the viewer through the glass)
    Fi = F + n
    # side walls along the boundary, oriented consistently with Fo
    fe = {}
    for f in Fo:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): fe[(a, b)] = True
    side = []
    for a, b in bnd:
        if (a, b) not in fe: a, b = b, a
        side += [[b, a, a + n], [b, a + n, b + n]]
    out = trimesh.Trimesh(np.r_[V, V2], np.r_[Fo, Fi, np.array(side, int).reshape(-1, 3)], process=False)
    out.merge_vertices(); out.update_faces(out.nondegenerate_faces()); out.remove_unreferenced_vertices()
    if out.volume < 0: out.invert()
    return out


def liner(b, ns, nu, offset=0.5, wall=0.3):
    m, lab, st, N = build.body_mesh(b, ns, nu)
    m, lab, st = build.weld(m, lab, st)
    Nv = build.surface_normals(b, st[:, 0], st[:, 1])
    C = m.triangles_center
    sel = (lab == 0) & (C[:, 0] > CABIN['x0']) & (C[:, 0] < CABIN['x1']) & (C[:, 2] > CABIN['z0'])
    used = np.unique(m.faces[sel]); remap = -np.ones(len(m.vertices), int); remap[used] = np.arange(len(used))
    V = m.vertices[used] - Nv[used] * offset; F = remap[m.faces[sel]]
    # keep the largest connected patch (the cabin), drop stray slivers
    pm = trimesh.Trimesh(V, F, process=False); comps = pm.split(only_watertight=False)
    big = max(comps, key=lambda q: q.area)
    # map the largest patch back to the vertex list
    kd = {tuple(np.round(v, 6)): i for i, v in enumerate(V)}
    idx = np.array([kd[tuple(np.round(v, 6))] for v in big.vertices])
    Fb = idx[big.faces]
    used2 = np.unique(Fb); r2 = -np.ones(len(V), int); r2[used2] = np.arange(len(used2))
    return _solid_from_patch(V[used2], r2[Fb], Nv[used][used2], wall)


def furniture(b, seg=16, rollbar=False):
    """Floor-standing cabin furniture. Seats stand on the liner floor; the dash reaches the liner side walls; the
    steering column runs into the dash, so the interior is one connected solid."""
    zf = float(b.g['zb'](0.0)) + 0.5                                   # liner floor (top of the 0.3 in wall ~ +0.8)
    parts = []
    for sy in (-1, 1):
        cy = sy * 10.5
        parts.append(mf.Manifold.cube([13.0, 15.0, 3.6]).translate([-10.0, cy - 7.5, zf]))               # cushion
        parts.append(mf.Manifold.cube([3.0, 15.0, 19.0]).translate([-1.5, -7.5, 0.0]).rotate([0, -22, 0]).translate([-10.5, cy, zf + 1.0]))
    # dash: as wide as the cabin at its station (body half-width minus the liner offset, so it meets the liner wall)
    H = b.half_section(np.array([20.5, 23.0, 25.5]))
    yb = min(float(h[(h[:, 1] > 19.5) & (h[:, 1] < 25.5), 0].min()) for h in H) - 0.65
    parts.append(mf.Manifold.cube([5.0, 2 * yb, 6.0]).translate([20.5, -yb, 19.5]))
    ring = mf.Manifold.cylinder(height=0.8, radius_low=7.0, circular_segments=seg) - mf.Manifold.cylinder(height=0.8, radius_low=6.2, circular_segments=seg)
    spoke = mf.Manifold.cube([13.0, 0.8, 0.8]).translate([-6.5, -0.4, 0.0])
    col = mf.Manifold.cylinder(height=8.5, radius_low=0.6, circular_segments=8)
    for p in (ring + spoke, col):
        parts.append(p.rotate([0, 115, 0]).translate([15.5, 10.5, 24.0]))
    if rollbar:   # G4: hoop behind the seats (two posts on the floor and a top tube)
        r = 0.7; xh = -14.0; yh = 15.5; zt = 34.4
        for sy in (-1, 1):
            parts.append(mf.Manifold.cylinder(height=zt - zf, radius_low=r, circular_segments=max(seg // 2, 8)).translate([xh, sy * yh, zf]))
            parts.append(mf.Manifold.sphere(r, max(seg // 2, 8)).translate([xh, sy * yh, zt]))
        parts.append(mf.Manifold.cylinder(height=2 * yh, radius_low=r, circular_segments=max(seg // 2, 8)).rotate([-90, 0, 0]).translate([xh, -yh, zt]))
    out = parts[0]
    for p in parts[1:]: out = out + p
    return out


def interior(b, ns, nu, seg=16, rollbar=False):
    L = liner(b, ns, nu)
    lm = mf.Manifold(mf.Mesh(vert_properties=L.vertices.astype(np.float32), tri_verts=L.faces.astype(np.uint32)))
    if lm.status() != mf.Error.NoError: raise RuntimeError(f'liner not manifold: {lm.status()}')
    tot = lm + furniture(b, seg, rollbar)
    o = tot.to_mesh(); m = trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=False)
    return m


def assemble(b, lod=0, log=print):
    p = LOD_LEVELS[lod]
    full, fid, st = build.assemble(b, ns=p['ns'], nu=p['nu'], log=log)
    P = build.parts(full, fid, st)
    g4 = getattr(b, 'g4', False)
    inner = interior(b, max(p['ns'] // 2, 40), max(p['nu'] // 2, 40), seg=max(p['wheel_seg'] // 2, 8), rollbar=g4)
    specs = getattr(b, 'wheel_specs', None) or WH.specs()
    W = {k: WH.wheel_solid(sp, p['wheel_seg'], spinner=g4) for k, sp in specs.items()}
    return full, fid, st, P, inner, W


def tri_count(full, inner, W):
    return {'body': int(len(full.faces)), 'interior': int(len(inner.faces)), 'wheels': int(sum(len(w[0].faces) for w in W.values())),
            'total': int(len(full.faces) + len(inner.faces) + sum(len(w[0].faces) for w in W.values()))}
