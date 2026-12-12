# Release review: Claude, Gemini and OpenAI

2026-12-12T08:35:21.700Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Futuristic Cargo Hauler | fix first, 5/10 | fix first, 5/10 | ready, 8/10 | **needs correction** (technical gate failed; visual review still ran) |

### Futuristic Cargo Hauler (`job-20261212T080940Z-dedf34`)

File sha256: f882a4dbf58a686a250a8ef28570e3277286c4a811457c2564eda50d0f2cce18

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall design delivers the brief: six wheels, a box bed and a faceted cab with a clean futuristic silhouette. However, the texture has visible speckle noise, most clearly on the rear box panel and the rear underbody. The details are soft overall. Clean up the noisy textures and sharpen the wheels and bumper areas before this goes into the library.
- major: [4. RENDER 4: rear] Rear face of the box bed: Black and white pixel speckle noise is scattered across the lower half of the rear panel, like baked capture noise, instead of clean painted metal. (evidence: none)
- major: [4. RENDER 4: rear] Rear bumper, under-chassis and tyres: Heavy dark speckling and smeared, noisy texture on the rear bumper, axle area and tyre sidewalls. Underbody shapes are mushy and indistinct. (evidence: none)
- minor: [2. RENDER 2: front] Front bumper, grille and tyres: Dark speckle noise appears on the bumper and both front tyres. The grille is a blurry dark patch rather than defined geometry. (evidence: none)
- minor: [2. RENDER 2: front] Cab windshield/roof: The front glass reads as an opaque flat blue-grey panel, with little glass-like reflection or transparency, which weakens the 'glass cab' requirement. (evidence: none)
- minor: [1. RENDER 1: three quarter] Wheels and hubs: Tyre tread and hub rims are soft and blurry, lacking crisp edges. The surfaces look lumpy rather than machined. (evidence: none)
- minor: [3. RENDER 3: side left] Box bed sides: The large box side panels are completely flat and featureless. For a hero racing-game vehicle this reads as unfinished, though it is acceptable as a design choice. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model matches the basic brief but exhibits soft, melted surface details and baked texture artifacts unsuitable for a clean game vehicle asset.
- minor: [RENDER 4] cargo box rear: Lacks door seams, hardware, or access mechanism, showing flat noisy texturing. (evidence: Featureless rear panel with mottled surface artifacts.)
- minor: [RENDER 1] cab glazing: Windows are painted-on textures rather than distinct glass surfaces. (evidence: Opaque panels with baked-in highlights.)
- major: [all views] overall asset: Soft, indistinct edge definition and baked texture smearing typical of photogrammetry or generative capture. (evidence: Wavy panel edges and uneven texture resolution across the chassis and wheels.)

**OpenAI** (gpt-4.1): ready, 8/10. The model clearly reads as a futuristic cargo hauler with six wheels, a boxy cargo bed, and a glass cab. The proportions and design are consistent across all views, and there are no visible defects, floating parts, or major surface issues. The paint and material choices fit a stylized racing game aesthetic. This asset is ready for release.

