# Boss 429 v6 in Cross Country Chaos (2026-11-28)

Edgar, after reviewing v6: "Put in the game." The game copy is v6 as it is (no shape changes), built from the v6 spec with the
game switches and shipped to car-game as a new car, `74_bigblock_69` "'69 Big-Block Fastback", next to the pony cars.
The game keeps maker names out of names and files, so the game name avoids "Boss" and the file's root node is renamed `bigblock_69`.

## Build
```
python3 recon/boss429/game_export.py recon/boss429/v6/spec_boss429_v6.json OUT/
```
- `bigblock69.glb`: `--q=1.0 --qbody=1.2 --game`, 214,464 tris (car-game cap with a light model is 220k, so it is never grid-merged).
- `bigblock69_lo.glb`: `--q=0.6 --qbody=0.75 --game`, 110,503 tris, for rivals and low graphics.
- `--game` (new in `recon/pony_v2/pony_g1.py`, same as coupe_g1): 1.5 mm shut lines 0.4 mm off the paint. Thicker lines read as
  white tear lines in the game (Perceptifx PFX-M11). Without `--game` the builder output is unchanged.
- sha256: bigblock69.glb 4db7d15b..., bigblock69_lo.glb c9364d53...

## Checks (recon/sedan/gates.py, game file vs the v6 master)
| gate | LOD0 (214k) | light (110k) |
|---|---|---|
| size, wheel spots | PASS (same as master) | PASS |
| outline side / front / top | 0.998 / 0.998 / 1.000 PASS | 0.998 / 0.997 / 1.000 PASS |
| profile, paint, overlap, orphan | PASS | PASS |
| smooth (no fold over 20 deg) | FAIL: 4 edges of 176k, 21-28 deg, at the lamp-pocket corners of the front fenders | FAIL: 10 edges, up to 32 deg, same place |
| tris (ModelForge 100k LOD0 rule) | FAIL 214k: the game takes up to 220k (Edgar asked for more polygons on the cars, Mopar precedent) | FAIL 110k |

The smooth fails are the brow's lamp pockets drawn with fewer rows than the 440k master (master passes); they sit at the nose corners.
car-game test/pony_cars.js (no maker names, validator, 4 wheels, true scale, sits on ground, see-through glass, races) and
test/muscle_v8.js pass. Screenshots: `pony_bigblock69_garage.png`, `pony_bigblock69_race.png`.

## Swapping in v7 later
Run `game_export.py` with the v7 spec, copy both files over car-game `assets/vehicles/bigblock69*.glb`, and set a newer (past)
`modelDate` on `74_bigblock_69` in car-game `src/vehicles.js`. Nothing else changes.

## v7 swap (2026-11-28)
Edgar: "Replace the 429 with v7 429." `game_export.py recon/boss429/v7/spec_boss429_v7.json OUT/`; car-game files swapped, modelDate
bumped, v6 kept in car-game assets/vehicles/bigblock69/rollback/. Edgar chose to leave the "BOSS 429" fender lettering off the game
copy (Ford word mark); `--decals` puts it back. v6 still rebuilds byte for byte with this script.
- LOD0 216,256 tris, light 111,699. Gates vs the v7 master (v7/gates_*.json): outline 0.998/0.998/1.000, size, profile, paint, overlap,
  orphan PASS. Smooth: LOD0 38 edges of 178k at 21-22 deg (just over the 20 deg limit) on the rear-quarter shoulder; light model 471
  edges up to 32 deg there. The master passes; the game LODs draw that shoulder with fewer rows.
- car-game test/pony_cars.js PASS (no maker names, 4 wheels, true scale, see-through glass, races).
