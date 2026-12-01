# Release review: Claude, Gemini and OpenAI

2026-12-01T23:18:00.009Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The new body has good proportions for a slim 12-year-old, the clothes fit well, and the Cheer move deforms cleanly. However, the neck join still shows a jagged torn skin patch under the left ear, and the nape has a hard-cut hairline with a pale smear. Fix the head-to-neck blend and match the face and body skin tones before release.
- major: Neck join, left side under the ear/jaw (profile left): A ragged, torn-looking patch of scan skin with jagged edges hangs below the ear and jaw line. It is a different tone and texture from the smooth new neck, which is exactly the torn flap / mismatched patch the rebuild was meant to remove.
- minor: Neck join, right side behind the ear (profile right): The scanned skin around the ear is pinker and blotchier than the flat body skin, so the seam between head and neck reads as a visible patch.
- major: Nape / hairline (neck back, nape): The hair stops on a hard, straight cut edge with a pale smeared band beneath it where the scan meets the new neck, instead of a natural hairline blending into skin.
- minor: Skin tone, face vs body: The face is lighter and more saturated than the slightly grey-mauve, muddy body skin, so the head looks pasted onto the body in the full shots.
- minor: Neck shape (side view): The neck looks long and thin, and the head sits slightly forward of it, which makes the head look perched rather than fitted.
- minor: Tank top hem, left hip (main front shot): A small white sliver of the hem sticks out past the body outline at the left hip.
- minor: Tank top back: A faint vertical seam/crease runs down the centre back of the top.
- minor: Sneakers (shoes close-up): The shoes are blocky, low-detail slabs with a flat sole, noticeably cruder than the realistic head and body.
- minor: Skin shading on body: The arms, torso and legs are a flat, untextured tone with little shading variation, so they read as plastic next to the photo-scanned face.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. The transition between the scanned head and the new body is poorly integrated, suffering from severe neck pinching, visible seam lines, and an unblended, jarring skin tone mismatch.
- major: Neck and head seam: Severe anatomical pinch and unnatural taper at the nape, an exaggerated forward curve in profile, and a visible jagged seam line under the jaw where the head meets the neck mesh.
- major: Skin tone / texturing: Stark color and shading mismatch: the head uses pale photographic skin tones while the entire body is shaded in a flat, much darker reddish-brown tone without matching color correction or texture detail.
- minor: Shoes: The footwear is blobby, misshapen, and lacks proper sneaker modeling, appearing like melted geometric lumps around the ankles.
- minor: Face / eyes texture: Photogrammetry texture mapping around the mouth and eyes appears blurry with baked-in half-closed lids and low resolution compared to the clean geometry below.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall proportions and body shape are good for a slim 12-year-old, and the clothing fits the style. However, the neck join is a major issue: the seam is obvious, the color/texture does not match, and the edge is broken and jagged, especially at the nape and under the ears. This must be fixed for a believable avatar. Minor tweaks to the tank top fit and shoe detail would help, but the neck join is the main blocker for release.
- major: neck join (front, back, sides, nape): There is a clear seam and mismatch between the scanned head and the new body, with visible color/texture difference and a jagged, broken edge at the join, especially at the nape and under the ears.
- major: neck (side views): The neck shape is lumpy and does not flow smoothly into the head, with a visible step and unnatural contour.
- minor: tank top (shoulder seams): The tank top edges are slightly wavy and not perfectly fitted to the shoulder contour, though not severe.
- minor: shoes: Shoe shapes are a bit blocky and lack detail, but this is minor for the intended use.
