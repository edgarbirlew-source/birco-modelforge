# STATUS.md: ModelForge snapshot (2026-12-11, about 4:00 AM UTC)

## State
- Edgar 2026-12-10: resume PDF work. Codex is not on these items. Cohen (v1/v2/v3) and Comet stay untouched.
- GPU December spend on `mf-gen-jobs` was $8.28 before this session. After the two finished GPU builds it is $8.43. Cap $100, hard stop $95. One GPU job at a time.
- Live app health: `/healthz` returned 200. Open PRs and `app-builds` runs were checked first. Nothing in flight was a PDF 19 interior.

## Reached ModelForge this session
- PDF 19 Bank, item 2, Bank Vault Door. Build `20261211T023223Z-8eaf31`. 300,000 faces. GPU $0.0978. Replaces cancelled attempt `9b7905` (the 2026-12-01 create never started; disk full). Folder `PDF 19 Architectural Specialty Interiors/Bank`. Workbench: https://modelforge-web-production.up.railway.app/workbench/?model=job-20261211T023223Z-8eaf31
  Review: https://github.com/edgarbirlew-source/birco-modelforge/blob/release-reviews/reviews/20261211T030728Z-app-builds-48698698264/summary.md
  Perceptifx mesh gate passed (300,000 triangles). Three-reviewer gate: needs correction (Claude 5, Gemini 5, OpenAI 6). Not approved. sha256 `14593e8ae8a03119827903f1fd2955d7b9a2e8c91496e3d6448c66045a234131`.
- PDF 19 Bank kit `bk-bank` (teller `20261201T191724Z-608ed6` + vault `8eaf31`). https://modelforge-web-production.up.railway.app/models/?m=kit-bk-bank
  The app packed the kit. This session could not sign in (Railway did not return the site password), so the kit was not opened in a browser.
- The Dec 1 teller was stuck at status `building` even though its GPU result was already done. It was re-sent from `mf-gen-jobs` (no new GPU charge) so the kit could include it. The approved file was not overwritten; it had no approval.
- PDF 19 Factory, item 1, Industrial Workbench. Build `20261211T032040Z-41ea05`. 300,000 faces. GPU $0.0553. Folder `PDF 19 Architectural Specialty Interiors/Factory`.
  Review: https://github.com/edgarbirlew-source/birco-modelforge/blob/release-reviews/reviews/20261211T034437Z-app-builds-48704889546/summary.md
  Gate: needs correction (Claude 4, Gemini 4, OpenAI 6). Not approved. sha256 `fc6463c5f54f48de40d27310e1856e49e1a774311e8cf0090cbf7ee193c188ea`.

## In flight
- PDF 19 Factory, item 2, heavy-duty pallet rack. Dispatched on app-builds run https://github.com/edgarbirlew-source/birco-modelforge/actions/runs/48709304423 (300,000 faces). Not in the app yet.

## Still not built
- Factory kit (needs the pallet rack). Church pew + altar and kit. Theater seating row + proscenium and kit. Residential wine cellar + home-theater sofa and kit. Same words as the 2026-12-01 disk-full attempts.
- PDF 16 (audio) was not touched. PDF 15 cast-iron power loom `e79027` failed and has no replacement. PDF 18 phase 2 stays idle. Do not re-dispatch `28466a` or `11b793`.

## Left as they were
- Cohen v3 still waits on Edgar. Comet v3.6 still needs his parking-lot photos in Uploads (`comet source`) or the gate stays Review incomplete.
- Both new models need correction before any approval. No owner source photos were on the builds, so the gate cannot pass on reference match.
