# MF-KATHY2e: lateral lock to each view's mirror axis

Owner orders: OWNER-REQUEST-MODELFORGE-20261121-0650 and -2158 (CCC cars first). Stacked on MF-KATHY2d (PR #182).

## What this step does
`recon/kathy/hull_fit.py` gains `lateral_lock()`. For the four views with no wheel anchor (front, rear, top,
underside) it puts the hull's centre plane X = 0 on the car's own mirror axis in that rendering (lateral offset 0),
then fits a lateral-only scale per view (0.92 to 1.08) so the projected width still matches the outline. Scale along
the length and the vertical offset stay as registered. `projector()` takes the optional 4th register entry
(lateral scale); 3-entry registers behave exactly as before.

`MF_LATERAL_LOCK=1 python -m recon.kathy.hull_fit supercar <renderings> <out>` samples the colour bake on the locked
cameras and writes `lateral_lock` into `fit_report.json`. Default is off: the hull and the 2d bake are unchanged
(checked: same IoU and holdout numbers as 2d).

## Result on Kathy's supercar (honest)
Lock holds the outline (lateral offsets all 0):

| view | IoU registered | IoU locked | lateral scale |
|---|---|---|---|
| front | 0.886 | 0.896 | 1.030 |
| rear | 0.863 | 0.876 | 1.028 |
| top | 0.881 | 0.878 | 1.070 |
| underside | 0.885 | 0.882 | 0.963 |

Front and rear improve; top and underside lose 0.003. Rear (0.876) and top (0.878) sit just under the 0.88 target.

Holdout colour error (mean abs RGB, 0-255) with the bake on the locked cameras vs 2d:
front 56.3 -> 55.9, rear 67.4 -> 67.3, left 59.9 -> 72.6, right 74.6 -> 66.9, top 63.6 -> 63.8,
underside 49.5 -> 49.6. Mean 61.9 -> 62.7. The target (< 45 on front/top) is NOT met.

Conclusion: lateral registration is not what drives the seam error. Locking moves error between the two sides
(left worse, right better) and leaves the mean flat. The top view needs a 7 % lateral stretch to match, which
points at the renderings' own non-uniform scale/perspective, and the remaining error is mostly lighting and
paint-shade differences between views. Next: MF-KATHY2g (light-normalise each view's paint, feather seams), which
attacks that directly. The lock stays available (off by default) for 2g to try both ways.

## Test
`python tests/kathy_lateral_lock_test.py` (synthetic car of the hull test): a +6 px lateral registration error is
removed with every locked view's IoU >= 0.95, and a front rendering stretched 4 % sideways is recovered as lateral
scale 1.04 +- 0.01.
