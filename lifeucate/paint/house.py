"""Two-storey porch house, fit to the approved drawing lifeucate/paint/refs/house-views.png.

Same method as bakery.py: the shape follows the drawing's measured outline (lifeucate/refs/dims/house.json from
PR #730, checked against the pixels), and every face is painted by projecting it through the view it faces.
Walls behind the porch use a copy of the view with the columns, railings and shrubs painted out, so nothing in
front of a wall is printed onto it. Roofs, siding gables, leaves and brick use small tiles cut from the drawing.

World: Y up, +Z = front (porch and front door), +X = the right of the front view, 1 unit = 1 m. The recipe builds
around the centre of the house; the saved model is moved so the origin is on the ground at the lot's front-centre. The drawing's y = 0 (foundation grade) is YO above the lot's underside.

Run: python3 house.py <out dir>   -> house.glb
"""
import sys
import numpy as np
from PIL import Image

from forge import Atlas, View, Painter, fill_bg, patch, rot_y

SHEET = 'refs/house-views.png'
PX = 28.75          # drawing pixels per metre in every view
YO = 0.94           # the drawing's y = 0 (foundation grade) sits this high above the lot's underside
LAWN = 0.45         # top of the lawn
LOT_FRONT = 6.0     # z of the lot's front edge before the model is moved onto the origin
H = lambda y: y + YO

WX0, WX1, WZ = -3.572, 3.757, 2.981   # main walls
EAVE, RIDGE = 5.6, 7.767               # drawing heights
FRONT_COLS = (-3.734, -1.385, 1.385, 3.734)
BACK_COLS = (3.58, 0.78, -1.55, -3.77)   # measured in the back view (world x = - image x)


def tile(src, box, size):
    """Repeat a crop of the drawing into a size x size patch."""
    t = src.crop(box)
    out = Image.new('RGBA', (size, size))
    w, h = t.size
    for y in range(0, size, h):
        for x in range(0, size, w):
            out.paste(t, (x, y))
    return out


def tile_into(img, dst, src):
    """Fill box dst of img by repeating the pixels of box src (siding behind railings, beams and columns)."""
    img = img.copy()
    t = img.crop(src)
    w, h = t.size
    for y in range(dst[1], dst[3], h):
        for x in range(dst[0], dst[2], w):
            img.paste(t.crop((0, 0, min(w, dst[2] - x), min(h, dst[3] - y))), (x, y))
    return img


def clean_views(sheet):
    """Copies of the front and back views with the porch columns, railings, beam and shrubs painted out."""
    fc = sheet
    # behind the porch beam and porch roof: siding from the plain wall left of the upper windows
    fc = tile_into(fc, (54, 328, 263, 374), (56, 300, 66, 328))
    # behind the railings (left and right of the steps)
    fc = tile_into(fc, (54, 412, 112, 442), (56, 380, 66, 410))
    fc = tile_into(fc, (202, 412, 263, 442), (250, 380, 260, 410))
    # the two inner columns (x -1.576..-1.193 and 1.193..1.576)
    fc = patch(fc, (110, 374, 124, 442), (96, 374, 110, 442))
    fc = patch(fc, (190, 374, 204, 442), (204, 374, 218, 442))
    # outer columns overlap the wall corners
    fc = tile_into(fc, (54, 374, 60, 442), (61, 374, 67, 442))
    fc = tile_into(fc, (256, 374, 263, 442), (249, 374, 255, 442))
    bc = sheet
    bc = tile_into(bc, (1015, 340, 1224, 378), (1018, 312, 1040, 338))
    bc = tile_into(bc, (1015, 414, 1096, 442), (1018, 392, 1040, 412))
    bc = tile_into(bc, (1146, 414, 1224, 442), (1170, 392, 1200, 412))
    bc = patch(bc, (1090, 374, 1104, 442), (1076, 374, 1090, 442))
    bc = patch(bc, (1157, 374, 1171, 442), (1171, 374, 1185, 442))
    bc = tile_into(bc, (1015, 374, 1022, 442), (1024, 374, 1030, 442))
    bc = tile_into(bc, (1219, 374, 1224, 442), (1212, 374, 1218, 442))
    sc = fill_bg(sheet, (676, 210, 955, 470))
    return fc, sc, bc


