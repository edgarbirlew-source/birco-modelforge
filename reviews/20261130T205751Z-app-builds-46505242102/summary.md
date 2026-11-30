# Release review: Claude, Gemini and OpenAI

2026-11-30T21:01:12.311Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Colonial Market Stall | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Windsor Chair | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Brown Leather  A Full-Frame Finished Leather | fix first, 3/10 | fix first, 4/10 | fix first, 3/10 | fix first (0 of 3 ready) |
| Frosted Glass  A Full-Frame Even Frosted-Glass | fix first, 2/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) |
| Victorian Park Bench | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Electric Hospital Bed | fix first, 5/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Colonial Market Stall (`job-20261130T201526Z-cdc9e4`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall stall shape, proportions and arrangement are good and fit a 1770s market square. However, the textures are covered in baked-in speckle noise, and the produce and hanging goods are melted blobs, so the asset does not meet the realistic oak, canvas and wicker brief. Clean up the textures and rebuild or replace the small props before adding it to the library.
- major: Posts, braces and awning rails (all views, most visible in the side and rear vie: Heavy salt-and-pepper speckle of white and dark pixels is baked into the wood texture across every frame member, so the timber looks noisy instead of like weathered oak grain.
- major: Counter side panels (side and rear views): The side planking has no plank or grain definition, only a grainy blotchy texture. There is a stray pale triangular patch on one side and a reddish smear on the other.
- major: Produce in the baskets (front and three-quarter views): The fruit and vegetables are fused, lumpy blobs with smeared red, green and white colour. Individual apples, greens and other items can't be told apart.
- major: Hanging goods under the awning (side, rear and front views): The hanging fowl, sausage strings and dried bundles are melted, shapeless masses with noisy colour. The bundles on the outer rear posts appear to clip into the posts.
- minor: Front lip of the awning frame (side and rear views): The rail end droops down into a thin drip-like spike instead of finishing as a clean timber or canvas edge.
- minor: Canvas awning (three-quarter and front views): The canvas has dark and white speckles and a fuzzy, noisy lower edge. It shows little woven canvas texture.
- minor: Wicker baskets and handles: The baskets read as smooth brown tubs with only faint weave. Handles have white and red smears, and the contents merge into the rims.
- minor: Back wall boards (front and three-quarter views): The vertical back boards have streaky white vertical lines that look like texture stretching rather than plank gaps.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset captures the intended colonial aesthetic but suffers from floating structural elements, missing awning visibility from profile views, and noisy surface texturing.
- major: upper shelf: Floating without structural connection to side or rear posts
- major: canvas awning: Disappears or lacks geometry in side views
- minor: framing and hanging produce: Heavy speckled texture noise and photogrammetry-like artifacts

**OpenAI** (gpt-4.1): fix first, 6/10. The model has a good overall structure and matches the intended colonial market stall design, but the textures are a major issue. The heavy speckling and low clarity on all surfaces make it look dirty and artificial, and the produce is not visually distinct. Improve the texture quality, especially for the canvas, wood, and produce, to meet the standards for historical and cultural scenes.
- major: all wood and canvas surfaces: Heavy speckling and noise in the textures, giving an unrealistic, dirty, and pixelated appearance. This is especially visible on the canvas awning and the wooden frame and counter.
- major: produce in baskets: Produce shapes and colors are indistinct and muddy, making it hard to identify individual items as fruits or vegetables. Surfaces lack definition and realism.
- major: baskets and crates: Wicker and wood crate textures are blurry and lack the detail needed for close-up or medium-range viewing.
- minor: general shading: Flat and inconsistent shading across the model, with little sense of depth or material variation, reducing realism.

### Windsor Chair (`job-20261130T201535Z-17350b`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The chair's silhouette, turnings, saddle seat and bow back are a good match for a colonial Windsor chair. However, grey sheet-like artifacts fill the gaps between the back spindles and appear around the legs, which is clearly visible from the front and three-quarter angles. Remove these fill surfaces and rework the wear so it shows bare wood rather than grey patches before adding it to the library.
- major: Bow back, between the outer spindles and the bow (left and right sides): Pale grey or white flat surfaces fill the gaps between spindles. They read as webbing or membrane geometry, or as baked background, rather than open air. They are clearly visible in the three-quarter view and in the frontal back view, where there is a smeared shadow shape on the right.
- major: Lower back spindles and arm-rail junctions (rear area behind the seat): Grey fill and white slivers appear between the spindles and the arm posts on both sides, again reading as filled gaps rather than open spacing.
- major: Legs and stretchers, lower front view: Whitish slivers and fill appear between the front and rear legs and along the stretcher ends. These look like baked lighting or background bleeding, or leftover geometry.
- minor: Paint wear texture (arm rail, stretchers, spindles): The worn areas show as cold grey-white or silvery patches instead of warm bare wood. Real wear is limited to the tan leg tips, so the milk-paint-over-wood effect is unconvincing.
- minor: Seat front edge and arm-rail ends: The surfaces are slightly lumpy and soft, with blurry, mottled texture detail. This is acceptable at a distance but looks scan-like up close.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Geometry webbed between back spindles and texture baking artifacts need correction.
- major: backrest spindles: Solid geometry fills the gaps between upper spindles
- minor: materials: Harsh white texture streaks and blurred wear gradients on lower legs

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and proportions of the Windsor chair are correct and the model is recognizable for its intended historical context. However, the spindles' material is incorrect and breaks the illusion of painted wood. The paint wear is too harsh and artificial, and some joints need smoothing. Address these issues for a more convincing and usable asset.
- major: back spindles (especially rear view): Several spindles have an unnatural, highly reflective, almost metallic or glass-like appearance that is inconsistent with wood, breaking realism.
- major: paint wear areas (legs, arms, seat): Worn paint and exposed wood transitions are abrupt and appear patchy or stretched, lacking the subtlety and blending of real wear patterns.
- minor: seat edge and stretcher joints: Some seams and intersections are visibly rough or have shading artifacts, especially where the legs meet the seat and stretchers.

### Brown Leather  A Full-Frame Finished Leather (`job-20261130T202022Z-10fbb8`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The colour is a plausible leather brown, but the material lacks every defining leather trait: no pores, no creases, no satin sheen and no visible bump depth. It currently reads as flat matte noise or sandpaper, which the brief explicitly excludes. Add a proper grain and crease normal map and a satin roughness response before release.
- major: Material surface (sphere and plane): There are no clear pores or leather grain pattern. The surface is a uniform fine speckle that reads as sandpaper or matte noise, which the brief rules out.
- major: Material surface (sphere and plane): There are no visible creases or wrinkle structure anywhere. Full-frame leather should show natural crease lines and pebbling.
- major: Material shading (sphere, upper lit area in all views): There is no soft satin sheen or specular highlight, only diffuse falloff, so the finish looks flat matte rather than finished leather.
- major: Sphere silhouette and terminator (front, side and rear views): No bump depth is visible: the silhouette edge and shadow terminator are perfectly smooth, with no relief from a normal or bump map.
- minor: Sphere/plane contact (bottom centre, front, side and rear views): The sphere's base shows a small flattened dark lump where it meets the plane, suggesting slight intersection or a contact-shadow artefact.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material presents as flat, noisy sandpaper without recognizable leather grain, creases, or satin reflectivity.
- major: surface material: texture resembles uniform noise rather than leather grain, lacking visible pores and creases
- major: surface material: lacks the required satin sheen and specular response

**OpenAI** (gpt-4.1): fix first, 3/10. The material does not look like finished leather. It lacks the essential pores, creases, sheen, and bump depth that define leather, instead appearing as a flat, noisy brown surface. Please revise the texture and material properties to better capture the look and feel of real leather.
- major: all surfaces: No visible pores, creases, or characteristic leather grain; texture appears as generic noise rather than leather.
- major: all surfaces: No soft satin sheen; surface is completely matte and lacks the subtle reflectivity of finished leather.
- major: all surfaces: No visible bump depth or tactile detail; surface appears flat and lacks the dimensionality expected from leather.

### Frosted Glass  A Full-Frame Even Frosted-Glass (`job-20261130T202046Z-521a80`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not match the brief. It renders as a blotchy blue-yellow cracked Voronoi mosaic with visible seams, not a smooth, evenly grained, translucent frosted glass. It needs to be rebuilt with a fine uniform noise grain, neutral tint, and roughness-based transmission, and with the cell and crack pattern removed.
- major: Whole material (sphere and plane): The surface is a cracked mosaic of Voronoi cells outlined by dark, speckled crack lines. The brief explicitly excludes cracked mosaic, Voronoi cells and tiles. It also lacks the fine, uniform milky grain the brief asks for.
- major: Color across sphere and plane: Blotchy yellow and blue patches mottle the surface where an even, neutral frosted white or clear tone is expected. The yellow tinting is exactly what the brief says to avoid.
- major: Sphere, front view (centre) and three-quarter view (top pole): Visible texture seams and stretching show up as a vertical yellow band and cross-shaped seam lines down the front, with pinching that converges at the top pole.
- major: Overall shading: The sphere looks opaque and matte. There is no visible translucency, light diffusion or glass-like transmission, so it does not read as glass at all.
- minor: Crack lines: The crack edges are noisy and dotted with black and cyan speckle pixels, which gives a dirty, aliased look.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails the prompt criteria by generating a cracked voronoi cell texture rather than smooth, translucent frosted glass.
- major: surface material: Displays heavy voronoi cracked pattern instead of uniform frosted diffusion
- minor: sphere pole: Visible texture pinching at the top axis
- major: color and transmission: Discolored yellow and blue blotches with lack of milky translucency

**OpenAI** (gpt-4.1): fix first, 3/10. This asset does not currently resemble frosted glass. The visible pattern is too strong and geometric, resembling a mosaic or voronoi diagram, and yellow seam artifacts are present. Please rework the texture to achieve a fine, even, milky grain with soft light diffusion and realistic translucency, avoiding any visible tiling or cell structure.
- major: all surfaces: The surface texture is dominated by a visible voronoi/cracked mosaic pattern, which is not appropriate for frosted glass. The pattern is highly regular and segmented, not a fine, milky, even grain.
- major: all surfaces: There are yellowish seam artifacts visible along the pattern edges, which are visually distracting and not characteristic of frosted glass.
- major: all surfaces: There is no clear evidence of soft light diffusion or realistic translucency; the material appears flat and patterned rather than softly diffusive.

### Victorian Park Bench (`job-20261130T202051Z-6a33b0`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall bench shape and colour scheme are right, and the slats appear to sit aligned between the ends. However, the cast-iron ends are lumpy and melted, the wood shows no real grain, texture speckles bleed across the iron and the seat edge, and the slats cannot be seen at all from the side views. The ironwork and wood texturing need to be redone before this goes into the library.
- major: Cast-iron end frames (both sides, pictures 2 and 4): The scrollwork is soft, blobby and melted rather than crisp cast detail. The armrest scroll, the front arm knuckle and the lower decorative boss under the seat are lumpy, uneven masses with irregular little holes instead of defined ornamental openings.
- major: Side views (pictures 2 and 4): No wood slats are visible from either side. The iron end silhouette completely hides the seat and back slats, which fails the brief's requirement that the slats stay visible in side views.
- major: Seat and back slats (pictures 1 and 3): There is no natural wood grain. The slats show smooth brown gradient bands with grey edge halos, so they look like plastic tubes rather than timber boards.
- major: Iron ends and lower front seat edge: Brown and orange speckles from texture bleed are scattered over the dark iron. Black blotches appear along the front seat rail and slat edges (pictures 1 and 3), which reads as baked texture noise rather than intentional wear.
- minor: Back slats, centre line (pictures 1 and 3): A vertical row of black dots runs down the middle of the back slats. They may be meant as fixings but read as stray dark texture spots.
- minor: Back slats profile: The back slats look like rounded, puffy cylinders rather than flat-sawn boards, which adds to the soft, melted look.
- minor: View labels: The picture labels do not match the content: the picture labelled front (2) is a side view and the one labelled side left (3) is a front-facing view.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has melted cast-iron frames and missing slat visibility from side angles, requiring geometry and texture cleanup.
- major: cast-iron ends: Lumpy and melted geometry with distorted silhouettes
- major: wood slats: Invisible from side views and texture lacks defined wood grain

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the general shape of a Victorian park bench, but the textures and forms are not up to standard. The wood slats are blurry and repetitive, and the cast-iron ends are lumpy instead of crisp. Please improve the textures, add depth and separation to the slats, and refine the cast-iron shapes for a more realistic and historically accurate result.
- major: wood slats (all views): Wood grain texture is blurry, repetitive, and lacks natural variation; visible seams and artifacts break realism.
- major: wood slats (side views): Slats appear to blend together with little depth or separation; some slats look misaligned or merged, especially at the ends.
- major: cast-iron ends (side views): Cast-iron is lumpy and lacks crispness; surface is uneven and melted-looking, not sharp as required.
- major: overall (all views): Surface materials and shading are flat and do not convey realistic metal or wood properties.

### Electric Hospital Bed (`job-20261130T202053Z-8a2d21`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall bed silhouette and layout are convincing. However, it lacks split side rails, white sheets and a control pendant, and the rails and lift mechanism are lumpy and covered in speckle noise. Fix the missing features and clean up the rail and undercarriage geometry and textures before adding it to the library.
- major: Side rails: Each side has one long continuous rail instead of the requested split rails (separate head and foot sections).
- major: Mattress / bedding: The mattress cover is the same mid-grey as the frame, with no white sheets. Only the pillow is white.
- major: Bed control pendant: No recognisable hand control pendant hangs from the rail or anywhere else. The only candidates are the small red-tipped knobs on the rail ends.
- major: Side rail posts and end brackets: The rail uprights and S-shaped end brackets are warped and lumpy, with black speckle and dirt-like texture noise, especially on the near-side rail in the three-quarter and side views.
- major: Undercarriage lift mechanism and caster lock pedals: The central actuator and linkage under the frame, and the caster brake pedals, are melted, blobby shapes with no clean mechanical form (front, side and rear views).
- minor: Head and foot boards: Scattered white and black speckle artifacts appear across the grey surfaces and the brown panels.
- minor: Wood-look panels: The panels are a flat tan colour with no visible wood grain, so they do not read as photorealistic wood.
- minor: Casters: The wheels and forks have soft, noisy edges with black spotting on the tyres and hubs.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset resembles a raw, noisy scan with significant melting on the rails and wheels. Geometry requires extensive cleanup and sharp modeling.
- major: side rails: severely warped, melted vertical bars and distorted geometry
- major: casters: deformed, melted wheel structures and noisy surfaces
- minor: undercarriage mechanism: blobby, undefined mechanical parts below the frame
- minor: overall asset: missing specified bed control pendant and split rail design

**OpenAI** (gpt-4.1): fix first, 4/10. The model's overall shape and proportions are correct, but the warped side rails and lack of photorealistic materials are major issues. The absence of a visible bed control pendant is also a significant omission. Fix the rail geometry, improve materials, and add the missing pendant before resubmitting.
- major: side rails: The side rails are severely warped and uneven, with unnatural bends and distortions that break the realistic appearance.
- major: materials/textures: The materials lack photorealism; the surfaces appear flat and plastic-like, and the wood-look panel is not convincing.
- major: bed control pendant: No clear bed control pendant is visible in any view, which is a required feature.
- minor: overall surface: There are visible speckles and artifacts on the surfaces, especially on the head/foot boards and rails, reducing realism.
