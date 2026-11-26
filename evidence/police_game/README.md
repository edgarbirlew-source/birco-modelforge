# Police Interceptor v4 in Cross Country Chaos (2026-11-26)

Edgar approved v4 in the Workbench on 2026-11-26: "Looks good. Send it to the game." (car-game PR #294)

| file in car-game | build | triangles | sha256 (first 16) |
|---|---|---|---|
| assets/vehicles/police.glb | `sedan_g1.py out.glb` (default SEDAN_Q 0.68) = the approved v4 file, byte-identical | 96,993 | 12d80f8f789557f9 |
| assets/vehicles/police_lo.glb | `SEDAN_Q=0.5 sedan_g1.py out.glb` (light model for rivals) | 75,392 | bab5b7d36250a3bd |

A fresh default build is byte-identical to host/public/models/data/ccc_police_v4.glb.

Low model vs v4 (30,000 points): median 0.12 mm, p95 0.81 mm, p99 1.52 mm, max 7.4 mm; same bounding box within 1 cm.

Game changes: vehicles.js 07_police_car modelLo + maxTris 80000, default paint black 0x0e0e10; glb.js treats materials named
*livery* as fixed colour (not repaint paint), so the white doors and roof, POLICE lettering and gold star survive a repaint.
Old Rodin police car kept at car-game assets/vehicles/police/rollback/police_rodin_2026-11-24.glb.

`police_game_before_after.jpg`: tools/ccc_captures.js on Home Circuit: old model (top), v4 (middle), paint shop repaint to
blue (bottom). car-game test/glb.js, test/rival_mix.js, test/smoke.js pass.

Rights: our own procedural build, no scan, textures or photo pixels; generic POLICE lettering (DejaVu Sans Bold outlines) and a
generic star. The car-game licence row stays REVIEW (not cleared); the name "Police Interceptor" may be a Ford mark.
