# Release review: Claude, Gemini and OpenAI

2026-12-06T06:05:30.911Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Cohen v3 · basketball player (his face, new clean body) | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Cohen v3 · basketball player (his face, new clean body) (`cohen_player_v3`)

File sha256: a72121b457adc6b1d7dccb796923090be4a5515f1c8d963023e7e5e993b610d3

Gate: **needs correction** (OpenAI: missing reference: Close-up of the nape and neck join in natural light; Close-up of both ears, side on, in natural light; Clear side view of the shoes without obstruction)

Source photos sent: SOURCE PHOTO 1: owner photo 0 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 2: owner photo 1 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 3: owner photo 2 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 4: owner photo 3 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 5: owner photo 4 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 6: owner photo 5 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 7: owner photo 6 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 8: owner photo 7 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 9: owner photo 8 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 10: owner photo 9 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 11: owner photo 10 (kept with build 20261128T043857Z-956b19), SOURCE PHOTO 12: owner photo 11 (kept with build 20261128T043857Z-956b19)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: close-up: his left ear and the hair above it, side on, RENDER 10: detail: close-up: his right ear, jaw and the neck join, side on, RENDER 11: detail: close-up: back of the head, nape hairline and neck join, RENDER 12: detail: move: Cheer, both arms raised (shoulders and armpits)

