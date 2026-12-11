# Release review: Claude, Gemini and OpenAI

2026-12-11T10:09:51.676Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Cast-Iron Power Loom | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Cast-Iron Power Loom (`job-20261211T094238Z-ad6437`)

File sha256: 21db5d25c2246433c8988f59f4e68c65d1f096e6dd900e40d82e4b9daf594671

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall loom silhouette, frames, flywheels and rollers are convincing for a period scenery prop. The treadle linkage under the loom is broken, melted geometry, and the cloth sheet has a ragged, unattached top edge, so both need rebuilding or cleanup. The speckle and white texture noise should also be cleaned up, and the front orientation checked.
- major: [3. RENDER 3: side left, as painted (also 2. RENDER 2 front and 4. RENDER 4 rear)] treadle / pick linkage under the loom between the side frames: Thin, wavy, partly disconnected rods with blobby white lumps. They look melted and broken rather than like solid iron levers, and they are not clearly attached to the frame or the treadle base. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted] partly woven cloth sheet: The cloth is a single thin sheet with a ragged, torn top edge. It ends in mid-air short of the reed instead of joining the warp and fell line, and its bottom edge has a jagged gap at the right side. (evidence: none)
- minor: [1. RENDER 1 and 3. RENDER 3] heddle cords and reed/warp area: The heddle straps and the warp behind the reed are smeared white texture blobs with noisy speckle, with no legible reed dents or warp threads. (evidence: none)
- minor: [2. RENDER 2: front and 4. RENDER 4: rear] cast-iron frame surfaces: White and light speckle noise is scattered across the dark painted iron, and the parts inside the upper frame window show bright white smears. (evidence: none)
- minor: [4. RENDER 4: rear, as painted] gear/cam cluster at the centre crossbar: The mechanism is fused into lumpy, undefined shapes with no readable gear teeth or linkages. (evidence: none)
- minor: [2. RENDER 2: front, as painted] model orientation: The view labelled front shows the loom's narrow end, while the weaver's cloth side appears in the view labelled side left. The model's front axis appears to be rotated 90 degrees. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model captures the general silhouette of a 19th-century cast-iron power loom, but suffers from broken parts: the cloth sheet ends abruptly in mid-air instead of wrapping onto the take-up roll, and the bottom treadle rods are severely mangled and fragmented.
- major: [three quarter and front] woven cloth / cloth take-up roll: floating cloth sheet with unfinished open edge disconnected from roller (evidence: the woven cloth extends forward and drops down as a thin floating sheet with a raw severed bottom edge, completely detached from the take-up roller behind it)
- major: [front, side left, and rear] treadle linkages / lower mechanism: broken, melted, and floating geometry (evidence: the vertical rods and treadle assembly under the loom are fragmented, twisted, and disconnected, resembling poorly cleaned scan artifacts)
- minor: [front and three quarter] heddle harness cords: melted and noisy geometry (evidence: the white vertical suspension cords connecting the overhead motion to the heddles are blobby, noisy, and distorted)

**OpenAI** (gpt-4.1): ready, 8/10. The model is instantly recognizable as a mid-19th-century power loom and fits well as a historical scenery prop. Materials and overall form are convincing for the intended use. Minor softness in the cloth and some lower mechanism details are noted, but these do not detract from its readiness for release.
- minor: [RENDER 2: front, as painted] cloth roll and woven cloth: The transition between the woven cloth and the roll is slightly lumpy and lacks the crispness of real fabric tension, making it appear a bit soft and less realistic. (evidence: none)
- minor: [RENDER 3: side left, as painted] lower mechanism and pedal area: Some geometry in the lower mechanism appears a bit blobby and indistinct, lacking the sharpness expected of cast-iron and steel parts, which could affect realism in close-up views. (evidence: none)
