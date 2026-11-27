# Motorcycles and trike (bike_g1)

Procedural Blender builds of the four Cross Country Chaos two- and three-wheelers, the hot rod / muscle coupe v2 way:
crisp lofted panels, real separate parts, see-through lamps from the lamp kit, baked ambient occlusion, no textures, no photo
pixels, no badges. Same vehicles as the game's catalog builds (car-game `tools/vehicles/catalog/v_*.py`); nothing redesigned.
Needs `pip install bpy scipy`.

| `--bike=` | library id | game slot / file | triangles (body + wheels) |
|---|---|---|---|
| `dirt` | `ccc_dirt_bike` Trail Dirt Bike | `50_dirt_bike` / `dirt_bike.glb` | 21,728 + 2 x 2,844 |
| `sport` | `ccc_street_rocket` Street Rocket | `51_sport_bike` / `sport_bike.glb` | 26,830 + 2,990 + 2,558 |
| `cruiser` | `ccc_vtwin_cruiser` V-Twin Cruiser | `52_cruiser_bike` / `cruiser.glb` | 29,094 + 3,280 + 3,064 |
| `trike` | `ccc_trike` Trike | `53_trike` / `trike.glb` | 25,410 + 3,280 + 2 x 2,274 |

    python3 recon/bikes/bike_g1.py out.glb --bike=dirt [--q=1.0] [--noao]     # deterministic: same code, same bytes
    python3 recon/bikes/check.py out.glb <car-game>/assets/vehicles/dirt_bike.glb checks.json
    python3 recon/bikes/compare.py <car-game>/assets/vehicles/dirt_bike.glb out.glb sheet.jpg   # game (top) vs build (bottom)

All four are under the game's own budgets (60,000 body, 7,000 per wheel), so one file serves the library and the game.

## Taken from the game (src/vehicles.js and the catalog builders)

Axle positions and tyre radii (`axles`), overall length `L`, the paint colours (`paint.main`, second colour, trim), and the
rider pose and colours. `check.py` holds the build to the game: axle centres and tyre radii within 1.5 cm, length within 5 cm.

## Shape (bikekit.py)

- `crisp_loft(stations, profile)`: a body lofted along y through (zc, half width, half depth below, half depth above) stations;
  the profile's corner points run the whole length as crisp feature lines (tank knee and shoulder creases, fairing edges, the
  trike tub's shoulder). Profiles: `tank`, `fairing`, `seat`, `slab`.
- `arc_shell`: a channel-section fender swept round a wheel (crown, crisp edges, skirts); `prism`: chamfered flat plates
  (shrouds, side panels, frame spars, swingarms, cases).
- Wheels: `tyre` (street, knobby, fat, car), `wire_wheel` (laced, crossed spokes), `cast_wheel` (split spokes), `dish_wheel`
  (trike rear, lug nuts), `disc` + `caliper` (the caliper is a chassis part so it does not spin).
- `finned_cylinder` for the V-twin, `fork_leg`, `mirror`, `grip`, and `rider` (two-bone arms and legs from the game's pose).

## Game contract

Metres, Y up, nose -Z. Wheel nodes keep the game's names: `wheel_F`, `wheel_R` (trike `wheel_RL`, `wheel_RR`), each at its axle.
Groups `body`, `chassis`, `rider_group`. Empties `rider_seat`, `rider_hand_l/r`, `rider_foot_l/r`, `mount_gun_front`,
`mount_missiles_rear` (trike also `mount_missiles_rear_l/r` on the wings). Only `paint_body` takes the paint shop; second
colours are `plastic_white`, `livery_white`, `pinstripe_gold` (never named paint). No clear coat. No node but the wheels has
"wheel" in its name; no "window" materials.
