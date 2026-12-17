"""Bakery from the approved four-view sheet lifeucate/refs/bakery-views.png (PR #730).

Sizes come from lifeucate/refs/dims/bakery.json (40.74 px per metre). The building's
front wall sits on z = 0 and its middle on x = 0, so the origin is the front-centre of
the footprint on the ground (MODELFORGE-SPEC section 7). y = 0 is the bottom of the
pavement slab; the slab top, where the walls start, is y = 0.2.
"""
import sys
import numpy as np
from PIL import Image

from forge import Atlas, View, Painter, cutout_alpha, fill_bg, patch, rot_x, rot_y

SHEET = 'refs/bakery-views.png'
S = 40.74            # px per metre across (front and side)
D = 5.33             # depth of the building
WX = 3.03            # half width
Y0 = 0.2             # slab top / wall base


def tile(img, dst, src):
    """Fill dst by repeating the src box (used to clean wall areas hidden behind awnings and props)."""
    im = img.copy()
    piece = img.crop(src)
    w, h = piece.size
    for y in range(dst[1], dst[3], h):
        for x in range(dst[0], dst[2], w):
            cw, ch = min(w, dst[2] - x), min(h, dst[3] - y)
            im.paste(piece.crop((0, 0, cw, ch)), (x, y))
    return im


