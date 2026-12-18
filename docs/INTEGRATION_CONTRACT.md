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
- **App request** (another BIRCO app → ModelForge, Apps API v1, 2026-12-18): `POST /api/apps/v1/requests` with `Authorization: Bearer <app key>` and JSON `title, details, category, purpose, references (https links), deadline (YYYY-MM-DD), requested_by`. It is saved with status `waiting` and shows on Settings › Connections › Model requests from apps. Approve or Decline only marks it; nothing is built or paid for until the owner starts it on the Uploads screen. Read side: `GET /api/apps/v1/models?q=&category=&limit=` and `GET /api/apps/v1/models/<id>` (metadata and a Models page link only, deleted models hidden, owner moves applied), `GET /api/apps/v1/requests` (that app's own requests). Keys are made by the owner on Settings › Connections › App keys (same pattern as HashRecall IQ's admin keys): `mfk_...`, shown once, stored only as a SHA-256 hash in `/data/app-keys/keys.json` (`MF_APP_KEYS_DIR`), revoked one at a time. The older env var `MF_APP_KEY_PERCEPTIFX` still works if set but is not needed. No active key = 503, 60 calls a minute, 20 requests a day, 50 waiting at most.

## 4a. Part looks and colour options (2026-11-26)
- Owners change a part's look in ModelForge by tapping it (Models page, Workbench): colour, finish (paint, gloss, satin, matte, chrome, brushed metal, clear glass, tinted film, mirror lens, rubber), see-through, tint, shine, metal, show/hide. One-piece models get **areas** (triangle sets picked by colour and shape around a tap).
- A look is stored apart from geometry as an append-only appearance version (`modelforge-appearance/1`); it never changes positions, normals, UVs, skins or the geometry hash. Part keys are `n<node>.p<primitive>`.
- The game reads looks in one of two ways, both signed-in GETs:
  - `/api/appearance/options?source=library&modelId=<id>`: every saved look as a colour option, keyed by **node name** (`mirror`, `body_shell#1` for the second primitive), with glTF `baseColorFactor`, `metallicFactor`, `roughnessFactor`, `alphaMode`. Option 0 is the shipped look. Parts not listed keep their shipped material.
  - `/api/appearance/glb?source=library&modelId=<id>[&version=n]`: the GLB with the look written into its materials (areas become extra primitives reusing the same vertex data). Use this when a look has areas.
- The game's own paint shop keeps working on the shipped GLB; adopting these options is a game-side change through the game's PR process.

## 4b. Creature paint (2026-11-29)
- Animals and dinosaurs can be painted per body part in the Workbench (🎨 Paint): back, belly & chest, head, crest/frill/horns, legs, feet & claws, tail, wings, plus optional spots or stripes. Colours fade into each other (Fade 0 = sharp, 1 = soft). Built for kid-friendly colour games (Edgar 2026-11-29).
- Stored in the look as `paint` (`modelforge-paint/1`): `{ regions: { back: "#ff6fb5", belly: "#8e44ff", ... }, fade: 0.6, detail: 0.75, pattern?: { type: "spots"|"stripes", color, size }, name? }`. A region left out keeps the shipped skin, so an empty paint is the shipped look exactly. `/api/appearance/options` lists `paint` on each option that has one.
- The game applies a paint with `host/public/mf-paint.mjs` (no dependencies): `paintField()` from the skinned body mesh (bind-pose positions, normals, JOINTS_0/WEIGHTS_0 and bone names) -> `paintColors(field, paint)` gives one linear RGBA per vertex -> a vertex attribute `mfPaint` read by the shader lines in `PAINT_GLSL` (MeshStandardMaterial `onBeforeCompile`). The skin texture's light/dark detail stays under the new colour. Eyes, mouth, teeth and throat meshes are never painted. Region rules follow Rig it bone names (hips, chest, neck, head, jaw, tail*, leg*, leg*_ankle, wing*).
- Nothing reaches Cross Country Chaos until Edgar approves; adopting paint in the game is a game-side PR.

## 5. Open items
- The game loader (`src/glb.js`) validates whole vehicles (wheel detection). A component-preview path (load one GLB at a given socket on an existing vehicle) is needed for fender test item 9. This is a game-side change, done by a game thread through its own PR process (`tools/merge-pr.sh`), not by ModelForge.
- Same-camera parity test (gate F): a shared camera file `{position, target, fov}` read by both Studio and a game test.
