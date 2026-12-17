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
 'cheer':              (900, 750, dict(clip='Cheer', t=0.3, yaw=0.35, cy=0.3, ty=0.25, cz=3.0, fov=24)),
 'cheer_back':         (900, 750, dict(clip='Cheer', t=0.3, yaw=2.6, cy=0.3, ty=0.25, cz=3.0, fov=24)),
 'cheer_side':         (900, 750, dict(clip='Cheer', t=0.3, yaw=1.5708, cy=0.3, ty=0.25, cz=3.0, fov=24)),
 'wave':               (900, 750, dict(clip='Wave', t=0.3, yaw=-0.3, cy=0.3, ty=0.25, cz=3.0, fov=24)),
 'wave_back':          (900, 750, dict(clip='Wave', t=0.3, yaw=3.14159, cy=0.3, ty=0.25, cz=3.0, fov=24)),
 'armpit_close':       (900, 750, dict(clip='Cheer', t=0.3, yaw=1.2, cy=0.2, ty=0.17, cz=1.8, fov=16)),
 'armholes_close':     (900, 750, dict(yaw=0.6, cy=0.24, ty=0.2, cz=1.8, fov=16)),
 'climb':              (900, 750, dict(clip='Climb', t=0.0, yaw=0.6, cy=0.1, ty=0.05, cz=4.0, fov=24)),
 'climb_reach':        (900, 750, dict(clip='Climb', t=0.4, yaw=-0.5, cy=0.1, ty=0.05, cz=4.0, fov=24)),
 'climb_back':         (900, 750, dict(clip='Climb', t=0.8, yaw=3.14159, cy=0.1, ty=0.05, cz=4.0, fov=24)),
}
jobs = {k: v for k, v in jobs.items() if not k.startswith('climb') or os.environ.get('NO_CLIMB') != '1'}
FACE = {'neutral': {}, 'blink': {'eyeBlinkLeft': 1, 'eyeBlinkRight': 1}, 'look left and up': {'eyeLookOutLeft': 1, 'eyeLookInRight': 1, 'eyeLookUpLeft': 0.5, 'eyeLookUpRight': 0.5},
        'wink': {'eyeBlinkLeft': 1, 'mouthSmileLeft': 0.6}, 'happy (jaw open, smile, brows up)': {'jawOpen': 0.7, 'mouthSmileLeft': 1, 'mouthSmileRight': 1, 'browInnerUp': 0.5},
        'cross (brows down, frown)': {'browDownLeft': 1, 'browDownRight': 1, 'mouthFrownLeft': 1, 'mouthFrownRight': 1}}
if os.environ.get('FACE_LIDS', '0') != '1':  # built without eyelids: no blink or wink, show other controls instead
    FACE = {'neutral': {}, 'look left and up': FACE['look left and up'],
            'look right and down': {'eyeLookInLeft': 1, 'eyeLookOutRight': 1, 'eyeLookDownLeft': 0.6, 'eyeLookDownRight': 0.6},
            'smile': {'mouthSmileLeft': 1, 'mouthSmileRight': 1}, 'happy (jaw open, smile, brows up)': FACE['happy (jaw open, smile, brows up)'],
            'cross (brows down, frown)': FACE['cross (brows down, frown)']}
import struct as _st
_b = open(glb, 'rb').read(); _g = json.loads(_b[20:20 + _st.unpack_from('<I', _b, 12)[0]])
REAL_EYES = any(n.get('extras', {}).get('faceRig', {}).get('lookNodes') for n in _g['nodes'])
LOOK = {}
if REAL_EYES:  # eyeballs.py: the eyeballs turn (cfg.look) and real lids close (blink / wink / squint)
    FACE = {'neutral': {}, 'blink': {'eyeBlinkLeft': 1, 'eyeBlinkRight': 1}, 'look left and up': {}, 'look right and down': {},
            'wink (left) and smile': {'eyeBlinkLeft': 1, 'mouthSmileLeft': 1, 'mouthSmileRight': 0.6},
            'happy (squint, jaw open, smile, brows up)': {'eyeSquintLeft': 0.6, 'eyeSquintRight': 0.6, 'jawOpen': 0.7, 'mouthSmileLeft': 1, 'mouthSmileRight': 1, 'browInnerUp': 0.5}}
    LOOK = {'look left and up': {'side': 25, 'up': 12}, 'look right and down': {'side': -25, 'up': -12}}
    BLINK = any('eyeBlinkLeft' in n.get('extras', {}).get('faceRig', {}).get('nodeControls', {}) for n in _g['nodes'])
    if not BLINK:   # eyeballs.py without EYE_BLINK=1: eyeballs turn, lids squint, no blink
        FACE = {'neutral': {}, 'look left and up': {}, 'look right and down': {}, 'look left': {},
                'squint and smile': {'eyeSquintLeft': 1, 'eyeSquintRight': 1, 'mouthSmileLeft': 1, 'mouthSmileRight': 1},
                'happy (squint, jaw open, smile, brows up)': {'eyeSquintLeft': 0.6, 'eyeSquintRight': 0.6, 'jawOpen': 0.7, 'mouthSmileLeft': 1, 'mouthSmileRight': 1, 'browInnerUp': 0.5}}
        LOOK['look left'] = {'side': 30, 'up': 0}
