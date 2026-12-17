# Release review: Claude, Gemini and OpenAI

2026-12-17T05:14:38.168Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers | fix first, 6/10 | fix first, 4/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers (`milo_v5_arms`)

File sha256: 53fa0cf121f7923b9f8752fa6790ae54b124a39eee897e0d39c634cc6f09173a

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit), RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: Wave move, front (forearm up, palm forward, elbow bending)

**Claude** (claude-opus-5-5): fix first, 6/10. The static model matches Milo well, with good proportions, face, outfit, hands and feet, and the forehead lock fix looks clean. However, the Cheer pose still shows a dark armpit smear, skin and top texture stretching, and a tear-like crease on the side of the tank top, which are exactly the issues this version was meant to fix. Fix the armpit weights and texture before release; the Run move was also asked about but no Run render was supplied, so it could not be checked.
- major: [12. RENDER 10: Cheer move, side] Armpit / side of tank top under the raised arm: There is still a dark brown smear in the armpit, and the skin colour is dragged down onto the side of the tank top. A vertical crease line runs down the top's side seam, so the armpit stretches and tears in Cheer and the baked shadow has not been lifted. (evidence: 1. SOURCE PHOTO 1: Right 90 / Left 270 (clean armpit and tank-top side))
- major: [13. RENDER 11: Cheer move, back] Right-hand armpit and shoulder (viewer's right): The cream tank-top texture streaks onto the underside of the raised upper arm, and the skin-to-top boundary is smeared rather than a clean armhole edge. (evidence: 1. SOURCE PHOTO 1: Back 180)
- minor: [13. RENDER 11: Cheer move, back] Left raised arm and hand (viewer's left): The upper arm and hand pass behind or into the hair mass, so the hand appears to sink into the back of the hair. This reads as clipping and is not symmetric with the front Cheer view. (evidence: none)
- minor: [14. RENDER 12: Wave move, front] Raised upper arm where it leaves the tank-top armhole: The shoulder looks narrowed where the horizontal upper arm meets the strap, with a slight pinch at the armhole. The shoulder does not visibly rise. (evidence: 1. SOURCE PHOTO 1: Front 0 (rounded shoulder under strap))
- minor: [4. RENDER 2: three quarter, neutral white] Front-right hair clump at the temple: One curl at the upper right reads as a thin, hollow shell edge rather than a closed clump. (evidence: 1. SOURCE PHOTO 1: Front-right 45)
- minor: [3. RENDER 1 / 5. RENDER 3] Hair style: Large leaf-like swept clumps replace the sheet's small tight curls. This is the owner-approved v5 look, so it is noted only. (evidence: 1. SOURCE PHOTO 1: all views)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model matches the approved Milo v5 character aesthetic well in rest pose, but suffers a critical rigging/weighting defect in Render 12 where the right armpit web stretches into an enormous geometric flap during the Wave animation.
- major: [RENDER 12] Right arm / axilla: Severe skinning and weighting deformation: an enormous webbed flap of stretched flesh and geometry extends between the lateral torso and the elbow when the arm is raised in the Wave pose. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 10] Armpit / side torso: Visible texture stretching and dark smeared discoloration along the armpit crease when the arm is elevated. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 3, RENDER 4] Legs / knees: Leg anatomy has overly chiseled, mature adult musculature (sharp quadriceps teardrops, pronounced patella and calf definitions) contrasting with the soft, smooth cartoon child anatomy of the source reference. (evidence: SOURCE PHOTO 1, SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): ready, 10/10. The model is cleanly built, with no floating or broken parts, holes, or visible geometry errors. The new rig fixes are working: the shoulders rise naturally in Cheer and Wave, and the skin deforms smoothly without pinching or tearing. The hair, face, and clothing all match the approved v5 look. Ready for release.

