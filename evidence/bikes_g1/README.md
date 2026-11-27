# Bikes and trike v1 (2026-11-27)

Built by `recon/bikes/bike_g1.py`; checked by `recon/bikes/check.py` against the game's current files (car-game
`assets/vehicles/{dirt_bike,sport_bike,cruiser,trike}.glb`). Every check passes for all four (see `*_checks.json`).

- `*_game_vs_v1.jpg`: the game's file (top row) against the ModelForge build (bottom row), same views and lights.
- Axle centres sit exactly on the game's (wheel node origins); tyre radii within 1.4 cm (the game's knobbly dirt tyres sink
  1.2 cm into the ground at their axle height, ours sit on it).
- Not tested: the car-game loader itself (engine/ai3d/vehicle/check_glb.mjs) and in-game look. Not shipped to the game.
- No motorcycle type in `recipes/vehicles/types.json` yet, so the car self-review gates (VG01-VG22) were not run; they assume four wheels and a body shell.
