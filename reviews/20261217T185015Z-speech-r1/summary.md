# Release review: Claude, Gemini and OpenAI

2026-12-17T18:51:05.907Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 with speech mouth shapes (visemes) for Say a line, face controls, 1.28 m, in layers | fix first, 6/10 | ready, 10/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5 with speech mouth shapes (visemes) for Say a line, face controls, 1.28 m, in layers (`milo_v5_speech`)

File sha256: cb88b4f26680f1fb0fd2ab2149054c5e8890810b6c161a75dceb47c052ce4c9c

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: the 15 speech mouth shapes (visemes) and a smile for compari, RENDER 10: detail: speech mouth shapes from three-quarter: rest, oh, oo, ee, m/, RENDER 11: detail: new single mouth controls at full strength: funnel, pucker, , RENDER 12: detail: Run move, mid stride (rig check: face, shoulders, elbows)

**Claude** (claude-opus-5-5): fix first, 6/10. The body, clothes, rest face and Run deformation all look clean and match the Milo sheet well, apart from the approved swept-lock hair. The new speech shapes are not ready: opening the jaw (aa and jaw open) creases one cheek in a torn-looking line, and the jaw-open pucker and funnel shapes show a stray orange blob and broken lip edges. Several visemes are also too close to the rest smile to read as distinct sounds.
- major: [Render 9 (aa: ah) and Render 11 (jaw open)] Left cheek beside the mouth corner (viewer's left): When the jaw opens, a hard diagonal crease or seam line runs from the mouth corner down towards the jaw on one side only. The cheek folds unevenly and the face looks torn rather than smoothly deformed. (evidence: Source photo 2 (front, full figure): smooth, symmetric cheeks)
- major: [Render 11 (jaw open + pucker, funnel)] Mouth interior and lips: A small orange-red blob shows in the centre of the mouth opening, and red lip fragments break up along the lip line in funnel. They read as interior geometry poking through or a texture smear, not a clean lip shape. (evidence: none)
- minor: [Render 9 (PP, TH, DD, kk, SS, nn, I)] Viseme shapes: Many of the speech shapes are almost identical to the rest smile. PP (m b p) does not close or press the lips any differently from rest, so lip-sync will read weakly. The ee and oh shapes only shift the smile line slightly. (evidence: none)
- minor: [Render 9 (U: oo) and Render 11 (pucker)] Mouth shape: Pucker and oo give a pinched W-shaped mouth with a dented upper lip rather than a rounded pursed mouth. It looks slightly broken from the front. (evidence: none)
- minor: [Render 1 / Render 5 (as painted)] Hair: The hair is large flat leaf-like clumps with pointed tips instead of the sheet's tight round curls. This is noted as the approved v5 look. (evidence: Source photo 1 (Back 180, Right 90): tight curly coils)
- minor: [Render 4 / Render 8 (neutral white)] Tank top hem and shorts leg hems: The layer edges show as thin hard seam lines where the top meets the shorts and where the shorts meet the thighs. They are acceptable for a layered outfit but slightly visible. (evidence: Source photo 1 (Front 0))

**Gemini** (gemini-3.8-flash): ready, 10/10. The model accurately reproduces the Milo character design from the master profile sheet. Proportions, anatomy, clothing, and stylised hair clumps align with the reference. Topology and deformation in the running pose are clean with no tearing at the shoulders or armpits, and the facial blendshapes/visemes deform smoothly.


**OpenAI** (gpt-4.1): ready, 10/10. The model matches the Milo master profile sheet in all key aspects: proportions, face, hair, hands, feet, and outfit. The new speech mouth shapes are cleanly integrated and the rig deforms well in the Run pose, with no visible geometry or weighting issues. No floating, missing, or broken parts are visible. This version is ready for release.

