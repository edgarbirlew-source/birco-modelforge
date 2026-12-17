"""Review and library pictures for Milo. usage: render_review.py MILO.glb ORIGINAL.glb OUTDIR
Needs MF_CHROMIUM. Copies the GLBs into lifeucate/dist/ (the renderer serves lifeucate/) and writes:
  detail_*.render.jpg (900x750, run first so the review always sends it), thumb/turnaround/moves/closeups/before_after .jpg"""
import sys, os, json, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
glb, orig, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../lifeucate'))
shutil.copy(glb, R + '/dist/_rv_milo.glb'); shutil.copy(orig, R + '/dist/_rv_orig.glb')
M, O = 'dist/_rv_milo.glb', 'dist/_rv_orig.glb'
Y0 = float(os.environ.get('MILO_Y0', '0.64'))  # model centre height (feet on y=0, 1.28 m tall)
def shot(name, w, h, **c):
    c.setdefault('glbs', [M]); c['cy'] = c.get('cy', 0) + Y0; c['ty'] = c.get('ty', 0) + Y0; p = f'{out}/_{name}.png'
    subprocess.run([sys.executable, R + '/render/chibi_render.py', p, str(w), str(h), json.dumps(c)], cwd=R, check=True, capture_output=True)
    return name, p
head = dict(cy=0.47, ty=0.45, cz=1.7, fov=20)
jobs = {  # detail renders: (w, h, cfg)
 'run':                (900, 750, dict(clip='Run', t=0.25, yaw=1.2, cy=0.1, ty=0.0, cz=4.2, fov=24)),
 'face_front':         (900, 750, dict(yaw=0, **head)),
 'face_three_quarter': (900, 750, dict(yaw=0.6, **head)),
 'hairline_close':     (900, 750, dict(yaw=0.25, cy=0.53, ty=0.51, cz=1.05, fov=20)),
 'head_back':          (900, 750, dict(yaw=3.14159, **head)),
 'hands':              (900, 750, dict(yaw=0, cy=0.05, ty=0.0, cz=2.6, fov=24)),
 'feet':               (900, 750, dict(yaw=0.4, cy=-0.25, ty=-0.45, cz=1.9, fov=24)),
}
jobs.update({f'tt{i}': (500, 900, dict(yaw=i * 0.7854, cy=0.0, ty=0.0, cz=4.6, fov=24)) for i in range(8)})
jobs.update({f'mv_{c}': (600, 800, dict(clip=c, t=0.3, yaw=0.5, cy=0.0, ty=0.0, cz=4.6, fov=24)) for c in ['Idle', 'Walk', 'Run', 'Wave', 'Cheer', 'Sit']})
jobs['thumb'] = (600, 800, dict(yaw=0.45, cy=0.0, ty=0.0, cz=4.6, fov=24))
for i, (y, lab) in enumerate([(0, 'f'), (0.6, 'q')]):
    jobs['ba_o' + lab] = (450, 380, dict(glbs=[O], yaw=y, cy=0.53, ty=0.51, cz=1.2, fov=20))
    jobs['ba_n' + lab] = (450, 380, dict(yaw=y, cy=0.53, ty=0.51, cz=1.2, fov=20))
with ThreadPoolExecutor(4) as ex: P = dict(ex.map(lambda kv: shot(kv[0], kv[1][0], kv[1][1], **kv[1][2]), jobs.items()))
labels = {'run': 'Run move, mid stride (rig check: face, shoulders, elbows)', 'face_front': 'face, front, close',
          'face_three_quarter': 'face, three-quarter, close', 'hairline_close': 'forehead and hairline, close (clump removed)',
          'head_back': 'back of the head and neck', 'hands': 'hands, arms and tank top', 'feet': 'bare feet'}
for k in labels: Image.open(P[k]).convert('RGB').save(f'{out}/detail_{k}.render.jpg', quality=90)
json.dump([{'file': f'detail_{k}.render.jpg', 'label': v} for k, v in labels.items()], open(f'{out}/labels.json', 'w'), indent=1)
def row(keys, name):
    ims = [Image.open(P[k]).convert('RGB') for k in keys]; W = sum(i.width for i in ims); im = Image.new('RGB', (W, max(i.height for i in ims)), 'white')
    x = 0
    for i in ims: im.paste(i, (x, 0)); x += i.width
    im.save(f'{out}/{name}.jpg', quality=88)
Image.open(P['thumb']).convert('RGB').save(f'{out}/thumb.jpg', quality=88)
row([f'tt{i}' for i in range(8)], 'turnaround'); row([f'mv_{c}' for c in ['Idle', 'Walk', 'Run', 'Wave', 'Cheer', 'Sit']], 'moves')
row(['ba_of', 'ba_nf', 'ba_oq', 'ba_nq'], 'before_after')
a = [Image.open(P[k]).convert('RGB').resize((450, 375)) for k in ['face_front', 'face_three_quarter', 'head_back', 'hands', 'feet', 'run']]
im = Image.new('RGB', (1350, 750))
for i, t in enumerate(a): im.paste(t, ((i % 3) * 450, (i // 3) * 375))
im.save(f'{out}/closeups.jpg', quality=88)
for k, p in P.items(): os.remove(p)
for f in ['_rv_milo.glb', '_rv_orig.glb']: os.remove(R + '/dist/' + f)
