# Bikes and trike v1 (2026-11-27)

Built by `recon/bikes/bike_g1.py`; checked by `recon/bikes/check.py` against the game's current files (car-game
`assets/vehicles/{dirt_bike,sport_bike,cruiser,trike}.glb`). Every check passes for all four (see `*_checks.json`).

- `*_game_vs_v1.jpg`: the game's file (top row) against the ModelForge build (bottom row), same views and lights.
- Axle centres sit exactly on the game's (wheel node origins); tyre radii within 1.4 cm (the game's knobbly dirt tyres sink
  1.2 cm into the ground at their axle height, ours sit on it).
- Not tested: the car-game loader itself (engine/ai3d/vehicle/check_glb.mjs) and in-game look. Not shipped to the game.
- No motorcycle type in `recipes/vehicles/types.json` yet, so the car self-review gates (VG01-VG22) were not run; they assume four wheels and a body shell.

## v2: better riders and helmets (2026-11-27)

Edgar: "Motorcycles look good, but the people on the motorcycles need to be better, and the helmets need to be better."
Same bikes; the rider is rebuilt by `recon/bikes/riderkit.py` (was `bikekit.rider`). Same game pose and hook-up nodes.

- `riders_v1_vs_v2.jpg`: rider close-ups, v1 against v2, front 3/4 and side, all four.
- `*_v2_checks.json`: all checks pass again (axles, tyres, length, names, paint, budgets, PFX-M01 0). Body triangles with the
  rider 40-45k, under the game's 60k.
- Body: lofted torso with an S-curved spine, chest, waist and hips; arms and legs swept through the joints with shaped,
  slightly flat sections; gloves with palm, four curled fingers and a thumb round the real grip; boots with heel, toe box,
  sole and shaft. Gear per bike: MX kit (dirt), race leathers with hump, caps and sliders (sport), leather jacket and jeans
  (cruiser), touring jacket with panels (trike).
- Helmets: real chin bar and neck opening with a rubber roll; race and touring get a visor standing off the shell over a
  dark eye port (swept side edge, pivots, lift tab), vents; race adds a ducktail and side flash; MX gets the beak, peak,
  goggles and strap.
