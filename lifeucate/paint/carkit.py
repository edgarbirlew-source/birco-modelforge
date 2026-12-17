"""carkit: vehicles built part by part, the method of the approved Cross Country Chaos cars.

Edgar rejected the v3 pickup and hatchback (2026-12-17) because their colours were pictures projected onto one solid
shape ("stickers over a solid model"). The cars he approved in ModelForge (Fifties Cruiser recon/cruiser/cruiser_g1.py,
School Bus recon/bus/bus_g1.py, Groovy Van recon/novelty/groovy_van_g3.py) are built another way: clean analytic
surfaces, one body skin with the cabin rising out of the shoulder, and every other piece (glass, lamps, grille,
bumpers, mirrors, handles, wheels) modelled as its own part with its own plain material colour. This module ports that
method to numpy only (those builds used Blender, which ModelForge no longer runs): no textures, no image pixels.

Shapes:
  loft      rings of points joined into a skin, ends capped (any simple polygon)
  slab      rounded box (every edge rounded)
  prism     a flat outline given a thickness (glass, trim, window seals)
  lathe     a profile spun round an axis (wheels, round lamps)

Output: glTF 2.0 binary, Y up, +Z forward, 1 unit = 1 m, materials with baseColorFactor only (no images).
"""
import json
import struct

import numpy as np


# ------------------------------------------------------------------ small maths

def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def pchip(xs, ys):
    """Monotone cubic through the points (Fritsch-Carlson), returned as a function of x (clamped at the ends)."""
    x = np.asarray(xs, float)
    y = np.asarray(ys, float)
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]

    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1])
        i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1)
        t = (q - x[i]) / h[i]
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        return h00 * y[i] + h10 * h[i] * m[i] + h01 * y[i + 1] + h11 * h[i] * m[i + 1]
    return f


def rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    x, y, z = _unit(axis)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def roundpoly(pts, r, k=4):
    """Round every corner of a 2D polygon with radius r (clamped to a third of the shorter neighbour edge)."""
    P = np.asarray(pts, float)
    n = len(P)
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u, v = _unit(a - b), _unit(c - b)
        ang = np.arccos(np.clip(np.dot(u, v), -1, 1))
        if ang > np.radians(178) or r <= 0:
            out.append(b)
            continue
        rr = min(r, np.linalg.norm(a - b) / 3 * np.tan(ang / 2), np.linalg.norm(c - b) / 3 * np.tan(ang / 2))
        t = rr / np.tan(ang / 2)
        p0, p1 = b + u * t, b + v * t
        cen = b + _unit(u + v) * rr / np.sin(ang / 2)
        a0, a1 = np.arctan2(*(p0 - cen)[::-1]), np.arctan2(*(p1 - cen)[::-1])
        da = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
        for s in np.linspace(0, 1, k + 1):
            out.append(cen + rr * np.array([np.cos(a0 + s * da), np.sin(a0 + s * da)]))
    return np.array(out)


def rrect(hx, hy, r, k=4, cx=0.0, cy=0.0, nx=1, ny=1):
    """Rounded rectangle outline, counter-clockwise, starting at the right edge's top end. Straight edges are cut into
    nx (along x) and ny (along y) pieces so no triangle edge runs long."""
    r = max(0.0, min(r, hx, hy))
    pts = []
    corners = ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
    for ci, (qx, qy, a0) in enumerate(corners):
        c = np.array([cx + qx * (hx - r), cy + qy * (hy - r)])
        for s in np.linspace(0, 90, k + 1):
            a = np.radians(a0 + s)
            pts.append(c + r * np.array([np.cos(a), np.sin(a)]))
        nqx, nqy, _ = corners[(ci + 1) % 4]
        c2 = np.array([cx + nqx * (hx - r), cy + nqy * (hy - r)])
        a = np.radians(a0 + 90)
        p0 = c + r * np.array([np.cos(a), np.sin(a)])
        p1 = c2 + r * np.array([np.cos(a), np.sin(a)])
        n = nx if ci % 2 == 0 else ny
        for t in np.linspace(0, 1, n + 1)[1:-1]:
            pts.append(p0 + t * (p1 - p0))
    return np.array(pts)