**Claude** (claude-opus-5-5): fix first, 5/10. The face reads as Cohen and the body proportions are close to his slim build, but the body skin is a muddy brown that doesn't match his pale skin. The ears are still noisy scan geometry, and the neck join, crown lumps and cheek stipple artefact are visible. Raised arms also tear at the armpits, so fix the skin tone, ears, neck seam, head bumps and shoulder weights before release.
- major: [13. RENDER 1, 15. RENDER 3, 19. RENDER 7] Body skin tone: Arms, legs and neck are a flat muddy brown-tan, clearly darker and browner than Cohen's pale, pinkish skin. The brief says the body is matched to the face, but it reads as a different complexion. (evidence: 1. SOURCE PHOTO 1, 6. SOURCE PHOTO 6 (pale arms and legs))
- major: [16. RENDER 4, 14. RENDER 2, 18. RENDER 6] Ears: Both ears are still crunchy scan noise. In the white renders they show jagged, broken surfaces sticking out from the head, which contradicts the 'scan noise smoothed' brief. (evidence: 5. SOURCE PHOTO 5, 7. SOURCE PHOTO 7 (clean ear shape))
- minor: [21. RENDER 9] Left ear texture: The ear texture is smeared, with a hard vertical edge and a dark hole-like streak at the front of the ear. The rim looks frayed rather than solid. (evidence: 7. SOURCE PHOTO 7)
- major: [22. RENDER 10] Cheek/jaw texture: A dotted stipple pattern sits on the cheek in front of the ear, a visible texture artefact. There is also a faint vertical tone change down the neck where the new neck meets the face. (evidence: 5. SOURCE PHOTO 5 (clear skin))
- major: [16. RENDER 4, 14. RENDER 2] Neck join under jaw: There is a visible step/collar and a notch where the new neck meets the jaw rather than a smooth transition. The neck also reads long and tubular compared with his. (evidence: 5. SOURCE PHOTO 5)
- major: [20. RENDER 8, 23. RENDER 11] Back of head / crown: The crown has lumpy blobs and two small horn-like bumps on top of the hair mass. The back of the head is uneven rather than smoothly rounded. (evidence: 4. SOURCE PHOTO 4, 3. SOURCE PHOTO 3)
- minor: [15. RENDER 3, 17. RENDER 5] Hair: The hair is a short, darker bowl shape. His is longer, lighter blond, with a swept fringe and fuller volume on top and at the back. (evidence: 7. SOURCE PHOTO 7, 6. SOURCE PHOTO 6)
- major: [24. RENDER 12] Shoulders/armpits in Cheer: With the arms raised, the skin pulls into sharp creases at the armpits. Jagged jersey edges show where the arm emerges, the shoulders pinch narrow, and the arms look stuck onto the torso rather than clean. (evidence: none)
- minor: [13. RENDER 1, 15. RENDER 3, 19. RENDER 7] Sneakers and shorts hem: The painted sneakers are cloudy white blobs with fuzzy, hairy edges and no readable sole or laces. The shorts hem and jersey edges are also fuzzy rather than crisp. (evidence: none)
- minor: [14. RENDER 2, 16. RENDER 4] Hands: The fingers are fused into mitten-like lumps, and the knees are over-sculpted and lumpy for a slim kid. (evidence: 1. SOURCE PHOTO 1 (hands, knees))

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. The head graft leaves a prominent bulge and horizontal crease across the neck, the skin tone between the photorealistic head and flat muddy body does not match, and the ears still have rough scan noise on the rims. The shoes and jersey borders also look unfinished.
- major: [Render 4, Render 6] Neck: Unnatural horizontal bulging ridge and deep seam ringing the mid-neck where the head mesh was grafted onto the torso, creating an awkward ring around the throat. (evidence: Source Photo 5, Source Photo 8)
- major: [Render 1, Render 3, Render 5, Render 10] Neck and body skin: Severe skin tone and texture mismatch. The face features fair skin with photographic detail, whereas the neck, arms, and legs are flat, muddy dark tan with crude dithered paint transitions along the jawline. (evidence: Source Photo 1, Source Photo 5, Source Photo 8)
- major: [Render 2, Render 6, Render 9, Render 10] Ears: Ears retain jagged scan noise and lumpy photogrammetry crust along the helix rims and behind the lobes rather than clean, smoothed human ear anatomy. (evidence: Source Photo 3, Source Photo 6, Source Photo 8)
- minor: [Render 1, Render 3, Render 5, Render 7] Sneakers: Footwear appears as unfinished, untextured blobby white shapes with no sole separation, lace detail, or defined shoe structure. (evidence: Source Photo 1, Source Photo 2, Source Photo 8)
- minor: [Render 1, Render 3, Render 11, Render 12] Jersey: The jersey neckline and armholes lack modelled hems and rely on blurry, soft-edged red paint fading arbitrarily onto the skin. (evidence: Source Photo 1)
- minor: [Render 12] Armpits / shoulders: Noticeable mesh pinching and sharp webbing under the armpits when the arms are raised in the Cheer pose. (evidence: Source Photo 1)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures Cohen's face and general build, but the body and shoes are too generic and lack key details. The skin tone mismatch between the face and body is a major issue, and the shoes need more structure. Please refine the body proportions, improve the skin tone match, and add detail to the shoes before release.
- major: [RENDER 1: three quarter, as painted] shoes: Shoes are overly simplified, lumpy, and lack any detail or structure seen in the real shoes (laces, sole, shape). (evidence: SOURCE PHOTO 1: owner photo 0)
- major: [RENDER 3: front, as painted] arms and hands: Arms and hands are too simplified, with blocky fingers and lack of anatomical detail compared to the real subject. (evidence: SOURCE PHOTO 1: owner photo 0)
- minor: [RENDER 3: front, as painted] legs: Legs are overly smooth and lack the subtle anatomical definition and proportions seen in the real subject. (evidence: SOURCE PHOTO 1: owner photo 0)
- major: [RENDER 3: front, as painted] skin tone match: Skin tone on the body is darker and less natural than the face, leading to a visible mismatch. (evidence: SOURCE PHOTO 1: owner photo 0)
- minor: [RENDER 5: side left, as painted] neck join: The neck join is visible as a slight seam and the transition in skin tone is not fully smooth. (evidence: SOURCE PHOTO 8: owner photo 7)
- minor: [RENDER 9: detail: close-up: his left ear and the hair above it, side on] ear and hairline: Ear texture is blurry and lacks definition; hairline transition is abrupt and not as natural as in the photos. (evidence: SOURCE PHOTO 8: owner photo 7)
- minor: [RENDER 12: detail: move: Cheer, both arms raised (shoulders and armpits)] armpit and shoulder: Shoulder/armpit area is overly smooth and lacks anatomical detail, but no major deformation is visible. (evidence: SOURCE PHOTO 1: owner photo 0)
- minor: [RENDER 7: rear, as painted] hair nape transition: Hair at the nape fades too abruptly into the neck, lacking the soft transition seen in the photos. (evidence: SOURCE PHOTO 4: owner photo 3)
- missing reference: Close-up of the nape and neck join in natural light; Close-up of both ears, side on, in natural light; Clear side view of the shoes without obstruction
