# INTEGRATION-CONTRACTS-MODELFORGE v1.1 (DRAFT) - delta over v1

Maintainer: ModelForge only. v1 text: Drive `INTEGRATION-CONTRACTS-MODELFORGE-v1.md` (1eviW88KoxrsdGnYtAVnC2w-AM0Zv6D3s). This file records only what changed; v1 sections not listed here are unchanged.

## §3 Identity - IFC GlobalId (replaces the uuid5 sentence)
- `mf_id` is minted once by ModelForge core (`prefix_` + 16 hex chars from a random UUID). It is an opaque string; consumers must not parse it.
- IFC GlobalId = first 16 bytes of SHA-256(`"birco-ifc:" + mf_id`), read as a 128-bit big-endian integer and encoded as 22 characters in the IFC base64 alphabet `0-9A-Za-z_$` (first char carries 2 bits, so it is always `0`-`3`).
- Same `mf_id` always gives the same GlobalId; adding, removing or reordering elements never changes another element's GlobalId.
- Reference implementation: `ifcGuid()` in `core/mf-core.mjs`. Test: `tests/contract_d1.test.mjs` section 7 recomputes the rule independently.
- Reason for change: v1 draft said uuid5; the shipped core uses SHA-256. The contract now matches the code (no ProPorMit data uses either yet).

## §1 Units - tolerance defaults
- `tolerance_mm` on a record is authoritative. If absent or not a positive finite number, the default is 0.1 mm.
- Proposed per-domain defaults (set explicitly by the producer; NOT yet reviewed by D6 or consumers): vehicle 0.5 mm, architectural 1.0 mm, game 1.0 mm. Exported as `DEFAULT_TOLERANCE_MM` and `toleranceMm(record)` in `core/mf-validate.mjs`.

## Still open
- Consumer frame registration (C3, BidLogic, game); D6 review of frame vectors; ProPorMit acceptance of the GlobalId rule (needs release authorisation; none requested).

Change log: v1.1 draft 2026-11-02 by modelforge-lead. Tests: 69/69 (`node tests/contract_d1.test.mjs`).
