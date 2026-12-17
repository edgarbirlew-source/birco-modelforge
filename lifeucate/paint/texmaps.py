"""Tiling surface-detail maps for the v4 paintable buildings (numpy and Pillow only).

Each surface type gives a normal map and an ambient-occlusion map, both 256 x 256 and both tiling
over TILE metres. A part's material keeps its flat paint colour: the paint tool only ever swaps the
colour (it deletes baseColorTexture, never normalTexture or occlusionTexture), so the bricks,
shingles and boards stay when a kid repaints a wall.
"""
import io

import numpy as np
from PIL import Image

N = 256      # pixels per tile
TILE = 1.0   # metres per tile


def _smooth(d, w):
    """0 at the groove centre, 1 once d >= w (smoothstep)."""
    t = np.clip(d / w, 0, 1)
    return t * t * (3 - 2 * t)


def _grid():
    v, u = np.mgrid[0:N, 0:N].astype(float) / N  # metres within the tile (TILE = 1)
    return u, v


def _noise(seed, scale=8, amp=1.0):
    """Smooth value noise that tiles exactly: resample the random grid laid out 3 x 3, keep the middle."""
    rng = np.random.default_rng(seed)
    g = np.tile(rng.random((scale, scale)), (3, 3))
    img = Image.fromarray(g.astype(np.float32), 'F').resize((3 * N, 3 * N), Image.BICUBIC)
    a = np.asarray(img, dtype=float)[N:2 * N, N:2 * N]
    return (a - a.mean()) * amp


def _courses(v, rows):
    """Row index and the distance (m) to the nearest row line."""
    h = 1.0 / rows
    k = np.floor(v / h)
    f = v - k * h
    return k, np.minimum(f, h - f), f / h


def brick():
    u, v = _grid()
    rows, per = 12, 4
    k, dv, _ = _courses(v, rows)
    w = 1.0 / per
    uu = (u + (k % 2) * w / 2) % 1.0
    fu = uu % w
    du = np.minimum(fu, w - fu)
    d = np.minimum(dv, du)
    hgt = _smooth(d, 0.014) + _noise(1, 16, 0.08) * (d > 0.012)
    ao = 0.45 + 0.55 * _smooth(d, 0.016)
    return hgt, ao, 2.2


def stone():
    u, v = _grid()
    rows, per = 3, 2
    k, dv, _ = _courses(v, rows)
    w = 1.0 / per
    uu = (u + (k % 2) * w / 2) % 1.0
    fu = uu % w
    du = np.minimum(fu, w - fu)
    d = np.minimum(dv, du)
    hgt = _smooth(d, 0.025) + _noise(2, 12, 0.12)
    ao = 0.5 + 0.5 * _smooth(d, 0.03)
    return hgt, ao, 2.0


def stucco():
    hgt = _noise(3, 32, 0.6) + _noise(4, 64, 0.3)
    ao = 0.92 + 0.08 * (hgt - hgt.min()) / np.ptp(hgt)
    return hgt, ao, 1.2


def siding():
    u, v = _grid()
    rows = 6
    k, dv, f = _courses(v, rows)
    # each board is thicker at its lower edge (f -> 1), with a shadow line under it
    hgt = f + _noise(5, 24, 0.03)
    ao = 0.55 + 0.45 * _smooth(f, 0.12)
    return hgt, ao, 2.4


def shingle():
    u, v = _grid()
    rows, per = 5, 4
    k, dv, f = _courses(v, rows)
    w = 1.0 / per
    uu = (u + (k % 2) * w / 2) % 1.0
    fu = uu % w
    du = np.minimum(fu, w - fu)
    hgt = f * 0.9 + 0.35 * _smooth(du, 0.012) + _noise(6, 20, 0.05)
    ao = (0.5 + 0.5 * _smooth(f, 0.1)) * (0.6 + 0.4 * _smooth(du, 0.01))
    return hgt, ao, 2.6


def paving():
    u, v = _grid()
    _, dv, _ = _courses(v, 2)
    _, du, _ = _courses(u, 2)
    d = np.minimum(du, dv)
    hgt = _smooth(d, 0.02) + _noise(7, 10, 0.06)
    ao = 0.55 + 0.45 * _smooth(d, 0.022)
    return hgt, ao, 2.0


def planks():
    u, v = _grid()
    _, dv, _ = _courses(v, 7)
    grain = _noise(8, 48, 0.25) * 0.4 + 0.05 * np.sin(u * 2 * np.pi * 9 + _noise(9, 8, 6))
    hgt = _smooth(dv, 0.012) + grain
    ao = 0.5 + 0.5 * _smooth(dv, 0.014)
    return hgt, ao, 2.0


def ribs():
    u, v = _grid()
    _, dv, f = _courses(v, 10)
    hgt = np.sin(f * np.pi)
    ao = 0.6 + 0.4 * _smooth(dv, 0.02)
    return hgt, ao, 2.0


KINDS = dict(brick=brick, stone=stone, stucco=stucco, siding=siding, shingle=shingle, paving=paving,
             planks=planks, ribs=ribs)
_cache = {}


def maps(kind):
    """(normal PNG bytes, occlusion PNG bytes, metres per tile) for a surface kind."""
    if kind in _cache:
        return _cache[kind]
    hgt, ao, strength = KINDS[kind]()
    # normals from the height field, wrap-around differences so the tile repeats cleanly
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * strength * N / 64
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * strength * N / 64
    # image rows run down while uv v runs down too, so +v is -bitangent in glTF's (u right, v up) tangent frame
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    nimg = Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8), 'RGB')
    a = np.clip(ao, 0, 1)
    aimg = Image.fromarray((np.stack([a, a, a], -1) * 255).round().astype(np.uint8), 'RGB')
    out = []
    for im in (nimg, aimg):
        b = io.BytesIO()
        im.save(b, 'PNG', optimize=True)
        out.append(b.getvalue())
    _cache[kind] = (out[0], out[1], TILE)
    return _cache[kind]


def box_uv(pos, nrm, tile):
    """Box-projected uv in tiles from each vertex's dominant normal axis, never mirrored, image-up = world-up."""
    ax = np.argmax(np.abs(nrm), 1)
    s = np.sign(nrm[np.arange(len(nrm)), ax])
    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    u = np.where(ax == 2, s * x, np.where(ax == 0, -s * z, x))
    v = np.where(ax == 1, s * z, -y)
    return (np.stack([u, v], -1) / tile).astype(np.float32)
