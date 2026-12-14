# Lifeucate toon kit (ModelForge)

Procedural, deterministic generators for the Lifeucate town, baked to GLB. Everything runs inside ModelForge, no paid or outside tools.

- `kit/sweep.mjs`, `kit/head.mjs`: lofted tube, helix, cap and grid primitives with baked shading (COLOR_0).
- `kit/hair.mjs`: hair styles, turban, hijab, beard, mustache (unit head frame, radius 1).
- `kit/shoes.mjs`: chunky sneaker in a unit shoe frame, multi-part by role.
- `kit/garment_fx.mjs`: cloth folds, hem flare, valley shading for lathe garments (synced into the game).
- `kit/vehicle.mjs`, `kit/vehicles.mjs`: lofted vehicle shells with real wheel-arch cut-outs (pickup, food truck, hatchback, van).
- `kit/props.mjs`: awning, planter, hanging shop sign, signboard, cupcake topper.
- `kit/town/`: shared atlas, beveled meshes, and the town set for orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG (pickup, hatchback, van, bus, food truck, bike, house, bakery, shops, trees, props, tileable textures). `node bake-town.mjs` then `node check-town.mjs`. `node render-board.mjs <board.png> <glbDir> <outDir>` frames each model beside the style board.
- `kit/town/reference/`: reference-view tools. A sheet is split into front, 45° three-quarter, side and back, cameras are calibrated to those angles, a mesh scale is fit to the silhouettes, and the painted views are projected into one atlas. The same projection is the far-LOD transfer. `node test-reference.mjs` checks it. `node reference-views.mjs poses` prints the cameras.

- `lod.mjs`, `lod.json`: phone-weight pass. Every baked mesh is simplified to the per-asset triangle target in `lod.json` with meshoptimizer (open source, MIT); normals and baked vertex colour shading are weighted so silhouettes and soft shading survive. Raise a target there if a close-up shows faceting.

Run `node bake.mjs` (writes `dist/`, provenance JSON and `manifest.json`), then `node check.mjs` (budgets in `budgets.json`). Job id: MF-UCATE-20261213-RIG. Consumed by edgarbirlew-source/birco-lifeucate per its docs/MODELFORGE-SPEC.md.
- `kit/garment.mjs`: collars (polo, shirt), notch lapel, kangaroo and patch pockets as multi-role garment pieces (pass 7).

## Chibi hero kit (MF-UCATE-20261214-CHIBI)

Phone-weight characters: one skinned mesh, one atlas material, under 6k triangles each, painted readable faces, swappable hair, head, hands and shoes parts. `npm run bake:chibi` writes `dist/chibi/`, `npm run check:chibi` is the CI gate. See `CHIBI.md` for the GLB contract, the spec addendum and what is not done yet.
