# Side-by-side review sheet: the game's current file (top row) against the ModelForge build (bottom row), same views and lights.
# usage: python3 compare.py game.glb new.glb out.jpg [size] [label]     (renders with recon/atv/render.py, Blender as a Python module)
import sys, os, subprocess, tempfile
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', 'atv', 'render.py')
g, n, out = sys.argv[1:4]; size = sys.argv[4] if len(sys.argv) > 4 else '560'; label = sys.argv[5] if len(sys.argv) > 5 else 'ModelForge'
views = ['front34', 'left', 'rear34']; tmp = tempfile.mkdtemp()
rows = []
for tag, f in (('game now', g), (label, n)):
    d = os.path.join(tmp, tag.replace(' ', '_'))
    subprocess.run([sys.executable, R, f, d, size, '--views=' + ','.join(views)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ims = [Image.open(os.path.join(d, v + '.png')).convert('RGB') for v in views]
    for im, v in zip(ims, views): ImageDraw.Draw(im).text((8, 6), f'{tag}  {v}', fill=(20, 20, 20))
    rows.append(ims)
W, H = rows[0][0].size; sheet = Image.new('RGB', (W * len(views), H * 2), 'white')
for r, ims in enumerate(rows):
    for c, im in enumerate(ims): sheet.paste(im, (c * W, r * H))
sheet.save(out, quality=88); print('wrote', out)
