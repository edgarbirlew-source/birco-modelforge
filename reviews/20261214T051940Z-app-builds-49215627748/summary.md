# Release review: Claude, Gemini and OpenAI

2026-12-14T05:20:12.897Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Curly Haired Girl | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Curly Haired Girl (`job-20261214T030627Z-afd64d`)

File sha256: c2c65a868456cbbb4d07717ae85aa686cd72217923e0e88e6f6d66058ca88fe8

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: Source photos of the real Lifeucate curly-haired girl figure (front, side, rear) to confirm shape, face and colours; OpenAI: missing reference: Source photos of the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The figurine's overall shape and costume read well, but the texture is covered in speckle noise. The face is smudged and the hand tips look open or dark. Clean or rebake the texture and fix the hands before adding this to the library, and send source photos so the shape can be checked against the real figure.
- major: [2. RENDER 2: front] whole surface (face, shirt, shorts, legs): Dense speckle noise of dark and light texel dots across the entire texture, most obvious on the face and white shirt. (evidence: none)
- major: [1. RENDER 1: three quarter] face (eyes/nose): Face texture shows dark blotches and smeared features at three-quarter angles. The eyes read as dark smudges rather than defined features. (evidence: none)
- major: [2. RENDER 2: front] hand tips (both arms): Hands end in blunt stubs with dark, hole-like patches at the tips. These look like unscanned or open areas. (evidence: none)
- minor: [3. RENDER 3: side left] shirt/skin boundary at shoulders and sides: White shirt colour bleeds onto the arms and skin. Skin tone also bleeds into the shirt at the sides, leaving blotchy, misaligned colour seams. (evidence: none)
- minor: [1. RENDER 1: three quarter] hair and sneakers: Hair has scattered pale and orange flecks. Shoes have yellow and peach staining and dark specks, especially in the rear view. (evidence: none)
- minor: [4. RENDER 4: rear] between legs / under shorts: Legs are fused together and the shorts hem is a soft blob with little separation. (evidence: none)
- missing reference: Source photos of the real Lifeucate curly-haired girl figure (front, side, rear) to confirm shape, face and colours

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset contains multiple duplicated mesh instances and significant texture baking noise, requiring cleanup to a single character with clean textures.
- major: [all] geometry: Multiple duplicated instances included in a single model file (evidence: Renders 1 and 3 show six repeated models arrayed in a row)
- major: [front] texture: High texture noise and projection artifacts (evidence: Heavy speckling across the face, clothes, and skin in Render 2 and Render 4)
- minor: [front] face: Smudged and distorted facial details (evidence: Facial features in Renders 1 and 2 appear blurred and misaligned)

**OpenAI** (gpt-4.1): fix first, 5/10. The model has clear stylization and matches the general description, but there are major visible issues: the face is distorted and noisy, and there are mesh or texture problems on the legs and shoes. No source photos were provided, so accuracy cannot be confirmed. Please address the facial clarity, texture noise, and geometry overlaps before resubmitting.
- major: [RENDER 1: three quarter, as painted] Face and head: Facial features are distorted and blurry, with the eyes and mouth appearing misaligned and unclear, which affects recognizability and quality. (evidence: none)
- major: [RENDER 2: front, as painted] Face: Significant speckling/noise on the face and shirt, which detracts from the painted look and overall finish. (evidence: none)
- major: [RENDER 4: rear, as painted] Legs and shoes: Visible seam or alignment issue where the legs and shoes meet, with duplicated geometry or overlapping mesh visible. (evidence: none)
- missing reference: Source photos of the real subject
