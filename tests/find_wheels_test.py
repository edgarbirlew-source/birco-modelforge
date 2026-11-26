# find_wheels (engine/ai3d/vehicle/find_wheels.py): the automatic wheel finder for the "Finish for game" step.
# Ground truth = the separate wheel nodes in finished game cars; the finder only sees all parts as one point cloud,
# like a raw one-piece image-to-3D model. Measured 2026-11-26 on the 7 game vehicles (5 dequantized locally):
# axle positions within 1-7 cm on 6 of 7, monster truck refused (flattened tyres); radius within 0-20 %, so the app
# must show the found wheels on a side view for the owner to confirm or nudge before the finish runs.
import os, sys
import numpy as np, trimesh
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'engine', 'ai3d', 'vehicle'))
import find_wheels as F

fails = 0
def ok(cond, msg):
    global fails
    print(('ok ' if cond else 'FAIL ') + msg); fails += 0 if cond else 1

for name in ('ccc_supercar', 'ccc_hotrod'):  # stored without mesh quantization, so trimesh reads them directly
    p = os.path.join(R, 'host', 'public', 'models', 'data', name + '.glb')
    s = trimesh.load(p, force='scene'); truth = {}
    for k in s.graph.nodes_geometry:
        if 'wheel' not in k: continue
        T, g = s.graph[k]; v = trimesh.transform_points(s.geometry[g].vertices, T); v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]
        truth.setdefault('pos' if v[:, 1].mean() > 0 else 'neg', []).append(v)
    t = {k: np.vstack(v) for k, v in truth.items()}
    ty = {k: (v[:, 1].min() + v[:, 1].max()) / 2 for k, v in t.items()}
    tr = {k: (v[:, 2].max() - v[:, 2].min()) / 2 for k, v in t.items()}
    o = F.find(p)
    ok(o['ok'], f'{name}: four wheels found')
    if not o['ok']: continue
    L = o['length']
    ok(abs(o['y_front'] - ty['neg']) < 0.01 * L and abs(o['y_rear'] - ty['pos']) < 0.01 * L,
       f"{name}: axles at {o['y_front']:+.3f} / {o['y_rear']:+.3f} m, true {ty['neg']:+.3f} / {ty['pos']:+.3f} (within 1 % of length)")
    ok(abs(o['r_front'] - tr['neg']) < 0.2 * tr['neg'] and abs(o['r_rear'] - tr['pos']) < 0.2 * tr['pos'],
       f"{name}: wheel radius {o['r_front']:.3f} / {o['r_rear']:.3f} m, true {tr['neg']:.3f} / {tr['pos']:.3f} (within 20 %)")

# a model on its side is refused with a reason instead of a wrong answer
box = trimesh.creation.box((1.0, 1.0, 1.0)); tmp = os.path.join(R, 'tests', '_fw_box.glb'); box.export(tmp)
o = F.find(tmp); os.remove(tmp)
ok(not o['ok'] or o['notes'], 'a box with no wheels is not reported as a clean find')
print('find_wheels:', 'all checks passed' if not fails else f'{fails} failed')
sys.exit(1 if fails else 0)
