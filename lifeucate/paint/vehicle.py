"""Vehicles fit to Grokbot's approved four-view drawings (front, three-quarter, side, back).

The body is the shape both outlines allow: at each step along the length, the side view gives the top line and the
front and back views give the width at every height (blended from front to back). Wheel arches are cut round the
wheels. Every face is painted from the view it faces, so the drawing's own colours, windows, lamps and trim land in
place. Wheels are separate nodes pivoting on their axles (axis X); lamps are separate nodes with an emissive material.

Sizes come from the measured dims files (lifeucate/paint/dims/<id>.json, copied from PR #730). World: Y up, +Z =
front, +X = the vehicle's left (the right of the front-view image), 1 unit = 1 m. The saved model has its origin on the
ground at the centre of the wheelbase, as MODELFORGE-SPEC asks.

Run: python3 vehicle.py <id> <out dir>      ids: foodtruck pickup van bus hatchback
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

from forge import Atlas, View, Painter, Mesh, _norm, rot_z, write_glb_nodes

HERE = os.path.dirname(os.path.abspath(__file__))

# Panel columns on each sheet: front, side, back (the three-quarter view is only used for checking)
PANELS = {
    'foodtruck': dict(front=(0, 275), side=(600, 1045), back=(1030, 1280)),
    'pickup': dict(front=(0, 250), side=(615, 1050), back=(1035, 1280)),
    'van': dict(front=(0, 260), side=(610, 1045), back=(1030, 1280)),
    'bus': dict(front=(0, 260), side=(615, 1050), back=(1030, 1280)),
    'hatchback': dict(front=(0, 280), side=(610, 1020), back=(1010, 1280)),
}
ROWS = (150, 560)
# three-quarter panel for the render check only: azimuth, elevation, origin pixel x/y, px per m
THREE_Q = {
    'foodtruck': (50, 6, 450, 395, 58),
    'pickup': (40, 10, 445, 450, 62),
    'van': (40, 10, 445, 470, 60),
    'bus': (40, 10, 445, 480, 48),
    'hatchback': (40, 10, 445, 475, 75),
}


def backdrop(arr, tol=18.0):
    """The sheet's empty backdrop (a soft gradient with a vignette), estimated with the vehicles masked out."""
    a = arr.astype(np.float32)
    bg = np.median(np.concatenate([a[:, :12], a[:, -12:]], 1), 1)[:, None, :].repeat(a.shape[1], 1)
    for _ in range(3):
        fg = np.linalg.norm(a - bg, axis=-1) > tol
        fg = np.asarray(Image.fromarray(fg.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(9))) > 0
        fill = a.copy()
        cols = np.arange(a.shape[1])
        for r in range(a.shape[0]):
            keep = ~fg[r]
            if keep.sum() < 20:
                fill[r] = bg[r]
                continue
            for ch in range(3):
                fill[r, :, ch] = np.interp(cols, cols[keep], a[r, keep, ch])
        img = Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(24))
        bg = np.asarray(img).astype(np.float32)
    return bg


def fg_mask(arr, bg, c0, c1, tol=16.0):
    """Foreground of one panel: pixels that differ from the estimated backdrop."""
    a = arr[ROWS[0]:ROWS[1], c0:c1].astype(np.float32)
    d = np.linalg.norm(a - bg[ROWS[0]:ROWS[1], c0:c1], axis=-1)
    m = (d > tol).astype(np.uint8) * 255
    im = Image.fromarray(m).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    return np.asarray(im) > 0  # rows offset by ROWS[0], cols by c0


def nearest_map(mask):
    """For every pixel, the row/col of the nearest True pixel of mask (jump flooding, numpy only)."""
    H, W = mask.shape
    rr, cc = np.mgrid[0:H, 0:W]
    near = np.where(mask[..., None], np.stack([rr, cc], -1), -1).astype(np.int32)
    step = 1 << int(np.floor(np.log2(max(H, W) - 1)))
    while step >= 1:
        for dr in (-step, 0, step):
            for dc in (-step, 0, step):
                if dr == 0 and dc == 0:
                    continue
                sh = np.full_like(near, -1)
                r0, r1 = max(0, dr), H + min(0, dr)
                c0, c1 = max(0, dc), W + min(0, dc)
                if r0 >= r1 or c0 >= c1:
                    continue
                sh[r0 - dr:r1 - dr, c0 - dc:c1 - dc] = near[r0:r1, c0:c1]
                ok = sh[..., 0] >= 0
                dn = np.where(near[..., 0] >= 0, (near[..., 0] - rr) ** 2 + (near[..., 1] - cc) ** 2, 1 << 30)
                ds = np.where(ok, (sh[..., 0] - rr) ** 2 + (sh[..., 1] - cc) ** 2, 1 << 30)
                better = ds < dn
                near[better] = sh[better]
        step //= 2
    return near


