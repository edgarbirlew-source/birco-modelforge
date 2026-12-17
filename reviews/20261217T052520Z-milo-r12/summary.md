# Release review: Claude, Gemini and OpenAI

2026-12-17T05:26:13.766Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers (`milo_v5_arms`)

File sha256: 1333bb98eac5860cc13e3147601100e40e811a842b913af765c56d3e4d31a19e

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit), RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: Wave move, front (forearm up, palm forward, elbow bending)

**Claude** (claude-opus-5-5): fix first, 6/10. The model matches the Milo sheet well in body, face, clothes, hands and feet, and the shoulders now lift cleanly in Cheer and Wave. However, the tank-top armholes have torn or smeared texture: a ragged edge even at rest, and skin-coloured and white smears in the armpits when the arms go up. Clean the armhole texture and weights, then re-render (please also include a Run frame, since the brief asks for it).
- major: [RENDER 9: Cheer move, front] Both armpits / tank-top armholes: With the arms raised, ragged whitish smeared patches appear where the tank-top edge meets the armpit skin on both sides. The texture looks torn and stretched, not a clean hem over skin. (evidence: SOURCE PHOTO 1: Front 0 and Front-right 45 show a clean armhole edge)
- major: [RENDER 10: Cheer move, side] Left armpit and side of tank top: An orange-brown skin or shadow-coloured smear runs from the armpit down the side of the cream tank top. Skin texture is bleeding onto the shirt. (evidence: SOURCE PHOTO 1: Right 90 and Left 270 show a clean cream top with a sharp armhole)
- minor: [RENDER 11: Cheer move, back] Right shoulder armhole: A grainy white smear sits at the back of the right armhole where the top meets the raised arm. The cloth edge looks torn. (evidence: SOURCE PHOTO 1: Back 180)
- major: [RENDER 1: three quarter, as painted] Near-side armhole of tank top (viewer's left): Even in the rest pose, the armhole edge is ragged and jagged, with a white-and-skin pixelated fringe. This is a visible texture seam, not a clean hem. (evidence: SOURCE PHOTO 1: Front-right 45)
- minor: [RENDER 5: side left, as painted] Tank-top armhole rim: A pinkish-orange halo outlines the armhole on the cream top, likely leftover baked armpit shadow or skin colour on the shirt texture. (evidence: SOURCE PHOTO 1: Left 270)
- minor: [RENDER 1: three quarter, as painted] Hairline at the front swoop tip: A small pale cream sliver shows at the hairline just above the forehead, where the shortened lock ends. (evidence: SOURCE PHOTO 2: front, full figure)
- minor: [RENDER 9: Cheer move, front] Elbows in Cheer: The arms read almost straight in the V. The promised clearly bent, pumping elbows are only faintly visible in this frame. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 6/10. While the overall silhouette, facial sculpt, and updated rigging functionality are solid, the model cannot be approved due to prominent texture projection artifacts and edge bleed around the tank top armholes that visibly stain the bare skin and stretch across the armpits during raised poses.
- major: [RENDER 1, RENDER 3, RENDER 5, RENDER 7, RENDER 9, RENDER 10, RENDER 12] Tank top armhole borders / armpits: Severe white texture bleeding and ragged alpha/projection fringe extends from the tank top armhole seams directly onto the skin around the shoulders and armpits. In raised arm poses (Cheer/Wave), this results in blurry, blotchy white paint smeared across the armpit hollows. (evidence: SOURCE PHOTO 1 and SOURCE PHOTO 2 show a clean, crisp tank top collar and armhole hem with distinct ribbed trim resting cleanly on smooth skin without fuzzy borders or texture bleed.)
- minor: [RENDER 4, RENDER 6] Legs / thigh and knee musculature: The legs feature prominent, sharply sculpted adult muscle definition (quadriceps cuts, knee contours, and calf definition), creating lumpy surface forms rather than the smooth, soft stylized anatomy of a young boy. (evidence: SOURCE PHOTO 1 and SOURCE PHOTO 2 show smooth, softly rounded cartoon kid legs with minimal muscular separation.)
- minor: [RENDER 12] Right arm / bicep and forearm in Wave pose: Bending the arm creates an exaggerated, bulging muscle contour along the bicep and forearm that appears overly muscular and distorted for the character's proportions. (evidence: SOURCE PHOTO 1 (Front 0 and Front-right 45) shows slender, smooth child arms without heavy bicep bulging.)

**OpenAI** (gpt-4.1): ready, 10/10. The model is a faithful and clean representation of the Milo master profile, with all proportions, facial features, hair, and clothing matching the reference. The new rig fixes are visible in the Cheer and Wave poses: shoulders lift naturally, elbows bend, and there is no pinching or tearing in the armpit or back skin. No floating parts, holes, or major mismatches are visible. This is ready for release.

