# Release review: Claude, Gemini and OpenAI

2026-12-17T02:08:59.537Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, 1.28 m, in layers | fix first, 5/10 | fix first, 6/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, 1.28 m, in layers (`milo_v5_rigged`)

File sha256: 8c7479fdec0c0050c1347e2b47be3aece43f5216f1ead2496de297227cef9eea

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted, RENDER 5: detail: Run move, mid stride (rig check: face, shoulders, elbows), RENDER 6: detail: face, front, close, RENDER 7: detail: face, three-quarter, close, RENDER 8: detail: forehead and hairline, close (clump removed)

**Claude** (claude-opus-5-5): fix first, 5/10. Body, clothes, hands, feet and scale match the Milo sheet well, and the Run pose deforms cleanly at the face, shoulders and elbows. However, the front hair clump now ends in a visibly chopped edge over the forehead. The hair as a whole reads as spiky swept locks instead of the sheet's tight round curls. Fix the clump edge and rework the hair toward the curly silhouette before release.
- major: [10 (RENDER 8, forehead and hairline close)] Front-centre hair clump above the forehead: The lock that was tucked up ends in a blunt, flat-chopped edge with a dark underside, sitting just above the forehead. It reads as a cut or torn piece of geometry rather than a hair tip blending into the mass. (evidence: 2 (SOURCE PHOTO 2, front full figure))
- major: [3 (RENDER 1, three quarter) and 6 (RENDER 4, rear)] Hair overall: The hair is broad swept, leaf-like clumps with horn-like upturned spikes on top and at the sides. The sheet shows dense, rounded tight curls, especially from the back and overhead, so the silhouette and character of the hair read clearly different. (evidence: 1 (SOURCE PHOTO 1, Back 180 / Overhead / Right 90))
- minor: [3 (RENDER 1, three quarter)] Hairline at front top: A pale skin-coloured notch shows through the hair mass where the tucked clump meets the hair, like a small gap. (evidence: none)
- minor: [10 (RENDER 8, forehead and hairline close)] Eyebrows and brow texture: The eyebrows are flat painted rectangles with ragged, blocky ends. There is also a faint lighter texture band and patch around the left brow. The sheet's brows are soft, tapered arches. (evidence: 2 (SOURCE PHOTO 2, front full figure))
- minor: [8 (RENDER 6, face front close)] Eyes: The irises are reddish-black with heavy black rims, where the sheet shows warm brown irises with softer lashes. (evidence: 2 (SOURCE PHOTO 2, front full figure))
- minor: [3 (RENDER 1, three quarter)] Ear / side of head: There is a stray dark speck on the cheek just behind the ear. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 6/10. The rig and overall character form are well-captured, but the front hair curl above the forehead shows an abrupt, flatly sliced polygonal edge where the lock was edited, along with residual seam lines across the forehead.
- major: [RENDER 8] front hair curl / fringe: The modified central hair lock has an unnatural, flat chopped-off polygonal edge at the bottom instead of tapering naturally or blending smoothly into the hair mass. (evidence: SOURCE PHOTO 2)
- minor: [RENDER 8] forehead skin: A faint horizontal seam/ridge artifact is still visible running across the forehead above the eyebrows. (evidence: SOURCE PHOTO 2)
- minor: [RENDER 4] shorts bottom hem (viewer right leg): Bright yellow/orange jagged rim artifact is visible along the inner edge of the shorts hem against the leg. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 2] tank top shoulder straps: Edges of the tank top straps show rough, frayed alpha fringe rather than a clean hemmed border. (evidence: SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): ready, 9/10. The model matches the reference well in all major aspects: proportions, face, hair, and clothing are accurate to the master profile. The rig appears to deform cleanly in the Run pose, and the hair clump fix is successful, with only a very minor surface transition visible on close inspection. No major issues found—this is ready for release.
- minor: [RENDER 8: detail: forehead and hairline, close (clump removed)] hairline (forehead): There is a faint, slightly faceted transition where the removed hair clump was tucked in, visible as a subtle line and some shading difference above the left eyebrow. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm)
