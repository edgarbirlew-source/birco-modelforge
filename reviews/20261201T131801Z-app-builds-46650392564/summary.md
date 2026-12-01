# Release review: Claude, Gemini and OpenAI

2026-12-01T13:18:37.895Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Office Workstation Pod | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Office Workstation Pod (`job-20261201T125307Z-73b73c`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The pod layout of four L-shaped desks with cross privacy panels is right, but the model is not library-ready. Noisy speckled surfaces, inconsistent and lumpy legs, an odd textured slab under one desk and a missing cable spine all need fixing. Proper fabric, laminate and aluminium materials are also needed to meet the photorealistic brief.
- major: Floor slab under the front quadrant: A dark slab sits under only one of the four desks. It is covered in random white speckle noise rather than a clean texture, and it does not read as a cable spine or as anything intentional.
- major: Desktops, desk edges and legs (all views): Scattered black speckle and pitting artifacts on the white and aluminium surfaces, especially along the desk edges and leg tubes. The surfaces look scanned or noisy rather than clean laminate and metal.
- major: Central legs and supports (front, side and rear views): The central support legs are asymmetric and inconsistent. In the front view a single trapezoid loop leg sits off-centre, the rear view shows a differently placed loop, and the side view shows a T-foot. The leg tubes are lumpy and uneven.
- minor: Desk-to-panel junction at the centre (front and rear views): The desktops and frame merge into a blobby, melted mass where they meet the central panel post, with no clean joints.
- major: Cable spine: No distinct cable spine or cable tray is visible along the panel bases.
- major: Materials overall: The materials are flat grey and white shading. There is no visible fabric weave on the panels, no laminate finish and no brushed aluminium, so they are not photorealistic as requested.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset resembles a photogrammetry scan with significant geometric warping, rounded structural joints, and messy surface textures unsuitable for clean architectural visualization.
- major: frame and legs: warped, asymmetrical, and melted geometry
- major: desktops: uneven surfaces and lumpy edges
- minor: base: undefined noisy textured slab beneath center structure
- major: materials: lacks clean hard-surface shading and realistic material separation

**OpenAI** (gpt-4.1): fix first, 5/10. The model's overall form and layout are correct for a four-person office pod, but the surfaces and materials are not photorealistic. The rough, noisy textures and imprecise edges make it unsuitable for high-quality office scenery. Please refine the materials for smoothness and realism, and sharpen all edges and transitions.
- major: all desk surfaces and frame: Surface appears rough, noisy, and uneven, with visible speckling and artifacts instead of smooth laminate and metal. This breaks the photorealistic intent.
- major: panel edges and corners: Edges are lumpy and not crisp, giving an unfinished look.
- major: material transitions: Junctions between panels and desk surfaces are not clean; there is visible blending or artifacting.
- major: desk legs and supports: Legs and supports look blobby and lack the sharp, defined edges expected of aluminum extrusions.