def resample(poly, maxlen):
    """Insert points so no edge of a closed polygon is longer than maxlen."""
    P = np.asarray(poly, float)
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / maxlen)))
        for t in np.arange(n) / n:
            out.append(a + t * (b - a))
    return np.array(out)


# ------------------------------------------------------------------ triangulation

def earclip(P2):
    """Triangles (index triples) filling a simple 2D polygon."""
    P = np.asarray(P2, float)
    n = len(P)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    idx = list(range(n)) if area > 0 else list(range(n))[::-1]
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    guard = 0
    while len(idx) > 3 and guard < 10 * n * n:
        guard += 1
        m = len(idx)
        clipped = False
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
            a, b, c = P[i0], P[i1], P[i2]
            if cross(a, b, c) <= 1e-14:
                continue
            inside = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                p = P[j]
                if cross(a, b, p) >= -1e-12 and cross(b, c, p) >= -1e-12 and cross(c, a, p) >= -1e-12:
                    if not (np.allclose(p, a) or np.allclose(p, b) or np.allclose(p, c)):
                        inside = True
                        break
            if inside:
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            clipped = True
            break
        if not clipped:  # numerically stuck: drop the flattest vertex
            idx.pop(int(np.argmin([abs(cross(P[idx[k - 1]], P[idx[k]], P[idx[(k + 1) % len(idx)]])) for k in range(len(idx))])))
    if len(idx) == 3:
        tris.append(tuple(idx))
    return np.array(tris, int).reshape(-1, 3)


def cap_tris(V3):
    """Triangles filling a planar-ish 3D ring (projected on its Newell plane)."""
    V = np.asarray(V3, float)
    nrm = np.zeros(3)
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]
        nrm += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
    nrm = _unit(nrm)
    u = _unit(np.cross(nrm, [0, 1, 0] if abs(nrm[1]) < 0.9 else [1, 0, 0]))
    v = np.cross(nrm, u)
    return earclip(np.stack([V @ u, V @ v], 1))


# ------------------------------------------------------------------ solids (each returns vertices, faces)

def loft(rings, cap0=True, cap1=True, inset=3):
    """Join S rings of M points each into a skin; cap the first and last ring. Convex rings are capped by rings shrunk
    toward their centre (no long slivers); inset=0 uses ear clipping for any simple polygon."""
    R = np.asarray(rings, float)
    S, M = R.shape[:2]
    V = [R.reshape(-1, 3)]
    F = []
    i, j = np.meshgrid(np.arange(S - 1), np.arange(M), indexing='ij')
    a, b = i * M + j, i * M + (j + 1) % M
    c, d = (i + 1) * M + (j + 1) % M, (i + 1) * M + j
    F.append(np.stack([a, b, c], -1).reshape(-1, 3))
    F.append(np.stack([a, c, d], -1).reshape(-1, 3))
    base = S * M
    for ring, on in ((R[0], cap0), (R[-1], cap1)):
        if not on:
            continue
        if inset:
            cen = ring.mean(0)
            rs = [cen + s * (ring - cen) for s in np.linspace(1, 0, inset + 1)[:-1]]
            for q in range(len(rs) - 1):
                F.append(np.stack([base + q * M + np.arange(M), base + q * M + (np.arange(M) + 1) % M,
                                   base + (q + 1) * M + (np.arange(M) + 1) % M], 1))
                F.append(np.stack([base + q * M + np.arange(M), base + (q + 1) * M + (np.arange(M) + 1) % M,
                                   base + (q + 1) * M + np.arange(M)], 1))
            last = base + (len(rs) - 1) * M
            ci = base + len(rs) * M
            F.append(np.stack([last + np.arange(M), last + (np.arange(M) + 1) % M, np.full(M, ci)], 1))
            V += rs + [cen[None]]
            base = ci + 1
        else:
            t = cap_tris(ring)
            V.append(ring)
            F.append(t + base)
            base += M
    V, F = np.concatenate(V), np.concatenate(F)
    return V, orient(V, F)


