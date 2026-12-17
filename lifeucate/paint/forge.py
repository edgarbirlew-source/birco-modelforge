"""ModelForge paint-projection builder for the Lifeucate town set.

Method (Edgar's t5u order): take the approved four-view drawing, build a mesh whose
outline fits those views, project the approved paint onto the mesh from the view each
face looks toward, pack the paint into one atlas, and export a GLB that passes the
town checks. Only numpy and Pillow are used. No paid services, no outside 3D tools.

Axes follow docs/MODELFORGE-SPEC.md: Y up, +Z forward, 1 unit = 1 m.
"""
import io
import json
import math
import struct
import hashlib

import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- views ----


class View:
    """Maps a world point to a pixel on the approved sheet.

    axis 'x'  : horizontal pixel follows world x (front view)
    axis '-x' : follows -x (back view)
    axis '-z' : follows -z (right side view, front of object on the image left)
    axis 'z'  : follows z (left side view)
    """

    def __init__(self, slot, axis, u0, su, v0, sv, y0=0.0, w0=0.0):
        self.slot, self.axis = slot, axis
        self.u0, self.su, self.v0, self.sv, self.y0, self.w0 = u0, su, v0, sv, y0, w0

    def px(self, p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        h = {'x': x, '-x': -x, 'z': z, '-z': -z}[self.axis]
        u = self.u0 + (h - self.w0) * self.su
        v = self.v0 - (y - self.y0) * self.sv
        return np.stack([u, v], axis=-1)

    def with_slot(self, slot):
        return View(slot, self.axis, self.u0, self.su, self.v0, self.sv, self.y0, self.w0)


class Atlas:
    """Packs sheet crops into one square texture. Each slot keeps its own crop box."""

    def __init__(self, size=1024):
        self.size = size
        self.slots = {}

    def add(self, name, img, box, dest):
        """img: PIL RGBA; box: crop on img in pixels; dest: (x0,y0,x1,y1) in atlas pixels."""
        self.slots[name] = dict(img=img, box=box, dest=dest)

    def uv(self, slot, pix):
        s = self.slots[slot]
        bx0, by0, bx1, by1 = s['box']
        dx0, dy0, dx1, dy1 = s['dest']
        ax = dx0 + (pix[..., 0] - bx0) / (bx1 - bx0) * (dx1 - dx0)
        ay = dy0 + (pix[..., 1] - by0) / (by1 - by0) * (dy1 - dy0)
        # clamp inside the slot so a stray vertex never samples a neighbour
        ax = np.clip(ax, dx0 + 0.5, dx1 - 0.5)
        ay = np.clip(ay, dy0 + 0.5, dy1 - 0.5)
        return np.stack([ax / self.size, ay / self.size], axis=-1)

    def render(self):
        out = Image.new('RGBA', (self.size, self.size), (0, 0, 0, 0))
        for s in self.slots.values():
            crop = s['img'].crop(s['box'])
            dx0, dy0, dx1, dy1 = s['dest']
            out.paste(crop.resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS), (dx0, dy0))
        return out


def cutout_alpha(img, bg=None, tol=14.0, sat_max=18):
    """Set alpha 0 where the sheet shows its plain backdrop, so scallops and leaf edges cut clean."""
    a = np.asarray(img.convert('RGB')).astype(np.float32)
    if bg is None:
        bg = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3)]), axis=0)
    d = np.linalg.norm(a - bg, axis=-1)
    sat = a.max(-1) - a.min(-1)
    mask = (d < tol) & (sat < sat_max)
    alpha = np.where(mask, 0, 255).astype(np.uint8)
    alpha = np.asarray(Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)))
    out = np.dstack([a.astype(np.uint8), alpha])
    return Image.fromarray(out, 'RGBA')


def fill_bg(img, box):
    """Inside box, paint every backdrop pixel (alpha 0) with the nearest painted pixel below it,
    then sideways. Walls and trims sample this filled copy, so their edges never pick up backdrop grey."""
    a = np.asarray(img).copy()
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1]
    h, w = sub.shape[:2]
    for x in range(w):
        col = sub[:, x]
        ok = col[:, 3] > 0
        if not ok.any():
            continue
        last = None
        for y in range(h - 1, -1, -1):
            if ok[y]:
                last = col[y].copy()
            elif last is not None:
                col[y] = last
    for y in range(h):
        row = sub[y]
        ok = row[:, 3] > 0
        if not ok.any():
            continue
        idx = np.where(ok)[0]
        near = idx[np.abs(np.arange(w)[:, None] - idx[None]).argmin(1)]
        row[~ok] = row[near[~ok]]
    sub[..., 3] = 255
    a[y0:y1, x0:x1] = sub
    return Image.fromarray(a, 'RGBA')


def patch(img, dst, src):
    """Copy the box src over the box dst (same size): used to paint out props that sit in front of a wall."""
    im = img.copy()
    piece = im.crop(src)
    im.paste(piece, (dst[0], dst[1]))
    return im

# ---------------------------------------------------------------- mesh -----


