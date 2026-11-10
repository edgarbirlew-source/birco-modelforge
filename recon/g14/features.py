"""G14 real parts placed from the photos (Edgar, G14 rule 3): lamps, grilles, intakes and vents are separate parts, not
paint. Nothing here is GT40-specific; it works for any body fitted to any photo set.

Stage 1, detect (per FITTED photo, never a hold-out): SAM is prompted on a grid of points inside the car's cut-out. Each
small segment (0.05 to 4 % of the car) is lifted onto the fitted body through the photo's solved camera (the body faces
it covers) and labelled from the photo's own pixels:
  dark   openings, grilles, mesh, vents  (median L* < DARK_L)
  red    tail / brake lamps              (red hue, clearly redder than the paint)
  clear  lamps under glass               (grey with strong internal contrast: chrome reflector, lens, cover glare)
Each body face then holds, per class, the share of the photos that see it face-on in which it lay in a segment of
that class. Faces with share >= MIN_SHARE (mirrored left/right) form the features.

Stage 2, parts (in recon.g9.build, on the body at spec size): each connected feature becomes
  dark  -> a recess pressed into the body (smooth wall, flat floor) with a dark slatted insert in it
  red   -> a round tail lamp standing proud of the body: chrome bezel ring and a domed red lens
  clear -> a headlamp: recess, chrome reflector bowl, glass lens, and a clear cover flush with the body

usage: python -m recon.g14.features PHOTO_DIR MASK_DIR FIT_DIR OUT_NPZ [DEBUG_DIR]
"""
import os, sys, json
import numpy as np, cv2
from ..g9 import geom as G, solve as SV, paint as PT

CLASSES = ('dark', 'red', 'clear')
DARK_L = 24.0
SIZE = 1024            # long side of the image SAM sees
GRID = 30              # prompt grid across the car's bounding box
MIN_SHARE = 0.45


def predictor():
    from ultralytics.models.sam import SAM2Predictor
    return SAM2Predictor(overrides=dict(model=os.path.join(SV.WEIGHTS, 'sam2.1_l.pt'), imgsz=1024, verbose=False, save=False))


