# BIRCO ModelForge — Architecture V2

Date: 2026-11-01. Owner: Edgar (BIRCO, Inc.). Prepared by Claude.
Supersedes: *Game 3D Modeler — Architecture Assessment and Development Plan V1* (2026-11-01), revised per *BIRCO Game 3D Modeler — Architecture Correction Prompt*.

Status labels used throughout: **CREATED** (exists, not yet independently tested), **TESTED** (a test was run today and the result is recorded), **DEPLOYED** (reachable at a URL), **PROPOSED** (design only), **BLOCKED** (cannot proceed without a named input). No percentages are invented; progress counts acceptance items with evidence.

---

## STATUS / BLOCKER / NEXT ACTION

| | |
|---|---|
| STATUS | ModelForge is set up as its own product, separate from the racing game. A working Studio prototype is DEPLOYED as a private claude.ai artifact, and the first component (F-350 driver-side front fender, `f350.fender_FL`) exists as an editable subdivision master built by a Blender worker. 16 of 16 Studio acceptance checks pass headless. |
| BLOCKER | (1) The GitHub repository `birco-modelforge` does not exist yet and this session cannot create repositories. (2) No trusted F-350 measurements exist: every fender dimension comes from an AI-rendered sheet scaled to a recalled length. |
| NEXT ACTION | Edgar creates the empty repo; Claude pushes the prepared scaffold. Edgar supplies Stage 0 references (tape measurements or manufacturer drawing) so the fender gate can claim real accuracy. |

---

## 1. What changed from V1 (change log)

| V1 section | V2 action | Why |
|---|---|---|
| Executive summary (four separate things) | **Retain** as the audit baseline | Still accurate for the game repo at `cc43d44`. |
| Recommendation: own orchestration, use proven geometry engines | **Retain, strengthened** | Proven today: Blender 5.2.3 headless built the SubD master in 0.1 s; the browser preview matches it to 0.001 mm. |
| Part 1 audit (tests, branches) | **Retain** as evidence; V2 adds its own tests (section 11) | V1 re-ran game tests; V2 does not modify the game. |
| Part 2A geometry (half-edge editor in browser) | **Revise**: structured parametric cage + Catmull-Clark first; general half-edge editing deferred | A structured quad cage is enough for hard-surface panels and gives exact browser/Blender parity. General topology editing is Phase 3+. |
| Part 2B component model | **Retain**, implemented for one component | `birco-component/1` record, sockets, hashes and placement-vs-geometry separation are live in Studio. |
| Part 2C reference accuracy | **Retain, made a gate (Stage 0)** | Correction §3/§5: AI renders are flagged and never treated as dimension sources. |
| Part 2D graphics | **Revise**: one material record, two renderers, same-camera parity test is a gate (F) | Correction §9. |
| Part 2E workspace | **Retain**, desktop + phone layouts built | Correction §10. |
| Part 2F AI | **Retain** with "AI proposes, deterministic tools build, gate measures, Edgar approves" | Unchanged principle. |
| Part 3 categories | **Revise**: per-category recipe table (section 7), validation order fender → building module → cliff → creature | Correction §12. |
| Part 4 upgrades/marketplace | **Retain as PROPOSED**, hidden parts as envelopes | Correction §7. Marketplace/payments stay OFF. |
| Part 5 game integration | **Revise** into a written contract (`INTEGRATION_CONTRACT.md`) | Owner directive §8: game consumes releases; never edits masters. |
| Part 6 phases 0–8 | **Replace** with acceptance gates A–H (section 9) and a prototype-first order | Correction §1, §13. |
| Phase 3 "hood first" | **Remove**; replaced by driver-side front fender | Correction §3. |
| Part 7 technology | **Retain**, with licenses re-checked today (`LICENSES.md`) | |
| Part 8 data structures | **Retain**, extended with `birco-version/1`, `birco-correction/1`, `birco-rule/1` | Needed for apprentice and approvals. |
| Part 9 critical review | **Retain** all 13 points; point 13 (learning) is now a defined loop (section 8) | Correction §8. |
| Storage "Cloudflare R2 + D1 (proposed)" | **Revise**: prototype uses the artifact's shared store; production storage is an owner decision with a quote (D2/D9) | No spend without a quote. |

