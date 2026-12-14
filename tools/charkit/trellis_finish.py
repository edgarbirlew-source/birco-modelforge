#!/usr/bin/env python3
"""Finish an image-to-3D (TRELLIS) character for Lifeucate: scale to the measured height, feet on the ground, light smoothing,
skin to lifeucate-rig-v1 (limb groups by position, chain weights along each limb), and write the rigged GLB with the 5 rig clips.
usage: trellis_finish.py RAW.glb OUTDIR ID [--height 125] [--smooth 4] [--tex-size 1024]"""
import sys, os, json, argparse, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio, rigweights
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sm = rigweights.sm


def load(path):
    J, bn = glbio.read(path); pr = J['meshes'][0]['primitives'][0]
    P = glbio.acc(J, bn, pr['attributes']['POSITION']).astype(np.float64); UV = glbio.acc(J, bn, pr['attributes']['TEXCOORD_0']).astype(np.float64)
    I = glbio.acc(J, bn, pr['indices']).reshape(-1, 3).astype(np.int64)
    bv = J['bufferViews'][J['images'][0]['bufferView']]; o = bv.get('byteOffset', 0); tex = bytes(bn[o:o + bv['byteLength']])
    return P, UV, I, tex


def weld(P):
    key = np.round(P * 1e4).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return inv.ravel(), len(first)


def taubin(P, I, inv, nw, iters, lam=0.5, mu=-0.53, keep=None):
    """volume-preserving smoothing on the welded mesh (removes the lumpy surface noise of generated meshes); keep = per-vertex 0..1 strength"""
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); a = inv[e[:, 0]]; b = inv[e[:, 1]]
    import scipy.sparse as sp
    A = sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(nw, nw)).tocsr(); A = ((A + A.T) > 0).astype(np.float64); deg = np.asarray(A.sum(1)).ravel(); Wn = sp.diags(1 / np.maximum(deg, 1)) @ A
    W = np.zeros((nw, 3)); cnt = np.zeros(nw); np.add.at(W, inv, P); np.add.at(cnt, inv, 1); W /= cnt[:, None]
    s = np.ones(nw) if keep is None else keep
    for i in range(iters):
        for f in (lam, mu): W = W + f * s[:, None] * (Wn @ W - W)
    return W[inv]


def arm_membership(P, I, inv, nw):
    """how much of each vertex belongs to an arm (sleeve and hand) rather than the torso or legs: competition of two seed sets over the mesh surface
    (graph distance along the surface), so a hoodie hem beside a hand stays with the torso and an armpit blends"""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import dijkstra
    W = np.zeros((nw, 3)); cnt = np.zeros(nw); np.add.at(W, inv, P); np.add.at(cnt, inv, 1); W /= cnt[:, None]
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); a = inv[e[:, 0]]; b = inv[e[:, 1]]; L = np.linalg.norm(W[a] - W[b], axis=1) + 1e-6
    G = sp.coo_matrix((L, (a, b)), shape=(nw, nw)).tocsr(); G = G.maximum(G.T)
    ax = np.abs(W[:, 0]); y = W[:, 1]
    out = np.zeros(nw)
    for sg in (1, -1):
        arm = np.where((sg * W[:, 0] > 17.5) & (y > 38) & (y < 76))[0]; core = np.where(((ax < 11) & (y > 40) & (y < 84)) | ((y < 30) & (ax < 15)) | (y > 90))[0]
        if len(arm) == 0: continue
        da = dijkstra(G, indices=arm, min_only=True); dc = dijkstra(G, indices=core, min_only=True)
        r = dc / (dc + da + 1e-6); m = sm((r - 0.35) / 0.3) * (sg * W[:, 0] > 2)
        out = np.maximum(out, m)
    return out[inv]


