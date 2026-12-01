# Release review: Claude, Gemini and OpenAI

2026-12-01T13:43:49.539Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Conference Table Set | fix first, 4/10 | fix first, 2/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Conference Table Set (`job-20261201T131847Z-a7f080`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The layout and central power box are recognisable, but the set does not meet the brief. It has eight chairs instead of ten, the table is much too short for its width, and the chairs are blue instead of black. The textures are noisy, with white speckle on the chair backs and blotchy smears on the bases and table panels, so this needs rework before it goes into the library.
- major: Chair count: Only eight chairs are present (three per long side and one at each end), not the ten requested.
- major: Table top proportions: In the three-quarter view the top is only about 1.7 times as long as it is wide. The brief calls for about 3.3:1 (4 m × 1.2 m), so the table reads far too short and squat.
- major: Chair mesh backs and seats: The mesh is saturated navy or slate blue rather than black.
- major: Chair backrests (top-centre and right-end chairs in the three-quarter view): Heavy white speckle and fleck noise is baked into the backrest texture, giving a dirty, broken look.
- minor: Chair bases, armrests and casters: The white or silver metal is streaked with blue blotches. The caster feet show cyan patches in the front and rear views.
- minor: Table base/modesty panel: The panel is a reddish-brown colour with blotchy dark and blue smears. It does not match the orange top and does not read as walnut veneer.
- minor: Table top surface: The top is a flat orange-tan with no visible walnut grain, so it falls short of the photorealistic veneer requested.
- minor: Armrest loops on several chairs: The arm geometry is lumpy and uneven, with pinched or tangled sections. This is most visible on the far-side chairs.

**Gemini** (gemini-3.8-flash): fix first, 2/10. The asset suffers from severe reconstruction artifacts, melted and distorted geometry, and degraded textures characteristic of an uncleaned 3D scan, failing to meet library standards for photorealism and clean modeling.
- major: chairs: Severe geometry distortion and melting artifacts across the wheel bases, frames, and armrests.
- major: materials and textures: Textures are noisy, blotchy, and heavily degraded with baked artifacts instead of clean photorealistic walnut veneer and black mesh.
- major: central power data box: The power grommet/box in the center of the table is an undefined, warped blob without functional detail or clean geometry.
- minor: chairs: Only 8 chairs are included instead of the requested 10 task chairs.

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and layout are correct for a conference room set, but the textures and materials are far from photorealistic. The chairs have severe blotching and artifacting, and the table lacks convincing wood detail. Surfaces on the chairs are lumpy and not smooth. Significant improvements are needed to meet photorealistic standards.
- major: chairs (all): Texture appears blotchy and inconsistent, with visible artifacts and non-photorealistic patches, especially on the mesh backs and bases.
- major: chair bases: Color and shading are uneven, with blue splotches and unrealistic highlights, breaking the photorealistic intent.
- major: table base: Texture is patchy and lacks realistic wood grain or veneer detail, especially on the vertical surfaces.
- major: chair arms and legs: Jagged, lumpy surfaces are visible, indicating poor mesh or normal quality.
- minor: power/data box: Very low detail, appears as a flat white patch without any visible ports or realistic features.
