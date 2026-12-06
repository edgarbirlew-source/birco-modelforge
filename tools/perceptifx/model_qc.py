"""Perceptifx model QC: checks a ModelForge 3D model (GLB) against the rules learned from Edgar's verdicts.

Pipeline
  1. node models/flatten_glb.mjs in.glb <flat>   (decodes meshopt, quantization, webp; writes world-space triangles)
  2. python models/model_qc.py <flat> --kind vehicle|character --id <model id> --out <dir> [--rules models/rules/model-rules.json]

Step 2 renders the model in software (numpy, no GPU) from the paint-shop views at paint-shop size and at
Samsung Fold thumbnail size, repaints vehicles the way the game's paint shop does (car-game src/painttex.js,
same maths), and measures what Edgar has rejected before: sketch / coloured-pencil paint, missed paint areas,
blotchy or smeared texture, broken meshes. Every active rule in the rules file names one check and its limits.
A rule marked "block" that FAILs blocks the model from going live (exit code 1).

Only numpy and Pillow are needed. Pure functions where possible so tests can run on small synthetic models.
"""
import argparse, json, math, os, re, sys, hashlib, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RULES = os.path.join(HERE, 'rules', 'model-rules.json')
QC_VERSION = 'model-qc 1.0'

# material classes: which parts take paint and which never do (Edgar 2026-11-23: glass, tyres, lights stay unpainted).
# 'mech' (exposed engine, chassis, axles: chassis_mech) and 'plate' (number plates: plate_number) are not body panels either,
# so the paint-shop never paints them and PFX-M04 does not count them as unpainted body.
NEVER_PAINT = ('glass', 'tyre', 'tire', 'rubber', 'light', 'lamp', 'wheel', 'rim', 'chrome', 'mech', 'plate')


def mat_class(name):
    n = (name or '').lower()
    if n.startswith('paint'):
        return 'paint'
    for k in NEVER_PAINT:
        if k in n:
            return 'never_paint'
    if 'trim' in n:
        return 'trim'
    return 'other'


# ---------------------------------------------------------------- loading

class Model:
    def __init__(self, flat_dir):
        self.dir = flat_dir
        self.meta = json.load(open(os.path.join(flat_dir, 'model.json')))
        rd = lambda f, dt: np.fromfile(os.path.join(flat_dir, f), dtype=dt)
        self.pos = rd('pos.f32', np.float32).reshape(-1, 3).astype(np.float64)
        self.nrm = rd('nrm.f32', np.float32).reshape(-1, 3).astype(np.float64)
        self.uv = rd('uv.f32', np.float32).reshape(-1, 2).astype(np.float64)
        self.idx = rd('idx.u32', np.uint32).reshape(-1, 3).astype(np.int64)
        cf = os.path.join(flat_dir, 'col.f32')   # vertex colours (sRGB), when the model carries them
        self.col = np.fromfile(cf, np.float32).reshape(-1, 3).astype(np.float64) if os.path.exists(cf) else None
        self.materials = self.meta['materials']
        tri_mat = np.zeros(len(self.idx), np.int32)
        tri_part = np.zeros(len(self.idx), np.int32)  # 0 body/other, 1 wheel
        for p in self.meta['primitives']:
            a, n = p['first_index'] // 3, p['tris']
            tri_mat[a:a + n] = p['material']
            tri_part[a:a + n] = 1 if (p.get('node') or '').lower().startswith('wheel') else 0
        self.tri_mat, self.tri_part = tri_mat, tri_part
        self.joints = self.meta.get('joints') or []
        jf, wf = os.path.join(flat_dir, 'jnt.u16'), os.path.join(flat_dir, 'wgt.f32')
        if self.joints and os.path.exists(jf) and os.path.exists(wf):
            self.jnt = np.fromfile(jf, np.uint16).reshape(-1, 4).astype(np.int64)
            self.wgt = np.fromfile(wf, np.float32).reshape(-1, 4).astype(np.float64)
        else:
            self.jnt = self.wgt = None
        self.tex = {}
        for m in self.materials:
            for key in ('image', 'normalImage', 'mrImage'):
                fn = m.get(key)
                if fn and fn not in self.tex:
                    im = Image.open(os.path.join(flat_dir, fn)).convert('RGB')
                    self.tex[fn] = np.asarray(im, dtype=np.float32) / 255.0

    def classes(self):
        return [mat_class(m['name']) for m in self.materials]


# ---------------------------------------------------------------- game paint (port of car-game src/painttex.js)

