"""glTF 2.0 / GLB writer for the ModelForge landscape kits (no Blender needed).

Adds what the scenery-kit writer (recon/scenery/scnlib.py Kit) does not have:
  * full PBR texture sets (base colour, normal, occlusion-roughness-metal), repeat-wrapped so terrain tiles seamlessly
  * water extensions: KHR_materials_transmission, KHR_materials_ior, KHR_materials_volume, KHR_materials_clearcoat
  * alpha BLEND / MASK, double-sided, emissive
  * morph targets and animation clips (water waves and flow loop with two targets per wave: sin and cos)
  * extras on every node (asset metadata: real-world size, material, region, LOD, tags)
Metres, Y up. Node names follow the kit rule <variant>__lod<k>__<part> so the game loader (car-game src/mfkit.js) can pick meshes.
"""
import json, struct
import numpy as np


def _n(a):
    a = np.asarray(a, np.float32)
    l = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.maximum(l, 1e-12)


class Mesh:
    def __init__(self, name, mat, P, I, N=None, C=None, UV=None):
        self.name, self.mat = name, mat
        self.P = np.asarray(P, np.float32)
        self.I = np.asarray(I, np.uint32).reshape(-1)
        self.N = _n(N) if N is not None else vertex_normals(self.P, self.I.reshape(-1, 3))
        self.C = None if C is None else np.clip(np.asarray(C, np.float32), 0, 1)
        self.UV = None if UV is None else np.asarray(UV, np.float32)
        self.targets = []  # list of (dP, dN)

    @property
    def tris(self):
        return len(self.I) // 3


def vertex_normals(P, F):
    P = np.asarray(P, np.float64); F = np.asarray(F).reshape(-1, 3)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return _n(N)


def vertex_tangents(mesh):
    """Construct an explicit glTF tangent basis for a normal-mapped mesh."""
    faces = mesh.I.reshape(-1, 3)
    a, b, c = faces.T
    edge_u = mesh.P[b] - mesh.P[a]
    edge_v = mesh.P[c] - mesh.P[a]
    uv_u = mesh.UV[b] - mesh.UV[a]
    uv_v = mesh.UV[c] - mesh.UV[a]
    det = uv_u[:, 0] * uv_v[:, 1] - uv_u[:, 1] * uv_v[:, 0]
    if np.any(np.abs(det) < 1e-10):
        raise ValueError(f'{mesh.name}: tangent basis needs non-degenerate UV triangles')
    tangent = (uv_v[:, 1, None] * edge_u - uv_u[:, 1, None] * edge_v) / det[:, None]
    bitangent = (uv_u[:, 0, None] * edge_v - uv_v[:, 0, None] * edge_u) / det[:, None]
    t = np.zeros_like(mesh.P)
    bt = np.zeros_like(mesh.P)
    for corners in (a, b, c):
        np.add.at(t, corners, tangent)
        np.add.at(bt, corners, bitangent)
    t = _n(t - (t * mesh.N).sum(axis=1, keepdims=True) * mesh.N)
    direction = np.where((np.cross(mesh.N, t) * bt).sum(axis=1) < 0, -1, 1)
    return np.column_stack([t, direction]).astype(np.float32)


def merge(meshes, name=None):
    """several meshes with the same material -> one"""
    P, I, N, C, U = [], [], [], [], []; o = 0
    hasC = any(m.C is not None for m in meshes); hasU = any(m.UV is not None for m in meshes)
    for m in meshes:
        P.append(m.P); N.append(m.N); I.append(m.I + o); o += len(m.P)
        if hasC: C.append(m.C if m.C is not None else np.ones((len(m.P), 3), np.float32))
        if hasU: U.append(m.UV if m.UV is not None else np.zeros((len(m.P), 2), np.float32))
    return Mesh(name or meshes[0].name, meshes[0].mat, np.vstack(P), np.concatenate(I), np.vstack(N),
                np.vstack(C) if hasC else None, np.vstack(U) if hasU else None)


