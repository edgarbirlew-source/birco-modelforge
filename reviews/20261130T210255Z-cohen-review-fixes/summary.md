# Release review: Claude, Gemini and OpenAI

2026-11-30T21:03:22.420Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 6/10 | fix first, 3/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_picker.jpg, extra 2_glasses.jpg, extra 3_hoodie_painted.jpg, extra 4_cheer_painted.jpg, extra 5_legs_shorts.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The layer system works and the legs, shorts, buzz cut and cap broadly fit: the leg skin is even with no seam above the knee. Before release, remove the spike on the back of his own hair, clean up the blotchy collar and shoulder texture on the default grey hoodie, and fix the Cheer arm, which pushes into his head and turns the hand white. The rest are smaller polish items: glasses rims sitting into the face, a patch showing through at the back of the cap, faint hoodie slits, and faceted shoes.
- major: Own hair layer, back of head: A sharp horn-like spike sticks out from the top-back of the hair in every side view (own hair side, glasses side, sunglasses side). It reads as a mesh error, not a cowlick.
- major: Default grey hoodie, collar and shoulders: In the unpainted close-ups the collar and shoulders carry beige and skin-coloured photo blotches and ragged, torn-looking patches around the neck opening. This is the default look, so it is muddy and unfinished.
- minor: Hoodie painted red, back and side: In the back view a faint lighter vertical slit shows along the side seam under the right arm, and a dark mark sits near the front hem in the side view. The brief says there should be no see-through slits.
- major: Cheer move, raised arm and hand: In the Cheer side view the raised hand passes into or right against the side of the head. In the front view one raised hand renders as a washed-out white blob that does not match the skin.
- minor: Cheer move, waist: With the arms up, a dark band of body or lining shows between the hoodie hem and the shorts.
- minor: Glasses and sunglasses, side views: From the side the front rims are almost invisible and seem to sit at or inside the brow and nose line. The arms read as if they start from the face edge rather than from a frame sitting in front of the eyes.
- minor: Six-panel cap: A pale, skin- or hair-coloured patch shows at the rear side of the cap behind the ear, as if the scalp or hair is poking through.
- minor: Knit beanie: The fold-up cuff the brief promises is hard to see; the beanie reads as a plain skull cap with a dark rim.
- minor: Sneakers: The shoes are boxy and visibly faceted, with banding on the sides and dark flecks on the left toe. They look low-detail next to the photo-real body.
- minor: Bald base, forehead and temples: The scalp is clean, but the forehead and temples show blotchy, darker scan patches where the hair texture used to be.

**Gemini** (gemini-3.8-flash): fix first, 3/10. This asset is far from ready. The glasses float without reaching the ears, the bald head and buzz cut options have harsh visible seams, the hoodie tears and pinches heavily when animated, and the footwear remains unfinished.
- major: Glasses & sunglasses: The temple arms do not connect to or hook over the ears; they float mid-air and terminate abruptly in front of the ears.
- major: Scalp (bald base and buzz cut): The cranium uses a flat, untextured single-tone skin fill with an obvious hard seam line where it meets the textured face scan.
- major: Hoodie (armpits and torso): Severe mesh pinching, deformation, and dark tearing artifacts appear under the armpits and torso flanks during the Cheer pose.
- major: Hoodie (collar and neck): Torn, jagged geometry and gaps remain visible around the base of the neck and hood opening, with grey unpainted internal mesh showing through.
- minor: Hats (knit beanie and cap): Headwear does not conform to the skull naturally; the beanie clips into the head and leaves harsh black border artifacts above the ears.
- minor: Knees and legs: The knee geometry is faceted and pinched with unnatural horizontal creases, and the shorts have harsh pinching along the crotch inseam.
- minor: Shoes and socks: Socks have ragged, noisy scanned edges and the shoes are faceted, blobby, and lack texture detail.

**OpenAI** (gpt-4.1): ready, 9/10. This model is well-finished and matches the intended design for Cohen, with realistic hair, hats, and glasses that fit the head and face properly. The hoodie and shorts show no visible holes, gaps, or seams, and the skin tone is even throughout. All accessories and clothing recolours display correctly, and the model animates cleanly in the shown poses. Ready for release.

