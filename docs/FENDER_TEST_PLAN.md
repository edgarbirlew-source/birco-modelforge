# First modeling test — F-350 driver-side front fender (`f350.fender_FL`)

Date: 2026-11-01. Scope: one component only. The rest of the truck is not regenerated.
Studio: https://claude.ai/artifact/4VZCmtUwskNxMmG9E78oQJ (private).

## Stage 0 — references (BLOCKED on owner input)

Current source for every number: `car-game@vehicle-assets-f350:assets/vehicles/f350/param/blueprint_f350.json`, read off an AI-rendered side view scaled to a **recalled** Ford overall length (6.76 m). Front/rear views of that sheet are ~25% too wide and show single rear wheels on a dually (V1 findings). **No accuracy to the real truck is claimed.**

Needed (tape measure on the owner's truck, driver side, truck on level ground, tyres at normal pressure):

| # | Measurement | Used for | Current value (unverified) |
|---|---|---|---|
| M1 | Front bumper face to front axle centre (horizontal) | `axle_y` | 0.96 m |
| M2 | Ground to wheel-arch lip, highest point | `axle_z + arch_r` | 1.105 m |
| M3 | Wheel-arch width at lip, front to rear edge, measured at fender bottom | arch radius | ≈0.97 m |
| M4 | Ground to fender bottom edge just ahead of the wheel | `bottom_z` | 0.86 m |
| M5 | Ground to fender top at the headlamp and at the cowl/hood hinge | `top_front_z`, `cowl_z` | 1.58 / 1.73 m |
| M6 | Fender front edge to door front gap (horizontal) | `y_front`, `y_rear` | 1.53 m |
| M7 | Overall width across front fenders (not mirrors) | `half_w` | 2.00 m |
| M8 | Tyre size from the sidewall | wheel placeholder | LT 37×12.50R20 (blueprint text) |

Plus: model year and trim, flare yes/no (stock or aftermarket), and 4 photos taken square-on (driver side, front, top-down from a ladder if possible, 3/4) with a tape measure visible in frame for scale.

## Ten demonstration items

| # | Item | How it is shown | State | Evidence |
|---|---|---|---|---|
| 1 | Accurate dimensions and curvature | Landmark gate (7 landmarks, mm deltas) runs live in Studio | **TESTED against the unverified blueprint only** (all pass: edges 0 mm, arch top 0 mm, arch radius max 6.8 mm, width −0.9 mm). Real accuracy BLOCKED on Stage 0 | `evidence/studio_test/results.json`; Studio Geometry tab |
| 2 | Editable geometry and subdivision controls | 15 parameters with provenance badges, cage vertex nudges (±1/±5 mm), subdivision level 0–3, creases on hood seam / shoulder / wheel lip | **TESTED** (param edit changes geometry hash; undo/redo restore it) | test items 4–5 |
| 3 | Correct wheel-opening geometry | Arch is a circle about the axle meeting the fender bottom ahead and the rocker behind, with a 40 mm return flange; sharp corners at arch ends; subdivision shrink compensated (rule MF-R001) | **TESTED** vs blueprint (arch top exact, radius within 6.8 mm). Arch shape (round vs squared) needs owner photos | worker report, six-view board |
| 4 | Proper attachment references | 7 sockets: hood hinge, cowl, rocker, headlamp, bumper, flare, axle reference | **CREATED** (positions derived from blueprint; no neighbours yet to fit) | Studio Sockets toggle; GLB child nodes |
| 5 | Independent paint and material changes | Material tab: presets, metallic, roughness, clear coat | **TESTED**: material change leaves geometry hash unchanged (`e2913f5b` before and after; material `396fbc77`→`740ba7d6`) | test item 4 |
| 6 | Six-view visual inspection | Studio 6-up view; Blender Cycles six-view renders | **TESTED** (renders) | `evidence/fender_FL/six_view_board.jpg`, `evidence/studio_test/desktop_six_view.png` |
| 7 | Comparison against approved references | Left-view overlay of the AI reference (labelled not dimensionally trusted) | **PARTIAL**: overlay works; there is no *approved* reference yet. Visible finding: the real fender wraps around the headlamp, the cage front edge is straight | `evidence/studio_test/desktop_left_reference.png` |
| 8 | Export and reimport without loss of identity | GLB export → GLTFLoader reimport: node name, component id, both hashes, 7 sockets, identical vertices, material name | **TESTED** (7/7 checks) | test item 8; worker GLB `fender_FL_master.glb` with extras |
| 9 | Rendering in ModelForge and in the existing game | Studio (three.js PBR) and Blender Cycles both render it. Game: not run | **NOT STARTED in game**. The game's GLB loader expects a whole vehicle with wheel nodes; a component preview path in the game is needed (integration contract §5) | — |
| 10 | Version preservation and rollback | Append-only versions with separate geometry/material hashes; restore; approvals bound to hash; edits after approval become a new draft | **TESTED** | test items 6–7 |

Count: 6 items tested (2, 3, 5, 6, 8, 10), 1 tested against unverified numbers only (1), 1 created (4), 1 partial (7), 1 not started (9).

## Geometry gate (current definition, `birco-metrics/1` component landmarks)

| Landmark | Tolerance |
|---|---|
| Front edge, rear edge (yff) | 5 mm |
| Lowest point (rocker corner) | 5 mm |
| Highest point (cowl corner) | 20 mm (crown included) |
| Outer half width | 5 mm |
| Arch top | 10 mm |
| Arch radius, max deviation along lip | 12 mm |
| Topology (worker) | 0 non-manifold edges; quads only on the cage |

Tolerances are a proposal for owner review. They become binding only after Stage 0 references are approved.

## Next steps on the fender
1. Edgar: Stage 0 measurements and photos (above).
2. Claude: update parameters to owner-measured values (badges turn green), add headlamp notch and hood-hinge flange detail, re-run gate and worker, request stage B approval in Studio.
3. Game-side component preview (contract §5) to complete item 9.
