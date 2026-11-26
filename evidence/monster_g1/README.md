# Monster truck v2 (2026-11-26)

Edgar: "Monster truck next?" after approving the '32 Hot Rod and the black and white Police Interceptor.
Build: recon/monster/monster_g1.py (see recon/monster/README.md). Library: ccc_monster now loads ccc_monster_v2.glb; v1 (the
AI scan the game uses) is archived as ccc_monster_v1 for rollback. **Nothing changed in the game.**

## Gates (master, recon/sedan/gates.py against the v1 game file)

| gate | result |
|---|---|
| wheel centres | PASS, within 7 mm |
| overall size | length +4.2 cm, width +1.1 cm; height 18.2 cm lower on purpose (old roof lamp pods removed; cab roof at the old cab roof height, 2.41 m). Gate reads FAIL on height only |
| outline vs v1 (not a photo test) | side 0.905, front 0.902, top 0.947: PASS (gate 0.90; game LOD0 0.905 / 0.902 / 0.947). First build was 0.815 / 0.843 / 0.943; on Edgar's choice (2026-11-26) v2 was reshaped to the old truck: regular cab with the roof ending where the old one does, cage hoop right behind the cab with two braces back to the bed rails, boxed belly side plates, link-mount crossmembers, front skid plate, axle truss, slimmer flares and lower mirrors. Still different: the old roof lamp pods (kept off so the roof scoop seats) and the scan's slightly oval tyres |
| smooth paint skin | PASS, 0 creases over 20 degrees (65,642 edges) |
| overlap / orphan | PASS with engine/fuse/integrity_seams_monster.json |
| no textures, flat paint | PASS |
| triangles | master 117,064 (Workbench); game LOD0 build 95,320 PASS; Low 74,296 |
| Perceptifx M01, M02, M04, M05 | PASS locally (M04 worst view 3.6 % unpainted) |

No photo gate: there are no real photos of this truck, only the game's AI model and the vector-pack reference renders.

## Game check (local build only, nothing pushed to car-game)

- `monster_game_before_after.jpg`: before = main (tools/ccc_captures.js), after = reshaped v2 LOD0 + Low wearing the roof scoop and
  hood scoop (tools/fit/accshot.js garage close-ups).
- test/accessory_fit.js ALL PASSED with the roof scoop re-enabled: roof scoop foot 9 cm into the new roof, roof light bar
  feet 9 cm in, hood scoop, shaker and cowl seat too (reshaped v2).
- test/rival_mix.js passes. test/glb.js has one failure caused by the shipping change, not the model: its heavy-import check loads
  a 200k file onto the monster truck slot and expects the 60k default budget; the monster entry needs maxTris 80000 (body is
  about 78k triangles), so that test must move to another slot or allow the slot's budget when this ships.
- `car-game_ship.patch`: the src changes for shipping (fitment.js re-enables roof_scoop; vehicles.js adds modelLo
  vehicles/monster_lo.glb and maxTris 80000). The status text still needs updating at ship time.

## Rights

Our own procedural Blender build: no scan, no textures, no photo pixels, no badges or text. Generic pickup shape. The car-game
licence row stays as it is (not cleared).
