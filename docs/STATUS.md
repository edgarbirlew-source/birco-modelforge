# BIRCO ModelForge: status (updated 2026-11-01, V3 + C2 prototype v2)

STATUS:
- D1 contract v1.1 draft (GlobalId rule matches core; tolerance defaults): contract tests 69/69 on branch claude/modelforge-d1-contract-v1-1 (2026-11-02).
- C2 integration approved by Edgar on 2026-11-01, for prototype work only. It is not approved for production.
- Shared core 0.2.0 in `core/`:
  - stable ids;
  - IFC GlobalIds derived from the ids;
  - hash-chained, append-only versions with verify().
- Vehicle Studio (Test 1): 16/16 browser test.
- ProPorMit Design prototype v2 (Test 2):
  - record test 37/37;
  - full sample-room browser workflow 37/37, which includes phone checks and view-consistency checks to 1/16 in;
  - evidence in `evidence/arch_room/browser_v2/`;
  - private prototype at https://claude.ai/artifact/8dQ4Ar8cX9wJhFudzzZSzg (version 2).
- ProPorMit production and the game are unchanged.
- These results are prototype tests only. They are not evidence of production readiness.

BLOCKER: Edgar to:
- send fender measurements F1-F6 and photos (VIN received 2026-11-02, see docs/VEHICLE_IDENTITY.md);
- authorise production integration later. Not requested yet.

NEXT ACTION:
- Vehicle track B1 (direct cage-face editing in the Studio). It is independent of the measurements.
- Then run ProPorMit's own test suite against a prototype branch before any production integration request.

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

---
## 2026-11-02 D1 contract tests (modelforge-lead)
- `tests/contract_d1.test.mjs`: 63/63 pass (unit round trip, 8 frame vectors with hand-written expected values, ID/GlobalId stability, hash separation, save/reload + tamper detection, validation rejects). `core/mf-validate.mjs` is new; `core/mf-core.mjs` unchanged.
- Spec gap found: contract v1 draft §3 says IFC GlobalId = uuid5; core 0.2.0 derives it from SHA-256 of `birco-ifc:<mf_id>`. Tests assert determinism and 22-char IFC form only. Contract text to be corrected in v1.1 (core behaviour is the tested one).
- `tests/studio.test.mjs` NOT re-run this session: needs three@0.170.0 from npm, and the sandbox proxy returns 403 for registry.npmjs.org. This change touches no studio or geometry code.
- Frame vectors still need D6 independent review before they count as reviewed expected values.
