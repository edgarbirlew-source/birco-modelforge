"""Shape-from-silhouette for the dress shoe: no shoe template, no hand outlines.

1. A generic starter (flat-bottomed dome, taller at the heel) is only used to find each photo's rough viewing direction:
   a coarse search over azimuth / elevation / roll, scored by outline IoU after a 2D scale+shift alignment.
2. Cameras are refined (Powell, silhouette XOR / perimeter) against the current shape.
3. The shape is re-carved as a visual hull from the FIT photos only (a voxel stays if it projects inside the slightly
   dilated mask in every fit photo), meshed with marching cubes and smoothed.
4. Repeat 2-3. The holdout photo never carves; its camera alone is solved against the frozen shape, then scored.

Frame (mm, scale ASSUMED): x heel -> toe, y across the shoe, z up, sole bottom at z=0.
"""
import json, os, sys, time, cv2, numpy as np
from scipy.optimize import minimize
from skimage import measure
import trimesh
HERE = os.path.dirname(os.path.abspath(__file__))

W, H = 750, 1000
L_ASSUMED = float(os.environ.get('L_ASSUMED', 300.0))      # sole length, mm: NOT measured (no scale object)
PHOTOS = ['s01_side_toe_right', 's02_top_toe_right', 's03_front_low', 's04_side_toe_left', 's05_top_toe_left',
          's06_rear', 's07_lying_outer_up', 's08_sole_up', 's09_lying_inner_up', 's10_sole_oblique']
HOLDOUT = ['s03_front_low']
FIT = [p for p in PHOTOS if p not in HOLDOUT]
KEYS = ['az', 'el', 'roll', 'd', 'a', 'b', 'f']
# Coarse view hints (the only human input besides the mask boxes): rough camera direction in the shoe's frame, as
# read off each photo (toe left/right, from above/below, shoe lying on its side). The search covers +/- the window.
# az: where the camera sits around the shoe (-90 = the side seen with the toe to the right), el: above (+) / below (-)
PRIOR = {
    's01_side_toe_right': dict(az=-90, el=15, roll=0, win=(45, 30, 45)),
    's02_top_toe_right': dict(az=-90, el=60, roll=0, win=(45, 25, 45)),
    's03_front_low': dict(az=0, el=35, roll=0, win=(60, 30, 60)),
    's04_side_toe_left': dict(az=90, el=15, roll=0, win=(45, 30, 45)),
    's05_top_toe_left': dict(az=90, el=60, roll=0, win=(45, 25, 45)),
    's06_rear': dict(az=180, el=35, roll=0, win=(60, 30, 60)),
    's07_lying_outer_up': dict(az=-90, el=-10, roll=180, win=(45, 30, 60)),
    's08_sole_up': dict(az=-90, el=-65, roll=0, win=(180, 25, 180)),
    's09_lying_inner_up': dict(az=90, el=-10, roll=180, win=(45, 30, 60)),
    's10_sole_oblique': dict(az=90, el=-40, roll=180, win=(180, 30, 180)),
}
SC = dict(az=2.0, el=2.0, roll=2.0, d=40.0, a=4.0, b=4.0, f=30.0)


def rot(az, el, roll):
    az, el, roll = np.radians([az, el, roll])
    fwd = -np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    up0 = np.array([0, 0, 1.0]) if abs(fwd[2]) < 0.999 else np.array([1.0, 0, 0])
    right = np.cross(fwd, up0); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    R = np.stack([right, -up, fwd])
    cr, sr = np.cos(roll), np.sin(roll)
    return np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ R


def cam_RC(c, centre):
    R = rot(c['az'], c['el'], c['roll'])
    tgt = centre + c['a'] * R[0] - c['b'] * R[1]          # shift the aim point in the camera's right / up directions
    C = tgt - c['d'] * R[2]
    return R, C


def project(c, X, centre):
    R, C = cam_RC(c, centre); Xc = (X - C) @ R.T
    z = np.maximum(Xc[:, 2], 1e-3)
    return np.stack([c['f'] * Xc[:, 0] / z + W / 2, c['f'] * Xc[:, 1] / z + H / 2], -1), Xc[:, 2]


