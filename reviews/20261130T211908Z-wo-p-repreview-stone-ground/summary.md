# Release review: Claude, Gemini and OpenAI

2026-11-30T21:21:24.385Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Fieldstone Wall | fix first, 2/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Polished Granite | fix first, 6/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Polished White Marble | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Dark Garden Soil | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |
| Asphalt Road Surface | fix first, 4/10 | fix first, 2/10 | fix first, 4/10 | fix first (0 of 3 ready) |
| Beach Sand | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Fieldstone Wall (`job-20261130T113900Z-a33d88`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This candidate is a stone-textured sphere on a paving plane, not a fieldstone wall, so it does not match the subject. The stone texture itself looks reasonable, but on the sphere it shows a clear mismatched seam down the front and pinching at the top. The wall needs to be rebuilt as actual wall geometry with the stone material mapped properly.
- major: Overall shape: The model is a sphere, not a wall. There is no upright wall body, no length/height/thickness proportions, no wall top or ends.
- major: Sphere, front view center (vertical line down the middle): A hard UV/texture seam runs vertically through the sphere. The stones are cut in half and do not line up across the seam.
- minor: Sphere top pole (visible in three-quarter view): The texture pinches into a radial starburst of distorted, wedge-shaped stones at the pole.
- minor: Sphere upper and lower bands: The stones are stretched and squashed toward the poles because the planar wall texture is wrapped around a sphere, so stone scale is uneven.
- minor: Ground plane: An extra flat plane with a different cobblestone paving texture is included. It looks like a preview floor rather than part of a wall asset.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Texture mapping exhibits a hard vertical seam and polar pinching on the preview sphere.
- major: sphere material mapping: Prominent vertical texture seam down the center
- minor: sphere top pole: UV pinching and distortion at the apex

**OpenAI** (gpt-4.1): fix first, 5/10. The material captures the look of a fieldstone wall, but the visible texture seam is a major issue for tiling and realism. The pinching at the top of the sphere is less critical but still noticeable. Please fix the seam and consider improving the top distortion before release.
- major: Texture seam (center of front view): There is a very obvious vertical seam where the texture does not align, breaking the illusion of a continuous stone wall.
- minor: Top of sphere: Stone pattern at the top is distorted and pinched, which is visually distracting and unrealistic.

### Polished Granite (`job-20261130T120323Z-260cf5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The granite colouring and speckle pattern are convincing and tile cleanly on the ground plane. The material lacks the glossy reflections that define polished granite, so it does not yet match the request. Add proper low-roughness specular or reflection response, and consider fixing the UV pinching at the sphere's top.
- major: Material surface finish (sphere and plane, all views): No specular highlight, sharp reflection or clear-coat sheen is visible anywhere, so the surface reads as matte or honed stone instead of polished granite.
- minor: Sphere top pole (three-quarter and front views): The texture pinches and converges into streaks at the top of the sphere, a visible UV pole artifact.
- minor: Granite grain (sphere, all views): The crystal flecks look soft and slightly smeared, with little crisp depth, which lowers realism for a close-up stone material.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material lacks the reflective qualities of polished stone and displays obvious texture mirroring and polar pinching.
- major: surface material: completely matte appearance lacking specular reflections and glossiness for polished granite
- major: sphere texture mapping: prominent vertical mirror seam visible along the center
- minor: sphere poles: visible texture pinching at top and bottom poles

**OpenAI** (gpt-4.1): fix first, 6/10. The granite material is generally convincing in color and pattern, but the visible seam on the sphere is a major issue for a polished stone material. Please fix the texture tiling to ensure seamless wrapping, especially for use on curved surfaces.
- major: sphere (front view): Obvious vertical seam where the texture does not align, breaking the illusion of a continuous granite surface.

### Polished White Marble (`job-20261130T120331Z-40d183`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. This material does not yet read as polished white marble. The cracked, tan-filled pattern looks like dried clay or crazed plaster, and the surface lacks any glossy reflection. A visible texture seam down the front of the sphere and pinching at the pole also need fixing before this goes into the library.
- major: Overall pattern (sphere and ground plane): The veining is a dense polygonal crack network with tan, gritty fill. It resembles dried mud or crazed plaster rather than the soft, flowing, translucent grey veins of white marble.
- major: Surface finish (sphere, all views): No sharp specular highlight or reflection is visible anywhere. The surface reads as matte or satin, not polished.
- major: Sphere front view, vertical centre line: A visible UV seam runs from the top pole down the middle of the sphere. The texture breaks and does not match across it.
- minor: Sphere top pole (three-quarter view): The texture pinches into radial streaks converging at the pole.
- minor: Base colour (sphere): The base has a blotchy grey cellular mottling that looks like a noisy normal or bump map. It is not the clean, creamy white expected of marble.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Texture projection has noticeable polar pinching and seam artifacts, and the material lacks the high gloss expected of polished marble.
- major: sphere top pole: severe UV pinching and texture distortion
- major: sphere body: visible vertical UV seam discontinuity
- minor: material surface: roughness is too matte for a polished marble finish

**OpenAI** (gpt-4.1): fix first, 6/10. The material generally reads as polished white marble and the surface looks smooth and reflective as expected. However, there is a clear seam or texture mismatch visible on the front/top of the sphere, which disrupts the realism. Please fix the texture mapping or seam blending before release.
- major: sphere (front view): Visible texture seam or mismatch at the top center, breaking the continuity of the marble veins.

### Dark Garden Soil (`job-20261130T123841Z-dfe026`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The material is cleanly rendered, but it does not match the brief: it looks like packed cobblestones or pebbles, not dark garden soil. It needs a darker, finer, crumbly earth pattern with loose clods and organic variation instead of discrete rounded stones before it can go into the library.
- major: Overall material pattern (sphere and ground plane): The texture is made of distinct, smooth, rounded stones separated by darker crevices. This reads as cobblestone or pebble paving, not crumbly, fine-grained garden soil with small clods and loose earth.
- major: Colour and value (whole material): The stone tops are a fairly light, desaturated grey-brown with strong highlights. This does not look like the deep, moist, dark brown-black expected of rich garden soil.
- minor: Surface detail (stone faces): Each stone has a fuzzy, sponge-like micro-texture, making the surface look like porous rock or cork rather than loose organic earth. There are no visible crumbs, roots, or organic matter.
- minor: Sphere top pole (three-quarter and side views): The pattern pinches and compresses into tiny cells at the top of the sphere, showing visible UV pole distortion on the preview mesh.
- minor: Ground plane (three-quarter view): At this scale the pebbles look small and uniform, and a faint repeating rhythm is visible across the plane.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material reads as smooth stone pavers or pebbles rather than dark organic garden soil.
- major: surface texture: Appears as rounded hard cobblestones rather than granular, loamy dark garden soil.
- minor: displacement: Large individual rock-like shapes create incorrect scale and clumping for standard soil.

**OpenAI** (gpt-4.1): fix first, 4/10. The current material looks like a pebble or cobblestone surface, not garden soil. For a garden soil material, the texture should be much finer and more granular, with less pronounced individual stones. Please revise the texture and surface detail to better match real soil.
- major: material/texture: The surface is made up of large, rounded stones or pebbles, which is not representative of garden soil. Soil should appear much finer and more granular, without distinct large stones dominating the surface.
- minor: sphere mapping: The texture mapping on the sphere shows visible stretching and warping at the poles, further emphasizing the unnatural, non-soil appearance.

### Asphalt Road Surface (`job-20261130T123843Z-2f10cf`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. This candidate looks like a stone material shown on a preview sphere, not an asphalt road surface. Replace the sphere with a flat road slab or tileable road piece, and darken and re-texture it with visible asphalt aggregate; optional lane markings would help. Check the UVs at the top of the sphere if it is kept for preview.
- major: Overall form: The main object is a large sphere, not a flat road slab or tile. Only the thin square plane under it resembles a road surface, so the asset does not read as a road in any view.
- major: Surface texture (sphere and plane): The texture looks like weathered grey concrete or stone. It lacks the dark tone, visible aggregate chips and binder look of asphalt, and has no road features such as markings, cracks or edges.
- minor: Top of sphere (three-quarter view): Faint swirling and pinching of the texture near the top pole suggests UV pole convergence.
- minor: Ground plane: The plane is extremely thin, with no curb, edge or thickness. In the front, side and rear views it shows only as a line, so it gives little sense of a usable road piece.

**Gemini** (gemini-3.8-flash): fix first, 2/10. This asset resembles a standard shader/material test sphere rather than an actual 3D asphalt road mesh. The asset needs proper road geometry (such as modular road segments, curbs, or terrain) rather than primitive preview objects.
- major: Entire model: The asset is presented as a primitive material preview sphere and thin plane rather than an actual 3D road surface model, modular road segment, or ground terrain.
- major: Sphere component: A prominent sphere geometry is included that does not belong to a road surface asset.

**OpenAI** (gpt-4.1): fix first, 4/10. The current model does not convincingly depict an asphalt road surface due to its overly uniform texture and lack of detail. Consider using a flat plane and adding more realistic surface features, such as aggregate, cracks, and roughness, to better represent asphalt. Improve the material with normal or bump mapping for realism.
- major: texture/material: The texture is too uniform and lacks the characteristic details of asphalt, such as aggregate, cracks, or color variation.
- major: geometry: The use of a sphere as a test object is not representative of a road surface; a flat plane with tiling would be more appropriate for previewing a surface material.
- major: surface: There is no visible bump, normal, or displacement mapping to give the surface the roughness typical of asphalt.

### Beach Sand (`job-20261130T125407Z-24998c`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The colour and ripple pattern read well as beach sand. However, the texture has a clear seam on the front of the sphere, so it does not tile cleanly and needs to be made seamless before it goes into the library. Softening the dark ripple troughs and reducing the pinching at the sphere's top would also improve realism.
- major: Sphere, front view, vertical line down the centre: A hard texture seam runs top to bottom. The ripple lines and shading do not continue across it, which suggests the texture does not tile at its edges.
- minor: Sphere, top pole (three-quarter view): The texture pinches and swirls into a knot at the pole, distorting the ripple pattern.
- minor: Ripple troughs on sphere and plane: The ripple troughs are very dark, sharp-edged lines that read somewhat like rock strata or wood grain rather than soft sand ripples.
- minor: Ground plane: The ripple pattern repeats evenly in diagonal bands, giving the plane a slightly uniform, procedural look.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Beach sand texture exhibits an obvious vertical seam on the sphere projection and needs sharper details.
- major: texture mapping: Noticeable vertical UV seam visible down the sphere
- minor: surface details: Ripples appear soft and lack high-frequency granular detail

**OpenAI** (gpt-4.1): fix first, 5/10. The sand texture has a clear and distracting seam on the sphere, which will be very noticeable in most uses. The pattern and color are otherwise reasonable for stylized sand, but the seam must be fixed for this to be usable in a library context.
- major: sphere (front view): A prominent vertical seam is visible where the texture does not align, disrupting the surface continuity.
