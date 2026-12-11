# Release review: Claude, Gemini and OpenAI

2026-12-11T08:39:38.885Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Wine Cellar Rack | fix first, 3/10 | fix first, 3/10 | fix first, 4/10 | **needs correction** |

### Wine Cellar Rack (`job-20261211T081233Z-dcd4c5`)

File sha256: ae3f9faf2e7156fc3195515e5e6af9540edbe41bad173cd78088457334fb491a

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. The overall layout of the rack (two cubby banks either side of four diamond bins) is right. However, the bottles and bin contents are a stretched, speckled texture projection rather than real 3D bottles, and that texture smears across the side panels. The bins, bottles and side materials need rebuilding, and the frame should be checked against the 2.4 m by 2.4 m target, before this is usable as a photorealistic library asset.
- major: [1. RENDER 1: three quarter] Central diamond bins (all four quadrants): The bin interiors are flat angled panels with heavily stretched, smeared texture. Bottles appear as distorted streaks and triangular slabs instead of stacked 3D bottles, and the illusion breaks completely off-axis. (evidence: none)
- major: [1. RENDER 1: three quarter] Left and right bottle cubby banks: The bottles are lumpy, blobby projections with noisy white and black speckles. There are no readable individual bottle shapes or glass material, and the cubby dividers are irregular and wavy. (evidence: none)
- major: [2. RENDER 2 (labelled front, actually shows a side)] Side panel of the frame: The front image bleeds across the side face as dark smears and bottle-shaped ghosting. The surface is also covered in white speckle noise instead of a clean mahogany wood finish. (evidence: none)
- major: [4. RENDER 4: rear (actually shows the other side)] Opposite side panel: It shows the same projected-texture smearing and white speckle noise as the other side, so there is no consistent wood material. (evidence: none)
- minor: [2. RENDER 2 and 4. RENDER 4] Bottle necks along the front edge: The bottle necks stick out as irregular, uneven lumps of varying size and spacing past the frame face. They look like scan blobs, not bottle necks. (evidence: none)
- minor: [3. RENDER 3 (labelled side left, actually the front)] Overall proportions: The front reads clearly wider than tall (about 1.13:1), while the brief asks for roughly 2.4 m by 2.4 m (square). (evidence: none)
- minor: [2. RENDER 2, 3. RENDER 3, 4. RENDER 4] View labels: The render labels do not match their content. Render 2 and Render 4 are side views, and Render 3 is the front. (evidence: none)
- minor: [1. RENDER 1: three quarter] Frame material: The frame is a flat uniform maroon with no visible wood grain, so it does not read as photorealistic mahogany. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset exhibits heavy reconstruction artifacts, melted bottle geometry, and noisy textures across all views.
- major: [all] bottles and rack interior: Severe geometry distortion, melted details, and noisy surfaces. (evidence: Individual bottles are fused into irregular blobs and cubbies lack clean depth.)
- major: [RENDER 1] diamond bins: Flattened interior geometry with distorted projection textures. (evidence: Diamond bin interiors appear as flat or distorted planar surfaces rather than open storage.)

**OpenAI** (gpt-4.1): fix first, 4/10. The model captures the general form of a wine cellar rack with diamond bins and bottle cubbies, but the scan quality is poor. The surfaces are noisy and lack realism, and the bottles are not well defined. Please improve the scan fidelity and material clarity, and provide source photos for accurate review.
- major: [RENDER 1: three quarter, as painted] bottles and wood surfaces: The surfaces of both the bottles and the wood are extremely noisy, blotchy, and lack the smooth, clean appearance expected of glass and polished mahogany. The bottle shapes are inconsistent and lumpy, and the wood grain is not visible. (evidence: none)
- major: [RENDER 2: front, as painted] bottle cubbies and diamond bins: The individual bottles are not clearly separated or defined, and many appear to merge into each other or the rack, making the geometry unclear and unrealistic. (evidence: none)
- major: [RENDER 3: side left, as painted] bottle ends and rack side: The bottle ends protruding from the rack are irregular and noisy, with visible artifacts and inconsistent shapes, detracting from realism. (evidence: none)
- minor: [RENDER 4: rear, as painted] overall rear surface: The rear surface is overly noisy and lacks any detail or clean finish, which is inconsistent with a finished piece of furniture. (evidence: none)
- missing reference: No source photos of the real subject were provided.
