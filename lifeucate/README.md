# Lifeucate toon kit (ModelForge)

Procedural, deterministic generators for the Lifeucate town, baked to GLB. Everything runs inside ModelForge, no paid or outside tools.

- `kit/sweep.mjs`, `kit/head.mjs`: lofted tube, helix, cap and grid primitives with baked shading (COLOR_0).
- `kit/hair.mjs`: hair styles, turban, hijab, beard, mustache (unit head frame, radius 1).
- `kit/shoes.mjs`: chunky sneaker in a unit shoe frame, multi-part by role.
- `kit/garment_fx.mjs`: cloth folds, hem flare, valley shading for lathe garments (synced into the game).
- `kit/vehicle.mjs`, `kit/vehicles.mjs`: lofted vehicle shells with real wheel-arch cut-outs (pickup, food truck, hatchback, van).
- `kit/props.mjs`: awning, planter, hanging shop sign, signboard, cupcake topper.

- `lod.mjs`, `lod.json`: phone-weight pass. Every baked mesh is simplified to the per-asset triangle target in `lod.json` with meshoptimizer (open source, MIT); normals and baked vertex colour shading are weighted so silhouettes and soft shading survive. Raise a target there if a close-up shows faceting.

Run `node bake.mjs` (writes `dist/`, provenance JSON and `manifest.json`), then `node check.mjs` (budgets in `budgets.json`). Job id: MF-UCATE-20261213-RIG. Consumed by edgarbirlew-source/birco-lifeucate per its docs/MODELFORGE-SPEC.md.
- `kit/garment.mjs`: collars (polo, shirt), notch lapel, kangaroo and patch pockets as multi-role garment pieces (pass 7).
