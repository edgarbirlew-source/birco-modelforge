# Before/after sheet: each of Edgar's photos next to renders of the model(s) from about the same angle.
# usage: python3 compare_sheet.py out.jpg photo1.jpg render1a.png[,render1b.png] photo2.jpg ... (labels from --labels=Photo,v1,v2)
import sys
from PIL import Image, ImageDraw
A = sys.argv[1:]; OUT = A[0]
labels = ([a[9:] for a in A if a.startswith('--labels=')] or ['Photo,Model'])[0].split(',')
args = [a for a in A[1:] if not a.startswith('--')]
rows = [(args[i], args[i + 1].split(',')) for i in range(0, len(args), 2)]
H = 300; tiles = []
for ph, rs in rows:
    ims = [Image.open(ph).convert('RGB')] + [Image.open(r).convert('RGB') for r in rs]
    ims = [im.resize((int(im.width * H / im.height), H)) for im in ims]
    tiles.append(ims)
W = max(sum(im.width for im in t) + 10 * len(t) for t in tiles)
sheet = Image.new('RGB', (W, (H + 30) * len(tiles)), 'white'); d = ImageDraw.Draw(sheet)
for r, t in enumerate(tiles):
    x = 0
    for k, im in enumerate(t):
        sheet.paste(im, (x, r * (H + 30) + 26)); d.text((x + 4, r * (H + 30) + 6), labels[k] if k < len(labels) else '', fill='black'); x += im.width + 10
sheet.save(OUT, quality=88)
