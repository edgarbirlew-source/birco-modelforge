# Release review: Claude, Gemini and OpenAI

2026-12-04T06:05:41.785Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Cohen v3 · his face on a clean kid body (candidate) | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | **needs correction** |

### Cohen v3 · his face on a clean kid body (candidate) (`cohen_talk_v3`)

File sha256: none

Gate: **needs correction** (no file hash: the review is not tied to a candidate file; no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: Photos of the real Cohen (front, profile and back of the head) to check likeness and hairline shape; A render of the Talk/jaw-open move from the side and from under the chin to check the jaw-neck crease while moving; Gemini: missing reference: Original photogrammetry scan source photos of Cohen's face and ears for reference)

Source photos sent: none

Renders sent: RENDER 1: extra 1_body_front_34_side_back.jpg, RENDER 2: extra 2_neck_shoulders.jpg, RENDER 3: extra 3_moves_hands_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The body, clothes, shoes, wrists and moves look clean and the proportions read as a slim 12-year-old. The head join is still not finished: the nape hair line is wavy and uneven, and pale, hard-edged scan patches and slivers remain behind the ears, especially on the right. Clean up the ear-area skin and smooth the nape line before showing it.
- major: [2 – nape close / neck back] Hair bottom edge at the nape: The hair does not end in one even trimmed line. The edge is lumpy and wavy, with dips and a small notch, and it hangs lower in the middle, so the back still reads like a helmet narrowing towards a point rather than following a round skull into the nape. (evidence: none)
- major: [2 – profile right / behind the right ear] Skin behind and below the right ear: Pale, flat-painted scan patches with hard outlines are still visible around and behind the ear and down onto the upper neck. They are lighter and pinker than the body skin, and a ragged jagged cut runs where the hair meets the neck. (evidence: none)
- minor: [2 – profile left / behind the left ear] Hair edge and skin below the left ear: There are small pale and dark scan slivers on the skin under the hair line beside the ear. The hair edge steps down unevenly instead of rising smoothly to the ear lobe. (evidence: none)
- minor: [2 – under the chin; 3 – Talk, jaw open] Side of head / ear rim: Bright white specks and fringe pixels show along the hair and ear silhouette, which looks like scan shell edges or backfaces poking out. There is also a stray dark speck on the cheek in the Talk view. (evidence: none)
- minor: [2 – neck front / under the chin] Face vs neck skin tone: The face is a warmer, pinker photo texture, while the neck and body are a flatter mauve-brown. The colour change near the jaw and ears is still noticeable up close. (evidence: none)
- minor: [3 – shoulder in Cheer] Hand near the face in Cheer: The raised hand comes very close to or into the chin and neck in this close-up, which suggests it intersects the face during the move. (evidence: none)
- minor: [3 – shoes, back] Sneaker heels: Thin grey vertical artefacts appear at the back of each heel and sole, which looks like stray geometry or a texture seam. (evidence: none)
- missing reference: Photos of the real Cohen (front, profile and back of the head) to check likeness and hairline shape; A render of the Talk/jaw-open move from the side and from under the chin to check the jaw-neck crease while moving

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the body proportions, outfit, and basic rigging function reasonably well across poses, the model cannot be approved due to critical head-scan issues: the left ear has no proper protruding 3D geometry and looks flattened onto the skull, accompanied by an unsightly sliver of disconnected mesh floating off the left jawline.
- major: [Render 2 ('under the chin', 'behind the left ear') and Render 3 ('Talk, jaw open] Left ear and hair mesh: Floating detached mesh artifact (evidence: A thin sliver of geometry hangs floating and detached in mid-air off the left side of the head behind the jawline.)
- major: [Render 2 ('profile left', 'behind the left ear', 'profile right')] Ears (especially left ear): Collapsed/flattened 3D ear geometry (evidence: In the left profile and behind the left ear views, there is virtually no protruding 3D auricle; the ear appears melted or projected flatly onto the head mesh. The right ear is also significantly flatt)
- minor: [Render 1 ('side') and Render 2 ('profile right', 'profile left')] Neck: Tubular, overly thick neck profile (evidence: The neck geometry forms an unnatural, stiff cylindrical column from the base of the skull straight down into the chest without normal anatomical curvature or trapezius taper.)
- missing reference: Original photogrammetry scan source photos of Cohen's face and ears for reference

**OpenAI** (gpt-4.1): ready, 9/10. This avatar is a strong, believable representation of a slim preteen boy, with natural proportions and clean clothing fits. The head-to-neck join is much improved, with no major holes, tears, or mismatches, though a faint seam and some minor blending artifacts remain in close-ups. The hairline and nape are smooth and natural. All moves and clothing layers look correct, and the model is ready for release.
- minor: [RENDER 2: extra 2_neck_shoulders.jpg] neck/head join (profile left and right, under chin, behind ears): There is a faint but visible seam where the scanned head surface meets the base neck, especially in close-ups, with some minor texture blending artifacts under the jaw and behind the ears. (evidence: none)
- minor: [RENDER 2: extra 2_neck_shoulders.jpg] neck back/nape close: A slight difference in shading/texture between the hair and the nape is visible, but the hairline is smooth and the join is clean. (evidence: none)
