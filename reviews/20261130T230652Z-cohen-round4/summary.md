# Release review: Claude, Gemini and OpenAI

2026-11-30T23:07:12.766Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 4/10 | fix first, 3/10 | fix first, 7/10 | fix first (0 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_front.jpg, extra 2_hair_back.jpg, extra 3_glasses.jpg, extra 4_hoodie.jpg, extra 5_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The face, beanie, cap and both pairs of glasses fit well and look convincing. However, the neck still pokes through the back of the hoodie in every back view, and the red hoodie shows skin patches and blotches. The bald and buzz-cut scalps also have a muddy smear across the forehead. Fix the collar and nape, the even recolouring, and the scalp blend before release, then tidy the shorts hem and the footwear.
- major: Nape / back of hoodie collar: In every back view (own hair, bald, buzz, beanie, cap and grey back), brown skin-coloured triangular patches poke through the hoodie at the upper back under the hood. The neck is still breaking through the collar.
- major: Red hoodie, back and front: When painted red, skin and hair-coloured patches show at the hood and collar (red back and red front tops). Darker red blotches also run across the chest, shoulders and side, so the hoodie does not recolour evenly.
- major: Bald base scalp: A darker smeared band runs across the forehead and temples where the old hairline was. The scalp does not blend cleanly into the face skin, so it reads as a texture seam rather than a clean bald head.
- major: Buzz cut: From the front it reads as a muddy, patchy dark smear over the forehead with an uneven, blurry hairline. From the back it looks fine, but the front does not read as a buzz cut.
- minor: Own hair layer: It has a helmet-like photo-texture shell with a hard, jagged edge. In the side views the back of the head bulges out lumpily, with a notched silhouette near the neck.
- minor: Grey hoodie back: There is a darker grey blotch on the right shoulder blade, and the hood top looks smeared with hair or skin colour.
- minor: Shorts hem and waist: The shorts hem is ragged and frayed with jagged torn edges, both in Cheer from below and in the legs view. A flat black band also shows between the hoodie hem and the shorts.
- minor: Socks and shoes: The socks are chunky, low-detail black cuffs. The sneakers are a plain untextured grey with a slightly lumpy sole, which looks unfinished next to the photo-real body.
- minor: Cap: The cap sits slightly high on the head, with a visible gap and edge above the ears on the right side.

**Gemini** (gemini-3.8-flash): fix first, 3/10. This asset is far from ready. While the facial likeness is intact, the model suffers from major structural issues: the back of the neck has ripped, open geometry at the hoodie seam, the shorts have jagged open holes underneath, and the knee joints deform horribly. Retopology, cleanup around clothing hems/collars, and proper accessory rigging are required before release.
- major: Nape and hoodie collar: Severe torn polygonal edges, jagged geometry, and visible gaps/holes at the back of the neck where it meets the hoodie collar across all rear views.
- major: Shorts hem and crotch: The underside and hem of the shorts have broken, jagged geometry and open holes into empty space visible from lower angles.
- major: Knees and leg topology: The knee joints suffer from pinched, faceted, and broken deformation/creasing, making the legs look disconnected or fractured.
- minor: Glasses and sunglasses: The frame temples do not hook properly over the ears; they clip straight into the hair mesh and float away from the side of the head.
- minor: Ears and head textures: Ears exhibit heavy photogrammetry melting and lumpy scanning artifacts; the buzz-cut hair option is a blurry, muddy smudge texture painted directly onto the bald scalp.
- minor: Hoodie recolour: The red hoodie texture is a harsh, oversaturated flat fill that flattens out wrinkles and details.

**OpenAI** (gpt-4.1): fix first, 7/10. The avatar is impressively realistic and the modular hair, hats, and glasses fit the design intent well. However, the neck join and shorts hem have visible jagged or torn patches that break the illusion and must be fixed before release. The hoodie lining and hat fit could use minor polish, but the major issues are the neck and shorts. Address these for a clean, finished look.
- major: hoodie (neck/collar, back): Visible torn or jagged patches at the neck join and nape, especially from the back, where the hoodie meets the skin. These look like unfinished geometry or texture holes.
- major: shorts (hem): The hem of the shorts is visibly jagged and uneven, with torn-looking edges that break the realism and look unfinished.
- minor: hoodie (lining, inside collar): The inside of the hoodie collar and hood shows some rough, faceted geometry and inconsistent colour, especially visible in the Cheer pose and back views.
- minor: hair and hats (fit): The hats and hair fit well overall, but the beanie and cap show a slight floating effect at the edges, not fully hugging the scalp in some angles.
