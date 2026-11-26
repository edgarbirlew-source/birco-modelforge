# Self-review: Monster Truck (ccc_monster_v3.glb)

**Verdict: NEEDS FIXES** (not shown to Edgar until fixed)

Recipe `recipes/vehicles/ccc_monster.json`, type monster_truck, size L 5.03 x W 3.254 x H 2.421 m (body + wheels).

| Checklist | Answer | Why |
|---|---|---|
| Looks like the real vehicle type (shape, stance, cab) | no | size is off the spec (height 2.421 m vs 2.606) |
| Details a real one has are there (lamps, mirrors, grille, kit, interior) | no | no interior behind the glass (0% of looks through the glass see an interior) |
| Lamps are real lamps (see-through lens, reflector, depth), not white slabs or stickers | no | lamps look like plastic slabs (opaque lens, nothing behind it, or flat) (front lamp at x -0.62: lens is opaque (no transmission / not see-through), flat: 1.2 cm deep, need 4.0 cm; front lamp at x 0.62: lens is opaque (no transmission / not see-through), flat: 1.2 cm deep, need 4.0 cm; front lamp at x -0.62: lens is opaque (no transmission / not see-through), nothing behind the lens (no reflector, bulb or chrome bowl); front lamp at x -0.36: lens is opaque (no transmiss) |
| Front end has depth (recessed grille), not a flat moulded face | no | grille is a flat slab (not recessed) (grille 2.9 cm deep) |
| Real-car finish, not moulded toy plastic (clear-coated paint, no crushed blacks) | no | toy-plastic finish (no clear coat on the paint, or crushed pure-black plastics) (no clear coat: paint_body; 10 crushed-black materials (mech_bed_liner_satin, wheel_well_satin, chassis_mech, satin_black)) |
| Crisp body lines; shut lines end on something (no stubs in open paint) | no | a shut line stops in open paint (black stub) (8 line ends in open paint, e.g. shut_lines at [-0.86, 0.9, 2.01]) |
| Glass reads as glass (not blacked out, not speckled, something behind it) | no | no interior behind the glass (0% of looks through the glass see an interior) |
| Every part is attached and seated (no floating mirrors, no sunk accessories) | yes |  |
| Clean modelled surface (no scan wrinkles, no photo pixels) | yes |  |
| Colours and livery are the recipe default | not checked |  |
| Text and badges readable on a phone | not checked |  |
| Left and right match | yes |  |
| Game file under 100k triangles | not yet (needed for the game only) | no game file under 100k triangles (master is 121226 triangles and no game LOD was given (build it with --q)) |
| Workbench serves this exact file; approved masters untouched | yes |  |

| Gate | Result |
|---|---|
| VG01 size | FAIL |
| VG02 one_skin_cab | PASS |
| VG03 windshield | PASS |
| VG04 attached | PASS |
| VG05 glass_shade | PASS |
| VG06 interior | FAIL |
| VG07 clean_skin | PASS |
| VG08 palette | SKIP |
| VG09 legible | SKIP |
| VG10 seated | PASS |
| VG11 details | PASS |
| VG12 proportions | PASS |
| VG13 game_lod | FAIL (game release) |
| VG14 symmetry | PASS |
| VG15 laid_on_shade | PASS |
| VG18 crisp_lines | PASS |
| VG19 lamp_build | FAIL |
| VG20 front_depth | FAIL |
| VG21 finish | FAIL |
| VG22 line_ends | FAIL |
| VG17 masters | PASS |

Warnings (do not block):
- VG05 glass_shade: glass is opaque (alpha 1): fine for the game, but nothing behind it will ever show
- VG13 game_lod: FAIL (blocks the game release only)

![phone views](phone_views.jpg)

Still needs a person: the look review (does it look like the real vehicle to Edgar and Tom). The gates only stop known mistakes.
