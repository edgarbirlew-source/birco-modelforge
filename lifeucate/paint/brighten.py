"""Brighter copy of a painted Lifeucate GLB: same mesh, same UVs, only the baked paint texture changes.

Edgar, 2026-12-17: the buildings "are very dull in color and I would like them brighter".
The paint is baked from the approved drawings, which carry their own soft shading; the viewer's
lights then shade it again, so it reads dull. This lifts the colours without touching any shape:
  1. the drawings' warm yellow cast is pulled WB of the way toward neutral, measured on the
     texture's own light, low-colour pixels (cream trim, white frames), so tans stay tan, not orange;
  2. value lifted with v' = 1 - (1 - v) ** LIFT (darks lift most, whites stay white);
  3. strong colours made stronger (s' = s + (SAT - 1) * s * s), pale ones left alone; alpha unchanged.

usage: python3 brighten.py in.glb out.glb [SAT LIFT WB]
"""
import io, json, struct, sys
import numpy as np
from PIL import Image

SAT, LIFT, WB = 1.6, 2.3, 0.35


def grade(img, sat=SAT, lift=LIFT, wb=WB):
    rgba = np.asarray(img.convert('RGBA')).astype(np.float32) / 255.0
    rgb, a = rgba[..., :3], rgba[..., 3:]
    mx0, mn0 = rgb.max(-1), rgb.min(-1)
    light = (a[..., 0] > 0.5) & (mx0 > 0.72) & ((mx0 - mn0) / np.maximum(mx0, 1e-6) < 0.3)
    if light.sum() > 500:
        ref = rgb[light].mean(0)
        gain = (ref.max() / np.maximum(ref, 1e-6)) ** wb
        rgb = np.clip(rgb * gain / gain.max() * (ref.max() / (ref * gain / gain.max()).max()), 0, 1)
    mx = rgb.max(-1, keepdims=True); mn = rgb.min(-1, keepdims=True)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    # colour direction inside the value: rgb = v * (1 - s * k) with k in [0, 1]
    k = np.where((mx - mn) > 1e-6, (mx - rgb) / np.maximum(mx - mn, 1e-6), 0)
    s2 = np.clip(s + (sat - 1) * s * s, 0, 1)
    v2 = 1 - (1 - v) ** lift
    out = v2 * (1 - s2 * k)
    return Image.fromarray((np.concatenate([np.clip(out, 0, 1), a], -1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def read_glb(path):
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    o = 20 + jl
    bl = struct.unpack('<I', b[o:o + 4])[0]
    return j, b[o + 8:o + 8 + bl]


def write_glb(path, j, bin_):
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    bin_ += b'\0' * (-len(bin_) % 4)
    total = 12 + 8 + len(js) + 8 + len(bin_)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js)
        f.write(struct.pack('<I4s', len(bin_), b'BIN\0')); f.write(bin_)


def brighten(src, dst, sat=SAT, lift=LIFT, wb=WB):
    j, bin_ = read_glb(src)
    img_views = {im['bufferView'] for im in j['images']}
    new, views = bytearray(), []
    for i, bv in enumerate(j['bufferViews']):
        data = bin_[bv.get('byteOffset', 0): bv.get('byteOffset', 0) + bv['byteLength']]
        if i in img_views:
            buf = io.BytesIO(); grade(Image.open(io.BytesIO(data)), sat, lift, wb).save(buf, 'PNG', optimize=True); data = buf.getvalue()
        new += b'\0' * (-len(new) % 4)
        bv = dict(bv); bv['byteOffset'] = len(new); bv['byteLength'] = len(data)
        new += data; views.append(bv)
    j['bufferViews'] = views
    j['buffers'] = [{'byteLength': len(new) + (-len(new) % 4)}]
    write_glb(dst, j, bytes(new))


if __name__ == '__main__':
    a = sys.argv[1:]
    brighten(a[0], a[1], *(float(x) for x in a[2:5]))
