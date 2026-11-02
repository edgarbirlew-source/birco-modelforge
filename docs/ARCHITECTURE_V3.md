# BIRCO ModelForge: Architecture V3

Date: 2026-11-01.

Scope: ModelForge as a shared modeling platform for the racing game, ProPorMit IQ, and later construction products.

Labels used throughout: **CREATED / TESTED / DEPLOYED (private prototype) / PROPOSED / BLOCKED**. No percentages appear anywhere in this document. Progress is stated only as evidence (tests, files, links).

## STATUS / BLOCKER / NEXT ACTION

**STATUS.** ModelForge core is now a shared module. Two isolated prototypes run on it:

| Prototype | Evidence |
|---|---|
| Vehicle Studio (Test 1) | Browser test 16/16 re-run on 2026-11-01 |
| ProPorMit Design screen (Test 2, sample room) | Record test 25/25 and browser test 26/26 on 2026-11-01 |

Both prototypes are private artifacts. ProPorMit production and the racing game are **unchanged**.

**BLOCKERS.**

- The GitHub repo `birco-modelforge` does not exist yet (Edgar).
- F-350 identity is unknown: year, cab, box, SRW/DRW and modifications. Fender surface measurements are also missing (Edgar).
- ProPorMit integration needs Edgar's release authorisation before any change to ProPorMit.

**NEXT ACTION.**

- Edgar:
  - Create the repo.
  - Send the VIN, or the door-jamb label photo, plus the 6 fender measurements (§E).
  - Choose the integration option (§C, recommended C2).
- Claude:
  - Push the bundle.
  - Draft the contract PR as docs only.
  - Build the direct-modeling spike (§B, phase B1).

## A. Critical review of V2

| V2 element | Verdict | Why (evidence) |
|---|---|---|
| three.js browser editor with Blender headless worker; glTF as exchange | **RETAIN** | Works: 0.001 mm SubD parity, 0 non-manifold edges, 16/16 Studio test. ProPorMit independently chose three.js and glTF (`api/app/model3d.js`, three 0.160). |
| Parametric slider component (fender cage, 16 params) | **RETAIN, but not sufficient** | Fine for families of parts. It cannot express a headlamp wrap, a local crease or a flare edit (§B). |
| Hashes, append-only versions, approvals bound to a hash and owner only | **RETAIN and generalise** | Moved into `core/mf-core.mjs`. It now serves both domains, with geometry and material hashes kept separate. |
| Fender accepted against the "blueprint" gate | **CORRECT** | The blueprint is an AI-rendered sheet. Passing it proves internal consistency only. V3 relabels the gate "consistency vs unverified sheet" and adds reference-based acceptance (§E). |
| Assumed 2013 model year | **CORRECT** | Nothing verifies it. Identity must come from the VIN (10th character = model year) or the door-jamb label. |
| Single Studio UI for every consumer | **CORRECT** | ProPorMit users need plan, elevation and section views in feet, and walls, doors and casework. They do not need SubD cages. V3 keeps one core with domain modules and a UI per domain. |
| Game integration contract v0.1 | **RETAIN** | Unchanged. The game still consumes only approved releases. |
| Apprentice (5 vehicle rules, correction log) | **EXPAND** | Rules are now namespaced per domain: MF-R vehicle and A-R architecture, with no cross-inheritance. The 9-step loop is in §D.4. Its generalisation is still untested, and the docs say so. |
| Railway worker and storage (D2) | **DEFER** | Not needed until real users edit. No purchase. |
| Babylon.js spike | **DEFER and probably drop** | Both consumers already use three.js. A second engine would duplicate the viewer for no measured gain. |
| A geometry kernel (B-rep, CSG) of our own | **REJECT** | The directive says not to build a new kernel. Use what exists: three-mesh-bvh, three-bvh-csg, Blender bmesh/bevel/solidify/boolean. For IFC, ProPorMit already writes IFC4; web-ifc / IfcOpenShell come only if needed. |

**New in V3:**

- The shared core with stable minted IDs and frame/unit conversion.
- An architecture domain module with its own rules and status axes.
- An isolated ProPorMit Design screen.
- Separate acceptance lanes (§D.3).
- A tracker (§G).

## B. Modeling software: are sliders enough?

No. Sliders change the parameters of a shape that already exists. They cannot add topology or change it locally. The fender proved this: the headlamp wrap is missing because no slider can make it.

