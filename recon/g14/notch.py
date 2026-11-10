"""G14 cut-out repair: stripping a part that sits on the outline (a door mirror, a dive plane) can bite a notch into the
body edge below it, because the photo segment of the part reaches a little into the body. Stripped pixels are given
back where they fill a concave notch of the remaining body outline (a morphological closing at CLOSE of sqrt(car area));
a part that sticks out of the body is convex and stays stripped.

usage: python -m recon.g14.notch MASK_DIR OUT_DIR
"""
import os, sys, glob, shutil
import numpy as np, cv2

CLOSE = float(os.environ.get('G14_NOTCH_CLOSE', 0.03))


def repair(body, full):
    k = int(CLOSE * np.sqrt(body.sum())) | 1
    c = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    return body | (c & full)


def run(mask_dir, out):
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(mask_dir, '*')):
        if os.path.isfile(f): shutil.copy(f, out)
    for f in sorted(glob.glob(os.path.join(mask_dir, 'body_*.png'))):
        n = os.path.basename(f)[5:-4]; ff = os.path.join(mask_dir, 'full_' + n + '.png')
        if not os.path.exists(ff): continue
        b = cv2.imread(f, 0) > 127; full = cv2.imread(ff, 0) > 127; nb = repair(b, full)
        cv2.imwrite(os.path.join(out, 'body_' + n + '.png'), nb.astype(np.uint8) * 255)
        print(n, 'restored px', int((nb & ~b).sum()), 'stripped px', int((full & ~b).sum()), flush=True)


if __name__ == '__main__':
    run(*sys.argv[1:3])
