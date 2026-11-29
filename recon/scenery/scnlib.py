"""Small mesh toolkit for ModelForge scenery kits (no Blender needed).

A Part is one mesh with one material: positions, normals, linear vertex colours, optional UVs.
Kits are written as one GLB: a node per variant (laid out in a row for the Workbench), and under it a node per
LOD and part, named  <variant>__lod<k>__<part>  so a game loader can pick meshes by name (car-game src/mfkit.js).
Metres, Y up, the front of a piece (signs, fences) faces -Z like the game's props.
"""
import json, math, struct
import numpy as np


def s2l(c):
    """sRGB hex -> linear rgb"""
    if isinstance(c, int):
        c = [((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255]
    return [v ** 2.2 for v in c]


class Rng:
    """Park-Miller like the game, so a seed gives the same piece everywhere"""
    def __init__(self, seed):
        h = (int(seed) * 2654435761 + 0x9E3779B9) % 2147483647  # scramble: Park-Miller's first draws track the seed
        self.s = h or 1
        for _ in range(4): self()

    def __call__(self):
        self.s = (self.s * 16807) % 2147483647
        return self.s / 2147483647

    def u(self, a, b):
        return a + (b - a) * self()


class Part:
    def __init__(self, name, mat):
        self.name, self.mat = name, mat
        self.P, self.N, self.C, self.U, self.I = [], [], [], [], []

    @property
    def n(self):
        return len(self.P)

    def v(self, p, n, c, uv=(0.0, 0.0)):
        self.P.append(list(p)); self.N.append(list(n)); self.C.append(list(c)); self.U.append(list(uv))
        return len(self.P) - 1

    def tri(self, a, b, c):
        self.I += [a, b, c]

    def quad(self, a, b, c, d):
        self.I += [a, b, c, a, c, d]

    @property
    def tris(self):
        return len(self.I) // 3

    def add(self, other):
        o = self.n
        self.P += other.P; self.N += other.N; self.C += other.C; self.U += other.U
        self.I += [i + o for i in other.I]
        return self


def nrm(a):
    a = np.asarray(a, float); l = np.linalg.norm(a)
    return a / l if l > 1e-12 else a


def frame(t):
    """two unit vectors perpendicular to direction t"""
    t = nrm(t); up = np.array([0, 1.0, 0]) if abs(t[1]) < .95 else np.array([1.0, 0, 0])
    a = nrm(np.cross(up, t)); b = np.cross(t, a)
    return a, b


def tube(part, path, radii, seg, col, cap_end=True, colf=None, rough=None):
    """tapered tube along points; smooth normals; col may vary along (colf(t) -> rgb)"""
    path = [np.asarray(p, float) for p in path]; n = len(path); rings = []
    pa = None
    for k in range(n):
        t = path[min(n - 1, k + 1)] - path[max(0, k - 1)]
        a, b = frame(t)
        if pa is not None:  # keep rings from twisting: project the previous frame
            a = nrm(pa - np.dot(pa, nrm(t)) * nrm(t)); b = np.cross(nrm(t), a)
        pa = a
        ring = []
        for s in range(seg + 1):
            ang = s / seg * 2 * math.pi
            rr = radii[k] * (1 + (rough(k, s) if rough else 0))
            d = a * math.cos(ang) + b * math.sin(ang)
            c = colf(k / (n - 1)) if colf else col
            ring.append(part.v(path[k] + d * rr, d, c, (s / seg, k / (n - 1))))
        rings.append(ring)
    for k in range(n - 1):
        for s in range(seg):
            part.quad(rings[k][s], rings[k + 1][s], rings[k + 1][s + 1], rings[k][s + 1])
    if cap_end and radii[-1] > 1e-4:
        c0 = part.v(path[-1], nrm(path[-1] - path[-2]), colf(1) if colf else col)
        for s in range(seg):
            part.tri(rings[-1][s], rings[-1][s + 1], c0)


def spline(path, radii, n):
    """Catmull-Rom through path points -> n points, radii eased along (smooth curved limbs instead of straight sticks)"""
    P = [np.asarray(p, float) for p in path]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out, rr = [], []
    for i in range(n):
        u = i / (n - 1) * (len(path) - 1); k = min(int(u), len(path) - 2); t = u - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        rr.append(radii[k] + (radii[k + 1] - radii[k]) * (t * t * (3 - 2 * t)))
    return out, rr


def box(part, c, size, col, R=None, shade=True):
    """axis box (or rotated by 3x3 R) with flat normals; shade darkens the underside a little (baked light)"""
    c = np.asarray(c, float); h = np.asarray(size, float) / 2; R = np.eye(3) if R is None else np.asarray(R)
    F = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
         ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    for nn, u, v in F:
        nn, u, v = np.array(nn, float), np.array(u, float), np.array(v, float)
        k = (0.78 if nn[1] < -.5 else 1.0) if shade else 1.0
        cc = [x * k for x in col]
        b = part.n
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = nn * h + u * h * su + v * h * sv
            part.v(c + R @ p, R @ nn, cc, ((su + 1) / 2, (sv + 1) / 2))
        part.quad(b, b + 1, b + 2, b + 3)


def extrude(part, prof, a, b, col, closed=False, smooth=False):
    """extrude a 2D profile [(x,y)...] (x across, y up) from point a to point b (straight), flat or smooth normals"""
    a, b = np.asarray(a, float), np.asarray(b, float); t = nrm(b - a)
    side = nrm(np.cross(np.array([0, 1.0, 0]), t)); up = np.cross(t, side)
    pts = [(side * x + up * y) for x, y in prof]; m = len(pts); segs = range(m if closed else m - 1)
    for s in segs:
        p0, p1 = pts[s], pts[(s + 1) % m]
        e = p1 - p0; nn = nrm(np.cross(e, t))
        q = [part.v(a + p0, nn, col, (0, 0)), part.v(a + p1, nn, col, (1, 0)), part.v(b + p1, nn, col, (1, 1)), part.v(b + p0, nn, col, (0, 1))]
        part.quad(*q)


def ico(sub=1):
    t = (1 + 5 ** .5) / 2
    V = [nrm(v) for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        cache = {}; NF = []
        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                cache[k] = len(V); V.append(nrm((V[i] + V[j]) / 2))
            return cache[k]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = NF
    return np.array(V), F


def vnoise3(p, seed=0, period=None):
    """Smooth 3D value noise, optionally wrapping the lattice on x, y, z."""
    p = np.asarray(p, float); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f)
    def h(ix, iy, iz):
        if period is not None:
            ix, iy, iz = ix % period[0], iy % period[1], iz % period[2]
        v = np.sin(ix * 127.1 + iy * 311.7 + iz * 74.7 + seed * 19.19) * 43758.5453
        return v - np.floor(v)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out


def fbm(p, oct=4, seed=0, period=None):
    """Octave noise with an optional positive integer period in base lattice cells."""
    s, a, tot = 0, 1, 0
    for o in range(oct):
        frequency = 2 ** o
        octave_period = tuple(c * frequency for c in period) if period is not None else None
        s = s + a * vnoise3(np.asarray(p) * frequency, seed + o, octave_period)
        tot += a; a *= .5
    return s / tot


# ---------------------------------------------------------------- GLB writer
class Kit:
    """collects variants -> one GLB. materials: name -> dict(rgb, rough, metal, tex(png bytes), alpha_mask, double)"""
    def __init__(self, name):
        self.name, self.vars, self.mats = name, [], {}

    def mat(self, name, rough=.85, metal=0.0, tex=None, mask=False, double=False):
        self.mats[name] = dict(rough=rough, metal=metal, tex=tex, mask=mask, double=double)

    def variant(self, vid, at, lods, extras=None, lod_dz=0.0):
        """lods: list of [Part...] (lod0 first); lod_dz: how far behind LOD0 the other LODs stand in the kit view"""
        self.vars.append(dict(id=vid, at=at, lods=lods, extras=extras or {}, lod_dz=lod_dz))

    def write(self, path, extras=None):
        bin_ = bytearray(); bviews, accs = [], []
        def add_view(data, target=None):
            while len(bin_) % 4: bin_.append(0)
            off = len(bin_); bin_.extend(data)
            bv = dict(buffer=0, byteOffset=off, byteLength=len(data))
            if target: bv['target'] = target
            bviews.append(bv); return len(bviews) - 1
        def acc(arr, typ, comp=5126, target=34962, minmax=False):
            arr = np.ascontiguousarray(arr)
            bv = add_view(arr.tobytes(), target)
            a = dict(bufferView=bv, componentType=comp, count=int(arr.shape[0]), type=typ)
            if minmax:
                a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
            accs.append(a); return len(accs) - 1
        mats, images, textures, samplers = [], [], [], []
        mi = {}
        for k, m in self.mats.items():
            pbr = dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=m['metal'], roughnessFactor=m['rough'])
            if m['tex'] is not None:
                if not samplers: samplers.append(dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071))
                bv = add_view(m['tex']); images.append(dict(bufferView=bv, mimeType='image/png'))
                textures.append(dict(source=len(images) - 1, sampler=0)); pbr['baseColorTexture'] = dict(index=len(textures) - 1)
            md = dict(name=k, pbrMetallicRoughness=pbr)
            if m['mask']: md['alphaMode'] = 'MASK'; md['alphaCutoff'] = .5
            if m['double']: md['doubleSided'] = True
            mi[k] = len(mats); mats.append(md)
        nodes, meshes, roots = [], [], []
        for V in self.vars:
            kids = []
            for li, parts in enumerate(V['lods']):
                for p in parts:
                    if not p.I: continue
                    P = np.array(p.P, np.float32); N = np.array([nrm(x) for x in p.N], np.float32)
                    C = np.clip(np.array([list(c)[:3] + [1.0] for c in p.C], np.float32), 0, 1)
                    I = np.array(p.I, np.uint32)
                    attrs = dict(POSITION=acc(P, 'VEC3', minmax=True), NORMAL=acc(N, 'VEC3'), COLOR_0=acc(C, 'VEC4'))
                    if self.mats[p.mat]['tex'] is not None:
                        attrs['TEXCOORD_0'] = acc(np.array(p.U, np.float32), 'VEC2')
                    ia = acc(I, 'SCALAR', comp=5125, target=34963)
                    meshes.append(dict(name=f"{V['id']}__lod{li}__{p.name}", primitives=[dict(attributes=attrs, indices=ia, material=mi[p.mat])]))
                    nodes.append(dict(name=f"{V['id']}__lod{li}__{p.name}", mesh=len(meshes) - 1,
                                      translation=[0, 0, 0] if li == 0 else [0, 0, V['lod_dz'] * li]))
                    kids.append(len(nodes) - 1)
            nodes.append(dict(name=V['id'], translation=list(map(float, V['at'])), children=kids, extras=V['extras']))
            roots.append(len(nodes) - 1)
        nodes.append(dict(name=self.name, children=roots)); top = len(nodes) - 1
        J = dict(asset=dict(version='2.0', generator='BIRCO ModelForge scenery kit (recon/scenery)'), scene=0,
                 scenes=[dict(nodes=[top])], nodes=nodes, meshes=meshes, materials=mats, accessors=accs,
                 bufferViews=bviews, buffers=[dict(byteLength=0)], extras=extras or {})
        if images: J.update(images=images, textures=textures, samplers=samplers)
        while len(bin_) % 4: bin_.append(0)
        J['buffers'][0]['byteLength'] = len(bin_)
        js = json.dumps(J, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
        open(path, 'wb').write(out)
        return len(out)
