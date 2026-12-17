"""Street tree and street props fit to Grokbot's approved four-view drawings (front, three-quarter, side, back).

Round props (street lamp, trash bin, fire hydrant) are turned from the outline both the front and the side view allow,
with the hydrant's side nozzles and front port added as their own short cylinders. The bench is wooden slats placed on
the drawing's side view, held by cast-iron end frames cut out from that same view. The tree's canopy is the shape the
front and side outlines both allow, so the drawn lobes stay as bumps; the trunk and its root flare are turned from the
front view. Every face is painted from the view it faces, so the drawing's own colours land in place.

Sizes come from the measured dims files (lifeucate/paint/dims/<id>.json, copied from PR #730). World: Y up, +Z = front,
+X = the object's left (the right of the front-view image), 1 unit = 1 m, origin on the ground at the footprint centre.

Run: python3 props.py <id> <out dir>      ids: tree street-lamp bench trash-bin fire-hydrant
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

from forge import Atlas, View, Mesh, _norm, icosphere, write_glb_nodes
from vehicle import backdrop, nearest_map, SnapPainter, emit_split

HERE = os.path.dirname(os.path.abspath(__file__))

SHEET = {'tree': 'tree', 'street-lamp': 'props', 'bench': 'props', 'trash-bin': 'props', 'fire-hydrant': 'props'}
# three-quarter panel for the render check only: azimuth, elevation, origin pixel x/y
THREE_Q = {'tree': (35, 4, 483, 551), 'street-lamp': (35, 4, 487, 258), 'bench': (35, 8, 486, 400),
           'trash-bin': (35, 6, 484, 540), 'fire-hydrant': (35, 6, 481, 688)}
COLS = dict(front=(0, 330), three_quarter=(330, 640), side=(640, 950), back=(950, 1280))
PAINT = dict(front='front', back='back', side='side', left='side', top='front', bottom='front')


class Fit:
    """The measured outlines of one prop: a mask per view, cropped to the dims extents."""

    def __init__(self, pid):
        self.pid = pid
        self.d = json.load(open(os.path.join(HERE, 'dims', pid + '.json')))
        self.sheet = Image.open(os.path.join(HERE, 'refs', SHEET[pid] + '-views.png')).convert('RGB')
        arr = np.asarray(self.sheet)
        bg = backdrop(arr)
        diff = np.linalg.norm(arr.astype(np.float32) - bg, axis=-1)
        self.ex = self.d['view_px_extents']
        self.s = self.d['scale_px_per_m']
        self.box, self.mask, self.views = {}, {}, {}
        for v in ('front', 'side', 'back'):
            e = self.ex[v]
            x0, x1 = int(e['x0']) - 6, int(np.ceil(e['x1'])) + 7
            y0, y1 = int(e['top']) - 6, int(np.ceil(e['gy'])) + 2
            self.box[v] = (x0, y0, x1, y1)
            m = (diff[y0:y1, x0:x1] > 16).astype(np.uint8) * 255
            m = np.asarray(Image.fromarray(m).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))) > 0
            # keep only the drawn object: inside the measured extents, above the ground line (no cast shadow)
            cols = np.arange(x0, x1)
            rows = np.arange(y0, y1)
            m &= ((cols >= e['x0'] - 1) & (cols <= e['x1'] + 1))[None, :]
            m &= (rows <= e['gy'])[:, None]
            self.mask[v] = m
        sc = self.s
        self.views = {
            'front': View('front', 'x', self.ex['front']['cx'], sc['front'], self.ex['front']['gy'], sc['front']),
            'side': View('side', '-z', self.ex['side']['cx'], sc['side'], self.ex['side']['gy'], sc['side']),
            'back': View('back', '-x', self.ex['back']['cx'], sc['back'], self.ex['back']['gy'], sc['back']),
        }

    def inside(self, v, pts):
        """Which world points project inside the drawn outline of view v."""
        x0, y0, x1, y1 = self.box[v]
        pix = self.views[v].px(pts)
        c = np.round(pix[..., 0]).astype(int) - x0
        r = np.round(pix[..., 1]).astype(int) - y0
        ok = (c >= 0) & (c < x1 - x0) & (r >= 0) & (r < y1 - y0)
        out = np.zeros(pts.shape[:-1], bool)
        out[ok] = self.mask[v][r[ok], c[ok]]
        return out

    def half(self, v, y, centre=0.0, gap=3):
        """Half-width of view v's outline at height y: the run of drawn pixels through the centre line."""
        x0, y0, x1, y1 = self.box[v]
        vw = self.views[v]
        r = int(round(vw.v0 - y * vw.sv)) - y0
        if r < 0 or r >= y1 - y0:
            return 0.0
        row = self.mask[v][r]
        c = int(round(vw.u0 + centre * vw.su)) - x0
        if not row[max(0, c - 2):c + 3].any():
            return 0.0
        lo = hi = c
        miss = 0
        while lo > 0 and miss < gap:
            lo -= 1
            miss = 0 if row[lo] else miss + 1
        lo += miss
        miss = 0
        while hi < len(row) - 1 and miss < gap:
            hi += 1
            miss = 0 if row[hi] else miss + 1
        hi -= miss
        return (hi - lo + 1) / 2 / vw.su

    def profile(self, y0, y1, views=('front', 'side'), step=None, tol=0.006):
        """(radius, y) pairs from y0 to y1, the narrower of the given views at each pixel row, simplified."""
        sv = self.views['front'].sv
        ys = np.arange(y0, y1 + 1e-6, step or 1.0 / sv)
        rs = np.array([min(np.median([self.half(v, y + dy) for dy in (-0.5 / sv, 0, 0.5 / sv)]) for v in views) for y in ys])
        pts = np.stack([rs, ys], -1)
        return simplify(pts, tol)

    def snaps(self):
        # each slot's picture is padded outward from the drawing (make_atlas), so a point past the outline only
        # needs keeping inside its own crop; moving vertices onto the outline warped painted bands into wiggles
        out = {}
        for v in ('front', 'side', 'back'):
            x0, y0, x1, y1 = self.box[v]
            out[v] = (y0, x0, y1 - y0, x1 - x0)
        return out


