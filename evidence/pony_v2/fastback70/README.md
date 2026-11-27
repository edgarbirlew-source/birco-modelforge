# '70 Fastback v2: clean ModelForge build (2026-11-27)

Edgar's favourite car in Cross Country Chaos (game slot `70_fastback_70`). The game uses an MF-PONY2 sculpted model
(car-game `assets/vehicles/fastback70.glb`). v2 is a clean procedural build of the same car by `recon/pony_v2/pony_g1.py
--car=fastback70`: same wheel positions, tyre size, length, width, roof and orange paint, no badges. Library `ccc_fastback70`
loads `ccc_fastback70_v2.glb`. **Nothing changed in the game** (it ships only after Edgar approves).

Identity kept from the game car: grille set deep into the nose with the two round headlamps in its outer ends and two
amber sport lamps inboard, shaker scoop through the hood, matte black hood panel, side stripe along the body crease, hood pins,
sport slats over the fastback backlight, chrome blade bumpers, three tall tail lamps a side on a black panel with the fuel cap
in the middle, dark five-slot wheels. Crisp lines: flat hood with crisp edges, a hard body crease the whole length of each
side, a hip over the rear wheel, tight nose and tail turn-overs.

`fastback70_game_vs_v2.jpg`: the game file today (left; it renders grey because the game paints it orange at run time) and
v2 (right), same Cycles views. `self_review/phone_views.jpg`: phone-size six views.

| gate (recon/sedan/gates.py vs the game file) | master (Workbench) | game LOD0 `--q=0.6 --qbody=0.7` |
|---|---|---|
| size: wheel centres / overall | PASS, 1 mm / within 2.2 cm | PASS |
| outline side / front / top (gate 0.90) | 0.958 / 0.958 / 0.987 PASS | 0.958 / 0.958 / 0.987 PASS |
| smooth paint (no fold over 20 degrees off the declared crisp lines) | PASS, 0 folds | PASS, 0 folds |
| overlap / orphan (integrity_seams_pony.json) | PASS / PASS | PASS / PASS |
| triangles | 174,642 (master) | ~98k PASS |

First-run self-review (engine/vehicle, recipe ccc_fastback70): run 1 failed VG19 (side markers were flat lenses) and VG21
(hood panel black too dark), run 2 failed VG19 (sport lamps 3.6 cm deep, need 4), run 3 **READY**. Perceptifx model gate:
measured checks pass (PFX-M04 worst 2.3% unpainted after dropping a chin spoiler the game car does not have); the AI look
review is advisory and runs in CI.
