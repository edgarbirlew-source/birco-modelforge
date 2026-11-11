"""G13 add-on step, stage 2c (generic, any car): the outline of a flat add-on (fin, dive plane, spoiler blade) carved
from the FITTED photos, instead of a fixed strip.

A plate add-on is flat. Its plane starts from the stage-2 plate fit (root line A-B on the body, standing off along the
body normal, leaning by an angle). A grid of cells (CELL in) on that plane is projected into every fitted photo of the
group, the car's other side as the mirror image. A cell is kept when, among the photos that see it (in frame, in front
of the body, and near that photo's add-on pixels), at least KEEP of them have it inside the add-on pixels. The largest
connected piece is the plate's outline; the plate is that outline, THICK thick. The plane itself (offset along its
normal, lean, and tilt about the root line) is chosen by a small grid search on the same mean IoU as stage 2.

usage: python -m recon.g13.carve PHOTO_DIR MASK_DIR FIT_DIR SEGS_DIR ADDONS_JSON OUT_JSON
"""
import os, sys, json
import numpy as np, cv2
from ..g9 import geom as G, solve as SV
from . import addon_fit as AF

CELL = 0.4
KEEP = float(os.environ.get("G13_KEEP", 0.7))
PAD = 6.0          # in around the strip, in the plane
RATIO = float(os.environ.get("G13_RATIO", 2.5))   # a photo whose add-on pixels are this many times the stage-2 plate's is not trusted


def frame(body, A, B, lean, tilt):
    """plane axes: u along the root, v outward (body normal at mid-root, leaned about u), w = plate normal"""
    R, N = body.snap(((A + B) / 2)[None]); R, N = R[0], N[0]
    u = (B - A) / np.linalg.norm(B - A); n = N - u * (N @ u); n /= np.linalg.norm(n); s = np.cross(u, n)
    a = np.radians(lean); v = n * np.cos(a) + s * np.sin(a); w = np.cross(u, v)
    t = np.radians(tilt); u2 = u * np.cos(t) + w * np.sin(t); w2 = np.cross(u2, v)
    return R, u2, v, w2


def cells(body, A, B, lean, tilt, off, span):
    R, u, v, w = frame(body, A, B, lean, tilt); L = np.linalg.norm(B - A)
    us = np.arange(-L / 2 - PAD, L / 2 + PAD, CELL); vs = np.arange(-1.0, span + PAD, CELL)
    U, Vv = np.meshgrid(us, vs); P = R + w * off + U[..., None] * u + Vv[..., None] * v
    return P, (R + w * off, u, v, w)


def carve(views, tg, P, win=40):
    """vote map over the cell grid (left side; the mirror image is scored as the same cell)"""
    sh = P.shape[:2]; yes = np.zeros(sh); obs = np.zeros(sh); X = P.reshape(-1, 3)
    for vi, m in tg.items():
        v = views[vi]; w, h = v.size; near = cv2.dilate(m.astype(np.uint8), np.ones((win, win), np.uint8)).astype(bool)
        md = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        for Xs in (X, X * [1, -1, 1]):
            uv, z = G.project(v.cam, Xs, v.size); q = np.round(uv).astype(int)
            ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
            vis = np.zeros(len(Xs), bool); vis[ok] = (z[ok] <= v.zbuf[q[ok, 1], q[ok, 0]] + 0.5) & near[q[ok, 1], q[ok, 0]]
            inn = np.zeros(len(Xs), bool); inn[vis] = md[q[vis, 1], q[vis, 0]]
            obs += vis.reshape(sh); yes += inn.reshape(sh)
    keep = (obs >= 2) & (yes >= KEEP * np.maximum(obs, 1))
    n, lab = cv2.connectedComponents(keep.astype(np.uint8))
    if n <= 1: return keep & False
    big = 1 + np.argmax([(lab == k).sum() for k in range(1, n)])
    return cv2.morphologyEx((lab == big).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)


