# Self-review: Fifties Cruiser (ccc_chevy_v3.glb)

**Verdict: READY**

Recipe `recipes/vehicles/ccc_chevy.json`, type sedan, size L 4.979 x W 2.082 x H 1.678 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | yes |  |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | yes |  |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | yes |  |
| Front end has depth (recessed grille), not a flat moulded face | yes |  |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | yes |  |
| Crisp body lines; shut lines end on something (no stubs in open paint) | yes |  |
| Glass reads as glass (not blacked out, not speckled, something behind it) | yes |  |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | yes |  |
| Colours and livery are the recipe default | yes |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | yes |  |
| Game file under 100k triangles | not yet (needed for the game only) | no game file under 100k triangles (master is 164677 triangles and no game LOD was given (build it with --q)) |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | PASS |
| VG02 one_skin_cab | PASS |
| VG03 windshield | PASS |
| VG04 attached | PASS |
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
| VG19 lamp_build | PASS |
| VG20 front_depth | PASS |
| VG21 finish | PASS |
| VG22 line_ends | PASS |
| VG17 masters | PASS |

Warnings (do not block):
- VG04 attached: 6 hidden group(s) (interior, chassis, engine) do not touch the body: interior_steering/interior_trim 30.3 mm, interior_headliner 21.3 mm, interior_seats 95.0 mm, interior_seats 65.8 mm, exhaust 17.1 mm
- VG13 game_lod: FAIL (blocks the game release only)

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