class Mesh:
    def __init__(self):
        self.groups = {}  # material -> lists

    def add(self, mat, pos, nrm, uv, tri):
        g = self.groups.setdefault(mat, dict(pos=[], nrm=[], uv=[], tri=[], n=0))
        g['pos'].append(pos.astype(np.float32))
        g['nrm'].append(nrm.astype(np.float32))
        g['uv'].append(uv.astype(np.float32))
        g['tri'].append(tri.astype(np.int64) + g['n'])
        g['n'] += len(pos)

    def tris(self):
        return sum(sum(len(t) for t in g['tri']) for g in self.groups.values())

    def bounds(self):
        p = np.concatenate([np.concatenate(g['pos']) for g in self.groups.values()])
        return p.min(0), p.max(0)


def _norm(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n == 0, 1, n)


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Painter:
    """Turns primitive patches into textured mesh pieces.

    Each patch is (positions grid, normals grid, facing). facing is the outward direction
    used to pick a view: front (+z), side (+x), back (-z), left (-x), or top/bottom.
    """

    V3 = False  # paintable v3 builds: flat-colour parts, glazing bars, geometric awning stripes
    V4 = False  # v4 on top of v3: sealed joints, roof edge and trim lines, surface detail maps

    def __init__(self, atlas, views):
        self.atlas = atlas
        self.views = views  # name -> View
        self.mesh = Mesh()
        # paintable parts (v3): every emitted piece is also logged under the current part name,
        # so write_glb_painted can give each part its own node and flat-colour material
        self.cur_part = 'walls'
        self.log = []
        self.v4 = Painter.V4
        self.muntins = Painter.V3 or Painter.V4  # v3 builds turn this on
        self.v3 = Painter.V3 or Painter.V4

    def set_part(self, name):
        self.cur_part = name

    def pick(self, facing, paint):
        """paint: a view name, or a dict facing->view name, or 'auto'."""
        if isinstance(paint, str) and paint != 'auto':
            return paint
        table = dict(front='front', side='side', back='back', left='left', top='front', bottom='front')
        if isinstance(paint, dict):
            table.update(paint)
        fx, fy, fz = facing
        if abs(fy) > 0.8 and max(abs(fx), abs(fz)) < 0.6:
            return table['top' if fy > 0 else 'bottom']
        if abs(fz) >= abs(fx):
            return table['front' if fz > 0 else 'back']
        return table['side' if fx > 0 else 'left']

    def emit(self, mat, pos, nrm, tri, view_name):
        v = self.views[view_name]
        pix = v.px(pos)
        uv = self.atlas.uv(v.slot, pix)
        tri = np.asarray(tri).reshape(-1, 3).copy()
        # wind every triangle so it faces the way its vertex normals point
        fn = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
        vn = nrm[tri].sum(1)
        bad = (fn * vn).sum(-1) < 0
        tri[bad] = tri[bad][:, [0, 2, 1]]
        area = np.linalg.norm(fn, axis=-1)
        tri = tri[area > 1e-10]
        self.mesh.add(mat, pos, nrm, uv, tri)
        self.log.append((self.cur_part, mat, np.asarray(pos, float), np.asarray(nrm, float), tri))

    # -- grid patch helper ------------------------------------------------
    def grid(self, mat, P, N, facing, paint, flip=False):
        r, c = P.shape[0], P.shape[1]
        idx = np.arange(r * c).reshape(r, c)
        a, b, cc, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        if flip:
            t = np.concatenate([np.stack([a, cc, b], -1).reshape(-1, 3), np.stack([a, d, cc], -1).reshape(-1, 3)])
        else:
            t = np.concatenate([np.stack([a, b, cc], -1).reshape(-1, 3), np.stack([a, cc, d], -1).reshape(-1, 3)])
        view = self.pick(facing, paint)
        self.emit(mat, P.reshape(-1, 3), N.reshape(-1, 3), t, view)

    # -- rounded box -----------------------------------------------------
    def box(self, mat, lo, hi, r=0.0, seg=1, paint='auto', R=None, origin=None, skip=()):
        """Axis box from lo to hi, corners rounded by r. R rotates it about origin (default its centre).
        skip: faces to leave out, from 'px','nx','py','ny','pz','nz'."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        c, h = (lo + hi) / 2, (hi - lo) / 2
        r = min(r, *(h * 0.98))
        R = np.eye(3) if R is None else np.asarray(R)
        o = c if origin is None else np.asarray(origin, float)

        def samples(hh):
            if r <= 0:
                return np.array([-hh, hh])
            if seg >= 2:
                return np.array([-hh, -hh + r * 0.5, -hh + r, hh - r, hh - r * 0.5, hh])
            return np.array([-hh, -hh + r, hh - r, hh])

        faces = [('px', 0, 1), ('nx', 0, -1), ('py', 1, 1), ('ny', 1, -1), ('pz', 2, 1), ('nz', 2, -1)]
        for name, ax, s in faces:
            if name in skip:
                continue
            b1, b2 = [i for i in range(3) if i != ax]
            u = samples(h[b1])
            v = samples(h[b2])
            U, V = np.meshgrid(u, v, indexing='ij')
            raw = np.zeros(U.shape + (3,))
            raw[..., ax] = s * h[ax]
            raw[..., b1] = U
            raw[..., b2] = V
            if r > 0:
                inner = np.clip(raw, -(h - r), h - r)
                d = _norm(raw - inner)
                pos = inner + d * r
                nrm = d
            else:
                pos = raw
                nrm = np.zeros_like(raw)
                nrm[..., ax] = s
            pos = (pos @ R.T) + (c - o) @ R.T + o
            nrm = nrm @ R.T
            facing = np.zeros(3)
            facing[ax] = s
            facing = R @ facing
            # winding: outward for right-handed (b1, b2, ax)
            flip = (s < 0) ^ ((b1, b2) == (0, 2))
            self.grid(mat, pos, nrm, facing, paint, flip=flip)

    # -- lathe -----------------------------------------------------------
    def lathe(self, mat, center, profile, seg=24, paint='front', ripple=None, cap_top=True, cap_bottom=True, R=None):
        """profile: list of (radius, y) from bottom to top, y relative to center."""
        cx, cy, cz = center
        prof = np.asarray(profile, float)
        th = np.linspace(0, 2 * math.pi, seg + 1)
        rr = prof[:, 0][:, None] * np.ones_like(th)[None]
        if ripple is not None:
            k, amp, y0, y1 = ripple
            band = (prof[:, 1] >= y0) & (prof[:, 1] <= y1)
            rr = rr * (1 + amp * np.where(band[:, None], np.cos(k * th)[None], 0))
        P = np.zeros(rr.shape + (3,))
        P[..., 0] = rr * np.sin(th)[None]
        P[..., 2] = rr * np.cos(th)[None]
        P[..., 1] = prof[:, 1][:, None]
        # normals from profile tangent
        dy = np.gradient(prof[:, 1])
        dr = np.gradient(prof[:, 0])
        nr, ny = dy, -dr
        ln = np.hypot(nr, ny)
        ln[ln == 0] = 1
        nr, ny = nr / ln, ny / ln
        N = np.zeros_like(P)
        N[..., 0] = nr[:, None] * np.sin(th)[None]
        N[..., 2] = nr[:, None] * np.cos(th)[None]
        N[..., 1] = ny[:, None]
        if R is not None:
            P = P @ np.asarray(R).T
            N = N @ np.asarray(R).T
        P = P + np.array([cx, cy, cz])
        self.grid(mat, P, N, (0, 0, 1), paint, flip=True)
        for cap, i, sgn in ((cap_bottom, 0, -1), (cap_top, -1, 1)):
            if not cap or prof[i, 0] <= 1e-4:
                continue
            ring = P[i, :-1]
            ctr = np.array([[cx, cy + prof[i, 1], cz]])
            if R is not None:
                ctr = (np.array([[0, prof[i, 1], 0]]) @ np.asarray(R).T) + np.array([cx, cy, cz])
            pos = np.concatenate([ctr, ring])
            n = len(ring)
            t = np.stack([np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n], -1)
            if sgn > 0:
                t = t[:, [0, 2, 1]]
            axis = np.array([0, sgn, 0.0]) if R is None else np.asarray(R) @ np.array([0, sgn, 0.0])
            nrm = np.repeat(axis[None], len(pos), 0)
            view = paint if isinstance(paint, str) and paint != 'auto' else 'front'
            self.emit(mat, pos, nrm, t, view)

    # -- blob (bush, canopy) -------------------------------------------------
    def blob(self, mat, center, radius, paint='front', squash=(1, 1, 1), sub=2, rough=0.12, seed=1):
        P, F = icosphere(sub)
        rng = np.random.default_rng(seed)
        # low-frequency lumps so the outline reads as leafy clumps
        k = rng.normal(size=(6, 3))
        k = _norm(k)
        bump = sum(np.maximum(0, P @ kk) ** 6 for kk in k) * 0.5
        noise = 1 + rough * (bump - bump.mean()) + rough * 0.4 * np.sin(P[:, 0] * 9 + seed) * np.sin(P[:, 1] * 8) * np.sin(P[:, 2] * 7)
        pos = P * noise[:, None] * radius * np.asarray(squash) + np.asarray(center)
        nrm = vertex_normals(pos, F)
        if isinstance(paint, str):
            self.emit(mat, pos, nrm, F, paint)
            return
        # a dict: each face takes the view it faces (the same choice a box face gets)
        fn = _norm(nrm[F].sum(1))
        names = [self.pick(tuple(f), paint) for f in fn]
        for name in sorted(set(names)):
            sel = F[[i for i, n in enumerate(names) if n == name]]
            used = np.unique(sel)
            remap = np.full(len(pos), -1)
            remap[used] = np.arange(len(used))
            self.emit(mat, pos[used], nrm[used], remap[sel], name)

    # -- extruded profile (awnings, A-frame) ---------------------------------
    def sweep_x(self, mat, x0, x1, pts, thick=0.04, paint='front', ends=True, R=None, T=(0, 0, 0)):
        """Thin sheet along x whose cross-section follows pts [(z, y), ...]. R, T turn and move it after."""
        R = np.eye(3) if R is None else np.asarray(R, float)
        T = np.asarray(T, float)
        pts = np.asarray(pts, float)
        seg = np.diff(pts, axis=0)
        tn = _norm(seg)
        nrm2 = np.stack([tn[:, 1], -tn[:, 0]], -1)  # outward normal (z, y)
        vn = np.zeros_like(pts)
        vn[:-1] += nrm2
        vn[1:] += nrm2
        vn = _norm(vn)
        outer = pts + vn * thick / 2
        inner = pts - vn * thick / 2
        for side, sign in ((outer, 1), (inner, -1)):
            P = np.zeros((2, len(side), 3))
            P[0, :, 0], P[1, :, 0] = x0, x1
            P[..., 2] = side[:, 0][None]
            P[..., 1] = side[:, 1][None]
            N = np.zeros_like(P)
            N[..., 2] = vn[:, 0][None] * sign
            N[..., 1] = vn[:, 1][None] * sign
            fz = float(vn[:, 0].mean() * sign)
            fy = float(vn[:, 1].mean() * sign)
            self.grid(mat, P @ R.T + T, N @ R.T, R @ np.array([0, fy, fz]), paint, flip=(sign < 0))
        if ends:
            for x, s in ((x0, -1), (x1, 1)):
                ring = np.concatenate([outer, inner[::-1]])
                pos = np.zeros((len(ring), 3))
                pos[:, 0], pos[:, 2], pos[:, 1] = x, ring[:, 0], ring[:, 1]
                n = len(outer)
                tri = []
                for i in range(n - 1):
                    a, b = i, i + 1
                    c, d = 2 * n - 2 - i, 2 * n - 1 - i
                    tri += [(a, b, c), (a, c, d)] if s < 0 else [(a, c, b), (a, d, c)]
                nrm = np.repeat(np.array([[s, 0, 0.0]]), len(pos), 0)
                view = paint if isinstance(paint, str) else 'front'
                self.emit(mat, pos @ R.T + T, nrm @ R.T, np.array(tri), view)

    def facade(self, mat, face, plane, ub, yb, openings=(), paint='front', frame=0.05, R=None, frame_r=0.01, sill_r=0.02):
        """Flat wall on an axis plane with recessed openings.

        face: 'pz' (front, horizontal axis x), 'nz' (back, x), 'px' (right side, z), 'nx' (left side, z)
        plane: the wall's coordinate on its normal axis
        ub, yb: break lists along the horizontal axis and y; every opening edge must be a break
        openings: dicts u0,u1,y0,y1, depth, inner (view for the back pane), mat (back pane material),
                  sill (bool)
        """
        nax = {'pz': 2, 'nz': 2, 'px': 0, 'nx': 0}[face]
        uax = 0 if nax == 2 else 2
        s = 1 if face[0] == 'p' else -1
        normal = np.zeros(3)
        normal[nax] = s

        def P(u, y, d=0.0):
            p = np.zeros(3)
            p[uax], p[1], p[nax] = u, y, plane - s * d
            return p

        def inside(u0, u1, y0, y1):
            for o in openings:
                if u0 >= o['u0'] - 1e-6 and u1 <= o['u1'] + 1e-6 and y0 >= o['y0'] - 1e-6 and y1 <= o['y1'] + 1e-6:
                    return True
            return False
        for i in range(len(ub) - 1):
            for j in range(len(yb) - 1):
                u0, u1, y0, y1 = ub[i], ub[i + 1], yb[j], yb[j + 1]
                if inside(u0, u1, y0, y1):
                    continue
                self.quad(mat, [P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1)], paint, normal=normal)
        for o in openings:
            d = o.get('depth', 0.12)
            u0, u1, y0, y1 = o['u0'], o['u1'], o['y0'], o['y1']
            reveal = o.get('reveal', paint)
            # reveals (inner sides of the opening)
            eu = np.zeros(3)
            eu[uax] = 1
            ey = np.array([0, 1.0, 0])
            self.quad(mat, [P(u0, y0), P(u0, y1), P(u0, y1, d), P(u0, y0, d)], reveal, normal=eu)
            self.quad(mat, [P(u1, y0), P(u1, y0, d), P(u1, y1, d), P(u1, y1)], reveal, normal=-eu)
            self.quad(mat, [P(u0, y1), P(u1, y1), P(u1, y1, d), P(u0, y1, d)], reveal, normal=-ey)
            if y0 > yb[0] + 1e-6:
                self.quad(mat, [P(u0, y0), P(u0, y0, d), P(u1, y0, d), P(u1, y0)], reveal, normal=ey)
            wall_part = self.cur_part
            is_door = y0 <= yb[0] + 1e-6 or o.get("part") in ("doors", "rollup_door")
            self.set_part(o.get('part', 'doors' if is_door else 'windows'))
            self.quad(o.get('mat', mat), [P(u0, y0, d), P(u1, y0, d), P(u1, y1, d), P(u0, y1, d)], o.get('inner', paint), normal=normal)
            self.set_part(o.get('frame_part', 'frames'))
            if frame:
                f = frame
                fv = o.get('inner', paint)
                for a, b, c, e in ((u0, u0 + f, y0, y1), (u1 - f, u1, y0, y1), (u0, u1, y1 - f, y1), (u0, u1, y0, y0 + f)):
                    lo, hi = P(a, c, d - 0.01), P(b, e, d - 0.07)
                    self.box(mat, np.minimum(lo, hi), np.maximum(lo, hi), r=frame_r, paint=fv)
            if self.muntins and o.get('muntin', not is_door):
                # a cross of glazing bars, as in the Lifeucate logo's windows
                fv = o.get('inner', paint)
                m = 0.022
                um, ym = (u0 + u1) / 2, (y0 + y1) / 2
                for a, b, c, e in ((um - m, um + m, y0, y1), (u0, u1, ym - m, ym + m)):
                    lo, hi = P(a, c, d - 0.005), P(b, e, d - 0.045)
                    self.box(mat, np.minimum(lo, hi), np.maximum(lo, hi), paint=fv)
            if self.v3 and o.get('shutters'):
                self.set_part('shutters')
                sw = min(0.3, 0.45 * (u1 - u0))
                for a, b in ((u0 - 0.05 - sw, u0 - 0.05), (u1 + 0.05, u1 + 0.05 + sw)):
                    lo, hi = P(a, y0, -0.01), P(b, y1, -0.06)
                    self.box(mat, np.minimum(lo, hi), np.maximum(lo, hi), r=0.01, paint=paint)
            if self.v3 and is_door and o.get('knob', True):
                self.set_part('door_knobs')
                ku = u1 - 0.12 if u1 - u0 < 1.4 else (u0 + u1) / 2 + 0.08
                kc = P(ku, y0 + 0.45 * (y1 - y0), d - 0.04)
                self.box(mat, kc - 0.035, kc + 0.035, r=0.012, paint=paint)
            if o.get('sill') and y0 > yb[0] + 1e-6:
                self.set_part(o.get('sill_part', 'trim'))
                lo, hi = P(u0 - 0.08, y0 - 0.07, d), P(u1 + 0.08, y0 + 0.02, -0.08)
                self.box(mat, np.minimum(lo, hi), np.maximum(lo, hi), r=sill_r, paint=paint)
            self.set_part(wall_part)

    # -- striped, scalloped awning built from real geometry (v3: no painted stripes) --------
    def awning(self, x0, x1, pts, thick=0.04, paint='front', R=None, T=(0, 0, 0), stripe=0.42,
               parts=('awning', 'awning_stripes'), scallop=True):
        """sweep_x cut into stripes that alternate between two parts, with a half-round
        scallop hanging under the valance (the last profile point) of every stripe."""
        Rm = np.eye(3) if R is None else np.asarray(R, float)
        Tv = np.asarray(T, float)
        n = max(2, int(round((x1 - x0) / stripe)))
        w = (x1 - x0) / n
        zv, yv = pts[-1]
        dz = pts[-1][0] - pts[-2][0]
        keep = self.cur_part
        for i in range(n):
            a, b = x0 + i * w, x0 + (i + 1) * w
            self.set_part(parts[i % 2])
            self.sweep_x('paint', a, b, pts, thick=thick, paint=paint, ends=True, R=R, T=T)
            if scallop:
                k = 9
                ang = np.linspace(0, np.pi, k)
                xm, r = (a + b) / 2, w / 2
                ring = np.stack([xm + r * np.cos(ang), yv - r * 0.55 * np.sin(ang), np.full(k, zv)], -1)
                pos = np.concatenate([[[xm, yv, zv]], ring])
                tri = np.array([(0, j + 1, j + 2) for j in range(k - 1)])
                out = np.array([0, 0, 1.0]) if abs(dz) < 1e-6 else np.array([0, 0, np.sign(dz)])
                for sg in (1, -1):
                    off = out * sg * thick / 2
                    self.emit('paint', (pos + off) @ Rm.T + Tv, np.repeat((out * sg)[None], len(pos), 0) @ Rm.T,
                              tri if sg > 0 else tri[:, ::-1], paint if isinstance(paint, str) else 'front')
        self.set_part(keep)

    def quad(self, mat, corners, paint, double=False, normal=None):
        p = np.asarray(corners, float)
        n = _norm(np.cross(p[1] - p[0], p[3] - p[0])) if normal is None else np.asarray(normal, float)
        nrm = np.repeat(n[None], 4, 0)
        tri = np.array([[0, 1, 2], [0, 2, 3]])
        view = paint if isinstance(paint, str) and paint != 'auto' else self.pick(n, paint)
        self.emit(mat, p, nrm, tri, view)
        if double:
            self.emit(mat, p, -nrm, tri[:, ::-1], view)


def icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(sub):
        cache = {}
        nf = []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]
                V.append(m / np.linalg.norm(m))
                cache[k] = len(V) - 1
            return cache[k]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = nf
    return np.array(V), np.array(F)


def vertex_normals(P, F):
    n = np.zeros_like(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for i in range(3):
        np.add.at(n, F[:, i], fn)
    return _norm(n)

# ---------------------------------------------------------------- export ---


MATERIALS = {
    'paint': dict(alpha='OPAQUE', double=False, emissive=None),
    'cutout': dict(alpha='MASK', double=True, emissive=None),
    'window_lit': dict(alpha='OPAQUE', double=False, emissive=0.55),
    'paint_body': dict(alpha='OPAQUE', double=False, emissive=None),
    'lamp': dict(alpha='OPAQUE', double=False, emissive=0.8),
    # v3 vehicles split the body by what each part is, so glass, trim and tyres never take paint
    'glass': dict(alpha='OPAQUE', double=False, emissive=None, rough=0.15),
    'trim': dict(alpha='OPAQUE', double=False, emissive=None),
    'tyre': dict(alpha='OPAQUE', double=False, emissive=None, rough=0.95),
    'rim': dict(alpha='OPAQUE', double=False, emissive=None, rough=0.5),
}


def write_glb(path, mesh, atlas_img, name, extras=None, node_name=None):
    buf = bytearray()
    views, accessors, prims = [], [], []

    def add_view(data, target=None):
        while len(buf) % 4:
            buf.append(0)
        off = len(buf)
        buf.extend(data)
        v = dict(buffer=0, byteOffset=off, byteLength=len(data))
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    mats = []
    png = io.BytesIO()
    atlas_img.save(png, 'PNG', optimize=True)
    img_view = add_view(png.getvalue())
    for mname, g in mesh.groups.items():
        pos = np.concatenate(g['pos']).astype(np.float32)
        nrm = _norm(np.concatenate(g['nrm'])).astype(np.float32)
        uv = np.concatenate(g['uv']).astype(np.float32)
        tri = np.concatenate(g['tri'])
        idx = tri.astype(np.uint16 if len(pos) < 65535 else np.uint32).reshape(-1)
        acc = []
        for arr, typ in ((pos, 'VEC3'), (nrm, 'VEC3'), (uv, 'VEC2')):
            bv = add_view(arr.tobytes(), 34962)
            a = dict(bufferView=bv, componentType=5126, count=len(arr), type=typ)
            if arr is pos:
                a['min'] = pos.min(0).tolist()
                a['max'] = pos.max(0).tolist()
            accessors.append(a)
            acc.append(len(accessors) - 1)
        bv = add_view(idx.tobytes(), 34963)
        accessors.append(dict(bufferView=bv, componentType=5123 if idx.dtype == np.uint16 else 5125, count=len(idx), type='SCALAR'))
        spec = MATERIALS[mname]
        m = dict(name=mname, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0.0, roughnessFactor=0.92), alphaMode=spec['alpha'], doubleSided=spec['double'])
        if spec['alpha'] == 'MASK':
            m['alphaCutoff'] = 0.5
        if spec['emissive']:
            m['emissiveTexture'] = dict(index=0)
            m['emissiveFactor'] = [spec['emissive']] * 3
        mats.append(m)
        prims.append(dict(attributes=dict(POSITION=acc[0], NORMAL=acc[1], TEXCOORD_0=acc[2]), indices=len(accessors) - 1, material=len(mats) - 1))
    gltf = dict(
        asset=dict(version='2.0', generator='ModelForge lifeucate/paint forge.py'),
        scene=0, scenes=[dict(nodes=[0])],
        nodes=[dict(name=node_name or name, mesh=0, extras=extras or {})],
        meshes=[dict(name=name, primitives=prims)],
        materials=mats,
        textures=[dict(sampler=0, source=0)],
        samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
        images=[dict(bufferView=img_view, mimeType='image/png', name=name + '_atlas')],
        accessors=accessors, bufferViews=views, buffers=[dict(byteLength=0)],
    )
    while len(buf) % 4:
        buf.append(0)
    gltf['buffers'][0]['byteLength'] = len(buf)
    js = json.dumps(gltf, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    with open(path, 'wb') as f:
        f.write(out)
    return dict(bytes=len(out), sha256=hashlib.sha256(out).hexdigest(), tris=mesh.tris())


def write_glb_nodes(path, parts, atlas_img, name, extras=None, mat_extras=None):
    """Like write_glb, but one node per part: parts = [(node_name, Mesh, (tx, ty, tz)), ...].
    Each part's positions are relative to its node's translation (a wheel's pivot is its axle).
    All parts share one texture; a material name appears once."""
    buf = bytearray()
    views, accessors, meshes, nodes, mats, mat_index = [], [], [], [], [], {}

    def add_view(data, target=None):
        while len(buf) % 4:
            buf.append(0)
        off = len(buf)
        buf.extend(data)
        v = dict(buffer=0, byteOffset=off, byteLength=len(data))
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    png = io.BytesIO()
    atlas_img.save(png, 'PNG', optimize=True)
    img_view = add_view(png.getvalue())
    tris = 0
    for node_name, mesh, t in parts:
        prims = []
        for mname, g in mesh.groups.items():
            pos = np.concatenate(g['pos']).astype(np.float32)
            nrm = _norm(np.concatenate(g['nrm'])).astype(np.float32)
            uv = np.concatenate(g['uv']).astype(np.float32)
            tri = np.concatenate(g['tri'])
            tris += len(tri)
            idx = tri.astype(np.uint16 if len(pos) < 65535 else np.uint32).reshape(-1)
            acc = []
            for arr, typ in ((pos, 'VEC3'), (nrm, 'VEC3'), (uv, 'VEC2')):
                bv = add_view(arr.tobytes(), 34962)
                a = dict(bufferView=bv, componentType=5126, count=len(arr), type=typ)
                if arr is pos:
                    a['min'] = pos.min(0).tolist()
                    a['max'] = pos.max(0).tolist()
                accessors.append(a)
                acc.append(len(accessors) - 1)
            bv = add_view(idx.tobytes(), 34963)
            accessors.append(dict(bufferView=bv, componentType=5123 if idx.dtype == np.uint16 else 5125, count=len(idx), type='SCALAR'))
            if mname not in mat_index:
                spec = MATERIALS[mname]
                m = dict(name=mname, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0.0, roughnessFactor=spec.get('rough', 0.8)), alphaMode=spec['alpha'], doubleSided=spec['double'])
                if spec['alpha'] == 'MASK':
                    m['alphaCutoff'] = 0.5
                if spec['emissive']:
                    m['emissiveTexture'] = dict(index=0)
                    m['emissiveFactor'] = [spec['emissive']] * 3
                if mat_extras and mname in mat_extras:
                    m['extras'] = mat_extras[mname]
                mats.append(m)
                mat_index[mname] = len(mats) - 1
            prims.append(dict(attributes=dict(POSITION=acc[0], NORMAL=acc[1], TEXCOORD_0=acc[2]), indices=len(accessors) - 1, material=mat_index[mname]))
        meshes.append(dict(name=node_name, primitives=prims))
        nd = dict(name=node_name, mesh=len(meshes) - 1)
        if any(abs(v) > 0 for v in t):
            nd['translation'] = [float(v) for v in t]
        nodes.append(nd)
    root = dict(name=name, children=list(range(1, len(nodes) + 1)), extras=extras or {})
    gltf = dict(
        asset=dict(version='2.0', generator='ModelForge lifeucate/paint forge.py'),
        scene=0, scenes=[dict(nodes=[0])],
        nodes=[root] + [dict(n, **({}) ) for n in nodes],
        meshes=meshes, materials=mats,
        textures=[dict(sampler=0, source=0)],
        samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
        images=[dict(bufferView=img_view, mimeType='image/png', name=name + '_atlas')],
        accessors=accessors, bufferViews=views, buffers=[dict(byteLength=0)],
    )
    while len(buf) % 4:
        buf.append(0)
    gltf['buffers'][0]['byteLength'] = len(buf)
    js = json.dumps(gltf, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    with open(path, 'wb') as f:
        f.write(out)
    return dict(bytes=len(out), sha256=hashlib.sha256(out).hexdigest(), tris=int(tris))


# ------------------------------------------------- v3: flat paintable parts ---

def _srgb_to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hex_rgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


def write_glb_painted(path, painter, palette, name, extras=None, order=None, label=None):
    """One node per part from painter.log, each with its own flat-colour material named for the
    part, so ModelForge's tap-a-part painter can recolour it. palette: part -> dict(color='#rrggbb',
    glow=0..1, rough=0..1, decal=dict(img=PIL image, axis='z'|'x', center=(u, v), size=(w, h))).
    Only a decal part carries a texture (its own small image); every other part is flat colour."""
    groups = {}
    for part, mat, pos, nrm, tri in painter.log:
        if len(tri) == 0:
            continue
        g = groups.setdefault(part, dict(pos=[], nrm=[], tri=[], n=0, double=False))
        g['pos'].append(pos)
        g['nrm'].append(nrm)
        g['tri'].append(tri + g['n'])
        g['n'] += len(pos)
        g['double'] |= MATERIALS[mat]['double']
    missing = sorted(set(groups) - set(palette))
    if missing:
        raise ValueError('no colour for parts: %s' % missing)
    names = [p for p in (order or []) if p in groups] + sorted(p for p in groups if p not in (order or []))
    buf = bytearray()
    views, accessors, meshes, nodes, mats, images, textures = [], [], [], [], [], [], []

    def add_view(data, target=None):
        while len(buf) % 4:
            buf.append(0)
        off = len(buf)
        buf.extend(data)
        v = dict(buffer=0, byteOffset=off, byteLength=len(data))
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    texcache = {}
    tris = 0
    lo_all, hi_all = np.full(3, np.inf), np.full(3, -np.inf)
    for part in names:
        g, spec = groups[part], palette[part]
        pos = np.concatenate(g['pos']).astype(np.float32)
        nrm = _norm(np.concatenate(g['nrm'])).astype(np.float32)
        tri = np.concatenate(g['tri'])
        tris += len(tri)
        lo_all, hi_all = np.minimum(lo_all, pos.min(0)), np.maximum(hi_all, pos.max(0))
        attrs = {}
        for key, arr in (('POSITION', pos), ('NORMAL', nrm)):
            bv = add_view(arr.tobytes(), 34962)
            a = dict(bufferView=bv, componentType=5126, count=len(arr), type='VEC3')
            if key == 'POSITION':
                a['min'], a['max'] = pos.min(0).tolist(), pos.max(0).tolist()
            accessors.append(a)
            attrs[key] = len(accessors) - 1
        dec = spec.get('decal')
        if dec:
            u = pos[:, 0] if dec.get('axis', 'z') == 'z' else (-pos[:, 2] if dec.get('flip') else pos[:, 2])
            # 'auto' fits the picture to the part's own extent in the decal plane
            cu, cv = ((u.min() + u.max()) / 2, (pos[:, 1].min() + pos[:, 1].max()) / 2) if dec.get('center', 'auto') == 'auto' \
                else dec['center']
            w, h = (u.max() - u.min(), pos[:, 1].max() - pos[:, 1].min()) if dec.get('size', 'auto') == 'auto' else dec['size']
            uv = np.stack([(u - cu) / w + 0.5, 0.5 - (pos[:, 1] - cv) / h], -1).astype(np.float32)
            bv = add_view(uv.tobytes(), 34962)
            accessors.append(dict(bufferView=bv, componentType=5126, count=len(uv), type='VEC2'))
            attrs['TEXCOORD_0'] = len(accessors) - 1
        tex = None if dec else spec.get('tex')
        if tex:  # v4 surface detail: box-projected uv for the tiling normal and occlusion maps
            import texmaps
            nb, ab, tile = texmaps.maps(tex)
            uv = texmaps.box_uv(pos, nrm, tile)
            bv = add_view(uv.tobytes(), 34962)
            accessors.append(dict(bufferView=bv, componentType=5126, count=len(uv), type='VEC2'))
            attrs['TEXCOORD_0'] = len(accessors) - 1
        idx = tri.astype(np.uint16 if len(pos) < 65535 else np.uint32).reshape(-1)
        bv = add_view(idx.tobytes(), 34963)
        accessors.append(dict(bufferView=bv, componentType=5123 if idx.dtype == np.uint16 else 5125, count=len(idx), type='SCALAR'))
        rgb = hex_rgb(spec['color'])
        pbr = dict(baseColorFactor=[float(v) for v in _srgb_to_linear(rgb)] + [1.0], metallicFactor=0.0,
                   roughnessFactor=float(spec.get('rough', 0.72)))
        m = dict(name=part, pbrMetallicRoughness=pbr, alphaMode='OPAQUE', doubleSided=bool(g['double']))
        if dec:
            png = io.BytesIO()
            dec['img'].convert('RGB').save(png, 'PNG', optimize=True)
            images.append(dict(bufferView=add_view(png.getvalue()), mimeType='image/png', name='%s_%s' % (name, part)))
            textures.append(dict(sampler=0, source=len(images) - 1))
            pbr['baseColorTexture'] = dict(index=len(textures) - 1)
            pbr['baseColorFactor'] = [1.0, 1.0, 1.0, 1.0]
        if tex:
            if tex not in texcache:
                for kind, data in (('normal', nb), ('occlusion', ab)):
                    images.append(dict(bufferView=add_view(data), mimeType='image/png', name='%s_%s' % (tex, kind)))
                    textures.append(dict(sampler=1, source=len(images) - 1))
                texcache[tex] = (len(textures) - 2, len(textures) - 1)
            ni, oi = texcache[tex]
            m['normalTexture'] = dict(index=ni, scale=float(spec.get('bump', 1.0)))
            m['occlusionTexture'] = dict(index=oi, strength=float(spec.get('ao', 1.0)))
        if spec.get('glow'):
            m['emissiveFactor'] = [float(v) * spec['glow'] for v in _srgb_to_linear(rgb)]
        m['extras'] = dict(part=part, label=(label or {}).get(part, part.replace('_', ' ')), paintable=True, color=spec['color'])
        if tex:
            m['extras']['surface'] = tex
        mats.append(m)
        meshes.append(dict(name=part, primitives=[dict(attributes=attrs, indices=len(accessors) - 1, material=len(mats) - 1)]))
        nodes.append(dict(name=part, mesh=len(meshes) - 1))
    root = dict(name=name, children=list(range(1, len(nodes) + 1)), extras=extras or {})
    gltf = dict(
        asset=dict(version='2.0', generator='ModelForge lifeucate/paint forge.py (paintable parts)'),
        scene=0, scenes=[dict(nodes=[0])], nodes=[root] + nodes,
        meshes=meshes, materials=mats, accessors=accessors, bufferViews=views, buffers=[dict(byteLength=0)],
    )
    if images:
        samplers = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
        if texcache:  # tiling surface maps repeat
            samplers.append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497))
        gltf.update(images=images, textures=textures, samplers=samplers)
    while len(buf) % 4:
        buf.append(0)
    gltf['buffers'][0]['byteLength'] = len(buf)
    js = json.dumps(gltf, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    with open(path, 'wb') as f:
        f.write(out)
    return dict(bytes=len(out), sha256=hashlib.sha256(out).hexdigest(), tris=int(tris), parts=names,
                size=(hi_all - lo_all).round(2).tolist())
