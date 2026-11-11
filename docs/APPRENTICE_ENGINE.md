# Apprentice engine: F-350 corrections turned into reusable rules (2026-11-04)

Status: **PROTOTYPE.** Nothing was released to the game, and car-game is unchanged (its six vehicle files were only
copied in, read-only, as test inputs). No AI model was trained or retrained. The Apprentice is deterministic geometry
code: detectors, guarded repairs, and a record of where each rule came from.

## What it is

`engine/apprentice/` reads any parts GLB in one coordinate system (metres, y up) and runs
**inspect → repair what is safe → inspect again → report only what is left for the owner.**

- `geom.py`: loads every part in world space, welds by position (1 micron) before any topology check, geometry hash
  without material, ray probes (embree), conforming refinement.
- `rules.py`: 11 rules, MF-R006 to MF-R016. None contains F-350 names, coordinates or sizes. 6 have an automatic
  repair; every repair is checked afterwards and undone if it adds collapsed faces, holes or slivers.
- `pipeline.py`: the loop. With a baseline and a declared change set, repairs only touch parts in the change set and
  every other part that differs from the baseline is restored (MF-R013). The report lists counts per rule and
  category, the repairs, and the owner review list. It never blends measurements into a score.
- `transfer_ab.py`: the A/B test on a vehicle the rules were not developed on.

| Rule | Detects | Automatic repair | Learned from (record) |
|---|---|---|---|
| MF-R006 | open boundaries, after a weld | fill small holes, one welded piece at a time, only if no fold is added | COR-008; v2 from the Chevy test |
| MF-R007 | collapsed faces; needle triangles (warning) | drop collapsed faces if no hole opens | COR-009 |
| MF-R008 | floating fragments, judged after the weld and only if clear of everything | remove | COR-025 |
| MF-R009 | overlaps between closed parts, sampled both ways | the less visible part gives way: a lift, or a compression along the clearing axis; refused when a large share of a part is inside the other | COR-011/012/019/021/024/026 |
| MF-R010 | closed parts with inverted normals | flip | COR-010 |
| MF-R011 | slots, pockets and see-through gaps between panels (ray probes from 5 views) | none | COR-004/005/017/020 |
| MF-R012 | knife edges: a sheet folded back on itself (strips, flaps) | none | COR-006/027 |
| MF-R013 | parts outside the change set that changed | restore from baseline | COR-013 (C4 drift) |
| MF-R014 | left/right pairs that do not mirror | none | COR-023 |
| MF-R015 | coarse facets on curved panels | none | COR-016/028 |
| MF-R016 | parts that touch nothing (unmounted mirror, trim, liner) | none | COR-029 |

## Correction history recovered

`apprentice/corrections/COR-001..030.json` (schema `schemas/birco-correction-2.schema.json`): **30 records** from the
committed docs (root-cause review, Cleaned, C4, C5, C6, and the C7 brief). Each has the model version, owner
annotation, requested result, defect category, affected parts, root cause (and whether it is established),
before/after measurements, the rule it feeds, F-350 test, unseen-asset test, confidence, applicability and limits.

- 24 reusable, 5 F-350-specific geometry edits (lamp flush, bumper trace, roof lights, fascia corner, windshield
  fit), 1 process lesson (inspect raw generator output first).
- `learned` is true only when the rule the record feeds improved an unseen vehicle with nothing made worse
  (`apprentice/build_corrections.py` sets it from `transfer_results.json`). See the counts below.

## Tests

- `tests/apprentice_test.py`: one planted defect per rule (detected, and repaired where the rule repairs), 23/23 pass.
- With `--f350 C5.glb C6.glb` it adds the F-350 origin cases, 28/28 pass: MF-R009 finds C5's 19, 20, 25 and 55 mm
  overlaps; on C6 only the exhaust is left; MF-R009 lowers both C5 lamp housings under the fender automatically
  (the fix C6 made by hand); MF-R011 finds C5's lamp slot area (6 probes) and none on C6; MF-R008 leaves C6's
  window-frame pieces alone.

## Transfer test (acceptance criterion)

Protocol: rules frozen and pushed first (commit 7231c89), then each vehicle run once. A = the steps every F-350
candidate already had (weld, drop collapsed and duplicate faces, flip inverted parts). B = A + the Apprentice pass.
Same input file, same measuring code for both. There are no reference photos for these game vehicles, so "reference
alignment" is the silhouette against the input model from front, side and top (it shows whether a repair changed the
shape).

