# Release review: Claude, Gemini and OpenAI

2026-11-30T21:56:17.679Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Colonial Butter Churn | fix first, 6/10 | fix first, 5/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Colonial Cobblestone Street | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Commercial Cooking Line | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Colonial Butter Churn (`job-20261130T205901Z-5eeec7`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The shape, taper, lid and dasher handle are well proportioned and match a 1770s churn. The hoops are a flat navy blue instead of dark worn iron, which clashes with the historical brief, so they need retexturing. Also clean up the red spot on the handle tip, the lid bumps and the black edge specks, and add more wear to the oak.
- major: Both hoops (upper and lower bands, all views): Hoops are a flat, saturated navy blue with no metallic sheen, rust or wear. They read as painted plastic strips rather than the dark iron the brief asks for.
- minor: Top end of dasher handle: The cap of the handle shows a dark red/maroon patch, likely a stray texture region or unassigned material, visible in every view.
- minor: Lid top surface: Several small shallow bumps or dents scattered on the lid read as sculpting artefacts rather than wood wear.
- minor: Lid rim and base edge: Scattered black specks along the lid edge and the bottom rim look like texture seam or bake artefacts.
- minor: Staves and overall wood texture: The wood is fairly clean and uniform, with faint painted-on stave lines and little of the requested worn oak character. Stave seams have no real depth.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model matches the silhouette and basic components of a traditional stave butter churn, but the materials fall well short of the requested realistic worn oak and iron finish. The iron bands and wood surfaces need significant texturing and shading work before inclusion in the library.
- major: iron hoops: The hoops appear as flat, featureless dark navy bands without realistic iron texture, metal roughness, fasteners, or visible thickness.
- major: wooden body and lid: Wood textures lack the realism of worn oak, showing minimal grain detail, surface depth, or believable roughness variation.
- minor: dasher handle top: There is a visible reddish texture artifact/bleeding on the top flat cap of the handle.
- minor: lid: The dasher handle penetrates directly through the solid lid without a modeled hole or collar guide.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and proportions are correct for a colonial butter churn, but the materials and textures need significant improvement for realism. The iron hoops should have a more metallic, slightly worn appearance, and the wood needs more grain, color variation, and signs of age. Address these issues for a convincing historical asset.
- major: iron hoops: The iron hoops appear almost black and lack metallic reflectivity or texture, making them look flat and unrealistic.
- major: wooden lid and body: The wood texture is very uniform and lacks the variation, grain, and wear expected for a realistic, historical object; it appears too smooth and slightly plastic-like.
- minor: top of plunger handle: The top of the plunger handle has an abrupt, dark, almost painted look that does not blend naturally with the rest of the wood.
- minor: lid edge: The edge of the lid looks unnaturally sharp and clean, lacking the subtle wear or rounding expected from use.

### Colonial Cobblestone Street (`job-20261130T205908Z-4a39f4`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The model has the right basic layout: a rectangular cobbled strip with flat curbs on both long edges. However, the required center gutter is missing and the cobbles are just a flat, very regular texture with no rounded stone relief. Add the gutter dip, give the stones real or normal-mapped relief with a more irregular layout, and push the wet and dirt look before this goes into the colonial market set.
- major: Street surface centre: No shallow center gutter is visible. The front and rear profiles show an essentially flat surface between the curbs, with no dip or drainage channel down the middle.
- major: Cobble field: The cobbles are only a painted texture on a flat plane. The side profiles show no rounded stone relief, so the surface reads as a printed mat rather than raised river stones, especially at grazing angles.
- minor: Cobble texture: The stone pattern is very uniform and grid-like, with near-identical oval stones in even rows. It does not look like irregular hand-laid river cobbles, and the tiling repetition is noticeable.
- minor: Overall material: The stones look dry and evenly lit grey. There is little sign of the requested wet sheen, puddling or dirt build-up between the stones.
- minor: Curb stones (both long edges): The curbs are very low, thin strips with a uniform grey texture. Faint segment seams are visible, but the curbs read more as a raised trim than as distinct, chunky granite blocks.
- minor: Short ends of slab: The ends are cut off flat with the thin slab edge exposed. This is acceptable for a tiling section but shows a paper-thin base.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset is overly flat with artificial, low-fidelity textures. Needs actual surface depth and improved stone texturing before inclusion.
- major: cobblestone surface: Entirely flat plane with repetitive, low-detail texture lacking geometric displacement and depth
- minor: center gutter: Shallow gutter lacks distinct geometric contouring or depression
- major: road base: Mesh is paper-thin with minimal underlying volumetric mass

**OpenAI** (gpt-4.1): fix first, 5/10. The model does not convincingly represent a colonial cobblestone street section. The surface pattern, lack of a center gutter, and indistinct curbs are major issues. Please revise the geometry to feature irregular cobblestones, a visible gutter, and well-defined granite curbs, and improve the textures for realism.
- major: main surface: The surface is flat and patterned with uniform circles, resembling a metal grate or tile rather than irregular, rounded cobblestones. There is no visible variation or randomness expected from river-stone cobbles.
- major: curb stones: The side edges are slightly raised but lack the clear, blocky definition and texture of granite curb stones. They appear too thin and not distinct from the main surface.
- major: center gutter: There is no visible shallow center gutter; the surface appears uniformly flat from all angles.
- major: textures: The texture is uniform and lacks the realistic wet grey stone and dirt appearance described. The material looks metallic or plastic rather than stone.

### Commercial Cooking Line (`job-20261130T211657Z-cbe4e4`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout and proportions are right: range with oven, griddle, and fryer on an open stand. However, the range shows only about four poorly formed burners instead of six, and the whole mesh is covered in speckle noise and blotchy shading. Materials are flat grey rather than photoreal stainless steel, so it needs cleanup, a corrected burner count and proper materials before going into the library.
- major: Range top (left section): Burner grates are a lumpy, melted tangle that reads as about four burners, not the six requested; grate shapes are not legible.
- major: Range control panel: Only three knobs for the burner bank, and the far-left end of the panel is a misshapen blob instead of a clean knob or bezel.
- major: Whole model surface: Heavy salt-and-pepper speckle noise across all panels, most visible on the side-view panels, the oven door and the backsplash.
- major: Materials: Flat matte grey with no stainless-steel reflectivity or brushed finish, so it does not meet the photorealistic commercial-kitchen material requirement.
- major: Side panels (both side views): Large inset panels are dark, noisy and blotchy, with smeared shadow-like patches baked into the surface.
- major: Lower shelf and floor rails: Stand shelf and the bottom rails under the oven and fryer show blotchy white and dark patches and streaky shading instead of a clean steel surface.
- minor: Fryer baskets and handles: Baskets are lumpy, noisy blocks with no wire-mesh definition, and the basket handles are wobbly, uneven tubes.
- minor: Backsplash vents and griddle front labels: Vent slots on the backsplash and the label text above the griddle knobs are smeared and illegible.
- minor: Legs: Legs are soft, rounded blobs with uneven feet and no crisp adjustable-foot detail.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model lacks proper materials and exhibits melted, distorted geometry characteristic of an unrefined 3D scan across functional components.
- major: entire model: missing photorealistic materials and textures
- major: gas range grates and burners: distorted and melted geometry
- major: fryer baskets and handles: blobby, warped mesh structure
- minor: control knobs: asymmetrical and deformed shapes

**OpenAI** (gpt-4.1): fix first, 5/10. The model is recognizable as a commercial kitchen cooking line, but it lacks the photorealistic materials and fine detailing required for the intended use. The burners, fryer baskets, and oven door need more definition and realism. Surfaces should be updated to look like real stainless steel, and the overall finish should be cleaner and more precise. Significant improvement is needed before release.
- major: burner section: Burner grates appear overly thick and lack crisp detail, making them look unrealistic and toy-like.
- major: oven door: Oven door and handle are blocky and lack definition, with no visible seams or panel lines.
- major: griddle and fryer section: Fryer baskets and handles are very rough and lack detail, with the baskets appearing as solid blocks rather than mesh.
- major: materials/surfaces: Surfaces are uniformly matte gray and lack the reflective, brushed, or polished look of real stainless steel; no photorealistic material present.
- minor: undercounter area: Open shelving under the griddle/fryer is featureless and looks unfinished, with no shelf or support detail.
- minor: overall model: Surface noise and pitting visible across the model, especially on the sides and legs, detracts from realism.
