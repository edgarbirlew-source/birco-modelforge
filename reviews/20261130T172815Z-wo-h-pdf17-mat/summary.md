# Release review: Claude, Gemini and OpenAI

2026-11-30T17:31:05.372Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Brushed Stainless Steel | fix first, 2/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Brushed Aluminum | fix first, 2/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Dark Garden Soil | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Asphalt Road Surface | fix first, 4/10 | fix first, 2/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Beach Sand | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Loose Gravel | fix first, 3/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Fresh Snow | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Brushed Stainless Steel (`job-20261130T152939Z-4296e2`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not look like brushed stainless steel. It reads as matte grey wicker or cobblestone, with heavy bumpy relief and no metallic sheen. It needs a smooth, reflective metal base with fine, directional, low-depth brushing streaks, and the sphere's pole distortion should be fixed.
- major: Overall material pattern on sphere and plane: The texture shows chunky interlocking blocks or woven strands, like wicker, thatch or cobblestones, instead of fine, uniform, directional brushing lines.
- major: Surface shading on sphere: There is no metallic reflectivity, anisotropic highlight or environment reflection. The surface reads as matte rough stone or fabric, not polished steel.
- major: Surface relief on sphere: The displacement or normal depth is far too strong for brushed metal. Each block is visibly raised and shadowed instead of being a near-flat microscopic grain.
- minor: Top pole of sphere (front, side and rear views): The texture pinches and converges at the pole into a swirl of distorted blocks, which shows a UV mapping seam.
- minor: Ground plane (three-quarter view): The pattern on the plane is visibly repetitive and noisy at the preview scale, with obvious tiling.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset fails to represent brushed stainless steel, exhibiting a grayscale woven texture with noticeable UV seam alignment issues.
- major: entire surface: Incorrect material applied; displays a woven wicker pattern instead of brushed stainless steel
- minor: sphere texture mapping: Visible UV seam running vertically down the surface

**OpenAI** (gpt-4.1): fix first, 3/10. The current material and texture do not represent brushed stainless steel. The surface appears more like woven fabric or a basket, lacking the correct metallic properties and directional grain. Please revise the texture and material to achieve a realistic brushed metal look.
- major: all surfaces: Surface pattern is highly repetitive and resembles woven fabric or basket weave, not the linear, directional grain typical of brushed stainless steel.
- major: all surfaces: Material lacks the subtle sheen and anisotropic reflection characteristic of metal, especially brushed stainless steel.
- major: all surfaces: Texture scale and orientation are inconsistent with real brushed metal; the pattern is too coarse and not aligned in a single direction.

### Brushed Aluminum (`job-20261130T152949Z-54fb4a`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not look like brushed aluminum. It reads as a pebbled or scaly stone texture. It needs a smooth metallic base with fine directional brushing streaks and anisotropic highlights, and the pole stretching on the sphere should be fixed too.
- major: Overall material (sphere and plane): The surface shows a cellular pebble or scale pattern with dark crevices. Brushed aluminum needs fine, directional linear streaks and a smooth metallic sheen, so the material does not match the subject.
- major: Sphere surface shading: Strong bumpy relief with dark gaps between the cells makes the surface look lumpy and rough instead of a flat, satin-smooth metal.
- minor: Sphere top pole: The texture pinches and stretches into a radial swirl at the top pole in all views, showing visible UV distortion.
- minor: Sphere silhouette edges: The pattern compresses into jagged, noisy streaks near the sphere's outline, which reads as aliasing or sharp shading artifacts.
- major: Material colour and reflectance: The material is flat grey and white with no metallic reflection or anisotropic highlight, so it does not read as metal.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset fails to represent brushed aluminum due to incorrect procedural cellular texturing and heavy polar UV distortion.
- major: surface material: Displays a cellular pebble pattern rather than directional brushed metal
- major: sphere poles: Visible UV pinching and texture distortion at the top and bottom poles

**OpenAI** (gpt-4.1): fix first, 3/10. The current texture does not represent brushed aluminum and instead looks like a repeating organic pattern. There is significant stretching at the poles of the sphere, and the material lacks any metallic or brushed appearance. Please revise the texture and material properties to better match brushed aluminum.
- major: all surfaces: Texture is highly repetitive and does not resemble brushed aluminum; it looks organic or like pebbles rather than a metallic brushed finish.
- major: sphere (top pole): Visible texture stretching and distortion at the poles, breaking the illusion of a continuous surface.
- major: all surfaces: No visible metallic or reflective qualities; lacks the anisotropic highlights typical of brushed aluminum.

### Dark Garden Soil (`job-20261130T123841Z-dfe026`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The material renders cleanly, but it looks like a cobblestone or pebble surface, not dark garden soil. The colour is too light and dusty, and the stone shapes are too large and regular. Rework it toward fine, dark, crumbly earth with clumps and some organic detail, and check the sphere pole pinching.
- major: Overall texture pattern (sphere and plane): The surface is made of distinct, rounded stones of similar size separated by dark seams, so it reads as cobblestone or river rock rather than loose, crumbly garden soil. Soil should show fine clumps, granules and organic bits, not large uniform pebbles.
- major: Base colour (sphere and plane): The stones are a mid greyish-brown with a dusty highlight, lighter than the rich, dark, moist brown-black expected for dark garden soil.
- minor: Top pole of sphere (three-quarter and front views): The texture pinches and compresses into tiny cells at the sphere's top pole, a visible UV/projection artifact.
- minor: Ground plane (three-quarter view): The pebble pattern repeats noticeably uniformly across the plane, giving a tiled, artificial look at a distance.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset reads as cobblestone or river rocks rather than garden soil, accompanied by visible UV seams and polar distortion.
- major: overall texture: Displacement and forms resemble rounded stones instead of granular garden soil
- minor: front center: Noticeable vertical UV seam line down the middle
- minor: top pole: Texture pinching and stretching at the apex of the sphere

**OpenAI** (gpt-4.1): fix first, 4/10. The current material looks like a cobblestone or pebble surface, not garden soil. Soil should be much finer and less structured, with a more organic, earthy appearance. Please rework the texture to better match the intended subject.
- major: entire texture: The surface is made up of large, rounded stones or pebbles, which is not representative of soil. Soil should appear much finer, with a more granular or earthy texture, not distinct stones.
- minor: sphere (all views): Texture stretching and warping is visible at the top of the sphere, which breaks the illusion of a natural surface.

### Asphalt Road Surface (`job-20261130T123843Z-2f10cf`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The renders show a textured sphere on a square plane, which looks like a shader-ball preview rather than a road surface asset. The material reads as grey concrete or plaster rather than asphalt, lacking the dark tone and visible aggregate stones that make asphalt recognisable. Rework the texture to look like real asphalt and present it on a road-like surface before adding it to the library.
- major: Overall asset form (sphere, all views): The main object is a sphere, not a road surface. If this is meant as a road model, only the underlying plane matches the subject, and the sphere dominates every render.
- major: Surface texture (sphere and plane): The texture does not read as asphalt. It is a medium warm-grey with a smeared, plaster-like grain. It has no visible dark binder, no embedded aggregate stones and no road-like coarse speckle. It looks closer to concrete or stucco.
- minor: Texture scale (sphere, front/side/rear views): The grain is very fine and uniform relative to the object. It gives no sense of real-world asphalt scale, and the surface looks like soft smudged noise rather than crisp particulate detail.
- minor: Ground plane (three-quarter view): The plane is a bare, zero-thickness square with no road features such as edges, curbs, wear or cracks. As a road-surface asset it is very minimal.

**Gemini** (gemini-3.8-flash): fix first, 2/10. This submission appears to be a material shader preview ball rather than a modeled asphalt road surface asset. It lacks appropriate road geometry, structure, and functional form for 3D library use.
- major: entire asset: The model consists of a primitive sphere hovering over a square plane rather than an actual 3D asphalt road mesh, street section, or modular environment asset.
- minor: sphere geometry: Visible UV pinching/tangent distortion at the top pole of the sphere.

**OpenAI** (gpt-4.1): fix first, 4/10. The current asset does not convincingly represent an asphalt road surface. The texture is too plain and lacks the characteristic details of asphalt, and the geometry does not include any road-specific features. Consider adding more realistic surface detail, color variation, and road markings to improve authenticity.
- major: texture/material: The texture is too uniform, lacking the typical color variation, aggregate, cracks, or markings found on real asphalt roads. It appears flat and featureless, which makes it look unrealistic for its intended use.
- major: geometry: No visible road features such as lane markings, edges, or any road-specific details are present. The model is just a sphere and a flat plane, which is not sufficient for an asphalt road surface asset.

### Beach Sand (`job-20261130T125407Z-24998c`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The material is recognisable as rippled sand, with good colour and believable relief on the ground plane. However, the texture is not seamless: a clear break runs down the front of the sphere, and the pole pinches. Make the texture tile seamlessly and soften the dark trough lines before adding it to the library.
- major: Sphere, front view (centre, top to bottom): A hard vertical seam runs through the middle of the sphere. The ripple lines break and do not line up across it, so the texture does not tile horizontally.
- minor: Sphere top pole (three-quarter view): The ripples pinch and swirl into a point at the pole, a visible stretching artifact.
- minor: Ripple grooves (sphere and plane): The dark lines in the ripple troughs are strongly contrasted and outline-like. They read slightly like painted stripes rather than soft shadowed sand.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The sand material has a prominent vertical texture seam visible on the sphere asset and needs proper seamless tiling alignment.
- major: Sphere UV mapping: Noticeable vertical seam down the center of the sphere projection
- minor: Texture maps: Displacement shows baked shading and repetition along the surface

**OpenAI** (gpt-4.1): fix first, 5/10. The overall color and bump pattern are appropriate for beach sand, but the obvious seam on the sphere is a major issue for a tiling texture. Please fix the texture seam to ensure seamless wrapping, especially for spherical or repeating surfaces.
- major: sphere (front view): A very noticeable vertical seam where the texture does not align, disrupting the surface continuity.

### Loose Gravel (`job-20261130T130706Z-0a4c88`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This is a cobblestone texture shown on a preview sphere and plane, not a loose gravel model. It needs actual gravel geometry, such as a pile or scatter of small irregular pebbles, or at least a gravel-scale loose-stone material with displacement. The visible UV seam and pole pinching on the sphere also need fixing.
- major: Overall asset: There is no gravel object, pile or scattered pebbles. The asset is just a smooth sphere and a flat plane with a texture applied, so it does not read as loose gravel.
- major: Texture pattern (sphere and plane): The texture shows large, tightly packed cobbles with mortar-like joints, like laid paving. Gravel should be small, loose, irregular stones with no fitted pattern.
- major: Sphere surface / silhouette: The surface is purely painted on with no displacement or geometry. The sphere outline stays perfectly smooth, and the stones look flat in every view.
- minor: Sphere, front view centre: A visible vertical UV seam runs down the middle of the sphere, cutting through stones that do not line up.
- minor: Sphere top pole: The texture is pinched and stretched into a starburst at the top pole, visible in the three-quarter view.
- minor: Ground plane: The texture tiling is small relative to the sphere, so the stone scale is inconsistent between the two meshes.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The texture depicts fitted cobblestones rather than loose gravel, with visible UV seams and polar distortion on the preview sphere.
- major: material pattern: Appears as fitted cobblestone masonry rather than loose gravel
- minor: sphere UV mapping: Visible vertical seam and severe polar pinching

**OpenAI** (gpt-4.1): fix first, 6/10. This asset looks more like a stylized cobblestone or pebble tiling than loose gravel. The stones are too large and uniform, and the texture mapping on the sphere shows stretching at the poles. Consider using a finer, more irregular gravel texture and check the UV mapping for better realism.
- major: material/texture: The stones are too large, uniform, and regularly packed to resemble loose gravel, which should be much smaller, more irregular, and less tightly arranged.
- minor: sphere (top pole): Visible texture stretching and distortion at the top of the sphere, breaking the illusion of a natural surface.

### Fresh Snow (`job-20261130T131924Z-a3d213`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This material looks like grey cobblestone or cracked earth, not fresh snow, so it misses the brief. It also shows a clear texture seam on the front of the sphere and pinching at the top pole. Rework it as a bright, soft, mostly smooth white surface with subtle undulation and sparkle, then fix the seam.
- major: Overall material pattern (sphere and plane): The surface is made of distinct raised stone-like cells separated by deep dark cracks, so it reads as cobblestone or dried cracked mud rather than soft, smooth, powdery fresh snow.
- major: Colour and tone (whole material): The colour is a mid-grey with heavy black crevices. Fresh snow should be bright white with soft bluish shading, not dark-lined grey stone.
- major: Sphere, front view, vertical line just left of centre: A visible texture seam runs top to bottom, where the cell pattern breaks and does not match across the line.
- minor: Sphere top pole (all views): The texture pinches into radial streaks at the pole, which shows the mapping is not seamless.
- minor: Crack edges on sphere and plane: Edges of the dark gaps are jagged and noisy rather than clean or soft.
- minor: Ground plane (three-quarter view): The pattern on the plane looks stretched and flattened toward the far edges.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to represent fresh snow, instead resembling cracked stone or cobblestone, with noticeable UV pinching at the poles and visible mapping seams.
- major: overall material: texture depicts stylized cobblestone rather than fresh snow
- major: sphere poles: severe UV distortion and texture pinching at top and bottom
- minor: sphere body: prominent vertical UV seam and uneven reflection artifacts

**OpenAI** (gpt-4.1): fix first, 5/10. This material does not convincingly represent fresh snow. The pattern is too regular and hard-edged, resembling cobblestones or cracked ground, and there is visible stretching at the sphere's pole. Please rework the texture for a softer, more natural snow appearance with less obvious tiling and no pinching artifacts.
- major: material/texture: The pattern is highly regular and resembles cobblestones or cracked earth, not the smooth, soft, and irregular surface of fresh snow.
- major: sphere pole: Visible texture stretching and pinching at the top of the sphere, breaking the illusion of a natural surface.
- major: material/texture: The color and shading are too uniform and lack the subtle variation and softness expected in fresh snow.
