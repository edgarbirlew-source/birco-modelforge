# BIRCO ModelForge: status (updated 2026-11-03, AI image-to-3D generator core)

STATUS:
- 2026-11-06, GT40 CANDIDATE G4 PHOTOREAL (prototype, 14/14 gates PASS, photoreal match 7/8 photos, NOT sent to the game;
  Edgar 14:39Z + 15:43Z): docs/GT40_G4.md, evidence/gt40_g4/. App dropdown entry "GT40 G4 photoreal" opens
  /workbench/gt40.html (outdoor / studio / owner-photo light, contact shading, owner spec form). Even UV layout with a
  checker gate (recon/gt40_body/uv4.py), clear-coat paint, dark panel gaps, black mesh, spoiler lip, metal wheels,
  transmission glass, owner specs that rebuild the model (owner.py). Photo 03 (left) fails colour dE 10.7.
- 2026-11-06, GT40 CANDIDATE G3 (prototype, all 12 gates PASS, NOT sent to the game; Edgar's G3 list of 13:22Z):
  docs/GT40_G3.md, evidence/gt40_g3/, app models gt40_g3_lod0/1/2. Same shape as G2. Clean paint (recon/gt40_body/livery3.py):
  photos only give lighting-normalised colours and decal positions, then solid blue/orange and vector decals on an 8k atlas.
  One continuous stripe (rear glass split, louvres moved off it), closed door-cut roof, lighter tinted glass with a visible
  interior, small door mirrors. Tris 77.3k / 39.6k / 20.6k. tests/gt40_g3_test.py 18/18.
- 2026-11-06, GT40 CANDIDATE G2 (prototype, all 8 gates PASS, NOT sent to the game; replaces G1, rejected by Edgar 04:00Z):
  docs/GT40_G2.md, evidence/gt40_g2/, app models gt40_g2_lod0/1/2. Body rebuilt from GT40 cross-sections (recon/gt40_body/body2.py:
  hourglass plan, fender humps biggest at the rear, bubble cabin, fastback deck, Kamm tail); shell used only as a check. See-through
  glass with an interior, geometric 5-spoke wheels, LODs 78.8k / 41.1k / 22.2k tris. tests/gt40_g2_test.py 20/20.
- 2026-11-06, GT40 CANDIDATE G1 (prototype, all 6 gates PASS, NOT sent to the game): docs/GT40_G1.md, evidence/gt40_g1/,
  app model gt40_g1. Clean curve-built loft (recon/gt40_body/) sized exactly to L 164.5 / W 70.0 / H 40.5, WB 95.0, track
  57.5/58.5; silhouette 0.48-1.13 % vs the shell in all 12 photos; wheel openings + 4 wheels; glass, lamps, grilles, louvres
  cut from the one surface (shared edges); exhaust, mirrors; Gulf livery projected from the photos. tests/gt40_body_test.py 14/14.
- 2026-11-04, F-350 CANDIDATE C6, OWNER-MARKED CORRECTIONS ON C5 (prototype, NOT APPROVED, game unchanged): docs/F350_C6.md,
  evidence/f350_correction/c6/. Built from the C5 file by engine/hardsurface/f350_c6.py (reversible). Windshield moved to its
  two-view corners with plan curvature, seal and wipers; mirrors from two-view traces; cab-shell frame removed; roof lights
  on their marks; headlight-area gaps closed; flare leg seated on a restored fender corner. Landmarks over 10 cm 10 -> 6,
  deep overlaps 3 -> 1 (mesh_audit now checks both directions), 0 open edges, LOD0 48,798 accepted by car-game's loader.
- 2026-11-04, F-350 CANDIDATE C5 (owner: very close, not approved 20:45Z), IDENTITY-LOCKED FRONT END (prototype, NOT APPROVED, game unchanged): docs/F350_C5.md,
  evidence/f350_correction/c5/. Owner rejected C4 (Defender/generic-SUV drift). C5 is built on Candidate C Cleaned; C4 is kept
  only for comparison (evidence/f350_correction/c4/, code at ac30a01). Hood, grille, cab, wheels, fenders and bed locked.
  Headlamps and bumper rebuilt from points traced on both photos (engine/qc/photo_trace.py). Photo A IoU 0.927 (Cleaned 0.894),
  landmark median 0.8 cm (1.8), audit clean, game LOD0 49,857 tris accepted by car-game's loader (read-only).
- 2026-11-04, F-350 CANDIDATE C4: REJECTED BY OWNER 19:13Z. Was: FINAL ACCURACY PASS (prototype, NOT APPROVED, game unchanged): docs/F350_C4.md,
  evidence/f350_correction/c4/. Cleaned kept byte-identical as rollback. Headlamps rebuilt from photo A (C-shaped LED guide,
  projector, LED bar, side wrap + amber; inner edge 14 cm behind the grille by the photo A ray). Shell seated on the bed rails
  (gap 5-11 mm -> 0.6-2.5 mm). Restrained bevels on mirrors/scoop/housings. Landmarks unchanged (median 1.8 cm), audit clean,
  game LOD0 49,927 tris accepted by car-game's loader (read-only).
- 2026-11-04, F-350 CANDIDATE C GEOMETRY CLEANUP (prototype, NOT APPROVED, game unchanged): docs/F350_CLEANUP.md,
  evidence/f350_correction/cleanup/. New audit tool engine/qc/mesh_audit.py; clay_render.py gains WIRE=1 and more close-ups.
  Open edges 739 -> 0, non-manifold 1,304 -> 75 (explained), inverted parts 10 -> 0, deep intersections 2 -> 0. Hood/fender and
  hood/grille gaps closed, hood re-skinned, lamps flush, dually fenders solid. Landmarks unchanged (median 1.8 cm). Baseline kept.
- 2026-11-04, F-350 QUALITY CORRECTION (candidate C prototype, NOT APPROVED, game unchanged): docs/F350_CORRECTION.md,
  evidence/f350_correction/, prototype https://claude.ai/artifact/V1vRdtpDgeb7nQ8dPfnDR6. Root causes shown with clay renders through the
  solved photo cameras (game = AI-sheet blueprint + 2023 specs; Hunyuan melted at generation; TRELLIS.2 invents hidden sides).
  C = game parts warped to photo proportions + new hard-surface front, bumper, hood and dually wheels: landmark median 1.8 cm
  (game 5.4), game LOD0 47,705 tris accepted by the game's loader. Reusable QC tools engine/qc/, part library engine/hardsurface/.
- 2026-11-03, CORE REBUILT AS AN AI IMAGE-TO-3D GENERATOR (prototype, NOT APPROVED, nothing released to the game):
  docs/AI_GENERATOR_ENGINE.md (research, design, production plan, owner gates) and docs/AI_GENERATOR_F350_TEST.md.
  Engine: engine/gen3d/. Free CPU inference on GitHub Actions: push jobs/<id>/ to branch mf-gen-jobs. Generator page:
  studio/generator/ (published privately at https://claude.ai/artifact/3RJEM315J2J7PLxAq5HDvK). TripoSR (MIT) makes a
  complete F-350 from one photo; Hunyuan3D-2 needs the turbo models or a GPU. G1-G3 are now supporting tools.
- 2026-11-03, Phase 2 correction (G3 whole-truck prototype, NOT APPROVED): docs/PHASE2_CORRECTION.md,
  evidence/whole_truck_g3/. 58 photo marks, 216 observations; 57-part 2024 body and 55-part 2026 body, 45 shared seams
  <= 0.94 mm; bumper, bull-bar, headlamps, scoop, rear flares, mirrors, tyres and rims rebuilt from photo marks; unknown
  surfaces (shell back, bed floor, cab back, roof crown, underside) coloured red. T1 still FAILS (4.4 cm; characterised:
  2 cm not reachable from two opposite-side photos at the stated marking noise; threshold unchanged). Workbench v6 adds
  an owner-review photo comparison. Owner visual review pending. AgentBridge routes still proposed only.
- 2026-11-02 late, Phase 2 directive (G1/G2 whole-truck prototype, NOT APPROVED): docs/WHOLE_TRUCK_PROTOTYPE.md,
  evidence/whole_truck/. One camera/landmark solve over both real photos (45 points, object record g1-2026-11-02-6adb00e1)
  and one 50-part body in that frame with 43 shared seams (<= 0.83 mm), per-vertex measured/inferred/unknown layers,
  hood edits validated against neighbours, scoop and louvres as hood children. Tests 14 pass, 1 FAIL (T1 synthetic
  recovery 2.7 cm vs 2 cm target), 2 failures pre-existing on main. Workbench v5 has the G2 versions. AgentBridge still
  has no ModelForge or Grok route (config read-only to Claude; owner must add). Owner visual review pending.
- 2026-11-02 21:25Z directive, whole-object architecture: Phase 1 viability report docs/WHOLE_OBJECT_ARCHITECTURE.md
  (research only). COLMAP sparse runs on CPU (30-view control 30/30, 0.27 px, evidence/sfm_control/); dense needs CUDA;
  real photos A+B give 0 verified matches. Plan: global landmark solve -> global template -> shared-curve segmentation.
- 2026-11-02 night, V2 review (not approved) -> hood benchmark (docs/HOOD_BENCHMARK.md, evidence/hood_bench/):
  hood rebuilt as one parametric surface (12 named parameters) fitted to BOTH real photos through a joint camera solve with
  left/right symmetry; scale from published body width (wheelbase alone cannot fix it: 14% swing). Front width 121 +/- 5 cm
  (V2: 76), length 108 +/- 4 cm, rear width 188 cm (least certain). Lands on the marked hood edges within 0.1-0.9 cm median
  (V2: 2-19 cm); photo A's seam predicted within 0.7 cm when held out. Edit inside the 64-part assembly changes the hood
  only. `tests/hood_bench_test.py` 8/8. Unresolved: absolute scale source, rear width, length/profile rest on one curve
  each, raised centre/scoop/louvres not modelled. Not approved; not released.
- Direction (Edgar, 2026-11-02): ModelForge is an automated image-to-3D platform. Manual measurements and extra photos are
  no longer prerequisites; the fender measurement request F1-F6 is withdrawn.
- Photo-to-3D proof of concept on branch `photo-to-3d-poc` (prototype only, not a release, not an approved master):
  - Technology evaluation: docs/RECONSTRUCTION_EVAL.md (TRELLIS.2 MIT as the guide-mesh generator, Hunyuan3D-2mv second
    opinion, SF3D CPU fallback; non-commercial models excluded).
  - F-350 pipeline `recon/`: an existing AI mesh (TRELLIS, from the earlier approved Replicate run) is scaled from the
    published wheelbase, corrected by render-and-compare against the owner's 5 reference views (mean silhouette IoU
    89.1% -> 90.3%), split into 21 parts, given PBR materials. Driver front fender separated, rebuilt as a clean panel
    (12.6 mm RMS to the AI surface, exact 591 mm arch) and edited with a parametric 30 mm flare; other parts hash-identical.
    Evidence: evidence/f350_recon/. Viewer: https://claude.ai/artifact/2hPkiRrA2J5hxMqDj2tL4K
  - Quality, honestly: still lumpy overall; hood and front are rough; part boundaries are planes set by eye. Not Tripo-equivalent.
  - Room from photos `tools/arch/photo_to_room.py` + `domains/arch/photo_room.mjs`: 3 of 3 SYNTHETIC rooms within
    tolerance (exact, because renders match the method's assumptions); the cluttered stress room FAILS. Real photos untested.
    `node tests/photo_room.test.mjs` 61/62 (the 1 failure is that stress room, by design).
  - ProPorMit Design prototype: "Room from photos" import in the Add tab; browser test 45/45; prototype artifact version 3.
- Shared core 0.2.0, Vehicle Studio 16/16, ProPorMit Design prototype record test 37/37 unchanged.
- ProPorMit production and the game are unchanged.

- 2026-11-02 PM, photo-first vehicle reconstruction (`recon/hull_recon.py`, CPU, no AI service, $0):
  shape carved from the 5 reference outlines as signed-distance fields, scaled from the published wheelbase,
  parametric wheels with dual rear tyres sized from the photo, photo texture projected per face, 24 components with
  stable ids. Outline match vs photos (clean, mean): previous AI model 89.9%, new 92.2% (driver side 92.9% -> 98.2%,
  passenger 92.1% -> 96.6%, rear 84.5% -> 91.5%; front 89.4% -> 87.2% and top 90.9% -> 87.3% are worse because
  the sheet's views disagree). Fender flare edit: 23 other components byte-identical. `tests/recon_hull_test.py` 14/14.
  Viewer with photo overlays and A/B selection: https://claude.ai/artifact/2hPkiRrA2J5hxMqDj2tL4K (v2).
  Still wrong: hood and front-fender tops uneven; lights/grille are texture not relief; wells/underbody generic.
- 2026-11-02 evening, owner directive P1-P5 (F-350 corrections, automated inference, all categories, real photos):
  - P1 automated inference `recon/inference.py`: submit, poll, download and continue the pipeline for Replicate, fal,
    Hugging Face Space and an own GPU worker; spend cap default $0 (paid runs refused before any request).
    Mock test 13/13. Cost/quality comparison: docs/INFERENCE_PROVIDERS.md. Real services untested: hosts blocked here.
  - P2 lofted F-350 `recon/loft_recon.py`: body lofted from the sheet views, symmetric (0.1 mm); grille recessed 9 cm
    with surround, mesh and bars; headlamp pockets with housings, projectors, lenses, DRL; hood louvres cut through and
    scoop; fender flares; dually rims (deep-dish outer, inner) with hand holes, hubs, lugs; 64 parts.
    `tests/recon_loft_test.py` 15/15. Real owner photo outline overlap 92.0% (previous hull 89.3%).
    Still wrong (visible in evidence/real_photo/photo_view_loft.jpg): hood too high and flat at the nose, grille and
    headlamps undersized, side panels wavy, cap shape approximate. NOT APPROVED, NOT RELEASED to the game.
  - P3 one workflow `recon/workflow.py`: vehicle (loft), room (vanishing points), object/furniture/equipment/prop
    (silhouette carving + slab/member split), scenery reported unavailable. `tests/workflow_test.py` 8/9 + 1 known
    defect (3-legged stool gets phantom legs). Object photos are SYNTHETIC.
  - P4 workbench prototype https://claude.ai/artifact/43noZQ8s7DW4XjiMZ14SQV (source studio/workbench): photo upload,
    in-browser reconstruction, component pick and edit, undo/redo, save, reopen, GLB export. Browser check 9/10 + 1 known
    defect (vehicle wheels not split by the quick in-browser carve). `tests/workbench_check.js`.
- 2026-11-02 night, master engine directive: assessment docs/ENGINE_ASSESSMENT.md; QC suite recon/qc.py (integrity,
  declared attachments, panel waviness) and recon/landmark_check.py (feature placement on a real photo, metres);
  F-350 v2 (config f350_2013_crewcab_drw_v2.json): faired panels 2.1 -> 0.69 mm, feature median 12.8 -> 7.6 cm,
  0 unintended penetrations, outline 92.0 -> 91.2%. Review sheets via recon/render_views.py. Evidence evidence/f350_v2/.
  Benchmark (owner, 18:20Z): Nov 2024 configuration with camper shell. NOT APPROVED.
- `recon/providers.py`: provider-independent backends (built-in hull, file, Replicate, self-hosted TRELLIS.2, SF3D);
  only the built-in one can run here.

Tracks:
- Interactive prototype: ModelForge Workbench v1, F-350 viewer v2, ProPorMit Design prototype v3.
- Reconstruction research: docs/RECONSTRUCTION_EVAL.md, docs/INFERENCE_PROVIDERS.md; lofted F-350 92.0% real-photo outline.
- Architectural integration: synthetic rooms only; real-photo validation set not collected.
- Production readiness: none; nothing deployed or authorised.

BLOCKER:
- Automated AI inference cannot reach any provider from this environment (api.replicate.com, huggingface.co, fal and
  tripo time out), there is no GPU, and no provider token. Spend cap is $0, so paid runs are refused by design.
- AgentBridge has no ModelForge entry; this work used in-session subagents.

NEXT ACTION:
- Owner: either (a) allow api.replicate.com + replicate.delivery, add REPLICATE_API_TOKEN, set MODELFORGE_SPEND_CAP_USD
  (e.g. 2 = about 25 TRELLIS runs at $0.07), or (b) allow huggingface.co + *.hf.space for the free Space route.
- Then: run multi-view TRELLIS on the real owner photos, use it as the guide for the loft (hood and grille heights),
  re-score on the real photo, owner geometry review. Rooms: real-photo test set.

---
## Identifiers (verified by readback)

| Item | Identifier | State |
|---|---|---|
| Studio prototype | https://claude.ai/artifact/4VZCmtUwskNxMmG9E78oQJ (private to Edgar) | DEPLOYED |
| Studio shared store | access rules: read all, write editors, **approvals owner only** (Editor write to `approvals` refused, verified) | DEPLOYED |
| Drive project folder | BIRCO shared drive / Subsidiaries (`1mclDiVrTlaXz27f3efdBnBjmXsbyLOKm`) / Birco ModelForge `1sh9ALN1gvsjZNNYywTzXZuW0vODmdHk7` | CREATED (by project setup) |
| 01 Research | `1bfLfRvCIruTz6LLNeKMQdZ6sZjlpsdyw` | CREATED |
| 02 Architecture | `18lG73Aouf3Cw438A6g2U57qb63Ue3sp_` | CREATED |
| ModelForge_Work_Orders | `1xcmU1OZDrcQ7ZLMEzM1aNpPhBN-IJUZR` — inbox `1eTBPgxkUBHvEn26IzqZw21BhxpQRVwWB` · processing `1Kzl9GL-6teCJ0xBeZ4fzb32_NdPKjn8s` · blocked `1HYB0id-0aqdR5KAtReKD_gwj8icMAVoc` · done `1GFl4ur0owRUKMmYVOgCi3u5B6xToz-yQ` · status `1Iqx2Rec6NhMqcZdaNy7T7Z7QXiq4aARo` | CREATED |
| 04 Evidence and Tests | `1Ki5FmSAWfEIHZvqr9oU8_fkkPW36igLj` | CREATED |
| 05 Asset Records | `1tEywpT8BZ56_5VlVyhTDr5I-DUgr8gtd` | CREATED |
| 06 Checkpoints and Status | `1qwoBOLQ8j0LNgMJ6SoAzQNqz0YZDbuY2` | CREATED |
| GitHub repo | `edgarbirlew-source/birco-modelforge` | BLOCKED (not created; this session cannot create repos) |
| Repo scaffold | Claude project files `modelforge/` (code, docs, schemas, tests, evidence) | CREATED, ready to push |
| Railway | none created | PROPOSED (D2) |
| Game repo | `edgarbirlew-source/car-game` main `cc43d44` | Inspected read-only, unchanged |

## Proposed AgentBridge config addition (not applied)

AGENTBRIDGE_CONFIG.txt is the single source of truth and its rule 5 forbids unrequested edits, so it was not changed. Proposed lines for the owner or the config maintainer:

```
 ModelForge_Work_Orders ..... folder 1xcmU1OZDrcQ7ZLMEzM1aNpPhBN-IJUZR
 inbox 1eTBPgxkUBHvEn26IzqZw21BhxpQRVwWB | processing 1Kzl9GL-6teCJ0xBeZ4fzb32_NdPKjn8s | blocked 1HYB0id-0aqdR5KAtReKD_gwj8icMAVoc | done 1GFl4ur0owRUKMmYVOgCi3u5B6xToz-yQ | status 1Iqx2Rec6NhMqcZdaNy7T7Z7QXiq4aARo
 Subsidiaries > Birco ModelForge ........ 1sh9ALN1gvsjZNNYywTzXZuW0vODmdHk7
 Route: ModelForge research -> Perplexity (scoped software/geometry questions; answers land in ModelForge_Work_Orders/done)
 Route: ModelForge coding -> Grok Bot (work orders in ModelForge_Work_Orders/inbox; return receipt in status; Claude runs acceptance checks)
```

## Created / tested / deployed / proposed / blocked

| Item | State | Evidence |
|---|---|---|
| Architecture V2 | CREATED | `docs/ARCHITECTURE_V2.md`, Drive 02 Architecture |
| Roadmap with acceptance criteria (gates A–H) | CREATED | V2 §9 |
| Reusable code and asset inventory | CREATED | `docs/INVENTORY.md` |
| Technology and licensing register | CREATED | `docs/LICENSES.md` |
| Deployment and storage plan | PROPOSED | V2 §6 |
| Studio prototype | DEPLOYED + TESTED (16/16 headless) | `evidence/studio_test/results.json` |
| Fender master (Blender SubD) | TESTED (0 non-manifold; parity 0.001 mm) | `evidence/fender_FL/worker_report.json` |
| Fender accuracy to the real truck | BLOCKED (Stage 0 references) | `docs/FENDER_TEST_PLAN.md` |
| Fender in the game | NOT STARTED (needs game-side component preview) | Integration contract §5 |
| Apprentice | CREATED (5 rules with checks; correction log); generalisation untested | V2 §8 |
| Integration contract | PROPOSED v0.1 | `docs/INTEGRATION_CONTRACT.md` |
| Progress displays | CREATED (Studio Status tab: prototype lanes separate from research lanes) | Studio |
| Project Tracker tab (R16) | NOT STARTED (tracker not modified) | — |
| Phone performance | BLOCKED (no real-device measurement) | — |

## Owner decisions
D0 create repo · D1 libraries (already in use, confirm) · D2 get worker/storage quotes · D6 F-350 reference source (measurements) · D7 vehicle silhouette measure · D5 artist quote (later).
