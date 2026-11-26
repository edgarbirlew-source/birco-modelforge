# Self-review: '32 Hot Rod (ccc_hotrod_v4.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_hotrod.json`, type hotrod, size L 4.039 x W 1.975 x H 1.71 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | yes |  |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | yes |  |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | no | lamps look like plastic slabs (opaque lens, nothing behind it, or flat) (front lamp at x 0.0: lens is opaque (no transmission / not see-through); rear lamp at x -0.42: lens is opaque (no transmission / not see-through); rear lamp at x -0.41: lens is opaque (no transmission / not see-through); rear lamp at x -0.0: lens is opaque (no transmission / not see-through); rear lamp at x 0.42: lens is opaque (no transmission / not see-through); rear lamp at x 0.41: lens is opaq) |
| Front end has depth (recessed grille), not a flat moulded face | yes |  |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | no | toy-plastic finish (no clear coat on the paint, or crushed pure-black plastics) (3 crushed-black materials (wheel_well_satin, satin_black, rubber_tyre)) |
| Crisp body lines; shut lines end on something (no stubs in open paint) | yes |  |
| Glass reads as glass (not blacked out, not speckled, something behind it) | yes |  |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | no | a part is floating (not attached) (lamp_chrome/lamp_tail 15.4 mm off; lamp_chrome/lamp_tail 15.4 mm off; lamp_chrome 36.9 mm off; lamp_chrome 35.4 mm off) |
| Clean modelled surface (no scan wrinkles, no photo pixels) | yes |  |
| Colours and livery are the recipe default | yes |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | yes |  |
| Game file under 100k triangles | not yet (needed for the game only) | no game file under 100k triangles (master is 134440 triangles and no game LOD was given (build it with --q)) |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | PASS |
| VG02 one_skin_cab | PASS |
| VG03 windshield | PASS |
| VG04 attached | FAIL |
| VG05 glass_shade | PASS |
| VG06 interior | PASS |
| VG07 clean_skin | PASS |
| VG08 palette | PASS |
| VG09 legible | SKIP |
| VG10 seated | PASS |
| VG11 details | PASS |
| VG12 proportions | PASS |
| VG13 game_lod | FAIL (game release) |
| VG14 symmetry | PASS |
| VG15 laid_on_shade | PASS |
| VG18 crisp_lines | SKIP |
| VG19 lamp_build | FAIL |
| VG20 front_depth | PASS |
| VG21 finish | FAIL |
| VG22 line_ends | PASS |
| VG17 masters | PASS |

Warnings (do not block):
- VG04 attached: 3 hidden group(s) (interior, chassis, engine) do not touch the body: cabin 31.8 mm, cabin 22.1 mm, steering 73.0 mm
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show
- VG13 game_lod: FAIL (blocks the game release only)

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
