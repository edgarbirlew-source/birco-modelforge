# Release review: Claude, Gemini and OpenAI

2026-12-01T13:52:55.169Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The new body, outfit and Cheer pose look clean and believable at full-body distance. The neck join is not ready: there are torn, gappy edges below the ears, a mismatched skin patch, and a chopped nape hairline that are obvious in any close or side view. Blend and fill the head-to-neck seam and match its skin tone to the body before release.
- major: neck join (front and sides): Ragged, torn-looking edge where the scanned head's lower boundary meets the new neck. The profile views show jagged flaps and white see-through gaps below the ear, and the front view shows a visible collar-like ridge and a white spot under the chin.
- major: neck/nape skin tone: The scanned head's neck skin is a different, blotchier and warmer tone than the even body skin. This leaves an obvious mismatched patch with a hard border around the neck and nape.
- major: nape hairline: The hair ends in a hard, chopped, blotchy edge with skin-coloured smears and stray scan fragments at the back of the neck rather than a natural hairline.
- major: neck back: In the neck-back view the scanned head's lower shell sits visibly separate from the body neck, with a stepped edge and jagged dark bits around the collar line.
- minor: tank top: The top is made from the body itself, so it has no hem thickness. The armholes are very deep, cutting far down the side ribs, and the edges look painted on with slightly jagged borders rather than like cloth.
- minor: shoes: The sneakers are chunky boot-like blocks with a high ankle cuff and a plain grey sole. They read more like ankle boots than low sneakers.
- minor: wrists/hands: In the whole-body front view there is a faint light seam or tone change at the wrists where the kept scanned hands meet the new arms.
- minor: proportions: The head looks slightly small for a 12-year-old relative to the long torso and legs, though this is within plausibility.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model cannot be released in this state. The neck seam has broken geometry with open gaps through the mesh, and the photorealistic head texture severely clashes with the flat, untextured body mesh.
- major: Neck / Head junction: Severe mesh tearing, open gaps, and unstitched jagged boundaries where the scanned head meets the base body neck, leaving visible holes into the background.
- major: Skin texture and tone: Harsh mismatch between the detailed, phototextured head and the completely flat, untextured, darker brown shading on the neck, torso, arms, and legs.
- minor: Shoulders / Armpits: In raised poses such as the Cheer animation, the shoulder and armpit geometry pinches and collapses unnaturally.
- minor: Tank top and shorts: Clothing lacks realistic hems, seams, or cloth thickness, appearing as flat, jaggedly delineated surface geometry.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and clothing read well as a slim kid, and the scanned head is expressive and clear. However, the neck join is very visible and breaks realism, with harsh seams and mismatched tones. The tank top edges could be softened for a more natural look. Please blend the neck join and smooth the transition to the head before release.
- major: neck join (front and back): Visible seam and mismatched skin tone/texture between the scanned head and the new base body; the join is harsh and not blended, especially at the nape and under the chin.
- major: neck (side views): Jagged, faceted edge and visible geometry mismatch where the head meets the neck, especially behind the ears and at the nape.
- minor: tank top edges (shoulders and arms): Tank top edges are unnaturally sharp and cut into the body mesh, lacking thickness or natural cloth transition.
- minor: body proportions: Slightly stylized proportions (arms and torso) are acceptable for a stylized avatar but may look less realistic next to the scanned head.
