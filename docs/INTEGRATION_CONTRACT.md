# ModelForge ↔ Game integration contract (v0.1, PROPOSED)

ModelForge owns modeling workflows, masters, versions, validation and export. The game (Cross Country Chaos, repo `car-game`) consumes approved releases only. Neither application imports the other's code.

## 1. Ownership
- Masters (cages, parameters, high-resolution textures) live only in ModelForge. The game never stores or edits them.
- The game owns gameplay data (stats, upgrade effects, prices, tuning limits) and its renderer.

## 2. Release format
- One GLB per asset (or per component for swappable upgrades), glTF 2.0, metres, Y up, nose toward −Z, ground at y = 0, origin midway between axles for vehicles.
- Node names are the contract: body panels by component id (`fender_FL`, `hood`, …), wheels `wheel_FL/FR/RL/RR` with origin at the wheel centre, sockets as empty nodes `mount_*`, collision nodes `col_*`.
- Node extras: `birco_component`, `birco_version`, `birco_geom_hash`, `birco_mat_hash`.
- Materials: glTF PBR (metallic-roughness) + `KHR_materials_clearcoat` where used.
- Budgets (current game limits): body ≤ 60k triangles, wheel ≤ 7k, file ≤ 15 MB; no Draco/KTX2 until the game loader supports them.

## 3. Release manifest
`modelforge-release/1`: `{asset, version, approved: {B: approvalId, C: approvalId, D: approvalId}, files:[{path, sha256, bytes}], sockets:[...], lod:[...], notes}`. The game pins a manifest per game release. Only versions with B and C approvals can appear in a manifest.

## 4. Requests and defects
- **Asset request** (game → ModelForge): Drive file in the ModelForge work-order inbox (folder to be added to AgentBridge config), or a GitHub issue on `birco-modelforge` labelled `asset-request`: asset, category, purpose, budget, references, deadline.
- **Defect report** (game → ModelForge): GitHub issue labelled `defect` with asset id, version, game commit, screenshot, steps. ModelForge records it as a `birco-correction/1` and answers with a new version; the game never patches the GLB.
- **Compatibility**: minor versions keep socket names and dimensions within tolerance; breaking changes bump the major version and the game updates its pin in its own PR.

## 5. Open items
- The game loader (`src/glb.js`) validates whole vehicles (wheel detection). A component-preview path (load one GLB at a given socket on an existing vehicle) is needed for fender test item 9. This is a game-side change, done by a game thread through its own PR process (`tools/merge-pr.sh`), not by ModelForge.
- Same-camera parity test (gate F): a shared camera file `{position, target, fov}` read by both Studio and a game test.
