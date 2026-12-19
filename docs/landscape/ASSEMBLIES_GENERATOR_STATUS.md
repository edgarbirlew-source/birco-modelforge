# Landscape lane 6: accessories, assemblies, generator, library screen

Paused 2026-11-29 15:45Z on Edgar's order (hold the mass asset libraries until his credits reset Wednesday 2026-12-02).
Nothing from this lane is in the library, the Workbench or the game. Nothing is merged.

## Where it stopped

| Item | State | Evidence |
|---|---|---|
| Accessories kit `lsc_hardscape_v1.glb` (36 pieces, 3 LODs, 105k tris) | Built, not reviewed | `recon/landscape/lsc_hardscape_g1.py`; every LOD one closed solid, 0 pinched edges (`check_welded.py`: 111 models, 0 bad); own close-up render pass done once, herringbone pavers, stepping stone, chain-link mesh and edging fixed after it |
| Plant palette (113 species, 12 regions, Georgia first) | Written | `recon/landscape/make_species.py` -> `host/public/landscape/data/species.json`, `regions.json`; sizes are typical published ranges, marked as such |
| Assembly document + edits (add, remove, replace, move, rotate, resize, lock, undo/redo, validate, save/load JSON) | Written, not unit-tested yet | `host/public/landscape/lib/assembly.mjs` |
| Catalog (plants, accessories, rocks; status finished / candidate / stand-in / placeholder) | Written | `host/public/landscape/lib/catalog.mjs` |
| Generator, 32 templates (25 registry `ls-asmb-*` + front yard, backyard, estate, commercial entrance, street trees, vineyard, overgrown property) | Written; all 32 generate without error (smoke run) | `host/public/landscape/lib/generator.mjs` |
| Landscape library screen (search, region/category filters, previews, ft/m, GLB/USDZ export) | Not started | USDZExporter + fflate vendored (three r160, MIT) |
| Tests, 3-API review, Workbench link, PR merge | Not started | |

## First steps on resume
1. Rebase on main (registry PR #469 should be merged); map species ids to registry `ls-*` ids and set the 25 `asmb` entries to `in_build` with evidence via `python tools/landscape/registry.py all`. Ask lane 1 for an accessories category (`hard`) or add it.
2. Write `tests/landscape.test.mjs` (determinism per seed, items on site, edits never regenerate, undo/redo, units).
3. Build `host/public/landscape/index.html` (library + assembly editor + generator), add a Landscape tab in `mf-shell.js`.
4. Render the kit, run release review (2 of 3), then add `lsc_hardscape` to library.json and link the Workbench.
5. FBX export: `bpy` conversion script (GLB -> FBX/USD) for the worker.
6. Apply the rest of Edgar's section 26 if he sends it (message was cut at "Random seed").
