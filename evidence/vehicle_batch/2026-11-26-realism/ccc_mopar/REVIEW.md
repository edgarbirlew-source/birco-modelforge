# Self-review: '70 Muscle Coupe (ccc_mopar.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_mopar.json`, type coupe, size L 4.9 x W 2.088 x H 1.365 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | yes |  |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | details are missing (missing: head lamps, mirrors, grille, four wheels, interior); no interior behind the glass (0% of looks through the glass see an interior) |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | no | lamps look like plastic slabs (opaque lens, nothing behind it, or flat) (rear lamp at x -0.64: lens is opaque (no transmission / not see-through), nothing behind the lens (no reflector, bulb or chrome bowl)) |
| Front end has depth (recessed grille), not a flat moulded face | no | grille is a flat slab (not recessed) (no grille part (name it grille*)) |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | no | toy-plastic finish (no clear coat on the paint, or crushed pure-black plastics) () |
| Crisp body lines; shut lines end on something (no stubs in open paint) | not checked |  |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | no interior behind the glass (0% of looks through the glass see an interior); windshield is not square / level (fills 0.592 of its box, top/bottom width 2.217, symmetry 0.865) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | no | surface is wrinkled or uses photo pixels (1 textures, 35% wrinkled paint edges) |
| Colours and livery are the recipe default | not checked |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | no | left and right sides do not match (q_wheel_rear_l/q_wheel_rear_r off 0.0426 m) |
| Game file under 100k triangles | yes |  |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | PASS |
| VG02 one_skin_cab | PASS |
| VG03 windshield | FAIL |
| VG04 attached | PASS |
| VG05 glass_shade | PASS |
| VG06 interior | FAIL |
| VG07 clean_skin | FAIL |
| VG08 palette | SKIP |
| VG09 legible | SKIP |
| VG10 seated | SKIP |
| VG11 details | FAIL |
| VG12 proportions | PASS |
| VG13 game_lod | PASS (game release) |
| VG14 symmetry | FAIL |
| VG15 laid_on_shade | SKIP |
| VG18 crisp_lines | SKIP |
| VG19 lamp_build | FAIL |
| VG20 front_depth | FAIL |
| VG21 finish | FAIL |
| VG22 line_ends | SKIP |
| VG17 masters | PASS |

Warnings (do not block):
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
