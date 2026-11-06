# GT40 reconstruction test: missing angle and camera solving

Owner request: Edgar, 2026-11-05 22:32Z, with follow-up at 22:49Z. Test set: Drive folder "GT40_user_test_set (renamed copies)". Hashes and Drive IDs are in `fixtures/gt40/inputs_manifest.json`. The photos are not in git.

**Facts set by the owner (22:49Z)**
- All 12 images are AI-generated stand-ins for user photos, not camera shots. Expect 5–10% drift in proportions between views.
- Treat Photo 07 (right side) as missing, even though a `07_right` file is in the folder. It is withheld and listed as withheld.
- Build the right side by mirroring the left side (03, 03b) plus the 06 and 08 corner views, and flag it as needing a retake.
- Size the final model to the accepted dimensions: length 164.5 in, width 70.0 in, height 40.5 in, wheelbase 95.0 in. These live in `fixtures/gt40/accepted_dimensions.json`. The 55 in track is the published Mk I figure and the 13 in wheel-centre height is an assumption. Both are labelled as such in that file.

## How to run

```
pip install -r recon/photoset/requirements.txt            # CPU only; weights listed in that file
python recon/photoset/run_gt40.py INPUT_DIR OUT_DIR                     # full set (07_right_v2 retake)
python recon/photoset/run_gt40.py INPUT_DIR OUT_DIR --treat-missing 07   # the original missing-angle test
python tests/gt40_photoset_test.py OUT_DIR INPUT_DIR [results.json]
```

`OUT_DIR` must be new, because the runner refuses to overwrite an earlier run. Input files are only read, and their hashes are checked afterwards (test B13). A full run takes about 3 minutes on 4 CPUs.

## Pipeline (`recon/photoset/`)

| Step | Module | Method |
|---|---|---|
| 1. Missing-angle detection | `slots.py` | There are 8 positions, 01 front through 08 front-right. A file is assigned only by its position number. A missing position gets its own retake request. Nothing is mirrored or copied into the position itself, and alternate shots (03b and so on) stay at their own position. |
| 2. Vehicle segmentation | `segment.py` | YOLOv8x-seg (COCO). The subject is the largest, most central car or truck instance. Other instances (the pickup, potted plants) are recorded as excluded. Feature mask = subject mask eroded by 12 px. |
| 3. Wheel detection | `wheels.py` | YOLOv8x trained on Open Images V7, classes `Wheel` and `Tire`. Candidates go through geometric gates G1–G6: confidence, centre on the subject, low on the vehicle, circular aspect, outer corners in front/rear views, and not at the nose/tail overhang end. The centre comes from an ellipse fitted to grey-level edges. Colour is never used. |
| 4a. Feature correspondences | `cameras.py` | COLMAP: masked SIFT, exhaustive matching with ratio test and cross-check, RANSAC two-view geometry. A keypoint audit checks every stored keypoint against the vehicle mask and the boxes of excluded objects. |
| 4b. Camera solve | `pose.py` | Each photo is solved against the accepted dimensions. Observations are wheel centres (identity from the photo position) and the vehicle outline. Robust least squares runs over all wheel-identity hypotheses, followed by a silhouette-IoU refinement that keeps the wheels pinned. Each photo reports wheel reprojection error, silhouette IoU and a confidence grade. The COLMAP matches are then re-checked against these poses (Sampson distance), and pairs that contradict them are rejected. |
| 5. Reconstruction | `run_gt40.py` | Silhouette carving inside the spec envelope plus 5%. Direct views get no slack; corner views may miss once. Every view also constrains the mirrored voxel, per the owner's instruction. The result goes through marching cubes and is sized per axis to the accepted L, W and H. Each face carries a provenance label. |

## Full 8-angle run (07 retake, owner 2026-11-05 23:47Z)

Edgar retook the right side as `21_gt40_user_07_right_v2.png` (same scene). A `_vN` suffix now supersedes the earlier shot of that position. The old `07_right.png` stays in the input folder and is listed under `files_superseded`, not processed. With every side directly observed, nothing is mirrored. The evidence is in project files `modelforge/gt40-full-8-angle-2026-11-05/`; `renders_vs_photos.jpg` puts each photo next to a render from that photo's solved camera.

**Tests: 29/29 pass on the full run, and 29/29 on a regression run with `--treat-missing 07`** (A13 and A14 cover retake supersession).

