# Release review: Claude, Gemini and OpenAI

2026-12-11T14:54:24.853Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Green-Grey Dragon | fix first, 6/10 | ready, 6/10 | ready, 8/10 | **needs correction** |

### Green-Grey Dragon (`job-20261211T142018Z-788211`)

File sha256: 17cef8a932e399610bf62faada37d441c4872100751c1dac8172dbda0316dcac

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 6/10. The dragon reads well overall: it has good horns, a scaled hide, a spiked dorsal ridge and tail, and sound proportions. The main issue is that the wings are raised and spread instead of folded as requested. Rework the wing pose, then clean up the speckled wing edges and the white smears on the feet.
- major: [2. RENDER 2: front; 4. RENDER 4: rear] both wings: The wings stand upright and partly open above the back, like a display or pre-flight pose. The brief asks for folded bat-like wings, so the silhouette does not match the requested design. (evidence: none)
- minor: [4. RENDER 4: rear; 1. RENDER 1: three quarter] wing membrane trailing edges and finger tips: The membrane edges look ragged, with dark speckled fringes and noisy broken edging instead of clean, continuous borders. (evidence: none)
- minor: [1. RENDER 1: three quarter] near-side upper wing membrane: Scattered dark blotches and speckles in the membrane texture look like baking or projection artefacts. (evidence: none)
- minor: [1. RENDER 1: three quarter; 4. RENDER 4: rear] feet and lower legs: Pale white or cream smears sit on the toes and the soles of the feet, and a patch appears on the inner front leg. These look like texture bleed rather than intended claw or scale colour. (evidence: none)

**Gemini** (gemini-3.8-flash): ready, 6/10. Solid model matching the requested western dragon design with minor texture and edge roughness.
- minor: [RENDER 1] wings: Texture noise and minor edge artifacts (evidence: Speckling and irregular alpha-like edge fringing along the wing membranes.)
- minor: [RENDER 3] tail tip: Blunt termination (evidence: Tail end terminates abruptly rather than tapering cleanly.)

**OpenAI** (gpt-4.1): ready, 8/10. This dragon model is well-constructed and matches the intended description, with no visible major defects. The proportions, wing folding, and surface details are consistent and convincing. The paint and texture work support a photorealistic look. Ready for release.

