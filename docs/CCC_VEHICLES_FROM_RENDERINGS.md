# CCC vehicles from Kathy's renderings, the GT40 way (MF-KATHY)

Owner order: OWNER-REQUEST-MODELFORGE-20261121-0650-ccc-vehicles-from-kathy (Edgar, 2026-11-21 06:50 ET):
"The quality of vehicle that was made for the gt40 is the closest thing we have to what I want in the game.
However ModelForge made that car is how we need to move forward with Kathy's renderings to get the vehicles looking better in the game."

Quality bar: GT40 G6 (the build handed to CCC, logos removed 2026-11-19). Method docs: `docs/GT40_RECONSTRUCTION.md`, `docs/GT40_G6.md`.
No other modeling route (the kit pipeline in `docs/KIT_PIPELINE.md` is not used for these).

## The GT40 method, step by step (repeat for every vehicle)

1. **Inputs**: the vehicle's rendering folder (Drive "Realistic Vehicle References - Tripo Uploads", one folder per vehicle:
   `01_front, 02_rear, 03_left, 04_right, 05_top, 06_underside`, plus `INTACT_SHEET` and `DAMAGE_SHEET`). Hash every file into
   `fixtures/<id>/inputs_manifest.json`; inputs are read only and re-hashed at the end.
2. **Accepted dimensions**: `fixtures/<id>/accepted_dimensions.json` (length, width, height, wheelbase, track, wheel-centre height),
   each value labelled measured / published / assumed, like `fixtures/gt40/accepted_dimensions.json`.
3. **Slots** (`recon/photoset/slots.py`): assign each view to its position; a missing view gets a retake request, never a mirror copy.
4. **Segmentation + wheels** (`segment.py`, `wheels.py`): vehicle mask, wheel centres through gates G1-G6 (no colour).
5. **Cameras** (`cameras.py`, `pose.py`): solve each view against the accepted dimensions; record wheel error, silhouette IoU, grade.
   Renderings are near-orthographic, so the solve starts from fixed ortho cameras per slot.
6. **Body shape first** (G7 rule, Edgar 2026-11-07: "the photos are the authority"): fit the body to all view outlines together.
   Gate: contour vs every view, not only the 3 % silhouette gate.
7. **Two models from one build** (`recon/g6/build6.py`): high-detail (shut lines, full parts) and game model, same part placements,
   parts from the library (`recon/g6/blib.py`: lamps, mirrors, wheels, vents, exhaust, pins), all modelled from scratch.
8. **Bake in Blender headless** (`recon/g6/blend6.py bake`, bpy 5.2, Cycles CPU): normal (8192 in 4096 quadrants), colour mask, AO 2048.
9. **Game GLB** (`recon/g6/export6.py`): clear-coat paint, glass, lamp circuits (`lamp_head_lens`, `lamp_turn_lens`, `lamp_tail_lens`),
   parts as `<part>__<material>` nodes.
10. **Paint**: base colour taken from the rendering, checked by the colour gate (dE2000 <= 6 on every view).
11. **Gates + tests**: `gates6.py` (18 build gates), photoreal colour gate, close-up sheet (`check6.py closeups`), vehicle test file.
12. **Release to CCC** per `docs/INTEGRATION_CONTRACT.md`: GLB, metres, Y up, nose -Z, wheels `wheel_FL/FR/RL/RR`,
    body <= 60k triangles, wheel <= 7k, file <= 15 MB, no Draco/KTX2. No logos, badge text or brand marks.
    Note: GT40 G6's game model is 94k triangles, over the 60k body budget; each CCC build adds a decimation step and a budget gate.
13. **Score**: Perceptifx captures front / rear / side / in-scene, scored against GT40, F350 and the logo; must be >= GT40.

## Vehicle inventory and licence triage (2026-11-21)

| # | Folder | Status |
|---|---|---|
| 01 | monster_truck | READY (generic) |
| 02 | supercar | READY (generic) - **pilot** |
| 03 | classic_ford | READY as generic classic coupe, no Ford marks |
| 04 | classic_chevy | READY as generic classic, no GM marks |
| 05 | classic_mopar | READY as generic classic, no Mopar marks |
| 06 | school_bus | READY (generic) |
| 07 | police_car | READY (generic, no real agency marks) |
| 16 | flying_racer | READY (generic) |
| 17 | amphibious_racer | READY (generic) |
| 18 | race_boat | READY (generic) |
| 20 | edgars_f350 | already ModelForge F-350 v2; rebuild with this method later; folder has no renderings |
| 21 | ford_gt40 | done (G6 is the bar) |
| 08, 09, 10, 11, 12, 13, 14, 15, 22 | wally_wagon, wienermobile, mutt_cutts, mystery_machine, batmobile, mach_5, jetsons_car, flintstones_car, delorean | **HOLD - licence**: film/TV/brand vehicles. ModelForge does not model unlicensed characters or brands. Needs a decision: an original design that does not copy them, or skip. |

## Order of work
Pilot 02_supercar end to end (inputs manifest, dimensions, cameras, body fit, build, bake, GLB, gates), hand to CCC, Perceptifx score.
Then the other generic vehicles one per run, oldest folder number first.

## Pilot progress: 02_supercar

- MF-KATHY2a: inputs hashed (`fixtures/supercar/inputs_manifest.json`, 6 views + intact/damage sheets; renderings not in git).
- MF-KATHY2b: fixed ortho cameras (`recon/kathy/ortho_cameras.py` -> `fixtures/supercar/cameras.json`), test
  `tests/kathy_supercar_test.py` (in CI). Scale comes from the wheel centres in the left/right views at an assumed
  2.70 m wheelbase (`fixtures/supercar/accepted_dimensions.json`, labelled assumed: a fictional car has nothing to measure).
  Left/right scale agree (ratio 1.000). Every view touches at least one image edge, so sizes read from a single view are
  lower bounds; the body fit (MF-KATHY2c) must treat cropped edges as open, not as the body outline.
  Re-solve from the images: `MF_SUPERCAR_DIR=<folder with the six PNGs> python tests/kathy_supercar_test.py`.
