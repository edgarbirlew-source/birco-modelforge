# Release review: Claude, Gemini and OpenAI

2026-12-17T02:03:16.684Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, 1.28 m, in layers (`milo_v5_rigged`)

File sha256: 54550bfefdc1288cb0debf8ddcf4bc3eded18508e29744b5da1e604b0cfb5a84

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted, RENDER 5: detail: Run move, mid stride (rig check: face, shoulders, elbows), RENDER 6: detail: face, front, close, RENDER 7: detail: face, three-quarter, close, RENDER 8: detail: forehead and hairline, close (clump removed)

**Claude** (claude-opus-5-5): fix first, 6/10. Milo matches the master sheet well in proportions, face, clothes, hands and feet. The Run pose shows clean shoulders and no face warp. However, a thin stray sliver of geometry sticks out from the forearm mid-stride, which must be fixed before release. The hairline seam, the brow ends and a couple of small dark specks are minor clean-ups.
- major: [7. RENDER 5: Run move, mid stride] front (left) forearm / chest area: A thin grey sliver or plane sticks out horizontally from the forearm near the elbow, past the chest and well beyond the body. It reads as stray or badly weighted geometry being dragged out in the Run pose. (evidence: 1. SOURCE PHOTO 1: Milo master profile sheet (clean arms in all views))
- minor: [10. RENDER 8: forehead and hairline, close] hairline where the clump was removed: The centre hairline ends in a hard cut edge over a paler skin patch. A small dark notch or smear remains at the right of the parting, so the hair does not blend into the scalp the way it does elsewhere. (evidence: 2. SOURCE PHOTO 2: front, full figure)
- minor: [4. RENDER 2: front, as painted] forehead, upper right near hairline: A small dark spot is visible on the forehead skin under the hair. (evidence: 2. SOURCE PHOTO 2: front, full figure)
- minor: [10. RENDER 8: forehead and hairline, close] eyebrows: The brows are flat painted bars with blunt, squared-off ends and a slightly jagged edge. The sheet shows thick, softly tapered brows. (evidence: 2. SOURCE PHOTO 2: front, full figure)
- minor: [8. RENDER 6: face, front, close] hair top: Horn-like spiky tips stick up on the crown, while the sheet has rounded tight curls. This is noted as an accepted simplification but reads spikier than the reference. (evidence: 1. SOURCE PHOTO 1: Front 0 and Overhead views)
- minor: [3. RENDER 1: three quarter, as painted] right ear: A small dark speck sits on the ear skin. (evidence: 2. SOURCE PHOTO 2: front, full figure)

**Gemini** (gemini-3.8-flash): fix first, 6/10. The model generally captures the character likeness and styling well, but the run animation displays a major rigging artifact where a stray edge or unweighted vertex pierces horizontally out from behind the chest. Minor cleanup is also required on the tank top trim and shorts hem.
- major: [detail: Run move (RENDER 5)] chest / upper arm: A thin horizontal polygon spike or stray vertex artifact extends backward through the air behind the chest and raised arm during the run animation. (evidence: SOURCE PHOTO 1 (all dynamic views))
- minor: [rear (RENDER 4)] shorts hem: Orange/yellow texture bleeding or geometry poke-through is visible along the lower rim of the shorts leg hem. (evidence: SOURCE PHOTO 1 (Back 180))
- minor: [three quarter and rear (RENDER 1, 4)] tank top armholes and straps: Rough, jagged white fringing and unfinished polygon edges are visible along the tank top armhole borders. (evidence: SOURCE PHOTO 1 (Front-right 45, Back-right 135))
- minor: [front and three quarter (RENDER 1, 2)] legs / knees: Knees and calves feature overly defined, angular muscular anatomy rather than the smooth, soft cylindrical forms seen on the character sheet. (evidence: SOURCE PHOTO 2 (front full figure))

**OpenAI** (gpt-4.1): ready, 9/10. The model matches the reference sheet very well in all major aspects: proportions, face, hair, and outfit. The rig appears to deform cleanly in the Run pose, and the hair clump fix is successful with only a minor smoothing artifact visible at extreme close-up. This is ready for release.
- minor: [RENDER 8: detail: forehead and hairline, close (clump removed)] hairline and forehead: There is a very faint, slightly faceted transition where the removed hair clump was tucked in, visible only at extreme close-up. It is not a hole or crack, but a minor smoothing artifact. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
