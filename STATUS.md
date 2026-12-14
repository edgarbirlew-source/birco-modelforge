# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG are not done. #724 is already on main and does not meet the 2026-12-14 art bar. #725 was closed for that reason. The art gate is not passed.
- Bakery near 11,612 and house near 11,810, each with a far lod under 3,000. Draft PR https://github.com/edgarbirlew-source/birco-modelforge/pull/726 is not merged. Self-review: neither passes. The house now shows a porch, columns, rails, shutters, a dormer and a shingle roof, and is still flatter and plainer than the board. The bakery has striped awnings and a cupcake, and is still a box.
- One shared 512 atlas (albedo, roughness-metal, normal) is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs. The art gate is not claimed passed.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house 10,998; bakery 7,196; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.
- Motor vehicles are under 6,000 triangles. The house is under 18,000. `node lifeucate/check-town.mjs` enforces the spec budgets.

## ModelForge gained
- Beveled-box and wall-opening builders, a shared PBR atlas, low-poly GLB export with triangle and size checks, and `lifeucate/render-board.mjs` to frame a model beside the style board.

## Still open
- Cohen v3 (Edgar judges it). PDF 15/17/19 and Comet stay as in the 2026-12-06 note until Edgar says resume.
- These GLBs are not in the Lifeucate game build yet.