def build(sheet):
    fc, sc, bc = clean_views(sheet)
    atlas = Atlas(2048)
    FB, SB, BB = (0, 200, 330, 490), (660, 200, 975, 490), (975, 200, 1280, 490)
    atlas.add('front', sheet, FB, (0, 0, 512, 450))
    atlas.add('front_clean', fc, FB, (512, 0, 1024, 450))
    atlas.add('side', sc, SB, (1024, 0, 1536, 471))
    atlas.add('back', sheet, BB, (1536, 0, 2048, 487))
    atlas.add('back_clean', bc, BB, (0, 512, 512, 999))
    atlas.add('siding', tile(sheet, (812, 298, 838, 345), 256), (0, 0, 256, 256), (512, 512, 768, 768))
    atlas.add('shingle', tile(sheet, (55, 240, 95, 286), 256), (0, 0, 256, 256), (768, 512, 1024, 768))
    atlas.add('leaf', tile(sheet, (26, 430, 40, 446), 128), (0, 0, 128, 128), (1024, 512, 1152, 640))
    atlas.add('bloom', tile(sheet, (92, 450, 114, 466), 128), (0, 0, 128, 128), (1152, 512, 1280, 640))
    atlas.add('brick', tile(sheet, (228, 236, 246, 256), 128), (0, 0, 128, 128), (1280, 512, 1408, 640))

    sw = lambda slot, x, y: View(slot, 'x', x, 0, y, 0, 0)   # one flat colour picked from the drawing
    V = {
        'front': View('front', 'x', 157, PX, 487, PX, 0),
        'front_clean': View('front_clean', 'x', 157, PX, 487, PX, 0),
        'side': View('side', '-z', 815, PX, 488.5, PX, 0),
        'back': View('back', '-x', 1119, PX, 489.3, PX, 0),
        'back_clean': View('back_clean', '-x', 1119, PX, 489.3, PX, 0),
        'siding': View('siding', 'x', 128, PX, 128, PX, H(6.8)),
        'siding_z': View('siding', '-z', 128, PX, 128, PX, H(6.8)),
        'shingle': View('shingle', 'x', 128, PX, 128, PX * 1.89, H(6.7)),
        'shingle_z': View('shingle', '-z', 128, PX, 128, PX * 1.33, H(6.9)),
        'shingle_porch': View('shingle', 'x', 128, PX, 128, PX * 2.37, H(3.9)),
        'shingle_porch_z': View('shingle', '-z', 128, PX, 128, PX * 2.37, H(3.9)),
        'brick': View('brick', 'x', 64, PX * 1.2, 64, PX * 1.2, H(7.6), 2.8),
        'brick_z': View('brick', '-z', 64, PX * 1.2, 64, PX * 1.2, H(7.6), -2.1),
        'trim': sw('front', 117, 395),
        'deck': sw('front', 150, 443),
        'step': sw('front', 150, 458),
        'lawn': sw('front', 80, 475),
        'curb': sw('front', 60, 483),
        'ceiling': sw('front', 150, 372),
        'roof_dark': sw('front', 100, 262),
        'mailbox': sw('front', 54, 430),
        'post': sw('front', 54, 465),
        'chimney_cap': sw('front', 237, 232),
    }
    p = Painter(atlas, V)
    walls = {'front': 'front', 'side': 'side', 'left': 'side', 'back': 'back', 'top': 'trim', 'bottom': 'trim'}

    # lot: lawn on a paved curb, with front and back walks
    p.set_part('lawn')
    p.box('paint', (-5.17, 0, -5.9), (5.17, LAWN, LOT_FRONT), r=0.05, seg=1,
          paint={'top': 'lawn', 'front': 'curb', 'back': 'curb', 'side': 'curb', 'left': 'curb', 'bottom': 'curb'})
    p.set_part('walk')
    p.box('paint', (-1.26, LAWN - 0.02, 5.83), (1.12, LAWN + 0.03, 6.0), paint='curb', skip=('ny',))
    p.box('paint', (-1.37, LAWN - 0.02, -5.9), (0.6, LAWN + 0.03, -5.72), paint='curb', skip=('ny',))
    # foundation under the walls
    p.set_part('foundation')
    p.box('paint', (WX0 - 0.04, LAWN - 0.02, -WZ - 0.04), (WX1 + 0.04, H(0.05), WZ + 0.04), paint='step', skip=('ny', 'py'))

    # ---- walls ----
    p.set_part('walls')
    sh = p.v3  # shutters beside the windows (v3 builds them; the drawing painted them on)
    ytop_porch = H(4.417)
    # front, lower storey (behind the porch): porch windows and the door, painted from the cleaned view
    door = dict(u0=-0.511, u1=0.477, y0=H(0.8), y1=H(2.783), depth=0.12, inner='front', frame=0.04, part='doors')
    pwl = dict(u0=-2.643, u1=-1.958, y0=H(1.6), y1=H(2.783), depth=0.1, inner='front', sill=True, shutters=sh)
    pwr = dict(u0=1.958, u1=2.643, y0=H(1.6), y1=H(2.783), depth=0.1, inner='front', sill=True, shutters=sh)
    p.facade('paint', 'pz', WZ, [WX0, -2.643, -1.958, -0.511, 0.477, 1.958, 2.643, WX1],
             [H(0.05), H(0.8), H(1.6), H(2.783), ytop_porch], [door, pwl, pwr], paint='front_clean', frame_r=0, sill_r=0)
    # front, upper storey either side of the bay
    uwl = dict(u0=-2.713, u1=-2.157, y0=H(4.522), y1=H(5.426), depth=0.1, inner='front', sill=True, shutters=sh)
    uwr = dict(u0=2.157, u1=2.713, y0=H(4.522), y1=H(5.426), depth=0.1, inner='front', sill=True, shutters=sh)
    p.facade('paint', 'pz', WZ, [WX0, -2.713, -2.157, -1.7], [ytop_porch, H(4.522), H(5.426), H(EAVE)], [uwl], paint='front', frame_r=0, sill_r=0)
    p.facade('paint', 'pz', WZ, [1.7, 2.157, 2.713, WX1], [ytop_porch, H(4.522), H(5.426), H(EAVE)], [uwr], paint='front', frame_r=0, sill_r=0)
    # front bay (stands 0.2 m proud) with the centre window
    BZ = WZ + 0.2
    ucw = dict(u0=-0.452, u1=0.452, y0=H(4.602), y1=H(5.75), depth=0.1, inner='front', sill=True, shutters=sh)
    p.facade('paint', 'pz', BZ, [-1.7, -0.452, 0.452, 1.7], [ytop_porch, H(4.602), H(5.75), H(5.9)], [ucw], paint='front', frame_r=0, sill_r=0)
    p.set_part('trim')
    for sx in (-1, 1):
        p.quad('paint', [(1.7 * sx, ytop_porch, WZ), (1.7 * sx, ytop_porch, BZ), (1.7 * sx, H(5.9), BZ), (1.7 * sx, H(5.9), WZ)],
               'trim', normal=(sx, 0, 0))

    # back, lower storey: porch window (world x 2.02..2.64) and the back door (x -0.83..0.07)
    p.set_part('walls')
    bdoor = dict(u0=-0.83, u1=0.07, y0=H(0.8), y1=H(2.75), depth=0.12, inner='back', frame=0.04, part='doors')
    bpw = dict(u0=2.02, u1=2.64, y0=H(1.6), y1=H(2.75), depth=0.1, inner='back', sill=True, shutters=sh)
    ytop_rear = H(4.017)
    p.facade('paint', 'nz', -WZ, [WX0, -0.83, 0.07, 2.02, 2.64, WX1], [H(0.05), H(0.8), H(1.6), H(2.75), ytop_rear],
             [bdoor, bpw], paint='back_clean', frame_r=0, sill_r=0)
    # back, upper storey: one window on the right (world x 1.91..2.43) and the bay on the left
    buw = dict(u0=1.91, u1=2.43, y0=H(4.3), y1=H(5.3), depth=0.1, inner='back', sill=True, shutters=sh)
    p.facade('paint', 'nz', -WZ, [0.87, 1.91, 2.43, WX1], [ytop_rear, H(4.3), H(5.3), H(EAVE)], [buw], paint='back', frame_r=0, sill_r=0)
    p.facade('paint', 'nz', -WZ, [WX0, -2.68], [ytop_rear, H(EAVE)], paint='back', frame_r=0, sill_r=0)
    BBZ = -WZ - 0.2
    bcw = dict(u0=-1.39, u1=-0.56, y0=H(4.55), y1=H(5.75), depth=0.1, inner='back', sill=True, shutters=sh)
    p.facade('paint', 'nz', BBZ, [-2.68, -1.39, -0.56, 0.87], [ytop_rear, H(4.55), H(5.75), H(5.9)], [bcw], paint='back', frame_r=0, sill_r=0)
    p.set_part('trim')
    for x in (-2.68, 0.87):
        sx = 1 if x > 0 else -1
        p.quad('paint', [(x, ytop_rear, -WZ), (x, ytop_rear, BBZ), (x, H(5.9), BBZ), (x, H(5.9), -WZ)], 'trim', normal=(sx, 0, 0))

    # sides: two windows a floor, from the side view (the left side is its mirror image)
    p.set_part('walls')
    zb = [-WZ, -2.504, -1.078, 0.417, 1.878, WZ]
    yb = [H(0.05), H(1.503), H(2.776), H(4.35), H(5.4), H(EAVE)]
    sw_open = [dict(u0=a, u1=b, y0=c, y1=d, depth=0.1, inner='side', sill=True, shutters=sh)
               for a, b in ((-2.504, -1.078), (0.417, 1.878)) for c, d in ((H(1.503), H(2.776)), (H(4.35), H(5.4)))]
    p.facade('paint', 'px', WX1, zb, yb, sw_open, paint='side', frame_r=0, sill_r=0)
    p.facade('paint', 'nx', WX0, zb, yb, sw_open, paint='side', frame_r=0, sill_r=0)
    # white corner boards
    p.set_part('trim')
    for x, z in ((WX0, WZ), (WX1, WZ), (WX0, -WZ), (WX1, -WZ)):
        p.box('paint', (x - 0.07, H(0.05), z - 0.07), (x + 0.07, H(EAVE), z + 0.07), paint='trim', skip=('ny', 'py'))

    # ---- main roof: gable, ridge along x; siding gable ends at both sides ----
    ez0, ez1, rz = -3.593, 3.384, -0.1
    rx0, rx1 = -3.896, 4.07
    yE, yR = H(EAVE), H(RIDGE)
    for za in (ez1, ez0):
        top = [(rx0, yR, rz), (rx1, yR, rz), (rx1, yE, za), (rx0, yE, za)]
        p.set_part('roof')
        roof_plane(p, top, 'shingle')
        # eave edge and the two rake edges
        p.set_part('trim')
        low = [(x, y - 0.12, z) for x, y, z in top]
        s = 1 if za > 0 else -1
        p.quad('paint', [top[3], top[2], low[2], low[3]], 'trim', normal=(0, 0, s))
        p.quad('paint', [top[0], top[3], low[3], low[0]], 'trim', normal=(-1, 0, 0))
        p.quad('paint', [top[1], top[2], low[2], low[1]], 'trim', normal=(1, 0, 0))
    p.set_part('walls')
    for x, sx in ((WX0, -1), (WX1, 1)):
        p.emit('paint', np.array([(x, yE, -WZ), (x, yE, WZ), (x, yR - 0.1, rz)]), np.repeat([[sx, 0, 0.0]], 3, 0),
               np.array([[0, 1, 2]]), 'siding_z')
    p.set_part('trim')
    p.views['vent_r'] = View('front', '-z', 157, PX, 487, PX, 0, -rz)
    p.views['vent_l'] = View('front', 'z', 157, PX, 487, PX, 0, rz)
    for x, sx, vn in ((WX0 - 0.03, -1, 'vent_l'), (WX1 + 0.03, 1, 'vent_r')):
        q = [(x, H(6.55), rz + 0.26), (x, H(6.55), rz - 0.26), (x, H(7.2), rz - 0.26), (x, H(7.2), rz + 0.26)]
        p.quad('paint', q, vn, normal=(sx, 0, 0))
    # fascia boards along both eaves
    for z in (ez1, ez0):
        p.box('paint', (rx0, yE - 0.3, z - 0.06), (rx1, yE - 0.1, z + 0.06), paint='trim', skip=('py',))

    # ---- cross gables: front (centred on the door) and back (left of centre, as drawn) ----
    def cross_gable(cx, zf, zb_, apex, half, wall_half, face_z):
        """Ridge along z from the gable face zf back to zb_; eaves at H(5.72) either side."""
        s = 1 if zf > zb_ else -1
        ye = H(5.72)
        for sx in (-1, 1):
            p.set_part('roof')
            roof_plane(p, [(cx, apex, zf), (cx, apex, zb_), (cx + sx * half, ye, zb_), (cx + sx * half, ye, zf)], 'shingle_z')
            # rake board under the front edge
            p.set_part('trim')
            p.quad('paint', [(cx, apex, zf), (cx + sx * half, ye, zf), (cx + sx * half, ye - 0.14, zf), (cx, apex - 0.14, zf)],
                   'trim', normal=(0, 0, s))
        # siding triangle on the gable face
        p.set_part('walls')
        tri = np.array([(cx - wall_half, H(5.9), face_z), (cx + wall_half, H(5.9), face_z), (cx, apex - 0.14, face_z)])
        p.emit('paint', tri, np.repeat([[0, 0, s]], 3, 0), np.array([[0, 1, 2]]), 'front' if s > 0 else 'back')
        # close the end that stands above the main ridge
        p.set_part('roof')
        cap = np.array([(cx - half * 0.2, yR - 0.05, zb_), (cx + half * 0.2, yR - 0.05, zb_), (cx, apex, zb_)])
        p.emit('paint', cap, np.repeat([[0, 0, -s]], 3, 0), np.array([[0, 1, 2]]), 'roof_dark')

    cross_gable(0.0, BZ + 0.35, -0.35, H(8.15), 2.1, 1.7, BZ)
    cross_gable(-0.9, BBZ - 0.35, 0.15, H(8.05), 2.1, 1.775, BBZ)

    # ---- chimney ----
    p.set_part('chimney')
    cx0, cx1, cz0, cz1 = 2.39, 3.2, 1.704, 2.504
    p.box('paint', (cx0, H(6.2), cz0), (cx1, H(8.4), cz1), paint={'front': 'brick', 'side': 'brick_z', 'back': 'brick',
          'left': 'brick_z', 'top': 'chimney_cap'}, skip=('ny',))
    p.set_part('chimney_cap')
    p.box('paint', (cx0 - 0.06, H(8.4), cz0 - 0.06), (cx1 + 0.06, H(8.52), cz1 + 0.06), r=0.02, paint='chimney_cap')

    # ---- porches ----
    def porch(front):
        s = 1 if front else -1
        z0, z1 = s * WZ, s * (4.835 if front else 4.72)
        zl, zh = min(z0, z1), max(z0, z1)
        x0, x1 = (-4.303, 4.337) if front else (-4.289, 4.059)
        yt, ye = (H(4.417), H(3.558)) if front else (H(4.017), H(3.357))
        cols = FRONT_COLS if front else BACK_COLS
        vw = 'front' if front else 'back'
        # deck on a skirt
        p.set_part('porch_deck')
        p.box('paint', (x0 + 0.08, LAWN - 0.02, zl), (x1 - 0.08, H(0.8), zh),
              paint={'top': 'deck', 'front': 'step', 'back': 'step', 'side': 'step', 'left': 'step'}, skip=('ny',))
        # roof: front slope and two hip ends
        it0, it1 = x0 + 1.7, x1 - 1.7
        A, B = (it0, yt, z0), (it1, yt, z0)
        C, D = (x1, ye, z1), (x0, ye, z1)
        E, F = (x0, ye, z0), (x1, ye, z0)
        p.set_part('roof')
        roof_plane(p, [A, B, C, D], 'shingle_porch')
        roof_plane(p, [A, D, E], 'shingle_porch_z')
        roof_plane(p, [B, F, C], 'shingle_porch_z')
        # ceiling and the beam round the edge
        p.set_part('trim')
        p.quad('paint', [(x0, ye - 0.02, zl), (x1, ye - 0.02, zl), (x1, ye - 0.02, zh), (x0, ye - 0.02, zh)], 'ceiling',
               normal=(0, -1, 0))
        yb0 = H(3.13)
        zc = z1 - s * 0.22
        p.box('paint', (x0, yb0, min(z1, zc) - 0.02), (x1, ye, max(z1, zc) + 0.02), r=0.03, paint='trim')
        for x in (x0 + 0.1, x1 - 0.1):
            p.box('paint', (x - 0.1, yb0, zl), (x + 0.1, ye, zh), r=0.03, paint='trim')
        # square columns with a base and a cap
        for x in cols:
            p.box('paint', (x - 0.15, H(0.8), zc - 0.15), (x + 0.15, yb0, zc + 0.15), paint='trim', skip=('ny', 'py'))
            p.box('paint', (x - 0.2, yb0 - 0.16, zc - 0.2), (x + 0.2, yb0, zc + 0.2), paint='trim', skip=('py',))
            p.box('paint', (x - 0.2, H(0.8), zc - 0.2), (x + 0.2, H(0.98), zc + 0.2), paint='trim', skip=('ny',))
        # railings: along the front between the outer and inner columns, and down both ends
        runs = [((cols[0], zc), (cols[1], zc)), ((cols[2], zc), (cols[3], zc)),
                ((cols[0], zc), (cols[0], z0)), ((cols[3], zc), (cols[3], z0))]
        for (ax, az), (bx, bz) in runs:
            rail(p, np.array([ax, 0, az]), np.array([bx, 0, bz]), H(0.8), H(1.541))
        # steps between the middle columns
        p.set_part('steps')
        sx0, sx1 = (-1.263, 1.123) if front else (-1.37, 0.6)
        n = 4
        rise = (H(0.8) - LAWN) / (n + 1)
        for k in range(n):
            ytop = H(0.8) - rise * (k + 1)
            za = z1
            zb2 = z1 + s * 0.25 * (k + 1)
            p.box('paint', (sx0, LAWN - 0.02, min(za, zb2)), (sx1, ytop, max(za, zb2)), r=0.02,
                  paint='step', skip=('ny',))
        # wall lanterns
        lamps = (-0.974, 0.974) if front else (0.45,)
        lamp = [(0.0, 0.0), (0.06, 0.02), (0.1, 0.12), (0.11, 0.3), (0.06, 0.36), (0.02, 0.42), (0.0, 0.43)]
        for x in lamps:
            p.set_part('lamps')
            p.lathe('window_lit', (x, H(2.2), z0 + s * 0.16), lamp, seg=10, paint=vw)
            p.set_part('iron')
            p.box('paint', (x - 0.02, H(2.55), min(z0, z0 + s * 0.18)), (x + 0.02, H(2.6), max(z0, z0 + s * 0.18)), paint='trim')

    porch(True)
    porch(False)

    # mailbox on a post by the front walk
    p.set_part('mailbox_post')
    p.box('paint', (-3.62, LAWN, 5.45), (-3.52, H(1.0), 5.55), paint='post', skip=('ny',))
    p.set_part('mailbox')
    p.box('paint', (-3.75, H(1.0), 5.25), (-3.39, H(1.33), 5.75), r=0.1, seg=2, paint='mailbox')

    # shrubs: along the front porch, the sides and the back
    shrubs = [  # front beds hug the porch like the drawing; side and back beds run along the walls
              (-4.45, 5.1, 0.72, 'leaf'), (-3.45, 5.3, 0.6, 'bloom'), (-2.5, 5.25, 0.66, 'leaf'), (-1.6, 5.35, 0.55, 'bloom'),
              (1.55, 5.35, 0.58, 'bloom'), (2.45, 5.25, 0.66, 'leaf'), (3.4, 5.3, 0.6, 'bloom'), (4.45, 5.1, 0.72, 'leaf'),
              (4.45, 2.2, 0.55, 'leaf'), (4.4, 0.5, 0.6, 'leaf'), (4.4, -1.2, 0.55, 'bloom'), (4.45, -2.8, 0.6, 'leaf'),
              (-4.45, 2.2, 0.55, 'leaf'), (-4.4, 0.5, 0.6, 'bloom'), (-4.4, -1.2, 0.55, 'leaf'), (-4.45, -2.8, 0.6, 'leaf'),
              (-4.4, -5.05, 0.65, 'leaf'), (-2.7, -5.2, 0.55, 'bloom'), (1.6, -5.2, 0.55, 'bloom'), (3.6, -5.15, 0.62, 'leaf')]
    for i, (x, z, r, kind) in enumerate(shrubs):
        shrub(p, (x, LAWN + r * 0.75, z), r, kind, 40 + i)
    return p, atlas


