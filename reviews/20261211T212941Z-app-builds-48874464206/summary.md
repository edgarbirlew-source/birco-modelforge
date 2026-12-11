# Release review: Claude, Gemini and OpenAI

2026-12-11T21:30:13.738Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Fantasy Elf | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Fantasy Elf (`job-20261211T210043Z-c3d7ff`)

File sha256: acfe997f848f11301635f0b19ea1cfcded5a77dd9c5e0b78f47b44871b19a6d5

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real subject (for shape and texture accuracy))

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The elf design reads clearly: pointed ears, linen tunic, belt and leather boots, with a believable slender figure and good proportions. However, the texture has widespread speckle artefacts, worst on the right leg and boot and on the tunic sides, which break the photorealistic look. Clean up the texture bleed and the frayed hem edges, and refine the hair and pouch, before the model goes into the library.
- major: [1. RENDER 1: three quarter] right trouser leg and right boot: Dense scatter of white/light speckles across the trouser leg and boot surface, reading as broken texture pixels rather than material detail (evidence: none)
- major: [1. RENDER 1: three quarter] tunic side panel below armpit and near hem (viewer's left side): Dark brown/black speckle flecks on the cream linen along the side seam and hem, like texture bleed from trousers or background (evidence: none)
- minor: [2. RENDER 2: front] tunic hem, cuffs and boot shafts: White and dark fleck artefacts along the hem edges, at the sleeve cuffs and on both boots (evidence: none)
- minor: [3. RENDER 3: side left] tunic hem and sleeve cuff: Ragged dark specks along the hem edge and around the cuff; the hem edge also looks frayed and uneven in the geometry (evidence: none)
- minor: [4. RENDER 4: rear] hair at shoulders and tunic hem: Hair ends merge into the tunic as a smeared blob with white flecks at the edge; the back of the hair is flat with little strand definition; white flecks along the back hem (evidence: none)
- minor: [2. RENDER 2: front] belt pouch and hanging belt end: The pouch and strap end look smeared and lumpy, with poorly defined form and stray light pixels on the pouch (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model displays widespread speckled noise artifacts across the textures and indistinct anatomical details.
- major: [all views] legs, boots, tunic, hands: Severe texture noise and baking artifacts (evidence: Visible white speckling across the lower tunic, pants, and boots)
- minor: [renders 1, 2, 3] hands and face: Poor anatomical definition and blurry texturing (evidence: Fingers lack definition and facial features appear smudged)

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the basic fantasy elf concept, but there are major issues with texture quality, especially on the boots, pants, and face. The lack of detail in the hands and hair further reduces realism. Please address the texture artifacts and improve anatomical and surface detail for a photorealistic result. Source photos would help for more accurate feedback.
- major: [RENDER 1: three quarter] Boots, lower pants, and tunic: Significant texture artifacts and speckling, especially on the boots and pants, which break the photorealistic look and appear as noise or missing data. (evidence: none)
- major: [RENDER 2: front] Face and skin: Facial features are blurred and lack definition, with an unnatural, almost mask-like appearance that detracts from photorealism. (evidence: none)
- major: [RENDER 2: front] Hands: Hands are blocky and lack anatomical detail, with visible texture stretching and low resolution. (evidence: none)
- minor: [RENDER 3: side left] Ear and nose: Ear and nose shapes are indistinct and lack the crispness expected for a photorealistic elf; ear point is not well defined. (evidence: none)
- major: [RENDER 4: rear] Hair: Hair appears as a single, undetailed mass with little texture or strand definition, looking more like a helmet than real hair. (evidence: none)
- missing reference: Source photos of the real subject (for shape and texture accuracy)
