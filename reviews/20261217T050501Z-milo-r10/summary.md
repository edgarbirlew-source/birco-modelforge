# Release review: Claude, Gemini and OpenAI

2026-12-17T05:05:51.697Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers (`milo_v5_arms`)

File sha256: 7fd894348e845ecf07e043bf06ee33b6ce65cb5c1ab9502db1d15144bc394f99

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit), RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: Wave move, front (forearm up, palm forward, elbow bending)

**Claude** (claude-opus-5-5): fix first, 6/10. The static model matches the Milo sheet well in proportions, face, clothes, hands and feet. However, the new Cheer and Wave poses show whitish smeared texture in the armpits, which is exactly the area this version was meant to clean up, so fix that before release. No Run render was supplied, so Run deformation could not be checked; a Run render should be added next time.


- major: [RENDER 9: Cheer move, front] Both armpits / tank top armholes: Pale whitish-grey smeared patches sit in both armpits where the skin meets the tank top. The cream top texture (or the lifted bake) is stretched over the raised armpit skin, so it reads as a blotchy white stain rather than clean skin. (evidence: none)
- major: [RENDER 12: Wave move, front] Raised (viewer-left) armpit: The same pale streaky smear appears in the armpit of the waving arm, showing stretched or blended texture under the lifted arm. (evidence: none)
- minor: [RENDER 10: Cheer move, side] Shoulder and tank top side under the raised arm: The armhole edge and the side of the top pull up into a visible crease or seam line under the raised arm. The arm also reads almost straight vertical from the side, with little visible elbow bend. (evidence: none)
- minor: [RENDER 11: Cheer move, back] Viewer-left raised hand: The hand sits close in behind the hair mass and partly overlaps it, which looks asymmetric compared with the other arm and may be clipping the hair. (evidence: none)
- minor: [RENDER 5: side left, as painted] Hair: The hair reads as overlapping scale-like clumps with pointed tips rather than the sheet's tight round curls. This is noted as an accepted v5 simplification. (evidence: SOURCE PHOTO 1: Left 270 / Right 90)

**Gemini** (gemini-3.8-flash): fix first, 6/10. The base character sculpt and proportions match the Milo master profile well in the neutral pose, but raising the arms in the Cheer and Wave poses causes severe texture stretching/smearing in the armpits and unnatural flattening and edge artifacts on the raised arm.
- major: [RENDER 9, RENDER 10, RENDER 12] Armpits / tank top armholes: Severe texture stretching and discoloration in the armpits when arms are raised (Cheer and Wave poses); white fabric texture from the tank top stretches across the underarm skin leaving pale, smeared artifacts. (evidence: SOURCE PHOTO 1 (Front 0 and Front-right 45 showing clean separation between the tank top strap and smooth armpit skin))
- major: [RENDER 12] Raised right arm: Unnatural volume loss and flattening through the bicep/inner arm when bent, along with semi-transparent ghosting/mesh artifacting along the outer forearm silhouette. (evidence: SOURCE PHOTO 1 (smooth, rounded limb volumes throughout))
- minor: [RENDER 7, RENDER 8] Shorts leg hems: Asymmetrical hem length at the back; the character's left short leg hem is noticeably higher and unevenly cut compared to the right leg hem. (evidence: SOURCE PHOTO 1 (Back 180 showing symmetrical, level leg openings))

**OpenAI** (gpt-4.1): ready, 10/10. The model matches the source sheet in all key aspects: proportions, face, hair, hands, feet, and outfit. The new rig fixes are clearly effective—shoulders and armpits deform cleanly in the Cheer and Wave poses, with no pinching or tearing. No floating parts, holes, or major mismatches are visible. This is ready for release.

