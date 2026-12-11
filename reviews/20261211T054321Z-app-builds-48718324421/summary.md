# Release review: Claude, Gemini and OpenAI

2026-12-11T05:43:57.407Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Church Altar Platform | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Church Altar Platform (`job-20261211T050912Z-406ba6`)

File sha256: 9c6b777bd16bc2bf0141a28ec6a1d8487a7cb76837d2ba2c152f281b765390b9

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real church altar and pulpit from similar angles)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The layout of altar, pulpit and platform is recognisable, but it needs work before it goes in the library. The see-through arches have ragged white fringes, the lectern desk is a malformed rod, and there is no marble or oak grain. Fixing the front orientation and cleaning the texture speckle would also help.
- major: [3. RENDER 3: side left] Altar front arched openings and cross: The arches are punched straight through the altar, so the background shows through. Their edges are ragged, with white and red fringe artifacts instead of clean carved tracery. (evidence: none)
- major: [2. RENDER 2: front] Pulpit/lectern top: The reading desk is a lumpy, bent rod or handle shape rather than a slanted lectern book board. It reads as a deformed blob. (evidence: none)
- major: [1. RENDER 1: three quarter] Altar materials: No white marble appears anywhere; the only white is texture smear around the openings. The wood is a flat brown with no oak grain, so it does not meet the photorealistic carved oak and marble brief. (evidence: none)
- minor: [2. RENDER 2: front] Model orientation: The 'front' view shows the plain back panel of the altar, and the decorated arched face appears in the side view. The model's front axis seems to be rotated about 90°. (evidence: none)
- minor: [4. RENDER 4: rear] Wood surfaces and platform edge: Red flecks and dark speckle noise are scattered over the brown surfaces and the platform edge, a sign of texture bleed. (evidence: none)
- minor: [1. RENDER 1: three quarter] Altar top: The altar top has an odd L-shaped extension running toward the back. It does not read as a standard altar table top. (evidence: none)
- minor: [1. RENDER 1: three quarter] Carpeted platform: The platform is flat, untextured red with no carpet pile or detail. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset exhibits melted, low-fidelity geometry and lacks realistic material definitions.
- major: [all views] altar and lectern: Melted geometry and poor definition (evidence: Gothic tracery, moldings, and reading stand appear soft and rounded rather than sharp woodwork.)
- major: [all views] surfaces: Unrealistic materials and texture artifacts (evidence: Flat brown color with noisy white splotches instead of photorealistic carved oak and marble.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general shape and layout of a church altar with pulpit, but the details are too soft and the materials do not convincingly represent carved oak or marble. The lack of source photos makes it impossible to confirm accuracy. Please improve the sharpness and realism of the carvings and materials, and provide reference photos for further review.
- major: [RENDER 2: front, as painted] altar front carvings and window cutouts: The window cutouts and carved details are lumpy and imprecise, with some edges appearing melted or overly smoothed, which detracts from the photorealistic carved oak and marble look. (evidence: none)
- major: [RENDER 3: side left, as painted] side panel of altar: The side panel is overly flat and lacks the carved detail and material variation expected for carved oak and marble; the texture appears blurry and painted-on. (evidence: none)
- major: [RENDER 1: three quarter, as painted] general surface and material quality: Surface materials lack the crispness and reflectivity of real oak and marble; the white marble highlights look like paint streaks rather than actual marble inlay or veining. (evidence: none)
- missing reference: Source photos of the real church altar and pulpit from similar angles
