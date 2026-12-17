"""charkit painters for grown-up people (first: Mustache Man, the chef master profile). Every value comes from the part's own rings or the spec's
'paint' block, so nothing here is tied to one character's heights. Registered into paint.PAINTERS at import."""
import os, numpy as np, cv2
from paint import sm, sstep, mix, band, disc, nz, shade, p_skin
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

def cfg(X, key, default=None): return X.spec.get('paint_cfg', {}).get(key, default)

# ------------------------------------------------------------------ face: the sheet's own front art as a high-pass decal (eyes, brows, mouth)
def load_front_face(spec):
    f = spec['face']; im = cv2.imread(os.path.join(ROOT, f['image']), -1); a = im[..., 3] > 128; ys, xs = np.where(a); top, sole = ys.min(), ys.max()
    sc = (sole - top) / spec['height_cm']; img = im[..., :3][:, :, ::-1].astype(np.float32); al = im[..., 3:4].astype(np.float32) / 255; img = img * al + 230 * (1 - al)
    row = int(sole - 0.30 * (sole - top)); cols = np.where(a[row])[0]; cx = (cols.min() + cols.max()) / 2 + f.get('dx_cm', 0.0) * sc
    H, W = img.shape[:2]; m = np.zeros((H, W), np.float32); y0, y1 = int(sole - f['y_max'] * sc), int(sole - f['y_min'] * sc); xh = f['x_half'] * sc; m[y0:y1, int(cx - xh):int(cx + xh)] = 1
    for (bx0, bx1, by0, by1, rad) in f.get('thicken', []):     # bolder brows: dark strokes grown by rad cm inside the box
        u0, u1 = int(cx + bx0 * sc), int(cx + bx1 * sc); v0, v1 = int(sole - by1 * sc), int(sole - by0 * sc); k = max(int(round(rad * sc)), 1) * 2 + 1
        sub = img[v0:v1, u0:u1]; er = cv2.erode(sub, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))); lum = sub.mean(axis=2, keepdims=True)
        dk = (er.mean(axis=2, keepdims=True) < 90).astype(np.float32); img[v0:v1, u0:u1] = sub * (1 - dk) + er * dk
    num = cv2.GaussianBlur(img * m[..., None], (0, 0), 3.2 * sc); den = cv2.GaussianBlur(m, (0, 0), 3.2 * sc)[..., None]; low = num / np.maximum(den, 1e-3); detail = (img - low) * m[..., None]
    for (bx0, bx1, by0, by1) in f.get('drop_boxes', []):      # parts that are their own 3D pieces (mustache, nose) are cut out of the decal
        u0, u1 = int(cx + bx0 * sc), int(cx + bx1 * sc); v0, v1 = int(sole - by1 * sc), int(sole - by0 * sc); k = np.zeros((H, W), np.float32); k[v0:v1, u0:u1] = 1
        k = cv2.GaussianBlur(k, (0, 0), 0.4 * sc); detail *= (1 - k)[..., None]
    sk = f['skin_box']; ch = img[int(sole - sk[3] * sc):int(sole - sk[2] * sc), int(cx + sk[0] * sc):int(cx + sk[1] * sc)].reshape(-1, 3); skin = np.median(ch, axis=0)
    return (img, sc, cx, sole, detail), skin

