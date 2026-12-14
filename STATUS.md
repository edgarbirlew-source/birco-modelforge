# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Lifeucate town set is baked in `lifeucate/dist/town/` (orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG). No paid image-to-3D and no RunPod jobs. First delivery: https://github.com/edgarbirlew-source/birco-modelforge/pull/724 (merged). Art pass: https://github.com/edgarbirlew-source/birco-modelforge/pull/725.
- One shared 512 atlas (albedo, roughness-metal, normal) is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs. The art gate is not claimed passed.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,588; bike 1,336.
- house 14,690; bakery 7,196; shop 7,152; shop_teal 7,152; shop_coral 7,152.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.
- Motor vehicles are under 6,000 triangles. The house is under 18,000. `node lifeucate/check-town.mjs` enforces the spec budgets.

## ModelForge gained
- Beveled boxes, a rounded loft tube, wrap porch, bay, shared PBR atlas, triangle checks, and `lifeucate/render-board.mjs`.
- Compared with the board: the food truck now has a cab, windshield, teal skirt and striped awning, and is still boxier and more faceted. The house has a porch, rails, shutters, dormer and a small bay, and the walls are still flatter than the board. The art gate is not passed.

## Still open
- Cohen v3 (Edgar judges it). PDF 15/17/19 and Comet stay as in the 2026-12-06 note until Edgar says resume.
- These GLBs are not in the Lifeucate game build yet.
