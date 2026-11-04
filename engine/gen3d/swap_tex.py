# usage: python swap_tex.py IN.glb NEW_TEXTURE.png OUT.glb  -> same GLB with its base colour image replaced
import sys, json, struct, io
from PIL import Image
src, tex, out = sys.argv[1:4]
b = open(src, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); binb = bytearray(b[20 + L + 8:])
buf = io.BytesIO(); Image.open(tex).convert('RGB').save(buf, 'PNG', optimize=True); data = buf.getvalue()
while len(binb) % 4: binb.append(0)
off = len(binb); binb.extend(data); j['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
im = j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
im['bufferView'] = len(j['bufferViews']) - 1; im['mimeType'] = 'image/png'
while len(binb) % 4: binb.append(0)
j['buffers'][0]['byteLength'] = len(binb)
js = json.dumps(j, separators=(',', ':')).encode()
while len(js) % 4: js += b' '
open(out, 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(js) + len(binb)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(binb)) + b'BIN\x00' + bytes(binb))
print('WROTE', out)
