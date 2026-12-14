"""Test for tools/glb_quality_gate.py: a noisy, holey, speckled 300,000 triangle model (the Workbench 'Curly Haired Girl' defect) must fail;
a clean sphere and a clean chibi-sized model must pass.   python tools/test_glb_quality_gate.py"""
import json, math, os, random, struct, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_quality_gate as g


def sphere(n_lat, n_lon, r=0.5, noise=0.0, hole=0.0, rng=None):
    rng = rng or random.Random(1); pos = []; idx = []
    for i in range(n_lat + 1):
        th = math.pi * i / n_lat
        for k in range(n_lon + 1):
            ph = 2 * math.pi * (k % n_lon) / n_lon; rr = r * (1 + (rng.uniform(-noise, noise) if 0 < i < n_lat and k < n_lon else 0))
            if k == n_lon: pos.append(pos[-n_lon])
            else: pos.append((rr * math.sin(th) * math.cos(ph), rr * math.cos(th), rr * math.sin(th) * math.sin(ph)))
    for i in range(n_lat):
        for k in range(n_lon):
            a = i * (n_lon + 1) + k; b = a + n_lon + 1
            for t in ((a, b, a + 1), (a + 1, b, b + 1)):
                if (i == 0 and t[0] == a) or (i == n_lat - 1 and t[0] == a + 1): continue  # pole triangles would be zero area
                if hole and rng.random() < hole: continue
                idx += t
    return pos, idx


def specks(pos, idx, count, rng):
    for _ in range(count):
        c = (rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(-.6, .6)); b = len(pos)
        pos += [c, (c[0] + .004, c[1], c[2]), (c[0], c[1] + .004, c[2])]; idx += [b, b + 1, b + 2]


def glb(path, pos, idx):
    pb = b''.join(struct.pack('<3f', *p) for p in pos); ib = struct.pack('<%dI' % len(idx), *idx)
    lo = [min(p[k] for p in pos) for k in range(3)]; hi = [max(p[k] for p in pos) for k in range(3)]
    j = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(pb) + len(ib)}],
         'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(pb)}, {'buffer': 0, 'byteOffset': len(pb), 'byteLength': len(ib)}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(pos), 'type': 'VEC3', 'min': lo, 'max': hi}, {'bufferView': 1, 'componentType': 5125, 'count': len(idx), 'type': 'SCALAR'}],
         'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1}]}], 'nodes': [{'mesh': 0}], 'scenes': [{'nodes': [0]}], 'scene': 0}
    jb = json.dumps(j).encode(); jb += b' ' * (-len(jb) % 4); bb = pb + ib; bb += b'\0' * (-len(bb) % 4)
    out = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(jb) + 8 + len(bb)) + struct.pack('<I', len(jb)) + b'JSON' + jb + struct.pack('<I', len(bb)) + b'BIN\0' + bb
    open(path, 'wb').write(out)


def main():
    rng = random.Random(7); d = tempfile.mkdtemp(); fails = []
    # 1. the defect: ~300k triangles, lumpy, holes, speckles
    pos, idx = sphere(410, 410, noise=0.08, hole=0.15, rng=rng); specks(pos, idx, 300, rng)
    bad = os.path.join(d, 'bad.glb'); glb(bad, pos, idx); errs, info = g.check(bad, 'character')
    print('bad ', info['tris'], 'tris ->', errs)
    if info['tris'] < 250000 or not any('budget' in e for e in errs): fails.append('300k model not stopped by the triangle budget')
    # 2. same defect, under the budget: the mesh gate must still catch noise, holes and speckles
    pos, idx = sphere(60, 60, noise=0.08, hole=0.15, rng=rng); specks(pos, idx, 20, rng)
    mid = os.path.join(d, 'mid.glb'); glb(mid, pos, idx); errs, info = g.check(mid, 'character')
    print('mid ', info['tris'], 'tris ->', errs)
    for word in ('speckle', 'noisy', 'holes'):
        if not any(word in e for e in errs): fails.append('mesh gate missed: ' + word)
    # 3. clean models pass
    pos, idx = sphere(40, 60); ok = os.path.join(d, 'ok.glb'); glb(ok, pos, idx); errs, info = g.check(ok, 'chibi')
    print('good', info['tris'], 'tris ->', errs)
    if errs: fails.append('clean sphere failed: %s' % errs)
    # 4. waiver lets a heavy viewer model through, and says why
    errs, info = g.check(bad, 'character', waiver='viewer-only')
    if errs: fails.append('waiver ignored')
    print('FAIL' if fails else 'PASS', fails or '')
    sys.exit(1 if fails else 0)


if __name__ == '__main__': main()
