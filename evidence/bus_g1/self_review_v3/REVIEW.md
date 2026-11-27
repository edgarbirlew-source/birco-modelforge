# Self-review: School Bus (ccc_school_bus_v3.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_school_bus.json`, type bus, size L 11.303 x W 3.267 x H 3.582 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | no | proportions don't match the vehicle type (w_over_l 0.289 not in [0.18, 0.27], wb_over_l 0.669 not in [0.45, 0.65]) |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | no interior behind the glass (10% of looks through the glass see an interior) |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | yes |  |
| Front end has depth (recessed grille), not a flat moulded face | yes |  |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | yes |  |
| Crisp body lines; shut lines end on something (no stubs in open paint) | yes |  |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | no interior behind the glass (10% of looks through the glass see an interior) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | yes |  |
| Colours and livery are the recipe default | yes |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | yes |  |
| Game file under 100k triangles | yes |  |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | PASS |
| VG02 one_skin_cab | PASS |
| VG03 windshield | PASS |
| VG04 attached | PASS |
| VG05 glass_shade | PASS |
| VG06 interior | FAIL |
| VG07 clean_skin | PASS |
| VG08 palette | PASS |
| VG09 legible | SKIP |
| VG10 seated | PASS |
| VG11 details | PASS |
| VG12 proportions | FAIL |
| VG13 game_lod | PASS (game release) |
| VG14 symmetry | PASS |
| VG15 laid_on_shade | PASS |
| VG18 crisp_lines | PASS |
| VG19 lamp_build | PASS |
| VG20 front_depth | PASS |
| VG21 finish | PASS |
| VG22 line_ends | PASS |
| VG17 masters | PASS |

Warnings (do not block):
- VG04 attached: 2 hidden group(s) (interior, chassis, engine) do not touch the body: dash 365.1 mm, dash 147.1 mm
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