- Status is `COMPLETE` with `completion_claimed: true`: 8 positions, 12 photos, 12 cameras solved, 0 positions missing, `mirrored: false`.
- Provenance: 77,195 faces observed, 0 mirror-inferred, and 15,117 never facing a camera (underside).
- 0 of 33,926 stored keypoints are background. 10 look-alike match pairs were rejected by the pose check (03↔07 is new: the same "6" roundel on both flanks).

| Photo | Wheel error (px) | IoU | Confidence |
|---|---|---|---|
| 01 front | 50 (3.0% of width) | 0.97 | low |
| 01b | 11 | 0.95 | high |
| 02 | 22 | 0.91 | high |
| 03 | 30 | 0.90 | medium |
| 03b | 23 | 0.91 | high |
| 04 / 04b | 18 / 17 | 0.90 | high |
| 05 | 1 | 0.89 | high |
| 06 | 17 | 0.88 | high |
| 07 right v2 | 7 | 0.86 | high |
| 08 / 08b | 16 / 19 | 0.91 | high |

**Measured vs spec** (photo proportions, inches; side views are now 03, 03b and 07)

| Dimension | Measured | Range | Spec | Diff |
|---|---|---|---|---|
| Length | 154.8 | 152.7–156.0 | 164.5 | −5.9% |
| Wheelbase | 101.0 | 100.2–102.3 | 95.0 | +6.3% |
| Height | 44.4 | 38.2–48.0 | 40.5 | +9.6% |
| Width | 74.6 | 70.5–80.3 | 70.0 | +6.6% |
| Width at spec height | 68.0 | 64.3–73.2 | 70.0 | −2.9% |

The width row is derived through the side-view height, so it inherits the tall 07 and 03 readings. The second width row uses the accepted 40.5 in height instead.

**Flags**
- `07_right_v2` height reads 48.0 in (+18.5%), and `03_left` reads 47.0 (+16%). Both are above the drift band; `03b` reads 38.2.
- `05_rear` width reads 80.3 in (+14.7%) on the side-height basis.
- `01_front` camera confidence is low: wheel error 3.0% of width, just over the 3% line. Silhouette IoU is 0.97.
- `03_left` camera confidence is medium.
- `01b`: one ambiguous wheel was not used.

The model is full coverage, not partial. It is still a silhouette hull (limitation 1 below), sized to the accepted spec.

## Result of the missing-angle test (run 2026-11-05. Images and the GLB are in project files `modelforge/gt40-missing-angle-2026-11-05/`, not in git; see `evidence/gt40_missing_angle/README.md`)

**Tests: 27/27 pass** (`tests_gt40.json`). Part A (12) covers the slot logic and runs without models. Part B (15) runs on the real outputs.

| Acceptance criterion | Evidence |
|---|---|
| Seven available positions processed | 01, 02, 03, 04, 05, 06 and 08 are processed: 11 files, 11 cameras solved (B1). |
| Missing Photo 07 explicitly reported | Status is `PARTIAL`, `completion_claimed: false`, and the exact retake request is in the report (A2–A4, B2, B3). |
| Background gives 0 camera correspondences | 0 of 32,742 stored keypoints fall outside the vehicle mask or on excluded objects (B4). |
| Orange nose panels give 0 accepted wheel detections | 0 accepted boxes are orange-dominated, and every accepted box contains tyre-dark pixels (B6, B7). The detector never proposed a nose panel on this set, so five hand-placed nose/tail boxes scored at 0.95 were also run through the gates. All five were rejected by G5 or G6 (B15). |
| Camera poses carry reprojection error and confidence | All 11 photos have both (B8). See the table below. |
| Usable partial model plus retake request | The GLB is sized to 164.5 × 70.0 × 40.5 in (B11). The right flank is marked unverified (B10). |
| Missing-angle workflow does not crash or claim completion | Empty sets, partial sets, unassigned names and label conflicts all handled (A8–A12). |

**Cameras** (wheel reprojection is the mean distance from detected to projected wheel centre; IoU is the silhouette overlap of the carved hull in the final pose fit. `camera_fit_overlays.jpg` shows the smoothed final mesh outline, whose IoU is 0.85–0.92)

