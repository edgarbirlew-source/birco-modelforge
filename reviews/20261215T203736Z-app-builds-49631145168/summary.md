# Release review: Claude, Gemini and OpenAI

2026-12-15T20:38:20.915Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Curly-Hair Girl | fix first, 5/10 | fix first, 4/10 | fix first, 4/10 | **needs correction** |

### Curly-Hair Girl (`job-20261215T183037Z-efb55f`)

File sha256: 3d64abd969b9a49d47f0b27cab010e3fb8a2b91c3b4f58e7188fcfbdee1d017e

Gate: **needs correction** (Anthropic: missing reference: A true rear (back 180) render of the model: the render labelled 'rear' (render 4) is actually a right-side profile, so the back of the hair, back, and calves cannot be checked against source photo 1 ')

Source photos sent: SOURCE PHOTO 1: Original character reference, SOURCE PHOTO 2: Actual GPU conditioning after worker preprocessing

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The model is one complete, correctly proportioned figure with no sheet labels, duplicated limbs or loose fragments. However, it has blue eyes instead of brown, a pale seam under the chin, skin specks showing through the hair, and side-profile hair that hides the face. The render set is also mislabelled and has no back view, so the back cannot be verified; fix the textures and hair, then supply correct front, side and rear renders.
- major: [Renders 1-4 (as labelled)] View set / labels: The render labels do not match the content. Render 2 'front' is a side profile, render 3 'side left' is the front view, and render 4 'rear' is the opposite side profile. No back view of the model was supplied. (evidence: Source photo 1 'Back 180')
- major: [Render 3 (labelled side left, actually front) and Render 1 three-quarter] Eyes: The irises are rendered grey-blue. The reference clearly shows warm brown eyes. (evidence: Source photo 1 'Front 0' and Source photo 2)
- major: [Render 3 (front) and Render 1 three-quarter] Chin / neck seam: A pale whitish-grey band runs along the underside of the jaw and chin, and the chin edge looks cut off. This is a texture and geometry seam between the head and neck. (evidence: Source photo 1 'Front 0')
- major: [Renders 1-4] Hair: Orange skin-coloured specks and small holes are scattered through the hair volume, especially on its lower edges and sides. The surface is also lumpy and blobby rather than reading as defined curls. (evidence: Source photo 1 'Back-right 135', 'Back 180')
- major: [Render 2 (labelled front, actually right profile)] Hair vs face in profile: The hair mass wraps forward over the cheek and most of the face, so only the nose and lips poke out. In the reference profile, the whole face and ear sit clearly in front of the hair. (evidence: Source photo 1 'Right 90' and 'Left 270')
- minor: [Render 1 three-quarter] Face: The face looks smeared and asymmetric from the three-quarter angle. The nose and mouth texture are distorted compared with the clean reference face. (evidence: Source photo 1 'Front-right 45')
- minor: [Render 3 (front) and Render 1] Ears / earrings / hearing aid: The gold hoop earrings and the light-blue ear device are reduced to pinkish-white smudges and are not readable as distinct shapes. (evidence: Source photo 1 'Front 0')
- minor: [Render 1 three-quarter] Shorts, left hip: A lighter brownish blotch appears on the olive shorts at the hip, which looks like texture bleed. (evidence: Source photo 1 'Front-right 45')
- minor: [Renders 1 and 3] Hands: The fingers are fused into mitten-like blobs with ragged, splayed tips. (evidence: Source photo 1 'Front 0')
- minor: [Renders 1-4] Tank top: The top shows visibly faceted, patchy shading. (evidence: none)
- missing reference: A true rear (back 180) render of the model: the render labelled 'rear' (render 4) is actually a right-side profile, so the back of the hair, back, and calves cannot be checked against source photo 1 '

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model captures the general proportions but displays noticeable artifacts under the chin, unresolved hand topology, and loss of accessory detail.
- major: [front] chin and neck: White texture and mesh artifact along jawline (evidence: Visible white outline bridging chin and neck)
- minor: [all] hands: Poor finger separation (evidence: Fingers appear fused and blocky)
- minor: [side] ears: Hearing aid accessory lacks definition (evidence: Ear accessories appear blurred and distorted)

**OpenAI** (gpt-4.1): fix first, 4/10. The model captures the basic proportions and pose of the reference character, but key details are missing or poorly represented. Facial features, hair, and accessories need significant improvement for a closer match. Please refine the face, hair, and add the missing earrings and hearing aid for a higher quality result.
- major: [RENDER 1: three quarter, as painted] Face (eyes, mouth, nose, eyebrows): Facial features are overly simplified and lack the expressiveness, detail, and clarity of the reference; eyes are especially flat and lack the defined iris and sclera separation. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 1: three quarter, as painted] Skin and clothing paint: Painted textures are blotchy and lack the smooth, clean look of the reference; color transitions are rough and shading is inconsistent. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 1: three quarter, as painted] Earrings and hearing aid: Earrings and hearing aid are missing or not clearly visible, which are distinctive features in the reference. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 2: front, as painted] Hair: Hair shape is generally correct but lacks the tight, well-defined curls and volume of the reference, appearing more lumpy and less stylized. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 3: side left, as painted] Profile (nose, lips, ear): Profile features are not as pronounced or accurate as in the reference, especially the nose and lips, which lose their stylized shape. (evidence: SOURCE PHOTO 1: Original character reference)