def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def paint_weight(rgb, hue):
    """rgb float 0..1 (..., 3) -> weight 1 = old paint (gets recoloured), 0 = keep. Same maths as painttex.js."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn + 1e-6
    h = np.where(mx == r, (((g - b) / d) % 6 + 6) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    dh = np.abs(((h - hue + 540) % 360) - 180)
    return (1 - _ss(28, 48, dh)) * _ss(0.16, 0.36, d / (mx + 1e-6)) * _ss(0.025, 0.08, mx) * _ss(0.035, 0.08, d)


def recolor(rgb, target, hue, ref=0.7):
    """Recolour texels of the paint hue to target (r,g,b 0..255), keeping brightness, like the game."""
    t = _lin(np.asarray(target, np.float64) / 255.0)
    w = paint_weight(rgb, hue)
    k = _lin(rgb.max(-1)) / _lin(np.float64(ref))
    k = np.where(k > 0.85, 0.85 + (1 - np.exp(-(k - 0.85) * 2)) * 0.35, k)
    hi = np.maximum(0, k - 1) * 0.25
    out = _srgb(t[None] * k[..., None] + hi[..., None])
    return rgb * (1 - w[..., None]) + out * w[..., None], w


def dominant_hue(rgb):
    """Most common saturated hue (degrees) in an image, for paint materials without a paintHue."""
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / (mx + 1e-6)
    keep = (sat > 0.3) & (mx > 0.1)
    if keep.sum() < 50:
        return None
    r, g, b = rgb[keep][:, 0], rgb[keep][:, 1], rgb[keep][:, 2]
    m, d = np.maximum(np.maximum(r, g), b), np.ptp(rgb[keep], axis=1) + 1e-6
    h = np.where(m == r, ((g - b) / d) % 6, np.where(m == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    hist = np.bincount((h % 360).astype(int) // 10, minlength=36)
    return float(hist.argmax() * 10 + 5)


# ---------------------------------------------------------------- software renderer (point splat + z-buffer)

def _orient(model):
    """Return a rotation so +X = length (front/back), +Y = up, +Z = width. glTF is Y-up."""
    p = model.pos
    ext = p.max(0) - p.min(0)
    R = np.eye(3)
    # a rigged person faces +Z (glTF) whatever its arm span: 'front' must show the face, not the side
    person = {'hips', 'head'} <= set(getattr(model, 'joints', None) or [])
    if ext[2] > ext[0] or person:  # length along Z: rotate so it lies along X
        R = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
    # the 'front' view looks at the +X end; tail lights mark the rear, so turn the model if they sit at +X
    tail = [i for i, m in enumerate(model.materials) if 'tail' in (m.get('name') or '').lower()
            or 'brake' in (m.get('name') or '').lower()]
    if tail:
        sel = np.isin(model.tri_mat, tail)
        if sel.any():
            tx = (p[model.idx[sel]].reshape(-1, 3) @ R.T)[:, 0].mean()
            ax = p @ R.T
            if tx > (ax[:, 0].max() + ax[:, 0].min()) / 2:
                R = np.diag([-1.0, 1.0, -1.0]) @ R
    return R


VIEWS = {  # name: (camera direction toward the model, up)
    'side_left': ((0, 0, -1), (0, 1, 0)),
    'side_right': ((0, 0, 1), (0, 1, 0)),
    'front': ((-1, 0, 0), (0, 1, 0)),
    'rear': ((1, 0, 0), (0, 1, 0)),
    'top': ((0, -1, 0), (-1, 0, 0)),
    'three_quarter': ((-0.62, -0.38, -0.69), (0, 1, 0)),
}


def sample_surface(model, n_points, seed=0):
    rng = np.random.default_rng(seed)
    v = model.pos[model.idx]
    area = 0.5 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
    area = np.nan_to_num(area)
    tri = rng.choice(len(area), size=n_points, p=area / area.sum())
    u, w = rng.random(n_points), rng.random(n_points)
    flip = u + w > 1
    u[flip], w[flip] = 1 - u[flip], 1 - w[flip]
    bary = np.stack([1 - u - w, u, w], 1)
    ids = model.idx[tri]
    pos = (model.pos[ids] * bary[..., None]).sum(1)
    nrm = (model.nrm[ids] * bary[..., None]).sum(1)
    fn = np.cross(v[tri, 1] - v[tri, 0], v[tri, 2] - v[tri, 0])
    bad = np.linalg.norm(nrm, axis=1) < 1e-6
    nrm[bad] = fn[bad]
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    uv = (model.uv[ids] * bary[..., None]).sum(1)
    model._pt_col = (model.col[ids] * bary[..., None]).sum(1) if getattr(model, 'col', None) is not None else None
    return tri, pos, nrm, uv, area.sum()


def tex_lookup(img, uv):
    h, w = img.shape[:2]
    x = np.clip((uv[:, 0] % 1.0) * w - 0.5, 0, w - 1)
    y = np.clip((uv[:, 1] % 1.0) * h - 0.5, 0, h - 1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy) +
            img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)



def _tangent_frame(nrm):
    """Build a stable tangent/bitangent for each normal (no UV derivatives in the point splat)."""
    up = np.array([0.0, 1.0, 0.0])
    alt = np.array([1.0, 0.0, 0.0])
    axis = np.where(np.abs(nrm[:, 1:2]) < 0.9, up, alt)
    t = np.cross(axis, nrm); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    b = np.cross(nrm, t)
    return t, b


def _is_material_preview(model):
    """Material masters are a 1 m sphere + 2 m plane (~8k verts). Library vehicles/props are much heavier."""
    if len(model.pos) <= 20000:
        return True
    return any((m.get('transmission') or 0) > 0 or (m.get('extras') or {}).get('material_preview') for m in model.materials)


def shade_maps(model, tri, nrm, uv, light, view):
    """Apply normal, roughness and transmission maps (if present) for the look renders.

    The previous look path was Lambert on mesh normals only, so leather showed no satin sheen or pore relief
    and frosted glass showed no translucency even when those maps were in the GLB.

    Full map shading samples millions of points, so it is used on material previews only. Library vehicles
    keep the cheap Lambert look so the publish gate stays around a minute when tools/perceptifx/ changes.
    """
    L = light / (np.linalg.norm(light) + 1e-12)
    if not _is_material_preview(model):
        ndl = np.abs(nrm @ L)
        return nrm, 0.38 + 0.62 * ndl, np.zeros(len(tri))
    n = nrm.copy()
    rough = np.full(len(tri), 0.7)
    metal = np.zeros(len(tri))
    trans = np.zeros(len(tri))
    mats = model.tri_mat[tri]
    for mi, m in enumerate(model.materials):
        sel = mats == mi
        if not sel.any():
            continue
        rough[sel] = float(m.get('roughness') if m.get('roughness') is not None else 0.7)
        metal[sel] = float(m.get('metallic') if m.get('metallic') is not None else 0.0)
        trans[sel] = float(m.get('transmission') or 0.0)
        if m.get('mrImage') and m['mrImage'] in model.tex:
            mr = tex_lookup(model.tex[m['mrImage']], uv[sel])
            # glTF ORM: G = roughness, B = metallic
            rough[sel] = mr[:, 1] * (float(m.get('roughness') if m.get('roughness') is not None else 1.0))
            metal[sel] = mr[:, 2] * (float(m.get('metallic') if m.get('metallic') is not None else 1.0))
        if m.get('normalImage') and m['normalImage'] in model.tex:
            nt = tex_lookup(model.tex[m['normalImage']], uv[sel]) * 2.0 - 1.0
            tt, bb = _tangent_frame(n[sel])
            nn = tt * nt[:, 0:1] + bb * nt[:, 1:2] + n[sel] * nt[:, 2:3]
            n[sel] = nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    V = view / (np.linalg.norm(view) + 1e-12)
    H = L + V; H /= np.linalg.norm(H) + 1e-12
    ndl = np.abs(n @ L)
    ndh = np.clip(n @ H, 0, 1)
    shin = 8.0 + 80.0 * (1.0 - rough) ** 2
    spec = (0.08 + 0.55 * (1.0 - rough)) * (0.35 + 0.65 * metal) * np.power(ndh, shin)
    # transmissive materials: wrap lighting so the sphere looks milky, not a painted shell
    wrap = np.clip(0.5 + 0.5 * (n @ L), 0, 1)
    diff = 0.32 + 0.68 * ndl
    diff = diff * (1.0 - 0.65 * trans) + (0.55 + 0.35 * wrap) * trans
    return n, diff, spec


def shade_points(model, tri, nrm, uv, paint_rgb=None):
    """Base colour per point (+ paint weight, material, part). paint_rgb repaints the paint material like the game."""
    n = len(tri)
    col = np.ones((n, 3)) * 0.5
    pw = np.zeros(n)
    mats = model.tri_mat[tri]
    for mi, m in enumerate(model.materials):
        sel = mats == mi
        if not sel.any():
            continue
        f = np.asarray(m.get('baseColorFactor', [1, 1, 1, 1])[:3])
        c = tex_lookup(model.tex[m['image']], uv[sel]) if m.get('image') else np.ones((sel.sum(), 3))
        c = c * f
        if mat_class(m['name']) == 'paint':
            hue = (m.get('extras') or {}).get('paintHue')
            if hue is None:
                hue = dominant_hue(model.tex[m['image']]) if m.get('image') else None
            if hue is not None:
                if paint_rgb is not None:
                    c, w = recolor(c, paint_rgb, hue, (m.get('extras') or {}).get('paintRef', 0.7))
                else:
                    w = paint_weight(c, hue)
                pw[sel] = w
            else:  # untextured paint colour: the whole material takes paint
                pw[sel] = 1.0
                if paint_rgb is not None:
                    c = np.tile(np.asarray(paint_rgb, float) / 255.0, (sel.sum(), 1))
        col[sel] = c
    vc = getattr(model, '_pt_col', None)
    if vc is not None and len(vc) == n:
        col = col * vc
    return col, pw, mats


def render(model, view, width, pts, paint_rgb=None, R=None):
    """Orthographic render. Returns dict of image (H,W,3 float), mat id, paint weight, part, depth (inf = empty)."""
    tri, pos, nrm, uv, col, pw, mats = pts['tri'], pts['pos'], pts['nrm'], pts['uv'], pts['col'], pts['pw'], pts['mats']
    R = _orient(model) if R is None else R
    p = pos @ R.T
    n = nrm @ R.T
    d, up = (np.asarray(x, float) for x in VIEWS[view])
    d /= np.linalg.norm(d)
    right = np.cross(d, up); right /= np.linalg.norm(right)
    up2 = np.cross(right, d)
    allp = model.pos @ R.T
    c0 = (allp.max(0) + allp.min(0)) / 2
    rel = p - c0
    xs, ys, zs = rel @ right, rel @ up2, rel @ d
    corners = allp - c0
    span_x = np.ptp(corners @ right) * 1.06
    span_y = np.ptp(corners @ up2) * 1.06
    height = max(8, int(round(width * span_y / span_x)))
    if height > 2 * width:   # a standing person seen from the side: keep the picture under 2x the width (AI image limits)
        width = max(8, int(round(width * 2 * width / height))); height = int(round(width * span_y / span_x))
    px = ((xs / span_x + 0.5) * width).astype(int)
    py = ((0.5 - ys / span_y) * height).astype(int)
    ok = (px >= 0) & (px < width) & (py >= 0) & (py < height)
    # light: key from camera-upper-left + ambient; two-sided. Normal / roughness / transmission maps
    # are used when flatten_glb exported them, so material previews show sheen, pores and frosted diffusion.
    L = -d + up2 * 0.6 - right * 0.4
    L /= np.linalg.norm(L)
    n, diff, spec = shade_maps(model, tri, n, uv, L, -d)
    if pts.get('unlit') is not None:   # unlit (KHR_materials_unlit) parts show their colour as the app draws them
        diff = np.where(pts['unlit'], 1.0, diff); spec = np.where(pts['unlit'], 0.0, spec)
    facing = np.abs(n @ d)
    rgb = np.clip(col * diff[:, None] + spec[:, None], 0, 1)
    flat = py * width + px
    order = np.argsort(-zs[ok], kind='stable')  # far first, near last (last write wins)
    sel = np.nonzero(ok)[0][order]
    depth = np.full(width * height, np.inf)
    img = np.zeros((width * height, 3))
    mid = np.full(width * height, -1, np.int32)
    pwi = np.zeros(width * height)
    part = np.full(width * height, -1, np.int32)
    fac = np.zeros(width * height)
    # each point covers a 2x2 pixel block so the front surface has no gaps (far first, so near points win)
    zsel, rsel, msel, psel = zs[sel], rgb[sel], mats[sel], pw[sel]
    tsel, fsel = model.tri_part[tri[sel]], facing[sel]
    for oy, ox in ((0, 0), (0, 1), (1, 0), (1, 1)):
        qx, qy = np.minimum(px[sel] + ox, width - 1), np.minimum(py[sel] + oy, height - 1)
        f = qy * width + qx
        # a block pixel only takes the point if nothing nearer is there already (z-test against the current buffer)
        near = zsel <= depth[f]
        f2 = f[near]
        depth[f2] = zsel[near]; img[f2] = rsel[near]; mid[f2] = msel[near]; pwi[f2] = psel[near]
        part[f2] = tsel[near]; fac[f2] = fsel[near]
    out = {k: v.reshape(height, width, *([3] if k == 'img' else [])) for k, v in
           dict(img=img, depth=depth, mid=mid, pw=pwi, part=part, facing=fac).items()}
    _fill_holes(out)
    _fix_seethrough(out, tol=0.02 * max(span_x, span_y))
    return out


def _shift(a, dy, dx, fill):
    H, W = a.shape[:2]
    o = np.full(a.shape, fill, a.dtype)
    ys, yd = slice(max(0, dy), H + min(0, dy)), slice(max(0, -dy), H - max(0, dy))
    xs, xd = slice(max(0, dx), W + min(0, dx)), slice(max(0, -dx), W - max(0, dx))
    o[yd, xd] = a[ys, xs]
    return o


NB8 = ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1))


def _fix_seethrough(out, tol):
    """A pixel the front surface missed shows a surface far behind it (speckles). Replace it with the nearest
    neighbour when at least 5 of its 8 neighbours are much nearer."""
    dep = out['depth']
    for _ in range(2):
        nearer = np.zeros(dep.shape, int)
        best = np.full(dep.shape, np.inf); by = np.zeros(dep.shape, int); bx = np.zeros(dep.shape, int)
        Y, X = np.indices(dep.shape)
        for dy, dx in NB8:
            sh = _shift(dep, dy, dx, np.inf)
            nearer += (sh < dep - tol)
            b = sh < best
            best[b] = sh[b]; by[b] = (Y + dy)[b]; bx[b] = (X + dx)[b]
        fix = (nearer >= 5) & np.isfinite(best)
        yy, xx = np.nonzero(fix)
        sy, sx = np.clip(by[yy, xx], 0, dep.shape[0] - 1), np.clip(bx[yy, xx], 0, dep.shape[1] - 1)
        for k in out:
            out[k][yy, xx] = out[k][sy, sx]
        dep = out['depth']


def _fill_holes(out, passes=2):
    """Fill single-pixel holes left by point splatting from the nearest-depth neighbour."""
    for _ in range(passes):
        dep = out['depth']
        hole = ~np.isfinite(dep)
        H, W = dep.shape
        best = np.full(dep.shape, np.inf); src = np.zeros(dep.shape + (2,), int)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            sh = np.full(dep.shape, np.inf)
            ys, yd = slice(max(0, dy), H + min(0, dy)), slice(max(0, -dy), H - max(0, dy))
            xs, xd = slice(max(0, dx), W + min(0, dx)), slice(max(0, -dx), W - max(0, dx))
            sh[yd, xd] = dep[ys, xs]
            nb = (np.isfinite(sh)).astype(int)
            better = hole & (sh < best)
            best[better] = sh[better]
            yy, xx = np.nonzero(better)
            src[yy, xx] = np.stack([yy + dy, xx + dx], 1)
        # only fill holes with >= 5 filled neighbours (inside the silhouette, not the background)
        cnt = np.zeros(dep.shape, int)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            sh = np.zeros(dep.shape, bool)
            ys, yd = slice(max(0, dy), H + min(0, dy)), slice(max(0, -dy), H - max(0, dy))
            xs, xd = slice(max(0, dx), W + min(0, dx)), slice(max(0, -dx), W - max(0, dx))
            sh[yd, xd] = np.isfinite(dep[ys, xs])
            cnt += sh
        fill = hole & np.isfinite(best) & (cnt >= 5)
        yy, xx = np.nonzero(fill)
        sy, sx = src[yy, xx, 0], src[yy, xx, 1]
        for k in out:
            out[k][yy, xx] = out[k][sy, sx]


def prepare_points(model, n_points, paint_rgb=None, seed=0):
    tri, pos, nrm, uv, area = sample_surface(model, n_points, seed)
    col, pw, mats = shade_points(model, tri, nrm, uv, paint_rgb)
    unlit = np.array([bool(m.get('unlit')) for m in model.materials] + [False])[mats] if any(m.get('unlit') for m in model.materials) else None
    return dict(tri=tri, pos=pos, nrm=nrm, uv=uv, col=col, pw=pw, mats=mats, area=area, unlit=unlit)


def to_image(r, bg=(236, 238, 242)):
    img = (r['img'] * 255).astype(np.uint8)
    img[~np.isfinite(r['depth'])] = bg
    return Image.fromarray(img)


# ---------------------------------------------------------------- image metrics

def _blur(a, radius):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)) if a.ndim == 2 else None
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), np.float64) / 255.0


def _erode(mask, r):
    im = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * r + 1))
    return np.asarray(im) > 127


def luminance(img):
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def uv_mask(model, mat_index, tex_shape, part=None):
    """Texels covered by the triangles of one material (rasterised in UV space)."""
    h, w = tex_shape[:2]
    im = Image.new('L', (w, h), 0)
    dr = ImageDraw.Draw(im)
    sel = model.tri_mat == mat_index
    if part is not None:
        sel &= model.tri_part == part
    tuv = model.uv[model.idx[sel]]
    tuv = tuv - np.floor(tuv.min(axis=1, keepdims=True) + 1e-9)  # wrap tiled UVs per triangle, keep 0..1 whole
    tuv = np.clip(tuv, 0, 1)
    tuv = np.stack([tuv[..., 0] * w, tuv[..., 1] * h], -1)
    for t in tuv:
        dr.polygon([tuple(t[0]), tuple(t[1]), tuple(t[2])], fill=255)
    return np.asarray(im) > 127


def texture_stroke_metrics(tex, mask, weight=None):
    """Sketch / coloured-pencil look: fine dark strokes and hatching inside the paint.

    stroke_share: share of paint texels that sit clearly darker than their neighbourhood (pencil lines, hatching,
    smudged outlines). hf_energy: mean absolute fine detail (luminance minus a 3 px blur) inside the paint.
    Measured only on texels that take paint and are 3 px inside the paint area, so panel edges don't count.
    """
    lum = luminance(tex)
    inner = _erode(mask, 3)
    if weight is not None:
        inner &= _erode(weight > 0.5, 2)
    if inner.sum() < 500:
        return None
    fine = lum - _blur(lum, 3)
    mid = lum - _blur(lum, 12)
    loc = _blur(lum, 6)
    stroke = (lum < loc - 0.07)
    return dict(texels=int(inner.sum()), stroke_share=float(stroke[inner].mean()),
                hf_energy=float(np.abs(fine[inner]).mean()), blotch=float(np.abs(mid[inner]).mean()),
                lum_mean=float(lum[inner].mean()))


# ---------------------------------------------------------------- checks

def _row(rule, verdict, expected, actual, detail=None):
    r = {'rule': rule['id'], 'check': rule['check']['id'], 'verdict': verdict, 'severity': rule.get('severity', 'block'),
         'title': rule['title'], 'expected': expected, 'actual': actual}
    if detail is not None:
        r['detail'] = detail
    return r


def check_mesh_integrity(model, rule, ctx):
    P = rule['check'].get('params', {})
    v = model.pos[model.idx]
    finite = bool(np.isfinite(model.pos).all() and np.isfinite(model.uv).all())
    area = 0.5 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
    degenerate = float((area < 1e-12).mean()) if len(area) else 1.0
    tris = int(len(model.idx))
    ext = (model.pos.max(0) - model.pos.min(0)).tolist() if len(model.pos) else [0, 0, 0]
    # long thin slivers: edge longer than limit share of the model size
    e = np.stack([np.linalg.norm(v[:, 1] - v[:, 0], axis=1), np.linalg.norm(v[:, 2] - v[:, 1], axis=1),
                  np.linalg.norm(v[:, 0] - v[:, 2], axis=1)], 1).max(1)
    size = max(ext) or 1
    # a spike or torn vertex makes long AND thin triangles; big flat panels of a low-poly model are fine
    thin = area / np.maximum(e * e, 1e-18) < P.get('thin_ratio', 0.02)
    long_edges = float(((e > P.get('max_edge_share', 0.25) * size) & thin).mean())
    max_tris = P.get('max_tris', {}).get(ctx['kind'] + '_viewer' if ctx.get('viewer') else ctx['kind'], P.get('max_tris', {}).get(ctx['kind'], 400000))   # full-detail viewer copies (game copy kept separately)
    no_uv = [p['mesh'] for p in model.meta['primitives'] if not p['has_uv'] and model.materials[p['material']].get('image')]
    problems = []
    if not finite: problems.append('NaN or infinite numbers in positions/UVs')
    if tris == 0: problems.append('no triangles')
    if tris > max_tris: problems.append(f'{tris:,} triangles > {max_tris:,}')
    if degenerate > P.get('max_degenerate_share', 0.01): problems.append(f'{degenerate:.1%} zero-area triangles')
    if long_edges > P.get('max_long_edge_share', 0.002): problems.append(f'{long_edges:.2%} stretched triangles')
    if no_uv: problems.append(f'textured parts with no UVs: {no_uv}')
    actual = f'{tris:,} triangles, {degenerate:.2%} zero-area, {long_edges:.3%} stretched, size {", ".join(f"{x:.2f}" for x in ext)} m'
    return _row(rule, 'FAIL' if problems else 'PASS', 'clean mesh: finite, textured parts have UVs, no zero-area or stretched triangles, triangle budget kept',
                actual, problems or None)


def check_parts_present(model, rule, ctx):
    names = [m['name'] for m in model.materials]
    cls = model.classes()
    wheels = sorted({p['node'] for p in model.meta['primitives'] if (p.get('node') or '').lower().startswith('wheel')})
    problems = []
    if 'paint' not in cls: problems.append('no paint material')
    for need in rule['check'].get('params', {}).get('need', ['glass', 'tyre|tire|rubber']):
        if not any(any(k in n.lower() for k in need.split('|')) for n in names):
            problems.append(f'no {need.split("|")[0]} material (it would take paint or look wrong)')
    if len(wheels) < 4: problems.append(f'{len(wheels)} wheels')
    return _row(rule, 'FAIL' if problems else 'PASS', 'paint, glass and tyre are separate materials; 4 wheels',
                f'materials {names}; wheels {len(wheels)}', problems or None)


def check_paint_texture_smooth(model, rule, ctx):
    P = rule['check'].get('params', {})
    rows = []
    for mi, m in enumerate(model.materials):
        if mat_class(m['name']) != 'paint' or not m.get('image'):
            continue
        tex = model.tex[m['image']]
        mask = uv_mask(model, mi, tex.shape)
        hue = (m.get('extras') or {}).get('paintHue') or dominant_hue(tex)
        w = paint_weight(tex, hue) if hue is not None else None
        met = texture_stroke_metrics(tex, mask, w)
        if met:
            rows.append((m['name'], met))
    if not rows:
        return _row(rule, 'UNVERIFIED', 'paint texture measured', 'no textured paint material')
    name, met = max(rows, key=lambda r: r[1]['stroke_share'])
    ctx['metrics']['paint_texture'] = met
    fails = []
    if met['stroke_share'] > P.get('max_stroke_share', 0.06): fails.append(f"pencil/hatch strokes on {met['stroke_share']:.1%} of the paint (max {P.get('max_stroke_share', 0.06):.0%})")
    if met['hf_energy'] > P.get('max_hf_energy', 0.025): fails.append(f"grainy paint detail {met['hf_energy']:.3f} (max {P.get('max_hf_energy', 0.025)})")
    return _row(rule, 'FAIL' if fails else 'PASS', 'smooth, even paint with no sketch lines or hatching',
                f"{name}: strokes {met['stroke_share']:.1%}, fine detail {met['hf_energy']:.3f}", fails or None)


def check_paint_coverage(model, rule, ctx):
    """Every body panel takes paint. In each paint-shop view (repainted white), the body's visible outer shell
    must be paint except glass, lights, wheels/tyres and small trim; dark patches inside painted areas fail."""
    P = rule['check'].get('params', {})
    renders = ctx['renders']['white']
    cls = model.classes()
    per_view, fails = {}, []
    for view, r in renders.items():
        if view == 'top' and not P.get('include_top', True):
            continue
        filled = np.isfinite(r['depth'])
        body = filled & (r['part'] == 0) & (r['facing'] > P.get('min_facing', 0.35))
        mid = r['mid']
        mclass = np.array(cls + ['other'])[np.where(mid >= 0, mid, len(cls))]
        never = mclass == 'never_paint'
        shell = body & ~never
        if shell.sum() < 200:
            continue
        painted = shell & (r['pw'] > 0.5)
        unpainted = shell & ~painted
        # only big unpainted areas count (vents, badges and thin trim lines are allowed): open the mask
        big = _erode(unpainted, P.get('ignore_px', 2))
        share = float(big.sum() / shell.sum())
        # dark patches inside paint after repaint to white
        lum = luminance(r['img'])
        dark = painted & (lum < P.get('dark_lum', 0.30))
        dark_big = _erode(dark, 1)
        dshare = float(dark_big.sum() / max(1, painted.sum()))
        per_view[view] = {'unpainted_share': round(share, 4), 'dark_in_paint': round(dshare, 4), 'shell_px': int(shell.sum())}
        if share > P.get('max_unpainted_share', 0.10):
            fails.append(f'{view}: {share:.1%} of the visible body does not take paint')
        if dshare > P.get('max_dark_in_paint', 0.03):
            fails.append(f'{view}: {dshare:.1%} of the painted body shows dark patches')
    ctx['metrics']['paint_coverage'] = per_view
    if not per_view:
        return _row(rule, 'UNVERIFIED', 'paint coverage measured', 'no body visible in any view')
    worst = max(per_view.items(), key=lambda kv: kv[1]['unpainted_share'])
    return _row(rule, 'FAIL' if fails else 'PASS',
                f"<= {P.get('max_unpainted_share', 0.10):.0%} of visible body unpainted per view (glass, lights, wheels excluded); no dark patches in paint",
                f"worst {worst[0]} {worst[1]['unpainted_share']:.1%} unpainted", fails or per_view)


def check_never_paint_untouched(model, rule, ctx):
    """Glass, tyres and lights keep their look when the car is repainted."""
    r0, r1 = ctx['renders']['white'], ctx['renders']['red']
    cls = model.classes()
    changed, total = 0, 0
    for view in r0:
        a, b = r0[view], r1[view]
        mid = a['mid']
        never = np.isin(mid, [i for i, c in enumerate(cls) if c == 'never_paint']) & np.isfinite(a['depth'])
        total += int(never.sum())
        diff = np.abs(a['img'] - b['img']).max(-1)
        changed += int((never & (diff > 0.08)).sum())
    if total == 0:
        return _row(rule, 'UNVERIFIED', 'glass/tyres/lights visible', 'none visible')
    share = changed / total
    lim = rule['check'].get('params', {}).get('max_changed_share', 0.02)
    return _row(rule, 'FAIL' if share > lim else 'PASS', f'<= {lim:.0%} of glass/tyre/light pixels change colour when repainted',
                f'{share:.2%} changed')


def check_texture_blotch(model, rule, ctx):
    """Smeared or blotchy texture (Nov 22 verdict): uneven mid-size patches across the colour texture."""
    P = rule['check'].get('params', {})
    worst = None
    skip = set(P.get('skip_classes', ['never_paint']))  # lights/glass/tyres on vehicles carry sharp detail on purpose
    textured = [m for m in model.materials if m.get('image')]
    # A material-preview sphere is often named "Frosted Glass", which maps to never_paint and would
    # skip the only texture (UNVERIFIED "no textured material"). Measure it anyway when there is no body paint.
    has_body = any(mat_class(m['name']) not in skip for m in textured)
    for mi, m in enumerate(model.materials):
        if not m.get('image') or (has_body and mat_class(m['name']) in skip):
            continue
        tex = model.tex[m['image']]
        mask = uv_mask(model, mi, tex.shape)
        if mat_class(m['name']) == 'paint':
            hue = (m.get('extras') or {}).get('paintHue') or dominant_hue(tex)
            w = paint_weight(tex, hue) if hue is not None else None
        else:
            w = None
        met = texture_stroke_metrics(tex, mask, w)
        if met and (worst is None or met['blotch'] > worst[1]['blotch']):
            worst = (m['name'], met)
    if not worst:
        return _row(rule, 'UNVERIFIED', 'texture measured', 'no textured material')
    lim = P.get('max_blotch', {}).get(ctx['kind'], P.get('max_blotch_default', 0.06))
    b = worst[1]['blotch']
    return _row(rule, 'FAIL' if b > lim else 'PASS', f'texture blotchiness <= {lim}', f"{worst[0]}: {b:.3f}")


def _hsv(img):
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mx, mn = img.max(-1), img.min(-1)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h % 360, (mx - mn) / (mx + 1e-6), mx


def check_leftover_paint_color(model, rule, ctx):
    """No old paint colour left on the body (Edgar 2026-11-23: blue patches along panel edges on Supercar v7).
    Repainted white, the body's non-paint parts (glass, trim; lights and wheels excluded) must not show the
    model's original paint colour. Thin edges count: that is where it shows."""
    P = rule['check'].get('params', {})
    renders = ctx['renders']['white']
    pm = [(i, m) for i, m in enumerate(model.materials) if mat_class(m['name']) == 'paint' and m.get('image')]
    if not pm:
        return _row(rule, 'UNVERIFIED', 'textured paint material', 'no textured paint, so no original colour to look for')
    i0, m0 = pm[0]
    tex = model.tex[m0['image']]
    hue = (m0.get('extras') or {}).get('paintHue') or dominant_hue(tex)
    if hue is None:
        return _row(rule, 'UNVERIFIED', 'original paint colour known', 'paint has no clear hue')
    # how saturated the original paint is (texels of the paint hue)
    w = paint_weight(tex, hue)
    _, ts, _ = _hsv(tex)
    s_paint = float(np.median(ts[w > 0.8])) if (w > 0.8).sum() > 50 else 0.6
    s_min = max(P.get('min_sat', 0.3), P.get('sat_frac', 0.6) * s_paint)
    skip = [i for i, m in enumerate(model.materials)
            if mat_class(m['name']) == 'paint' or any(k in m['name'].lower() for k in ('light', 'lamp'))]
    per_view, fails = {}, []
    for view, r in renders.items():
        body = np.isfinite(r['depth']) & (r['part'] == 0)
        if body.sum() < 200:
            continue
        h, s, v = _hsv(r['img'])
        dh = np.abs(((h - hue + 540) % 360) - 180)
        left = body & ~np.isin(r['mid'], skip) & (s > s_min) & (dh < P.get('hue_window', 35)) & (v > P.get('min_val', 0.06))
        share = float(left.sum() / body.sum())
        per_view[view] = round(share, 4)
        if share > P.get('max_share', 0.01):
            fails.append(f'{view}: {share:.1%} of the visible body still shows the old paint colour (hue {hue:.0f})')
        if ctx.get('out_dir') and view == 'three_quarter' and left.any():
            im = (np.clip(r['img'], 0, 1) * 255).astype(np.uint8)
            im[~np.isfinite(r['depth'])] = (236, 238, 242)
            im[left] = (255, 0, 255)
            fn = f"{ctx['model_id']}_leftover_color_three_quarter.png"
            Image.fromarray(im).save(os.path.join(ctx['out_dir'], fn), optimize=True)
            ctx.setdefault('evidence', []).append(fn)
    ctx['metrics']['leftover_paint_color'] = {'hue': hue, 'sat_min': round(s_min, 3), 'per_view': per_view}
    if not per_view:
        return _row(rule, 'UNVERIFIED', 'body visible', 'no body visible in any view')
    worst = max(per_view.items(), key=lambda kv: kv[1])
    return _row(rule, 'FAIL' if fails else 'PASS',
                f"<= {P.get('max_share', 0.01):.0%} of visible body shows the old paint colour per view (marked magenta in the evidence render)",
                f'worst {worst[0]} {worst[1]:.1%} old colour', fails or None)



