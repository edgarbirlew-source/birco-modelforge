"""GT40 G8 body: the G7 photo-fitted outline brought inside the spec (rule R1) and smoothed (finding F4).

  1. smooth: the fitted profile curves (29 / 23 stations) carry station-to-station noise from the fit, which shows as
     lumps in the top and high three-quarter views; each curve is low-passed along x (Gaussian, `sig` stations) and the
     offset lattice is low-passed and scaled down (`disp_sig`, `disp_k`)
  2. spec: specs win on size (R1). Length set to 164.5 (ends moved symmetrically), the width scale set so the widest
     body skin is 70.0, height set to 40.5 (roof scaled); wheelbase / tracks / tyres are already on spec in the fit
  3. roughness(b): third differences of the skin along both surface directions (inches), p95; the gate compares with
     the G6 body (the current best), which G8 must not exceed by more than 10 % (R3)

usage: python -m recon.g8.shape8 FIT7_JSON OUT_FIT_JSON [sig disp_sig disp_k]
"""
import sys, json, copy
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from ..gt40_body import build, body2, run4, owner as OW

CURVES_X = ('zb', 'hw', 'zsw', 'yfen', 'zfen', 'zd', 'tuck_c', 'tumble_c')
CURVES_C = ('zcab', 'wcab')
SPEC = dict(length=164.5, width=70.0, height=40.5)


def roughness(b, ns=360, nu=440):
    ST, _ = build.grid(b, ns, nu); P = b.eval(ST[:, 0], ST[:, 1]).reshape(ns + 1, nu, 3)
    d2s = P[2:] - 2 * P[1:-1] + P[:-2]; d2u = np.roll(P, -1, 1) - 2 * P + np.roll(P, 1, 1)
    n3s = np.linalg.norm(d2s[1:] - d2s[:-1], axis=-1); n3u = np.linalg.norm(np.roll(d2u, -1, 1) - d2u, axis=-1)
    return {'s_p95_in': round(float(np.percentile(n3s, 95)), 4), 'u_p95_in': round(float(np.percentile(n3u, 95)), 4)}


def g6_body():
    spec, _ = OW.merge(OW.load(None))
    b = body2.Body2(crease=run4.CREASE, wheel_specs=OW.template_wheel_specs_for(spec)); b.g3 = b.g4 = b.g6 = True
    return b


def dims(b, sh):
    x = np.linspace(sh['x_tail'] + 1, sh['x_nose'] - 1, 400)
    H = float(np.max(b.ztop(x, np.zeros_like(x))))
    xs = np.linspace(sh['x_tail'] + 2, sh['x_nose'] - 2, 161); hs = b.half_section(xs)      # (x, n, [y, z])
    keep = np.ones(hs.shape[:2], bool)
    for sp in getattr(b, 'wheels', None) or []:      # the wheel openings are cut out of the skin: no width there
        c = sp['center']; keep &= np.hypot(xs[:, None] - c[0], hs[..., 1] - c[2]) > sp['od'] / 2 + 1.6
    W = float(2 * np.max(np.where(keep, hs[..., 0], -1e9)))
    return {'length': sh['x_nose'] - sh['x_tail'], 'width': W, 'height': H}


def to_spec(fit, sig=1.5, disp_sig=1.0, disp_k=0.5, log=print):
    from ..g7 import run7 as R7
    f = copy.deepcopy(fit); sh = f['shape']; rep = {'smooth': {'sig_stations': sig, 'disp_sig': disp_sig, 'disp_k': disp_k}}
    for k in CURVES_X + CURVES_C:
        if k in sh and sig > 0: sh[k] = gaussian_filter1d(np.asarray(sh[k], float), sig, mode='nearest').tolist()
    if 'disp' in sh:
        D = np.asarray(sh['disp'], float); sh['disp'] = (disp_k * (gaussian_filter(D, disp_sig, mode='nearest') if disp_sig > 0 else D)).tolist()
    # length: ends moved symmetrically (wheelbase and wheel centres unchanged)
    L = sh['x_nose'] - sh['x_tail']; d = (SPEC['length'] - L) / 2; sh['x_nose'] += d; sh['x_tail'] -= d
    for _ in range(4):           # width scale, re-measured on the real skin (offset lattice included)
        b, _, _ = R7.g7_body(f); w = dims(b, sh)['width']; sh['ysc'] *= SPEC['width'] / w
        if abs(w - SPEC['width']) < 0.02: break
    b, _, _ = R7.g7_body(f); dm = dims(b, sh)
    for _ in range(4):           # height: the roof set to the spec height (R1, issue #68), both ways
        if abs(dm['height'] - SPEC['height']) < 0.05: break
        log(f"height {dm['height']:.2f} vs spec {SPEC['height']}: cabin roof scaled"); k = SPEC['height'] / dm['height']
        sh['zcab'] = (np.asarray(sh['zcab']) * k).tolist()
        b, _, _ = R7.g7_body(f); dm = dims(b, sh)
    # fairness (issue #70): the fender crown curvature cf is the one global that sharpens the whole section; it is
    # lowered (bisection) until the skin is no rougher than the current best x 1.1 (R3). It does not move the outline.
    lim = roughness(g6_body()); lim = {k: v * 1.10 for k, v in lim.items()}; r = roughness(b)
    if any(r[k] > lim[k] for k in r):
        lo, hi = 0.02, sh['cf']
        for _ in range(7):
            sh['cf'] = (lo + hi) / 2; b, _, _ = R7.g7_body(f); r = roughness(b)
            if all(r[k] <= lim[k] for k in r): lo = sh['cf']
            else: hi = sh['cf']
        sh['cf'] = lo; b, _, _ = R7.g7_body(f); rep['cf_fair'] = round(lo, 4); log(f'fender crown cf lowered to {lo:.3f} for fairness')
    rep['dims_in'] = {k: round(v, 2) for k, v in dims(b, sh).items()}; rep['roughness'] = roughness(b)
    f['g8'] = rep; return f, b, rep


def main():
    a = sys.argv[1:]; fit = json.load(open(a[0]))
    kw = dict(zip(('sig', 'disp_sig', 'disp_k'), map(float, a[2:5])))
    f, b, rep = to_spec(fit, **kw); rep['roughness_g6'] = roughness(g6_body())
    print(json.dumps(rep)); json.dump(f, open(a[1], 'w'))


if __name__ == '__main__':
    main()
