# Trust tools, first run (trust_01, 2026-11-10)

PROJECT HEAD (Edgar, 2026-11-10): stable reference points, protect accepted geometry during local edits, say whether a
result change comes from the model, the camera estimates or the photo masks, and never call a fit to development photos
an independent test. Code: `engine/trust/` (generic, any mesh, any photo set). Tests: `tests/trust_test.py` 20/20
(synthetic, runs in CI). Nothing here is published; nothing goes to the game.

## 1. What moved the GT40 scores (model vs camera vs mask)
`python -m engine.trust.attribution RUN_A RUN_B` on the committed GT40 runs (GLB + cameras.json + gates.json). Per photo:
model effect = outline change from swapping only the model; camera effect = from swapping only the camera; drift = how
far the body-box points move in the photo between the two camera estimates. Masks have no hashes in these old runs, so
a score change with neither model nor camera moving the outline is put on the masks. Files: `attr_<a>_<b>.json`.

| Step | Mean model effect | Mean camera effect | Median camera drift | Mean score change | Lead cause (photos) |
|---|---|---|---|---|---|
| G9 -> G10 | 14 % | 18 % | 117 px | 9 % | camera 17, model 3 |
| G10 -> G11 | 2.2 % | 3.1 % | 11 px | 1.0 % | camera 18, model 2 |
| G11 -> G12 | 3.5 % | 3.8 % | 12 px | 0.6 % | camera 11, model 9 |
| G12 -> G13 | 0 % | 0.1 % (2 photos) | 0 px | 0.4 % | mask 5, camera 2, none 13 |
| G13 -> G13d | 0 % | 0 % | 0 px | 0 % | none (paint/add-on steps only) |

What this shows:
- **Camera re-solves absorb shape changes.** From G10 to G12 the model moved the outlines 2-4 % and the cameras moved
  them 3-4 % in the opposite direction, so the scores barely changed (0.6-1 %). A score from re-solved cameras is not a
  measure of the shape alone.
- **G13's hold-out 16 pass came from its camera, not the body.** G12 -> G13 the body is identical (model effect 0). Hold-out
  16 went 0.940 -> 0.953 (fail to pass) and its camera moved 10.6 px when it was re-solved on the new cut-out. Because the
  masks were not hashed, the mask share of that gain cannot be split out; either way it is not a shape improvement.
- **G12 -> G13 photos 00, 04, 12, 14, 15**: score changes with no model or camera change = the stripped cut-outs (correct:
  G13 stripped the dive planes from the masks).
- G11 -> G12 photo 07: camera moved 469 px (re-seated on purpose).

From now on every GT40 gate run writes `manifest.json` (model, camera and mask hashes; `recon/g9/holdout.py`), so the mask
share is measured, not inferred. With masks on disk, `attribution.shapley3` gives the exact split that sums to the change.

## 2. Protect accepted geometry: F-350 C14 -> C15
`python -m engine.trust.lock C14.glb C15.glb --scope <C15's listed parts>` (scope from docs/F350_C15.md: hood vents,
scoop, grille, headlamps and mounts, wheels, flares, arch liners, front bumper, steps, badges). File `lock_f350_C14_to_C15.json`.
- 56 of 59 protected parts identical. **3 protected parts changed outside the listed scope**: `body_3cd43a` (surface up to
  73 mm removed at 0.17-0.59 m height: the front arch opening raised), `hood_0` (22 mm, the louvre cuts), `body_a74ea7`
  (5.7 mm, a small area). C15's doc says "the body behind the new parts is still the C13 body"; the lock shows the body was cut.
  The arch change was mentioned in prose but not in the part list, which is exactly what the lock is for.
- Stable reference points (`python -m engine.trust.anchors record C14.glb` then `check`): 5,726 points on C14 (one per
  0.02 m2, at least 12 per part, body-box extremes, wheel centres), 1 mm tolerance. C15: **11 fail**, all outside the scope:
  9 on `hood_0` (up to 14 mm), 2 on `body_a74ea7` (2.6 mm). Every point on the other 57 protected parts is within 1 mm.
  Points are sparse, so the arch cut on `body_3cd43a` was found by the lock, not the points; use both.

GT40 refits: `recon/g14/fit.py` now takes `G14_LOCK_FROM` (accepted fit_mesh.npz) and `G14_EDIT_BOX` (inches): every
fit vertex outside the boxes is held on the accepted surface and a `lock.json` check is written; `G9_LR_CAM=0` holds the
cameras. That stops the step 9 pattern where each refit fixes one region and loses another.

## 3. Which photos a score is on
`engine.trust.independence` labels every per-photo row: `development` (fitted), `development_holdout` (kept out of the
shape fit, but its camera is solved on that photo and its score has been used to choose candidates), `independent`
(only a sealed set registered before the freeze under `evidence/independent_sets/`). No sealed set exists for any asset,
so **no ModelForge score so far is an independent test**: GT40 = 16 development + 4 development hold-outs; F-350 and the
BIRCO truck = the owner's 2 photos, both development. The Status page and docs/STATUS.md now say this on every candidate.