Plan (three.js in the browser for interaction, Blender worker for heavy operations, no new kernel):

| Need | Browser (three.js) | Worker (Blender bpy 5.2) | Phase |
|---|---|---|---|
| Vertex/edge/face selection on the cage | BVH raycast (three-mesh-bvh, MIT) on the cage mesh. Selection sets are stored by stable cage indices. | — | B1 |
| Move/scale/rotate selection, numeric entry, snapping (grid, vertex, edge midpoint, axis) | TransformControls (already in use) plus snap code | — | B1 |
| Extrude, inset, bevel, subdivide, loop cut | Preview on the cage, then commit as an *operation record* | bmesh.ops: extrude_face_region, inset, bevel, subdivide_edges. The worker applies it, which keeps the master authoritative. | B2 |
| Curves and profiles (crease lines, flare edge, wheel arch) | Spline editing with control points in the ortho views | Curve to mesh, and shrinkwrap onto the profile | B2 |
| Constraints and templates (symmetry, keep an edge on a socket, tangent across a seam) | Constraint list solved per edit (small, explicit rules, no general solver) | Verified on the master | B2 |
| Attachment (sockets, host faces) | Exists for sockets (fender) and walls (room) | Socket empties exist | done (prototype) |
| Live measurements and clearances | Exists (fender landmarks, room clearances); add a point-to-point tape | Surface deviation (KDTree) exists for parity | B1 |
| Version compare | Two-version overlay plus a deviation heatmap | Deviation report per vertex | B3 |
| Booleans and CSG (cut-outs, architectural openings) | three-bvh-csg (MIT) for preview | Boolean modifier for the master | B3 |

Every edit becomes an append-only operation record (`birco-op-1`, PROPOSED), so history can be replayed by the worker. An approved master is never edited in place.

**Acceptance for B1:**

- Select 4 cage faces, extrude 20 mm, undo and redo.
- Worker parity stays at or below 0.1 mm.
- No changes appear outside the selection, checked by vertex diff.

## C. ProPorMit integration architecture

### C.1 What exists (inspected read-only, main `14e3632`)

This commit is the same one deployed as Railway `propormit-iq/propormit-api` on 2026-10-31.

- **Server:** a Python standard-library HTTP server (`api/server.py`) with PBKDF2 session auth (`api/auth.py`, cookie `ppm_session`, roles). Optional `PPM_API_KEY`. Data lives on the Railway volume `/data`.
- **Plan model:** `projects/<p>/inputs/*floorplan.json`.
  - Feet. Origin at the road-face west corner. x along the road, y toward the rear.
  - Levels contain rectangular `spaces`.
  - The plan is the declared source of truth.
- **3D engine:** `engine/model3d.py`, about 1,350 lines.
  - Walls are derived from the gaps between spaces. Doors come from the plan, windows from the AI-designer concept. It also builds roofs, entries, the site and landscaping.
  - It writes IFC4, GLB and shaded views.
  - Edits are limited to entry, roof and landscape (`clean_edits`). The server rebuilds after every edit.
- **Design tab UI:**
  - `api/app/app.js` `renderDesign` (AI designer versions).
  - `model3d.js`: exterior viewer.
  - `interior3d_viewer.js`: interior walkthrough and photoreal.
  - All use three.js 0.160 from jsDelivr.
- **Library:** `standards/components/library.json`. Items carry IFC class, size in feet, BOD and source. Generic items are flagged "VERIFY".
- **Gaps relevant to the V3 tests:**
  1. IFC GlobalIds are sequential (`write_ifc` counter seeded by the output dir), so identity shifts when elements are added.
  2. There is no per-element move or resize for walls, doors, windows or casework. Edits are massing studies only.
  3. Status flags are free text in notes, not a typed vocabulary (existing/proposed, verified/assumed, and so on).
  4. The tests could not be run here (blocked in the sandbox). I have not assumed they pass.

### C.2 Options

