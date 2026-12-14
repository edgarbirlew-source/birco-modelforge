# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG are in progress. #724 is on main and is below the 2026-12-14 art bar.
- Bakery self-review passes for this pass: near 9,670 triangles, far 96. Brick courses, striped scalloped awnings, display windows with goods, a blank sign, planters, a chalkboard, and a cupcake topper. It is still simpler than the board painting. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/726 . The Lifeucate art gate is not claimed passed.
- Merging this rework supersedes the #724 bakery. The other #724 assets are not superseded yet. The house mesh here is still the #724 house (10,998 triangles) so this merge does not replace it.
- One shared 512 atlas (albedo, roughness-metal, normal) is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house 10,998; bakery near 9,670, far 96; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.
- Bakery near is at most 12,000 and far is under 3,000. `node lifeucate/check-town.mjs` enforces that.

## Still open
- House, pickup, food truck, trees, street props, hatchback, van, and bus still need this art pass.
- Cohen v3 (Edgar judges it). These GLBs are not in the Lifeucate game build yet.
