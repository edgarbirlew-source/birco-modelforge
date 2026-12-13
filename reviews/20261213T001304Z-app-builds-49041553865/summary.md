# Release review: Claude, Gemini and OpenAI

2026-12-13T00:13:33.374Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Roadside Billboard | fix first, 7/10 | fix first, 5/10 | fix first, 6/10 | **needs correction** |

### Roadside Billboard (`job-20261212T234309Z-8f5e4c`)

File sha256: 238803b781f5ab303fa617e8596e08603a54b5ba2fa520ccc34d67065a1be938

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: A true rear view of the billboard: render 4 is labelled 'rear' but shows a side profile, so the back face of the panel is never shown.; OpenAI: missing reference: Source photos of the real billboard for shape and detail comparison)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 7/10. The billboard shape and proportions fit the brief well: a wide blank double-sided panel on two posts with no floating parts or holes visible. The defects are cosmetic: speckled texture on the panel edges, a blotchy left post, and a small protruding lip under the panel. The render labels are mixed up, and no view shows the back face, so a true rear render is still needed to finish the review.
- minor: [2. RENDER 2 (labelled front, actually a side profile) and 4. RENDER 4 (labelled ] Panel side edges and frame ends: The surface texture has noisy white and dark speckle artefacts across both edge faces of the panel. (evidence: none)
- minor: [1. RENDER 1 (three quarter) and 3. RENDER 3 (labelled side left, actually the fr] Left post: Dark blotches and pitting in the texture make the post look dirty and damaged compared with the clean right post. (evidence: none)
- minor: [1. RENDER 1 (three quarter, lower right corner) and 3. RENDER 3 (labelled side l] Bottom ledge of the panel: A thin lip runs along the bottom of the panel and sticks out past both side edges as small tabs. It reads like a stray piece rather than an intentional lighting shelf. (evidence: none)
- minor: [1. RENDER 1 (three quarter)] Frame bevels: The frame edges are slightly lumpy and soft in places, showing the smoothing left over from the scan. (evidence: none)
- missing reference: A true rear view of the billboard: render 4 is labelled 'rear' but shows a side profile, so the back face of the panel is never shown.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model represents a roadside billboard but fails the requested proportions with stubby support posts, alongside minor perimeter modeling defects.
- major: [front] support posts: Support legs are significantly shorter than specified relative to panel height. (evidence: Leg height is roughly half the board height instead of exceeding it.)
- minor: [front, side] frame corner: Extraneous geometry tab protruding from bottom corner. (evidence: Asymmetrical protrusion visible at the lower right outer edge.)
- minor: [side] board casing: Unsealed gap between front and rear panels. (evidence: Deep channel running along the perimeter between the board faces.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the general shape of a roadside billboard but the way the posts connect to the panel is not convincing or realistic, with visible gaps and unclear support. Additionally, no source photos were provided, so accuracy cannot be confirmed. Please provide reference photos and improve the post-to-panel connection for a more believable structure.
- major: [RENDER 3: side left, as painted] panel and post connection: The connection between the billboard panel and the posts appears imprecise and visually awkward, with the posts not clearly intersecting or supporting the panel in a realistic manner. (evidence: none)
- major: [RENDER 4: rear, as painted] panel and post connection: The rear view shows the posts not properly attached to the billboard panel, with visible gaps and unclear mounting structure. (evidence: none)
- missing reference: Source photos of the real billboard for shape and detail comparison