class SnapPainter(Painter):
    """A Painter that never samples the sheet's backdrop: a point that projects outside the drawn vehicle takes the
    colour of the nearest drawn pixel instead (no white fringes at rounded corners)."""

    def __init__(self, atlas, views, snaps):
        super().__init__(atlas, views)
        self.snaps = snaps  # slot -> (nearest map, row offset, col offset)

    def pick(self, facing, paint):
        # lean toward the side view so tapering pillars don't flicker between side and end views
        if isinstance(paint, dict):
            fx, fy, fz = facing
            if not (abs(fy) > 0.8 and max(abs(fx), abs(fz)) < 0.6) and abs(fz) < 1.3 * abs(fx):
                return paint.get('side' if fx > 0 else 'left', 'side')
        return super().pick(facing, paint)

    def emit(self, mat, pos, nrm, tri, view_name):
        v = self.views[view_name]
        if v.slot in self.snaps and (v.su or v.sv):
            near, r0, c0 = self.snaps[v.slot]
            pix = v.px(pos)
            c = np.clip(np.round(pix[:, 0]).astype(int) - c0, 0, near.shape[1] - 1)
            r = np.clip(np.round(pix[:, 1]).astype(int) - r0, 0, near.shape[0] - 1)
            nr_, nc_ = near[r, c, 0], near[r, c, 1]
            moved = (nr_ != r) | (nc_ != c)
            pix[moved, 0] = nc_[moved] + c0
            pix[moved, 1] = nr_[moved] + r0
            tri = np.asarray(tri).reshape(-1, 3).copy()
            fn = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
            bad = (fn * nrm[tri].sum(1)).sum(-1) < 0
            tri[bad] = tri[bad][:, [0, 2, 1]]
            tri = tri[np.linalg.norm(fn, axis=-1) > 1e-10]
            self.mesh.add(mat, pos, nrm, self.atlas.uv(v.slot, pix), tri)
            return
        super().emit(mat, pos, nrm, tri, view_name)


