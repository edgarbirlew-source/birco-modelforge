"""Third pass on the pickup and the hatchback after Edgar's review of v2 (Dec 17): "Pickup needs to be redone",
"Hatchback has issues". The ModelForge reviewers' notes on v2 named the faults: pencil speckle and blotches in the
paint, a sawtooth where the windshield meets the hood, torn edges at the pillars and corners, white seams round the
wheel arches, and paint, glass and tyres all in one material.

Same build as vehicle.py (shape from the approved four-view drawing, every face painted from the view it faces),
with four changes, all opt-in so the van, bus and food truck Edgar approved rebuild exactly as before:
1. the painting view is chosen once per quad of the body grid (vehicle.hull quad=True): view changes run straight;
2. the texture is cleaned: the drawing's colours are grouped into a small palette, specks are voted out, and each
   region keeps only the drawing's soft shading (pencil strokes, speckle and blotches go; panel lines stay);
3. the body is split into paint_body, glass and trim by what each face shows, and wheels into tyre and rim, so the
   paint shop and the release check know which parts take paint;
4. per-vehicle tidy-ups listed in FIXES (arch seams, pillar edges, lamps, mirrors).

Run: python3 vehicle3.py <pickup|hatchback> <out dir>
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import vehicle
from forge import Mesh, _norm, write_glb_nodes

HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------ texture clean-up ----

def _blur(a, r):
    """Gaussian blur of a float image (separable, edges clamped)."""
    k = np.arange(-int(3 * r), int(3 * r) + 1)
    w = np.exp(-k * k / (2 * r * r))
    w /= w.sum()
    a = np.asarray(a, np.float32)
    pad = len(k) // 2
    b = np.pad(a, ((pad, pad), (0, 0)), mode='edge')
    a = sum(w[i] * b[i:i + a.shape[0]] for i in range(len(k)))
    b = np.pad(a, ((0, 0), (pad, pad)), mode='edge')
    return sum(w[i] * b[:, i:i + a.shape[1]] for i in range(len(k))).astype(np.float32)


def _hsv_img(rgb):
    r, g, b = rgb[..., 0] / 255, rgb[..., 1] / 255, rgb[..., 2] / 255
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def paint_hue(rgb, used):
    """The body colour: the most common clearly coloured hue (fraction of a turn) among the given pixels."""
    h, s, v = _hsv_img(rgb)
    sel = used & (s > 0.25) & (v > 0.25)
    hist = np.bincount((h[sel] * 72).astype(int) % 72, minlength=72).astype(float)
    hist = hist + 0.5 * (np.roll(hist, 1) + np.roll(hist, -1))
    return (int(np.argmax(hist)) + 0.5) / 72


def _components(mask):
    """4-connected components of a boolean image: (label image, list of pixel index arrays)."""
    H, W = mask.shape
    lab = np.full(mask.shape, -1, np.int32)
    flat = mask.ravel()
    labf = lab.ravel()
    comps = []
    for start in np.flatnonzero(flat):
        if labf[start] >= 0:
            continue
        n = len(comps)
        stack, pix = [start], []
        labf[start] = n
        while stack:
            q = stack.pop()
            pix.append(q)
            y, x = divmod(q, W)
            for nb, ok in ((q - 1, x > 0), (q + 1, x < W - 1), (q - W, y > 0), (q + W, y < H - 1)):
                if ok and flat[nb] and labf[nb] < 0:
                    labf[nb] = n
                    stack.append(nb)
        comps.append(np.array(pix))
    return lab, comps


def small_islands(other, paint, h, s, v, speck=40, shine=260):
    """Bits of non-paint surrounded by paint that are drawing noise, not parts: specks up to `speck` pixels, and
    pale highlight marks (light, greyish) up to `shine` pixels. Door handles, lamps and panel lines are bigger or
    touch other parts, so they stay."""
    H, W = other.shape
    _, comps = _components(other)
    ring = np.asarray(Image.fromarray(paint.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
    out = np.zeros_like(other)
    fv, fs = v.ravel(), s.ravel()
    for pix in comps:
        if len(pix) > shine:
            continue
        ys, xs = np.divmod(pix, W)
        # the island's border must be paint all round
        y0, y1, x0, x1 = max(ys.min() - 1, 0), min(ys.max() + 2, H), max(xs.min() - 1, 0), min(xs.max() + 2, W)
        box = np.zeros((y1 - y0, x1 - x0), bool)
        box[ys - y0, xs - x0] = True
        grown = np.asarray(Image.fromarray(box.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        edge = grown & ~box
        if not edge.any() or paint[y0:y1, x0:x1][edge].mean() < 0.85:
            continue
        pale = np.median(fv[pix]) > 0.62 and np.median(fs[pix]) < 0.3
        if len(pix) <= speck or pale:
            out.ravel()[pix] = True
    return out


def uv_cover(parts, size):
    """Atlas pixels drawn on the wheels and lamps, which keep their own drawn colours instead of becoming paint."""
    im = Image.new('L', (size, size), 0)
    d = ImageDraw.Draw(im)
    for name, mesh, _ in parts:
        if name == 'body':
            continue
        for g in mesh.groups.values():
            for i, (uv, tri) in enumerate(zip(g['uv'], g['tri'])):
                for t in _local(tri, g, i):
                    d.polygon([tuple(c) for c in (uv[t] * size)], fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(3))) > 0


def upper_fill(f, atlas):
    """Atlas pixels in the stretched fill above each drawn view (outside the outline, upper 60% of the slot).
    Roofs, hoods and pillars sample it; it carries smears of the drawing's pale edge light and window glare."""
    out = np.zeros((atlas.size, atlas.size), bool)
    for slot, m in (('front', f.mf), ('side', f.ms), ('back', f.mb)):
        dx0, dy0, dx1, dy1 = atlas.slots[slot]['dest']
        core = vehicle.fill_holes(m)
        core = np.asarray(Image.fromarray(core.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))
                          .resize((dx1 - dx0, dy1 - dy0), Image.NEAREST)) > 0
        fan = ~core
        fan[int((dy1 - dy0) * 0.6):] = False
        out[dy0:dy1, dx0:dx1] = fan
    return out