class Scene:
    def __init__(self, name):
        self.name = name
        self.mats = {}    # name -> spec
        self.nodes = []   # dicts
        self.roots = []
        self.anims = {}   # clip name -> list of (node index, times, weights (len(times) x n targets))

    def mat(self, name, **spec):
        """spec: base (r,g,b,a linear), rough, metal, tex dict(base=jpg/png bytes, normal=, orm=), normal_scale, alpha ('OPAQUE'|'BLEND'|'MASK'),
        double, transmission, ior, thickness, atten_color, atten_dist, clearcoat, emissive (r,g,b), uv_scale (KHR_texture_transform)"""
        self.mats[name] = spec

    def node(self, name, mesh=None, children=(), translation=(0, 0, 0), extras=None, root=False):
        d = dict(name=name, mesh=mesh, children=list(children), translation=[float(v) for v in translation], extras=extras)
        self.nodes.append(d); i = len(self.nodes) - 1
        if root: self.roots.append(i)
        return i

    def animate(self, clip, node, times, weights):
        self.anims.setdefault(clip, []).append((node, np.asarray(times, np.float32), np.asarray(weights, np.float32)))

    # --------------------------------------------------------------- write
    def write(self, path, extras=None):
        bin_ = bytearray(); bviews, accs = [], []

        def view(data, target=None):
            while len(bin_) % 4: bin_.append(0)
            off = len(bin_); bin_.extend(data)
            bv = dict(buffer=0, byteOffset=off, byteLength=len(data))
            if target: bv['target'] = target
            bviews.append(bv); return len(bviews) - 1

        def acc(arr, typ, comp=5126, target=34962, minmax=False):
            arr = np.ascontiguousarray(arr)
            a = dict(bufferView=view(arr.tobytes(), target), componentType=comp, count=int(arr.shape[0]), type=typ)
            if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
            accs.append(a); return len(accs) - 1

        images, textures, img_ix = [], [], {}
        used = set()

        def tex(data, ts=None):
            key = id(data)
            if key not in img_ix:
                mime = 'image/png' if data[:4] == b'\x89PNG' else 'image/jpeg'
                images.append(dict(bufferView=view(data), mimeType=mime)); img_ix[key] = len(images) - 1
            textures.append(dict(source=img_ix[key], sampler=0))
            t = dict(index=len(textures) - 1)
            if ts: t['extensions'] = dict(KHR_texture_transform=dict(scale=list(ts))); used.add('KHR_texture_transform')
            return t

        mats, mi = [], {}
        for k, m in self.mats.items():
            ts = m.get('uv_scale')
            pbr = dict(baseColorFactor=list(m.get('base', (1, 1, 1, 1))), metallicFactor=m.get('metal', 0.0), roughnessFactor=m.get('rough', .85))
            md = dict(name=k, pbrMetallicRoughness=pbr)
            T = m.get('tex') or {}
            if 'base' in T: pbr['baseColorTexture'] = tex(T['base'], ts)
            if 'orm' in T:
                t = tex(T['orm'], ts); pbr['metallicRoughnessTexture'] = t
                md['occlusionTexture'] = dict(t, strength=m.get('ao', 1.0))
            if 'normal' in T: md['normalTexture'] = dict(tex(T['normal'], ts), scale=m.get('normal_scale', 1.0))
            if m.get('alpha', 'OPAQUE') != 'OPAQUE':
                md['alphaMode'] = m['alpha']
                if m['alpha'] == 'MASK': md['alphaCutoff'] = m.get('cutoff', .5)
            if m.get('double'): md['doubleSided'] = True
            if m.get('emissive'): md['emissiveFactor'] = list(m['emissive'])
            ext = {}
            if m.get('transmission') is not None:
                ext['KHR_materials_transmission'] = dict(transmissionFactor=m['transmission'])
            if m.get('ior') is not None: ext['KHR_materials_ior'] = dict(ior=m['ior'])
            if m.get('thickness') is not None:
                ext['KHR_materials_volume'] = dict(thicknessFactor=m['thickness'], attenuationDistance=m.get('atten_dist', 2.0),
                                                   attenuationColor=list(m.get('atten_color', (1, 1, 1))))
            if m.get('clearcoat') is not None:
                ext['KHR_materials_clearcoat'] = dict(clearcoatFactor=m['clearcoat'], clearcoatRoughnessFactor=m.get('clearcoat_rough', .05))
            if ext: md['extensions'] = ext; used.update(ext)
            if m.get('extras'): md['extras'] = m['extras']
            mi[k] = len(mats); mats.append(md)

        meshes = []
        nodes = []
        for nd in self.nodes:
            o = dict(name=nd['name'])
            if any(nd['translation']): o['translation'] = nd['translation']
            if nd['children']: o['children'] = nd['children']
            if nd['extras']: o['extras'] = nd['extras']
            m = nd['mesh']
            if m is not None:
                attrs = dict(POSITION=acc(m.P, 'VEC3', minmax=True), NORMAL=acc(m.N.astype(np.float32), 'VEC3'))
                if m.UV is not None: attrs['TEXCOORD_0'] = acc(m.UV, 'VEC2')
                if 'normal' in (self.mats[m.mat].get('tex') or {}):
                    attrs['TANGENT'] = acc(vertex_tangents(m), 'VEC4')
                if m.C is not None:
                    C = m.C if m.C.shape[1] == 4 else np.hstack([m.C, np.ones((len(m.C), 1), np.float32)])
                    attrs['COLOR_0'] = acc(C.astype(np.float32), 'VEC4')
                prim = dict(attributes=attrs, indices=acc(m.I, 'SCALAR', comp=5125, target=34963), material=mi[m.mat])
                me = dict(name=m.name, primitives=[prim])
                if m.targets:
                    prim['targets'] = [dict(POSITION=acc(np.asarray(dP, np.float32), 'VEC3', minmax=True), NORMAL=acc(np.asarray(dN, np.float32), 'VEC3'))
                                       for dP, dN in m.targets]
                    me['weights'] = [0.0] * len(m.targets)
                meshes.append(me); o['mesh'] = len(meshes) - 1
            nodes.append(o)
        top = dict(name=self.name, children=self.roots); nodes.append(top)
        J = dict(asset=dict(version='2.0', generator='BIRCO ModelForge landscape kit (recon/landscape)'), scene=0,
                 scenes=[dict(nodes=[len(nodes) - 1])], nodes=nodes, meshes=meshes, materials=mats, accessors=accs,
                 bufferViews=bviews, buffers=[dict(byteLength=0)], extras=extras or {})
        if images:
            J.update(images=images, textures=textures, samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
        if self.anims:
            J['animations'] = []
            for clip, chans in self.anims.items():
                samplers, channels = [], []
                for node, times, W in chans:
                    samplers.append(dict(input=acc(times.reshape(-1, 1), 'SCALAR', target=None, minmax=True), output=acc(W.reshape(-1, 1), 'SCALAR', target=None), interpolation='LINEAR'))
                    channels.append(dict(sampler=len(samplers) - 1, target=dict(node=node, path='weights')))
                J['animations'].append(dict(name=clip, samplers=samplers, channels=channels))
        if used: J['extensionsUsed'] = sorted(used)
        while len(bin_) % 4: bin_.append(0)
        J['buffers'][0]['byteLength'] = len(bin_)
        js = json.dumps(J, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
        open(path, 'wb').write(out)
        return len(out), sum(m.tris for m in (nd['mesh'] for nd in self.nodes) if m is not None)


def grid(nx, nz, sx, sz, cx=0.0, cz=0.0):
    """flat grid in XZ, (nx+1)(nz+1) vertices, UV 0..1; returns P, I, UV"""
    u = np.linspace(0, 1, nx + 1); v = np.linspace(0, 1, nz + 1)
    U, V = np.meshgrid(u, v)
    P = np.stack([cx + (U - .5) * sx, np.zeros_like(U), cz + (V - .5) * sz], -1).reshape(-1, 3)
    i = np.arange((nx + 1) * (nz + 1)).reshape(nz + 1, nx + 1)
    a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
    I = np.stack([a, d, c, a, c, b], -1).reshape(-1)  # counter-clockwise seen from +Y
    return P, I, np.stack([U, V], -1).reshape(-1, 2)


def wave_targets(mesh, pairs, mask=None):
    """pairs: list of (phase array per vertex, amplitude array, direction (3,) or per-vertex (n,3)).
    adds two morph targets per pair: amp*sin(phase)*dir and amp*cos(phase)*dir. Weight cos(wt), -sin(wt) -> amp*sin(phase - wt): a travelling wave."""
    for ph, amp, d in pairs:
        d = np.broadcast_to(np.asarray(d, np.float32), mesh.P.shape)
        a = np.asarray(amp, np.float32)[:, None] * (1 if mask is None else np.asarray(mask, np.float32)[:, None])
        for f in (np.sin, np.cos):
            dP = (a * f(ph)[:, None] * d).astype(np.float32)
            N1 = vertex_normals(mesh.P + dP, mesh.I.reshape(-1, 3))
            mesh.targets.append((dP, (N1 - mesh.N).astype(np.float32)))


def wave_weights(n_pairs, speeds, T=4.0, steps=48):
    """keyframes for wave_targets: speeds = whole cycles per clip for each pair (integers loop cleanly)"""
    t = np.linspace(0, T, steps + 1)
    W = []
    for ti in t:
        row = []
        for k in range(n_pairs):
            w = 2 * np.pi * speeds[k] * ti / T
            row += [np.cos(w), -np.sin(w)]
        W.append(row)
    return t, np.array(W, np.float32)