## 2. Product identity (CREATED)

| Item | Value | State |
|---|---|---|
| Product | BIRCO ModelForge | CREATED |
| Application | ModelForge Studio | DEPLOYED (prototype 0.1, private) https://claude.ai/artifact/4VZCmtUwskNxMmG9E78oQJ |
| AI assistant | ModelForge Apprentice | CREATED (rule engine v0 inside Studio; 5 rules) |
| Asset library | ModelForge Library | PROPOSED (first entry: `f350.fender_FL`) |
| Repository | `edgarbirlew-source/birco-modelforge` | BLOCKED: repo not created (scaffold ready in project files `modelforge/`) |
| Drive | BIRCO / Subsidiaries / Birco ModelForge (`1sh9ALN1gvsjZNNYywTzXZuW0vODmdHk7`) | CREATED by project setup; subfolders added by Claude |
| Coordination | AgentBridge config has no ModelForge entry yet | Gap recorded; proposed config line in `STATUS.md` |

ModelForge is **not** the racing game. The game (`edgarbirlew-source/car-game`, Cross Country Chaos) was inspected read-only. Nothing in it was changed, moved or deleted.

## 3. System diagram

```
                ┌──────────────────────── BIRCO ModelForge (independent product) ───────────────────────┐
 Edgar ◄──────► │ ModelForge Studio (browser: three.js viewport, desktop + phone)                         │
 phone/desktop  │   tree · 6 views · gizmos · cage edit · reference overlay · material · versions · review │
                │──────────────────────────────────────────────────────────────────────────────────────────│
                │ Asset Service: components, versions, hashes, approvals, sockets, slots   (store: §6)    │
                │ Validation Gate: birco-metrics/1 landmarks · topology · budgets · contract tests          │
                │ Apprentice: corrections → root cause → rule → test → blind retest                         │
                └──────┬──────────────────────┬────────────────────────┬─────────────────────┬─────────────┘
                       │ cage JSON            │ (optional, cost-gated) │ approved release    │
               Geometry Worker          AI helpers               Exporter                  Storage
               Blender 5.2 headless     image-to-3D guide,       glTF-Transform,           records + files
               SubD, bevel, UV, bake    SAM masks, textures      meshoptimizer, LODs
                                                                       │
                                                                       ▼
                                            Release manifest (pinned versions, GLB per asset/component)
                                                                       │  read-only
                                                                       ▼
                                          Racing game (car-game): imports releases, reports defects
```

Dependency order (what must exist before what):

```
Stage 0 references ─┐
Tech spike (A) ─────┼─► Viewport + durable save (B) ─► Fender geometry gate (C) ─► Material gate (D)
                    │                                        │                          │
                    └────────────────────────────────────────┴─► Assembly, no collateral edits (E)
                                                                     │
                                         Game render parity (F) ◄────┘ ─► Phone measured (G) ─► Unseen asset + apprentice (H)
```

## 4. Technology decisions

