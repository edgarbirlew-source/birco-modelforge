# Release review: Claude, Gemini and OpenAI

2026-11-30T23:59:45.881Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 4/10 | no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. ) | fix first, 7/10 | incomplete (0 ready so far) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_front.jpg, extra 2_hair_back.jpg, extra 3_glasses.jpg, extra 4_hoodie.jpg, extra 5_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The face, hands, own hair and glasses fit look good, but several scan artefacts remain. The bald scalp is discoloured and patchy, the nape still shows photo hair, the hoodie collar and hem are torn with blotches, the cap bill sits crooked, and the shorts hems are ragged. The shoes look like unfinished grey blocks; fix these before release.
- major: Bald base head / scalp: The scalp is a flat, darker brown that does not match the face skin. Blotchy darker patches remain along the hairline and temples in the front bald and buzz-cut views, so the 'clean scalp' reads as a painted-over hair removal.
- major: Nape of neck (all back views): Photo hair texture and ragged patches remain at the nape below every hair option, including bald, beanie and cap, where the scalp should be clean.
- major: Hoodie collar / hood back: In every back view the hood area behind the neck shows torn, jagged geometry with orange-brown photo blotches, so the 'back of the collar closed' fix is not visible.
- major: Hoodie painted red: Darker blotches remain on the chest, the upper-right shoulder and the back. The lower hem and side edges look ragged and torn in the front, back and side views, which conflicts with 'no holes, slits or blotches'.
- major: Six-panel cap: From the front the bill is twisted off to the wearer's right side and the crown sits lopsided, so it does not read as a cap worn straight.
- minor: Knit beanie: A thick black band shows along the bottom edge of the cuff at the forehead, like a gap or exposed inner face. The front texture is a flat check pattern rather than the knit seen on the back.
- minor: Glasses / sunglasses arms: In the side views the arms run into the hair and stop short of the ear rather than resting on it. The back of the own-hair silhouette is jagged and ragged.
- major: Shorts: The hem is ragged and frayed with uneven torn edges, most visible in Cheer from below and in the legs view. White speckle noise shows on the shorts in the main render.
- major: Shoes and socks: The sneakers are blocky, untextured grey shapes with faceted soles and no laces or detail, and the sock cuffs are lumpy. They look unfinished next to the realistic scan.
- minor: Grey hoodie front: A dark smudge shows under the chin and there is uneven mottling across the chest.

**Gemini**: no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. )

**OpenAI** (gpt-4.1): fix first, 7/10. The model is very close to release quality, with realistic hair, hats, and glasses that fit well and look natural. However, the hoodie still shows rough, torn, or jagged patches at the back of the neck/collar, which is a major realism issue. Minor roughness on the shorts hem and shoes could also be improved. Fix the neck/collar area and consider smoothing the shorts and adding shoe detail before release.
- major: hoodie (neck/collar, back view): Visible rough, torn, or jagged patches at the back of the neck/collar area, especially where the hoodie meets the neck. This looks unfinished and breaks realism.
- minor: hoodie (red, side and back views): Some visible roughness and irregular folds along the side and back, with minor jaggedness at the hem and sleeve ends. Less severe but noticeable at close inspection.
- minor: shorts (hem): The hem of the shorts appears slightly jagged and uneven, especially in the side and below views.
- minor: shoes: Shoes look overly smooth and lack detail, appearing a bit too simple compared to the rest of the model.