def simplify(pts, tol):
    """Douglas-Peucker on a polyline (keeps the first and last points)."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    n = np.linalg.norm(ab)
    if n < 1e-9:
        d = np.linalg.norm(pts - a, axis=1)
    else:
        q = pts - a
        d = np.abs(ab[0] * q[:, 1] - ab[1] * q[:, 0]) / n
    i = int(np.argmax(d))
    if d[i] <= tol:
        return np.stack([a, b])
    return np.concatenate([simplify(pts[:i + 1], tol)[:-1], simplify(pts[i:], tol)])


def make_atlas(f, size, alpha=None):
    """Front, side and back crops side by side. The backdrop round each drawing is filled with the colour of the
    nearest drawn pixel, so a triangle that straddles a gap never shows the sheet's grey. alpha (view -> mask) also
    cuts the backdrop out of that slot."""
    at = Atlas(size)
    w = size // 3
    for i, v in enumerate(('front', 'side', 'back')):
        x0, y0, x1, y1 = f.box[v]
        crop = np.asarray(f.sheet.convert('RGBA').crop((x0, y0, x1, y1))).copy()
        # a few pixels in from the outline: the drawings light every edge with a pale rim
        core = np.asarray(Image.fromarray(f.mask[v].astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 0
        if core.sum() < 20:
            core = f.mask[v]
        near = nearest_map(core)
        crop[..., :3] = crop[near[..., 0], near[..., 1], :3]
        if alpha and v in alpha:
            crop[..., 3] = np.where(alpha[v], 255, 0)
        img = Image.new('RGBA', f.sheet.size, (0, 0, 0, 0))
        img.paste(Image.fromarray(crop), (x0, y0))
        k = min(w / (x1 - x0), size / (y1 - y0))
        at.add(v, img, (x0, y0, x1, y1), (i * w, 0, i * w + int((x1 - x0) * k), int((y1 - y0) * k)))
    return at


# ---------------------------------------------------------------- shapes ----

def lathe_mesh(profile, seg, cx=0.0, cz=0.0, caps=True):
    """Triangles of a surface of revolution about the Y axis. profile: (radius, y) bottom to top."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    P = []
    for r, y in prof:
        P += [(cx + r * np.sin(t), y, cz + r * np.cos(t)) for t in th]
    F = []
    n = len(prof)
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            c, d = (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j
            F += [(a, c, b), (a, d, c)]
    if caps:
        for i, up in ((0, False), (n - 1, True)):
            if prof[i][0] < 1e-3:
                continue
            k = len(P)
            P.append((cx, prof[i][1], cz))
            for j in range(seg):
                a, b = i * seg + j, i * seg + (j + 1) % seg
                F.append((k, a, b) if up else (k, b, a))
    return np.array(P), np.array(F)


def cyl_mesh(c, axis, r, l0, l1, seg, r1=None):
    """A capped cylinder (or cone, radius r to r1) along axis 'x', 'y' or 'z' from l0 to l1 about centre c."""
    prof = [(r, l0), (r if r1 is None else r1, l1)]
    P, F = lathe_mesh(prof, seg)
    c = np.asarray(c, float)
    if axis == 'x':
        P = P[:, [1, 0, 2]] * np.array([1, 1, 1])
        F = F[:, [0, 2, 1]]
    elif axis == 'z':
        P = P[:, [0, 2, 1]]
        F = F[:, [0, 2, 1]]
    return P + c * (np.array([0, 1, 1]) if axis == 'x' else np.array([1, 1, 0]) if axis == 'z' else np.array([1, 0, 1])), F


def merge(*parts):
    P, F, k = [], [], 0
    for p, f in parts:
        P.append(p)
        F.append(f + k)
        k += len(p)
    return np.concatenate(P), np.concatenate(F)


def outward(P, F, centre_fn):
    """Flip faces so each points away from centre_fn(face centroid)."""
    c = P[F].mean(1)
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    bad = (n * (c - centre_fn(c))).sum(-1) < 0
    F = F.copy()
    F[bad] = F[bad][:, [0, 2, 1]]
    return F


def split_y(P, F, y0, y1):
    """Faces whose centroid height lies in [y0, y1], and the rest."""
    cy = P[F].mean(1)[:, 1]
    sel = (cy >= y0) & (cy <= y1)
    return F[sel], F[~sel]


def box_mesh(lo, hi, R=None, origin=None):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    F = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    if R is not None:
        o = (lo + hi) / 2 if origin is None else np.asarray(origin, float)
        P = (P - o) @ np.asarray(R).T + o
    c = P.mean(0)
    return P, outward(P, F, lambda x: c)


def rot_x(deg):
    a = np.radians(deg)
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


# ---------------------------------------------------------------- builders ----

def build_round(f, p, spec):
    """Street lamp, trash bin, fire hydrant: turned body, plus extras."""
    H = f.d['overall']['height_y']
    prof = f.profile(0.0, H, tol=spec.get('tol', 0.006))
    prof[0, 1] = 0.0
    prof[-1, 1] = min(prof[-1, 1], H)
    P, F = lathe_mesh(prof, spec['seg'])
    F = outward(P, F, lambda c: np.stack([np.zeros(len(c)), c[:, 1], np.zeros(len(c))], -1))
    lit = spec.get('lit')
    if lit:
        Fl, F = split_y(P, F, *lit)
        emit_split(p, 'lamp', P, Fl, PAINT)
    emit_split(p, 'paint', P, F, PAINT)
    for extra in spec.get('extras', []):
        Pe, Fe = extra
        emit_split(p, 'paint', Pe, Fe, PAINT)
    return prof


def hydrant_extras(f):
    parts = {q['name']: q['bounds'] for q in f.d['parts']}
    sn = parts['side nozzle cap']
    yc = (sn['y'][0] + sn['y'][1]) / 2
    r = (sn['y'][1] - sn['y'][0]) / 2
    out = []
    for s in (1, -1):
        P, F = cyl_mesh((0, yc, 0), 'x', r * 0.92, s * 0.10, s * -sn['x'][0], 12)
        P2, F2 = cyl_mesh((0, yc, 0), 'x', r * 0.55, s * -sn['x'][0], s * (-sn['x'][0] + 0.018), 12)
        Pm, Fm = merge((P, F), (P2, F2))
        out.append((Pm, outward(Pm, Fm, lambda c: np.stack([np.zeros(len(c)), np.full(len(c), yc), np.zeros(len(c))], -1))))
    fp = parts['front port']
    yc = (fp['y'][0] + fp['y'][1]) / 2
    r = (fp['y'][1] - fp['y'][0]) / 2
    # how far the port stands proud: from the side view, at the port's centre height
    zf = f.half('side', yc, centre=0.0) * 2 - f.half('side', yc + r * 1.6)
    zf = float(np.clip(zf, 0.16, 0.24))
    P, F = cyl_mesh((0, yc, 0), 'z', r * 0.9, 0.08, zf, 12)
    out.append((P, outward(P, F, lambda c: np.stack([np.zeros(len(c)), np.full(len(c), yc), np.zeros(len(c))], -1))))
    return out


def bin_handle(f):
    h = [q for q in f.d['parts'] if q['name'] == 'handle'][0]['bounds']
    x0, x1 = h['x']
    y0, y1 = h['y']
    t = 0.022
    parts = [box_mesh((x0, y0 - 0.01, -t), (x0 + t, y1, t)), box_mesh((x1 - t, y0 - 0.01, -t), (x1, y1, t)),
             box_mesh((x0, y1 - t, -t), (x1, y1, t))]
    return [merge(*parts)]


# canopy lobes: (name, x, y, z, radius, drawn lobe whose paint it wears). The seven front lobes sit where the
# drawing's front view measures them (dims parts); the rest fill the sides and back to the side view's depth.
TREE_LOBES = [
    ('top', 0.02, 5.98, -0.05, 1.0, 'top'),
    ('mid_l', -1.20, 5.15, 0.40, 0.92, 'mid_l'),
    ('mid_r', 0.98, 5.10, 0.40, 0.95, 'mid_r'),
    ('front_l', -0.70, 3.95, 1.35, 1.0, 'front_l'),
    ('front_r', 1.10, 3.72, 1.30, 0.9, 'front_r'),
    ('outer_l', -1.72, 3.35, 0.10, 0.88, 'outer_l'),
    ('outer_r', 1.72, 3.32, 0.10, 0.88, 'outer_r'),
    ('back_l', -0.80, 3.90, -1.40, 1.02, 'front_r'),
    ('back_r', 0.90, 3.78, -1.40, 1.0, 'front_l'),
    ('back_top', 0.0, 5.05, -1.10, 0.95, 'mid_r'),
]


def sphere_mesh(seg=12, rings=8):
    """A UV sphere: unit directions and triangles, poles shared."""
    P = [(0, -1, 0)]
    for i in range(1, rings):
        el = -np.pi / 2 + np.pi * i / rings
        for j in range(seg):
            az = 2 * np.pi * j / seg
            P.append((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))
    P.append((0, 1, 0))
    P = np.array(P)
    F = []
    for j in range(seg):
        F.append((0, 1 + (j + 1) % seg, 1 + j))
    for i in range(rings - 2):
        for j in range(seg):
            a, b = 1 + i * seg + j, 1 + i * seg + (j + 1) % seg
            c, d = a + seg, b + seg
            F += [(a, b, d), (a, d, c)]
    top = len(P) - 1
    base = 1 + (rings - 2) * seg
    for j in range(seg):
        F.append((top, base + j, base + (j + 1) % seg))
    F = np.array(F)
    return P, outward(P, F, lambda c: np.zeros(3))


def build_tree(f, p):
    o = f.d['overall']
    cb = o['canopy_bottom_height_y']
    fv = f.views['front']
    D, F = sphere_mesh(12, 8)
    rng = np.random.default_rng(7)
    centres = {n: (x, y, r) for n, x, y, z, r, _ in TREE_LOBES}
    mid = np.array([0, 4.4, 0])
    for n, x, y, z, r, tex in TREE_LOBES:
        # a few soft bumps so no lobe reads as a perfect ball
        k = _norm(rng.normal(size=(4, 3)))
        bump = 1 + 0.07 * sum(np.maximum(0, D @ kk) ** 4 for kk in k) - 0.035
        P = np.array([x, y, z]) + D * (1.1 * r * bump)[:, None]
        # paint: every lobe wears a drawn lobe from the front view, its centre facing out from the tree and the rest
        # wrapped round it, mirrored on the hidden inward side, so there are no seams or smears
        tx, ty, tr = centres[tex]
        w = _norm(np.array([x, y, z]) - mid)
        e1 = np.cross([0, 1, 0], w)
        e1 = _norm(e1) if np.linalg.norm(e1) > 0.2 else np.array([1.0, 0, 0])
        e2 = np.cross(w, e1)
        ang = np.arccos(np.clip(D @ w, -1, 1)) / np.pi
        q = np.stack([D @ e1, D @ e2], -1)
        q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6) * (2 * np.minimum(ang, 1 - ang))[:, None]   # outer half wraps the drawn disc; the inner half mirrors it
        u = fv.u0 + tx * fv.su + 0.95 * tr * fv.su * q[:, 0]
        v = fv.v0 - ty * fv.sv - 0.95 * tr * fv.sv * q[:, 1]
        uv = p.atlas.uv('front', np.stack([u, v], -1))
        N = _norm(P - np.array([x, y, z]))
        p.mesh.add('paint', P, N, uv, F)
    # trunk and root flare, turned from the front view, the flare split into five roots like the drawing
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
    bark = dict(PAINT, side='front', left='front')   # the side view's trunk edge shading would double the outline
    emit_split(p, 'paint', Pt, Ft, bark)
    # four boughs from the fork into the canopy, as in the drawing
    for dx, dz in ((1, 0.2), (-1, 0.2), (0.25, -1), (-0.3, 0.9)):
        a = np.array([0, cb - 0.35, 0])
        b = np.array([dx * 1.15, cb + 0.75, dz * 1.0])
        L = np.linalg.norm(b - a)
        Pb, Fb = lathe_mesh([(0.13, 0), (0.06, L)], 7, caps=False)
        d = (b - a) / L
        up = np.array([0, 1, 0])
        ax = np.cross(up, d)
        s_, c = np.linalg.norm(ax), up @ d
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        R = np.eye(3) + K + K @ K * ((1 - c) / (s_ * s_))
        Pb = Pb @ R.T + a
        Fb = outward(Pb, Fb, lambda q: a + np.outer((q - a) @ d, d))
        emit_split(p, 'paint', Pb, Fb, bark)


