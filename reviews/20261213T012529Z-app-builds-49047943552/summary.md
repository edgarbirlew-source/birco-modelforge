# Release review: Claude, Gemini and OpenAI

2026-12-13T01:26:11.313Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Building Number Plaque | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | **needs correction** |

### Building Number Plaque (`job-20261213T005307Z-c86448`)

File sha256: 466294cbfe8075b2748c09761393330ea713919cee50f729a3dc1436132f4b9c

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. The overall plaque shape with top and bottom mount tabs is recognisable. However, the face is covered in garbled fake lettering instead of being blank, and the side surfaces carry heavy speckle noise. Clean the texture to a plain metal finish, remove the glyphs, and slim and tidy the lumpy plate and tabs before this goes into the racing scenery library.
- major: [1. RENDER 1: three quarter; 3. RENDER 3: side left] front face of plate: The face is meant to be blank, but it carries painted pale-blue garbled glyphs ('JYGI0 8d', 'LLn. IAB7fH'). This is meaningless decal-like text baked into the texture. (evidence: none)
- major: [2. RENDER 2: front; 4. RENDER 4: rear] side/end surfaces texture: The grey surfaces are covered in white and dark speckle noise, a dirty baked-texture artifact rather than a clean metal finish. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] plate body thickness: The plate is a deep, chunky block with heavily rounded, bulging edges instead of a thin metal plate. (evidence: none)
- minor: [1. RENDER 1: three quarter] top edge and mount tab: The top surface is wavy and lumpy along its length. The top tab has an uneven, melted-looking junction with the plate. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] top and bottom mount flanges: The mount flanges are blobby and asymmetric, with a dented notch on one side at the top and sagging lower lips. There is no clear wall-mount back plate. (evidence: none)
- minor: [2. RENDER 2: front; 3. RENDER 3: side left] view labels: The view labels do not match the images. 'Front' shows an end-on view and 'side left' shows the face, which makes orientation hard to judge. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model includes unwanted pseudo-text markings on the front face instead of a blank plate, along with noisy surface textures.
- major: [front] front face: Unwanted illegible glyphs on face (evidence: Front surface displays glowing pseudo-text scribbles despite blank face requirement)
- minor: [entire model] materials: Heavy speckled texture artifacts (evidence: Rear and side surfaces exhibit noisy white stippling)

**OpenAI** (gpt-4.1): fix first, 4/10. The model is shaped well for a building number plaque, but the face is not blank as required—it has symbols or numbers. Please remove all markings from the front face to match the intended blank sign description.
- major: [RENDER 1: three quarter, as painted] front face of plaque: The face of the plaque has stylized, glowing symbols or numbers, whereas the instructions specify a blank face. (evidence: RENDER 2: front, as painted)
