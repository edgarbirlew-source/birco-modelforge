# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Lifeucate town set is baked in `lifeucate/dist/town/` from `lifeucate/kit/town/` (orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG). No paid image-to-3D and no RunPod jobs. Provenance names generator commit 67036090. PR: https://github.com/edgarbirlew-source/birco-modelforge/pull/724
- One shared 512 atlas (albedo, roughness-metal, normal) is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs. The art gate is not claimed passed.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house 10,998; bakery 7,196; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.
- Motor vehicles are under 6,000 triangles. The house is under 18,000. `node lifeucate/check-town.mjs` enforces the spec budgets.

## Reference views
- The town models are no longer being pushed forward as hand-built boxes. The next build fits each mesh to front, 45° three-quarter, side and back views of the approved board, then projects those paints into the shared atlas. The tools are `lifeucate/kit/town/reference/` and `node lifeucate/test-reference.mjs`.
- The view sheets are not here yet. #726, #727 and #729 stay unmerged. #724 on main is the previous bake and will be superseded when a fitted model merges. The art gate is not claimed passed.

## ModelForge gained
- Beveled-box and wall-opening builders, a shared PBR atlas, low-poly GLB export with triangle and size checks, and `lifeucate/render-board.mjs` to frame a model beside the style board.

## Still open
- Cohen v3 (Edgar judges it). PDF 15/17/19 and Comet stay as in the 2026-12-06 note until Edgar says resume.
- These GLBs are not in the Lifeucate game build yet.
