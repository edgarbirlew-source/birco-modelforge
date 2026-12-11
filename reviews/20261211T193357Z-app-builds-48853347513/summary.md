# Release review: Claude, Gemini and OpenAI

2026-12-11T19:34:30.732Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Grey Hippogriff | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Grey Hippogriff (`job-20261211T190104Z-60f2f2`)

File sha256: f4dee81762a3a62dc9780c4f99ac452923706cef2ce6054b6e4dbf79c23847f9

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The horse body is solid and stands cleanly, but the model does not match the brief: the wings are spread instead of folded, and the head is a horse head with a beak rather than an eagle head. Texture artifacts on the far hind leg and the tail tip, and the missing dapple pattern, also need fixing before this is ready.
- major: [2. RENDER 2: front; 4. RENDER 4: rear; 1. RENDER 1: three quarter] Wings: The wings are raised and spread wide, not folded against the body as the brief requires. (evidence: none)
- major: [3. RENDER 3: side left; 1. RENDER 1: three quarter] Head: The head is a horse skull shape with horse ears and a long hanging mane, with a small beak tip added. It is not an eagle head with feathering. (evidence: none)
- major: [1. RENDER 1: three quarter] Inner left hind leg (cannon and hoof): Patchy light and brown speckled texture blotches, which look like scan or bake artifacts, on the far hind leg and hoof. (evidence: none)
- minor: [3. RENDER 3: side left; 2. RENDER 2: front; 4. RENDER 4: rear] Tail tip: The lower end of the tail turns into noisy white, stretched-looking texture with ragged translucent strands. (evidence: none)
- minor: [2. RENDER 2: front; 3. RENDER 3: side left] Coat: The coat is a flat uniform grey shading to dark legs. There is no visible dapple pattern, although the brief asks for a photorealistic dapple-grey coat. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] Wing surfaces: The coverts are smeared and blobby. The flight feathers are not individually defined, and the leading-edge texture is muddy and does not read as photorealistic. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model features open rather than folded wings, abrupt wing root junctions, and minor UV texture stretching on the hind legs.
- major: [all views] wings: Wings are spread rather than folded as specified. (evidence: Wings are elevated and extended outward across all renders.)
- minor: [side left, rear] wing root / back: Harsh, unblended geometry transition where wings meet spine. (evidence: Visible seams and abrupt topological transition along dorsal ridge.)
- minor: [three quarter] rear leg: Texture stretching and discoloration artifacts. (evidence: Brown smearing visible on the inner surface of the right hind leg.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general concept of a hippogriff, but there is a major issue with the right rear leg appearing semi-transparent or incorrectly rendered. The beak and face could be more eagle-like, and the wings are not fully folded as described. Please address the leg rendering issue and consider refining the head and wing posture for a more accurate result.
- major: [RENDER 1: three quarter, as painted] right rear leg: The right rear leg appears semi-transparent or has a rendering/material issue, making it look ghostly and inconsistent with the rest of the model. (evidence: RENDER 1: three quarter, as painted)
- minor: [RENDER 2: front, as painted] beak and face: The beak and face lack clear eagle-like definition; the beak is not sharply hooked and the facial features are too smooth, making it less convincing as an eagle's head. (evidence: RENDER 2: front, as painted)
- minor: [RENDER 3: side left, as painted] wings: The wings, while feathered, appear to be in a partially open rather than folded position, which does not fully match the 'folded feathered wings' requirement. (evidence: RENDER 3: side left, as painted)