def clean_texture(img, side_box, keep=0.7, r=8, own=None, fill=None):
    """img: RGBA atlas. The body paint becomes one even colour carrying only the drawing's soft light and shade;
    everything else (glass, trim, grille, panel lines) is median-filtered, which removes specks and pencil grain
    but keeps edges. Returns (cleaned RGBA, paint mask, paint hue in degrees)."""
    a = np.asarray(img).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3]
    used = alpha > 0
    x0, y0, x1, y1 = side_box
    side = np.zeros_like(used)
    side[y0:y1, x0:x1] = True
    hue = paint_hue(rgb, used & side)
    h, s, v = _hsv_img(rgb)
    dh = np.minimum(np.abs(h - hue), 1 - np.abs(h - hue))
    m = used & (dh < 0.07) & (s > 0.2) & (v > 0.18)
    # warm paints (orange, red, brown) share their hue with tyres, shadows and wood-brown trim, so also keep
    # only pixels near the paint's own strength and lightness
    s0, v0 = float(np.median(s[m & side])), float(np.median(v[m & side]))
    free = used if own is None else used & ~own
    m &= free & (v > 0.6 * v0)
    # the drawings' second colour: the pale beige band and bumpers. When the paint is warm (orange, red) the two
    # colours sit close in hue, so each pixel goes to whichever drawn colour it is nearer to, smoothed so the
    # band keeps a clean edge instead of a patchwork. Cool paints (blue, green) are already apart by hue.
    sec, cols = None, (None, None)
    beige = side & free & (h > 20 / 360) & (h < 40 / 360) & (s > 0.2) & (s < 0.45) & (v > 0.75)
    if beige.sum() > 0.05 * max((m & side).sum(), 1):
        h2 = float(np.median(h[beige]))
        warm = min(abs(h2 - hue), 1 - abs(h2 - hue)) < 0.1
    else:
        warm = False
    if warm:
        c1 = np.median(rgb[m & side & (s > 0.75 * s0)], 0)
        c2 = np.median(rgb[beige], 0)
        d2 = np.minimum(np.abs(h - h2), 1 - np.abs(h - h2))
        cand = free & (v > 0.55) & (s > 0.12) & ((dh < 0.07) | (d2 < 0.06))
        n1 = np.linalg.norm((rgb - c1) / np.maximum(c1, 1) * 255, axis=-1)
        n2 = np.linalg.norm((rgb - c2) / np.maximum(c2, 1) * 255, axis=-1)
        cand &= np.minimum(n1, n2) < 110
        # the paint's own highlights turn paler but keep its hue, so hue decides first and strength second
        sp, sb = float(np.median(s[m & side & (s > 0.75 * s0)])), float(np.median(s[beige]))
        hb = (hue + h2) / 2
        bey = (np.minimum(np.abs(h - h2), 1 - np.abs(h - h2)) < np.minimum(np.abs(h - hue), 1 - np.abs(h - hue))) \
            & (s < (sp + sb) / 2)
        is_paint = (~bey & cand).astype(np.float32)
        frac = _blur(is_paint, 5) / np.maximum(_blur(cand.astype(np.float32), 5), 1e-3)
        m, sec = cand & (frac > 0.5), cand & (frac <= 0.5)
        # the paint's deeper shade (below the belt line, inside the wheel arches) keeps its hue: still paint
        m |= free & ~sec & (dh < 0.07) & (s > 0.3) & (v > 0.4)
        cols = (c1, c2)
    else:
        # cool paints: their pale shine marks keep the paint's hue, and are lighter than any glass
        shine = free & (dh < 0.07) & (s > 0.12) & (v > max(0.62, 1.15 * v0))
        m = (m & (s > 0.75 * s0) & (dh < 0.045)) | shine

    def tidy(mask):
        mi = Image.fromarray(mask.astype(np.uint8) * 255)
        mi = mi.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
        return (np.asarray(mi) > 0) & free

    if fill is not None:
        # in the stretched fill, pale smears, lamp colour run-off and anything near the paint's hue are paint;
        # only dark glass and tyre run-off stays
        m |= fill & free & ~(sec if sec is not None else np.zeros_like(m)) & (v > 0.45)
    # tidy the paint outline: fill pinholes, drop lone specks
    m = tidy(m)
    m |= small_islands(~m & used, m, h, s, v)
    med = np.asarray(img.convert('RGB').filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    res = med.copy()
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)

    def flatten(mask, col=None):
        if col is None:
            col = np.median(rgb[mask & side], 0)
        # the drawings are lit from the front and above, so the body side reads a shade darker than the paint
        # itself: lift the base colour to the side's lighter half
        col = col * min(float(np.percentile(lum[mask & side], 70)) / max(float(col @ np.array([0.3, 0.59, 0.11])), 1.0), 1.2)
        mf = mask.astype(np.float32)
        sl = _blur(lum * mf, r) / np.maximum(_blur(mf, r), 1e-3)
        base = max(float(np.median(lum[mask & side])), 1.0)
        ratio = 1 + keep * (np.clip(sl / base, 0.7, 1.25) - 1)
        res[mask] = np.clip(col[None] * ratio[mask][:, None], 0, 255)

    flatten(m, cols[0])
    if sec is not None:
        sec = tidy(sec) & ~m
        if (sec & side).sum() > 50:
            flatten(sec, cols[1])
    out = np.concatenate([res, alpha[..., None]], -1).astype(np.uint8)
    return Image.fromarray(out, 'RGBA'), m, round(hue * 360, 1)