| Need | Selected | Alternatives | Evidence today | State |
|---|---|---|---|---|
| Browser viewport | **three.js 0.170** (MIT) | Babylon.js 9 (Apache-2.0): equal candidate | Studio runs on it: PBR clear coat, env lighting, TransformControls, GLTF export/import, 16/16 tests | TESTED. Babylon spike still owed (gate A item) |
| Master geometry | **Blender 5.2.3 headless** (`bpy`, GPL-3.0, run as a separate process) | Own kernel (rejected), OpenCASCADE (later, CAD-exact only) | Built `fender_FL` SubD level 2 + 0.9 mm solidify in 0.11 s, 0 non-manifold edges | TESTED (in this sandbox; no persistent worker) |
| Browser SubD preview | Own structured-grid Catmull-Clark (~60 lines) | OpenSubdiv WASM | Matches Blender within 0.001 mm on 1,681 points | TESTED |
| Booleans | Manifold (Apache-2.0) | Blender Exact | Not needed for the fender | PROPOSED |
| UV / bake | Blender (bake), xatlas (MIT) for packing | — | Not started | PROPOSED |
| Pipeline | glTF 2.0 / GLB; glTF-Transform (MIT); Khronos glTF-Validator (Apache-2.0); meshoptimizer (MIT) | — | Studio GLB round trip keeps names, extras, sockets, vertices | TESTED (Studio export) |
| Records store (prototype) | claude.ai artifact shared store with access rules: anyone editing writes versions; **only the owner writes approvals** | IndexedDB (one browser) | Rule verified: an Editor-level write to `approvals` is refused | DEPLOYED |
| Records + files (production) | Railway Postgres + object storage, or Cloudflare D1 + R2 | — | Not quoted | PROPOSED, owner decision D2 |
| Geometry worker host | Railway service (Docker, bpy) | Cloudflare Containers, a VPS | Not quoted | PROPOSED, owner decision D2 |

Do not build what proven libraries do: subdivision, bevels, booleans, UVs, baking and glTF writing all come from Blender and listed libraries. BIRCO owns the workflow, schema, measurements, approvals, apprentice records, library and contracts.

## 5. Data model

Existing (V1, kept): `birco-asset/1`, `birco-component/1`, `birco-material/1`, `birco-reference/1`, `birco-approval/1`, `birco-upgrade/1`, `birco-metrics/1`.
New in V2 (JSON Schemas in `schemas/`):

- `birco-version/1` `{component, label "gN.mM", gHash, mHash, gChanged, mChanged, note, gate[], state, at, by}`. Append-only.
- `birco-correction/1` `{component, category, note, gHash, mHash, evidence[], root_cause?, rule_id?, at, by}`.
- `birco-rule/1` `{id, title, origin_correction, check (code ref), test (file#name), evidence, generalisation: {unseen_assets_tested, caught, missed}}`.

Hash definitions (decided in V2):
- **Geometry hash** = SHA-256 of the canonical cage (1 mm quantised positions, cage offsets applied) + subdivision level + crease rows. Placement (move/rotate/scale in the assembly) and material are excluded by construction.
- **Material hash** = SHA-256 of the canonical PBR record.
- **Export hash** = SHA-256 of the exported mesh vertices (1 mm), recorded by the worker; identifies a specific build, not the master.

## 6. Deployment and storage plan

| Layer | Prototype (now) | Production (PROPOSED, needs D2 quote) |
|---|---|---|
| Studio app | Private claude.ai artifact (DEPLOYED) | Static site on Cloudflare Pages or Railway, separate project from the game |
| Records (versions, approvals, corrections) | Artifact shared store; approvals owner-only | Postgres on Railway (row-level audit, append-only tables) |
| Files (cages, masters, textures, GLB releases) | GitHub repo (`evidence/`, small files) | Object storage (R2 or Railway volume/S3-compatible); Git LFS rejected for masters (cost, history bloat) |
| Geometry worker | Run in a Claude sandbox per session (bpy wheel, ~1 GB) | One persistent CPU container with bpy, HTTP job queue, job log per operation |
| Release to game | GLB + manifest committed to the game repo by a game-side PR | Same, automated by a release job that only reads approved versions |

Nothing in this plan has been purchased. Railway and Cloudflare connectors exist in this workspace; no service was created.

## 7. Category recipes (shared schema, different methods)

