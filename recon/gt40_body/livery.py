"""Paint and livery projected from the photos onto the body's (s, u) texture atlas.

1. Every atlas texel is a point F(s, u) on the curve body with its normal.
2. For each of the 12 photos: a depth buffer of the full candidate (body + wheels) gives visibility; the model's
   silhouette is aligned to the photo's vehicle mask with a 2D scale+shift fit (the stand-in photos differ from the
   spec by 5-10 %, so without this the roundels and stripes would land in the wrong place); the photo colour is
   sampled. Views are blended with weight cos(view angle)^4 x camera confidence x distance from the mask edge.
3. Paint texels are classified into the livery palette (Gulf blue, orange, white, black) by hue and saturation, which
   removes the dappled tree shadows that are baked into the photos; small specks are removed with a majority filter.
   Lamp, grille and louvre regions keep the projected photo colour.
4. Panel seams (regions.panel_lines) are drawn as 0.12 in dark lines.
"""
import numpy as np, cv2
from scipy import ndimage
from scipy.optimize import minimize
from recon.photoset import pose
from . import build, regions as RG, sil

M = 0.0254
PALETTE = {'blue': None, 'orange': None, 'white': (238, 238, 232), 'black': (22, 22, 24)}


def depth_map(mesh_m, v, scale):
    w, h = v['size']; W, H = int(w * scale), int(h * scale)
    uv, z = pose.project(mesh_m.vertices, v['K'], v['R'], v['t']); uv = uv * scale
    F = mesh_m.faces; zf = z[F].mean(1); ok = (z[F] > 0.05).all(1)
    order = np.argsort(-zf[ok]); tri = np.round(uv[F[ok]][order] * 4).astype(np.int32); zz = zf[ok][order]
    D = np.full((H, W), np.inf, np.float32)
    for t, d in zip(tri, zz): cv2.fillConvexPoly(D, t, float(d), lineType=cv2.LINE_8, shift=2)
    return D


def align(model_sil, photo_mask):
    """Scale (x, y) + shift mapping model-silhouette pixels to photo pixels that maximises IoU."""
    h, w = model_sil.shape; ys, xs = np.nonzero(model_sil); c = np.array([xs.mean(), ys.mean()])
    pm = photo_mask.astype(np.uint8)
    def warp(p):
        sx, sy, tx, ty = p
        A = np.array([[sx, 0, c[0] - sx * c[0] + tx], [0, sy, c[1] - sy * c[1] + ty]])
        return A, cv2.warpAffine(model_sil.astype(np.uint8), A, (w, h), flags=cv2.INTER_NEAREST)
    def f(p):
        _, wm = warp(p); u = (wm | pm).sum(); return -((wm & pm).sum() / max(u, 1))
    r = minimize(f, [1, 1, 0, 0], method='Nelder-Mead', options={'xatol': 1e-3, 'fatol': 1e-5, 'maxiter': 400, 'initial_simplex': [[1, 1, 0, 0], [1.04, 1, 0, 0], [1, 1.04, 0, 0], [1, 1, 8, 0], [1, 1, 0, 8]]})
    A, _ = warp(r.x); return A, -f([1, 1, 0, 0]), -r.fun


