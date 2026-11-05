# F-350 defect register, regression gate, C8 and C9 drafts

Status: **PROTOTYPE, NOT APPROVED. C7 REJECTED by the owner (2026-11-05). C8 and C9 are drafts that the regression
gate BLOCKS. Neither is a release candidate. The game asset is unchanged.**

Owner directives covered:
- "STOP RECURRING DEFECTS" (2026-11-05 00:17Z)
- "CRITICAL OWNER REJECTION OF C7" (2026-11-05 01:59Z)

C5, C6 and C7 are unchanged. C8 and C9 are new files.

## 1. Defect register (persistent IDs)

The register is `apprentice/defects/f350_2013_crewcab_drw.json`.

**Contents:**
- one entry for each owner-marked area, F350-D001 to D012;
- guards for every earlier fix, F350-D020 to D030.

**Each entry records:**
- the affected components;
- the related correction records (COR-xxx);
- the owner messages that reported it;
- the version that claimed to fix it;
- the baseline version;
- the expected geometry, with its photo basis (M = measured on the photos, I = inferred);
- the automated checks.

**Screenshots:** no marked screenshots reached the thread. Every entry says so. The owner's reference photos A
(2024-11) and B (2026-05) are the target.

**Statuses:**

| Status | Meaning | Who can set it |
|---|---|---|
| OPEN | a check fails | the gate |
| FIXED_AWAITING_REVIEW | all checks pass, and the candidate's change log names the defect | the gate |
| VERIFIED | the owner has verified the fix | only the owner, through a message id in `verified_by`. Code never sets it (tested). |
| REGRESSED | a fixed or verified defect fails again | the gate; this blocks the candidate |

`apprentice/defect_history.py` runs the same checks on C, Cleaned, C4, C5, C6, C7 and C8. It classifies each defect
as one of:
- previously reported
- previously claimed fixed
- introduced in version X
- never resolved
- recurring after a claim

The result is in `evidence/defect_register/history.json`.

**Findings:**
- **C6 introduced the folds.** The C6 windshield routine created the roof-edge folds (D003: 0.045 → 0.452 m), the
  A-pillar/cowl folds (D004: 1.17 → 4.87 m) and the folded front door-window frame (D007: 0 → 1.42 m).
- **Two C6 claims were wrong.** C6 claimed the lamp-to-flare pocket (D023, 117 cm²) and the flare rear leg (D026,
  54 cm²) were fixed. Both checks fail on C6 and C7. They are OPEN, not REGRESSED.
- **The "V" of paint in the front door glass has existed since C.** The door skin lies on the glass (2132 cm² of
  coincident surface in C7).

## 2. Regression gate (`engine/apprentice/regression.py`)

The gate checks a candidate against a baseline and the register.

**It blocks the candidate when any of these holds:**
- a registered defect is REGRESSED;
- a critical check is worse than in the baseline;
- a whole-vehicle measure is worse:
  - open edges
  - overlaps over 12 mm
  - gap and see-through area
  - knife-edge length
  - detached parts
  - collapsed faces
  - inverted parts
  - coincident surface area
- any part changed outside the declared change set;
- a new critical-rule issue appears on a changed part.

**Exceptions:** only an exception recorded in the register with the owner's message id lifts a block (tested).

**New rule MF-R017** finds coincident surfaces: two parts within 3 mm, facing the same way, which renders as
z-fighting. Its sampling is deterministic.

**New metrics:**
- `relief_shortfall_mm`: a raised or recessed feature, measured by ray pairs;
- `part_count_shortfall`;
- `mark_excess_cm`: distance to the photo marks.

**Automatic runs:** `recon/workflow.py` runs the gate on every generated model when the job names a `baseline` or a
`register`. A blocked result sets `release_blocked`.

## 3. Engine fixes (routines, not exported meshes)

| Routine | Fix |
|---|---|
| `engine/hardsurface/deform.py` `displace` | Fold-safe move. It smooths the displacement field (never the geometry) where a move would fold faces. Pinned points (photo marks) keep the full move. |
| `engine/hardsurface/f350_c6.py` | `C6_FOLD_SAFE=1` runs the C6 windshield move through `displace`, with the four windshield corners pinned on their marks. The defaults still reproduce C6 byte for byte. |
| `engine/hardsurface/interface.py` | `give_way`: a hidden skin moves behind a shown surface. `give_behind`: a skin moves behind a thick glass slab toward the cabin, so both layers of a two-layer skin go behind it. |
| `engine/hardsurface/features.py` | `raise_panel`: a raised section made from the panel's own top skin. `tunnel`: a hooded opening (scoop, vent) whose wall feet are sampled from the host surface, with a mesh plate that follows the host. `foot`: a mounting pad whose contact face is the host surface, smoothed to its outer envelope. |

