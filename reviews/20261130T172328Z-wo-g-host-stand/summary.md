# Release review: Claude, Gemini and OpenAI

2026-11-30T17:24:11.579Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Restaurant Host Stand | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Restaurant Host Stand (`job-20261130T102604Z-e76fe1`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall silhouette works as a podium-style host stand with an angled top and a menu slot. However, the top is open with a black void, the lamp is just a rod, the sides have no wood texture, the kick plate is not brass and the lower shelf is missing. Fix the geometry, add a proper lamp and shelf, and redo the materials before adding this to the library.
- major: Top writing surface / interior of upper box: The angled top is missing or open, so the upper box shows a hollow interior. A pure black rectangular void sits in the middle of it, which looks like missing geometry or a hole.
- major: Task lamp (rear-left corner of top): It reads as a bare T-shaped rod with a wooden crossbar, with no shade, head or bulb, so it does not look like a lamp. The rod also has a grey smeared texture.
- major: Side panels (both sides, full height): The sides are a flat, untextured brown with no walnut grain, which clashes with the grained front panel. This suggests missing or collapsed texture mapping.
- major: Upper panel faces (front upper panel and upper sides): Scattered dark and light speckle noise across the surface looks like texture artifacts or dirt rather than veneer.
- major: Kick plate (base band): It is a flat, matte tan-ochre band with no metallic sheen or brushed pattern, so it does not read as brushed brass.
- major: Lower shelf: No lower shelf is visible in any view. The lower body is a closed box.
- minor: Menu slot strip below upper panel: The slot interior shows blotchy light patches in the three-quarter view, and the slot reads as a black cut with speckles in the straight-on view.
- minor: Lower body below the overhang: A dark shadow band directly below the upper overhang looks heavy and blotchy.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset needs refinement on the task lamp geometry, interior cavity construction, and consistent PBR material definitions across all surfaces.
- major: task lamp: Primitive geometry with distorted, burnt texturing artifacts
- major: top cavity: Hollow interior displays black clipping voids and texture stretching
- minor: side panels: Flat color lacking wood grain texture visible on the front
- minor: kick plate: Lacks metallic shader properties for brushed brass

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and proportions are correct for a host stand, but the materials fall short of photorealism. The wood and brass both need improved, higher-res, and more realistic textures. The lamp detail is unclear and needs refinement. Address these issues for a convincing restaurant asset.
- major: wood surfaces: Wood texture is blurry, low-res, and lacks depth or gloss variation; looks flat and artificial rather than photorealistic veneer.
- major: brass kick plate: Kick plate material is dull and muddy, lacking the reflective, brushed metallic look of real brass.
- major: task lamp: Lamp stem and handle have inconsistent shading and the handle appears to float slightly above the stem; the lamp head is missing or not clearly defined.
- minor: menu slot: Interior of the menu slot is very dark and lacks any visible detail or separation for menus; looks like a black void.
- minor: edges and corners: Edges are overly rounded and lack the crispness expected in a veneered furniture piece; this softens the realism.
- minor: surface wear/dirt: Random speckling and dirt on the surfaces is inconsistent with a well-maintained restaurant prop and looks like texture artifacting.