def p_face(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; F = X.face; f = X.spec['face']; y = T['y']
    base = mix(pal['skin'], pal['skin_shade'], 0.30 * (1 - sstep(-0.2, 0.9, N[..., 1])) + 0.10 * nz(P, 0.3)); base = shade(base, T, 0.08)
    for sx in (-1, 1):
        bl = f['blush']; d = np.hypot((P[..., 0] - sx * bl[0]) / bl[2], (y - bl[1]) / bl[3]); base = mix(base, pal['blush'], 0.30 * sstep(1.0, 0.1, d) * sstep(0.2, 0.6, N[..., 2]))
    img, sc, cx, sole, detail = F
    u = (cx + P[..., 0] * sc).astype(np.float32); v = (sole - y * sc).astype(np.float32)
    d = cv2.remap(detail, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    w = sstep(0.45, 0.75, N[..., 2]) * sstep(f['y_min'], f['y_min'] + 1.5, y) * (1 - sstep(f['y_max'] - f.get('top_fade', 1.5), f['y_max'], y)) * (1 - sstep(f['x_half'] - 2.0, f['x_half'], np.abs(P[..., 0])))
    col = base + d * w[..., None]
    # dark features (brows, lashes, pupils) take the art's own colour: a high-pass alone lightens wide dark shapes
    a = cv2.remap(img, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT); lum = a.mean(axis=2) / max(float(X.pal['skin'].mean()), 1.0)
    dark = sstep(0.62, 0.40, lum) * w; col = mix(col, a, dark)
    return np.clip(col, 0, 255)

def p_ear_any(T, X, part):
    pal = X.pal; P = T['P']; rc = T['rc']; ys = [r['y'] for r in part.parent.d['rings']] if hasattr(part, 'parent') else [0, 1]
    yc = (min(ys) + max(ys)) / 2; hy = (max(ys) - min(ys)) / 2; rel = np.stack([(T['y'] - yc) / hy, (P[..., 2] - rc[..., 1]) / max(np.abs(P[..., 2] - rc[..., 1]).max(), 1e-3)], 2)
    r = np.hypot(rel[..., 0], rel[..., 1]); outw = (np.abs(T['N'][..., 0]) > 0.35).astype(np.float32); col = p_skin(T, X, part)
    col = mix(col, pal['skin_shade'] * 0.92, 0.55 * sstep(0.95, 0.55, r) * outw); col = mix(col, pal['skin_shade'] * 0.72, 0.4 * sstep(0.4, 0.12, r) * outw)
    return mix(col, pal['blush'], 0.18 * outw)

def p_nose(T, X, part):
    pal = X.pal; N = T['N']; col = mix(pal['skin'], pal['nose'], 0.9); col = mix(col, pal['skin_shade'] * 0.9, 0.35 * (1 - sstep(-0.5, 0.3, N[..., 1])))
    L = np.array([0.3, 0.7, 0.65]); L /= np.linalg.norm(L); hl = sstep(0.82, 0.97, (N * L).sum(axis=2)); col = mix(col, pal['nose'] * 0.8 + 50, 0.25 * hl)
    return shade(col, T, 0.12)

# ------------------------------------------------------------------ hair: tight round curls (3D cellular noise, so no seams anywhere)
def p_curls(T, X, part):
    """tight ringlets: each cell of a 3D cellular noise is one curl seen end-on, a small glossy coil (lit ring, dark core) over soft creases"""
    from loft import cells3
    pal = X.pal; P = T['P']; N = T['N']; sz = cfg(X, 'curl_cm', 3.0); f1, f2, v = cells3(P, sz, 3.0); edge = f2 - f1
    vt = v - (v * N).sum(axis=2, keepdims=True) * N; r = np.linalg.norm(vt, axis=2) / sz
    side = np.cross(N, [0, 1, 0]); side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-6); ang = np.arctan2((vt * side).sum(axis=2), vt[..., 1] + 1e-9)
    n = vt / sz * 1.3 + N; n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); L = np.array([0.3, 0.85, 0.45]); L /= np.linalg.norm(L); lit = (n * L).sum(axis=2)
    col = mix(pal['hair_lo'], pal['hair'], 0.35 + 0.5 * sstep(-0.2, 0.7, lit))
    coil = np.exp(-((r - 0.30) / 0.075) ** 2) * (0.45 + 0.55 * np.clip(np.cos(ang - 0.6 + 2.2 * r), 0, 1))        # the lit turn of the coil, a C that winds in
    col = mix(col, pal['hair_hi'], 0.62 * coil * sstep(-0.3, 0.5, lit))
    col = mix(col, pal['hair_lo'] * 0.85, 0.45 * sstep(0.14, 0.04, r))                                                # dark core of the ringlet
    col = mix(col, pal['hair_lo'] * 0.9, 0.22 * sstep(0.12, 0.02, edge))                                              # soft crease between curls
    return mix(col, pal['hair_lo'], 0.3 * (1 - sstep(0.0, 0.15, T['ss'])))

