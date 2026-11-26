# Self-review: School Bus (ccc_school_bus.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_school_bus.json`, type bus, size L 10.492 x W 3.243 x H 3.789 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | no | proportions don't match the vehicle type (h_over_l 0.361 not in [0.24, 0.36], w_over_l 0.309 not in [0.18, 0.27], wb_over_l 0.721 not in [0.45, 0.65]); cab looks like a separate shell set on the body ([] above the belt; overhang 0.065 m) |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | details are missing (missing: head lamps, mirrors, door, four wheels, interior); no interior behind the glass (0% of looks through the glass see an interior) |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | no | lamps look like plastic slabs (opaque lens, nothing behind it, or flat) (rear lamp at x -1.4: lens is opaque (no transmission / not see-through), nothing behind the lens (no reflector, bulb or chrome bowl); front lamp at x -1.38: lens is opaque (no transmission / not see-through), nothing behind the lens (no reflector, bulb or chrome bowl); front lamp at x -1.32: lens is opaque (no transmission / not see-through), nothing behind the lens (no reflector, bulb or chrome b) |
| Front end has depth (recessed grille), not a flat moulded face | no | grille is a flat slab (not recessed) (no grille part (name it grille*)) |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | no | toy-plastic finish (no clear coat on the paint, or crushed pure-black plastics) () |
| Crisp body lines; shut lines end on something (no stubs in open paint) | yes |  |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | no interior behind the glass (0% of looks through the glass see an interior); windshield is not square / level (fills 0.531 of its box, top/bottom width 24.8, symmetry 0.895) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | no | surface is wrinkled or uses photo pixels (1 textures, 43% wrinkled paint edges) |
| Colours and livery are the recipe default | no | colours are not the default livery (paint_body: [255.0, 255.0, 255.0] want [247, 181, 0]) |
| Text and badges readable on a phone | not checked |  |
| Left and right match | yes |  |
| Game file under 100k triangles | yes |  |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | PASS |
| VG02 one_skin_cab | FAIL |
| VG03 windshield | FAIL |
| VG04 attached | PASS |
| VG05 glass_shade | PASS |
| VG06 interior | FAIL |
| VG07 clean_skin | FAIL |
| VG08 palette | FAIL |
| VG09 legible | SKIP |
| VG10 seated | SKIP |
| VG11 details | FAIL |
| VG12 proportions | FAIL |
| VG13 game_lod | PASS (game release) |
| VG14 symmetry | PASS |
| VG15 laid_on_shade | SKIP |
| VG18 crisp_lines | PASS |
| VG19 lamp_build | FAIL |
| VG20 front_depth | FAIL |
| VG21 finish | FAIL |
| VG22 line_ends | SKIP |
| VG17 masters | PASS |

Warnings (do not block):
- VG04 attached: 6 hidden group(s) (interior, chassis, engine) do not touch the body: q_body 15.6 mm, q_body 10.6 mm, q_body 10.3 mm, q_body 12.3 mm, q_body 73.3 mm
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
