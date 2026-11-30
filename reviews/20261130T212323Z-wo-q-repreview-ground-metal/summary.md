# Release review: Claude, Gemini and OpenAI

2026-11-30T21:25:54.016Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Loose Gravel | fix first, 3/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Fresh Snow | fix first, 2/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Frozen Lake Ice | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Ocean Water Surface | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Brushed Stainless Steel | fix first, 2/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) |
| Brushed Aluminum | fix first, 2/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Loose Gravel (`job-20261130T130706Z-0a4c88`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This is a cobblestone texture on a test sphere and plane, not a loose gravel asset. It needs real geometry: a scattered layer or pile of small, irregular individual stones. The texture should also be replaced with gravel-scale stones, with the UV seam and pole pinching fixed.
- major: Overall form: There are no individual or scattered stones and no pile or loose spread. The subject is a perfect sphere on a flat square, so it does not read as loose gravel at all.
- major: Texture pattern (sphere and plane): The image shows large, interlocking, mortared-looking cobbles, like a paved street, rather than small, loose, irregular gravel pieces.
- major: Sphere surface and silhouette: The stone relief is purely painted on. The outline is perfectly smooth with no displacement or real geometry, so the stones look flat at the edges.
- minor: Sphere front, vertical centre line: A visible UV seam runs top to bottom through the middle and cuts stones in half (clearest in the front view).
- minor: Sphere top pole: The texture pinches and smears into tiny radiating slivers at the pole.
- minor: Ground plane vs sphere: The texture scale on the plane is much smaller than on the sphere, so the two surfaces do not match.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material resembles cobblestone pavement rather than loose gravel, with visible mapping seams on the preview sphere.
- major: overall material: Depicts fitted paving stones rather than loose gravel
- minor: sphere projection: Visible vertical seam and heavy polar pinching

**OpenAI** (gpt-4.1): fix first, 6/10. This asset does not match the intended look of loose gravel. The stones are too large and uniform, and the pattern is too regular, making it look more like a cobblestone surface. Consider using a texture with much smaller, more irregular stones and more randomness in placement. Address the texture stretching at the sphere's pole for improved presentation.
- major: material/texture: The stones are too large, uniform, and regularly packed, resembling cobblestones or pavers rather than loose gravel. Gravel should have much smaller, more irregularly sized and spaced stones, with visible gaps and randomness.
- minor: sphere (top pole): Noticeable texture stretching and distortion at the top of the sphere, breaking the illusion of natural stone arrangement.

### Fresh Snow (`job-20261130T131924Z-a3d213`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material looks like grey cobblestone or cracked mud, not fresh snow. It also has a visible texture seam down the front of the sphere and pinching at the top pole. It needs to be remade as a bright white, soft, continuous snow surface and fixed to tile seamlessly before it goes into the library.
- major: Overall material pattern (sphere and plane): The surface is broken into raised, rounded slabs with deep dark grooves between them, like paving stones, flagstones or dried cracked mud. Fresh snow should be a continuous, soft, gently undulating surface without a tiled stone pattern.
- major: Colour / albedo: The base colour is a mid-to-light grey with near-black crevices, giving strong dark contrast. Fresh snow should be bright white, with faint cool blue in the shadows and no black lines.
- major: Sphere, front view, centre vertical line: A clear texture seam runs from top to bottom down the middle of the sphere. The stone shapes and shading break and do not line up across it, so the texture is not seamless.
- minor: Sphere top pole: The texture pinches into radial streaks at the top pole, a visible stretching artifact in every view.
- minor: Crack edges throughout: The borders between the light slabs and dark grooves are ragged and hair-like, with jagged pixel fringes. This reads as a noisy mask rather than clean material detail.
- minor: Ground plane, right and lower edges: The pattern looks stretched and smeared toward the plane's edges and corners, and the tile repetition is noticeable across the plane.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset does not match the prompt for fresh snow and exhibits UV projection artifacts.
- major: material: Pattern depicts cobblestones rather than fresh snow
- major: sphere mapping: Visible texture seam down center and heavy pole pinching

**OpenAI** (gpt-4.1): fix first, 5/10. This material does not convincingly represent fresh snow. The pattern and color are more reminiscent of cracked stone or cobblestone, and there are visible texture mapping issues at the sphere's pole. Consider reworking the texture to be softer, more irregular, and with appropriate snow coloration.
- major: material/texture: The pattern is highly regular and resembles cracked earth or cobblestone, not the soft, irregular, and smooth look of fresh snow. The dark lines are too pronounced and unnatural for snow.
- major: sphere pole: Visible texture stretching and pinching at the top of the sphere, breaking the illusion of a natural surface.
- major: material/texture: The shading and color are too uniform and gray, lacking the subtle blue/white variations and soft highlights typical of fresh snow.

### Frozen Lake Ice (`job-20261130T134401Z-bd9a79`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. This ice material has a visible texture seam on the sphere and pole pinching. It also has pasted-looking blue patches that repeat and do not blend in. The matte, vein-heavy look reads as organic tissue or frost rather than frozen lake ice. Fix the seam and tiling, and add gloss and depth before it goes into the library.
- major: Sphere, front view centre: A hard vertical texture seam runs from the top pole to the bottom. Veins and colour break sharply across it, so the material does not tile cleanly.
- minor: Sphere top pole (three-quarter and front views): The texture pinches and converges into radial streaks at the pole.
- major: Bright blue jagged patches (sphere upper left in the three-quarter view, top rig: These patches look like separate pasted decals with torn, leaf-like edges. Their colour and scale do not match the surrounding surface, and they repeat noticeably.
- major: Overall material: The surface is matte and opaque, with no gloss, depth or translucency. The raised vein network reads as organic leaf veins or a membrane rather than ice cracks.
- minor: Plane, three-quarter view: The vein pattern is large, soft and blobby for a flat lake surface. The repeated blue patch makes the tiling visible.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset displays noticeable UV seams, harsh displacement boundary artifacts, and stylization that deviates from realistic frozen lake ice.
- major: sphere surface, center: prominent vertical UV seam visible in front view
- major: sphere surface, top/patch: abrupt layered displacement edges and polar texture pinching
- minor: overall texture: resembles biological webbing or leaves more than natural lake ice

**OpenAI** (gpt-4.1): fix first, 4/10. The ice material has a strong base pattern, but the visible seam and the raised, patchy artifacts are very distracting and break immersion. These issues must be addressed for the asset to be usable as a frozen lake surface. Please fix the seam and blend the raised patches into the main texture.
- major: sphere (all views): Visible texture seam running vertically, breaking the illusion of a continuous surface.
- major: sphere (all views): Large, raised, patch-like artifacts that do not blend with the rest of the surface, appearing as floating or misplaced geometry.
- minor: sphere and plane: Texture alignment between the sphere and the ground plane is inconsistent, making the material look less believable as a frozen lake surface.

### Ocean Water Surface (`job-20261130T135611Z-c06cdc`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This asset does not read as an ocean water surface: the texture looks like sand and shallow lagoons on a flat plane and a preview ball. The sphere also shows a clear texture seam and pinching at the pole. Rework the material toward blue water with waves, foam and reflectivity, add wave displacement to the plane, and fix the UV seam before release.
- major: Overall material/texture: The dominant colour is sandy tan with teal patches, reading as sand, dunes or landmass over shallow water. It does not read as open ocean: there are no wave crests, foam, reflections or deep-blue water tones.
- major: Ground plane geometry: The plane is completely flat with no wave displacement or surface relief, and it is paper-thin in the side views. Nothing about the shape suggests a water surface.
- major: Sphere, centre of front view: A hard vertical texture seam runs from top to bottom, where the pattern breaks abruptly and the colours mismatch.
- minor: Sphere, top pole (three-quarter view): The texture pinches and streaks where it converges at the pole, a sign of spherical UV distortion.
- minor: Material surface response: The surface looks matte, with no specular highlights or translucency, so it lacks any wet or water-like quality.
- minor: Sphere/plane contact: The sphere sits on the plane with no evident purpose. If this is meant to be a water surface asset, the extra sphere is an unexplained component.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to convey an ocean water surface, instead looking like an aerial terrain or earth-like planet texture. Additionally, the asset displays critical UV issues including severe polar pinching and an obvious vertical seam.
- major: sphere UV mapping: Harsh, unblended vertical seam clearly visible running down the center of the sphere
- major: sphere top pole: Severe UV pinch and texture distortion at the apex of the preview sphere
- major: material: Does not represent an ocean water surface; resembles sandbars, landmasses, or muddy terrain mixed with water without proper ocean surface specular, transparency, or wave displacement

**OpenAI** (gpt-4.1): fix first, 5/10. The main issue is the very visible texture seam on the sphere, which is a major flaw for any asset meant to represent a continuous surface like water. The material also lacks the reflectivity and depth expected of ocean water, and there is some texture stretching. Address the seam and improve the water material for a more realistic result.
- major: sphere (front view): Visible and harsh texture seam running vertically down the center, breaking the illusion of a continuous surface.
- minor: sphere (general): Texture appears stretched and unnatural in some areas, especially near the poles of the sphere.
- minor: material/texture: Surface lacks convincing water-like reflectivity or glossiness, making it look flat and more like painted sand than water.

### Brushed Stainless Steel (`job-20261130T152939Z-4296e2`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not match the request: it looks like grey woven straw or cobblestones rather than brushed stainless steel. It needs a metallic, reflective shader with fine directional brushing streaks and much subtler relief. Until then it is not usable as a steel material.
- major: Overall material pattern (sphere and plane): The texture is a grid of raised, rounded, block-like cells that looks like woven fibre or cobbles. Brushed steel should show fine, continuous, parallel linear grain.
- major: Material reflectance (sphere, all views): The surface is fully matte and diffuse. It has no metallic reflections, no environment highlights and no anisotropic streaked specular, so it does not read as metal at all.
- major: Surface relief (sphere silhouette and plane): The height or normal detail is very strong and lumpy, making the surface look tiled and bumpy. Brushed steel should be smooth with only micro-scale grain.
- minor: Sphere top pole (front, side and rear views): The texture pinches and converges at the top of the sphere, showing visible UV pole distortion.
- minor: Ground plane (three-quarter view): The pattern on the plane is compressed into small repeating diagonal scales, and tiling repetition is visible across the surface.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset displays a woven wicker pattern instead of the requested brushed stainless steel finish, alongside visible UV seam artifacts.
- major: material surface: texture represents a woven fabric or basketweave pattern rather than brushed stainless steel
- minor: sphere uv mapping: visible vertical texture seam and polar pinching

**OpenAI** (gpt-4.1): fix first, 3/10. This material does not visually read as brushed stainless steel. The texture is too rough and patterned, lacking the characteristic fine, parallel lines and reflective qualities. Please revise the texture and material properties to better match brushed metal.
- major: all surfaces: The surface texture is highly irregular and patterned, resembling woven fabric or basket weave rather than the smooth, linear striations typical of brushed stainless steel.
- major: all surfaces: Material lacks the metallic sheen and directional highlights expected from brushed stainless steel; it appears matte and non-metallic.

### Brushed Aluminum (`job-20261130T152949Z-54fb4a`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This is meant to be brushed aluminum, but the renders show a grey pebble or scale texture with no directional brush lines and no metallic reflection. The texture also pinches at the sphere's top pole. The material needs to be redone with fine linear streaks and anisotropic metal shading before it can go into the library.
- major: Overall material (sphere and ground plane): Surface shows a bumpy pebble/scale pattern instead of fine directional linear brushing streaks; the material does not read as brushed aluminum.
- major: Surface finish: No metallic sheen or anisotropic highlight is visible; the surface appears matte and lumpy rather than smooth reflective metal.
- minor: Sphere poles (top of sphere in all views): Texture pinches and compresses into a visible swirl/converging pattern at the pole, showing spherical UV mapping distortion.
- minor: Sphere surface (front/side/rear views): Jagged, aliased dark seams between the scale cells give a noisy, broken appearance.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to depict brushed aluminum, presenting instead as a cellular organic texture with polar mapping artifacts.
- major: material: Texture resembles voronoi or cellular noise rather than anisotropic brushed metal.
- minor: sphere top: Severe UV pole pinching and distortion at the top of the sphere.

**OpenAI** (gpt-4.1): fix first, 3/10. The current material and texture do not resemble brushed aluminum, instead looking organic and non-metallic. There is also visible stretching at the poles of the sphere. Please replace the texture with a fine, linear, metallic pattern and adjust the material properties to achieve a realistic brushed metal look.
- major: all surfaces: Texture is not representative of brushed aluminum; it appears as a bumpy, organic, pebble-like pattern rather than the fine, linear, metallic striations typical of brushed aluminum.
- major: sphere (top pole area): Texture distortion is visible, with pattern stretching and converging unnaturally at the poles.
- major: material/finish: No visible metallic or reflective qualities; lacks the sheen and anisotropic highlights expected from brushed aluminum.
