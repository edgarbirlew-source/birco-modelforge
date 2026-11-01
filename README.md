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
| `docs/` | Architecture V2, fender test plan, inventory, licenses, integration contract, status |

## Run
```
node geometry/export_cage.mjs evidence/fender_FL/cage_v1.json
python worker/build_fender.py evidence/fender_FL/cage_v1.json evidence/fender_FL --render   # needs: pip install bpy==5.2.3
node tests/studio.test.mjs studio <path-to>/node_modules/three /tmp/shots                   # needs: npm i three@0.170.0, playwright
```
Live prototype (private): https://claude.ai/artifact/4VZCmtUwskNxMmG9E78oQJ
