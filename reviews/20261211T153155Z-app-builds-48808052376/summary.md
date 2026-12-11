# Release review: Claude, Gemini and OpenAI

2026-12-11T15:32:30.369Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| White Unicorn | fix first, 5/10 | fix first, 4/10 | ready, 9/10 | **needs correction** |

### White Unicorn (`job-20261211T145908Z-8a6263`)

File sha256: d3b41c965b2d29904e0e47ef8b4d7157f4b4ae80c6f5f48258acbdc618c4bac0

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The body, head, horn and legs are well shaped and the unicorn reads clearly. The tail tip and parts of the mane have broken, lacy, noisy geometry with holes and possibly loose strands, and these need cleaning or rebuilding as solid locks. Smaller fixes include a dented chest patch, speckled spots on the legs, and a coat that does not yet look like a photorealistic white.
- major: [1. RENDER 1: three quarter; 4. RENDER 4: rear] lower tail / tail tip: The tail end breaks into thin, stringy, lace-like strands with see-through holes and speckled noise. It looks like scan or generation debris, not solid hair locks. (evidence: none)
- major: [2. RENDER 2: front] tail strands trailing left of the forelegs: Very thin, ragged strand fragments spread sideways near the ground. Some may be barely attached or floating. (evidence: none)
- minor: [1. RENDER 1: three quarter; 3. RENDER 3: side left] mane on the side of the neck: The mane ends in jagged, clumpy blobs with white speckle artifacts and rough, melted-looking edges. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] mane on the far side and loose mane locks: Several spiky mane locks stick out stiffly from the neck with noisy, speckled surfaces. (evidence: none)
- minor: [2. RENDER 2: front] chest, lower right of centre: A rough, dented patch sits on the otherwise smooth chest muscle. (evidence: none)
- minor: [2. RENDER 2: front; 1. RENDER 1: three quarter] lower legs and right front hoof: Speckled, noisy patches show on the cannon bones and on the front of the right front hoof. (evidence: none)
- minor: [4. RENDER 4: rear] top of neck: A visible vertical seam line runs down the back of the neck, and the crest carries almost no mane volume. (evidence: none)
- minor: [1. RENDER 1: three quarter] whole body surface: The coat reads as a flat untextured grey material with no hair detail, not the requested photorealistic white coat. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the overall anatomical form of the horse and horn is well-blocked, the asset fails review due to uncleaned, severely fragmented geometry in the lower tail and the complete absence of the requested photorealistic white coat textures and materials.
- major: [RENDER 4] tail: Severe mesh noise, jagged edges, and crumbly fragmented geometry at the tips and underside of the tail (evidence: The lower portion of the tail breaks apart into noisy, shredded ribbons and noisy surface clusters rather than clean geometry.)
- major: [RENDER 1] materials / textures: Missing photorealistic white coat texture/materials (evidence: The entire model is displayed in a flat, untextured grey clay/default shader despite the requirement for a photorealistic white coat.)
- minor: [RENDER 1] mane: Noisy, ragged mesh edges along hair locks (evidence: The tips of the mane along the neck show crumbly, scan-like or rough Boolean noise artifacts.)
- minor: [RENDER 2] chest and front leg: Surface dents and seam/depression artifacts (evidence: There is an irregular scar/dent on the right pectoral muscle and a vertical hollow artifact on the lower front leg.)

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, original unicorn model with a convincing horse body, spiral horn, and flowing mane and tail. The overall proportions and anatomy are solid. Only minor mesh artifacts are visible at the tips of the tail, but these do not detract significantly from the model's quality. Ready for release.
- minor: [RENDER 4: rear, as painted] tail (tips): Some tail strands appear slightly lumpy and less defined compared to the rest of the model, with a few minor mesh artifacts visible at the very ends. (evidence: RENDER 4: rear, as painted)