def segments(pred, img, car):
    """small SAM segments inside the car's cut-out (multimask: whole parts and their pieces)"""
    h, w = car.shape; pred.set_image(img)
    ys, xs = np.nonzero(car); A = car.sum()
    inner = cv2.erode(car.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    gx = np.linspace(xs.min(), xs.max(), GRID); gy = np.linspace(ys.min(), ys.max(), int(GRID * (np.ptp(ys) / max(1, np.ptp(xs))) + 4))
    P = np.array([(x, y) for y in gy for x in gx if inner[int(y), int(x)]], float)
    out = []
    for i in range(0, len(P), 24):
        b = P[i:i + 24]
        r = pred(points=b[:, None, :].tolist(), labels=[[1]] * len(b), multimask_output=True)[0]
        for m in r.masks.data.cpu().numpy():
            m = m.astype(bool)
            if m.shape != (h, w): m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
            a = m.sum() / A
            if 0.0005 < a < 0.04 and (m & car).sum() > 0.9 * m.sum(): out.append(m & car)
    keep = []
    for s in sorted(out, key=lambda m: m.sum()):          # smallest first: parts before their surroundings
        if all((s & k).sum() / (s | k).sum() < 0.7 for k in keep): keep.append(s)
    return keep


def label(lab, s):
    """class index of a segment from its own pixels, or -1"""
    px = lab[s]; L = px[:, 0]; C = np.hypot(px[:, 1], px[:, 2]); hue = np.degrees(np.arctan2(px[:, 2], px[:, 1]))
    Lm = np.median(L); Cm = np.median(C); sd = L.std()
    white = ((L > 78) & (C < 12)).mean(); black = (L < 25).mean()
    if white > 0.25 and black > 0.1: return -1           # a painted roundel or a number plate: paint, not a part
    hm = np.degrees(np.arctan2(np.median(px[:, 2]), np.median(px[:, 1])))
    cs, _ = cv2.findContours(s.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    solid = cv2.contourArea(c) / max(1.0, cv2.contourArea(cv2.convexHull(c)))
    if Cm > 22 and -20 < hm < 48 and Lm < 45 and solid > 0.8: return 1     # lamp red/amber, darker and redder than paint
    if Lm < DARK_L and Cm < 25: return 0
    if Cm < 22 and sd > 12 and white < 0.25 and solid > 0.8: return 2
    return -1


def detect(photo_dir, mask_dir, fit_dir, debug=None):
    z = np.load(os.path.join(fit_dir, 'fit_mesh.npz')); V, F = z['V'], z['F']
    cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']
    Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
    Cf = V[F].mean(1)
    hit = np.zeros((len(F), len(CLASSES))); seen = np.zeros(len(F)); pred = predictor()
    for n in sorted(cams):
        img, msk = SV.load(photo_dir, mask_dir, n)
        H, W = msk.shape; D = max(H, W) / SIZE
        size = (int(round(W / D)), int(round(H / D)))
        im = cv2.resize(img, size, interpolation=cv2.INTER_AREA); car = cv2.resize(msk.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) > 0
        c = np.asarray(cams[n]['cam'] if isinstance(cams[n], dict) else cams[n], float).copy(); c[6] -= np.log(D); c[8:] /= D
        uv, zz = G.project(c, V, size); ids = G.raster_mesh(uv, zz, F, size, ids=True)
        # faces seen face-on (the camera looks at them within ~70 degrees) in this photo
        view = Cf - c[3:6]; view /= np.linalg.norm(view, axis=1, keepdims=True)
        cos = -(Nf * view).sum(1)
        vis = np.zeros(len(F), bool); vis[np.unique(ids[ids >= 0])] = True; vis &= cos > 0.35
        seen += vis
        lab = PT.lab(im); segs = segments(pred, im, car); cnt = np.zeros(len(CLASSES), int)
        dbg = im.copy() if debug else None
        for s in segs:
            k = label(lab, s)
            if k < 0: continue
            fs = np.unique(ids[s & (ids >= 0)]); fs = fs[vis[fs]]
            hit[fs, k] += 1; cnt[k] += 1
            if dbg is not None:
                col = [(255, 0, 255), (0, 0, 255), (255, 255, 0)][k]
                cs, _ = cv2.findContours(s.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(dbg, cs, -1, col, 2)
        if dbg is not None:
            os.makedirs(debug, exist_ok=True); cv2.imwrite(os.path.join(debug, f'seg_{n}.jpg'), dbg, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(n, 'segments', len(segs), dict(zip(CLASSES, cnt.tolist())), flush=True)
    return dict(V=V, F=F, hit=hit, seen=seen)


# ---------------------------------------------------------------------------------------------------------- stage 2
def face_classes(det, Vb, Fb, unscale, mirror=True):
    """per built-body face: feature class (-1 none) from the detection on the fit mesh (nearest fit face)"""
    from scipy.spatial import cKDTree
    Cf = det['V'][det['F']].mean(1); share = det['hit'] / np.maximum(det['seen'], 1)[:, None]
    share[det['seen'] < 2] = 0
    tree = cKDTree(Cf); Cb = unscale(Vb[Fb].mean(1))
    s = share[tree.query(Cb)[1]]
    if mirror: s = np.maximum(s, share[tree.query(Cb * [1, -1, 1])[1]])
    k = s.argmax(1); k[s.max(1) < MIN_SHARE] = -1
    return k, s


def components(Fb, mask):
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    idx = np.nonzero(mask)[0]
    if not len(idx): return []
    sub = Fb[idx]; e = np.sort(np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]), 1)
    fi = np.tile(np.arange(len(sub)), 3); key = e[:, 0] * (Fb.max() + 1) + e[:, 1]
    o = np.argsort(key); key, fi = key[o], fi[o]; same = key[1:] == key[:-1]
    a, b = fi[:-1][same], fi[1:][same]
    A = sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(len(sub), len(sub)))
    n, c = connected_components(A, directed=False)
    return [idx[c == i] for i in range(n)]


def _area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def _frame(n):
    n = n / np.linalg.norm(n); t = np.cross(n, [0, 0, 1.0])
    if np.linalg.norm(t) < 0.2: t = np.cross(n, [0, 1.0, 0])
    t /= np.linalg.norm(t); return t, np.cross(n, t), n


def disc_solid(c, n, r, prof, seg=28):
    """solid of revolution about axis n through c: prof = [(radius, height), ...] outer profile, closed at both ends"""
    t, b, n = _frame(np.asarray(n, float)); ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [c + h * n + rr * r * (np.cos(ang)[:, None] * t + np.sin(ang)[:, None] * b) for rr, h in prof]
    V = np.vstack(rings + [c + prof[0][1] * n, c + prof[-1][1] * n]); F = []
    for i in range(len(rings) - 1):
        for j in range(seg):
            a0, a1 = i * seg + j, i * seg + (j + 1) % seg; b0, b1 = a0 + seg, a1 + seg
            F += [[a0, b0, a1], [a1, b0, b1]]
    c0, c1 = len(V) - 2, len(V) - 1; last = (len(rings) - 1) * seg
    for j in range(seg):
        F += [[c0, (j + 1) % seg, j], [c1, last + j, last + (j + 1) % seg]]
    return V, np.array(F)


def _outline(P, c, t, b, kind):
    """clean 2-D outline (in the t, b plane at c) fitted to a feature's points: an ellipse for a lamp, a rounded
    rectangle for an opening (oriented by the points' principal axes, sized from their second moments)"""
    Q = np.c_[(P - c) @ t, (P - c) @ b]; mu = Q.mean(0); Q = Q - mu
    w, E = np.linalg.eigh(np.cov(Q.T)); E = E[:, ::-1]; w = w[::-1]
    if kind == 'ellipse':
        a, bb = 2 * np.sqrt(w); ang = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        L = np.c_[a * np.cos(ang), bb * np.sin(ang)]
    else:
        a, bb = np.sqrt(3 * w)                       # half sizes of a uniform rectangle with these moments
        r = 0.3 * min(a, bb); ang = np.linspace(0, np.pi / 2, 7); L = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi), (1, -1, 1.5 * np.pi)):
            cx, cy = sx * (a - r), sy * (bb - r)
            L += [(cx + r * np.cos(a0 + q), cy + r * np.sin(a0 + q)) for q in ang]
        L = np.array(L)
    return L @ E.T + mu, (a, bb)


