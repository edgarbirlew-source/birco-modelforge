# Release review: Claude, Gemini and OpenAI

2026-12-11T03:31:59.625Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Bank Teller Counter | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | **needs correction** |

### Bank Teller Counter (`job-20261201T191724Z-608ed6`)

File sha256: d9406069dc8ea3aa2cc5bb72132c5beaec124ca9d218074410ad325ec5a33c8b

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real subject (actual bank teller counter))

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. The model has the basic stepped wooden counter shape, but the glass security partition is missing entirely and the three teller stations are not defined. The back top surface is a lumpy melted mass, and the end textures are full of speckle noise. It needs the glass added, proper station geometry, and cleaned-up surfaces and textures before it can go into the library.
- major: [1. RENDER 1: three quarter; 3. RENDER 3: side left] Glass security partition: There is no glass at all. The four posts stand bare, with nothing spanning between them, so the required 0.8 m glass partition above the counter is missing. (evidence: none)
- major: [1. RENDER 1: three quarter; 3. RENDER 3: side left] Teller stations: The counter top is four raised blocks with four posts and small recesses between them. There are no clearly defined three teller stations (no transaction windows, work surfaces or customer ledges), so the station layout does not read as requested. (evidence: none)
- major: [2. RENDER 2: front; 4. RENDER 4: rear] Rear of counter top behind the raised blocks: Lumpy, melted orange-brown blobs bulge up and spill over the back edge of the lower counter ledge. The surface is shapeless, not a modelled teller work surface. (evidence: none)
- major: [2. RENDER 2: front; 4. RENDER 4: rear] End panels and ledges: The texture is covered in white and dark speckle noise, with a dark smudged patch near the upper back corner. This looks like texture baking artifacts rather than wood veneer. (evidence: none)
- minor: [1. RENDER 1: three quarter; 2. RENDER 2: front] Metal posts and side knobs: The posts have blobby, uneven knob fittings and random rust specks. The white half-domes stuck on the raised block faces look like stray scan blobs, not hardware. (evidence: none)
- minor: [1. RENDER 1: three quarter; 3. RENDER 3: side left] Granite surfaces: The granite appears only as thin dark trim bands. There is no readable granite counter top, so the requested material set is only partly delivered. (evidence: none)
- minor: [2. RENDER 2: front; 3. RENDER 3: side left] View labelling: The render labelled 'front' shows the short end, and the one labelled 'side left' shows the long face. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model lacks the required glass security panels between the upright posts, exhibits blobby geometric artifacts on the rear side, and lacks photorealistic architectural materials.
- major: [all renders] security partition: missing glass partition panels (evidence: only metal support posts are present with empty brackets)
- major: [RENDER 1, 2, 4] rear counter area: deformed blobby geometry (evidence: irregular curved masses bulging outward behind the main counter wall)
- minor: [all renders] surfaces: unrealistic materials and texture artifacts (evidence: muddy painted surfaces with dense white noise speckles rather than wood veneer or polished stone)

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the basic shape of a teller counter with dividers, but it is missing the crucial glass security partitions and realistic material finishes. Please add the glass panels and improve the material realism for wood, granite, and glass to meet the photorealistic requirement. Source photos of a real bank counter would help ensure accuracy.
- major: [RENDER 1: three quarter, as painted] glass security partition: No visible glass panels above the counter, only metal posts are present, which does not match the description of a glass security partition. (evidence: none)
- major: [RENDER 1: three quarter, as painted] materials (wood, granite, glass): Materials lack photorealistic detail; wood and granite appear flat and uniform, and glass is missing entirely. (evidence: none)
- minor: [RENDER 2: front, as painted] countertop and dividers: Countertop and dividers have visible texture repetition and lack the depth and reflectivity expected of granite and glass. (evidence: none)
- missing reference: Source photos of the real subject (actual bank teller counter)
