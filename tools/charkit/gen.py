#!/usr/bin/env python3
"""charkit generator: spec in -> layered parts, one painted atlas, rigged GLB, gate report out.
usage: gen.py SPEC.json OUTDIR [--skip-gate] [--density-scale S]"""
import sys, os, json, subprocess, time, argparse
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loft, paint, rigweights, transfer
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
G = 4   # gutter texels around every island

CELL = 4
def pack(L, W=2048, H=2048):
    """irregular packing: every island is placed by its dilated coverage mask on a coarse occupancy grid (FFT overlap test), largest first, trying both orientations"""
    from scipy.signal import fftconvolve
    Wc, Hc = W // CELL, H // CELL; occ = np.zeros((Hc, Wc), np.float32); order = sorted(range(len(L)), key=lambda i: -L[i].w * L[i].h); pos = [None] * len(L); top = 0
    def cells(m):
        h, w = m.shape; hp, wp = -(-h // CELL) * CELL, -(-w // CELL) * CELL; q = np.zeros((hp, wp), bool); q[:h, :w] = m
        return q.reshape(hp // CELL, CELL, wp // CELL, CELL).any(axis=(1, 3)).astype(np.float32)
    for i in order:
        c = L[i]; best = None; sv = (c.uv.copy(), c.w, c.h)
        for rot in (0, 1):
            if rot: c.rot90()
            m = cells(c.mask(G)); c.uv, c.w, c.h = sv[0].copy(), sv[1], sv[2]
            if m.shape[0] > Hc or m.shape[1] > Wc: continue
            ov = fftconvolve(occ, m[::-1, ::-1], mode='valid'); ok = np.argwhere(ov < 0.5)
            if len(ok):
                bottom = ok[:, 0] + m.shape[0]; j = np.lexsort((ok[:, 1], bottom))[0]; cand = (bottom[j], ok[j, 1], ok[j, 0], rot)
                if best is None or cand < best[0]: best = (cand, rot)
        if best is None: raise RuntimeError('atlas full at ' + c.name + ' (island %dx%d)' % (c.w, c.h))
        (bt, cx, cy, rot) = best[0]
        if rot: c.rot90()
        m = cells(c.mask(G)); occ[cy:cy + m.shape[0], cx:cx + m.shape[1]] = np.maximum(occ[cy:cy + m.shape[0], cx:cx + m.shape[1]], m); pos[i] = (cx * CELL, cy * CELL); top = max(top, bt * CELL)
    return pos, top, occ.mean()

def build(spec, density_scale=1.0, views=None, layers=None, source=None):
    L = loft.build(spec)
    if layers: L = [p for p in L if p.layer in layers]      # outfit swap: any subset of layers over the same base body
    face, skin = paint.make_face(spec, views)
    X = paint.Ctx(spec, face); X.pal['skin'] = np.array(skin, np.float32); X.pal['skin_shade'] = X.pal['skin'] * np.array([0.88, 0.78, 0.74], np.float32)
    L = [c for p in L for c in loft.make_charts(p, p.density * density_scale)]
    src = transfer.Source(source) if source else None; pal0 = {k: np.array(v, np.float32) for k, v in spec.get('palette0', spec['palette']).items()}; tcfg = spec.get('transfer', {}).get('defaults', {})
    pos, top, fill = pack(L, 2048, 2048); Hh = 2048; print('pack: used height', top, 'cell fill %.2f' % fill)
    atlas = np.zeros((Hh, 2048, 3), np.uint8); atlas[:] = (200, 200, 200)
    for p, (x0, y0) in zip(L, pos):
        T = p.texels(G, ss=2); col = paint.PAINTERS[p.paint](T, X, p)
        if src is not None and p.paint in tcfg:
            col, _ = transfer.apply(src, T, X.pal, pal0, tcfg[p.paint], col)
            col = transfer.unsharp(col, spec.get('transfer', {}).get('sharpen', 0.6))     # resampling the source texture softens it; give the detail back
        col = np.clip(col, 0, 255).astype(np.float32); col = cv2.resize(col, (p.w + 2 * G, p.h + 2 * G), interpolation=cv2.INTER_AREA)
        m = p.mask(G); sub = atlas[y0:y0 + p.h + 2 * G, x0:x0 + p.w + 2 * G]; sub[m] = np.clip(col + 0.5, 0, 255).astype(np.uint8)[m]
        p.org = (x0 + G, y0 + G)
    return L, atlas, X

def export(L, atlas, spec, out):
    Hh, W = atlas.shape[:2]; groups = {}
    for p in L: groups.setdefault(p.name, []).append(p)
    parts = []; allw = []
    for name, cs in groups.items():
        pos = []; nrm = []; uvs = []; idx = []; base = 0; wj = []
        for p in cs:
            uv = p.uv_px() + np.array(p.org)[None, None, :]; uvn = uv / np.array([W, Hh]); flat = p.P.reshape(-1, 3)
            pos.append(flat / 100.0); nrm.append(p.Nrm.reshape(-1, 3)); uvs.append(uvn.reshape(-1, 2)); idx.append(p.tris() + base); base += len(flat); wj += rigweights.weights(p.skin_as, flat)
        parts.append(dict(name=name, layer=cs[0].layer, pos=np.concatenate(pos).ravel().round(6).tolist(), nrm=np.concatenate(nrm).ravel().round(4).tolist(), uv=np.concatenate(uvs).ravel().round(6).tolist(),
                          idx=np.concatenate(idx).ravel().tolist(), wj=wj))
    bones = {k: [v / 100.0 for v in val] for k, val in rigweights.bones_table().items()}
    json.dump(dict(parts=parts, bones=bones, id=spec['id']), open(os.path.join(out, 'export.json'), 'w'))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--skip-gate', action='store_true'); ap.add_argument('--density-scale', type=float, default=1.0)
    ap.add_argument('--views', default=None); ap.add_argument('--source', default=None, help='GLB whose painted look is carried into every part (appearance transfer)'); ap.add_argument('--layers', default=None, help='comma list of layers to build, e.g. body,hair,top'); ap.add_argument('--palette', action='append', default=[], help='name=r,g,b override (outfit variant)'); a = ap.parse_args()
    spec = json.load(open(a.spec)); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    spec['palette0'] = dict(spec['palette'])
    for kv in a.palette: k, v = kv.split('='); spec['palette'][k] = [int(x) for x in v.split(',')]
    rigweights.configure(spec)
    L, atlas, X = build(spec, a.density_scale, a.views, a.layers.split(',') if a.layers else None, a.source); cv2.imwrite(os.path.join(a.out, 'atlas.png'), atlas[:, :, ::-1])
    export(L, atlas, spec, a.out)
    r = subprocess.run(['node', os.path.join(ROOT, 'lifeucate', 'bake_parts.mjs'), os.path.join(a.out, 'export.json'), os.path.join(a.out, 'atlas.png'), a.out, spec['id']], capture_output=True, text=True, cwd=os.path.join(ROOT, 'lifeucate'))
    print(r.stdout.strip(), r.stderr.strip()[-300:]); print('atlas', atlas.shape, 'parts', len(L), 'sec', round(time.time() - t0, 1))
