"""G14 thin add-ons as clean parts (Edgar, G14 rule 6): a fin, dive plane or thin spoiler is ONE flat plate whose pose and
outline are fitted to the photos, instead of the carved voxel cells of recon.g13.carve.

The plate (left side; the right side is its mirror) is a plane through a centre c with normal n, and a star-shaped
outline of K radii around c in that plane, with the add-on thickness. It is fitted on the FITTED photos only (never a
hold-out) to the add-on's photo segments, the same targets the add-on gate scores: SAM segments hit by the rendered
part plus SAM prompted with its box. The targets depend on where the plate is drawn, so the fit runs in rounds: targets
from the current plate, fit, new targets.

usage: python -m recon.g14.plate_fit PHOTO_DIR MASK_DIR FIT_DIR SEGS_DIR ADDONS_JSON OUT_JSON [ROUNDS]
"""
import os, sys, json
import numpy as np, cv2
from scipy.optimize import minimize
from ..g9 import geom as G, solve as SV
from ..g13 import addon_fit as AF, addon_gate as AG, addon_segs as AS

K = 10
THICK = 0.3
DOWN = 4


def frame(nrm):
    n = nrm / np.linalg.norm(nrm); t = np.cross([0, 0, 1.0], n)
    if np.linalg.norm(t) < 0.2: t = np.cross([1.0, 0, 0], n)
    t /= np.linalg.norm(t); return t, np.cross(n, t), n


def unpack(p):
    c = p[:3]; th, ph = p[3], p[4]; n = np.array([np.cos(th) * np.cos(ph), np.sin(th) * np.cos(ph), np.sin(ph)])
    r = np.abs(p[5:5 + K]) + 0.3; return c, n, r


def polygon(p):
    c, n, r = unpack(p); t, b, n = frame(n); a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    return c + (r * np.cos(a))[:, None] * t + (r * np.sin(a))[:, None] * b, n


def mesh(p, smooth=4):
    """closed plate mesh: the K-gon outline smoothed (periodic Chaikin) and extruded to THICK"""
    import trimesh
    from shapely.geometry import Polygon
    P, n = polygon(p); c = P.mean(0); t, b, _ = frame(n)
    Q = np.c_[(P - c) @ t, (P - c) @ b]
    for _ in range(smooth):
        Qn = np.roll(Q, -1, 0); Q = np.concatenate([0.75 * Q + 0.25 * Qn, 0.25 * Q + 0.75 * Qn], 1).reshape(-1, 2)
    pr = trimesh.creation.extrude_polygon(Polygon(Q).buffer(0), THICK)
    M = np.eye(4); M[:3, 0] = t; M[:3, 1] = b; M[:3, 2] = np.cross(t, b); M[:3, 3] = c - THICK / 2 * M[:3, 2]
    pr.apply_transform(M); return np.asarray(pr.vertices), np.asarray(pr.faces)


def both(V, F):
    Vl = V.copy(); Vl[:, 1] = np.abs(Vl[:, 1]); Vm, Fm = AF.mirror(Vl, F)
    return np.vstack([Vl, Vm]), np.vstack([F, Fm + len(Vl)])


def fast_render(p, cam, size, zbuf):
    """silhouette of both plates (left + mirror) at the view's size, depth-tested against the body by plate depth"""
    P, _ = polygon(p); out = np.zeros((size[1], size[0]), np.uint8)
    for Q in (P, P * [1, -1, 1]):
        uv, z = G.project(cam, Q, size)
        if (z <= 1).any(): continue
        m = np.zeros_like(out); cv2.fillPoly(m, [np.round(uv * 4).astype(np.int32)], 1, shift=2)
        m = m.astype(bool) & (z.mean() < zbuf + 0.5); out |= m
    return out.astype(bool)


