# Release review: Claude, Gemini and OpenAI

2026-11-30T21:49:20.051Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 5/10 | fix first, 3/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_front.jpg, extra 2_hair_back.jpg, extra 3_glasses.jpg, extra 4_hoodie.jpg, extra 5_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The hair picker, hats and glasses work and fit his head well; the glasses arms reach the ears and the cap and beanie sit correctly. However, the neck is still visibly torn at the back and under the chin, and the hoodie's blotchy baked shading ruins the painted colours. Fix the neck join and clean the hoodie texture before release.
- major: Back of neck / nape: In every back view (bald, buzz cut, beanie, cap), a jagged, darker brown irregular patch shows where the head meets the neck above the hood. The neck is not smooth, and the head layer's edge is plainly visible.
- major: Front neck under chin, at the collar: In the glasses, sunglasses and front hair views, grey streaky patches run down the throat into the collar, so the neck still looks torn rather than smoothly tucked inside the hood.
- major: Hoodie surface (grey and red): The fabric is heavily mottled with baked-in photo shading. When painted red it shows dark blotches and smears across the chest, sleeves and back, not a clean recolour.
- minor: Hoodie back, collar area (red): A pale grey patch shows at the top of the hood and collar on the red back view. The lining or underlying neck is not taking the paint colour.
- minor: Cheer pose, waist and shorts: From below, the hoodie hem lifts to show a pale band. The black shorts flare out like a skirt with jagged dark shapes in them, so the deformation looks rough.
- minor: Beanie and cap: The description says short hair shows below the hats, but from the front both hats sit on a visibly bald scalp with no hair at the temples or sideburns, which looks unnatural.
- minor: Buzz cut: It reads as a flat brown paint layer with a hard, blotchy hairline rather than short hair. This is weak next to the realistic face.
- minor: Shoes: The sneakers are smooth, bulbous grey shapes with no detail. They look like placeholder boots against the photo-real body.
- minor: Own hair: The hair is a thick helmet-like shell with a sharp lower edge over the ears and nape, so it looks stuck on from side angles.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Not ready. The model suffers from severe mesh tearing at the neck and crotch during deformation, disjointed knee geometry, poor eyewear fitting, and uncleaned scan artifacts along the neck and head.
- major: Neck and collar: Severe mesh clipping, jagged edges, and torn polygons where the base of the neck penetrates the hoodie collar. The back of the neck is also anatomically misshapen, lumpy, and covered in blotchy, uncleaned scan artifacts.
- major: Pelvis and shorts in Cheer pose: When posing in Cheer (seen from below), the shorts mesh tears and clips severely around the crotch and lower abdomen, revealing dark voids and broken geometry.
- major: Knee joints and legs: Visible seams, gaps, and mesh slicing appear around the knee joints under the shorts in the neutral T-pose, with lumpy, unnatural deformation.
- minor: Eyewear frames: The arms/temples of both regular glasses and sunglasses clip directly through the hair and scalp geometry instead of resting cleanly over the ears.
- minor: Bald scalp and buzz cut: The bald base exhibits an unnatural, elongated cranium shape with flat unshaded skin paint, while the buzz cut texture is muddy and blotchy.
- minor: Hoodie recolour and surfaces: The geometry of the hoodie is heavily wrinkled and lumpy from scan noise; applying a flat red color completely blows out material shading and accentuates surface defects.

**OpenAI** (gpt-4.1): ready, 9/10. This layered Cohen model is well executed: the hair, hats, and glasses all fit the head naturally, and the clothing sits correctly on the body with no visible holes, gaps, or blotches. The hoodie, shorts, and shoes look smooth and realistic, and the skin tones are consistent across the face, hands, and legs. The model appears robust in all shown poses and colour variations. Ready for release.

