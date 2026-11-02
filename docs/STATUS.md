# BIRCO ModelForge: status (updated 2026-11-02, photo-to-3D proof of concept)

STATUS:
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
- `recon/providers.py`: provider-independent backends (built-in hull, file, Replicate, self-hosted TRELLIS.2, SF3D);
  only the built-in one can run here.

Tracks:
- Interactive prototype: F-350 viewer v2, ProPorMit Design prototype v3.
- Reconstruction research: docs/RECONSTRUCTION_EVAL.md; GPU-host price comparison not done yet.
- Architectural integration: synthetic rooms only; real-photo validation set not collected.
- Production readiness: none; nothing deployed or authorised.

BLOCKER:
- Image-to-3D inference cannot run from this environment: huggingface.co and api.replicate.com are blocked, there is no
  GPU, and no REPLICATE_API_TOKEN / HF_TOKEN secret. New photos cannot be turned into new meshes until one is opened.
- AgentBridge has no ModelForge entry; this work used in-session subagents.

NEXT ACTION:
- Open network access to Replicate (or Hugging Face) plus a token, then run multi-view TRELLIS.2 on the F-350 photos and
  feed it through the same pipeline; learned part segmentation to replace hand-set cut planes.
- Rooms: reject furniture/rug lines, lens-distortion correction, test on real photos.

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
