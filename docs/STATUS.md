# BIRCO ModelForge: status (updated 2026-11-01, V3)

STATUS: Shared core in `core/`.
- Vehicle Studio (Test 1): 16/16 browser test.
- ProPorMit Design screen (Test 2): record test 25/25, browser test 26/26, private prototype https://claude.ai/artifact/8dQ4Ar8cX9wJhFudzzZSzg
- ProPorMit and the game are unchanged.

BLOCKER: Edgar to:
- create the repo;
- send the F-350 VIN or door-jamb label and fender measurements F1-F6;
- authorise any ProPorMit change (contract C.3).

NEXT ACTION: see `docs/ARCHITECTURE_V3.md` §G tracker.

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