# ------------------------------------------------------------ materials ----

def split_body(mesh, tex, paint, glass_y, size):
    """Re-file the body's faces by what their texture shows: paint, glass (dark grey on the window band) or trim."""
    out = Mesh()
    rgb = np.asarray(tex.convert('RGB')).astype(np.float32)
    h_, s_, v_ = _hsv_img(rgb)
    H, W = paint.shape
    for mname, g in mesh.groups.items():
        for i, (pos, nrm, uv, tri) in enumerate(zip(g['pos'], g['nrm'], g['uv'], g['tri'])):
            tri = _local(tri, g, i)
            uvc = uv[tri].mean(1)
            px = np.clip((uvc[:, 0] * size).astype(int), 0, W - 1)
            py = np.clip((uvc[:, 1] * size).astype(int), 0, H - 1)
            # vote over a small patch round the centroid, so one stray pixel doesn't decide
            pv, sv, vv = [], [], []
            for dx, dy in ((0, 0), (-2, 0), (2, 0), (0, -2), (0, 2)):
                yy, xx = np.clip(py + dy, 0, H - 1), np.clip(px + dx, 0, W - 1)
                pv.append(paint[yy, xx]); sv.append(s_[yy, xx]); vv.append(v_[yy, xx])
            pv, sv, vv = np.mean(pv, 0), np.median(sv, 0), np.median(vv, 0)
            cy = pos[tri].mean(1)[:, 1]
            cls = np.where(pv >= 0.5, 'paint_body',
                           np.where((cy >= glass_y[0] - 0.04) & (cy <= glass_y[1] + 0.06) & (vv < 0.6) & (sv < 0.45), 'glass', 'trim'))
            for name in ('paint_body', 'glass', 'trim'):
                sel = tri[cls == name]
                if len(sel):
                    out.add(name, pos, nrm, uv, sel)
    return out


