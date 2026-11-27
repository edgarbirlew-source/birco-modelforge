# Sport side-by-side for Cross Country Chaos (2026-11-27): files for the game side

The buggy from the game logo, built in ModelForge (`recon/atv/sxs_g1.py`). It replaces the first quad (`evidence/atv_game`,
kept for rollback) after Edgar said it should be a side-by-side like the logo. Not shipped into car-game from here: the game
side drops these in and fits the weapons. Workbench: https://modelforge-web-production.up.railway.app/workbench/?model=lib:ccc_atv

| file | use | triangles | size |
|---|---|---|---|
| `sxs.glb` | full in-game file (same as the library master ccc_atv_v2.glb) | 29,968 | 3.29 x 1.66 x 1.79 m |
| `sxs_lo.glb` | lighter phone file (`--q=0.5`) | 21,968 | same |

Size is a real sport side-by-side (the first brief's 2.0 x 1.2 x 1.2 m was quad size). Frame: metres, Y up, nose -Z, ground
at y = 0. Both files are under the game's default `maxTris` (60k), so nothing gets merged.

## Nodes

| node | what | position (x, y, z) |
|---|---|---|
| `wheel_front_l`, `wheel_front_r` | front wheels, each its own node at the axle centre (spin about local x) | (-/+0.695, 0.400, -1.170) |
| `wheel_rear_l`, `wheel_rear_r` | rear wheels | (-/+0.690, 0.400, 1.170) |
| `body` | fenders, black hood and rear deck, doors, cage, seats, dash, steering, all lamps | |
| `chassis` | frame, racks, A-arms, coil-overs, engine, exhaust, bumpers, skid plate | |
| `mount_gun_front` | empty: gun mount, top of the hood rack's mount pad | (0, 1.026, -1.060) |
| `mount_missiles_rear` | empty: missile mount, top of the rear cargo rack's mount pad | (0, 1.081, 1.160) |
| `rider_seat` | empty: driver hip point (left seat) | (-0.330, 0.645, 0.170) |
| `passenger_seat` | empty: passenger hip point (right seat) | (0.330, 0.645, 0.170) |
| `rider_hand_l/r`, `rider_foot_l/r` | empties: steering wheel grips and pedals, for posing a driver | |

The steering wheel node is named `steering` (car-game spins any node with "wheel" in its name).

## Materials

- `paint_body`: the only paint layer (fenders, doors, roll cage, A-arms). Logo red by default.
- Never paint: `mech_*` (black hood/nose/deck, plastics, seats, frame, racks, gold skid and springs, engine, exhaust),
  `rubber_*`, `rim_*`, `chrome*`, `lamp_*`, `light_tail`, `glass` (dash gauge cover only).
- Lenses and the gauge glass are see-through by blended alpha. No textures; ambient occlusion is in the vertex colours.

## Checks

Perceptifx model gate (local run): clean mesh (0% stretched), paint/glass/tyres separate with 4 wheels, every body panel
takes paint, glass/tyres/lights never take paint. tools/models_check.py: car-game contract passes. Renders: views_full.jpg,
views_phone.jpg.

## Rights

Our own procedural Blender build: original design, the logo looked at for vehicle type and colours only, no scan, no textures,
no badges or logos.
