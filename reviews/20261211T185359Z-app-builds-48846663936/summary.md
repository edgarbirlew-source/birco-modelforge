# Release review: Claude, Gemini and OpenAI

2026-12-11T18:54:39.942Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Giant Ground Sloth | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Giant Ground Sloth (`job-20261211T182533Z-9c57ae`)

File sha256: 1d28c628afd6287595c2f0eb40d261188a801b542a1fa4b830ce4428b84fb78c

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The body mass, posture and long curved hand claws work well for a giant ground sloth. However, the face is clearly painted as a modern three-toed tree sloth, which the brief specifically rules out. Repaint and reshape the head to a blunt, uniformly furred ground-sloth face. Also clean the speckled claw and flank texture artifacts, and consider adding real shaggy fur breakup to the silhouette.
- major: [2. RENDER 2: front (also 1. three quarter, 3. side left)] face / head markings: The face has the bright white mask, dark eye-stripe band and small button nose of a modern three-toed tree sloth. The brief explicitly says 'a prehistoric animal, not a modern tree sloth', so the head identity is wrong. (evidence: none)
- minor: [2. RENDER 2: front and 4. RENDER 4: rear] coat / silhouette: The fur is only painted on. The silhouette is smooth and plush-toy-like, with no shaggy clumps or hair breakup along the edges, so it does not meet the 'shaggy fur' brief. The back is almost featureless. (evidence: none)
- minor: [1. RENDER 1: three quarter and 3. RENDER 3: side left] hand claws (both hands): The claw texture is blotchy. Brown fur colour and white specks bleed onto the claws, and dark pixel speckles run along them, so the projection looks noisy. (evidence: none)
- minor: [1. RENDER 1: three quarter] left flank beside belly, under the arm: Stray white/grey texture specks on the fur where the arm meets the body. A small white speck also appears on the hip in render 3. (evidence: none)
- minor: [4. RENDER 4: rear] centre of back: A visible darker vertical line runs down the spine, which looks like a texture seam. (evidence: none)
- minor: [2. RENDER 2: front and 3. RENDER 3: side left] feet: The feet are small stubs with tiny toe claws, and one hooked claw sticks out awkwardly in the side view. They look weak for a heavy ground sloth standing on the ground. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset uses modern tree sloth features rather than ground sloth morphology, missing the tail and realistic anatomical definition.
- major: [front] head: Depicts a modern tree sloth face instead of a prehistoric ground sloth snout and cranial anatomy. (evidence: Flat facial disk with modern three-toed sloth eye markings.)
- major: [rear] tail: Missing tail. (evidence: Posterior lacks the robust tail required for ground sloth tripod posture.)
- minor: [side left] hind legs: Oversimplified anatomy and undefined limb structure. (evidence: Stubby, tubular legs lacking proper joint articulation and musculature.)

**OpenAI** (gpt-4.1): fix first, 5/10. The model has a generally correct silhouette and features long claws, but it is highly stylized and lacks the anatomical accuracy, facial structure, and fur detail needed for a photorealistic prehistoric giant ground sloth. Please revise the head, body proportions, and fur texture for realism.
- major: [RENDER 1: three quarter] head and face: The head is overly rounded and blends into the shoulders with no visible neck, and the face is simplified and cartoonish, lacking the blunt snout and anatomical detail expected for a prehistoric giant ground sloth. (evidence: none)
- major: [RENDER 2: front] body proportions: The body is extremely rounded and stylized, lacking the anatomical definition and posture of a real giant ground sloth. The arms are too cylindrical and the torso is too uniform. (evidence: none)
- major: [RENDER 3: side left] fur texture and detail: The fur is painted on with a uniform, blurry texture and lacks the shaggy, layered appearance of real sloth fur. There is no visible variation or clumping typical of a photorealistic coat. (evidence: none)
- major: [RENDER 3: side left] feet: The feet are overly simplified and lack the structure and claws expected for a giant ground sloth, appearing almost cartoonish. (evidence: none)
