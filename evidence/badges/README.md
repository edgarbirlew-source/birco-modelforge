# Badge layer

Badges, emblems, logos, brand script, grille badges and license-plate text are nodes named `badge__<kind>__<original>`. The workbench Badges button shows or hides them. `python -m engine.vehicle.badges --game IN.glb OUT.glb` removes them, and the export fails if any remain (VG23 only checks that they are named as a layer; the game file must contain none).

POLICE lettering, SCHOOL BUS lettering, racing numbers and blank plates stay. They are the vehicle, not a maker's mark. Renames do not change the geometry buffer (MF-R002).

## ModelForge vehicles

| Vehicle | Badges found | What happened |
|---|---|---|
| Police Interceptor (v5 and v6) | Door star and its ring | Renamed `badge__emblem__kit_livery_star` and `badge__emblem__kit_livery_star_ring`. POLICE lettering stays. |
| Comet (v3.3 and v3.4) | Hood and deck "Comet" script, side letters, deck emblem | Renamed onto `badge__script__` and `badge__emblem__`. |
| Boss 429 v7 | "BOSS 429" fender script (`decal_boss429`) | Left in the live file. A rename would make Perceptifx re-check it, and it already fails the mesh and paint rules (450k triangles, unpainted front). Game export still strips that node. |
| F-350 C15 (draft) | Fender "F-350", door discs, SUPER DUTY letters, Ford oval | Left in the live file for the same reason (529k triangles, unpainted rear). Game export still strips `badges_c15_*`, `badges_*` and `grille_4`–`grille_7`. |
| Edgar's Dually | A mesh still named `badges` | Renamed `badge__badge__badges`. |
| GT40 G6 | Two Gulf logos and four number roundels baked in the paint atlas | Detected. Not written into the live file: the decal cards sit on the body and do not take paint, so Perceptifx PFX-M04 fails (front 45% unpainted), and the gauge texture already fails PFX-M06. The paint-out trial is in the photos below. Tail lamps were not marks. |
| Every other library vehicle (hot rod, monster, bus, muscle cars, vans, bikes, boats, aircraft, exotics, …) | None | Blank plates and racing numbers were not treated as maker badges. The approved hot rod file was not rewritten. |

## Shipped Cross Country Chaos files

Read-only look at `car-game` `assets/vehicles/*.glb` (detail files, plus `police_lo.glb`). These still contain a badge layer and need a follow-up swap. This PR does not change car-game.

| Game file | Badge nodes |
|---|---|
| `assets/vehicles/police.glb` | `kit_livery_star`, `kit_livery_star_ring` |
| `assets/vehicles/police_lo.glb` | `kit_livery_star`, `kit_livery_star_ring` |
| `assets/vehicles/f350.glb` | `badges`, `emblem_F` |

The other 42 detail files (chevy, hotrod, monster, mopar, fastback70, restomod69, widebody, trackgt, bigblock69, endurance, supercar, cruiser, battle_bus, the vans and novelty cars, bikes, boats, aircraft, hover, crawler, skyhopper, triraider, bubble car, recovery truck, triangle) have no badge, emblem, logo or script nodes. Their `_lo` copies, other than the police one above, were not opened separately.
