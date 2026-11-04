# F-350 Phase 2 correction (G3), 2026-11-03

**STATUS: prototype, not approved, not released, not deployed to the game.** G3 continues from the G1/G2 baseline
(PR #8, df77947). G1/G2 files are kept unchanged in `evidence/whole_truck/`; G3 lives in `evidence/whole_truck_g3/`.

**BLOCKER:** (1) T1 synthetic recovery still fails its 2 cm target and is characterised below as not reachable with two
opposite-side photos at the stated marking noise; (2) the three larger Drive originals still cannot be transferred by the
connectors (receipts below); (3) AgentBridge has no ModelForge or Grok route, and the config is read-only to Claude.

**NEXT ACTION:** owner visual review in the workbench (owner-review card, photo A then photo B, G3 against G2). After
that, the next geometry pass targets the items the review flags, most likely the rear (shell back, tailgate) and the
2026 tyre mismatch.

The four tracks are kept apart:

| Track | Status | Evidence |
|---|---|---|
| Research (method, T1) | Working; T1 fails its target and is characterised | `evidence/whole_truck_g3/t1_characterisation_*.json` |
| Interactive prototype (workbench) | Working: owner-review mode added; browser check 24/25 pass, 1 known defect, 0 failed | https://claude.ai/artifact/43noZQ8s7DW4XjiMZ14SQV (version 6) |
| Geometry quality | Visual-fidelity pass done on the parts the photos show; rear, roof crown, cab back, bed floor and underside are UNKNOWN | overlays and residuals below |
| Production | Not ready, not approved, not released | none |

## 1. State verified before work

- Repository `edgarbirlew-source/birco-modelforge`, main at df77947 (PR #8 merged), PR #6 merged 41db4bf. G3 work on
  branch `f350-phase2-correction` from df77947.
- AGENTBRIDGE_CONFIG.txt (Drive 1KlaHn8bhg2Vr75aZCMAv8PLXVFT3_m-h) re-read: no ModelForge route, no Grok route, file not
  editable by this connector. No work was delegated to Perplexity or Grok.
- The screenshots in earlier messages are not treated as proof of deployment; the workbench check below was run here.

## 2. T1 synthetic recovery, characterised (threshold not changed)

`recon/t1_characterize.py` reruns the T1 set-up (synthetic truck, both solved cameras, marks with the stated pixel
noise) at zero noise and over 20 noise seeds, and splits each error into a common shift, a size error and the rest.

| Mark set | Zero noise | Seed 7 (the old test) | 20 seeds: p10 / median / p90 | Seeds meeting 2 cm | After removing shift | After shift and size |
|---|---|---|---|---|---|---|
| G1 marks (45 points) | 0.21 cm | 2.73 cm | 2.97 / 4.84 / 8.92 cm | 0 of 20 | 4.15 cm | 3.54 cm |
| G3 marks (58 points) | 0.82 cm | 4.39 cm | 3.30 / 4.89 / 7.67 cm | 0 of 20 | 4.38 cm | 3.43 cm |

Reading: the solver itself is sound (sub-centimetre at zero noise). The 2.73 cm reported before was one lucky seed; the
typical figure is about 4.9 cm. Most of the error is shape, not a shift or a size change, so it comes from depth along
each camera's line of sight, which two photos taken from opposite sides cannot pin down. Reaching 2 cm needs either more
views of the same side or tighter marking (both outside what we have). The 2 cm threshold stays as written and T1 is
reported as FAIL. Stated uncertainty stays calibrated: 100% of synthetic points fall within 2.5 sigma.

## 3. Geometry changes (G2 to G3)

Marks: `fixtures/f350/global_marks_g3.json` (58 points, 13 new). Solve: 216 observations, 193 parameters, chi-square
54.9, nothing at a bound. Build: `recon/g3_assembly.py`. Overlays: `recon/g3_overlay.py`.

| Component | G2 | G3 | Evidence |
|---|---|---|---|
| Front bumper | box | surface through 6 traced corners per row (top rear end, top front corner, bottom front corner, both sides) | two views (top), one view + stated assumption (bottom) |
| Bull-bar | part of the bumper box | separate tubes from the traced top corner | two views (same physical corner in A and B) |
| Headlamps | free-standing | inner edge shares the grille surround seam; outer front edge traced | two views |
| Scoop | box | wedge from the photo A opening (height 6 cm, rake 11 cm) | photo A rays; length 55 cm ASSUMED |
| Louvres | as G2 | unchanged | inferred |
| Hood | hood benchmark surface | unchanged (refit with the G3 cameras) | two views |
| Rear flares | generic arch | arc through traced top and front/rear foot marks, 20 cm band | two views (top, front foot), one view (rear foot) |
| Mirrors | box | 8-corner head from traced front and rear corners | one view (B) + stated assumption |
| Tyres | one size | per photo: radius from hub-to-top and hub-to-bottom marks, centre height from the top/bottom midpoint, set inboard of the hub face | per photo |
| Rims | none | chrome discs (2024), black (2026), radius from the rim-top mark | per photo |
| Camper shell (2024 only) | top underestimated | roof height from photo A (y 1.49 m), edge half-width 0.96 m; back panel added and marked UNKNOWN | one view + stated assumption |
| Bed floor | missing | added, UNKNOWN | not seen |
| Cab roof and doors | as G2 | refit with the G3 cameras, unchanged in structure | two views |

Configurations: 2024 = 57 components (shell, chrome rims, 2024 tyres), 2026 = 55 components (no shell, black rims,
2026 tyres). Wheels and accessories are not mixed between them (test T7, configuration separation).

## 4. Residuals and seams

- Per-photo landmark residuals: `evidence/whole_truck_g3/landmark_residuals.csv` (every observation) and
  `landmark_residuals_summary.md`. Two-view marks: photo A median 4.7 px (0.71 cm), p90 13.1 px, max 24.5 px (5.6 cm,
  rear flare front foot); photo B median 3.5 px (0.53 cm), p90 14.2 px, max 21.1 px. One-view marks fit themselves, so
  their zero residual is not evidence and is listed separately.
- Interface gaps: `interface_gaps_2024.csv` (45 shared curves) and `interface_gaps_2026.csv` (41). Largest gap 0.94 mm;
  41 of 45 are exactly shared points (0.0 mm). No penetration deeper than 4 mm. Corner-only contacts are listed in the
  test output, not counted as interfaces.
- Hood edit check: +1.5 mm accepted and only the hood and its children change; +5 cm refused naming hood/fender_R and
  hood/cowl.

## 5. Tests (`tests/whole_truck_test.py --g3`, log `evidence/whole_truck_g3/whole_truck_test_log.txt`)

15 pass, 1 fail (T1), 3 reported. Full table in `evidence/whole_truck_g3/TESTS.md`. T2 81/81 hold-outs inside the
predicted 90% region (median miss 1.8 cm); T3 45 seams <= 0.94 mm; T4-T7 pass. Pre-existing failures on main, reported
separately: `recon_loft_test.py` 15/17 and `photo_room.test.mjs` 61/62, both identical on main. The G1 path without
`--g3` is unchanged (T1 2.73 cm). Workbench browser check 24/25 pass, 1 known defect, 0 failed.

## 6. Views and overlays

- Side by side, per real photo (photo | G3 through the solved camera | overlay with seams and residuals):
  `evidence/whole_truck_g3/overlay/sidebyside_g3_A.jpg`, `sidebyside_g3_B.jpg`; the same for G2 (before):
  `sidebyside_g2_A.jpg`, `sidebyside_g2_B.jpg`.
- Geometry views, front, rear, both sides, top, three three-quarter views: `renders_2024/` (evidence colours and clay)
  and `renders_2026/` (evidence colours), with contact sheets `sheet_evidence.jpg` and `sheet_clay.jpg`. RED = UNKNOWN.
- Workbench owner-review screenshots: `evidence/whole_truck_g3/workbench/`.

## 7. Workbench

https://claude.ai/artifact/43noZQ8s7DW4XjiMZ14SQV, version 6 (version id 1793666269-d50a). New "Owner review" card:
choose photo A or B, choose G3 (after) or G2 (before), "Match the photo's camera" puts the real photo behind the model
through the solved camera, opacity slider, evidence colours with an UNKNOWN legend, parts selectable by clicking on the
photo, "Free orbit" to leave. Existing features still pass.

Verified: the browser check (`tests/workbench_check.js`) on the same files: 24/25 pass, 1 known defect (in-browser carve
of vehicle sheets does not split the wheels, unchanged), 0 failed; owner-review clicks on the hood in photos A and B
select the hood or a part on it. After publishing, the published `m/f350_g3_2024.glb.txt`, `m/f350_g3_2026.glb.txt` and
`evidence.json` were read back from the artifact and are byte-identical (sha256) to the tested files. Not verified:
opening the claude.ai link itself in a browser, which needs the owner's sign-in. This is a private prototype page, not a
deployment.

## 8. Photo recovery

`evidence/whole_truck_g3/photo_recovery_receipts.json`. Retried 2026-11-02T23:50Z: the small-business Drive connector
refuses auth ("does not support dynamic client registration"); the Google Drive connector reports the 9.1 MB Sep 2024
photo with no download restriction, then drops the transfer ("message from the server was too large"). Same as the
first attempt. No access control was bypassed and no new photos were requested.

## 9. Unresolved unknowns

- Roof crown, cab back, bed floor, tailgate face, rear bumper, underside, shell back: not seen in either photo, UNKNOWN.
- Rear points carry 19-33 cm front-to-back uncertainty (seen nearly end-on by one camera each).
- Scoop length is assumed (55 cm).
- 2026 front and rear tyre radii disagree by about 6% (41.6 vs 44.4 cm) though they are probably the same tyre.
- Mirror heads rest on one view plus a symmetry assumption.
- Absolute scale rests on the published 79.9 in body width (secondary source).

## 10. Owner review checklist

1. Open the workbench, Owner review, photo A, G3, "Match the photo's camera". Do hood, grille, headlamps, bumper and
   bull-bar sit on the photo?
2. Same with photo B. Do the cab, doors, mirrors, step bar and flares sit on the photo?
3. Switch to G2 (before) on photo A: is G3 better at the front?
4. Look at the red parts: is anything you know about the rear wrong (shell back, tailgate, bed)?
5. 2026: are the front and rear tyres the same size on the truck?
6. Anything that must change before the next pass? No approval is implied by reviewing.

## 11. AgentBridge (proposed, not applied)

The config is read-only to this connector and rule 5 forbids unrequested edits. Proposed lines for the maintainer, also
in `docs/STATUS.md`:

```
 ModelForge_Work_Orders ..... folder 1xcmU1OZDrcQ7ZLMEzM1aNpPhBN-IJUZR
 inbox 1eTBPgxkUBHvEn26IzqZw21BhxpQRVwWB | processing 1Kzl9GL-6teCJ0xBeZ4fzb32_NdPKjn8s | blocked 1HYB0id-0aqdR5KAtReKD_gwj8icMAVoc | done 1GFl4ur0owRUKMmYVOgCi3u5B6xToz-yQ | status 1Iqx2Rec6NhMqcZdaNy7T7Z7QXiq4aARo
 Subsidiaries > Birco ModelForge ........ 1sh9ALN1gvsjZNNYywTzXZuW0vODmdHk7
 Route: ModelForge research -> Perplexity (scoped software/geometry questions; answers land in ModelForge_Work_Orders/done)
 Route: ModelForge coding -> Grok Bot (work orders in ModelForge_Work_Orders/inbox; return receipt in status; Claude runs acceptance checks)
```

## Reproduce

```
python recon/t1_characterize.py fixtures/f350/global_marks_g3.json OUT/t1char_g3.json 20
python recon/global_solve.py fixtures/f350/global_marks_g3.json OUT
python recon/g3_assembly.py fixtures/f350/global_marks_g3.json OUT/f350_object_g1.json OUT
python recon/g3_overlay.py fixtures/f350/global_marks_g3.json OUT/f350_object_g1.json PHOTO_DIR OUT g3
T1_CHAR=OUT/t1char_g3.json THREE_DIR=<three package> V2_GLB=<v2 parts glb> \
  python tests/whole_truck_test.py fixtures/f350/global_marks_g3.json OUT/f350_object_g1.json OUT --regression --g3
WB_DIR=<workbench copy> node tests/workbench_check.js
```

(`global_solve.py` names its output `f350_object_g1.json` whatever the mark set; the G3 copy in the evidence folder is
renamed `f350_object_g3.json`.)
