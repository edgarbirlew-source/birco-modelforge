"""G12: re-seat a camera that has settled together with the shape into a wrong pose (generic, any photo).

A photo seen square-on by no other photo (a straight rear view) can pull the shape towards its own wrong camera
during the joint fit; then the right pose fits that shape worse and a re-seed keeps the wrong one. The fix: fit the
shape without that photo, solve its camera against that shape over every heading (as a hold-out is solved, no
heading-flip rule), and put the photo back in for the next joint fit.

usage:
  python -m recon.g10.reseat drop FIT_JSON NAME OUT_JSON                  # cameras without NAME, for the fit
  python -m recon.g10.reseat solve PHOTO_DIR MASK_DIR FIT_DIR OLD_FIT_JSON NAME OUT_JSON
        # solve NAME's camera against FIT_DIR's shape; OUT_JSON = FIT_DIR's cameras + NAME's new camera
"""
import sys, json
from . import reseed as RS


def drop(fit_json, name, out):
    j = json.load(open(fit_json)); j['cameras'].pop(name); json.dump(j, open(out, 'w'))


def solve(photo_dir, mask_dir, fit_dir, old_fit_json, name, out):
    V, F = RS.model(fit_dir)
    cam0 = json.load(open(old_fit_json))['cameras'][name]['cam']
    RS.MIN_GAIN_FLIP = 0.0          # the shape no longer carries this photo's old pose, so no flip guard is needed
    n, cam, before, after, src = RS.job((photo_dir, mask_dir, name, cam0, V, F))
    j = json.load(open(f'{fit_dir}/fit.json')); j['cameras'][name] = dict(cam=cam, tyres=[])
    j['reseat'] = dict(photo=name, overlap_old_pose=before, overlap_new_pose=after, source=src)
    json.dump(j, open(out, 'w'), indent=1)
    print(name, before, '->', after, src)


if __name__ == '__main__':
    {'drop': drop, 'solve': solve}[sys.argv[1]](*sys.argv[2:])
