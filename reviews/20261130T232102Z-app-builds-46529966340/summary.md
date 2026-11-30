# Release review: Claude, Gemini and OpenAI

2026-11-30T23:21:57.851Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Medieval Stone Well | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) |
| Medieval Trestle Table | fix first, 6/10 | fix first, 4/10 | fix first, 7/10 | fix first (0 of 3 ready) |

### Medieval Stone Well (`job-20261130T224311Z-d9f4f9`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall design, proportions and moss and stone texturing fit a 14th-century village well well. However, the interior of the well opening is visibly corrupted, and the rope is a rigid untextured rod, so the model is not library-ready. Fix the well shaft geometry and texture, give the rope and bucket handle proper materials, and clean up the speckle artifacts on the rim and roof edges.
- major: Well opening / inner shaft (three-quarter view): The inside of the well shows fragmented, splotchy geometry or texture with black holes and smeared patches instead of a clean stone shaft or dark water. It reads as broken mesh or bad texture projection.
- major: Rope between windlass drum and bucket: The hanging rope is a stiff, smooth grey rod with no fibre or rope texture. It looks like a metal stick rather than rope.
- minor: Bucket handle and handle lugs: The handle and the ball-shaped lugs are bright white/grey and look untextured. They do not match the weathered materials on the rest of the model and look like placeholder geometry.
- minor: Inner top rim of well wall near the posts (three-quarter view): Scattered pale and dark speckled texture fragments bleed across the inner rim stones, consistent with texture seam or projection errors.
- minor: Roof edges and gable boards (front and rear views): Small black flecks and speckle noise run along the bargeboard and roof edges.
- minor: Roof shingles: Shingles appear as a flat painted relief with no visible thickness at the gable ends. The roof reads as a thin shell in silhouette.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Asset fits the medieval silhouette well, but requires fixes for prominent bucket artifacts, interior geometry noise, and texture realism.
- major: bucket handle: untextured white geometry artifacts at rope connection
- minor: well shaft interior: messy surface geometry and noisy texture stretching
- minor: stone and wood surfaces: hand-painted stylized look rather than requested realistic finish

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, visually convincing medieval well model with appropriate mossy stone, weathered wood, and rope textures. The proportions and construction are consistent with the intended 14th-century style. Minor stylization in the shingles and bucket handle does not detract from its suitability for historical or cultural scenes.
- minor: roof shingles: Some shingles appear slightly merged or lack depth, giving a mildly stylized look rather than full realism.
- minor: bucket handle: The bucket handle appears slightly thick and stylized compared to historical references, but is not a major issue for most uses.

### Medieval Trestle Table (`job-20261130T224316Z-aefa77`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The table and bench layout and proportions work, and the splayed trestle legs with low stretchers suit the period. However, the material lets it down: there are dark smears, white and pink blotches across the legs and stretchers, and no rough adzed oak character. Clean up the texture and add plank seams and hewn surface detail before adding it to the library.
- major: Table trestle legs (three-quarter view, inner faces below the tabletop): Dark grey/black smeared patches that look like stretched or badly baked texture rather than wood shading.
- major: Bench and table legs and stretchers (three-quarter and rear views, especially th: Scattered white and pink speckles and blotches that break the wood material and look like texture errors.
- minor: Near bench seat, right end (side-left view): Blurred pale smudge on the seat's front edge where the texture appears washed out or stretched.
- minor: Underside of table, centre (three-quarter view): A pinkish, discoloured block is visible beneath the tabletop and does not match the surrounding oak.
- major: All wooden surfaces: The surfaces are smooth, with cleanly rounded edges and fine uniform noise. There are no adze marks, visible grain, checks or uneven planks, so the requested rough-hewn medieval oak look is missing.
- minor: Tabletop: The top reads as one smooth slab with an apron underneath, not as thick boards. No plank seams are visible.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model matches the basic trestle form but suffers from undefined wood textures and overly soft edges.
- major: overall surface: texture lacks distinct wood grain or adzed detailing, appearing noisy and uniform
- minor: edges: soft and overly rounded bevels diminish the appearance of solid timber carpentry

**OpenAI** (gpt-4.1): fix first, 7/10. The model has a solid silhouette and the proportions of a medieval trestle table set, but the wood texture is too clean and repetitive for a rough-hewn 14th-century look. There are some texture mismatches and stretching on the benches and leg bottoms. Improve the wood material to look rougher and more varied, and fix the texture seams for a higher-quality historical asset.
- minor: benches (seat planks): Visible texture stretching and a patch of mismatched color on the left bench seat (side view, image 3) and right bench seat (rear view, image 4).
- minor: table and bench legs (bottoms): Leg bottoms have a noticeably different, lighter color, possibly due to missing or incorrect texture alignment.
- minor: tabletop and bench seats (all surfaces): Wood texture is repetitive and lacks the rough-hewn, adzed look expected for medieval oak; appears too uniform and smooth for the stated use.