for i, (k, mo) in enumerate(FACE.items()): jobs[f'fx{i}'] = (450, 375, dict(yaw=0, cy=0.4, ty=0.39, cz=1.0, fov=20, morph=mo, noshadow=True, **({'look': LOOK[k]} if k in LOOK else {})))
if REAL_EYES:
    jobs['eyes_close'] = (900, 750, dict(yaw=0.15, cy=0.42, ty=0.41, cz=0.62, fov=20, noshadow=True))
    if BLINK: jobs['eyes_closed'] = (900, 750, dict(yaw=0.15, cy=0.42, ty=0.41, cz=0.62, fov=20, noshadow=True, morph={'eyeBlinkLeft': 1, 'eyeBlinkRight': 1}))
    jobs['eyes_half'] = (900, 750, dict(yaw=-0.3, cy=0.42, ty=0.41, cz=0.62, fov=20, noshadow=True, morph={('eyeBlinkLeft' if BLINK else 'eyeSquintLeft'): 0.55, ('eyeBlinkRight' if BLINK else 'eyeSquintRight'): 0.55}, look={'side': -15, 'up': 0}))
jobs.update({f'tt{i}': (500, 900, dict(yaw=i * 0.7854, cy=0.0, ty=0.0, cz=4.6, fov=24)) for i in range(8)})
jobs.update({f'mv_{c}': (600, 800, dict(clip=c, t=0.3, yaw=0.5, cy=0.0, ty=0.0, cz=4.6, fov=24)) for c in ['Idle', 'Walk', 'Run', 'Wave', 'Cheer', 'Sit'] + ([] if os.environ.get('NO_CLIMB') == '1' else ['Climb'])})
jobs['thumb'] = (600, 800, dict(yaw=0.45, cy=0.0, ty=0.0, cz=4.6, fov=24))
for i, (y, lab) in enumerate([(0, 'f'), (0.6, 'q')]):
    jobs['ba_o' + lab] = (450, 380, dict(glbs=[O], yaw=y, cy=0.53, ty=0.51, cz=1.2, fov=20))
    jobs['ba_n' + lab] = (450, 380, dict(yaw=y, cy=0.53, ty=0.51, cz=1.2, fov=20))
with ThreadPoolExecutor(4) as ex: P = dict(ex.map(lambda kv: shot(kv[0], kv[1][0], kv[1][1], **kv[1][2]), jobs.items()))
labels = {'run': 'Run move, mid stride (rig check: face, shoulders, elbows)', 'face_front': 'face, front, close',
          'face_three_quarter': 'face, three-quarter, close', 'hairline_close': 'forehead and hairline, close (clump removed)',
          'head_back': 'back of the head and neck', 'hands': 'hands, arms and tank top', 'feet': 'bare feet',
          'cheer': 'Cheer move, arms up in a V, front (palms forward, elbows bent)', 'cheer_back': 'Cheer move, arms up, back (shoulders and back skin)',
          'cheer_side': 'Cheer move, arms up, side (shoulder and armpit)', 'wave': 'Wave move, front (forearm up, palm forward, elbow bending)',
          'wave_back': 'Wave move, back (shoulder and back skin)',
          'armpit_close': 'Cheer move, armpit and tank-top armhole, close (bound edge, skin under the arm)',
          'armholes_close': 'tank top armhole and neckline binding at rest, close',
          'climb': 'Climb move, one hand pulled in, other knee up', 'climb_reach': 'Climb move, one hand reaching high, other knee up',
          'climb_back': 'Climb move, from behind (shoulders, back skin)'}
if REAL_EYES and BLINK: labels['eyes_closed'] = 'eyes, close: both lids fully closed (blink)'
if REAL_EYES: labels.update({'eyes_close': 'eyes, close: real eyeballs in the carved eye openings (no painted eyes)', 'eyes_half': 'eyes, close: lids ' + ('half closed' if BLINK else 'squinting') + ', eyeballs turned to his right'})
labels = {k: v for k, v in labels.items() if k in jobs}
for k in labels: Image.open(P[k]).convert('RGB').save(f'{out}/detail_{k}.render.jpg', quality=90)
from PIL import ImageDraw
fx = Image.new('RGB', (1350, 750), 'white'); dr = ImageDraw.Draw(fx)
for i, k in enumerate(FACE):
    t = Image.open(P[f'fx{i}']).convert('RGB'); x, y = (i % 3) * 450, (i // 3) * 375; fx.paste(t, (x, y)); dr.rectangle([x, y, x + 8 + 7 * len(k), y + 18], fill='white'); dr.text((x + 4, y + 3), k, fill='black')
fx.save(f'{out}/detail_face_moves.render.jpg', quality=90); fx.save(f'{out}/face_moves.jpg', quality=88)
labels['face_moves'] = 'face controls: ' + ', '.join(k.split(' (')[0] for k in FACE)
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
