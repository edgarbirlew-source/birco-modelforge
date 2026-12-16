# Release review: Claude, Gemini and OpenAI

2026-12-16T12:56:20.909Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Milo base body v5 (tank top and spandex shorts) (rebuilt) | fix first, 4/10 | fix first, 4/10 | ready, 9/10 | **needs correction** |
| Milo base body v5 (tank top and spandex shorts) (rebuilt) | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Milo base body v5 (tank top and spandex shorts) (rebuilt) (`job-20261216T121144Z-2c80fa`)

File sha256: b63753b0fc5131713e7789f5e63d25193ebf43c7c8575e9764ff8b4c272758bd

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: The marked reference image showing the circle around the stray hair clump to be removed; Renders of the previous Milo base body v5 before the edit, to confirm the curls, hairline, face and body are unchanged; Gemini: missing reference: Original reference sheet for full-body character proportions)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. We cannot verify that the circled stray clump was removed, because the marked reference and the pre-edit renders were not supplied. Pointed stray hair spikes are still visible on the crown, and the nape hairline is ragged with speckle artefacts. Clean up these hair defects and the texture specks on the skin and tank top, then resubmit with the circled reference.
- major: [1. RENDER 1: three quarter and 3. RENDER 3: side left] Top-right crown of the hair: Several pointed, horn-like hair spikes stick out of the curl mass near the top of the head. They read as stray clumps, possibly the one that was meant to be removed or leftovers of it. (evidence: none)
- major: [3. RENDER 3: side left and 4. RENDER 4: rear] Hair edge at the nape and behind the ears: The lower hair boundary breaks into ragged dark and bright speckles and fragments where hair meets the neck, rather than a clean edge. (evidence: none)
- minor: [4. RENDER 4: rear and 2. RENDER 2: front] Arms and back of the legs: Dark hair-coloured texture specks are scattered on the skin of the forearms and the back of the right calf. (evidence: none)
- minor: [1. RENDER 1: three quarter] Left shoulder strap of the tank top: There is a smeared, bright, torn-looking patch with a reddish fleck at the top of the strap. (evidence: none)
- minor: [1. RENDER 1: three quarter] Hair surface near the front-right curls: Bright orange and white pixel specks show on the dark hair, which suggests a texture bleed. (evidence: none)
- minor: [1. RENDER 1: three quarter] Left armpit area: A small jagged texture artefact is visible at the armhole of the tank top. (evidence: none)
- minor: [2. RENDER 2: front and 3. RENDER 3: side left] Arms: The arms taper to pointed stubs with no hands. This may be the original base design, but it cannot be confirmed without the previous version. (evidence: none)
- missing reference: The marked reference image showing the circle around the stray hair clump to be removed; Renders of the previous Milo base body v5 before the edit, to confirm the curls, hairline, face and body are unchanged

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model has incomplete extremities with missing hands and lower legs, alongside stray hair geometry and border texture artifacts.
- major: [all] arms: Missing lower arms and hands (evidence: Arms taper into unfinished sharp points near the waist)
- major: [all] legs: Truncated limbs (evidence: Legs terminate abruptly mid-calf with flat bases)
- minor: [Render 1, 3, 4] hair: Unwanted mesh protrusion (evidence: Spike-shaped hair clump projecting off the upper rear scalp)
- minor: [Render 1, 2, 4] torso and arms: Edge and texture noise (evidence: Dark boundary artifacts along inner arms, armpits, and hair perimeter)
- missing reference: Original reference sheet for full-body character proportions

**OpenAI** (gpt-4.1): ready, 9/10. The model is clean, stylized, and matches the intended look for Milo with the main hair, face, and body features preserved. Only a very minor roughness is visible on the hair where the stray clump was likely removed, but this does not affect usability. No major defects are present; the asset is ready for release.
- minor: [RENDER 1: three quarter, as painted] hair (top/front): A small, slightly lumpy or rough patch is visible on the upper hair, possibly where the stray clump was removed, but it does not disrupt the overall silhouette or style. (evidence: none)

