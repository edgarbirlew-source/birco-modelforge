# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Lifeucate town set is baked in `lifeucate/dist/town/` from `lifeucate/kit/town/` (orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG). No paid image-to-3D and no RunPod jobs. Provenance names generator commit 67036090. PR: https://github.com/edgarbirlew-source/birco-modelforge/pull/724
- One shared 512 atlas (albedo, roughness-metal, normal) is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs. The art gate is not claimed passed.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house 10,998; bakery 7,196; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.
- Motor vehicles are under 6,000 triangles. The house is under 18,000. `node lifeucate/check-town.mjs` enforces the spec budgets.

## Reference views
- Sheets are in `lifeucate/refs/`. Front, side and back paintings are packed into the shared atlas and mapped onto each mesh. `node lifeucate/test-reference.mjs` still checks the cameras, the silhouette fit and the projection.
- Edgar's dimension specs and dimensioned sheets are in `lifeucate/refs/dims/` (metres, Y-up, +Z front, origin at ground centre). `check-dims.mjs` fails a GLB whose box is more than 3% off `bounding_box_xyz_m`. The bakery box is 6.18 x 5.56 x 5.16 against 6.06 x 5.61 x 5.06. The mesh is still a projected box with a pink cupcake sphere, so it does not pass the board. #726, #727, #729 and #730 stay unmerged. The art gate is not claimed passed. QUEUE is still open.

## ModelForge gained
- Beveled-box and wall-opening builders, a shared PBR atlas, low-poly GLB export with triangle and size checks, and `lifeucate/render-board.mjs` to frame a model beside the style board.

## Apps API v1 (2026-12-18, PR pending)
- Perceptifx reads the model library and files model requests with its own key (`host/apps-api.mjs`, test `host/test-apps-api.mjs`). The owner makes that key on Settings › Connections › App keys (shown once, stored hashed, revocable; same as HashRecall IQ) and pastes it into Perceptifx's `MODELFORGE_API_KEY__PERCEPTIFX`. Requests wait there for Approve / Decline and never start a build. No active key: 503.
- One-tap Connect (PR pending): Perceptifx's Connect button opens `/api/apps/connect/authorize`; the signed-in owner taps Allow and Perceptifx swaps a 5-minute one-time code (PKCE S256) at `/api/apps/connect/token` for its own `mfk_` key, listed on Settings › Connections as "Connected from Perceptifx". Return address must match exactly (`https://perceptifx.com/api/hub/connectors/modelforge/callback`, more via `MF_APP_CONNECT_REDIRECTS`). Test `host/test-app-connect.mjs`.

## Still open
- Cohen v3 (Edgar judges it). PDF 15/17/19 and Comet stay as in the 2026-12-06 note until Edgar says resume.
- These GLBs are not in the Lifeucate game build yet.
