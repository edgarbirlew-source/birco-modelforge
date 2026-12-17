"""Bank, Town Hall and supply store, fit to the approved drawings in lifeucate/paint/refs/.

Edgar approved the three drawings on 2026-12-17 ("Renders are good"):
    refs/bank-views.png      (style-sheets run 20261217T183545Z, bank_fix)
    refs/townhall-views.png  (style-sheets run 20261217T182543Z, townhall)
    refs/supply-views.png    (style-sheets run 20261217T183545Z, supply_fix)

Same method as the approved bakery.py and house.py: the shape follows the drawing's outline, and every face is
painted by projecting it through the view it faces. Walls behind columns and props take a copy of the view with
those parts painted out, roofs and plain walls use small tiles cut from the drawing, and every part that stands
out from a wall (columns, steps, pediments, the clock tower, the awning, the sign, lamps, the cash machine,
lumber, bushes) is modelled as its own piece.

Scale: the drawings carry no dimensions (MF-R003: a render is never a source of size). The one fixed size is
the brief's door height, 2.2 m, which matches the town's other doors and Milo (1.28 m). Each drawing's pixels per
metre come from its front door; every other size follows the drawing's proportions.

World: Y up, +Z front, +X the right of the front view, 1 unit = 1 m. Origin: front-centre of the building on the
ground (the underside of the paving slab), as in bakery.py.

Run: python3 civic.py <out dir> [bank|townhall|supply ...]
"""
import sys
import numpy as np
from PIL import Image

from forge import Atlas, View, Painter, cutout_alpha, fill_bg, patch, rot_y

Y0 = 0.2  # top of the paving slab, where the walls start


# ---------------------------------------------------------------- helpers ----

def tile_into(img, dst, src):
    """Fill box dst of img by repeating the pixels of box src (wall behind a column, a bush or a sign)."""
    img = img.copy()
    t = img.crop(src)
    w, h = t.size
    for y in range(dst[1], dst[3], h):
        for x in range(dst[0], dst[2], w):
            img.paste(t.crop((0, 0, min(w, dst[2] - x), min(h, dst[3] - y))), (x, y))
    return img


