# Release review: Claude, Gemini and OpenAI

2026-12-01T15:36:14.836Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Daycare Cubby Bench | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Daycare Cubby Bench (`job-20261201T145903Z-8d21d5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The layout is right, with ten cubbies, coat hooks, a bench seat and rounded edges, so the basic form works. However, the see-through slots in the back panel, the faceted and blotchy textures inside the cubbies, the speckled side panels and the lumpy hooks keep it from passing as photorealistic birch plywood. Fix the back panel gaps, rebake or retexture the surfaces with a clean birch material, and remodel the hooks before release.
- major: Back panel behind bench (front and three-quarter views): Two long horizontal slots pass straight through the back panel just above the bench seat. The background shows through, so they read as holes or unintended gaps.
- major: Cubby interiors (upper and lower rows): Faceted, triangulated shading with blotchy grey and white patches on the cubby floors and walls. It looks like broken baked lighting or stretched texture rather than plywood.
- major: Side panels (both side views): Heavy white and dark speckle noise covers both side panels, especially the edges and the lower front area. It reads as a dirty or corrupted texture, not birch plywood, and the faint rectangular imprints show interior geometry ghosting through.
- major: Coat hooks (front view): Hooks are small, lumpy, dark blobs with irregular shapes. The rightmost hook looks doubled or malformed, and the hooks do not read as clean manufactured hardware.
- minor: Upper cubby dividers (three-quarter view, 4th cubby): One divider has a mismatched pale grey patch with dark specks that differs from the other dividers.
- minor: Bottom front rail / base: Mottled dark staining and rough, uneven texture along the bottom edge.
- minor: Overall proportions: The front view is roughly 1.66:1 width to height, against the requested 1.5 m × 1.2 m (1.25:1). The unit looks wider and lower than specified, and the base looks deeper relative to its height than the 0.4 m spec.
- minor: Plywood edges: No visible birch ply edge layering. The rounded edges have a uniform grey-beige plastic look.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model matches the intended cubby design but suffers from photogrammetry-like distortion, melted hardware details, and noisy, low-quality texturing.
- major: coat hooks: melted appearance and poorly defined geometry
- major: overall materials: noisy, blotchy texture baking and unrealistic wood appearance
- minor: outer edges: heavy white fringing and edge noise artifacts
- minor: back panel: irregular cutouts and low-definition divider geometry

**OpenAI** (gpt-4.1): fix first, 5/10. The model's overall shape and proportions are correct for a daycare cubby bench, but the textures and materials fall short of photorealism. The wood does not convincingly resemble birch plywood, and the coat hooks need clearer definition and proper material. Improve the texture work, especially the wood grain and edge wear, and refine the hooks for a more realistic result.
- major: all visible surfaces: Texture appears flat, noisy, and patchy, lacking the natural wood grain and finish expected of birch plywood. The wear/dirt pattern is repetitive and unrealistic, especially on the sides and edges.
- major: coat hooks: Hooks are not well defined; they look melted or blobby and lack metallic material or clear shape, reducing realism.
- major: edges and corners: Edge wear is excessive and uniformly distributed, which is not realistic for a daycare setting and detracts from the photorealism.
- minor: bench seat and cubby dividers: Surface shading is inconsistent, with some areas appearing unnaturally dark or washed out, breaking the illusion of depth and material.
