# Release review: Claude, Gemini and OpenAI

2026-11-30T16:00:22.505Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Athletic Woman | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Athletic Man | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Prairie Schooner Wagon | preparation failed | | | |
| Saloon Bar Counter | preparation failed | | | |

### Athletic Woman (`job-20261130T034707Z-921514`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The figure, outfit, ponytail and bare feet are broadly what was asked for, and the body proportions read as plausible. However, the whole mesh is covered in texture speckle noise, the hands are fused blobs and the hair is a flat black mass with ragged edges, so it is not photorealistic. Clean up the texture, rebuild the hands and hair, tidy the hems and armholes, and lower the arms into a true A-pose before it goes into the library.
- major: Overall texture (skin and fabric): Fine dark and light speckle noise covers the whole model. It is densest on the hands, feet, underarms, neck and chin, and is scattered across the top and leggings.
- major: Hands: The hands are lumpy, mitten-like blobs. The fingers are fused or barely defined, with dark blotches on them, which is clearly visible in the side and three-quarter views.
- major: Hair / ponytail: The hair renders as a flat pure-black mass with no strand detail or shading. Its edges at the nape, neck and shoulder break up into ragged, stray fragments.
- minor: Tank top armholes and shoulder straps: The fabric-to-skin boundary at the armholes is blurry and ragged, with dark specks bleeding onto the skin under the arms.
- minor: Legging hems at ankles: The cuff edges are jagged and torn-looking instead of clean hems, with dark flecks spilling onto the feet.
- minor: Face: The facial detail is soft and smeary. The eyes read as dark smudges and the nose tip has a reddish blotch, so the face falls short of photorealistic.
- minor: Pose: The arms are held roughly horizontal, which is a T-pose, not the requested A-pose with arms angled down.
- minor: Feet: The toes are poorly separated and the soles carry the same speckle artifacts.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset has anatomical distortion and noticeable texture baking artifacts on the face, hands, and extremities.
- major: face: Distorted facial features and texture smearing
- major: hands: Poorly defined, fused finger geometry
- major: skin textures: Dark noise artifacts on underarms, arms, and feet
- minor: feet: Flat, blocky anatomy lacking toe definition

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the correct pose, proportions, and outfit, but suffers from major texture and scan artifacts, especially on the skin and feet. The face and hair lack the photorealistic detail required for high-quality use. Please clean up the skin and feet textures, improve facial detail, and enhance the realism of the hair and clothing materials.
- major: skin (all exposed areas): Numerous black speckles and scan artifacts visible, especially on arms, neck, and feet.
- major: feet: Texture artifacts and color bleeding from leggings onto the feet, breaking realism.
- major: face: Facial features are somewhat blurred and lack photorealistic detail.
- minor: hair: Hair appears as a solid, slightly lumpy mass with no visible strand detail; not photorealistic.
- minor: fabric (top and leggings): Fabric lacks realistic texture and shading; appears flat and artificial.

### Athletic Man (`job-20261130T062143Z-ed2717`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall figure, outfit and hair match the brief well, but the arms are in a T-pose rather than an A-pose. The hands are fused blobs, the surfaces are covered in speckle noise, and there are dents on the legs. Fix the pose, hands, texture noise and leg artifacts before this goes into the library as a photorealistic asset.
- major: Hands (both): Fingers are fused into blobby, mitten-like lumps with no clear separation or knuckles. This is very noticeable in the side views and at the fingertips in the front view.
- major: Whole surface (skin, hair, clothing): Dense black and white speckle noise is scattered over the hair, face, arms, shirt, trousers and feet in the side views. It reads as a broken texture or shading artifact.
- major: Arms / pose: The arms are raised to roughly horizontal, a T-pose, instead of angled down in the requested A-pose.
- major: Trousers, thighs and knees: There are irregular dents and pock-mark lumps on the right thigh and both knees, visible in the three-quarter and front views. These read as scan or sculpt artifacts, not fabric folds.
- minor: Feet: Toes are soft, undefined lumps with little anatomical detail, and there are dark smudges on the soles and toes.
- minor: Shirt sleeve at shoulder (side view): The sleeve hem under the arm shows a ragged, torn-looking edge where skin and fabric meet.
- minor: Shirt and trousers material: The fabric is flat, uniform grey with no weave or fabric response, so it does not read as photorealistic cloth.
- minor: Face: Facial features are soft and slightly blurred, and the head is tilted downward, which weakens the realism.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset displays scan-like noise artifacts across all surfaces, poorly defined hands, and irregular geometry on the legs.
- major: hands: deformed geometry and fused fingers
- major: surface/textures: pervasive speckle noise and scanning artifacts
- minor: legs: surface depressions and irregular mesh dents on thighs
- minor: feet: poorly resolved toe anatomy and noisy texture

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the correct pose, proportions, and general attire, but the heavy speckling/noise and lumpy artifacts on the surfaces are major issues for a photorealistic asset. The skin and fabric materials need refinement, and the feet and face require more realistic detail. Address these problems to meet the intended quality.
- major: skin and fabric surfaces: Heavy speckling/noise visible across all skin and fabric areas, especially on side views, breaking photorealism.
- major: legs and trousers: Visible dents and lumpy artifacts on the trousers, particularly on the thighs and knees, detracting from a smooth, fitted athletic look.
- major: feet: Feet appear slightly deformed and lack realistic detail, with visible speckling and unnatural surface transitions.
- minor: face: Facial features are somewhat indistinct and lack the detail expected for photorealism.
- minor: fabric material: Fabric lacks realistic texture and appears overly smooth and plastic-like in some areas.