def tile(src, box, size):
    """Repeat a crop of the drawing into a size x size patch (brick, stone, roof, siding, leaves)."""
    t = src.crop(box)
    out = Image.new('RGBA', (size, size))
    w, h = t.size
    for y in range(0, size, h):
        for x in range(0, size, w):
            out.paste(t if ((x // w + y // h) % 2 == 0) else t.transpose(Image.FLIP_LEFT_RIGHT), (x, y))
    return out


def flat(slot, x, y):
    """One flat colour picked from the drawing at pixel (x, y)."""
    return View(slot, 'x', x, 0, y, 0, 0)


def prism_z(p, mat, pts, z0, z1, front, sides, back=None):
    """A solid with the cross-section pts [(x, y), ...] (counter-clockwise, seen from the front), running from
    z0 (back) to z1 (front). front: view for the front face; sides: view for the side faces."""
    pts = np.asarray(pts, float)
    n = len(pts)
    for z, s, view in ((z1, 1, front), (z0, -1, back or sides)):
        if not isinstance(view, str):
            view = p.pick((0, 0, s), view)
        pos = np.column_stack([pts[:, 0], pts[:, 1], np.full(n, z)])
        tri = np.array([[0, i, i + 1] for i in range(1, n - 1)])
        if s < 0:
            tri = tri[:, [0, 2, 1]]
        p.emit(mat, pos, np.repeat([[0, 0, s]], n, 0).astype(float), tri, view)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        e = b - a
        nrm = np.array([e[1], -e[0], 0.0])
        nrm /= np.linalg.norm(nrm)
        q = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]
        p.quad(mat, q, sides if isinstance(sides, str) else p.pick(nrm, sides), normal=nrm)


def prism_x(p, mat, pts, x0, x1, ends, sides):
    """A solid with the cross-section pts [(z, y), ...] running along x from x0 to x1 (gable roofs, ridges).
    ends: view for the two end faces; sides: view (or facing dict) for the long faces."""
    pts = np.asarray(pts, float)
    n = len(pts)
    for x, s in ((x1, 1), (x0, -1)):
        pos = np.column_stack([np.full(n, x), pts[:, 1], pts[:, 0]])
        tri = np.array([[0, i, i + 1] for i in range(1, n - 1)])
        p.emit(mat, pos, np.repeat([[s, 0, 0]], n, 0).astype(float), tri, ends if isinstance(ends, str) else ends[s > 0])
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        e = b - a
        nrm = np.array([0.0, -e[0], e[1]])
        ln = np.linalg.norm(nrm)
        if ln < 1e-9:
            continue
        nrm /= ln
        q = [(x0, a[1], a[0]), (x0, b[1], b[0]), (x1, b[1], b[0]), (x1, a[1], a[0])]
        p.quad(mat, q, sides if isinstance(sides, str) else p.pick(nrm, sides), normal=nrm)


def bush(p, c, r, seed, slot='leaf'):
    """A leafy bush: a core clump with smaller clumps around it, painted from the drawing's own foliage."""
    rng = np.random.default_rng(seed)
    c = np.asarray(c, float)
    keep = p.cur_part
    p.set_part('bushes')
    k = 'leaf_%d' % seed
    p.views[k + 'f'] = View(slot, 'x', 64, 60, 64, 60, c[1], c[0])
    p.views[k + 's'] = View(slot, '-z', 64, 60, 64, 60, c[1], -c[2])
    view = {'front': k + 'f', 'back': k + 'f', 'side': k + 's', 'left': k + 's', 'top': k + 'f', 'bottom': k + 'f'}
    p.blob('cutout', c, r * 0.8, paint=view, seed=seed, sub=2, rough=0.18)
    for i in range(5):
        a = rng.uniform(0, 2 * np.pi)
        off = np.array([np.cos(a) * r * 0.55, rng.uniform(-0.3, 0.45) * r, np.sin(a) * r * 0.5])
        p.blob('cutout', c + off, r * rng.uniform(0.38, 0.5), paint=view, seed=seed * 7 + i, sub=1, rough=0.2)
    p.set_part(keep)


POT = [(0.0, 0.0), (0.24, 0.0), (0.26, 0.03), (0.31, 0.42), (0.33, 0.44), (0.33, 0.48), (0.27, 0.48), (0.27, 0.4)]


def potted_bush(p, x, z, r, seed, pot_view):
    keep = p.cur_part
    p.set_part('pots')
    p.lathe('paint', (x, Y0, z), POT, seg=16, paint=pot_view, cap_top=False)
    p.set_part('soil')
    p.box('paint', (x - 0.25, Y0 + 0.36, z - 0.25), (x + 0.25, Y0 + 0.4, z + 0.25), paint='soil', skip=('ny',))
    bush(p, (x, Y0 + 0.45 + r * 0.7, z), r, seed)
    p.set_part(keep)


def flower_row(p, a, b, n, seed):
    """A row of small round blooms from point a to point b (v3 flower boxes)."""
    keep = p.cur_part
    p.set_part('flowers')
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    for i in range(n):
        c = a + (b - a) * (i + 0.5) / n + np.array([0, rng.uniform(0, 0.04), 0])
        r = rng.uniform(0.08, 0.11)
        prof = [(0.0, 0.0)] + [(r * np.sin(t), r * (1 - np.cos(t))) for t in np.linspace(0.4, np.pi, 6)]
        p.lathe('paint', tuple(c), prof, seg=8, paint='front', cap_bottom=False)
    p.set_part(keep)


def sconce(p, x, y, z):
    """A wall lamp on a wall facing +z: back plate, short arm and a glowing lantern."""
    lamp = [(0.0, 0.0), (0.07, 0.02), (0.1, 0.1), (0.1, 0.22), (0.12, 0.25), (0.05, 0.3), (0.0, 0.31)]
    keep = p.cur_part
    p.set_part('lamps')
    p.lathe('lamp', (x, y, z + 0.22), lamp, seg=10, paint='lamp_glow')
    p.set_part('iron')
    p.box('paint', (x - 0.025, y + 0.27, z), (x + 0.025, y + 0.32, z + 0.22), r=0.01, paint='iron')
    p.box('paint', (x - 0.06, y + 0.1, z), (x + 0.06, y + 0.42, z + 0.03), r=0.01, paint='iron')
    p.set_part(keep)


# ------------------------------------------------------------------ bank -----
# Front view: 34 px per metre (door leaf 2.2 m), centre x = 160, slab top (Y0) at v = 497.
# Side view: front wall at u = 808, back wall at u = 985. Back view: centre 1187.5.


def cornice_strip(img, box, top, left, right):
    """Copy of img where, inside box, every row above `top` repeats row `top` and every column outside
    left..right repeats the edge column, so a moulding's soft painted edges never reach a 3D edge."""
    a = np.asarray(img).copy()
    x0, y0, x1, y1 = box
    a[y0:top, x0:x1] = a[top, x0:x1]
    a[y0:y1, x0:left] = a[y0:y1, left:left + 1]
    a[y0:y1, right:x1] = a[y0:y1, right - 1:right]
    return Image.fromarray(a)

BANK = dict(sheet='refs/bank-views.png', WX=3.5, D=5.4, H=6.38, TOP=7.47)


def bank(sheet_path, far=False):
    sheet = cutout_alpha(Image.open(sheet_path))
    WX, D, H, TOP = BANK['WX'], BANK['D'], BANK['H'], BANK['TOP']
    S, SS, SB = 34.0, 32.8, 33.6
    y = lambda v, s=S: Y0 + (497 - v) / s

    # wall copies with the columns, bushes and pots painted out
    fc = sheet
    for x0, x1 in ((62, 85), (99, 122), (209, 232), (246, 269)):
        fc = tile_into(fc, (x0, 378, x1, 478), (42, 378, 58, 470))
    fc = tile_into(fc, (34, 445, 62, 497), (42, 400, 58, 440))
    fc = tile_into(fc, (262, 445, 290, 497), (262, 400, 278, 440))
    fc = fill_bg(fc, (25, 238, 300, 500))
    sc = sheet
    sc = tile_into(sc, (808, 460, 860, 497), (870, 470, 900, 494))
    sc = tile_into(sc, (968, 455, 990, 497), (870, 470, 890, 494))
    sc = fill_bg(sc, (800, 245, 995, 500))
    sc_plain = tile_into(sc, (940, 412, 978, 460), (895, 412, 905, 460))   # the left wall has no cash machine
    bc = fill_bg(tile_into(sheet, (1290, 440, 1310, 497), (1280, 440, 1288, 494)), (1060, 240, 1325, 500))

    atlas = Atlas(2048)
    FB, SBX, BB = (20, 236, 305, 525), (795, 236, 1000, 525), (1050, 236, 1330, 525)
    atlas.add('front', sheet, FB, (0, 0, 512, 519))
    atlas.add('front_clean', fc, FB, (512, 0, 1024, 519))
    atlas.add('side', sc, SBX, (1024, 0, 1536, 799))
    atlas.add('side_plain', sc_plain, SBX, (1536, 0, 2048, 799))
    atlas.add('back', bc, BB, (0, 1024, 512, 1554))
    atlas.add('brick', tile(sheet, (1080, 380, 1100, 395), 256), (0, 0, 256, 256), (512, 1024, 768, 1280))
    atlas.add('leaf', tile(sheet, (40, 465, 56, 481), 128), (0, 0, 128, 128), (768, 1024, 896, 1152))
    atlas.add('stone', tile(sheet, (180, 488, 220, 496), 128), (0, 0, 128, 128), (896, 1024, 1024, 1152))
    # the cornice with the backdrop above and beside it filled, so its rounded top edge never shows grey
    atlas.add('cornice', cornice_strip(sheet, (0, 225, 330, 300), 251, 38, 283), (0, 225, 330, 300), (1024, 1024, 1354, 1099))

    V = {
        'front': View('front', 'x', 160, S, 497, S, Y0),
        'front_clean': View('front_clean', 'x', 160, S, 497, S, Y0),
        'side': View('side', '-z', 808, SS, 497, 32.9, Y0),
        'side_plain': View('side_plain', '-z', 808, SS, 497, 32.9, Y0),
        'back': View('back', '-x', 1187.5, SB, 497, SB, Y0),
        'brick': View('brick', 'x', 128, 30, 128, 30, Y0 + 3),
        'brick_z': View('brick', '-z', 128, 30, 128, 30, Y0 + 3),
        'stone': View('stone', 'x', 64, 30, 64, 30, 0.5),
        'stone_z': View('stone', '-z', 64, 30, 64, 30, 0.5),
        'stone_top': View('stone', 'x', 64, 30, 64, 0, 0),
        'cream': flat('front', 160, 368),
        'cream_dark': flat('front', 150, 352),
        'cornice_top': flat('front', 150, 252),
        'roof': flat('front', 150, 262),
        'slab': flat('front', 150, 514),
        'slab_top': flat('front', 100, 505),
        'soil': flat('front', 50, 470),
        'pot': flat('front', 50, 495),
        'iron': flat('back', 1063, 430),
        'lamp_glow': flat('front', 204, 415),
        'gold': flat('front', 155, 330),
        'atm': View('side', '-z', 808, SS, 497, 32.9, Y0),
        # the cornice and its dentils run round all four sides, taken from the front view's cornice
        'cornice_x': View('cornice', 'x', 160, S, 501, S, Y0),
        'cornice_bx': View('cornice', '-x', 160, S, 501, S, Y0),
        'cornice_z': View('cornice', '-z', 40, 38.0, 501, S, Y0, -0.55),
    }
    p = Painter(atlas, V)
    walls = dict(front='front_clean', side='side', back='back', left='side_plain', top='cornice_top', bottom='roof')

    # paving slab
    p.set_part('pavement')
    p.box('paint', (-4.3, 0, -D - 0.8), (4.5, Y0, 3.15), r=0 if far else 0.03,
          paint=dict(front='slab', top='slab_top', side='slab', back='slab', left='slab', bottom='slab'), skip=('ny',))
    # base course
    p.set_part('base')
    p.box('paint', (-WX - 0.05, Y0, -D - 0.05), (WX + 0.05, Y0 + 0.4, 0.05),
          paint=dict(front='stone', side='stone_z', back='stone', left='stone_z', top='stone_top'), skip=('ny',))

    p.set_part('walls')
    if far:
        p.box('paint', (-WX, Y0, -D), (WX, Y0 + H, 0), paint=walls, skip=('ny',))
    else:
        # front wall: only the door is cut in; the porch hides the rest, which is painted from the clean view
        door = dict(u0=-0.79, u1=0.88, y0=y(477), y1=y(382), depth=0.25, inner='front', mat='paint', reveal='cream', part='doors')
        if p.v3:  # flat walls: the four front windows the drawing painted on become real openings
            fw = [dict(u0=(a - 160) / S, u1=(c - 160) / S, y0=y(lo), y1=y(hi), depth=0.14, inner='front', mat='window_lit',
                       sill=True, reveal='cream') for a, c in ((70, 103), (221, 252)) for lo, hi in ((335, 295),)]
            fw += [dict(u0=(a - 160) / S, u1=(c - 160) / S, y0=y(463), y1=y(382), depth=0.14, inner='front', mat='window_lit',
                        sill=True, reveal='cream') for a, c in ((83, 101), (229, 246))]
            ops = [door] + fw
            ub = sorted({-WX, WX} | {o['u0'] for o in ops} | {o['u1'] for o in ops})
            yb = sorted({Y0, Y0 + H} | {o['y0'] for o in ops} | {o['y1'] for o in ops})
            p.facade('paint', 'pz', 0.0, ub, yb, ops, paint='front_clean', frame_r=0, sill_r=0)
        else:
            p.facade('paint', 'pz', 0.0, [-WX, -0.79, 0.88, WX], [Y0, y(477), y(382), Y0 + H], [door], paint='front_clean')
        # right wall: two storeys of arched windows; the cash machine sits by the back corner
        zs = lambda u: -(u - 808) / SS
        ys = lambda v: Y0 + (497 - v) / 32.9
        wins = []
        for u0, u1 in ((853, 885), (910, 942)):
            for v0, v1 in ((462, 390), (370, 303)):
                wins.append(dict(u0=zs(u1), u1=zs(u0), y0=ys(v0), y1=ys(v1), depth=0.14, inner='side', mat='window_lit',
                                 sill=True, reveal='cream'))
        ub = sorted({-D, 0.0} | {w['u0'] for w in wins} | {w['u1'] for w in wins})
        yb = sorted({Y0, Y0 + H} | {w['y0'] for w in wins} | {w['y1'] for w in wins})
        p.facade('paint', 'px', WX, ub, yb, wins, paint='side', frame_r=0, sill_r=0)
        # left wall: the same windows, no cash machine
        lw = [dict(w, inner='side_plain') for w in wins]
        p.facade('paint', 'nx', -WX, ub, yb, lw, paint='side_plain', frame_r=0, sill_r=0)
        # back wall: three bays on each floor
        xb = lambda u: -(u - 1187.5) / SB
        yk = lambda v: Y0 + (497 - v) / SB
        bw = []
        for u0, u1 in ((1107, 1140), (1171, 1205), (1238, 1272)):
            for v0, v1 in ((462, 393), (372, 305)):
                bw.append(dict(u0=xb(u1), u1=xb(u0), y0=yk(v0), y1=yk(v1), depth=0.14, inner='back', mat='window_lit',
                               sill=True, reveal='cream'))
        ub = sorted({-WX, WX} | {w['u0'] for w in bw} | {w['u1'] for w in bw})
        yb = sorted({Y0, Y0 + H} | {w['y0'] for w in bw} | {w['y1'] for w in bw})
        p.facade('paint', 'nz', -D, ub, yb, bw, paint='back', frame_r=0, sill_r=0)
        # cash machine set into the right wall
        p.set_part('cash_machine')
        p.box('paint', (WX - 0.02, ys(456), zs(972)), (WX + 0.12, ys(420), zs(944)), r=0.02,
              paint=dict(side='atm', front='iron', back='iron', top='iron', bottom='iron', left='iron'))
        p.box('paint', (WX + 0.1, ys(447), zs(964)), (WX + 0.2, ys(440), zs(950)), r=0.01, paint='iron')

    cor = dict(front='cornice_x', back='cornice_bx', side='cornice_z', left='cornice_z', top='cornice_top', bottom='roof')
    # cornice with its dentil band (painted from the views), flat roof inside it
    p.set_part('cornice')
    p.box('paint', (-3.95, Y0 + H, -D - 0.45), (3.95, Y0 + TOP - 0.25, 0.45), r=0 if far else 0.03,
          paint=cor)
    p.box('paint', (-4.05, Y0 + TOP - 0.25, -D - 0.55), (4.05, Y0 + TOP, 0.55), r=0 if far else 0.04, paint=cor)

    # portico: raised floor, four columns, entablature and pediment with the gold coin
    PZ = 1.6
    fl = y(477)
    p.set_part('steps')
    p.box('paint', (-3.25, Y0, 0.0), (3.4, fl, PZ), r=0 if far else 0.02,
          paint=dict(front='stone', side='stone_z', left='stone_z', back='stone', top='stone_top'), skip=('ny',))
    # steps up the middle: 4 risers of about 15 cm
    n = 4
    rise = (fl - Y0) / n
    for i in range(n):
        z1 = PZ + (n - i) * 0.32
        p.box('paint', (-1.35, Y0 + i * rise, PZ - 0.05), (1.45, Y0 + (i + 1) * rise, z1), r=0 if far else 0.015,
              paint=dict(front='stone', side='stone_z', left='stone_z', back='stone', top='stone_top'), skip=('ny',))
    ent0, ent1 = y(378), y(345)
    cols = (-2.56, -1.47, 1.76, 2.85)
    CZ = PZ - 0.35
    seg = 10 if far else 20
    p.set_part('columns')
    for cx in cols:
        if not far:
            p.box('paint', (cx - 0.33, fl, CZ - 0.33), (cx + 0.33, fl + 0.3, CZ + 0.33), r=0.03, paint='cream')
            p.box('paint', (cx - 0.33, ent0 - 0.22, CZ - 0.33), (cx + 0.33, ent0, CZ + 0.33), r=0.03, paint='cream')
        shaft = [(0.27, 0.0), (0.27, 0.06), (0.24, 0.1), (0.24, ent0 - fl - 0.52), (0.27, ent0 - fl - 0.48),
                 (0.27, ent0 - fl - 0.44)]
        p.lathe('paint', (cx, fl + 0.3, CZ), shaft, seg=seg, paint='cream',
                ripple=None if far else (16, 0.05, 0.12, ent0 - fl - 0.55), cap_top=False, cap_bottom=False)
    p.set_part('pediment')
    p.box('paint', (-3.2, ent0, -0.05), (3.35, ent1, PZ), r=0 if far else 0.02,
          paint=dict(front='front', side='cream', left='cream', back='cream', top='cream_dark', bottom='cream'))
    apex = y(290)
    px0, px1, pxa = -3.18, 3.38, 0.09
    prism_z(p, 'paint', [(px0, ent1), (px1, ent1), (pxa, apex)], -0.05, PZ - 0.05, 'front',
            dict(front='cream', side='cream_dark', left='cream_dark', top='cream_dark', back='cream'))
    if not far:
        # raking cornices along both slopes of the pediment
        p.set_part('pediment_trim')
        for (ax, ay), (bx, by) in (((px0 - 0.12, ent1 - 0.02), (pxa, apex + 0.1)), ((pxa, apex + 0.1), (px1 + 0.12, ent1 - 0.02))):
            ang = np.degrees(np.arctan2(by - ay, bx - ax))
            L = np.hypot(bx - ax, by - ay)
            cxm, cym = (ax + bx) / 2, (ay + by) / 2
            from forge import rot_z
            p.box('paint', (cxm - L / 2, cym - 0.07, -0.05), (cxm + L / 2, cym + 0.07, PZ + 0.05), r=0.02,
                  paint='cream', R=rot_z(ang), origin=(cxm, cym, 0))
        p.set_part('coin')
        coin = [(0.0, 0.0), (0.52, 0.0), (0.55, 0.03), (0.55, 0.07), (0.5, 0.1), (0.0, 0.1)]
        from forge import rot_x
        p.lathe('paint', ((165 - 160) / S, y(325), PZ - 0.06), coin, seg=32, paint='front', R=rot_x(90))
        # lamps beside the door
        p.set_part('walls')
        for lx in ((120 - 160) / S, (205 - 160) / S):
            sconce(p, lx, y(425), 0.0)
        # bushes in pots at the front corners and by the back corners
        potted_bush(p, -3.6, 0.75, 0.45, 3, 'pot')
        potted_bush(p, 3.85, 0.75, 0.45, 5, 'pot')
        potted_bush(p, -2.3, PZ + 0.55, 0.36, 11, 'pot')
        potted_bush(p, 2.6, PZ + 0.55, 0.36, 13, 'pot')
    return p, atlas


# -------------------------------------------------------------- town hall ---
# Front view: 25 px per metre (double door 2.2 m tall), wall centre x = 169.5, top of the paving (Y0) at v = 483.
# Back view: walls 1086.7..1285, centre 1185.85, 23.3 px/m across and 24.7 px/m up.
# The right wall's two window bays come from the three-quarter view; the left wall is plain brick, as drawn.

TOWNHALL = dict(sheet='refs/townhall-views.png', WX=4.26, D=7.0)


def slope_slab(p, x0, x1, z_eave, y_eave, z_ridge, y_ridge, t, paint):
    """One flat roof plane from the eave line up to the ridge, t thick, as a rotated box."""
    dz, dy = z_ridge - z_eave, y_ridge - y_eave
    L = np.hypot(dz, dy)
    ang = np.degrees(np.arctan2(dy, abs(dz)))
    from forge import rot_x
    zc, yc = (z_eave + z_ridge) / 2, (y_eave + y_ridge) / 2
    # a box lying flat, tilted about x; facing up-front when the eave is in front
    R = rot_x(ang if dz < 0 else -ang)
    p.box('paint', (x0, yc - t, zc - L / 2), (x1, yc, zc + L / 2), paint=paint, R=R, origin=(0, yc, zc))


def townhall(sheet_path, far=False):
    sheet = cutout_alpha(Image.open(sheet_path))
    WX, D = TOWNHALL['WX'], TOWNHALL['D']
    S = 25.0
    X = lambda u: (u - 169.5) / S
    Y = lambda v: Y0 + (483 - v) / S
    SBU, SBV, BC = 23.3, 24.7, 1185.85
    XB = lambda u: -(u - BC) / SBU
    YB = lambda v: Y0 + (483 - v) / SBV
    WALL, EAVE, RIDGE = Y(340), Y(326), Y(270.7)
    slope = (RIDGE - EAVE) / (D / 2)

    # the front wall with the columns, stair rails, bushes and pots painted out
    fc = sheet
    for x0, x1 in ((112, 136), (202, 224)):
        fc = tile_into(fc, (x0, 345, x1, 484), (64, 350, 82, 428))
    fc = tile_into(fc, (60, 430, 116, 484), (64, 350, 82, 428))
    fc = tile_into(fc, (222, 430, 278, 484), (257, 350, 275, 428))
    fc = fill_bg(fc, (0, 160, 330, 500))
    bc = fill_bg(sheet, (1075, 160, 1300, 490))

    atlas = Atlas(2048)
    FB, BB = (0, 160, 330, 500), (1076, 160, 1300, 490)
    atlas.add('front', sheet, FB, (0, 0, 660, 680))
    atlas.add('front_clean', fc, FB, (660, 0, 1320, 680))
    atlas.add('back', bc, BB, (1320, 0, 2048, 1073))
    atlas.add('brick', tile(sheet, (1137, 360, 1150, 445), 256), (0, 0, 256, 256), (0, 700, 256, 956))
    atlas.add('shingle', tile(sheet, (70, 292, 100, 318), 256), (0, 0, 256, 256), (256, 700, 512, 956))
    atlas.add('stone', tile(sheet, (1100, 470, 1150, 480), 128), (0, 0, 128, 128), (512, 700, 640, 828))
    atlas.add('leaf', tile(sheet, (280, 440, 296, 456), 128), (0, 0, 128, 128), (640, 700, 768, 828))
    atlas.add('backwin', bc, (1108, 346, 1135, 394), (768, 700, 868, 878))

    V = {
        'front': View('front', 'x', 169.5, S, 483, S, Y0),
        'front_clean': View('front_clean', 'x', 169.5, S, 483, S, Y0),
        'back': View('back', '-x', BC, SBU, 483, SBV, Y0),
        'brick': View('brick', 'x', 128, 23.3, 128, 24.7, 3),
        'brick_z': View('brick', '-z', 128, 23.3, 128, 24.7, 3),
        'shingle': View('shingle', 'x', 128, 30, 128, 30, 7),
        'shingle_z': View('shingle', '-z', 128, 30, 128, 30, 7),
        'stone': View('stone', 'x', 64, 30, 64, 30, 0.4),
        'stone_z': View('stone', '-z', 64, 30, 64, 30, 0.4),
        'frieze_z': View('front', '-z', 72, S, 483, S, Y0, -0.14),
        'frieze_bx': View('front', '-x', 169.5, S, 483, S, Y0),
        # the tower's sides and back take the back view's tower (open arch), scaled to the front view's heights
        'tower_x': View('back', '-z', 1180, SBU, 256.7, 28.1, Y(252), 3.5),
        'tower_b': View('back', '-x', 1180, SBU, 256.7, 28.1, Y(252), -0.15),
        'cream': flat('front', 123, 400),
        'cream_dark': flat('front', 160, 330),
        'slate': flat('front', 100, 300),
        'slab': flat('front', 150, 492),
        'slab_top': flat('front', 160, 486),
        'soil': flat('front', 57, 470),
        'pot': flat('front', 57, 478),
        'iron': flat('front', 73, 400),
        'lamp_glow': flat('front', 73, 407),
        'pole': flat('front', 22, 400),
        'chimney': flat('front', 236, 260),
    }
    p = Painter(atlas, V)
    rnd = 0 if far else 0.02

    # paving slab and stone base
    p.set_part('pavement')
    p.box('paint', (-6.8, 0, -D - 0.8), (5.9, Y0, 3.4), r=0 if far else 0.03,
          paint=dict(front='slab', top='slab_top', side='slab', back='slab', left='slab', bottom='slab'), skip=('ny',))
    p.set_part('base')
    p.box('paint', (-WX - 0.06, Y0, -D - 0.06), (WX + 0.06, Y(468), 0.06),
          paint=dict(front='stone', side='stone_z', back='stone', left='stone_z', top='stone'), skip=('ny',))

    p.set_part('walls')
    walls = dict(front='front_clean', back='back', side='brick_z', left='brick_z', top='slate', bottom='slate')
    if far:
        p.box('paint', (-WX, Y0, -D), (WX, WALL, 0), paint=walls, skip=('ny', 'py'))
    else:
        def win(u0, u1, v0, v1, inner, X=X, Y=Y, **kw):
            return dict(u0=min(X(u0), X(u1)), u1=max(X(u0), X(u1)), y0=Y(v1), y1=Y(v0), depth=0.13, inner=inner,
                        mat='window_lit', sill=False, reveal='cream', **kw)

        def wall(face, plane, lo, hi, ops, paint):
            ub = sorted({lo, hi} | {o['u0'] for o in ops} | {o['u1'] for o in ops})
            yb = sorted({Y0, WALL} | {o['y0'] for o in ops} | {o['y1'] for o in ops})
            p.facade('paint', face, plane, ub, yb, ops, paint=paint, frame_r=0, sill_r=0)

        cols = ((85, 108), (230, 253))
        ops = [win(a, b, 347, 390, 'front') for a, b in cols + ((138, 162), (176, 199))]
        ops += [win(a, b, 403, 438, 'front') for a, b in cols]
        ops.append(dict(u0=X(144), u1=X(195), y0=Y(462), y1=Y(407), depth=0.25, inner='front', mat='paint', reveal='cream', part='doors'))
        wall('pz', 0.0, -WX, WX, ops, 'front_clean')
        ops = []
        for a, b in ((1110, 1132.7), (1152.7, 1176), (1196.7, 1219.3), (1240, 1262.7)):
            for v0, v1 in ((348.3, 391.7), (405, 447.3)):
                ops.append(win(a, b, v0, v1, 'back', X=XB, Y=YB))
        wall('nz', -D, -WX, WX, ops, 'back')
        # right wall: two bays as in the three-quarter view, each window a copy of the drawing's sash
        side = []
        for zc in (-1.65, -4.0):
            for y0, y1 in ((Y(438), Y(403)), (Y(390), Y(347))):
                k = 'sw_%d_%d' % (int(-zc * 100), int(y0 * 100))
                p.views[k] = View('backwin', '-z', 1108, 27 / 0.95, 346, 48 / (y1 - y0 + 0.04), y1 + 0.02, -zc - 0.475)
                side.append(dict(u0=zc - 0.46, u1=zc + 0.46, y0=y0, y1=y1, depth=0.13, inner=k, mat='window_lit', reveal='cream'))
        wall('px', WX, -D, 0.0, side, 'brick_z')
        wall('nx', -WX, -D, 0.0, [], 'brick_z')
        p.views['leaf_top'] = View('leaf', 'x', 64, 60, 64, 60, 0)
        p.set_part('flower_boxes')
        # window boxes with flowers under the lower front windows and the right wall's lower windows
        for a, b in cols:
            p.box('paint', (X(a) - 0.12, Y(452), 0.0), (X(b) + 0.12, Y(440), 0.32), r=0.02, paint='front')
        for zc in (-1.65, -4.0):
            p.box('paint', (WX, Y(452), zc - 0.58), (WX + 0.32, Y(440), zc + 0.58), r=0.02,
                  paint=dict(side='frieze_z', front='cream', back='cream', top='leaf_top', left='cream', bottom='cream'))
        if p.v3:  # flowers on the window boxes, as drawn
            for a, b in cols:
                flower_row(p, (X(a) - 0.06, Y(440), 0.16), (X(b) + 0.06, Y(440), 0.16), 7, 61 + a)
            for zc in (-1.65, -4.0):
                flower_row(p, (WX + 0.16, Y(440), zc - 0.52), (WX + 0.16, Y(440), zc + 0.52), 7, 71 + int(-zc * 10))

    p.set_part('cornice')
    # cream frieze and cornice belt round the eaves
    p.box('paint', (-WX - 0.14, WALL, -D - 0.14), (WX + 0.14, EAVE, 0.14), r=rnd,
          paint=dict(front='front', back='frieze_bx', side='frieze_z', left='frieze_z', top='slate', bottom='cream'))
    p.set_part('walls')
    # gable ends in brick, then the two roof planes
    for sx in (1, -1):
        x = sx * WX
        pos = np.array([[x, EAVE, 0.0], [x, EAVE, -D], [x, RIDGE, -D / 2]])
        p.emit('paint', pos, np.repeat([[sx, 0, 0]], 3, 0).astype(float), np.array([[0, 1, 2]]), 'brick_z')
    p.set_part('roof')
    ov = 0.4
    roof = dict(top='shingle', front='shingle', back='shingle', side='cream', left='cream', bottom='cream')
    slope_slab(p, -WX - 0.3, WX + 0.3, ov, EAVE - ov * slope, -D / 2 + 0.01, RIDGE + 0.12, 0.16, roof)
    slope_slab(p, -WX - 0.3, WX + 0.3, -D - ov, EAVE - ov * slope, -D / 2 - 0.01, RIDGE + 0.12, 0.16, roof)
    p.box('paint', (-WX - 0.3, RIDGE + 0.02, -D / 2 - 0.1), (WX + 0.3, RIDGE + 0.14, -D / 2 + 0.1), paint='slate')
    if p.v4:  # v4: a dark fascia board along the eaves and gable rakes so the roof edge reads against the walls
        p.set_part('fascia')
        ye = EAVE - ov * slope
        for z0, z1 in ((ov, ov + 0.07), (-D - ov - 0.07, -D - ov)):
            p.box('paint', (-WX - 0.37, ye - 0.27, z0), (WX + 0.37, ye + 0.04, z1), r=0.015, paint='slate')
        for sx in (1, -1):
            xa, xb = sorted((sx * (WX + 0.3), sx * (WX + 0.37)))
            for ze, zr in ((ov + 0.07, -D / 2), (-D - ov - 0.07, -D / 2)):
                slope_slab(p, xa, xb, ze, ye + 0.04, zr, RIDGE + 0.17, 0.31, 'slate')

    # chimney and clock tower on the ridge
    p.set_part('chimney')
    p.box('paint', (X(228), RIDGE - 1.0, -3.0), (X(247), Y(258), -2.25), paint=dict(front='front', side='chimney',
          left='chimney', back='chimney', top='slate'))
    p.set_part('chimney_cap')
    p.box('paint', (X(226), Y(258), -3.05), (X(249), Y(252), -2.2), r=rnd, paint='slate')
    p.set_part('tower')
    xt, zt = 0.15, -D / 2
    tw = dict(front='front', side='tower_x', left='tower_x', back='tower_b', top='cream_dark', bottom='cream')
    p.box('paint', (xt - 1.26, RIDGE - 1.2, zt - 1.26), (xt + 1.26, Y(257), zt + 1.26), paint=tw)
    if p.v4:  # v4: a dark flashing line that follows the roof round the foot of the tower
        p.set_part('fascia')
        s2 = (RIDGE + 0.12 - (EAVE - ov * slope)) / (D / 2 + ov - 0.01)
        yf = RIDGE + 0.12 - s2 * 1.27
        for zf, zo in ((zt + 1.26, zt + 1.31), (zt - 1.31, zt - 1.26)):
            p.box('paint', (xt - 1.31, yf - 0.04, zf), (xt + 1.31, yf + 0.24, zo), r=0.015, paint='slate')
        for xa, xb in ((xt + 1.26, xt + 1.31), (xt - 1.31, xt - 1.26)):
            for zf in (zt + 1.31, zt - 1.31):
                slope_slab(p, xa, xb, zf, yf + 0.24, zt, RIDGE + 0.12 + 0.24 - s2 * 0.01, 0.3, 'slate')
    p.set_part('tower_trim')
    p.box('paint', (xt - 1.34, Y(257), zt - 1.34), (xt + 1.34, Y(252), zt + 1.34), r=rnd, paint=tw)
    p.set_part('tower')
    p.box('paint', (xt - 1.08, Y(252), zt - 1.08), (xt + 1.08, Y(212), zt + 1.08), paint=tw)
    p.set_part('tower_trim')
    p.box('paint', (xt - 1.24, Y(212), zt - 1.24), (xt + 1.24, Y(202), zt + 1.24), r=rnd, paint=tw)
    p.set_part('dome')
    dome = [(0.94, 0.0)] + [(0.94 * np.cos(a), 0.98 * 0.95 * np.sin(a)) for a in np.linspace(0.15, np.pi / 2 - 0.05, 6 if far else 9)]
    dome += [(0.07, 0.96), (0.09, 1.0), (0.1, 1.08), (0.0, 1.16)]
    p.lathe('paint', (xt, Y(202), zt), dome, seg=12 if far else 24, paint='front', cap_bottom=False)
    if not far:
        from forge import rot_x
        p.set_part('clock')
        clock = [(0.0, 0.0), (0.6, 0.0), (0.62, 0.03), (0.62, 0.06), (0.0, 0.06)]
        p.lathe('paint', (X(171.3), Y(230.7), zt + 1.08), clock, seg=28, paint='front', R=rot_x(90))

    p.set_part('steps')
    # portico: raised floor, steps with cream side walls, two columns, entablature and pediment
    PZ = 1.95
    FL = Y(462)
    stone = dict(front='stone', side='stone_z', left='stone_z', back='stone', top='slab_top')
    p.box('paint', (X(103), Y0, 0.0), (X(232), FL, PZ), r=rnd, paint=stone, skip=('ny',))
    n = 4
    rise = (FL - Y0) / n
    sx0, sx1 = X(124), X(205)
    for i in range(n):
        p.box('paint', (sx0, Y0 + i * rise, PZ - 0.05), (sx1, Y0 + (i + 1) * rise, PZ + (n - i) * 0.3), r=rnd,
              paint=stone, skip=('ny',))
    for xa in (sx0 - 0.24, sx1):
        prism_x(p, 'paint', [(PZ - 0.05, Y0), (PZ + n * 0.3 + 0.1, Y0), (PZ + n * 0.3 + 0.1, Y0 + 0.55),
                             (PZ - 0.05, FL + 0.85)], xa, xa + 0.24, 'cream', 'cream')
    ENT0, ENT1 = Y(347), Y(326)
    p.set_part('columns')
    CZ = PZ - 0.35
    for cu0, cu1 in ((116.7, 130.7), (205.7, 220)):
        cx = X((cu0 + cu1) / 2)
        if not far:
            p.box('paint', (cx - 0.34, FL, CZ - 0.34), (cx + 0.34, FL + 0.35, CZ + 0.34), r=0.03, paint='cream')
            p.box('paint', (cx - 0.34, ENT0 - 0.22, CZ - 0.34), (cx + 0.34, ENT0, CZ + 0.34), r=0.03, paint='cream')
        h = ENT0 - FL - 0.35
        p.lathe('paint', (cx, FL + 0.35, CZ), [(0.3, 0.0), (0.27, 0.08), (0.27, h - 0.3), (0.25, h - 0.22), (0.25, h)],
                seg=10 if far else 20, paint='cream', cap_top=False, cap_bottom=False)
    PX0, PX1 = X(102.7), X(231.7)
    p.set_part('pediment')
    p.box('paint', (PX0, ENT0, -0.05), (PX1, ENT1, PZ), r=rnd,
          paint=dict(front='front', side='cream', left='cream', back='cream', top='cream_dark', bottom='cream'),
          skip=('py',) if p.v4 else ())  # v4: the pediment sits on this top, so drop it (it flickered against the cornice)
    apex = Y(276.7)
    pxa = X(167)
    zb = -D / 2 + (RIDGE - apex) / slope + 0.05
    prism_z(p, 'paint', [(PX0, ENT1), (PX1, ENT1), (pxa, apex)], zb, PZ, 'front',
            dict(front='cream', side='shingle_z', left='shingle_z', top='shingle_z', back='cream'))
    if not far:
        from forge import rot_z
        p.set_part('pediment_trim')
        for (ax, ay), (bx, by) in (((PX0 - 0.15, ENT1 - 0.03), (pxa, apex + 0.12)), ((pxa, apex + 0.12), (PX1 + 0.15, ENT1 - 0.03))):
            ang = np.degrees(np.arctan2(by - ay, bx - ax))
            L = np.hypot(bx - ax, by - ay)
            cxm, cym = (ax + bx) / 2, (ay + by) / 2
            th = 0.12 if p.v4 else 0.08  # v4: a deeper raking roof edge
            p.box('paint', (cxm - L / 2, cym - th, zb), (cxm + L / 2, cym + th, PZ + 0.08), r=0.02,
                  paint=dict(front='cream', top='shingle_z', side='shingle_z', left='shingle_z', back='cream', bottom='cream'),
                  R=rot_z(ang), origin=(cxm, cym, 0))
            if p.v4:  # v4: a dark board on the front edge of the portico roof, like the main roof's fascia
                p.set_part('fascia')
                p.box('paint', (cxm - L / 2, cym - th - 0.06, PZ + 0.08), (cxm + L / 2, cym + th, PZ + 0.13), r=0.015,
                      paint='slate', R=rot_z(ang), origin=(cxm, cym, 0))
                p.set_part('pediment_trim')
        if p.v3:  # the round medallion in the pediment, as drawn
            p.lathe('paint', (pxa, (ENT1 + apex) / 2 - 0.05, PZ), [(0.0, 0.0), (0.42, 0.0), (0.44, 0.04), (0.44, 0.08), (0.3, 0.08),
                    (0.3, 0.05), (0.0, 0.05)], seg=28, paint='cream', R=rot_x(90))
        p.set_part('walls')
        # lamps by the corners and beside the door
        for lu in (73, 263, 131.7, 203.3):
            sconce(p, X(lu), Y(418), 0.0)
        # flagpole with its blue flag, left of the building
        fx, fz = X(21.7), 0.9
        p.set_part('flagpole')
        p.lathe('paint', (fx, Y0, fz), [(0.12, 0.0), (0.12, 0.25), (0.05, 0.3), (0.045, Y(302) - Y0 - 0.12),
                (0.08, Y(302) - Y0 - 0.06), (0.0, Y(302) - Y0 + 0.08)], seg=10, paint='pole')
        p.set_part('flag')
        p.quad('cutout', [(X(3.3), Y(342), fz), (X(20), Y(342), fz), (X(20), Y(315), fz), (X(3.3), Y(315), fz)],
               'front', double=True)
        p.set_part('walls')
        # bushes and flower pots
        bush(p, (-WX - 0.55, Y0 + 0.65, 0.55), 0.75, 21)
        bush(p, (-WX + 0.25, Y0 + 0.45, 0.75), 0.5, 23)
        bush(p, (WX + 0.6, Y0 + 0.7, 0.45), 0.8, 25)
        bush(p, (WX - 0.1, Y0 + 0.45, 0.8), 0.5, 27)
        bush(p, (WX + 0.6, Y0 + 0.6, -D + 0.4), 0.65, 29)
        bush(p, (-WX - 0.5, Y0 + 0.6, -D + 0.3), 0.6, 31)
        potted_bush(p, -WX - 0.35, 1.6, 0.3, 33, 'pot')
        potted_bush(p, WX + 0.5, 1.5, 0.3, 35, 'pot')
    return p, atlas


# ----------------------------------------------------------- supply store ---
# The brick false front from the front view (45.5 px per metre: double door 2.2 m tall, centre x = 161.3, ground
# v = 495) is joined to the blue shed behind it. The shed's right wall is the roll-up door face (three-quarter
# view, walls 775..971), its left wall the window face (side view, walls 549..655), and its back the back view
# (walls 1090..1311). The shed's walls stop below the false front's top, so the brick front reads as the face of
# the store from the street, as Edgar approved.

SUPPLY = dict(sheet='refs/supply-views.png', FX=2.61, WX=2.55, D=5.0, WALL=4.0)


def supply(sheet_path, far=False):
    sheet = cutout_alpha(Image.open(sheet_path))
    FX, WX, D, WALL = SUPPLY['FX'], SUPPLY['WX'], SUPPLY['D'], SUPPLY['WALL']
    S = 45.5
    X = lambda u: (u - 161.3) / S
    Y = lambda v: Y0 + (495 - v) / S
    Z0 = -0.3                      # the shed starts just behind the false front
    ZB = Z0 - D
    SR, SRV = 191 / D, 168.5 / WALL     # right wall (roll-up face)
    SL, SLV = 106 / D, 148 / WALL       # left wall (window face)
    SB, SBV = 221 / (2 * WX), 165 / WALL  # back wall
    zr = lambda u: Z0 - (u - 780) / SR
    yr = lambda v: Y0 + (492.5 - v) / SRV
    xb = lambda u: -(u - 1200.5) / SB
    yb = lambda v: Y0 + (490 - v) / SBV

    fc = sheet
    fc = tile_into(fc, (42, 440, 75, 462), (45, 410, 70, 432))
    fc = tile_into(fc, (42, 462, 124, 496), (205, 462, 225, 494))
    fc = tile_into(fc, (226, 462, 292, 496), (205, 462, 225, 494))
    fc = tile_into(fc, (253, 425, 292, 462), (258, 400, 278, 422))
    fc = fill_bg(fc, (0, 220, 330, 520))
    rc = tile_into(sheet, (772, 395, 832, 494), (860, 326, 900, 356))   # lumber and bushes painted out of the right wall
    rc = tile_into(rc, (772, 326, 792, 395), (860, 326, 880, 356))
    rc = tile_into(rc, (935, 440, 972, 493), (940, 395, 965, 435))
    rc = tile_into(rc, (830, 478, 935, 493), (850, 330, 880, 345))
    rc = fill_bg(rc, (760, 270, 1000, 505))
    bcl = tile_into(sheet, (1092, 455, 1166, 491), (1095, 400, 1108, 440))  # cement bags painted out of the back
    bcl = tile_into(bcl, (1232, 455, 1311, 491), (1240, 400, 1270, 440))
    bcl = fill_bg(bcl, (1075, 270, 1330, 505))

    atlas = Atlas(2048)
    FB = (0, 220, 330, 520)
    RB, LB, BB = (760, 270, 1000, 505), (540, 280, 665, 500), (1075, 270, 1330, 505)
    atlas.add('front', sheet, FB, (0, 0, 660, 600))
    atlas.add('front_clean', fc, FB, (660, 0, 1320, 600))
    atlas.add('right', sheet, RB, (1320, 0, 1800, 470))
    atlas.add('right_clean', rc, RB, (1320, 470, 1800, 940))
    atlas.add('left', fill_bg(sheet, (540, 270, 670, 505)), LB, (1800, 0, 2048, 437))
    atlas.add('back', sheet, BB, (0, 600, 510, 1070))
    atlas.add('back_clean', bcl, BB, (510, 600, 1020, 1070))
    atlas.add('cream_brick', tile(sheet, (45, 395, 68, 430), 128), (0, 0, 128, 128), (1020, 600, 1148, 728))
    atlas.add('red_brick', tile(sheet, (282, 345, 290, 400), 128), (0, 0, 128, 128), (1148, 600, 1276, 728))
    atlas.add('leaf', tile(sheet, (268, 430, 284, 446), 128), (0, 0, 128, 128), (0, 1070, 128, 1198))
    atlas.add('wood', tile(sheet, (870, 455, 930, 470), 128), (0, 0, 128, 128), (128, 1070, 256, 1198))

    V = {
        'front': View('front', 'x', 161.3, S, 495, S, Y0),
        'front_clean': View('front_clean', 'x', 161.3, S, 495, S, Y0),
        'right': View('right', '-z', 780, SR, 492.5, SRV, Y0, -Z0),
        'right_clean': View('right_clean', '-z', 780, SR, 492.5, SRV, Y0, -Z0),
        'left': View('left', 'z', 655, SL, 470, SLV, Y0, Z0),
        'back': View('back', '-x', 1200.5, SB, 490, SBV, Y0),
        'back_clean': View('back_clean', '-x', 1200.5, SB, 490, SBV, Y0),
        'cap_z': View('back', '-z', 1090, 39.0, 490, SBV, Y0, -Z0),
        'cap_x': View('back', 'x', 1200.5, SB, 490, SBV, Y0),
        'cream_brick': View('cream_brick', 'x', 64, 45, 64, 45, 2),
        'cream_brick_z': View('cream_brick', '-z', 64, 45, 64, 45, 2),
        'red_brick': View('red_brick', '-z', 64, 45, 64, 45, 2),
        'wood': View('wood', 'x', 64, 45, 64, 45, 0.3),
        'wood_z': View('wood', '-z', 64, 45, 64, 45, 0.3),
        'roof': flat('right', 880, 285),
        'roof_dark': flat('right', 900, 282),
        'cap_top': flat('back', 1200, 296),
        'trim': flat('front', 150, 322),
        'slab': flat('front', 150, 505),
        'slab_top': flat('front', 150, 498),
        'grass': flat('right', 760, 497),
        'soil': flat('front', 300, 470),
        'pot': flat('front', 303, 480),
        'iron': flat('front', 52, 382),
        'lamp_glow': flat('front', 52, 402),
        'chimney': flat('right', 915, 266),
        'board': flat('front', 48, 470),
        'frame': flat('front', 37, 470),
    }
    p = Painter(atlas, V)
    rnd = 0 if far else 0.02

    # pavement in front, grass round the shed
    p.set_part('pavement')
    p.box('paint', (-3.4, 0, -0.1), (3.5, Y0, 1.7), r=0 if far else 0.03,
          paint=dict(front='slab', top='slab_top', side='slab', back='slab', left='slab'), skip=('ny',))
    p.set_part('lawn')
    p.box('paint', (-3.4, 0, ZB - 0.9), (4.0, Y0 - 0.02, -0.1), paint=dict(top='grass', front='slab', side='slab',
          back='slab', left='slab'), skip=('ny',))

    # the shed
    p.set_part('shed')
    shed = dict(front='right', side='right', back='back', left='left', top='roof', bottom='roof')
    if far:
        p.box('paint', (-WX, Y0, ZB), (WX, Y0 + WALL, Z0), paint=dict(side='right', left='left', back='back',
              front='back', top='roof'), skip=('ny', 'pz'))
    else:
        roll = dict(u0=zr(934), u1=zr(837.5), y0=Y0, y1=yr(385), depth=0.18, inner='right', mat='paint', reveal='trim', part='rollup_door', knob=False)
        ub = sorted({ZB, Z0, roll['u0'], roll['u1']})
        p.facade('paint', 'px', WX, ub, [Y0, roll['y1'], Y0 + WALL], [roll], paint='right_clean', frame=0)
        wl = dict(u0=Z0 + (587 - 655) / SL, u1=Z0 + (612 - 655) / SL, y0=Y0 + (470 - 440) / SLV,
                  y1=Y0 + (470 - 392) / SLV, depth=0.12, inner='left', mat='window_lit', reveal='trim', sill=True)
        p.facade('paint', 'nx', -WX, sorted({ZB, Z0, wl['u0'], wl['u1']}), [Y0, wl['y0'], wl['y1'], Y0 + WALL], [wl],
                 paint='left', frame_r=0, sill_r=0)
        bw = dict(u0=xb(1161), u1=xb(1111), y0=yb(445), y1=yb(391), depth=0.12, inner='back', mat='window_lit',
                  reveal='trim', sill=True)
        bd = dict(u0=xb(1227.5), u1=xb(1170), y0=Y0, y1=yb(402.5), depth=0.12, inner='back', mat='paint', reveal='trim', part='doors')
        p.facade('paint', 'nz', ZB, sorted({-WX, WX, bw['u0'], bw['u1'], bd['u0'], bd['u1']}),
                 sorted({Y0, Y0 + WALL, bw['y0'], bw['y1'], bd['y1']}), [bw, bd], paint='back_clean',
                 frame_r=0, sill_r=0)
        # the roll-up door's header box
        p.set_part('header')
        p.box('paint', (WX, yr(385), zr(944)), (WX + 0.22, yr(362.5), zr(831)), r=0.05,
              paint=dict(side='right', top='trim', bottom='trim', front='trim', back='trim'))
    # brown band and cream cap round the shed roof, low dark roof inside it, chimney
    p.set_part('roof_trim')
    band = dict(front='cap_x', back='back', side='cap_z', left='cap_z', top='cap_top', bottom='roof')
    p.box('paint', (-WX - 0.12, Y0 + WALL, ZB - 0.12), (WX + 0.12, yb(310), Z0), paint=band)
    p.box('paint', (-WX - 0.25, yb(310), ZB - 0.25), (WX + 0.25, yb(296), Z0), r=rnd, paint=band)
    p.set_part('roof')
    p.box('paint', (-WX + 0.2, yb(296) - 0.1, ZB + 0.3), (WX - 0.2, yb(296) + 0.12, Z0 - 0.1), paint='roof_dark')
    p.set_part('chimney')
    p.box('paint', (0.6, yb(296), -3.6), (1.25, yb(296) + 0.55, -3.0), paint='chimney')
    p.set_part('chimney_cap')
    p.box('paint', (0.55, yb(296) + 0.55, -3.65), (1.3, yb(296) + 0.65, -2.95), r=rnd, paint='roof_dark')

    # the brick false front
    p.set_part('storefront')
    TOP = Y(288)
    front = dict(front='front_clean', side='red_brick', left='red_brick', back='cream_brick', top='trim', bottom='trim')
    if far:
        p.box('paint', (-FX, Y0, -0.35), (FX, TOP, 0.0), paint=front, skip=('ny',))
    else:
        ops = [dict(u0=X(73), u1=X(123), y0=Y(460), y1=Y(388), depth=0.16, inner='front', mat='window_lit', reveal='trim'),
               dict(u0=X(202.7), u1=X(253.3), y0=Y(460), y1=Y(388), depth=0.16, inner='front', mat='window_lit', reveal='trim'),
               dict(u0=X(126), u1=X(199.3), y0=Y0, y1=Y(391.7), depth=0.2, inner='front', mat='paint', reveal='trim', part='doors')]
        ub = sorted({-FX, FX} | {o['u0'] for o in ops} | {o['u1'] for o in ops})
        yb_ = sorted({Y0, TOP} | {o['y0'] for o in ops} | {o['y1'] for o in ops})
        p.facade('paint', 'pz', 0.0, ub, yb_, ops, paint='front_clean', frame_r=0)
        for name, plane, sgn in (('px', FX, 1), ('nx', -FX, -1)):
            p.quad('paint', [(plane, Y0, 0.0), (plane, Y0, -0.35), (plane, TOP, -0.35), (plane, TOP, 0.0)][::sgn],
                   'red_brick', normal=(sgn, 0, 0))
        p.quad('paint', [(-FX, Y0, -0.35), (FX, Y0, -0.35), (FX, TOP, -0.35), (-FX, TOP, -0.35)], 'cream_brick',
               normal=(0, 0, -1))
        p.quad('paint', [(-FX, TOP, 0.0), (FX, TOP, 0.0), (FX, TOP, -0.35), (-FX, TOP, -0.35)], 'trim', normal=(0, 1, 0))
    # belt course over the awning, corner caps and the sign board
    p.set_part('trim')
    p.box('paint', (X(36.7), Y(328), -0.35), (X(295), Y(318), 0.28), r=rnd,
          paint=dict(front='front', side='trim', left='trim', back='trim', top='trim', bottom='trim'))
    for u0, u1 in ((40, 66.7), (263, 290)):
        p.box('paint', (X(u0), Y(288), -0.4), (X(u1), Y(275), 0.08), r=rnd,
              paint=dict(front='front', side='trim', left='trim', back='trim', top='trim', bottom='trim'))
    p.set_part('sign_frame')
    p.box('paint', (X(83.3), Y(316.7), 0.0), (X(241.7), Y(245), 0.16), r=0 if far else 0.06,
          paint=dict(front='front', side='trim', left='trim', back='trim', top='trim', bottom='trim'))
    if p.v3:  # the wrench-and-hammer board inset in its frame, as its own decal part
        p.set_part('sign')
        p.box('paint', (X(90), Y(310), 0.12), (X(235), Y(251.5), 0.19), r=0.03, paint='front')
    # striped awning: a sloped canvas and its scalloped front edge
    AZ, AY = 1.15, Y(362)
    if p.v3:
        p.awning(X(36.7), X(280), [(0.0, Y(328)), (AZ, AY), (AZ, Y(374))], thick=0.04, paint='front', stripe=0.36)
    else:
      p.quad('paint', [(X(36.7), Y(328), 0.0), (X(36.7), AY, AZ), (X(280), AY, AZ), (X(280), Y(328), 0.0)], 'front',
           double=True)
      p.quad('cutout', [(X(36.7), AY, AZ), (X(36.7), Y(380), AZ), (X(280), Y(380), AZ), (X(280), AY, AZ)], 'front',
             double=True)
      for xa in (X(36.7), X(280)):
          pos = np.array([[xa, Y(328), 0.0], [xa, AY, AZ], [xa, Y(380), AZ]])
          p.emit('paint', pos, np.repeat([[1.0, 0, 0]], 3, 0), np.array([[0, 1, 2]]), 'trim')
          p.emit('paint', pos, np.repeat([[-1.0, 0, 0]], 3, 0), np.array([[0, 2, 1]]), 'trim')
    p.set_part('walls')

    if not far:
        for lu in (51.7, 268.3):
            sconce(p, X(lu), Y(412), 0.0)
        # chalkboard A-frame on the pavement
        from forge import rot_x
        cx0, cx1, ch = X(31.7), X(73.3), Y(443) - Y0
        p.set_part('chalkboard_frame')
        for sgn in (1, -1):
            R = rot_x(-12 * sgn)
            p.box('paint', (cx0, Y0, 0.9 - 0.02), (cx1, Y0 + ch, 0.9 + 0.02), paint='front', R=R, origin=(0, Y0, 0.9))
        if p.v3:  # the slate panel on each face of the A-frame
            p.set_part('chalkboard')
            for sgn in (1, -1):
                R = rot_x(-12 * sgn)
                z = 0.9 + sgn * 0.025
                p.box('paint', (cx0 + 0.07, Y0 + 0.28, z - 0.006), (cx1 - 0.07, Y0 + ch - 0.07, z + 0.006), paint='front',
                      R=R, origin=(0, Y0, 0.9))
        p.set_part('walls')
        # pots and bushes along the front
        potted_bush(p, X(101.7), 0.45, 0.22, 41, 'pot')
        potted_bush(p, X(241), 0.45, 0.22, 43, 'pot')
        p.set_part('pots')
        p.lathe('paint', (X(277.5), Y0, 0.55), [(0.0, 0.0), (0.34, 0.0), (0.36, 0.05), (0.4, 0.6), (0.33, 0.62)],
                seg=16, paint='pot', cap_top=True)
        p.set_part('walls')
        bush(p, (X(277.5), Y0 + 1.05, 0.55), 0.5, 45)
        bush(p, (X(305), Y0 + 0.4, 0.4), 0.38, 47)
        bush(p, (X(20), Y0 + 0.35, 0.4), 0.33, 49)
        # roll-up side: lumber stack leaning on the wall, and the wooden loading bench
        p.set_part('lumber')
        rng = np.random.default_rng(5)
        for i in range(6):
            z = zr(792 + i * 8.5)
            h = yr(410 + rng.uniform(-6, 12)) - Y0
            ang = rng.uniform(-6, 2)
            p.box('paint', (WX + 0.06 + 0.05 * (i % 3), Y0 + 0.1, z - 0.11), (WX + 0.12 + 0.05 * (i % 3), Y0 + 0.1 + h, z + 0.11),
                  paint=dict(side='right', left='wood_z', front='wood', back='wood', top='wood', bottom='wood'),
                  R=rot_x(ang), origin=(0, Y0, z))
        p.box('paint', (WX + 0.03, Y0, zr(842)), (WX + 0.5, Y0 + 0.12, zr(792)), paint='wood_z')
        p.set_part('bench')
        bx0, bx1 = WX + 0.25, WX + 1.05
        p.box('paint', (bx0, Y0 + 0.4, zr(965)), (bx1, Y0 + 0.52, zr(847.5)), r=0.02,
              paint=dict(side='wood_z', left='wood_z', front='wood', back='wood', top='wood', bottom='wood'))
        for z in (zr(955), zr(857)):
            for xx in (bx0 + 0.05, bx1 - 0.13):
                p.box('paint', (xx, Y0, z - 0.04), (xx + 0.08, Y0 + 0.4, z + 0.04), paint='wood_z')
            p.box('paint', (bx0 + 0.02, Y0 + 0.52, z - 0.04), (bx0 + 0.1, Y0 + 0.95, z + 0.04), paint='wood_z')
        p.set_part('walls')
        for z in (zr(815), zr(952.5)):
            sconce_x(p, WX, yr(372), z)
        sconce_x(p, -WX, Y0 + (470 - 365) / SLV, Z0 + (575 - 655) / SL, side=-1)
        for z in (zr(1005), ):
            pass
        bush(p, (WX + 0.4, Y0 + 0.45, Z0 + 0.1), 0.5, 51)
        bush(p, (-WX - 0.35, Y0 + 0.5, -1.0), 0.5, 53)
        bush(p, (-WX - 0.35, Y0 + 0.5, ZB + 0.6), 0.55, 55)
        bush(p, (WX + 0.4, Y0 + 0.5, ZB + 0.3), 0.55, 57)
        # back: cement bags and a pallet of bricks
        p.set_part('cement_bags')
        for u0, u1 in ((1097.5, 1128), (1131, 1160)):
            p.box('paint', (xb(u1), Y0, ZB - 0.55), (xb(u0), yb(458), ZB - 0.15), r=0.08,
                  paint=dict(back='back', front='back', side='back', left='back', top='back', bottom='back'))
        p.set_part('pallet')
        p.box('paint', (xb(1290), Y0, ZB - 0.95), (xb(1235), yb(484), ZB - 0.2), paint='wood')
        p.set_part('bricks')
        p.box('paint', (xb(1288), yb(484), ZB - 0.9), (xb(1237), yb(458), ZB - 0.25),
              paint=dict(back='back', front='back', side='red_brick', left='red_brick', top='red_brick'))
    return p, atlas


def sconce_x(p, x, y, z, side=1):
    """A wall lamp on a wall facing +x (side=1) or -x (side=-1)."""
    lamp = [(0.0, 0.0), (0.07, 0.02), (0.1, 0.1), (0.1, 0.22), (0.12, 0.25), (0.05, 0.3), (0.0, 0.31)]
    keep = p.cur_part
    p.set_part('lamps')
    p.lathe('lamp', (x + side * 0.22, y, z), lamp, seg=10, paint='lamp_glow')
    p.set_part('iron')
    a, b = sorted((x, x + side * 0.22))
    p.box('paint', (a, y + 0.27, z - 0.025), (b, y + 0.32, z + 0.025), r=0.01, paint='iron')
    a, b = sorted((x, x + side * 0.03))
    p.box('paint', (a, y + 0.1, z - 0.06), (b, y + 0.42, z + 0.06), r=0.01, paint='iron')
    p.set_part(keep)


BUILDERS = {'supply': (supply, SUPPLY['sheet']), 'bank': (bank, BANK['sheet']), 'townhall': (townhall, TOWNHALL['sheet'])}


if __name__ == '__main__':
    import json, os
    from forge import write_glb
    out = sys.argv[1] if len(sys.argv) > 1 else 'dist/paint'
    names = sys.argv[2:] or list(BUILDERS)
    os.makedirs(out, exist_ok=True)
    for name in names:
        fn, sheet = BUILDERS[name]
        for far in (False, True):
            p, atlas = fn(sheet, far=far)
            img = atlas.render()
            tag = name + ('_far' if far else '')
            info = write_glb(os.path.join(out, tag + '.glb'), p.mesh, img, tag)
            lo, hi = p.mesh.bounds()
            info['size'] = (hi - lo).round(2).tolist()
            print(tag, json.dumps(info))