def _clip_loop(L2, c, t, b, n, ray, h_lo, margin, step=0.15):
    """Pull a pocket outline in until every outline point, and the point `margin` further out, still lands on the body
    surface within the pocket's own height band when cast along -n. A pocket cut near the body's edge (an opening that
    wraps round the nose corner) otherwise carves through the side and leaves a notch in the car's outline (step 12,
    issue #76). Generic: works on any body and any opening."""
    mu = L2.mean(0); out = L2.copy()
    for i, q in enumerate(L2):
        d = q - mu; rlen = np.linalg.norm(d)
        if rlen < 1e-6: continue
        u = d / rlen; r = rlen
        while r > 0.3 * rlen:
            ok = True
            for rr in (r, r + margin):
                o = c + (mu + u * rr) @ np.array([t, b]) + 6.0 * n
                loc, _, _ = ray.intersects_location([o], [-n], multiple_hits=False)
                if not len(loc) or (loc[0] - c) @ n < h_lo: ok = False; break
            if ok: break
            r -= step
        out[i] = mu + u * r
    return out


def _prism(L2, c, t, b, n, z0, z1):
    """prism over the 2-D loop L2 (t, b coordinates about c) from z0 to z1 along n, as a closed mesh"""
    import trimesh
    from shapely.geometry import Polygon
    pr = trimesh.creation.extrude_polygon(Polygon(L2).buffer(0), z1 - z0)
    M = np.eye(4); M[:3, 0] = t; M[:3, 1] = b; M[:3, 2] = n; M[:3, 3] = c + z0 * n
    pr.apply_transform(M); return pr


