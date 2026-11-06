"""Assemble the GT40 candidate: curve body -> region split -> wheel openings, exhaust, mirrors (booleans) -> parts.

1. The body surface F(s, u) is sampled on a symmetric grid (u and 1 - u are mirror images) and triangulated.
2. Each region level set (regions.py) is cut into the mesh exactly along phi = 0: every triangle that crosses it is
   split at the interpolated zero crossing of its edges (shared edges get the same new vertex), and the new vertices
   are moved back onto F. Region parts therefore share their boundary vertices with the paint: no gap, no overlap.
3. manifold3d booleans: wheel-arch cutters (opening + wheelhouse tub) are subtracted; exhaust tips (hollow) and door
   mirrors are united. Face ids carry the region labels through the booleans; vertex properties carry (s, u).
4. The result is split by label into named parts. The union of the body parts is one closed 2-manifold.
"""
import numpy as np, trimesh
import manifold3d as mf
from . import body as B, regions as RG, wheels as WH

LABELS = ['paint'] + list(RG.build(B.Body()).keys()) + ['wheelhouse', 'exhaust', 'mirror', 'mirror_glass']
LID = {k: i for i, k in enumerate(LABELS)}


def surface_normals(b, s, u, h=1e-4):
    Ps = b.eval(np.clip(s + h, 0, 1), u) - b.eval(np.clip(s - h, 0, 1), u)
    Pu = b.eval(s, u + h) - b.eval(s, u - h)
    n = np.cross(Pu, Ps); ln = np.linalg.norm(n, axis=-1, keepdims=True)
    return n / np.maximum(ln, 1e-12)


def grid(b, ns=360, nu=440):
    s = np.linspace(0, 1, ns + 1); u = np.arange(nu) / nu
    S, U = np.meshgrid(s, u, indexing='ij'); idx = np.arange(S.size).reshape(S.shape)
    a = idx[:-1, :]; c_ = idx[1:, :]; d = np.roll(idx[1:, :], -1, 1); e = np.roll(idx[:-1, :], -1, 1)
    # alternate the diagonal so the mesh is mirror symmetric (u -> 1 - u maps the pattern onto itself)
    j = np.arange(nu)[None, :].repeat(ns, 0); flip = (j >= nu // 2)
    t1 = np.where(flip[..., None], np.stack([a, c_, e], -1), np.stack([a, c_, d], -1))
    t2 = np.where(flip[..., None], np.stack([e, c_, d], -1), np.stack([a, d, e], -1))
    F = np.concatenate([t1.reshape(-1, 3), t2.reshape(-1, 3)])
    return np.c_[S.ravel(), U.ravel()], F


class Splitter:
    """Cut a param-space triangle mesh along phi = 0 of fields evaluated on the surface."""
    def __init__(self, b, ST, F):
        self.b, self.ST, self.F = b, ST.copy(), F.copy()
        self.P = b.eval(ST[:, 0], ST[:, 1]); self.N = surface_normals(b, ST[:, 0], ST[:, 1])

    def add_vertices(self, st):
        st = np.c_[st[:, 0], np.mod(st[:, 1], 1.0)]
        P = self.b.eval(st[:, 0], st[:, 1]); N = surface_normals(self.b, st[:, 0], st[:, 1])
        i0 = len(self.ST); self.ST = np.r_[self.ST, st]; self.P = np.r_[self.P, P]; self.N = np.r_[self.N, N]
        return np.arange(i0, i0 + len(st))

    def cut(self, phi_fn):
        ph = phi_fn(self.P, self.N)
        ph = np.where(np.abs(ph) < 1e-4, 1e-4, ph)        # no vertex exactly on the zero set
        F = self.F; sg = ph[F] > 0
        cross = sg.any(1) & ~sg.all(1)
        if not cross.any(): return
        Fc = F[cross]
        # edges that cross, with a shared new vertex each
        E = np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]])
        E = np.sort(E, 1); Ex = E[(ph[E[:, 0]] > 0) != (ph[E[:, 1]] > 0)]
        Ex = np.unique(Ex, axis=0)
        t = ph[Ex[:, 0]] / (ph[Ex[:, 0]] - ph[Ex[:, 1]])
        a, c = self.ST[Ex[:, 0]], self.ST[Ex[:, 1]]
        du = c[:, 1] - a[:, 1]; du = du - np.round(du)    # periodic u
        st = np.c_[a[:, 0] + t * (c[:, 0] - a[:, 0]), a[:, 1] + t * du]
        new = self.add_vertices(st)
        key = {(int(p), int(q)): int(n) for (p, q), n in zip(Ex, new)}
        out = []
        for tri in Fc:
            s_ = ph[tri] > 0
            k = int(np.nonzero(s_ != (s_.sum() >= 2))[0][0])      # the lone vertex (on its own side)
            i, j, l = tri[k], tri[(k + 1) % 3], tri[(k + 2) % 3]
            m1 = key[tuple(sorted((int(i), int(j))))]; m2 = key[tuple(sorted((int(i), int(l))))]
            out += [[i, m1, m2], [m1, j, l], [m1, l, m2]]
        self.F = np.r_[F[~cross], np.array(out)]


