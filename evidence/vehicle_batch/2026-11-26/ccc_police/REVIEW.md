# Self-review: Police Interceptor (ccc_police_v4.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_police.json`, type sedan, size L 5.057 x W 1.833 x H 1.616 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | yes |  |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | details are missing (missing: interior); no interior behind the glass (0% of looks through the glass see an interior) |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | glass or livery is speckled / darkened by the shade bake (kit_livery_doors 21% dark, kit_livery_roof 15% dark); no interior behind the glass (0% of looks through the glass see an interior) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | yes |  |
| Colours and livery are the recipe default | yes |  |
| Text and badges readable on a phone | yes |  |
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
| VG09 legible | PASS |
| VG10 seated | PASS |
| VG11 details | FAIL |
| VG12 proportions | PASS |
| VG13 game_lod | PASS (game release) |
| VG14 symmetry | PASS |
| VG15 laid_on_shade | FAIL |
| VG17 masters | PASS |

Warnings (do not block):
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
