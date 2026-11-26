"""Phone-size views of a vehicle GLB for the first-run self-review (no Blender, no GPU).

Six orthographic views, each 390 px wide (a phone screen), stacked into one sheet: front 3/4, side, front, rear,
top, rear 3/4, plus a front close-up of the nose (lamps, grille, bumper at zoomed-in size). Colours are the material base colours times the baked vertex shade (what the Workbench shows),
lit by one soft key light; z-buffered point splatting at 3x size, downsampled. It is a review aid, not a beauty render:
if something looks wrong here (dark glass, floating mirror, tiny lettering, camper-shell cab) it is wrong.

  python -m engine.vehicle.render MODEL.glb OUT.jpg [--width 390]
"""
import argparse, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
from engine.vehicle.glb import Model  # noqa: E402

VIEWS = [('front 3/4', -40, 14), ('side', -90, 0), ('front', 0, 0), ('rear', 180, 0), ('top', 0, 90), ('rear 3/4', 140, 14)]
BG = (236, 238, 241)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def basis(az, el):
    """Camera looks at the car from azimuth az (0 = from the front, -90 = from the left side) and elevation el (deg)."""
    a, e = math.radians(az), math.radians(el)
    eye = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])   # unit vector car -> camera
    d = -eye
    up0 = np.array([0, 0, 1.0]) if abs(e) < math.radians(80) else np.array([0, 1.0, 0])
    r = np.cross(d, up0); r /= np.linalg.norm(r); u = np.cross(r, d)
    return r, u, d


def splat_points(T, ss):
    """Area-weighted sample points on every triangle (at least its 3 corners and centre), ~ss samples per pixel."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    A = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = np.clip(np.ceil(A * ss), 1, 4000).astype(int)
    idx = np.repeat(np.arange(len(T)), k)
    rng = np.random.default_rng(0)
    u, v = rng.random(len(idx)), rng.random(len(idx)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = a[idx] + (b[idx] - a[idx]) * u[:, None] + (c[idx] - a[idx]) * v[:, None]
    P = np.vstack([P, a, b, c, T.mean(1)]); idx = np.concatenate([idx, np.tile(np.arange(len(T)), 4)])
    return P, idx


def render_view(T, col, emis, az, el, W=390, pad=12, sup=2):
    """Z-buffered point splatting at sup x resolution, then downsampled (no painter's-order speckle on decals)."""
    r, u, d = basis(az, el)
    P0 = T.reshape(-1, 3)
    x0, x1, y0, y1 = (P0 @ r).min(), (P0 @ r).max(), (P0 @ u).min(), (P0 @ u).max()
    Ws = W * sup; ps = pad * sup
    S = (Ws - 2 * ps) / max(1e-6, x1 - x0)
    Hs = int((y1 - y0) * S) + 2 * ps
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    L = -d * 0.6 + u * 0.6 + r * -0.3; L /= np.linalg.norm(L)
    c = np.clip(col * (0.42 + 0.58 * np.abs(n @ L))[:, None] + emis, 0, 1)
    c8 = (srgb(c) * 255).astype(np.uint8)
    P, idx = splat_points(T, 1.6 * S * S)
    px = np.clip(((P @ r - x0) * S + ps).astype(int), 0, Ws - 1)
    py = np.clip(((y1 - P @ u) * S + ps).astype(int), 0, Hs - 1)
    z = P @ d
    o = np.argsort(-z, kind='stable')                    # far first; nearer points overwrite
    img = np.empty((Hs, Ws, 3), np.uint8); img[:] = BG
    zb = np.full((Hs, Ws), np.inf)
    img[py[o], px[o]] = c8[idx[o]]; zb[py[o], px[o]] = z[o]
    # fill sampling holes: a pixel that sees much deeper than a neighbour takes that neighbour's colour
    for _ in range(2):
        best_z = zb.copy(); best = img.copy()
        zp = np.pad(zb, 1, constant_values=np.inf); ip = np.pad(img, ((1, 1), (1, 1), (0, 0)), mode='edge')
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                zz = zp[dy:dy + Hs, dx:dx + Ws]; m = zz + 0.004 < best_z
                best_z = np.where(m, zz, best_z); best[m] = ip[dy:dy + Hs, dx:dx + Ws][m]
        hole = best_z + 0.004 < zb
        img[hole] = best[hole]; zb[hole] = best_z[hole]
    im = Image.fromarray(img).resize((W, max(1, Hs // sup)), Image.LANCZOS)
    return im, S / sup


def tri_colours(m):
    T, M, C, P = m.triangles()
    base = np.ones((len(m.materials) + 1, 3)); em = np.zeros((len(m.materials) + 1, 3))
    for i, mt in enumerate(m.materials):
        base[i] = mt['color'][:3]; em[i] = mt['emissive'][:3]
        if mt['textured']: base[i] = np.maximum(base[i], 0.55)        # textured scans: show mid grey, not white
    mi = np.where(M < 0, len(m.materials), M)
    col = base[mi] * np.clip(C, 0, 1)
    return T, col, em[mi] * 0.6


def sheet(glb, out, width=390, title=None):
    m = Model(glb)
    T, col, em = tri_colours(m)
    tiles = []
    for name, az, el in VIEWS:
        im, S = render_view(T, col, em, az, el, W=width)
        tiles.append((name, im))
    # front close-up: only the nose (front quarter), full phone width, so lamps, grille and bumper are judged at the size Edgar zooms to
    y = T[:, :, 1].mean(1); y0, y1 = T[:, :, 1].min(), T[:, :, 1].max()
    k = y > y1 - 0.25 * (y1 - y0)
    if k.sum() > 50:
        im, S = render_view(T[k], col[k], em[k], -22, 6, W=width)
        tiles.append(('front close-up (lamps, grille, bumper)', im))
    try:
        f = ImageFont.truetype('DejaVuSans.ttf', 13)
    except Exception:
        f = ImageFont.load_default()
    head = 26 if title else 0
    H = head + sum(im.height + 20 for _, im in tiles)
    out_im = Image.new('RGB', (width, H), (255, 255, 255)); d = ImageDraw.Draw(out_im)
    y = 0
    if title:
        d.text((8, 6), title, fill=(20, 20, 20), font=f); y = head
    for name, im in tiles:
        d.text((8, y + 3), name, fill=(90, 90, 90), font=f)
        out_im.paste(im, (0, y + 18)); y += im.height + 20
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    out_im.save(out, quality=88)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('out'); ap.add_argument('--width', type=int, default=390)
    a = ap.parse_args()
    print(sheet(a.glb, a.out, a.width, os.path.basename(a.glb)))
