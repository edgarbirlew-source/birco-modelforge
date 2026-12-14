"""small GLB helpers: read the first mesh, add smooth normals (welded across UV seams), write back"""
import struct, json, numpy as np

def read(path):
    b = open(path, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); bn = b[20 + jl + 8:]
    return J, bytearray(bn)

def acc(J, bn, i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    T = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(bytes(bn[o:o + a['count'] * n * np.dtype(T).itemsize]), T).reshape(-1, n)

def write(J, bn, path):
    J['buffers'] = [{'byteLength': len(bn)}]; js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); bn = bytes(bn) + b'\0' * (-len(bn) % 4)
    open(path, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(bn)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(bn)) + b'BIN\0' + bn)

def add_normals(src, dst):
    J, bn = read(src)
    for m in J['meshes']:
        for pr in m['primitives']:
            if 'NORMAL' in pr['attributes']: continue
            P = acc(J, bn, pr['attributes']['POSITION']).astype(np.float64); I = acc(J, bn, pr['indices']).reshape(-1, 3).astype(np.int64)
            key = np.round(P * 1e4).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
            fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros((inv.max() + 1, 3))
            for k in range(3): np.add.at(N, inv[I[:, k]], fn)
            N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); Nv = N[inv].astype(np.float32)
            off = len(bn); bn += Nv.tobytes(); J['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': Nv.nbytes, 'target': 34962})
            J['accessors'].append({'bufferView': len(J['bufferViews']) - 1, 'componentType': 5126, 'count': len(Nv), 'type': 'VEC3'}); pr['attributes']['NORMAL'] = len(J['accessors']) - 1
    write(J, bn, dst)
