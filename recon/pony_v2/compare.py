# Side-by-side sheet: the game's current car (left) and the new build (right), same Cycles views from recon/cruiser/look.py.
# usage: python3 compare.py GAME.glb NEW.glb out.jpg [--views=front34,side,rear34,front_close] [--labels=game,new]
import sys, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
LOOK = os.path.join(HERE, '..', 'cruiser', 'look.py')
A = sys.argv[1:]; game, new, out = A[:3]
views = ([a[8:] for a in A if a.startswith('--views=')] or ['front34,side,rear34,front_close'])[0]
labels = ([a[9:] for a in A if a.startswith('--labels=')] or ['game today,new ModelForge build'])[0].split(',')
tmp = tempfile.mkdtemp()
sheets = []
for i, g in enumerate((game, new)):
    o = os.path.join(tmp, '%d.jpg' % i)
    subprocess.run([sys.executable, LOOK, g, o, '--views=' + views, '--size=560', '--cols=1'], check=True, capture_output=True)
    sheets.append(Image.open(o))
W = sum(s.width for s in sheets) + 10; H = max(s.height for s in sheets) + 30
S = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(S)
try: f = ImageFont.truetype('DejaVuSans.ttf', 18)
except Exception: f = ImageFont.load_default()
x = 0
for s, lab in zip(sheets, labels):
    d.text((x + 8, 5), lab, fill=(0, 0, 0), font=f); S.paste(s, (x, 30)); x += s.width + 10
S.save(out, quality=88); print(out)
