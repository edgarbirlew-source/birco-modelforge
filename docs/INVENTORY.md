# Reusable code and asset inventory

Source inspected read-only: `edgarbirlew-source/car-game` main `cc43d44` (2026-11-01 17:07 UTC) and branches `vehicle-assets-f350`, `feat/expanded-view`. Nothing was moved out of the game. Items marked COPIED were copied (not moved) into ModelForge.

| Item | Location in game repo | Reuse in ModelForge | Action |
|---|---|---|---|
| GLB contract (named parts, metres, Y up, nose −Z, `wheel_*`, budgets 60k/7k tris, 15 MB) | `src/glb.js`, `docs/CAR_FORMAT.md` | Export target; contract tests | Referenced in `INTEGRATION_CONTRACT.md` |
| F-350 blueprint (`birco-blueprint/1`) | `vehicle-assets-f350:assets/vehicles/f350/param/blueprint_f350.json` | Source of fender default parameters (provenance carried per parameter) | Values used; file not copied |
| F-350 parametric builder (31 parts, Blender) | `.../param/build_f350.py` | Reference only; its fender is fused into one body shell, no SubD | Not reused as code |
| Landmark / metrics / gate tools | `.../param/landmarks.py`, `make_metrics.py`, `gate.sh`, `compare_views.py` | Vehicle silhouette gate (D7) | Port later |
| `birco-metrics/1` schema | `src/studio/validate.js` | Component gate uses the same schema name | Extended |
| Studio part ops: mirror, replace, repair, weld | `src/studio/parts.js`, `mesh.js` | Port for whole-part operations | Port in Phase B+ (11/11 + 28/28 tests passed in V1) |
| Visual hull / relief / kit generators | `src/studio/hull.js`, `kit.js`, `gen.js` | Terrain, rocks, creature block-outs | Port for gates H+ |
| Upgrade slot data (4 F-350 fuel options) | `feat/expanded-view` (unmerged) | Upgrade/slot records | Reference |
| Parts shop / tuning | `src/parts.js`, `src/tuning.js` | Game-side gameplay effects stay in the game | Not moved |
| p11 parametric F-350 GLB | `.../param_p11/f350.glb` | Translucent context in Studio (aligned on wheel_FL) | COPIED (as base64 text for hosting) |
| Left-side reference crop (AI, DERIVED) | `.../source/multiview/left_DERIVED_crop.png` | Reference overlay, labelled not dimensionally trusted | COPIED |
| AI pipeline scripts (TRELLIS, cleanup) | `vehicle-assets-f350:tools/*` | Optional guide-mesh adapter | Reference; cost-gated |
| Headless Chromium test harness pattern | `test/*.js` | Studio acceptance test follows it | Pattern reused |

New ModelForge code (CREATED today): `studio/fender_cage.mjs` (parametric cage, Catmull-Clark, measurement, sockets), `studio/index.html` (Studio), `geometry/export_cage.mjs`, `worker/build_fender.py` (Blender), `tests/studio.test.mjs`.