def orient(V, F):
    """Orient a closed but possibly inconsistently wound triangle soup: flood fill across welded edges, then volume."""
    q = np.round(V * 1e6).astype(np.int64)
    _, w = np.unique(q, axis=0, return_inverse=True)
    w = w.reshape(-1)
    W = w[F]
    n = len(F)
    edges = {}
    for f in range(n):
        for k in range(3):
            e = (W[f, k], W[f, (k + 1) % 3])
            edges.setdefault((min(e), max(e)), []).append((f, e[0] < e[1]))
    flip = np.zeros(n, bool)
    seen = np.zeros(n, bool)
    adj = [[] for _ in range(n)]
    for lst in edges.values():
        if len(lst) == 2:
            (f0, d0), (f1, d1) = lst
            same = d0 == d1  # same direction along the shared edge: one of them is flipped
            adj[f0].append((f1, same))
            adj[f1].append((f0, same))
    for s in range(n):
        if seen[s]:
            continue
        seen[s] = True
        stack = [s]
        comp = [s]
        while stack:
            f = stack.pop()
            for g, same in adj[f]:
                if not seen[g]:
                    seen[g] = True
                    flip[g] = flip[f] ^ same
                    stack.append(g)
                    comp.append(g)
        comp = np.array(comp)
        Fc = np.where(flip[comp, None], F[comp][:, ::-1], F[comp])
        a, b, c = V[Fc[:, 0]], V[Fc[:, 1]], V[Fc[:, 2]]
        if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
            flip[comp] = ~flip[comp]
    return np.where(flip[:, None], F[:, ::-1], F)


def slab(c, size, r=0.02, rc=None, n=1, k=2, R=None, maxlen=0.32):
    """Rounded box: centre c, full size (sx, sy, sz), edge radius r, plan corner radius rc (>= r). Long sides are cut
    so no triangle edge exceeds maxlen. R rotates the box about its centre."""
    hx, hy, hz = np.asarray(size, float) / 2
    r = min(r, hx * 0.95, hy * 0.95, hz * 0.95)
    rc = max(r, min(rc if rc is not None else r, hx * 0.95, hz * 0.95))
    nx = max(1, int(np.ceil(2 * hx / maxlen)))
    nz = max(1, int(np.ceil(2 * hz / maxlen)))
    ny = max(1, int(np.ceil(max(2 * hy - 2 * r, 0) / maxlen)))
    prof = []
    for t in np.linspace(0, 90, n + 1):
        a = np.radians(t)
        prof.append((r * (1 - np.sin(a)), -hy + r * (1 - np.cos(a))))
    mid = [(0.0, -hy + r + (2 * hy - 2 * r) * q / ny) for q in range(1, ny)]
    prof = prof + mid + [(d, -y) for d, y in prof[::-1]]
    rings = []
    for d, y in prof:
        pts = rrect(hx - d, hz - d, max(rc - d, 0.0), k, nx=nx, ny=nz)
        rings.append(np.stack([pts[:, 0], np.full(len(pts), y), pts[:, 1]], 1))
    big = max(hx, hz) > 0.35
    V, F = loft(rings, inset=3 if big else 1)
    if R is not None:
        V = V @ np.asarray(R).T
    return V + np.asarray(c, float), F


def prism(poly3, nrm, t0, t1):
    """A flat outline (planar 3D polygon) extruded from t0 to t1 along the unit normal nrm."""
    P = np.asarray(poly3, float)
    nrm = _unit(nrm)
    return loft([P + nrm * t0, P + nrm * t1])


