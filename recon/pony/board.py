"""Four-car review board: Edgar's photo | ModelForge model from the same angle | rear three-quarter.
usage: python3 -m recon.pony.board <render dir> out.jpg"""
import sys, glob
from PIL import Image, ImageDraw
from .sheet import PHOTO, fit

NAMES = {'fastback70': "'70 Fastback", 'restomod69': "'69 Restomod", 'widebody': 'Widebody Pony', 'trackgt': 'Track Pony GT'}
d0, out = sys.argv[1], sys.argv[2]; W, H = 620, 380
sheet = Image.new('RGB', (3 * W + 16, 4 * (H + 28) + 16), (18, 19, 22)); d = ImageDraw.Draw(sheet)
for r, (c, name) in enumerate(NAMES.items()):
    pid, box = PHOTO[c]; y = 8 + r * (H + 28)
    d.text((10, y + 6), f"{name}:   Edgar's photo   |   ModelForge model, same angle   |   rear three-quarter", fill=(240, 240, 240))
    ph = Image.open(glob.glob(f'/mnt/project-files/uploads/hearth/{pid}*')[0]).convert('RGB').crop(box)
    for k, im in enumerate([ph, Image.open(f'{d0}/{c}_photo_{c}.png'), Image.open(f'{d0}/{c}_r34.png')]):
        sheet.paste(fit(im.convert('RGB'), W - 4, H - 4), (8 + k * W, y + 26))
sheet.save(out, quality=88); print('board', out, sheet.size)
