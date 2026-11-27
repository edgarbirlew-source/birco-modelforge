# '69 Restomod v2: clean ModelForge build (2026-11-27)

Cross Country Chaos '69 Restomod (game slot `71_restomod_69`, car-game `assets/vehicles/restomod69.glb`). v2 is a clean
procedural build of the same car by `recon/pony_v2/pony_g1.py --car=restomod69` (the '70 Fastback builder): same wheel
positions, tyre size, length, width, roof and blacked-out paint, no badges. Library `ccc_restomod69` loads
`ccc_restomod69_v2.glb`. **Nothing changed in the game** (it ships only after Edgar approves).

Identity kept from the game car: one black recess across the nose with four round lamps (LED halo rings) and a mesh grille
between the inner pair, power dome on the hood, wide bolted-on flares, carbon splitter and side skirts, quarter scoops ahead
of the rear arches, ducktail, three tall tail lamps a side on a black panel, quad exhaust tips, five-spoke wheels with big
brakes. Crisp lines: hard body crease the whole length of each side, sharp flare lips, tight nose and tail turn-overs.

`restomod69_game_vs_v2.jpg`: the game file today (left) and v2 (right), same Cycles views. `self_review/phone_views.jpg`:
phone-size six views.

| gate (recon/sedan/gates.py vs the game file) | master (Workbench) | game LOD0 `--q=0.6 --qbody=0.7` |
|---|---|---|
| size: wheel centres / overall | PASS, 1 mm / within 2.5 cm | PASS |
| outline side / front / top (gate 0.90) | 0.954 / 0.950 / 0.984 PASS | 0.954 / 0.948 / 0.984 PASS |
| smooth paint (no fold over 20 degrees off the declared crisp lines) | PASS, 0 folds | PASS, 0 folds |
| overlap / orphan (integrity_seams_pony.json) | PASS / PASS | PASS / PASS |
| triangles | 175,788 (master) | ~96k PASS |

First-run self-review (recipe ccc_restomod69): run 1 needed fixes (5 cm too wide at the flares, splitter floating, grille
recess too shallow), run 3 **READY**. Master smooth gate first found 12 flipped faces where the body crease fades in at the
nose: the ring point snapped onto the crease folded the ring back on itself; the builder now skips a snap that would fold.
Perceptifx model gate: measured checks pass (PFX-M04 worst 2.9% unpainted after making the bumpers body colour, as on the
game car; black bumpers were 5.1%); the AI look review is advisory and runs in CI.
