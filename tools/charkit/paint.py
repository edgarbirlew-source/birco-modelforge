"""charkit painters: every part is painted in its own UV island from its own 3D coordinates (flat or gradient colour, detail lines, stitching).
No part is painted by projecting an image, except the face decal (front of the head only, see face_decal)."""
import numpy as np, cv2
sm = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
def sstep(a, b, x): return sm((x - a) / (b - a))
def C(c): return np.array(c, np.float32)
def mix(c0, c1, t): t = np.asarray(t, np.float32)[..., None] if np.ndim(t) else t; return c0 * (1 - t) + c1 * t
def band(dist, w, aa): return np.clip((w / 2 + aa - np.abs(dist)) / (2 * aa), 0, 1)       # antialiased line of width w (cm)
def disc(r, rad, aa): return np.clip((rad + aa - r) / (2 * aa), 0, 1)
def nz(P, f, s=0):   # smooth pseudo noise in 3D, range 0..1, no seams
    return 0.5 + 0.25 * (np.sin(f * P[..., 0] + 1.7 * np.sin(f * 0.7 * P[..., 1] + s)) + np.sin(f * 1.3 * P[..., 1] + 1.1 * np.sin(f * 0.9 * P[..., 2] + 2 * s)) * 0.8 + np.sin(f * 0.9 * P[..., 2] + 0.5 * f * P[..., 0] + s) * 0.6) / 1.2

class Ctx:
    def __init__(s, spec, face_rgb=None):
        s.pal = {k: C(v) for k, v in spec['palette'].items()}; s.face = face_rgb; s.spec = spec

def shade(col, T, amt=0.18, light=(0.35, 0.8, 0.5)):
    """very light baked form shading so the colour is not dead flat (the toon material adds the real light)"""
    l = np.array(light, np.float32); l /= np.linalg.norm(l); d = np.clip((T['N'] * l).sum(axis=2), -1, 1)
    return col * (1 + amt * (d[..., None] - 0.4))

# ------------------------------------------------------------------ skin parts
def p_skin(T, X, part):
    pal = X.pal; col = mix(pal['skin'], pal['skin_shade'], 0.25 * (1 - sstep(-0.3, 0.9, T['N'][..., 1])) + 0.12 * nz(T['P'], 0.5))
    return shade(col, T, 0.10)

def p_ear(T, X, part):
    pal = X.pal; P = T['P']; sg = np.sign(P[..., 0] + 1e-6); rel = np.stack([(T['y'] - 97.5) / 3.7, (P[..., 2] + 4.4) / 2.9], axis=2)
    r = np.hypot(rel[..., 0], rel[..., 1]); out = (np.abs(T['N'][..., 0]) > 0.35).astype(np.float32)
    col = p_skin(T, X, part)
    inner = sstep(0.95, 0.55, r) * out; col = mix(col, pal['skin_shade'] * 0.92, 0.6 * inner)
    rim = band(r - 0.62, 0.14, T['aa'] * 1.5 / 3.0) * out; col = mix(col, pal['outline'] * 0.9 + 12, 0.25 * rim)
    bowl = sstep(0.38, 0.12, r) * out; col = mix(col, pal['skin_shade'] * 0.7, 0.4 * bowl)
    return col

def face_decal(T, X, part):
    """front of the head only: the approved face (eyes, brows, nose, mouth) as a decal on top of a flat skin colour"""
    pal = X.pal; P = T['P']; N = T['N']; F = X.face
    base = mix(pal['skin'], pal['skin_shade'], 0.30 * (1 - sstep(-0.2, 0.9, N[..., 1])) + 0.10 * nz(P, 0.45))
    base = shade(base, T, 0.08)
    # cheek blush
    for sx in (-1, 1):
        d = np.hypot((P[..., 0] - sx * 7.0) / 3.3, (T['y'] - 95.3) / 2.2); base = mix(base, pal['blush'], 0.28 * sstep(1.0, 0.1, d) * sstep(0.2, 0.6, N[..., 2]))
    if F is None: return base
    img, sc, cx, sole, detail = F
    u = (cx + P[..., 0] * sc).astype(np.float32); v = (sole - P[..., 1] * sc).astype(np.float32)
    d = cv2.remap(detail, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)   # high-frequency detail of the face art
    w = sstep(0.50, 0.80, N[..., 2]) * sstep(0.7, 0.2, np.abs(P[..., 0]) / 12.0 - 0.0) * (1 - sstep(109.3, 110.5, T['y'])) * sstep(90.0, 91.6, T['y'])
    w = w * (1 - sstep(10.0, 11.5, np.abs(P[..., 0])))
    w = w * (1 - sstep(108.5, 109.2, T['y']) * (1 - sstep(5.0, 6.0, np.abs(P[..., 0]))))     # drop the stray curl above the brows
    return np.clip(base + d * w[..., None], 0, 255)

