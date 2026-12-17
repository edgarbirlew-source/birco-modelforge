"""Second pass on four street props after Edgar's review of v1 (Dec 17): v2 of the tree, bench, trash bin and hydrant.

His notes on v1: the tree's leaves were painted on balls, the bench needed a lot of cleanup, the trash bin's painted lines
were off and wiggly, and the hydrant's paint lines needed cleaning up. The drawings are small (a bin is about 80 pixels
wide), so paint projected from them blurs and wanders. Here the shapes still come from the approved drawings (outline,
measured part heights, colours), but the lines are geometry and the paint is flat colour sampled from the drawing:
- trash bin and hydrant: turned from the drawing's measured profile, ribs and bands cut into the surface, so every line
  is straight; colours are the drawing's own (median of each part).
- bench: the cast-iron end frames are the drawing's side outline, traced at four times the resolution and smoothed,
  in the drawing's iron colour; slats are wood boards with the drawing's two wood tones.
- tree: real leaves: clusters of leaf cards (drawn leaves on a cut-out texture) over a dark inner canopy, on the v1
  trunk and boughs. Greens sampled from the drawing's canopy.

Same world as props.py: Y up, +Z front, 1 unit = 1 m, origin on the ground at the footprint centre.
Run: python3 props2.py <id> <out dir>      ids: tree bench trash-bin fire-hydrant
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge import Atlas, Mesh, _norm, write_glb_nodes
from props import (Fit, SHEET, THREE_Q, COLS, PAINT, TREE_LOBES, BENCH_SLATS, contour_loops, simplify_loop,
                   sphere_mesh, lathe_mesh, outward, rot_x, box_mesh, bin_handle)
from vehicle import nearest_map, SnapPainter, emit_split

HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------- colours ----

def sample(f, view, y0, y1, half=None, core=3):
    """Median colour of the drawn pixels of a view between heights y0 and y1 (m), optionally within |x| < half."""
    x0, by0, x1, by1 = f.box[view]
    vw = f.views[view]
    m = np.asarray(Image.fromarray(f.mask[view].astype(np.uint8) * 255).filter(ImageFilter.MinFilter(core))) > 0
    arr = np.asarray(f.sheet)[by0:by1, x0:x1].astype(np.float32)
    rows = np.arange(by0, by1)
    yw = (vw.v0 - rows) / vw.sv
    sel = m & ((yw >= y0) & (yw <= y1))[:, None]
    if half is not None:
        cols = np.arange(x0, x1)
        xw = (cols - vw.u0) / vw.su
        sel &= (np.abs(xw) <= half)[None, :]
    return np.median(arr[sel], 0) if sel.any() else np.array([128, 128, 128.0])


class Swatches:
    """Flat colours and short gradients packed in one small image; uv() points a vertex at a colour."""

    def __init__(self, w=256, h=256):
        self.img = Image.new('RGBA', (w, h), (0, 0, 0, 255))
        self.d = ImageDraw.Draw(self.img)
        self.n = 0
        self.slots = {}

    def add(self, name, c0, c1=None):
        """A 16-pixel-tall strip: flat c0, or a gradient from c0 (left) to c1 (right)."""
        y = self.n * 16
        self.n += 1
        W = self.img.width
        c1 = c0 if c1 is None else c1
        for x in range(W):
            t = x / (W - 1)
            c = tuple(int(round((1 - t) * a + t * b)) for a, b in zip(c0, c1))
            self.d.line([(x, y), (x, y + 15)], fill=c + (255,))
        self.slots[name] = y + 8

    def pix(self, name, t):
        """Pixel coords of a point t (0..1) along strip name."""
        t = np.clip(np.asarray(t, float), 0, 1)
        return np.stack([4 + t * (self.img.width - 9), np.full(t.shape, float(self.slots[name]))], -1)


def smooth_normals(P, F):
    n = np.zeros_like(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for i in range(3):
        np.add.at(n, F[:, i], fn)
    return _norm(n)


def turned(rows, seg, groove=None, phase=0.0):
    """A turned solid, band by band: rows = [(y, r, ribbed, tag), ...] bottom to top. Each band (rows i..i+1) gets its
    own vertices, smooth round the axis and sharp at every step. groove(theta) -> 0..1 cut depth fraction on ribbed rows.
    Returns a list of (tag of the lower row, P, F, groove value per vertex)."""
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False) + phase
    g = groove(th) if groove is not None else np.zeros(seg)
    out = []
    for (ya, ra, riba, tag), (yb, rb, ribb, _) in zip(rows[:-1], rows[1:]):
        P, G = [], []
        for y, r, rib in ((ya, ra, riba), (yb, rb, ribb)):
            rr = r * (1 - rib * g) if rib else np.full(seg, r)
            P.append(np.stack([rr * np.sin(th), np.full(seg, y), rr * np.cos(th)], -1))
            G.append(g if rib else np.zeros(seg))
        P = np.concatenate(P)
        F = []
        for j in range(seg):
            a, b = j, (j + 1) % seg
            F += [(a, a + seg, b + seg), (a, b + seg, b)]
        F = np.array(F)
        F = outward(P, F, lambda c: np.stack([np.zeros(len(c)), c[:, 1], np.zeros(len(c))], -1))
        out.append((tag, P, F, np.concatenate(G)))
    return out


def cap(y, r, seg, up=True, phase=0.0):
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False) + phase
    P = np.concatenate([[[0, y, 0]], np.stack([r * np.sin(th), np.full(seg, y), r * np.cos(th)], -1)])
    F = np.array([(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)])
    want = 1 if up else -1
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    bad = fn[:, 1] * want < 0
    F[bad] = F[bad][:, [0, 2, 1]]
    return P, F


def cylinder(c, axis, r, a, b, seg):
    """Side of a cylinder along axis 'x' or 'z' from a to b (signed offsets from c), plus the far end cap."""
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    u, v = r * np.cos(th), r * np.sin(th)
    def pt(t):
        if axis == 'x':
            return np.stack([np.full(seg, c[0] + t), c[1] + v, c[2] + u], -1)
        return np.stack([c[0] + u, c[1] + v, np.full(seg, c[2] + t)], -1)
    P = np.concatenate([pt(a), pt(b)])
    F = []
    for j in range(seg):
        k = (j + 1) % seg
        F += [(j, k, seg + k), (j, seg + k, seg + j)]
    ax = np.array([1.0, 0, 0]) if axis == 'x' else np.array([0, 0, 1.0])
    centre_fn = lambda q: np.array(c) + np.outer((q - np.array(c)) @ ax, ax)
    side = (P, outward(P, np.array(F), centre_fn))
    end = np.concatenate([[np.array(c) + ax * b], pt(b)])
    Fe = np.array([(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)])
    fn = np.cross(end[Fe[:, 1]] - end[Fe[:, 0]], end[Fe[:, 2]] - end[Fe[:, 0]])
    bad = (fn @ ax) * np.sign(b - a) < 0
    Fe[bad] = Fe[bad][:, [0, 2, 1]]
    return side, (end, Fe)


class FlatPainter:
    """Puts flat or graded swatch colours on meshes."""

    def __init__(self, atlas, sw):
        self.atlas, self.sw, self.mesh = atlas, sw, Mesh()

    def add(self, mat, P, F, strip, t=0.5, smooth=True):
        N = smooth_normals(P, F) if smooth else None
        if not smooth:  # flat shading: one vertex per corner
            if np.ndim(t):
                t = np.asarray(t)[F.ravel()]
            P = P[F].reshape(-1, 3)
            F = np.arange(len(P)).reshape(-1, 3)
            fn = _norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]))
            N = np.repeat(fn, 3, 0)
        tt = np.broadcast_to(np.asarray(t, float), (len(P),))
        uv = self.atlas.uv('sw', self.sw.pix(strip, tt))
        self.mesh.add(mat, P, N, uv, F)


def swatch_atlas(sw, size=256):
    at = Atlas(size)
    at.add('sw', sw.img, (0, 0, sw.img.width, sw.img.height), (0, 0, size, size))
    return at


def shade(c, k):
    return tuple(int(np.clip(v * k, 0, 255)) for v in c)


# ------------------------------------------------------------ trash bin ----

def build_bin(f):
    parts = {q['name']: q['bounds'] for q in f.d['parts']}
    body_c = tuple(int(v) for v in sample(f, 'front', 0.2, 0.6, half=0.2))
    lid_c = tuple(int(v) for v in sample(f, 'front', 0.83, 0.9, half=0.25))
    sw = Swatches()
    sw.add('body', shade(body_c, 0.55), body_c)   # left end: inside of a rib groove
    sw.add('lid', lid_c)
    sw.add('band', shade(body_c, 1.08))
    at = swatch_atlas(sw)
    p = FlatPainter(at, sw)
    # radii from the drawing: the narrower of front and side, at each part's middle
    R = lambda y: min(f.half('front', y), f.half('side', y))
    rb = R(0.07)
    r0, r1 = R(0.16), R(0.60)          # the body flares out a little towards the top
    band = parts['reinforcing band']['y']
    lid = parts['lid']['y']
    rl = f.d['overall']['lid_diameter'] / 2
    rbody = lambda y: r0 + (r1 - r0) * (y - 0.16) / (0.60 - 0.16)
    rows = [
        (0.0, rb - 0.012, 0, 'band'), (0.012, rb, 0, 'band'), (0.125, rb, 0, 'band'),
        (0.136, rbody(0.136) - 0.004, 1, 'body'),
        (band[0] - 0.004, rbody(band[0]), 1, 'band'),
        (band[0] + 0.006, rbody(band[0]) + 0.012, 0, 'band'), (band[1] - 0.006, rbody(band[1]) + 0.012, 0, 'band'),
        (band[1] + 0.004, rbody(band[1]), 1, 'body'),
        (lid[0] - 0.004, rbody(lid[0]), 1, 'lid'),
        (lid[0], rl - 0.006, 0, 'lid'), (lid[0] + 0.012, rl, 0, 'lid'), (lid[1] - 0.03, rl, 0, 'lid'),
        (lid[1] - 0.01, rl - 0.03, 0, 'lid'), (lid[1], rl * 0.62, 0, 'lid'),
    ]
    nrib = 13
    seg = nrib * 4
    groove = lambda th: np.maximum(0, np.cos(nrib * th)) ** 6   # 1 on the groove line, 0 on the panels
    amp = 0.045
    rows = [(y, r, amp if rib else 0, tag) for y, r, rib, tag in rows]
    for tag, P, F, G in turned(rows, seg, groove):
        if tag == 'body':
            p.add('paint', P, F, 'body', 1 - G)
        else:
            p.add('paint', P, F, tag)
    Pc, Fc = cap(lid[1], rl * 0.62, seg)
    p.add('paint', Pc, Fc, 'lid')
    for Ph, Fh in bin_handle(f):
        p.add('paint', Ph, Fh, 'lid', smooth=False)
    return p, at


# ------------------------------------------------------------- hydrant ----

def build_hydrant(f):
    parts = {q['name']: q['bounds'] for q in f.d['parts']}
    red = tuple(int(v) for v in sample(f, 'front', 0.15, 0.27, half=0.06))
    sw = Swatches()
    sw.add('red', red)
    sw.add('dark', shade(red, 0.82))
    at = swatch_atlas(sw)
    p = FlatPainter(at, sw)
    b, br, fl, dm, bn, tc = (parts[k]['y'] for k in ('base', 'barrel', 'flange', 'dome', 'bonnet', 'top cap'))
    rb = f.d['overall']['base_diameter'] / 2
    rr = f.d['overall']['barrel_diameter'] / 2
    rf = f.d['overall']['flange_diameter'] / 2
    rd = (parts['dome']['x'][1] - parts['dome']['x'][0]) / 2
    rn = (parts['bonnet']['x'][1] - parts['bonnet']['x'][0]) / 2
    rt = (parts['top cap']['x'][1] - parts['top cap']['x'][0]) / 2
    rows = [(0.0, rb, 0, 'red'), (b[1] - 0.03, rb, 0, 'red'), (b[1] - 0.008, rb - 0.02, 0, 'red'),
            (b[1], rr + 0.006, 0, 'red'), (b[1] + 0.012, rr, 0, 'red'),
            (br[1] - 0.012, rr, 0, 'red'), (br[1], rf - 0.01, 0, 'red'), (br[1] + 0.008, rf, 0, 'red'),
            (fl[1] - 0.008, rf, 0, 'red'), (fl[1], rf - 0.012, 0, 'red'), (fl[1] + 0.002, rd, 0, 'red')]
    # the dome: a quarter-round from the dome's radius down to the bonnet
    for a in np.linspace(0.25, 1.0, 4) * np.pi / 2:
        rows.append((dm[0] + (dm[1] - dm[0]) * np.sin(a), rn + (rd - rn) * np.cos(a), 0, 'red'))
    rows += [(bn[0] + 0.003, rn, 0, 'dark'), (bn[1], rn, 0, 'dark'), (tc[0] + 0.002, rt, 0, 'dark'),
             (tc[1] - 0.006, rt, 0, 'dark'), (tc[1], rt * 0.6, 0, 'dark')]
    rows = [(y, r, rib, tag) for y, r, rib, tag in rows]
    seg = 24
    for tag, P, F, G in turned(rows, seg):
        p.add('paint', P, F, tag)
    Pc, Fc = cap(tc[1], rt * 0.6, seg)
    p.add('paint', Pc, Fc, 'dark')
    # side nozzle caps (left and right) and the front port, each a cylinder with a five-sided nut
    sn, fp = parts['side nozzle cap'], parts['front port']
    yc = (sn['y'][0] + sn['y'][1]) / 2
    r = (sn['y'][1] - sn['y'][0]) / 2
    xo = -sn['x'][0]
    for s in (1, -1):
        (P1, F1), (P2, F2) = cylinder((0, yc, 0), 'x', r * 0.92, s * (rr - 0.01), s * (xo - 0.03), 16)
        p.add('paint', P1, F1, 'red')
        p.add('paint', P2, F2, 'red')
        (P3, F3), (P4, F4) = cylinder((0, yc, 0), 'x', r * 0.5, s * (xo - 0.03), s * xo, 5)
        p.add('paint', P3, F3, 'dark', smooth=False)
        p.add('paint', P4, F4, 'dark', smooth=False)
    yc = (fp['y'][0] + fp['y'][1]) / 2
    r = (fp['y'][1] - fp['y'][0]) / 2
    zf = float(np.clip(f.half('side', yc) * 2 - f.half('side', yc + r * 1.6), 0.16, 0.24))
    (P1, F1), (P2, F2) = cylinder((0, yc, 0), 'z', r * 0.9, rr - 0.01, zf - 0.03, 18)
    p.add('paint', P1, F1, 'red')
    p.add('paint', P2, F2, 'red')
    (P3, F3), (P4, F4) = cylinder((0, yc, 0), 'z', r * 0.42, zf - 0.03, zf, 5)
    p.add('paint', P3, F3, 'dark', smooth=False)
    p.add('paint', P4, F4, 'dark', smooth=False)
    return p, at


# --------------------------------------------------------------- bench ----

def build_bench(f):
    s = f.views['side']
    x0, y0, x1, y1 = f.box['side']
    # only the cast iron: dark, unsaturated pixels inside the side outline (the slat ends are wood and are left out)
    crop = np.asarray(f.sheet.convert('RGB').crop((x0, y0, x1, y1))).astype(np.float32)
    lum = crop @ np.array([0.3, 0.59, 0.11])
    sat = crop.max(-1) - crop.min(-1)
    m = f.mask['side'] & (lum < 105) & (sat < 45)
    mi = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    m = np.asarray(mi) > 0
    K = 4
    # the side outline at four times the drawing's resolution, smoothed, so the iron frame has clean curves
    big = Image.fromarray(m.astype(np.uint8) * 255).resize((m.shape[1] * K, m.shape[0] * K), Image.BILINEAR)
    big = np.asarray(big.filter(ImageFilter.GaussianBlur(K * 1.3))) > 127
    iron = tuple(int(v) for v in sample(f, 'side', 0.05, 0.35, core=3))
    wood = tuple(int(v) for v in sample(f, 'front', 0.44, 0.50, half=0.5))
    wood_dk = tuple(int(v) for v in sample(f, 'back', 0.6, 0.95, half=0.5))
    sw = Swatches()
    sw.add('iron', iron)
    sw.add('wood', shade(wood, 0.9), shade(wood, 1.06))
    sw.add('wood_end', shade(wood_dk, 0.85))
    # one 1024 texture: the frame cut-out (iron colour, alpha = the smoothed outline) beside the swatches
    hh, ww = big.shape
    frame_img = Image.new('RGBA', (ww, hh), iron + (255,))
    frame_img.putalpha(Image.fromarray(big.astype(np.uint8) * 255))
    def smooth_loop(L, w=11):
        # a moving average round the closed outline takes out the drawing's pixel wobble
        L = np.asarray(L, float)
        if len(L) < 3 * w:
            return L
        k = np.ones(w) / w
        ext = np.concatenate([L[-w:], L, L[:w]])
        return np.stack([np.convolve(ext[:, i], k, 'same')[w:-w] for i in range(2)], -1)
    loops = [simplify_loop(smooth_loop(l), 1.2) for l in contour_loops(big) if len(l) > 24]
    # redraw the cut-out from the smoothed outlines, so the faces and the walls meet exactly
    acc = np.zeros(big.shape, bool)
    for L in loops:
        if len(L) < 3:
            continue
        li = Image.new('L', (big.shape[1], big.shape[0]), 0)
        ImageDraw.Draw(li).polygon([tuple(q) for q in L], fill=255)
        acc ^= np.asarray(li) > 0
    frame_img.putalpha(Image.fromarray(acc.astype(np.uint8) * 255))
    at = Atlas(1024)
    k = min(760 / ww, 1024 / hh)
    at.add('frame', frame_img, (0, 0, ww, hh), (0, 0, int(ww * k), int(hh * k)))
    at.add('sw', sw.img, (0, 0, 256, 256), (768, 0, 1024, 256))
    p = FlatPainter(at, sw)
    frame = [q for q in f.d['parts'] if q['name'] == 'end frame'][0]['bounds']
    # a cast-iron end is a plate about 6 cm thick, set flush with the bench's outer edge
    xo = -frame['x'][0] - 0.02
    xi = xo - 0.06
    loops = [l for l in loops if len(l) >= 3]
    zl, zr = (s.u0 - x0) / s.su, (s.u0 - x1) / s.su
    yt, yb = (s.v0 - y0) / s.sv, (s.v0 - y1) / s.sv
    for sx in (1, -1):
        a, b = sx * xi, sx * xo
        for face in (a, b):
            Q = np.array([[face, yb, zl], [face, yb, zr], [face, yt, zr], [face, yt, zl]])
            n = np.array([[1.0 if face == max(a, b) else -1.0, 0, 0]] * 4)
            T = np.array([(0, 1, 2), (0, 2, 3)])
            pix = np.stack([(s.u0 - Q[:, 2] * s.su - x0) * K, (s.v0 - Q[:, 1] * s.sv - y0) * K], -1)
            p.mesh.add('cutout', Q, n, at.uv('frame', pix), T)
        for L in loops:
            z = (s.u0 - (L[:, 0] / K + x0)) / s.su
            y = (s.v0 - (L[:, 1] / K + y0)) / s.sv
            k_ = len(L)
            P = np.concatenate([np.stack([np.full(k_, a), y, z], -1), np.stack([np.full(k_, b), y, z], -1)])
            F = []
            for j in range(k_):
                j2 = (j + 1) % k_
                F += [(j, j2, k_ + j2), (j, k_ + j2, k_ + j)]
            F = np.array(F)
            e = np.stack([np.zeros(k_), np.roll(y, -1) - y, np.roll(z, -1) - z], -1)
            want = np.repeat(np.cross(e, np.array([1.0, 0, 0])), 2, 0)
            fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
            bad = (fn * want).sum(-1) < 0
            F[bad] = F[bad][:, [0, 2, 1]]
            p.add('paint', P, F, 'iron', smooth=False)
    # wooden slats: boards with slightly rounded long edges (an octagon section), lit end to end
    sl = BENCH_SLATS
    half = xi - 0.005
    for (zc, yc, ang, dep) in sl['seat'] + sl['back']:
        t, d = sl['thick'] / 2, dep / 2
        c = 0.35 * t
        sec = np.array([(-d + c, -t), (d - c, -t), (d, -t + c), (d, t - c), (d - c, t), (-d + c, t), (-d, t - c), (-d, -t + c)])
        R = rot_x(ang)
        ring = lambda x: (np.stack([np.full(8, x), sec[:, 1], sec[:, 0]], -1) @ R.T) + np.array([0, yc, zc])
        P = np.concatenate([ring(-half), ring(half)])
        F = []
        for j in range(8):
            k2 = (j + 1) % 8
            F += [(j, k2, 8 + k2), (j, 8 + k2, 8 + j)]
        F = outward(P, np.array(F), lambda q: np.stack([q[:, 0], np.full(len(q), yc), np.full(len(q), zc)], -1))
        # grain shade along the board's length so it doesn't read as plastic
        tt = 0.5 + 0.5 * np.sin(np.concatenate([np.full(8, -1.0), np.full(8, 1.0)]) * 0.8 + zc * 9)
        p.add('paint', P, F, 'wood', tt, smooth=False)
        for xe in (-half, half):
            Pe = np.concatenate([[R @ np.array([0, 0, 0]) + np.array([xe, yc, zc])], ring(xe)])
            Fe = np.array([(0, 1 + j, 1 + (j + 1) % 8) for j in range(8)])
            fn = np.cross(Pe[Fe[:, 1]] - Pe[Fe[:, 0]], Pe[Fe[:, 2]] - Pe[Fe[:, 0]])
            bad = fn[:, 0] * np.sign(xe) < 0
            Fe[bad] = Fe[bad][:, [0, 2, 1]]
            p.add('paint', Pe, Fe, 'wood_end', smooth=False)
    return p, at


# ---------------------------------------------------------------- tree ----

def leaf_cluster(greens, size=512, seed=3):
    """A cut-out texture of drawn leaves: pointed ovals with a midrib, overlapping, darker ones underneath."""
    S = size * 2
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    n = 26
    for i in range(n):
        depth = i / (n - 1)                       # later leaves sit on top and are lighter
        ang = rng.uniform(0, 2 * np.pi)
        rad = rng.uniform(0.04, 0.30) * S
        cx, cy = S / 2 + rad * np.cos(ang), S / 2 + rad * np.sin(ang)
        L = rng.uniform(0.20, 0.27) * S
        W = L * rng.uniform(0.36, 0.46)
        rot = ang + rng.uniform(-0.6, 0.6)
        t = np.linspace(0, 1, 24)
        w = W / 2 * np.sin(np.pi * t) ** 0.75
        outline = np.concatenate([np.stack([t * L, w], -1), np.stack([t[::-1] * L, -w[::-1]], -1)]) - [L * 0.5, 0]
        Rm = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]])
        pts = outline @ Rm.T + [cx, cy]
        g = greens[min(len(greens) - 1, int(depth * len(greens)))]
        g = tuple(int(np.clip(v * rng.uniform(0.93, 1.07), 0, 255)) for v in g)
        d.polygon([tuple(q) for q in pts], fill=g + (255,))
        rib = np.array([[-L * 0.45, 0], [L * 0.45, 0]]) @ Rm.T + [cx, cy]
        d.line([tuple(q) for q in rib], fill=shade(g, 0.72) + (255,), width=max(2, S // 220))
    return img.resize((size, size), Image.LANCZOS)


def build_tree(f):
    o = f.d['overall']
    cb = o['canopy_bottom_height_y']
    # greens from the drawing's canopy: shadowed, mid and lit
    x0, y0, x1, y1 = f.box['front']
    vw = f.views['front']
    arr = np.asarray(f.sheet)[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32)
    rows = np.repeat(np.arange(y0, y1), x1 - x0)
    yw = (vw.v0 - rows) / vw.sv
    sel = f.mask['front'].ravel() & (yw > cb + 0.3)
    g = arr[sel]
    lum = g @ np.array([0.3, 0.59, 0.11])
    qs = [np.median(g[(lum >= np.quantile(lum, a)) & (lum <= np.quantile(lum, b))], 0) for a, b in
          ((0.05, 0.25), (0.3, 0.5), (0.5, 0.7), (0.72, 0.9), (0.9, 0.99))]
    greens = [tuple(int(v) for v in q) for q in qs]
    leaf = leaf_cluster(greens[1:])
    sw = Swatches()
    sw.add('inner', greens[1], greens[2])
    # the trunk keeps v1's paint, baked from the drawing's front view
    fcrop = np.asarray(f.sheet.convert('RGBA').crop(f.box['front'])).copy()
    core = np.asarray(Image.fromarray(f.mask['front'].astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 0
    near = nearest_map(core)
    fcrop[..., :3] = fcrop[near[..., 0], near[..., 1], :3]
    img = Image.new('RGBA', f.sheet.size, (0, 0, 0, 0))
    img.paste(Image.fromarray(fcrop), (x0, y0))
    at = Atlas(1024)
    k = min(500 / (x1 - x0), 1024 / (y1 - y0))
    at.add('front', img, (x0, y0, x1, y1), (0, 0, int((x1 - x0) * k), int((y1 - y0) * k)))
    at.add('leaf', leaf, (0, 0, 512, 512), (512, 0, 1024, 512))
    at.add('sw', sw.img, (0, 0, 256, 256), (512, 512, 768, 768))
    p = SnapPainter(at, f.views, {'front': (y0, x0, y1 - y0, x1 - x0)})
    fp = FlatPainter(at, sw)
    fp.mesh = p.mesh
    # inner canopy: coarse spheres in leaf green under the leaf cards, so you never see through the leaves
    D, F = sphere_mesh(8, 6)
    rng = np.random.default_rng(11)
    mid = np.array([0, 4.6, 0])
    cards = []
    # the lobes, pulled 8% toward the canopy centre and 10% smaller so the leafy outline keeps the drawing's size,
    # plus a leafy core inside them, so the sky never shows through the middle of the crown
    lobes = [(mid + (np.array([x, y, z]) - mid) * 0.92, r * 0.9, True) for _, x, y, z, r, _ in TREE_LOBES]
    lobes.append((mid + np.array([0, 0.2, 0]), 1.45, False))
    for c, r, outer in lobes:
        P = c + D * r * 0.80
        t = np.clip(0.5 + 0.5 * D[:, 1] + 0.25 * (D @ _norm(c - mid)), 0, 1)
        fp.add('paint', P, F, 'inner', t)
        # leaf cards over the lobe's outer side: even spread (golden spiral), each tilted a little off the surface
        N = 80 if outer else 60
        i = np.arange(N) + 0.5
        phi = np.arccos(1 - 2 * i / N)
        th = np.pi * (1 + 5 ** 0.5) * i
        dirs = np.stack([np.sin(phi) * np.cos(th), np.cos(phi), np.sin(phi) * np.sin(th)], -1)
        out_w = _norm(c - mid + np.array([0, 0.6, 0]))
        if outer:
            dirs = dirs[(dirs @ out_w) > -0.35]   # the side facing the trunk is hidden by the other lobes
        for dv in dirs:
            jitter = _norm(dv + rng.normal(scale=0.2, size=3))
            ctr = c + dv * r * rng.uniform(0.84, 0.96)
            cards.append((ctr, jitter, dv, rng.uniform(0.40, 0.50) * r, rng.uniform(0, 2 * np.pi)))
    Pk, Nk, Uk, Fk = [], [], [], []
    for ctr, nrm, dv, s_, rot in cards:
        a = _norm(np.cross(nrm, [0, 1, 0]) if abs(nrm[1]) < 0.95 else np.cross(nrm, [1, 0, 0]))
        b = np.cross(nrm, a)
        ca, sa = np.cos(rot), np.sin(rot)
        a, b = ca * a + sa * b, -sa * a + ca * b
        q = np.array([ctr - a * s_ - b * s_, ctr + a * s_ - b * s_, ctr + a * s_ + b * s_, ctr - a * s_ + b * s_])
        k0 = len(Pk) * 4
        Pk.append(q)
        # light as the canopy volume, not the flat card: the normal points out from the lobe
        Nk.append(np.repeat(_norm(dv + np.array([0, 0.25, 0]))[None], 4, 0))
        Uk.append(at.uv('leaf', np.array([[0, 512], [512, 512], [512, 0], [0, 0]], float)))
        Fk += [(k0, k0 + 1, k0 + 2), (k0, k0 + 2, k0 + 3)]
    p.mesh.add('cutout', np.concatenate(Pk), np.concatenate(Nk), np.concatenate(Uk), np.array(Fk))
    # trunk, root flare and boughs: the v1 build, painted from the front view on every side
    v1_tree_trunk(f, p)
    return p, at


def v1_tree_trunk(f, p):
    """The trunk, root flare and boughs as props.build_tree makes them (its canopy left out)."""
    o = f.d['overall']
    cb = o['canopy_bottom_height_y']
    prof = f.profile(0.0, cb, tol=0.02)
    prof[:, 0] = np.minimum(prof[:, 0], np.where(prof[:, 1] > 1.0, 0.4, 1.05))
    prof = np.concatenate([prof, [[0.28, cb + 0.6]]])
    prof[0, 1] = 0.0
    seg = 15
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rt = 0.33
    g = 0.35 + 0.65 * np.maximum(0, np.cos(5 * th + 0.3)) ** 1.5
    Pt = []
    for r, y in prof:
        rr = r if r <= rt else rt + (r - rt) * g
        Pt += list(np.stack([rr * np.sin(th), np.full(seg, y), rr * np.cos(th)], -1))
    Pt = np.array(Pt)
    Ft = []
    for i in range(len(prof) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            Ft += [(a, b + seg, b), (a, a + seg, b + seg)]
    Ft = outward(Pt, np.array(Ft), lambda c: np.stack([np.zeros(len(c)), c[:, 1], np.zeros(len(c))], -1))
    bark = dict(PAINT, side='front', left='front', back='front')
    emit_split(p, 'paint', Pt, Ft, bark)
    for dx, dz in ((1, 0.2), (-1, 0.2), (0.25, -1), (-0.3, 0.9)):
        a = np.array([0, cb - 0.35, 0])
        b = np.array([dx * 1.15, cb + 0.75, dz * 1.0])
        L = np.linalg.norm(b - a)
        Pb, Fb = lathe_mesh([(0.13, 0), (0.06, L)], 7, caps=False)
        d = (b - a) / L
        up = np.array([0, 1, 0])
        ax = np.cross(up, d)
        s_, c = np.linalg.norm(ax), up @ d
        Km = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        R = np.eye(3) + Km + Km @ Km * ((1 - c) / (s_ * s_))
        Pb = Pb @ R.T + a
        Fb = outward(Pb, Fb, lambda q: a + np.outer((q - a) @ d, d))
        emit_split(p, 'paint', Pb, Fb, bark)


BUILD = {'trash-bin': build_bin, 'fire-hydrant': build_hydrant, 'bench': build_bench, 'tree': build_tree}


def save(pid, out):
    f = Fit(pid)
    p, atlas = BUILD[pid](f)
    name = 'lifeucate_' + pid.replace('-', '') + '_v2'
    path = os.path.join(out, pid + '.glb')
    info = write_glb_nodes(path, [(pid.replace('-', '_'), p.mesh, (0, 0, 0))], atlas.render(), name,
                           {'source': 'lifeucate/paint/refs/%s-views.png' % SHEET[pid], 'method': 'lifeucate/paint/props2.py'})
    pos = np.concatenate([np.concatenate(g['pos']) for g in p.mesh.groups.values()])
    info['size'] = [round(float(v), 2) for v in pos.max(0) - pos.min(0)]
    return info


if __name__ == '__main__':
    pid = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    print(pid, json.dumps(save(pid, out)))
