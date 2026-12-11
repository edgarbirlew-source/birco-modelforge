# Release review: Claude, Gemini and OpenAI

2026-12-11T12:09:35.727Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Roadside Diner | ready, 7/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Roadside Diner (`job-20261211T114416Z-4068cf`)

File sha256: ba78534bad0da5517b062af0fc1ad3ab2cec09577b456c5950eb430611117f31

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): ready, 7/10. The diner shape, proportions and key features (stainless body, sign board, glass door, booth windows) are all present and read well for a racing-game roadside building. Texture quality is the weak point: there is speckle noise on the end walls, a smeared rooftop block, a blurry smear in the door glass and a blank sign face. These are worth cleaning up, but none of them is a broken part.
- minor: [2. RENDER 2: front and 4. RENDER 4: rear] End walls, roof cap and base: The texture is covered in scattered white, dark and red speckle noise, densest along the roof edge and the bottom strip of the wall. (evidence: none)
- minor: [1. RENDER 1: three quarter] Small rooftop sign block at the rear: The chrome face is a smeared, blotchy texture with no clear form or graphics, and it looks unfinished next to the main sign. (evidence: none)
- minor: [3. RENDER 3: side left] Glass double door: A blurry white smear in the centre of the door glass reads as a baked-in artefact rather than a reflection or interior detail. (evidence: none)
- minor: [1. RENDER 1: three quarter] Main sign board face: The sign face is a blank, streaky chrome panel with no lettering or enamel, so it is weak as a diner sign. (evidence: none)
- minor: [2. RENDER 2: front (right edge, mid-height) and 4. RENDER 4: rear (left edge)] Wall corner at the belt line: A small stray nub protrudes from the wall silhouette at the belt-line height. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model resembles a stylized miniature diner rather than a full-scale game asset. Glazing is opaque, textures lack metallic PBR fidelity, and roof fixtures exhibit distortion.
- minor: [RENDER 1] roof vent: pinched geometry and warped texture mapping (evidence: twisted shading on the front face of the roof structure)
- major: [all renders] exterior walls and windows: low texture resolution and opaque painted glass (evidence: blurry trim, painted interior curtains, and non-transparent door glass)

**OpenAI** (gpt-4.1): ready, 8/10. The diner model is visually strong and matches the intended mid-century style, with good use of stainless steel and glass materials. Minor issues include the blank, overly reflective sign board and plain chimneys, but these do not prevent use in a racing game context. No major defects are visible; the model is ready for release.
- minor: [RENDER 1: three quarter, as painted] roof sign board: The sign board's material appears overly reflective and lacks any text or detail, making it look unfinished. (evidence: none)
- minor: [RENDER 3: side left, as painted] roof chimneys: The two chimneys are very plain and lack detail or weathering, making them look less realistic compared to the rest of the model. (evidence: none)
