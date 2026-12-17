"""Review pictures for the speech mouth shapes. usage: speech_review.py SPEECH.glb OUTDIR
Renders with lifeucate/render/chibi_render.py (MF_CHROMIUM optional). Writes:
  detail_visemes.render.jpg   the 15 speech mouth shapes (visemes) plus neutral, face front, close (a 4 x 4 sheet)
  detail_visemes_side.render.jpg  oh, oo, ee, m from three-quarter (lips forward / wide / pressed in depth)
  detail_shapes.render.jpg    the new single shapes at full strength: funnel, pucker, stretch, press, lower lip roll, + jaw open with each
  labels.json, visemes.jpg (library picture)"""
import sys, os, json, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
glb, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../lifeucate'))
os.makedirs(R + '/dist', exist_ok=True); shutil.copy(glb, R + '/dist/_sp.glb')
TABLE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visemes.json')))['visemes']
Y0 = float(os.environ.get('MILO_Y0', '0.64')); FACE_Y = float(os.environ.get('FACE_Y', '0.32'))   # mouth height above the model centre
def shot(name, w, h, **c):
    c.setdefault('glbs', ['dist/_sp.glb']); c['cy'] = c.get('cy', 0) + Y0; c['ty'] = c.get('ty', 0) + Y0; p = f'{out}/_{name}.png'
    subprocess.run([sys.executable, R + '/render/chibi_render.py', p, str(w), str(h), json.dumps(c)], cwd=R, check=True, capture_output=True)
    return name, p
SAY = {'sil': 'rest', 'PP': 'm b p', 'FF': 'f v', 'TH': 'th', 'DD': 't d', 'kk': 'k g', 'CH': 'ch sh j', 'SS': 's z', 'nn': 'n l', 'RR': 'r',
       'aa': 'ah', 'E': 'eh', 'I': 'ee', 'O': 'oh', 'U': 'oo w'}
close = dict(yaw=0, cy=FACE_Y, ty=FACE_Y - 0.01, cz=0.75, fov=20, noshadow=True)
jobs = {f'v_{k}': (360, 300, dict(morph=mix, **close)) for k, mix in TABLE.items()}
jobs['v_smile'] = (360, 300, dict(morph={'mouthSmileLeft': 1, 'mouthSmileRight': 1, 'jawOpen': 0.3}, **close))
side = dict(yaw=0.7, cy=FACE_Y, ty=FACE_Y - 0.01, cz=0.75, fov=20, noshadow=True)
for k in ['sil', 'O', 'U', 'I', 'PP', 'aa']: jobs[f's_{k}'] = (450, 375, dict(morph=TABLE[k], **side))
SH = {'funnel': {'mouthFunnel': 1}, 'pucker': {'mouthPucker': 1}, 'stretch': {'mouthStretchLeft': 1, 'mouthStretchRight': 1},
      'press': {'mouthPressLeft': 1, 'mouthPressRight': 1}, 'lower lip roll': {'mouthRollLower': 1}, 'jaw open': {'jawOpen': 1},
      'jaw open + funnel': {'jawOpen': 0.6, 'mouthFunnel': 1}, 'jaw open + pucker': {'jawOpen': 0.4, 'mouthPucker': 1}, 'jaw open + stretch': {'jawOpen': 0.6, 'mouthStretchLeft': 1, 'mouthStretchRight': 1}}
for i, (k, m) in enumerate(SH.items()): jobs[f'h{i}'] = (450, 375, dict(morph=m, **close))
with ThreadPoolExecutor(4) as ex: P = dict(ex.map(lambda kv: shot(kv[0], kv[1][0], kv[1][1], **kv[1][2]), jobs.items()))
def sheet(items, cols, tw, th, path):
    rows = (len(items) + cols - 1) // cols; im = Image.new('RGB', (cols * tw, rows * th), 'white'); dr = ImageDraw.Draw(im)
    for i, (key, lab) in enumerate(items):
        t = Image.open(P[key]).convert('RGB').resize((tw, th)); x, y = (i % cols) * tw, (i // cols) * th; im.paste(t, (x, y))
        dr.rectangle([x, y, x + 8 + 7 * len(lab), y + 18], fill='white'); dr.text((x + 4, y + 3), lab, fill='black')
    im.save(path, quality=90); return im
vis = [(f'v_{k}', f'{k}: {SAY[k]}') for k in TABLE] + [('v_smile', 'smile + jaw 0.3 (compare)')]
sheet(vis, 4, 360, 300, f'{out}/detail_visemes.render.jpg').save(f'{out}/visemes.jpg', quality=88)
sheet([(f's_{k}', f'{k}: {SAY[k]}, three-quarter') for k in ['sil', 'O', 'U', 'I', 'PP', 'aa']], 3, 450, 375, f'{out}/detail_visemes_side.render.jpg')
sheet([(f'h{i}', k) for i, k in enumerate(SH)], 3, 450, 375, f'{out}/detail_shapes.render.jpg')
labels = [{'file': 'detail_visemes.render.jpg', 'label': 'the 15 speech mouth shapes (visemes) and a smile for comparison, face front, close; caption = the sounds each is for'},
          {'file': 'detail_visemes_side.render.jpg', 'label': 'speech mouth shapes from three-quarter: rest, oh, oo, ee, m/b/p, ah (lips forward, wide, pressed)'},
          {'file': 'detail_shapes.render.jpg', 'label': 'new single mouth controls at full strength: funnel, pucker, stretch, press, lower lip roll, and jaw open alone and with them'}]
json.dump(labels, open(f'{out}/labels.json', 'w'), indent=1)
for p in P.values(): os.remove(p)
os.remove(R + '/dist/_sp.glb')
