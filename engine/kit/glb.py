"""Minimal glTF 2.0 binary writer/reader for kit assets (our own files only).

Writer input: nodes = [{name, t:[x,y,z], parent:name|None, extras:{}, prims:[{pos, nrm, uv?, idx, mat}]}],
materials = {name: {color:[r,g,b,a], metallic, roughness, emissive?:[r,g,b], clearcoat?:f, alpha?:'BLEND'|'MASK',
texture?: png-bytes, double?:bool}}. Positions are local to the node (node translation only; no rotation/scale),
so a wheel node's origin is its wheel centre as the game contract asks. No compression, no extensions beyond
KHR_materials_clearcoat / KHR_materials_emissive_strength (both optional for loaders)."""
import json, struct, hashlib
import numpy as np


def _pad(b, c=b'\0'):
    return b + c * ((4 - len(b) % 4) % 4)


def write(path, nodes, materials, asset_extras=None):
    bin_ = bytearray(); views = []; accs = []

    def add(arr, target, comp, typ, minmax=False):
        arr = np.ascontiguousarray(arr)
        off = len(bin_); bin_.extend(_pad(arr.tobytes()))
        views.append({'buffer': 0, 'byteOffset': off, 'byteLength': arr.nbytes, **({'target': target} if target else {})})
        a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(arr), 'type': typ}
        if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1

    mat_names = list(materials); mats = []; images = []; textures = []
    ext_used = set()
    for mn in mat_names:
        m = materials[mn]
        pbr = {'baseColorFactor': [float(x) for x in m.get('color', [1, 1, 1, 1])],
               'metallicFactor': float(m.get('metallic', 0.0)), 'roughnessFactor': float(m.get('roughness', 0.6))}
        if m.get('texture') is not None:
            off = len(bin_); bin_.extend(_pad(m['texture']))
            views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(m['texture'])})
            images.append({'bufferView': len(views) - 1, 'mimeType': 'image/png', 'name': mn + '_atlas'})
            textures.append({'source': len(images) - 1, 'sampler': 0})
            pbr['baseColorTexture'] = {'index': len(textures) - 1}
        o = {'name': mn, 'pbrMetallicRoughness': pbr}
        if m.get('emissive'):
            o['emissiveFactor'] = [float(x) for x in m['emissive']]
        if m.get('alpha'): o['alphaMode'] = m['alpha']
        if m.get('alpha') == 'MASK': o['alphaCutoff'] = 0.5
        if m.get('double'): o['doubleSided'] = True
        if m.get('clearcoat'):
            o.setdefault('extensions', {})['KHR_materials_clearcoat'] = {'clearcoatFactor': float(m['clearcoat']), 'clearcoatRoughnessFactor': 0.05}
            ext_used.add('KHR_materials_clearcoat')
        mats.append(o)

    gnodes = []; meshes = []; index = {}
    for n in nodes:
        o = {'name': n['name']}
        if n.get('t') is not None and any(abs(x) > 0 for x in n['t']): o['translation'] = [float(x) for x in n['t']]
        if n.get('extras'): o['extras'] = n['extras']
        prims = []
        for p in n.get('prims', []):
            if len(p['idx']) == 0: continue
            at = {'POSITION': add(np.asarray(p['pos'], np.float32), 34962, 5126, 'VEC3', True),
                  'NORMAL': add(np.asarray(p['nrm'], np.float32), 34962, 5126, 'VEC3')}
            if p.get('uv') is not None: at['TEXCOORD_0'] = add(np.asarray(p['uv'], np.float32), 34962, 5126, 'VEC2')
            idx = np.asarray(p['idx'], np.uint32).reshape(-1)
            prims.append({'attributes': at, 'indices': add(idx, 34963, 5125, 'SCALAR'), 'material': mat_names.index(p['mat'])})
        if prims:
            meshes.append({'name': n['name'], 'primitives': prims}); o['mesh'] = len(meshes) - 1
        index[n['name']] = len(gnodes); gnodes.append(o)
    roots = []
    for n in nodes:
        if n.get('parent'):
            gnodes[index[n['parent']]].setdefault('children', []).append(index[n['name']])
        else:
            roots.append(index[n['name']])
    J = {'asset': {'version': '2.0', 'generator': 'BIRCO ModelForge kit', **({'extras': asset_extras} if asset_extras else {})},
         'scene': 0, 'scenes': [{'nodes': roots}], 'nodes': gnodes, 'meshes': meshes, 'materials': mats,
         'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(bin_)}]}
    if images: J['images'] = images; J['textures'] = textures; J['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}]
    if ext_used: J['extensionsUsed'] = sorted(ext_used)
    js = _pad(json.dumps(J, separators=(',', ':')).encode(), b' ')
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js \
        + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
    open(path, 'wb').write(out)
    return len(out)


def read(path):
    """-> (json, {node_name: {'t', 'extras', 'prims':[{pos,nrm,uv,idx,mat}], 'parent'}}, images{name: bytes})"""
    f = open(path, 'rb').read()
    jl = struct.unpack('<I', f[12:16])[0]; J = json.loads(f[20:20 + jl]); B = f[20 + jl + 8:]
    NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}; DT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}

    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; n = NC[a['type']]
        d = np.frombuffer(B, DT[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0))
        return d.reshape(-1, n) if n > 1 else d
    parent = {c: i for i, n in enumerate(J['nodes']) for c in n.get('children', [])}
    out = {}
    for i, n in enumerate(J['nodes']):
        prims = []
        if 'mesh' in n:
            for p in J['meshes'][n['mesh']]['primitives']:
                A = p['attributes']
                prims.append({'pos': acc(A['POSITION']), 'nrm': acc(A['NORMAL']) if 'NORMAL' in A else None,
                              'uv': acc(A['TEXCOORD_0']) if 'TEXCOORD_0' in A else None, 'idx': acc(p['indices']).reshape(-1, 3),
                              'mat': J['materials'][p['material']]['name']})
        out[n['name']] = {'t': n.get('translation', [0, 0, 0]), 'extras': n.get('extras', {}), 'prims': prims,
                          'parent': J['nodes'][parent[i]]['name'] if i in parent else None}
    imgs = {}
    for im in J.get('images', []):
        v = J['bufferViews'][im['bufferView']]; imgs[im.get('name', '')] = B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    return J, out, imgs


def geom_hash(prims):
    h = hashlib.sha256()
    for p in prims:
        h.update(np.round(np.asarray(p['pos'], np.float64), 5).astype(np.float32).tobytes()); h.update(np.asarray(p['idx'], np.uint32).tobytes())
    return h.hexdigest()[:16]


def mat_hash(m):
    m = {k: (hashlib.sha256(v).hexdigest() if isinstance(v, (bytes, bytearray)) else v) for k, v in m.items()}
    return hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:16]
