# '32 Hot Rod v4 in Cross Country Chaos (2026-11-26)

Edgar approved v4 in the Workbench on 2026-11-26: "Looks good put it in CCC and start the next vehicle."

## What the game gets

| file in car-game | build | triangles | sha256 (first 16) |
|---|---|---|---|
| assets/vehicles/hotrod.glb | `hr_g7.py out.glb --q=0.75` | 95,876 (body 71,908 + wheels 23,968) | c1804d5bdd4bf05d |
| assets/vehicles/hotrod_lo.glb | `hr_g7.py out.glb --q=0.55` | 71,626 | b0b8c41ecfc7cf00 |
| (approved master) host/public/models/data/ccc_hotrod_v4.glb | `hr_g7.py out.glb` (q=1.0) | 134,440 | 19c921d3f1dc2bda |

`--q` only changes how densely the same surfaces are sampled. A fresh q=1.0 build is byte-identical to the approved v4 file.

## How close the game file is to the approved master

Distance from 30,000 points on each game file to the v4 surface:

| file | median | p95 | p99 | max | bounding box |
|---|---|---|---|---|---|
| q=0.75 (LOD0) | 0.00 mm | 0.41 mm | 0.81 mm | 8.8 mm | identical |
| q=0.55 (Low) | 0.00 mm | 1.02 mm | 1.74 mm | 11.9 mm | identical |

## In game

- `hotrod_game_before_after.jpg`: old Rodin model (top) and v4 (bottom), Home Circuit, tools/ccc_captures.js.
- `blue_pair.jpg`: paint shop repaint to blue. Glass, chrome and engine keep their own colours.
- car-game test/rival_mix.js and test/glb.js pass.

## Rollback

The old game file is kept in car-game at assets/vehicles/hotrod/rollback/hotrod_rodin_2026-11-24.glb.

## Rights

Our own procedural Blender build: no scan, no textures, no photo pixels, no badges. It has the look of a 1932 Ford three-window coupe, so the car-game licence row stays REVIEW (not cleared), the same as the hot rod that was already live.
