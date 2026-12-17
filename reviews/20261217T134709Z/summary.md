# Release review: Claude, Gemini and OpenAI

2026-12-17T13:47:54.895Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 with real eyeballs that turn (carved eye openings), shoulder bones, clean tank top, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5 with real eyeballs that turn (carved eye openings), shoulder bones, clean tank top, 1.28 m, in layers (`milo_v5_eyes`)

File sha256: 64239064b579eba91233b5dcfdb4127e31ab1b0a5d1896f9ede17c73407b8842

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Run move, mid stride (rig check: face, shoulders, elbows), RENDER 10: detail: face, front, close, RENDER 11: detail: face, three-quarter, close, RENDER 12: detail: forehead and hairline, close (clump removed)

**Claude** (claude-opus-5-5): fix first, 6/10. Body, clothes, hands, feet and the Run pose all look clean and match the Milo sheet. Hair is the accepted v5 simplification. The new eyeballs still sit in visibly rough sockets, with black gaps and grey-white slivers around the rims, the same problem flagged in rounds 1 and 2. Close the lid edges tightly around the eyeballs and tidy the front hair tip before release.
- major: [RENDER 12 (detail: forehead and hairline, close)] Eye rims around the new eyeballs, both eyes: The carved openings do not seal cleanly against the eyeballs. There is a thick black crescent gap around the outer and upper edge of his left eye (viewer's right) and a grey-white sliver showing below and beside his right eye (viewer's left). The lid edges look ragged and uneven rather than a clean lid line, so the eyes read as sitting in holes. (evidence: SOURCE PHOTO 2 (front, full figure))
- major: [RENDER 3 (front, as painted) and RENDER 10 (detail: face, front, close)] Eye surround: Speckled grey and white fringes ring both eyeballs, most visible at the lower inner corners. The two eyes are framed differently from each other, so the face looks unfinished at game camera distance. (evidence: SOURCE PHOTO 1 (Front 0))
- minor: [RENDER 1 (three quarter, as painted) and RENDER 11 (detail: face, three-quarter,] Near eye in three-quarter view: The eyeball's white shows past the lid opening at the outer corner, and a dark line separates the lid from the ball instead of a smooth upper lid and lash line. (evidence: SOURCE PHOTO 1 (Front-right 45))
- minor: [RENDER 12 (detail: forehead and hairline, close)] Front hair swoop where it meets the forehead: The underside edge of the shortened front lock and the hairline just right of centre look torn and jagged, with small dark notches, rather than a clean tapered tip. (evidence: SOURCE PHOTO 2 (front, full figure))

**Gemini** (gemini-3.8-flash): fix first, 6/10. The model accurately captures Milo's proportions, facial structure, and stylized hair silhouette. However, the carved eye socket on the character's right eye has a visible opening/gap between the upper lid and eyeball geometry that exposes a black interior void, requiring mesh cleanup before release.
- major: [RENDER 10, RENDER 12] Right eye (viewer's left) / upper eyelid: Severe mesh gap and clipping artifact along the upper eyelid margin, exposing an irregular black void above the eyeball sclera where the carved socket does not cleanly meet the eyeball. (evidence: SOURCE PHOTO 1 (Front 0 view) and SOURCE PHOTO 2)
- minor: [RENDER 12] Forehead / hairline: Residual dark smearing and uneven surface seam visible on the forehead near the hairline where the removed hair clump previously met the skin. (evidence: SOURCE PHOTO 2)
- minor: [RENDER 1, RENDER 3, RENDER 7] Tank top lower hem and armhole trim: Tank top borders and bottom hem feature an overly thick, rounded tubular trim that protrudes outward, whereas the reference shows a flat, flush stitched hem. (evidence: SOURCE PHOTO 1 and SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): ready, 9/10. This version of Milo is a strong match for the approved master profile, with all major proportions, hair, and outfit details correct. The new eyeball implementation is successful, but there is a minor visible gap or shadow at the lower eyelid/eyeball join in some views. This is a small cosmetic issue and does not affect the overall readiness for release.
- minor: [RENDER 3: front, as painted] eyeball rim (lower edge): A slight visible gap or shadow line between the lower eyelid and the new eyeball, which is not present in the reference sheet (the reference shows a continuous painted surface). (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
- minor: [RENDER 10: detail: face, front, close] eyeball rim (lower edge): The transition between the lower eyelid and the eyeball is slightly abrupt, with a visible dark edge, whereas the reference has a softer, painted transition. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