## 4. C8: C5 rerun through the corrected routines

`engine/hardsurface/f350_c8.py` runs these steps in order:
1. the C6 routine, fold-safe;
2. C7 unchanged;
3. the door skin moves 4 mm behind the door glass;
4. the body skin moves behind the windshield glass and seal.

**Against C7:**
- knife edges: 10.67 → 7.85 m
- roof edge (D003): 0.452 → 0.045 m
- pillars (D004): 4.87 → 2.52 m
- door frame folds (D007): 1.42 → 0 m
- door-glass paint: 2132 → 724 cm²
- whole-vehicle coincident surface: 5734 → 4288 cm²
- parts changed outside the change set: 0

**Gate: BLOCKED** by 4 new small coincident patches:
- windshield seal under wiper 3, 29 cm²;
- two body/windshield patches that moved, 37 and 75 cm². That pair's total fell from 391 to 376 cm².
- a cab glass/window frame patch that moved, 32 cm². That pair's total fell from 42 to 32 cm².

**Rejected attempts** (the gate blocked each one, or it made things worse):

| Attempt | Result |
|---|---|
| Mirror foot conformed to the door | an 18 cm wedge; mirror pockets 162 → 252 cm² |
| 6 mm glass clearance | a new 9 cm² slot at the A-pillar base |
| Pinning above the roof line | knife edges 16 m |
| Refining before deforming | knife edges up to 32 m |
| Subdividing the seal | out of memory, at 58k faces |

## 5. C9: C8 plus the hood and mirror mounts (rejection items D and E)

`engine/hardsurface/f350_c9.py`.

**Hood (F350-D012).** Photos A and B show a cowl hood:
- **raised centre section:** its flank line passes through the two photo-solved louvre tips (M). Height 4.5 cm (I).
- **scoop:** at the front of the raised section, open at the front, with mesh behind the opening. Position and width
  come from the C-line marks (M). Opening height 5.4 cm (I).
- **vents:** four raised vents per flank, open toward the rear, each with mesh.

The C7 slab scoop, the flat strips and the loose mesh strip are removed.

| D012 check | C7 shortfall | C9 shortfall |
|---|---|---|
| raised section relief | 25 mm | 0 |
| scoop opening depth | 153 mm | 0 |
| vents with mesh | 8 missing | 0 missing |

**Mirror mounts (F350-D005).** Photo B shows each mirror on a sail-shaped pad at the front lower corner of the door
window, with an upper and a lower arm.
- **Pad:** built from the door and window surface itself, 4.5 cm thick.
- **Arms:** both are stretched about the head end until they run 8 mm into the pad.
- **Unchanged:** the head (photo marks, M).
- **Estimated:** the arm depth across the door (I).
- **Result:** no detached mirror part.

**Gate: BLOCKED.**
- **D005 pockets 162 → 225 cm².** The extra area is a see-through beside the cab toward the wider camper shell, about
  45 cm² in the front view. The old foot box covered it. It belongs to D006 (cab-to-camper transition) and is not
  hidden.
- **The same 4 patches as C8.**

Whole-vehicle measures against C7 that improved or held:
- knife edges 10.67 → 7.85 m
- overlaps over 12 mm: 1 (unchanged)
- coincident surface 5734 → 4001 cm²

## 6. Still OPEN (not claimed)

| Owner item | Register | State in C9 |
|---|---|---|
| A. front bumper corners | D008, D011 | unchanged from C7: end folds 0.31 m, pockets 126 cm², under-grille see-through 666 cm² |
| B. headlight-to-hood | D009, D010, D023 | lamp flaps 1.97 m, seam slots 45 cm², lamp/flare pocket 117 cm² unchanged |
| C. A-pillars | D004 | folds down 4.87 → 2.52 m; cowl gap 513 cm² from above unchanged |
| D. hood | D012 | all checks pass in the C9 draft; awaiting owner review |
| E. mirrors | D005 | connected; the pocket check is worse because of the uncovered cab/camper see-through |
| other | D001 running boards, D002 underbody, D006 cab/camper, D026 flare leg | unchanged |

