# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG are in progress. #724 is on main and is below the 2026-12-14 art bar. Nothing from #724 is superseded until a rework merges. The Lifeucate art gate is not claimed passed.
- Bakery does not pass yet. Near 11,566, far 2,312. Warm running-bond brick, a stepped parapet, a blank sign band, and a cupcake on a plinth. The windows still do not glow like the board. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/726 is not merged.
- House does not pass yet. Near 11,442, far 1,584. Full-width porch with columns, rails and steps, overhanging eaves, clapboard, a lawn and hedges. The roof still reads as a dark plane and the windows are pale. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/727 is not merged.
- One shared 512 atlas is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house near 11,442, far 1,584; bakery near 11,566, far 2,312; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.

## Still open
- Pickup, food truck, trees, street props, hatchback, van, and bus still need this art pass. Bakery and house are not passes yet.
- Cohen v3 (Edgar judges it). These GLBs are not in the Lifeucate game build yet.
