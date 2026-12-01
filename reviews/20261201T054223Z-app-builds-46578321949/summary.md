# Release review: Claude, Gemini and OpenAI

2026-12-01T05:43:09.936Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Cohen (`job-20261201T044741Z-d7ea73`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. Cohen's overall shape, slim kid proportions and outfit match the brief. However, the asset has heavy texture speckle noise across the whole body, black holes in the hoodie, a malformed lump on the back of the head, and blobby hands. Clean up the texture and fix the head protrusion and hands before adding this to the library, and supply a real rear render.
- major: Whole body texture (most visible in both side views): Dense salt-and-pepper speckles of black and white texel noise cover the hair, face, hoodie, shorts, legs and shoes. They read as baked-in scan noise rather than fabric or skin detail.
- major: Hoodie front, wearer's right side near the pocket (front view) and chest/drawstr: Black untextured slits and patches cut through the grey fabric, likely holes or missing texture coverage.
- major: Back of head / crown: A brown, lumpy, horn-like protrusion sticks out of the back of the hair, visible in all views. It reads as a malformed scan blob rather than a hair tuft or accessory.
- major: Hands: Both hands are lumpy, mitten-like clumps with smeared, undefined fingers. Pale and dark blotches on the knuckles and fingertips make them look damaged.
- minor: Shorts hem (both side views) and hoodie hem (three-quarter and front views): The shorts hem is a ragged, noisy brown-speckled fringe instead of a clean edge. Black speckle bleeds onto the grey hoodie bottom where it meets the shorts.
- minor: Shoes and socks: The shoes are featureless black blobs with no sole or lacing definition. The socks are a muddy greenish smear with white flecks.
- minor: Hoodie left upper arm/shoulder (viewer's left in front view): The sleeve bulges outward in an unnatural lump at the upper arm, widening the silhouette beyond the narrow shoulders the brief asks for.
- minor: Face: Facial features are soft and blurry with a pale band across the eyes. Skin tone is uneven and darkens toward a muddy brown on the legs.
- minor: Render set: The images do not match the stated labels. Picture 2 is a side view, picture 3 is the front, and picture 4 is the other side, so no true rear view was supplied to check the back.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset suffers from uncleaned raw scan artifacts, including noisy textures, surface tearing, and abnormal hair geometry.
- major: hair: Unnatural geometric spike protruding from the back of the head
- major: surface / texture: Extensive point-cloud noise, holes, and speckled artifacts across clothing and skin
- minor: hands and feet: Underdeveloped anatomy with blobby, poorly defined extremities
- minor: shorts: Mesh tearing and ragged texture artifacts along the lower hem

**OpenAI** (gpt-4.1): fix first, 4/10. The model does not convincingly represent a slim 12-year-old boy due to incorrect proportions (neck, shoulders, arms, legs) and an aged, undefined face. There are also significant texture and surface artifacts throughout. Major adjustments to anatomy and cleanup of surfaces are needed before this is ready for the library.
- major: Neck/Shoulders: Neck is too thick and short, and shoulders are too broad for a slim 12-year-old boy, resulting in an unnatural, adult-like upper body silhouette.
- major: Arms/Hands: Arms and hands are too large and thick relative to the intended age and body type; fingers appear blocky and lack detail.
- major: Legs: Legs are too thick and lack the slenderness expected for a slim child; surface is patchy and uneven in places.
- major: Face: Facial features are soft and lack definition, with a slightly distorted and aged appearance; does not convincingly read as a 12-year-old.
- major: Textures/Surfaces: There are numerous black speckles and patchy areas across the model, especially on the hoodie, shorts, and legs, indicating texture or scan artifacts.
- major: Feet/Shoes: Shoes are poorly defined, with indistinct shapes and heavy black artifacts, making them look unfinished.
