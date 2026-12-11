# Release review: Claude, Gemini and OpenAI

2026-12-11T13:42:29.070Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Woolly Mammoth | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Woolly Mammoth (`job-20261211T131356Z-2020ff`)

File sha256: b85377690bb68925f2eeaab6167e3ea2c14a01ed06a0695af22c204acd869ed0

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The mammoth's overall silhouette, tusks and head read well. However, the back, flanks and rump are smooth bare hide instead of the long shaggy fur that was asked for. Add fur over the upper body, then clean up the dangling belly fragment, the dark speckles, the blotchy inner-leg patches and the ear seam.
- major: [1. RENDER 1: three quarter; 3. RENDER 3: side left; 4. RENDER 4: rear] back, upper flanks, rump and shoulder hump: The whole upper body is smooth, hairless-looking hide. Fur strands appear only on the lower legs, chest and lower rear. This fails the brief's 'long shaggy fur' and 'photorealistic brown fur'. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] belly between the front legs and between the hind legs: A small lumpy, ragged clump of geometry hangs down under the body between the legs. It looks like a scan or generation fragment. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] whole texture, especially head, trunk, tusks and rump: Scattered dark speckle dots are baked into the albedo across the hide and the tusks. (evidence: none)
- minor: [1. RENDER 1: three quarter] inner hind leg and inner front leg: Dark, blotchy, smeared texture patches show on the inner legs, like a bad bake or unseen area. (evidence: none)
- minor: [1. RENDER 1: three quarter; 3. RENDER 3: side left] ear rim: A dark cracked seam line runs along the edge of the ear. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] fur at sides of the legs, knee height: Ragged, jagged fur flaps stick out from the leg silhouettes with torn-looking edges. (evidence: none)
- minor: [4. RENDER 4: rear] tail: The tail is a stubby pinkish bulbous lump fused to the rump and is shaded differently from the surrounding fur. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model captures the general mammoth form well, but suffers from inconsistent fur sculpting on the flank and unnatural stepped geometry on the underbelly.
- major: [side left] torso: Inconsistent fur sculpt and texture detailing (evidence: Large smooth bald patch on the mid-flank surrounded by dense fur ridges)
- minor: [side left] underbelly: Stepped geometry artifact (evidence: Horizontal stepped ridge running along the bottom edge of the belly)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the basic shape and features of a woolly mammoth, but it is stylized and not photorealistic as requested. The fur, tusks, and head lack realistic detail and anatomical accuracy. Please provide source photos for a more precise review and consider refining the fur and tusk shapes for realism.
- major: [RENDER 1: three quarter, as painted] Fur texture and body surface: The fur is stylized and lacks the photorealistic, long, shaggy appearance described in the brief. The body surface appears smooth in many areas where it should be covered in dense, long fur. (evidence: none)
- major: [RENDER 2: front, as painted] Tusks: Tusks are overly thick and have an exaggerated curve, giving a cartoonish appearance rather than a realistic one. (evidence: none)
- major: [RENDER 3: side left, as painted] Head and trunk proportions: The head and trunk are overly simplified and rounded, lacking the anatomical detail and structure of a real mammoth. (evidence: none)
- minor: [RENDER 4: rear, as painted] Fur and tail: The rear fur texture is repetitive and not convincingly shaggy; the tail is very simple and lacks detail. (evidence: none)
- missing reference: No source photos of the real subject were provided.
