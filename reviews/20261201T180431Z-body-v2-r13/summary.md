# Release review: Claude, Gemini and OpenAI

2026-12-01T18:04:48.165Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. Overall proportions, clothing fit, the shorts and the Cheer pose all work, and from a distance Cohen looks like a believable slim 12-year-old. The neck is the problem: the head's lower edge shows torn, jagged flaps at the sides, the head is a clearly different skin tone from the new body, and the nape has a blurry patchy seam. Fix the neck blend and match the body tone to the head before release.
- major: Neck join, side of neck below the ears: In both head profiles the scanned head's lower edge ends in a ragged, jagged flap over the new neck and shoulder, especially on the left, where a torn, frayed edge runs diagonally across the neck. This is exactly the torn-flap seam the brief rules out.
- major: Skin tone, head vs body: The scanned head and ears are a lighter, pinker tone than the flat, greyish-brown body skin. The colour step is plain at the neck in the profile and nape shots, and against the face in the front views, so the body does not read as the same person's skin.
- major: Nape and hairline: From behind, the hairline is a blurry smear that fades into a patch of differently shaded scan skin before meeting the body neck. A visible lighter or darker patch outlines where the old head mesh ends.
- minor: Body skin surface: The arms, legs and torso skin are completely flat and untextured next to the photo-real face, so the body looks plasticky and unfinished beside the head.
- minor: Wrists and hands: In the full-body front shot there is a faint tone or shading band at the wrists where the kept scan hands meet the new forearms.
- minor: Sneakers: The shoes are chunky, flat-soled blocks with a sock-like collar and read as clumsy next to the realistic body. They are acceptable but low on detail.
- minor: Tank top: The tank top fits cleanly with good arm holes and V-neck, but it is a uniform flat white with no folds, so it reads as painted-on.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. While the head scan has good detail, it does not integrate well with the replacement body. The skin tone and texturing between the photoreal face and the flat body do not match, the neck seam is jarring, and the head is positioned in an unnatural forward-thrust posture in profile.
- major: neck: Severe texture and color mismatch at the seam where the photorealistic head meets the flat, featureless body material, leaving a harsh visible line and mismatched skin tones.
- major: neck and spine: Unnatural forward-head posture in the side profile, causing the neck to crane excessively forward relative to the shoulders and chest.
- minor: nape and hairline: The bottom border of the photo-scanned hair and neck texture leaves messy, jagged fringe artifacts across the back of the neck.
- minor: shoes: The sneakers are overly blobby and low on definition, lacking proper laces, tongue, collar, and sole details.
- major: body texturing: The arms, torso, and legs use an entirely flat, unshaded brown tone devoid of skin texture, muscle definition, or ambient occlusion, clashing heavily with the scanned face.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall body proportions and clothing fit are good, and the scanned head is well integrated in terms of rig and expression. However, the neck join is too visible and unnatural, especially at the nape and under the ears, with clear seams and mismatches. The nape hairline also needs smoothing and better blending into the neck. Fix these major issues before release for a believable and polished avatar.
- major: neck join (front and back): Visible seam and mismatch between the scanned head and the new body; the join is not smooth and the skin tone transition is abrupt, especially at the nape and under the ears.
- major: nape hairline: The hairline at the nape is jagged and the transition to the neck is not natural, with a visible edge and some floating polygons or texture mismatch.
- major: neck profile (both sides): There are visible geometry and texture mismatches at the lower edge of the head where it meets the neck, with some areas looking like floating or overlapping polygons.
- minor: tank top and shorts edges: The tank top and shorts are generally well-fitted, but the tank top's neckline and armholes are slightly too sharp and geometric, lacking natural cloth curvature.
- minor: shoes: Shoes are a bit blocky and lack detail, but this is minor for the intended use.
