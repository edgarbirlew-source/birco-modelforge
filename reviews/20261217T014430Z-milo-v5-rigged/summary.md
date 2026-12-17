# Release review: Claude, Gemini and OpenAI

2026-12-17T01:45:17.440Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, 1.28 m, in layers | fix first, 6/10 | ready, 8/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, 1.28 m, in layers (`milo_v5_rigged`)

File sha256: 5228cdb5f27e1df9a6a3c6cdd37f8a276152a7280ef625dba3efdf46bbb650aa

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted, RENDER 5: detail: face, front, close, RENDER 6: detail: face, three-quarter, close, RENDER 7: detail: back of the head and neck, RENDER 8: detail: hands, arms and tank top

**Claude** (claude-opus-5-5): fix first, 6/10. Body, clothes, hands, feet and overall proportions match the Milo sheet well, and the outfit layers sit cleanly with no tears visible in the rest pose. The removed forehead clump has left a crack-like mark on the forehead and a jagged, notched hairline, which needs repainting and smoothing before release. No Run-pose render was supplied, so I could not judge the claimed armpit and shoulder fixes in motion.
- major: [Render 5 (face, front, close) and Render 6 (face, three-quarter, close)] Forehead where the hair clump was removed: A thin crack-like line and faint brown/grey smudges remain on the forehead skin under the fringe, left over from the removed lock's texture. It reads as a scar or seam, not the clean forehead in the sheet. (evidence: Source photo 2 (front, full figure) and Source photo 1 (Front 0, Front-left 315): clean, evenly toned forehead)
- major: [Render 1 (three quarter) and Render 6 (face, three-quarter, close)] Hairline at the front-right parting: The hair edge over the forehead is hard and stair-stepped, with blocky notches where the clump was cut away. Skin-coloured texture also shows on the hair mass there, so the cut looks unfinished. (evidence: Source photo 1 (Front-right 45): soft, continuous curly hairline)
- minor: [Render 3 (side left), Render 4 (rear), Render 7 (back of head)] Hair shape: The hair is flat leaf-shaped clumps with several upturned horn-like spikes on the crown and sides. The sheet shows rounder, tight curls with no spikes. This is accepted as a known simplification, but the spikes change the silhouette. (evidence: Source photo 1 (Back 180, Right 90, Overhead): round mass of tight curls)
- minor: [Render 7 (back of the head and neck)] Hair texture: Dark muddy streaks and blotches are painted across the hair clumps, most strongly at the crown swirl and the nape. (evidence: Source photo 1 (Back 180): even brown curls)
- minor: [Render 5 (face, front, close)] Eyes: The eye whites have a dark, slightly ragged outline on their inner edges, a little noisier than the clean cartoon eyes in the sheet. (evidence: Source photo 2 (front, full figure))

**Gemini** (gemini-3.8-flash): ready, 8/10. The model matches the Milo master profile exceptionally well in proportions, facial anatomy, hair volume, and clothing styling. Minor cleanup is needed on the forehead texture to remove the residual shadow line from the deleted hair clump, along with smoothing the jagged trim on the tank top collar, but there are no major defects or broken geometry preventing game release.
- minor: [Render 5, Render 6] Forehead texture: Residual dark shadow/streak artifact on the skin texture above the right eyebrow where the hair lock was removed (evidence: SOURCE PHOTO 1 and SOURCE PHOTO 2 (smooth, clean forehead skin without baked dark streaks))
- minor: [Render 5, Render 6] Hair mesh underside: Dark, unlit or glitched polygon cluster under the front hair curl directly above the forehead edit area (evidence: SOURCE PHOTO 1 and SOURCE PHOTO 2)
- minor: [Render 2, Render 4] Tank top hems: Slightly jagged and frayed edges along the collar and armhole trim (evidence: SOURCE PHOTO 1 (smooth, clean hem lines on tank top))

**OpenAI** (gpt-4.1): ready, 9/10. The model matches the stylised proportions, face, hair, and clothing of the Milo master profile very well. All major features are present and correctly placed, and the rig changes and part splits are not visually apparent in these renders. Only minor stylisation differences in hair and shorts detail are noted, but they do not affect the overall match or readiness for release.
- minor: [RENDER 3: three quarter, as painted] hair (front, above left eyebrow): The hair mass above the left eyebrow is slightly less defined and rounder than in the source, where a more pronounced curl is visible. This is a minor stylisation difference, not a major mismatch. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: Front-right 45)
- minor: [RENDER 2: front, as painted] shorts (crotch area): The seam and fold detail in the shorts' crotch area is less pronounced and slightly smoother than in the source, where a sharper crease is visible. This is a minor stylisation difference. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