def split_wheel(mesh):
    """cyl_x adds the tread first, then the two side discs: tread -> tyre, discs -> rim (both never take paint)."""
    out = Mesh()
    for mname, g in mesh.groups.items():
        for i, (pos, nrm, uv, tri) in enumerate(zip(g['pos'], g['nrm'], g['uv'], g['tri'])):
            out.add('tyre' if i == 0 else 'rim', pos, nrm, uv, _local(tri, g, i))
    return out


def _local(tri, g, i):
    """Mesh.add stores indices offset by the vertices added before; take that offset off again."""
    off = sum(len(p) for p in g['pos'][:i])
    return tri - off


def relocal(mesh):
    """Copy of a Mesh with each chunk's triangle indices local to its own vertex arrays."""
    out = Mesh()
    for mname, g in mesh.groups.items():
        for i, (pos, nrm, uv, tri) in enumerate(zip(g['pos'], g['nrm'], g['uv'], g['tri'])):
            out.add(mname, pos, nrm, uv, _local(tri, g, i))
    return out


# ------------------------------------------------------------ build ----

def build3(vid):
    f, p, atlas, parts = vehicle.build(vid, v3=True)
    img = atlas.render()
    clean, paint, hue = clean_texture(img, atlas.slots['side']['dest'], own=uv_cover(parts, atlas.size),
                                     fill=upper_fill(f, atlas))
    wins = [b['bounds']['y'] for b in f.d['parts'] if 'window' in b['name'] or 'windshield' in b['name']]
    glass_y = (min(w[0] for w in wins), max(w[1] for w in wins)) if wins else (f.H * 0.6, f.H)
    final = []
    for name, mesh, t in parts:
        if name == 'body':
            mesh = split_body(mesh, clean, paint, glass_y, atlas.size)
        elif name.startswith('wheel_'):
            mesh = split_wheel(mesh)
        else:
            mesh = relocal(mesh)
        final.append((name, mesh, t))
    return f, final, clean, hue, paint


def save(vid, out):
    f, parts, tex, hue, _ = build3(vid)
    zwb = (f.axles[0] + f.axles[1]) / 2
    final = []
    for name, mesh, t in parts:
        if name.startswith('wheel_'):
            final.append((name, mesh, (t[0], t[1], t[2] - zwb)))
        else:
            vehicle.offset_mesh(mesh, (0, 0, -zwb))
            final.append((name, mesh, (0, 0, 0)))
    path = os.path.join(out, vid + '.glb')
    info = write_glb_nodes(path, final, tex, 'lifeucate_' + vid + '_v3',
                           {'source': 'lifeucate/paint/refs/%s-views.png' % vid, 'method': 'lifeucate/paint/vehicle3.py'},
                           mat_extras={'paint_body': {'paintHue': hue}})
    lo = np.min([np.concatenate([np.concatenate(g['pos']) for g in m.groups.values()]).min(0) + np.array(t) for _, m, t in final], 0)
    hi = np.max([np.concatenate([np.concatenate(g['pos']) for g in m.groups.values()]).max(0) + np.array(t) for _, m, t in final], 0)
    info['size'] = [round(float(v), 2) for v in hi - lo]
    info['nodes'] = [n for n, _, _ in final]
    info['materials'] = sorted({k for _, m, _ in final for k in m.groups})
    info['paintHue'] = hue
    return info


if __name__ == '__main__':
    vid = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    print(vid, json.dumps(save(vid, out)))
