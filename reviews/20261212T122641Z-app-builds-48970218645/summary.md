# Release review: Claude, Gemini and OpenAI

2026-12-12T12:27:18.313Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Futuristic Glass Pavilion | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | **needs correction** |

### Futuristic Glass Pavilion (`job-20261212T114550Z-c5b4b7`)

File sha256: f7728fb348777e15a645ee53afa58d35cc9386761552fad7a8b276e6c8f3aad7

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. This model does not match the brief. It has a thick sloped hipped roof instead of a flat one, no glass, and only a narrow door instead of a wide entrance, so it reads as a temple-like colonnade. The surfaces also carry noisy, speckled scan-style textures with dark blotches on the columns and base. It needs to be remodelled with a flat roof, glazed walls and a wide entrance, and given clean materials.
- major: [2. RENDER 2: front] roof: The roof is a thick, steeply sloped hipped slab with rounded, pillowy edges, not the requested flat roof. (evidence: none)
- major: [2. RENDER 2: front] facade / walls: There is no visible glass anywhere. The front and rear are an open row of thin columns with no glazing, which reads as a classical colonnade, not a glass pavilion. (evidence: none)
- major: [3. RENDER 3: side left] entrance: The only door-like opening is a small, narrow framed doorway in the middle of a plain grey wall, not a wide entrance. (evidence: none)
- major: [1. RENDER 1: three quarter] base plinth / ground slab: The texture is heavy white and grey speckle noise, like an unfiltered photo-scan artefact, not a clean architectural material. (evidence: none)
- minor: [4. RENDER 4: rear] columns: The columns carry dark blotches and streaks, and one column is almost fully black, which looks like scan texture errors rather than intended material. (evidence: none)
- minor: [2. RENDER 2: front] roof underside and edge: The roof edge and underside have scattered dark specks and a noisy dark band along the soffit. (evidence: none)
- minor: [3. RENDER 3: side left] side wall panels: The side walls are flat grey boxes with stretched-looking smeared shading and no metal or glass detailing. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model lacks glass and architectural design, presenting as a mechanical or electronic component with heavy pin structures.
- major: [all] overall structure: Brief mismatch (evidence: Geometry consists of solid opaque slabs and dense rows of pin-like supports lacking glass materials or architectural features.)
- minor: [RENDER 1] base plate: Texture noise (evidence: Base shows prominent speckling and noisy surface artifacts.)

**OpenAI** (gpt-4.1): fix first, 4/10. The model does not convincingly represent a futuristic glass pavilion as described. It lacks glass elements, realistic architectural details, and a defined entrance. Please add more detail and features to make it suitable as a building asset.
- major: [RENDER 1: three quarter, as painted] Roof and columns: The roof and supporting columns appear overly simplified and toy-like, lacking architectural detail, glass elements, or realistic material transitions expected for a futuristic pavilion. The columns are uniform and do not resemble structural supports for a real building of this scale. (evidence: none)
- major: [RENDER 3: side left, as painted] Entrance and side walls: The entrance is not clearly defined or wide as described, and there are no visible glass panels or transparent elements. The side walls are solid and blocky, not matching the 'glass pavilion' description. (evidence: none)
- major: [RENDER 2: front, as painted] Overall proportions and realism: The proportions and lack of detail make the model look more like a stylized toy or architectural massing model than a plausible futuristic building. There are no visible doors, windows, or features that would make it usable as a real pavilion. (evidence: none)
