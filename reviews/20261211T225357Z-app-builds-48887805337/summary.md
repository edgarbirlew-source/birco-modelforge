# Release review: Claude, Gemini and OpenAI

2026-12-11T22:54:41.805Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Castle Gatehouse | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Castle Gatehouse (`job-20261211T222044Z-404fed`)

File sha256: d9d0c04ba689a3c612b2d8adb8b39449f4ad10ed9ee522024632a0bf83560bd2

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real gatehouse or a labelled reference image for shape and details)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The castle styling, crenellations and gate-face textures are appealing, but the model does not match the brief: the towers are not round and the gate is closed rather than raised. It also appears rotated 90° so the gate faces sideways, and a stray hook-shaped piece sticks out of one side. Fix the orientation, the tower shape and the gate, remove the stray piece, and clean up the speckled and holed parapet and side textures before resubmitting.
- major: [3. RENDER 3: side left] wooden gate: The brief asks for a raised gate. The model has a closed double door down to the ground, with no raised gate or portcullis and no open passage. (evidence: none)
- major: [1. RENDER 1: three quarter] both towers: The towers are boxy rounded-rectangle blocks with flat sides, not the round towers the brief asks for. (evidence: none)
- major: [2. RENDER 2: front / 3. RENDER 3: side left] whole model orientation: The view labelled 'front' shows a blank tower flank, and the view labelled 'side left' shows the gate face. The gate faces a side axis instead of the front, so the model appears rotated 90° about Y. (evidence: none)
- major: [2. RENDER 2: front (right edge, mid height) and 4. RENDER 4: rear (left edge, mi] stray curved piece: A small hook-shaped fragment sticks out past the wall silhouette at mid height. It does not correspond to any visible feature on the gate face and looks like loose or stray geometry. (evidence: none)
- minor: [1. RENDER 1: three quarter] inner parapet walls of both towers: There are scattered black specks and dark patches on the inner merlon faces, consistent with small holes or broken texture. The tower interiors and the centre walkway are also an untextured dark cavity. (evidence: none)
- minor: [2. RENDER 2: front and 4. RENDER 4: rear] tower outer side walls: The texture is smeared into horizontal streaks with no stone coursing, and noisy light and dark speckle covers it. It is much lower quality than the gate face. (evidence: none)
- minor: [4. RENDER 4: rear] rear facade: No true rear of the gatehouse is visible. The rear and front views show the same blank tower flank, so the back of the central wall and gate passage cannot be checked. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset matches the intended gatehouse design but suffers from broken interior walkway geometry and noisy, artifacted crenellation edges.
- major: [RENDER 1] upper walkway / battlements interior: Broken geometry and missing polygons create visible interior holes. (evidence: Jagged, missing geometry and black unrendered voids inside the upper towers and rear wall.)
- minor: [all renders] crenellations and corbels: Severe mesh noise and fragmented silhouette along upper trim. (evidence: Speckled black artifacts and ragged edges contouring the crenels and merlons.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model is clearly a castle gatehouse and the main forms are readable, but there are major texture artifacts on the tops and a lack of reference images makes it impossible to confirm the accuracy of the rear and overall proportions. Please provide source photos or a labelled reference, and address the texture issues for approval.
- major: [RENDER 1: three quarter] Top surfaces of towers and wall: Noticeable black speckling and texture artifacts on the tops of the towers and wall, which detracts from realism and suggests a texture or shading issue. (evidence: RENDER 1: three quarter)
- minor: [RENDER 3: side left] Left side wall: Texture appears overly uniform and flat, with visible speckling artifacts, reducing the believability of weathered limestone. (evidence: RENDER 3: side left)
- major: [RENDER 4: rear] Rear wall: Rear is completely featureless and flat, which may be correct if not visible in use, but without a reference image or photo, this cannot be confirmed as accurate. (evidence: none)
- missing reference: Source photos of the real gatehouse or a labelled reference image for shape and details
