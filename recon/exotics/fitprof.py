# Fit a car's profile curves (ZT, ZB, HW, FB, HC) to a reference mesh (an app words/photo build of the real car), the Boss 429
# v4-v5 way: the reference mesh is only a SHAPE authority; it is scaled per axis to the car's published length, width and
# height (rule R1: spec wins on size), sliced every 2 cm along the car, and the traced lines are smoothed with smoothing
# splines (noisy keys made ripples on the Boss 429 v4) before they become the builder's keys.
# usage: python3 fitprof.py REF.glb --car=c8 OUT.json [--flip] [--keepup] [--plot=sheet.png]
# Writes a spec override for exotic_g1.py --spec=OUT.json (the car's own lamps, openings and wheels are kept).
import sys, os, json, math
import numpy as np
import trimesh
from scipy.interpolate import make_smoothing_spline
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cars as CARS

A = sys.argv[1:]
REF = A[0]; OUT = [a for a in A if a.endswith('.json')][0]
CAR = [a[6:] for a in A if a.startswith('--car=')][0]
PLOT = ([a[7:] for a in A if a.startswith('--plot=')] or [None])[0]
S = CARS.get(CAR)
PUB = CARS.PUBLISHED[CAR]          # length, width, height (m)


def load(path):
    sc = trimesh.load(path, force='scene')
    m = sc.dump(concatenate=True) if hasattr(sc, 'dump') else sc
    return m


def frame(m, flip):
    """reference mesh -> builder frame (x right, y nose, z up), scaled per axis to the published size, nose at +L/2"""
    P, _ = trimesh.sample.sample_surface(m, 1_500_000, seed=1)
    ext = P.max(0) - P.min(0)
    order = np.argsort(ext)                    # smallest = height, middle = width, largest = length (true for a car)
    up, wd, ln = order[0], order[1], order[2]
    Q = np.c_[P[:, wd], P[:, ln], P[:, up]]
    if np.median(Q[:, 2]) < (Q[:, 2].min() + Q[:, 2].max()) / 2 - 0.4 * (Q[:, 2].max() - Q[:, 2].min()):
        pass
    # the up axis may be upside down: the wheels/floor side is the side with the widest low footprint; a car's roof is narrow
    z = Q[:, 2]; lo = z < np.percentile(z, 12); hi = z > np.percentile(z, 88)
    if '--keepup' not in A and np.ptp(Q[hi, 0]) > np.ptp(Q[lo, 0]) * 1.15: Q[:, 2] = -Q[:, 2]   # --keepup: a big rear wing makes the top wide
    Q -= (Q.max(0) + Q.min(0)) / 2
    if flip: Q[:, 1] = -Q[:, 1]; Q[:, 0] = -Q[:, 0]
    L, W, H = PUB
    ext = Q.max(0) - Q.min(0)
    wq = np.percentile(np.abs(Q[:, 0]), 99.7) * 2        # ignore the mirrors' few points for the width
    Q[:, 0] *= W / wq; Q[:, 1] *= L / ext[1]
    Q[:, 2] = (Q[:, 2] - Q[:, 2].min()) * H / ext[2]
    return Q


def smooth(y, v, lam):
    o = np.argsort(y); y, v = y[o], v[o]
    ok = np.isfinite(v); y, v = y[ok], v[ok]
    _, u = np.unique(y, return_index=True); y, v = y[u], v[u]
    return make_smoothing_spline(y, v, lam=lam)


def trace(Q, step=0.02):
    L = PUB[0]
    ys = np.arange(-L / 2 + 0.01, L / 2 - 0.01, step)
    T, B, Wd, Sh = [], [], [], []
    by = np.round((Q[:, 1] + L / 2) / step).astype(int)
    idx = {}
    for i, k in enumerate(by): idx.setdefault(k, []).append(i)
    for y in ys:
        k = int(round((y + L / 2) / step)); ii = np.array(idx.get(k, []), int)
        if len(ii) < 40: T.append(np.nan); B.append(np.nan); Wd.append(np.nan); Sh.append(np.nan); continue
        p = Q[ii]
        c = p[np.abs(p[:, 0]) < 0.12]
        T.append(c[:, 2].max() if len(c) else np.nan)
        cb = p[np.abs(p[:, 0]) < 0.45]
        B.append(np.percentile(cb[:, 2], 2) if len(cb) else np.nan)
        w = np.percentile(np.abs(p[:, 0]), 99); Wd.append(w)
        band = p[np.abs(p[:, 0]) > w - 0.14]
        Sh.append(band[:, 2].max() if len(band) else np.nan)
    return ys, np.array(T), np.array(B), np.array(Wd), np.array(Sh)


