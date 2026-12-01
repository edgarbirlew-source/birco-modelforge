# Release review: Claude, Gemini and OpenAI

2026-12-01T06:09:51.031Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. Cohen's base body proportions are good: head size, short neck tucked into the hood, narrow shoulders and slim arms and legs all suit a 12-year-old, and the shoulders hold up in Cheer. The feet are the problem: the default chunky grey shoes and thick black cuffs don't match his black crew socks and sneakers and look oversized and lumpy. Fix the footwear and tidy the ragged shorts hem and hoodie-hem band before release.
- major: Shoes: The default footwear is large, rounded light-grey shoes with a soft, faceted, lumpy shape (clearest in the shoes-and-socks close-up). His photos show black sneakers, so they read as moon boots and are oversized for a slim 1.55 m kid.
- major: Socks: The socks are thick, bulky black tubes that flare out like boot cuffs or leg warmers, not thin crew socks. The flat band where they meet the shin looks pasted on.
- minor: Shorts hem: Seen from below in Cheer and in the legs view, the bottom edge of the shorts is ragged and torn-looking, with jagged, uneven scan edges instead of a clean hem.
- minor: Hoodie hem / waist: A hard black band shows between the hoodie hem and the shorts (front views and Cheer from below). It reads as a dark gap or under-layer rather than a natural fold.
- minor: Hair, back of head: In the side neck/shoulder view, the hair silhouette at the back and nape is spiky and frayed, like leftover scan fringe.
- minor: Knees: The knees look slightly knobby and inward-bent in the front and legs views, with a faint faceted look on the lower leg.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has solid proportions for a base avatar, but major skinning and geometry issues—including a gaping hole at the waist during animations and pinching at the knees—must be resolved before release.
- major: Waist / Lower torso: When arms are raised in the Cheer pose, the hoodie lifts and exposes a large open gap and hollow interior between the hem and the shorts waistband.
- major: Knees: Noticeable seam cuts, pinching, and disconnect lines across the knee joints create an unnatural segmented appearance in resting and posed states.
- minor: Hoodie collar: The collar rim around the neck has jagged, faceted polygon edges and rough cutouts rather than a clean, rolled hem.
- minor: Socks and shoes: The crew socks are modeled as overly thick, bulky cylindrical cuffs resembling ankle weights, while the sneakers lack defined laces, soles, and contours.
- minor: Hair: Hair retains a lumpy, unrefined photogrammetry scan appearance with baked lighting, looking stiff and helmet-like around the back and sides.

**OpenAI** (gpt-4.1): ready, 9/10. The base body model looks well-proportioned for a slim 12-year-old, with a natural head, neck, shoulders, torso, arms, and legs. The neck is smooth and properly joined, the limbs are not blocky, and there are no visible holes, floating parts, or major mesh issues. Clothing fits as intended, and the Cheer pose shows the inside of the hoodie correctly. This is ready for release as a layered avatar base.

