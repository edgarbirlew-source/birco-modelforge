# Release review: Claude, Gemini and OpenAI

2026-12-15T02:22:27.107Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Curly Hair Girl | fix first, 4/10 | fix first, 3/10 | fix first, 5/10 | **needs correction** |

### Curly Hair Girl (`job-20261215T012053Z-ccab44`)

File sha256: 536a1a3b81eb9d2ae45b8080ae74ee10867b01688e8231c254ff919ddae147aa

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: Owner's front photo or concept of the Lifeucate curly-hair character; Owner's side and rear photos or concept to confirm hair volume, outfit and shoe design; Close-up of the face to confirm intended eyes, nose and mouth; Gemini: missing reference: Original character concept art or turnaround reference sheet; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The character is recognisable and complete, with no floating parts. However, the texture is covered in speckle noise, has skin and hair colour stains on the white shirt and shoes, and the face is too blurry to read. Clean up the texture bake and sharpen the face before library use, and please send reference photos so the shape can be checked.
- major: [2. RENDER 2: front, as painted and 4. RENDER 4: rear, as painted] Whole model texture: Dense dark and white pixel speckle noise is spread over the skin, shirt, shorts, hair and shoes. This looks like baked noise or texture artefacts. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted (third figure) and 3. RENDER 3: side left] Right side of T-shirt and shoes: Brown and orange blotches are smeared onto the white shirt, and brown stains appear on the white sneakers. This looks like skin or hair colour projected onto the wrong surfaces. (evidence: none)
- major: [2. RENDER 2: front, as painted] Face: The face is blurry and faceted, with only smudged shadows for the eyes and no defined mouth. Features are barely readable. (evidence: none)
- minor: [4. RENDER 4: rear, as painted and 1. RENDER 1: three quarter, as painted] Hair: The hair is heavily faceted and jagged, with sharp triangular shards. Small white and light-coloured fragments show at its edges, especially in the top and side areas. (evidence: none)
- minor: [2. RENDER 2: front, as painted and 4. RENDER 4: rear, as painted] Hands, legs and shoes: The hands are shapeless blobs, and the legs and shoes are lumpy and faceted. The two feet merge into a single slab base at the rear. (evidence: none)
- minor: [2. RENDER 2: front, as painted] Shirt and shorts seam: There is a hard horizontal colour band at the shirt hem and a soft, blurry colour transition at the neck and shoulders. (evidence: none)
- missing reference: Owner's front photo or concept of the Lifeucate curly-hair character; Owner's side and rear photos or concept to confirm hair volume, outfit and shoe design; Close-up of the face to confirm intended eyes, nose and mouth

**Gemini** (gemini-3.8-flash): fix first, 3/10. Model file contains multiple duplicate figures in a row with noisy textures and unresolved facial features.
- major: [entire model] scene layout: Asset contains six duplicate character instances arranged in a line instead of a single centered model. (evidence: Renders 1 and 3 show multiple identical characters placed consecutively along the ground plane.)
- major: [front and rear] textures: Severe stippling and noise artifacts across clothing, skin, and hair. (evidence: Renders 2 and 4 show dense black and white speckling covering the body and head surfaces.)
- minor: [front] face: Facial features are smudged and poorly defined. (evidence: Eyes and brows appear as blurry texture smears across faceted low-poly geometry in Render 2.)
- missing reference: Original character concept art or turnaround reference sheet

**OpenAI** (gpt-4.1): fix first, 5/10. The model has a strong stylized shape and reads as a curly-haired girl, but the textures are extremely noisy and the facial features are not clear. This makes the character's identity and appeal difficult to read. Please address the texture noise and clarify the face for better quality. Source photos are also required for a full review.
- major: [RENDER 1: three quarter, as painted] Face and body: Surface appears heavily speckled and noisy, likely due to texture or material issues, which reduces clarity and quality. (evidence: all renders)
- major: [RENDER 2: front, as painted] Face: Facial features are indistinct and blurred, making the expression and character identity unclear. (evidence: all renders)
- minor: [RENDER 1: three quarter, as painted] Shoes: Shoes have visible color bleeding and lack clear separation from the ground, making them look unfinished. (evidence: all renders)
- missing reference: No source photos of the real subject were provided.
