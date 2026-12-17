# Release review: Claude, Gemini and OpenAI

2026-12-17T20:44:50.011Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 final PREVIEW (review pending): blink, broad shoulders with arms up, real eyes, clean tank top, speech shapes | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | **needs correction** |

### Lifeucate / Milo v5 final PREVIEW (review pending): blink, broad shoulders with arms up, real eyes, clean tank top, speech shapes (`milo_v5_final`)

File sha256: cdbd81321c3d695596c2add20a15978a894f81eecadd9f08bf3e38111c5bbc62

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 11: detail: Cheer move, armpit and tank-top armhole, close (bound edge, , RENDER 12: detail: eyes, close: both lids fully closed (blink)

**Claude** (claude-opus-5-5): fix first, 4/10. In the standing poses Milo matches the sheet well: the proportions, face, shorts, hands and feet are good, and the hair is the approved v5 style. However, the Cheer pose still shows skin poking through the shirt at the shoulder, skin strips at the armpits and a sleeve-like armhole. The blink lids are still flat, recessed discs with dark rims and torn edges. Fix the shoulder/armhole deformation and rebuild the closed lids before release.
- major: [13. RENDER 11 (Cheer, armpit close)] Top of shoulder / tank-top armhole: A jagged skin-coloured patch still pokes through the cloth near the top of the shoulder. This is the lining/armpit patch poke-through that round 2 says was fixed. The armhole edge also folds into a rough, torn-looking flap instead of a clean bound edge. (evidence: 1. SOURCE PHOTO 1 (sheet), front-right 45 and left 270 views: clean armholes)
- major: [11. RENDER 9 (Cheer, front)] Armpits / shoulders: Pale, semi-transparent skin strips hang from both armpits where the upper arm meets the shirt. The shirt shoulder spreads into a cap-sleeve shape over the arm instead of a tank-top armhole riding up with the arm. The shoulders read narrow and pinched rather than staying broad. (evidence: 2. SOURCE PHOTO 2 (front full figure): tank top with open armholes and broad shoulders)
- major: [14. RENDER 12 (eyes closed, blink)] Eyelids: The closed lids read as flat, recessed skin-coloured discs sitting inside the eye openings, not domed lids. The lash line is a hard dark bar near the bottom of the eye. A dark band and a gap remain at the upper rim, and pale torn fragments sit at the corners, so it looks like holes punched in the face. (evidence: 1. SOURCE PHOTO 1 (sheet), front 0: rounded eye area that closed lids should follow)
- minor: [5. RENDER 3 and 10. RENDER 8 (front/rear)] Left armhole edge (screen left): Small torn white and skin-coloured fragments stick out of the side of the armhole trim. (evidence: 2. SOURCE PHOTO 2 (front full figure))
- minor: [5. RENDER 3 / 9. RENDER 7 (painted)] Tank-top texture: The shirt is speckled with skin-coloured dots, giving a muddy beige look rather than clean cream cloth. (evidence: 2. SOURCE PHOTO 2 (front full figure): smooth cream top)
- minor: [7. RENDER 5 (side left)] Shirt hem at the waist: A ragged pale strip shows under the hem above the shorts. (evidence: 1. SOURCE PHOTO 1 (sheet), left 270)
- minor: [12. RENDER 10 (Cheer, back)] Raised arm by the head: The hand and forearm on one side press into the hair mass, with possible clipping, and the pose looks asymmetric next to the front Cheer render. (evidence: none)
- minor: [5. RENDER 3 (front painted)] Eyes (open): There is a grey-blue halo and dark speckles around the irises. (evidence: 2. SOURCE PHOTO 2 (front full figure): clean brown eyes)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model has critical rigging, topology, and deformation issues. The blink shape displays broken, jagged cavity holes instead of modelled eyelids, the tank top armholes float heavily off the torso in rest pose, and raising the arms in the Cheer pose causes extreme pinching, tearing, and distortion across the armpits and shirt seams.
- major: [RENDER 12] Eyelids / Eyes: When closed during the blink test, the eye region completely breaks down into jagged, torn edges and a hollow cavity with missing or inverted eyelid geometry. (evidence: SOURCE PHOTO 1)
- major: [RENDER 9, 10, 11] Armpits and Tank Top Armholes: During the Cheer pose with arms raised, the rigging and weighting fail severely: the tank top rim pulls into sharp, distorted peaks, while the armpit skin stretches unnaturally with torn, jagged polygons and floating texture artifacts. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1, 5, 6] Tank Top Straps / Armholes: In neutral rest pose, the tank top armhole trim floats excessively far away from the torso and shoulder surface, creating large unnatural gaps between the cloth and the body. (evidence: SOURCE PHOTO 1 (Right 90, Left 270))
- minor: [RENDER 1, 3, 5, 7] Tank Top Material: The tank top fabric displays a noisy, dark beige speckled surface rather than the clean, smooth off-white finish shown on the character profile sheet. (evidence: SOURCE PHOTO 1, SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): fix first, 6/10. The model matches the intended cartoon style and overall proportions well, but there are major mesh and deformation issues when the arms are raised and when the eyes are closed. The shirt and armpit areas show holes and mesh separation, and the eyelids do not close cleanly. These must be fixed before release.
- major: [RENDER 9: detail: Cheer move, arms up in a V, front] shoulders and armpits: Noticeable mesh tearing and visible holes at the base of the neck and armpit area when arms are raised, with the shirt deforming unnaturally and separating from the body. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (front and arms up views show no such holes or tears).)
- major: [RENDER 10: detail: Cheer move, arms up, back] shoulders and armpits (back): Mesh pinching and visible separation between the shirt and the body at the back of the shoulders when arms are raised, with the shirt's edge floating above the skin. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (back and arms up views show smooth, continuous deformation).)
- major: [RENDER 11: detail: Cheer move, armpit and tank-top armhole, close] tank top armhole and armpit: Tank top's inner lining and armpit patch are poking through the outer cloth, and the shirt edge is jagged and not following the arm contour smoothly. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (close armhole views show a clean, smooth edge).)
- major: [RENDER 12: detail: eyes, close: both lids fully closed (blink)] eyelids and eye sockets: When blinking, the eyelids do not fully cover the eye sockets, leaving visible holes and jagged mesh around the eye rims. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure (closed eyes should appear smooth and continuous, not hollow).)
