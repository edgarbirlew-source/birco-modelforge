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
| triangles | 336,864 (master, doubled 2026-11-28 at Edgar's ask: `--q=1.5 --qbody=1.7` defaults) | ~98k PASS |

First-run self-review (engine/vehicle, recipe ccc_fastback70): run 1 failed VG19 (side markers were flat lenses) and VG21
(hood panel black too dark), run 2 failed VG19 (sport lamps 3.6 cm deep, need 4), run 3 **READY**. Perceptifx model gate:
measured checks pass (PFX-M04 worst 2.3% unpainted after dropping a chin spoiler the game car does not have); the AI look
review is advisory and runs in CI.

## Rebuild 2026-11-28: Edgar's reference photo

Edgar said the first v2 was wrong and gave a reference photo: an orange 1970 Mach 1 Twister Special (kept in the project files, `style_refs/`, not in the repo).
Changes in `pony_g1.py`: SportsRoof greenhouse (windshield about 25 cm further forward, short side glass ending at y -0.72, wide
sail panels, the roof sweeping straight down to a short deck), a forward-leaning nose (`nose_lean`), tighter wheel arches, a narrower
greenhouse, a rounder, more tucked lower body and a deeper crease. Fastback: Magnum-style chrome wheels, slotted fender-tip vents, black rocker band with a bright moulding, no rear slats, shaker and hood panel moved forward with the hood.
Full-detail master doubled to about 336k triangles (`--q=1.5 --qbody=1.7` defaults); the game LOD0 stays under 100k.

Gates on the rebuild (master and LOD0): size, outline (side about 0.92), smooth (0 folds), overlap and orphan PASS, self-review READY,
Perceptifx measured checks pass. The roof-line profile check against the game car now fails by design: the roof follows Edgar's photo,
not the game file. `{c}_v2_views.jpg`: four views of the rebuild; `{c}_game_vs_v2.jpg`: against the game file.

## Gap pass 2026-11-28
Fixes for the gaps listed after the reference rebuild: chrome-bucket headlamps (pony_headlamp: stepped chrome bucket lip, satin bowl, sealed-beam bulb and shield on the '70; dark projector with an inner LED halo ring on the restomod), lower and less slabby stance (SPECS drop / hc_add, tighter arches, NB 5-5.6 and wbot 0.105 tuck, deeper shoulder crease), and on the restomod bigger quarter scoops and fuller rear hips. The flat white headlamp discs in earlier sheets were partly a Cycles render artefact in look.py (faint-alpha BLEND lens); look.py now renders lamp lenses as clear glass. Side by side with Edgar's photo: fastback70_vs_reference.jpg. Gates as before: all pass except the game-car roof-line profile (by design) and the master triangle count (LOD rule; LOD0 passes).