def contour_loops(mask):
    """Boundary loops of a binary mask, as lists of (col, row) pixel corners, outer and hole loops alike."""
    H, W = mask.shape
    m = np.pad(mask, 1)
    # directed edges with the filled cell on the left
    edges = {}
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if not m[y - 1, x]:
            edges[(x + 1, y)] = (x, y)        # top edge, right to left
        if not m[y + 1, x]:
            edges[(x, y + 1)] = (x + 1, y + 1)  # bottom edge, left to right
        if not m[y, x - 1]:
            edges[(x, y)] = (x, y + 1)        # left edge, downward
        if not m[y, x + 1]:
            edges[(x + 1, y + 1)] = (x + 1, y)  # right edge, upward
    loops = []
    while edges:
        start, cur = next(iter(edges.items()))
        loop = [start]
        del edges[start]
        while cur != start and cur in edges:
            loop.append(cur)
            cur = edges.pop(cur)
        if len(loop) >= 8:
            loops.append(np.array(loop, float) - 1)
    return loops


def simplify_loop(pts, tol):
    i = int(np.argmax(np.linalg.norm(pts - pts[0], axis=1)))
    a = simplify(np.concatenate([pts[:i + 1]]), tol)
    b = simplify(np.concatenate([pts[i:], pts[:1]]), tol)
    return np.concatenate([a[:-1], b[:-1]])


