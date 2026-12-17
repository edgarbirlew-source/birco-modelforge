# Release review: Claude, Gemini and OpenAI

2026-12-17T05:36:40.891Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers | fix first, 6/10 | ready, 8/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers (`milo_v5_arms`)

File sha256: d653413415bb05196465e1115a7b2ef295870bd599b987c02dc71df24589d197

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit), RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: Wave move, front (forearm up, palm forward, elbow bending)

**Claude** (claude-opus-5-5): fix first, 6/10. The static Milo model matches the sheet well in proportions, face, clothes, hands and feet, and the Wave pose looks natural. The rebuilt Cheer still has nearly straight elbows, and the raised arms smear armpit and tank-top texture across each other (white patches in front, an orange streak down the side), so it needs fixing before release. No Run render was supplied, so Run deformation could not be checked; please include one next time.
- major: [RENDER 9: Cheer front] Elbows in Cheer: Both arms go up in an almost straight V with very little elbow bend, so they still read as stiff sticks. This is the exact complaint the rebuild was meant to fix ('bent elbows pumping'). (evidence: none)
- major: [RENDER 10: Cheer side] Armpit and side of tank top: A stretched orange/brown skin-coloured streak runs from the armpit down the side of the tank top, with a hard vertical seam line below it. The armpit texture is smearing onto the top when the arm is raised. (evidence: SOURCE PHOTO 1: Right 90 / Left 270 (clean cream tank side))
- major: [RENDER 9: Cheer front] Armpits / tank top armholes: Fuzzy, blotchy white patches sit at both armpit edges where the tank top texture bleeds onto the skin as the arms lift. (evidence: SOURCE PHOTO 2: front, full figure)
- minor: [RENDER 10: Cheer side] Raised hand vs head: The raised hand sits right against the forehead and hair, looking as if it touches or clips the face. There is not enough clearance in the Cheer pose. (evidence: none)
- minor: [RENDER 1: three quarter, as painted] Tank top shoulder edge: The edge of the left armhole and strap is ragged, with a jagged white fringe of texture over the shoulder skin instead of a clean hem. (evidence: SOURCE PHOTO 2: front, full figure)
- minor: [RENDER 5: side left, as painted / RENDER 3: front] Hair: Hair is broad, scaly swept locks rather than the sheet's tight curls. The owner approved this deliberately as the v5 look, so it is noted only. (evidence: SOURCE PHOTO 1: Back 180 / Right 90)

**Gemini** (gemini-3.8-flash): ready, 8/10. The model accurately reproduces the Milo master profile proportions, facial features, and stylised anatomy. Clay renders confirm clean, continuous surface topology without mesh penetration or tears across standard and raised-arm poses. The only defects are minor texture bleeding around the tank top armholes, shorts hems, and axillary skin stretching during arm lifts, none of which constitute a major structural mismatch.
- minor: [three quarter, front, side, rear (Renders 1, 3, 5, 7, 9, 11)] tank top armhole and strap borders: Rough, blurry white paint bleeding and texture fringing extending past the garment geometry onto the shoulder and armpit skin (evidence: Source Photo 1 (Front 0, Back 180, Left 270) shows crisp, clean fabric edges along the tank top straps with no color bleed onto the skin)
- minor: [front, three quarter, rear (Renders 1, 3, 5, 7)] shorts bottom hem: Dark, pixelated texture fringing along the lower rim of the shorts where the hem meets the thighs (evidence: Source Photo 1 and 2 show cleanly defined, sharp hem transitions between the olive shorts and the legs)
- minor: [detail: Cheer and Wave moves (Renders 9, 10, 12)] armpits / axillary skin: Stretched and smeared white/skin texture in the armpits when the arms are raised overhead (evidence: Source Photo 1 shows natural skin tone in the axillary fold under the arms)

**OpenAI** (gpt-4.1): ready, 10/10. This version of Milo v5 matches the master profile sheet very closely in all views. The proportions, face, hair, and clothing are accurate to the reference, and the new rig fixes (shoulder, arm, and elbow deformations) are clean and natural in the Cheer and Wave poses. No floating, broken, or missing parts are visible, and the model is ready for release.