| | C1: Embed the ModelForge Studio in the Design tab | **C2: Shared services plus a ProPorMit-specific UI (recommended)** | C3: Both |
|---|---|---|---|
| What | iframe or module of the full Studio | ProPorMit keeps its UI and engine. It loads a small ModelForge **edit module** (selection, move/resize, measure, stable IDs, versions, approvals) and reads the shared **library** | C2 now, plus a Studio deep link for authoring new library components |
| Engine duplication | None, but the UI is wrong for architecture | None: ProPorMit's engine keeps building walls and roofs, and ModelForge never rebuilds them | None |
| Risk to production | High (new UI surface) | Low: behind a flag, additive endpoints | Low, then medium |
| Fits "don't replace functioning components" | No | Yes | Yes |

**Recommendation: C2 now, C3 later.**

The tradeoff: ProPorMit stays the authority for building geometry. ModelForge becomes the authority for identity, versions, approvals and the library.

Test 2 demonstrates the C2 shape in isolation. The ProPorMit-styled screen calls only `core/mf-core.mjs` and `domains/arch/room.mjs`. The planned exchange is `toPPMExchange()`.

### C.3 Contract (PROPOSED v0.1; docs-only PR to both repos after authorisation)

| Topic | Rule |
|---|---|
| API boundary | ProPorMit calls ModelForge as a JS module, plus (later) a ModelForge service: `GET/POST /mf/v1/assets`, `/versions`, `/approvals`. ModelForge never calls ProPorMit engine internals. |
| Auth | ProPorMit session stays the user identity. The service receives a signed short-lived token (HMAC, ProPorMit secret) carrying user id and role. Only the `owner` role can record approvals. |
| IDs | `mf_id` minted once (prefix plus 16 hex) and stored in ProPorMit's plan JSON next to each space or element. IFC GlobalId is derived deterministically from `mf_id` (uuid5), fixing gap 1. |
| Geometry exchange | Intent records (room W/D/H, host wall plus offset, asset id), not meshes. Meshes (GLB) are produced by whichever engine owns the domain. |
| Materials | Finish ids from a shared finish table. Material hash is kept separate from geometry hash. |
| Units and coordinates | Records state `units` and `frame`. ProPorMit is `ppm-plan-ft` (ft, Z up). The ModelForge master is `mf-m-yup` (m, Y up). Conversion lives only in `core` (`planToMF`/`mfToPlan`, tested round trip). |
| Metadata and constraints | Typed status axes: phase, basis, maturity, discipline, intent, approval. Placement rules per asset (`placement.host`, end clearances). |
| Version sync | Append-only, with `seq` plus `g/m` labels. ProPorMit stores the `seq` it drew from. A drawing run pins that seq, the same way the run already pins rulebook versions. |
| Storage ownership | Project data stays in ProPorMit (`/data`). Shared library and asset records live in ModelForge storage (Drive now; D2 Railway later). |
| Rendering | Each app renders with its own three.js viewer. Comparison renders use the same camera and lights (§D.3). |
| Failure recovery | If ModelForge is unreachable, ProPorMit runs as today: no edit module, nothing blocked. Failed writes are queued locally and never retried with paid services. |
| Export formats | GLB (glTF 2.0), IFC4 (ProPorMit writer), DXF (ProPorMit). ModelForge adds a JSON intent record. |
| Rollback | Feature flag `PPM_MODELFORGE=0` restores today's behaviour. Railway rollback is available per deploy. |
| Mobile performance | Budget for the edit module: 150 KB of JS, first edit under 100 ms on a mid phone. Not yet measured on a real device (BLOCKED). |

## D. Shared asset and data standards

1. **`birco-asset-1`** (used in `domains/arch/room.mjs` `LIBRARY`). Fields:
   - id, category, name
   - applications[] (game, propormit, …)
   - dims plus units plus frame
   - placement constraints, ifc class
   - provenance {source, verified, note}
   - licensing, revision, approval
   - export formats

   Assets are tagged with the applications they serve. ProPorMit never reads game assets and vice versa unless both are listed.
2. **Records:**
   - `birco-assembly-1` (domain, app, frame, units, project.sample flag, components).
   - Plus the existing `birco-version-1`, `birco-approval-1`, `birco-correction-1`, `birco-rule-1`.
3. **Separate acceptance lanes**, each with its own pass/fail and evidence:
   - **Geometry:** dimensions vs reference, deviation, manifold, IDs.
   - **Materials:** PBR or finish record, material hash.
   - **Rendering:** ModelForge vs Blender vs receiving app, same camera and light rig.
   - **Optimization:** tris, draw calls, GLB size per runtime budget.
   - **Export:** round trip, units and axes.

   The master (full detail) and runtime versions (LODs) are separate records linked by `derived_from`.
