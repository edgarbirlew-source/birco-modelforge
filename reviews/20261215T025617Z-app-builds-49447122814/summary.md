# Release review: Claude, Gemini and OpenAI

2026-12-15T02:56:44.381Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Curly Hair Girl | fix first, 2/10 | fix first, 3/10 | fix first, 4/10 | **needs correction** |

### Curly Hair Girl (`job-20261215T022907Z-81ad29`)

File sha256: 514653144a58c40df9d768d1c8980b21db62fd3d6719a51a96e2fb3c4d54211f

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: The owner's turnaround sheet (front, 3/4, side and back views of Curly Hair Girl) to check the face, hair, clothing and shoe shapes against; OpenAI: missing reference: Source photos of the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 2/10. This file contains six copies of the girl standing in a row, one for each turnaround view, instead of a single character, so it cannot be used as a racing-game model. It should be regenerated as one fused figure. The textures also need cleaning: there is heavy speckle noise, the face is blurry, and there are small holes in the hair and hands. Please supply the turnaround sheet so the shape can be checked.
- major: [1. RENDER 1: three quarter, as painted] Whole model: The character is duplicated into a lineup of six bodies in a diagonal row. The turnaround views were built as separate figures instead of being fused into one model. (evidence: none)
- major: [3. RENDER 3: side left, as painted] Whole model: Seen from the side, the same six-figure lineup is visible, each copy facing a different direction (front, 3/4, side, back). This confirms the turnaround sheet was copied literally. (evidence: none)
- major: [2. RENDER 2: front, as painted] Legs, feet and arm outline: Extra legs and feet from the duplicated bodies show behind the front figure, causing ghosted, overlapping shapes. (evidence: none)
- major: [4. RENDER 4: rear, as painted] Legs, shoes and shorts: Several overlapping sets of legs and stacked shoe soles are visible. The shorts' outline is doubled at the sides. (evidence: none)
- major: [2. RENDER 2: front, as painted] Texture over the whole body: Heavy black and white speckle noise covers the face, T-shirt, arms and legs, making the surface look dirty. (evidence: none)
- major: [2. RENDER 2: front, as painted] Face: The face is blurry and smeared, with dark blotches for the eyes and nose and no clean features. (evidence: none)
- minor: [2. RENDER 2: front, as painted] Right hand (viewer's left): The end of the hand is open or hollow, showing a dark hole. (evidence: none)
- minor: [1. RENDER 1: three quarter, as painted] Hair: The hair mass has small see-through holes and bright stray texture flecks. (evidence: none)
- minor: [1. RENDER 1: three quarter, as painted] Shoes and T-shirt sides: Washed-out yellow and white smears and baked highlight patches appear on the shoes and the sides of the shirt. (evidence: none)
- missing reference: The owner's turnaround sheet (front, 3/4, side and back views of Curly Hair Girl) to check the face, hair, clothing and shoe shapes against

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model mistakenly generated the entire turnaround sheet as an array of six figures rather than a single unified character. Textures and geometry are also noisy and ill-defined.
- major: [Render 1] overall mesh: Asset contains six duplicate bodies in a row instead of a single character (evidence: Six full character figures are modeled in a sequence)
- major: [Render 2] surface textures: Severe point cloud noise and blurred texture details (evidence: Speckled black artifacts and undefined facial features)

**OpenAI** (gpt-4.1): fix first, 4/10. The submission contains multiple duplicate character meshes instead of a single, isolated model as required. Please revise to output only one centered character mesh. No source photos were provided, so only visible issues are reviewed.
- major: [RENDER 1: three quarter, as painted] entire model: Multiple duplicate character meshes are present instead of a single, isolated character as required by the pipeline instructions. (evidence: RENDER 1: three quarter, as painted)
- major: [RENDER 2: front, as painted] entire model: Multiple overlapping character meshes are visible, not a single centered model. (evidence: RENDER 2: front, as painted)
- major: [RENDER 3: side left, as painted] entire model: Multiple character meshes are present, not a single isolated mesh. (evidence: RENDER 3: side left, as painted)
- major: [RENDER 4: rear, as painted] entire model: Multiple character meshes are present, not a single isolated mesh. (evidence: RENDER 4: rear, as painted)
- missing reference: Source photos of the real subject
