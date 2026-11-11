"""Contour match gate (Edgar 2026-11-07) for GT40 G7.

For every photo, in that photo's fitted camera, the GAME model (every part of the exported build: body, wheels,
mirrors, lamps, pins, vents) is rasterised and compared with the photo's cut-out of the whole car:

  1. red / green outline overlay on the photo (red = model sticks out, green = model falls short)
  2. outline overlap (intersection / union) >= 0.95 in every photo
  3. body lines within 1 in of the photo: for each line, the median distance (both directions) between the model's
     line and the photo's line in every photo that shows it, converted to inches with the pixel footprint at that
     depth; the 90th percentile is reported too.
       outline lines   front fender peaks, rear haunches, tail lip, nose, cabin roof: the parts of the outline that the
                       model faces in that 3D zone produce (face-id raster), against the photo outline nearby
       paint lines     orange nose edge, stripe edges, hood (the stripe / nose edges across the hood show its dip
                       between the fender peaks): boundaries of the model's orange (atlas colour per face) against the
                       photo's orange (HSV class), wheels and lamps excluded
       beltline        side views: top edge of the painted body under the side glass (model: paint / glass boundary;
                       photo: Gulf-blue class boundary), x = -12..20 in
       door cut        side views: the model's door shut-line projected (visible parts) against thin dark lines in
                       the photo (black-hat filter); model -> photo distance only
  4. profiles: side, front and rear top contours compared column by column at named stations
  5. previous gates (G6 gate report) still pass

usage: python -m recon.g7.gate7 PHOTO_DIR CUTOUT_DIR FIT_JSON BUILD_DIR OUT_DIR
"""
import os, sys, json, pickle
import numpy as np, cv2, trimesh
from PIL import Image
from recon.photoset import pose
from . import contour as CT, paint7 as P7

IN = 0.0254
LINES = {   # name: (x range, |y| range, z range) in inches, model frame
    'front_fender_peaks': ((28, 72), (14, 42), (20, 40)),
    'rear_haunches': ((-72, -22), (14, 44), (22, 44)),
    'tail_lip': ((-90, -70), (0, 44), (22, 40)),
    'nose': ((72, 95), (0, 44), (0, 30)),
    'cabin_roof': ((-30, 32), (0, 24), (32, 50)),
}
PAINT_LINES = {'orange_nose_edge': 'nose', 'stripe_edges': 'stripe', 'hood_paint_edges': 'hood'}
LIMIT_IN = 1.0
MIN_PTS = 25


def load_build(build_dir):
    sc = pickle.load(open(os.path.join(build_dir, 'stage', 'scene.pkl'), 'rb'))
    meta = pickle.load(open(os.path.join(build_dir, 'stage', 'meta.pkl'), 'rb'))
    fa = os.path.join(build_dir, 'atlas_base.png')        # baked atlas, or the pre-bake one when only staged
    if not os.path.exists(fa): fa = os.path.join(build_dir, 'atlas_base_g5.png')
    atlas = np.asarray(Image.open(fa).convert('RGB'))
    return sc, meta, atlas


def model_faces(sc, atlas, pal):
    """All game-model faces (inches) with per-face kind: 0 paint-blue, 1 paint-orange, 2 other paint colour,
    3 glass, 4 wheel / tyre, 5 other part; and the face centroid (for the 3D zone of outline points)."""
    V, F, K = [], [], []; off = 0; O = np.array(pal['orange'], float); Bl = np.array(pal['blue'], float)
    H, W = atlas.shape[:2]
    for nm, mat, Vs, Fs, n, uv in sc['game_body']:
        if mat == 'paint' and uv is not None:
            c = uv[Fs].mean(1); px = np.clip((c[:, 0] * W).astype(int), 0, W - 1); py = np.clip(((1 - c[:, 1]) * H).astype(int), 0, H - 1)
            col = atlas[py, px].astype(float)
            k = np.where(np.linalg.norm(col - O, axis=1) < 60, 1, np.where(np.linalg.norm(col - Bl, axis=1) < 60, 0, 2))
        else:
            k = np.full(len(Fs), 3 if 'glass' in mat else 5)
        V.append(Vs); F.append(Fs + off); K.append(k); off += len(Vs)
    for nm, mat, Vs, Fs, src in sc['game_parts']:
        k = 4 if nm.startswith('wheel') or 'tyre' in mat or 'tire' in mat else (3 if 'glass' in mat else 5)
        V.append(np.asarray(Vs)); F.append(np.asarray(Fs) + off); K.append(np.full(len(Fs), k)); off += len(Vs)
    V = np.concatenate(V); F = np.concatenate(F); K = np.concatenate(K)
    return V, F, K


