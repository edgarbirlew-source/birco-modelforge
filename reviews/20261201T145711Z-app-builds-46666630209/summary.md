# Release review: Claude, Gemini and OpenAI

2026-12-01T14:57:56.924Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Classroom Teacher Wall | fix first, 4/10 | fix first, 2/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Classroom Teacher Wall (`job-20261201T142345Z-d24f49`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout and proportions match the brief: a tall wall with a whiteboard and tackboards over a full-width cabinet run. However, the speckled noise on the side faces, the melted-looking handles and the wavy cabinet fronts make it look like a rough generated mesh rather than photorealistic furniture. Clean up the geometry and the side texturing, and add a whiteboard frame, a marker tray and cork texture, before adding it to the library.
- major: Left and right side faces (both side views): Both end panels are covered in dense white speckle noise over the grey and tan colours, which looks like z-fighting or a broken texture rather than a material.
- major: Cabinet door handles: The handles are blobby, melted-looking lumps with uneven orange-brown smears instead of clean metal pulls, and each one is shaped slightly differently.
- major: Cabinet front profile (side views): The upper front edge, drawer rail and door faces have a wavy, irregular silhouette with bumps, not crisp flat melamine panels.
- minor: Base / toe kick: The bottom of the cabinets flares forward into a thin lip instead of a recessed toe kick, and the bottom edge is lumpy.
- minor: Whiteboard: The whiteboard is a soft grey slab with blurred edges and no visible frame or marker tray, and its surface is slightly uneven.
- minor: Countertop and whiteboard lower edge: Small orange specks are scattered across the white countertop and along the base of the whiteboard, like texture bleed.
- minor: Tackboard panels: The panels are flat tan with no cork grain, so they do not read as photorealistic cork.
- minor: Drawer pulls / upper rail: The slot pulls on the upper rail are soft and rounded, and they are unevenly spaced against the door divisions.

**Gemini** (gemini-3.8-flash): fix first, 2/10. The model resembles an AI-generated bas-relief sculpture rather than an architectural 3D asset for classroom furnishing. It requires a complete remodel using proper modular components, crisp planar geometry, and realistic materials.
- major: overall geometry: The entire model is constructed as a continuous, blobby 2.5D extrusion with rounded, melted edges rather than assembled modular furniture with sharp, realistic joinery.
- major: cabinet doors and drawers: Cabinet seams, doors, and drawer pulls are deformed bas-relief impressions fused directly into the front surface rather than separate, functional parts.
- major: materials and textures: Materials lack realistic detail; the tackboard lacks cork texture, surfaces show heavy digital noise artifacts, and material boundaries are soft and bleeding across geometry.
- major: profile and depth: Side profiles reveal unnatural warping, irregular contours, and an extruded slab appearance lacking standard cabinet kickplates, flat worktops, or structural depth.

**OpenAI** (gpt-4.1): fix first, 5/10. The overall form and layout are correct for a classroom teacher wall, but the model lacks photorealistic materials and sharpness in details. The surfaces are too smooth and rounded, and the textures do not convincingly represent melamine or cork. Please improve material realism, add surface detail, and sharpen the geometry for a more accurate and usable asset.
- major: all surfaces: Surfaces appear overly smooth and plastic-like, lacking realistic material detail for melamine and cork; the cork panels do not have a believable texture.
- major: cabinet doors and handles: Handles and door seams are very soft and lack definition, making them look melted or stylized rather than real.
- major: edges and corners: All edges and corners are excessively rounded, which is not accurate for typical classroom cabinetry and wall panels.
- major: textures: There is a visible lack of fine detail and surface variation, especially on the whiteboard and tackboard areas.