# ------------------------------------------------------------------ hands
def p_hand(T, X, part):
    pal = X.pal; P = T['P']; col = p_skin(T, X, part); aa = T['aa']
    # finger grooves, nails and knuckles on the long palm / back faces
    side = (np.abs(T['N'][..., 0]) > 0.25).astype(np.float32); y = T['y']
    cz = np.interp(y, [38, 53], [-0.5, -0.9]); zr = (P[..., 2] - (cz)) * 1.0
    if part.name.startswith('thumb'):
        return mix(col, pal['skin_shade'], 0.25 * sstep(0.5, 1.0, -T['N'][..., 1]))
    g = np.zeros_like(y)
    for off in (-1.5, 0.0, 1.5):
        g = np.maximum(g, band(zr - off, 0.22, aa) * sstep(45.3, 43.6, y) * sstep(38.4, 39.8, y))
    col = mix(col, pal['outline'] * 0.85, 0.55 * g * side)
    # nails (finger tips)
    for off in (-2.25, -0.75, 0.75, 2.25):
        r = np.hypot((zr - off) / 0.62, (y - 40.1) / 0.95); col = mix(col, pal['skin'] * 1.05 + 8, 0.35 * disc(r, 1.0, 0.1) * (T['N'][..., 1] < -0.2))
    # knuckle dots
    for off in (-2.25, -0.75, 0.75, 2.25):
        r = np.hypot(zr - off, y - 45.8); col = mix(col, pal['skin_shade'] * 0.9, 0.3 * disc(r, 0.35, aa * 2) * side)
    col = mix(col, pal['skin_shade'], 0.35 * sstep(52.9, 51.0, y))     # wrist shading
    return col

