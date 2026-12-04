# Release review: Claude, Gemini and OpenAI

2026-12-04T03:23:57.751Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v3 · his face on a clean kid body (candidate) | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen v3 · his face on a clean kid body (candidate) (`cohen_talk_v3`)

Pictures: extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_moves_hands_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The body, proportions and animations hold up well, and v3 has removed the torn neck flap. However, the scanned face still shows as a lighter patch with jagged edges along the jaw, under the chin and behind the ears. Fix the skin-tone match and the join edges, the torn tank-top neckline in motion, and the clog-like, clipped shoes before release.
- major: head/neck join – sides and behind ears: The scanned face surface is clearly lighter and pinker than the base neck skin. In the right profile and behind the right ear it shows as a distinct patch with a hard, jagged boundary running from the ear down the jaw. The tuck under the base skin does not hide it.
- major: head/neck join – under the chin: The under-chin view shows a ragged edge line across the throat with small stray flecks at the jaw corners. A visible seam line also crosses under the chin in the neck-front view.
- minor: hair at nape and sides: The hair is a painted helmet shell with no volume. It ends in a hard, wavy cut-out edge over the neck at the nape and behind the ears, which reads as a cap rather than hair.
- major: tank top neckline / armholes: In Talk and in the Cheer shoulder close-up, the neckline edge is torn and jagged, with white fragments and skin poking through near the collarbone.
- minor: wrist: In the hand close-up, a small jagged skin flap or spike sticks out at the wrist joint.
- minor: fingernails (Cheer shoulder): The nails show as pale, flat, squared patches that look pasted on.
- major: shoes: The shoes read as bulky platform clogs, not low sneakers. In the back view one shoe looks sliced vertically or clipped, with a hard cut face, and the collar sits as a separate dark block on the ankle.
- minor: face colour vs body: Overall, the face and ears are noticeably paler and warmer than the neck, arms and legs, so the head looks like a different person's skin.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Cohen v3 fails to cleanly integrate the scanned head onto the CC0 base mesh. The neck join presents obvious hard seam lines and jarring skin-tone mismatches from every angle. Rig weighting causes severe collapsing at the shoulders and wrists, and the shoes are unfinished, blocky placeholders.
- major: Neck and jawline seam: Severe texture, lighting, and resolution mismatch between the detailed face scan and the flatly shaded base body. A sharp, jagged boundary is clearly visible under the chin, along the jawline, behind the ears, and across the nape.
- major: Shoes: The footwear lacks believable sneaker anatomy, appearing as blocky, faceted wedge shapes with distorted geometry and clipping/gaps around the heel seams.
- major: Shoulders and tank top straps: Extreme mesh pinching, collapsed volume, and ragged edges around the shoulder joints and tank top armholes during the Cheer pose.
- minor: Wrists and hands: Pinching and irregular polygon transitions along the lower forearm and wrist join, accompanied by stiff, planar fingers.
- minor: Ears: Photogrammetry bake errors, dark shadow smudges inside the ear concha, and rough, torn-looking borders behind both ears.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall body proportions and clothing fit are good, and the model reads as a slim preteen boy. However, the neck join is too visible and breaks realism, especially from the sides and back. Some texture and mesh refinement is needed at the neck, hands, and shoes before this can be released as a believable avatar.
- major: neck join (front and sides): The transition between the scanned head and the base neck is visibly mismatched in tone and texture, with a clear seam and some unnatural blending, especially under the chin and behind the ears.
- major: neck join (back): The nape area shows a harsh, wavy edge where the head mesh tucks under the base, making the join obvious and unnatural.
- minor: face texture (side views): Texture stretching and some blurring are visible around the jawline and under the chin, reducing realism.
- minor: hands and wrists: The hands and wrists look slightly blocky and lack detail, with some visible faceting and unnatural finger shapes in close-up.
- minor: shoes: Shoes appear overly simplified and blocky, lacking detail and realism compared to the rest of the model.