| Category | Primary method | Component depth | Gate preset | Validation order |
|---|---|---|---|---|
| Vehicles | Parametric quad cage per panel → SubD (Blender) | Full visible panels; hidden parts as envelopes | Landmarks + section profiles + silhouette (one agreed measure) | **1. F-350 fender (now)** |
| Vehicle accessories / upgrades | Parametric component with sockets | Visible only when selected and approved | Socket fit + envelope collision | after vehicle |
| Buildings / structures | Modular kit on a grid; booleans for openings | Kit piece | Grid snap, opening sizes | **2. outpost_hut module** |
| Roads / tracks | Spline generator (game `track.js` logic is reused as reference) | Segment | Width, camber, seams | later |
| Terrain / cliffs | Heightfield + erosion; hero rock sculpt guide | Tile / chunk (no vehicle-style parts) | Silhouette, scale, budget | **3. basalt_cliff** |
| Vegetation | Procedural generators + card LODs | Species / prefab | Budget, LOD silhouette | later |
| Creatures | Visual-hull / AI guide → retopology → skeleton | Rig-level | Proportions, deformation | **4. T-rex** |
| Collectibles / props | Small parametric or sculpt | Few parts | Budget | later |

## 8. ModelForge Apprentice (learning architecture)

A stored list of corrections is **history, not learning**. The apprentice is a loop with evidence at each step:

1. **Candidate**: a component version (hashes recorded).
2. **Automatic audit**: gate + all active rules run on every change (Studio Apprentice tab).
3. **Owner correction**: Edgar or a reviewer records a correction with category and evidence (`birco-correction/1`).
4. **Root cause**: written against the correction (which parameter, rule or tool caused it).
5. **Accepted rule**: a deterministic check (`birco-rule/1`) with a code reference.
6. **Regression test**: the original defect is preserved as a failing fixture; the rule must catch it.
7. **Blind retest**: the rule runs on an asset it has never seen. Only then is it counted as "learned", with caught/missed counts shown.

Phase 1 uses deterministic rules and retrieval of verified examples only. Statistical training (fine-tuning) is a separate future phase that needs data rights, cost review and owner approval. The apprentice may **propose** edits, never approve them, and can never write an approved master (enforced by append-only versions and owner-only approvals).

Rules live today (Studio, all with origin and evidence): MF-R001 subdivision shrinks curved boundaries (found today on the fender: lip 9.5 mm inside the arch; fixed by `fitArchCompensation`); MF-R002 material edits never change geometry; MF-R003 AI renders are not dimension sources; MF-R004 one versioned gate measure; MF-R005 never overwrite an approved version. Generalisation count for all five: 0 unseen assets tested.

## 9. Roadmap: acceptance gates A–H

| Gate | Acceptance criteria | Evidence required | State |
|---|---|---|---|
| A · Technology spike + license/cost register | three.js viewport with PBR running; Blender worker builds a component; parity measured; Babylon comparison spike; license register; worker hosting quote | test logs, worker report, register, quote | 3 of 5 items with evidence (three.js, worker, register). Babylon spike and quote open |
| B · Interactive viewport, durable save | tree, 6 views, gizmos, undo/redo, versions survive reload and another device | Studio tests; save on device 1, read on device 2 | Built and tested headless; cross-device read not yet observed |
| C · Fender geometry gate | Stage 0 references approved; one agreed dimensional/topology gate passes; 0 non-manifold edges; Edgar stage B approval | metrics, overlays, approval record bound to geom hash | Passes against the **unverified** blueprint only; BLOCKED on Stage 0 |
| D · Material gate | Paint/clear coat approved; geometry hash unchanged by material edits | hash test, renders, stage C approval | Hash test passes; no approval yet |
| E · Assembly, no collateral edits | Fender fitted to approved neighbours via sockets; editing fender leaves neighbours' hashes unchanged | hash report | Sockets exist; neighbours not modeled (wheel placeholder only) |
| F · Game render parity | Same-camera Studio vs game screenshot within documented tolerance | screenshot pair, tolerance doc | Not started (game loader expects whole vehicles) |
| G · Phone performance | Frame time, memory, load time, touch on 2 real phones | device measurements | BLOCKED: no device measurements |
| H · Unseen asset + apprentice | Next asset (outpost_hut module) built; apprentice catches the known fender defects on it | rule hit log | Not started |