# ---------------------------------------------------------------- doubled body parts (Edgar 2026-11-23: "In the 3d model of chip, he has two tails")

SIDED = re.compile(r'(^|[._\-\s])(l|r|left|right)([._\-\s]|$)|left|right', re.I)


def _components(n_vert, tris):
    """union-find over vertex ids; returns a root id per vertex"""
    parent = np.arange(n_vert)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b, c in tris:
        ra, rb, rc = find(a), find(b), find(c)
        if rb != ra: parent[rb] = ra
        if rc != ra: parent[find(rc)] = ra
    return np.array([find(i) for i in range(n_vert)])


def check_no_doubled_parts(model, rule, ctx):
    """A body part that should exist once (a bone with no left/right side: tail, head, nose, hat ...) must not be built
    twice as mirrored copies on the left and right of the body. Uses the rig: the vertices each one-sided bone moves."""
    P = rule['check'].get('params', {})
    if model.wgt is None or not len(model.joints):
        return _row(rule, 'UNVERIFIED', 'a rigged character', 'no skin weights in the file, so the body parts could not be told apart')
    pos = model.pos
    ext = pos.max(0) - pos.min(0); size = float(ext.max()) or 1.0
    q = np.round((pos - pos.min(0)) / (size * P.get('weld', 1e-5))).astype(np.int64)
    _, weld = np.unique(q, axis=0, return_inverse=True); weld = weld.reshape(-1)
    nw = int(weld.max()) + 1
    wpos = np.zeros((nw, 3)); np.add.at(wpos, weld, pos); wpos /= np.maximum(np.bincount(weld, minlength=nw), 1)[:, None]
    cx, W, H = (pos[:, 0].min() + pos[:, 0].max()) / 2, float(ext[0]) or 1.0, float(ext[1]) or 1.0
    min_share, mirror_tol, height_tol = P.get('min_side_share', 0.15), P.get('mirror_tol', 0.35), P.get('height_tol', 0.15)
    doubled, looked = [], []
    for j, name in enumerate(model.joints):
        if SIDED.search(name or '') or (name or '').lower() in P.get('skip', []):
            continue
        wj = (model.wgt * (model.jnt == j)).sum(1)
        dom_w = np.zeros(nw); np.maximum.at(dom_w, weld, wj)
        dom = dom_w >= P.get('min_weight', 0.5)
        if dom.sum() < P.get('min_verts', 30):
            continue
        looked.append(name)
        t = weld[model.idx]; t = t[dom[t].all(1)]
        ids = np.where(dom)[0]; remap = -np.ones(nw, np.int64); remap[ids] = np.arange(len(ids))
        root = _components(len(ids), remap[t])
        total = len(ids); sides = []
        for r in np.unique(root):
            m = root == r; n = int(m.sum())
            if n < min_share * total: continue
            xs = wpos[ids[m], 0]
            if xs.max() < cx - 0.02 * W: sides.append(('left', n, wpos[ids[m]].mean(0)))
            elif xs.min() > cx + 0.02 * W: sides.append(('right', n, wpos[ids[m]].mean(0)))
        L = [s for s in sides if s[0] == 'left']; R = [s for s in sides if s[0] == 'right']
        mid = max([int((root == r).sum()) for r in np.unique(root)
                   if wpos[ids[root == r], 0].min() <= cx - 0.02 * W and wpos[ids[root == r], 0].max() >= cx + 0.02 * W] or [0])
        for a in L:
            for b in R:
                da, db = a[2][0] - cx, b[2][0] - cx
                # a part across the middle that moves with the same bone (a body with two ears) means a real pair, not a copy
                if (min(a[1], b[1]) / max(a[1], b[1]) >= 0.4 and a[1] + b[1] >= 0.5 * total and mid < 0.5 * min(a[1], b[1])
                        and abs(da + db) < mirror_tol * (abs(da) + abs(db))
                        and abs(a[2][1] - b[2][1]) < height_tol * H and abs(a[2][2] - b[2][2]) < height_tol * size):
                    doubled.append(f"'{name}' is built twice: a copy on each side of the body ({a[1]:,} and {b[1]:,} vertices, {abs(da):.3f} and {abs(db):.3f} m from the middle)")
    actual = (f'doubled: {", ".join(d.split(chr(39))[1] for d in doubled)}' if doubled
              else f'each one-sided part is built once ({len(looked)} checked: {", ".join(looked)})')
    return _row(rule, 'FAIL' if doubled else 'PASS', 'every one-sided body part (tail, head, ...) exists once, not as a left and a right copy',
                actual, doubled or None)


