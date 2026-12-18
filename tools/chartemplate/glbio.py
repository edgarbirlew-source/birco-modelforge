"""Minimal glTF 2.0 binary writer/reader for the character template (numpy only)."""
import json, struct, numpy as np

CT = {np.float32: 5126, np.uint16: 5123, np.uint32: 5125, np.uint8: 5121}
TY = {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}


class GLB:
    def __init__(self):
        self.g = {'asset': {'version': '2.0', 'generator': 'modelforge chartemplate'},
                  'scenes': [{'nodes': []}], 'scene': 0, 'nodes': [], 'meshes': [],
                  'accessors': [], 'bufferViews': [], 'buffers': [], 'materials': []}
        self.bin = bytearray()

    def view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        bv = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)}
        if target:
            bv['target'] = target
        self.bin += data
        self.g['bufferViews'].append(bv)
        return len(self.g['bufferViews']) - 1

    def acc(self, arr, target=None, minmax=False, normalized=False):
        arr = np.ascontiguousarray(arr)
        n = arr.shape[1] if arr.ndim == 2 else 1
        a = {'bufferView': self.view(arr.tobytes(), target), 'componentType': CT[arr.dtype.type],
             'count': int(arr.shape[0]), 'type': TY[n]}
        if normalized:
            a['normalized'] = True
        if minmax:
            a['min'] = [float(x) for x in np.atleast_1d(arr.min(0))]
            a['max'] = [float(x) for x in np.atleast_1d(arr.max(0))]
        self.g['accessors'].append(a)
        return len(self.g['accessors']) - 1

    def image(self, png_bytes):
        bv = self.view(png_bytes)
        self.g.setdefault('images', []).append({'bufferView': bv, 'mimeType': 'image/png'})
        self.g.setdefault('samplers', [{'magFilter': 9729, 'minFilter': 9987}])
        self.g.setdefault('textures', []).append({'source': len(self.g['images']) - 1, 'sampler': 0})
        return len(self.g['textures']) - 1

    def material(self, name, color=(1, 1, 1, 1), rough=0.6, metal=0.0, tex=None, vcol=False):
        pbr = {'baseColorFactor': list(color), 'roughnessFactor': rough, 'metallicFactor': metal}
        if tex is not None:
            pbr['baseColorTexture'] = {'index': tex}
        self.g['materials'].append({'name': name, 'pbrMetallicRoughness': pbr})
        return len(self.g['materials']) - 1

    def save(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.g['buffers'] = [{'byteLength': len(self.bin)}]
        js = json.dumps(self.g, separators=(',', ':')).encode()
        js += b' ' * ((4 - len(js) % 4) % 4)
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(self.bin))
        out += struct.pack('<II', len(js), 0x4E4F534A) + js
        out += struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin)
        open(path, 'wb').write(out)


def read(path):
    """Return (gltf_json, accessor_reader). Uncompressed GLBs only."""
    b = open(path, 'rb').read()
    jl = struct.unpack_from('<I', b, 12)[0]
    g = json.loads(b[20:20 + jl])
    binc = b[20 + jl + 8:]
    NC = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5122: np.int16, 5120: np.int8}
    NN = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

    def acc(i):
        a = g['accessors'][i]
        bv = g['bufferViews'][a['bufferView']]
        dt = NC[a['componentType']]; n = NN[a['type']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride')
        isz = np.dtype(dt).itemsize * n
        if stride and stride != isz:
            raw = np.frombuffer(binc, np.uint8, a['count'] * stride, off).reshape(a['count'], stride)[:, :isz]
            arr = np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n)
        else:
            arr = np.frombuffer(binc, dt, a['count'] * n, off).reshape(a['count'], n)
        if n == 1:
            arr = arr[:, 0]
        if a.get('normalized'):
            arr = arr.astype(np.float32) / np.iinfo(dt).max
        return np.array(arr)
    return g, acc