def build_parts(V, F, k, share=None, wheels=(), exclude=None, min_area=4.0, max_area=400.0, depth=1.4, merge=6.0):
    """returns (V, F) of the body with clean pockets cut for openings and headlamps, and the parts:
    list of (name, V, F, rgb, rough, metal), and a log"""
    import trimesh, manifold3d as M3
    fa = _area(V, F); parts = []; log = []; cutters = []
    margin = float(os.environ.get('G14_FEAT_MARGIN', 0))
    ray = trimesh.Trimesh(V, F, process=False).ray if margin > 0 else None
    if exclude is not None: k = np.where(exclude, -1, k)       # e.g. the greenhouse: its glass is its own part
    for cls in range(len(CLASSES)):
        comps = components(F, k == cls)
        if cls > 0:
            # a lamp split in two by a glare or a bezel: pieces whose centres are close are one lamp
            cen = [V[F[c]].reshape(-1, 3).mean(0) for c in comps]; grp = list(range(len(comps)))
            for i in range(len(comps)):
                for j in range(i):
                    if np.linalg.norm(cen[i] - cen[j]) < merge: grp = [grp[j] if g == grp[i] else g for g in grp]
            comps = [np.concatenate([c for c, g in zip(comps, grp) if g == u]) for u in sorted(set(grp))]
        for comp in comps:
            A = fa[comp].sum()
            if A < min_area or A > max_area: continue
            c = (V[F[comp]].mean(1) * fa[comp, None]).sum(0) / A
            n = (np.cross(V[F[comp, 1]] - V[F[comp, 0]], V[F[comp, 2]] - V[F[comp, 0]])).sum(0); n /= np.linalg.norm(n)
            vs = np.unique(F[comp]); r = np.sqrt(A / np.pi)
            # dark tyre seen through the arch is not an opening; headlamps face forward, tail lamps face back
            if any(np.linalg.norm((V[vs] - wc)[:, [0, 2]], axis=1).min() < wr + 2.0 for wc, wr in wheels): continue
            if cls == 2 and n[0] < 0.3: continue
            if cls == 1 and n[0] > -0.3: continue
            if cls == 0 and share is not None and n[0] > 0.3 and share[comp, 2].mean() >= 0.4:
                cls_ = 2          # a lamp behind a tinted cover reads dark in most photos, but glints like glass in many
            else: cls_ = cls
            name = f'{CLASSES[cls_]}_{len(log)}'; t, b, n = _frame(n)
            P = V[F[comp]].reshape(-1, 3); h = (P - c) @ n
            top = h.max() + 2.0                                     # the cutter starts clear of the surface
            if cls_ == 0:
                L2, (a, bb) = _outline(P, c, t, b, 'rect')
                if min(a, bb) < 0.6: continue
                floor = h.min() - depth
                if ray is not None: L2 = _clip_loop(L2, c, t, b, n, ray, h.min() - 1.0, margin)
                cutters.append(_prism(L2, c, t, b, n, floor, top))
                # dark insert: a thin floor sheet just above the pocket floor (one-sided, a few triangles) and slats
                # across the opening's long axis
                from shapely.geometry import Polygon
                v2, f2 = trimesh.creation.triangulate_polygon(Polygon(L2 * 0.98).buffer(0))
                Vf = c + (floor + 0.05) * n + v2[:, :1] * t + v2[:, 1:] * b
                # both sides: a renderer that culls back faces must still see it (fix_normals cannot orient a sheet)
                parts.append((name + '_floor', np.vstack([Vf, Vf]), np.vstack([f2, f2[:, ::-1] + len(Vf)]), (20, 20, 22), 0.85, 0.1))
                long_ = np.linalg.svd(L2 - L2.mean(0))[2][0]; short = np.array([-long_[1], long_[0]])
                ext = (L2 @ short); el = (L2 @ long_); slats = []
                for q in np.arange(ext.min() + 0.7, ext.max() - 0.5, 1.1):
                    sl = np.c_[el.min() * 0.97, el.max() * 0.97]
                    rect = np.array([[sl[0, 0], q - 0.08], [sl[0, 1], q - 0.08], [sl[0, 1], q + 0.08], [sl[0, 0], q + 0.08]])
                    rect = rect[:, :1] * long_ + rect[:, 1:] * short
                    slats.append(_prism(rect, c, t, b, n, floor + 0.1, h.min() - 0.25))
                if slats:
                    sm = trimesh.util.concatenate(slats)
                    parts.append((name + '_slats', np.asarray(sm.vertices), np.asarray(sm.faces), (34, 34, 36), 0.5, 0.4))
            elif cls_ == 2:
                # headlamp: pocket, chrome reflector bowl, lamp lens; the pocket's rim reads as the lamp opening
                L2, (a, bb) = _outline(P, c, t, b, 'ellipse')
                d = min(3.0, max(1.2, 0.6 * min(a, bb))); floor = h.min() - d
                if ray is not None: L2 = _clip_loop(L2, c, t, b, n, ray, h.min() - 1.0, margin)
                cutters.append(_prism(L2, c, t, b, n, floor, top))
                ctr = c + (L2.mean(0) @ np.array([t, b])); rr = 0.85 * min(a, bb)
                Vr, Fr = disc_solid(ctr + (floor + 0.02) * n, n, rr, [(0.3, 0.0), (0.75, 0.3 * d), (1.0, 0.65 * d), (0.0, 0.66 * d)])
                parts.append((name + '_reflector', Vr, Fr, (210, 212, 216), 0.15, 1.0))
                Vl, Fl = disc_solid(ctr + (floor + 0.62 * d) * n, n, rr * 0.9, [(1.0, 0.0), (0.8, 0.1 * rr), (0.0, 0.16 * rr)])
                parts.append((name + '_lens', Vl, Fl, (232, 234, 238), 0.05, 0.0))
            else:
                # tail lamp: proud of the body, chrome bezel and a domed red lens
                rr = min(r, 4.5)
                Vb, Fb_ = disc_solid(c - 0.3 * n, n, rr * 1.08, [(1.0, 0.0), (1.0, 0.45), (0.88, 0.55), (0.0, 0.55)])
                parts.append((name + '_bezel', Vb, Fb_, (200, 202, 205), 0.2, 1.0))
                Vl, Fl = disc_solid(c + 0.2 * n, n, rr * 0.9, [(1.0, 0.0), (0.85, 0.35), (0.5, 0.55), (0.0, 0.62)])
                parts.append((name + '_lens', Vl, Fl, (200, 30, 30), 0.1, 0.0))
            log.append(dict(name=name, cls=CLASSES[cls_], area_in2=round(float(A), 1), centre_in=[round(float(x), 1) for x in c],
                            normal=[round(float(x), 2) for x in n]))
    cut = trimesh.util.concatenate(cutters) if cutters else None
    if cutters:
        body = trimesh.Trimesh(V, F, process=True)
        try:
            out = body.difference(cut, engine='manifold')
            if len(out.faces) > 0.5 * len(F): V, F = np.asarray(out.vertices), np.asarray(out.faces)
            else: print('feature cut rejected (body lost)', flush=True)
        except Exception as e:
            print('feature cut failed', e, flush=True)
    return V, F, parts, log, cut