### Milo base body v5 (tank top and spandex shorts) (rebuilt) (`job-20261216T121146Z-147dfa`)

File sha256: 613a7af5de634926d08828e9d7b1a3c43e82d3b76626f8b88ba43b0073cb81c3

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: The marked-up image showing the circle around the stray hair clump to be removed; Renders or the previous version of Milo before this edit, to confirm the main curls, face and body were left unchanged; A view showing the feet, since all renders are cropped at the lower legs; Gemini: missing reference: source photos or concept art of Milo)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall character, face and clothing read well. However, pointed hair spikes remain on top of the head, and there are clear dark speckle artefacts on the tank top side and inner legs. Without the circled reference image we cannot confirm the right clump was removed, so please supply it and clean up the speckles and spikes before release.
- major: [1. RENDER 1: three quarter] Right side of the tank top, below the armpit: A cluster of dark brown or black speckles, like hair-texture fragments, sits on the white fabric. (evidence: none)
- major: [1. RENDER 1: three quarter] Inner thigh and knee area between the legs, below the shorts hem: Dark speckles and lighter skin-coloured patches break up the leg surface, a texture or geometry artefact. (evidence: none)
- major: [3. RENDER 3: side left] Top front of the hair, above the forehead: Two horn-like pointed spikes stick up from the curls, with a small light-coloured fragment beside them. These may be the stray clump that was supposed to be removed, or leftovers from it. (evidence: none)
- minor: [1. RENDER 1: three quarter] Top right of the hair: The same pointed spikes show here, along with small pale flecks on the hair surface. (evidence: none)
- minor: [3. RENDER 3: side left] Lower edge of the hair at the nape, and behind the ear: Ragged dark specks and broken fringe along the hairline edge, plus loose specks near the ear. (evidence: none)
- minor: [4. RENDER 4: rear] Left flank of the tank top and the left calf: Small dark speckle artefacts on the fabric and the skin. (evidence: none)
- minor: [2. RENDER 2: front] Arms: The arms end in tapered stumps with no hands. This may be intended for the base body but cannot be confirmed. (evidence: none)
- missing reference: The marked-up image showing the circle around the stray hair clump to be removed; Renders or the previous version of Milo before this edit, to confirm the main curls, face and body were left unchanged; A view showing the feet, since all renders are cropped at the lower legs

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has incomplete limbs missing hands and feet, along with stray hair geometry and texture artifacts along the torso seams.
- major: [all] arms: Missing forearms and hands (evidence: Arms taper into blunt stumps below the elbows)
- major: [all] legs: Missing lower legs and feet (evidence: Legs terminate abruptly just below the knees with flat or closed ends)
- minor: [Render 1, Render 3] hair: Unwanted protruding hair strand remains (evidence: Sharp, horn-shaped hair clump projecting from the upper front side of hair)
- minor: [Render 1, Render 2, Render 4] torso and legs: Texture noise and artifact speckles (evidence: Dark speckling along the side seams of the tank top and inner thighs)
- missing reference: source photos or concept art of Milo

**OpenAI** (gpt-4.1): fix first, 6/10. There are persistent black speckling and artifact issues along the side seams of the tank top, shorts, and lower legs in all views. These texture or mesh errors need to be corrected before the model can be accepted. The overall shape and style are good, but these visible defects are too prominent for release.
- major: [RENDER 1: three quarter, as painted] torso, shorts, and left side: Visible black speckling and artifacting along the left side of the torso and shorts, and on the left thigh, indicating texture or mesh errors. (evidence: RENDER 1: three quarter, as painted)
- major: [RENDER 2: front, as painted] torso and shorts (side seams): Black speckling/artifacts visible along the side seams of the tank top and shorts, and on the inner thighs. (evidence: RENDER 2: front, as painted)
- major: [RENDER 3: side left, as painted] torso and shorts (side seam): Black speckling/artifacts visible along the side seam and lower shorts area. (evidence: RENDER 3: side left, as painted)
- major: [RENDER 4: rear, as painted] legs (lower): Black speckling/artifacts visible on the lower legs and around the shorts hem. (evidence: RENDER 4: rear, as painted)
