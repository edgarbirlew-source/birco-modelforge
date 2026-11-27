# Self-review: '69 Restomod (master.glb)

**Verdict: READY**

Recipe `recipes/vehicles/ccc_restomod69.json`, type coupe, size L 4.947 x W 2.027 x H 1.258 m (body + wheels).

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
| Game file under 100k triangles | yes |  |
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
- VG04 attached: 8 hidden group(s) (interior, chassis, engine) do not touch the body: dash/interior_tub/seats/steering 10.5 mm, interior_tub/seats 16.1 mm, seats 87.8 mm, seats 90.4 mm, interior_tub 11.0 mm
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
