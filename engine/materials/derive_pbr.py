"""PBR material master from one base-colour image (PDF 17 material builds, 2026-11-29).

usage: python engine/materials/derive_pbr.py ALBEDO.png OUT_DIR --res 2k --tile-m 0.6 --class wood --name "White Oak" [--words "..."]

What is real here (deterministic, CPU, numpy + Pillow only, no cost):
  - makes the base colour tile seamlessly (half-offset cross-fade over the seams), and measures the seam before and after
  - removes baked light from the base colour (very low-frequency shading is divided out), keeps colour
  - height from luminance detail (wrap-around band-pass), normal (OpenGL +Y, wrap-around gradient), ambient occlusion
    (cavity from the height), roughness (class base value modulated by detail), metallic (class: metal = 1, else 0)
  - resolution tiers 1k / 2k / 4k: every tier up to the requested one; tiers above the source size are upsampled
    (Lanczos), which is recorded in material.json as "upsampled", never claimed as native detail
  - material.json: maps, real-world tile size, class, opacity / transmission / emissive / subsurface flags, checks
  - preview.glb: a 2 m floor plane and a 1 m sphere with the 1k maps, UVs set so one tile = the real tile size
What it does not do: generate the base colour (the GPU step does), measure anything physical (values are class
defaults, not lab measurements), or make a displacement mesh (height is a map only).
"""
import argparse, io, json, math, os, struct, hashlib
import numpy as np
from PIL import Image

TIERS = {'1k': 1024, '2k': 2048, '4k': 4096}
# class: (base roughness, metallic, opacity, transmission, emissive, subsurface, normal strength)
CLASSES = {
    'metal': (0.35, 1.0, False, False, False, False, 1.0), 'glass': (0.05, 0.0, True, True, False, False, 0.3),
    'wood': (0.62, 0.0, False, False, False, False, 1.4), 'stone': (0.7, 0.0, False, False, False, False, 1.8),
    'masonry': (0.85, 0.0, False, False, False, False, 2.4), 'concrete': (0.88, 0.0, False, False, False, False, 2.0),
    'ceramic': (0.3, 0.0, False, False, False, False, 1.2), 'fabric': (0.92, 0.0, False, False, False, True, 1.6),
    # leather was filed under fabric (base roughness 0.92), so the preview looked like matte noise with no satin sheen
    'leather': (0.28, 0.0, False, False, False, False, 2.0),
    'plastic': (0.45, 0.0, False, False, False, False, 0.8), 'organic': (0.9, 0.0, False, False, False, True, 2.2),
    'generic': (0.6, 0.0, False, False, False, False, 1.4)}
# (kind, mid-luma compress 0..1): stronger flatten on glass/metal/leather (SDXL colour blotch), lighter on brick/bark
BLOTCH_COMPRESS = {
    'glass': 0.72, 'metal': 0.55, 'leather': 0.5, 'plastic': 0.5, 'ceramic': 0.45,
    'fabric': 0.4, 'concrete': 0.4, 'generic': 0.4, 'wood': 0.3, 'stone': 0.35, 'masonry': 0.35, 'organic': 0.3}
SUBSURFACE_WORDS = ('marble', 'jade', 'wax', 'onyx', 'alabaster', 'leaf', 'leaves', 'skin', 'soap')
OPACITY_WORDS = ('perforated', 'mesh', 'lattice', 'screen', 'grille', 'grate', 'lace')
EMISSIVE_WORDS = ('led', 'neon', 'glow', 'emissive', 'backlit', 'light panel')


def blur(a, r):
    """Wrap-around box blur, three passes (close to Gaussian), on the last two axes."""
    r = max(1, int(r))
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.concatenate([np.take(a, range(-r - 1, 0), axis=ax), a, np.take(a, range(0, r), axis=ax)], axis=ax), axis=ax)
            n = a.shape[ax]
            hi = np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis=ax); lo = np.take(c, range(0, n), axis=ax)
            a = (hi - lo) / (2 * r + 1)
    return a


