"""Fit the Boss 429 spec curves to the photo build (v4): the photo build decides the overhangs, the top line along the shoulder,
the roof/greenhouse line and the hood/deck height; the builder keeps its clean analytic surfaces.
usage: fitspec.py spec_in.json model.glb spec_out.json [--overhang]"""
import sys, json; sys.path.insert(0, '/home/claude/b4/v4')
from common import *
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.interpolate import PchipInterpolator as PC
sp = json.load(open(sys.argv[1])); M = sys.argv[2]; OUTP = sys.argv[3]
p = photo(); p.vertices[:, 1] -= 0.059
trimesh.smoothing.filter_taubin(p, lamb=0.5, nu=-0.53, iterations=20)
Pm = parts(M)
skin = trimesh.util.concatenate([m for n, m in Pm.items() if n.startswith('body_shell') or n == 'glass'])
_PTS = {}
def _pts(mesh):
    k = id(mesh)
    if k not in _PTS: _PTS[k] = trimesh.sample.sample_surface_even(mesh, 1500000)[0] if len(mesh.faces) > 0 else None
    return _PTS[k]
def top(mesh, xs, ys, w=0.04):
    """highest surface point in a 2.5 cm slice at each station, inside an x band of +-w around xs"""
    Q = _pts(mesh); out = np.full(len(ys), np.nan); order = np.argsort(Q[:, 1]); Qs = Q[order]
    for i, (x, y) in enumerate(zip(xs, ys)):
        a, b = np.searchsorted(Qs[:, 1], [y - 0.0125, y + 0.0125]); S_ = Qs[a:b]
        S_ = S_[np.abs(S_[:, 0] - x) < w]
        if len(S_) > 3: out[i] = np.percentile(S_[:, 2], 98)
    return out
def ext(mesh): return mesh.bounds[:, 1]
f = lambda k: PC(*np.array(sorted(sp[k])).T)
if '--overhang' in sys.argv:
    # photo build ends vs model ends (bumpers included), wheels fixed
    pf, pr = p.vertices[:, 1].max(), p.vertices[:, 1].min()
    allm = trimesh.util.concatenate(list(Pm.values())); mf, mr = allm.vertices[:, 1].max(), allm.vertices[:, 1].min()
    kr = [mr, -1.373, 1.370, mf]; kb = [pr, -1.373, 1.370, pf]
    ym = lambda y: float(np.interp(y, kr, kb, left=kb[0] + (y - kr[0]), right=kb[-1] + (y - kr[-1])))
    print(f'front end {mf:.3f} -> {pf:.3f}, rear end {mr:.3f} -> {pr:.3f}')
    for k in ('ZT', 'ZB', 'HW', 'HC'): sp[k] = [[ym(y), z] for y, z in sp[k]]
    for k in ('nose', 'tail', 'deck_y0'): sp[k] = ym(sp[k])
    sp['hood_y'] = [sp['hood_y'][0], ym(sp['hood_y'][1])]; sp['bumper_y'] = [ym(sp['bumper_y'][0]), ym(sp['bumper_y'][1])]
    json.dump(sp, open(OUTP, 'w')); sys.exit()
ys = np.arange(sp['tail'] + 0.03, sp['nose'] - 0.03, 0.025)
HW = f('HW'); HC = f('HC'); ZT = f('ZT')
INCH = 0.0254
# photo greenhouse: where the photo centre line stands >4 cm above its own hood/deck line (x=0.45 band, outside the scoop)
hc_now = HC(ys) * (1 + sp['hc_add'] / sp['roof_full'])
pc = top(p, 0 * ys, ys, 0.06); p45 = np.nanmean([top(p, s * 0.45 + 0 * ys, ys) for s in (-1, 1)], 0)
mc = top(skin, 0 * ys, ys, 0.06); m45 = np.nanmean([top(skin, s * 0.45 + 0 * ys, ys) for s in (-1, 1)], 0)
xs = 0.85 * HW(ys)
psh = np.nanmean([top(p, s * xs, ys) for s in (-1, 1)], 0); msh = np.nanmean([top(skin, s * xs, ys) for s in (-1, 1)], 0)
g_photo = (pc - np.where(np.isnan(psh), pc, psh) > 0.06) & (ys < 1.0) & (ys > sp['tail'] + 0.15)
g_model = hc_now > 0.004
def clean(d, sig):
    d = np.where(np.abs(d) > 0.07, np.nan, d); ok_ = ~np.isnan(d)
    d = np.interp(np.arange(len(d)), np.nonzero(ok_)[0], d[ok_]); d = median_filter(d, 9, mode='nearest')
    return gaussian_filter1d(d, sig / 0.025, mode='nearest')
# top of the lower body: the 0.45 band where it is open (hood, deck), the shoulder under the greenhouse
inside = g_photo | g_model
dzt = np.where(inside, psh - msh, p45 - m45)
dzt_s = clean(dzt, 0.12)
g_photo &= ys < 0.75
droof = np.where(g_photo, pc - mc, 0.0)
dhc_s = clean(droof - dzt, 0.05) * g_photo
INCH = 0.0254
print(f'top line : median {np.nanmedian(np.abs(dzt))/INCH:.2f} in')
print(f'roof line: median {np.nanmedian(np.abs(droof[g_photo]))/INCH:.2f} in, worst {np.nanmax(np.abs(droof[g_photo]))/INCH:.2f} in')
print('photo greenhouse y', ys[g_photo].min().round(3), ys[g_photo].max().round(3), ' model', ys[g_model].min().round(3), ys[g_model].max().round(3))
for y, a_, b_ in zip(ys[::8], dzt[::8], droof[::8]): print(f'  y {y:+.2f}  top {a_/INCH:+5.2f}  roof {b_/INCH:+5.2f} in')
GAIN = float(__import__('os').environ.get('GAIN', '0.9'))
K = np.unique(np.r_[np.arange(sp['tail'], sp['nose'], 0.10), sp['nose']])
sp['ZT'] = [[float(y), float(ZT(y) + GAIN * np.interp(y, ys, dzt_s))] for y in K]
f_ = 1 + sp['hc_add'] / sp['roof_full']
hk = np.unique(np.round(np.r_[np.arange(-2.6, 1.2, 0.04)], 4))
hn = [max(0.0, float(HC(y) + GAIN * np.interp(y, ys, dhc_s, left=0, right=0) / f_)) for y in hk]
gp = np.interp(hk, ys, g_photo.astype(float), left=0, right=0) > 0.5
hn = [h if (g or HC(y) > 1e-4) else 0.0 for h, g, y in zip(hn, gp, hk)]
# ahead of the photo windshield foot the greenhouse is closed
fwd = (ys > 0.2) & (pc - p45 < 0.045); yfoot = ys[fwd].min() if fwd.any() else ys[g_photo].max(); print('photo windshield foot y', round(float(yfoot), 3))
hn = [0.0 if y > yfoot else h for h, y in zip(hn, hk)]
sp['HC'] = [[float(y), float(h)] for y, h in zip(hk, hn)]
json.dump(sp, open(OUTP, 'w'))