class Fit:
    """The measured outlines of one vehicle."""

    def __init__(self, vid):
        self.vid = vid
        self.d = json.load(open(os.path.join(HERE, 'dims', vid + '.json')))
        self.sheet = Image.open(os.path.join(HERE, 'refs', vid + '-views.png')).convert('RGBA')
        arr = np.asarray(self.sheet.convert('RGB'))
        P = PANELS[vid]
        ov, ex, sc = self.d['overall'], self.d['view_px_extents'], self.d['scale_px_per_m']
        self.L, self.W, self.H = ov['length_z'], ov['width_body_x'], ov['height_y']
        self.ss, self.sf, self.sb = sc['side'], sc['front'], sc['back']
        self.ex = ex
        self.side_u0 = ex['side']['front_x'] + self.L / 2 * self.ss
        self.front_u0 = (ex['front']['x0'] + ex['front']['x1']) / 2
        self.back_u0 = (ex['back']['x0'] + ex['back']['x1']) / 2
        bg = backdrop(arr)
        self.ms = fg_mask(arr, bg, *P['side'])
        self.mf = fg_mask(arr, bg, *P['front'])
        self.mb = fg_mask(arr, bg, *P['back'])
        self.P = P
        # keep only the drawn vehicle: the panels can catch a neighbouring view's edge
        def clip(m, c0, a, b):
            m[:, :max(0, int(a) - c0)] = False
            m[:, int(np.ceil(b)) - c0 + 1:] = False
        clip(self.ms, P['side'][0], ex['side']['front_x'] - 1, ex['side']['rear_x'] + 1)
        clip(self.mf, P['front'][0], ex['front'].get('mirror_x0', ex['front']['x0']) - 1, ex['front'].get('mirror_x1', ex['front']['x1']) + 1)
        clip(self.mb, P['back'][0], ex['back'].get('mirror_x0', ex['back']['x0']) - 1, ex['back'].get('mirror_x1', ex['back']['x1']) + 1)
        # the outline of the body alone: mirrors stand proud of the hood line in the side view
        self.mo = self.ms.copy()
        for part in self.d['parts']:
            if part['name'] != 'side mirror' or not part['bounds'].get('z'):
                continue
            b = part['bounds']
            u0 = int(self.side_u0 - b['z'][1] * self.ss) - P['side'][0] - 3
            u1 = int(self.side_u0 - b['z'][0] * self.ss) - P['side'][0] + 3
            v0 = int(ex['side']['ground_y'] - b['y'][1] * self.ss) - ROWS[0] - 3
            v1 = int(ex['side']['ground_y'] - b['y'][0] * self.ss) - ROWS[0] + 3
            self.mo[max(0, v0):v1, max(0, u0):u1] = False
        w = self.d['wheels']
        self.r = w['diameter'] / 2
        self.tw = w['tyre_width']
        self.track = w['track_centre_to_centre']
        self.axles = (w['front_axle_z'], w['rear_axle_z'])
        self.ay = w['axle_height_y']
        self.clear = w.get('ground_clearance_body') or self.r * 0.8

    # side view: top line at length position z
    def top(self, z):
        u = int(round(self.side_u0 - z * self.ss)) - self.P['side'][0]
        u = int(np.clip(u, 0, self.ms.shape[1] - 1))
        g = self.ex['side']['ground_y'] - ROWS[0]
        col = self.mo[:int(g) - 2, u]
        rows = np.where(col)[0]
        if not len(rows):
            return None
        return min((self.ex['side']['ground_y'] - (rows[0] + ROWS[0])) / self.ss, self.H)

    def end_z(self, y, front=True):
        """Where the outline ends at height y (front or back)."""
        v = int(round(self.ex['side']['ground_y'] - y * self.ss)) - ROWS[0]
        row = np.where(self.mo[v])[0]
        if not len(row):
            return None
        u = (row[0] if front else row[-1]) + self.P['side'][0]
        return (self.side_u0 - u) / self.ss

    def half(self, y, which):
        # at mirror height the outline includes the mirror arms, so bridge that band from just below to just above
        for part in self.d['parts']:
            if part['name'] == 'side mirror':
                a, b = part['bounds']['y'][0] - 0.05, part['bounds']['y'][1] + 0.05
                if a < y < b:
                    t = (y - a) / (b - a)
                    return (1 - t) * self._half(a, which) + t * self._half(b, which)
        return self._half(y, which)

    def _half(self, y, which):
        m, view = (self.mf, 'front') if which == 'front' else (self.mb, 'back')
        s = self.sf if which == 'front' else self.sb
        c = (self.front_u0 if which == 'front' else self.back_u0) - self.P[view][0]
        g = self.ex[view]['ground_y']
        out = []
        ci = int(round(c))
        for dy in (-0.03, 0, 0.03):  # a little smoothing across rows
            v = int(round(g - (y + dy) * s)) - ROWS[0]
            row = m[np.clip(v, 0, m.shape[0] - 1)]
            if not row[ci]:
                continue
            # the run of body pixels around the centre line: a gap of 3 px ends it, so mirrors on stalks stay out
            gap = np.convolve(~row, np.ones(3), 'same') >= 3
            l = ci
            while l > 0 and not gap[l - 1]:
                l -= 1
            r = ci
            while r < len(row) - 1 and not gap[r + 1]:
                r += 1
            out.append(max(c - l, r - c) / s)
        h = np.median(out) if out else 0.0
        return float(np.clip(h, 0.02, self.W / 2))

    def width(self, y, z):
        t = float(np.clip((z + self.L / 2) / self.L, 0, 1))
        return (1 - t) * self.half(y, 'back') + t * self.half(y, 'front')

    def bottom(self, z):
        yb = self.clear
        for az in self.axles:
            dz = z - az
            ra = self.r + 0.07
            if abs(dz) < ra:
                yb = max(yb, self.ay + np.sqrt(ra * ra - dz * dz))
        return yb


