# Release review: Claude, Gemini and OpenAI

2026-12-01T12:28:56.133Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Checkout Counter Lane | fix first, 5/10 | fix first, 3/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Checkout Counter Lane (`job-20261201T120004Z-adc86d`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall layout of a checkout lane is recognisable, with a conveyor, register, monitor and pole display. However, the impulse rack is malformed and noisy, there is no clear bagging area, and the requested laminate and stainless steel materials are missing. It needs rework on the rack, the bagging section and the materials before it goes into the library.
- major: Wire rack at register end: The rack geometry is lumpy and noisy, with broken and melted-looking wires and speckled texture artifacts. It reads as a wire basket or cart rather than a clean impulse merchandise rack.
- major: Overall materials: Everything is untextured grey or white. There is no laminate wood grain and no metallic stainless sheen, which fails the photorealistic laminate and stainless steel brief.
- major: Bagging area: There is no distinct bagging area or bagging shelf. The only candidate is the plain grey belt-end section beside the register.
- minor: Pull-out drawer / side tray (front and rear views): The light tray sticking out of the register base has heavy black speckle noise in its texture and hangs past the cabinet like an open cash drawer.
- minor: Base foot rails (front and rear views): The dark bars at floor level stick far out beyond the cabinet footprint on both sides and have blotchy, speckled texturing.
- minor: Surfaces throughout: Scattered black dot artifacts and slightly wobbly edges appear on the cabinet panels, register housing and pole display.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset resembles a low-quality 3D scan or AI mesh with heavily melted wire racks, warped POS equipment, and noisy, non-photorealistic materials. It requires substantial hard-surface retopology and proper PBR materials before it can be accepted.
- major: impulse rack / lower shelving unit: The wire racks and shelves are severely melted, deformed, and blobby with heavy geometric noise.
- major: register stand and monitor mount: The terminal screen, scanner, and support pole are warped, fused, and lack crisp hard-surface definition.
- major: materials and surfaces: Surfaces lack realistic stainless steel and laminate finishes, displaying noisy, baked-in artifacts and blotchy diffuse shading.
- minor: countertop and chassis edges: Edges throughout the structure appear soft, lumpy, and indistinct rather than manufactured retail fixtures.

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape and layout for a grocery checkout lane, but the materials and surface details fall short of photorealism. The impulse rack and some edges are especially rough and need refinement. Improve the materials to better mimic laminate and stainless steel, and add more small details for realism.
- major: all surfaces: Materials lack photorealistic qualities; surfaces appear flat and plastic-like rather than laminate or stainless steel, with little reflectivity or texture variation.
- major: impulse rack: Rack geometry is lumpy and uneven, with visible faceting and roughness that breaks the illusion of metal tubing.
- minor: monitor and register: Edges are overly rounded and lack detail, making them look toy-like rather than realistic equipment.
- minor: drawer area: Drawer and surrounding area have visible geometry artifacts and lack crispness, reducing realism.
- minor: overall model: There is a general lack of small details (buttons, seams, screws, branding) that are typical of real checkout counters.
