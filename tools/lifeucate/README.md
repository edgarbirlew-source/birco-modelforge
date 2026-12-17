# Lifeucate character pipeline (Milo v5 look for all 16 characters)

Plan: https://claude.ai/artifact/E7f9XE8THX4iWYvBAGHD2A

- `characters.json`: the 16 master-profile characters, sheet height (cm), extra parts to keep separate,
  sheet and view sha256, the Milo v5 Rodin recipe, current status.
- `split_sheet.py SHEET.png OUT_DIR`: cuts one master profile sheet into hero + 8 turn views
  (`view_front_000` ... `view_front_left_315`), removes angle-label pills, writes `views.json` with hashes.
  Generator input = `generator_views` in `characters.json`, in that order.

Sheets and cut views live outside git (Drive and the project files folder `lifeucate-pipeline/`).
Steps 3-6 (scale, clean, split parts, rig + face) will be one runner here, built from the Milo fix scripts
(`tools/lifeucate/milo/`, Milo thread) and proven by reproducing the fixed Milo from a fresh v5 copy.
Known: the builder hero crop still includes the ruler; hero images are reference only, never generator input.
