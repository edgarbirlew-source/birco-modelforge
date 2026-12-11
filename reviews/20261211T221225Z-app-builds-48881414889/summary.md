# Release review: Claude, Gemini and OpenAI

2026-12-11T22:12:58.585Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Fantasy Dwarf | fix first, 6/10 | fix first, 5/10 | fix first, 5/10 | **needs correction** |

### Fantasy Dwarf (`job-20261211T214059Z-b9ec00`)

File sha256: cabe79abf59549963498193e87082d8422f2fec509b7f60ee197a4c2c64dd465

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 6/10. The dwarf's shape, proportions and outfit match the brief well, and the face and cloth textures are convincing. However, there are clear texture-projection errors: brown smears on the tunic near the belt and coloured speckles on the trousers and boot. There is also scattered noise on the back and hands, and the hair and beard look plastic. Clean up the texture bake and add hair detail before release.
- major: [1. RENDER 1: three quarter] Tunic and belt on the figure's right side, around the waist: Brown leather-coloured smears and patches are projected onto the grey tunic above and below the belt. The belt texture also breaks up into blotches, a clear texture-projection or baking error. (evidence: none)
- major: [1. RENDER 1: three quarter] Far (left) trouser leg and boot: Scattered light and orange speckles are spread across the dark trousers and boot leather. They look like misplaced texture fragments, not wear. (evidence: none)
- minor: [1. RENDER 1: three quarter] Beard braid tips and right-hand braid: Speckled, patchy colour bleeds onto the braid ends near the belt buckle and hem. (evidence: none)
- minor: [4. RENDER 4: rear] Tunic lower back and hem: Clusters of black specks and dots sit on the back of the tunic and along the hem edge. (evidence: none)
- minor: [4. RENDER 4: rear] Backs of both hands: Dark smudged marks and broken texture appear along the outer edges of the hands. (evidence: none)
- minor: [4. RENDER 4: rear] Back of head and hair: The hair reads as a smooth, featureless brown shell with no strand detail. This does not meet the photorealistic brief and clashes with the more detailed face. (evidence: none)
- minor: [2. RENDER 2: front] Central beard section: The central beard area is sculpted in segmented lumps that read like abdominal muscles rather than hair. The beard surfaces overall look smooth and plastic. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has good overall form, but suffers from severe clipping between the beard and belt buckle, alongside texture baking noise.
- major: [front] beard and belt: Severe mesh clipping between beard braids and belt buckle (evidence: Central and side beard braids intersect directly through the buckle geometry)
- minor: [all] textures: Baking artifacts and dark noise speckles (evidence: Black speckling visible across the belt, boots, tunic hem, and hands)

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the overall shape and attire of a fantasy dwarf well, but there are major texture and material issues on the belt, boots, and lower tunic in all views. These artifacts break the photorealistic intent and need to be corrected before release.
- major: [RENDER 1: three quarter, as painted] belt, boots, lower tunic: Large, patchy areas of texture stretching, discoloration, and visible artifacts, especially on the belt, boots, and lower tunic, breaking the photorealistic look. (evidence: RENDER 1: three quarter, as painted)
- major: [RENDER 2: front, as painted] belt, boots, lower tunic: Patchy, inconsistent texturing and visible artifacting on the belt, boots, and lower tunic, detracting from realism. (evidence: RENDER 2: front, as painted)
- major: [RENDER 3: side left, as painted] belt, boots, lower tunic: Texture artifacts and discoloration continue on the belt, boots, and lower tunic, clearly visible from the side. (evidence: RENDER 3: side left, as painted)
- major: [RENDER 4: rear, as painted] belt, boots, lower tunic: Texture issues and artifacting persist on the belt, boots, and lower tunic, visible from the back as well. (evidence: RENDER 4: rear, as painted)