def views_for(f):
    s = f.ex
    return {
        'front': View('front', 'x', f.front_u0, f.sf, s['front']['ground_y'], f.sf, 0),
        'side': View('side', '-z', f.side_u0, f.ss, s['side']['ground_y'], f.ss, 0),
        'back': View('back', '-x', f.back_u0, f.sb, s['back']['ground_y'], f.sb, 0),
        # roofs and bonnets take the colour just inside the top line of the side view
        'top': View('side_top', '-z', f.side_u0, f.ss, s['side']['ground_y'] + 4, f.ss, 0),
    }


def emit_split(p, mat, pos, F, paint, mesh=None):
    """Emit a triangle mesh, each face painted from the view it faces; normals smooth within a view, sharp across."""
    fn = _norm(np.cross(pos[F[:, 1]] - pos[F[:, 0]], pos[F[:, 2]] - pos[F[:, 0]]))
    names = [p.pick(tuple(n), paint) for n in fn]
    target = p.mesh
    if mesh is not None:
        p.mesh = mesh
    for name in sorted(set(names)):
        sel = F[[i for i, n in enumerate(names) if n == name]]
        used = np.unique(sel)
        remap = np.full(len(pos), -1)
        remap[used] = np.arange(len(used))
        P, T = pos[used], remap[sel]
        nrm = np.zeros_like(P)
        fnn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        for i in range(3):
            np.add.at(nrm, T[:, i], fnn)
        p.emit(mat, P, _norm(nrm), T, name)
    p.mesh = target