def lathe(prof, seg=24, axis='x', closed=False):
    """Spin a profile [(radius, along)] round an axis. Rows with radius 0 are poles; an open profile's end rows that
    are not poles are capped. closed=True joins the last row back to the first (a ring such as a tyre)."""
    pr = np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    R = np.array([np.stack([np.full(seg, al), rad * np.cos(a), rad * np.sin(a)], 1) for rad, al in pr])
    S = len(R)
    V = R.reshape(-1, 3)
    F = []
    rows = [(i, (i + 1) % S) for i in range(S if closed else S - 1)]
    for i, i2 in rows:
        for j in range(seg):
            a0, b0 = i * seg + j, i * seg + (j + 1) % seg
            c0, d0 = i2 * seg + (j + 1) % seg, i2 * seg + j
            if pr[i, 0] < 1e-9:
                F.append((a0, c0, d0))
            elif pr[i2, 0] < 1e-9:
                F.append((a0, b0, c0))
            else:
                F += [(a0, b0, c0), (a0, c0, d0)]
    F = np.array(F)
    if not closed:
        for ring_i in (0, S - 1):
            if pr[ring_i, 0] > 1e-9:
                cen = R[ring_i].mean(0)
                n0 = len(V)
                V = np.concatenate([V, R[ring_i], cen[None]])
                F = np.concatenate([F, np.stack([n0 + np.arange(seg), n0 + (np.arange(seg) + 1) % seg, np.full(seg, n0 + seg)], 1)])
    F = orient(V, F)
    if axis == 'z':
        V = V[:, [1, 2, 0]]
    elif axis == 'y':
        V = V[:, [2, 0, 1]]
    a_, b_, c_ = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    if np.einsum('ij,ij->i', a_, np.cross(b_, c_)).sum() < 0:
        F = F[:, ::-1]
    return V, F


def mirror_x(V, F):
    V = V.copy()
    V[:, 0] *= -1
    return V, F[:, ::-1]


# ------------------------------------------------------------------ the model