| Photo | Wheels used | Wheel error (px) | IoU | Confidence |
|---|---|---|---|---|
| 01 front | FR, FL | 49 (2.9% of width) | 0.97 | medium |
| 01b front far | FR | 7 | 0.95 | high |
| 02 front-left | FL, RL | 26 | 0.91 | medium |
| 03 left | FL, RL | 31 | 0.91 | medium |
| 03b left | FL, RL | 21 | 0.91 | high |
| 04 rear-left | FL, RL | 17 | 0.90 | high |
| 04b rear-left | FL, RL | 15 | 0.89 | high |
| 05 rear | RL, RR | 0 | 0.91 | high |
| 06 rear-right | RR, FR | 17 | 0.90 | high |
| 08 front-right | RR, FR | 15 | 0.92 | high |
| 08b front-right | RR, FR | 19 | 0.92 | high |

Generic feature-only SfM did not register these photos: COLMAP built no model. Masking the background leaves few cross-view matches on a glossy car. RANSAC also accepted matches between opposite sides, for example 04 rear-left with 08b front-right, because both flanks carry the same "6" roundel and Gulf badge. The pose check rejected 9 such pairs and kept 6 consistent ones (04↔04b, 08↔08b, 03↔03b, 01↔01b, 05↔06, 04↔06).

**Measured vs spec** (photo proportions; inches)

| Dimension | Measured | Range across photos | Spec | Diff | Basis |
|---|---|---|---|---|---|
| Length | 154.3 | 152.7–156.0 | 164.5 | −6.2% | side views 03 and 03b, scaled by the 95.0 in wheelbase |
| Wheelbase | 101.3 | 100.2–102.3 | 95.0 | +6.6% | side views, scaled by the 164.5 in length (the same ratio read the other way) |
| Height | 42.6 | 38.2–47.0 | 40.5 | +5.2% | side views, tyre contact to roof, wheelbase-scaled |
| Width | 71.5 | 67.6–77.0 | 70.0 | +2.1% | front 01, 01b and rear 05 width/height × side-view height; 01 and 01b include the door mirrors |

Length and wheelbase are one disagreement seen from two sides. In the photos the wheelbase is 61.6% of the length, while the spec gives 57.8%. Published figures for the car differ too (Wikipedia 160 in, supercars.net 158.6 in). The final model is sized to the spec as instructed.

**Flags** (full list in `report.json` → `photo_flags`)
- `07_right`: withheld on owner instruction. Position 07 is missing, with this retake request: "Please photograph the vehicle directly from the right side, showing the entire car and both right-side wheels."
- `01b_front_far`: the second front wheel is ambiguous (confidence 0.32), so it was not used.
- `01_front`, `02_front_left`, `03_left`: camera confidence is medium (wheel error 1.6–2.9% of image width).
- `03_left`: height reads 47.0 in against a spec of 40.5 (+16%), above Edgar's 5–10% drift band. `03b` reads 38.2 in, so the two left-side stand-ins disagree with each other.
- `05_rear`: width reads 77.0 in (+10.0%), right at the limit, so it is not flagged.
- 9 feature-match pairs were rejected as inconsistent with the solved poses (listed above).

**Provenance in the model:** 58,301 faces observed; 13,332 on the right flank inferred from the mirror plus the 06/08 silhouettes (orange); 817 on the right flank from the mirror only (red); 19,710 never facing any camera (underside, dark grey). Nothing on the right flank is presented as observed.

## Limitations (open)
1. **Silhouette hull, not a panel model.** Carving gives the outer envelope only. There are no wheel arches, intakes, glass or panel lines, concavities are filled, and the hull is lumpy where the stand-ins disagree. It is a scaled, camera-registered partial reconstruction for comparison work, not an editable component asset. It has not been reviewed or approved.
2. Camera intrinsics are solved per photo, because the stand-ins share no real lens, and roll is held near 0.
3. The track (55 in, published) and wheel-centre height (13 in, assumed) are not owner-accepted.
4. The wheel detector and segmenter are AGPL-3.0 (Ultralytics). That is fine for an offline worker; productising needs a licence or a replacement (see `docs/LICENSES.md`).
5. Colour-based checks in the tests are evaluation-only. They depend on the Gulf livery and would need new thresholds for other paint.
6. The previous valid GT40 work is unchanged: none existed in this repo, and the game's `21_ford_gt40` asset is not touched.

## Next action
The 07 retake is done and the full run is complete. The open item is limitation 1: the result is a silhouette hull, not a panel model.
