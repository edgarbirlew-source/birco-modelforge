# Novelty vehicles (Cross Country Chaos) and air library copies

Clean procedural Blender builds of the game's novelty vehicles, same identity, size and colours as the
car-game catalog builds (tools/vehicles/catalog), nothing redesigned:

| Library id | Script | Game slot |
|---|---|---|
| ccc_groovy_van | groovy_van_g1.py | 61_groovy_van |
| ccc_stone_roller | stone_roller_g1.py | 62_stone_roller |
| ccc_hot_dog | hot_dog_g1.py | 64_hot_dog_car |
| ccc_shaggy_dog | shaggy_dog_g1.py | 65_shaggy_dog_van |

Shared kit: nvkit.py (BoxBody van/bun shell with crisp creases, window cut-outs with gaskets, wheels, cab interior,
fur locks). Run: `python3 recon/novelty/<script> OUT.glb [--q=0.75] [--noao]`. Renders: `look.py in.glb out.jpg --views=front34,side`.

import_game_air.py copies the game's heli.glb (Gunship Helicopter) and triangle.glb (TR-3B) unchanged apart from
splitting long thin triangles (Perceptifx M01), for the Workbench library.

Rights: these looks follow well-known TV/film/brand vehicles. Flagged REVIEW in car-game docs/ASSET_LICENSES.md,
not cleared. No names, logos or marks are modelled. Nothing here ships to the game until Edgar approves.