class Car:
    """Nodes of parts; each part is a closed solid with one material (or a function choosing a material per face)."""

    def __init__(self, name):
        self.name = name
        self.nodes = {}

    def node(self, name, t=(0, 0, 0)):
        self.nodes.setdefault(name, dict(t=np.asarray(t, float), parts=[]))
        return name

    def add(self, node, mat, VF, smooth=40):
        V, F = VF
        V = np.asarray(V, float)
        F = np.asarray(F, int)
        nd = self.nodes[node]
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        fn = np.cross(b - a, c - a)
        area = np.linalg.norm(fn, axis=1)
        keep = area > 1e-12
        F, fn, a, b, c = F[keep], fn[keep], a[keep], b[keep], c[keep]
        fu = _unit(fn)
        if callable(mat):
            mats = np.asarray(mat((a + b + c) / 3, fu))
        else:
            mats = np.full(len(F), mat, dtype=object)
        # auto-smooth: each corner averages the area-weighted normals of faces on the same welded vertex within the angle
        q = np.round(V * 1e6).astype(np.int64)
        _, w = np.unique(q, axis=0, return_inverse=True)
        w = w.reshape(-1)
        W = w[F]
        cosl = np.cos(np.radians(smooth))
        corner_n = np.zeros((len(F), 3, 3))
        order = np.argsort(W.reshape(-1), kind='stable')
        flatv = W.reshape(-1)[order]
        bounds = np.flatnonzero(np.diff(flatv)) + 1
        groups = np.split(order, bounds)
        for g in groups:
            fs = g // 3
            ns = fn[fs]
            us = fu[fs]
            dots = us @ us.T
            acc = (dots >= cosl).astype(float) @ ns
            for idx, cidx in enumerate(g):
                corner_n[cidx // 3, cidx % 3] = acc[idx]
        corner_n = _unit(corner_n)
        pos = V[F].reshape(-1, 3) - nd['t']
        nrm = corner_n.reshape(-1, 3)
        for m in np.unique(mats):
            sel = np.flatnonzero(mats == m)
            cidx = (sel[:, None] * 3 + np.arange(3)).reshape(-1)
            nd['parts'].append((m, pos[cidx], nrm[cidx]))

    def tris(self):
        return sum(len(p[1]) // 3 for nd in self.nodes.values() for p in nd['parts'])

    def write(self, path, MAT, extras=None):
        """glTF binary: one mesh per node, one primitive per material, shared vertices welded by (position, normal)."""
        buf = bytearray()
        views, accessors, meshes, nodes, mats, mindex = [], [], [], [], [], {}

        def add_view(data, target=None):
            while len(buf) % 4:
                buf.append(0)
            off = len(buf)
            buf.extend(data)
            v = dict(buffer=0, byteOffset=off, byteLength=len(data))
            if target:
                v['target'] = target
            views.append(v)
            return len(views) - 1

        for nname, nd in self.nodes.items():
            if not nd['parts']:
                continue
            by = {}
            for m, p, n in nd['parts']:
                by.setdefault(m, ([], []))
                by[m][0].append(p)
                by[m][1].append(n)
            prims = []
            for m in sorted(by):
                P = np.concatenate(by[m][0])
                N = np.concatenate(by[m][1])
                key = np.concatenate([np.round(P * 1e5), np.round(N * 1e3)], 1).astype(np.int64)
                _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
                pos = P[first].astype(np.float32)
                nrm = _unit(N[first]).astype(np.float32)
                idx = inv.reshape(-1).astype(np.uint16 if len(pos) < 65535 else np.uint32)
                acc = []
                for arr in (pos, nrm):
                    bv = add_view(arr.tobytes(), 34962)
                    a = dict(bufferView=bv, componentType=5126, count=len(arr), type='VEC3')
                    if arr is pos:
                        a['min'] = pos.min(0).tolist()
                        a['max'] = pos.max(0).tolist()
                    accessors.append(a)
                    acc.append(len(accessors) - 1)
                bv = add_view(idx.tobytes(), 34963)
                accessors.append(dict(bufferView=bv, componentType=5123 if idx.dtype == np.uint16 else 5125, count=len(idx), type='SCALAR'))
                if m not in mindex:
                    s = MAT[m]
                    col = [float(v) for v in srgb_lin(s['rgb'])] + [1.0]
                    md = dict(name=m, pbrMetallicRoughness=dict(baseColorFactor=col, metallicFactor=float(s.get('metal', 0.0)),
                                                               roughnessFactor=float(s.get('rough', 0.6))))
                    if s.get('glow'):
                        md['emissiveFactor'] = [float(v) * s['glow'] for v in srgb_lin(s['rgb'])]
                    if s.get('extras'):
                        md['extras'] = s['extras']
                    mats.append(md)
                    mindex[m] = len(mats) - 1
                prims.append(dict(attributes=dict(POSITION=acc[0], NORMAL=acc[1]), indices=len(accessors) - 1, material=mindex[m]))
            meshes.append(dict(name=nname, primitives=prims))
            nd_ = dict(name=nname, mesh=len(meshes) - 1)
            if np.any(np.abs(nd['t']) > 0):
                nd_['translation'] = [float(v) for v in nd['t']]
            nodes.append(nd_)
        root = dict(name=self.name, children=list(range(1, len(nodes) + 1)), extras=extras or {})
        gltf = dict(asset=dict(version='2.0', generator='ModelForge lifeucate/paint carkit.py'), scene=0, scenes=[dict(nodes=[0])],
                    nodes=[root] + nodes, meshes=meshes, materials=mats, accessors=accessors, bufferViews=views,
                    buffers=[dict(byteLength=len(buf))])
        while len(buf) % 4:
            buf.append(0)
        gltf['buffers'][0]['byteLength'] = len(buf)
        js = json.dumps(gltf, separators=(',', ':')).encode()
        while len(js) % 4:
            js += b' '
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
        out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
        open(path, 'wb').write(out)
        return dict(tris=self.tris(), bytes=len(out))


def srgb_lin(rgb):
    c = np.asarray(rgb, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
