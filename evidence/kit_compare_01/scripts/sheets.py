import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageOps
OUT = sys.argv[1]; R = OUT + '/r'
C = [('birco', 'BIRCO kit truck'), ('gpu_hy', 'GPU Hunyuan3D-2mv'), ('gpu_t2', 'GPU TRELLIS.2'), ('triposr', 'Tripo (TripoSR)')]
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
except Exception: F = ImageFont.load_default()
def lab(im, t):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, im.size[0], 38], fill=(20, 22, 26)); d.text((10, 5), t, fill='white', font=F); return im
def photo_sheet(which, path):
    ph = ImageOps.exif_transpose(Image.open(path)).convert('RGBA')
    W, H = Image.open(f'{R}/birco_grey_{which}/v.png').size; ph = ph.resize((W, H))
    bgp = Image.new('RGB', (W, H), (236, 238, 241)); bgp.paste(ph, (0, 0), ph)
    tiles = [[lab(bgp.copy(), f'Owner photo {which}')], [lab(bgp.copy(), f'Owner photo {which}')]]
    for cid, name in C:
        for row, mode in enumerate(('grey', 'tex')):
            ren = Image.open(f'{R}/{cid}_{mode}_{which}/v.png').convert('RGBA')
            plain = Image.new('RGB', (W, H), (236, 238, 241)); plain.paste(ren, (0, 0), ren)
            tiles[row].append(lab(plain, f'{name}, {"plain grey" if mode == "grey" else "textured"}'))
    sh = Image.new('RGB', (W * 5, H * 2), 'white')
    for r, row in enumerate(tiles):
        for c, t in enumerate(row): sh.paste(t, (c * W, r * H))
    sh.thumbnail((3200, 3200)); sh.save(f'{OUT}/compare_photo{which}.jpg', quality=86)
photo_sheet('A', '/home/claude/owner_photos/20241127_081836.png'); photo_sheet('B', '/home/claude/owner_photos/20260501_065024.jpg')
for mode in ('grey', 'tex'):
    views = ['front34', 'side', 'rear34', 'front']
    W, H = Image.open(f'{R}/birco_{mode}_S/front34.png').size
    sh = Image.new('RGB', (W * 4, H * 4), 'white')
    for r, (cid, name) in enumerate(C):
        for c, v in enumerate(views):
            sh.paste(lab(Image.open(f'{R}/{cid}_{mode}_S/{v}.png').convert('RGB'), f'{name}: {v}{" (grey)" if mode == "grey" else ""}'), (c * W, r * H))
    sh.thumbnail((3200, 3200)); sh.save(f'{OUT}/compare_studio_{mode}.jpg', quality=86)
print('ok')