def seam_error(img):
    """Mean step across the wrap seams divided by the mean step between neighbouring pixels (1.0 = invisible seam)."""
    g = img.astype(np.float64)
    inner = (np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2 + 1e-6
    wrap = (np.abs(g[:, 0] - g[:, -1]).mean() + np.abs(g[0, :] - g[-1, :]).mean()) / 2
    return float(wrap / inner)


def make_tileable(rgb):
    """Cross-fade the image with its half-offset copy so the edges meet; the centre keeps the original."""
    h, w = rgb.shape[:2]
    sh = np.roll(np.roll(rgb, h // 2, 0), w // 2, 1)
    y = np.abs(np.linspace(-1, 1, h))[:, None]; x = np.abs(np.linspace(-1, 1, w))[None, :]
    m = np.clip((np.maximum(x, y) - 0.6) / 0.35, 0, 1) ** 1.5   # 1 near the edges -> use the shifted copy
    return rgb * (1 - m[..., None]) + sh * m[..., None]



def resolve_kind(cls, words, name=''):
    """Word overrides: 'leather' must not stay on the matte fabric preset; frosted glass keeps transmission but is rougher."""
    w = f'{words or ""} {name or ""}'.lower()
    if 'leather' in w or 'suede' in w or 'nubuck' in w or cls == 'leather':
        return 'leather'
    if cls == 'glass' or 'glass' in w or 'glazing' in w:
        return 'glass'
    return cls if cls in CLASSES else 'generic'


def wrap_noise(h, w, cell, seed=1):
    """Tileable value noise in 0..1, used for pores and fine frosted grain (wraps at the edges)."""
    gh, gw = max(2, int(round(h / cell)) + 1), max(2, int(round(w / cell)) + 1)
    rng = np.random.default_rng(seed)
    g = rng.random((gh, gw))
    g[-1] = g[0]; g[:, -1] = g[:, 0]
    ys = np.linspace(0, gh - 2, h, endpoint=False); xs = np.linspace(0, gw - 2, w, endpoint=False)
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    return (g[y0][:, x0] * (1 - fy) * (1 - fx) + g[y0][:, x0 + 1] * (1 - fy) * fx
            + g[y0 + 1][:, x0] * fy * (1 - fx) + g[y0 + 1][:, x0 + 1] * fy * fx)


def mid_blotch(rgb, px=12):
    """Same mid-frequency luma energy PFX-M06 measures (mean |lum - blur(lum, 12px)| at 1k)."""
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return float(np.abs(lum - blur(lum, max(1, px))).mean())


def wrap_worley(h, w, cell, seed=1):
    """Tileable Worley F1 distance in 0..1. Pebbled leather grain at hide scale (not fine value-noise static)."""
    gh = max(2, int(round(h / float(cell))))
    gw = max(2, int(round(w / float(cell))))
    rng = np.random.default_rng(seed)
    pts = rng.random((gh, gw, 2))
    y = np.arange(h, dtype=np.float64)[:, None] * (gh / h)
    x = np.arange(w, dtype=np.float64)[None, :] * (gw / w)
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
    dmin = np.full((h, w), 1e9)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cy = (iy + dy) % gh
            cx = (ix + dx) % gw
            py = (iy + dy) + pts[cy, cx, 0]
            px = (ix + dx) + pts[cy, cx, 1]
            dmin = np.minimum(dmin, (py - y) ** 2 + (px - x) ** 2)
    d = np.sqrt(dmin)
    return d / (d.max() + 1e-9)


def crease_mask(h, w, cell, seed=11):
    """Soft, long crease valleys (tileable)."""
    f = wrap_noise(h, w, cell, seed)
    return np.clip((0.09 - np.abs(f - 0.48)) / 0.09, 0, 1) ** 1.35


def flatten_cells(rgb):
    """Frosted glass from SDXL often comes out as a cracked Voronoi mosaic. Keep a milky field and a fine grain; drop the cells."""
    h, w = rgb.shape[:2]
    n = min(h, w)
    # large blur wipes cell edges (0.28 of the original fine detail was leaving craquelure in the first fix)
    base = blur(rgb, max(4, n / 6))
    mean = base.mean(axis=(0, 1), keepdims=True)
    sat = base.max(-1, keepdims=True) - base.min(-1, keepdims=True)
    base = base * (1 - 0.85 * sat) + mean * (0.85 * sat)
    grain = (wrap_noise(h, w, max(2, n / 180), seed=7) - 0.5) * 0.025
    lum = (base @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    milky = 0.78 + 0.12 * (lum - lum.mean())
    out = 0.22 * base + 0.78 * milky + grain[..., None]
    return np.clip(out, 0, 1)


def even_albedo(rgb, kind, words=''):
    """Cut mid-size colour blotches (PFX-M06 / yellow-blue smears) while keeping fine grain. Wrap-around, so tiling stays."""
    h, w = rgb.shape[:2]
    n = min(h, w)
    wds = (words or '').lower()
    # cell / mosaic patterns on glass: replace with a milky fine grain (CPU, no new GPU albedo)
    if kind == 'glass' and any(k in wds for k in ('frost', 'etched', 'sandblast', 'matte', 'translucent')) or (
            kind == 'glass' and mid_blotch(rgb, max(2, 12 * n / 1024)) > 0.09):
        rgb = flatten_cells(rgb)
    # shrink mid-scale chroma (hue patches) toward a smooth field
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    chroma = rgb - lum[..., None]
    chroma = blur(chroma, max(2, n / 10)) + 0.25 * (chroma - blur(chroma, max(2, n / 10)))
    # compress mid-frequency luminance at the same scale PFX-M06 uses (12 px at 1k)
    rad = max(2, int(round(12 * n / 1024)))
    mid = lum - blur(lum, rad)
    amt = BLOTCH_COMPRESS.get(kind, 0.4)
    lum2 = lum - amt * mid
    out = np.clip(lum2[..., None] + chroma, 0, 1)
    if kind == 'leather':
        # drop SDXL sandpaper static, then stamp hide-scale pebbles and creases
        out = blur(out, max(1, n / 90)) * 0.6 + blur(out, max(2, n / 24)) * 0.4
        pebble = wrap_worley(h, w, max(4, n / 36), seed=3)
        crease = crease_mask(h, w, max(6, n / 9), seed=11)
        out = np.clip(out * (1 - 0.16 * pebble[..., None] - 0.18 * crease[..., None]), 0, 1)
    return out


def derive(albedo, cls, words, res, tile_m, name=''):
    kind = resolve_kind(cls, words, name)
    base_r, metal, opac, trans, emis, sss, nstr = CLASSES.get(kind, CLASSES['generic'])
    w = f'{words or ""} {name or ""}'.lower()
    sss = sss or any(k in w for k in SUBSURFACE_WORDS); opac = opac or any(k in w for k in OPACITY_WORDS); emis = any(k in w for k in EMISSIVE_WORDS)
    if kind == 'glass' and any(k in w for k in ('frost', 'etched', 'sandblast', 'matte', 'translucent')):
        base_r, nstr = 0.62, 0.45  # frosted: rough diffusion, not clear-glass 0.05
    polished = kind in ('stone', 'masonry', 'ceramic', 'metal', 'concrete') and any(
        k in w for k in ('polish', 'polished', 'honed', 'glossy', 'buffed'))
    if polished:
        nstr, base_r = min(nstr, 0.35), min(base_r, 0.14)  # weak bump, high gloss
    src = np.asarray(albedo.convert('RGB'), dtype=np.float64) / 255.0
    n = min(src.shape[:2]); src = src[:n, :n]
    seam_before = seam_error(src)
    tiled = src if seam_before < 1.6 else make_tileable(src)
    tiled = even_albedo(tiled, kind, w)
    seam_after = seam_error(tiled)
    # baked light out: divide by the very low-frequency luminance, keep the mean brightness
    lum = tiled @ np.array([0.2126, 0.7152, 0.0722])
    low = blur(lum, n / 6)
    delit = np.clip(tiled * (lum.mean() / np.clip(low, 0.05, None))[..., None], 0, 1)
    L = delit @ np.array([0.2126, 0.7152, 0.0722])
    # height: band-pass of luminance (fine + medium detail), 0..1
    hgt = blur(L, max(1, n / 512)) - blur(L, n / 24)
    if kind == 'leather':
        pebble = wrap_worley(n, n, max(4, n / 36), seed=3)
        crease = crease_mask(n, n, max(6, n / 9), seed=11)
        hgt = hgt * 0.35 + 0.45 * (0.55 - pebble) + 0.55 * crease
    if polished:
        hgt = blur(hgt, max(2, n / 80))  # knock down flaky mid-scale relief
    hgt = (hgt - hgt.min()) / (np.ptp(hgt) + 1e-9)
    # normal from height, wrap-around central differences; strength scaled to the texel size of the real tile
    # relief depth: 1% of the tile (6 mm on a 0.6 m tile), times the class strength; slope in metres per metre
    depth_m = 0.01 * tile_m * nstr / 1.4; texel = tile_m / n
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * depth_m / (2 * texel); dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * depth_m / (2 * texel)
    nor = np.dstack([-dx, dy, np.ones_like(hgt)]); nor /= np.linalg.norm(nor, axis=2, keepdims=True)   # OpenGL convention (+Y up)
    # ambient occlusion: cavities (below the local mean height) darken
    ao = np.clip(1 - 1.6 * np.clip(blur(hgt, n / 128) - hgt, 0, None) * 4, 0.35, 1)
    # roughness: class base, rougher in fine detail and cavities, smoother on raised flat parts
    detail = np.abs(L - blur(L, max(1, n / 256))); detail = detail / (detail.max() + 1e-9)
    rough = np.clip(base_r + 0.18 * (detail - detail.mean()) + 0.08 * (1 - ao), 0.02, 1)
    if kind == 'leather':
        # satin sheen: smooth on the pebble crowns, a little rougher in the valleys, well below the old matte floor
        rough = np.clip(0.22 + 0.10 * (1 - hgt) + 0.06 * detail, 0.12, 0.40)
    if polished:
        rough = np.clip(0.12 + 0.08 * detail + 0.04 * (1 - ao), 0.06, 0.28)
    metallic = np.full_like(hgt, metal)
    return {'basecolor': delit, 'normal': nor * 0.5 + 0.5, 'roughness': rough, 'metallic': metallic, 'ao': ao, 'height': hgt}, \
        {'opacity': opac, 'transmission': trans, 'emissive': emis, 'subsurface': sss, 'kind': kind, 'polished': polished}, \
        {'seam_before': seam_before, 'seam_after': seam_after, 'src_px': n}




def resize_f(a, px):
    """Lanczos resize of a float map (2-D or H x W x C), channel by channel, values kept in 0..1."""
    if a.ndim == 3:
        return np.dstack([resize_f(a[..., c], px) for c in range(a.shape[2])])
    return np.clip(np.asarray(Image.fromarray(a.astype(np.float32)).resize((px, px), Image.LANCZOS)), 0, 1)


def to_img(a, mode):
    a = np.clip(a, 0, 1)
    if mode == 'I;16':
        return Image.fromarray((a * 65535 + 0.5).astype(np.uint16))   # 16-bit height
    return Image.fromarray((a * 255 + 0.5).astype(np.uint8))


def png(img):
    b = io.BytesIO(); img.save(b, 'PNG', optimize=False); return b.getvalue()


def sphere_plane(tile_m):
    """A 2 m x 2 m floor plane (y = 0) and a 1 m sphere resting on it; UVs = metres / tile size.

    The sphere's UV wrap (the meridian where j=0 and j=2s meet) sits at the back (-X), not the front (+X).
    Reviewers kept flagging a vertical seam in the front view when the wrap faced the camera.
    """
    P, N, UV, I = [], [], [], []
    for x, z in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        P.append((x, 0, z)); N.append((0, 1, 0)); UV.append(((x + 1) / tile_m, (z + 1) / tile_m))
    I += [0, 2, 1, 0, 3, 2]
    s, r = 64, 0.5
    o = len(P)
    for i in range(s + 1):
        th = math.pi * i / s
        for j in range(2 * s + 1):
            ph = 2 * math.pi * j / (2 * s) + math.pi  # j=0 is the back (-X)
            nx, ny, nz = math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)
            P.append((r * nx, r + r * ny, r * nz)); N.append((nx, ny, nz))
            UV.append((2 * math.pi * j / (2 * s) * r / tile_m, th * r / tile_m))
    for i in range(s):
        for j in range(2 * s):
            a = o + i * (2 * s + 1) + j; b = a + 2 * s + 1
            if i > 0:  # skip the zero-area triangles at the poles (AI review: 1.6% degenerate)
                I += [a, a + 1, b]
            if i < s - 1:
                I += [a + 1, b + 1, b]
    return np.array(P, np.float32), np.array(N, np.float32), np.array(UV, np.float32), np.array(I, np.uint32)


def preview_glb(maps1k, tile_m, name, flags):
    P, N, UV, I = sphere_plane(tile_m)
    orm = np.dstack([maps1k['ao'], maps1k['roughness'], maps1k['metallic']])
    imgs = [png(to_img(maps1k['basecolor'], 'RGB')), png(to_img(maps1k['normal'], 'RGB')), png(to_img(orm, 'RGB'))]
    blobs, views = [P.tobytes(), N.tobytes(), UV.tobytes(), I.tobytes()] + imgs, []
    off = 0; binb = b''
    for i, bl in enumerate(blobs):
        pad = (-len(binb)) % 4; binb += b'\0' * pad
        v = {'buffer': 0, 'byteOffset': len(binb), 'byteLength': len(bl)}
        if i < 3: v['target'] = 34962
        elif i == 3: v['target'] = 34963
        views.append(v); binb += bl
    binb += b'\0' * ((-len(binb)) % 4)
    mat = {'name': name, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 2}, 'metallicFactor': 1.0, 'roughnessFactor': 1.0},
           'normalTexture': {'index': 1, 'scale': 1.0}, 'occlusionTexture': {'index': 2},
           'extras': {'material_preview': True, 'kind': flags.get('kind'), 'polished': bool(flags.get('polished'))}}
    ext = {}
    if flags['transmission']:
        ext['KHR_materials_transmission'] = {'transmissionFactor': 0.92}
        ext['KHR_materials_volume'] = {'thicknessFactor': 0.18, 'attenuationColor': [0.88, 0.91, 0.94]}
        ext['KHR_materials_ior'] = {'ior': 1.5}
        mat['alphaMode'] = 'BLEND'
        mat['pbrMetallicRoughness']['baseColorFactor'] = [0.88, 0.91, 0.94, 0.72]
    if flags.get('kind') == 'leather':
        ext['KHR_materials_clearcoat'] = {'clearcoatFactor': 0.36, 'clearcoatRoughnessFactor': 0.16}
    elif flags.get('polished'):
        ext['KHR_materials_clearcoat'] = {'clearcoatFactor': 0.28, 'clearcoatRoughnessFactor': 0.10}
    if ext:
        mat['extensions'] = ext
    j = {'asset': {'version': '2.0', 'generator': 'ModelForge derive_pbr.py'}, 'scene': 0, 'scenes': [{'nodes': [0], 'extras': {'material_preview': True, 'tile_m': tile_m}}],
         'nodes': [{'name': name + ' preview', 'mesh': 0}],
         'meshes': [{'name': 'preview', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
         'materials': [mat], 'textures': [{'source': 0, 'sampler': 0}, {'source': 1, 'sampler': 0}, {'source': 2, 'sampler': 0}],
         'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
         'images': [{'bufferView': 4, 'mimeType': 'image/png'}, {'bufferView': 5, 'mimeType': 'image/png'}, {'bufferView': 6, 'mimeType': 'image/png'}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': P.min(0).tolist(), 'max': P.max(0).tolist()},
                       {'bufferView': 1, 'componentType': 5126, 'count': len(N), 'type': 'VEC3'},
                       {'bufferView': 2, 'componentType': 5126, 'count': len(UV), 'type': 'VEC2'},
                       {'bufferView': 3, 'componentType': 5125, 'count': len(I), 'type': 'SCALAR'}],
         'bufferViews': views, 'buffers': [{'byteLength': len(binb)}]}
    used = []
    if flags['transmission']:
        used += ['KHR_materials_transmission', 'KHR_materials_volume', 'KHR_materials_ior']
    if flags.get('kind') == 'leather' or flags.get('polished'):
        used += ['KHR_materials_clearcoat']
    if used:
        j['extensionsUsed'] = used
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    return b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(binb)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(binb)) + b'BIN\0' + binb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('albedo'); ap.add_argument('out')
    ap.add_argument('--res', default='2k', choices=list(TIERS)); ap.add_argument('--tile-m', type=float, default=1.0)
    ap.add_argument('--class', dest='cls', default='generic'); ap.add_argument('--name', default='Material'); ap.add_argument('--words', default='')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    maps, flags, info = derive(Image.open(a.albedo), a.cls, a.words + ' ' + a.name, a.res, a.tile_m, a.name)
    n = info['src_px']; files = {}
    for tier, px in TIERS.items():
        if px > TIERS[a.res]:
            break
        for k, arr in maps.items():
            mode = 'RGB' if arr.ndim == 3 else ('I;16' if k == 'height' else 'L')
            img = to_img(arr if px == n else resize_f(arr, px), mode)
            f = 'mat_%s_%s.png' % (k, tier); b = png(img); open(os.path.join(a.out, f), 'wb').write(b)
            files[f] = {'map': k, 'tier': tier, 'px': px, 'upsampled': px > n, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    m1k = {k: (v if n == 1024 else resize_f(v, 1024)) for k, v in maps.items()}
    glb = preview_glb(m1k, a.tile_m, a.name, flags); open(os.path.join(a.out, 'preview.glb'), 'wb').write(glb)
    checks = [
        {'name': 'Base colour tiles without a seam', 'pass': info['seam_after'] < 1.6, 'detail': 'seam step %.2fx a normal pixel step (was %.2fx before)' % (info['seam_after'], info['seam_before'])},
        {'name': 'Normal map tiles without a seam', 'pass': seam_error(maps['normal']) < 1.6, 'detail': '%.2fx' % seam_error(maps['normal'])},
        {'name': 'Maps for every tier up to ' + a.res, 'pass': all(any(v['tier'] == t for v in files.values()) for t in TIERS if TIERS[t] <= TIERS[a.res]), 'detail': ', '.join(sorted({v['tier'] for v in files.values()}))},
        {'name': 'Native resolution', 'pass': None, 'detail': 'base colour generated at %d px; larger tiers are upsampled, not new detail' % n},
        {'name': 'Physical values', 'pass': None, 'detail': 'roughness and metallic are %s class defaults shaped by the image, not measured' % a.cls}]
    mj = {'name': a.name, 'class': a.cls, 'tile_m': a.tile_m, 'resolution': a.res, 'source_px': n, 'normal_convention': 'OpenGL (+Y)', 'color_space': {'basecolor': 'sRGB', 'other': 'linear'},
          'flags': flags, 'maps': files, 'height_range_m': round(0.01 * a.tile_m * CLASSES.get(flags.get('kind') or a.cls, CLASSES['generic'])[6] / 1.4, 5), 'preview': 'preview.glb (2 m plane + 1 m sphere, 1k maps, UV 1 = %.3f m)' % a.tile_m,
          'derived_by': 'engine/materials/derive_pbr.py (deterministic)', 'checks': checks}
    open(os.path.join(a.out, 'material.json'), 'w').write(json.dumps(mj, indent=1))
    print(json.dumps({'files': len(files), 'seam_before': round(info['seam_before'], 2), 'seam_after': round(info['seam_after'], 2), 'preview_bytes': len(glb)}))


if __name__ == '__main__':
    main()
