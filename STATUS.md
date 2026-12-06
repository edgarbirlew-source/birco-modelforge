# STATUS.md: ModelForge snapshot (2026-12-06, 4:35 PM ET)

## State
- 2026-12-06 work order (issue #663): COHEN ONLY. Everything else stays paused. GPU cap $100, hard stop $95.
- Cohen v3 candidate `cohen_player_v3` (pending.json, sha a926a7f4…, round 15 (r15 fairer skin, dirty-blond tapered locks; r14 hair from layered lock cards; r13 fuller hair; r12 smaller head, shorter neck; r11 looser kit, modelled sneakers, softer hair; r7 base: new clean body; r9 fuller arms, ear skin blend, crisp trim; r10 modelled golden hair, tools/cohen_hair_v3.py)): approved v7 head with CC0 ears on the clean MakeHuman CC0 kid body (`COHEN_V3=1 MESHOPT=0 tools/build_cohen_talk.py`, then `tools/cohen_player_v3.py`: ears, red jersey/shorts, white sneakers, golden hair, skin lift, one self-contained file). Pass bar: 8+/10 from each of Claude, Gemini, OpenAI plus Perceptifx. Source photos: build 20261128T043857Z-956b19 (`source_build` in sources.json).
- v1 and v2 are unchanged. Cohen's 15 older photos are still in the public mf-gen-jobs branch history from 2026-11-28 (new builds no longer copy photos there, PR #664).

## Complete
- PDF 17 (materials): all 37 materials are in the app, in 9 category folders. None has passed the AI vote yet.
- PDF 19 (specialty interiors): built so far are Hospital, Commercial Kitchen, Grocery, Office, School, Daycare, Gym, Hotel and Laboratory items, and Bank item 1 (608ed6). Kits are live for Hospital and Commercial Kitchen (10 kits total in the app).
- Report a problem / Make the change (PRs #633–#636):
  - Reports save with their pictures.
  - Layered models such as Cohen v2 are editable.
  - The AI's own commands run one per line.
  - An exact part name targets only that part.
  - A 2-of-3 pass auto-saves a new version. Proof: edit 7eeae87a, version sha 1c263490. Cohen was then restored to Original.
- `/api/storage`: owner-only disk usage report. A full disk now shows a plain "storage is full" message.
- Cohen v2 (`lib:cohen_talk_v2`): his scanned head on a MakeHuman CC0 kid body, tank top and shorts, 17-bone rig, voice v_ab5e6c6c6d. Live glb sha 4ba2f83a (r17). v1 (sha 1e733dd8) is untouched.
- In-app voice creation (Say), and Workbench parity tools for every model.

## Comet + three-reviewer gate (work order 2026-12-04, Edgar)
- Gate (PR #657): Approve on Models, builds and kits now needs a **passed** three-reviewer gate for that exact file (sha256).
  - Anthropic, OpenAI and Gemini must all return a valid structured review.
  - All three get the same labelled source photos plus renders of the file, including neutral-white shape views.
  - Any major finding gives **Needs correction**.
  - A missing reviewer, an error, a text-only answer, missing photos, renders or hash, or a missing reference gives **Review incomplete**.
  - No 2-of-3 vote. A pass never carries to a new file.
  - Code: `host/review-gate.mjs`. Store: `/data/review-gate/<id>.json`.
  - Not changed: the edit engine's auto-save vote in `host/corrections.mjs` still uses 2-of-3. It is out of scope and still open.
- Comet v3.6 candidate (`comet63_v3_6`, sha 7cc4ecf7…) waits for the gate. Known left: windshield pillar foot S line, trunk corners.
- Blocked:
  - The review needs Edgar's 9 parking-lot photos in ModelForge Uploads with the note `comet source` (`reviews/pictures/comet63_v3_6/sources.json`).
  - The photos are never committed. Without them the gate correctly reports Review incomplete.

## Active bugs / open issues
- From about 3:04 PM to 10:00 PM ET on 2026-12-01, the full `/data` volume (5 GB) made every write fail. The volume is now 25 GB with about 19.7 GB free.
- Because of the full disk, these PDF 19 pieces were never built: Bank item 2 and the Bank kit, plus Factory, Church, Theater and Residential Specialty Rooms (2 items and a kit each). The Bank vault door attempt 9b7905 was cancelled at the stop.
- Cohen v2 r17 (5/6/6) is superseded by the v3 candidate.
- Make the change trips the overlap check on broad, multi-part requests, so nothing saves. Ask for one fix per request.
- Skin colour and shoe shape can't be edited in place and need a rebuild.
- The shared `gen` folder is 4.4 GB, so plan a cleanup before the 25 GB volume fills.
- The pipeline prepare logs still print "of $40" until `GPU_CAP_USD` is raised. This doesn't block anything.
- 28466a and 11b793 (PDF 17) were lost after a 502 and replaced by 48b9ff and 73eaa7. Do not re-dispatch them.

## Recent decisions
- 2026-12-01: Edgar chose to keep Cohen's scanned head and fix the v2 neck join, rather than rebuild him in one piece from photos. After r17 he was offered three options: reshape the neck and shoulders to fit the head, leave v2 as it is, or rebuild from photos. No answer yet.
- Nothing is built outside ModelForge (no Blender). All fixes must go through the in-app AI APIs.
- Non-CCC GPU work runs one job at a time, lean, until 2026-12-07.
- PDF split: GROK works downward (19, 18, 17, 15) and Codex/KATHY works upward. PDF 16 is skipped. PDF 18 phase 2 (faces/visemes, snakes, primates, dolphin) is idle.

## Next tasks
1. Cohen v3: run the three-reviewer gate, fix what they find, repeat until all three score 8+. Scores: r1 -/2/5, r2 4/3/6, r3 5/4/6, r4 4/-/6, r5 5/4/6, r6 4/5/6, r7 3/3/5, r8 4/3/6, r9 4/3/6, r10 4/3/6, r11 4/3/6, r12 3/3/6, r13 4/3/5, r14 4/3/6 (Claude/Gemini/OpenAI). Bar (Edgar 2026-12-06 19:41Z): send to Edgar once 2 of 3 give 7+.
2. Everything else (PDF 15/17/19, Comet) only after Edgar says resume.
