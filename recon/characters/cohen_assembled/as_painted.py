# Show Cohen "as painted" (Edgar 2026-11-30 01:15Z: "it needs to be the face from the version in these screenshots",
# i.e. the review sheet). His paint comes from his photos, so the light is already in it; the sheet shows it unlit.
# The viewers lit it a second time (and the head had no normals, so it shaded flat): darker, browner, duller.
# This marks every photo-painted part KHR_materials_unlit + extras.mf_as_painted (viewers skip tone mapping on those),
# so the Workbench and the review page show the same face as the sheet. Plain-colour parts (hands, soles) stay lit.
# Usage: python as_painted.py in.glb out.glb
import sys, json, struct
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); rest = b[20 + n:]
PAINTED = {'cohen_skin'}                                     # photo texture: body, hoodie, shorts, shoes
mats = j.setdefault('materials', [])
def flag(m):
    m.setdefault('extensions', {})['KHR_materials_unlit'] = {}
    m.setdefault('extras', {})['mf_as_painted'] = True
for m in mats:
    if m.get('name') in PAINTED: flag(m)
vc = {'name': 'as_painted_vertex', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}}
flag(vc); mats.append(vc); iv = len(mats) - 1
for me in j['meshes']:
    for p in me['primitives']:
        if p.get('material') is None and 'COLOR_0' in p['attributes']: p['material'] = iv     # head, eyes, neck pieces
ext = j.setdefault('extensionsUsed', [])
if 'KHR_materials_unlit' not in ext: ext.append('KHR_materials_unlit')
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
out = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<I', len(js)) + b'JSON' + js + rest
open(sys.argv[2], 'wb').write(out); print('as painted:', sys.argv[2], len(out), 'bytes')
