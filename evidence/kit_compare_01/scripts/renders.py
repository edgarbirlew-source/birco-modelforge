import sys, os, json, math, subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/claude/birco-modelforge/engine/kit'); import photo_fit as pf
from PIL import Image, ImageOps
R = '/home/claude/birco-modelforge'; G = R + '/host/public/generator/m/'; OUT = sys.argv[1]; os.makedirs(OUT + '/r', exist_ok=True)
OFF = {'birco': [0, -0.41, 2.1895], 'gpu_hy': [0, 0, 0], 'gpu_t2': [0, 0, 0], 'triposr': [0, 0, 0]}
PATH = {'birco': '/tmp/claude-0/sp/own_nov.glb', 'gpu_hy': G + 'f350_AB_gpu_r.glb', 'gpu_t2': G + 'f350_T2_photoA.glb', 'triposr': G + 'f350_A_single_aligned.glb'}
camA = json.load(open(R + '/evidence/kit_hd_01/fit_nov2024.json'))['photos'][0]['camera']
camB = json.load(open(R + '/evidence/kit_hd_01/fit_may2026.json'))['photos'][0]['camera']
SIZE = {'A': (2916, 1590), 'B': (4000, 3000)}; SC = 0.4

def photo_view(cam, off, size):
    Rm = pf.rodrigues(cam['r']); t = np.asarray(cam['t'], float); C = -Rm.T @ t
    fwd = Rm.T @ np.array([0, 0, 1.0]); up = Rm.T @ np.array([0, -1.0, 0]); eye = C - np.asarray(off)
    return {'eye': eye.tolist(), 'target': (eye + fwd * 5).tolist(), 'up': up.tolist(), 'fov': math.degrees(2 * math.atan(size[1] / 2 / cam['f_px']))}

def studio(off):  # same framing for every model, fit-frame truck centred at z ~2.2
    c = np.array([0, 0.55, 2.2]) - np.asarray(off)
    def v(e): return {'eye': (c + np.array(e)).tolist(), 'target': c.tolist(), 'fov': 30}
    return {'front34': v([-6.5, 2.2, -8.5]), 'side': v([-13.5, 0.6, 0]), 'rear34': v([6.5, 2.4, 9.0]), 'front': v([0, 0.8, -12])}

def job(cid, mode, which):
    d = f'{OUT}/r/{cid}_{mode}_{which}'; os.makedirs(d, exist_ok=True)
    if which in ('A', 'B'):
        cam = camA if which == 'A' else camB; W, H = [int(x * SC) for x in SIZE[which]]
        views = [dict(name='v', **photo_view(cam, OFF[cid], SIZE[which]))]; size = [W, H]; transparent = True
    else:
        views = [dict(name=k, **v) for k, v in studio(OFF[cid]).items()]; size = [1000, 620]; transparent = False
    j = {'glb': PATH[cid], 'out_dir': d, 'size': size, 'transparent': transparent, 'ground': which == 'S', 'clay': mode == 'grey', 'views': views, 'bg': '#e9ebee'}
    jp = d + '/job.json'; json.dump(j, open(jp, 'w'))
    p = subprocess.run(['node', R + '/engine/kit/render.cjs', jp], capture_output=True, text=True)
    return cid, mode, which, p.returncode, p.stderr[-300:]

jobs = [(c, m, w) for c in PATH for m in ('grey', 'tex') for w in ('A', 'B', 'S')]
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(lambda a: job(*a), jobs): print(r, flush=True)