def build_bench(f, p):
    s = f.views['side']
    x0, y0, x1, y1 = f.box['side']
    m = f.mask['side']
    # cast-iron end frames: the side view's outline, as a solid plate between two cut-out faces
    frame = [q for q in f.d['parts'] if q['name'] == 'end frame'][0]['bounds']
    xi, xo = -frame['x'][1], -frame['x'][0]  # mirrored: inner and outer face on the +x side
    xi, xo = xi + 0.02, xo - 0.02
    loops = [simplify_loop(l, 1.2) for l in contour_loops(m)]
    for sx in (1, -1):
        a, b = sx * xi, sx * xo
        for face in (a, b):
            # one quad over the whole side crop; the cut-out material keeps only the drawn frame
            zl, zr = (s.u0 - x0) / s.su, (s.u0 - x1) / s.su
            yt, yb = (s.v0 - y0) / s.sv, (s.v0 - y1) / s.sv
            Q = np.array([[face, yb, zl], [face, yb, zr], [face, yt, zr], [face, yt, zl]])
            n = np.array([[np.sign(face - (a + b) / 2) or sx, 0, 0]] * 4, float)
            T = np.array([(0, 1, 2), (0, 2, 3)])
            p.emit('cutout', Q, n, T, 'side')
        for L in loops:
            z = (s.u0 - (L[:, 0] + x0)) / s.su
            y = (s.v0 - (L[:, 1] + y0)) / s.sv
            k = len(L)
            P = np.concatenate([np.stack([np.full(k, a), y, z], -1), np.stack([np.full(k, b), y, z], -1)])
            F = []
            for j in range(k):
                j2 = (j + 1) % k
                F += [(j, j2, k + j2), (j, k + j2, k + j)]
            F = np.array(F)
            # outward = away from the filled side of each contour edge (filled cell lies on the edge's left in pixels)
            e = np.stack([np.zeros(k), y[(np.arange(k) + 1) % k] - y, z[(np.arange(k) + 1) % k] - z], -1)
            nrm_edge = np.cross(e, np.array([1.0, 0, 0]))
            fc = P[F].mean(1)
            fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
            want = np.repeat(nrm_edge, 2, 0)
            bad = (fn * want).sum(-1) < 0
            F[bad] = F[bad][:, [0, 2, 1]]
            emit_split(p, 'paint', P, F, dict(PAINT, front='front', back='back', top='side', bottom='side', side='front', left='front'))
    # wooden slats, placed on the side view
    sl = BENCH_SLATS
    half = xi - 0.005
    for (zc, yc, ang, dep) in sl['seat'] + sl['back']:
        R = rot_x(ang)
        lo = (-half, yc - sl['thick'] / 2, zc - dep / 2)
        hi = (half, yc + sl['thick'] / 2, zc + dep / 2)
        P, F = box_mesh(lo, hi, R=R, origin=(0, yc, zc))
        emit_split(p, 'paint', P, F, dict(PAINT, top='front', bottom='front'))


