# Release review: Claude, Gemini and OpenAI

2026-12-13T06:22:10.321Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| A-Frame Floor Sign | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### A-Frame Floor Sign (`job-20261213T055031Z-6609fd`)

File sha256: ceec8b3dddbf1587bab5d2186f4724dc1d78914e8dde610e55648e4abd6dc2aa

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject provided)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall A-frame shape, handle and panel moulding read well as a floor sign. However, the front panel still carries a fragment of a printed pictogram, though the brief asks for blank panels. A flat ground-surface sheet is also fused between the feet. Remove the base sheet, clean the decal and specks from the texture, and resubmit.
- major: [2. RENDER 2: front, as painted] Front panel, upper left of the inset area: A partial printed graphic (blue/white fragment of a cut-off pictogram) is baked into the texture, so the panel is not blank as the brief requires. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted] Base, between the feet of both panels: A flat yellow sheet spans the floor between the legs. It looks like a captured ground-plane fragment fused to the sign rather than part of a folding sign. It also shows as a thin strip joining the feet in the side view. (evidence: none)
- major: [3. RENDER 3: side left, as painted] Bottom edge between the two leg ends: A thin horizontal strip connects the bottoms of the legs, so the open A-frame is closed at ground level by stray geometry. (evidence: none)
- minor: [1. RENDER 1: three quarter, as painted] Inner face of the rear panel and the lower left leg corner: There are dark speckle holes or dots on the inner panel and a grey/white smudge on the lower left leg edge, which are texture or scan artefacts. (evidence: none)
- minor: [2. RENDER 2: front, as painted] Panel surfaces generally: Scattered small dark specks across the yellow surfaces in the front, side and rear views. (evidence: none)
- minor: [1. RENDER 1: three quarter, as painted] Handle opening inner edges: The inner edges of the handle cut-out show dark, smeared shading and slight jagged texturing. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Sign model includes unwanted planar ground mesh bridging the legs and sticker residue on the front panel.
- major: [RENDER 3] base: Unremoved ground geometry bridging legs (evidence: Thin flat planar mesh connecting the feet along the floor)
- minor: [RENDER 2] front face: Unintended texture artifact (evidence: Sticker residue visible on upper portion of blank panel)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general shape and function of a safety A-frame floor sign, but there are some surface artifacts and waviness that detract from realism. The blurry logo/sticker may be a texture issue. Most importantly, no source photos were provided, so the model cannot be fully validated against the real object. Please supply reference photos for a complete review and consider cleaning up the surface and textures.
- minor: [RENDER 1: three quarter, as painted] front panel: Blurry, indistinct logo or sticker; unclear if this is intentional or a texture error. (evidence: none)
- minor: [RENDER 2: front, as painted] front panel: Panel surface appears uneven and slightly wavy, which is atypical for the flat, rigid plastic of real safety signs. (evidence: none)
- minor: [RENDER 3: side left, as painted] side edges and legs: Some visible black specks and artifacts on the surface, suggesting scan or texture noise. (evidence: none)
- minor: [RENDER 4: rear, as painted] rear panel: Same surface waviness and minor black specks as front; overall finish is not as clean as expected for a plastic sign. (evidence: none)
- missing reference: No source photos of the real subject provided