def raster(uv, F, s=1.0):
    img = np.zeros((int(H * s), int(W * s)), np.uint8)
    tri = np.round(uv[F] * s * 16).astype(np.int32)
    for t in tri: cv2.fillConvexPoly(img, t, 1, lineType=cv2.LINE_8, shift=4)
    return img


def starter(L=L_ASSUMED, n=40, k=24):
    """Generic starter only for the coarse view search: flat bottom, wider forefoot, taller heel."""
    xs = np.linspace(0, L, n); t = xs / L
    w = L * (0.13 + 0.07 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)) ** 0.7) * np.sqrt(np.clip(np.sin(np.pi * np.clip(t, 0.02, 0.98)), 0, 1)) + 1
    h = L * (0.40 - 0.25 * t) * np.sqrt(np.clip(np.sin(np.pi * np.clip(t, 0.02, 0.98)), 0, 1)) + 1
    ph = np.linspace(0, np.pi, k)
    V = []
    for x, wi, hi in zip(xs, w, h):
        V += [(x, wi * np.cos(p), hi * np.sin(p)) for p in ph]
    V = np.array(V); F = []
    for i in range(n - 1):
        for j in range(k - 1):
            a = i * k + j; b = a + 1; c = a + k; d = c + 1; F += [(a, c, b), (b, c, d)]
    for i in (0, n - 1):                                           # end caps + bottom
        for j in range(1, k - 1): F.append((i * k, i * k + j, i * k + j + 1))
    for i in range(n - 1): F += [(i * k, (i + 1) * k + k - 1, i * k + k - 1), (i * k, (i + 1) * k, (i + 1) * k + k - 1)]
    return V, np.array(F)


