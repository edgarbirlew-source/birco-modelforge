import json, struct, numpy as np
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
class G:
    def __init__(s, p):
        raw = open(p, 'rb').read(); jl = struct.unpack_from('<I', raw, 12)[0]
        s.g = json.loads(raw[20:20 + jl]); s.B = bytearray(raw[28 + jl:])
    def acc(s, i):
        g = s.g; a = g['accessors'][i]; ct = CT[a['componentType']]; k = NC[a['type']]
        if 'bufferView' not in a:
            out = np.zeros((a['count'], k), ct); v = None
        else: v = g['bufferViews'][a['bufferView']]
        if v is None: pass
        else:
          off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0); it = np.dtype(ct).itemsize
        if v is None: pass
        elif st and st != k * it:
            out = np.frombuffer(bytes(s.B), np.uint8, count=st * a['count'], offset=off).reshape(-1, st)[:, :k * it].copy().view(ct).reshape(a['count'], k)
        else:
            out = np.frombuffer(bytes(s.B), ct, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()
        if 'sparse' in a:
            sp = a['sparse']; iv = g['bufferViews'][sp['indices']['bufferView']]; vv = g['bufferViews'][sp['values']['bufferView']]
            idx = np.frombuffer(bytes(s.B), CT[sp['indices']['componentType']], count=sp['count'], offset=iv.get('byteOffset', 0) + sp['indices'].get('byteOffset', 0))
            val = np.frombuffer(bytes(s.B), ct, count=sp['count'] * k, offset=vv.get('byteOffset', 0) + sp['values'].get('byteOffset', 0)).reshape(-1, k)
            out[idx] = val
        if a.get('normalized') and ct != np.float32: out = out.astype(np.float32) / np.iinfo(ct).max
        return out if k > 1 else out[:, 0]
    def add(s, arr, ctype, typ, target=None, minmax=False):
        arr = np.ascontiguousarray(arr.astype(CT[ctype])); s.B += b'\0' * ((-len(s.B)) % 4); off = len(s.B); s.B += arr.tobytes()
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': arr.nbytes}
        if target: v['target'] = target
        s.g['bufferViews'].append(v)
        a = {'bufferView': len(s.g['bufferViews']) - 1, 'componentType': ctype, 'count': len(arr), 'type': typ}
        if minmax: a['min'] = arr.reshape(len(arr), -1).min(0).tolist(); a['max'] = arr.reshape(len(arr), -1).max(0).tolist()
        s.g['accessors'].append(a); return len(s.g['accessors']) - 1
    def save(s, p):
        import sys; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..')); from load import repack
        B = repack(s.g, bytes(s.B)); B += b'\0' * ((-len(B)) % 4)
        s.g['buffers'][0]['byteLength'] = len(B)
        j = json.dumps(s.g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4)
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + B
        open(p, 'wb').write(out)
    def local(s, i):
        n = s.g['nodes'][i]
        if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
        t = np.array(n.get('translation', [0, 0, 0.])); q = np.array(n.get('rotation', [0, 0, 0, 1.])); sc = np.array(n.get('scale', [1, 1, 1.]))
        x, y, z, w = q; R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        M = np.eye(4); M[:3, :3] = R * sc; M[:3, 3] = t; return M
    def worlds(s):
        par = {}
        for i, n in enumerate(s.g['nodes']):
            for c in n.get('children', []): par[c] = i
        Wd = {}
        def w(i):
            if i not in Wd: Wd[i] = (w(par[i]) if i in par else np.eye(4)) @ s.local(i)
            return Wd[i]
        for i in range(len(s.g['nodes'])): w(i)
        s.par = par; return Wd
    def node(s, name): return [i for i, n in enumerate(s.g['nodes']) if n.get('name') == name][0]
    def prim(s, mesh, k=0): return s.g['meshes'][mesh]['primitives'][k]
def tx(M, P): return P @ M[:3, :3].T + M[:3, 3]
