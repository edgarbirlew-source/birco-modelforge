# Release review: Claude, Gemini and OpenAI

2026-12-01T19:14:16.039Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Laboratory Island Bench | fix first, 4/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Laboratory Island Bench (`job-20261201T182950Z-a24ab8`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout of the lab bench is right, with sink, faucet, reagent shelf and three cabinet bays. However, the whole model is covered in speckle noise, the top is grey rather than black epoxy, and the bottles on the shelf are a melted lump. Clean up the surface texture, give the top and cabinets proper materials, and remodel the bottles and gas taps before this goes into the library.
- major: All surfaces (cabinet side panels, worktop, shelf uprights): Heavy salt-and-pepper speckle noise of white and dark specks covers every surface. It is most obvious on the large end panels in the side views. The model looks dirty or badly baked rather than clean steel.
- major: Worktop surface: The top is mid-grey instead of black epoxy and has blotchy white smear artifacts across it, especially around the shelf uprights.
- major: Reagent shelf bottles: The bottles are fused into a lumpy, melted mass with no clear glass material. They read as figurines rather than distinct reagent bottles.
- minor: Gas taps / service fixtures: The gas taps are vague. There are only small blobs on the shelf crossbar, a couple of round knobs, and disc-like fixtures by the sink. None read convincingly as lab gas cocks.
- minor: Shelf uprights tops: The upright finials are bulbous and blobby, with soft, melted-looking bulges where the rails meet them.
- minor: Cabinet base / plinth: The bottom edge of the cabinets has a wavy, scalloped profile with bulbous feet. This looks organic rather than like a straight steel plinth or levelling feet.
- minor: Cabinet fronts: The door and drawer layout is inconsistent. The left and middle bays have a single drawer handle, while the right bay has two. Panel edges are soft and rounded.
- minor: Overall depth: In the side views the bench looks roughly square in section and the shelf sits near one edge. It does not read clearly as a double-sided island with a centred reagent shelf.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset resembles a noisy 3D scan with indistinct, melted fixtures and shelf accessories, failing photorealism requirements.
- major: reagent shelf: Shelf racks and reagent bottles are melted, distorted blobs lacking hard-surface definition.
- major: sink and plumbing fixtures: Faucet, sink rim, and taps exhibit severely warped, blobby geometry.
- major: overall surface and textures: Heavy speckled noise and scan/generation artifacts across all panels and surfaces.

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the general shape and layout of a laboratory island bench, but the materials and details are not photorealistic as required. The shelf, bottles, and faucet are especially under-detailed and stylized. Improve the realism of materials, add more detail to the fixtures and bottles, and refine the geometry for a more accurate and high-quality asset.
- major: countertop and cabinets: Materials are flat and lack the photorealistic qualities of black epoxy resin and steel; surfaces appear matte and undetailed.
- major: sink and faucet: Faucet and sink are very basic and lack realistic detail or metallic finish.
- major: reagent shelf and bottles: Bottles are extremely low detail and shelf structure is overly thick and stylized, not matching real lab equipment proportions.
- minor: cabinet doors and handles: Handles and doors are blocky and lack definition, with no visible seams or hardware detail.
- minor: overall surface quality: Surfaces are lumpy and faceted in places, especially on the shelf supports and legs.