def build(sheet_path, far=False):
    sheet = cutout_alpha(Image.open(sheet_path))
    # clean copies: the wall as it would look with the awnings and props lifted away
    fc = sheet
    fc = tile(fc, (40, 298, 212, 347), (41, 352, 76, 392))      # wall behind the front awning
    fc = patch(fc, (40, 392, 58, 452), (58, 392, 76, 452))       # left bush over the wall
    fc = patch(fc, (137, 418, 182, 452), (92, 418, 137, 452))    # flower box over the riser
    fc = patch(fc, (182, 418, 197, 452), (92, 418, 107, 452))    # chalkboard over the riser
    fc = tile(fc, (197, 400, 212, 452), (198, 370, 211, 398))    # chalkboard over the wall strip
    fc = patch(fc, (222, 251, 273, 290), (140, 251, 191, 290))   # cupcake over the parapet
    sc = sheet
    sc = tile(sc, (732, 303, 940, 350), (733, 352, 750, 400))    # wall behind the side awning
    sc = tile(sc, (723, 427, 940, 462), (775, 430, 860, 461))    # side planters over the riser
    fc = fill_bg(fc, (30, 240, 300, 476))
    sc = fill_bg(sc, (690, 248, 980, 478))
    bc = fill_bg(sheet, (1028, 248, 1232, 478))
    bc = fill_bg(bc, (995, 455, 1270, 478))

    atlas = Atlas(2048)
    FB, SB, BB = (0, 215, 340, 480), (690, 240, 980, 480), (995, 240, 1270, 480)
    atlas.add('front', sheet, FB, (0, 0, 512, 399))
    atlas.add('front_clean', fc, FB, (512, 0, 1024, 399))
    atlas.add('side', sheet, SB, (1024, 0, 1536, 424))
    atlas.add('side_clean', sc, SB, (1536, 0, 2048, 424))
    atlas.add('back', sheet, BB, (0, 512, 512, 959))
    atlas.add('back_clean', bc, BB, (512, 512, 1024, 959))
    # leaves: the drawing's own bush foliage, tiled into one patch so a bush never picks up wall or backdrop
    leaf = sheet.crop((27, 396, 55, 424)).convert('RGBA')
    tiles = Image.new('RGBA', (252, 252))
    for ty in range(0, 252, 28):
        for tx in range(0, 252, 28):
            tiles.paste(leaf if (tx // 28 + ty // 28) % 2 == 0 else leaf.transpose(Image.FLIP_LEFT_RIGHT), (tx, ty))
    atlas.add('leaf', tiles, (0, 0, 252, 252), (1024, 512, 1276, 764))

    fy, sy = 40.2, 41.4  # vertical px per metre in the front and in the side/back views
    V = {
        'front': View('front', 'x', 163.5, S, 452, fy, Y0),
        'side': View('side', '-z', 725, (938 - 725) / D, 462, sy, Y0),
        'back': View('back', '-x', 1130.5, 191 / (2 * WX), 462, sy, Y0),
        'back_clean': View('back_clean', '-x', 1130.5, 191 / (2 * WX), 462, sy, Y0),
        'left': View('back_clean', 'z', 1035, 191 / D, 462, sy, Y0, -D),
        'slab_front': View('front_clean', 'x', 163.5, S, 473, 13 / 0.2, 0),
        'slab_top': View('front_clean', 'x', 100, 0, 457, 0, 0),
        'awning_red': View('front', 'x', 70, 0, 320, 0, 0),
        'slab_side': View('side_clean', '-z', 723, S, 475, 12 / 0.2, 0),
        'slab_back': View('back_clean', '-x', 1130.5, 196 / (2 * WX), 475, 12 / 0.2, 0),
        'slab_left': View('back_clean', 'z', 1032, 196 / D, 475, 12 / 0.2, 0, -D),
    }
    V['coping_top'] = View('front', 'x', 50, 0, 252, 0)
    V['roof'] = View('back', 'x', 1100, 0, 300, 0)
    V['front_clean'] = V['front'].with_slot('front_clean')
    V['side_clean'] = V['side'].with_slot('side_clean')
    p = Painter(atlas, V)
    walls = dict(front='front_clean', side='side_clean', back='back_clean', left='left', top='front_clean', bottom='front_clean')

    p.set_part('pavement')
    # pavement slab
    p.box('paint', (-3.9, 0, -5.95), (4.15, Y0, 0.9), r=0 if far else 0.03,
          paint=dict(front='slab_front', top='slab_top', side='slab_side', back='slab_back', left='slab_left', bottom='slab_top'),
          skip=('ny',))

    p.set_part('walls')
    if far:
        p.box('paint', (-WX, Y0, -D), (WX, 4.03, 0), paint=walls, skip=('ny',))
    else:
        # front wall with the shop window and the door
        win = dict(u0=-2.12, u1=0.82, y0=1.05, y1=2.81, depth=0.14, inner='front', mat='window_lit', sill=True, reveal='front_clean')
        door = dict(u0=1.58, u1=2.49, y0=Y0, y1=2.49, depth=0.18, inner='front', mat='paint', reveal='front_clean')
        p.facade('paint', 'pz', 0.0, [-WX, -2.12, 0.82, 1.58, 2.49, WX], [Y0, 1.05, 2.49, 2.81, 4.03], [win, door], paint='front_clean')
        # right side wall with its display window
        swin = dict(u0=-4.84, u1=-0.71, y0=1.0, y1=2.9, depth=0.14, inner='side', mat='window_lit', sill=True, reveal='side_clean')
        p.facade('paint', 'px', WX, [-D, -4.84, -0.71, 0.0], [Y0, 1.0, 2.9, 4.03], [swin], paint='side_clean')
        p.facade('paint', 'nz', -D, [-WX, WX], [Y0, 4.03], paint='back_clean')
        p.facade('paint', 'nx', -WX, [-D, 0.0], [Y0, 4.03], paint='left')
        p.set_part('pilasters')
        # brick pilasters beside the door
        for x0, x1 in ((1.19, 1.53), (2.6, 3.06)):
            p.box('paint', (x0, Y0, -0.02), (x1, 4.03, 0.07), r=0.025, paint='front_clean', skip=('ny',))

    p.set_part('cornice')
    # cornice band, parapet, coping and corner caps
    p.box('paint', (-3.13, 4.03, -D - 0.1), (3.13, 4.24, 0.1), r=0 if far else 0.04, paint=walls)
    p.set_part('walls')
    p.box('paint', (-WX, 4.24, -D), (WX, 4.96, 0), paint=dict(walls, front='front_clean'), skip=('ny', 'py'))
    # coping ring around a flat roof
    p.set_part('cornice')
    cop = dict(walls, top='coping_top')
    r = 0 if far else 0.035
    for lo, hi in (((-3.09, 4.94, -0.24), (3.09, 5.12, 0.06)), ((-3.09, 4.94, -D - 0.06), (3.09, 5.12, -D + 0.24)),
                   ((-3.09, 4.94, -D + 0.24), (-2.79, 5.12, -0.24)), ((2.79, 4.94, -D + 0.24), (3.09, 5.12, -0.24))):
        p.box('paint', lo, hi, r=r, paint=cop, skip=('ny',))
    p.set_part('roof')
    p.box('paint', (-2.8, 4.9, -D + 0.23), (2.8, 4.98, -0.23), paint='roof', skip=('ny',))
    p.set_part('cornice')
    if not far:
        for cx, cz in ((-2.78, -0.24), (2.78, -0.24), (-2.78, -D + 0.24), (2.78, -D + 0.24)):
            p.box('paint', (cx - 0.3, 5.0, cz - 0.3), (cx + 0.3, 5.3, cz + 0.3), r=0.08, seg=2, paint=cop, skip=('ny',))

    # front awning: slope from under the cornice, then the scalloped valance
    if p.v3:  # real stripes and scallops instead of the drawing's painted ones
        p.awning(-3.08, 1.19, [(0.0, 4.03), (0.95, 3.23), (0.95, 3.0)], thick=0.04, paint='front')
        p.awning(0.22, D - 0.02, [(0.0, 4.04), (0.85, 3.39), (0.85, 3.04)], thick=0.04, paint='side', R=rot_y(90), T=(WX, 0, 0))
    else:
        p.sweep_x('cutout', -3.08, 1.19, [(0.0, 4.03), (0.95, 3.23), (0.95, 2.86)], thick=0.04, paint='front')
    # door canopy
    p.set_part('canopy')
    p.sweep_x('paint', 1.44, 2.86, [(0.0, 3.81), (0.6, 3.38), (0.62, 3.16)], thick=0.07, paint='front_clean')
    # side awning: built along x, then turned 90 degrees to run along the right wall
    if not p.v3:
        p.sweep_x('cutout', 0.22, D - 0.02, [(0.0, 4.04), (0.85, 3.39), (0.85, 2.9)], thick=0.04, paint='side', R=rot_y(90), T=(WX, 0, 0))
    p.set_part('awning')

    if not far:  # red side flaps on the awning ends, as in the drawing's side and back views
        for x in (-3.08, 1.19):
            flap(p, [(x, 4.03, 0.0), (x, 3.23, 0.95), (x, 3.23, 0.0)])
        R = rot_y(90)
        for x in (0.22, D - 0.02):
            flap(p, [tuple(R @ np.array(q) + np.array([WX, 0, 0])) for q in ((x, 4.04, 0.0), (x, 3.39, 0.85), (x, 3.39, 0.0))])

    # cupcake sign on the front corner of the parapet
    seg = 12 if far else 28
    cup = [(0.0, 0.0), (0.43, 0.0), (0.45, 0.05), (0.54, 0.55), (0.56, 0.57), (0.62, 0.62), (0.64, 0.75),
           (0.6, 0.9), (0.48, 1.0), (0.5, 1.03), (0.42, 1.12), (0.3, 1.2), (0.15, 1.27), (0.0, 1.29)]
    if p.v3:  # wrapper, frosting and cherry as three parts
        p.set_part('sign_cupcake')
        p.lathe('paint', (2.06, 4.26, 0.18), cup[:4], seg=seg, paint='front', ripple=(16, 0.05, 0.05, 0.55), cap_top=True)
        p.set_part('sign_frosting')
        p.lathe('paint', (2.06, 4.26, 0.18), cup[3:], seg=seg, paint='front', cap_bottom=True)
        p.set_part('sign_cherry')
    else:
        p.lathe('cutout', (2.06, 4.26, 0.18), cup, seg=seg, paint='front', ripple=None if far else (16, 0.05, 0.05, 0.55))
    p.blob('cutout', (2.06, 5.7, 0.18), 0.14, paint='front', sub=1, rough=0)

    if far:
        return p, atlas
    # cherry stem
    p.box('cutout', (2.08, 5.8, 0.16), (2.11, 5.95, 0.19), paint='front')

    p.set_part('pots')
    # planters and bushes
    pot = [(0.0, 0.0), (0.27, 0.0), (0.29, 0.03), (0.34, 0.44), (0.36, 0.46), (0.36, 0.5), (0.3, 0.5), (0.3, 0.42)]
    p.lathe('paint', (-3.05, Y0, 0.45), pot, seg=16, paint='front', cap_top=False)
    bush(p, (-3.12, 1.12, 0.45), 0.52, 'front', 3)
    p.lathe('paint', (3.33, Y0, 0.45), pot, seg=16, paint='front', cap_top=False)
    bush(p, (3.37, 1.0, 0.45), 0.46, 'front', 5)
    # flower box under the shop window
    p.set_part('flower_boxes')
    p.box('paint', (-0.65, Y0, 0.05), (0.47, 0.7, 0.5), r=0.03, paint='front')
    p.set_part('flowers')
    for i, x in enumerate((-0.45, -0.09, 0.27)):
        p.blob('cutout', (x, 0.86, 0.28), 0.26, paint='front', squash=(1, 0.62, 0.8), seed=10 + i, sub=1)
    p.set_part('chalkboard')
    # A-frame chalkboard
    for sgn in (1, -1):
        R = rot_x(-12 * sgn)
        p.box('paint', (0.42, 0.18, 1.0 - 0.02), (1.46, 1.32, 1.0 + 0.02), r=0.015, paint='front', R=R, origin=(0.94, 1.32, 1.0))
    # side flower box and the bush at the side's front corner
    p.set_part('flower_boxes')
    p.box('paint', (WX, Y0, -4.95), (WX + 0.42, 0.62, -3.6), r=0.03, paint='side')
    p.set_part('flowers')
    for i, z in enumerate((-3.85, -4.28, -4.7)):
        p.blob('cutout', (WX + 0.22, 0.78, z), 0.26, paint='side', squash=(0.8, 0.62, 1), seed=20 + i, sub=1)
    p.set_part('pots')
    p.lathe('paint', (3.4, Y0, -0.8), pot, seg=16, paint='side', cap_top=False)
    bush(p, (3.42, 1.0, -0.8), 0.42, 'side', 7)
    # bushes at the back corners
    for x, seed in ((3.35, 8), (-3.35, 9)):
        p.lathe('paint', (x, Y0, -D - 0.3), pot, seg=16, paint='back', cap_top=False)
        bush(p, (x, 0.98, -D - 0.3), 0.42, 'back', seed)
    p.set_part('lamps')
    # hanging lanterns (glow)
    lamp = [(0.0, 0.0), (0.07, 0.02), (0.11, 0.12), (0.12, 0.2), (0.06, 0.24), (0.02, 0.3), (0.0, 0.31)]
    p.lathe('window_lit', (1.34, 1.72, 0.22), lamp, seg=10, paint='front')
    p.set_part('frames')
    p.box('paint', (1.32, 2.02, 0.0), (1.36, 2.1, 0.24), r=0.01, paint='front_clean')
    return p, atlas


def flap(p, pts):
    """A thin red triangle (both sides), the side panel at the end of an awning."""
    pos = np.asarray(pts, float)
    n = np.cross(pos[1] - pos[0], pos[2] - pos[0])
    n = n / np.linalg.norm(n)
    for sgn in (1, -1):
        p.emit('paint', pos + n * 0.004 * sgn, np.repeat(n[None] * sgn, 3, 0), np.array([[0, 1, 2]]), 'awning_red')


def bush(p, c, r, view, seed):
    """A leafy bush: a core clump with smaller clumps around it, painted from the drawing's foliage patch."""
    rng = np.random.default_rng(seed)
    c = np.asarray(c, float)
    keep = p.cur_part
    p.set_part('bushes')
    k = 'leaf_%d' % seed
    p.views[k + 'f'] = View('leaf', 'x', 126, 100, 126, 100, c[1], c[0])
    p.views[k + 's'] = View('leaf', '-z', 126, 100, 126, 100, c[1], -c[2])
    view = {'front': k + 'f', 'back': k + 'f', 'side': k + 's', 'left': k + 's', 'top': k + 'f', 'bottom': k + 'f'}
    p.blob('cutout', c, r * 0.8, paint=view, seed=seed, sub=2, rough=0.18)
    for k in range(5):
        a = rng.uniform(0, 2 * np.pi)
        off = np.array([np.cos(a) * r * 0.55, rng.uniform(-0.35, 0.45) * r, np.sin(a) * r * 0.5])
        p.blob('cutout', c + off, r * rng.uniform(0.38, 0.5), paint=view, seed=seed * 7 + k, sub=1, rough=0.2)
    p.set_part(keep)


if __name__ == '__main__':
    import json, os
    out = sys.argv[1] if len(sys.argv) > 1 else 'dist/paint'
    os.makedirs(out, exist_ok=True)
    from forge import write_glb
    for far in (False, True):
        p, atlas = build(SHEET, far=far)
        img = atlas.render()
        name = 'bakery' + ('_far' if far else '')
        info = write_glb(os.path.join(out, name + '.glb'), p.mesh, img, name)
        lo, hi = p.mesh.bounds()
        info['size'] = (hi - lo).round(2).tolist()
        print(name, json.dumps(info))
