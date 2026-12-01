# Release review: Claude, Gemini and OpenAI

2026-12-01T00:22:43.821Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 5/10 | no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. ) | fix first, 7/10 | incomplete (0 ready so far) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_front.jpg, extra 2_hair_back.jpg, extra 3_glasses.jpg, extra 4_hoodie.jpg, extra 5_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The hats and glasses fit his head well, and the cap and beanie look convincing. The hoodie and shorts still have the same kinds of defects this round claims to fix: a messy collar back, red blotches, ragged cuffs and hems, and an unpainted black band in Cheer. Clean up the clothing textures and edges before release.
- major: Hoodie hood / back of collar: In every back view the area behind the neck is a smeared, lumpy patch of photo texture with orange-brown flecks and dark streaks. It does not read as a closed, clean collar.
- major: Hoodie, red recolour: The red hoodie shows darker baked-in blotches on the chest, at the hood and down the right back. The brief says it should have none.
- major: Hoodie sleeve cuffs and hem: In the red front and side views the sleeve ends and lower edges are ragged and torn-looking rather than finished hems.
- major: Hoodie hem band / lining in Cheer: Seen from below in Cheer, the band and inside at the bottom of the red hoodie are black instead of taking the hoodie colour, so the lining does not follow the paint.
- major: Shorts hem: The shorts hem is still jagged with frayed strips and uneven edges, especially at the left leg in the legs view and from below in Cheer. It is not cleaned as claimed.
- minor: Bald and buzz-cut scalp: The bald head is a flat, untextured brown dome with darker patches at the brows and temples. The buzz cut has blotchy dark patches along the front hairline that look painted rather than like short hair.
- minor: Own hair silhouette: His own hair has a lumpy, blocky outline, with a flat angular cut at the back of the crown in the side views.
- minor: Neck: In the close front views the neck is a smooth, featureless column with a hard straight edge on one side, which looks unfinished next to the photo face.
- minor: Socks and shoes: The socks are chunky, lumpy black tubes. The shoes are plain grey with no laces or sole detail, so they read more like clogs than sneakers.
- minor: Beanie: A thick black rim line runs under the beanie's cuff where it meets the forehead and reads like a gap or edge artifact.

**Gemini**: no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. )

**OpenAI** (gpt-4.1): fix first, 7/10. The avatar is highly realistic and the hair, hats, and glasses fit well and look natural. However, the back of the hoodie still shows rough, torn, or jagged patches at the neck and collar, which is a major realism issue. The shorts hem and shoes could use some smoothing and refinement. Please address the hoodie neck/collar area before release; the other issues are minor but worth improving.
- major: hoodie (neck area, especially back): Visible rough, torn, or jagged patches remain at the back of the neck and inside the collar, especially when viewed from behind; these look unfinished and break realism.
- minor: shorts hem: The hem of the shorts appears uneven and slightly jagged in some angles, which draws attention and looks less polished.
- minor: shoes: Shoe surfaces are somewhat lumpy and lack definition, appearing less realistic than the rest of the model.
