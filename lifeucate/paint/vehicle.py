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
from PIL import Image, ImageDraw, ImageFilter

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
            # the slot's picture is already padded outward from the drawing, so a point past the outline only
            # needs keeping inside its own panel (moving vertices onto the outline warped the texture)
            r0, c0, H, W = self.snaps[v.slot]
            pix = v.px(pos)
            pix[:, 0] = np.clip(pix[:, 0], c0 + 0.5, c0 + W - 1.5)
            pix[:, 1] = np.clip(pix[:, 1], r0 + 0.5, r0 + H - 1.5)
            tri = np.asarray(tri).reshape(-1, 3).copy()
            fn = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
            bad = (fn * nrm[tri].sum(1)).sum(-1) < 0
            tri[bad] = tri[bad][:, [0, 2, 1]]
            tri = tri[np.linalg.norm(fn, axis=-1) > 1e-10]
            self.mesh.add(mat, pos, nrm, self.atlas.uv(v.slot, pix), tri)
            return
        super().emit(mat, pos, nrm, tri, view_name)


def fill_holes(m):
    """The mask with every region it encloses filled in."""
    im = Image.fromarray(np.pad(~m, 1, constant_values=True).astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(im, (0, 0), 128)
    return np.asarray(im)[1:-1, 1:-1] != 128


def pad_out(img, core, r0, c0):
    """Every pixel of the panel outside the drawing's core takes the colour of the nearest core pixel."""
    a = np.asarray(img.convert('RGB')).copy()
    near = nearest_map(core)
    H, W = core.shape
    rr, cc = near[..., 0], near[..., 1]
    ok = rr >= 0
    sub = a[r0:r0 + H, c0:c0 + W].copy()
    sub[ok] = a[r0 + rr[ok], c0 + cc[ok]]
    a[r0:r0 + H, c0:c0 + W] = sub
    return Image.fromarray(a)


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
        self.bgdist = np.linalg.norm(arr.astype(np.float32) - bg, axis=-1)[ROWS[0]:ROWS[1]]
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
        self.notches = []
        for part in self.d['parts']:
            if part['name'] != 'side mirror' or not part['bounds'].get('z'):
                continue
            b = part['bounds']
            u0 = int(self.side_u0 - b['z'][1] * self.ss) - P['side'][0] - 3
            u1 = int(self.side_u0 - b['z'][0] * self.ss) - P['side'][0] + 3
            v0 = int(ex['side']['ground_y'] - b['y'][1] * self.ss) - ROWS[0] - 3
            v1 = int(ex['side']['ground_y'] - b['y'][0] * self.ss) - ROWS[0] + 3
            u0, v0 = max(0, u0), max(0, v0)
            self.mo[v0:v1, u0:u1] = False
            # the body behind the mirror: carry the top line straight across from the columns either side
            def first(u):
                r_ = np.where(self.mo[:, int(np.clip(u, 0, self.mo.shape[1] - 1))])[0]
                return r_[0] if len(r_) else v1
            ta, tb = first(u0 - 1), first(u1)
            for u in range(u0, min(u1, self.mo.shape[1])):
                t = (u - u0 + 0.5) / max(1, u1 - u0)
                tr = int(round((1 - t) * ta + t * tb))
                self.mo[tr:v1, u] = True
            self.notches.append((u0, u1))
        w = self.d['wheels']
        self.r = w['diameter'] / 2
        self.tw = w['tyre_width']
        self.track = w['track_centre_to_centre']
        self.axles = (w['front_axle_z'], w['rear_axle_z'])
        self.ay = w['axle_height_y']
        self.clear = w.get('ground_clearance_body') or self.r * 0.8

    # side view: top line at length position z, smoothed over a few pixels so the drawing's pixel steps and tiny
    # bumps (a wiper cowl) don't become ledges across the glass
    def _top_rows(self):
        if getattr(self, '_tr', None) is None:
            g = int(self.ex['side']['ground_y'] - ROWS[0]) - 2
            W_ = self.mo.shape[1]
            tr = np.full(W_, np.nan)
            for u in range(W_):
                rr = np.where(self.mo[:g, u])[0]
                if len(rr):
                    tr[u] = rr[0]
            sm = tr.copy()
            for u in range(W_):
                if np.isnan(tr[u]):
                    continue
                win = tr[max(0, u - 3):u + 4]
                sm[u] = np.nanmean(win)
            self._tr = sm
        return self._tr

    def slope(self, z, h=0.05):
        """Rise of the top line per metre toward the front, averaged over a wide window."""
        zs = np.linspace(z - 0.12, z + 0.12, 7)
        ts = [self.top(zz) for zz in zs]
        pts = [(zz, t) for zz, t in zip(zs, ts) if t is not None]
        if len(pts) < 3:
            return 0.0
        a = np.array(pts)
        return float(np.polyfit(a[:, 0], a[:, 1], 1)[0])

    def top(self, z):
        uf = self.side_u0 - z * self.ss - self.P['side'][0]
        tr = self._top_rows()
        u = int(np.clip(round(uf), 0, len(tr) - 1))
        if np.isnan(tr[u]):
            return None
        a, b = int(np.floor(uf)), int(np.floor(uf)) + 1
        if 0 <= a and b < len(tr) and not np.isnan(tr[a]) and not np.isnan(tr[b]):
            r = tr[a] + (uf - a) * (tr[b] - tr[a])
        else:
            r = tr[u]
        return min((self.ex['side']['ground_y'] - (r + ROWS[0])) / self.ss, self.H)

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
            ra = self.r + 0.10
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


def emit_split(p, mat, pos, F, paint, mesh=None, override=None):
    """Emit a triangle mesh, each face painted from the view it faces; normals smooth within a view, sharp across.
    override(names, centres, normals) may change the view picked for each face."""
    fn = _norm(np.cross(pos[F[:, 1]] - pos[F[:, 0]], pos[F[:, 2]] - pos[F[:, 0]]))
    names = [p.pick(tuple(n), paint) for n in fn]
    if override is not None:
        names = override(names, pos[F].mean(1), fn)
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


def hull(f, p, mat='paint_body', bed=None, nz=96, ny=14, nt=5, quad=False):
    """The body: rings along the length, each ring the front/back width profile clipped to the side outline.
    quad=True (v3 vehicles) picks the painting view once per quad of the ring grid instead of once per triangle,
    so a view change runs straight across the body (no sawtooth along a windshield base or a pillar)."""
    # rings closer together where the outline turns fast (a raked windshield or nose), so those faces stay small
    cand = np.linspace(-f.L / 2 + 0.004, f.L / 2 - 0.004, 900)
    step = f.L / (nz - 1)
    zs, last = [], None
    for z in cand:
        t = f.top(z)
        if t is None:
            continue
        b = f.bottom(z)
        if last is None or z - last[0] >= step or abs(t - last[1]) >= 0.045 or abs(b - last[2]) >= 0.025 \
                or z == cand[-1]:
            zs.append(z)
            last = (z, t, b)
    if zs[-1] != cand[-1] and f.top(cand[-1]) is not None:
        zs.append(cand[-1])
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

    def outline_only(names, cen, fn):
        # the front and back drawings only show what is on the outline: a step inside it (a wheel arch wall, the
        # bed's inner walls) must not take the grille or the tail lights
        out = []
        for nm, c, n in zip(names, cen, fn):
            x, y, z = c
            if nm in ('top', 'front', 'back') and y > (f.top(z) or 0) - 0.15 and abs(n[0]) < 0.72:
                # the upper surface: roof or bonnet where the (well smoothed) top line is gentle, glass or a nose
                # where it is steep, decided along the length so neighbouring strips can't alternate
                sl = f.slope(z)
                nm = 'top' if abs(sl) < 0.36 else ('front' if sl < 0 else 'back')
            if bed and bed[0] - 0.06 < z < bed[1] + 0.06 and y > bed[2] - 0.02 and nm in ('top', 'front', 'back'):
                ze = f.end_z(y, False)
                if nm != 'back' or ze is None or abs(z - ze) > 0.15:
                    out.append('liner')
                    continue
            if nm == 'side' and abs(n[2]) > 0.4:
                # a rounded front or back corner: the end drawing owns it, so the glass edge stays clean
                ze = f.end_z(y, n[2] > 0)
                if ze is not None and abs(z - ze) < 0.12:
                    nm = 'front' if n[2] > 0 else 'back'
            if nm in ('under', 'top') and abs(n[0]) > 0.35 and f.clear < y < (f.top(z) or 9) - 0.3:
                # a sliver where the ring's lower edge jumps over a wheel arch: it is on the fender, not under it
                nm = 'side'
            if nm in ('front', 'back'):
                ze = f.end_z(y, nm == 'front')
                if ze is None or abs(z - ze) > 0.15:
                    nm = 'under' if n[1] < -0.5 else ('top' if n[1] > 0.45 else 'side')
            out.append(nm)
        return out
    override = outline_only
    bottom_of = lambda part: min([b['bounds']['y'][0] for b in f.d['parts'] if b['name'] == part] or [0.01]) - 0.01
    low = {'front': bottom_of('front bumper'), 'back': bottom_of('rear bumper')}
    if quad:
        def override(names, cen, fn):
            k = nside // 2 * 2
            cq, nq = cen.copy(), fn.copy()
            cq[:k] = cen[:k].reshape(-1, 2, 3).mean(1).repeat(2, 0)
            nq[:k] = _norm(fn[:k].reshape(-1, 2, 3).sum(1)).repeat(2, 0)
            names = outline_only([p.pick(tuple(n), paint) for n in nq], cq, nq)
            # a fold on the body side (where a fender flare steps out) faces along the car or up: it is still the
            # side of the body, so it takes the side drawing, not the roof's or the underside's colour
            for i, (nm, c, n) in enumerate(zip(names, cq, nq)):
                x, y, z = c
                high = y > f.ay + f.r + 0.12          # above the wheel-arch ceilings, which stay dark
                if nm in ('top', 'under', 'front', 'back') and (n[1] > -0.5 or high) and f.clear < y < (f.top(z) or 9) - 0.25 \
                        and abs(x) >= 0.9 * f.width(y, z) and abs(z) < f.L / 2 - 0.2:
                    names[i] = 'side'
                # below a bumper the end drawings show the axle and exhaust in shadow: plain underside shade instead
                if names[i] in ('front', 'back') and y < low[names[i]]:
                    names[i] = 'under'
            return names
    emit_split(p, mat, pos, F, paint, override=override)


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


def lamp_plate(p, c, half, ze, s, view, seg=28):
    """A lamp lens: a shallow plate in the shape of the drawn lamp, round when the lamp is about as tall as it is wide,
    otherwise a rounded oblong, set just proud of the body (s = +1 front, -1 back)."""
    hx, hy = half[0] * 0.94, half[1] * 0.94
    n = 2.0 if 0.75 < hx / max(hy, 1e-6) < 1.33 else 5.0
    th = np.linspace(0, 2 * np.pi, seg + 1)[:-1]
    cx, sy = np.cos(th), np.sin(th)
    ex = c[0] + hx * np.sign(cx) * np.abs(cx) ** (2 / n)
    ey = c[1] + hy * np.sign(sy) * np.abs(sy) ** (2 / n)
    zf, zb = ze + s * 0.022, ze - s * 0.012
    face = np.concatenate([[[c[0], c[1], zf]], np.stack([ex, ey, np.full(seg, zf)], -1)])
    tri = np.array([(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)])
    p.emit('lamp', face, np.repeat([[0, 0, float(s)]], len(face), 0), tri, view)
    band = np.concatenate([np.stack([ex, ey, np.full(seg, zf)], -1), np.stack([ex, ey, np.full(seg, zb)], -1)])
    bn = np.concatenate([np.stack([np.sign(cx) * np.abs(cx), np.sign(sy) * np.abs(sy), np.zeros(seg)], -1)] * 2)
    bt = []
    for j in range(seg):
        a, b = j, (j + 1) % seg
        bt += [(a, b, seg + b), (a, seg + b, seg + a)]
    p.emit('lamp', band, _norm(bn), np.array(bt), view)


def offset_mesh(mesh, d):
    for g in mesh.groups.values():
        for a in g['pos']:
            a += np.asarray(d, np.float32)


def build(vid, v3=False):
    f = Fit(vid)
    atlas = Atlas(1024)
    P = f.P
    sh = f.sheet
    fw, sw = P['front'][1] - P['front'][0], P['side'][1] - P['side'][0]
    bw = P['back'][1] - P['back'][0]
    hgt = ROWS[1] - ROWS[0]
    # sample only well inside the drawing: the pale anti-aliased halo round the outline and the mirrors would
    # otherwise put white slivers on pillars and corners
    def core(m, view):
        c0 = P[view][0]
        # pale paint (a tan rocker or arch flare) can read as backdrop: count anything enclosed by the outline
        m = fill_holes(m)
        deep = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(9))) > 0
        # the drawings light every edge with a pale rim, so sample only from a few pixels inside the outline
        return deep
    atlas.add('front', pad_out(sh, core(f.mf, 'front'), ROWS[0], P['front'][0]), (P['front'][0], ROWS[0], P['front'][1], ROWS[1]), (0, 0, fw, hgt))
    atlas.add('side', pad_out(sh, core(f.ms, 'side'), ROWS[0], P['side'][0]), (P['side'][0], ROWS[0], P['side'][1], ROWS[1]), (0, 420, sw, 420 + hgt))
    atlas.add('back', pad_out(sh, core(f.mb, 'back'), ROWS[0], P['back'][0]), (P['back'][0], ROWS[0], P['back'][1], ROWS[1]), (fw, 0, fw + bw, hgt))
    # roofs and hoods: one steady paint colour per column, taken just inside the side view's top line and smoothed
    # along the length (sampling the line itself striped the roof with the drawing's edge shading)
    arr = np.asarray(sh.convert('RGB')).astype(np.float32).copy()
    H_, W_ = f.mo.shape
    tops = np.full(W_, -1)
    cols = np.zeros((W_, 3), np.float32)
    for u in range(W_):
        rr = np.where(f.mo[:, u])[0]
        if not len(rr):
            continue
        tops[u] = rr[0]
        band = rr[(rr >= rr[0] + 4) & (rr <= rr[0] + 14)]
        if len(band):
            cols[u] = np.median(arr[band + ROWS[0], u + P['side'][0]], 0)
    ok = tops >= 0
    for a, b in f.notches:  # behind a mirror: blend the colours either side
        ca, cb = cols[max(0, a - 2)], cols[min(W_ - 1, b + 1)]
        for u in range(a, min(b, W_)):
            t = (u - a + 0.5) / max(1, b - a)
            cols[u] = (1 - t) * ca + t * cb
    idx = np.where(ok)[0]
    sm = cols.copy()
    for u in idx:
        win = idx[(idx >= u - 7) & (idx <= u + 7)]
        sm[u] = np.median(cols[win], 0)
    for u in idx:
        win = idx[(idx >= u - 2) & (idx <= u + 2)]
        cols[u] = sm[win].mean(0)
    for u in idx:
        arr[ROWS[0]:ROWS[0] + tops[u] + 40, u + P['side'][0]] = cols[u]
    top_img = pad_out(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), f.mo, ROWS[0], P['side'][0])
    atlas.add('side_top', top_img, (P['side'][0], ROWS[0], P['side'][1], ROWS[1]), (sw, 420, 2 * sw, 420 + hgt))
    V = views_for(f)
    ex = f.ex['side']
    # tyre and underside colours picked from the drawing
    fa = f.axles[0]
    tyre_px = (f.side_u0 - fa * f.ss, ex['ground_y'] - (f.ay - f.r * 0.9) * f.ss)  # rubber near the ground
    V['tyre'] = View('side', 'x', tyre_px[0], 0, tyre_px[1], 0, 0)
    V['under'] = View('side', 'x', tyre_px[0], 0, ex['ground_y'] - (f.ay + f.r * 0.99) * f.ss, 0, 0)  # wheel well shade
    V['liner'] = V['under']  # pickup bed liner: the same dark shade
    snaps = {k: (ROWS[0], P[v][0], hgt, P[v][1] - P[v][0]) for k, v in
             (('side', 'side'), ('front', 'front'), ('back', 'back'), ('side_top', 'side'))}
    p = SnapPainter(atlas, V, snaps)
    parts = []

    body = Mesh()
    p.mesh = body
    bed = None
    if vid == 'pickup':
        bz = [b for b in f.d['parts'] if b['name'] == 'cargo bed'][0]['bounds']['z']
        bed = (bz[0] + 0.12, bz[1] - 0.05, 0.98)
    hull(f, p, bed=bed, quad=v3)
    if bed:
        # bed walls and tailgate, outer faces from the side and back views, inside a dark bed liner
        rail = f.top((bed[0] + bed[1]) / 2)
        for sx in (-1, 1):
            w = f.width(1.3, (bed[0] + bed[1]) / 2)
            lo = (min(sx * w, sx * (w - 0.08)), bed[2] - 0.05, bed[0] - 0.12)
            hi = (max(sx * w, sx * (w - 0.08)), rail, bed[1] + 0.02)
            p.box('paint_body', lo, hi, paint={'side': 'side', 'left': 'side', 'top': 'top', 'front': 'liner', 'back': 'back'},
                  skip=('ny',))
            p.box('paint_body', (min(sx * (w - 0.08), sx * (w - 0.1)), bed[2] - 0.05, bed[0] - 0.12),
                  (max(sx * (w - 0.08), sx * (w - 0.1)), rail, bed[1] + 0.02), paint='liner',
                  skip=('ny', 'py', 'nz') if v3 else ('ny', 'py'))   # v3: no dark sliver showing at the tailgate
        w = f.width(1.3, bed[0])
        p.box('paint_body', (-w, bed[2] - 0.05, bed[0] - 0.12), (w, rail, bed[0] - 0.04),
              paint={'back': 'back', 'front': 'liner', 'top': 'top', 'side': 'side', 'left': 'side'}, skip=('ny',))
        p.quad('paint_body', [(-w, bed[2], bed[0]), (w, bed[2], bed[0]), (w, bed[2], bed[1]), (-w, bed[2], bed[1])], 'liner',
               normal=(0, 1, 0))

    # wheel wells: a dark plate down the middle of each arch, so the gap above the tyre shows shade, not daylight
    for az in f.axles:
        ra = f.r + 0.08
        th = np.linspace(0, np.pi, 17)
        pts = np.array([(0.0, f.ay - 0.02, az)] + [(0.0, f.ay + ra * np.sin(t), az + ra * np.cos(t)) for t in th])
        tri = np.array([(0, i, i + 1) for i in range(1, len(pts) - 1)])
        for sx in (1, -1):
            p.emit('paint_body', pts, np.repeat([[sx, 0, 0.0]], len(pts), 0), tri, 'under')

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
        zz = [f.end_z(yy, front) for yy in np.linspace(y0, y1, 7)]
        zz = [v for v in zz if v is not None]
        if not zz:
            continue
        ze = max(zz) if front else min(zz)
        for sx, side in ((1, 'l'), (-1, 'r')):
            m = Mesh()
            p.mesh = m
            lamp_plate(p, (sx * (x0 + x1) / 2, ym), ((x1 - x0) / 2, (y1 - y0) / 2), ze, 1 if front else -1,
                       'front' if front else 'back')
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
