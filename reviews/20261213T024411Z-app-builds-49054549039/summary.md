# Release review: Claude, Gemini and OpenAI

2026-12-13T02:44:50.331Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Wayfinding Directory Kiosk | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Wayfinding Directory Kiosk (`job-20261213T020706Z-5ce501`)

File sha256: 197f188f8d6226b215e1b03c56f7f8ab67755b9821956d4e33fa8fceff7cd0bf

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: A true rear render: picture 4 (labelled rear) shows a side profile, so the back face of the panel was never shown; A side render matching the labels: pictures 2 and 3 appear swapped (2 is a side profile, 3 is the front); OpenAI: missing reference: Source photos of the real wayfinding directory kiosk)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall kiosk form is clean and well proportioned. The panel ratio is close to the requested 1.2 × 1.8 m, and the frame, post and base are connected with no floating parts. However, a stray white texture patch spoils the supposedly blank panel, the pedestal is taller than 'short', and the base has noisy speckling. The rear face was never actually rendered, so it could not be checked.
- major: [1. RENDER 1 three quarter; 3. RENDER 3 (actually the front view)] Panel face, centre: A small whitish-blue textured patch, like a photo or decal fragment, sits in the middle of what should be a blank panel. It reads as a stray texture artefact. (evidence: none)
- minor: [3. RENDER 3 (front) and 1. RENDER 1 three quarter] Pedestal post: The post is about two-thirds of the panel height, so it is tall rather than the short pedestal the brief asks for. The panel sits high off the ground. (evidence: none)
- minor: [1. RENDER 1 three quarter; 2. RENDER 2 (side profile)] Base disc and frame edges: Speckled, noisy, blotchy texture on the base plate rim and the frame edges, which looks like scan noise rather than a clean finish. (evidence: none)
- minor: [2. RENDER 2 and 4. RENDER 4] View labels: Picture 2, labelled front, shows a side profile. Picture 4, labelled rear, is also a side profile. Picture 3, labelled side left, is the front. (evidence: none)
- missing reference: A true rear render: picture 4 (labelled rear) shows a side profile, so the back face of the panel was never shown; A side render matching the labels: pictures 2 and 3 appear swapped (2 is a side profile, 3 is the front)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model has clean base geometry, but an unintended light patch artifact appears on the main panel face.
- major: [front and three quarter] display panel: texture artifact or stray surface decal (evidence: discolored light patch floating on the center of the panel face)

**OpenAI** (gpt-4.1): fix first, 6/10. The model appears clean and matches the general description of a wayfinding directory kiosk, but without source photos, I cannot confirm its accuracy or spot-check for missing or incorrect details. Please provide reference photos of the real object for a complete review.
- major: [all renders] entire model: Cannot verify shape, proportions, or details against the real object due to lack of source photos. (evidence: none)
- missing reference: Source photos of the real wayfinding directory kiosk