CHECKS = {
    'no_doubled_parts': check_no_doubled_parts,
    'mesh_integrity': check_mesh_integrity,
    'parts_present': check_parts_present,
    'paint_texture_smooth': check_paint_texture_smooth,
    'paint_coverage': check_paint_coverage,
    'never_paint_untouched': check_never_paint_untouched,
    'texture_blotch': check_texture_blotch,
    'leftover_paint_color': check_leftover_paint_color,
}

PAINT_CHECKS = ('paint_coverage', 'never_paint_untouched', 'leftover_paint_color')
PAINTS = {'white': (240, 240, 240), 'red': (200, 20, 25), 'black': (18, 18, 20)}


def load_rules(path):
    data = json.load(open(path))
    return data, [r for r in data['rules'] if r.get('status') == 'active']


def run(flat_dir, kind, model_id, out_dir, rules_path=DEFAULT_RULES, width=1024, fold_width=320, points=None, viewer=False):
    t0 = time.time()
    model = Model(flat_dir)
    data, rules = load_rules(rules_path)
    rules = [r for r in rules if kind in r.get('applies_to', [kind]) or 'all' in r.get('applies_to', [])]
    os.makedirs(out_dir, exist_ok=True)
    ctx = {'kind': kind, 'metrics': {}, 'renders': {}, 'out_dir': out_dir, 'model_id': model_id, 'viewer': viewer}
    needs_render = any(r['check']['id'] in PAINT_CHECKS for r in rules)
    has_paint = 'paint' in model.classes()
    images = []
    n_points = points or int(min(9e6, max(2e6, width * width * 4)))
    views = list(VIEWS)
    paint_sets = list(PAINTS) if (kind == 'vehicle' and has_paint) else [None]
    for pname in paint_sets:
        pts = prepare_points(model, n_points, PAINTS[pname] if pname else None)
        rs = {}
        for v in views:
            r = render(model, v, width, pts)
            rs[v] = r
            im = to_image(r)
            fn = f"{model_id}_{pname or 'look'}_{v}.png"
            im.save(os.path.join(out_dir, fn), optimize=True)
            images.append(fn)
            if v in ('three_quarter', 'side_left'):
                small = im.resize((fold_width, max(1, round(im.height * fold_width / im.width))), Image.LANCZOS)
                fn2 = f"{model_id}_{pname or 'look'}_{v}_fold.png"
                small.save(os.path.join(out_dir, fn2), optimize=True)
                images.append(fn2)
        ctx['renders'][pname or 'look'] = rs
    if kind == 'vehicle' and has_paint:
        ctx['renders'].setdefault('white', ctx['renders'].get('white'))
    # Edgar 2026-12-06: reviewers also get neutral-white shape views; painted (vertex-colour) people get them here
    if kind != 'vehicle' and model.col is not None:
        wpts = dict(pts, col=np.ones_like(pts['col']), unlit=None)   # shape views always lit
        for v in ('three_quarter', 'front', 'side_left', 'rear'):
            fn = f"{model_id}_white_{v}.png"; to_image(render(model, v, width, wpts)).save(os.path.join(out_dir, fn), optimize=True); images.append(fn)
    rows = []
    for rule in rules:
        fn = CHECKS.get(rule['check']['id'])
        if rule['check']['id'] == 'ai_look_review':
            rows.append(_row(rule, 'UNVERIFIED', 'AI look review', 'done by the Claude and OpenAI reviewers on these renders'))
            continue
        if fn is None:
            rows.append(_row(rule, 'UNVERIFIED', 'known check', f"no automatic check named {rule['check']['id']} yet (AI look review only)"))
            continue
        if rule['check']['id'] in PAINT_CHECKS and not (kind == 'vehicle' and has_paint):
            rows.append(_row(rule, 'UNVERIFIED', 'paintable vehicle', 'no paint material'))
            continue
        try:
            rows.append(fn(model, rule, ctx))
        except Exception as e:  # a crashing check never passes
            rows.append(_row(rule, 'UNVERIFIED', 'check ran', f'error: {type(e).__name__}: {e}'))
    blocking = [r for r in rows if r['severity'] == 'block' and r['verdict'] == 'FAIL']
    unverified_block = [r for r in rows if r['severity'] == 'block' and r['verdict'] == 'UNVERIFIED' and r['check'] in CHECKS]
    verdict = 'FAIL' if blocking else ('PASS' if not unverified_block else 'UNVERIFIED')
    report = {'qc_version': QC_VERSION, 'rules_version': data.get('version'), 'model_id': model_id, 'kind': kind,
              'source': model.meta.get('source'), 'verdict': verdict, 'rows': rows, 'metrics': ctx['metrics'],
              'renders': images, 'evidence': ctx.get('evidence', []), 'seconds': round(time.time() - t0, 1)}
    json.dump(report, open(os.path.join(out_dir, f'{model_id}_qc.json'), 'w'), indent=1)
    return report


def print_report(rep):
    print(f"Perceptifx model QC  {rep['model_id']} ({rep['kind']})  ->  {rep['verdict']}   [{rep['rules_version']}, {rep['seconds']} s]")
    for r in rep['rows']:
        mark = {'PASS': 'ok  ', 'FAIL': 'FAIL', 'UNVERIFIED': '??  '}[r['verdict']]
        print(f"  {mark} {r['rule']} {r['title']}: {r['actual']}")
        if r['verdict'] != 'PASS' and isinstance(r.get('detail'), list):
            for d in r['detail'][:6]:
                print(f'         - {d}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('flat_dir')
    ap.add_argument('--kind', required=True, choices=['vehicle', 'character', 'prop'])
    ap.add_argument('--id', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--rules', default=DEFAULT_RULES)
    ap.add_argument('--width', type=int, default=1024)
    a = ap.parse_args(argv)
    rep = run(a.flat_dir, a.kind, a.id, a.out, a.rules, a.width)
    print_report(rep)
    return 1 if rep['verdict'] == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())
