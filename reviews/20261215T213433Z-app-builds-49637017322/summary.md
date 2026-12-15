# Release review: Claude, Gemini and OpenAI

2026-12-15T21:35:09.140Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Curly-Hair Girl | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Curly-Hair Girl (`job-20261215T201411Z-858b23`)

File sha256: cd04c8f458e21675fb5283c72cc6f2a4eea3c842aa0c1672538f0bc2da2892b9

Gate: **needs correction** (Anthropic: missing reference: A true rear (back 180) render of the model. RENDER 4 is labelled rear but shows a side profile, so the back of the hair, tank top and shorts cannot be checked against Back 180 on the sheet.)

Source photos sent: SOURCE PHOTO 1: Original character reference, SOURCE PHOTO 2: Actual GPU conditioning after worker preprocessing

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The body is a single intact figure that stands correctly, and the GPU conditioning matches the front of the original sheet. However, the face has a pale seam under the chin and the wrong eye colour, the hair swallows the face from the side, and the earrings and hearing devices are missing. A true rear render was not supplied (RENDER 4 is a side view), so the back could not be checked. Fix these issues before the character is used in the racing game.
- major: [RENDER 2: front, as painted; RENDER 1: three quarter] Chin / jawline: A pale grey-white band runs along the jaw and under the chin. It looks like a texture seam or exposed backface rather than skin. (evidence: SOURCE PHOTO 1: Front 0 (skin continues smoothly from face to neck))
- major: [RENDER 2: front, as painted] Eyes: The irises are pale blue-grey. The reference shows warm brown eyes. (evidence: SOURCE PHOTO 1: Front 0 and master profile; SOURCE PHOTO 2)
- major: [RENDER 3: side left, as painted; RENDER 1: three quarter] Hair mass over face: The hair volume sits too far forward. In profile only the nose and lips poke out of the hair, and in three-quarter view hair covers half the face. On the sheet the hair sits behind the face and the whole profile is visible. (evidence: SOURCE PHOTO 1: Left 270 and Front-right 45)
- major: [RENDER 2: front, as painted; RENDER 1: three quarter] Ears, earrings, hearing aids: The gold hoop earrings and the blue behind-ear devices are missing. The ears are not legible as separate shapes. (evidence: SOURCE PHOTO 1: Front 0, Right 90, Left 270)
- minor: [RENDER 1: three quarter; RENDER 3: side left; RENDER 4] Hair surface: Many skin-coloured specks and small gaps show through the curls. This reads as holes or texture bleed in the hair. (evidence: SOURCE PHOTO 1: Back-right 135 (solid dark brown curls))
- minor: [RENDER 1: three quarter; RENDER 2: front] Hands: The hands are blobby, with fingers fused or barely defined and a rough, noisy texture at the fingertips. (evidence: SOURCE PHOTO 1: Front 0)
- minor: [RENDER 1: three quarter, as painted] Shorts, right hip: A brownish smeared patch is baked into the olive shorts on the right side. (evidence: SOURCE PHOTO 1: Front-left 315)
- minor: [RENDER 2: front; RENDER 1: three quarter] Tank top: The shading is visibly faceted and blotchy across the cream top. (evidence: SOURCE PHOTO 1: Front 0)
- minor: [RENDER 2: front, as painted] Face likeness: The face is flattened and smudged, with a weaker smile and less defined features than the reference character. (evidence: SOURCE PHOTO 1: master profile)
- missing reference: A true rear (back 180) render of the model. RENDER 4 is labelled rear but shows a side profile, so the back of the hair, tank top and shorts cannot be checked against Back 180 on the sheet.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model generally matches the character reference but has a visible geometry artifact beneath the chin and unrefined extremities.
- major: [front] chin: Unwanted pale artifact band under jawline (evidence: Grey-white mesh ring visible along the bottom of the chin)
- minor: [side] hair: Hair volume is overly blocky with unnatural rear overhang (evidence: Extreme horizontal extension of hair mass seen in profile)
- minor: [all] limbs: Fused digits on hands and feet (evidence: Toes and fingers lack clear separation compared to reference)

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the general proportions and pose of the reference character, but there are major issues with facial detail, hair definition, and missing accessories like the earrings and hearing aid. Paint and texture quality are also significantly lower than the reference, resulting in a less polished appearance. Please address these issues for a closer match to the source.
- major: [RENDER 1: three quarter, as painted] Face: Facial features (eyes, nose, mouth) are much less defined and lack the expressiveness and clarity of the reference; the eyes are especially blurry and lack the sharpness and highlight seen in the reference. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 1: three quarter, as painted] Hair: Curly hair lacks the crisp, well-defined curls and volume of the reference, appearing more lumpy and less detailed. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 2: front, as painted] Earrings and hearing aid: Earrings and hearing aid are missing or not visible, which are distinct features in the reference. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 2: front, as painted] Paint/texture: Paint on the face and clothing is blotchy and lacks the smooth, clean look of the reference; the shirt and shorts have visible texture artifacts. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 3: side left, as painted] Profile shape: Profile of the face and head is less accurate, with the nose and lips less pronounced and the jawline less defined than in the reference. (evidence: SOURCE PHOTO 1: Original character reference)
- major: [RENDER 4: rear, as painted] Hair volume and shape: Back of the hair is less voluminous and lacks the well-defined, rounded shape seen in the reference. (evidence: SOURCE PHOTO 1: Original character reference)
