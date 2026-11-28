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
| triangles | 336,514 (master, doubled 2026-11-28 at Edgar's ask: `--q=1.5 --qbody=1.7` defaults) | ~96k PASS |

First-run self-review (recipe ccc_restomod69): run 1 needed fixes (5 cm too wide at the flares, splitter floating, grille
recess too shallow), run 3 **READY**. Master smooth gate first found 12 flipped faces where the body crease fades in at the
nose: the ring point snapped onto the crease folded the ring back on itself; the builder now skips a snap that would fold.
Perceptifx model gate: measured checks pass (PFX-M04 worst 2.9% unpainted after making the bumpers body colour, as on the
game car; black bumpers were 5.1%); the AI look review is advisory and runs in CI.

## Rebuild 2026-11-28: Edgar's reference photo

Edgar said the first v2 was wrong and gave a reference photo: a black widebody '69 fastback restomod ("Scorched" style) (kept in the project files, `style_refs/`, not in the repo).
Changes in `pony_g1.py`: SportsRoof greenhouse (windshield about 25 cm further forward, short side glass ending at y -0.72, wide
sail panels, the roof sweeping straight down to a short deck), a forward-leaning nose (`nose_lean`), tighter wheel arches, a narrower
greenhouse, a rounder, more tucked lower body and a deeper crease. Restomod: inner round lamps at the grille ends and the outer pair in the fender tips, no bumper bars, a deeper splitter with dive planes, a narrower body under wider flares, big rear-quarter scoops into the rear flares, a big hood scoop.
Full-detail master doubled to about 336k triangles (`--q=1.5 --qbody=1.7` defaults); the game LOD0 stays under 100k.

Gates on the rebuild (master and LOD0): size, outline (side about 0.92), smooth (0 folds), overlap and orphan PASS, self-review READY,
Perceptifx measured checks pass. The roof-line profile check against the game car now fails by design: the roof follows Edgar's photo,
not the game file. `{c}_v2_views.jpg`: four views of the rebuild; `{c}_game_vs_v2.jpg`: against the game file.

## Gap pass 2026-11-28
Fixes for the gaps listed after the reference rebuild: chrome-bucket headlamps (pony_headlamp: stepped chrome bucket lip, satin bowl, sealed-beam bulb and shield on the '70; dark projector with an inner LED halo ring on the restomod), lower and less slabby stance (SPECS drop / hc_add, tighter arches, NB 5-5.6 and wbot 0.105 tuck, deeper shoulder crease), and on the restomod bigger quarter scoops and fuller rear hips. The flat white headlamp discs in earlier sheets were partly a Cycles render artefact in look.py (faint-alpha BLEND lens); look.py now renders lamp lenses as clear glass. Side by side with Edgar's photo: restomod69_vs_reference.jpg. Gates as before: all pass except the game-car roof-line profile (by design) and the master triangle count (LOD rule; LOD0 passes).
