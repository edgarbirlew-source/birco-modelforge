# STATUS.md: ModelForge snapshot (2026-12-01, 10:45 PM ET)

## State
- All agent work on ModelForge was STOPPED by Edgar on 2026-12-01 at 10:30 PM ET. Background drivers were killed, GPU run 46800420340 was cancelled, and the hourly watchdog routine is paused. Resume only when Edgar says so.
- GPU ledger: about $22.2 of the $100 monthly cap.
- Main is at a3fdf29e (PR #636). The Railway deploy is healthy.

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

## Active bugs / open issues
- From about 3:04 PM to 10:00 PM ET on 2026-12-01, the full `/data` volume (5 GB) made every write fail. The volume is now 25 GB with about 19.7 GB free.
- Because of the full disk, these PDF 19 pieces were never built: Bank item 2 and the Bank kit, plus Factory, Church, Theater and Residential Specialty Rooms (2 items and a kit each). The Bank vault door attempt 9b7905 was cancelled at the stop.
- Cohen v2 fails the AI vote. The best score is r17 (Claude 5, Gemini 6, OpenAI 6; 0/3 ready). Remaining defects:
  - The face is paler and pinker than the body.
  - The join behind the ears is jagged.
  - The nape hairline is hard.
  - The neck juts forward, because the scanned head sits about 8 cm ahead of the body's neck base.
  - Root cause: the bottom of the head scan is torn and its lighting is baked in.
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

## Next 3 tasks (priority order, only after Edgar says resume)
1. Finish PDF 19's missing pieces, one GPU job at a time. Check the live state first. Build Bank item 2 (vault door) and the Bank kit, then 2 items and a kit each for Factory, Church, Theater and Residential Specialty Rooms. Each kit gets Approve/Deny per asset.
2. Resume PDF 15:
   - Confirm mill 790f76.
   - Retry loom e79027, which failed on GPU setup, not the prompt.
   - Build the mill-worker clothing on a dress form, and the steam traction engine.
   - Make the Industrial kit.
3. Run the 3-reviewer AI vote on the PDF 17 materials and the new PDF 19 kits. Bring Edgar only the items that get 2 of 3 "ready".
