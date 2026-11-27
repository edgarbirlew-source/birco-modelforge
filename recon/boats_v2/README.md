# CCC boats v2: finish and detail pass (2026-11-27)

Edgar 2026-11-27: "the aircraft and boats are all pretty decent but might need just one dress over on the finishes and a little
extra detail to get them all 100%". This is that pass for the five Cross Country Chaos boats. Polish only: same blueprints
(`bp_*.json`, copied unchanged from car-game `assets/vehicles/boats/param/`), same size, layout and default colours.

| Boat | car-game slot | Workbench | v1 tris | v2 tris |
|---|---|---|---|---|
| Speedboat | 06_speedboat | `/workbench/?model=lib:ccc_speedboat` | 8,706 | 29,036 |
| Offshore Racer | 30_offshore_racer | `lib:ccc_offshore` | 6,928 | 26,064 |
| Wave Jet | 31_jet_ski | `lib:ccc_jetski` | 5,194 | 20,386 |
| River Gunboat | 32_river_gunboat | `lib:ccc_gunboat` | 8,550 | 37,742 |
| Swamp Airboat | 33_swamp_airboat | `lib:ccc_airboat` | 8,860 | 31,544 |

    pip install bpy==5.2.5
    python3 build_boat.py bp_speedboat.json out/speedboat.glb      # also bp_offshore, bp_jetski, bp_gunboat, bp_airboat
    python3 render_views.py out/speedboat.glb out/speedboat 24

## What changed (all boats)
- Hull: 110 stations and more points round each section (v1: 46, facets showed on the bow); boot stripe and rub rail sampled 140 times (v1 stripe broke into dashes on the gunboat bow).
- Paint: clear coat (`KHR_materials_clearcoat`, not required, the game ignores it and uses its own paint shader by name).
- Glass: see-through tint (v1 glass was opaque black). Lenses slightly translucent and brighter.
- Nav lamps: housing proud of the hull, chrome reflector and bulb inside, lens set into the mouth (v1: flat coloured patches).
- Lofted pods (canopy, hood, seat, console, outboard cowls) resampled with Catmull-Rom so they have no lengthwise facets.
- Seats: rounded cushions, seams on benches, piping, satin pedestal. Outboards: moulded cowl, cowl band, tilt rams, steering arm.
- `clean_mesh()`: zero-area faces dropped, caps beauty-triangulated, long sliver edges split (Perceptifx PFX-M01).
- Hardware per boat (`x_*` functions): see library.json summaries.

## Game rules checked
Every boat is one attached piece by car-game `tools/vehicles/check_attached.py` (v1 jet ski and airboat needed a mount
bracket from attach_fix; v2 needs none), under the 60k default `maxTris`, no node or material named wheel/window,
spinning parts keep `prop_*` / `rotor_radar`. Library kind `boat`: tools/models_check.py boat branch; Perceptifx runs its
`all` rules (clean mesh, AI look review); the car-only rules (4 wheels, paint over the whole body) do not apply to boats.

## Shipping
Not in the game. To ship after Edgar approves: copy `build_boat.py` over car-game `assets/vehicles/boats/param/build_boat.py`,
rebuild the five GLBs into `assets/vehicles/`, run test/attached_parts.js and test/class_models.js, give each boat a newer
`modelDate`, and merge with car-game `tools/merge-pr.sh`.
