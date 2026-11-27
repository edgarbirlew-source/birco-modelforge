# Sport side-by-side for Cross Country Chaos (v4, 2026-11-27): files for the game side

The buggy from the game logo, built in ModelForge (`recon/atv/sxs_g3.py`), reworked into a bigger, bulkier Baja / military side-by-side
(boxy slab panels, square fenders, heavy cage and bumpers, winch, snorkel, cargo bed with jerry cans, tailgate spare) after Edgar asked for
a "bigger girthier off-road Baja look". The first quad (`evidence/atv_game`), v2 and v3 (library archive `ccc_atv_v2`, `ccc_atv_v3`) are kept for rollback. Not shipped into car-game from here: the game
side drops these in and fits the weapons. Workbench: https://modelforge-web-production.up.railway.app/workbench/?model=lib:ccc_atv

| file | use | triangles | size |
|---|---|---|---|
| `sxs.glb` | full in-game file (same as the library master ccc_atv_v4.glb) | 29,986 | 4.63 x 2.60 x 2.30 m (L x W x H) |
| `sxs_lo.glb` | lighter phone file (`--q=0.5`) | 23,404 | same |

Size is a big military-style side-by-side (42-inch tyres, 2.6 m wide; the first brief's 2.0 x 1.2 x 1.2 m was quad size). Frame: metres, Y up, nose -Z, ground
at y = 0. Both files are under the game's default `maxTris` (60k), so nothing gets merged.

## Nodes

| node | what | position (x, y, z) |
|---|---|---|
| `wheel_front_l`, `wheel_front_r` | front wheels, each its own node at the axle centre (spin about local x) | (-/+1.040, 0.520, -1.400) |
| `wheel_rear_l`, `wheel_rear_r` | rear wheels | (-/+1.040, 0.520, 1.400) |
| `body` | nose, black hood, fenders, slab sides, side armour, cargo bed, grille, snorkel, cage and roof, light bar, seats, dash, steering, all lamps | |
| `chassis` | frame and rock sliders, racks, jerry cans, A-arms, coil-overs and bypass shocks, engine, exhaust, bumpers, winch, skid plate, spare tyre | |
| `mount_gun_front` | empty: gun mount, top of the hood rack's mount pad | (0, 1.347, -1.320) |
| `mount_missiles_rear` | empty: missile mount, top of the rear cargo rack's mount pad | (0, 1.377, 1.480) |
| `rider_seat` | empty: driver hip point (left seat) | (-0.340, 0.825, 0.170) |
| `passenger_seat` | empty: passenger hip point (right seat) | (0.340, 0.825, 0.170) |
| `rider_hand_l/r`, `rider_foot_l/r` | empties: steering wheel grips and pedals, for posing a driver | |

The steering wheel node is `steering` and the spare is `spare_tyre` (car-game spins any node with "wheel" in its name).

## Materials

- `paint_body`: the only paint layer (nose, front fenders, slab body sides, cage, roof panel, arms). Logo red by default.
- Never paint: `mech_*` (black hood/nose/deck, plastics, seats, frame, racks, gold skid and springs, engine, exhaust),
  `rubber_*`, `rim_*`, `chrome*`, `lamp_*`, `light_tail`, `glass` (dash gauge cover only).
- Lenses and the gauge glass are see-through by blended alpha. No textures; ambient occlusion is in the vertex colours.

## Checks

Perceptifx model gate (local run): clean mesh (0% stretched), paint/glass/tyres separate with 4 wheels, every body panel
takes paint, glass/tyres/lights never take paint. tools/models_check.py: car-game contract passes. Renders: views_full.jpg,
views_phone.jpg.

## Rights

Our own procedural Blender build: original design, the logo and Edgar's race-UTV photos and request looked at for type, stance and colour only, no scan, no textures,
no badges or logos.