def hull(f, p, mat='paint_body', bed=None, nz=96, ny=14, nt=5):
    """The body: rings along the length, each ring the front/back width profile clipped to the side outline."""
    zs = np.linspace(-f.L / 2 + 0.004, f.L / 2 - 0.004, nz)
    rings = []
    for z in zs:
        yt = f.top(z)
        if yt is None:
            continue
        yb = f.bottom(z)
        if bed and bed[0] < z < bed[1]:
            yt = min(yt, bed[2])
        if yt < yb + 0.04:
            yt = yb + 0.04
        s = 1 - (1 - np.linspace(0, 1, ny)) ** 1.35   # denser toward the roof, where the outline turns in
        ys = yb + (yt - yb) * s
        ws = np.array([f.width(y, z) for y in ys])
        wt = ws[-1]
        ring = [(w, y) for w, y in zip(ws, ys)]
        ring += [(wt * (1 - 2 * k / nt), yt + 0.0) for k in range(1, nt)]
        ring += [(-w, y) for w, y in zip(ws[::-1], ys[::-1])]
        wb = ws[0]
        ring += [(-wb * (1 - 2 * k / nt), yb) for k in range(1, nt)]
        rings.append([(x, y, z) for x, y in ring])
    R = np.array(rings)  # (nr, nv, 3)
    nr, nv = R.shape[:2]
    pos = R.reshape(-1, 3)
    F = []
    for i in range(nr - 1):
        for j in range(nv):
            a, b = i * nv + j, i * nv + (j + 1) % nv
            c, d = (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j
            F += [(a, b, c), (a, c, d)]
    pos = list(map(tuple, pos))
    for i, sgn in ((0, -1), (nr - 1, 1)):  # end caps
        ctr = R[i].mean(0)
        k = len(pos)
        pos.append(tuple(ctr))
        for j in range(nv):
            F.append((k, i * nv + j, i * nv + (j + 1) % nv))
    pos = np.array(pos)
    F = np.array(F)
    # the ring runs anticlockwise seen from the front, so side faces already point out; the back cap is flipped
    nside = (nr - 1) * nv * 2
    F[nside:nside + nv] = F[nside:nside + nv][:, [0, 2, 1]]
    paint = dict(front='front', back='back', side='side', left='side', top='top', bottom='under')
    emit_split(p, mat, pos, F, paint)


def cyl_x(p, mat, c, r, x0, x1, seg, paint_side, paint_rim, mesh=None):
    """A wheel or drum on the X axis: rim band plus two discs, positions relative to c (the node pivot)."""
    th = np.linspace(0, 2 * np.pi, seg + 1)[:-1]
    ring = lambda x, rr: np.stack([np.full(seg, x), rr * np.cos(th), rr * np.sin(th)], -1)
    target = p.mesh
    if mesh is not None:
        p.mesh = mesh
    c = np.asarray(c, float)
    # tread band (two rows so the shoulders round off)
    rows = [ring(x0 + 0.06 * (x1 - x0), r * 0.94), ring(x0 + 0.2 * (x1 - x0), r), ring(x1 - 0.2 * (x1 - x0), r), ring(x1 - 0.06 * (x1 - x0), r * 0.94)]
    P = np.concatenate(rows)
    N = P.copy()
    N[:, 0] = 0
    N = _norm(N)
    tri = []
    for i in range(len(rows) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            cc, d = (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j
            tri += [(a, b, cc), (a, cc, d)]
    p.emit(mat, P, N, np.array(tri), paint_rim)
    # discs, painted from the side view where the drawing shows the tyre wall, rim and hub
    for x, s, ri in ((x1, 1, rows[-1]), (x0, -1, rows[0])):
        pos = np.concatenate([[[x + 0.02 * s, 0, 0]], ri])
        n = np.repeat([[s, 0, 0.0]], len(pos), 0)
        t = np.array([(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)])
        world = pos * np.array([1, 0.95, 0.95]) + c   # the drawn tyre sits just inside the measured diameter
        v = p.views[paint_side]
        uv = p.atlas.uv(v.slot, v.px(world))
        t2 = t.copy()
        fnn = np.cross(pos[t[:, 1]] - pos[t[:, 0]], pos[t[:, 2]] - pos[t[:, 0]])
        bad = (fnn * n[t].sum(1)).sum(-1) < 0
        t2[bad] = t2[bad][:, [0, 2, 1]]
        p.mesh.add(mat, pos, n, uv, t2)
    p.mesh = target


def offset_mesh(mesh, d):
    for g in mesh.groups.values():
        for a in g['pos']:
            a += np.asarray(d, np.float32)


def build(vid):
    f = Fit(vid)
    atlas = Atlas(1024)
    P = f.P
    sh = f.sheet
    fw, sw = P['front'][1] - P['front'][0], P['side'][1] - P['side'][0]
    bw = P['back'][1] - P['back'][0]
    hgt = ROWS[1] - ROWS[0]
    atlas.add('front', sh, (P['front'][0], ROWS[0], P['front'][1], ROWS[1]), (0, 0, fw, hgt))
    atlas.add('side', sh, (P['side'][0], ROWS[0], P['side'][1], ROWS[1]), (0, 420, sw, 420 + hgt))
    atlas.add('back', sh, (P['back'][0], ROWS[0], P['back'][1], ROWS[1]), (fw, 0, fw + bw, hgt))
    # roofs and hoods: the side view with the mirrors painted out (each mirror column takes the colour just ahead of it)
    arr = np.asarray(sh).copy()
    gone = f.ms & ~f.mo
    for v_, u_ in zip(*np.where(gone)):
        r, c = v_ + ROWS[0], u_ + P['side'][0]
        k = u_
        while k > 0 and gone[v_, k]:
            k -= 1
        arr[r, c] = arr[r, k + P['side'][0]]
    top_img = Image.fromarray(arr)
    atlas.add('side_top', top_img, (P['side'][0], ROWS[0], P['side'][1], ROWS[1]), (sw, 420, 2 * sw, 420 + hgt))
    V = views_for(f)
    ex = f.ex['side']
    # tyre and underside colours picked from the drawing
    fa = f.axles[0]
    tyre_px = (f.side_u0 - fa * f.ss, ex['ground_y'] - (f.ay - f.r * 0.9) * f.ss)  # rubber near the ground
    V['tyre'] = View('side', 'x', tyre_px[0], 0, tyre_px[1], 0, 0)
    V['under'] = View('side', 'x', tyre_px[0], 0, ex['ground_y'] - (f.ay + f.r * 0.7) * f.ss, 0, 0)  # wheel well shade
    er = lambda m: np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 0
    snaps = {'side': (nearest_map(er(f.ms)), ROWS[0], P['side'][0]),
             'front': (nearest_map(er(f.mf)), ROWS[0], P['front'][0]),
             'back': (nearest_map(er(f.mb)), ROWS[0], P['back'][0]),
             'side_top': (nearest_map(er(f.mo)), ROWS[0], P['side'][0])}
    p = SnapPainter(atlas, V, snaps)
    parts = []

    body = Mesh()
    p.mesh = body
    bed = None
    if vid == 'pickup':
        bz = [b for b in f.d['parts'] if b['name'] == 'cargo bed'][0]['bounds']['z']
        bed = (bz[0] + 0.12, bz[1] - 0.05, 0.98)
    hull(f, p, bed=bed)
    if bed:
        # bed walls and tailgate, outer faces from the side and back views, inside a dark bed liner
        V['liner'] = View('back', 'x', f.back_u0, 0, f.ex['back']['ground_y'] - 1.45 * f.sb, 0, 0)
        rail = f.top((bed[0] + bed[1]) / 2)
        for sx in (-1, 1):
            w = f.width(1.3, (bed[0] + bed[1]) / 2)
            lo = (min(sx * w, sx * (w - 0.08)), bed[2] - 0.05, bed[0] - 0.12)
            hi = (max(sx * w, sx * (w - 0.08)), rail, bed[1] + 0.02)
            p.box('paint_body', lo, hi, paint={'side': 'side', 'left': 'side', 'top': 'top', 'front': 'liner', 'back': 'back'},
                  skip=('ny',))
            p.box('paint_body', (min(sx * (w - 0.08), sx * (w - 0.1)), bed[2] - 0.05, bed[0] - 0.12),
                  (max(sx * (w - 0.08), sx * (w - 0.1)), rail, bed[1] + 0.02), paint='liner', skip=('ny', 'py'))
        w = f.width(1.3, bed[0])
        p.box('paint_body', (-w, bed[2] - 0.05, bed[0] - 0.12), (w, rail, bed[0] - 0.04),
              paint={'back': 'back', 'front': 'liner', 'top': 'top', 'side': 'side', 'left': 'side'}, skip=('ny',))
        p.quad('paint_body', [(-w, bed[2], bed[0]), (w, bed[2], bed[0]), (w, bed[2], bed[1]), (-w, bed[2], bed[1])], 'liner',
               normal=(0, 1, 0))

    # side mirrors on stalks
    for part in f.d['parts']:
        if part['name'] != 'side mirror':
            continue
        b = part['bounds']
        x0, x1 = sorted(abs(v) for v in b['x'])
        y0, y1 = b['y']
        if b['z']:
            z0, z1 = b['z']
        else:
            ze = f.end_z((y0 + y1) / 2) or f.L / 2
            z0, z1 = ze - 0.45, ze - 0.3
        for sx in (-1, 1):
            lo, hi = (min(sx * x0, sx * x1), y0, z0), (max(sx * x0, sx * x1), y1, z1)
            p.box('paint_body', lo, hi, r=0.03, paint={'front': 'front', 'back': 'side', 'side': 'side', 'left': 'side', 'top': 'top'})
            xa = f.width((y0 + y1) / 2, (z0 + z1) / 2)
            p.box('paint_body', (min(sx * xa, sx * x0), (y0 + y1) / 2 - 0.03, (z0 + z1) / 2 - 0.03),
                  (max(sx * xa, sx * x0), (y0 + y1) / 2 + 0.03, (z0 + z1) / 2 + 0.03), paint='under')

    if vid == 'foodtruck':
        hb = [b for b in f.d['parts'] if b['name'] == 'exhaust hood'][0]['bounds']
        zc = (hb['z'][0] + hb['z'][1]) / 2
        rr = (hb['x'][1] - hb['x'][0]) / 2
        y0, y1 = f.H - 0.02, hb['y'][1]
        prof = [(rr * 0.7, 0), (rr * 0.72, 0.12), (rr * 0.95, 0.2), (rr, 0.4), (rr * 0.92, y1 - y0 - 0.06), (rr * 0.55, y1 - y0)]
        p.lathe('paint_body', (0, y0, zc), prof, seg=20, paint='front')
        # striped awning over the serving window and the counter shelf, on the serving side (+X)
        ab = [b for b in f.d['parts'] if b['name'] == 'striped awning'][0]['bounds']
        cb = [b for b in f.d['parts'] if b['name'] == 'counter shelf'][0]['bounds']
        xw = f.W / 2
        AD = 0.6
        p.quad('paint_body', [(xw, ab['y'][1], ab['z'][0]), (xw, ab['y'][1], ab['z'][1]), (xw + AD, ab['y'][0], ab['z'][1]),
                              (xw + AD, ab['y'][0], ab['z'][0])], 'side', double=True)
        for z, s in ((ab['z'][0], -1), (ab['z'][1], 1)):
            tri = np.array([(xw, ab['y'][1], z), (xw + AD, ab['y'][0], z), (xw, ab['y'][0], z)], float)
            for sg in (1, -1):
                p.emit('paint_body', tri, np.repeat([[0, 0, s * sg]], 3, 0).astype(float), np.array([[0, 1, 2]]), 'side')
        p.box('paint_body', (xw - 0.02, cb['y'][0], cb['z'][0]), (xw + 0.32, cb['y'][1], cb['z'][1]), paint='side')
    parts.append(('body', body, (0, 0, 0)))

    # lamps: thin plates just proud of the body, lit
    for nm, front in (('headlight', True), ('tail light', False), ('tail light stack', False)):
        b = [x for x in f.d['parts'] if x['name'] == nm]
        if not b:
            continue
        b = b[0]['bounds']
        x0, x1 = sorted(abs(v) for v in b['x'])
        y0, y1 = b['y']
        ym = (y0 + y1) / 2
        ze = f.end_z(ym, front)
        if ze is None:
            continue
        for sx, side in ((1, 'l'), (-1, 'r')):
            m = Mesh()
            p.mesh = m
            zz = (ze - 0.01, ze + 0.025) if front else (ze - 0.025, ze + 0.01)
            p.box('lamp', (min(sx * x0, sx * x1), y0, zz[0]), (max(sx * x0, sx * x1), y1, zz[1]), r=0.01,
                  paint='front' if front else 'back')
            parts.append((('lamp_front_' if front else 'lamp_rear_') + side, m, (0, 0, 0)))

    # wheels: separate nodes, pivot on the axle, axis X
    xt = f.track / 2
    for az, fr in ((f.axles[0], 'f'), (f.axles[1], 'r')):
        for sx, side in ((1, 'l'), (-1, 'r')):
            m = Mesh()
            c = (sx * xt, f.ay, az)
            p.views['wheel_side'] = V['side']
            cyl_x(p, 'paint_body', c, f.r, -f.tw / 2, f.tw / 2, 24, 'side', 'tyre', mesh=m)
            parts.append(('wheel_' + fr + side, m, c))
    p.mesh = body
    return f, p, atlas, parts


def save(vid, out):
    f, p, atlas, parts = build(vid)
    zwb = (f.axles[0] + f.axles[1]) / 2
    final = []
    for name, mesh, t in parts:
        if name.startswith('wheel_'):
            # the wheel's positions were built round the origin; its node sits on the axle
            final.append((name, mesh, (t[0], t[1], t[2] - zwb)))
        else:
            offset_mesh(mesh, (0, 0, -zwb))
            final.append((name, mesh, (0, 0, 0)))
    path = os.path.join(out, vid + '.glb')
    info = write_glb_nodes(path, final, atlas.render(), 'lifeucate_' + vid,
                           {'source': 'lifeucate/paint/refs/%s-views.png' % vid, 'method': 'lifeucate/paint/vehicle.py'})
    lo = np.min([np.concatenate([np.concatenate(g['pos']) for g in m.groups.values()]).min(0) + np.array(t) for _, m, t in final], 0)
    hi = np.max([np.concatenate([np.concatenate(g['pos']) for g in m.groups.values()]).max(0) + np.array(t) for _, m, t in final], 0)
    ex = f.ex
    TQ = THREE_Q[vid]
    views = {'sheet': 'refs/%s-views.png' % vid, 'panels': [
        dict(name='front', axis='x', u0=f.front_u0, su=f.sf, v0=ex['front']['ground_y'], sv=f.sf, y0=0, w0=0, col=list(f.P['front'])),
        dict(name='three_quarter', azimuth=TQ[0], elevation=TQ[1], cx=TQ[2], cy=TQ[3], su=TQ[4], sv=TQ[4], col=[f.P['front'][1], f.P['side'][0]]),
        dict(name='side', axis='-z', u0=f.side_u0, su=f.ss, v0=ex['side']['ground_y'], sv=f.ss, y0=0, w0=zwb, col=list(f.P['side'])),
        dict(name='back', axis='-x', u0=f.back_u0, su=f.sb, v0=ex['back']['ground_y'], sv=f.sb, y0=0, w0=0, col=[f.P['side'][1], 1280]),
    ]}
    json.dump(views, open(os.path.join(HERE, 'views', vid + '.json'), 'w'), indent=1)
    info['size'] = [round(float(v), 2) for v in hi - lo]
    info['nodes'] = [n for n, _, _ in final]
    return info


if __name__ == '__main__':
    vid = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    print(vid, json.dumps(save(vid, out)))
