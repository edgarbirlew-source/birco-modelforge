# Release review: Claude, Gemini and OpenAI

2026-12-11T04:20:03.028Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Pallet Rack Bay | fix first, 4/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Pallet Rack Bay (`job-20261211T035608Z-74d539`)

File sha256: fc2da5b07549235da1945a349bad375d667c8e15fed4c76ad481b180281d5853

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The overall rack layout, with two bays, two pallet levels, end-frame bracing and loaded boxes, matches the brief. However, the surfaces are covered in heavy colour-speckle noise, the steel colours bleed onto the boxes, and the end-frame braces are visibly warped. Clean up the textures, straighten the bracing and remove the grey scan blobs before using it as a game prop.
- major: [2. RENDER 2: front (end frame) and 4. RENDER 4: rear (end frame)] All surfaces: uprights, braces, boxes, pallets: The texture is covered in heavy multicoloured speckle noise: blue, red, orange and white dots scattered over steel and cardboard alike. It reads as a raw point-cloud scan, not clean photorealistic materials. (evidence: none)
- major: [2. RENDER 2: front (end frame)] End-frame diagonal bracing, lower and middle cross: The diagonal braces are bent and kinked into S-curves where they meet, and they have uneven thickness. They do not look like straight steel members. (evidence: none)
- major: [1. RENDER 1: three quarter] Boxes and pallets, lower-left bay and lower-right bay: Blue and red patches from the steel texture have bled onto the cardboard boxes and pallet boards. (evidence: none)
- minor: [1. RENDER 1: three quarter and 3. RENDER 3: side left] Grey objects on top of the upper-level boxes: There are shapeless grey lumps: a blob on the right upper pallet and a ring-like object. They cannot be identified and look like scan debris. (evidence: none)
- minor: [1. RENDER 1: three quarter] Boxes and pallets throughout: Box edges are soft and melted, and the stacks are fused together. The pallets share the same flat cardboard brown as the boxes instead of reading as pine wood. (evidence: none)
- minor: [1. RENDER 1: three quarter] Beam connector blocks: The requested orange steel appears only as small red connector blocks. The beams are blue rather than the usual orange beams. (evidence: none)
- minor: [1. RENDER 1: three quarter] Upright and beam surfaces: The steel members are lumpy and blobby, with no crisp profiles or holes on the uprights. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset features structural modeling defects including broken rear bracing, distorted frame geometry, and noticeable texture projection errors.
- major: [front] frame bracing: disconnected and floating diagonal support beam (evidence: lower right section shows an incomplete, floating diagonal strut)
- major: [side left] side frame truss: warped and bent structural geometry (evidence: lower diagonal brace kinks abnormally at the intersection)
- minor: [three quarter] cargo boxes and pallets: texture projection bleeding (evidence: blue paint artifacts baked directly onto cardboard boxes and pallets)

**OpenAI** (gpt-4.1): ready, 8/10. The model clearly reads as a factory pallet rack bay with appropriate colors and materials. Minor scan smoothing and low-res textures are visible but do not impact its use as a scenery prop. No major defects are present; this is ready for release.
- minor: [RENDER 1: three quarter, as painted] boxes and pallets: Some surfaces appear slightly lumpy or uneven, especially on the boxes and pallets, indicating a smoothed scan rather than crisp geometry. (evidence: none)
- minor: [RENDER 2: front, as painted] box labels and details: Texture resolution is somewhat low, making box labels and details blurry and less readable. (evidence: none)