## 7. Transfer to unseen vehicles

The rules were frozen in commit b5c18b0 before any unseen vehicle was opened.
`apprentice/transfer_fold_test.py` applies the C6 windshield move to every non-wheel part of five game vehicles, the
first time the engine saw them. It applies the move twice: naive (what C6 did) and fold-safe. The field is written
relative to each vehicle's bounding box and was calibrated on the F-350 only.

| Vehicle | Naive: new folds | Naive: knife edges | Fold-safe: folds left | Fold-safe: knife edges |
|---|---|---|---|---|
| hotrod | 9 | 11.49 → 11.96 m (gate blocks) | 1 | 11.49 → 11.20 m |
| monster | 15 | 32.20 → 32.26 m (gate blocks) | 4 | 32.20 → 31.36 m |
| mopar | 18 | 9.37 → 9.74 m (gate blocks) | 8 | 9.37 → 9.56 m (gate blocks) |
| police | 5 | 6.69 → 6.85 m (gate blocks) | 0 | 6.69 → 6.63 m |
| supercar | 6 | 11.52 → 11.57 m (gate blocks) | 1 | 11.52 → 11.48 m |

The gate blocked the naive move on knife edges on 5 of 5 vehicles. The fold-safe move prevented the defect
automatically on 4 of 5. On the mopar it left 8 folds, and the gate caught them.

Other blocks in that test (gaps, parts outside the change set, open boundaries) come from the synthetic move and the
file round trip. They are not fold results, and they are listed in `evidence/apprentice_transfer/fold_transfer.json`.

MF-R017 on the untouched game vehicles found 105 cm² of coincident surface on the monster truck and none on the
others.

## 8. Tests

Logs: `evidence/defect_register/regression_test.log`, `apprentice_test.log`, `workflow_test.log`. MF-R017 now batches its
neighbour queries (the first version ran out of memory on a dense scanned object). Its output on C7 is identical: 73
issues, 5733.6 cm².

| Test | Result | Covers |
|---|---|---|
| `tests/regression_test.py` | 25/25 (rerun after the MF-R017 memory fix) | folds prevented; regression blocks; owner exceptions; VERIFIED never set by code; coincident surfaces found and removed; vent, pad and raised panel on their hosts |
| `tests/apprentice_test.py` | 23/23 | |
| `tests/workflow_test.py` | 12/13, 1 known defect (the test's own known-defect entry: the synthetic stool splits into 7 parts, not 4), 0 failed | the gate runs inside generation; an unchanged rerun passes the gate |

## Workbench

https://claude.ai/artifact/V1vRdtpDgeb7nQ8dPfnDR6 (version 7) opens on the C9 draft. C8 and C9 are in the model list, C7 is
labelled rejected. The new section holds the five owner items, the gate blocks, the whole-vehicle table, the issue
board with each defect's status and C7 → C9 values, the history findings, the transfer result, the owner photos and
the matched C7/C9 renders.

## Reproduce

```
python engine/hardsurface/f350_c8.py evidence/f350_correction/c5/f350_candidate_C5.glb C8.glb c8.json
python engine/hardsurface/f350_c9.py C8.glb C9.glb c9.json
python -m engine.apprentice.regression C9.glb gate.json --register apprentice/defects/f350_2013_crewcab_drw.json \
  --baseline evidence/f350_correction/c7/f350_candidate_C7.glb --label C9 \
  --change 'body*,window_frames,cab_glass,windshield*,wiper*,antenna,light_cab*,grille_shroud*,body_lamp_close*,hood*,mirror*' \
  --addresses F350-D003,F350-D004,F350-D007,F350-D005,F350-D012
python apprentice/defect_history.py apprentice/defects/f350_2013_crewcab_drw.json evidence/defect_register
python apprentice/transfer_fold_test.py OUT hotrod.glb monster.glb mopar.glb police.glb supercar.glb
python tests/regression_test.py
```

Matched before and after renders, with the same camera for C7 and C9, are in `evidence/f350_correction/c9/compare/`:
- full front
- both A-pillars
- hood from the top and both 3/4 views
- both mirror mounts
- bumper corner
- headlight-to-hood

`photo_target_*.jpg` holds the owner photos as the target.