def roof_plane(p, pts, view):
    """A flat roof piece (3 or 4 corners) facing up and out, with a dark underside."""
    q = np.asarray(pts, float)
    n = np.cross(q[1] - q[0], q[2] - q[0])
    if n[1] < 0:
        n = -n
    n = n / np.linalg.norm(n)
    tri = np.array([[0, 1, 2], [0, 2, 3]]) if len(q) == 4 else np.array([[0, 1, 2]])
    p.emit('paint', q, np.repeat(n[None], len(q), 0), tri, view)
    keep = p.cur_part
    p.set_part('eaves' if keep == 'roof' else keep)
    p.emit('paint', q - n * 0.08, np.repeat(-n[None], len(q), 0), tri, 'trim')
    p.set_part(keep)
    if getattr(p, 'v4', False):  # v4: close the open edges between the top and the underside
        c = q.mean(0)
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            e = np.cross(b - a, n)
            e = e / np.linalg.norm(e)
            if np.dot(e, (a + b) / 2 - c) < 0:
                e = -e
            band = np.array([a, b, b - n * 0.08, a - n * 0.08])
            p.emit('paint', band, np.repeat(e[None], 4, 0), np.array([[0, 1, 2], [0, 2, 3]]), 'trim')


def rail(p, a, b, y0, y1):
    """Porch railing from a to b (x, z): top and bottom rails with square balusters."""
    d = b - a
    L = float(np.hypot(d[0], d[2]))
    if L < 0.4:
        return
    u = d / L
    along_x = abs(u[0]) > 0.5
    w = 0.06

    def seg_box(t0, t1, ya, yb, half):
        pa, pb = a + u * t0, a + u * t1
        lo = np.minimum(pa, pb) - (0 if along_x else half) * np.array([1, 0, 0]) - (half if along_x else 0) * np.array([0, 0, 1])
        hi = np.maximum(pa, pb) + (0 if along_x else half) * np.array([1, 0, 0]) + (half if along_x else 0) * np.array([0, 0, 1])
        lo[1], hi[1] = ya, yb
        return lo, hi
    t0, t1 = 0.2, L - 0.2
    for ya, yb in ((y1 - 0.08, y1), (y0 + 0.08, y0 + 0.14)):
        lo, hi = seg_box(t0, t1, ya, yb, w)
        p.box('paint', lo, hi, paint='trim')
    n = max(2, int((t1 - t0) / 0.15))
    for k in range(1, n):
        t = t0 + (t1 - t0) * k / n
        lo, hi = seg_box(t - 0.022, t + 0.022, y0 + 0.14, y1 - 0.08, 0.022)
        p.box('paint', lo, hi, paint='trim', skip=('ny', 'py'))