4. **Apprentice 9-step verified loop.** The loop is:
   1. Owner correction.
   2. Record (`birco-correction-1`).
   3. Classify by domain.
   4. Propose a rule.
   5. Write a check.
   6. Test it on the originating case.
   7. Test it on a held-out case.
   8. Owner accepts the rule.
   9. The rule runs on every save.

   Game rules (MF-R…) and construction rules (A-R…) live in separate files.

   The current state is described as "stored corrections with checks". It is not described as learning until step 7 passes on held-out cases. So far no rule has been generalisation-tested.

   No agent can perform step 8, and no agent can approve a master. `VersionStore.decide` refuses an approval without a verified human, and this is tested.

## E. F-350 fender correction plan (measurable)

1. **Identify the truck** (gating). Needed: the VIN, or a photo of the door-jamb label. That gives the model year from the 10th VIN character, plus cab, box and SRW/DRW. Also say which aftermarket flares, lift or bumper are fitted.

   This matters because Super Duty generations use different front fenders: the steel-body generation before 2017, the aluminum body from 2017, and the redesign from 2023. Until the truck is identified, the current geometry stays "unverified generic Super Duty".
2. **OEM references** (once identified):
   - Ford media tech-spec sheets and the Ford Body Builders Layout Book give wheelbase, overall length and height, and front overhang per configuration. These set the overall frame.
   - Ford parts catalogues and diagrams give part numbers and the fender-to-headlamp, hood and door mounting points.
   - No published source gives the fender surface itself.

   Each reference is stored with URL, retrieval date, configuration and a confidence level (OEM-published / measured / estimated).
3. **Measurements still needed after OEM data:** 6 instead of the original 8. Wheelbase and overall length come from OEM data once the configuration is known.

   | # | Measurement |
   |---|---|
   | F1 | Arch radius at the lip (or 3 points on the lip) |
   | F2 | Arch-top height from the ground (at the published tire size) |
   | F3 | Fender top height at the cowl |
   | F4 | Fender top height at the headlamp |
   | F5 | Hood-seam to door-seam length at the beltline |
   | F6 | Body half-width at the fender shoulder |

   Plus 4 photos (side, front three-quarter, top-down at the headlamp, close-up of the flare edge), each with a tape in frame.
4. **Modeling:**
   - Headlamp wraparound: a new cage region using B2 inset/extrude.
   - Shoulder crease and flare edge: curve profiles.
   - Thickness: the current solidify at 0.9 mm, to be checked against the part.
   - Seams and attachment to hood, door and headlamp via sockets.
5. **Acceptance.** All of the following must hold, and none can be satisfied by matching the AI sheet:
   - Calibrated ortho overlays in the 3 views, using a scale from a known dimension.
   - Silhouette IoU of at least 0.97 per view against the photos.
   - Landmarks F1–F6 within ±5 mm (arch radius ±8 mm).
   - Surface deviation at or below 5 mm (95th percentile) vs any scan, if a scan becomes available.
   - Gap/flush to hood, door and headlamp sockets at or below 3 mm.
   - Owner stage-B approval recorded by Edgar.

   Until then the status stays **draft, unverified**.
6. **Test 1 (vehicle)** stays green: create, edit, save, restore, validate and export without touching other components. The Studio test 16/16 was re-run on 2026-11-01.

## F. Smallest safe ModelForge-powered ProPorMit Design demo

- **CREATED and TESTED (isolated prototype, private):** https://claude.ai/artifact/8dQ4Ar8cX9wJhFudzzZSzg
  - Source: `propormit-design/index.html`, `core/mf-core.mjs`, `domains/arch/room.mjs`.
  - Fictional sample project "Office 101" (12 × 14 × 9 ft): 4 walls, a 3-0 × 7-0 door, a 4-0 × 4-0 window and a 36 in base cabinet. No production data.
  - Views: plan, interior elevation (any wall), section, and 3D with click-to-select.
  - Edits: room W/D/H, cabinet drag along walls with 1 in snap, wall change, finishes, undo/redo, save version, restore and reopen.
  - Exchange JSON in ProPorMit plan feet.
  - Status banner and per-component pills: proposed, assumed, conceptual, architectural, design intent, unapproved.
  - Rules A-R001–A-R007. A cabinet in a door swing is **reported, not silently moved**.
