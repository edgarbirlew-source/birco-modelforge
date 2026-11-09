"""Compare BIRCO kit truck, GPU candidates and TripoSR at the owner's solved cameras (same scale, same cameras)."""
import sys, os, json, math, subprocess, tempfile
import numpy as np, trimesh
from PIL import Image, ImageOps, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/birco-modelforge/engine/kit'); import photo_fit as pf
from scipy.ndimage import distance_transform_edt
R = '/home/claude/birco-modelforge'; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
G = R + '/host/public/generator/m/'
OFF_BIRCO = np.array([0, -0.41, 2.1895])
CANDS = [
 ('birco', 'BIRCO kit truck (own body, Nov 2024 recipe)', '/tmp/claude-0/sp/own_nov.glb', OFF_BIRCO),
 ('gpu_hy', 'GPU: Hunyuan3D-2mv, photos A+B', G + 'f350_AB_gpu_r.glb', np.zeros(3)),
 ('gpu_t2', 'GPU: TRELLIS.2, photo A', G + 'f350_T2_photoA.glb', np.zeros(3)),
 ('triposr', 'Tripo (open TripoSR), photo A', G + 'f350_A_single_aligned.glb', np.zeros(3)),
]
fitA = json.load(open(R + '/evidence/kit_hd_01/fit_nov2024.json')); camA = fitA['photos'][0]['camera']
fitB = json.load(open(R + '/evidence/kit_hd_01/fit_may2026.json')); camB = fitB['photos'][0]['camera']
PA = '/home/claude/owner_photos/20241127_081836.png'; PB = '/home/claude/owner_photos/20260501_065024.jpg'
L = json.load(open(R + '/evidence/whole_truck_g3/f350_object_g3.json'))['points']
lnames = list(L); LP = np.array([L[k]['xyz_m'] for k in lnames])

def fit_mesh(path, off):
    m = trimesh.load(path, force='scene').to_geometry()
    return np.asarray(m.vertices) + off, np.asarray(m.faces)

# region boxes in the fit frame (x across, y up, z rear) for per-region landmark error
def region(name):
    n = name.lower()
    for key, reg in (('shell', 'camper shell'), ('mirror', 'mirrors'), ('headlamp', 'headlights'), ('grille', 'grille'),
                     ('hood', 'hood'), ('windshield', 'A-pillars/windshield'), ('pillar', 'A-pillars/windshield'), ('roof', 'cab roof'),
                     ('flare', 'dually fenders'), ('fender', 'fenders'), ('wheel', 'wheels'), ('tyre', 'wheels'), ('tire', 'wheels'), ('hub', 'wheels'),
                     ('bed', 'bed'), ('tail', 'bed'), ('door', 'cab'), ('window', 'cab'), ('bumper', 'bumper'), ('step', 'running boards')):
        if key in n: return reg
    return 'other'

res = {}
for cid, label, path, off in CANDS:
    V, F = fit_mesh(path, off)
    r = {'label': label, 'file': path.replace(R + '/', ''), 'file_mb': round(os.path.getsize(path) / 1e6, 2), 'triangles': int(len(F))}
    ext = V.max(0) - V.min(0); r['bbox_m'] = [round(float(x), 3) for x in ext]
    # photo A outline
    img = ImageOps.exif_transpose(Image.open(PA)); size = img.size
    sil, _ = pf.silhouette(V, F, camA, size); pm = np.asarray(img.convert('RGBA'))[:, :, 3] > 128
    inter = (pm & sil).sum(); uni = (pm | sil).sum()
    me = pf.edge(sil); pe = pf.edge(pm); dd = distance_transform_edt(~me)[pe]
    ys, xs = np.nonzero(pe); third = np.digitize(xs, [size[0] / 3, 2 * size[0] / 3])
    r['photoA'] = {'outline_iou': round(float(inter / uni), 4), 'outline_within_2pct': round(float((dd <= 0.02 * size[1]).mean()), 4),
                   'outline_mean_pct_of_height': round(float(100 * dd.mean() / size[1]), 2),
                   'outline_mean_px_by_third_rear_mid_front': [round(float(dd[third == i].mean()), 1) for i in range(3)]}
    ov = np.asarray(img.convert('RGB')).copy(); ov[pf.edge(pm, 5)] = [255, 60, 200]; ov[pf.edge(sil, 5)] = [0, 230, 255]
    Image.fromarray(ov).save(f'{OUT}/outline_A_{cid}.jpg', quality=85)
    # landmarks
    mesh = trimesh.Trimesh(V, F, process=False)
    _, d, _ = trimesh.proximity.closest_point(mesh, LP)
    regs = {}
    for k, x in zip(lnames, d): regs.setdefault(region(k), []).append(x)
    r['landmarks'] = {'n': len(lnames), 'median_cm': round(float(np.median(d) * 100), 1), 'p90_cm': round(float(np.percentile(d, 90) * 100), 1),
                      'within_5cm': round(float((d <= 0.05).mean()), 3),
                      'by_region_median_cm': {k: [round(float(np.median(v) * 100), 1), len(v)] for k, v in sorted(regs.items())}}
    res[cid] = r
    print(cid, r['triangles'], r['photoA'], {k: r['landmarks'][k] for k in ('median_cm', 'p90_cm', 'within_5cm')}, flush=True)
json.dump(res, open(f'{OUT}/metrics.json', 'w'), indent=1)
