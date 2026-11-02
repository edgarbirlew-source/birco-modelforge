# MF-T12: review of branch `photo-to-3d-poc` (head b2141c4) against MF-R003

Reviewer: modelforge-lead, 2026-11-02. Read-only review of the git tree; nothing was run, nothing merged. D6 (independent validation) should confirm.
MF-R003: AI renders are never dimension sources. Every parameter carries provenance.

## Verdict: DO NOT MERGE as an accuracy source. Keep as a labelled prototype/research branch.

## Findings

1. **Shape comes from AI-sheet silhouettes (MF-R003 conflict).** `recon/hull_recon.py` and `loft_recon.py` carve and loft from `ref/front|left|right|rear|top.png`. `docs/ENGINE_ASSESSMENT.md` section 1.3 states these five views come from an AI-generated sheet that disagrees with itself and does not show the owner's truck. Silhouettes of an AI render are used as dimension input; the only metric anchor is one secondary-source wheelbase (motormatchup.com, 172 in).
2. **Self-referential score.** The headline 89 -> 92% "outline match" compares the model to the same silhouettes that built it, so it does not measure accuracy. The only independent check is the real 2024 photo: 92.0% outline overlap but 13 hand-marked features a median 12 cm off (worst 18 cm), hood corner 12-17 cm too high (ENGINE_ASSESSMENT 1.1). Outline overlap is an area score and hides this.
3. **Landmarks marked by eye.** `configs/f350_2013_crewcab_drw.json` landmarks and `part_defaults` are labelled "estimated by eye ... not detected". Honest labelling, but they are not a trusted reference.
4. **Provenance not enforced in the new geometry.** Core `basis` enum (assumed/measured/verified) is used in the room module (`photo_room.mjs`, good: everything marked assumed) but the vehicle outputs carry no per-parameter basis; the Studio check only flags `derived_from_ai_image`/`estimate` statuses it already knows about.
5. **Reproducibility.** Config points to absolute `/tmp/claude-0/...` scratch paths; inputs are not committed (hashes only in `recon/INPUTS.md`). Results cannot be re-run from the repo.
6. **Direction conflict.** Branch `docs/STATUS.md` records an Edgar direction (2026-11-02) that ModelForge is automated image-to-3D and fender measurements F1-F6 are withdrawn. `main` STATUS still lists F1-F6 as the owner blocker, and I found no inbox file confirming the change. Needs owner confirmation before MF-T9 is closed or the AGENTS.md "trusted reference" rule is relaxed. AGENTS.md on the branch is unchanged, so MF-R003 still stands.
7. **Positives.** Failures are reported plainly (cluttered room fails, TRELLIS mock-only, "not Tripo-equivalent"); room reconstruction labels everything assumed; fender rebuild leaves 23 other components byte-identical (supports MF-R002 style isolation); AI-derived texture file is named `_AI_DERIVED`.

## Required before any merge
- Vehicle dimensions must come from a trusted reference (OEM spec, owner measurements, or a real calibrated photo set); AI-sheet silhouettes may only be guide shapes, tagged `derived_from_ai_image`.
- Score against held-out real photos with landmark error in cm, not only IoU.
- Commit inputs by hash plus a fetch script, drop absolute paths.
- Per-parameter provenance on vehicle outputs; Studio gate must fail if any dimension has basis other than measured/verified.
- Owner decision recorded on the F1-F6 withdrawal.
