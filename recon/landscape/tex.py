"""Seamless (tileable) texture maths for ModelForge terrain materials, numpy only.

Everything here wraps at the edges: spectral noise is made with an FFT (periodic by construction), cellular noise uses a
periodic k-d tree, and every stamp or warp samples modulo the tile size. So a material tiles with no seam.
Maps are float arrays 0..1, shape (res, res) or (res, res, 3), row = v, column = u.
"""
import io
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter


def rng(seed):
    return np.random.default_rng(seed)


def norm01(a):
    a = np.asarray(a, np.float64); lo, hi = np.percentile(a, .5), np.percentile(a, 99.5)
    return np.clip((a - lo) / max(hi - lo, 1e-9), 0, 1)


def spectral(res, beta=2.0, seed=0, lo=1.0, hi=None, aniso=(1.0, 1.0)):
    """1/f^beta noise, periodic. lo/hi: kept frequency band in cycles per tile. aniso stretches (x, y) frequencies."""
    r = rng(seed)
    fx = np.fft.fftfreq(res) * res * aniso[0]; fy = np.fft.fftfreq(res) * res * aniso[1]
    F = np.sqrt(fx[None, :] ** 2 + fy[:, None] ** 2)
    amp = np.where(F >= lo, 1.0 / np.maximum(F, 1e-9) ** (beta / 2), 0.0)
    if hi: amp *= np.clip((hi - F) / (hi * .25) + 1, 0, 1)
    raw_x = np.fft.fftfreq(res) * res; raw_y = raw_x
    if aniso[0] == 0: amp = amp * (raw_x[None, :] == 0)       # constant along x: a 1D profile down the rows
    if aniso[1] == 0: amp = amp * (raw_y[:, None] == 0)
    ph = r.normal(size=(res, res)) + 1j * r.normal(size=(res, res))
    n = np.real(np.fft.ifft2(amp * ph))
    return norm01(n)


def worley(res, n, seed=0, jitter=1.0, aniso=(1.0, 1.0)):
    """periodic cellular noise: F1, F2 distances (in cell units) and the cell id per pixel"""
    r = rng(seed)
    pts = r.random((n, 2))
    if jitter < 1:  # more even spacing: start from a grid
        g = int(np.ceil(np.sqrt(n))); gx, gy = np.meshgrid((np.arange(g) + .5) / g, (np.arange(g) + .5) / g)
        base = np.stack([gx.ravel(), gy.ravel()], 1)[:n]
        pts = (base + (r.random((n, 2)) - .5) * jitter / g) % 1.0
    tree = cKDTree(pts, boxsize=1.0)
    u = (np.arange(res) + .5) / res
    X, Y = np.meshgrid(u, u)
    q = np.stack([X.ravel(), Y.ravel()], 1)
    if aniso != (1.0, 1.0):  # stretched cells: brute force with wrap (n small)
        d = q[:, None, :] - pts[None, :, :]; d -= np.round(d)
        d = np.sqrt((d[..., 0] / aniso[0]) ** 2 + (d[..., 1] / aniso[1]) ** 2)
        o = np.argsort(d, 1)[:, :2]; dd = np.take_along_axis(d, o, 1); ids = o[:, 0]
    else:
        dd, o = tree.query(q, k=2); ids = o[:, 0]
    s = np.sqrt(n)
    return dd[:, 0].reshape(res, res) * s, dd[:, 1].reshape(res, res) * s, ids.reshape(res, res), pts


def warp(img, dx, dy):
    """sample img at (x + dx, y + dy) pixels, wrapping"""
    res = img.shape[0]
    y, x = np.mgrid[0:res, 0:res].astype(np.float64)
    co = [(y + dy) % res, (x + dx) % res]
    if img.ndim == 2: return map_coordinates(img, co, order=1, mode='grid-wrap')
    return np.stack([map_coordinates(img[..., c], co, order=1, mode='grid-wrap') for c in range(img.shape[2])], -1)


def blur(a, s):
    return gaussian_filter(a, s, mode='wrap') if a.ndim == 2 else np.stack([gaussian_filter(a[..., c], s, mode='wrap') for c in range(a.shape[2])], -1)


def normal_map(h, strength, tile_m):
    """tangent-space normal (OpenGL / glTF convention, +Y up in texture = +v). strength = height range in metres."""
    res = h.shape[0]; px = tile_m / res
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * strength
    # image rows run down (v grows downward in the PNG); glTF +v is up in the image, so flip dy
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5


def cavity_ao(h, strength=1.0, s=(2, 8)):
    """occlusion from how far below its surroundings each pixel sits"""
    ao = np.ones_like(h)
    for k in s:
        ao -= np.clip(blur(h, k) - h, 0, None) * strength * (6.0 / k ** .5)
    return np.clip(ao, 0.15, 1)


def lerp(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) == 2 and np.ndim(a) == 3 else t
    return a + (b - a) * t


