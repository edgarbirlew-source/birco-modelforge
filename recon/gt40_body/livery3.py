"""G3 paint: clean materials and vector decals. No photo pixel is ever written to the texture.

The photos are used for two things only:
  1. COLOURS: Gulf blue and orange are sampled from the projected photo colours, then normalised for lighting with the
     white of the #6 roundels as a reference (white balance + exposure), so sun, shade or night photos give the same
     paint. Each colour is one solid value.
  2. DECAL LAYOUT: roundel centres / sizes, the stripe width, the Gulf disc and the orange-nose boundary are measured
     on the projected colours (livery.measure), as in G1/G2.

Everything is then drawn as vectors evaluated per texel on the 3D surface (texel -> F(s, u) -> point, normal): solid
blue, the continuous orange centre stripe (nose -> hood -> roof -> rear deck -> tail panel), the orange nose, white #6
roundels with black numbers, Gulf discs with lettering, thin pinstripes, panel seams, and procedural lamps (chrome
bezels, reflectors, red/amber tail lamps), grilles and louvres. Atlas 8192 x 4096 (~55 texels per inch around the body,
~24 along it); edges are antialiased with 2 x 2 supersampling, nothing else is blurred.
"""
import numpy as np, cv2
from . import build, regions as RG, livery as L1

ATLAS = (8192, 4096)


# --------------------------------------------------------------------------------------------- colours -----------
def sample_palette(col, seen, log=print):
    """Solid paint colours from the projected photo colours (H x W x 3), normalised for lighting.

    1. White-patch start: per-channel gain from the 99.5th percentile of the seen texels (removes exposure and most
       of the colour cast, so the colour classes can be found in a dark or tinted photo).
    2. Two refinement passes: classify blue / orange / white, then re-derive the gain from the median of the roundel
       white so that it maps to reference white (240, 240, 236).
    3. Blue and orange = median of the mid-tones of their class (no shadows, no clipped highlights), times the gain.
    Returns the palette and the evidence."""
    col = np.asarray(col, np.float32); ref_white = np.array([240.0, 240.0, 236.0])
    black = np.percentile(col[seen], 0.5, axis=0)                      # black level (lifted at night / in haze)
    col = np.clip(col - black, 0, None)
    c_seen = col[seen]
    gain = ref_white / np.maximum(np.percentile(c_seen, 99.5, axis=0), 1.0)
    meas = {}
    for _ in range(3):
        cg = np.clip(col * gain, 0, 255)
        cls, _ = L1.classify(cg, seen)
        meas = {}
        for k, name in ((0, 'blue'), (1, 'orange'), (2, 'white')):
            c = col[(cls == k) & seen]
            if len(c) < 200: continue
            v = (c * gain).max(1); lit = c[(v >= np.percentile(v, 35)) & (v <= np.percentile(v, 75))]   # mid-tones: no shadow, no clipped highlight
            meas[name] = np.median(lit, 0)
        if 'white' in meas: gain = np.clip(ref_white / np.maximum(meas['white'], 1), 0.3, 8.0)
    pal = {'white': (240, 240, 236), 'black': (20, 20, 22), 'dark_blue': (24, 52, 120)}
    for name, dflt in (('blue', (110, 180, 230)), ('orange', (240, 110, 20))):
        c = meas[name] * gain if name in meas else np.array(dflt, float)
        if c.max() > 250: c = c * 250.0 / c.max()                      # keep the hue when the gain overshoots
        pal[name] = tuple(int(round(x)) for x in np.clip(c, 0, 255))
    wt = col[(cls == 2) & seen] + black
    clipped = float((wt.max(1) >= 250).mean()) if len(wt) else 0.0
    ev = {'white_clipped_fraction': round(clipped, 3),
          'warning': 'the roundel white is over-exposed in the photos; colours may drift' if clipped > 0.2 else None,
          'black_level': [round(float(q), 1) for q in black], 'measured_raw': {k: [round(float(x), 1) for x in v] for k, v in meas.items()}, 'white_balance_gain': [round(float(g), 3) for g in gain],
          'method': 'black level removed; white-patch start, then per-channel gain from the roundel white to reference white (2 passes); '
                    'median of the mid-tones (35th-75th brightness percentile) of each class'}
    return pal, ev


