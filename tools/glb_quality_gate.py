"""Triangle budget and quality gate for GLB models (no numpy, standard library only).

Why: the first Workbench test character (Curly Haired Girl, 300,000 triangles) had a noisy lumpy hair shell with holes and speckles, a blank
face and mitten hands. A model like that must never be published, and it is far too heavy for a phone. This gate is what a model
has to pass before it can be listed as a game or phone model:

  1. triangle budget by class (game characters 60,000, Lifeucate chibi characters 6,000, parts 3,000; viewer-only models are exempt and say so),
  2. finite positions and valid indices,
  3. degenerate triangles (zero area),
  4. non-manifold edges (an edge shared by 3 or more faces, welded on position),
  5. speckle: tiny detached shells (under 12 triangles and under 2 cm across) and floating specks,
  6. noise: share of sharp creases (faces meeting at more than 100 degrees) inside one shell, which is what a lumpy shell looks like,
  7. holes: share of boundary edges (an edge used by one face) in a shell that should be closed; open shells are allowed for sheets listed in `open_ok`,
  8. a readable face for characters that declare one (`face: true`): checked by render in lifeucate/render/chibi_face_check.py (not here).

Used by tools/models_check.py for every library model and by lifeucate/check_chibi.mjs (same limits, JS port with a see-through ray test).

    python tools/glb_quality_gate.py model.glb [--class character|chibi|part] [--json]
"""
import json, math, os, struct, sys

BUDGET = {'character': 60000, 'chibi': 6000, 'part': 3000, 'prop': 60000}
LIMITS = {'sharp_share': 0.12, 'tiny_shell_tris': 12, 'tiny_shell_size': 0.02, 'tiny_shells_max': 0, 'boundary_share': 0.25, 'non_manifold': 0, 'degenerate_share': 0.002, 'mesh_check_max_tris': 80000}
CT = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def load(path):
    b = open(path, 'rb').read()
    if b[:4] != b'glTF': raise ValueError('not a GLB')
    jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); off = 20 + jl + 8
    return j, b[off:]


