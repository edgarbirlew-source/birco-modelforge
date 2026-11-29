# Plant Lab and flora engine (landscape work order, lane 5: variation, growth, wind)

PAUSED 2026-11-29 15:45Z at Edgar's request (hold the mass asset libraries until his credits reset Wednesday 2026-12-02).
Status: work in progress on branch `claude/project-thread-40egzm`, draft PR, NOT merged, nothing in the library or the game.

## What exists
- `engine/core.mjs`: seeded lockable parameters (section 20), growth stages, seasons (evergreens never drop leaves), conditions,
  size projections day one / 1 / 3 / 5 / 10 yr / mature (labelled estimates, assumption text in GROWTH_ASSUMPTION),
  ANSI Z60.1 caliper / root ball / container table (UF/IFAS chart), imperial/metric, zone + native filters, disclaimer.
- `engine/build.mjs`: variant -> typed-array meshes (bark, leaf sprig cards, flowers) with wind attributes; LOD0 capped under 100k tris.
- `engine/wind.mjs`: Beaufort levels calm..storm, rigid leaf/branch/root rotations + arc-length trunk bend (storm: edges change < 0.6%),
  same maths in GLSL, walk-through contact bending, falling leaves/petals, `sharedWind` / `setWind()` shared with the fx lane.
- `engine/sprig.mjs`: greyscale sprig textures drawn from the species leaf outline (tinted by season colour).
- `species/*.json`: 7 Georgia plants with sourced mature height/spread, growth rate, zones, native range, sun, drought
  (UF/IFAS EDIS ST041, ST478, ST185, ST371, ST564, ST342; NC State Plant Toolbox for pink muhly). Each has `registry_id`.
- `index.html` (/flora/): Plant Lab page: species + filters, lockable sliders, seed, projections, season/condition/pruning,
  wind levels, walk-through, cut down, break branch, pick flowers, regrow, fire, 25-seed grove view.

## Not done yet (do first on resume, in order)
1. Look check: sprig density/brightness on live oak and magnolia, live oak limb sinuosity; pine/dogwood/crapemyrtle/muhly
   screenshots not yet reviewed. Nothing shown to Edgar until it passes the close-up check and the 3-API review.
2. `host/test-flora.mjs` (node --test): locks hold, same seed = same plant, 25 seeds all differ, evergreens keep leaves,
   storm stretch < 1%, joints closed, LOD0 < 100k, projections monotonic and marked estimate. Add to publish-check.yml.
3. `schemas/flora_species.schema.json`; GLB export (`tools/flora_export.mjs`) writing _WIND_A/_B/_C and extras.
4. White oak: UF ST541 page failed to load; Callery pear Georgia invasive status not verified (do not flag without a source).
5. Merge, then link /flora/ from the Workbench and tell the tree, shrub, registry, assemblies and fx threads.
