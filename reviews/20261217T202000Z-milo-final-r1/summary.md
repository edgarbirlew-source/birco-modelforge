# Release review: Claude, Gemini and OpenAI

2026-12-17T20:20:47.389Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 final PREVIEW (review pending): blink, broad shoulders with arms up, real eyes, clean tank top, speech shapes | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | **needs correction** |

### Lifeucate / Milo v5 final PREVIEW (review pending): blink, broad shoulders with arms up, real eyes, clean tank top, speech shapes (`milo_v5_final`)

File sha256: bdc066b4a712f73177d46720b2549c1e56918c00ad8824dea2f671134d7394c7

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 11: detail: Cheer move, armpit and tank-top armhole, close (bound edge, , RENDER 12: detail: eyes, close: both lids fully closed (blink)

**Claude** (claude-opus-5-5): fix first, 4/10. In the rest pose Milo matches the sheet well (proportions, face, outfit, hands and feet), and the hair is the accepted v5 style. However, the closed eyelids still look like sunken flat discs with dark rings, and raising the arms in Cheer tears skin through the tank-top armholes, with gaps also visible at rest. Fix the lid shapes and the shoulder/armhole skinning before release.
- major: [14. RENDER 12 (eyes closed, blink)] Eyelids, both eyes: The closed lids read as flat skin-coloured discs sunk inside the sockets, not domed lids. Each is still ringed by a thick dark upper line, and a dark horizontal stripe runs across the lower part of each disc. The socket rim stays open and ragged, with light slivers at the outer corners. This is the dark ring the notes say was removed, and the eyes look like holes rather than shut eyes. (evidence: 1. SOURCE PHOTO 1 (Milo sheet, front: soft rounded eye area))
- major: [13. RENDER 11 (Cheer, armpit close)] Tank top armhole and shoulder: Jagged skin-coloured patches show through the top of the tank top at the shoulder. The armhole edge has folded into a sleeve-like cuff over the upper arm instead of a clean bound edge riding up with the arm. The shoulder skin and the shirt are tearing through each other. (evidence: 2. SOURCE PHOTO 2 (front: clean tank-top armholes))
- major: [11. RENDER 9 (Cheer, front)] Both shoulders / armholes: Torn skin-coloured fragments are visible on the shirt at both shoulders, especially his right. The tank top stretches into a T-shirt shape across the shoulders, so the armholes are no longer readable. (evidence: 2. SOURCE PHOTO 2 (front: tank top with clear armholes))
- major: [12. RENDER 10 (Cheer, back)] Shoulder blades / armholes: Ragged skin bits poke through the shirt at both rear armholes, and the back of the right shoulder shows a torn edge. (evidence: 1. SOURCE PHOTO 1 (Back 180 view))
- major: [7. RENDER 5 (side left, painted)] Armhole: A white sliver gap (a hole showing background) opens between the armhole edge and the shoulder. Orange-red patches show inside the armhole. (evidence: 1. SOURCE PHOTO 1 (Left 270 view))
- minor: [3. RENDER 1 / 9. RENDER 7 (three quarter / rear, painted)] Armhole edges at rest: Orange skin patches and white specks are stuck on the tank top along the armholes even in the rest pose. (evidence: 2. SOURCE PHOTO 2)
- minor: [5. RENDER 3 (front, painted)] Cheeks / ears: Scattered dark pixel specks (stray freckle-like dots) appear by the ears and cheeks, which the sheet's clean skin does not have. (evidence: 2. SOURCE PHOTO 2)
- minor: [5. RENDER 3 (front, painted)] Irises: The irises have a grey-blue outer ring, while the sheet shows warm brown eyes. (evidence: 2. SOURCE PHOTO 2)
- minor: [7. RENDER 5 / 9. RENDER 7] Shorts hem: A dark, fringed edge runs along the shorts hem. (evidence: 1. SOURCE PHOTO 1)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model has critical rigging and geometry issues: the eyelids fail to close properly during blinking, leaving gaping holes in the face; the tank top straps excessively float off the body in neutral pose; and raising the arms causes the clothing mesh around the armpits to tear and break.
- major: [RENDER 12] eyelids / eyes: During the blink shape, the eyelids fail to close, leaving wide open hollow apertures with jagged interior edges exposing empty head cavity instead of meeting smoothly. (evidence: SOURCE PHOTO 1 (Front 0 and detail views showing closed/formed eye geometry))
- major: [RENDER 9, 11] tank top / armpits: In the Cheer pose with arms raised, the tank top mesh tears severely around the armholes and armpits, displaying jagged, broken edges and non-manifold holes. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1, 5, 6, 7] tank top straps / armholes: The armholes and shoulder straps of the tank top excessively float away from the torso and shoulders, creating large unnatural gaps where interior empty space is visible. (evidence: SOURCE PHOTO 1 (Front-right 45, Right 90, Back-left 225))
- minor: [RENDER 9, 10] shoulders / torso: Raising the arms severely pinches the deltoid and collarbone areas, distorting the torso silhouette unnaturally into sharp angles. (evidence: SOURCE PHOTO 1)

**OpenAI** (gpt-4.1): fix first, 6/10. The model matches the intended look and proportions well in neutral poses, but there are major mesh and deformation issues in the Cheer pose: the tank top tears and floats at the shoulders, and the armpit/shoulder skin pinches and breaks. Eyelid closure also leaves visible holes. These must be fixed before release.
- major: [RENDER 9: detail: Cheer move, arms up in a V, front] tank top (shoulder/armhole area): Severe mesh tearing and visible holes where the tank top meets the shoulder/armpit when arms are raised; the shirt geometry breaks apart, exposing the inside and creating jagged, floating polygons. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows clean, intact tank top in all poses))
- major: [RENDER 9: detail: Cheer move, arms up in a V, front] shoulder/armpit skin: Shoulder/armpit skin is visibly stretched and deformed, with unnatural pinching and tearing, rather than a smooth transition as described in the requirements. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows smooth, continuous skin in all poses))
- major: [RENDER 11: detail: Cheer move, armpit and tank-top armhole, close] tank top (armhole seam): Jagged, broken mesh and visible holes at the armhole seam; the tank top does not follow the arm cleanly and the seam is not intact. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows a continuous, bound edge on the tank top))
- major: [RENDER 12: detail: eyes, close: both lids fully closed (blink)] eyelids/eye sockets: Visible gaps and mesh overlap around the eyelids when closed; the eyelid geometry does not fully cover the eye sockets, leaving holes and jagged edges. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows clean, closed eyelids with no gaps or holes))