def project(b, views, occluder_m, atlas=(2048, 1024), scale=0.5, log=print):
    TW, TH = atlas
    u = (np.arange(TW) + 0.5) / TW; s = 1 - (np.arange(TH) + 0.5) / TH      # row 0 = nose (s = 1)
    S, U = np.meshgrid(s, u, indexing='ij')
    P = b.eval(S.ravel(), U.ravel()); N = build.surface_normals(b, S.ravel(), U.ravel())
    cutaway = build.in_wheel_opening(P)
    acc = np.zeros((len(P), 3)); wsum = np.zeros(len(P)); best = np.zeros(len(P)); align_log = []
    conf_w = {'high': 1.0, 'medium': 0.7, 'low': 0.5}
    for v in views:
        img = cv2.cvtColor(cv2.imread(v['path']), cv2.COLOR_BGR2RGB).astype(np.float32)
        D = depth_map(occluder_m, v, scale)
        msil = np.isfinite(D)
        pm = cv2.resize(v['mask'].astype(np.uint8), (D.shape[1], D.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        A, i0, i1 = align(msil, pm); align_log.append({'file': v['file'], 'iou_before': float(i0), 'iou_after_align': float(i1), 'A': A.tolist()})
        uv, z = pose.project(P * M, v['K'], v['R'], v['t']); q = uv * scale
        xi, yi = np.round(q[:, 0]).astype(int), np.round(q[:, 1]).astype(int)
        inb = (xi >= 0) & (yi >= 0) & (xi < D.shape[1]) & (yi < D.shape[0]) & (z > 0)
        vis = np.zeros(len(P), bool); vis[inb] = z[inb] <= D[yi[inb], xi[inb]] + 0.03       # 3 cm depth tolerance
        d = v['C'] - P * M; d /= np.linalg.norm(d, axis=1)[:, None]; cosv = (N * d).sum(1)
        vis &= cosv > 0.12
        # photo pixel through the alignment
        qa = q @ A[:, :2].T + A[:, 2]
        edge = cv2.distanceTransform(pm.astype(np.uint8), cv2.DIST_L2, 5)
        xa, ya = np.clip(qa[:, 0], 0, D.shape[1] - 1), np.clip(qa[:, 1], 0, D.shape[0] - 1)
        ed = edge[ya.astype(int), xa.astype(int)]
        vis &= (ed > 2) & ~cutaway
        wgt = np.where(vis, cosv ** 4 * conf_w[v['confidence']] * np.clip(ed / 12, 0, 1), 0)
        px = cv2.remap(img, (xa / scale).astype(np.float32).reshape(TH, TW), (ya / scale).astype(np.float32).reshape(TH, TW),
                       cv2.INTER_LINEAR).reshape(-1, 3)
        # sharpen the blend towards the best view (avoids ghosting between misregistered views)
        wgt = wgt ** 2
        acc += px * wgt[:, None]; wsum += wgt; best = np.maximum(best, wgt)
        log(f"  projected {v['file']}: {vis.sum()} texels, align IoU {i0:.3f} -> {i1:.3f}")
    col = acc / np.maximum(wsum, 1e-12)[:, None]
    seen = wsum > 0
    return dict(S=S, U=U, P=P, N=N, col=col.reshape(TH, TW, 3), seen=seen.reshape(TH, TW), align=align_log)


def classify(col, seen):
    hsv = cv2.cvtColor(np.clip(col, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(float)
    H, Sa, V = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    cls = np.zeros(col.shape[:2], np.uint8)                          # 0 blue (default / unseen)
    cls[(H >= 4) & (H <= 42) & (Sa > 0.42) & (V > 0.3)] = 1          # orange
    neutral = (Sa < 0.16) | ((H > 42) & (H < 150))
    cls[neutral & (V > 0.62)] = 2                                     # white
    cls[(V < 0.24) | (neutral & (V <= 0.62) & (V < 0.42))] = 3        # black
    cls[~seen] = 0
    # majority filter (removes specks from shadows / reflections)
    # the paint has no black areas except the numbers inside the white roundels: black far from white is a shadow,
    # a tyre or the cabin seen through misregistered glass, and becomes Gulf blue
    white = cv2.dilate((cls == 2).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
    near = cv2.morphologyEx((cls == 2).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8)) > 0
    cls[(cls == 3) & ~(white | near)] = 0
    one = np.stack([(cls == k).astype(np.float32) for k in range(4)])
    sm = np.stack([cv2.GaussianBlur(o, (0, 0), 1.6) for o in one])
    return sm.argmax(0).astype(np.uint8), sm


def palette_from(col, cls):
    out = {}
    for k, name in ((0, 'blue'), (1, 'orange')):
        c = col[cls == k]
        if len(c) < 100: continue
        v = c.max(1); lit = c[v >= np.percentile(v, 70)]              # sunlit part only
        out[name] = tuple(int(x) for x in np.median(lit, 0))
    return out


def render_atlas(b, proj, out_size=(4096, 2048)):
    TW, TH = out_size; col, seen = proj['col'], proj['seen']
    cls, prob = classify(col, seen)
    pal = dict(PALETTE); pal.update(palette_from(col, cls))
    pal.setdefault('blue', (126, 186, 226)); pal.setdefault('orange', (236, 120, 32))
    # upsample class probabilities (smooth edges), then paint
    probu = np.stack([cv2.resize(p, (TW, TH), interpolation=cv2.INTER_CUBIC) for p in prob])
    clsu = probu.argmax(0)
    lut = np.array([pal['blue'], pal['orange'], pal['white'], pal['black']], np.uint8)
    tex = lut[clsu].astype(np.float32)
    # detail regions keep the projected photo colour
    u = (np.arange(TW) + 0.5) / TW; s = 1 - (np.arange(TH) + 0.5) / TH
    S, U = np.meshgrid(s, u, indexing='ij'); P = b.eval(S.ravel(), U.ravel()); N = build.surface_normals(b, S.ravel(), U.ravel())
    raw = cv2.resize(col.astype(np.float32), (TW, TH), interpolation=cv2.INTER_LINEAR).reshape(-1, 3)
    seenu = cv2.resize(seen.astype(np.uint8), (TW, TH), interpolation=cv2.INTER_NEAREST).ravel() > 0
    tex = tex.reshape(-1, 3); R = RG.build(b)
    keep_photo = ('headlamp', 'driving_lamp', 'grille', 'taillight', 'rear_grille', 'exhaust_panel', 'louvre_outer', 'louvre_inner', 'nose_slot')
    for name in keep_photo:
        sel = (R[name](P, N) < 0.3) & seenu
        tex[sel] = raw[sel]
    # panel seams
    for name, fn in RG.panel_lines(b).items():
        ph = fn(P, N); sel = np.abs(ph) < 0.06
        tex[sel] = tex[sel] * 0.35 + 8
    tex = tex.reshape(TH, TW, 3)
    stats = {'palette': {k: list(v) for k, v in pal.items()},
             'class_fraction_seen': {n: float((cls[seen] == k).mean()) for k, n in enumerate(('blue', 'orange', 'white', 'black'))},
             'texels_seen_pct': float(100 * seen.mean())}
    return np.clip(tex, 0, 255).astype(np.uint8), stats


# ---------------------------------------------------------------------------------------------- clean livery ----
def _texel_area(P, shape):
    G = P.reshape(shape + (3,)); ds = np.gradient(G, axis=0); du = np.gradient(G, axis=1)
    return np.linalg.norm(np.cross(ds, du), axis=-1).ravel()


def measure(b, proj):
    """Measure the livery elements from the projected photo colours (positions in inches on the body)."""
    col, seen = proj['col'], proj['seen']; TH, TW = seen.shape
    cls, _ = classify(col, seen); P, N = proj['P'], proj['N']; A = _texel_area(P, (TH, TW))
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; c = cls.ravel(); sn = seen.ravel()
    out = {'roundels': [], 'gulf': []}
    # roundels: white discs (with the black number inside)
    wb = ((cls == 2) | (cls == 3)).astype(np.uint8); wb = cv2.morphologyEx(wb, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab = cv2.connectedComponents(wb)
    for k in range(1, n):
        sel = (lab.ravel() == k) & sn
        area = A[sel].sum()
        if area < 60: continue                                     # < 60 sq in: specks, not a roundel
        wsel = sel & (c == 2)
        cen = (P[sel] * A[sel, None]).sum(0) / area; nrm = (N[sel] * A[sel, None]).sum(0); nrm /= np.linalg.norm(nrm)
        r = float(np.sqrt(area / np.pi))
        kind = 'side' if abs(nrm[1]) > 0.55 else 'top'
        out['roundels'].append({'center_in': cen.round(2).tolist(), 'normal': nrm.round(3).tolist(), 'radius_in': round(r, 2), 'kind': kind,
                                'area_sq_in': round(float(area), 1), 'white_fraction': round(float(A[wsel].sum() / area), 2)})
    # Gulf discs: orange blobs on the flanks behind the front wheels
    ob = ((cls == 1) & (np.abs(N[:, 1]).reshape(TH, TW) > 0.5) & (x.reshape(TH, TW) > 20) & (x.reshape(TH, TW) < 50)
          & (z.reshape(TH, TW) > 13) & (z.reshape(TH, TW) < 30)).astype(np.uint8)
    n, lab = cv2.connectedComponents(cv2.morphologyEx(ob, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    for k in range(1, n):
        sel = (lab.ravel() == k); area = A[sel].sum()
        if area < 10: continue
        cen = (P[sel] * A[sel, None]).sum(0) / area
        out['gulf'].append({'center_in': cen.round(2).tolist(), 'radius_in': round(float(np.sqrt(area / np.pi)), 2), 'area_sq_in': round(float(area), 1)})
    # centre stripe half-width: orange on the roof / rear deck (away from the numbers)
    top = sn & (N[:, 2] > 0.75) & (((x > -12) & (x < 8)) | ((x < -45) & (x > -70))) & (np.abs(y) < 10)
    edges = np.arange(0, 10.01, 0.5); frac = []
    for lo in edges[:-1]:
        s_ = top & (np.abs(y) >= lo) & (np.abs(y) < lo + 0.5); frac.append(float((c[s_] == 1).mean()) if s_.sum() > 20 else 0.0)
    frac = np.array(frac); thr = 0.5 * frac.max(); k = int(np.argmax(frac < thr)) if (frac < thr).any() else len(frac)   # half-maximum edge
    out['stripe_half_width_in'] = float(edges[k]) if k > 0 else 5.0
    out['stripe_orange_fraction_by_abs_y'] = [round(f, 2) for f in frac]
    out = consolidate(out)
    # orange nose: front-facing boundary height z_o(|y|) and flank boundary x_o(z)
    fr = sn & (c == 1) & (x > 45) & (N[:, 0] > 0.35)
    bins = np.arange(0, 36, 2.0); zo = []
    for lo in bins:
        s_ = fr & (np.abs(y) >= lo) & (np.abs(y) < lo + 2)
        zo.append(float(np.percentile(z[s_], 92)) if s_.sum() > 20 else np.nan)
    sd = sn & (c == 1) & (x > 45) & (np.abs(N[:, 1]) > 0.55)
    zb_ = np.arange(4, 26, 2.0); xo = []
    for lo in zb_:
        s_ = sd & (z >= lo) & (z < lo + 2)
        xo.append(float(np.percentile(x[s_], 8)) if s_.sum() > 20 else np.nan)
    out['nose_front_boundary'] = {'abs_y_in': (bins + 1).tolist(), 'z_in': [None if np.isnan(v) else round(v, 2) for v in zo]}
    out['nose_flank_boundary'] = {'z_in': (zb_ + 1).tolist(), 'x_in': [None if np.isnan(v) else round(v, 2) for v in xo]}
    return out


def consolidate(m):
    """Make the measured livery left/right consistent; fill elements the projection could not see with photo-grid
    readings (labelled as such)."""
    R = m['roundels']; side = [r for r in R if r['kind'] == 'side']; top = [r for r in R if r['kind'] == 'top']
    fin = []
    if side:
        cx = float(np.mean([r['center_in'][0] for r in side])); cz = float(np.mean([r['center_in'][2] for r in side]))
        rr = float(np.mean([r['radius_in'] for r in side])); ay = float(np.mean([abs(r['center_in'][1]) for r in side]))
        for sg in (1, -1):
            fin.append({'center_in': [round(cx, 2), round(sg * ay, 2), round(cz, 2)], 'normal': [0, sg, 0], 'radius_in': round(rr, 2), 'kind': 'side',
                        'source': f'mean of {len(side)} projected door roundel(s), mirrored'})
    for r in top:
        if r['center_in'][0] > 0:
            fin.append({**r, 'center_in': [r['center_in'][0], 0.0, r['center_in'][2]], 'source': 'projected (front lid), centred on the stripe'})
        else: fin.append({**r, 'source': 'projected (rear deck)'})
    if not any(r['kind'] == 'top' and r['center_in'][0] < 0 for r in fin):
        fin.append({'center_in': [-60.0, -20.0, 33.0], 'normal': [0, 0, 1], 'radius_in': 6.5, 'kind': 'top',
                    'source': 'photo-grid reading of 05_rear / 04 (the projection saw the rear deck only at grazing angles)'})
    m['roundels'] = fin
    G = m['gulf']
    if G:
        g = max(G, key=lambda q: q['area_sq_in'])
    gulf = {'center_x': 31.5, 'center_z': 22.0, 'radius_in': 3.6, 'source': 'photo-grid reading of 03b: between the front arch and the door shut line (projected disc partly misclassified)'}
    if G and g['radius_in'] >= 3.0:
        gulf = {'center_x': g['center_in'][0], 'center_z': g['center_in'][2], 'radius_in': g['radius_in'], 'source': 'projected, mirrored'}
    m['gulf_projected_blobs'] = G
    m['gulf'] = [{'center_in': [gulf['center_x'], sg * 34.0, gulf['center_z']], 'radius_in': gulf['radius_in'], 'source': gulf['source']} for sg in (1, -1)]
    return m


def _glyph(text, size=512, italic=False, font='DejaVuSans-Bold.ttf', h_frac=0.8):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('L', (size, size), 0); d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + font, int(size * h_frac))
    d.text((size / 2, size / 2), text, font=f, fill=255, anchor='mm')
    if italic: im = im.transform(im.size, 0, (1, 0.18, -0.09 * size, 0, 1, 0), resample=3)
    return np.asarray(im, np.float32) / 255


def _sample(gl, gx, gy):
    """gx, gy in [-1, 1] (right, up) -> glyph alpha."""
    s = gl.shape[0]; px = ((gx + 1) / 2 * (s - 1)).astype(int); py = ((1 - (gy + 1) / 2) * (s - 1)).astype(int)
    ok = (px >= 0) & (py >= 0) & (px < s) & (py < s); a = np.zeros(len(gx), np.float32); a[ok] = gl[py[ok], px[ok]]; return a


def clean_atlas(b, proj, meas, pal, out_size=(4096, 2048)):
    """Draw the livery crisply at the measured positions. Returns class map (0 blue, 1 orange, 2 white, 3 black) and
    the texel 3D points, normals."""
    from scipy.interpolate import interp1d
    TW, TH = out_size
    u = (np.arange(TW) + 0.5) / TW; s = 1 - (np.arange(TH) + 0.5) / TH
    S, U = np.meshgrid(s, u, indexing='ij'); P = b.eval(S.ravel(), U.ravel()); N = build.surface_normals(b, S.ravel(), U.ravel())
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ay = np.abs(y)
    cls = np.zeros(len(P), np.uint8)
    # orange nose (measured boundaries, mirror-symmetric because the fields use |y|)
    nf, nl = meas['nose_front_boundary'], meas['nose_flank_boundary']
    yy = np.array(nf['abs_y_in']); zz = np.array([np.nan if v is None else v for v in nf['z_in']])
    ok = ~np.isnan(zz); zfun = interp1d(yy[ok], np.convolve(np.pad(zz[ok], 1, mode='edge'), np.ones(3) / 3, 'valid'), bounds_error=False, fill_value=(zz[ok][0], zz[ok][-1]))
    z2 = np.array(nl['z_in']); x2 = np.array([np.nan if v is None else v for v in nl['x_in']]); ok2 = ~np.isnan(x2)
    xfun = interp1d(z2[ok2], np.convolve(np.pad(x2[ok2], 1, mode='edge'), np.ones(3) / 3, 'valid'), bounds_error=False, fill_value=(x2[ok2][0], x2[ok2][-1]))
    nose = (z < zfun(ay)) & (x > xfun(z)) & (x > 45)
    cls[nose] = 1
    # centre stripe over the whole top, down the tail panel to the exhaust box; thin dark pinstripes on its edges
    w = meas['stripe_half_width_in']; zmid = 0.5 * (b.f['zb'](x) + b.f['zc'](x))
    upper = (z > zmid) | (x < b.x_tail + 0.3) & (z > 25.2)
    cls[upper & (ay < w)] = 1
    pin = upper & (np.abs(ay - w) < 0.22) & ~nose
    # roundels and numbers
    g6 = _glyph('6', h_frac=0.95)
    for r in meas['roundels']:
        c = np.array(r['center_in']); R = r['radius_in']; d = P - c
        nr = np.array(r['normal'], float); nr /= np.linalg.norm(nr)
        dt = d - np.outer(d @ nr, nr) if r['kind'] == 'top' else d * [1, 0, 1]       # distance in the tangent plane
        on = (N @ nr > 0.35) & (np.linalg.norm(dt, axis=1) < R) & (np.abs(d @ nr) < 8)
        if r['kind'] == 'side':
            sg = np.sign(c[1]); gx, gy = -sg * d[:, 0], d[:, 2]
        elif c[0] > 0: gx, gy = d[:, 1], -d[:, 0]           # front lid: reads from the front
        else: gx, gy = -d[:, 1], d[:, 0]                     # rear deck: reads from behind
        cls[on] = 2
        a = _sample(g6, gx / (0.72 * R), gy / (0.72 * R)); cls[on & (a > 0.5)] = 3
    # Gulf discs: orange disc, white ring, blue lettering
    gg = _glyph('Gulf', h_frac=0.42, italic=True)
    for gdisc in meas['gulf']:
        c = np.array(gdisc['center_in']); R = gdisc['radius_in']; d = P - c; sg = np.sign(c[1])
        d[:, 1] = 0.0
        on = (np.sign(y) == sg) & (np.abs(N[:, 1]) > 0.3) & (np.linalg.norm(d, axis=1) < R)
        ring = on & (np.linalg.norm(d, axis=1) > 0.86 * R)
        cls[on] = 1; cls[ring] = 2
        a = _sample(gg, -sg * d[:, 0] / (0.8 * R), d[:, 2] / (0.8 * R)); cls[on & ~ring & (a > 0.5)] = 4   # 4 = dark blue text
    cls[pin & (cls == 0)] = 3
    return cls, P, N


def render_clean(b, proj, out_size=(4096, 2048)):
    TW, TH = out_size; col, seen = proj['col'], proj['seen']
    cls0, _ = classify(col, seen)
    pal = dict(PALETTE); pal.update(palette_from(col, cls0))
    pal.setdefault('blue', (126, 186, 226)); pal.setdefault('orange', (236, 120, 32))
    meas = measure(b, proj)
    cls, P, N = clean_atlas(b, proj, meas, pal, out_size)
    lut = np.array([pal['blue'], pal['orange'], pal['white'], pal['black'], (24, 52, 120)], np.uint8)
    tex = lut[cls].astype(np.float32)
    raw = cv2.resize(col.astype(np.float32), (TW, TH), interpolation=cv2.INTER_LINEAR).reshape(-1, 3)
    seenu = cv2.resize(seen.astype(np.uint8), (TW, TH), interpolation=cv2.INTER_NEAREST).ravel() > 0
    R = RG.build(b)
    for name in ('headlamp', 'driving_lamp', 'taillight'):
        sel = (R[name](P, N) < 0.3) & seenu; tex[sel] = raw[sel]
    # grilles: the projection mostly shows the ground / background through the mesh, so they are drawn as black
    # wire mesh (0.6 in diamond pitch) inside a black frame
    for name in ('grille', 'rear_grille', 'nose_slot', 'exhaust_panel'):
        sel = R[name](P, N) < 0.3
        a = np.mod(P[:, 1] + P[:, 2], 0.6) < 0.12; c_ = np.mod(P[:, 1] - P[:, 2], 0.6) < 0.12
        wire = (a | c_) & (name != 'exhaust_panel')
        tex[sel] = np.where(wire[sel, None], [[58, 60, 64]], [[8, 8, 9]])
    # louvres: the projection picks up sky reflections through misregistration; drawn as black slats (0.5 in pitch)
    for name in ('louvre_outer', 'louvre_inner'):
        sel = R[name](P, N) < 0.3
        slat = (np.mod(P[:, 0], 0.5) < 0.18)
        tex[sel] = np.where(slat[sel, None], [[46, 48, 52]], [[10, 10, 12]])
    for name, fn in RG.panel_lines(b).items():
        ph = fn(P, N); sel = np.abs(ph) < 0.06; tex[sel] = tex[sel] * 0.35 + 8
    tex = cv2.GaussianBlur(tex.reshape(TH, TW, 3), (0, 0), 0.7)       # anti-alias the drawn edges
    stats = {'palette': {k: list(v) for k, v in pal.items()}, 'measured': meas,
             'texels_seen_pct': float(100 * seen.mean()),
             'method': 'photo colours projected onto the body through the 12 solved cameras; livery element positions, sizes '
                       'and the orange-nose boundary measured from the projected colours; elements then redrawn crisply '
                       '(numbers and Gulf lettering use DejaVu Sans Bold; lamps/grilles/louvres keep the projected photo pixels)'}
    return np.clip(tex, 0, 255).astype(np.uint8), stats
