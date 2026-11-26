"""Minimal glTF 2.0 binary reader for gates: world-space triangles per node, material per triangle, vertex colour.

No Blender and no trimesh needed. Axes are converted to the ModelForge vehicle frame used by every gate:
  x = right, y = forward (nose), z = up      (glTF files from the builders are Y-up with the nose at -Z)
"""
import json, struct
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Part:
    __slots__ = ('name', 'path', 'V', 'F', 'mat', 'col')

    def __init__(self, name, path, V, F, mat, col):
        self.name, self.path, self.V, self.F, self.mat, self.col = name, path, V, F, mat, col

    def tri_area(self):
        a, b, c = self.V[self.F[:, 0]], self.V[self.F[:, 1]], self.V[self.F[:, 2]]
        return 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)

    def tri_normal(self):
        a, b, c = self.V[self.F[:, 0]], self.V[self.F[:, 1]], self.V[self.F[:, 2]]
        n = np.cross(b - a, c - a); L = np.linalg.norm(n, axis=1, keepdims=True)
        return n / np.maximum(L, 1e-12)


class Model:
    def __init__(self, path):
        self.path = path
        b = open(path, 'rb').read()
        if b[:4] != b'glTF': raise ValueError(f'{path}: not a GLB')
        n = struct.unpack('<I', b[12:16])[0]
        self.gltf = g = json.loads(b[20:20 + n])
        off = 20 + n
        self.bin = b''
        if off < len(b):
            ln = struct.unpack('<I', b[off:off + 4])[0]; self.bin = b[off + 8:off + 8 + ln]
        self.materials = []
        for m in g.get('materials', []):
            pbr = m.get('pbrMetallicRoughness', {})
            self.materials.append(dict(name=m.get('name', ''), color=list(pbr.get('baseColorFactor', [1, 1, 1, 1])),
                                       metallic=pbr.get('metallicFactor', 1.0), roughness=pbr.get('roughnessFactor', 1.0),
                                       textured='baseColorTexture' in pbr, alpha_mode=m.get('alphaMode', 'OPAQUE'),
                                       transmission=m.get('extensions', {}).get('KHR_materials_transmission', {}).get('transmissionFactor', 0.0),
                                       emissive=m.get('emissiveFactor', [0, 0, 0]),
                                       clearcoat=m.get('extensions', {}).get('KHR_materials_clearcoat', {}).get('clearcoatFactor', 0.0),
                                       extensions=sorted(m.get('extensions', {}).keys())))
        self.images = len(g.get('images', []))
        self.parts = []
        scene = g.get('scenes', [{}])[g.get('scene', 0)]
        for r in scene.get('nodes', []): self._walk(r, np.eye(4), '')
        # glTF Y-up, nose -Z  ->  x right, y nose, z up
        C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
        for p in self.parts: p.V = p.V @ C.T

    def _acc(self, i):
        g = self.gltf; a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
        dt = CT[a['componentType']]; nc = NC[a['type']]
        start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0); isz = np.dtype(dt).itemsize * nc
        if stride and stride != isz:
            raw = np.frombuffer(self.bin, np.uint8, count=stride * (a['count'] - 1) + isz, offset=start)
            out = np.stack([np.frombuffer(raw[k * stride:k * stride + isz].tobytes(), dt) for k in range(a['count'])])
        else:
            out = np.frombuffer(self.bin, dt, count=a['count'] * nc, offset=start).reshape(a['count'], nc)
        out = out.astype(np.float64)
        if a.get('normalized'):
            out = out / float(np.iinfo(dt).max)
        return out

    def _walk(self, ni, M, path):
        g = self.gltf; nd = g['nodes'][ni]
        L = np.eye(4)
        if 'matrix' in nd: L = np.array(nd['matrix'], float).reshape(4, 4).T
        else:
            T = np.eye(4); T[:3, 3] = nd.get('translation', [0, 0, 0])
            x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
            R = np.eye(4); R[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                                        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
            S = np.diag(list(nd.get('scale', [1, 1, 1])) + [1])
            L = T @ R @ S
        W = M @ L
        name = nd.get('name', f'node{ni}'); p = f'{path}/{name}'
        if 'mesh' in nd:
            Vs, Fs, Ms, Cs = [], [], [], []; base = 0
            for pr in g['meshes'][nd['mesh']]['primitives']:
                if pr.get('mode', 4) != 4: continue
                V = self._acc(pr['attributes']['POSITION'])
                F = self._acc(pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(V)).reshape(-1, 3)
                col = self._acc(pr['attributes']['COLOR_0'])[:, :3] if 'COLOR_0' in pr['attributes'] else np.ones((len(V), 3))
                V = V @ W[:3, :3].T + W[:3, 3]
                Vs.append(V); Fs.append(F + base); Ms.append(np.full(len(F), pr.get('material', -1))); Cs.append(col); base += len(V)
            if Vs:
                self.parts.append(Part(name, p, np.vstack(Vs), np.vstack(Fs), np.concatenate(Ms), np.vstack(Cs)))
        for c in nd.get('children', []): self._walk(c, W, p)

    # ---------------------------------------------------------------- helpers
    def mat_name(self, i):
        return self.materials[i]['name'] if 0 <= i < len(self.materials) else ''

    def all_vertices(self, skip=()):
        return np.vstack([p.V for p in self.parts if not p.name.startswith(tuple(skip))])

    def triangles(self):
        """(N,3,3) triangle corners, per-triangle material index, per-triangle mean vertex colour, part index."""
        T, M, C, P = [], [], [], []
        for k, p in enumerate(self.parts):
            T.append(p.V[p.F]); M.append(p.mat); C.append(p.col[p.F].mean(1)); P.append(np.full(len(p.F), k))
        return np.concatenate(T), np.concatenate(M), np.concatenate(C), np.concatenate(P)

    def tri_count(self):
        return int(sum(len(p.F) for p in self.parts))
