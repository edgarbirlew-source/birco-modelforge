"""G13 add-on step, stage 2 (generic, any car): turn the proposals of stage 1 into add-on PARTS, using the FITTED
photos only.

1. Each proposal's pixels are cast onto the fitted body (face-id buffer), giving 3-D points on the surface. The car is
   left/right symmetric, so points are folded to the left side (y = |y|).
2. Proposals of the same shape label from different photos are grouped when their surface centres lie within 6 in.
   A group needs at least MIN_PHOTOS photos.
3. Each group is explained two ways, and the better explanation wins:
   - flush: paint or a panel ON the body. Its surface points from one photo are projected into the group's other
     photos (depth-tested) and compared with the proposals there (cross-photo IoU).
   - stand-off part: a plate (fin, spoiler, rack: root line A to B on the body, standing off along the body normal by a
     span, leaning by an angle) or an ellipsoid blob (mirror). It is fitted by maximising the mean IoU between its
     visible pixels and the group's proposals.
   A group becomes an add-on only if the part matches (IoU >= MIN_IOU), beats the flush explanation by MARGIN, and
   really stands off (plate span >= MIN_SPAN; blob centre >= MIN_SPAN off the surface).
4. Every add-on is mirrored to the right side.

usage: python -m recon.g13.addon_fit PHOTO_DIR MASK_DIR FIT_DIR SEGS_DIR OUT_JSON
"""
import os, sys, json
import numpy as np, cv2
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from ..g9 import geom as G, solve as SV, cameras as CM
from . import addon_segs as AS

MIN_PHOTOS = int(os.environ.get('G13_MIN_PHOTOS', 4))
LINK = float(os.environ.get('G13_LINK', 4.0))         # in: proposals whose surface centres are this close belong to the same part (single linkage)
MARGIN = 0.10
MIN_SPAN = 0.4      # in
MIN_IOU = 0.35
THICK = 0.3
DOWN = 2


class Body:
    def __init__(self, fit_dir):
        z = np.load(os.path.join(fit_dir, 'fit_mesh.npz')); self.V, self.F = z['V'], z['F']
        self.N = CM.vertex_normals(self.V, self.F); self.tree = cKDTree(self.V)

    def snap(self, P):
        _, i = self.tree.query(P); return self.V[i], self.N[i]


class View:
    def __init__(self, name, cam, size, body):
        self.name = name; self.size = (size[0] // DOWN, size[1] // DOWN)
        c = np.asarray(cam, float).copy(); c[6] -= np.log(DOWN); c[8:] /= DOWN; self.cam = c
        uv, z = G.project(c, body.V, self.size)
        self.ids = G.raster_mesh(uv, z, body.F, self.size, ids=True)
        zf = z[body.F].mean(1); self.zbuf = np.where(self.ids >= 0, zf[np.maximum(self.ids, 0)], np.inf)
        self.fc = body.V[body.F].mean(1)

    def lift(self, m):
        """3-D surface points under the mask's pixels (face centres of the body)."""
        m = cv2.resize(m.astype(np.uint8), self.size, interpolation=cv2.INTER_NEAREST).astype(bool)
        f = self.ids[m]; f = f[f >= 0]; return self.fc[f], m

    def visible(self, V, F):
        uv, z = G.project(self.cam, V, self.size); w, h = self.size; out = np.zeros((h, w), bool)
        for tri in F:
            if (z[tri] <= 1).any(): continue
            q = uv[tri]; x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int) + 1
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w), min(y1, h)
            if x1 <= x0 or y1 <= y0: continue
            m = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillConvexPoly(m, np.round((q - [x0, y0]) * 4).astype(np.int32), 1, shift=2)
            out[y0:y1, x0:x1] |= m.astype(bool) & (z[tri].mean() < self.zbuf[y0:y1, x0:x1] + 0.5)
        return out


def plate_mesh(body, p, n=8):
    """p = A(3), B(3), span, lean (deg)[, span at B]. Root on the body from A to B; stands off along the body normal. With
    a 9th number the span changes linearly from A to B (a trapezoid, as most fins and dive planes are)."""
    A, B, span, lean = p[:3], p[3:6], p[6], p[7]
    t = np.linspace(0, 1, n)[:, None]; R, Nr = body.snap(A + (B - A) * t)
    if len(p) > 8: span = (p[6] + (p[8] - p[6]) * t)
    d = (B - A) / (np.linalg.norm(B - A) + 1e-9)
    side = np.cross(d, Nr); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    a = np.radians(lean); out = Nr * np.cos(a) + side * np.sin(a)
    root = R - out * 0.5; tip = R + out * span
    th = np.cross(d, out); th /= np.linalg.norm(th, axis=1, keepdims=True) + 1e-9
    V = np.concatenate([root - th * THICK / 2, tip - th * THICK / 2, root + th * THICK / 2, tip + th * THICK / 2])
    F = []
    for s0 in (0, 2 * n):
        for i in range(n - 1): F += [[s0 + i, s0 + i + 1, s0 + n + i + 1], [s0 + i, s0 + n + i + 1, s0 + n + i]]
    for i in range(n - 1):
        F += [[i, i + 1, 2 * n + i + 1], [i, 2 * n + i + 1, 2 * n + i], [n + i, n + i + 1, 3 * n + i + 1], [n + i, 3 * n + i + 1, 3 * n + i]]
    return V, np.array(F)


