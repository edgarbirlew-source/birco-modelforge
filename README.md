# BIRCO ModelForge

Proprietary 3D modeling and asset-assembly platform by BIRCO, Inc. **ModelForge Studio** (app) · **ModelForge Apprentice** (correction-learning assistant) · **ModelForge Library** (approved components).

ModelForge is an independent product. The racing game (Cross Country Chaos, `car-game`) is its first consumer and imports approved releases only (`docs/INTEGRATION_CONTRACT.md`).

## Layout
| Path | What |
|---|---|
| `studio/` | ModelForge Studio (static web app, three.js). `fender_cage.mjs` is the parametric fender component and the browser Catmull-Clark preview |
| `geometry/export_cage.mjs` | Writes a component cage as JSON for the worker |
| `worker/build_fender.py` | Blender (headless, `bpy` 5.2) geometry worker: SubD master, thickness, sockets, GLB, report, six-view renders |
| `engine/ai3d/` | **AI 3D pipeline (standard, 2026-11-23):** reference images -> hyper3d Rodin on Replicate (spend cap) -> Blender finish for game characters (rig + clips) and game vehicles (wheels, paint class). See its README |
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
Live prototypes (private): Studio https://claude.ai/artifact/4VZCmtUwskNxMmG9E78oQJ · ProPorMit Design https://claude.ai/artifact/8dQ4Ar8cX9wJhFudzzZSzg

Test 2: `node tests/arch_room.test.mjs` and `node tests/ppm_design.test.mjs . <three> /tmp/shots`. Architecture: `docs/ARCHITECTURE_V3.md`.