def slab(P, keep, w, thick=AF.THICK):
    """cells -> closed mesh: top and bottom quads per cell plus walls on the outline"""
    h, wd = keep.shape; V = []; F = []
    # cell corners: P is at cell centres; corner = centre - half steps
    du = (P[0, 1] - P[0, 0]) / 2 if wd > 1 else np.zeros(3); dv = (P[1, 0] - P[0, 0]) / 2 if h > 1 else np.zeros(3)
    C = np.zeros((h + 1, wd + 1, 3))
    for i in range(h + 1):
        for j in range(wd + 1):
            C[i, j] = P[min(i, h - 1), min(j, wd - 1)] + (dv if i == h else -dv) + (du if j == wd else -du)
    used = np.zeros((h + 1, wd + 1), bool)
    for i, j in zip(*np.nonzero(keep)): used[i:i + 2, j:j + 2] = True
    ii, jj = np.nonzero(used); top = {}; bot = {}
    for i, j in zip(ii, jj):
        top[i, j] = len(V); V.append(C[i, j] + w * thick / 2)
        bot[i, j] = len(V); V.append(C[i, j] - w * thick / 2)
    for i, j in zip(*np.nonzero(keep)):
        a, b, c, d = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
        F += [[top[a], top[b], top[c]], [top[a], top[c], top[d]], [bot[a], bot[c], bot[b]], [bot[a], bot[d], bot[c]]]
        for (p, q), (di, dj) in (((a, b), (-1, 0)), ((b, c), (0, 1)), ((c, d), (1, 0)), ((d, a), (0, -1))):
            ni, nj = i + di, j + dj
            if 0 <= ni < h and 0 <= nj < wd and keep[ni, nj]: continue
            F += [[top[p], bot[p], bot[q]], [top[p], bot[q], top[q]]]
    V = np.array(V); F = np.array(F)
    # outward winding: flip faces whose normal points towards the slab centre
    cen = V.mean(0); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    flip = ((V[F].mean(1) - cen) * n).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    return V, F


def trusted(views, tg, body, q, win=40):
    """drop photos whose add-on pixels are far larger (or smaller) than the stage-2 plate seen there: their segment took
    in body or background, and would vote the outline out"""
    p = np.r_[q['A'], q['B'], q['span'], q['lean_deg'] if 'lean_deg' in q else q.get('lean', 0.0)]
    if 'span_b' in q: p = np.r_[p, q['span_b']]
    V, F = AF.both(*AF.plate_mesh(body, p)); out = {}
    for vi, m in tg.items():
        near = cv2.dilate(m.astype(np.uint8), np.ones((win, win), np.uint8)).astype(bool)
        a = (views[vi].visible(V, F) & near).sum(); r = m.sum() / max(a, 1)
        print('trust', views[vi].name if hasattr(views[vi], 'name') else vi, int(m.sum()), int(a), round(r, 2), flush=True)
        if 1 / RATIO <= r <= RATIO: out[vi] = m
    return out if len(out) >= 3 else tg


def run(photo_dir, mask_dir, fit_dir, segs_dir, addons_json, out):
    body = AF.Body(fit_dir); cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; views = []
    for n in sorted(cams):
        _, m = SV.load(photo_dir, mask_dir, n); views.append(AF.View(n, cams[n]['cam'], (m.shape[1], m.shape[0]), body))
    S = AF.lifted(views, segs_dir); groups = AF.group(S); aj = json.load(open(addons_json)); res = []
    for a in aj['addons']:
        if a['kind'] != 'plate': res.append(a); continue
        gi = int(a['id'].split('_')[1]); g = groups[gi]; tg = AF.targets([(s['vi'], s['mask']) for s in g]); q = a['params']
        A, B = np.array(q['A']), np.array(q['B']); span = max(q['span'], q.get('span_b', q['span']))
        tg = trusted(views, tg, body, q)
        best = None
        for lean in np.arange(-75, 46, 15):
            for tilt in (-20, -10, 0, 10, 20):
                for off in (-1.0, 0.0, 1.0):
                    P, fr = cells(body, A, B, lean, tilt, off, span); keep = carve(views, tg, P)
                    if keep.sum() < 10: continue
                    V, F = slab(P, keep, fr[3]); Vb, Fb = AF.both(V, F); s = AF.mean_iou(views, tg, Vb, Fb)
                    if best is None or s > best[0]: best = (s, lean, tilt, off, int(keep.sum()), V, F)
                    print(a['id'], lean, tilt, off, int(keep.sum()), round(s, 3), flush=True)
        s, lean, tilt, off, ncell, V, F = best
        a = dict(a, kind='mesh', params=dict(carved_from=dict(A=q['A'], B=q['B'], lean_deg=float(lean), tilt_deg=float(tilt), offset_in=off, cell_in=CELL,
                                                              keep_fraction=KEEP), cells=ncell, V=np.round(V, 3).tolist(), F=F.tolist()),
                 part_iou=round(s, 3), shape='carved outline')
        res.append(a); print('best', a['id'], lean, tilt, off, ncell, round(s, 3), flush=True)
    json.dump(dict(aj, addons=res, carve=dict(cell_in=CELL, keep_fraction=KEEP)), open(out, 'w'))


if __name__ == '__main__':
    run(*sys.argv[1:7])