def ellipsoid_mesh(c, r, n=10):
    u, v = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n))
    P = np.stack([np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u)], -1).reshape(-1, 3) * r + c
    from scipy.spatial import ConvexHull
    return P, ConvexHull(P).simplices


def mirror(V, F):
    return V * [1, -1, 1], F[:, ::-1]


def both(V, F):
    Vm, Fm = mirror(V, F); return np.concatenate([V, Vm]), np.concatenate([F, Fm + len(V)])


def targets(members):
    """per photo, the union of the group's proposals in it (both sides of the car can show in one photo)"""
    t = {}
    for vi, m in members: t[vi] = t[vi] | m if vi in t else m.copy()
    return t


def mean_iou(views, tg, V, F, win=40):
    s = []
    for vi, m in tg.items():
        vis = views[vi].visible(V, F)
        # the other side's add-on may show where no proposal was found: score only near this photo's proposals
        near = cv2.dilate(m.astype(np.uint8), np.ones((win, win), np.uint8)).astype(bool)
        vis = vis & near; s.append((vis & m).sum() / max(1, (vis | m).sum()))
    return float(np.mean(s)) if s else 0.0


def lifted(views, segs_dir):
    out = []
    for vi, v in enumerate(views):
        P, B = AS.load(segs_dir, v.name)
        for kind, L in (('plate', P), ('blob', B)):
            for m in L:
                X, md = v.lift(m)
                if len(X) < 10: continue
                Xf = X * [1, 0, 1] + np.abs(X[:, 1:2]) * [0, 1, 0]
                c = Xf.mean(0); _, _, vt = np.linalg.svd(Xf - c, full_matrices=False); d = vt[0] * np.sign(vt[0][0] + 1e-9)
                pr = (Xf - c) @ d
                out.append(dict(kind=kind, vi=vi, mask=md, X=Xf, c=c, A=c + d * np.percentile(pr, 5), B=c + d * np.percentile(pr, 95)))
    return out


def group(S):
    """single-linkage clusters of proposal centres (any shape label: SAM often cuts one part into a thin and a round piece)"""
    C = np.array([s['c'] for s in S]); lab = -np.ones(len(S), int); k = 0
    tree = cKDTree(C)
    for i in range(len(S)):
        if lab[i] >= 0: continue
        st = [i]; lab[i] = k
        while st:
            j = st.pop()
            for q in tree.query_ball_point(C[j], LINK):
                if lab[q] < 0: lab[q] = k; st.append(q)
        k += 1
    groups = [[S[i] for i in np.nonzero(lab == g)[0]] for g in range(k)]
    return [g for g in groups if len({s['vi'] for s in g}) >= MIN_PHOTOS]


def flush_iou(views, g, tg, win=40):
    """surface points of each proposal, both sides, projected into the group's other photos"""
    s = []
    for a in g:
        X = np.concatenate([a['X'], a['X'] * [1, -1, 1]])
        for vj, m in tg.items():
            if vj == a['vi']: continue
            v = views[vj]; uv, z = G.project(v.cam, X, v.size); q = np.round(uv).astype(int); w, h = v.size
            ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
            ok[ok] &= z[ok] <= v.zbuf[q[ok, 1], q[ok, 0]] + 1.0
            f = np.zeros((h, w), np.uint8); f[q[ok, 1], q[ok, 0]] = 1
            f = cv2.dilate(f, np.ones((5, 5), np.uint8)).astype(bool)
            near = cv2.dilate(m.astype(np.uint8), np.ones((win, win), np.uint8)).astype(bool); f &= near
            s.append((f & m).sum() / max(1, (f | m).sum()))
    return float(np.mean(s)) if s else 0.0


