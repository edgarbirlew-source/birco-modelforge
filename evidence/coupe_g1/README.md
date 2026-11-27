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
