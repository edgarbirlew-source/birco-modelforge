"""G8 gate tests (issues #66, #67, #68, #70): each gate must pass a clean case and fail the defect it guards.

usage: python tests/gt40_g8_test.py [START_FIT_JSON]
"""
import os, sys, json, tempfile
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from recon.g8 import paint8, gate8, shape8

R = []


def check(name, ok, detail=''):
    R.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")


def atlas(path, noise=0.0, photo=False, specks=0):
    rng = np.random.default_rng(1); im = np.zeros((1024, 1024, 3), np.float32)
    im[:] = (40, 110, 245)                                   # body colour (BGR orange)
    im[:, 450:574] = (235, 238, 238)                          # stripe, straight sharp edges
    cv2.circle(im, (300, 300), 90, (235, 238, 238), -1); cv2.circle(im, (300, 300), 60, (10, 10, 10), -1)
    if noise: im += rng.normal(0, noise, im.shape)
    if photo: im[600:900, 600:900] = rng.uniform(0, 255, (300, 300, 3))
    for _ in range(specks):
        y, x = rng.integers(0, 1024, 2); im[y:y + 2, x:x + 2] = (235, 238, 238)
    cv2.imwrite(path, np.clip(im, 0, 255).astype(np.uint8))


def main():
    d = tempfile.mkdtemp(); ref = os.path.join(d, 'ref.png'); atlas(ref, noise=1.0)
    for name, kw, want in (('clean vector paint passes', dict(noise=1.0), True),
                           ('photo texels fail', dict(noise=1.0, photo=True), False),
                           ('baked shade / glare noise fails', dict(noise=9.0), False),
                           ('ragged speckled edges fail', dict(noise=1.0, specks=400), False)):
        p = os.path.join(d, 'a.png'); atlas(p, **kw); r = paint8.gate(p, ref)
        check(f'paint8: {name}', r['pass'] == want, [(g['gate'], g['value'], g['pass']) for g in r['gates'] if not g['pass']])
    # smoothness: the current best passes its own gate; a noisy shape fails
    b6 = shape8.g6_body(); r6 = shape8.roughness(b6)
    check('smoothness: G6 within its own limit', all(r6[k] <= r6[k] * gate8.SMOOTH_TOL for k in r6), r6)
    if len(sys.argv) > 1:
        fit = json.load(open(sys.argv[1])); b = gate8.body_from_fit(fit); dm = gate8.dimensions(fit, b)
        check('dimensions: spec-set fit passes body L/W/H/WB 1 % and tracks 0.5 in', dm['pass'], dm['body_only_in'])
        bad = json.loads(json.dumps(fit)); bad['shape']['ysc'] *= 1.07
        dm2 = gate8.dimensions(bad, gate8.body_from_fit(bad))
        check('dimensions: 7 % over-wide body fails (G7 F2)', not dm2['pass'], dm2['body_only_in']['width'])
        noisy = json.loads(json.dumps(fit)); rng = np.random.default_rng(0)
        noisy['shape']['zb'] = (np.asarray(noisy['shape']['zb']) + rng.normal(0, 0.6, len(noisy['shape']['zb']))).tolist()
        rn = shape8.roughness(gate8.body_from_fit(noisy))
        check('smoothness: knot noise (G7 F4) fails', rn['s_p95_in'] > r6['s_p95_in'] * gate8.SMOOTH_TOL, rn)
    print(f'{sum(R)}/{len(R)} checks passed'); sys.exit(0 if all(R) else 1)


if __name__ == '__main__':
    main()
