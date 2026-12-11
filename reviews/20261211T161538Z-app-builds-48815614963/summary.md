# Release review: Claude, Gemini and OpenAI

2026-12-11T16:16:09.554Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Tawny Griffin | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Tawny Griffin (`job-20261211T153848Z-853d2f`)

File sha256: 38a522fd2ddb7847fac6578939a0fbbf3e694c4592c8fe515adf28174cd6714e

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The griffin reads clearly and has every requested part: eagle head, beak, folded wings, lion body and tufted tail. However, the back between the wings is torn open with a visible hole, and the wing-to-body joins are ragged. Close the back, clean up the wing seams and edge texture fringes, then resubmit.
- major: [1. RENDER 1: three quarter] back between wing roots: Large open hole/gap in the top of the back showing dark interior with ragged, torn-looking edges; the mesh is not closed here. (evidence: none)
- major: [4. RENDER 4: rear] wing roots meeting the back and hips: Wings join the body along a ragged split seam with jagged, frayed edges and dark gaps between the wing underside and the flank. (evidence: none)
- minor: [1. RENDER 1: three quarter] neck/chest feathers near shoulder: Feather texture shows patchy, stretched or smeared areas and small dark speckles where the wing overlaps the chest. (evidence: none)
- minor: [2. RENDER 2: front] head/eyes: Eyes read as soft, low-detail slits with blurry texture and do not reach a photorealistic look. (evidence: none)
- minor: [4. RENDER 4: rear] wing trailing edges: Bright light fringes and ragged fragments along the wing edges and underside, like leftover texture seams. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model has solid overall anatomy and plumage modeling, but suffers from broken topology and open gaps on the upper back.
- major: [RENDER 1, RENDER 4] dorsal wing attachment: Severe mesh tearing and open cavity along the spine (evidence: Visible jagged gap and unstitched interior along the upper back where wings connect)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the intended griffin design well, with appropriate anatomy and a convincing blend of eagle and lion features. However, there are major visible holes and gaps at the wing joints on the back, which need to be fixed for library release. Once the mesh is closed and seamless in these areas, the model will be much improved.
- major: [RENDER 1: three quarter, as painted] upper back/shoulders: Visible hole or gap in the mesh where the wings meet the back, breaking the surface continuity. (evidence: RENDER 1: three quarter, as painted)
- major: [RENDER 4: rear, as painted] upper back/shoulders: Obvious seam and gap where the wings attach to the back, with visible holes through the model. (evidence: RENDER 4: rear, as painted)
