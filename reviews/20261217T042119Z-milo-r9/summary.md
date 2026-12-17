# Release review: Claude, Gemini and OpenAI

2026-12-17T04:22:09.625Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers | ready, 8/10 | ready, 8/10 | ready, 10/10 | **passed** |

### Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers (`milo_v5_face`)

File sha256: 4ad0e25a9924fd8f62cbd05e2508e791312c00455343b578d206a10733cf1408

Gate: **passed**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: face controls: neutral, look left and up, look right and dow, RENDER 10: detail: Cheer move, arms up, front (arm twist check), RENDER 11: detail: Cheer move, arms up, back (shoulders), RENDER 12: detail: glasses and sunglasses as the Workbench dress room fits them

**Claude** (claude-opus-5-5): ready, 8/10. Milo v5 matches the master profile well: proportions, face, tank top, shorts, hands and feet all read correctly. The Cheer arms now form a clean wide V with no armpit webbing, and the glasses sit on the eyes. The remaining issues are small: pointed hair tips on the crown, a subtle jaw-open shape and the glasses temples crossing the ears. None of them blocks release.
- minor: [RENDER 5/6: side left] hair crown: Several hair clumps on top of the head end in small sharp upward points that read like little horns in profile. The sheet shows soft rounded curls there. This is part of the approved v5 lock style, but these tips are the most noticeable spot. (evidence: SOURCE PHOTO 1: Right 90 / Left 270)
- minor: [RENDER 3: front, as painted] hair over forehead: The fringe sits higher and leaves more forehead bare than the sheet, where curls fall onto the forehead. This is consistent with the owner-approved lock shortening. (evidence: SOURCE PHOTO 2: front, full figure)
- minor: [RENDER 9: face controls, happy (jaw open)] mouth opening: The jaw-open shape only shows as a slightly thicker dark lip line, so the open mouth barely reads at game distance. (evidence: none)
- minor: [RENDER 12: glasses, lower left] glasses temple arm: The temple arm runs straight across the outer face of the ear instead of tucking behind it. (evidence: none)
- minor: [RENDER 2/4: neutral white] tank top hem and shorts hem: Thin crease lines show where the clothing layers meet the body. They are clean and not gaps, but they are slightly visible in the white shape check. (evidence: none)

**Gemini** (gemini-3.8-flash): ready, 8/10. The model faithfully captures Milo's stylized cartoon aesthetic. The rig fixes resolve the previous armpit webbing during cheer poses, the glasses attach cleanly to the face anchors, and the facial blendshapes function properly without mesh tearing. Only minor texture bake smudges on the forehead and slightly overly defined knee musculature remain, but nothing blocks release.
- minor: [RENDER 3, RENDER 12] Forehead texture: Faint dark smudge/bake artifact remains on the upper forehead near the hairline above the right eyebrow. (evidence: SOURCE PHOTO 2 shows smooth, clear skin across the entire forehead.)
- minor: [RENDER 3, RENDER 4] Leg musculature / knees: Thighs and knees exhibit sculpted muscular definition (vastus medialis and patella tendon ridges) that reads slightly too defined and adult compared to the soft, rounded child anatomy. (evidence: SOURCE PHOTO 1 (Front 0) shows smooth, softly curved tubular legs without sharp muscular cuts.)
- minor: [RENDER 4, RENDER 8] Clothing hems: Slight visible seam line where the layered tank top bottom hem and shorts cuffs sit over the underlying body mesh. (evidence: SOURCE PHOTO 1 shows clean, continuous fabric hems flush with the body.)

**OpenAI** (gpt-4.1): ready, 10/10. This model is a strong match to the Milo master profile sheet in all views. The proportions, face, hair, and clothing are accurate to the reference, and the rig fixes (arm and shoulder deformation, glasses placement, face controls) are implemented cleanly. No floating parts, holes, or major mismatches are visible. Ready for release.

