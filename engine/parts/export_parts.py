"""Write one GLB with one node per named part. Same triangles, same texture (stored once), same smooth normals."""
import json, struct, numpy as np, io
KIND_MAT = [('glass', ('windshield', 'rear_window', 'side_glass')), ('lamp', ('headlamp', 'tail_lamp', 'grille_lamp')),
            ('tyre_wheel', ('wheel',)), ('mirror', ('mirror',)), ('grille', ('grille',)), ('bumper', ('bumper',)), ('trim', ('trim',)),
            ('underbody', ('underbody',)), ('paint', ())]
def mat_of(nm):
    for k, pre in KIND_MAT:
        if any(nm.startswith(p) for p in pre): return k
    return 'paint'
def source_image(glb_path):
    """the first image's original bytes and type, so the texture is stored exactly as built (no re-encode)"""
    b = open(glb_path, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bin0 = 20 + jl + 8
    im = (j.get('images') or [None])[0]
    if not im or 'bufferView' not in im: return None
    v = j['bufferViews'][im['bufferView']]; o = bin0 + v.get('byteOffset', 0); return b[o:o + v['byteLength']], im.get('mimeType', 'image/png')
def write(m, names, path, extras=None, image=None):
    V = m.vertices.astype(np.float32); N = m.vertex_normals.astype(np.float32); UV = m.visual.uv.astype(np.float32).copy(); UV[:, 1] = 1 - UV[:, 1]
    if image: png, mime = image
    else: img = m.visual.material.baseColorTexture; bio = io.BytesIO(); img.save(bio, format='PNG'); png = bio.getvalue(); mime = 'image/png'
    rough = float(getattr(m.visual.material, 'roughnessFactor', None) or 0.9)
    blob = bytearray(); views = []; accs = []
    def add(arr, target=None):
        while len(blob) % 4: blob.append(0)
        off = len(blob); b = arr.tobytes(); blob.extend(b); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), **({'target': target} if target else {})}); return len(views) - 1
    def acc(arr, typ, ct, target, mm=False):
        v = add(arr, target); a = {'bufferView': v, 'componentType': ct, 'count': len(arr), 'type': typ}
        if mm: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    order = sorted(set(names), key=lambda x: (mat_of(x) != 'paint', x))
    kinds = sorted(set(mat_of(x) for x in order)); mats = []
    for k in kinds:
        mats.append({'name': k, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': rough}})
    meshes = []; nodes = []
    for nm in order:
        f = m.faces[names == nm]; vi, inv = np.unique(f.ravel(), return_inverse=True); idx = inv.reshape(-1).astype(np.uint32)
        p = acc(V[vi], 'VEC3', 5126, 34962, True); n = acc(N[vi], 'VEC3', 5126, 34962); t = acc(UV[vi], 'VEC2', 5126, 34962); i = acc(idx, 'SCALAR', 5125, 34963)
        meshes.append({'name': nm, 'primitives': [{'attributes': {'POSITION': p, 'NORMAL': n, 'TEXCOORD_0': t}, 'indices': i, 'material': kinds.index(mat_of(nm))}]})
        nodes.append({'name': nm, 'mesh': len(meshes) - 1})
    iv = add(np.frombuffer(png, np.uint8))
    nodes.append({'name': 'parts', 'children': list(range(len(meshes))), **({'extras': extras} if extras else {})})
    j = {'asset': {'version': '2.0', 'generator': 'ModelForge split_parts'}, 'scene': 0, 'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes, 'meshes': meshes,
         'materials': mats, 'textures': [{'source': 0, 'sampler': 0}], 'samplers': [{'magFilter': 9729, 'minFilter': 9987}], 'images': [{'bufferView': iv, 'mimeType': mime}],
         'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    while len(blob) % 4: blob.append(0)
    j['buffers'][0]['byteLength'] = len(blob)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
    open(path, 'wb').write(out); return len(order)