Prototype work (gates B, D partly) proceeds now; it needs no spend or production release.

## 10. Conflicts, unresolved assumptions and owner decisions

Conflicts found:
1. **Rules of Engagement R21** says ChatGPT/Codex delegates coding to Grok Bot and research to Perplexity. This project was set up directly by Claude in a Claude project thread. No agents were dispatched; no pickup is claimed.
2. **R16** asks for the StewardOne tracker format. The live Project Tracker (`birco-project-tracker`) was not modified. Studio has its own Status tab with evidence-based bars; adding a ModelForge tab to the Project Tracker is a follow-up.
3. **AgentBridge config** has no ModelForge entry and no ModelForge work-order folders. Rule 5 of the config forbids unrequested writes; the config was not edited. Proposed line is in `STATUS.md`.
4. **Game rule "no npm packages" (2026-10-29)** applies to the game. ModelForge is a separate product and uses libraries (V1 decision D1, recommended yes). The game keeps its own rule.
5. **The approved F-350 gate (2026-11-01 01:27)** is a whole-vehicle silhouette gate with an inconsistent overlap measure. The fender uses a component landmark gate. Which silhouette measure governs vehicles is decision D7.

Unresolved assumptions (all marked in Studio):
- Truck: F-350 crew cab long bed DRW, model year treated as 2013 (from V1); not verified against the owner's truck.
- Every fender dimension is derived from an AI image or recalled figure (`blueprint_f350.json`). Accuracy to the real truck is **not claimed**.
- The real fender wraps around the headlamp; the cage has a straight front edge (visible against the reference overlay). Needs a headlamp notch once references exist.
- Front flare: the hero render shows a wide black flare; Studio treats it as a separate optional component (`mount_flare` socket).

Owner decisions (only these need Edgar):

| # | Decision | Recommendation |
|---|---|---|
| D0 | Create the empty GitHub repo `birco-modelforge` (private) | Yes. One click on github.com/new; Claude pushes the scaffold |
| D1 | Libraries allowed in ModelForge (three.js, Blender, Manifold, glTF-Transform, meshoptimizer) | Yes (already used in the prototype) |
| D2 | Persistent geometry worker + production storage: get quotes (Railway vs Cloudflare) | Approve getting quotes; no spend until quote reviewed |
| D6 | Master F-350 reference source: owner tape measurements of the fender (list in `FENDER_TEST_PLAN.md`) or manufacturer body drawing | Owner measurements of 8 fender points |
| D7 | One vehicle silhouette measure for gates (raw IoU vs floor-band-excluded) | Raw IoU with an approved floor mask, both logged during migration |
| D5 | Human 3D artist for hero vehicles (quote) | Decide after gate C on the fender |

## 11. Evidence index (today)

- Studio acceptance test `tests/studio.test.mjs`: 16/16 PASS (headless Chromium, desktop 1440×900 and phone 412×915). Results and screenshots: `evidence/studio_test/`.
- Worker report `evidence/fender_FL/worker_report.json`: Blender 5.2.3 LTS, cage 100 quads / 30 crease edges, master 3,360 quads, 0 non-manifold edges, browser-vs-Blender parity max 0.001 mm, build 0.11 s.
- Six-view Cycles renders: `evidence/fender_FL/six_view_*.png`, board `six_view_board.jpg`.
- Shared store rule check: Editor-level write to `approvals` refused (2026-11-01).
- Game repo inspected read-only at `main cc43d44`, branches `vehicle-assets-f350`, `feat/expanded-view`.
