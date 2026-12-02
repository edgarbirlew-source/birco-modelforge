# Release review: Claude, Gemini and OpenAI

2026-12-02T00:36:06.598Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The new body, clothes and Cheer pose work at a distance, but the neck seam is not finished. There is a jagged flap at the side of the neck, a patchy scan-skin band at the nape, and the face is a clearly different skin tone from the body. Blend the neck into the head and match the skin colour before release, then tidy the tank-top armhole and the blocky shoes.
- major: Neck join, side of neck below the ears (profile right and left): The silhouette where the neck meets the shoulder has a jagged, stepped outline that looks like a cut flap. The scan's blotchy, hair-tinted skin under the ear ends in a visible patch edge against the smooth new body skin.
- major: Skin tone, face versus body: The scanned face and ears are pinker and lighter, while the neck, chest, arms and legs are a flatter greyish mauve-brown. Most of all in the neck-front view, the head reads as coming from a different person. The brief asks for one even skin tone, and the head is not blended into it.
- major: Nape and hairline (neck back, nape views): The hair stops on an abrupt, blurry edge. Below it is a mottled band of scan skin that does not blend into the smooth body skin, so the back of the neck looks like two textures pasted together.
- minor: Tank top, right armhole (neck front view): There is a small rectangular notch or step in the armhole edge under the arm. The garment also has no hem or edge thickness, so it reads as paint on the skin rather than a fitted top.
- minor: Sneakers: The shoes are boxy and slab-like with a flat, faceted sole and a rough top opening around the ankle. They look low-detail next to the realistic body.
- minor: Overall proportions: The head looks slightly small for the shoulders and torso. The figure reads a little older and more adult-built than a slim 12-year-old.
- minor: Cheer move, shoulders: The tank-top straps stretch thin over the raised shoulders. This is acceptable, but the shoulder skin creases are soft and slightly smeared.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. The model suffers from disproportionately long arms, bad neck curvature and pinching at the head seam, severe shoulder collapse during poses, and unfinished, blobby footwear.
- major: neck and spine: Severe anatomical distortion in profile view; the neck protrudes forward with an unnatural hump and sharp pinching at the nape where the head mesh meets the body.
- major: arms and proportions: Arms are excessively long, extending down past mid-thigh almost to the knees in the idle pose.
- major: shoulders and rigging: In the Cheer pose, the shoulder joints and deltoids collapse and deform unnaturally, pinching severely under the armpits.
- major: shoes: Sneakers are lumpy, melted-looking, and heavily faceted, lacking defined collars, soles, tongue, or lace details.
- minor: texturing and materials: Harsh stylistic mismatch between the photo-scanned facial texture and the flat, unshaded body skin, alongside featureless solid-tone clothing that lacks hems, seams, or fabric definition.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall body proportions and clothing are believable for a slim 12-year-old, and the scanned head is well integrated in terms of expression and rig. However, the neck join between the scanned head and the new body is too obvious from all angles, with mismatched color and an abrupt transition that breaks realism. The tank top could use a little more thickness and definition at the edges. Please smooth and blend the neck join, improve the color match, and refine the tank top edges before release.
- major: neck join (front and back): Visible seam and shading mismatch between the scanned head and the new body, especially at the front and back of the neck; the join is not smooth and is visually distracting.
- major: neck profile (both sides): The head-to-neck transition is abrupt, with a noticeable step and color difference, breaking the illusion of a single, continuous skin surface.
- minor: nape hairline: The hairline at the nape is too sharp and does not blend naturally into the neck, making the join look artificial.
- minor: tank top edges (shoulders and arms): Tank top edges are slightly wavy and lack thickness, making them look painted on rather than like real fabric.