def model_face_uv(sc):
    """Per-face corner UVs (n_faces, 3, 2) in model_faces order; NaN for faces without a painted atlas."""
    out = []
    for nm, mat, Vs, Fs, n, uv in sc['game_body']:
        out.append(uv[Fs].astype(float) if (mat == 'paint' and uv is not None) else np.full((len(Fs), 3, 2), np.nan))
    for nm, mat, Vs, Fs, src in sc['game_parts']:
        out.append(np.full((len(Fs), 3, 2), np.nan))
    return np.concatenate(out)


def pixel_interp(fid, V_in, F, v):
    """Barycentric weights of every covered pixel in its face: (ys, xs, face, w (n, 3)). Large flat faces (the
    decimated hood, the tail face) then get their paint and 3D position per pixel, not from the face centroid."""
    uv, _ = pose.project(V_in * IN, v['K'], v['R'], v['t'])
    ys, xs = np.nonzero(fid >= 0); f = fid[ys, xs]
    A, B, Cc = uv[F[f, 0]], uv[F[f, 1]], uv[F[f, 2]]; P = np.c_[xs, ys].astype(float)
    v0, v1, v2 = B - A, Cc - A, P - A
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1); d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den
    w = np.clip(np.c_[1 - b1 - b2, b1, b2], 0, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    return ys, xs, f, w


def pixel_paint(fid, V, F, FUV, v, atlas):
    """Per-pixel atlas colour (BGR float, NaN off the painted skin) and per-pixel 3D point (inches)."""
    H, W = atlas.shape[:2]; ys, xs, f, w = pixel_interp(fid, V, F, v)
    col = np.full(fid.shape + (3,), np.nan); P3 = np.zeros(fid.shape + (3,))
    P3[ys, xs] = (V[F[f]] * w[:, :, None]).sum(1)
    q = (FUV[f] * w[:, :, None]).sum(1); ok = np.isfinite(q[:, 0])
    px = np.clip((q[ok, 0] * W).astype(int), 0, W - 1); py = np.clip(((1 - q[ok, 1]) * H).astype(int), 0, H - 1)
    col[ys[ok], xs[ok]] = atlas[py, px].astype(float)
    return col, P3


def face_raster(V_in, F, v, scale=1.0):
    """z-buffered face id image (-1 = background) at photo resolution."""
    w, h = v['size']; uv, z = pose.project(V_in * IN, v['K'], v['R'], v['t']); uv = uv * scale
    zf = z[F].mean(1); ok = (z[F] > 0.05).all(1)
    idx = np.nonzero(ok)[0]; order = idx[np.argsort(-zf[idx])]
    img = np.full((int(h * scale), int(w * scale)), -1, np.int32)
    tri = np.round(uv[F[order]] * 4).astype(np.int32)
    for t, fi in zip(tri, order): cv2.fillConvexPoly(img, t, int(fi), lineType=cv2.LINE_8, shift=2)
    return img


def edge_px(mask):
    e = np.zeros(mask.shape, np.uint8); c, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(e, c, -1, 1, 1); return e.astype(bool)


def boundary(mask):
    m = mask.astype(np.uint8); return (m - cv2.erode(m, np.ones((3, 3), np.uint8))).astype(bool)


def two_way(model_e, photo_e, model_sel, fp, cap_px=None):
    """Distances (in) model-line pixels -> photo line, and photo-line pixels whose nearest model edge pixel is in the
    selection -> model edge."""
    if model_sel.sum() < MIN_PTS or photo_e.sum() < MIN_PTS: return None
    dp = cv2.distanceTransform((~photo_e).astype(np.uint8), cv2.DIST_L2, 5)
    a = dp[model_sel]
    dm, lab = cv2.distanceTransformWithLabels((~model_e).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(model_e); lab_sel = np.zeros(lab.max() + 1, bool)
    # label ids are assigned to zero pixels in scan order
    zl = lab[model_e]; lab_sel[zl[model_sel[model_e]]] = True
    pe = photo_e & lab_sel[lab] & (dm < (cap_px if cap_px else 1e9))
    b = dm[pe]
    d = np.r_[a, b] * fp
    return d


def stats(d):
    return {'median_in': round(float(np.median(d)), 2), 'p90_in': round(float(np.percentile(d, 90)), 2), 'n': int(len(d))}


def run(photo_dir, cut, fit_path, build_dir, out, log=print):
    os.makedirs(out, exist_ok=True); fit = json.load(open(fit_path))
    sc, meta, atlas = load_build(build_dir); pal = meta['pal']
    V, F, K = model_faces(sc, atlas, pal); C = V[F].mean(1); FUV = model_face_uv(sc)
    O = np.array(pal['orange'], float); Bl = np.array(pal['blue'], float)
    w_stripe = float(meta['meas']['stripe_half_width_in'])
    views = CT.fitted_views(photo_dir, fit, cut)
    res = {'photos': {}, 'lines': {}, 'profiles': {}}; tiles = []
    line_d = {k: [] for k in list(LINES) + list(PAINT_LINES) + ['beltline', 'door_cut']}
    for v in views:
        fid = face_raster(V, F, v); M = fid >= 0; tg = v['full']
        iou = CT.iou(M, tg)
        _, z = pose.project(V * IN, v['K'], v['R'], v['t']); fp = CT.footprint_in(v, float(np.median(z)))
        r = {'overlap': round(iou, 4), 'pass': iou >= 0.95, 'model_outside_px': int((M & ~tg).sum()), 'model_short_px': int((tg & ~M).sum()),
             'inch_per_px': round(fp, 4), 'lines': {}}
        img = CT.overlay(v, M, tg, f"{v['file'][13:-4]}   overlap {iou:.3f} {'PASS' if iou >= 0.95 else 'FAIL'}")
        cv2.imwrite(os.path.join(out, 'overlay_' + v['file'][:-4] + '.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
        tiles.append(cv2.resize(img, (836, 470)))
        # outline lines
        me, pe = edge_px(M), edge_px(tg)
        fin = cv2.erode(M.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)   # face id just inside the edge
        idimg = fid.copy(); idimg[~M] = -1
        # nearest valid face id for edge pixels
        inner = np.where(fin, fid, -1)
        _, lab = cv2.distanceTransformWithLabels((inner < 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(inner >= 0); lab2pix = np.zeros((lab.max() + 1, 2), int); lab2pix[lab[inner >= 0]] = np.c_[ys, xs]
        ey, ex = np.nonzero(me); src = lab2pix[lab[ey, ex]]; ef = inner[src[:, 0], src[:, 1]]
        P = C[np.maximum(ef, 0)]
        for name, ((x0, x1), (y0, y1), (z0, z1)) in LINES.items():
            sel = (ef >= 0) & (P[:, 0] >= x0) & (P[:, 0] <= x1) & (np.abs(P[:, 1]) >= y0) & (np.abs(P[:, 1]) <= y1) & (P[:, 2] >= z0) & (P[:, 2] <= z1) & (K[np.maximum(ef, 0)] != 4)
            ms = np.zeros(M.shape, bool); ms[ey[sel], ex[sel]] = True
            d = two_way(me, pe, ms, fp, cap_px=25.0 / fp)
            if d is not None: r['lines'][name] = stats(d); line_d[name].append(d)
        # paint lines
        Kimg = np.where(M, K[np.maximum(fid, 0)], -1)
        pcol, Pf = pixel_paint(fid, V, F, FUV, v, atlas); pnt = np.isfinite(pcol[..., 0])   # per-pixel paint
        Kimg[pnt] = np.where(np.linalg.norm(pcol[pnt] - O, axis=1) < 60, 1, np.where(np.linalg.norm(pcol[pnt] - Bl, axis=1) < 60, 0, 2))
        mo = Kimg == 1; body = (Kimg >= 0) & (Kimg <= 2)
        po = P7.orange_mask(v['path'], v['full']) & body
        mo = mo & body
        mb, pb = boundary(mo) & cv2.erode(body.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool), boundary(po) & cv2.erode(body.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        x, ay, zz = Pf[..., 0], np.abs(Pf[..., 1]), Pf[..., 2]
        zones = {'nose': (x > 40) & (ay > w_stripe + 2.0),
                 'stripe': (x < 44) & (x > -80) & (np.abs(ay - w_stripe) < 2.5) & (zz > 24),
                 'hood': (x > 35) & (x < 82) & (ay < 16) & (zz > 18)}
        for name, zk in PAINT_LINES.items():
            ms = mb & zones[zk]
            d = two_way(mb, pb, ms, fp, cap_px=12.0 / fp)
            if d is not None: r['lines'][name] = stats(d); line_d[name].append(d)
        # beltline / door cut on the side views
        if v['pos'] in ('03', '07'):
            glass = Kimg == 3; paint = body
            mbelt = boundary(paint) & cv2.dilate(glass.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (x > -12) & (x < 20) & (zz > 24) & (zz < 36)
            im = cv2.imread(v['path']); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
            Hh, S, Vv = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
            blue = (Hh > 180) & (Hh < 225) & (S > 0.25) & (Vv > 0.45) & v['full']
            blue = cv2.morphologyEx(blue.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
            pbelt = boundary(blue)
            d = two_way(boundary(paint) & (x > -12) & (x < 20) & (zz > 24) & (zz < 36), pbelt, mbelt, fp, cap_px=12.0 / fp)
            if d is not None: r['lines']['beltline'] = stats(d); line_d['beltline'].append(d)
            seams = meta.get('seams', {}).get('door', [])
            g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
            dark = (bh > 28) & v['full']; dt = cv2.distanceTransform((~dark).astype(np.uint8), cv2.DIST_L2, 5)
            dd = []
            for lp, closed in seams:
                Q = np.asarray(lp['P']); uvq, zq = pose.project(Q * IN, v['K'], v['R'], v['t'])
                qi = np.round(uvq).astype(int); okq = (qi[:, 0] >= 0) & (qi[:, 1] >= 0) & (qi[:, 0] < v['size'][0]) & (qi[:, 1] < v['size'][1])
                if not okq.any(): continue
                fq = fid[qi[okq, 1], qi[okq, 0]]; vis = fq >= 0
                vis &= np.linalg.norm(C[np.maximum(fq, 0)] - Q[okq], axis=1) < 4.0       # not hidden behind another part
                vis &= np.sign(Q[okq][:, 1]) == (1 if v['pos'] == '03' else -1)
                dd.append(dt[qi[okq][vis, 1], qi[okq][vis, 0]] * fp)
            if dd and sum(len(q) for q in dd) >= MIN_PTS:
                d = np.concatenate(dd); r['lines']['door_cut'] = stats(d); line_d['door_cut'].append(d)
        res['photos'][v['file']] = r
        log(f"{v['file']}: overlap {iou:.4f}; " + ', '.join(f"{k} {q['median_in']}" for k, q in r['lines'].items()))
        # profiles
        res['profiles'][v['file']] = profiles(v, M, tg, fp)
    while len(tiles) % 3: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(os.path.join(out, 'contour_overlays.jpg'), np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    for k, ds in line_d.items():
        if not ds: res['lines'][k] = {'status': 'not measured'}; continue
        per = [float(np.median(d)) for d in ds]
        res['lines'][k] = {**stats(np.concatenate(ds)), 'photos': len(ds), 'worst_photo_median_in': round(max(per), 2),
                           'pass': max(per) <= LIMIT_IN}
    ov = [r['overlap'] for r in res['photos'].values()]
    res['summary'] = {'overlap_min': min(ov), 'overlap_mean': round(float(np.mean(ov)), 4), 'overlap_pass': all(o >= 0.95 for o in ov),
                      'lines_pass': all(q.get('pass', False) for q in res['lines'].values() if 'pass' in q),
                      'lines_failing': [k for k, q in res['lines'].items() if 'pass' in q and not q['pass']]}
    res['summary']['pass'] = res['summary']['overlap_pass'] and res['summary']['lines_pass']
    json.dump(res, open(os.path.join(out, 'contour_gate.json'), 'w'), indent=1, default=float)
    return res


STATIONS = {   # name: 3D point (in) whose image column / row the profiles are compared at (left side; mirrored for 06-08)
    'side': {'nose_tip': (82, 30, 18), 'front_fender_peak': (47.5, 30, 30), 'windshield_base': (34, 0, 28), 'roof': (0, 0, 42),
             'rear_haunch': (-47.5, 30, 34), 'tail_lip': (-79, 30, 33)},
    'front': {'fender_peak_L': (47.5, 26, 30), 'hood_dip_centre': (47.5, 0, 26), 'fender_peak_R': (47.5, -26, 30), 'roof_centre': (0, 0, 42)},
    'rear': {'haunch_L': (-47.5, 30, 34), 'deck_centre': (-60, 0, 32), 'haunch_R': (-47.5, -30, 34), 'roof_centre': (0, 0, 42)},
}


def profiles(v, M, tg, fp):
    kind = {'03': 'side', '07': 'side', '01': 'front', '05': 'rear'}.get(v['pos'])
    if not kind: return None
    out = {}
    for name, p in STATIONS[kind].items():
        q = np.array(p, float)
        if v['pos'] == '07': q[1] = -q[1]
        uv, _ = pose.project((q * IN)[None], v['K'], v['R'], v['t']); c = uv[0, 0]
        a = CT.top_profile(M, [c])[0]; b = CT.top_profile(tg, [c])[0]
        out[name] = {'column_px': round(float(c), 1), 'model_top_px': a, 'photo_top_px': b,
                     'model_above_photo_in': None if np.isnan(a) or np.isnan(b) else round(float((b - a) * fp), 2)}
    return out


if __name__ == '__main__':
    run(*sys.argv[1:6])
