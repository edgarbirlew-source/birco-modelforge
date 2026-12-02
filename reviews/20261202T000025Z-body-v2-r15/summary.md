# Release review: Claude, Gemini and OpenAI

2026-12-02T00:00:41.866Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 4/10 | fix first, 4/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The new body has good kid proportions, and the tank top, shorts and Cheer move work. However, the neck join into the scanned head shows torn flaps, notches and a lumpy nape, and the head's skin tone doesn't match the flat brown body. Fix the neck seam and blend the skin colour and texture across the join before release.
- major: Neck join to scanned head (profile right/left): In the profile close-ups the head's lower edge ends in jagged, torn-looking flaps with sharp notches and a pale cut-out gap where the neck meets the jaw and the area behind the ear. It reads as a hole or loose flap, not a fitted join.
- major: Nape / back of neck: The nape is lumpy and uneven, with a stepped, wavy silhouette where the scanned head meets the body neck. The hairline transition behind the ears is blotchy.
- major: Skin tone head vs body: The scanned face, ears and neck top are pinker, lighter and photo-textured. The new body is a flat, darker brown with no texture, so a visible colour and detail seam runs around the neck.
- minor: Neck shape and posture (side view): The neck is thin and pitched forward with the head jutting ahead of the shoulders, which looks slightly unnatural.
- minor: Body skin surface: The arms, legs and torso are completely flat-shaded with no skin detail. This clashes with the realistic scanned head and hands and looks unfinished next to them.
- minor: Shoes: The sneakers are blocky, low-detail shapes with a flat sole. The ankle opening shows a thin flap edge against the leg.
- minor: Mouth (eyes close-up): The lower lip shows a thin red/dark sliver gap that looks like an inner-mouth seam. The eyes read heavy-lidded.
- minor: Tank top hem and armholes: The hem and armhole edges are very clean but have no thickness, so they read as painted-on cut lines rather than fabric edges.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model cannot be released in this state. While the scanned face itself has character, the head-to-body splice suffers from jarring texture disparity, severe anatomical pinching at the nape, and an awkwardly hooked neck angle. Additionally, the shoes are roughly modeled and the clothing requires basic hems and material definition.
- major: Neck and nape join: Severe anatomical and mesh discontinuity where the scanned head meets the body mesh. In profile and rear views, the neck curves awkwardly with an unnatural forward head thrust and sharp pinching/creasing at the nape.
- major: Skin textures / Materials: Extreme visual mismatch between the detailed, photographic skin texture of the head/ears and the completely flat, unshaded solid-colour skin texture on the neck, torso, arms, and legs, making the neck seam glaringly obvious.
- major: Shoes: The sneakers are very crude and unfinished, showing distorted, blocky topology, faceted curves, and jagged clipping collars around the ankles.
- minor: Clothing (tank top and shorts): The clothing lacks thickness, seams, hems, or fabric texturing, appearing painted on or cut with paper-thin edges.
- minor: Shoulder rigging / Cheer pose: Underarm and deltoid deformation in the raised-arm cheer pose collapses awkwardly, pinching the geometry around the armpits.

**OpenAI** (gpt-4.1): ready, 9/10. The new body is well-proportioned and fits the head and hands naturally, with no visible holes, floating parts, or mismatched seams at the neck. The tank top and shorts fit smoothly with clean edges, and the Cheer move works without distortion. The skin tone is even and realistic, and the shoes are properly placed. This is a strong, believable update—ready for release.