def fit_plate(body, views, g, tg):
    A = np.median([s['A'] for s in g], 0); B = np.median([s['B'] for s in g], 0)
    def mk(p):
        V, F = plate_mesh(body, p); V[:, 1] = np.abs(V[:, 1]); return both(V, F)
    def cost(p):
        if min(p[6], p[-1]) < 0 or max(p[6], p[-1]) > 12: return 1.0
        return -mean_iou(views, tg, *mk(p))
    best = None
    for span in (0.5, 1.5, 3.0):
        for lean in (-30, 0, 30):
            p0 = np.r_[A, B, span, lean, span]; c0 = cost(p0)
            if best is None or c0 < best[0]: best = (c0, p0)
    r = minimize(cost, best[1], method='Nelder-Mead', options=dict(maxiter=int(os.environ.get('G13_NM_ITERS', 300)), xatol=0.05, fatol=1e-3))
    p, c = (r.x, r.fun) if r.fun <= best[0] else best[::-1]
    return p, -c


def fit_blob(body, views, g, tg):
    c0 = np.mean([s['c'] for s in g], 0); S, N = body.snap(c0[None]); S, N = S[0], N[0]
    def mk(p):
        V, F = ellipsoid_mesh(p[:3], np.abs(p[3:6]) + 0.2); V[:, 1] = np.abs(V[:, 1]); return both(V, F)
    cost = lambda p: -mean_iou(views, tg, *mk(p))
    best = None
    for off in (1.0, 3.0, 5.0):
        for rr in (1.5, 3.0):
            p0 = np.r_[S + N * off, rr, rr, rr]; c = cost(p0)
            if best is None or c < best[0]: best = (c, p0)
    r = minimize(cost, best[1], method='Nelder-Mead', options=dict(maxiter=int(os.environ.get('G13_NM_ITERS', 300)), xatol=0.05, fatol=1e-3))
    p, c = (r.x, r.fun) if r.fun <= best[0] else best[::-1]
    p[3:6] = np.abs(p[3:6]) + 0.2
    return p, -c


def run(photo_dir, mask_dir, fit_dir, segs_dir, out):
    body = Body(fit_dir); cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; views = []
    for n in sorted(cams):
        _, m = SV.load(photo_dir, mask_dir, n); views.append(View(n, cams[n]['cam'], (m.shape[1], m.shape[0]), body))
    S = lifted(views, segs_dir); groups = group(S); res = []
    print(len(S), 'proposals,', len(groups), 'groups seen in >=', MIN_PHOTOS, 'photos', flush=True)
    for gi, g in enumerate(groups):
        tg = targets([(s['vi'], s['mask']) for s in g]); fl = flush_iou(views, g, tg)
        pp, ip = fit_plate(body, views, g, tg); pb, ib = fit_blob(body, views, g, tg)
        if ip >= ib:
            kind, p, iou, off = 'plate', pp, ip, float(max(pp[6], pp[8]))
            params = dict(A=p[:3].round(2).tolist(), B=p[3:6].round(2).tolist(), span=round(off, 2), lean_deg=round(float(p[7]), 1), span_b=round(float(p[8]), 2), thickness=THICK)
        else:
            kind, p, iou = 'blob', pb, ib; S0, N0 = body.snap(p[None, :3])
            off = float((p[:3] - S0[0]) @ N0[0]); params = dict(centre=p[:3].round(2).tolist(), radii=p[3:6].round(2).tolist())
        ok = bool(iou >= MIN_IOU and iou >= fl + MARGIN and off >= MIN_SPAN)
        row = dict(kind=kind, id=f"{kind}_{gi}", n_proposals=len(g), plate_iou=round(ip, 3), blob_iou=round(ib, 3), params=params, stand_off_in=round(off, 2),
                   photos=sorted({views[s['vi']].name for s in g}), part_iou=round(iou, 3), flush_iou=round(fl, 3), accepted=ok)
        res.append(row); print(row, flush=True)
    json.dump(dict(addons=res, rules=dict(min_photos=MIN_PHOTOS, min_stand_off_in=MIN_SPAN, min_iou=MIN_IOU, margin_over_flush=MARGIN),
                   source='fitted photos only'), open(out, 'w'), indent=1)


def meshes(addons_json, fit_dir):
    """the accepted add-ons as (name, V, F), both sides."""
    body = Body(fit_dir); out = []
    for a in json.load(open(addons_json))['addons']:
        if not a['accepted']: continue
        q = a['params']
        if a['kind'] == 'mesh':      # carved outline (recon.g13.carve), left side
            V, F = np.array(q['V'], float), np.array(q['F'], int)
        elif a['kind'] == 'plate':
            V, F = plate_mesh(body, np.r_[q['A'], q['B'], q['span'], q['lean_deg'], q.get('span_b', q['span'])])
        else:
            V, F = ellipsoid_mesh(np.array(q['centre']), np.array(q['radii']))
        V[:, 1] = np.abs(V[:, 1]); out.append((a['id'] + '_L', V, F)); Vm, Fm = mirror(V, F); out.append((a['id'] + '_R', Vm, Fm))
    return out


if __name__ == '__main__':
    run(*sys.argv[1:6])