# ------------------------------------------------------------------ hair
def p_hair(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; aa = T['aa']
    dx, dz = P[..., 0], P[..., 2] - 0.3; phi = np.arctan2(dz, dx); rr = np.hypot(dx, dz)
    # strand locks run from the crown outwards; curls are darker S-shaped lines across them
    q = phi * 7.0 + 2.2 * np.sin(rr * 0.35 + P[..., 1] * 0.22) + 2.6 * nz(P, 0.30, 1)
    lock = 0.5 + 0.5 * np.sin(q * 1.3); lock2 = 0.5 + 0.5 * np.sin(phi * 11.0 + rr * 0.5 + P[..., 1] * 0.35 + 2.4 * nz(P, 0.5, 2))
    curl = 0.5 + 0.5 * np.sin(rr * 1.4 - P[..., 1] * 0.8 + 3 * np.sin(phi * 5.0 + P[..., 1] * 0.2))
    flat = sstep(123.4, 124.4, P[..., 1]); lock = lock * (1 - flat) + 0.5 * flat; lock2 = lock2 * (1 - flat) + 0.5 * flat; curl = curl * (1 - flat) + 0.5 * flat   # the crown pole converges: no high-frequency strands there
    dark = np.clip(0.42 * (1 - lock) + 0.22 * (1 - lock2) + 0.10 * (1 - curl), 0, 1)
    col = mix(pal['hair'], pal['hair_lo'], dark)
    L = np.array([0.35, 0.8, 0.5], np.float32); L /= np.linalg.norm(L); nd = np.clip((N * L).sum(axis=2), -1, 1)
    sheen = (sstep(0.35, 0.9, nd) * (0.35 + 0.65 * lock2) * (0.5 + 0.5 * lock))
    col = mix(col, pal['hair_hi'], 0.7 * sheen)
    # darker at the rim and the underside
    col = mix(col, pal['hair_lo'], 0.55 * (1 - sstep(0.0, 0.22, T['ss'])) + 0.35 * (1 - sstep(-0.1, 0.5, N[..., 1])))
    return col

# ------------------------------------------------------------------ clothes
def sector_x(T):  # arc length around the garment in cm (for ribs)
    return np.arctan2(T['P'][..., 2] - T['rc'][..., 1], T['P'][..., 0] - T['rc'][..., 0])

def p_hoodie(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; aa = T['aa']; x = P[..., 0]; z = P[..., 2]
    front = sstep(-1.0, 1.5, z - T['rc'][..., 1]); back = 1 - front
    # raglan: cream panel on front and back between the diagonals from the armpit to the collar
    xr = np.interp(y, [68.0, 76.0, 86.0], [10.8, 8.3, 4.4]); cream_panel = 1 - sstep(xr - 0.25, xr + 0.25, np.abs(x))
    hood_back = sstep(72.7, 73.0, y) * sstep(-0.5, -3.2, z)      # hood hangs behind the shoulders (deeper than the back panel)
    hood_back = np.clip(hood_back + sstep(0, 1, 0) * 0, 0, 1)
    green = mix(pal['green'], pal['green_dk'], 0.25 * (1 - sstep(-0.2, 0.8, N[..., 1])) + 0.15 * nz(P, 0.9))
    cream = mix(pal['cream'], pal['cream_dk'], 0.18 * (1 - sstep(-0.3, 0.9, N[..., 1])) + 0.12 * nz(P, 0.8, 3))
    panel = cream_panel * (1 - hood_back); panel = panel * sstep(87.0, 85.6, y)
    col = mix(green, cream, panel)
    # seams along the raglan lines
    seam = band(np.abs(x) - xr, 0.14, aa) * sstep(67.5, 69.0, y) * sstep(86.5, 85.0, y)
    col = mix(col, pal['stitch'] * 0.6 + 25, 0.35 * seam)
    # hem rib: vertical ribs, cream
    arc = sector_x(T) * 11.7; rib = 0.5 + 0.5 * np.sin(arc * 2 * np.pi / 0.62); hem = sstep(56.2, 55.4, y)
    col = mix(col, cream * (0.86 + 0.14 * rib[..., None]), hem)
    col = mix(col, pal['cream_dk'], 0.45 * band(y - 56.1, 0.16, aa))
    # kangaroo pocket on the front
    pk = front * sstep(0.2, 0.6, N[..., 2])
    ytop = 63.8 - 0.0 * np.abs(x); sl = np.abs(x) - (7.9 - 0.30 * (y - 57.0))
    edge_top = band(y - 63.6, 0.14, aa) * (np.abs(x) < 6.1)
    edge_side = band(sl, 0.14, aa) * (y > 56.4) * (y < 63.8)
    pocket = np.clip(edge_top + edge_side, 0, 1) * pk
    col = mix(col, pal['cream_dk'] * 0.82, 0.8 * pocket)
    # pocket interior: very slightly darker, top lip shadow
    inside = (y > 56.2) * (y < 63.6) * (sl < 0) * pk; col = mix(col, pal['cream_dk'], 0.18 * inside)
    col = mix(col, pal['cream_dk'] * 0.8, 0.30 * sstep(0.6, 0.0, y - 63.6) * (y > 62.6) * inside)
    # hood rim and inner wall (collar rows are y > 86)
    rim = sstep(86.0, 86.8, y); inner = sstep(17.2, 18.2, T['iff']) * sstep(85.7, 86.3, y)   # inner wall = collar rows past the crest (row index, so chart cuts never show)
    col = mix(col, pal['green'], 0.9 * rim * (1 - inner)); col = mix(col, pal['green_dk'] * 0.7, inner)
    col = mix(col, pal['green_dk'] * 0.45, 0.6 * inner * sstep(87.4, 86.4, y))
    # back hood fold lines
    col = mix(col, pal['green_dk'], 0.5 * band(y - 79.0 - 0.0 * x, 0.15, aa) * hood_back)
    # side seams
    col = mix(col, pal['cream_dk'] * 0.8, 0.25 * band(np.abs(x) - 11.1, 0.12, aa) * sstep(54.5, 56.5, y) * sstep(70, 68, y))
    knit = 0.5 + 0.5 * np.sin((y * 1.7 + arc * 0.5) * 2 * np.pi / 0.9) * 0.0
    return shade(col, T, 0.10)

def p_sleeve(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; aa = T['aa']
    col = mix(pal['green'], pal['green_dk'], 0.30 * (1 - sstep(-0.3, 0.8, N[..., 1])) + 0.18 * nz(P, 0.9, 5))
    # cuff: rolled band with fold lines
    cuff = sstep(59.2, 57.8, y); col = mix(col, pal['green_dk'], 0.30 * cuff)
    for yy in (58.0, 60.0, 62.4):
        col = mix(col, pal['green_dk'] * 0.7, 0.55 * band(y - yy, 0.2, aa)); col = mix(col, pal['green_hi'], 0.30 * band(y - yy - 0.35, 0.28, aa))
    arc = np.arctan2(P[..., 2] - T['rc'][..., 1], P[..., 0] - T['rc'][..., 0]) * 3.0
    rib = 0.5 + 0.5 * np.sin(arc * 2 * np.pi / 0.55); col = mix(col, col * 0.88, 0.5 * rib * sstep(57.2, 55.9, y)[..., None] if False else 0.5 * rib * sstep(57.2, 55.9, y))
    col = mix(col, pal['green_hi'], 0.25 * sstep(0.4, 1.0, N[..., 1]) * sstep(70, 80, y))
    return shade(col, T, 0.10)

def p_shorts(T, X, part, pelvis=False):
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; aa = T['aa']; x = P[..., 0]; z = P[..., 2]
    twill = 0.5 + 0.5 * np.sin((y * 0.9 + x * 0.9 + z * 0.9) * 2 * np.pi / 0.42); twill2 = 0.5 + 0.5 * np.sin((y * 0.9 - x * 0.9 - z * 0.9) * 2 * np.pi / 0.9)
    col = mix(pal['khaki'], pal['khaki_dk'], 0.30 * (1 - sstep(-0.3, 0.8, N[..., 1])) + 0.12 * nz(P, 0.8, 7) + 0.07 * twill)
    if pelvis:
        col = mix(col, pal['khaki_dk'], 0.5 * band(y - 49.2, 0.3, aa)); col = mix(col, pal['khaki_dk'] * 0.8, 0.35 * (np.abs(x) < 0.12) * (N[..., 2] > 0.5))
        return shade(col, T, 0.10)
    sg = 1.0 if part.name.endswith('_l') else -1.0
    out = sstep(0.35, 0.75, N[..., 0] * sg)            # outer thigh face carries the cargo pocket
    rz = (z + 0.4) / 1.0; ry = y
    box = (np.abs(rz) < 3.9) * (ry > 33.6) * (ry < 41.2)
    edge = np.maximum(band(np.abs(rz) - 3.9, 0.13, aa) * (ry > 33.6) * (ry < 41.2), np.maximum(band(ry - 33.6, 0.13, aa), band(ry - 41.2, 0.13, aa)) * (np.abs(rz) < 3.9))
    dash = 0.5 + 0.5 * np.sign(np.sin((ry + rz) * 2 * np.pi / 0.55))
    col = mix(col, pal['stitch'] * 0.9, 0.55 * np.clip(edge, 0, 1) * out * (0.4 + 0.6 * dash))
    flap = (ry > 38.6) * (ry < 41.2) * (np.abs(rz) < 3.9) * out; col = mix(col, pal['khaki_dk'], 0.30 * flap)
    col = mix(col, pal['khaki_dk'] * 0.75, 0.6 * band(ry - 38.6, 0.16, aa) * (np.abs(rz) < 3.9) * out)
    btn = disc(np.hypot(rz, ry - 39.7), 0.5, aa); col = mix(col, pal['khaki_hi'], 0.9 * btn * out); col = mix(col, pal['khaki_dk'] * 0.7, 0.8 * band(np.hypot(rz, ry - 39.7) - 0.5, 0.1, aa) * out)
    # hem
    col = mix(col, pal['khaki_dk'], 0.4 * sstep(32.6, 31.6, y)); col = mix(col, pal['stitch'] * 0.9, 0.5 * band(y - 31.5, 0.12, aa) * (0.5 + 0.5 * dash))
    col = mix(col, pal['khaki_dk'] * 0.55, 0.7 * sstep(30.9, 30.3, y))
    return shade(col, T, 0.10)

def p_sock(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; aa = T['aa']
    arc = np.arctan2(P[..., 2] - T['rc'][..., 1], P[..., 0] - T['rc'][..., 0]) * 4.4
    rib = 0.5 + 0.5 * np.sin(arc * 2 * np.pi / 0.6)
    col = mix(pal['cream'] * 0.97, pal['cream_dk'], 0.22 + 0.25 * rib * sstep(20.2, 21.0, y))
    for yy in (20.05, 18.65):
        col = mix(col, pal['green'], band(y - yy, 0.5, aa))
    col = mix(col, pal['cream_dk'], 0.35 * band(y - 21.5, 0.16, aa)); col = mix(col, pal['cream_dk'] * 0.85, 0.3 * (1 - sstep(-0.3, 0.8, N[..., 1])))
    return shade(col, T, 0.08)

def p_shoe(T, X, part):
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; aa = T['aa']
    rot = T['rot']; dx = P[..., 0] - T['rc'][..., 0]; dz = P[..., 2] - T['rc'][..., 1]; c, s = np.cos(rot), np.sin(rot)
    lx = c * dx + s * dz * 0 + 0; lz = dz * c + dx * s; lx = dx * c - dz * s
    # lz: along the foot, + toe; lx: across, ring centre at the middle of the shoe length
    sgn = 1.0 if part.name.endswith('_l') else -1.0
    cz_foot = T['rc'][..., 1]
    canvas = mix(pal['green'] * 0.97, pal['green_dk'], 0.22 * (1 - sstep(-0.3, 0.8, N[..., 1])) + 0.12 * nz(P, 1.0, 9))
    weave = 0.5 + 0.5 * np.sin((y * 1.3 + lx * 1.3) * 2 * np.pi / 0.5) * np.sin((y * 1.3 - lx * 1.3) * 2 * np.pi / 0.5); canvas = canvas * (0.96 + 0.05 * weave[..., None])
    col = canvas
    # toe cap (cream rubber) and sole (cream), sole line, foxing stripe
    toe = sstep(1.5, 3.2, lz - 0.0) * sstep(5.2, 3.2, y) * 0 + sstep(0.35, 0.55, N[..., 2] * 0.0)
    L = np.nanmax(np.abs(lz)); 
    toe = sstep(3.8, 5.2, lz) * (1 - sstep(4.2, 6.0, y)) 
    col = mix(col, pal['sole'], toe)
    col = mix(col, pal['cream_dk'], 0.4 * band(lz - 4.6 - 0.0 * y, 0.14, aa) * (y < 5.2) * (y > 1.9))
    sole = sstep(2.1, 1.7, y); col = mix(col, pal['sole'], sole)
    col = mix(col, pal['cream_dk'] * 0.8, 0.9 * band(y - 2.0, 0.15, aa)); col = mix(col, pal['sole'] * 0.84, 0.6 * (1 - sstep(0.45, 0.75, y)))
    col = mix(col, pal['cream_dk'] * 0.85, 0.5 * band(y - 1.0, 0.1, aa))
    # laces across the top of the foot
    topf = sstep(0.25, 0.7, N[..., 1] + 0.35 * (lz > -2.0)) * (y > 4.8) * (np.abs(lx) < 3.4) * sstep(-3.0, -0.2, lz) * sstep(8.2, 6.5, lz)
    for k in range(5):
        zz = 0.6 + 1.55 * k
        col = mix(col, pal['lace'], 0.95 * band((lz - zz) - 0.35 * np.abs(lx), 0.42, aa) * topf)
    col = mix(col, pal['lace'], 0.85 * band(np.abs(lx) - 0.0, 0.45, aa) * 0)
    for k in range(5):
        zz = 0.6 + 1.55 * k
        for sx in (-2.6, 2.6): col = mix(col, pal['green_dk'] * 0.55, 0.9 * disc(np.hypot(lx - sx, lz - zz), 0.28, aa) * (y > 4.8) * (N[..., 1] > 0.2))
    # ankle collar: dark opening and collar band
    col = mix(col, pal['green_dk'] * 0.8, 0.7 * sstep(9.9, 10.9, y)); col = mix(col, pal['green_dk'] * 0.4, 0.8 * sstep(0.3, 0.8, N[..., 1]) * (y > 10.0))
    # heel tab
    col = mix(col, pal['cream_dk'] * 0.9, 0.9 * (np.abs(lx) < 1.0) * (lz < -5.8) * (y > 3.5) * (y < 8.5) * (N[..., 2] * np.cos(rot) < -0.2))
    return shade(col, T, 0.10)

def p_cord(T, X, part):
    pal = X.pal; y = T['y']; aa = T['aa']; col = pal['cream'] * (0.93 + 0.07 * np.sin(y * 9.0))[..., None]
    tip = sstep(72.3, 71.7, y); return mix(col, pal['cream_dk'] * 0.75, tip)

def p_spandex(T, X, part, pelvis=False):
    """fitted stretch shorts: plain colour, a little shade on the underside, a darker waistband on the pelvis piece, a hem band on the legs"""
    pal = X.pal; P = T['P']; N = T['N']; y = T['y']; aa = T['aa']
    col = mix(pal['khaki'], pal['khaki_dk'], 0.22 * (1 - sstep(-0.3, 0.8, N[..., 1])) + 0.05 * nz(P, 0.8, 7))
    if pelvis: col = mix(col, pal['khaki_dk'], 0.55 * sstep(-0.2, 0.2, y - 50.3))
    else: col = mix(col, pal['khaki_dk'], 0.4 * sstep(-0.2, 0.2, 31.2 - y))
    return shade(col, T, 0.08)
PAINTERS = dict(spandex=lambda T, X, p: p_spandex(T, X, p), spandex_pelvis=lambda T, X, p: p_spandex(T, X, p, True), skin=p_skin, ear=p_ear, head=face_decal, hand=p_hand, hair=p_hair, hoodie=p_hoodie, sleeve=p_sleeve, shorts=lambda T, X, p: p_shorts(T, X, p), shorts_pelvis=lambda T, X, p: p_shorts(T, X, p, True), sock=p_sock, shoe=p_shoe, cord=p_cord)

def make_face(spec, views_dir=None):
    if spec.get('face', {}).get('image'):
        import paint_people; return paint_people.load_front_face(spec)
    """face decal source: detail = front art minus its low-frequency colour (so the face colours stay the flat skin tone and only eyes/brows/mouth/nose carry over)"""
    import sys; sys.path.insert(0, '/home/user/workspace/mfc/tools/modelsheet'); sys.path.insert(0, '/home/user/workspace/rc')
    from r2c import load
    V = load(views_dir or spec['face']['views']); f = V['front']; sc = f.H / spec['height_cm']; img = f.rgb[:, :, ::-1].astype(np.float32)
    # mask of the face box in cm
    H, W = img.shape[:2]; m = np.zeros((H, W), np.float32)
    x0, x1 = int(f.cx - 12 * sc), int(f.cx + 12 * sc); y0, y1 = int(f.sole - 111.5 * sc), int(f.sole - 89.0 * sc); m[y0:y1, x0:x1] = 1
    k = int(5 * sc) | 1; num = cv2.GaussianBlur(img * m[..., None], (0, 0), 3.2 * sc); den = cv2.GaussianBlur(m, (0, 0), 3.2 * sc)[..., None]
    low = num / np.maximum(den, 1e-3); detail = (img - low) * m[..., None]
    # skin tone from the cheeks and chin (median of the face colours)
    ch = img[int(f.sole - 99 * sc):int(f.sole - 93 * sc), int(f.cx - 8 * sc):int(f.cx + 8 * sc)].reshape(-1, 3); skin = np.median(ch, axis=0)
    return (img, sc, f.cx, f.sole, detail), skin

from paint_people import PEOPLE_PAINTERS; PAINTERS.update(PEOPLE_PAINTERS)
