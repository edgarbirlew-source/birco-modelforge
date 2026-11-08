"""G9 zebra (isophote) renders of the body skin: hood, front fenders, roof, rear deck (top view crops) and the side,
for G9 and, with the same code and lighting, for the G6 body as the reference.

usage: python -m recon.g9.zebra G9_GLB G6_GLB OUT_DIR
"""
import sys, os
import numpy as np, cv2, trimesh
from . import export as X, surface as SF


def g6_body(path):
    g = [x for x in trimesh.load(path).dump() if x.metadata.get('name', '') == 'body_paint'][0]
    V = np.asarray(g.vertices) / 0.0254; V = V[:, [0, 2, 1]]
    if V[:, 2].min() < -5: V[:, 2] -= V[:, 2].min()
    return V, np.asarray(g.faces)


def crops(V):
    x0, x1 = V[:, 0].min(), V[:, 0].max(); L = x1 - x0; W = np.abs(V[:, 1]).max()
    return {'hood': ((x1 - 0.32 * L, -W), (x1, W)), 'roof': ((x0 + 0.38 * L, -W), (x0 + 0.68 * L, W)),
            'deck': ((x0, -W), (x0 + 0.38 * L, W)), 'fenders_front': ((x1 - 0.42 * L, 0), (x1, W))}


def run(g9, g6, out, tag9=os.environ.get('G9_ZEBRA_TAG', 'g9')):
    os.makedirs(out, exist_ok=True)
    V9, F9 = X.load(g9)['body_paint']; V6, F6 = g6_body(g6)
    for tag, (V, F) in ((tag9, (V9, F9)), ('g6', (V6, F6))):
        for name, (lo, hi) in crops(V).items():
            SF.zebra(V, F, (0, 1, 2), os.path.join(out, f'zebra_{name}_{tag}.png'), res=0.12, lo=np.array(lo), hi=np.array(hi), title=f'{tag.upper()} {name}')
        SF.zebra(V, F, (0, 2, 1), os.path.join(out, f'zebra_side_{tag}.png'), res=0.15, title=f'{tag.upper()} side')
    # one sheet: G9 above, G6 below
    names = ['hood', 'fenders_front', 'roof', 'deck', 'side']
    rows = []
    for tag in (tag9, 'g6'):
        ims = [cv2.imread(os.path.join(out, f'zebra_{n}_{tag}.png')) for n in names]
        ims = [cv2.resize(i, (int(360 * i.shape[1] / i.shape[0]), 360)) for i in ims]
        rows.append(np.hstack(ims))
    w = max(r.shape[1] for r in rows); rows = [cv2.copyMakeBorder(r, 0, 0, 0, w - r.shape[1], 0) for r in rows]
    cv2.imwrite(os.path.join(out, f'zebra_sheet_{tag9}_vs_g6.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == '__main__':
    run(*sys.argv[1:4])
