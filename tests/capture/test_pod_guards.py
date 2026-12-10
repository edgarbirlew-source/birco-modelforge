"""pod_colmap guards added 2026-12-10: a capture whose photos did not line up stops before the 40-minute depth step,
and the depth-map cache never asks for more memory than the pod has free. Runs without pycolmap or a GPU."""
import os, sys, tempfile
os.environ['POD_ROOT'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'engine', 'gen3d', 'gpu'))
import pod_colmap as pc

cap = {'capture_mode': True}
pc.check_solved(cap, 72, 72, 18900)                 # Emerie's scan: all lined up
pc.check_solved(cap, 72, 40, 6000)                  # over 40%: carry on
pc.check_solved({}, 72, 3, 10)                      # not a capture build: never stopped here
for photos, reg, pts in ((72, 20, 9000), (60, 7, 4000), (72, 70, 120)):
    try:
        pc.check_solved(cap, photos, reg, pts); raise SystemExit('should have stopped: %r' % ((photos, reg, pts),))
    except RuntimeError as e:
        assert str(e).startswith('FEATURELESS: only %d of %d photos' % (reg, photos)), e
        assert '\n' not in str(e)                     # one line: the app picks it out of the traceback

g = pc.cache_gb({})
assert 4.0 <= g <= 48.0, g
assert pc.cache_gb({'cache_gb': 6}) <= 6
print('pod guards ok, cache here %.1f GB' % g)