def targets(views, p):
    """the add-on gate's photo target for each view, from the plate as currently drawn"""
    Vp, Fp = both(*mesh(p)); tg = {}
    for v in views:
        ren, _ = AG.render(v['cam_full'], v['size_full'], Vp, Fp, v['zbuf_full'])
        if ren.sum() < AG.MIN_VIS: continue
        ph = np.zeros_like(ren)
        for s in v['props']:
            if s.sum() and (s & ren).sum() >= AG.HIT * s.sum(): ph |= s
        for s in AS.box_segments(v['img'], ren, v['full']): ph |= s
        if ph.sum() < AG.MIN_VIS: continue
        small = cv2.resize(ph.astype(np.uint8), v['size'], interpolation=cv2.INTER_AREA) > 0
        tg[v['name']] = small
    return tg


def loss(p, views, tg):
    s = []
    for v in views:
        t = tg.get(v['name'])
        if t is None: continue
        r = fast_render(p, v['cam'], v['size'], v['zbuf'])
        s.append((r & t).sum() / max(1, (r | t).sum()))
    return -float(np.mean(s)) if s else 0.0


def init_params(V):
    """from the carved add-on's left-side points: centre, best-fit normal, radii of its convex outline"""
    V = V[V[:, 1] > 0] if (V[:, 1] > 0).sum() > 3 else V
    c = V.mean(0); _, _, W = np.linalg.svd(V - c); n = W[2]
    th = np.arctan2(n[1], n[0]); ph = np.arcsin(np.clip(n[2], -1, 1))
    t, b, n = frame(n); Q = np.c_[(V - c) @ t, (V - c) @ b]; a = np.arctan2(Q[:, 1], Q[:, 0]); d = np.hypot(*Q.T)
    r = np.array([d[np.abs((a - ak + np.pi) % (2 * np.pi) - np.pi) < np.pi / K].max(initial=1.0) for ak in np.linspace(0, 2 * np.pi, K, endpoint=False)])
    return np.r_[c, th, ph, r]


def run(photo_dir, mask_dir, fit_dir, segs_dir, addons_json, out_json, rounds=3):
    body = AF.Body(fit_dir); cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; views = []
    for n in sorted(cams):
        img, msk = SV.load(photo_dir, mask_dir, n); H, W = msk.shape
        c = np.asarray(cams[n]['cam'] if isinstance(cams[n], dict) else cams[n], float)
        uv, z = G.project(c, body.V, (W, H)); ids = G.raster_mesh(uv, z, body.F, (W, H), ids=True)
        zf = z[body.F].mean(1); zb = np.where(ids >= 0, zf[np.maximum(ids, 0)], np.inf)
        cs = c.copy(); cs[6] -= np.log(DOWN); cs[8:] /= DOWN; size = (W // DOWN, H // DOWN)
        zs = cv2.resize(np.where(np.isfinite(zb), zb, 1e9).astype(np.float32), size, interpolation=cv2.INTER_NEAREST)
        full = cv2.imread(os.path.join(mask_dir, 'full_' + n + '.png'), 0) > 127
        props = [s for L in AS.load(segs_dir, n) for s in L] if os.path.exists(os.path.join(segs_dir, n + '.npz')) else []
        views.append(dict(name=n, img=img, full=full, props=props, cam_full=c, size_full=(W, H), zbuf_full=zb, cam=cs, size=size, zbuf=zs))
    a = next(a for a in json.load(open(addons_json))['addons'] if a['accepted'] and a['id'].startswith('plate'))
    p = init_params(np.array(a['params']['V'], float)); hist = []
    for k in range(rounds):
        tg = targets(views, p)
        l0 = loss(p, views, tg)
        res = minimize(loss, p, args=(views, tg), method='Powell', options=dict(maxfev=2500, xtol=1e-3, ftol=1e-4))
        p = res.x; hist.append(dict(round=k, photos=len(tg), iou_before=round(-l0, 4), iou_after=round(-float(res.fun), 4)))
        print(hist[-1], flush=True)
    c, n, r = unpack(p)
    json.dump(dict(id=a['id'], params=p.tolist(), centre=c.round(2).tolist(), normal=n.round(3).tolist(), radii=r.round(2).tolist(),
                   thickness=THICK, history=hist, fit_dir=fit_dir, photos='fitted only'), open(out_json, 'w'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]; run(*a[:6], rounds=int(a[6]) if len(a) > 6 else 3)
