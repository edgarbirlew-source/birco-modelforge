"""Small GLB editor (numpy only): read every buffer (the GLB's own and any file it points to), replace or extend a
primitive's attributes, indices or morph shapes, then write one self-contained GLB that keeps only what the scene uses.
Used by tools/cohen_player_v3.py (issue #663)."""
import json, os, struct, numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
DIM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
TYPE = {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}


class Glb:
    def __init__(self, path, base_dir=None):
        b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
        self.J = json.loads(b[20:20 + n]); bs = 20 + n + 8
        own = b[bs:bs + struct.unpack('<I', b[20 + n:24 + n])[0]] if len(b) > 20 + n + 8 else b''
        base_dir = base_dir or os.path.dirname(path)
        self.bufs = [open(os.path.normpath(os.path.join(base_dir, B['uri'])), 'rb').read() if 'uri' in B else own for B in self.J['buffers']]
        self.new = {}   # accessor index -> replacement array (raw dtype)

    def _raw(self, bv, off, comp, d, count):
        v = self.J['bufferViews'][bv]; dt = np.dtype(CT[comp]); st = v.get('byteStride', dt.itemsize * d); off = v.get('byteOffset', 0) + off
        buf = self.bufs[v['buffer']]
        raw = np.frombuffer(buf[off:off + st * (count - 1) + dt.itemsize * d], dtype=np.uint8)
        return np.lib.stride_tricks.as_strided(raw, shape=(count, d * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(count, d)

    def raw(self, i):
        """accessor values in their stored dtype (no normalising)"""
        if i in self.new: return self.new[i]
        a = self.J['accessors'][i]; d = DIM[a['type']]
        out = self._raw(a['bufferView'], a.get('byteOffset', 0), a['componentType'], d, a['count']) if 'bufferView' in a else np.zeros((a['count'], d), CT[a['componentType']])
        sp_ = a.get('sparse')
        if sp_:
            ix = self._raw(sp_['indices']['bufferView'], sp_['indices'].get('byteOffset', 0), sp_['indices']['componentType'], 1, sp_['count']).ravel()
            out[ix] = self._raw(sp_['values']['bufferView'], sp_['values'].get('byteOffset', 0), a['componentType'], d, sp_['count'])
        return out

    def get(self, i):
        out = self.raw(i); a = self.J['accessors'][i]
        if a.get('normalized'): out = out.astype(np.float32) / np.iinfo(out.dtype).max
        return out

    def add(self, arr, like=None, normalized=False, sparse=False):
        arr = np.asarray(arr); arr = arr.reshape(len(arr), -1)
        comp = {np.dtype(v): k for k, v in CT.items()}[arr.dtype]
        a = {'componentType': comp, 'count': int(len(arr)), 'type': TYPE[arr.shape[1]], '_sparse': sparse}
        if normalized: a['normalized'] = True
        self.J['accessors'].append(a); i = len(self.J['accessors']) - 1; self.new[i] = arr; return i

    # nodes / primitives
    def node(self, name): return next(k for k, x in enumerate(self.J['nodes']) if x.get('name') == name and 'mesh' in x)
    def prim(self, name, p=0): return self.J['meshes'][self.J['nodes'][self.node(name)]['mesh']]['primitives'][p]

    def write(self, path):
        J = self.J; scene = J['scenes'][J.get('scene', 0)]
        reach = set(); st = list(scene['nodes'])
        while st:
            k = st.pop()
            if k in reach: continue
            reach.add(k); st += J['nodes'][k].get('children', [])
        for k, x in enumerate(J['nodes']):   # nodes outside the scene keep their place (skins, moves) but lose their mesh
            if k not in reach: x.pop('mesh', None); x.pop('skin', None)
        used_m = sorted({x['mesh'] for x in J['nodes'] if 'mesh' in x}); mm = {o: n for n, o in enumerate(used_m)}
        J['meshes'] = [J['meshes'][o] for o in used_m]
        for x in J['nodes']:
            if 'mesh' in x: x['mesh'] = mm[x['mesh']]
        used_s = sorted({x['skin'] for x in J['nodes'] if 'skin' in x}); sm = {o: n for n, o in enumerate(used_s)}
        J['skins'] = [J['skins'][o] for o in used_s]
        for x in J['nodes']:
            if 'skin' in x: x['skin'] = sm[x['skin']]
        if not J['skins']: J.pop('skins')
        mats = sorted({p['material'] for m in J['meshes'] for p in m['primitives'] if 'material' in p}); mtm = {o: n for n, o in enumerate(mats)}
        J['materials'] = [J['materials'][o] for o in mats]
        for m in J['meshes']:
            for p in m['primitives']:
                if 'material' in p: p['material'] = mtm[p['material']]
        tex = set()
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.endswith('Texture') and isinstance(v, dict) and 'index' in v: tex.add(v['index'])
                    walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(J['materials']); tex = sorted(tex); tm = {o: n for n, o in enumerate(tex)}
        def rewalk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.endswith('Texture') and isinstance(v, dict) and 'index' in v: v['index'] = tm[v['index']]
                    rewalk(v)
            elif isinstance(o, list):
                for v in o: rewalk(v)
        rewalk(J['materials'])
        J['textures'] = [J['textures'][o] for o in tex] if tex else []
        imgs = sorted({t['source'] for t in J['textures']}); im = {o: n for n, o in enumerate(imgs)}
        for t in J['textures']: t['source'] = im[t['source']]
        img_bytes = []
        for o in imgs:
            I = J['images'][o]; v = J['bufferViews'][I['bufferView']]; off = v.get('byteOffset', 0)
            img_bytes.append((dict(I), self.bufs[v['buffer']][off:off + v['byteLength']]))
        # accessors in use
        uses = {}   # accessor -> kind
        for m in J['meshes']:
            for p in m['primitives']:
                for a in p['attributes'].values(): uses[a] = 'vertex'
                if 'indices' in p: uses[p['indices']] = 'index'
                for t in p.get('targets', []):
                    for a in t.values(): uses[a] = 'target'
        for s in J.get('skins', []):
            if 'inverseBindMatrices' in s: uses[s['inverseBindMatrices']] = 'other'
        for an in J.get('animations', []):
            for s in an['samplers']: uses[s['input']] = 'other'; uses[s['output']] = 'other'
        order = sorted(uses); am = {o: n for n, o in enumerate(order)}
        BUF = bytearray(); views = []; accs = []
        def view(arr, target=None):
            while len(BUF) % 4: BUF.append(0)
            b = np.ascontiguousarray(arr).tobytes(); v = {'buffer': 0, 'byteOffset': len(BUF), 'byteLength': len(b)}
            if target: v['target'] = target
            views.append(v); BUF.extend(b); return len(views) - 1
        for o in order:
            a = dict(J['accessors'][o]); kind = uses[o]; arr = self.raw(o); sparse = a.pop('_sparse', False) or ('sparse' in a and 'bufferView' not in a)
            a.pop('sparse', None); a.pop('bufferView', None); a.pop('byteOffset', None)
            if kind == 'vertex' and arr.dtype.itemsize * arr.shape[1] % 4:   # keep vertex elements 4-byte aligned
                arr = arr.astype(np.float32) / (np.iinfo(arr.dtype).max if a.get('normalized') else 1); a.pop('normalized', None); a['componentType'] = 5126
            a['count'] = int(len(arr)); a['type'] = TYPE[arr.shape[1]]
            if kind in ('vertex', 'target') and a['type'] == 'VEC3' and arr.dtype == np.float32:
                a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
            else: a.pop('min', None); a.pop('max', None)
            if kind == 'other' and 'min' in J['accessors'][o] and o not in self.new: a['min'] = J['accessors'][o]['min']; a['max'] = J['accessors'][o]['max']
            if sparse and kind == 'target':
                ix = np.where(np.abs(arr.astype(np.float32)).max(1) > 1e-7)[0].astype(np.uint32)
                if len(ix) == 0: ix = np.array([0], np.uint32)
                a['sparse'] = {'count': int(len(ix)), 'indices': {'bufferView': view(ix), 'componentType': 5125}, 'values': {'bufferView': view(arr[ix])}}
                a['min'] = np.minimum(arr.min(0), 0).tolist(); a['max'] = np.maximum(arr.max(0), 0).tolist()
            else:
                a['bufferView'] = view(arr, {'vertex': 34962, 'target': 34962, 'index': 34963}.get(kind))
            accs.append(a)
        def remap(p):
            p['attributes'] = {k: am[v] for k, v in p['attributes'].items()}
            if 'indices' in p: p['indices'] = am[p['indices']]
            if 'targets' in p: p['targets'] = [{k: am[v] for k, v in t.items()} for t in p['targets']]
        for m in J['meshes']:
            for p in m['primitives']: remap(p)
        for s in J.get('skins', []):
            if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = am[s['inverseBindMatrices']]
        for an in J.get('animations', []):
            for s in an['samplers']: s['input'] = am[s['input']]; s['output'] = am[s['output']]
        J['images'] = []
        for I, by in img_bytes:
            I['bufferView'] = view(np.frombuffer(by, np.uint8)); J['images'].append(I)
        if not J['images']: J.pop('images'); J.pop('textures', None)
        J['accessors'] = accs; J['bufferViews'] = views; J['buffers'] = [{'byteLength': len(BUF)}]
        exts = set(J.get('extensionsUsed', [])) - {'EXT_meshopt_compression'}
        J['extensionsUsed'] = sorted(exts); J.pop('extensionsRequired', None)
        if not J['extensionsUsed']: J.pop('extensionsUsed')
        while len(BUF) % 4: BUF.append(0)
        js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(BUF)))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(BUF), 0x004E4942)); f.write(BUF)