def body_mesh(b, ns=360, nu=440):
    ST, F = grid(b, ns, nu)
    sp = Splitter(b, ST, F)
    R = RG.build(b)
    for name, fn in R.items(): sp.cut(fn)
    # labels at triangle centroids (in 3D, then re-evaluated)
    st_c = sp.ST[sp.F].mean(1)
    du = sp.ST[sp.F][:, :, 1]; wrap = (du.max(1) - du.min(1)) > 0.5      # triangles across u = 0
    st_c[wrap, 1] = np.mod(np.where(du[wrap] < 0.5, du[wrap] + 1, du[wrap]).mean(1), 1)
    Pc = b.eval(st_c[:, 0], st_c[:, 1]); Nc = surface_normals(b, st_c[:, 0], st_c[:, 1])
    lab = np.zeros(len(sp.F), int)
    for name, fn in R.items(): lab[fn(Pc, Nc) < 0] = LID[name]
    m = trimesh.Trimesh(sp.P, sp.F, process=False)
    return m, lab, sp.ST, sp.N


def weld(m, lab, st, tol=1e-6):
    """Merge coincident vertices (seam u=0, poles), drop degenerate faces. Returns mesh, labels, vertex (s,u)."""
    V = m.vertices; q = np.round(V / tol).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    F = inv.ravel()[m.faces]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    mm = trimesh.Trimesh(V[first], F[ok], process=False)
    area_ok = mm.area_faces > 1e-10
    mm.update_faces(area_ok)
    return mm, lab[ok][area_ok], st[first]


# ---------------------------------------------------------------------------------------------------- booleans --
def to_manifold(m, lab, props):
    vp = np.c_[m.vertices, props].astype(np.float32)
    mesh = mf.Mesh(vert_properties=vp, tri_verts=m.faces.astype(np.uint32), face_id=lab.astype(np.uint32))
    out = mf.Manifold(mesh)
    if out.status() != mf.Error.NoError: raise RuntimeError(f'manifold: {out.status()}')
    return out


def labelled(man_mesh_fn, label, nprop):
    """Wrap a manifold3d primitive so it carries a face label and dummy (s, u) properties."""
    m = man_mesh_fn.to_mesh(); V = np.asarray(m.vert_properties)[:, :3]
    T = np.asarray(m.tri_verts)
    tm = trimesh.Trimesh(V, T, process=False)
    return to_manifold(tm, np.full(len(T), LID[label]), np.full((len(V), nprop), -1.0))


def in_wheel_opening(P, margin=1.5):
    """True for body points (inches) inside a wheel-arch cutter (grown by margin): removed or tyre-adjacent."""
    out = np.zeros(len(P), bool)
    for sp in WH.specs().values():
        c = sp['center']; Ra = sp['od'] / 2 + 1.6 + margin; y_in = abs(c[1]) - sp['width'] / 2 - 1.4 - margin; zc = c[2] + 0.6
        dx, dz = P[:, 0] - c[0], P[:, 2] - zc
        out |= (np.sign(P[:, 1]) == np.sign(c[1])) & (np.abs(P[:, 1]) > y_in) & ((dx ** 2 + dz ** 2 < Ra ** 2) | ((np.abs(dx) < Ra) & (dz < 0)))
    return out


def wheel_cutter(sp, side):
    """Arch opening + wheelhouse tub for one wheel: circle of radius Ra above the hub, box below, from y_in outward."""
    c = sp['center']; R = sp['od'] / 2; Ra = R + 1.6; y_in = abs(c[1]) - sp['width'] / 2 - 1.4
    zc = c[2] + 0.6
    cyl = mf.Manifold.cylinder(height=40.0, radius_low=Ra, circular_segments=128).rotate([-90, 0, 0])   # along +y
    box = mf.Manifold.cube([2 * Ra, 40.0, zc + 10.0]).translate([-Ra, 0, -(zc + 10.0)])
    tub = (cyl + box).translate([c[0], y_in, zc])
    if side < 0: tub = tub.mirror([0, 1, 0])
    return tub


