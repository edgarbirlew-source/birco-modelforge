# Release review: Claude, Gemini and OpenAI

2026-12-12T19:36:23.391Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Directional Arrow Sign | fix first, 7/10 | fix first, 5/10 | ready, 8/10 | **needs correction** |

### Directional Arrow Sign (`job-20261212T191007Z-adec89`)

File sha256: e129fac492cc522d7c4ba636d1224c5e018bd581354cb79c146b3a52cc250f27

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: A true rear render of the blade. Render 2 (labelled front) and Render 4 (labelled rear) both show the sign edge-on, and Render 3 (labelled side left) shows the face, so the back of the blade has not b)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 7/10. The model is a clean, recognisable arrow-shaped directional sign on a round pole, with the pole properly joined to the blade and no floating parts. The rim has speckled texture noise, the face shows slight banding, and the pole looks a bit short for the stated proportions. A true rear view of the blade is needed before the back can be confirmed as closed and clean.
- minor: [1. RENDER 1: three quarter and 3. RENDER 3 (labelled side left, actually the fro] Blade rim, especially the arrow-point edges and the bottom edge: White speckled flecks and streaky highlights along the rounded rim look like baked texture or scan noise rather than clean painted metal. (evidence: none)
- minor: [3. RENDER 3 (labelled side left, actually the front face)] Pole length relative to blade: The pole below the blade is only about 2 to 2.5 times the blade height. That gives an overall proportion nearer a short post than the stated 2.4 m pole under a 0.6 m blade, so the sign may sit low beside a track. (evidence: none)
- minor: [1. RENDER 1: three quarter] Blade face: Faint horizontal light and dark banding across the blank face reads as surface waviness or texture streaking on what should be a flat panel. (evidence: none)
- minor: [2. RENDER 2 (labelled front) / 4. RENDER 4 (labelled rear)] Render labels: The view labels do not match the images. The 'front' and 'rear' renders are edge-on profiles and the 'side left' render is the face, so no rear of the blade is shown. (evidence: none)
- missing reference: A true rear render of the blade. Render 2 (labelled front) and Render 4 (labelled rear) both show the sign edge-on, and Render 3 (labelled side left) shows the face, so the back of the blade has not b

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model represents a basic directional arrow sign, but lacks realistic mounting brackets and exhibits noisy geometry along the inner rim.
- minor: [RENDER 1] blade frame: rough, noisy edges along the border recess (evidence: irregular highlights and jagged silhouette along inner rim)
- major: [RENDER 1] pole connection: missing mounting bracket or hardware (evidence: pole merges directly into the bottom edge of the blade without fasteners)

**OpenAI** (gpt-4.1): ready, 8/10. The model clearly represents a blank directional arrow sign on a pole and is suitable for use in a racing game track. There are minor surface irregularities and slight banding, but nothing that would prevent use for most game or visualization purposes. No major defects are visible.
- minor: [RENDER 1: three quarter, as painted] arrow blade edge: Surface appears slightly lumpy and uneven, especially along the edge, which could be smoother for a more manufactured look. (evidence: none)
- minor: [RENDER 2: front, as painted] arrow blade face: Very subtle banding or streaking visible on the face, possibly from texture or scan artifacts, but not severe. (evidence: none)