def p_mustache(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; tt = T['tt']
    strands = 0.5 + 0.5 * np.sin((P[..., 1] * 3.1 + 0.6 * np.sin(P[..., 0] * 0.9)) * 2 * np.pi / 1.0 + 2.0 * nz(P, 1.1))
    col = mix(pal['hair_lo'], pal['hair'], 0.35 + 0.45 * strands)
    L = np.array([0.3, 0.75, 0.6]); L /= np.linalg.norm(L); col = mix(col, pal['hair_hi'], 0.5 * sstep(0.55, 0.95, (N * L).sum(axis=2)) * strands)
    return mix(col, pal['hair_lo'] * 0.8, 0.4 * sstep(-0.1, -0.7, N[..., 1]))

# ------------------------------------------------------------------ hands and feet
def p_hand_any(T, X, part):
    pal = X.pal; P = T['P']; y = T['y']; aa = T['aa']; col = p_skin(T, X, part); h = cfg(X, 'hand')
    if part.name.startswith('thumb'): return mix(col, pal['skin_shade'], 0.25 * sstep(0.5, 1.0, -T['N'][..., 1]))
    zr = P[..., 2] - T['rc'][..., 1]; side = (np.abs(T['N'][..., 0]) > 0.25).astype(np.float32); g = np.zeros_like(y)
    for off in h['grooves']: g = np.maximum(g, band(zr - off, 0.3, aa) * sstep(h['groove_top'], h['groove_top'] - 1.5, y) * sstep(h['tip'] + 0.6, h['tip'] + 2.0, y))
    col = mix(col, pal['outline'] * 0.85, 0.45 * g * side)
    for off in h['nails']: col = mix(col, pal['skin'] * 1.06 + 10, 0.35 * disc(np.hypot((zr - off) / 0.8, (y - h['tip'] - 1.4) / 1.2), 1.0, 0.1) * side)
    return col

def p_finger(T, X, part):
    """a sculpted finger: skin, a soft knuckle crease, a nail on the back near the tip"""
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; col = p_skin(T, X, part); ys = [r['y'] for r in part.parent.d['rings']]; tip = min(ys)
    out = np.sign(P[..., 0] - T['rc'][..., 0]) * (1 if part.name.startswith('finger_l') else -1)
    back = sstep(0.1, 0.5, N[..., 0] * (1 if part.name.startswith('finger_l') else -1))
    col = mix(col, pal['skin'] * 1.07 + 12, 0.5 * disc(np.hypot((y - tip - 1.0) / 0.8, (P[..., 2] - T['rc'][..., 1]) / 0.75), 1.0, 0.15) * back)
    col = mix(col, pal['skin_shade'] * 0.9, 0.3 * np.exp(-((y - (tip + 3.4)) / 0.25) ** 2) * back)
    return mix(col, pal['skin_shade'], 0.2 * sstep(0.3, 0.9, -N[..., 1]))

def p_toe(T, X, part):
    pal = X.pal; N = T['N']; y = T['y']; col = p_skin(T, X, part); ys = [r['y'] for r in part.parent.d['rings']]; top = max(ys)
    col = mix(col, pal['skin'] * 1.07 + 12, 0.45 * sstep(top * 0.45, top * 0.7, y) * sstep(0.35, 0.8, N[..., 1] * 0.5 + 0.5) * sstep(0.2, 0.6, np.hypot(N[..., 0], N[..., 2])))
    return mix(col, pal['skin_shade'] * 0.85, 0.5 * (1 - sstep(0.3, 1.0, y)))

def p_foot(T, X, part):
    pal = X.pal; P = T['P']; y = T['y']; aa = T['aa']; col = p_skin(T, X, part); ft = cfg(X, 'foot')
    rot = T['rot']; dx = P[..., 0] - T['rc'][..., 0]; dz = P[..., 2] - T['rc'][..., 1]; c, s = np.cos(rot), np.sin(rot); lz = dz * c + dx * s; lx = dx * c - dz * s
    sg = 1.0 if part.name.endswith('_l') else -1.0; lx = lx * sg
    toe = sstep(ft['toe_start'] - 0.5, ft['toe_start'] + 0.5, lz) * (y < ft['toe_top'])
    for k, off in enumerate(ft['toes']): col = mix(col, pal['outline'] * 0.9, 0.5 * band(lx - off, 0.3, aa) * toe * sstep(ft['toe_start'] + 0.3, ft['toe_start'] + 1.5, lz))
    for k, off in enumerate(ft['nails']): col = mix(col, pal['skin'] * 1.06 + 10, 0.4 * disc(np.hypot((lx - off[0]) / off[1], (lz - ft['nail_z'] + 0.2 * k * 0) / 0.9), 1.0, 0.12) * (T['N'][..., 1] > 0.2) * (y > 0.8))
    col = mix(col, pal['skin_shade'] * 0.85, 0.5 * (1 - sstep(0.3, 1.2, y)))     # sole
    return col

# ------------------------------------------------------------------ clothes
def p_tank(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; aa = T['aa']; y = T['y']
    arc = np.arctan2(P[..., 2] - T['rc'][..., 1], P[..., 0] - T['rc'][..., 0]) * np.maximum(np.hypot(P[..., 0] - T['rc'][..., 0], P[..., 2] - T['rc'][..., 1]), 1.0)
    rib = 0.5 + 0.5 * np.sin(arc * 2 * np.pi / cfg(X, 'rib_cm', 0.8))
    col = mix(pal['cream'], pal['cream_dk'], 0.22 * (1 - sstep(-0.3, 0.9, N[..., 1])) + 0.12 * nz(P, 0.6, 3) + 0.10 * rib)
    rim = sstep(0.06, 0.0, T['ss']) + sstep(0.94, 1.0, T['ss']); col = mix(col, pal['cream_dk'], 0.45 * np.clip(rim, 0, 1))   # bound edges at hem and neckline
    return shade(col, T, 0.10)

def p_strap(T, X, part):
    pal = X.pal; col = mix(pal['cream'], pal['cream_dk'], 0.2 + 0.15 * nz(T['P'], 0.8, 4)); return shade(col, T, 0.10)

def p_boxers(T, X, part, pelvis=False):
    pal = X.pal; P = T['P']; N = T['N']; aa = T['aa']; y = T['y']; b = cfg(X, 'shorts')
    knit = 0.5 + 0.5 * np.sin((P[..., 0] * 1.1 + P[..., 2] * 1.1 + y * 0.4) * 2 * np.pi / 0.5)
    col = mix(pal['olive'], pal['olive_dk'], 0.30 * (1 - sstep(-0.3, 0.8, N[..., 1])) + 0.15 * nz(P, 0.7, 7) + 0.05 * knit)
    if pelvis:
        wb = sstep(b['waist'] - 3.2, b['waist'] - 2.6, y); col = mix(col, pal['olive_hi'], 0.35 * wb); col = mix(col, pal['olive_dk'] * 0.7, 0.7 * band(y - (b['waist'] - 2.9), 0.25, aa))
        col = mix(col, pal['olive_dk'] * 0.75, 0.45 * band(P[..., 0], 0.25, aa) * (y < b['waist'] - 3.2) * (y > b['fly_bottom']) * (N[..., 2] > 0.4))   # front seam
        col = mix(col, pal['olive_dk'] * 0.75, 0.45 * band(P[..., 0], 0.25, aa) * (y < b['waist'] - 3.2) * (N[..., 2] < -0.4))                        # back seam
    else:
        col = mix(col, pal['olive_dk'] * 0.8, 0.55 * band(y - (b['hem'] + 1.2), 0.2, aa)); col = mix(col, pal['olive_dk'] * 0.6, 0.6 * sstep(b['hem'] + 0.4, b['hem'], y))
    return shade(col, T, 0.10)

PEOPLE_PAINTERS = dict(finger=p_finger, toe=p_toe, face_front=p_face, ear_any=p_ear_any, nose=p_nose, curls=p_curls, mustache=p_mustache, hand_any=p_hand_any, foot=p_foot, tank=p_tank, strap=p_strap,
                       boxers=lambda T, X, p: p_boxers(T, X, p), boxers_pelvis=lambda T, X, p: p_boxers(T, X, p, True))