def clean_plate(V, thick=0.3, round_in=0.4):
    """a thin add-on (fin, dive plane, spoiler) carved as voxel cells -> one clean flat plate: the cells' best-fit plane,
    the convex outline of the cells in that plane with rounded corners, extruded to the plate thickness"""
    import trimesh
    from shapely.geometry import MultiPoint
    c = V.mean(0); _, _, W = np.linalg.svd(V - c); t, b, n = W[0], W[1], W[2]
    Q = np.c_[(V - c) @ t, (V - c) @ b]
    poly = MultiPoint([tuple(q) for q in Q]).convex_hull.buffer(-round_in).buffer(round_in, quad_segs=4).simplify(0.05)
    pr = trimesh.creation.extrude_polygon(poly, thick)
    n = np.cross(t, b)                                   # right-handed frame, so the extrusion is not mirrored
    M = np.eye(4); M[:3, 0] = t; M[:3, 1] = b; M[:3, 2] = n; M[:3, 3] = c - thick / 2 * n
    pr.apply_transform(M); return np.asarray(pr.vertices), np.asarray(pr.faces)


if __name__ == '__main__':
    a = sys.argv[1:]
    det = detect(a[0], a[1], a[2], a[4] if len(a) > 4 else None)
    np.savez_compressed(a[3], **det)