def read(j, bin_, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]; n = NC[a['type']]; fmt, sz = CT[a['componentType']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride') or n * sz; out = []
    for i in range(a['count']):
        out.append(struct.unpack_from('<' + fmt * n, bin_, start + i * stride))
    return out


def tri_count(j):
    return sum(j['accessors'][p['indices']]['count'] // 3 if 'indices' in p else j['accessors'][p['attributes']['POSITION']]['count'] // 3 for m in j.get('meshes', []) for p in m['primitives'])


def mesh_metrics(pos, idx):
    q = 1.0 / 2e-5; wid = {}; weld = []
    for p in pos:
        k = (round(p[0] * q), round(p[1] * q), round(p[2] * q)); weld.append(wid.setdefault(k, len(wid)))
    par = list(range(len(wid)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    T = len(idx) // 3; edges = {}; fnorm = [None] * T; degenerate = 0; tarea = [0.0] * T
    for t in range(T):
        a, b, c = idx[t * 3:t * 3 + 3]; A, B, C = pos[a], pos[b], pos[c]
        u = (B[0] - A[0], B[1] - A[1], B[2] - A[2]); v = (C[0] - A[0], C[1] - A[1], C[2] - A[2]); n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); l = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2); tarea[t] = l / 2
        if l < 1e-12: degenerate += 1
        else: fnorm[t] = (n[0] / l, n[1] / l, n[2] / l)
        w = (weld[a], weld[b], weld[c])
        for k in range(3):
            p, r = w[k], w[(k + 1) % 3]
            if p == r: continue
            edges.setdefault((p, r) if p < r else (r, p), []).append(t); rp, rq = find(p), find(r)
            if rp != rq: par[rp] = rq
    shell = [find(weld[idx[t * 3]]) for t in range(T)]; stris = {}; sbb = {}
    for t in range(T):
        s = shell[t]; stris[s] = stris.get(s, 0) + 1; bb = sbb.setdefault(s, [1e9, 1e9, 1e9, -1e9, -1e9, -1e9])
        for k in range(3):
            p = pos[idx[t * 3 + k]]
            for d in range(3): bb[d] = min(bb[d], p[d]); bb[d + 3] = max(bb[d + 3], p[d])
    boundary = nonman = sharp = inner = 0; cs = math.cos(math.radians(100))
    sb = {}
    for e, ts in edges.items():
        if len(ts) == 1: boundary += 1; sb[shell[ts[0]]] = sb.get(shell[ts[0]], 0) + 1
        elif len(ts) > 2: nonman += 1
        else:
            n1, n2 = fnorm[ts[0]], fnorm[ts[1]]
            if n1 and n2:
                inner += 1
                if n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2] < cs: sharp += 1
    tiny = sum(1 for s, n in stris.items() if n < LIMITS['tiny_shell_tris'] and max(sbb[s][d + 3] - sbb[s][d] for d in range(3)) < LIMITS['tiny_shell_size'])
    return {'tris': T, 'shells': len(stris), 'degenerate_share': degenerate / max(1, T), 'non_manifold': nonman, 'sharp_share': sharp / max(1, inner), 'boundary_share': boundary / max(1, len(edges)), 'tiny_shells': tiny}


def check(path, cls='character', waiver=None, open_ok=False):
    j, bin_ = load(path); errs = []; tris = tri_count(j); info = {'tris': tris, 'class': cls}
    if waiver: info['waiver'] = waiver
    elif tris > BUDGET[cls]: errs.append(f'{tris} triangles is over the {cls} budget of {BUDGET[cls]}')
    if waiver: return errs, info
    if tris > LIMITS['mesh_check_max_tris'] or 'EXT_meshopt_compression' in (j.get('extensionsRequired') or []) or 'KHR_draco_mesh_compression' in (j.get('extensionsRequired') or []): info['mesh_checked'] = False; return errs, info
    agg = {'degenerate_share': 0, 'non_manifold': 0, 'tiny_shells': 0, 'sharp_share': 0, 'boundary_share': 0}; tot = 0
    for m in j['meshes']:
        for p in m['primitives']:
            pos = read(j, bin_, p['attributes']['POSITION']); idx = [i[0] for i in read(j, bin_, p['indices'])] if 'indices' in p else list(range(len(pos)))
            if not all(math.isfinite(x) for v in pos for x in v): errs.append('non-finite position')
            if idx and max(idx) >= len(pos): errs.append('index out of range'); continue
            r = mesh_metrics(pos, idx); w = r['tris']; tot += w
            for k in ('degenerate_share', 'sharp_share', 'boundary_share'): agg[k] += r[k] * w
            agg['non_manifold'] += r['non_manifold']; agg['tiny_shells'] += r['tiny_shells']
    for k in ('degenerate_share', 'sharp_share', 'boundary_share'): agg[k] = agg[k] / max(1, tot)
    info.update({k: round(v, 4) for k, v in agg.items()}); info['mesh_checked'] = True
    if agg['degenerate_share'] > LIMITS['degenerate_share']: errs.append(f"degenerate triangles {agg['degenerate_share']:.2%}")
    if agg['non_manifold'] > LIMITS['non_manifold']: errs.append(f"{agg['non_manifold']} non-manifold edges")
    if agg['tiny_shells'] > LIMITS['tiny_shells_max']: errs.append(f"{agg['tiny_shells']} speckle shells (tiny detached pieces)")
    if agg['sharp_share'] > LIMITS['sharp_share']: errs.append(f"noisy surface: {agg['sharp_share']:.1%} of edges are sharp creases")
    if not open_ok and agg['boundary_share'] > LIMITS['boundary_share']: errs.append(f"holes: {agg['boundary_share']:.1%} of edges are open boundaries")
    return errs, info


if __name__ == '__main__':
    a = sys.argv[1:]; cls = a[a.index('--class') + 1] if '--class' in a else 'character'; errs, info = check(a[0], cls, open_ok='--open-ok' in a)
    print(json.dumps({'file': a[0], 'ok': not errs, 'errors': errs, **info}, indent=1) if '--json' in a else ('PASS ' if not errs else 'FAIL ') + os.path.basename(a[0]) + ' ' + json.dumps(info) + ('  ' + '; '.join(errs) if errs else ''))
    sys.exit(1 if errs else 0)
