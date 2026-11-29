# birco-modelforge: rules for every agent

- This is **BIRCO ModelForge**, not the racing game. Never edit `car-game` from here; game changes go through that repo's own PR process.
- Follow BIRCO Rules of Engagement v1.6 (Drive file `19ZZkIfJN1psU-Swxre4HHefWYvD1qyq_`). Before any BIRCO Drive read/write, read AGENTBRIDGE_CONFIG.txt (`1KlaHn8bhg2Vr75aZCMAv8PLXVFT3_m-h`).
- Never claim accuracy without a trusted reference. Every parameter carries a provenance status; AI renders are never dimension sources (rule MF-R003).
- Never overwrite an approved component version. Versions are append-only; approvals bind to a geometry or material hash and only the owner records them.
- Material edits must never change the geometry hash (MF-R002). Run `tests/studio.test.mjs` before every push.
- Geometry heavy lifting goes to Blender (separate process). Do not write a new subdivision/boolean kernel.
- No purchases, paid GPU runs, public publishing or production releases without Edgar's approval.
- Resume: read `docs/STATUS.md` first.
- Models: every library model a change adds or alters must pass the Perceptifx model gate (`tools/perceptifx/`, publish-check job `perceptifx-model-gate`). Its rules come from Edgar's verdicts and live in Perceptifx; change them there and sync, never edit the copy here.

- Every new or revised model follows the [material review standard](docs/MATERIAL_REVIEW.md). Compare the actual exported GLBs in the signed-in app under matched studio lighting and a second close-up light before assigning Ready.
