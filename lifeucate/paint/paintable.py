"""Lifeucate buildings v3: the approved shapes, rebuilt as flat, bright, paintable parts.

Edgar (2026-12-17): "I want to be able to paint the structures and they need to be bright like
the Lifeucate logo". Every part (walls, roof, trim, awning, doors, windows...) is its own node
with its own flat-colour material named for the part, so ModelForge's tap-a-part painter
(host/public/mf-parts.js) can recolour it. Colours come from the Lifeucate logo. The few
emblems (coin, clock, wrench sign) carry a small drawn texture; everything else is flat.

    python3 paintable.py <out_dir> [bakery house bank townhall supply] [--debug] [--v4]
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

import forge
forge.Painter.V3 = True
from forge import write_glb_painted  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# Lifeucate logo colours
ORANGE, ORANGE_DK = '#F26B1D', '#D9531A'
YELLOW, GOLD = '#FFD23A', '#F2A900'
BLUE, BLUE_DK = '#2F7BD8', '#1F5FB8'
MINT, MINT_DK = '#8EF0A6', '#5FD98A'
CREAM, WHITE = '#FFE7C4', '#FFF8EC'
NAVY = '#173A6B'
GREEN, GREEN_DK = '#35C25A', '#2AA14A'
PINK, RED = '#FF86BE', '#E8363C'
PAVE, LAWN = '#F7DDB2', '#8EEBA0'
SKY = '#7CC6FF'


def C(color, **kw):
    return dict(color=color, **kw)


COMMON = {
    'pavement': C(PAVE, rough=0.9), 'lawn': C(LAWN, rough=0.95), 'walk': C(PAVE, rough=0.9),
    'windows': C(MINT, glow=0.22, rough=0.25), 'frames': C(NAVY), 'trim': C(WHITE),
    'doors': C(BLUE), 'bushes': C(GREEN, rough=0.9), 'pots': C(ORANGE_DK), 'lamps': C(YELLOW, glow=0.85),
    'awning': C(ORANGE), 'awning_stripes': C(CREAM), 'flowers': C(PINK), 'flower_boxes': C(BLUE_DK),
    'chalkboard': C(NAVY), 'roof': C(BLUE), 'iron': C(NAVY), 'door_knobs': C(YELLOW, rough=0.35),
    'shutters': C(YELLOW), 'eaves': C(WHITE), 'steps': C(CREAM), 'soil': C('#8A5A3C', rough=0.95),
}

WOOD = '#F2B36B'


def _font(size):
    try:
        from PIL import ImageFont
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    except OSError:
        from PIL import ImageFont
        return ImageFont.load_default()


def coin_img(n=256):
    """Gold coin with a navy dollar sign (bank pediment)."""
    im = Image.new('RGB', (n, n), GOLD)
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, n - 5, n - 5), fill=YELLOW, outline=NAVY, width=n // 22)
    d.ellipse((n * 0.16, n * 0.16, n * 0.84, n * 0.84), outline=GOLD, width=n // 40)
    d.text((n / 2, n / 2 + n * 0.02), '$', fill=NAVY, font=_font(int(n * 0.62)), anchor='mm')
    return im


def clock_img(n=256):
    """White clock face, navy ticks and hands at ten past ten (town hall tower)."""
    im = Image.new('RGB', (n, n), BLUE)
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((3, 3, n - 4, n - 4), fill=WHITE, outline=NAVY, width=n // 18)
    for k in range(12):
        a = k * np.pi / 6
        r0, r1 = n * (0.36 if k % 3 else 0.32), n * 0.41
        d.line((c + r0 * np.sin(a), c - r0 * np.cos(a), c + r1 * np.sin(a), c - r1 * np.cos(a)), fill=NAVY,
               width=max(3, n // (40 if k % 3 else 26)))
    for ang, ln, w in ((-60, 0.22, n // 22), (60, 0.32, n // 32)):
        a = np.radians(ang)
        d.line((c, c, c + n * ln * np.sin(a), c - n * ln * np.cos(a)), fill=NAVY, width=w)
    d.ellipse((c - n * 0.04, c - n * 0.04, c + n * 0.04, c + n * 0.04), fill=ORANGE)
    return im


def sign_img(w=512, h=208):
    """Orange board with a yellow hammer and wrench crossed, navy outlined (supply store, like the logo)."""
    im = Image.new('RGB', (w, h), ORANGE)
    d = ImageDraw.Draw(im)
    cx, cy, L = w / 2, h / 2, h * 0.4

    def bar(ang, half_w, color, length):
        a = np.radians(ang)
        ux, uy, vx, vy = np.cos(a), np.sin(a), -np.sin(a), np.cos(a)
        pts = [(cx + s1 * length * ux + s2 * half_w * vx, cy + s1 * length * uy + s2 * half_w * vy)
               for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        d.polygon(pts, fill=color, outline=NAVY, width=5)
        return ux, uy, vx, vy

    # wrench handle (one diagonal) with an open jaw at its top end
    ux, uy, vx, vy = bar(-45, h * 0.07, YELLOW, L)
    jx, jy = cx + L * ux, cy + L * uy
    r = h * 0.13
    d.ellipse((jx - r, jy - r, jx + r, jy + r), fill=YELLOW, outline=NAVY, width=5)
    d.ellipse((jx + 0.2 * r * ux - r * 0.5, jy + 0.2 * r * uy - r * 0.5, jx + 0.2 * r * ux + r * 0.5,
               jy + 0.2 * r * uy + r * 0.5), fill=ORANGE)
    d.polygon([(jx, jy), (jx + 1.6 * r * ux + 0.5 * r * vx, jy + 1.6 * r * uy + 0.5 * r * vy),
               (jx + 1.6 * r * ux - 0.5 * r * vx, jy + 1.6 * r * uy - 0.5 * r * vy)], fill=ORANGE)
    # hammer handle (other diagonal) with its head across the top end
    ux, uy, vx, vy = bar(-135, h * 0.065, YELLOW, L)
    hx, hy = cx + L * ux, cy + L * uy
    hw, hl = h * 0.09, h * 0.2
    pts = [(hx + s1 * hl * vx + s2 * hw * ux, hy + s1 * hl * vy + s2 * hw * uy) for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    d.polygon(pts, fill=YELLOW, outline=NAVY, width=5)
    d.rounded_rectangle((6, 6, w - 7, h - 7), radius=18, outline=YELLOW, width=6)
    return im


PALETTES = {
    'bakery': dict(COMMON, walls=C(YELLOW), pilasters=C(ORANGE), cornice=C(ORANGE), roof=C(BLUE),
                   canopy=C(BLUE), sign_cupcake=C(ORANGE), sign_frosting=C(PINK), sign_cherry=C(RED)),
    'house': dict(COMMON, walls=C(BLUE), roof=C(ORANGE), trim=C(WHITE), doors=C(ORANGE), foundation=C(CREAM),
                  chimney=C(ORANGE_DK), chimney_cap=C(WHITE), porch_deck=C(CREAM), mailbox=C(RED),
                  mailbox_post=C(WHITE), flower_bushes=C(PINK, rough=0.9)),
    'bank': dict(COMMON, walls=C(SKY), base=C(BLUE_DK), cornice=C(BLUE_DK), steps=C(WHITE), columns=C(WHITE),
                 pediment=C(WHITE), pediment_trim=C(BLUE), cash_machine=C(ORANGE), doors=C(BLUE),
                 coin=C(YELLOW, rough=0.4, decal=dict(img=coin_img(), axis='z'))),
    'townhall': dict(COMMON, walls=C(ORANGE), base=C(CREAM), cornice=C(WHITE), roof=C(BLUE), chimney=C(ORANGE_DK),
                     chimney_cap=C(WHITE), tower=C(WHITE), tower_trim=C(BLUE), dome=C(BLUE),
                     clock=C(WHITE, decal=dict(img=clock_img(), axis='z')), steps=C(CREAM), columns=C(WHITE),
                     pediment=C(CREAM), pediment_trim=C(WHITE), doors=C(GREEN), flagpole=C(WHITE), flag=C(BLUE)),
    'supply': dict(COMMON, storefront=C(BLUE), shed=C(YELLOW), roof=C(BLUE_DK), roof_trim=C(ORANGE), header=C(BLUE),
                   rollup_door=C(ORANGE), doors=C(ORANGE), trim=C(WHITE), sign_frame=C(NAVY),
                   sign=C(ORANGE, decal=dict(img=sign_img(), axis='z')), chimney=C(ORANGE_DK), chimney_cap=C(WHITE),
                   chalkboard_frame=C(ORANGE), lumber=C(WOOD), bench=C(WOOD), pallet=C(WOOD),
                   cement_bags=C('#EEE6D8'), bricks=C(RED), walls=C(BLUE)),
}


# v4 (Edgar, 2026-12-17): same parts and colours as v3, plus surface detail that survives painting.
# 'tex' names a tiling normal + occlusion map from texmaps.py; painting only swaps the base colour,
# so the brick, stone, shingle or board pattern stays under any colour he picks.
V4_TEX = {
    'bakery': dict(walls='stucco', pilasters='brick', cornice='stone', roof='ribs', pavement='paving'),
    'house': dict(walls='siding', roof='shingle', porch_deck='planks', steps='planks', chimney='brick',
                  foundation='stone', walk='paving'),
    'bank': dict(walls='stone', base='stone', steps='stone', columns='stucco', pavement='paving'),
    'townhall': dict(walls='brick', chimney='brick', base='stone', steps='stone', roof='shingle', pavement='paving',
                     tower='stucco'),
    'supply': dict(storefront='brick', shed='siding', roof='ribs', rollup_door='ribs', pavement='paving',
                   lumber='planks', bench='planks', pallet='planks', walls='brick'),
}


def v4_palette(key):
    pal = {k: dict(v) for k, v in PALETTES[key].items()}
    for part, kind in V4_TEX[key].items():
        pal[part]['tex'] = kind
    if key == 'townhall':
        pal['pediment_trim'] = C(BLUE)  # the portico roof reads as roof, like the bank's
        pal['fascia'] = C(NAVY)         # eave and rake boards, and the tower's base band
    return pal


def debug_palette(parts):
    rng = np.random.default_rng(3)
    return {p: C('#%02x%02x%02x' % tuple(rng.integers(30, 255, 3))) for p in parts}


def build(key):
    if key == 'bakery':
        import bakery
        p, _ = bakery.build(os.path.join(HERE, bakery.SHEET), far=False)
        return p, 'lifeucate_bakery'
    if key == 'house':
        import house
        sheet = Image.open(os.path.join(HERE, house.SHEET)).convert('RGBA')
        p, _ = house.build(sheet)
        for e in p.log:  # same move as house.py: the lot's front edge at z = 0
            e[2][:, 2] -= house.LOT_FRONT
        return p, 'lifeucate_house'
    import civic
    fn, sheet = civic.BUILDERS[key]
    p, _ = fn(sheet, far=False)
    return p, 'lifeucate_' + {'supply': 'supplystore'}.get(key, key)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    debug = '--debug' in sys.argv
    v4 = '--v4' in sys.argv
    forge.Painter.V4 = v4
    ver = 'v4' if v4 else 'v3'
    out = args[0] if args else 'dist/paint'
    keys = args[1:] or ['bakery', 'house', 'bank', 'townhall', 'supply']
    os.makedirs(out, exist_ok=True)
    for key in keys:
        p, name = build(key)
        parts = sorted({e[0] for e in p.log})
        pal = debug_palette(parts) if debug else (v4_palette(key) if v4 else PALETTES[key])
        info = write_glb_painted(os.path.join(out, name + '_' + ver + '.glb'), p, pal, name + '_' + ver,
                                 extras={'source': 'lifeucate/paint/paintable.py', 'paintable_parts': parts})
        print(key, json.dumps(info))


if __name__ == '__main__':
    main()
