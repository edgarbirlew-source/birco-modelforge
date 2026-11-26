# Monster truck v2 (2026-11-26)

Edgar: "Monster truck next?" after approving the '32 Hot Rod and the black and white Police Interceptor.
Build: recon/monster/monster_g1.py (see recon/monster/README.md). Library: ccc_monster now loads ccc_monster_v2.glb; v1 (the
AI scan the game uses) is archived as ccc_monster_v1 for rollback. **Nothing changed in the game.**

## Gates (master, recon/sedan/gates.py against the v1 game file)

| gate | result |
|---|---|
| wheel centres | PASS, within 7 mm |
| overall size | length +4.2 cm, width +1.1 cm; height 14.7 cm lower on purpose (old roof lamp pods removed; cab roof the same 2.44 m). Gate reads FAIL on height only |
| outline vs v1 (not a photo test) | side 0.815, front 0.843, top 0.943: FAIL (gate 0.90). Grey both, red only the old truck, blue only v2: the old roof pods, the old cage shape, the scan's slightly oval tyres and the space under the body differ |
| smooth paint skin | PASS, 0 creases over 20 degrees (65,642 edges) |
| overlap / orphan | PASS with engine/fuse/integrity_seams_monster.json |
| no textures, flat paint | PASS |
| triangles | master 117,494 (Workbench); game LOD0 build 95,760 PASS; Low 71,738 |
| Perceptifx M01, M02, M04, M05 | PASS locally (M04 worst view 3.6 % unpainted) |

No photo gate: there are no real photos of this truck, only the game's AI model and the vector-pack reference renders.

## Game check (local build only, nothing pushed to car-game)

- `monster_game_before_after.jpg`: tools/ccc_captures.js on Home Circuit, before = main, after = v2 LOD0 + Low.
- test/accessory_fit.js ALL PASSED with the roof scoop re-enabled: roof scoop foot 8 cm into the new roof, roof light bar
  feet 3-6 cm in, hood parts seat too.
- test/rival_mix.js passes. test/glb.js has one failure caused by the shipping change, not the model: its heavy-import check loads
  a 200k file onto the monster truck slot and expects the 60k default budget; the monster entry needs maxTris 80000 (body is
  about 78k triangles), so that test must move to another slot or allow the slot's budget when this ships.
- `car-game_ship.patch`: the src changes for shipping (fitment.js re-enables roof_scoop; vehicles.js adds modelLo
  vehicles/monster_lo.glb and maxTris 80000). The status text still needs updating at ship time.
- Distance of the game files to the master surface: LOD0 median 0.00 / p95 2.8 / p99 4.0 mm; Low p99 5.1 mm; same bounding box.

## Rights

Our own procedural Blender build: no scan, no textures, no photo pixels, no badges or text. Generic pickup shape. The car-game
licence row stays as it is (not cleared).
