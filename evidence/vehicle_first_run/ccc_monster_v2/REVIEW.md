# Self-review: Monster Truck (ccc_monster_v2.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_monster.json`, type monster_truck, size L 5.03 x W 3.254 x H 2.458 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | no | size is off the spec (height 2.458 m vs 2.606) |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | no interior behind the glass (0% of looks through the glass see an interior) |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | no interior behind the glass (0% of looks through the glass see an interior) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | no | a part is floating (not attached) (bumper_brackets/bumper_step/bumpers/plate 19.4 mm off; shock_springs 16.4 mm off; shock_springs 16.4 mm off; shock_springs 15.8 mm off); an accessory or mounted part is not seated on the body (mirror_r_glass gap 71.6 mm sunk 0.0) |
| Clean modelled surface (no scan wrinkles, no photo pixels) | yes |  |
| Colours and livery are the recipe default | not checked |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | no | left and right sides do not match (mirror_l/mirror_r off 0.0872 m) |
| Game file under 100k triangles | not yet (needed for the game only) | no game file under 100k triangles (master is 117494 triangles and no game LOD was given (build it with --q)) |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | FAIL |
| VG02 one_skin_cab | PASS |
| VG03 windshield | PASS |
| VG04 attached | FAIL |
| VG05 glass_shade | PASS |
| VG06 interior | FAIL |
| VG07 clean_skin | PASS |
| VG08 palette | SKIP |
| VG09 legible | SKIP |
| VG10 seated | FAIL |
| VG11 details | PASS |
| VG12 proportions | PASS |
| VG13 game_lod | FAIL (game release) |
| VG14 symmetry | FAIL |
| VG15 laid_on_shade | PASS |
| VG17 masters | PASS |

Warnings (do not block):
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show
- VG13 game_lod: FAIL (blocks the game release only)

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
