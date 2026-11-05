# BIRCO ModelForge

Proprietary 3D modeling and asset-assembly platform by BIRCO, Inc. **ModelForge Studio** (app) · **ModelForge Apprentice** (correction-learning assistant) · **ModelForge Library** (approved components).

ModelForge is an independent product. The racing game (Cross Country Chaos, `car-game`) is its first consumer and imports approved releases only (`docs/INTEGRATION_CONTRACT.md`).

## Layout
| Path | What |
|---|---|
| `studio/` | ModelForge Studio (static web app, three.js). `fender_cage.mjs` is the parametric fender component and the browser Catmull-Clark preview |
| `geometry/export_cage.mjs` | Writes a component cage as JSON for the worker |
| `worker/build_fender.py` | Blender (headless, `bpy` 5.2) geometry worker: SubD master, thickness, sockets, GLB, report, six-view renders |
| `tests/studio.test.mjs` | Studio acceptance test (headless Chromium) |
| `schemas/` | JSON Schemas for component, version, approval, correction, rule records |
| `evidence/` | Test results, worker reports, renders |
| `core/mf-core.mjs` | Shared core: stable ids, units/frames, canonical hashes, append-only versions, approvals |
| `domains/arch/room.mjs` | Architecture domain (sample room: walls, door, window, cabinet; rules A-R001..R007) |
| `propormit-design/` | Isolated ProPorMit Design screen on ModelForge core (Test 2) |
| `docs/` | Architecture V2, fender test plan, inventory, licenses, integration contract, status |

## Run
```
node geometry/export_cage.mjs evidence/fender_FL/cage_v1.json
python worker/build_fender.py evidence/fender_FL/cage_v1.json evidence/fender_FL --render   # needs: pip install bpy==5.2.3
node tests/studio.test.mjs studio <path-to>/node_modules/three /tmp/shots                   # needs: npm i three@0.170.0, playwright
```
Studio test prerequisites (MF-T33): Node 18+, `playwright` with a Chromium build, and a local copy of `three@0.170.0` (the test maps the jsDelivr three.js URLs to it, so it needs no network at run time).
```
npm i three@0.170.0 playwright          # in any scratch folder; or reuse an existing install
npx playwright install chromium         # skip if Chromium is already installed
NODE_PATH=<folder>/node_modules node tests/studio.test.mjs studio <folder>/node_modules/three /tmp/shots
```
`import 'playwright'` resolves from the current folder's node_modules or from `NODE_PATH`; if it fails with ERR_MODULE_NOT_FOUND, set `NODE_PATH` to the folder that holds `playwright` (ESM ignores `NODE_PATH` on some Node versions; then run the command from a folder whose `node_modules` has it). In the scheduled cloud runs the npm registry returns 403, so three.js cannot be installed there and the test must be run by a person or in CI before merge.

Live prototypes (private): Studio https://claude.ai/artifact/4VZCmtUwskNxMmG9E78oQJ · ProPorMit Design https://claude.ai/artifact/8dQ4Ar8cX9wJhFudzzZSzg

Test 2: `node tests/arch_room.test.mjs` and `node tests/ppm_design.test.mjs . <three> /tmp/shots`. Architecture: `docs/ARCHITECTURE_V3.md`.
