# '70 Muscle Coupe v2: clean ModelForge build (2026-11-27)

Edgar wants the remaining game vehicles done so Cross Country Chaos can ship to the Play and Apple stores. The muscle coupe
(the "Mopar" in the car queue, library `ccc_mopar`) was the weak cleaned AI scan. v2 is a clean procedural build of the same car:
purple fastback hardtop, same wheel positions, tyre size, length, width and roof height, no badges. Library `ccc_mopar` now loads
`ccc_mopar_v2.glb`; v1 is archived as `ccc_mopar_v1`. **Nothing changed in the game** (it ships only after Edgar approves).

Style (crisp lines, distinct character): long flat hood with crisp edges, a hard body crease the whole length of each side, hip kick
over the rear wheel, tight nose and tail turn-overs, twin hood scoops with hood pins, full-width chrome grille with four round
headlamps, full-width tail lamps, chrome arch lips, Rallye-style wheels.

`mopar_v1_vs_v2.jpg`: v1 (left, drawn untextured grey) and v2 (right). `self_review/phone_views.jpg`: phone-size six views.

| gate (recon/sedan/gates.py vs the v1 game file) | master (Workbench) | game LOD0 `--q=0.6 --qbody=0.75` |
|---|---|---|
| outline side / front / top (gate 0.90) | 0.926 / 0.948 / 0.971 PASS | 0.925 / 0.949 / 0.972 PASS |
| smooth paint (no fold over 20 degrees off the declared crisp lines) | PASS, 0 of 106,922 edges | PASS, 0 of 67,517 |
| overlap / orphan (integrity_seams_coupe.json) | PASS / PASS | PASS / PASS |
| triangles | 158,339 (master) | 94,809 PASS |
| size | FAIL only on wheel centres: the scan's own centres are lopsided (rear 0.374 / 0.332 m); v2 sits on their means (2.4 cm off the worst one); length / width / height within 2% | same |

First-run self-review (engine/vehicle, recipe ccc_mopar): **READY**, every gate VG01-VG22 that applies passes (VG18 crisp_lines
now on for the coupe type). First run of this vehicle: run 1 failed VG01 (mirrors 4 cm too wide) and VG19 (park lamps 2.8 cm deep);
both fixed in run 2.

## Game ship (2026-11-27, car-game PR #378)

Edgar approved v2 ("Load this one into the game"). car-game `mopar.glb` = `coupe_g1.py --q=0.6 --qbody=0.75` (94,809 tris),
`mopar_lo.glb` = `--q=0.42 --qbody=0.55` (68,909). Perceptifx in-game check PFX-M11 first failed on the game LOD (seams 2.29%,
tears 0.48%, GT40 limits 2.28% / 0.32%): the 2.8 mm shut-line tubes caught the game's edge light as white lines. Leaving parts out
showed the shut lines were the cause (no shut lines 1.81% / 0.24%; no arch lips still FAIL 1.91% / 0.38%). Game LODs (Q < 0.8) now
use 1.5 mm lines 0.4 mm off the paint: 1.80% / 0.28% PASS; gates.py on the new LOD0 unchanged (outline 0.925/0.949/0.972, smooth,
overlap, orphan PASS). The master (Workbench file) is byte-identical (sha 83739b2b...).

## v3: more polygons (2026-11-27)

Edgar: the cars "need more polygons because of the curves and cuts". v3 = `--q=1.0 --qbody=1.5 --game`: 226,284 triangles
(body 197,388 without wheels, under car-game's 220k cap for a car with a light model), v2 was 158,339. gates.py on v3:
outline 0.926/0.948/0.971, smooth 0 folds of 208,290 edges (the arch cut edges are now declared crisp lines; without that one
24 degree edge at the rear arch foot flagged), overlap and orphan PASS, size as before. A --q=1.6 master (295k) ran gates.py out of
memory in the overlap step, so the library file is the game file. Light model for rivals: `--q=0.6 --qbody=0.75 --game` (94,809).
