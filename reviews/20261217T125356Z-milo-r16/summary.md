# Release review: Claude, Gemini and OpenAI

2026-12-17T12:54:34.367Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 arms PREVIEW (review pending): palms forward, bent elbows, clean tank top, Climb move | fix first, 5/10 | fix first, 6/10 | fix first, 7/10 | **needs correction** |

### Lifeucate / Milo v5 arms PREVIEW (review pending): palms forward, bent elbows, clean tank top, Climb move (`milo_v5_arms`)

File sha256: 39fab186e9d4dc205d6624c6cdb17b3e908a2392eb8a415803e3b35648779aa2

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, armpit and tank-top armhole, close (bound edge, , RENDER 10: detail: Climb move, one hand reaching high, other knee up, RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: tank top armhole and neckline binding at rest, close

**Claude** (claude-opus-5-5): fix first, 5/10. At rest Milo matches the profile sheet well: proportions, face, outfit, hands and feet all read correctly, and the Climb pose deforms cleanly. In the Cheer move the tank top armholes still tear, and skin smears and pokes through the shirt on both sides. That is exactly the armpit defect this version was meant to fix, so the garment and liner weighting need fixing before release.
- major: [Render 9 (detail: Cheer move, armpit and tank-top armhole, close)] Tank top armholes and armpits on both sides: With the arms raised, jagged skin-coloured patches poke through and smear across the shirt around both armholes. The bound edge is torn into ragged shapes, and the skin liner or body skin shows through the garment. This is the same armpit smear Edgar reported, still present and now worse in the raised pose. (evidence: Source photo 1 (Milo master profile sheet, 10 views): the armholes are clean bound edges with no skin showing through)
- major: [Render 11 (detail: Cheer move, arms up, back)] Right armhole and back of the tank top: Skin-tone smearing and a ragged, broken armhole edge are visible on the raised arm's side. The shirt edge does not follow the shoulder cleanly. (evidence: Source photo 1 (Milo master profile sheet, Back 180 and Back-right 135 views))
- minor: [Render 12 (detail: tank top armhole and neckline binding at rest, close)] Front of the left armhole: At rest there is a small notch where skin shows through or the binding separates at the front of the armhole. (evidence: Source photo 1 (Milo master profile sheet, Front-right 45 view))
- minor: [Render 2 (three quarter, neutral white, shape check)] Hair, front right: One lock near the forehead ends in a small chipped or broken tip with a ragged edge. (evidence: Source photo 2 (Milo master profile sheet, front full figure))

**Gemini** (gemini-3.8-flash): fix first, 6/10. The base character proportions, face sculpting, and textures closely match the master profile sheet. However, the tank top strap visibly floats off the shoulder at rest, and raising the arms in the Cheer pose reveals severe texture stretching and jagged deformation in the armpit.
- major: [RENDER 9] Right armpit and tank top armhole seam: Severe texture stretching, smearing, and jagged mesh tearing under the armpit when the arm is raised in the Cheer pose (evidence: SOURCE PHOTO 1)
- major: [RENDER 12] Right shoulder strap of tank top: Tank top strap is floating noticeably above the shoulder skin, creating a visible gap and hole through which the background is visible (evidence: SOURCE PHOTO 2)
- minor: [RENDER 11] Back armhole binding: Ragged edges and clipping along the inner armhole trim near the latissimus/scapula when arms are raised (evidence: SOURCE PHOTO 1)

**OpenAI** (gpt-4.1): fix first, 7/10. The model matches the source sheet well in overall proportions, face, hair, and outfit, and the new rig fixes are clear in the shoulder and arm movement. However, there is a major issue with mesh tearing and deformation inside the armpit when the arms are raised, which needs to be fixed before release. The tank top should have a clean, smooth bound edge and the skin should not collapse or overlap in these poses.
- major: [RENDER 9: detail: Cheer move, armpit and tank-top armhole, close] armpit and tank top armhole (inside): Severe mesh tearing or geometry collapse is visible inside the armpit when the arm is raised, with jagged, stretched, and overlapping polygons. This is not present in the source sheet and breaks the clean look of the tank top and body. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm)
- major: [RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin)] armpit and tank top armhole (inside, back view): Visible tearing and stretching of the mesh inside the armpit and along the tank top armhole when arms are raised, causing unnatural deformation. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm)