class Photo:
    def __init__(s, n):
        s.name = n; s.mask = (cv2.imread(f'{HERE}/work/masks/{n}.png', 0) > 0).astype(np.uint8)
        s.per = cv2.arcLength(max(cv2.findContours(s.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len), True)
        s.small = cv2.resize(s.mask, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        m = cv2.moments(s.small, True); s.c = np.array([m['m10'] / m['m00'], m['m01'] / m['m00']]); s.area = m['m00']


def err(ph, c, V, F, centre, details=False):
    uv, z = project(c, V, centre)
    if (z < 10).any(): return 1e3 if not details else (dict(bad=True), None)
    sil = raster(uv, F); a, b = sil > 0, ph.mask > 0
    xor = float((a ^ b).sum())
    if details:
        return dict(iou=round(float((a & b).sum()) / float((a | b).sum()), 4), outline_err_px=round(xor / ph.per, 2)), sil
    return xor / ph.per


def coarse(ph, V, F, centre, f0=750.0, prior=None):
    """Viewing-direction search: orthographic-like render, 2D scale + shift to the mask, IoU at quarter res."""
    best = []
    d0 = 6 * L_ASSUMED
    pa, pe, pr, (wa, we, wr) = prior['az'], prior['el'], prior['roll'], prior['win']
    for el in np.arange(pe - we, pe + we + 1, 10):
        if abs(el) > 85: continue
        for az in np.arange(pa - wa, pa + wa + 1, 15):
            for roll in np.arange(pr - wr, pr + wr + 1, 15):
                c = dict(az=az, el=el, roll=roll, d=d0, a=0, b=0, f=f0)
                uv, _ = project(c, V, centre); uv = uv / 4
                cen = uv.mean(0)
                sil = raster(uv * 4, F, 0.25)
                m = cv2.moments(sil, True)
                if m['m00'] < 5: continue
                k = np.sqrt(ph.area / m['m00']); cc = np.array([m['m10'] / m['m00'], m['m01'] / m['m00']])
                uv2 = (uv - cc) * k + ph.c
                sil2 = raster(uv2 * 4, F, 0.25) > 0; b = ph.small > 0
                iou = (sil2 & b).sum() / max(1, (sil2 | b).sum())
                best.append((iou, az, el, roll, k, cc, ph.c))
    best.sort(key=lambda t: -t[0])
    out = []
    for iou, az, el, roll, k, cc, pc in best[:4]:
        c = dict(az=float(az), el=float(el), roll=float(roll), d=d0 / k, a=0.0, b=0.0, f=f0)
        # scaling by d moves points about the principal point; then shift so the centroids meet
        p0 = np.array([W / 8, H / 8]); cs = (cc - p0) * k + p0; off = (pc - cs) * 4          # full-res px
        c['a'] = -off[0] * c['d'] / f0; c['b'] = off[1] * c['d'] / f0
        out.append((iou, c))
    return out


STANDING = ['s01_side_toe_right', 's02_top_toe_right', 's03_front_low', 's04_side_toe_left', 's05_top_toe_left', 's06_rear']


def above_ok(n, c):
    """The shoe stands on the box lid in these photos, so the camera is above the lid (elevation 0..89)."""
    return n not in STANDING or 0.0 <= c['el'] <= 89.0


def fit_cam(ph, c, V, F, centre, iters=600):
    x0 = np.array([c[k] for k in KEYS]); sc = np.array([SC[k] for k in KEYS])
    def fn(z):
        cc = dict(zip(KEYS, x0 + z * sc))
        if not (300 < cc['f'] < 2500 and cc['d'] > 0.6 * L_ASSUMED): return 1e3
        if not above_ok(ph.name, cc): return 1e3  # a silhouette seen from below mirrors one seen from above
        return err(ph, cc, V, F, centre)
    r = minimize(fn, np.zeros(len(KEYS)), method='Powell', options=dict(maxfev=iters, xtol=1e-3, ftol=1e-5))
    return dict(zip(KEYS, x0 + r.x * sc)), r.fun


def carve(phs, cams, centre, vox=2.5, dil=3, allow_miss=0, grid=False):
    """Visual hull from the given photos. A voxel survives if it lands inside the (dilated) mask in all photos
    (or all but `allow_miss`)."""
    lo = centre - np.array([0.75, 0.45, 0.45]) * L_ASSUMED; hi = centre + np.array([0.75, 0.45, 0.45]) * L_ASSUMED
    g = [np.arange(lo[i], hi[i], vox) for i in range(3)]
    X, Y, Z = np.meshgrid(*g, indexing='ij'); P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1)
    votes = np.zeros(len(P), np.int16)
    for ph in phs:
        m = cv2.dilate(ph.mask, np.ones((2 * dil + 1, 2 * dil + 1), np.uint8))
        uv, z = project(cams[ph.name], P, centre)
        u = np.round(uv[:, 0]).astype(int); v = np.round(uv[:, 1]).astype(int)
        ok = (u >= 0) & (u < W) & (v >= 0) & (v < H) & (z > 0)
        inside = np.zeros(len(P), bool); inside[ok] = m[v[ok], u[ok]] > 0
        votes += inside
    occ = (votes >= len(phs) - allow_miss).reshape(X.shape)
    lab = measure.label(occ);
    if lab.max() > 1:
        sizes = np.bincount(lab.ravel()); sizes[0] = 0; occ = lab == np.argmax(sizes)
    if grid: return occ, lo, vox
    vol = np.pad(occ.astype(np.float32), 1)
    from scipy.ndimage import gaussian_filter
    vol = gaussian_filter(vol, 1.0)
    Vm, Fm, _, _ = measure.marching_cubes(vol, 0.5)
    Vm = (Vm - 1) * vox + lo
    mesh = trimesh.Trimesh(Vm, Fm[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(mesh, iterations=10)
    return mesh, int(occ.sum())


def decimate(mesh, n=6000):
    try:
        return mesh.simplify_quadric_decimation(face_count=n)
    except Exception:
        return mesh


def main():
    t0 = time.time()
    phs = {n: Photo(n) for n in PHOTOS}
    V, F = starter(); centre = np.array([L_ASSUMED / 2, 0, L_ASSUMED * 0.12])
    cams, cand = {}, {}
    warm = os.environ.get('WARM')
    if warm:   # continue from an earlier fit: its cameras + its hull; re-search the photos named in RESEARCH
        w = json.load(open(warm)); cams = {n: w['cams'][n] for n in FIT}
        hull = trimesh.load(warm.replace('.json', '_hull.ply') if os.path.exists(warm.replace('.json', '_hull.ply')) else f'{HERE}/work/fit/hull.ply')
        hs = decimate(hull, 1500); Vh, Fh = np.asarray(hs.vertices), np.asarray(hs.faces); m2 = decimate(hull); Vm, Fm = np.asarray(m2.vertices), np.asarray(m2.faces)
        for n in PHOTOS:
            if n in os.environ.get('RESEARCH', '').split(',') or n in HOLDOUT:
                cand[n] = coarse(phs[n], Vh, Fh, centre, prior=PRIOR[n])
            else:
                cand[n] = [(0, cams[n])]
        for n in os.environ.get('RESEARCH', '').split(','):
            if n not in FIT: continue
            best = (cams[n], err(phs[n], cams[n], Vm, Fm, centre) if above_ok(n, cams[n]) else 1e3)
            for _, c in cand[n]:
                c2, e = fit_cam(phs[n], c, Vm, Fm, centre, iters=500)
                if e < best[1]: best = (c2, e)
            print('research', n, round(best[1], 2), {k: round(v, 1) for k, v in best[0].items()}, flush=True); cams[n] = best[0]
    for n in ([] if warm else PHOTOS):
        cand[n] = coarse(phs[n], V, F, centre, prior=PRIOR[n])
        print('coarse', n, [(round(i, 3), int(c['az']), int(c['el']), int(c['roll'])) for i, c in cand[n]], f'{time.time() - t0:.0f}s', flush=True)
    for n in ([] if warm else FIT):                  # refine the top candidates on the starter, keep the best
        best = None
        for _, c in cand[n]:
            c2, e = fit_cam(phs[n], c, V, F, centre, iters=400)
            if best is None or e < best[1]: best = (c2, e)
        cams[n] = best[0]; print('init', n, round(best[1], 2), flush=True)
    json.dump(dict(cams=cams, cand={n: [(i, c) for i, c in cand[n]] for n in PHOTOS}), open(f'{HERE}/work/coarse.json', 'w'), default=float)
    mesh = None
    for it in range(int(os.environ.get('ROUNDS', 4))):
        mesh, nv = carve([phs[n] for n in FIT], cams, centre, allow_miss=1 if it == 0 else 0)
        m2 = decimate(mesh); Vm, Fm = np.asarray(m2.vertices), np.asarray(m2.faces)
        es = []
        for n in FIT:
            cams[n], e = fit_cam(phs[n], cams[n], Vm, Fm, centre, iters=500); es.append(e)
        print(f'round {it}: voxels {nv} mean err {np.mean(es):.2f} {time.time() - t0:.0f}s', flush=True)
    mesh, nv = carve([phs[n] for n in FIT], cams, centre)
    m2 = decimate(mesh); Vm, Fm = np.asarray(m2.vertices), np.asarray(m2.faces)
    for n in HOLDOUT:
        best = None
        for _, c in cand[n]:
            c2, e = fit_cam(phs[n], c, Vm, Fm, centre, iters=500)
            if best is None or e < best[1]: best = (c2, e)
        cams[n], _ = fit_cam(phs[n], best[0], Vm, Fm, centre, iters=1500)
    os.makedirs(f'{HERE}/work/fit', exist_ok=True)
    rep = dict(L_assumed_mm=L_ASSUMED, size_status='NOT MEASURED (no scale object)', centre=centre.tolist(),
               fit_photos=FIT, holdout_photos=HOLDOUT, cams=cams, per_photo={})
    for n in PHOTOS:
        d, sil = err(phs[n], cams[n], Vm, Fm, centre, details=True)
        d['role'] = 'holdout (shape frozen, camera solved only)' if n in HOLDOUT else 'fit (carved the shape)'
        rep['per_photo'][n] = d; cv2.imwrite(f'{HERE}/work/fit/{n}_sil.png', sil * 255); print(n, d, flush=True)
    mesh.export(f'{HERE}/work/fit/hull.ply'); mesh.export(f'{HERE}/work/fit/fit_hull.ply')
    json.dump(rep, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
