# Release review: Claude, Gemini and OpenAI

2026-12-01T18:49:04.399Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Laboratory Island Bench | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Laboratory Island Bench (`job-20261201T182710Z-3fab92`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. All the requested parts are there and the proportions read correctly for a lab island bench. However, the whole model is covered in speckle noise, and the black top has large white blotches, so it does not deliver the clean epoxy and grey steel finish requested. Clean up the textures (and ideally sharpen the bottles, taps and handles) before adding it to the library.
- major: All surfaces (cabinets, shelf frame, faucet, top): Dense black and white speckle noise covers every surface in all views. It looks like a broken or noisy baked texture rather than clean powder-coated steel.
- major: Worktop surface, around the sink and behind the gas taps: Large irregular light-grey and white blotches are scattered across the black epoxy top (clearly visible in the three-quarter view). They read as texture or projection errors, not a uniform resin finish.
- minor: Reagent bottles on the left shelf bay: The bottles are blobby and partly fused together, with smeared pink and blue caps. They lack clean, distinct forms.
- minor: Gas taps and faucet handle: The yellow tap handles are lumpy, melted-looking shapes with colour bleeding onto the grey pipe. The faucet base is a bulbous blob in the side views.
- minor: Middle and right shelf bays: These bays hold only shallow flat trays with faint, smeared colour patches, so the reagent shelf looks sparse and unfinished compared with the left bay.
- minor: Cabinet handles and door/drawer edges: The pull handles and panel seams are soft and lumpy rather than crisp steel hardware. This reduces the photoreal steel look.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset exhibits extensive scan artifacts, resulting in blobby details, melted fixtures, and uneven surfaces that need clean hard-surface remodeling.
- major: reagent shelf and bottles: melted, distorted geometry with fused shapes
- major: faucet and gas taps: blobby, deformed shapes lacking crisp hard-surface definition
- minor: countertop: noisy surface geometry and texture speckling
- minor: cabinet handles: soft, uneven mesh edges typical of raw scan data

**OpenAI** (gpt-4.1): fix first, 4/10. The model captures the basic form and layout of a laboratory island bench, but the execution is far from photorealistic. Surfaces are noisy and lack realistic materials, and all details are overly simplified or lumpy. Significant improvements in texturing, material definition, and geometric sharpness are needed before this is ready for use.
- major: all surfaces: Heavy speckling/noise across all surfaces, making the model look dirty or poorly rendered rather than clean and realistic.
- major: countertop: Material does not convincingly represent black epoxy resin; it appears flat, noisy, and lacks realistic reflectivity or subtle texture.
- major: cabinet doors and handles: Cabinet doors and handles are overly simplified and lack detail, with visible faceting and no separation between doors or drawers.
- major: reagent shelf and bottles: Bottles on the shelf are low detail and appear fused or poorly separated, with indistinct shapes and colors.
- major: sink and faucet: Faucet and taps are lumpy and lack crisp definition; yellow coloring on taps is blotchy and unrealistic.
- major: general geometry: Edges are overly rounded and lack the sharpness expected in steel cabinetry and shelving; overall proportions are plausible but the execution is soft and imprecise.