def stripe_half_width(proj, cls, zones=None, frac_level=0.5):
    """Centre-stripe half-width (in) from the projected colours: orange fraction vs |y| on top-facing texels; edge where
    the fraction falls to frac_level of the way from the blue level to the stripe level.

    G3 used the hood, roof and deck together with the edge at 75 %. G4 uses the hood only, at half level: the roof
    is seen at grazing angles and the rear deck carries a roundel, and both blur the profile (orange fraction
    falls slowly there out to 8 in), while the hood is seen square-on in photos 01, 02 and 08. Cross-checks: photo
    05 (rear, square-on) gives 10.0 in total from its ratio to the tail-lamp spacing, and photo 01 about 11 in."""
    zones = zones or [(33, 44)]
    P, N, sn = proj['P'], proj['N'], proj['seen'].ravel(); c = cls.ravel()
    x, y = P[:, 0], np.abs(P[:, 1])
    zone = sn & (N[:, 2] > 0.7) & np.any([(x > lo) & (x < hi) for lo, hi in zones], axis=0)
    bins = np.arange(0, 16.01, 0.5); frac = []
    for lo in bins[:-1]:
        s_ = zone & (y >= lo) & (y < lo + 0.5); frac.append(float((c[s_] == 1).mean()) if s_.sum() > 30 else np.nan)
    f = np.array(frac); f = np.convolve(np.nan_to_num(f, nan=np.nanmean(f)), np.ones(3) / 3, 'same')
    hi = np.nanmax(f[:10]); lo_ = np.nanmedian(f[20:]); thr = lo_ + frac_level * (hi - lo_)
    k = int(np.argmax((f < thr) & (np.arange(len(f)) > np.argmax(f[:10]))))
    cen = bins[:-1] + 0.25
    w = float(cen[k - 1] + (f[k - 1] - thr) / max(f[k - 1] - f[k], 1e-6) * 0.5) if k > 0 else 5.5
    w = round(w, 2)
    return w, {'zones_x_in': zones, 'edge_level': frac_level, 'orange_fraction_by_abs_y': [round(float(q), 3) for q in f],
               'stripe_level': round(float(hi), 3), 'blue_level': round(float(lo_), 3), 'half_width_in': w}


# --------------------------------------------------------------------------------------------- drawing -----------
def _ring(d, r0, r1):
    return (d >= r0) & (d < r1)


