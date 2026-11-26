# Self-review: Fifties Cruiser (ccc_chevy.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_chevy.json`, type sedan, size L 5.0 x W 2.056 x H 1.688 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | yes |  |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | details are missing (missing: head lamps, tail lamps, mirrors, grille, plate, door handles, four wheels, interior); no interior behind the glass (0% of looks through the glass see an interior) |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | no | lamps look like plastic slabs (opaque lens, nothing behind it, or flat) (no front or rear lamps found) |
| Front end has depth (recessed grille), not a flat moulded face | no | grille is a flat slab (not recessed) (no grille part (name it grille*)) |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | no | toy-plastic finish (no clear coat on the paint, or crushed pure-black plastics) () |
| Crisp body lines; shut lines end on something (no stubs in open paint) | not checked |  |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | no interior behind the glass (0% of looks through the glass see an interior); windshield is not square / level (fills 0.655 of its box, top/bottom width 28.25, symmetry 0.736) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | no | surface is wrinkled or uses photo pixels (1 textures, 40% wrinkled paint edges) |
| Colours and livery are the recipe default | not checked |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | yes |  |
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
| VG14 symmetry | PASS |
| VG15 laid_on_shade | SKIP |
| VG18 crisp_lines | SKIP |
| VG19 lamp_build | FAIL |
| VG20 front_depth | FAIL |
| VG21 finish | FAIL |
| VG22 line_ends | SKIP |
| VG17 masters | PASS |

Warnings (do not block):
- VG04 attached: 8 hidden group(s) (interior, chassis, engine) do not touch the body: q_body 51.1 mm, q_body 56.2 mm, q_body 44.3 mm, q_body 57.5 mm, q_body 43.6 mm
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
