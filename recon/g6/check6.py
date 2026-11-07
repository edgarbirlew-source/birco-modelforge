"""G6 Enthusiast check sheets.

  closeups OUT REF_SHEET   each close-up along the bottom row of the reference sheet next to the same close-up of G6:
                           the high-detail Blender model and the game model (the GLB, rendered in the same Blender
                           scene), under the Poly Haven outdoor HDRI -> OUT/enthusiast_closeups.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# bottom row of the 1672 x 941 'Ford GT40 MK I Gulf #6' reference sheet (tile picture only, label bar excluded)
REF_TILES = [('headlight', 'Headlight / nose', (2, 646, 247, 772)), ('hood_pin', 'Hood pin', (250, 646, 470, 772)),
             ('mirror', 'Side mirror', (475, 646, 677, 772)), ('window_vent', 'Window / vent', (681, 646, 964, 772)),
             ('wheel', 'Wheel / tyre', (968, 646, 1184, 772)), ('exhaust', 'Exhaust', (1188, 646, 1411, 772)),
             ('deck_vents', 'Rear deck vents', (1415, 646, 1670, 772))]


def _font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _fit(im, h):
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def _cover(im, w, h):
    """Centre-crop to the aspect w:h, then resize (keeps the subject the size the camera framed it)."""
    a = w / h
    if im.width / im.height > a:
        nw = round(im.height * a); x = (im.width - nw) // 2; im = im.crop((x, 0, x + nw, im.height))
    else:
        nh = round(im.width / a); y = (im.height - nh) // 2; im = im.crop((0, y, im.width, y + nh))
    return im.resize((w, h), Image.LANCZOS)


def closeups(out, ref_sheet):
    ref = Image.open(ref_sheet).convert('RGB'); st = os.path.join(out, 'stills')
    H = 300; rows = []; f = _font(18); fs = _font(15)
    for key, title, box in REF_TILES:
        r = ref.crop(box); W = round(H * r.width / r.height)
        tiles = [(_fit(r, H), 'reference sheet')]
        for model, cap in (('hi', 'G6 high-detail (Blender)'), ('game', 'G6 game model (< 100k)')):
            p = os.path.join(st, f'{model}_{key}.png')
            tiles.append((_cover(Image.open(p).convert('RGB'), W, H) if os.path.exists(p) else Image.new('RGB', (W, H), (60, 60, 60)), cap))
        row = Image.new('RGB', (sum(t.width for t, _ in tiles) + 12 * (len(tiles) - 1), H + 54), (255, 255, 255)); d = ImageDraw.Draw(row)
        d.text((6, 4), title, fill=(0, 0, 0), font=f); x = 0
        for t, cap in tiles:
            row.paste(t, (x, 30)); d.text((x + 6, H + 33), cap, fill=(70, 70, 70), font=fs); x += t.width + 12
        rows.append(row)
    Wm = max(r.width for r in rows); sheet = Image.new('RGB', (Wm, sum(r.height + 10 for r in rows)), (255, 255, 255)); y = 0
    for r in rows: sheet.paste(r, (0, y)); y += r.height + 10
    p = os.path.join(out, 'enthusiast_closeups.jpg'); sheet.save(p, quality=90); return p


if __name__ == '__main__':
    if sys.argv[1] == 'closeups': print(closeups(sys.argv[2], sys.argv[3]))