| Vehicle | Rules | Open edges A → B | Knife-edge edges A → B | Needles A → B | Defect issues A → B | Repairs | Parts worse on any measure | Silhouette IoU vs input (A / B) | Time A / B (s) |
|---|---|---|---|---|---|---|---|---|---|
| chevy (dev) | v2 | 4660 → 4011 | 283 → 283 | 398 → 399 | 397 → 249 | 6 parts | 1 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 0.6 / 8.1 |
| hotrod | v2 | 4815 → 4147 | 299 → 299 | 423 → 426 | 411 → 254 | 6 parts | 2 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 1.6 / 11.3 |
| monster | v2 | 9674 → 8985 | 629 → 629 | 524 → 525 | 673 → 572 | 7 parts | 1 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 2.3 / 21.5 |
| mopar | v2 | 2929 → 2255 | 148 → 148 | 250 → 250 | 240 → 81 | 5 parts | 0 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 0.7 / 7.5 |
| police | v2 | 2242 → 1602 | 88 → 88 | 196 → 196 | 214 → 54 | 4 parts | 0 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 0.1 / 10.9 |
| supercar | v2 | 4355 → 3673 | 215 → 215 | 384 → 385 | 304 → 152 | 7 parts | 1 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 1.9 / 9.3 |
| chevy | v1 (7231c89) | 4660 → 3589 | 283 → 547 | 398 → 408 | 397 → 167 | 8 parts | 7 | 1.000/1.000/1.000 / 1.000/1.000/1.000 | 0.6 / 9.2 |

What it shows:

- **Acceptance criterion met for one rule, MF-R006 (hole repair).** It comes from an F-350 correction (COR-008, the
  paper-thin rear fenders and arches). On the five vehicles never used to develop rules v2 (hotrod, monster, mopar,
  police, supercar) it closed 7 to 29 % of the open boundary edges automatically (29 parts repaired, 1,567 open-boundary
  defects found in A), added no knife edges, and left every silhouette unchanged (IoU 1.000 front, side and top).
- **Made worse, small:** 4 parts on 3 vehicles gained 1 or 2 needle triangles from the fill (warnings, not defects).
  Nothing else got worse.
- **The first unseen run failed, and that is in the record.** With rules v1 on the Chevy, the same repair closed more
  edges but folded caps onto single-sided panels: knife-edge edges 283 → 547. That became the v2 guard (fill one welded
  piece at a time, only if no fold is added). The Chevy was then used to develop v2, so it is listed as "dev" and does
  not count as unseen for v2.
- **Detected but not repaired:** MF-R011 found 275 gap and see-through issues on the five vehicles and sent them to the
  review list. The other rules found nothing to report on these game cars (no overlaps over 12 mm, no inverted or
  floating parts), so their transfer is untested, not proven.
- "Defect issues" counts open loops, which depend on how loops are traced; open edges are the reliable measure.
- Manual corrections still needed per vehicle = the B owner-review list in each `*_ab.json`.
- Time: B adds 7 to 20 s per vehicle.

## The Apprentice inside generation

`recon/workflow.py` now runs the Apprentice on every model a workflow job writes (objects and vehicles), writing
`<name>_apprentice.glb` and `<name>_apprentice.json` next to the original and an `apprentice` block in
`workflow_report.json`. `tests/workflow_test.py` checks that block. Result: the table and stool object jobs each wrote their Apprentice report during generation (engine 7672a5e). The vehicle job check is in the test and was still running when this was written.

## Defect register and regression gate (2026-11-05)

Owner directive "STOP RECURRING DEFECTS": every owner-marked defect has a persistent ID and automated checks in a
register (`apprentice/defects/<asset>.json`), and every candidate goes through `engine/apprentice/regression.py`
against the previous version before anyone calls it fixed. Statuses OPEN / FIXED_AWAITING_REVIEW / VERIFIED /
REGRESSED; only the owner's message makes a defect VERIFIED. New rule MF-R017 (coincident surfaces). The generation
loop (`recon/workflow.py`) runs the gate automatically when a job names a baseline or a register. Fold-safe moves
(`engine/hardsurface/deform.py`) and host-sampled features (`engine/hardsurface/features.py`) are the reusable engine
fixes; the transfer test on five unseen game vehicles is in docs/F350_DEFECTS.md section 7.

## What is not done (not claimed)

- No rule yet *builds* geometry: windshield curvature, A-pillar continuity, mirror brackets and shared hood/fender/lamp
  interface curves are detected (MF-R011/R012/R015/R016) but still need a component template or a fit. That is the
  next capability, and it is what C7's marked items need.
- Proportions against reference photos (landmarks, silhouette IoU) exist as `engine/qc` tools but run only where a
  vehicle has solved cameras; they are not yet a step of the Apprentice loop.
- "Drop-in workflow" is **not** demonstrated: six game vehicles and synthetic objects only, no new photo-to-model
  vehicle, and no other object category with real photos.
- Statistical training: not justified yet. 30 records is far too few; retrieval of prior records by defect category
  is enough at this size.

## Reproduce

```
python tests/apprentice_test.py out.json --f350 C5.glb C6.glb
python -m engine.apprentice.transfer_ab evidence/apprentice_transfer/hotrod_input.glb evidence/apprentice_transfer hotrod
python apprentice/update_rules.py && python apprentice/build_corrections.py && python apprentice/transfer_summary.py
python -m engine.apprentice.pipeline IN.glb OUT.glb REPORT.json [--baseline BASE.glb --change 'hood*,fender*']
```