def shrub(p, c, r, kind, seed):
    """A round shrub: a core and two side clumps, painted from a leaf (or flowering leaf) patch."""
    rng = np.random.default_rng(seed)
    c = np.asarray(c, float)
    p.set_part('flower_bushes' if kind == 'bloom' else 'bushes')
    k = 'shrub_%d' % seed
    p.views[k + 'f'] = View(kind, 'x', 64, 70, 64, 70, c[1], c[0])
    p.views[k + 's'] = View(kind, '-z', 64, 70, 64, 70, c[1], -c[2])
    view = {'front': k + 'f', 'back': k + 'f', 'side': k + 's', 'left': k + 's', 'top': k + 'f', 'bottom': k + 'f'}
    p.blob('cutout', c, r * 0.85, paint=view, seed=seed, sub=2, rough=0.2)
    for j in range(1):
        a = rng.uniform(0, 2 * np.pi)
        off = np.array([np.cos(a) * r * 0.6, rng.uniform(-0.3, 0.1) * r, np.sin(a) * r * 0.5])
        p.blob('cutout', c + off, r * rng.uniform(0.45, 0.6), paint=view, seed=seed * 7 + j, sub=1, rough=0.2)


if __name__ == '__main__':
    import json, os
    out = sys.argv[1] if len(sys.argv) > 1 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    from forge import write_glb
    here = os.path.dirname(os.path.abspath(__file__))
    sheet = Image.open(os.path.join(here, SHEET)).convert('RGBA')
    p, atlas = build(sheet)
    # ModelForge buildings sit with the origin on the ground at the front-centre: move the lot's front edge to z = 0
    for g in p.mesh.groups.values():
        for a in g['pos']:
            a[:, 2] -= LOT_FRONT
    info = write_glb(os.path.join(out, 'house.glb'), p.mesh, atlas.render(), 'lifeucate_house',
                     {'source': SHEET, 'method': 'lifeucate/paint/house.py'})
    lo, hi = p.mesh.bounds()
    info['size'] = [round(float(v), 2) for v in hi - lo]
    print('house', json.dumps(info))
