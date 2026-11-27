# Sport ATV for Cross Country Chaos (v1, 2026-11-27): files for the game side

**Superseded 2026-11-27** by the side-by-side in `evidence/sxs_game` (Edgar: it should be a SXS like the logo). Kept for rollback.

Built in ModelForge (recon/atv/atv_g1.py). Not shipped into car-game from here: the game side drops these in and fits the
weapons. Workbench: https://modelforge-web-production.up.railway.app/workbench/?model=lib:ccc_atv

| file | use | triangles | size |
|---|---|---|---|
| `atv.glb` | full in-game file (same as the library master ccc_atv_v1.glb) | 29,584 | 2.03 x 1.21 x 1.15 m |
| `atv_lo.glb` | lighter phone file (`--q=0.5`) | 18,212 | same |

Frame: metres, Y up, nose -Z, ground at y = 0. If the game's vehicle slot decimates above `maxTris` (default 60k), both files
are under it, so nothing gets merged.

## Nodes

| node | what | position (x, y, z) |
|---|---|---|
| `wheel_front_l`, `wheel_front_r` | front wheels, each its own node at the axle centre (spin about local x) | (-/+0.500, 0.320, -0.640) |
| `wheel_rear_l`, `wheel_rear_r` | rear wheels | (-/+0.475, 0.320, 0.640) |
| `body` | body panels (`body_front`, `body_rear`, `tank_cover`), seat, bars, hand guards, gauge, lamps | |
| `chassis` | frame, racks, A-arms, shocks, engine, exhaust, bumpers | |
| `mount_gun_front` | empty: gun mount, top of the front rack's mount pad | (0, 0.857, -0.770) |
| `mount_missiles_rear` | empty: missile mount, top of the rear rack's mount pad | (0, 0.877, 0.790) |
| `rider_seat` | empty: rider hip point on the seat top | (0, 0.875, 0.240) |
| `rider_hand_l/r`, `rider_foot_l/r` | empties: grips and footpegs, for posing a rider | |

## Materials

- `paint_body`: the only paint layer (body panels and hand guards). Racing yellow by default.
- Never paint: `mech_*` (black plastics, seat, frame, racks, suspension, engine, exhaust), `rubber_*`, `rim_black`,
  `polished_alu`, `chrome*`, `lamp_*`, `light_tail`, `glass` (gauge cover only).
- Lenses and the gauge glass are see-through by blended alpha. No textures; ambient occlusion is in the vertex colours.

## Checks

Perceptifx model gate (local run): clean mesh, paint/glass/tyres separate with 4 wheels, every body panel takes paint,
glass/tyres/lights never take paint. tools/models_check.py: car-game contract (body + four wheel_* nodes, paint_body, no
extensions the game does not load, under 15 MB). Renders: views_full.jpg, views_phone.jpg.

## Rights

Our own procedural Blender build: original design, no scan, no reference vehicle, no textures, no badges or logos.
