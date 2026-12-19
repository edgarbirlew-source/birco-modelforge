"""Read and rewrite a published GLB in place: rig, moves, morph targets and every other part stay byte for byte; only
the images and material JSON a caller changes are new. Used by species_skin.py and style_export.py (and the same
approach as skin_detail.py from the dinosaur skin pass).

  g = Glb(path)
  g.acc(i)                    -> numpy array of accessor i
  g.image(i)                  -> PIL image of image i
  g.add_image(bytes, mime)    -> new texture index (shares the first sampler)
  g.set_image(i, bytes, mime) -> replace image i
  g.save(path)
"""
import json, struct, io, numpy as np
from PIL import Image

CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        b = open(path, 'rb').read()
        assert struct.unpack('<I', b[:4])[0] == 0x46546C67, 'not a GLB'
        jl = struct.unpack('<I', b[12:16])[0]
        self.J = json.loads(b[20:20 + jl])
        o = 20 + jl
        self.B = b[o + 8:o + 8 + struct.unpack('<I', b[o:o + 4])[0]] if len(b) > o else b''
        self.new = {}          # bufferView index -> bytes

    def view(self, i):
        if i in self.new: return self.new[i]
        bv = self.J['bufferViews'][i]; o = bv.get('byteOffset', 0)
        return self.B[o:o + bv['byteLength']]

    def acc(self, i):
        a = self.J['accessors'][i]; bv = self.J['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
        raw = self.view(a['bufferView']); off = a.get('byteOffset', 0); st = bv.get('byteStride', dt.itemsize * n)
        buf = np.frombuffer(raw, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=off)
        out = np.lib.stride_tricks.as_strided(buf, (a['count'], st), (st, 1))[:, :dt.itemsize * n].copy().view(dt).reshape(a['count'], n)
        if a.get('normalized') and dt.kind in 'ui': out = out.astype(np.float32) / np.iinfo(dt).max
        return out[:, 0] if n == 1 else out

    def image(self, i):
        return Image.open(io.BytesIO(self.view(self.J['images'][i]['bufferView'])))

    def tex_image(self, ti):
        return self.image(self.J['textures'][ti]['source'])

    def set_image(self, i, data, mime='image/jpeg'):
        im = self.J['images'][i]; self.new[im['bufferView']] = data; im['mimeType'] = mime

    def add_image(self, data, mime='image/jpeg', name=None):
        J = self.J; J['bufferViews'].append({'buffer': 0, 'byteLength': len(data)}); bi = len(J['bufferViews']) - 1; self.new[bi] = data
        J.setdefault('images', []).append({'bufferView': bi, 'mimeType': mime, **({'name': name} if name else {})})
        t = {'source': len(J['images']) - 1}
        if J.get('samplers'): t['sampler'] = 0
        else: J['samplers'] = [{'magFilter': 9729, 'minFilter': 9987}]; t['sampler'] = 0
        J.setdefault('textures', []).append(t); return len(J['textures']) - 1

    def use_ext(self, name):
        u = self.J.setdefault('extensionsUsed', [])
        if name not in u: u.append(name)

    def material(self, name):
        for k, m in enumerate(self.J['materials']):
            if m.get('name') == name: return k, m
        return None, None

    def prims(self, mat_index):
        return [p for m in self.J['meshes'] for p in m['primitives'] if p.get('material') == mat_index]

    def save(self, path):
        J = self.J; out = bytearray()
        for i, bv in enumerate(J['bufferViews']):
            data = self.view(i)
            while len(out) % 4: out.append(0)
            bv['byteOffset'] = len(out); bv['byteLength'] = len(data); out.extend(data)
        while len(out) % 4: out.append(0)
        J['buffers'] = [{'byteLength': len(out)}]
        js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
        glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
        open(path, 'wb').write(glb); return len(glb)


def jpg(im, q=90):
    o = io.BytesIO(); im.convert('RGB').save(o, 'JPEG', quality=q); return o.getvalue()


def png(im):
    o = io.BytesIO(); im.save(o, 'PNG', optimize=False); return o.getvalue()
