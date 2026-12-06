# Release review: Claude, Gemini and OpenAI

2026-12-06T04:47:26.098Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Kid Body Base | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | **needs correction** |

### Kid Body Base (`job-20261206T042506Z-6b7fa4`)

File sha256: 1f12aff8f787775620bf5f63909391769715a04062ead0171121e75f63eaa252

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: An actual rear view (the picture labelled RENDER 4 'rear' is a second side profile, so the back of the model is never shown); Reference or art direction for the intended child proportions and art style (Cohen / Sawyer / Emerie); Colour swatches for the intended grey tank top, dark grey shorts and grey sneakers)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. This model is not ready. It reads as a muscular adult man rather than a 1.5 m kid, and the texture is covered in speckle noise and colour bleeding on the shirt, shorts, hands and shoes. The top should also be grey rather than navy, the knee lump and fused fingers need cleanup, and a real rear render is needed for review.
- major: [Picture 2 (labelled RENDER 2 front; shows a side profile) and Picture 4 (labelle] Entire surface: skin, tank top, shorts, sneakers: Dense salt-and-pepper speckling of white, dark and skin-coloured dots covers the whole model from the side. The texture bake or projection is noisy and unusable as a clean base texture. (evidence: none)
- major: [Picture 1 (RENDER 1 three quarter) and Picture 3 (labelled RENDER 3 side left; s] Side seams of tank top and shorts, hands, left sneaker: Skin-coloured and dark blotches are smeared down the right side of the shirt and shorts, across the knuckles, and over the left sneaker and ankle. Colour from neighbouring parts is bleeding onto the wrong surfaces. (evidence: none)
- major: [Picture 3 (front) and Picture 1 (three quarter)] Overall body proportions: The body has an adult male build: broad muscular shoulders, defined biceps and forearm veins, long adult limbs and small adult-scale hands relative to the torso. It does not read as a boy, which defeats its use as a kid avatar base. (evidence: none)
- minor: [Picture 3 (front)] Tank top colour: The tank top is a clearly blue navy, not the grey called for in the brief. (evidence: none)
- minor: [Picture 3 (front) and Picture 1 (three quarter)] Knees and lower legs: The model's left knee has a lumpy, irregular bump. Picture 1 also shows a faint purple-grey ghost shape floating behind and between the knees, and there are streaky vertical ridges on the right shin. (evidence: none)
- minor: [Picture 1 (three quarter) and Picture 3 (front)] Hands: The fingers are fused and mitten-like with blobby, poorly defined knuckles. This reads poorly for a reusable base body. (evidence: none)
- minor: [Picture 1 (three quarter)] Armholes and neckline of tank top: The edges where the shirt meets skin are fuzzy and smeared rather than clean hems, especially at the right armhole. (evidence: none)
- minor: [All pictures] Render set: The labels do not match the content. The picture labelled front is a side view, the one labelled side left is the front, and the one labelled rear is another side view. No back view was supplied. (evidence: none)
- missing reference: An actual rear view (the picture labelled RENDER 4 'rear' is a second side profile, so the back of the model is never shown); Reference or art direction for the intended child proportions and art style (Cohen / Sawyer / Emerie); Colour swatches for the intended grey tank top, dark grey shorts and grey sneakers

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset exhibits extensive baking or point-cloud noise on lateral surfaces and is missing a proper rear render. Surface textures require cleanup before integration.
- major: [side left, rear] entire body: Severe point-cloud stippling and texture noise artifacts across the surface (evidence: Heavy pixelated speckling covers arms, torso, legs, and shoes in profile views)
- minor: [rear] camera angle: Incorrect view provided (evidence: Fourth image displays a side profile rather than the requested back view)
- minor: [all] footwear: Low geometric definition and indistinct form (evidence: Sneakers appear blobby with poor tread definition and heavy speckling)
- minor: [three quarter, front] neck: Unrefined stump termination (evidence: Abrupt planar cutoff with noticeable boundary artifacts)

**OpenAI** (gpt-4.1): fix first, 4/10. The model's proportions and pose are appropriate for a kid base, but there are major texture and surface noise issues throughout the body, clothing, and shoes. These artifacts must be cleaned up for the asset to be usable as a library base. Please address the speckling and patchiness before resubmitting.
- major: [RENDER 1: three quarter] neck stump, arms, shorts, shoes: Heavy visible texture artifacts and noise, especially around the neck stump, arms, shorts, and shoes. These appear as black speckles and patchy areas, breaking the clean look expected for a reusable base. (evidence: RENDER 1: three quarter)
- major: [RENDER 2: front] arms, hands, legs, shoes: Persistent speckling and patchiness on the skin and shoes, which is visually distracting and reduces asset quality. (evidence: RENDER 2: front)
- major: [RENDER 3: side left] entire body: Texture noise and speckling are present throughout the model, especially visible on the arms and legs. (evidence: RENDER 3: side left)
- major: [RENDER 4: rear] entire body: Rear view also shows the same speckling and patchiness, confirming it is a model-wide issue. (evidence: RENDER 4: rear)