def paint_points(b, P, N, meas, pal, R, seams):
    """RGB (float) for surface points P with normals N."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ay = np.abs(y)
    from scipy.interpolate import interp1d
    col = np.empty((len(P), 3), np.float32); col[:] = pal['blue']
    detail = np.zeros(len(P), bool); seam = np.zeros(len(P), bool)
    O, Wh, Bk = np.array(pal['orange'], np.float32), np.array(pal['white'], np.float32), np.array(pal['black'], np.float32)
    # orange nose (measured boundary)
    nf, nl = meas['nose_front_boundary'], meas['nose_flank_boundary']
    yy = np.array(nf['abs_y_in']); zz = np.array([np.nan if v is None else v for v in nf['z_in']]); ok = ~np.isnan(zz)
    fit = ok & (yy >= 12)                                     # outside the stripe; one straight edge under the lamps
    cz = np.polyfit(yy[fit], zz[fit], 1) if fit.sum() >= 3 else np.array([0.0, np.nanmedian(zz)])
    zfun = lambda q: np.polyval(cz, q)
    z2 = np.array(nl['z_in']); x2 = np.array([np.nan if v is None else v for v in nl['x_in']]); ok2 = ~np.isnan(x2)
    xb = float(np.median(x2[ok2])) if ok2.any() else 69.0      # vertical edge on the flank
    xfun = lambda q: np.full_like(q, xb)
    nose = (z < zfun(ay)) & (x > xfun(z)) & (x > 45)
    if meas.get('nose_fn') is not None:         # G7: nose outline fitted to every photo's orange (recon.g7.paint7)
        nose = meas['nose_fn'](P)
    col[nose] = O
    # one continuous centre stripe: every top surface (above mid-height) from the nose to the tail, and down the Kamm
    # tail panel to the exhaust panel
    w = meas['stripe_half_width_in']; zmid = 0.5 * (b.f['zb'](x) + b.f['zc'](x))
    ex_top = 18.6 + 5.0
    tf = getattr(b, 'tail_features', None)
    if tf and 'exhaust_panel' in tf:            # G7: exhaust panel placed from the photos; the stripe runs down to its top
        ex_top = float(tf['exhaust_panel'][1] + tf['exhaust_panel'][3])
    upper = (z > zmid) | ((x < b.x_tail + 1.5) & (z > ex_top)) | (x > b.x_nose - 4.0)
    st = upper & (ay < w); col[st] = O
    pin = upper & (np.abs(ay - w) < 0.2) & ~nose & (x < 44)
    col[pin] = Bk
    # roundels with the number 6
    g6 = L1._glyph('6', h_frac=0.95)
    for r in meas['roundels']:
        c = np.array(r['center_in']); Rr = r['radius_in']; d = P - c
        nr = np.array(r['normal'], float); nr /= np.linalg.norm(nr)
        dt = d - np.outer(d @ nr, nr) if r['kind'] == 'top' else d * [1, 0, 1]
        on = (N @ nr > 0.35) & (np.linalg.norm(dt, axis=1) < Rr) & (np.abs(d @ nr) < 8)
        if r['kind'] == 'side': sg = np.sign(c[1]); gx, gy = -sg * d[:, 0], d[:, 2]
        elif c[0] > 0: gx, gy = d[:, 1], -d[:, 0]
        else: gx, gy = -d[:, 1], d[:, 0]
        col[on] = Wh
        a = L1._sample(g6, gx / (0.72 * Rr), gy / (0.72 * Rr)); col[on & (a > 0.5)] = Bk
    # Gulf discs: orange disc, white ring, dark-blue lettering
    gg = L1._glyph('Gulf', h_frac=0.42, italic=True)
    for gd in meas['gulf']:
        c = np.array(gd['center_in']); Rr = gd['radius_in']; d = P - c; sg = np.sign(c[1]); d[:, 1] = 0.0
        dd = np.linalg.norm(d, axis=1); on = (np.sign(y) == sg) & (np.abs(N[:, 1]) > 0.3) & (dd < Rr)
        col[on] = O; col[on & (dd > 0.86 * Rr)] = Wh
        a = L1._sample(gg, -sg * d[:, 0] / (0.8 * Rr), d[:, 2] / (0.8 * Rr)); col[on & (dd <= 0.86 * Rr) & (a > 0.5)] = pal['dark_blue']
    # lamps: chrome bezel, reflector rings, lens (drawn, not photographed)
    def lamp(name, cy, cz, ry, rz, inner, outer=(225, 226, 230)):
        sel = R[name](P, N) < 0.0
        if not sel.any(): return
        q = np.hypot((ay[sel] - cy) / ry, (z[sel] - cz) / rz)
        cc = np.empty((sel.sum(), 3), np.float32); cc[:] = inner
        cc[:] = np.array(inner, np.float32) * (0.72 + 0.28 * np.clip(q, 0, 1))[:, None]    # reflector, darker at the centre
        cc[(q > 0.86) & (q <= 1.0)] = outer                                    # thin chrome bezel
        cc[(q > 0.80) & (q <= 0.86)] = (40, 42, 46)                            # bezel shadow line
        cc[q < 0.14] = (236, 234, 224)                                         # bulb
        cc[q > 1.0] = col[sel][q > 1.0]                                        # outside the lens: body paint
        col[sel] = cc; detail[sel] = q <= 1.0
    g2 = getattr(b, 'kind', 'G1') == 'G2'
    lamp('headlamp', 25.0, 23.4, 6.2, 4.4, (150, 156, 166))
    lamp('driving_lamp', 27.0, 12.2, 2.6, 2.6, (160, 164, 172))
    tl = (24.6, 22.4, 2.9, 2.9) if g2 else (26.0, 23.0, 2.9, 2.9)
    sel = R['taillight'](P, N) < 0.0
    if sel.any():
        q = np.hypot((ay[sel] - tl[0]) / tl[2], (z[sel] - tl[1]) / tl[3]); cc = np.empty((sel.sum(), 3), np.float32)
        cc[:] = (205, 52, 26); cc[q < 0.55] = (226, 120, 30); cc[q > 0.85] = (210, 212, 216); col[sel] = cc; detail[sel] = True
    # grilles: black wire mesh in a black frame; louvres: black slats
    for name in ('grille', 'rear_grille', 'nose_slot', 'exhaust_panel'):
        sel = R[name](P, N) < 0.3
        a = np.mod(P[sel, 1] + P[sel, 2], 0.6) < 0.12; c_ = np.mod(P[sel, 1] - P[sel, 2], 0.6) < 0.12
        wire = (a | c_) & (name != 'exhaust_panel'); col[sel] = np.where(wire[:, None], [[58, 60, 64]], [[10, 10, 11]]); detail[sel] = True
    for name in ('louvre_outer', 'louvre_inner'):
        sel = R[name](P, N) < 0.3; slat = np.mod(P[sel, 0], 0.5) < 0.18
        col[sel] = np.where(slat[:, None], [[46, 48, 52]], [[12, 12, 14]]); detail[sel] = True
    for name, fn in seams.items():
        sel = np.abs(fn(P, N)) < 0.06; col[sel] = col[sel] * 0.6 + 4; seam |= sel     # panel shut line (0.12 in)
    return col, detail, seam


def render(b, meas, pal, out_size=ATLAS, rows_per_chunk=128, ss=2, log=print):
    """Draw the atlas. Texel (row r, col c) -> s = 1 - (r + .5) / H, u = (c + .5) / W; ss x ss supersampling."""
    TW, TH = out_size; R = RG.build(b); seams = RG.panel_lines(b)
    tex = np.zeros((TH, TW, 3), np.uint8); mask = np.zeros((TH, TW), np.uint8)    # bit 1: lamp/grille/louvre, bit 2: seam
    for r0 in range(0, TH, rows_per_chunk):
        r1 = min(TH, r0 + rows_per_chunk); acc = np.zeros((r1 - r0, TW, 3), np.float32); mk = np.zeros((r1 - r0, TW), np.uint8)
        for i in range(ss):
            for j in range(ss):
                s = 1 - (np.arange(r0, r1) + (i + 0.5) / ss) / TH; u = (np.arange(TW) + (j + 0.5) / ss) / TW
                S, U = np.meshgrid(s, u, indexing='ij')
                P = b.eval(S.ravel(), U.ravel()); N = build.surface_normals(b, S.ravel(), U.ravel())
                c_, d_, s_ = paint_points(b, P, N, meas, pal, R, seams)
                acc += c_.reshape(r1 - r0, TW, 3); mk |= (d_.astype(np.uint8) | (s_.astype(np.uint8) << 1)).reshape(r1 - r0, TW)
        tex[r0:r1] = np.clip(acc / (ss * ss) + 0.5, 0, 255).astype(np.uint8); mask[r0:r1] = mk
        if r0 % (rows_per_chunk * 8) == 0: log(f'  atlas rows {r0}/{TH}')
    return tex, mask


# --------------------------------------------------------------------------------------------- checks ------------
def evenness(tex, pal, mask=None):
    """Baked-lighting check: every texel must be one of the palette / material colours or an antialiased edge between
    two of them. Reports, per paint colour, the spread of the texels that are away from any edge."""
    t = tex.reshape(-1, 3).astype(np.int16); out = {}
    edge = cv2.morphologyEx(cv2.Canny(cv2.cvtColor(tex, cv2.COLOR_RGB2GRAY), 1, 2), cv2.MORPH_DILATE, np.ones((5, 5), np.uint8)).ravel() > 0
    if mask is not None: edge |= cv2.dilate((mask > 0).astype(np.uint8), np.ones((5, 5), np.uint8)).ravel() > 0   # lamps, grilles, seams are not paint
    for name in ('blue', 'orange', 'white'):
        ref = np.array(pal[name], np.int16); near = (np.abs(t - ref).max(1) <= 40) & ~edge
        dev = np.abs(t[near] - ref).max(1)
        out[name] = {'texels': int(near.sum()), 'max_dev_rgb': int(dev.max()) if len(dev) else None,
                     'pct_exact': round(float(100 * (dev == 0).mean()), 3) if len(dev) else None}
    return out


def stripe_continuity(b, tex, pal, mask, meas, n=6000, layout=None):
    """Walk the top centre line (u = 0.5) from the nose to the tail and read the atlas. Every painted sample must be
    stripe orange, a roundel laid on the stripe, or a panel shut line (0.12 in hairline, 60 % shade of the stripe);
    glass and grilles are listed separately. A break = any other colour."""
    TW, TH = tex.shape[1], tex.shape[0]; R = RG.build(b)
    s = np.linspace(0.999, 0.001, n); u = np.full(n, 0.5)
    P = b.eval(s, u); N = build.surface_normals(b, s, u)
    glass = np.zeros(n, bool)
    for k in ('windshield', 'side_glass', 'rear_glass'): glass |= R[k](P, N) < 0
    if layout is not None:
        px = layout.pixel(s, u, P); rows = np.clip(px[:, 1].astype(int), 0, TH - 1); cols = np.clip(px[:, 0].astype(int), 0, TW - 1)
    else:
        rows = np.clip(((1 - s) * TH).astype(int), 0, TH - 1); cols = np.clip((u * TW).astype(int), 0, TW - 1)
    c = tex[rows, cols].astype(int); mk = mask[rows, cols]; O = np.array(pal['orange'])
    is_o = np.abs(c - O).max(1) <= 12
    dec = np.zeros(n, bool)
    for r in meas['roundels']:      # same tangent-plane distance the painter uses (livery.paint_classes), + 0.3 in
        d = P - np.array(r['center_in']); nr = np.array(r['normal'], float); nr /= np.linalg.norm(nr)
        dt = d - np.outer(d @ nr, nr) if r.get('kind') == 'top' else d * [1, 0, 1]
        dec |= (np.linalg.norm(dt, axis=1) < r['radius_in'] + 0.3) & (np.abs(d @ nr) < 8)
    shut = (mk & 2) > 0
    detail = (mk & 1) > 0
    near = np.convolve((detail | glass).astype(float), np.ones(7), 'same') > 0   # within 3 samples (~0.1 in) of glass, seals, lamps
    painted = ~glass & ~detail & ~near
    bad = painted & ~(is_o | dec | shut)
    runs = []
    if bad.any():
        idx = np.nonzero(bad)[0]; br = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
        runs = [{'x_from_in': round(float(P[r[0], 0]), 1), 'x_to_in': round(float(P[r[-1], 0]), 1), 'rgb': c[r[0]].tolist()} for r in br]
    sx = P[shut & painted, 0]
    shut_x = sorted({round(float(q), 1) for q in sx})
    gx = P[glass, 0]
    return {'samples': n, 'painted_samples': int(painted.sum()), 'stripe_orange_samples': int((painted & is_o).sum()),
            'non_stripe_painted_samples': int(bad.sum()), 'breaks': runs,
            'roundel_on_stripe_samples': int((painted & dec & ~is_o).sum()), 'shut_line_crossings_x_in': shut_x,
            'glass_span_x_in': [round(float(gx.max()), 1), round(float(gx.min()), 1)] if glass.any() else None,
            'grille_or_lamp_samples': int((detail & ~glass).sum())}
