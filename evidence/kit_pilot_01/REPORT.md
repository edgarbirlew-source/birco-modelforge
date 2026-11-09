# Truck kit pilot 01: pass/fail report (for independent review)

**What this is:** a customizable heavy-duty dually truck pilot built on a licensed-base workflow. **What it is not:** a certified F-350
replica. It is **not** measured against, and does **not** pass, the F-350 / GT40 accuracy gates (R1 size, outline/region gates). The
base is **evaluation-only** with unverified provenance (`library/bases/hd_dually_eval_01/SOURCE.md`). **Nothing is published to the game** (R6).

Reproduce everything: `python tests/kit_test.py` (16 checks) and
`python engine/kit/assemble.py build kit/recipes/pilot_hd_dually_black_01.json out.glb report.json`.

## Pass/fail

| # | Requirement | Result | Evidence |
|---|---|---|---|
| 1 | Base body kept; separate wheels, materials, named mounts | **PASS** | base.glb: 9 body/axle nodes + `wheel_FL/FR/RL/RR`; 11 own materials; mounts `mount_roof`, `mount_bumper_front`, `mount_bed`, `mount_hitch`, `mount_hub_*`, `mount_suspension_F/R`. Every base node hash-identical in every build (`base_unchanged`). |
| 1a | Brand parts removed and logged | **PASS** | `base.json` `removed`: police lettering, Ford oval, plates, "F-350 SUPER DUTY" badges. No brand words in node/material names (test). |
| 2 | Paint scheme + clean decals, no photo shadows | **PASS** | Flat clearcoat paint, 0 textures in file. Decals are vector geometry ("4X4", "HEAVY DUTY"), max 0.1 mm off the paint, stretch 1.006. |
| 3a | Removable roof light bar | **PASS** | Bar removed: node gone, every other node unchanged (hash). Feet rest on the roof (no floating/clipping check). `sheet_lightbar_on_off.jpg` |
| 3b | Adjustable lift/wheel setup | **PASS** | Stock / 4 in / 6 in lift, 33/35/37 in tyres, wheel spacers. Ride height measured = expected (12.98 cm body rise for 6 in lift with 35 in tyres). |
| 3c | Wheel clearance with steering ±25° and 3 in bump (limit 15 mm) | **PASS (pilot)** | Worst 23.5 mm, rear-right dual vs frame. Front: 26.6 / 30.3 mm at full lock + bump. Game steers about 23°. |
| 3d | Check catches a bad fit | **PASS** | 4 in lift, 35 in tyres, no spacers: FAIL at 3.5 mm (rear-right dual vs frame), as expected. |
| 3e | Collision | **PARTIAL** | Overall bounds and per-accessory box proxies are written (height 2.33 m with bar, ground clearance 0.56 m). The game has no collision-node support yet, so these are not used in play. |
| 4 | Recipe save, reload, export to game-ready GLB | **PASS** | Recipe embedded in the GLB (`asset.extras.recipe`); same recipe gives the byte-identical file; GLB -> stored recipe -> GLB gives the same sha256; committed pilot GLB rebuilds exactly. Configurator page saves/loads the same recipe JSON. |
| 4a | Game loader accepts it | **PASS (read-only)** | car-game's own `parseGLB` + `fitModel` run read-only (`game_check_*.json`): no required extensions, 0 textures, 1 paint primitive. |
| 5 | Report | this file | |
| - | Unmodified base passes wheel clearance | **FAIL** | Stock base: front-right tyre 2.8 mm from body shell at 10° steer with bump. The pilot passes only because the lift raises the body. Base defect. |
| - | Size vs published 2013 F-350 DRW crew cab spec | **NOT A PASS** | L -0.02 %, W (body shell) +5.0 %, H +2.8 %, WB +2.4 %. Fails R1-style size tolerance; acceptable for a pilot only. |

## Model quality and game performance (pilot recipe)

| Metric | Value | Game limit |
|---|---|---|
| File size | 2,305,424 bytes (2.3 MB) | 15 MB |
| Textures / images | 0 / 0 | 1 texture on the body |
| Game body (all non-wheel nodes merged) | 59,514 triangles | 60,000 |
| Wheels | 2,880 front, 5,760 rear duals | 7,000 each |
| Total LOD0 | 76,794 triangles | R8: < 100,000 |
| glTF meshes / primitives / materials | 16 / 35 / 16 | - |
| Draw calls in game (estimate) | 5 (1 merged body + 4 wheels) | - |
| Rescale applied by the game | x1.0122 (game spec L 6.76 m vs base 6.68 m) | - |

Source model was 701k triangles with 76k per wheel; the body was decimated to budget (paint shell weighted highest) and the wheels were
replaced with BIRCO parametric dually wheels.

## Known base defects
- Mirrors are flat cards; there is no side glass; a small hole remains in the shell near the old fender badge.
- Stock wheel clearance fails (above). Rear inner duals sit about 3.5 mm from the frame without spacers.
- Ford trade dress (grille, body shape) remains. 2008-10 front, not 2013.
- Size off spec as above.

## Missing work to attach parts in the actual game (car-game)
1. **Mounts:** the loader ignores `mount_*` nodes; it needs to read them and attach accessory GLBs at runtime.
2. **Accessories as separate parts:** the loader merges every non-wheel node into one body, so a bar cannot be toggled in game; it needs
   per-part nodes or a rebuild from the recipe at garage time.
3. **Lift kit:** in `parts.js` the lift is stats only; it must move the body visually and change suspension geometry and wheel size.
4. **Collision:** no `col_*` / proxy support; tall accessories (bar at 2.33 m) do not change the collision shape.
5. **Decals:** alpha is ignored; vector-geometry decals work today, texture decals would not.
6. **Spec length:** `vehicles.js` uses L 6.76 m (2023 figure) for '20_edgars_f350'; the 2013 spec is 6.68 m.
7. **Release:** nothing ships until Tom verifies and Edgar approves (R6), and a shippable base exists (see shortlist).

## Files
- Screenshots: `sheet_base_vs_pilot.jpg`, `sheet_lightbar_on_off.jpg`, `sheet_wheels_fit.jpg`, `pilot_*.jpg`, `configurator_page.png`, `configurator_phone.png`
- GLBs: `pilot_hd_dually_black_01.glb` and three variants; checks `checks_*.json`; game loader `game_check_*.json`; tests `tests.json`
- Records: `library/bases/hd_dually_eval_01/SOURCE.md`, `library/bases/SHORTLIST_F350_CREWCAB_DRW.md`, `docs/KIT_PIPELINE.md`
