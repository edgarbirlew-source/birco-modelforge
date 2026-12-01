# Release review: Claude, Gemini and OpenAI

2026-12-01T08:20:04.082Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 5/10 | fix first, 3/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. Cohen's head, neck and shoulders now look right: the neck sits inside the hood with no stretching or tearing, and his overall slim build reads well. The lower body still needs work. The shorts are too short, boxy and ragged at the hem, and the socks look like tall boots instead of low crew socks. Fix the shorts length, hem and socks, ideally with the sneaker soles and knee creases too, before release.
- major: Shorts length and shape: The shorts end at mid-thigh, not at the knee as in his photos. From the side and in Cheer they bulge out like a stiff box or flared skirt rather than hanging loose around the legs.
- major: Shorts hem: The hem is ragged and torn-looking, especially on the side and from below in Cheer. Uneven dark flaps hang off the bottom edge.
- minor: Waistband: A thick dark band shows below the hoodie hem as a separate stacked layer above the shorts. It reads as a second garment rather than a closed elastic waistband sitting under the hoodie.
- major: Socks: The socks rise well above the ankle and look like tall ankle boots. They should be low crew socks with a thin rolled cuff, and no cuff detail is visible.
- minor: Sneakers: The shoes have an oversized, flared platform sole and read dark grey rather than low black sneakers. They look chunky and toy-like next to the slim realistic legs.
- minor: Knees (front and side): Each knee has a hard ridge and crease line. From the side, the back of the knee and calf show an angular kink, so the legs look slightly tube-like and faceted instead of smoothly shaped.
- minor: Hoodie surface: The hoodie texture is blotchy and noisy, almost fur-like, with patchy light and dark areas on the front and back. This is especially visible in the close neck and shoulder shots.
- minor: Hands: The hands are small, with stiff, splayed fingers hanging at his sides, which looks unnatural for an idle pose.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model still exhibits major scan-cleanup defects: an unnaturally stretched neck column in profile, severely faceted knee topology, and hollow interior gaps that break apart during movement.
- major: Neck: In profile view, the neck is unnaturally elongated, thin, and angled forward like a rigid column rather than seating naturally into the torso and hoodie collar.
- major: Knees and Legs: Leg geometry is visibly faceted, lumpy, and blocky, lacking natural anatomical contouring around the knee joints as seen in the side close-ups.
- major: Waist / Shorts / Interior: During the cheer animation, lifting the arms exposes hollow, gaping interior geometry and harsh black clipping between the hoodie hem and waistband.
- minor: Hair: The hair is a dense, lumpy scan artifact with jagged, uneven edges around the scalp and ears rather than clean game-ready geo.
- minor: Clothing Mesh and Textures: The hoodie and shorts have muddy baked-in lighting, uneven scan lumps, and lack clean topology and material definition.

**OpenAI** (gpt-4.1): ready, 9/10. The model looks clean and well-proportioned for a slim 12-year-old boy, with no visible holes, floating parts, or major anatomical errors. The neck, shoulders, and limbs are smooth and natural, and the clothing sits correctly on the body. All recent fixes (neck, hands, eye corners, leg skin, shoulder weights) appear to be implemented. This is ready for release.

