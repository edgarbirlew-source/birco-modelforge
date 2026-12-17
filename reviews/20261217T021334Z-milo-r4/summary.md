# Release review: Claude, Gemini and OpenAI

2026-12-17T02:14:19.251Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, 1.28 m, in layers | ready, 7/10 | ready, 9/10 | ready, 9/10 | **passed** |

### Lifeucate / Milo v5, rig fixed, 1.28 m, in layers (`milo_v5_rigged`)

File sha256: 8b4fd06c0b60aa4d35e7949106f44736e02b09eb3196608edc7b13ffaf7dd152

Gate: **passed**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted, RENDER 5: detail: Run move, mid stride (rig check: face, shoulders, elbows), RENDER 6: detail: face, front, close, RENDER 7: detail: face, three-quarter, close, RENDER 8: detail: forehead and hairline, close (clump removed)

**Claude** (claude-opus-5-5): ready, 7/10. Milo matches the sheet well in body proportions, face, outfit, hands and feet. The Run pose shows clean shoulders, elbows and face with no tearing or warping, and the forehead lock is gone with no hole. The remaining issues are small: ragged edges along the front hairline and nape, and a speck on the forehead. The hair style differs from the sheet's curls, but it is the approved v5 look.
- minor: [Render 1 (three quarter), Render 2 (front), Render 3 (side left), Render 4 (rear] hair: The hair reads as layered swept locks with pointed, horn-like tips sticking up on top, not the round mass of tight curls on the sheet. It is kept as the owner-approved v5 design, so it is not counted as a blocker. (evidence: Source photo 1 (Milo master profile sheet: 10 views), Source photo 2 (front, full figure))
- minor: [Render 8 (forehead and hairline, close), Render 7 (face, three-quarter, close)] front hairline where the shortened swoop ends: The end of the front swoop has a ragged, crumbly edge with a pale ledge just above the forehead centre. There is also a small dark notch on the hairline to the right of centre. It only shows clearly in close-up. (evidence: Source photo 2 (front, full figure))
- minor: [Render 2 (front)] forehead at the hairline centre: A small dark speck sits on the skin just below the hair parting. (evidence: Source photo 2 (front, full figure))
- minor: [Render 1 (three quarter)] hairline above the right brow: The tapered tip of the shortened lock shows as a small pale drip-like point hanging below the hair mass. (evidence: Source photo 1 (Front-right 45))
- minor: [Render 4 (rear), Render 3 (side left)] back and lower edge of hair: The lower hair edge at the nape is scalloped and flaky, with some slightly jagged lock edges. (evidence: Source photo 1 (Back 180))

**Gemini** (gemini-3.8-flash): ready, 9/10. The model faithfully captures the stylised design, anatomy, and proportions of Milo from the reference sheet. The rig deformations shown in the run cycle are clean at the shoulders, elbows, and neck, the scale is correctly aligned to ground, and the hair adjustment on the forehead is neatly resolved.
- minor: [RENDER 8] hairline / upper forehead: Slight dark seam / normal transition edge where the center forehead hair clump was adjusted and tucked into the main hair volume (evidence: SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): ready, 9/10. The model closely matches the Milo v5 master profile in all key aspects: proportions, face, hair, and clothing. The rig fixes and hair adjustments are correct and intentional per the brief. Minor stylisation differences in the hair swoop and eyebrows are acceptable and do not impact the overall likeness. Ready for release.
- minor: [RENDER 3: three quarter, as painted] hair (front swoop): The front hair swoop is slightly less voluminous and less curled than in the source sheet, but this matches the described intended change (tucked and tapered, not curled on the forehead). (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm)
- minor: [RENDER 2: front, as painted] eyebrows: Eyebrows are slightly thicker and more blocky than in the reference, but this is a minor stylisation difference and does not break the likeness. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
