"""Side-by-side review board: Edgar's photo crop next to the matched render, plus extra views.
usage: python3 -m recon.pony.sheet <car> prefix out.jpg [extra views...]"""
import sys, glob
from PIL import Image, ImageDraw

PHOTO = {   # upload id prefix, crop box in the full-size screenshot (x0, y0, x1, y1)
    'fastback70': ('26353939', (680, 760, 1590, 1260)),
    'restomod69': ('e5f59156', (330, 760, 1960, 1260)),
    'widebody': ('c263cdb5', (480, 330, 1790, 880)),
    'trackgt': ('3078c5a0', (0, 150, 2256, 1300)),
}


def fit(im, w, h):
    im = im.copy(); im.thumbnail((w, h)); c = Image.new('RGB', (w, h), (24, 26, 30)); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c


def main():
    car, pre, out = sys.argv[1:4]; extra = sys.argv[4:]
    pid, box = PHOTO[car]; ph = Image.open(glob.glob(f'/mnt/project-files/uploads/hearth/{pid}*')[0]).convert('RGB').crop(box)
    W, H = 900, 560
    tiles = [('Edgar\'s photo', ph), ('ModelForge model, same angle', Image.open(f'{pre}_photo_{car}.png'))] + [(v, Image.open(f'{pre}_{v}.png')) for v in extra]
    rows = (len(tiles) + 1) // 2; sheet = Image.new('RGB', (2 * W, rows * H), (24, 26, 30)); d = ImageDraw.Draw(sheet)
    for i, (lab, im) in enumerate(tiles):
        x, y = (i % 2) * W, (i // 2) * H; sheet.paste(fit(im.convert('RGB'), W - 8, H - 8), (x + 4, y + 4))
        d.rectangle((x + 4, y + 4, x + 12 + 9 * len(lab), y + 26), fill=(0, 0, 0)); d.text((x + 9, y + 9), lab, fill=(255, 255, 255))
    sheet.save(out, quality=88); print('sheet', out, sheet.size)


if __name__ == "__main__": main()
