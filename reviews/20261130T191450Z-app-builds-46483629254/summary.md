# Release review: Claude, Gemini and OpenAI

2026-11-30T19:17:08.679Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Victorian Pillar Box | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Pallet Racking Bay | fix first, 3/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Victorian Brick Storefront | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Victorian Pillar Box (`job-20261130T182200Z-0d749e`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The silhouette and proportions read well as a Victorian pillar box, with a good moulded cap, letter slot and crowned panel. However, the black untextured dome top and the washed-out, noisy crown texture are obvious defects. The speckle noise and blurry cipher also need cleanup before this is ready for the Victorian Street library.
- major: Domed cap (top surface): The entire top of the dome renders as flat pure black in all four views, with no red paint or shading, so the domed cap reads as a void or missing texture instead of painted cast iron.
- major: Crown above the embossed panel (front): The crown is textured in washed-out greyish-white with blotchy baked lighting and noise instead of red paint, so it looks like a smeared photo-scan patch.
- minor: Royal cipher on the embossed panel (front, centre): The cipher letters are mushy and illegible (they read roughly as 'VR' or '1/2'), and the wreath relief is soft and blobby with whitish smears on its left side.
- minor: Letter slot hood (front, upper): In the three-quarter view the inside of the slot shows torn red and pink texture fragments over the black opening. The slot edges are speckled and frayed.
- minor: Body and base surface (all views, especially the rear and lower plinth): White, grey and black speckle noise is scattered across the paint, with a dense cluster of dark dots below the cap on the rear. The base bottom edge has a pale, frayed fringe.
- minor: Overall paint colour: The paint is a dark magenta-crimson rather than the expected pillar-box red. The front shows faint vertical streaks below the panel.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset resembles a raw scan with severe texture loss on the cap, muddy relief details, and edge artifacts.
- major: top dome: Pure black untextured artifact across the entire upper cap surface
- minor: front insignia: Blurred photogrammetry texture and melted surface relief on the royal crest
- minor: letter slot: Flat black cavity with harsh, pixelated edges
- minor: base: Visible perimeter noise and clipping artifacts along the bottom edge

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and proportions are correct for a Victorian pillar box, but the textures and details are not up to standard for close or medium viewing. The top cap needs proper material and texture, and the embossed details must be much sharper. Clean up the texture noise and improve the realism of the letter slot. Fix these before resubmitting.
- major: top cap: The top is completely black and lacks any visible texture or material detail, breaking realism and looking unfinished.
- major: embossed panel and crown: The embossed royal panel and crown are extremely blurry and lack definition, making the detail unreadable at close or medium range.
- minor: letter slot: The letter slot is dark and lacks interior detail, appearing as a flat black void rather than a realistic opening.
- minor: painted surface: There are scattered red and white speckles/noise across the surface, especially on the lower half and rear, which look like texture artifacts rather than realistic weathering.

### Pallet Racking Bay (`job-20261130T182210Z-d62070`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The overall silhouette is recognisable as a pallet racking bay, but it does not match the brief. The colours are swapped, there are two beam levels instead of three, and it holds four pallets instead of two. Surface quality is also far from photorealistic, with noisy speckled textures, lumpy melted geometry and colour bleeding between parts, so it needs to be regenerated or substantially reworked before entering the library.
- major: Upright frames and load beams: The colour scheme is inverted. The uprights and bracing are blue and the load beams are orange, but the brief asks for orange uprights and blue box beams.
- major: Beam levels: Only two beam levels are visible, at the top and middle, with the lower pallets resting at ground level. The brief asks for three beam levels.
- major: Pallet load: Four pallets of cartons are present, two on the middle level and two on the floor, instead of the two pallets specified.
- major: Wire mesh decking: Mesh decking appears only on the top level as a noisy, blotchy orange and blue pattern. The middle level holding pallets has no clear decking.
- major: All surfaces, most visible on the uprights and bracing in the side and rear view: Heavy speckled noise of orange, brown and white dots over the blue frames, with white pinholes throughout. This reads as baked noise or holes rather than painted steel.
- major: Upright frame bracing (side and rear views): The diagonal bracing pattern is irregular and differs between the two frames. Members are lumpy and melted-looking, with blobby joints and one orange-tinted brace in the rear frame's upper bay.
- major: Pallets and cartons: The shapes are soft and lumpy, with no crisp carton edges or pallet boards. The shrink-wrap tops have pink and red smears, one lower-left carton stack has blue colour bleed on its side, and blue frame colour bleeds onto the carton faces in the side views.
- minor: Base plates and pallet bottoms in the side views: Pallet bottoms merge into the frame bottom rails and the shapes are fused together, so the pallets do not read as separate objects.
- minor: Load beams and uprights: Beam-to-upright connector plates are vague colour patches, and the beam and upright edges are rounded and wavy instead of crisp steel profiles.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model resembles a noisy scan with distorted hard-surface edges and blobby cargo. Requires clean modeling and retexturing.
- major: entire rack frame: wavy geometry and noisy point-cloud-like surface textures
- major: pallet loads: melted, distorted forms with low-fidelity textures
- minor: wire mesh decking: deformed and indistinct mesh structure

**OpenAI** (gpt-4.1): fix first, 5/10. The model's overall form and proportions are correct, but the surface quality and materials are far from photorealistic. The steel looks rough and pixelated, the mesh is not convincing, and the pallets and cartons are blobby and lack detail. Substantial improvements to textures, material definition, and mesh smoothness are needed before this is ready for use as a photorealistic warehouse prop.
- major: All structural steel (uprights, beams, bracing): Surfaces are extremely rough and noisy, with visible speckling and inconsistent coloration, giving a low-quality, almost point-cloud look instead of smooth painted steel.
- major: Wire mesh decking: Mesh is overly thick and lacks realistic detail; color is inconsistent and appears noisy rather than metallic or galvanized.
- major: Pallets and shrink-wrapped cartons: Cartons are lumpy and lack sharp edges, with visible texture stretching and color blotching; shrink-wrap is not visually distinct or glossy, and the pallets lack wood grain or realistic detail.
- major: General photorealism: Overall, the materials and textures do not achieve photorealism; everything appears low-res and noisy, with no clear distinction between materials (metal, wood, plastic wrap).

### Victorian Brick Storefront (`job-20261130T182223Z-826e25`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The front reads convincingly as an 1880s brick storefront, but the building is two stories instead of the required three. The side walls are covered in smeared, blotchy texture with no brick detail, and heavy pixel speckle runs across every surface. Add the third story, re-texture the sides and roof with proper aged brick, and clean the noise before this goes into the Victorian Street set.
- major: Overall massing: The building has only two stories: a ground-floor shop and one row of sash windows. The brief asks for a three-story facade.
- major: Left and right side walls: The side walls are flat slabs with smeared, blotchy baked colour. They show diagonal and banded light-and-dark patches, white blown-out areas and no readable brick coursing or detail.
- major: All surfaces (front facade, cornice, windows, shopfront): Heavy black, white and orange pixel speckle covers the whole texture. It is most visible over the brick, the cornice, the pediment and the display glass, and it reads as noise rather than aged brick.
- minor: Roof: The roof is a flat, uniform olive-brown plane with no roofing material or detail. It ends in a thin dark edge strip.
- minor: Chimneys on roof (rear right): The chimneys are blobby, low-detail shapes with no brick texture. One has a hollow, open-looking face in the three-quarter view.
- minor: Shop sign band above entrance: The sign band is a blank white strip, washed out and noisy, with no lettering or painted-wood texture.
- minor: Recessed entrance: In the three-quarter view the door recess reads as a near-black void. The door is only legible straight-on.
- minor: Display window mannequins: The figures behind the glass are lumpy, melted-looking shapes baked into the texture.
- minor: Window lintels: The lintels over the upper windows are flat, overexposed white bands with little stone detail.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset misses the three-story requirement and exhibits low-quality, baked projection textures across the side and rear walls.
- major: overall structure: Constructed as two stories instead of the requested three stories.
- major: side and rear walls: Untextured or severely degraded projection textures with visible seams and artifacts.
- minor: display windows: Interior display contents are flatly baked into the window texture.
- minor: signboard: Signage area above the entrance is overexposed and blank.

**OpenAI** (gpt-4.1): fix first, 5/10. This model captures the general form of a Victorian storefront but falls short in several key areas: it is only two stories instead of three, and the textures are very noisy and low resolution throughout. The shop windows and facade details are blurry, and the side/rear wall textures are poorly mapped. Significant improvements are needed for historical and visual accuracy.
- major: Overall texture: Texture is extremely noisy and pixelated, especially on the brick and wood areas, giving a grainy and unrealistic appearance.
- major: Facade (story count): The building is only two stories, not the required three stories for a Victorian row-house storefront.
- major: Shop windows: Display windows are very blurry and indistinct, making the shop contents and glass effect unclear.
- major: Side and rear walls: Texture mapping on the side and rear walls shows visible seams and mismatched colors, breaking immersion.
- minor: Cornice and roof details: Cornice and roof elements are lumpy and lack sharpness, reducing the ornate effect expected for Victorian architecture.
