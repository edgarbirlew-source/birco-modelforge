"""Closed, blended cactus bodies from signed distance fields (2026-11-28, Edgar: "Cacti need to be closed up and fix intersections").

Every stem (trunk, arm, barrel body) is a ribbed tube along a spline with rounded ends; pads are lumpy ellipsoids.
All the pieces of one plant are joined with a smooth union, so arms grow out of the trunk with a real fillet
instead of two meshes poking through each other, and the whole body is one closed (watertight) surface.
Meshed with narrow-band marching cubes, then simplified per LOD.
"""
import math
import numpy as np
from skimage.measure import marching_cubes
import trimesh
import fast_simplification
from scnlib import spline, vnoise3


def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def _nrm(v):
    return v / max(np.linalg.norm(v), 1e-12)


class Stem:
    """ribbed stem. path/radii = control points; ribs, depth (groove depth as a fraction of radius), sharp (crest shape),
    wander (rib twist), bulge (lumps and growth constrictions), fade (ribs grow in over this length from the start:
    arms leave the trunk smooth), tipfade (ribs fade out over the rounded tip)."""
    def __init__(self, path, radii, ribs, depth=.2, sharp=.75, wander=.25, bulge=.05, seed=0, fade=0.0, per_m=14):
        path = [np.asarray(p, float) for p in path]
        ln = sum(np.linalg.norm(path[i + 1] - path[i]) for i in range(len(path) - 1))
        n = max(8, int(ln * per_m))
        S, R = spline(path, radii, n)
        self.S = np.array(S); self.R = np.array(R)
        T = np.gradient(self.S, axis=0); T = T / np.linalg.norm(T, axis=1, keepdims=True)
        X = np.zeros_like(self.S); Y = np.zeros_like(self.S)
        x0 = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0]); x0 = _nrm(x0)
        for i in range(n):  # parallel transport frames: no twisting ribs
            x0 = _nrm(x0 - T[i] * np.dot(x0, T[i])); X[i] = x0; Y[i] = np.cross(T[i], x0)
        self.T, self.X, self.Y = T, X, Y
        self.cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.S, axis=0), axis=1))])
        self.len = self.cum[-1]
        self.ribs, self.depth, self.sharp, self.wander, self.bulge, self.seed, self.fade = ribs, depth, sharp, wander, bulge, seed, fade
        self.lo = self.S.min(0) - self.R.max() * 1.3; self.hi = self.S.max(0) + self.R.max() * 1.3

    def near(self, lo, hi):
        return np.all(self.hi >= lo) and np.all(self.lo <= hi)

    def segd(self, c):
        A = self.S[:-1]; AB = self.S[1:] - A; t = np.clip(((c - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-12), 0, 1)
        return np.linalg.norm(c - (A + AB * t[:, None]), axis=1)

    def bound(self, c):
        return float((self.segd(c) - self.R[:-1] * 1.35).min())

    def tw(self, cum):
        return self.wander * (vnoise3(np.stack([cum * .45, np.full_like(cum, self.seed * 1.7), np.zeros_like(cum)], 1), self.seed) - .5)

    def eval(self, P, ball=None):
        """-> d, prof (0 groove .. 1 crest), cum (along), tip (0..1 how far onto the rounded end cap), ang
        ball = (centre, radius) of the points: only segments that can be nearest are searched"""
        A = self.S[:-1]; B = self.S[1:]; AB = B - A; l2 = np.maximum((AB * AB).sum(1), 1e-12)
        idx = np.arange(len(A))
        if ball is not None:
            sd = self.segd(ball[0]); lim = sd.min() + 2 * ball[1] + .05
            idx = idx[sd <= lim]
        best = np.full(len(P), 1e9); bi = np.zeros(len(P), int); bt = np.zeros(len(P))
        for s0 in range(0, len(idx), 16):  # chunks of segments keep memory small
            ii = idx[s0:s0 + 16]; s = 0
            a, ab, ll = A[ii], AB[ii], l2[ii]
            PA = P[:, None, :] - a[None]
            t = np.clip((PA * ab[None]).sum(2) / ll[None], 0, 1)
            D = ((PA - t[..., None] * ab[None]) ** 2).sum(2)
            k = D.argmin(1); dk = D[np.arange(len(P)), k]
            m = dk < best; best[m] = dk[m]; bi[m] = ii[k[m]]; bt[m] = t[np.arange(len(P)), k][m]
        t = bt[:, None]
        c = A[bi] + AB[bi] * t
        r = self.R[bi] + (self.R[bi + 1] - self.R[bi]) * bt
        X = self.X[bi] * (1 - t) + self.X[bi + 1] * t; Y = self.Y[bi] * (1 - t) + self.Y[bi + 1] * t
        cum = self.cum[bi] + (self.cum[bi + 1] - self.cum[bi]) * bt
        v = P - c; dist = np.sqrt(best)
        a = np.arctan2((v * Y).sum(1), (v * X).sum(1))
        # how far onto the end caps (start cap buried in the ground or in the trunk, tip cap is the dome)
        along_end = (v * self.T[-1]).sum(1) * (bi == len(A) - 1) * (bt >= 1)
        tip = np.clip(along_end / np.maximum(r, 1e-6), 0, 1)
        tw = self.tw(cum)
        w = .5 + .5 * np.cos(self.ribs * (a - tw))
        prof = w ** self.sharp
        fd = np.ones_like(cum)
        if self.fade:
            u = np.clip(cum / self.fade, 0, 1); fd = u * u * (3 - 2 * u)
        fd = fd * (1 - tip) ** 1.5
        bump = 1 + self.bulge * (vnoise3(np.stack([np.cos(a) * 2 + cum * .7, np.sin(a) * 2, cum * 1.3], 1), self.seed + 5) - .5) * 2
        constr = 1 - self.bulge * .6 * np.maximum(0, np.sin(cum * 2.1 + self.seed)) ** 8
        rr = r * (1 - self.depth * fd * (1 - prof)) * bump * constr
        return dist - rr, prof * fd + .5 * (1 - fd), cum, tip, a

    def crest_points(self, spacing, start, rng, end_gap=None, dome=False):
        """analytic points on the rib crests: (pos, normal, tangent, cum)"""
        out = []; end_gap = self.R[-1] * .6 if end_gap is None else end_gap
        for j in range(self.ribs):
            cm = start + rng() * spacing
            while cm < self.len - end_gap:
                i = min(len(self.cum) - 2, int(np.searchsorted(self.cum, cm) - 1)); i = max(i, 0)
                t = (cm - self.cum[i]) / max(self.cum[i + 1] - self.cum[i], 1e-9)
                c = self.S[i] + (self.S[i + 1] - self.S[i]) * t; r = self.R[i] + (self.R[i + 1] - self.R[i]) * t
                X = _nrm(self.X[i] * (1 - t) + self.X[i + 1] * t); Y = _nrm(self.Y[i] * (1 - t) + self.Y[i + 1] * t); T = self.T[i]
                tw = self.tw(np.array([cm]))[0]; a = tw + j / self.ribs * 2 * math.pi
                d = X * math.cos(a) + Y * math.sin(a)
                p = c + d * r * 1.2  # outside the crest; snapped onto the real surface by the caller
                out.append((p, d, T, cm))
                cm += spacing * (.85 + rng() * .3)
        if dome:  # the rows carry on over the rounded tip, thinning out towards the apex
            c = self.S[-1]; r = self.R[-1]; T = self.T[-1]; X = self.X[-1]; Y = self.Y[-1]; tw = self.tw(np.array([self.len]))[0]
            for j in range(self.ribs):
                a = tw + j / self.ribs * 2 * math.pi; d = X * math.cos(a) + Y * math.sin(a)
                for k, e in enumerate((.35, .75, 1.1)):
                    if k == 2 and j % 2: continue
                    dirv = d * math.cos(e) + T * math.sin(e)
                    out.append((c + dirv * r * 1.2, dirv, T, self.len + e * r))
        return out


class Pad:
    """prickly-pear pad: lumpy flattened ellipsoid (centre c, rotation M, half sizes S)"""
    def __init__(self, c, M, S, seed=0):
        self.c, self.M, self.S, self.seed = np.asarray(c, float), np.asarray(M, float), np.asarray(S, float), seed
        rad = float(self.S.max()) * 1.2; self.lo = self.c - rad; self.hi = self.c + rad

    def near(self, lo, hi):
        return np.all(self.hi >= lo) and np.all(self.lo <= hi)

    def bound(self, c):
        return float(np.linalg.norm(c - self.c) - self.S.max() * 1.2)

    def eval(self, P, ball=None):
        q = (P - self.c) @ self.M
        k0 = np.linalg.norm(q / self.S, axis=1); k1 = np.linalg.norm(q / (self.S * self.S), axis=1)
        d = k0 * (k0 - 1) / np.maximum(k1, 1e-9)
        d = d - (vnoise3(q * 3 + self.seed * 3.1, self.seed) - .5) * self.S[2] * .5
        face = np.abs(q[:, 2]) / self.S[2]
        return d, .5 + .5 * np.clip(q[:, 1] / self.S[1], -1, 1), np.zeros(len(P)), face, np.zeros(len(P))


def closed(m):
    """remove the zero-volume fins (back-to-back duplicate faces) a simplifier can leave, then close any hole"""
    for _ in range(3):
        key = np.sort(m.faces, axis=1)
        _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        keep = cnt[inv.ravel()] == 1
        if keep.all(): break
        m = trimesh.Trimesh(m.vertices, m.faces[keep], process=False); m.remove_unreferenced_vertices()
    if not m.is_watertight:
        trimesh.repair.fill_holes(m)
    trimesh.repair.fix_normals(m)
    return m


class Body:
    def __init__(self, voxel=.02, k=.1):
        self.items = []; self.h = voxel; self.k = k

    def add(self, it, group=0):
        self.items.append((it, group)); return it

    def field(self, P, ball=None, labels=False):
        d = np.full(len(P), 1e3); lab = np.full(len(P), -1); best = np.full(len(P), 1e3)
        extra = {}
        if ball is None and len(P) < 4096:
            c = P.mean(0); ball = (c, float(np.linalg.norm(P - c, axis=1).max()) + 1e-6)
        for i, (it, g) in enumerate(self.items):
            if ball is not None and it.bound(ball[0]) > ball[1] + self.k + .05: continue
            di, prof, cum, tip, a = it.eval(P, ball)
            d = smin(d, di, self.k)
            if labels:
                m = di < best; best[m] = di[m]; lab[m] = i
                for nm, val in (('prof', prof), ('cum', cum), ('tip', tip)):
                    extra.setdefault(nm, np.zeros(len(P)))[m] = val[m]
        if labels: return d, lab, extra
        return d

    def mesh(self, B=24):
        lo = np.min([it.lo for it, _ in self.items], 0) - .1; hi = np.max([it.hi for it, _ in self.items], 0) + .1
        h = self.h; nb = np.ceil((hi - lo) / (h * B)).astype(int)
        Vs, Fs, off = [], [], 0
        for bi in range(nb[0]):
            for bj in range(nb[1]):
                for bk in range(nb[2]):
                    o = lo + np.array([bi, bj, bk]) * h * B; e = o + h * B; ctr = (o + e) / 2; half = h * B * .867
                    if min(it.bound(ctr) for it, _ in self.items) > half + self.k: continue
                    g = np.arange(B + 1) * h
                    X, Y, Z = np.meshgrid(o[0] + g, o[1] + g, o[2] + g, indexing='ij')
                    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
                    d = self.field(P, (ctr, half)).reshape(B + 1, B + 1, B + 1)
                    if d.min() > 0 or d.max() < 0: continue
                    v, f, _, _ = marching_cubes(d, 0.0, spacing=(h, h, h))
                    Vs.append(v + o); Fs.append(f + off); off += len(v)
        m = trimesh.Trimesh(np.vstack(Vs), np.vstack(Fs), process=False)
        m.merge_vertices(digits_vertex=5); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
        c = m.triangles_center[:300]; nn = m.face_normals[:300]
        if np.mean(self.field(c + nn * h * .5) - self.field(c - nn * h * .5)) < 0: m.invert()
        # keep only the main closed piece(s): drop marching-cubes crumbs
        parts = m.split(only_watertight=False)
        if len(parts) > 1:
            big = max(len(p.faces) for p in parts)
            m = trimesh.util.concatenate([p for p in parts if len(p.faces) > big * .02])
        return m

    def lods(self, targets, smooth=(1, 0, 0)):
        m = self.mesh(); full = m; out = []
        src = m
        for tg, sm in zip(targets, smooth):
            best = None; m = src
            for tries, (dt, agg) in enumerate([(0, 7), (6, 7), (-6, 7), (12, 5), (-12, 5), (20, 8), (-20, 8), (30, 6)]):
                want = max(40, tg + dt); r = 1 - want / len(m.faces)
                if r > 0:
                    v2, f2 = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_reduction=float(r), agg=agg)
                    mm = trimesh.Trimesh(v2, f2, process=True)
                else:
                    mm = m.copy()
                if sm: trimesh.smoothing.filter_taubin(mm, lamb=.5, nu=-.53, iterations=sm * 3)
                mm = closed(mm)
                if best is None: best = mm
                if mm.is_watertight and mm.is_winding_consistent: best = mm; break
            out.append(best); src = best  # next LOD simplifies this one (one big jump from the raw mesh stalls)
        return out, full

    def normal(self, p):
        e = 1e-3; E = np.eye(3) * e; p = np.asarray(p, float)
        g = (self.field(p[None] + E) - self.field(p[None] - E)) / (2 * e)
        return g / max(np.linalg.norm(g), 1e-9)

    def snap(self, p, n, it=10, grad=True):
        """move a point onto the zero surface of the whole body: first along n, then along the field gradient"""
        p = np.asarray(p, float).copy(); e = 1e-3; E = np.eye(3) * e
        for i in range(it):
            d = self.field(p[None])[0]
            if abs(d) < 5e-4: break
            if i < 3 or not grad: p = p - n * d; continue
            g = (self.field(p[None] + E) - self.field(p[None] - E)) / (2 * e); gg = max(float(g @ g), 1e-6)
            p = p - g * d / gg
        return p, self.field(p[None])[0]


def onmesh(mesh, q, n, reach=.4):
    """the point where the ray from q + n*reach going -n first meets this (simplified) mesh; q if it misses.
    Keeps flowers and fruit sitting on the game versions too, whose domes are a little lower than the detail surface."""
    o = np.asarray(q, float) + np.asarray(n, float) * reach; d = -np.asarray(n, float)
    T = mesh.triangles
    if len(T) > 3000:  # only triangles near the point
        cen = mesh.triangles_center; T = T[np.linalg.norm(cen - np.asarray(q, float), axis=1) < reach + .3]
        if not len(T): return np.asarray(q, float)
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
    p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - T[:, 0]
    u = (s * p).sum(1) * inv; qv = np.cross(s, e1); v = (qv * d).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < reach * 3)
    if not hit.any(): return np.asarray(q, float)
    return o + d * t[hit].min()
