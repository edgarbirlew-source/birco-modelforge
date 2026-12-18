# Automatic first-pass filter

1. Metadata: CC-BY only, brand names in title/tags removed (see ../README.md).
2. Vision grading: each Sketchfab preview render is graded by `gemini_3_flash` (`grade_thumbnails.py`) for single object, complete, textured, detail 1-5, off-road fit 1-5, visible branding and real-model look-alike.
3. Tiers: **1 Review first** = single + complete + textured and (detail >= 4, or detail >= 3 with fit >= 4): 138. **2 Maybe (scenery/NPC)** = same but detail 3: 175. **3 Auto-reject**: 821 graded + 113 with no preview.
4. Score = 2 x detail + 1.5 x fit, minus 3 for brand look-alike. 85 of the 138 tier-1 models still look like a real make/model.

AI grades are a triage aid, not approval. Owner decides; Tom checks geometry before anything enters the game.
