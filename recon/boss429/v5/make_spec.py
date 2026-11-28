# Boss 429 v5 spec from v4's (recon/boss429/v4/spec_boss429_v4.json):
#  1. ripples: v4's fitted curves carry the photo build's noise (ZT 93 keys, HC 149 keys, every 2.5-5 cm; PCHIP through them
#     bends the skin at every key). Each curve is refitted as a curvature-penalised smoothing spline and resampled.
#  2. windshield: v4 moved its foot to y 0.80 from the photo build; the side photos put the glass foot at y 0.58-0.60 and the
#     header at 0.08-0.11 (recon/boss429/v5/README.md), so the screen is rebuilt on those points.
#  3. the cowl bump in ZT (0.8-1.0, the photo build's windshield base read as body) is bridged out.
#  4. plan: the photo build's body is near full width to the nose and the tail (half width 0.87-0.89 m at y +1.8 / -2.2);
#     v4 pinched both ends by 4-10 cm a side. HW follows the photo build now, smoothed.
#  5. drop/hc_add are folded into the curves, so the file is the final shape.
# usage: python3 make_spec.py v4spec.json out.json
import sys, json, numpy as np
from scipy.interpolate import make_smoothing_spline, PchipInterpolator
S = json.load(open(sys.argv[1]))
d_, ha = S.get('drop', 0.0), S.get('hc_add', 0.0)
srt = lambda a: (lambda a: a[np.argsort(a[:, 0])])(np.asarray(a, float))
ZT = srt(S['ZT']); ZT[:, 1] -= d_
HC = srt(S['HC']); HC[:, 1] *= 1 + ha / S['roof_full']; RF = S['roof_full'] + ha
HW = srt(S['HW'])

def smooth(a, lam, step=0.05, keep=None):
    y, z = a[:, 0], a[:, 1]
    yy = np.arange(y.min(), y.max(), 0.01); zz = PchipInterpolator(y, z)(yy)
    w = np.ones_like(yy)
    if keep is not None: w[keep(yy)] = 1e-4
    sp = make_smoothing_spline(yy, zz, w=w, lam=lam)
    ys = np.unique(np.r_[np.arange(y.min(), y.max(), step), y.max()])
    return np.c_[ys, sp(ys)]

# 1+3: top line. Bridge 0.45-1.15 (cowl bump) with the hood and door either side, then smooth
ZTs = smooth(ZT, lam=2e-3, keep=lambda yy: (yy > 0.45) & (yy < 1.15))
# 2: windshield (final HC, metres above the belt) on the side-photo points; roof and fastback from v4, smoothed
ws = np.array([(0.66, 0.0), (0.64, 0.003), (0.62, 0.012), (0.58, 0.036), (0.50, 0.086), (0.40, 0.150), (0.30, 0.214),
               (0.22, 0.264), (0.15, 0.306), (0.10, 0.336), (0.06, 0.358), (0.02, 0.376), (-0.03, 0.389), (-0.08, 0.396)])
back = HC[(HC[:, 0] < -0.12) & (HC[:, 0] > -2.30)]
bs = smooth(back, lam=1e-3, step=0.04)
bs = bs[bs[:, 0] < -0.12]
yb0 = bs[bs[:, 1] > 0.0015][:, 0].min() - 0.06
bs = bs[bs[:, 0] >= yb0]; bs[:, 1] = np.maximum(bs[:, 1], 0)
tail = bs[:, 0] < yb0 + 0.30                       # ease the fastback into the deck (no crease at the tail end)
t = (bs[tail, 0] - yb0) / 0.30; bs[tail, 1] *= t * t * (3 - 2 * t)      # C1 at both ends (t^1.5 left a kink at -1.8)
HCn = np.r_[[(1.2, 0.0)], ws[::-1][::-1], bs[::-1], [(yb0 - 0.02, 0.0), (-2.6, 0.0)]]
HCn = srt(HCn)
# one smooth curve over the header: the side-photo windshield and v4's roof meet at y -0.1 (a curvature step left a line)
pos = HCn[(HCn[:, 0] > -0.9) & (HCn[:, 0] < 0.55)]
sp = make_smoothing_spline(pos[:, 0], pos[:, 1], lam=2e-5)
ys_ = np.arange(-0.86, 0.54, 0.02)
HCn = srt(np.r_[HCn[(HCn[:, 0] <= -0.9) | (HCn[:, 0] >= 0.55)], np.c_[ys_, sp(ys_)]])
# 4: plan half width from the photo build, smoothed (full width to the ends; the end turn-overs round the corners)
hw = np.array([(-2.376, 0.852), (-2.30, 0.862), (-2.20, 0.870), (-2.0, 0.878), (-1.8, 0.884), (-1.6, 0.890), (-1.3, 0.895),
               (-1.0, 0.895), (-0.5, 0.893), (0.0, 0.893), (0.5, 0.894), (1.0, 0.893), (1.3, 0.891), (1.6, 0.887), (1.8, 0.879),
               (2.0, 0.866), (2.10, 0.856), (2.2236, 0.840)])
HWs = smooth(hw, lam=5e-3)
ZB = srt(S['ZB']); ZBs = smooth(ZB, lam=2e-3, step=0.05)          # the underside line (10 keys, kinked at the tail valance)
S.update(ZT=ZTs.tolist(), HC=HCn.tolist(), HW=HWs.tolist(), ZB=ZBs.tolist(), roof_full=RF, drop=0.0, hc_add=0.0)
# v5 shape and part settings (README: what each one fixes)
S.update(NT=10.0, wtop=0.055, gh_inset=0.13,          # rounder upper body: the photo build's fender and door tops roll in 3-6 cm
         crease_lock=True,                             # the crease is one ring line: no saw-tooth in the reflections
         qtr_end=-0.97, qtr_point=[-0.74, -0.97],      # quarter window lower edge rises to a point at y -0.97 (side photos)
         bl_bottom_h=0.09,                             # backlight stops well above the deck (rear photo): body-colour tail of the roof
         scoop_style='flow',                           # low flat scoop that fades into the hood, lip over a dark mouth
         scoop_y1=1.57,                                # scoop lip 19 cm ahead of the front axle (side photo 1: 1.56), not 36 cm
         grille_v5=[1.18, 0.215, 0.648, [0.48, 0.70]], # taller, wider grille opening; inner lamps inside it, outer in the fender tips
         tail_v5=dict(xs=[0.47, 0.555, 0.64], z=0.74, w=0.066, h=0.175, panel=[1.42, 0.225]),   # tall narrow lenses (rear photo)
         bumper_z=[0.49, 0.585],                       # rear bumper tucked right under the lamp panel (rear photo)
         ducktail_h=0.035,                             # the SportsRoof's raised deck-lid lip
         crease_fade_len=0.40)                         # the crease fades out over 40 cm at the nose and tail (12 cm made a lump)
for k in ('hood_front_z', 'deck_rear_z', 'lean_z', 'crease_z', 'handle_z'):
    if S.get(k): S[k] -= d_
S['hood_y'] = [0.71, S['hood_y'][1]]
S['title'] = 'Boss 429 Mustang'
json.dump(S, open(sys.argv[2], 'w'), indent=0)
print('Y_WS0', min(y for y, h in S['HC'] if h == 0 and y > 0), 'Y_BL0', max(y for y, h in S['HC'] if h == 0 and y < 0), 'keys', len(S['ZT']), len(S['HC']), len(S['HW']))