# seat slats: (z centre, y centre, tilt about x in degrees, depth); back slats tilt back. Read off the side view.
BENCH_SLATS = dict(thick=0.035, seat=[(0.33, 0.505, -4, 0.14), (0.17, 0.495, -4, 0.14), (0.01, 0.485, -4, 0.14)],
                   back=[(-0.16, 0.64, 62, 0.12), (-0.23, 0.775, 62, 0.12), (-0.30, 0.91, 62, 0.12)])

SPECS = {
    'street-lamp': dict(seg=14, lit=(3.2, 3.81), tol=0.007),
    'trash-bin': dict(seg=24, tol=0.004),
    'fire-hydrant': dict(seg=18, tol=0.003),
}


def build(pid):
    f = Fit(pid)
    alpha = {'side': f.mask['side']} if pid == 'bench' else None
    atlas = make_atlas(f, 1024 if pid == 'tree' else 512, alpha)
    p = SnapPainter(atlas, f.views, {} if pid == 'bench' else f.snaps())
    if pid == 'tree':
        build_tree(f, p)
    elif pid == 'bench':
        p.snaps = {k: v for k, v in f.snaps().items() if k != 'side'}
        build_bench(f, p)
    else:
        spec = dict(SPECS[pid])
        if pid == 'fire-hydrant':
            spec['extras'] = hydrant_extras(f)
        if pid == 'trash-bin':
            spec['extras'] = bin_handle(f)
        build_round(f, p, spec)
    return f, p, atlas


