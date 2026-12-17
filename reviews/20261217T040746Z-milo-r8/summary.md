# Release review: Claude, Gemini and OpenAI

2026-12-17T04:08:30.333Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers | fix first, 6/10 | ready, 9/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers (`milo_v5_face`)

File sha256: aecf215f5a5dcc5c60acef641f5b6a6d0f0eadd9c9b89ec1d30aaf44909d94e5

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted, RENDER 5: detail: face controls: neutral, look left and up, look right and dow, RENDER 6: detail: Cheer move, arms up, front (arm twist check), RENDER 7: detail: Cheer move, arms up, back (shoulders), RENDER 8: detail: glasses and sunglasses as the Workbench dress room fits them

**Claude** (claude-opus-5-5): fix first, 6/10. Milo's body, clothes and Cheer arms look clean and true to the sheet, and the glasses now sit at eye height. However, the glasses float with arms that stop short of the ears, the jaw-open shape only smears the painted lip line, and the brow shapes streak the painted brows across the forehead. Fix those three, and note that no Run render was supplied to check deformation there.
- major: [10. RENDER 8 glasses/sunglasses (top-right and bottom-right three-quarter panels] Glasses temple arms and bridge: The temple arms are short straight rods that stop in mid-air beside the cheek, well short of the ears. The frames float out in front of the face instead of resting on the nose and ears. In the three-quarter view the far lens hangs in space past the nose. (evidence: none)
- major: [7. RENDER 5 face controls, 'happy (jaw open, smile, brows up)'] Mouth / jaw open shape: The jaw-open shape does not open the mouth. The painted lip line just stretches into a blurred red-orange smear, with no visible mouth opening or interior. (evidence: none)
- major: [7. RENDER 5 face controls, 'cross (brows down, frown)' and 'happy'] Eyebrows: When the brows move, the painted brow texture smears and streaks. Brown streaks are left on the forehead skin above and between the brows, so the brows read as torn paint rather than moving shapes. (evidence: 2. SOURCE PHOTO 2 front (clean, solid brows))
- minor: [7. RENDER 5 face controls, 'look left and up' / 'look right and down'] Painted eyes: Because the irises are painted on, the look shapes squash the iris and smear the dark lid line into a crescent at one side of the eye. The vertical (up/down) component is barely visible. (evidence: 2. SOURCE PHOTO 2 front)
- minor: [4. RENDER 2 front] Hairline at top of forehead: There is a small dark spot or stub at the centre of the hairline where the shortened front lock ends. (evidence: 2. SOURCE PHOTO 2 front)
- minor: [3. RENDER 1, 5. RENDER 3, 6. RENDER 4] Hair: The hair is a mass of swept, tipped locks rather than the sheet's tight round curls. It reads as a different hairstyle from the reference; this is noted as Edgar's deliberate v5 choice. (evidence: 1. SOURCE PHOTO 1 (Right 90, Back 180, Overhead))
- minor: [8. RENDER 6 Cheer front] Armpits: With the arms in the V pose there is dark shading and slight pinching at the armpits, though no web or tear is visible. (evidence: none)

**Gemini** (gemini-3.8-flash): ready, 9/10. The model accurately reproduces the proportions, facial structure, attire, and stylised aesthetic of the Milo master reference sheet. The rigging updates resolve armpit web distortion cleanly, blendshapes and eye tracking function smoothly without tearing, and accessory anchors seat glasses properly.
- minor: [Render 2, Render 5, Render 8] Forehead skin texture: Faint dark/brownish diffuse smudge remains on the upper forehead towards the hairline above the right eyebrow (evidence: Source Photo 2 shows completely clean, even skin tone across the forehead)
- minor: [Render 6] Right armhole / armpit of tank top: Slight stretching and dark creasing at the tank top armhole opening during high arm raise (evidence: Source Photo 1 (Front 0 / Underneath) shows smooth hemline without pinching)

**OpenAI** (gpt-4.1): ready, 9/10. This model matches the Milo master profile sheet in proportions, face, hair, and outfit. The rig fixes are effective: the arms no longer web or twist unnaturally in the Cheer pose, and the glasses now sit correctly on the face. No floating, broken, or missing parts are visible, and the facial controls work as intended. Ready for release.

