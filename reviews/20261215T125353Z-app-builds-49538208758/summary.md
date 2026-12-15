# Release review: Claude, Gemini and OpenAI

2026-12-15T12:54:21.561Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Curly-Hair Girl | fix first, 1/10 | fix first, 3/10 | fix first, 3/10 | **needs correction** |

### Curly-Hair Girl (`job-20261215T121815Z-eaff31`)

File sha256: 72405438fd44732b7a95c94c7af6efbd8a733ee0d87e0816d54036c3bf9166ae

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 1/10. This file is a failed generation: it reconstructs a multi-view reference sheet as a flat, stacked collage of partial figures with the sheet's white frames and labels baked in. There is no single complete girl character in an A-pose standing on the ground. It needs to be regenerated from a single clean character image before it can be used in the racing game.
- major: [1. RENDER 1: three quarter] Whole model: Instead of one unified character there are multiple fragmentary figures stacked vertically: a disembodied pair of legs and hips at top, two half-bodies with afro hair in the middle, and two more partial figures at the bottom. (evidence: none)
- major: [1. RENDER 1: three quarter] White frames with text labels: White rectangular sheet borders with blurred label text (reference-sheet UI) are baked into the geometry and slice through the figures. (evidence: none)
- major: [2. RENDER 2: front] Entire mesh depth: Model is essentially a flat slab; figures are cut in half along a vertical plane with the white board running through them, so there is no full 3D body. (evidence: none)
- major: [3. RENDER 3: side left] Top figure: Top figure is only legs and hips with no torso, arms or head; hands from another figure grip the white bar. (evidence: none)
- major: [3. RENDER 3: side left] Middle and lower figures: Faces and bodies are hidden or chopped by the frames; no visible friendly face, no A-pose, arms not at 35° outward. (evidence: none)
- major: [4. RENDER 4: rear] Lower figure: Lower figure is truncated and fused into the slab; feet float or stack on heads of figures below rather than standing on the ground. (evidence: none)
- minor: [1. RENDER 1: three quarter] Texture on frames and seams: Skin and hair colour smears and speckles bleed onto white frame edges and cut seams. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 3/10. Model consists of unassembled plastic kit parts on runners rather than a single unified character mesh in neutral A-pose.
- major: [all renders] entire model: mesh is broken into sprue frame components instead of an assembled unified character in A-pose (evidence: character limbs, torso, and head are disconnected and attached to white runners)
- major: [renders 1, 2, 4] lower sections: inverted and duplicate torso/head parts on runner frames (evidence: upside-down head and body sections mounted to runner structures)

**OpenAI** (gpt-4.1): fix first, 3/10. The model is missing both arms and hands, which are replaced by a white bar, making it incomplete for a character asset. Surfaces are lumpy and faceted, not smooth as required for a high-poly mesh. The hair lacks the required curl detail and volume, and the face is not clearly defined. Please address these major issues and provide source photos for accurate review.
- major: [RENDER 1: three quarter, as painted] Arms and hands: Both arms and hands are missing below the shoulders, replaced by a white bar held at the shoulders. (evidence: none)
- major: [RENDER 2: front, as painted] Arms and hands: Both arms and hands are missing below the shoulders, replaced by a white bar held at the shoulders. (evidence: none)
- major: [RENDER 3: side left, as painted] Arms and hands: Both arms and hands are missing below the shoulders, replaced by a white bar held at the shoulders. (evidence: none)
- major: [RENDER 4: rear, as painted] Arms and hands: Both arms and hands are missing below the shoulders, replaced by a white bar held at the shoulders. (evidence: none)
- major: [RENDER 1: three quarter, as painted] Surface quality (legs, torso, arms): Surfaces are visibly faceted and lumpy, not smooth as required for a high-poly subdivision mesh. (evidence: none)
- major: [RENDER 2: front, as painted] Surface quality (legs, torso, arms): Surfaces are visibly faceted and lumpy, not smooth as required for a high-poly subdivision mesh. (evidence: none)
- major: [RENDER 3: side left, as painted] Surface quality (legs, torso, arms): Surfaces are visibly faceted and lumpy, not smooth as required for a high-poly subdivision mesh. (evidence: none)
- major: [RENDER 4: rear, as painted] Surface quality (legs, torso, arms): Surfaces are visibly faceted and lumpy, not smooth as required for a high-poly subdivision mesh. (evidence: none)
- major: [RENDER 1: three quarter, as painted] Hair: Hair lacks distinct curl texture and volumetric detail; appears as a simple, lumpy mass. (evidence: none)
- major: [RENDER 2: front, as painted] Hair: Hair lacks distinct curl texture and volumetric detail; appears as a simple, lumpy mass. (evidence: none)
- major: [RENDER 3: side left, as painted] Hair: Hair lacks distinct curl texture and volumetric detail; appears as a simple, lumpy mass. (evidence: none)
- major: [RENDER 4: rear, as painted] Hair: Hair lacks distinct curl texture and volumetric detail; appears as a simple, lumpy mass. (evidence: none)
- major: [RENDER 2: front, as painted] Face: Facial features are not clearly visible or detailed; expression and eye detail are missing or indistinct. (evidence: none)
- missing reference: No source photos of the real subject were provided.