def weights(P, armw):
    """lifeucate-rig-v1 skin weights: limb group by position (soft), chain weights by height along each group (same functions as the parts build)"""
    n = len(P); x, y, z = P[:, 0], P[:, 1], P[:, 2]; side = np.where(x >= 0, 'l', 'r')
    arm = armw * (1 - sm((y - 84) / 4.0))
    head = sm((y - 87.0) / 4.0) * (1 - arm); leg = (1 - sm((y - 42.0) / 5.0)) * (1 - arm) * (1 - head); torso = np.clip(1 - arm - head - leg, 0, 1)
    out = []
    for i in range(n):
        d = {}
        def add(w, part):
            if w < 1e-3: return
            for k, v in rigweights.weights(part, np.array([P[i]]))[0]: d[k] = d.get(k, 0.0) + w * v
        s = side[i]
        if arm[i] > 1e-3: add(arm[i], 'arm_' + s)
        if head[i] > 1e-3: add(head[i], 'head')
        if torso[i] > 1e-3: add(torso[i], 'torso')
        if leg[i] > 1e-3:
            c = float(sm(x[i] / 3.0 + 0.5)); add(leg[i] * c, 'leg_l'); add(leg[i] * (1 - c), 'leg_r')
        if not d: d = {'root': 1.0}
        t = sorted(d.items(), key=lambda kv: -kv[1])[:4]; sw = sum(v for _, v in t); out.append([[k, round(v / sw, 4)] for k, v in t])
    return out


def smooth_weights(wj, I, inv, nw, iters=4):
    """neighbour average of the weights over the welded mesh, so the skin does not tear between limb groups"""
    names = sorted({k for w in wj for k, _ in w}); ix = {k: i for i, k in enumerate(names)}; M = np.zeros((nw, len(names))); cnt = np.zeros(nw)
    for i, w in enumerate(wj):
        for k, v in w: M[inv[i], ix[k]] += v
        cnt[inv[i]] += 1
    M /= cnt[:, None]
    import scipy.sparse as sp
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); a = inv[e[:, 0]]; b = inv[e[:, 1]]
    A = sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(nw, nw)).tocsr(); A = ((A + A.T) > 0).astype(np.float64); deg = np.asarray(A.sum(1)).ravel(); Wn = sp.diags(1 / np.maximum(deg, 1)) @ A
    for _ in range(iters): M = 0.5 * M + 0.5 * (Wn @ M)
    out = []
    for i in range(len(wj)):
        r = M[inv[i]]; top = np.argsort(-r)[:4]; s = r[top].sum(); out.append([[names[j], round(float(r[j] / s), 4)] for j in top if r[j] / s > 1e-3])
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('out'); ap.add_argument('id'); ap.add_argument('--height', type=float, default=125.0)
    ap.add_argument('--smooth', type=int, default=4); ap.add_argument('--layer', default='body'); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    P, UV, I, tex = load(a.raw); P = P * 100.0 if np.abs(P).max() < 5 else P
    P[:, 1] -= P[:, 1].min(); P *= a.height / P[:, 1].max()
    inv, nw = weld(P)
    if a.smooth: P = taubin(P, I, inv, nw, a.smooth)
    P[:, 1] -= P[:, 1].min(); P *= a.height / P[:, 1].max()
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, I[:, k], fn)
    Nw = np.zeros((nw, 3)); np.add.at(Nw, inv, N); Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-12); Nn = Nw[inv]
    wj = smooth_weights(weights(P, arm_membership(P, I, inv, nw)), I, inv, nw)
    part = dict(name=a.layer, layer=a.layer, pos=(P / 100.0).ravel().round(6).tolist(), nrm=Nn.ravel().round(4).tolist(), uv=UV.ravel().round(6).tolist(), idx=I.ravel().tolist(), wj=wj)
    bones = {k: [v / 100.0 for v in val] for k, val in rigweights.bones_table().items()}
    json.dump(dict(parts=[part], bones=bones, id=a.id), open(os.path.join(a.out, 'export.json'), 'w'))
    open(os.path.join(a.out, 'atlas.png'), 'wb').write(tex)
    r = subprocess.run(['node', os.path.join(ROOT, 'lifeucate', 'bake_parts.mjs'), os.path.join(a.out, 'export.json'), os.path.join(a.out, 'atlas.png'), a.out, a.id], capture_output=True, text=True, cwd=os.path.join(ROOT, 'lifeucate'))
    print(r.stdout.strip(), r.stderr.strip()[-400:])


if __name__ == '__main__':
    main()
