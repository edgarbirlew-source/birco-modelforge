# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG are in progress. #724 is on main and is below the 2026-12-14 art bar. The Lifeucate art gate is not claimed passed.
- Bakery self-review passes: near 9,670 triangles, far 96. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/726 . Merging it supersedes the #724 bakery.
- House self-review passes for this pass: near 11,090 triangles, far 36. Clapboard courses, a porch with columns and rails, shutters, a shingle roof, a chimney, a dormer, and a projecting bay. It is still simpler than the board painting. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/727 . Merging it supersedes the #724 house.
- Pickup self-review passes for this pass: near 7,396 triangles, far 36. Blue cab, sloped hood, windshield, open bed, wheel flares, chrome bumpers, and round lamps with no grille badge. It is still boxier than the board. This branch. Merging it supersedes the #724 pickup.
- One shared 512 atlas is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup near 7,396, far 36; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house near 11,090, far 36; bakery near 9,670, far 96; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.

## Still open
- Food truck, trees, street props, hatchback, van, and bus still need this art pass.
- Cohen v3 (Edgar judges it). These GLBs are not in the Lifeucate game build yet.