def assemble(b, ns=360, nu=440, log=print):
    m, lab, st, N = body_mesh(b, ns, nu)
    m, lab, st = weld(m, lab, st)
    log(f'body surface: {len(m.faces)} faces, watertight={m.is_watertight}, winding={m.is_winding_consistent}')
    if m.volume < 0: m.invert()
    body = to_manifold(m, lab, st)
    # wheel openings
    cut = None
    for k, sp in WH.specs().items():
        t = labelled(wheel_cutter(sp, sp['outward']), 'wheelhouse', 2)
        cut = t if cut is None else cut + t
    body = body - cut
    # exhaust tips: two 1.9 in pipes, hollow 3 in deep, protruding 2 in from the tail panel
    xt = b.x_tail
    for yy in (-2.6, 2.6):
        pipe = mf.Manifold.cylinder(height=7.5, radius_low=1.9, circular_segments=48).rotate([0, -90, 0]).translate([xt + 5.5, yy, 18.6])
        bore = mf.Manifold.cylinder(height=3.2, radius_low=1.55, circular_segments=48).rotate([0, -90, 0]).translate([xt + 1.1, yy, 18.6])
        body = body + labelled(pipe, 'exhaust', 2) - labelled(bore, 'exhaust', 2)
    # door mirrors. G1/G2: bullet mirror on a tall stalk on the front fender. G3: small bullet mirror on a short stem on
    # the door top, beside the windshield base (as in the photos).
    g3 = getattr(b, 'g3', False)
    for sgn in (1, -1):
        if g3:
            # oval housing facing rearwards on a low streamlined foot that blends into the door top (no post)
            head = mf.Manifold.sphere(1.0, 24).scale([1.4, 2.1, 1.25]).translate([23.6, sgn * 29.8, 32.4])
            foot = mf.Manifold.hull(mf.Manifold.sphere(1.0, 16).scale([1.7, 0.9, 0.8]).translate([24.0, sgn * 28.4, 30.1])
                                   + mf.Manifold.sphere(1.0, 16).scale([0.9, 0.7, 0.5]).translate([23.7, sgn * 29.5, 31.6]))
            stalk = foot
            face = (mf.Manifold.cylinder(height=0.8, radius_low=1.0, circular_segments=24).rotate([0, -90, 0])
                    .scale([1.0, 1.65, 0.92]).translate([22.55, sgn * 29.8, 32.4]))
        else:
            head = mf.Manifold.sphere(1.0, 48).scale([2.9, 1.9, 1.9]).translate([33.5, sgn * 28.6, 34.6])
            stalk = mf.Manifold.cylinder(height=11.5, radius_low=0.45, circular_segments=24).translate([34.3, sgn * 27.9, 24.0])
            face = mf.Manifold.cylinder(height=0.8, radius_low=1.65, circular_segments=48).rotate([0, -90, 0]).translate([31.0, sgn * 28.6, 34.6])
        body = body + labelled(head, 'mirror', 2) + labelled(stalk, 'mirror', 2)
        body = body - labelled(face, 'mirror_glass', 2)
    out = body.to_mesh()
    V = np.asarray(out.vert_properties); T = np.asarray(out.tri_verts).astype(np.int64)
    fid = np.asarray(out.face_id).astype(int)
    full = trimesh.Trimesh(V[:, :3], T, process=False)
    log(f'after booleans: {len(T)} faces, watertight={full.is_watertight}, status={body.status()}')
    return full, fid, V[:, 3:5]


def parts(full, fid, st):
    """Split the closed body into named parts (sharing boundary vertices)."""
    out = {}
    for name, i in LID.items():
        sel = fid == i
        if not sel.any(): continue
        p = RG.PART_OF.get(name, name)
        out.setdefault(p, []).append(np.nonzero(sel)[0])
    res = {}
    for p, idx in out.items():
        f = np.concatenate(idx); used = np.unique(full.faces[f]); remap = -np.ones(len(full.vertices), int); remap[used] = np.arange(len(used))
        res[p] = dict(vertices=full.vertices[used], faces=remap[full.faces[f]], st=st[used], global_vid=used, faces_global=f)
    return res
