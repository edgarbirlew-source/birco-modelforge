# STATUS.md: ModelForge snapshot (2026-12-14)

## State
- Orders MF-UCATE-20261213-VEH and MF-UCATE-20261213-BLDG are in progress. #724 is on main and is below the 2026-12-14 art bar.
- Bakery does not pass yet. Near 11,566, far 2,312. Brick is a small warm running bond, with a stepped parapet, a blank sign band, and a cupcake on a plinth. The windows still do not glow like the board. PR https://github.com/edgarbirlew-source/birco-modelforge/pull/726 is not merged. The Lifeucate art gate is not claimed passed.
- Nothing from #724 is superseded until a rework actually merges. The house mesh in this branch is still the #724 house.
- One shared 512 atlas (albedo, roughness-metal, normal) is embedded in every GLB. Tileable brick, shingle, clapboard, paver, plank and grass, each with a normal, are in `lifeucate/dist/town/textures/`.
- The live Lifeucate game still uses its procedural builders until it loads these GLBs.
- Cohen v3 is still waiting on Edgar's look. Comet is unchanged. Nothing here overwrites an approved hash.

## Town set (triangles)
- pickup 5,776; hatchback 5,284; van 5,308; bus 5,152; foodTruck 5,828; bike 1,336.
- house 10,998; bakery near 11,566, far 2,312; shop 7,032; shop_teal 7,032; shop_coral 7,032.
- tree 1,568; tree_tall 1,568; hedge 330; bench 516; hydrant 408; lamp 352 (tip 3.2 m); bin 384; mailbox 444; planter 360.
- Bakery near is at most 12,000. Its far lod is between 1,500 and 3,000. `node lifeucate/check-town.mjs` enforces that.

## Apps API v1 (2026-12-18, PR pending)
- Perceptifx reads the model library and files model requests with its own key (`host/apps-api.mjs`, test `host/test-apps-api.mjs`). The owner makes that key on Settings › Connections › App keys (shown once, stored hashed, revocable; same as HashRecall IQ) and pastes it into Perceptifx's `MODELFORGE_API_KEY__PERCEPTIFX`. Requests wait there for Approve / Decline and never start a build. No active key: 503.
- One-tap Connect (PR pending): Perceptifx's Connect button opens `/api/apps/connect/authorize`; the signed-in owner taps Allow and Perceptifx swaps a 5-minute one-time code (PKCE S256) at `/api/apps/connect/token` for its own `mfk_` key, listed on Settings › Connections as "Connected from Perceptifx". Return address must match exactly (`https://perceptifx.com/api/hub/connectors/modelforge/callback`, more via `MF_APP_CONNECT_REDIRECTS`). Test `host/test-app-connect.mjs`.

## Still open
- House, pickup, food truck, trees, street props, hatchback, van, and bus still need this art pass.
- Cohen v3 (Edgar judges it). These GLBs are not in the Lifeucate game build yet.
