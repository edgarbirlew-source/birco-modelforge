# Release review: Claude, Gemini and OpenAI

2026-12-17T03:08:17.565Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers | fix first, 5/10 | fix first, 6/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers (`milo_v5_face`)

File sha256: 8a2b395df48c10aea6c716abaff36634856bf4118061799ed4e232f19a77707d

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted, RENDER 5: detail: Cheer move, arms up, front (arm twist check), RENDER 6: detail: face controls: neutral, blink, eyes look left and up, wink, , RENDER 7: detail: glasses and sunglasses as the Workbench dress room fits them, RENDER 8: detail: Run move, mid stride (rig check: face, shoulders, elbows)

**Claude** (claude-opus-5-5): fix first, 5/10. Body, outfit, proportions, Run deformation and the glasses fitting all look good and match the Milo sheet. The new face controls are not ready: blink and wink show a flat skin disc pasted over the eyes, and the happy (jaw open) and cross (frown, brows down) shapes barely change the face. Fix the eyelid shapes and the jaw, smile, frown and brow shapes, then resubmit.
- major: [8 (Render 6: face controls, blink and wink)] Eyelids: Blink and wink do not close a sculpted lid. A flat, semi-transparent skin-coloured disc is pasted over each eye, with the dark lash line showing through near the bottom. It reads as a sticker or patch, not a closed eye. (evidence: none)
- major: [8 (Render 6: face controls, happy)] Jaw and mouth: 'Happy (jaw open, smile, brows up)' looks almost the same as neutral. The mouth stays closed, the jaw does not open and the brows barely rise. (evidence: none)
- major: [8 (Render 6: face controls, cross)] Brows and mouth: 'Cross (brows down, frown)' still shows the neutral smile with almost no brow change. The frown and brow-down shapes give no readable expression. (evidence: none)
- minor: [8 (Render 6: face controls, look left and up)] Eyes: In the look left and up pose, the eye on the image right is squashed and smeared, with stretched iris and eyelid texture, instead of the eyeball turning cleanly. (evidence: none)
- minor: [7 (Render 5: Cheer, arms up)] Shoulders and armpits, tank top straps: With the arms raised, the tank top's shoulder straps are no longer visible and the top ends in a flat band. The armpit on the image left shows a sharp pinched notch where the arm meets the torso. (evidence: 1 (Source photo 1: front 0, straps over the shoulders))
- minor: [4 (Render 2: front) and 3 (Render 1: three-quarter)] Forehead hairline: A small dark smudge sits at the centre of the hairline, and a pale spike pokes out of the hairline in the three-quarter view, where the shortened lock ends. (evidence: 2 (Source photo 2: clean forehead))
- minor: [3, 5, 6 (Renders 1, 3, 4)] Hair: The hair is swept, tipped locks rather than the sheet's tight round curls. This is the declared, owner-approved v5 simplification, but it still reads differently from the reference, especially from the back and side. (evidence: 1 (Source photo 1: back 180, right 90))

**Gemini** (gemini-3.8-flash): fix first, 6/10. The base static model matches the character profile well in proportions, hair styling, and textures. However, the rig and deformation controls have critical issues: the cheer pose causes severe mesh webbing under the armpit, and several facial morph targets (jaw open, frown) fail to deform the mouth correctly while the eye look target severely distorts the circular pupil geometry.
- major: [RENDER 5 (Cheer move)] Right armpit and tank top: Severe mesh stretching and webbing artifact between the upper arm and torso/ribcage when arms are raised. (evidence: SOURCE PHOTO 1 (Front 0 and Front-right 45 showing clean arm/torso separation))
- major: [RENDER 6 (face controls)] Mouth and jaw blendshapes: The facial blendshapes fail to actuate properly: 'happy (jaw open, smile, brows up)' shows no open jaw or mouth cavity, and 'cross (brows down, frown)' retains a smiling mouth instead of frowning. (evidence: RENDER 6 labels indicating expected shapes)
- minor: [RENDER 6 (face controls)] Eyeballs / pupil deformation: In 'look left and up', the iris and pupil deform and warp into pinched oval shapes rather than rotating as a rigid circular eyeball. (evidence: SOURCE PHOTO 1 & 2 (circular pupils/irises))
- minor: [RENDER 7 (glasses side)] Glasses temple arms: The temple arms project horizontally straight back and float high above the ears without properly seating or hooking behind the ear anatomy. (evidence: SOURCE PHOTO 1 (Right 90 view showing ear placement))

**OpenAI** (gpt-4.1): ready, 10/10. This version of Milo is cleanly modelled and matches the approved v5 look and proportions from the master profile sheet. The rig fixes are effective: arms deform naturally in Cheer, the glasses now sit correctly, and the face controls work as shown. No visible geometry, proportion, or deformation issues remain. Ready for release.