- **Evidence:**
  - `evidence/arch_room/record_test.json` (25/25).
  - `evidence/arch_room/browser/results.json` (26/26), including drag, door-swing conflict, finish hash split, save then reopen in a new page with identical IDs, dimensions and hashes, restore appending, 3D pick, and phone layout.
  - Screenshots in the same folder.
- **Next safe step (PROPOSED, needs authorisation):** a flag-gated read-only route in ProPorMit that opens this screen for a project's `owner-floorplan.json` room, without writing back. Write-back comes only after the contract (C.3) is approved.

## G. Development tracker

| ID | Phase | Item | Acceptance | Evidence | Depends on | State | Next action |
|---|---|---|---|---|---|---|---|
| V1 | Viability | Viability summary updated for the shared-platform scope | Owner reads it | This doc §A, §C | — | CREATED | Edgar review |
| P1 | Prototype | Vehicle Studio (Test 1) | 16/16 browser test | `evidence/studio_test/results.json` | — | TESTED, DEPLOYED (private) | Keep green |
| P2 | Prototype | Shared core (identity, frames, hashes, versions, approvals) | Record tests | `tests/arch_room.test.mjs` 25/25 | — | TESTED | Move Studio onto core VersionStore |
| P3 | Prototype | ProPorMit Design screen (Test 2) | 26/26 browser test | `evidence/arch_room/browser/` | P2 | TESTED, DEPLOYED (private) | Owner tries it |
| P4 | Prototype | Direct modeling B1 (select, extrude, snap, tape) | §B B1 criteria | — | P1 | NOT STARTED | Start after this doc |
| R1 | Research: technical | F-350 identity plus OEM references | VIN-derived config; sources logged | — | — | IN PROGRESS | VIN received 2026-11-02: 2013 F-350 crew cab DRW 4x4 6.7 diesel (docs/VEHICLE_IDENTITY.md); next, OEM dimensions |
| R2 | Research: technical | Fender measurements F1–F6 plus photos | Received with tape in frame | — | R1 | BLOCKED | Edgar |
| R3 | Research: technical | Real-phone performance | Edit module budget met on 2 phones | — | P3 | BLOCKED | Edgar opens prototype on a phone |
| R4 | Research: legal | Licences for three-mesh-bvh, three-bvh-csg (MIT), Blender GPL boundary (separate process) | Entries in LICENSES.md | `docs/LICENSES.md` (Blender done) | — | NOT STARTED for the two MIT entries | Add them before B1 code lands |
| R5 | Research: market | Construction visualisation and estimating comparables | Short memo with sources | — | — | NOT STARTED | Queue for Perplexity/Grok bot (pickup to be verified) |
| I1 | Integration | ProPorMit contract v0.1 (C.3) | Edgar approves | This doc §C.3 | — | PROPOSED | Docs-only PR after authorisation |
| I2 | Integration | Stable IFC GlobalIds from mf_id in ProPorMit | Adding an element changes no other GlobalId | — | I1 + release auth | PROPOSED | — |
| I3 | Integration | Flag-gated read-only ModelForge room view in ProPorMit | Off by default; rollback by flag | — | I1 + release auth | PROPOSED | — |
| G1 | Governance | Repo `birco-modelforge` | Exists; bundle pushed | — | Edgar | BLOCKED | Edgar creates repo |
| G2 | Governance | AgentBridge config entry for ModelForge | Lines added by the maintainer | `docs/STATUS.md` | Edgar | PROPOSED | Edgar or the maintainer |

**Production readiness:** none. Every item above is prototype or research. Nothing has been released to ProPorMit or the game.

Sources for §E: [Ford 2021 Super Duty tech specs](https://media.ford.com/content/dam/fordmedia/North%20America/US/product/2021/super-duty/21-Super-Duty-Pickup-Tech-Specs.pdf), [2013 F-350 dimension listings](https://www.autopadre.com/vehicle-dimensions/ford-f-350/2013-super-duty-drw-crew-cab-xlt-22133), [2013 Ford Truck Body Application Guide](https://manuals.plus/m/b1e8aab9361d792a0bb20112d3c9ff7531214b52934442b1cbe595073769143c). These were found by search but not yet downloaded and logged as references. That happens in R1, once the configuration is known.
