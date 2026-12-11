# Release review: Claude, Gemini and OpenAI

2026-12-11T05:02:55.035Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Church Pew | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Church Pew (`job-20261211T043139Z-a75fe8`)

File sha256: 5725d5ff46ef87039baa88c1deee06e5fdc888ffc5659ab00b4f6535b91640e4

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real church pew)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The overall pew shape, the panelled backrest and the end panels read well as a church prop. However, the requested kneeler is missing, and both end panels have a heavily speckled, streaked texture that breaks the dark-oak look. Add the kneeler and rebake or clean the end panel and tracery textures before this goes into the library.
- major: [1. RENDER 1: three quarter] Kneeler (front, below seat): The requested kneeler is missing. Below the seat there is only a recessed dark panel and a floor rail, with no hinged or fixed kneeling board. (evidence: none)
- major: [2. RENDER 2: front (shows the end panel) and 4. RENDER 4: rear (shows the other ] End panel wood texture: Both end panels are covered in dense white and black pixel speckle. Bright vertical and horizontal streak bands cross the panel, and texture seams show through. This reads as a corrupted or poorly baked texture, not dark oak. (evidence: none)
- major: [1. RENDER 1: three quarter] Left end panel, inner face and top: Grey and white smeared patches and dark blotches appear on the wood. This looks like texture bleed from the grey tracery or unprojected areas. (evidence: none)
- minor: [2. RENDER 2 and 4. RENDER 4] Gothic tracery in end panel openings: The tracery is a soft, blobby grey shape with mottled brown speckles. It does not match the wood of the end panel. Its edges are blurry and lumpy, not crisp carved wood. (evidence: none)
- minor: [3. RENDER 3: side left (shows the long back)] Underside of seat rail: There is a ragged, noisy strip of black and orange texture just under the seat rail above the lower back panels, which looks like a seam. (evidence: none)
- minor: [1. RENDER 1: three quarter] Centre support leg, front face near floor: There is a small black square artifact or hole on the centre support. (evidence: none)
- minor: [2, 3, 4 (labels)] View labels: The view labels do not match the content. 'front' and 'rear' show the end panels, and 'side left' shows the back of the pew. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Overall form matches a church pew, but the end panels suffer from heavy texture corruption and noise artifacts requiring correction.
- major: [RENDER 1, 2, 4] end panels: severe texture noise and baked artifacting (evidence: heavy white speckling and noisy map corruption across side recesses and exterior faces)
- minor: [RENDER 1] left interior panel: texture stretching and distortion (evidence: smeared textures along the inner left wall)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the overall shape and features of a church pew, but there are major issues with surface smoothness and texture quality, especially on the left end panel. The wood material appears rough and speckled in places, which detracts from realism. Please address the geometry and texture artifacts for a more polished result. Source photos are needed for a full accuracy check.
- major: [RENDER 1: three quarter, as painted] Left end panel and seat corner: Noticeable surface roughness, lumpy geometry, and texture artifacts, especially on the left end panel and seat edge, breaking the smooth wood appearance. (evidence: none)
- major: [RENDER 3: side left, as painted] Left end panel: Heavy speckling and roughness in the texture, with some geometry distortion, making the material look unrealistic and damaged. (evidence: none)
- minor: [RENDER 2: front, as painted] Lower front panel: Texture stretching and inconsistent shading, with some areas appearing unnaturally dark or flat compared to the rest of the bench. (evidence: none)
- minor: [RENDER 4: rear, as painted] Rear lower edge: Visible seam or texture mismatch along the lower rear edge, disrupting the continuity of the wood grain. (evidence: none)
- missing reference: Source photos of the real church pew
