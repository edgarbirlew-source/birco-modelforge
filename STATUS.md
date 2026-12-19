# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG are in progress. #724 is on main and is below the 2026-12-14 art bar. Nothing from #724 is superseded until a rework merges. The Lifeucate art gate is not claimed passed.
- Bakery does not pass yet. Near 11,566, far 2,312. Warm running-bond brick, a stepped parapet, a blank sign band, and a cupcake on a plinth. The windows still do not glow like the board. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/726 is not merged.
- House does not pass yet. Near 11,442, far 1,584. Full-width porch with columns, rails and steps, overhanging eaves, clapboard, a lawn and hedges. The roof still reads as a dark plane and the windows are pale. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/727 is not merged.
- One shared 512 atlas is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house near 11,442, far 1,584; bakery near 11,566, far 2,312; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.

## Apps API v1 (2026-12-18, PR pending)
- Perceptifx reads the model library and files model requests with its own key (`host/apps-api.mjs`, test `host/test-apps-api.mjs`). The owner makes that key on Settings › Connections › App keys (shown once, stored hashed, revocable; same as HashRecall IQ) and pastes it into Perceptifx's `MODELFORGE_API_KEY__PERCEPTIFX`. Requests wait there for Approve / Decline and never start a build. No active key: 503.
- One-tap Connect (PR pending): Perceptifx's Connect button opens `/api/apps/connect/authorize`; the signed-in owner taps Allow and Perceptifx swaps a 5-minute one-time code (PKCE S256) at `/api/apps/connect/token` for its own `mfk_` key, listed on Settings › Connections as "Connected from Perceptifx". Return address must match exactly (`https://perceptifx.com/api/hub/connectors/modelforge/callback`, more via `MF_APP_CONNECT_REDIRECTS`). Test `host/test-app-connect.mjs`.

## Still open
- Pickup, food truck, trees, street props, hatchback, van, and bus still need this art pass. Bakery and house are not passes yet.
- Cohen v3 (Edgar judges it). These GLBs are not in the Lifeucate game build yet.
