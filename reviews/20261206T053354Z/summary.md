# Release review: Claude, Gemini and OpenAI

2026-12-06T05:34:51.450Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Cohen v3 · basketball player (his face, new clean body) | no answer (400) | fix first, 2/10 | fix first, 5/10 | **needs correction** |

### Cohen v3 · basketball player (his face, new clean body) (`cohen_player_v3`)

File sha256: 5aa41c68f75d3b4e20fef2f93a33ec571579f06bd2072279f786bd61c04df444

Gate: **needs correction** (Anthropic: unavailable (400); OpenAI: missing reference: Close-up of the left and right ears from the side in the source photos for direct comparison to renders 9 and 10; Clear close-up of the nape/hairline from the rear in the source photos for direct comparison to render 11)

Source photos sent: SOURCE PHOTO 1: owner photo 0 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 2: owner photo 1 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 3: owner photo 2 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 4: owner photo 3 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 5: owner photo 4 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 6: owner photo 5 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 7: owner photo 6 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 8: owner photo 7 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 9: owner photo 8 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 10: owner photo 9 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 11: owner photo 10 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 12: owner photo 11 (kept with build 20261128T043857Z-956b19)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: close-up: his left ear and the hair above it, side on, RENDER 10: detail: close-up: his right ear, jaw and the neck join, side on, RENDER 11: detail: close-up: back of the head, nape hairline and neck join, RENDER 12: detail: move: Cheer, both arms raised (shoulders and armpits)

**Claude**: no answer (400)

**Gemini** (gemini-3.8-flash): fix first, 2/10. The model cannot be approved. The Cheer pose exhibits severe weight-painting breakdown resulting in massive webbed armpit polygons. Furthermore, the head-to-neck connection exhibits a visible crease line with dark texture compression, the ears are distorted and broken, and the body skin tone does not match the face.
- major: [Render 12 (detail: move: Cheer)] armpits / torso mesh: Severe skinning and weight paint failure when arms are raised; massive webbed geometry stretching between the ribcage and upper arms. (evidence: SOURCE PHOTO 1)
- major: [Render 1, Render 3, Render 5, Render 10] neck join: Visible ring-shaped seam, deep indentation, and dark compressed texture artifacts where the head connects to the neck and torso. (evidence: SOURCE PHOTO 1, SOURCE PHOTO 5, SOURCE PHOTO 7)
- major: [Render 9, Render 10, Render 11] ears: Ears are heavily deformed, paper-thin, crumpled photogrammetry meshes with broken silhouettes and smeared projection textures. (evidence: SOURCE PHOTO 7, SOURCE PHOTO 8)
- major: [Render 1, Render 3, Render 5, Render 7] skin texture: Significant color mismatch between the head and body; the body has an overly saturated dark tan tone contrasting sharply with the pale facial skin tone. (evidence: SOURCE PHOTO 1, SOURCE PHOTO 5)
- minor: [Render 8, Render 11] cranium / back of head: Lumpy, irregular depressions and abnormal dents on the rear cranium and hair volume. (evidence: SOURCE PHOTO 3, SOURCE PHOTO 4)
- minor: [Render 1, Render 3, Render 12] jersey collar and armholes: Jersey borders have jagged, blurry alpha/vertex-painted edges rather than clean modeled hems or trim geometry. (evidence: SOURCE PHOTO 1)

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the right general proportions and reads as a kid in a basketball uniform, but there are several major issues: the neck join is lumpy, the ears are too large and stick out unnaturally, and the shoulders and arms are too mature for a 12-year-old. The skin texture is muddy and the face loses detail. The hairline and nape join are abrupt, and the shoes are too simple. The armpits deform badly in the cheer pose. These need fixing before release.
- major: [RENDER 1: three quarter, as painted] neck and jaw join: The neck-to-head join is visibly lumpy and unnatural, with a pronounced seam and shadow ring around the base of the neck. (evidence: SOURCE PHOTO 1: owner photo 0, SOURCE PHOTO 5: owner photo 4)
- major: [RENDER 3: front, as painted] ears: The ears are pushed out but appear overly large and stick out more than in the photos, reading as unnatural and distracting. (evidence: SOURCE PHOTO 1: owner photo 0, SOURCE PHOTO 6: owner photo 5)
- major: [RENDER 3: front, as painted] shoulders and arms: The shoulders are too broad and the arms too muscular for a slim 12-year-old boy, making the body look older and less childlike than in the source photos. (evidence: SOURCE PHOTO 1: owner photo 0, SOURCE PHOTO 10: owner photo 9)
- major: [RENDER 5: side left, as painted] head shape and hair: The back of the head is too rounded and bulbous compared to the flatter, more natural profile in the source photos. (evidence: SOURCE PHOTO 4: owner photo 3, SOURCE PHOTO 12: owner photo 11)
- major: [RENDER 7: rear, as painted] neck and hairline join: The hair-to-neck transition is abrupt and the nape hairline is not as soft or natural as in the photos; the seam is visible. (evidence: SOURCE PHOTO 4: owner photo 3, SOURCE PHOTO 12: owner photo 11)
- major: [RENDER 1: three quarter, as painted] skin texture and colour: The skin is muddy and blotchy, especially on the arms and neck, with visible speckling and mismatched tones. (evidence: SOURCE PHOTO 1: owner photo 0, SOURCE PHOTO 6: owner photo 5)
- minor: [RENDER 1: three quarter, as painted] shoes: The shoes are overly simplified, lumpy, and lack clear definition or detail, not matching the real shoes’ structure. (evidence: SOURCE PHOTO 1: owner photo 0, SOURCE PHOTO 2: owner photo 1)
- major: [RENDER 12: detail: move: Cheer, both arms raised] armpits and shoulder deformation: The armpit and shoulder area deforms with visible jagged edges and unnatural stretching when arms are raised. (evidence: none)
- major: [RENDER 3: front, as painted] face texture: Face texture is blurry and lacks detail, especially around the eyes and mouth, losing the likeness and expressiveness seen in the photos. (evidence: SOURCE PHOTO 1: owner photo 0, SOURCE PHOTO 6: owner photo 5)
- missing reference: Close-up of the left and right ears from the side in the source photos for direct comparison to renders 9 and 10; Clear close-up of the nape/hairline from the rear in the source photos for direct comparison to render 11