def save(pid, out):
    f, p, atlas = build(pid)
    name = 'lifeucate_' + pid.replace('-', '')
    path = os.path.join(out, pid + '.glb')
    info = write_glb_nodes(path, [(pid.replace('-', '_'), p.mesh, (0, 0, 0))], atlas.render(), name,
                           {'source': 'lifeucate/paint/refs/%s-views.png' % SHEET[pid], 'method': 'lifeucate/paint/props.py'})
    pos = np.concatenate([np.concatenate(g['pos']) for g in p.mesh.groups.values()])
    info['size'] = [round(float(v), 2) for v in pos.max(0) - pos.min(0)]
    ex, sc = f.ex, f.s
    TQ = THREE_Q[pid]
    cy = TQ[3] - (pos.max(0)[1] + pos.min(0)[1]) / 2 * sc['front']   # the check view centres the model's middle
    views = {'sheet': 'refs/%s-views.png' % SHEET[pid], 'panels': [
        dict(name='front', axis='x', u0=ex['front']['cx'], su=sc['front'], v0=ex['front']['gy'], sv=sc['front'], y0=0, w0=0, col=list(COLS['front'])),
        dict(name='three_quarter', azimuth=TQ[0], elevation=TQ[1], cx=TQ[2], cy=round(float(cy), 1), su=sc['front'], sv=sc['front'], col=list(COLS['three_quarter'])),
        dict(name='side', axis='-z', u0=ex['side']['cx'], su=sc['side'], v0=ex['side']['gy'], sv=sc['side'], y0=0, w0=0, col=list(COLS['side'])),
        dict(name='back', axis='-x', u0=ex['back']['cx'], su=sc['back'], v0=ex['back']['gy'], sv=sc['back'], y0=0, w0=0, col=list(COLS['back'])),
    ]}
    json.dump(views, open(os.path.join(HERE, 'views', pid + '.json'), 'w'), indent=1)
    return info


if __name__ == '__main__':
    pid = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    print(pid, json.dumps(save(pid, out)))
