# sheet.py DIR A B OUT [keys...]: before/after pairs of seam close-ups, labelled
import sys, os
from PIL import Image, ImageDraw, ImageFont
d, A, B, out = sys.argv[1:5]; keys = sys.argv[5:]
if not keys: keys = sorted({f.split('__', 1)[1][:-4] for f in os.listdir(d) if f.startswith(A + '__')})
W = 640; rows = []
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except Exception: font = ImageFont.load_default()
for k in keys:
    ims = []
    for m in (A, B):
        im = Image.open(f'{d}/{m}__{k}.png').convert('RGB'); im = im.resize((W, int(W * im.size[1] / im.size[0])))
        dr = ImageDraw.Draw(im); lab = f"{m.replace('candidate_', '').upper()}  {k.replace('_', ' ')}"
        dr.rectangle((0, 0, 12 + 13 * len(lab), 34), fill=(0, 0, 0)); dr.text((8, 5), lab, fill=(255, 255, 255), font=font); ims.append(im)
    r = Image.new('RGB', (2 * W + 8, ims[0].size[1]), 'white'); r.paste(ims[0], (0, 0)); r.paste(ims[1], (W + 8, 0)); rows.append(r)
H = sum(r.size[1] + 8 for r in rows); S = Image.new('RGB', (2 * W + 8, H), 'white'); y = 0
for r in rows: S.paste(r, (0, y)); y += r.size[1] + 8
S.save(out, quality=82); print(out, S.size)
