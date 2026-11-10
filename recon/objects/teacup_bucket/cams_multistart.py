"""Camera-only multi-start: with the profile frozen, re-solve one photo's camera from a grid of elevations and focal
lengths and keep it if it beats the current one. Used for the holdout (whose camera is always solved, never its
shape) and for fit photos whose camera fell into a local minimum. Usage: python cams_multistart.py <photo> ; then
python cams_multistart.py --merge  (writes the better cameras + scores into work/fit/fit.json)."""
import sys, os, json, glob, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fit as bf


def solve(n):
    rep = json.load(open(f'{HERE}/work/fit/fit.json')); r = np.array(rep['profile_frac']); V, F = bf.body_mesh(r)
    ph = bf.P(n); base = rep['cams'][n]; best = (base, bf.err(ph, base, V, F))
    for el in (8, 16, 24, 32):
        for f in (450, 650, 900):
            c = bf.init_cam(ph, n); c['el'] = el; c['f'] = f; c['d'] = base['d'] * f / base['f']
            c, e = bf.fit_cam(ph, c, V, F, iters=600)
            if e < best[1]: best = (c, e)
    c, e = bf.fit_cam(ph, best[0], V, F, iters=1500)
    json.dump(dict(cam=c, err=e), open(f'{HERE}/work/fit/ms_{n}.json', 'w'), default=float); print(n, 'err', round(e, 3))


def merge():
    rep = json.load(open(f'{HERE}/work/fit/fit.json')); r = np.array(rep['profile_frac']); V, F = bf.body_mesh(r)
    for p in glob.glob(f'{HERE}/work/fit/ms_*.json'):
        n = os.path.basename(p)[3:-5]; ph = bf.P(n); m = json.load(open(p))
        if m['err'] < bf.err(ph, rep['cams'][n], V, F):
            rep['cams'][n] = m['cam']; d, sil = bf.err(ph, m['cam'], V, F, details=True)
            d['role'] = rep['per_photo'][n]['role']; rep['per_photo'][n] = d; cv2.imwrite(f'{HERE}/work/fit/{n}_sil.png', sil * 255)
            print('updated', n, d)
        os.remove(p)
    json.dump(rep, open(f'{HERE}/work/fit/fit.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    merge() if sys.argv[1] == '--merge' else solve(sys.argv[1])
