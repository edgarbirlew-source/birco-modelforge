"""side-profile top line: photo build vs model, every 2.5 cm; greenhouse stations move the roof/screen/fastback (HC), the rest
move the hood/deck/top line (ZT). usage: fittop.py spec_in model.glb spec_out"""
import sys, json, os; sys.path.insert(0, '/home/claude/b4/v4')
from common import *
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.interpolate import PchipInterpolator as PC
sp = json.load(open(sys.argv[1])); p = photo(); p.vertices[:, 1] -= 0.059
M = parts(sys.argv[2]); allm = trimesh.util.concatenate([m for n, m in M.items() if not n.startswith('mirror')])
def topline(mesh, ys, xmax=0.70, xmin=0.0):
    Q = trimesh.sample.sample_surface_even(mesh, 1500000)[0]; Q = Q[(np.abs(Q[:, 0]) < xmax) & (np.abs(Q[:, 0]) >= xmin)]; o = np.argsort(Q[:, 1]); Q = Q[o]
    out = np.full(len(ys), np.nan)
    for i, y in enumerate(ys):
        a, b = np.searchsorted(Q[:, 1], [y - 0.0125, y + 0.0125])
        if b - a > 3: out[i] = np.percentile(Q[a:b, 2], 99.5)
    return out
ys = np.arange(sp['tail'] + 0.02, sp['nose'] - 0.02, 0.025)
tp = topline(p, ys); tm = topline(allm, ys); d = tp - tm
do = topline(p, ys, 0.70, 0.36) - topline(allm, ys, 0.70, 0.36)
ok2 = ~np.isnan(do) & (np.abs(do) < 0.10); do = np.interp(ys, ys[ok2], do[ok2]); do = gaussian_filter1d(median_filter(do, 9, mode='nearest'), float(os.environ.get('SIGZ', '0.15')) / 0.025, mode='nearest')
INCH = 0.0254
ok = ~np.isnan(d) & (np.abs(d) < 0.15); d = np.interp(ys, ys[ok], d[ok]); d = median_filter(d, 7, mode='nearest')
SIGMA = float(os.environ.get('SIG', '0.04')); ds = gaussian_filter1d(d, SIGMA / 0.025, mode='nearest')
print(f'top line vs photo: median {np.median(np.abs(d))/INCH:.2f} in, worst {np.max(np.abs(d))/INCH:.2f} in')
for y, a in zip(ys[::10], d[::10]): print(f'  y {y:+.2f} {a/INCH:+5.2f} in')
HC = PC(*np.array(sorted(sp['HC'])).T); ZT = PC(*np.array(sorted(sp['ZT'])).T); f_ = 1 + sp['hc_add'] / sp['roof_full']
gh = np.array([HC(y) > 0.004 for y in ys])
# extend the greenhouse forward if the photo's screen foot is ahead of the model's
yfoot = float(os.environ.get('YFOOT', '0'))
if yfoot: gh |= (ys > 0) & (ys < yfoot)
G_ = float(os.environ.get('GAIN', '1.0'))
hk = np.unique(np.round(np.r_[np.arange(sp['tail'] - 0.1, 1.2, 0.025)], 4))
dgh = np.interp(hk, ys, np.where(gh, ds, np.nan)); ghk = np.interp(hk, ys, gh.astype(float)) > 0.5
hn = [max(0.0, float(HC(y) + G_ * dd / f_)) if g else 0.0 for y, dd, g in zip(hk, np.nan_to_num(dgh), ghk)]
sp['HC'] = [[float(y), h] for y, h in zip(hk, hn)]
# ZT: hood / deck / ends (outside the greenhouse); blend the correction to 0 across 10 cm at the greenhouse edges
w = gaussian_filter1d((~gh).astype(float), 4)
zk = np.unique(np.r_[np.arange(sp['tail'], sp['nose'], 0.05), sp['nose']])
sp['ZT'] = [[float(y), float(ZT(y) + G_ * np.interp(y, ys, do * w))] for y in zk]
json.dump(sp, open(sys.argv[3], 'w'))
