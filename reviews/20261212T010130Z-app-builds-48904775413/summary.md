# Release review: Claude, Gemini and OpenAI

2026-12-12T01:02:08.907Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Iron-Banded Treasure Chest | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | **needs correction** |

### Iron-Banded Treasure Chest (`job-20261212T002017Z-af4bbb`)

File sha256: 1b8c842526fc53ba0c6a3d86137a360f90873646ffabbc195062767673db8202

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Gemini: missing reference: rear view)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 6/10. The chest is well made, with a crisp riveted iron frame, a nicely detailed lock and a believable wood texture on the front and lid. However, it is noticeably taller and less deep than the requested 0.9 × 0.5 × 0.5 m proportions, and the end panels are plain flat brown with no wood detail. Rescale the body to the brief, add plank texture to the ends, and re-render with correct labels, including the back face.
- major: [3. RENDER 3 (labelled side left, actually shows the front) and 2. RENDER 2 (labe] Overall body proportions: The brief asks for about 0.9 m wide × 0.5 m tall × 0.5 m deep (height about 0.56 of width, depth equal to height). The front view measures roughly 0.75 height to width. The end view is clearly taller than it is deep (depth about 0.8 of height). The chest is too tall and boxy for the stated shape. (evidence: none)
- minor: [2. RENDER 2 and 4. RENDER 4 (end views)] End panels inside the iron frames: The ends are a flat, uniform brown fill with no planks or wood grain. They do not match the textured oak planks on the front and lid and look unfinished. (evidence: none)
- minor: [2. RENDER 2 and 4. RENDER 4] Lid/body seam on the ends: The lid split is only suggested by small notches in the iron frame. No clear seam runs across the end panel, so the closed lid is hard to read from the sides. (evidence: none)
- minor: [2. RENDER 2, 3. RENDER 3, 4. RENDER 4] View labels / coverage: The view labels do not match the content. RENDER 2 and RENDER 4 both show end faces, and RENDER 3 shows the front. The back face (hinge side) is never shown, so it could not be checked. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 5/10. The front and lid have decent stylized detailing, but the side panels lack texture, and the rear view was omitted.
- major: [Render 3, Render 4] side panels: missing wood texture and plank detail (evidence: flat, uniform brown color lacking wood grain or seams)
- minor: [Render 4] view angle: incorrect orientation (evidence: side profile shown instead of the labeled rear view)
- missing reference: rear view

**OpenAI** (gpt-4.1): ready, 9/10. The model is visually appealing and matches the intended subject well, with a strong stylized look. The only minor issue is the lack of wood plank detail on the side and rear panels, which makes them look less consistent with the front. Otherwise, the model is ready for release.
- minor: [RENDER 3: side left, as painted] side panels: The side panels are completely flat and lack the wood plank detail present on the front, making them look less consistent with the rest of the chest. (evidence: RENDER 2: front, as painted)
- minor: [RENDER 4: rear, as painted] rear panel: The rear panel is also flat and plain, missing the wood plank detail and texture seen on the front. (evidence: RENDER 2: front, as painted)