def col(hexes):
    """'#rrggbb' or int -> sRGB float array"""
    out = []
    for h in hexes:
        if isinstance(h, str): h = int(h.lstrip('#'), 16)
        out.append([((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255])
    return np.array(out)


def ramp(t, hexes):
    """map 0..1 -> colour ramp (sRGB)"""
    c = col(hexes); t = np.clip(t, 0, 1) * (len(c) - 1)
    i = np.minimum(np.floor(t).astype(int), len(c) - 2); f = (t - i)[..., None]
    return c[i] * (1 - f) + c[i + 1] * f


def stamp_lines(res, n, length, width, seed, angle=None, curve=0.0, height=None):
    """thin curved strokes (pine needles, grass stems, twigs) -> (height, id, along) maps; later strokes lie on top.
    length/width in pixels (scalars or (lo, hi))."""
    r = rng(seed)
    H = np.zeros((res, res)); ID = -np.ones((res, res), int); AL = np.zeros((res, res))
    rnd = lambda v: r.uniform(*v) if isinstance(v, tuple) else v
    for k in range(n):
        L = rnd(length); W = rnd(width); a = r.uniform(0, np.pi) if angle is None else angle + r.normal(0, .25)
        c = r.random(2) * res; bend = r.normal(0, curve)
        ts = np.linspace(-.5, .5, max(4, int(L)))
        d = np.array([np.cos(a), np.sin(a)]); nrm = np.array([-d[1], d[0]])
        pts = c[None] + ts[:, None] * L * d[None] + (ts[:, None] ** 2 - .25) * bend * L * nrm[None]
        z = (k + 1) / n if height is None else height[k]
        rr = int(np.ceil(W / 2 + 1))
        for i, p in enumerate(pts):
            xs = np.arange(int(p[0]) - rr, int(p[0]) + rr + 1); ys = np.arange(int(p[1]) - rr, int(p[1]) + rr + 1)
            X, Y = np.meshgrid(xs, ys); dd = np.hypot(X - p[0], Y - p[1]); m = dd <= W / 2
            prof = np.sqrt(np.clip(1 - (dd / max(W / 2, .5)) ** 2, 0, 1))
            hz = z + prof * .02
            Xm, Ym = X[m] % res, Y[m] % res
            upd = hz[m] > H[Ym, Xm]
            H[Ym[upd], Xm[upd]] = hz[m][upd]; ID[Ym[upd], Xm[upd]] = k; AL[Ym[upd], Xm[upd]] = ts[i] + .5
    return H, ID, AL


def stamp_blobs(res, n, radius, seed, shape='round', squash=(1.0, 1.0), height=None):
    """pebbles / chips / leaves: elliptical or leaf-shaped blobs with a domed profile -> (height, id, local coords u,v)"""
    r = rng(seed)
    H = np.full((res, res), -1.0); ID = -np.ones((res, res), int); LU = np.zeros((res, res)); LV = np.zeros((res, res))
    rnd = lambda v: r.uniform(*v) if isinstance(v, tuple) else v
    for k in range(n):
        R = rnd(radius); sx, sy = rnd(squash[0]) if isinstance(squash[0], tuple) else squash[0], rnd(squash[1]) if isinstance(squash[1], tuple) else squash[1]
        a = r.uniform(0, 2 * np.pi); c = r.random(2) * res
        rr = int(np.ceil(R * max(sx, sy) + 2))
        xs = np.arange(int(c[0]) - rr, int(c[0]) + rr + 1); ys = np.arange(int(c[1]) - rr, int(c[1]) + rr + 1)
        X, Y = np.meshgrid(xs, ys); dx, dy = X - c[0], Y - c[1]
        u = (dx * np.cos(a) + dy * np.sin(a)) / (R * sx); v = (-dx * np.sin(a) + dy * np.cos(a)) / (R * sy)
        if shape == 'leaf':      # pointed both ends
            w = np.sqrt(np.clip(1 - u ** 2, 0, 1)) ** 1.4; d = np.abs(v) / np.maximum(w, 1e-3); inside = (np.abs(u) < 1) & (d < 1)
            prof = (1 - d ** 2) * .3 + .7
        elif shape == 'lobed':   # maple-ish: 5 lobes
            ang = np.arctan2(v, u); rad = np.hypot(u, v); lim = .62 + .38 * np.abs(np.cos(ang * 2.5)) ** .6
            d = rad / lim; inside = d < 1; prof = (1 - d ** 2) * .3 + .7
        elif shape == 'chip':    # angular wood chip
            d = np.maximum(np.abs(u), np.abs(v)); inside = d < 1; prof = .8 + .2 * (1 - d)
        else:
            d = np.hypot(u, v); inside = d < 1; prof = np.sqrt(np.clip(1 - d ** 2, 0, 1))
        z = (k + 1) / n if height is None else height[k]
        hz = z * .5 + prof * .5 if height is None else z + prof * R * .5 / res
        Xm, Ym = X[inside] % res, Y[inside] % res
        upd = hz[inside] > H[Ym, Xm]
        H[Ym[upd], Xm[upd]] = hz[inside][upd]; ID[Ym[upd], Xm[upd]] = k
        LU[Ym[upd], Xm[upd]] = u[inside][upd]; LV[Ym[upd], Xm[upd]] = v[inside][upd]
    return H, ID, LU, LV


def to_srgb8(a):
    return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


def jpg(a, q=90, size=None, sub=2):
    im = Image.fromarray(to_srgb8(a))
    if size and size != im.size[0]: im = im.resize((size, int(size * im.size[1] / im.size[0])), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q, subsampling=sub, ); return b.getvalue()


def png(a):
    b = io.BytesIO(); Image.fromarray(to_srgb8(a)).save(b, 'PNG', ); return b.getvalue()


def seam_score(a):
    """how much bigger the jump across the wrap edge is than an ordinary neighbour step (1.0 = seamless)"""
    a = np.asarray(a, np.float64)
    if a.ndim == 3: a = a.mean(-1)
    inner = np.mean(np.abs(np.diff(a, axis=1))) + np.mean(np.abs(np.diff(a, axis=0)))
    edge = np.mean(np.abs(a[:, 0] - a[:, -1])) + np.mean(np.abs(a[0, :] - a[-1, :]))
    return float(edge / max(inner, 1e-9))
