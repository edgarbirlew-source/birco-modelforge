# Release review: Claude, Gemini and OpenAI

2026-12-01T16:37:45.416Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 5/10 | fix first, 5/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The new body has good, kid-appropriate proportions, and the Cheer move deforms cleanly, with no floating parts and feet planted on the ground. However, the neck join is not finished: there is a torn, jagged patch edge behind the left ear and a clear skin-tone seam around the back of the neck. Blend or rebake the head's neck skirt into the body and match the skin colour before release; also consider tidying the shoes and adding clothing detail.
- major: Neck join, left side behind the ear (profile left): A ragged, torn-looking edge runs diagonally down from behind the ear toward the shoulder. The scanned head's neck skirt overlaps the new neck as a separate patch with a jagged boundary instead of blending in.
- major: Neck and nape skin tone (neck back, nape, profile right): The scanned head's lower neck is lighter and pinker than the new body's skin, so a visible band or seam shows across the back of the neck and under the hair. The requested even skin tone does not carry through the join.
- minor: Nape hairline: The hair texture fades onto the neck as a blurry brown smear with a hard horizontal edge below it, rather than a natural hairline.
- minor: Ears (profile right and left): The ear interiors have dark grey, smeared scan texture that looks like a blotch or hole rather than ear detail.
- minor: Sneakers: The shoes are chunky, slab-soled blocks that read more like clogs than low sneakers, with no laces or upper detail. They look oversized next to the slim legs.
- minor: Tank top and shorts: Both garments are flat and untextured, with no hems, waistband or fabric detail. The top's hem sits as a plain flat edge over the shorts, which looks unfinished beside the realistic scanned head.
- minor: Face close-up (eyes): The face texture is soft and low-resolution at close range, and the eyes read as narrow and half-closed in the idle pose.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Fix first. The head-to-body join is not cleanly blended; there is a stark discontinuity in texture resolution, skin tone, and mesh topology along the neck and jawline. In addition, the side profile reveals an unnatural forward-head posture, and the elbows collapse heavily when flexed.
- major: Neck and head seam: Severe texture, lighting, and color mismatch between the photorealistic scanned head and the flat, untextured brown skin of the body. Obvious jagged seam and UV tearing visible under the jawline, behind the ears, and around the nape.
- major: Neck and spine posture: In the side profile, the neck has an extreme forward jut ('tech neck') and the spine has an exaggerated unnatural curvature, making the posture look distorted.
- minor: Elbows and arms (Cheer animation): Skin weighting causes noticeable volume collapse and pinched topology at the inner elbow when the arms bend upwards.
- minor: Tank top: Armhole and neckline borders have visibly faceted, stepped polygon edges rather than clean, smooth curves.
- minor: Shoes and ankles: The shoes look lumpy, low-poly, and faceted, with an awkward, hollow ankle opening where the leg inserts.

**OpenAI** (gpt-4.1): fix first, 6/10. The new body is proportioned well for a slim 12-year-old and the overall look is clean, but the neck join is a major issue: the seam between the scanned head and the new body is very visible from all angles, with mismatched color and geometry. This breaks the believability of the avatar. The tank top and shorts are serviceable but could use more natural edge detail. Please blend the neck join more smoothly and match the skin tones before release.
- major: neck join (front and back): Visible seam and shading mismatch between the scanned head and the new body, especially at the jawline and nape; the join is obvious and not blended, with a hard edge and color difference.
- major: neck profile (both sides): Jagged, faceted geometry and visible texture mismatch at the neck join; the transition from head to neck is not smooth and looks patchy.
- minor: tank top edges (shoulders and arms): Tank top edges are unnaturally sharp and look painted on, lacking thickness or fabric detail, which breaks realism.
- minor: legs and shorts: Shorts and legs are generally well-shaped, but the shorts' lower edge is too sharp and uniform, lacking natural cloth variation.
- minor: shoes: Shoes are very simple and lack detail, but are passable for this use.
