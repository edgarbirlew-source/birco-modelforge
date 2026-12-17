# Lifeucate character pipeline (Milo v5 look for all 16 characters)

Plan: https://claude.ai/artifact/E7f9XE8THX4iWYvBAGHD2A

- `characters.json`: the 16 master-profile characters, sheet height (cm), extra parts to keep separate,
  sheet and view sha256, the Milo v5 Rodin recipe, current status.
- `split_sheet.py SHEET.png OUT_DIR`: cuts one master profile sheet into hero + 8 turn views
  (`view_front_000` ... `view_front_left_315`), removes angle-label pills, writes `views.json` with hashes.
  Generator input = `generator_views` in `characters.json`, in that order.

Sheets and cut views live outside git (Drive and the project files folder `lifeucate-pipeline/`).
- `run_character.sh ID SRC.glb OUT.glb`: Milo's fix steps (`milo/`, see its README) for any character:
  head and neck weights, bone-heat arm weights, parts (body, hair, top, bottoms), closet (bald, bare chest),
  scale to the sheet height with feet on the floor, arm twist cap in every clip, face shapes (22 ARKit: blink,
  look, jaw, smile, frown, brows) with eye.L/eye.R anchors for glasses (`facerig.py`; skipped with a NOTE if it
  cannot find painted eyes and mouth), shoulder bones with Wave/Cheer re-authored (`arm_rig.py`), armpit shadow lift,
  then the `pose_check.py` GATE: a failing character stops (exit 1) before any review render. Lessons: `LESSONS.md`. Per-character settings in `characters/ID.env`.
  - Thresholds are applied in "Milo frame" (`milo/frame.py`): heights mapped between the rig's own joints,
    width by shoulder width. Identity for Milo. The head band comes from the neck and head joints unless `BAND` is set.
  - The forehead-clump repair (`forelock.py`) is a fix for Milo's own defect and runs only if `LOCK_COMPONENTS` is set.
  - `LIFEUCATE_HAIR=nonskin` classes any non-skin colour on the head as hair/headwear (grey, red, hijab, turban);
    `LIFEUCATE_LABELS` (JSON) renames the part labels.
  - Proof 3 (2026-12-17, with arm rig + pose gate from PR #794): sha256 7fd89434..., identical to `milo/run.sh`,
    pose_check passes.
  - Proof 2 (2026-12-17, with twist cap + face rig from PR #786): output sha256 8a2b395d..., identical to
    `milo/run.sh` on the same source.
  - Proof (2026-12-17, before #786): `run_character.sh milo <Drive Milo Rigging GLB, sha256 c3eb21f1...>` gives
    sha256 8b4fd06c..., byte-identical to `host/public/models/data/milo_v5_rigged.glb`. A copy of Milo resized
    1.37x and moved 0.25 up (raw 2.33 m) gives the same parts within 8 of 92,722 triangles and a 1.28 m result.
  - Not yet covered: accessories (glasses, hearing aids, headphones, cane, prosthesis, wheelchair) as their own
    parts, and checking the thresholds on a second real Rodin build.
Known: the builder hero crop still includes the ruler; hero images are reference only, never generator input.
