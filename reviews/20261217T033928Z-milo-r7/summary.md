# Release review: Claude, Gemini and OpenAI

2026-12-17T03:40:17.839Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers (`milo_v5_face`)

File sha256: d9c9318f13bb4f228614b8d9237a10e4ff610c8ad03066e7804f440f82fa5fe7

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: face controls: neutral, blink, eyes look left and up, wink, , RENDER 10: detail: Cheer move, arms up, front (arm twist check), RENDER 11: detail: Cheer move, arms up, back (shoulders), RENDER 12: detail: glasses and sunglasses as the Workbench dress room fits them

**Claude** (claude-opus-5-5): fix first, 6/10. Body, clothes, hands, feet and the Cheer arm pose look clean and match the Milo sheet, and the glasses now sit at eye level. However, the blink and wink eyelids are flat round discs stuck over the eyes rather than lids shaped to the face, so the face rig needs fixing before release. No render of the full body in the Run move was supplied, so Run deformation could not be checked; the squint and look-down shapes were not shown either.
- major: [Render 9 (face controls: blink, wink)] Eyelids (blink, wink): The closed eyelids are flat, round, skin-coloured discs pasted over the eyes, with hard circular edges and a dark lash line at the bottom. They do not follow the curve of the face or blend into the brow and cheek, so they read as patches rather than eyelids. (evidence: none)
- minor: [Render 9 (face controls: happy)] Mouth (jaw open, smile): Opening the jaw only stretches the lip texture into a reddish smear. There is no visible mouth opening or interior, and the lower face looks blurred. (evidence: none)
- minor: [Render 9 (face controls: cross)] Brows and forehead (brows down): Pulling the brows down leaves stretched, streaky texture and a crease on the forehead above the inner brows. (evidence: none)
- minor: [Render 12 (glasses, three-quarter side)] Glasses frame: The frame is a flat, straight bar. At three-quarter view the far lens hangs in the air beyond the nose instead of sitting on the far eye, and the near temple arm goes into the hair above the ear rather than resting on it. (evidence: none)
- minor: [Render 4 (front, neutral white) and Render 1 (three quarter, as painted)] Front hair lock at hairline: The shortened front swoop ends in a slightly ragged, notched edge where it meets the forehead. A small droplet-like blob of hair sits on the skin in the painted three-quarter view. (evidence: Source photo 2 (front, full figure))
- minor: [Render 3 (front, as painted) and Render 7 (rear, as painted)] Hair style: The hair is broad swept clumps with pointed tips rather than the sheet's tight round curls. The owner accepts this as the approved v5 look, but it still reads differently from the reference. (evidence: Source photo 1 (Back 180, Overhead))

**Gemini** (gemini-3.8-flash): fix first, 6/10. Milo v5 captures the face shape, hair silhouette, and clothing styling well, but cannot pass due to a prominent dark texture smear on the forehead, heavily over-sculpted muscular legs that conflict with the young child reference, and tank top mesh tearing/webbing in the Cheer armpit deformation.
- major: [RENDER 10] Tank top / right armpit: During the Cheer pose, the tank top mesh around the character's right underarm stretches into a sharp, floating triangular web/spike away from the torso due to poor weight painting. (evidence: SOURCE PHOTO 1)
- major: [RENDER 3] Forehead texture: A dark brown smudge/texture blemish remains on the character's right forehead directly above the eyebrow, looking like a dirty baking artifact. (evidence: SOURCE PHOTO 2)
- major: [RENDER 4] Legs and knees: The legs are sculpted with defined, mature muscular anatomy (prominent quadriceps separation, teardrop vastus medialis, sharp patella, and defined calves) rather than the smooth, soft, rounded limbs of the child reference. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 9] Face morphs (happy): The shape key labeled 'happy (jaw open, smile, brows up)' does not open the jaw; the mouth remains firmly closed as a surface line. (evidence: SOURCE PHOTO 2)
- minor: [RENDER 9] Left eyeball morph: In the 'look left and up' expression, the character's left pupil/iris deforms into an irregular, pinched oval rather than retaining a spherical/circular rotation. (evidence: SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): ready, 10/10. The model matches the source sheet in all key aspects: proportions, face, hair, and clothing. The rig fixes are effective—arm and shoulder deformation in the Cheer move is clean, and the glasses now sit correctly on the face. Face controls work as shown. No visible geometry or rigging issues. Ready for release.

