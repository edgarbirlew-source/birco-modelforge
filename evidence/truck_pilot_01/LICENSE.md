# truck_pilot_01: source and license record

| Asset | File | Source | License | Attribution |
|---|---|---|---|---|
| Base `base_truck_01` v1.0.0 | `base/base_truck_01.glb` | Derived by `engine/customize/prep_base.py` from BIRCO's in-house `evidence/f350_correction/c15/f350_candidate_C15.glb` (source sha256 in `base/base_truck_01.base.json`) | BIRCO-owned. No third-party mesh, no AI-generated mesh (docs/F350_C15.md: 0 parts tagged `ai`) | None required |
| Camper shell `camper_shell_01` | `base/accessories/camper_shell_01.glb` | Split from the same C15 file | BIRCO-owned | None |
| Roof light bar `roof_light_bar_01` | `accessories/roof_light_bar_01.glb` | Built procedurally by `engine/customize/build_light_bar.py` | BIRCO-owned | None |
| Lift kit `lift_kit_01` | (no mesh) | Transform-only accessory, `engine/customize/accessories/lift_kit_01.json` | BIRCO-owned | None |
| Decals (`4X4`, `DUALLY`) | inside the build GLBs | Blender's built-in 3D-text font, turned into mesh | Generic words, no marks. **Open item:** the built-in font's exact name and license were not recorded; confirm it, or switch to a font with a recorded OFL license, before release | None |
| Paint and rim colours | recipe values | Hints read from owner photo A (`photo_guide/`); no photo pixels are stored in any model | Owner's photo, used as a colour reference only | None |

## Brand marks removed from the base (logged in `base/base_truck_01.base.json`)
Bed-side model-line lettering, chrome lettering set, fender model-number badges, door engine badge discs, grille top-bar lettering, the grille oval, its surround and script (10 parts). Test `no_brand_mark_parts` checks every build.

## Remaining legal risk (not cleared by this pilot)
The base is shaped after a 2011-16 Ford F-350 Super Duty (Edgar's truck). With every mark removed, the overall look may still be recognizable (trade dress). Clearing vehicle likeness is a separate question for the existing branded-IP release rule before any store release. Nothing here was published to the game.
