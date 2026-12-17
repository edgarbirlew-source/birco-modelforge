# Release review: Claude, Gemini and OpenAI

2026-12-17T19:18:58.750Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 with speech mouth shapes (visemes) for Say a line, face controls, 1.28 m, in layers | ready, 7/10 | ready, 10/10 | ready, 10/10 | **passed** |

### Lifeucate / Milo v5 with speech mouth shapes (visemes) for Say a line, face controls, 1.28 m, in layers (`milo_v5_speech`)

File sha256: 2dc86497c852322eb3e3eb038a5bc89debd78090041eb5f4f2af50cf08bdb9a2

Gate: **passed**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: the 15 speech mouth shapes (visemes) and a smile for compari, RENDER 10: detail: speech mouth shapes from three-quarter: rest, oh, oo, ee, m/, RENDER 11: detail: new single mouth controls at full strength: funnel, pucker, , RENDER 12: detail: Run move, mid stride (rig check: face, shoulders, elbows)

**Claude** (claude-opus-5-5): ready, 7/10. Milo matches the reference sheet well in body, face, clothes, hands and feet. The 15 speech shapes and the 5 new mouth controls read clearly, with no tears or shards. The earlier m/b/p, oo and cheek-crease issues look fixed, and the Run pose deforms cleanly. Only small touch-ups remain: the tip of the front hair lock, a dark speck at the right temple, and funnel being too close to pucker.
- minor: [RENDER 2 (three quarter, neutral white) and RENDER 1 (three quarter, as painted)] front hairline, right of centre: The shortened front lock ends in a small pointed nub sitting proud of the forehead skin at the hairline, rather than blending into the hair mass. (evidence: SOURCE PHOTO 2 (front, full figure))
- minor: [RENDER 3 (front, as painted)] right temple, beside the eye near the ear: There is a small dark speck or lump of hair colour on the skin at the side of the face below the hairline. (evidence: SOURCE PHOTO 2 (front, full figure))
- minor: [RENDER 11 (funnel vs pucker)] mouth: Funnel and pucker at full strength look almost identical; funnel shows little lip flare. (evidence: none)
- minor: [RENDER 1 / RENDER 5 / RENDER 7] hair: The hair is swept, tipped locks instead of the sheet's tight round curls. This is the known, owner-approved v5 simplification, so it is noted only. (evidence: SOURCE PHOTO 1 (Back 180, Right 90))

**Gemini** (gemini-3.8-flash): ready, 10/10. The model accurately translates the Milo character master profile into 3D with clean proportions, consistent stylized hair volume, and proper apparel fit. The facial blendshapes and visemes deform smoothly without interior mouth artifacts or cheek pinching, and the running pose demonstrates solid weighting across the shoulders, elbows, and hips.


**OpenAI** (gpt-4.1): ready, 10/10. This model matches the approved Milo v5 master profile sheet in all key aspects: proportions, face, hair, and clothing. The new mouth shapes and rig fixes are cleanly implemented, and the body deforms well in the Run pose. No visible defects or mismatches remain; it is ready for release.

