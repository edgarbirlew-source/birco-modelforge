# Release review: Claude, Gemini and OpenAI

2026-12-01T16:14:04.852Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Daycare Crib Row | fix first, 4/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Daycare Crib Row (`job-20261201T153648Z-53aee3`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The layout and silhouette match the brief: three compact slatted cribs in a row. However, the surfaces are noisy, the white and maple colours are smeared, and several slatted sides have fused into solid panels. Clean up the geometry so the slats are separate and the edges are crisp, then retexture with clean maple and white materials before using this in a daycare scene.
- major: All cribs, overall texture (front and rear views especially): Dense dark and white speckle noise is spread over every wooden surface, so the maple looks dirty and grainy instead of finished wood.
- major: Slats on all long sides: The maple and white colours are smeared into blotchy patches. Pale blue-grey streaks bleed across the slats instead of forming clean, separate white and maple parts.
- major: Inner back walls of all three cribs (three-quarter view): The far slatted sides render as solid, streaky pale panels with smeared vertical marks. You cannot see individual slats or gaps.
- major: Right crib short end (three-quarter view) and end panels (front and rear views): The end slats are fused into a near-solid brown panel with only shallow grooves. Only a few slits open near the centre, so the sides no longer read as slatted.
- minor: Frames, rails and legs: The geometry looks soft and melted. Corners are rounded and lumpy, rails are uneven, and the bottom rails bow, so there are no crisp furniture edges.
- minor: Base under each crib: A thin pale slab or shadow plane sits under each crib, and a thin bar links the cribs at floor level in the side view. These look like stray geometry.
- minor: Crib interiors: There is no mattress, only a slatted base. This is acceptable but makes the prop less convincing for a daycare scene.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset appears to be an unrefined 3D scan featuring severe mesh fusion between slats and low-quality, noisy textures.
- major: side panels: Slats are mostly fused together with solid webbing instead of open gaps
- major: overall frame: Melted, uneven geometry typical of uncleaned photogrammetry
- major: materials: Noisy, low-resolution texture with baked lighting and indistinct wood grain

**OpenAI** (gpt-4.1): fix first, 4/10. The model shape and proportions are correct for a row of daycare cribs, but the textures are a major issue: they are noisy, patchy, and not at all photorealistic. The materials do not convincingly represent maple or painted wood. Consider reworking the UVs and using higher-quality, more realistic textures. Add simple bedding for completeness.
- major: all crib surfaces: Texture is extremely noisy, patchy, and pixelated, with visible speckling and color artifacts. This ruins the photorealistic look and makes the material appear damaged or dirty.
- major: slats and frame: Material transitions are abrupt and unrealistic, with white and brown patches that do not resemble natural maple or painted wood.
- major: crib interiors: Texture stretching and inconsistent color on the inside faces, especially visible from the top view.
- minor: overall model: No visible bedding or mattress, making the cribs look incomplete as daycare props.