def fit(Q):
    ys, T, B, Wd, Sh = trace(Q)
    # greenhouse: where the centre top stands well above the shoulder band; widen to the feet where it meets the body
    gap = T - Sh
    core = np.where(gap > 0.10)[0]
    i0, i1 = core.min(), core.max()          # i0 rear (lower y), i1 front
    while i0 > 0 and gap[i0 - 1] > 0.02: i0 -= 1
    while i1 < len(ys) - 1 and gap[i1 + 1] > 0.02: i1 += 1
    y_bl, y_ws = ys[i0], ys[i1]
    inside = (ys >= y_bl) & (ys <= y_ws)
    # body centre top: outside the greenhouse the traced top, inside it a smooth bridge between the two feet (belt follows the shoulder)
    ZT = T.copy()
    sh_in = Sh[inside]; k = (ys[inside] - y_bl) / max(y_ws - y_bl, 1e-6)
    bridge = T[i0] + (T[i1] - T[i0]) * k
    ZT[inside] = np.maximum(bridge, np.nan_to_num(sh_in, nan=0) - 0.01)
    FB = np.clip(Sh - T, 0, 0.16); FB[inside] = 0.0
    out = {}
    fZT = smooth(ys, ZT, 2e-4); fZB = smooth(ys, B, 5e-4); fHW = smooth(ys, Wd, 2e-4); fFB = smooth(ys, FB, 5e-4)
    HC = np.where(inside, T - fZT(ys), 0.0)
    fHC = smooth(ys[inside], HC[inside], 2e-4)
    L = PUB[0]
    ky = np.r_[np.linspace(L / 2 + 0.02, L / 2 - 0.30, 5), np.linspace(L / 2 - 0.40, -L / 2 + 0.40, 16), np.linspace(-L / 2 + 0.30, -L / 2 - 0.02, 5)]
    out['ZT'] = [(round(float(y), 3), round(float(fZT(np.clip(y, ys[0], ys[-1]))), 4)) for y in ky]
    out['ZB'] = [(round(float(y), 3), round(float(max(0.09, fZB(np.clip(y, ys[0], ys[-1])))), 4)) for y in ky]
    out['HW'] = [(round(float(y), 3), round(float(fHW(np.clip(y, ys[0], ys[-1]))), 4)) for y in ky]
    out['FB'] = [(round(float(y), 3), round(float(max(0.0, fFB(np.clip(y, ys[0], ys[-1])))), 4)) for y in ky]
    hy = np.linspace(y_ws, y_bl, 18)
    hc = [(round(float(y_ws + 0.40), 3), 0.0), (round(float(y_ws), 3), 0.0)]
    for y in hy[1:-1]: hc.append((round(float(y), 3), round(float(max(0.0, fHC(y))), 4)))
    hc += [(round(float(y_bl), 3), 0.0), (round(float(-L / 2 - 0.1), 3), 0.0)]
    out['HC'] = hc
    out['roof_full'] = round(float(max(h for _, h in hc)), 4)
    out['_trace'] = dict(y_ws=float(y_ws), y_bl=float(y_bl), roof=float(np.nanmax(T)))
    return out, (ys, T, B, Wd, Sh, fZT, fHC, inside)


if __name__ == '__main__':
    Q = frame(load(REF), '--flip' in A)
    o, tr = fit(Q)
    json.dump(o, open(OUT, 'w'), indent=0)
    print(json.dumps(o['_trace']))
    if PLOT:
        from PIL import Image, ImageDraw
        ys, T, B, Wd, Sh, fZT, fHC, inside = tr
        px = 160; Wi = int(PUB[0] * px) + 40; Hi = int(1.5 * px) + 40
        im = Image.new('RGB', (Wi, Hi * 2), 'white'); d = ImageDraw.Draw(im)
        X = lambda y: 20 + (PUB[0] / 2 - y) * px; Z = lambda z: Hi - 20 - z * px
        sel = np.abs(Q[:, 0]) < 0.12
        for p in Q[sel][::40]: d.point((X(p[1]), Z(p[2])), fill=(180, 180, 180))
        for arr, col in ((T, (200, 0, 0)), (B, (0, 0, 200)), (Sh, (0, 140, 0))):
            pts = [(X(y), Z(v)) for y, v in zip(ys, arr) if np.isfinite(v)]; d.line(pts, fill=col, width=2)
        d.line([(X(y), Z(fZT(y))) for y in ys], fill=(0, 0, 0), width=1)
        for p in Q[::200]: d.point((X(p[1]), Hi + Hi / 2 - p[0] * px), fill=(180, 180, 180))
        d.line([(X(y), Hi + Hi / 2 - w * px) for y, w in zip(ys, Wd) if np.isfinite(w)], fill=(200, 0, 0), width=2)
        im.save(PLOT)
