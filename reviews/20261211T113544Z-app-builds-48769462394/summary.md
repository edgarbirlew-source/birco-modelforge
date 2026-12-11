# Release review: Claude, Gemini and OpenAI

2026-12-11T11:36:22.026Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Roman Chariot | ready, 7/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** (technical gate failed; visual review still ran) |

### Roman Chariot (`job-20261211T110521Z-61b1ab`)

File sha256: 6eb0a64c4d9b7723a16b283cd1f825ad85c0a16f8becf80c2480023443d7b0fb

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real chariot or reference images for historical accuracy)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): ready, 7/10. The model is a coherent, intact two-wheeled painted-wood vehicle with a box body and hitch pole. No floating parts or holes are visible. Some texture noise, a smeared patch on the side panel, and a dark undercarriage are worth cleaning up, and the closed-back body leans toward a cart rather than a classic Roman chariot.
- minor: [1. RENDER 1: three quarter] left side panel of the box, beside the white rope loop: A jagged white-and-dark smear looks like torn or misprojected texture rather than painted wear. (evidence: none)
- minor: [1. RENDER 1: three quarter] right wheel rim: Scattered dark speckle dots across the rim look like texture noise rather than wood grain or wear. (evidence: none)
- minor: [3. RENDER 3: side left] underside of the box between the wheels: A large flat black area with little detail looks like baked shadow or missing texture under the body. (evidence: none)
- minor: [4. RENDER 4: rear] rear of the driver's box: The rear is a fully closed panel and the tall end sits away from the pole. A Roman chariot usually has a high front breastwork and an open back for the driver to step in, so this reads more like a cart. (evidence: none)
- minor: [2. RENDER 2: front] leather straps at the pole tip: The hanging straps are thick, blobby and leg-like, with soft, poorly defined edges. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset displays characteristic photogrammetry softening with melted fittings, underside geometry artifacts, and an unconventional fully closed rear.
- major: [render 1] chassis underside: Jagged mesh artifacts and scan noise visible beneath the carriage body. (evidence: Dark, irregular geometry protruding below the main frame.)
- minor: [render 4] driver box: Enclosed rear wall restricts driver entry for a standing chariot. (evidence: Solid paneled wall completely closes off the back.)
- minor: [render 2] hitch pole and harness: Melted, low-detail geometry on pole attachments and hanging straps. (evidence: Blobby, asymmetrical shapes at the yoke and pole tip.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model is recognizable as a Roman chariot and has a generally correct silhouette, but it lacks photorealistic detail and historical accuracy in its materials, decorations, and construction. The absence of source photos makes it impossible to verify the model's fidelity to a real artifact. Please provide reference images or photos of the intended real-world chariot, and consider adding more construction and material detail for a truly photorealistic asset.
- major: [RENDER 1: three quarter, as painted] Driver's box interior: Interior appears overly simplified and lacks detail such as footrests, rein guides, or any evidence of wear or construction typical of ancient chariots. (evidence: none)
- major: [RENDER 2: front, as painted] Front panel and decorations: Front panel design and painted motifs look stylized and not convincingly photorealistic or historically accurate for an ancient Roman chariot. (evidence: none)
- minor: [RENDER 3: side left, as painted] Wheel and axle connection: Wheel hub and axle connection appear slightly blocky and lack the fine detail or metallic definition expected for bronze/wood construction. (evidence: none)
- major: [RENDER 4: rear, as painted] Rear construction: Rear structure is very plain and does not show any joinery, fastenings, or leather strapping that would be expected on a real chariot. (evidence: none)
- missing reference: Source photos of the real chariot or reference images for historical accuracy
