"""Read and extend an existing GLB in place: decode accessors to numpy, append new buffer data, write back.
Keeps every node, skin, material, texture and animation that is already in the file (used by expressions.py)."""
import json, struct
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        b = open(path, 'rb').read()
        jl = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + jl])
        o = 20 + jl
        bl = struct.unpack('<I', b[o:o + 4])[0]
        self.bin = bytearray(b[o + 8:o + 8 + bl])

    def acc(self, i):
        a = self.j['accessors'][i]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
        out = np.zeros((a['count'], n), dt)
        if 'bufferView' in a:
            bv = self.j['bufferViews'][a['bufferView']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            stride = bv.get('byteStride', n * dt.itemsize)
            if stride == n * dt.itemsize:
                out = np.frombuffer(self.bin, dt, a['count'] * n, off).reshape(-1, n).copy()
            else:
                for k in range(a['count']):
                    out[k] = np.frombuffer(self.bin, dt, n, off + k * stride)
        if 'sparse' in a:
            s = a['sparse']; iv = self.j['bufferViews'][s['indices']['bufferView']]; vv = self.j['bufferViews'][s['values']['bufferView']]
            idx = np.frombuffer(self.bin, CT[s['indices']['componentType']], s['count'], iv.get('byteOffset', 0) + s['indices'].get('byteOffset', 0))
            val = np.frombuffer(self.bin, dt, s['count'] * n, vv.get('byteOffset', 0) + s['values'].get('byteOffset', 0)).reshape(-1, n)
            out[idx] = val
        if a.get('normalized') and dt != np.float32:
            out = out.astype(np.float32) / np.iinfo(dt).max
        return out

    def add_view(self, data, target=None):
        while len(self.bin) % 4: self.bin.append(0)
        o = len(self.bin); self.bin.extend(data)
        bv = {'buffer': 0, 'byteOffset': o, 'byteLength': len(data)}
        if target: bv['target'] = target
        self.j['bufferViews'].append(bv); return len(self.j['bufferViews']) - 1

    def add_acc(self, a, ct, typ, target=None, minmax=False):
        a = np.ascontiguousarray(a, CT[ct]); i = self.add_view(a.tobytes(), target)
        d = {'bufferView': i, 'componentType': ct, 'count': len(a), 'type': typ}
        if minmax: d['min'] = np.atleast_2d(a).reshape(len(a), -1).min(0).tolist(); d['max'] = np.atleast_2d(a).reshape(len(a), -1).max(0).tolist()
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def add_sparse_vec3(self, delta, eps=1e-6):
        """morph target delta as a sparse accessor (only moved points are stored; the rest read as zero)"""
        delta = np.asarray(delta, np.float32); idx = np.nonzero(np.abs(delta).max(1) > eps)[0].astype(np.uint32)
        if not len(idx): idx = np.array([0], np.uint32)
        d = {'componentType': 5126, 'count': len(delta), 'type': 'VEC3',
             'min': delta.min(0).tolist(), 'max': delta.max(0).tolist(),
             'sparse': {'count': int(len(idx)),
                        'indices': {'bufferView': self.add_view(idx.tobytes()), 'componentType': 5125},
                        'values': {'bufferView': self.add_view(np.ascontiguousarray(delta[idx]).tobytes())}}}
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def save(self, path):
        while len(self.bin) % 4: self.bin.append(0)
        self.j['buffers'] = [{'byteLength': len(self.bin)}]
        js = json.dumps(self.j, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(self.bin)) + struct.pack('<II', len(js), 0x4E4F534A) + js \
            + struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin)
        open(path, 'wb').write(out); return len(out)
